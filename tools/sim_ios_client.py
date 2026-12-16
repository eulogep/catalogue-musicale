#!/usr/bin/env python3
"""Simule les appels qu'une appli iPhone compatible OpenSubsonic (ex. Amperfy, play:Sub) fait à Navidrome.

Ce test valide le CÔTÉ SERVEUR uniquement. Il ne remplace pas un test sur appareil : écran verrouillé,
lecture en arrière-plan, Bluetooth, CarPlay et gestion réseau iOS ne sont PAS couverts.
Usage : python3 -I tools/sim_ios_client.py --manifest /data/synth-1000/manifest.json --music-dir /data/synth-1000
"""
import argparse, concurrent.futures as cf, hashlib, json, secrets, subprocess, tempfile, time
import urllib.error, urllib.parse, urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:4533"
UA = {"User-Agent": "Amperfy-sim/1.0 (rose-test)"}
results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(f"{'PASS' if cond else 'FAIL'}  {name}  {detail}")


class Client:
    def __init__(self, user, pwd):
        self.user, self.pwd = user, pwd

    def url(self, ep, **kw):
        salt = secrets.token_hex(6)
        q = {"u": self.user, "t": hashlib.md5((self.pwd + salt).encode()).hexdigest(), "s": salt,
             "v": "1.16.1", "c": "Amperfy-sim", "f": "json", **kw}
        return f"{BASE}/rest/{ep}?{urllib.parse.urlencode(q, doseq=True)}"

    def json(self, ep, **kw):
        with urllib.request.urlopen(urllib.request.Request(self.url(ep, **kw), headers=UA), timeout=30) as r:
            return json.load(r)["subsonic-response"]

    def raw(self, ep, headers=None, **kw):
        req = urllib.request.Request(self.url(ep, **kw), headers={**UA, **(headers or {})})
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, dict(r.headers), r.read()


def probe(data: bytes):
    with tempfile.NamedTemporaryFile() as f:
        f.write(data); f.flush()
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=format_name,duration", "-of", "json", f.name],
                             capture_output=True, text=True)
    return json.loads(out.stdout or "{}").get("format", {})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--music-dir", required=True)
    a = ap.parse_args()
    man = json.load(open(a.manifest))
    user, pwd = "iphone", secrets.token_urlsafe(18)
    urllib.request.urlopen(urllib.request.Request(f"{BASE}/auth/createAdmin", json.dumps({"username": user, "password": pwd}).encode(),
                                                  {"Content-Type": "application/json"}))
    c = Client(user, pwd)
    for _ in range(120):
        st = c.json("getScanStatus")["scanStatus"]
        if not st["scanning"] and st["count"] > 0:
            break
        time.sleep(0.5)

    # 1. Connexion
    check("ping (auth jeton+sel)", c.json("ping")["status"] == "ok")
    bad = Client(user, "mauvais").json("ping")
    check("mauvais mot de passe refusé", bad["status"] == "failed" and bad["error"]["code"] == 40, f"code {bad.get('error', {}).get('code')}")
    ext = c.json("getOpenSubsonicExtensions")
    names = sorted(e["name"] for e in ext.get("openSubsonicExtensions", []))
    check("extensions OpenSubsonic annoncées", ext["status"] == "ok" and names, ", ".join(names))
    check("getLicense", c.json("getLicense")["license"]["valid"])

    # 2. Navigation (écran Bibliothèque)
    folders = c.json("getMusicFolders")["musicFolders"]["musicFolder"]
    check("getMusicFolders", len(folders) >= 1)
    idx = c.json("getArtists")["artists"]["index"]
    artists = [ar for i in idx for ar in i["artist"]]
    check("getArtists", len(artists) == len({it["artist"] for it in man["items"]}), f"{len(artists)} artistes")
    artist = c.json("getArtist", id=artists[0]["id"])["artist"]
    check("getArtist → albums", len(artist.get("album", [])) >= 1)
    albums = c.json("getAlbumList2", type="newest", size=20)["albumList2"]["album"]
    check("getAlbumList2 (récents)", len(albums) == 20)
    album = c.json("getAlbum", id=albums[0]["id"])["album"]
    songs = album["song"]
    check("getAlbum → titres triés", [s.get("track") for s in songs] == sorted(s.get("track") for s in songs), f"{len(songs)} titres")
    song = c.json("getSong", id=songs[0]["id"])["song"]
    check("getSong (durée, format)", song["duration"] > 0 and song["suffix"], f"{song['suffix']}, {song['duration']} s")

    # 3. Recherche
    target = man["items"][5]
    res = c.json("search3", query=target["title"], songCount=20)["searchResult3"]
    check("search3 trouve un titre exact", any(s["title"] == target["title"] for s in res.get("song", [])), target["title"])

    # 4. Pochette
    cover_album = next((al for al in c.json("getAlbumList2", type="alphabeticalByName", size=500)["albumList2"]["album"]
                        if al["name"] == COVER_ALBUM), None)
    if cover_album:
        st_, h, body = c.raw("getCoverArt", id=cover_album["coverArt"], size=300)
        check("getCoverArt (300 px)", st_ == 200 and h.get("Content-Type", "").startswith("image/"), f"{h.get('Content-Type')}, {len(body)} octets")
    else:
        check("getCoverArt (300 px)", False, "album avec pochette introuvable")

    # 5. Lecture : fichier original intact
    item = next(it for it in man["items"] if it["title"] == song["title"] and it["album"] == album["name"])
    st_, h, body = c.raw("stream", id=song["id"], format="raw")
    check("stream brut = fichier original (SHA-256)", hashlib.sha256(body).hexdigest() == item["sha256"],
          f"{h.get('Content-Type')}, {len(body)} octets")
    check("Accept-Ranges annoncé", h.get("Accept-Ranges") == "bytes")

    # 6. Reprise de lecture / avance rapide (requêtes Range comme AVPlayer)
    size = len(body)
    st_, h, part = c.raw("stream", id=song["id"], format="raw", headers={"Range": "bytes=0-1"})
    check("Range bytes=0-1 (sonde AVPlayer)", st_ == 206 and part == body[:2], h.get("Content-Range"))
    mid = size // 2
    st_, h, part = c.raw("stream", id=song["id"], format="raw", headers={"Range": f"bytes={mid}-"})
    check("Range bytes=N- (reprise au milieu)", st_ == 206 and part == body[mid:], h.get("Content-Range"))

    # 7. Transcodage (réseau mobile)
    for fmt, expect in (("mp3", "mp3"), ("opus", "ogg")):
        st_, h, data = c.raw("stream", id=song["id"], format=fmt, maxBitRate=128)
        info = probe(data)
        dur = float(info.get("duration", 0) or 0)
        check(f"transcodage {fmt} 128k décodable", st_ == 200 and expect in info.get("format_name", "") and abs(dur - song["duration"]) <= 1.5,
              f"{h.get('Content-Type')}, {info.get('format_name')}, {dur:.2f} s")

    # 8. Historique et « en cours de lecture »
    before = c.json("getSong", id=song["id"])["song"].get("playCount", 0)
    c.json("scrobble", id=song["id"], submission="false")
    playing = c.json("getNowPlaying")["nowPlaying"].get("entry", [])
    check("scrobble « en cours » → getNowPlaying", any(e["id"] == song["id"] for e in playing))
    c.json("scrobble", id=song["id"], submission="true", time=int(time.time() * 1000))
    after = c.json("getSong", id=song["id"])["song"].get("playCount", 0)
    check("scrobble terminé → compteur d'écoutes", after == before + 1, f"{before} → {after}")

    # 9. Favoris
    c.json("star", id=song["id"])
    check("star → getStarred2", any(s["id"] == song["id"] for s in c.json("getStarred2")["starred2"].get("song", [])))
    c.json("unstar", id=song["id"])
    check("unstar", not any(s["id"] == song["id"] for s in c.json("getStarred2")["starred2"].get("song", [])))

    # 10. Playlists
    pl = c.json("createPlaylist", name="Test iPhone", songId=[s["id"] for s in songs[:3]])["playlist"]
    check("createPlaylist (3 titres)", pl["songCount"] == 3)
    c.json("updatePlaylist", playlistId=pl["id"], songIdToAdd=songs[3]["id"], songIndexToRemove=0)
    pl2 = c.json("getPlaylist", id=pl["id"])["playlist"]
    check("updatePlaylist (ajout + retrait)", [e["id"] for e in pl2["entry"]] == [s["id"] for s in songs[1:4]])
    c.json("deletePlaylist", id=pl["id"])
    check("deletePlaylist", all(p["id"] != pl["id"] for p in c.json("getPlaylists")["playlists"].get("playlist", [])))

    # 11. Reprise sur un autre appareil (file d'attente sauvegardée)
    ids = [s["id"] for s in songs[:4]]
    c.json("savePlayQueue", id=ids, current=ids[2], position=42000)
    q = c.json("getPlayQueue")["playQueue"]
    check("savePlayQueue / getPlayQueue (reprise à 42 s)",
          [e["id"] for e in q["entry"]] == ids and q["current"] == ids[2] and q["position"] == 42000)

    # 12. Plusieurs lectures simultanées
    def one(sid):
        return c.raw("stream", id=sid, format="mp3", maxBitRate=128)[0]
    with cf.ThreadPoolExecutor(5) as ex:
        codes = list(ex.map(one, ids + [songs[0]["id"]]))
    check("5 streams transcodés en parallèle", all(x == 200 for x in codes), str(codes))

    # 13. Téléchargement hors ligne (endpoint download) — soumis à la politique de droits
    st_, h, data = c.raw("download", id=song["id"])
    check("download (hors ligne) disponible côté serveur", st_ == 200 and len(data) == size,
          "à n'activer dans l'app que pour les titres dont la licence l'autorise")

    ok = sum(1 for _, p, _ in results if p)
    print(f"\n{ok}/{len(results)} vérifications réussies")
    raise SystemExit(0 if ok == len(results) else 1)


COVER_ALBUM = None
if __name__ == "__main__":
    import os
    COVER_ALBUM = os.environ.get("SIM_COVER_ALBUM")
    main()

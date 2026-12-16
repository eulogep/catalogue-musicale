#!/usr/bin/env python3
"""Benchmark reproductible d'une instance Navidrome locale (API Subsonic/OpenSubsonic).

Mesure : durée du scan initial (logs), nombre de titres indexés, latence search3 (p50/p95),
temps jusqu'au premier octet du stream (brut et transcodé), mémoire du conteneur.
Usage : python3 -I tools/bench_navidrome.py --manifest /data/synth-1000/manifest.json --container rose-dev-navidrome-1
Le mot de passe admin est généré à l'exécution et jamais écrit sur disque.
"""
import argparse, hashlib, json, random, secrets, statistics, subprocess, time, urllib.parse, urllib.request

BASE = "http://127.0.0.1:4533"


def http(method, url, data=None, headers=None, read=True):
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=60) as r:
        first = r.read(1) if not read else None
        ttfb = time.perf_counter() - t0
        body = r.read() if read else first + r.read()
    return ttfb, time.perf_counter() - t0, body


def subsonic(user, pwd, endpoint, **params):
    salt = secrets.token_hex(6)
    q = {"u": user, "t": hashlib.md5((pwd + salt).encode()).hexdigest(), "s": salt,
         "v": "1.16.1", "c": "rose-bench", "f": "json", **params}
    return f"{BASE}/rest/{endpoint}?{urllib.parse.urlencode(q)}"


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p / 100 * (len(xs) - 1))))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--container", required=True)
    ap.add_argument("--queries", type=int, default=200)
    ap.add_argument("--streams", type=int, default=30)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    man = json.load(open(a.manifest))
    user, pwd = "bench", secrets.token_urlsafe(18)

    http("POST", f"{BASE}/auth/createAdmin", json.dumps({"username": user, "password": pwd}).encode(),
         {"Content-Type": "application/json"})
    # attendre la fin du scan
    t0 = time.perf_counter()
    while True:
        _, _, b = http("GET", subsonic(user, pwd, "getScanStatus"))
        st = json.loads(b)["subsonic-response"]["scanStatus"]
        if not st.get("scanning") and st.get("count", 0) > 0:
            break
        if time.perf_counter() - t0 > 1800:
            raise SystemExit("scan trop long")
        time.sleep(0.5)
    indexed = st["count"]

    words = [it["title"] for it in man["items"]] + [it["artist"].split()[0] for it in man["items"]]
    lat = []
    for _ in range(a.queries):
        q = rng.choice(words)[: rng.randint(3, 6)]
        _, total, b = http("GET", subsonic(user, pwd, "search3", query=q, songCount=20, albumCount=10, artistCount=10))
        assert json.loads(b)["subsonic-response"]["status"] == "ok"
        lat.append(total * 1000)

    _, _, b = http("GET", subsonic(user, pwd, "getRandomSongs", size=a.streams))
    songs = json.loads(b)["subsonic-response"]["randomSongs"]["song"]
    raw, trans = [], []
    for s in songs:
        ttfb, _, _ = http("GET", subsonic(user, pwd, "stream", id=s["id"], format="raw"), read=False)
        raw.append(ttfb * 1000)
        ttfb, _, _ = http("GET", subsonic(user, pwd, "stream", id=s["id"], format="mp3", maxBitRate=128), read=False)
        trans.append(ttfb * 1000)

    # requête Range (reprise de lecture)
    s = songs[0]
    req = urllib.request.Request(subsonic(user, pwd, "stream", id=s["id"], format="raw"), headers={"Range": "bytes=100-199"})
    with urllib.request.urlopen(req, timeout=30) as r:
        range_status, range_len = r.status, len(r.read())

    mem = subprocess.run(["docker", "stats", "--no-stream", "--format", "{{.MemUsage}} | CPU {{.CPUPerc}}", a.container],
                         capture_output=True, text=True).stdout.strip()
    logs = subprocess.run(["docker", "logs", a.container], capture_output=True, text=True)
    scan_lines = [l for l in (logs.stdout + logs.stderr).splitlines() if "Scan" in l and ("completed" in l.lower() or "elapsed" in l.lower())]

    out = {
        "dataset_tracks": man["tracks"], "indexed_songs": indexed,
        "search3_ms": {"n": len(lat), "p50": round(statistics.median(lat), 1), "p95": round(pct(lat, 95), 1), "max": round(max(lat), 1)},
        "stream_raw_ttfb_ms": {"n": len(raw), "p50": round(statistics.median(raw), 1), "p95": round(pct(raw, 95), 1)},
        "stream_mp3_128k_ttfb_ms": {"n": len(trans), "p50": round(statistics.median(trans), 1), "p95": round(pct(trans, 95), 1)},
        "range_request": {"status": range_status, "bytes": range_len},
        "container_after": mem,
        "scan_log": scan_lines[-3:],
    }
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

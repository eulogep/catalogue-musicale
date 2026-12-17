"""Recherche en langage naturel, assistant playlist (Ollama simulé) et karaoké (Demucs/Whisper simulés)."""
import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from conftest import TOKEN, bearer, new_user
from rose_core import ai, search as srch
from rose_core.api import create_app

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
from eval_audio_analysis import SR, song  # noqa: E402

LIB = [  # titre, artiste, bpm, tonique, mode
    ("Pluie de Novembre", "Rose Tests", 72, 9, "minor"),
    ("Soleil Levant", "Rose Tests", 128, 0, "major"),
    ("Nuit Sombre", "Autre Groupe", 124, 4, "minor"),
    ("Matin Doux", "Autre Groupe", 84, 7, "major"),
]


def add_track(inbox: Path, name: str, title, artist, bpm, tonic, mode) -> str:
    wav = inbox / f"{name}.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(song(bpm, tonic, mode, seconds=20, seed=bpm), -1, 1) * 32767).astype("<i2").tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-metadata", f"title={title}",
                    "-metadata", f"artist={artist}", "-c:a", "flac", str(inbox / f"{name}.flac")], check=True)
    return f"{name}.flac"


class FakeOllama:
    def __init__(self):
        self.prompts = []

    def __call__(self, method, url, headers, body):
        req = json.loads(body)
        self.prompts.append(req["messages"][1]["content"])
        ids = [int(line.split("\t")[0]) for line in req["messages"][1]["content"].splitlines() if "\t" in line]
        answer = {"title": "Soirée calme", "ids": ids[:2] + [999999], "explanation": "Des titres posés."}
        return ai.HTTPResponse(200, json.dumps({"choices": [{"message": {"content": "Voici : " + json.dumps(answer)}}]}).encode())


def fake_runner(cmd):
    if cmd[0] == "demucs":
        out, src = Path(cmd[cmd.index("-o") + 1]), Path(cmd[-1])
        d = out / cmd[cmd.index("-n") + 1] / src.stem
        d.mkdir(parents=True, exist_ok=True)
        for f in ("vocals.wav", "no_vocals.wav"):
            (d / f).write_bytes(b"RIFF....WAVE")
    elif cmd[0] == "whisper":
        out = Path(cmd[cmd.index("--output_dir") + 1])
        (out / "vocals.json").write_text(json.dumps({"segments": [
            {"start": 1.0, "end": 3.5, "text": " Première ligne "}, {"start": 64.25, "end": 66, "text": "Deuxième"},
            {"start": 70, "end": 71, "text": "  "}]}), encoding="utf-8")


@pytest.fixture
def lib_env(tmp_path):
    inbox, store = tmp_path / "inbox", tmp_path / "store"
    inbox.mkdir(); store.mkdir()
    fake = FakeOllama()
    app = create_app(token=TOKEN, db_path=str(tmp_path / "core.db"), inbox=str(inbox), store=str(store),
                     ai_transport=fake, karaoke_runner=fake_runner, karaoke_sync=True)
    client = TestClient(app)
    adm, alice = new_user(client, "admin", "admin"), new_user(client, "alice")
    lic = {"license_code": "CC0-1.0", "can_stream": True}
    ids = {}
    for i, (title, artist, bpm, tonic, mode) in enumerate(LIB):
        path = add_track(inbox, f"t{i}", title, artist, bpm, tonic, mode)
        r = client.post("/imports", json={"path": path, **lic}, headers=bearer(alice)).json()
        ids[title] = r["audio_file_id"]
        assert client.post(f"/audio/{ids[title]}/analyze", headers=bearer(alice)).status_code == 200
    return client, fake, adm, alice, ids, store


def titles(res):
    return [r["title"] for r in res["results"]]


def test_parse_understands_french():
    q = srch.parse("quelque chose de calme en mineur")
    assert (q.bpm_min, q.bpm_max, q.mode, q.words) == (0, 100, "minor", [])
    q = srch.parse("un morceau à 128 bpm en do majeur")
    assert q.key == "C major" and 120 < q.bpm_min < 128 < q.bpm_max < 136
    assert srch.parse("Sol dièse mineur").key == "G# minor"
    assert srch.parse("Pluie").words == ["pluie"]


def test_natural_language_search(lib_env):
    client, _, _, alice, ids, _ = lib_env
    s = lambda q: client.post("/search", json={"q": q}, headers=bearer(alice)).json()
    assert titles(s("quelque chose de calme et triste")) == ["Pluie de Novembre"]
    assert set(titles(s("musique énergique"))) == {"Soleil Levant", "Nuit Sombre"}
    assert titles(s("énergique en mineur")) == ["Nuit Sombre"]
    assert titles(s("do majeur")) == ["Soleil Levant"]
    assert titles(s("pluie")) == ["Pluie de Novembre"]
    res = s("calme")
    assert res["engine"] == "rules" and res["understood"]
    assert set(titles(res)) == {"Pluie de Novembre", "Matin Doux"}
    other = new_user(client, "bob")
    assert client.post("/search", json={"q": "calme"}, headers=bearer(other)).json()["results"] == []
    assert client.post(f"/audio/{ids['Pluie de Novembre']}/embed", headers=bearer(alice)).status_code == 409


def test_clap_engine_with_fake_embedder(tmp_path):
    class Fake:
        name = "fake-clap"
        def text(self, t): return np.array([1.0, 0.0]) if "piano" in t else np.array([0.0, 1.0])
        def audio(self, p): return np.array([1.0, 0.1])
    from rose_core import db as dbmod
    conn = dbmod.connect(tmp_path / "c.db")
    conn.execute("INSERT INTO app_user(username, password_hash, role) VALUES ('u','-','member')")
    conn.execute("INSERT INTO content_license(source_id) VALUES ('user_upload')")
    for i, t in ((1, "A"), (2, "B")):
        conn.execute("INSERT INTO audio_file(id, sha256, stored_path, location, format, size_bytes, title, license_id,"
                     " owner_id) VALUES (?,?,?,?,?,?,?,1,1)", (i, f"h{i}", f"library/{i}", "library", "flac", 1, t))
    srch.store_embedding(conn, 1, np.array([1.0, 0.0]), "fake-clap")
    srch.store_embedding(conn, 2, np.array([0.0, 1.0]), "fake-clap")
    res = srch.search(conn, 1, "piano feutré", embedder=Fake())
    assert res["engine"] == "rules+clap" and res["results"][0]["title"] == "A"


def test_assistant_playlist_local_only_from_library(lib_env):
    client, fake, adm, alice, ids, _ = lib_env
    body = {"message": "une soirée calme", "model": "qwen3"}
    assert client.post("/assistant/playlist", json=body, headers=bearer(alice)).status_code == 409  # Ollama inactif
    client.post("/ai/providers/ollama/settings", json={"enabled": True}, headers=bearer(adm))
    assert client.post("/assistant/playlist", json=body, headers=bearer(alice)).status_code == 403  # pas de consentement
    client.put("/ai/consent/ollama", json={}, headers=bearer(alice))
    r = client.post("/assistant/playlist", json=body, headers=bearer(alice))
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["title"] == "Soirée calme" and out["ignored_unknown_ids"] == 1  # id inventé écarté
    assert {t["title"] for t in out["tracks"]} <= set(ids)
    assert "Pluie de Novembre" in fake.prompts[-1]  # candidats pré-filtrés en local
    # fournisseur distant : le profil (titres de la bibliothèque) exige le second accord
    client.post("/ai/providers/deepseek/settings", json={"enabled": True, "accept_costs": True}, headers=bearer(adm))
    client.put("/ai/consent/deepseek", json={"share_profile": False}, headers=bearer(alice))
    assert client.post("/assistant/playlist", json={**body, "provider": "deepseek"},
                       headers=bearer(alice)).status_code == 403


def test_karaoke_private_and_lrc(lib_env):
    client, _, _, alice, ids, store = lib_env
    aid = ids["Pluie de Novembre"]
    assert client.get("/karaoke/status", headers=bearer(alice)).json()["available"] is True
    assert client.get(f"/audio/{aid}/karaoke", headers=bearer(alice)).status_code == 404
    r = client.post(f"/audio/{aid}/karaoke", json={"language": "fr"}, headers=bearer(alice))
    assert r.status_code == 202
    k = client.get(f"/audio/{aid}/karaoke", headers=bearer(alice)).json()
    assert k["status"] == "DONE" and [l["text"] for l in k["lyrics"]] == ["Première ligne", "Deuxième"]
    lrc = client.get(f"/audio/{aid}/karaoke/lyrics.lrc", headers=bearer(alice)).text
    assert lrc == "[00:01.00]Première ligne\n[01:04.25]Deuxième\n"
    stem = client.get(f"/audio/{aid}/karaoke/instrumental", headers=bearer(alice))
    assert stem.status_code == 200 and stem.content.startswith(b"RIFF")
    assert not any("karaoke" in str(p.relative_to(store)) for p in (store / "library").rglob("*"))  # hors de la bibliothèque Navidrome
    bob = new_user(client, "bob")
    for url in (f"/audio/{aid}/karaoke", f"/audio/{aid}/karaoke/instrumental", f"/audio/{aid}/karaoke/lyrics.lrc"):
        assert client.get(url, headers=bearer(bob)).status_code == 404
    assert client.post(f"/audio/{aid}/karaoke", headers=bearer(bob)).status_code == 404
    assert client.get(f"/audio/{aid}/karaoke/autre", headers=bearer(alice)).status_code == 404


def test_karaoke_failure_and_missing_tools(tmp_path):
    import threading
    from rose_core import db as dbmod, karaoke as kara
    conn = dbmod.connect(tmp_path / "c.db")
    conn.execute("INSERT INTO app_user(username, password_hash, role) VALUES ('u','-','member')")
    conn.execute("INSERT INTO content_license(source_id) VALUES ('user_upload')")
    conn.execute("INSERT INTO audio_file(id, sha256, stored_path, location, format, size_bytes, license_id, owner_id)"
                 " VALUES (1, 'abcd', 'library/ab/abcd.flac', 'library', 'flac', 1, 1, 1)")
    job = conn.execute("INSERT INTO karaoke_job(audio_file_id, owner_id) VALUES (1, 1)").lastrowid

    def broken(cmd):
        raise RuntimeError("demucs a échoué (code 1)")
    kara.process(conn, threading.Lock(), tmp_path, job, broken)
    assert conn.execute("SELECT status, error FROM karaoke_job").fetchone() == ("FAILED", "demucs a échoué (code 1)")
    job = conn.execute("INSERT INTO karaoke_job(audio_file_id, owner_id) VALUES (1, 1)").lastrowid
    kara.process(conn, threading.Lock(), tmp_path, job, lambda cmd: None)  # Demucs ne produit rien
    assert conn.execute("SELECT status FROM karaoke_job WHERE id=?", (job,)).fetchone()[0] == "FAILED"
    assert kara.to_lrc([]) == "\n"
    # sans outils installés : refus clair
    (tmp_path / "i").mkdir(); (tmp_path / "s").mkdir()
    bare = TestClient(create_app(token=TOKEN, db_path=str(tmp_path / "b.db"), inbox=str(tmp_path / "i"),
                                 store=str(tmp_path / "s")))
    tok = new_user(bare, "xavier")
    assert set(bare.get("/karaoke/status", headers=bearer(tok)).json()["tools"]) == {"demucs", "whisper"}

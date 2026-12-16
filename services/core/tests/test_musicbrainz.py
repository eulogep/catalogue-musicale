import json
import time

import pytest
from fastapi.testclient import TestClient

from conftest import TOKEN, bearer, make_audio, new_user
from rose_core.api import create_app
from rose_core.musicbrainz import MusicBrainzClient

REC = "6b9a5a8c-6c5f-4d3c-9a3b-0c2f1b7e4a11"
ART = "a3cb23fc-acd3-4ce0-8f36-1e5aa6a18432"
REL = "f1e2d3c4-b5a6-4978-8a9b-0c1d2e3f4a5b"


def fake_response(title="Rose Test", length=1000, extra=None):
    recs = [{"id": REC, "score": 100, "title": title, "length": length,
             "artist-credit": [{"name": "Rose Tests", "artist": {"id": ART, "name": "Rose Tests"}}],
             "releases": [{"id": REL, "title": "Album Test"}], "isrcs": ["FRZ039800212"]},
            {"id": "pas-un-uuid", "score": 99, "title": "piège"},
            {"id": "11111111-2222-4333-8444-555555555555", "score": 90, "title": "Live version", "length": 300000,
             "artist-credit": [{"name": "Rose Tests"}], "isrcs": ["invalide"]}]
    return json.dumps({"recordings": recs + (extra or [])}).encode()


class Recorder:
    def __init__(self, body):
        self.body, self.calls = body, []

    def __call__(self, url, headers):
        self.calls.append((url, headers, time.monotonic()))
        return self.body


def test_client_parsing_scoring_and_sanitising():
    rec = Recorder(fake_response())
    out = MusicBrainzClient(fetch=rec, min_interval_s=0).search_recordings('Rose "Test"', "Rose Tests", 1.0)
    assert [s.recording_mbid for s in out] == [REC, "11111111-2222-4333-8444-555555555555"]  # UUID invalide écarté
    assert out[0].isrc == "FRZ039800212" and out[1].isrc is None
    assert out[0].score > out[1].score  # durée très différente pénalisée
    url, headers, _ = rec.calls[0]
    assert headers["User-Agent"].startswith("RoseMusic/") and "fmt=json" in url
    assert "%5C%22Test%5C%22" in url  # guillemets échappés dans la requête Lucene


def test_rate_limit_one_request_per_second():
    rec = Recorder(fake_response())
    mb = MusicBrainzClient(fetch=rec, min_interval_s=0.3)
    for _ in range(3):
        mb.search_recordings("x", None, None)
    gaps = [b[2] - a[2] for a, b in zip(rec.calls, rec.calls[1:])]
    assert all(g >= 0.29 for g in gaps)


@pytest.fixture
def mb_env(tmp_path):
    inbox, store = tmp_path / "mb" / "inbox", tmp_path / "mb" / "store"
    inbox.mkdir(parents=True); store.mkdir()
    app = create_app(token=TOKEN, db_path=str(tmp_path / "mb" / "db"), inbox=str(inbox), store=str(store),
                     musicbrainz=MusicBrainzClient(fetch=Recorder(fake_response()), min_interval_s=0))
    return TestClient(app), inbox


def test_enrich_suggest_then_accept(mb_env):
    client, inbox = mb_env
    t = new_user(client, "alice")
    make_audio(inbox / "a.flac")
    job = client.post("/imports", json={"path": "a.flac", "license_code": "CC0-1.0", "can_stream": True}, headers=bearer(t)).json()
    sugg = client.post(f"/audio/{job['audio_file_id']}/enrich", headers=bearer(t)).json()
    assert len(sugg) == 1 and sugg[0]["proposed"]["recording_mbid"] == REC  # « Live version » sous le seuil 0,3
    lib = client.get("/library", headers=bearer(t)).json()[0]
    assert lib["album"] is None  # rien n'est appliqué sans validation
    assert client.post(f"/suggestions/{sugg[0]['id']}", json={"status": "ACCEPTED"}, headers=bearer(t)).status_code == 200
    lib = client.get("/library", headers=bearer(t)).json()[0]
    assert lib["album"] == "Album Test"
    assert client.get("/suggestions", headers=bearer(t)).json() == []


def test_enrich_isolation_and_disabled_by_default(mb_env, app_env):
    client, inbox = mb_env
    a, b = new_user(client, "alice"), new_user(client, "bob")
    make_audio(inbox / "a.flac")
    job = client.post("/imports", json={"path": "a.flac"}, headers=bearer(a)).json()
    assert client.post(f"/audio/{job['audio_file_id']}/enrich", headers=bearer(b)).status_code == 404
    sid = client.post(f"/audio/{job['audio_file_id']}/enrich", headers=bearer(a)).json()[0]["id"]
    assert client.post(f"/suggestions/{sid}", json={"status": "ACCEPTED"}, headers=bearer(b)).status_code == 404
    plain, *_ = app_env  # application sans client MusicBrainz
    t = new_user(plain, "carol")
    r = plain.post("/audio/1/enrich", headers=bearer(t))
    assert r.status_code == 409 and "désactivé" in r.json()["detail"]

import struct
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from lse import replay as rp
from lse.api import create_app

ADMIN = {"X-LSE-Admin": "test-admin"}


def wav(seconds=0.1, freq=1):
    n = int(8000 * seconds)
    data = bytes((128 + (i * freq) % 64) for i in range(n))
    return b"RIFF" + struct.pack("<I", 36 + n) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, 8000, 8000, 1, 8) + \
        b"data" + struct.pack("<I", n) + data


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("LSE_ADMIN_TOKEN", "test-admin")
    app = create_app(db_path=str(tmp_path / "t.sqlite"), data_dir=str(tmp_path))
    c = TestClient(app)
    c.app_ref = app
    return c


def test_admin_required(client):
    assert client.post("/api/generate", json={}).status_code == 401
    assert client.post("/api/generate", json={}, headers={"X-LSE-Admin": "bad"}).status_code == 401


def test_generate_edit_export(client):
    r = client.post("/api/generate", json={"brief": {"language": "fr"}, "n": 3}, headers=ADMIN).json()
    assert len(r["candidates"]) == 3
    b, c = r["batch_id"], r["candidates"][0]["candidate_id"]
    assert client.post(f"/api/generations/{b}/{c}/edit", json={"lyrics": "ma version"}, headers=ADMIN).json()["ok"]
    md = client.get(f"/api/generations/{b}/{c}/export", headers=ADMIN).text
    assert "ma version" in md and "## Style Prompt" in md
    js = client.get(f"/api/generations/{b}/{c}/export?format=json", headers=ADMIN).json()
    assert js["human_edited"] and js["backend"] == "rules-v1"
    # le lot suivant est comparé aux générations stockées
    sim = client.post("/api/similarity", json={"text": "ma version"}, headers=ADMIN).json()
    assert sim["index_size"] >= 3


def test_lexicon_endpoints(client):
    r = client.get("/api/lexicon/specificity?language=en&top=10", headers=ADMIN).json()
    assert r["n_love"] == 60 and len(r["rows"]) == 10 and "synthétique" in r["corpus"]
    assert client.get("/api/lexicon/associations?language=fr", headers=ADMIN).json()["rows"]
    assert client.get("/api/corpus/summary", headers=ADMIN).json()["n_songs"] == 240


def test_audio_validation(client):
    eid = client.post("/api/experiments", json={"name": "t"}, headers=ADMIN).json()["id"]
    r = client.post(f"/api/experiments/{eid}/variants", json={"label": "A", "name": "x", "rights_status": "own_work",
                                                              "rights_note": ""}, headers=ADMIN)
    assert r.status_code == 422  # attestation de droits obligatoire
    client.post(f"/api/experiments/{eid}/variants", json={"label": "A", "name": "x", "rights_status": "own_work",
                                                          "rights_note": "ma maquette"}, headers=ADMIN)
    bad = client.put(f"/api/experiments/{eid}/variants/A/audio", content=b"#!/bin/sh\necho", headers=ADMIN)
    assert bad.status_code == 400
    assert client.post(f"/api/experiments/{eid}/open", headers=ADMIN).status_code == 400  # 1 seule variante, sans audio


def _setup_001(client):
    r = client.post("/api/experiments/template/001", headers=ADMIN).json()
    eid = r["id"]
    for i, v in enumerate(r["variants_to_add"]):
        client.post(f"/api/experiments/{eid}/variants", json={**v, "rights_status": "own_work", "rights_note": "maquette perso"},
                    headers=ADMIN)
        assert client.put(f"/api/experiments/{eid}/variants/{v['label']}/audio", content=wav(freq=i + 1), headers=ADMIN).status_code == 200
    assert client.post(f"/api/experiments/{eid}/open", headers=ADMIN).json()["ok"]
    return eid


def test_participant_flow_blind_consent_withdraw(client):
    eid = _setup_001(client)
    link = client.post(f"/api/experiments/{eid}/participants", json={"pseudonym": "lyra"}, headers=ADMIN).json()["link"]
    assert client.post(f"/api/experiments/{eid}/participants", json={"pseudonym": "a@b.c"}, headers=ADMIN).status_code == 422
    assert client.get(link + "/audio/1").status_code == 403           # pas de consentement
    assert client.post(link + "/play", json={"slot": 1}).status_code == 400
    client.post(link + "/consent", json={"accepted": True})
    a = client.get(link + "/audio/1")
    assert a.status_code == 200 and "morceau-1" in a.headers["content-disposition"]
    assert "Emotional" not in a.headers["content-disposition"]
    assert client.post(link + "/play", json={"slot": 1, "completed": True}).json()["voluntary"] is False
    for s in range(1, 6):
        assert client.post(link + "/rating", json={"slot": s, "preference_rating": 5, "hook_recall": "reste"}).json()["ok"]
    assert client.post(link + "/rating", json={"slot": 1, "preference_rating": 9}).status_code == 400
    assert client.get(link + "/state").json()["exposure_done"]
    assert client.post(link + "/play", json={"slot": 2, "completed": True}).json()["voluntary"] is True
    res = client.get(f"/api/experiments/{eid}/results", headers=ADMIN).json()
    assert res["n_participants_exposed"] == 1 and "non calculé" in res["pairwise_replay_tests"]
    client.post(link + "/withdraw")
    res = client.get(f"/api/experiments/{eid}/results", headers=ADMIN).json()
    assert res["n_participants_exposed"] == 0


def test_replay_statistics_detect_strong_effect(client):
    """Données SIMULÉES : la version A est réécoutée bien plus que les autres ; le test doit le voir après Holm."""
    eid = _setup_001(client)
    import random
    rng = random.Random(1)
    for k in range(14):
        link = client.post(f"/api/experiments/{eid}/participants", json={"pseudonym": f"p{k}"}, headers=ADMIN).json()["link"]
        client.post(link + "/consent", json={"accepted": True})
        for s in range(1, 6):
            client.post(link + "/rating", json={"slot": s, "preference_rating": 4})
        token = link.split("/")[-1]
        st = client.get(link + "/state").json()
        assert st["exposure_done"]
        for s in range(1, 6):
            n = 4 + rng.randint(0, 2) if _slot_is_A(client, eid, token, s) else rng.randint(0, 1)
            for _ in range(n):
                client.post(link + "/play", json={"slot": s, "completed": True})
    res = client.get(f"/api/experiments/{eid}/results", headers=ADMIN).json()
    va = next(v for v in res["variants"] if v["label"] == "A")
    vb = next(v for v in res["variants"] if v["label"] == "B")
    assert va["replays_per_listener"] > vb["replays_per_listener"]
    lo, hi = va["replays_ci95_bootstrap"]
    assert lo <= va["replays_per_listener"] <= hi
    assert res["pairwise_replay_tests"]["A-B"]["p_holm"] < 0.05
    assert res["pairwise_replay_tests"]["B-C"]["p_holm"] > 0.05


def _slot_is_A(client, eid, token, slot):
    con = client.app_ref.state.con
    p = rp.participant_by_token(con, token)
    vid = rp.slot_variant(p, slot)
    return con.execute("SELECT label FROM variant WHERE id=?", (vid,)).fetchone()["label"] == "A"


def test_window_excludes_late_replays():
    from lse.db import connect
    con = connect(":memory:")
    eid = rp.create_experiment(con, "w", window_days=7)
    for L in "AB":
        vid = rp.add_variant(con, eid, L, L, "own_work", "ok")
        con.execute("UPDATE variant SET audio_path='x' WHERE id=?", (vid,))
    rp.open_experiment(con, eid)
    tok = rp.add_participant(con, eid, "zed")
    p = rp.participant_by_token(con, tok)
    rp.set_consent(con, p, True)
    for s in (1, 2):
        rp.record_rating(con, rp.participant_by_token(con, tok), s, "first", {"preference_rating": 3})
    p = rp.participant_by_token(con, tok)
    t0 = datetime.fromisoformat(p["exposure_at"])
    rp.record_play(con, p, 1, True, False, None, at=(t0 + timedelta(days=2)).isoformat())
    rp.record_play(con, p, 1, True, False, None, at=(t0 + timedelta(days=9)).isoformat())
    res = rp.results(con, eid)
    total = sum(v["replays_per_listener"] for v in res["variants"])
    assert total == 1.0


def test_stat_helpers():
    assert rp.wilson(0, 0) is None
    lo, hi = rp.wilson(5, 10)
    assert lo < 0.5 < hi
    assert rp.holm({"a": 0.01, "b": 0.04}) == {"a": 0.02, "b": 0.04}
    assert rp.paired_permutation([0.0] * 10) == 1.0


def test_themes_endpoint_and_generate_with_theme(client):
    th = client.get("/api/themes?language=en").json()
    assert th[0]["label"] == "Impossible love" and "unrequited love" in th[0]["tags"]
    r = client.post("/api/generate", json={"brief": {"language": "en", "theme_id": "amour_impossible", "tags": ["custom"]}, "n": 1},
                    headers=ADMIN).json()
    assert r["blueprint"]["brief"]["tags"] == ["custom"]

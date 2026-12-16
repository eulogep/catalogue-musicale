import os

from conftest import TOKEN, make_audio


def test_auth_required(env):
    client, *_ = env
    r = client.get("/library", headers={"Authorization": "Bearer wrong"})
    assert r.status_code == 401
    assert client.get("/health").status_code == 200


def test_default_import_goes_to_quarantine(env):
    client, inbox, store, _ = env
    make_audio(inbox / "a.flac")
    r = client.post("/imports", json={"path": "a.flac"})
    assert r.status_code == 201 and r.json()["status"] == "QUARANTINE"
    assert list((store / "quarantine").rglob("*.flac"))
    assert client.get("/library").json() == []


def test_licensed_import_is_published_and_original_kept(env):
    client, inbox, store, _ = env
    make_audio(inbox / "b.flac")
    r = client.post("/imports", json={"path": "b.flac", "license_code": "CC0-1.0", "can_stream": True})
    assert r.json()["status"] == "PUBLISHED"
    lib = client.get("/library").json()
    assert len(lib) == 1 and lib[0]["title"] == "Rose Test" and lib[0]["license"] == "CC0-1.0"
    assert (inbox / "b.flac").exists()  # original intact


def test_duplicate_is_idempotent(env):
    client, inbox, *_ = env
    make_audio(inbox / "c.flac")
    (inbox / "copy.flac").write_bytes((inbox / "c.flac").read_bytes())
    first = client.post("/imports", json={"path": "c.flac", "license_code": "CC0-1.0", "can_stream": True}).json()
    second = client.post("/imports", json={"path": "copy.flac", "license_code": "CC0-1.0", "can_stream": True}).json()
    assert second["status"] == "DUPLICATE" and second["audio_file_id"] == first["audio_file_id"]


def test_path_traversal_and_symlink_refused(env):
    client, inbox, _, tmp = env
    outside = make_audio(tmp / "outside.flac")
    assert client.post("/imports", json={"path": "../outside.flac"}).json()["status"] == "REJECTED"
    assert client.post("/imports", json={"path": str(outside)}).json()["status"] == "REJECTED"
    os.symlink(outside, inbox / "link.flac")
    r = client.post("/imports", json={"path": "link.flac"}).json()
    assert r["status"] == "REJECTED" and "symbolique" in r["reason"]


def test_non_audio_and_corrupted_refused(env):
    client, inbox, *_ = env
    (inbox / "fake.mp3").write_text("<script>alert(1)</script>")
    assert client.post("/imports", json={"path": "fake.mp3"}).json()["status"] == "REJECTED"
    good = make_audio(inbox / "d.flac")
    (inbox / "trunc.flac").write_bytes(good.read_bytes()[:60])
    assert client.post("/imports", json={"path": "trunc.flac"}).json()["status"] == "REJECTED"


def test_forbidden_source_rejected_before_reading_file(env):
    client, *_ = env
    r = client.post("/imports", json={"path": "nexistepas.mp3", "source": "youtube"}).json()
    assert r["status"] == "REJECTED" and "interdite" in r["reason"]


def test_human_approval_moves_to_library(env):
    client, inbox, store, _ = env
    make_audio(inbox / "e.flac", freq=880)
    job = client.post("/imports", json={"path": "e.flac", "license_code": "personal-owned", "can_stream": True}).json()
    assert job["status"] == "QUARANTINE"
    r = client.post(f"/imports/{job['job_id']}/approve", json={"authorization_ref": "CD acheté, rip perso"})
    assert r.status_code == 200 and r.json()["status"] == "PUBLISHED"
    assert len(client.get("/library").json()) == 1
    assert not list((store / "quarantine").rglob("*.flac"))
    assert client.post(f"/imports/{job['job_id']}/approve", json={"authorization_ref": "bis"}).status_code == 409


def test_token_must_be_strong(tmp_path):
    import pytest
    from rose_core.api import create_app
    with pytest.raises(RuntimeError):
        create_app(token="court", db_path=str(tmp_path / "x.db"), inbox=str(tmp_path), store=str(tmp_path))

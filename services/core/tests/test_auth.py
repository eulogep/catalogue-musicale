import secrets
import sqlite3

from conftest import PASSWORD, TOKEN, bearer, make_audio, new_user
from rose_core.auth import hash_password, verify_password
from rose_core.db import MIGRATIONS, connect


def test_password_hash_roundtrip_and_salted():
    pw = secrets.token_urlsafe(16)  # généré à l'exécution : aucun mot de passe en clair dans le code
    h1, h2 = hash_password(pw), hash_password(pw)
    assert h1 != h2 and h1.startswith("scrypt$")
    assert verify_password(pw, h1)
    assert not verify_password(pw + "x", h1)
    assert not verify_password("x", "md5$abc")


def test_service_token_cannot_use_music_endpoints(app_env):
    client, *_ = app_env
    assert client.get("/library", headers=bearer(TOKEN)).status_code == 403
    assert client.post("/imports", json={"path": "a.flac"}, headers=bearer(TOKEN)).status_code == 403


def test_login_wrong_password_and_throttling(app_env):
    client, *_ = app_env
    new_user(client, "alice")
    for _ in range(5):
        assert client.post("/auth/login", json={"username": "alice", "password": PASSWORD + "x"}).status_code == 401
    r = client.post("/auth/login", json={"username": "alice", "password": PASSWORD})
    assert r.status_code == 401 and "tentatives" in r.json()["detail"]


def test_unknown_user_same_error(app_env):
    client, *_ = app_env
    r = client.post("/auth/login", json={"username": "personne", "password": PASSWORD})
    assert r.status_code == 401 and r.json()["detail"] == "identifiants invalides"


def test_weak_password_and_duplicate_username(app_env):
    client, *_ = app_env
    assert client.post("/users", json={"username": "bob", "password": PASSWORD[:5]}, headers=bearer(TOKEN)).status_code == 422
    new_user(client, "bob")
    r = client.post("/users", json={"username": "BOB", "password": PASSWORD}, headers=bearer(TOKEN))
    assert r.status_code == 409


def test_member_cannot_create_users_or_approve(app_env):
    client, inbox, *_ = app_env
    t = new_user(client, "carol")
    assert client.post("/users", json={"username": "eve", "password": PASSWORD}, headers=bearer(t)).status_code == 403
    make_audio(inbox / "a.flac")
    job = client.post("/imports", json={"path": "a.flac"}, headers=bearer(t)).json()
    assert job["status"] == "QUARANTINE"
    r = client.post(f"/imports/{job['job_id']}/approve", json={"authorization_ref": "moi"}, headers=bearer(t))
    assert r.status_code == 403


def test_logout_invalidates_session(app_env):
    client, *_ = app_env
    t = new_user(client, "dave")
    assert client.get("/me", headers=bearer(t)).json()["username"] == "dave"
    assert client.post("/auth/logout", headers=bearer(t)).status_code == 204
    assert client.get("/me", headers=bearer(t)).status_code == 401


def test_idor_isolation_between_members(app_env):
    client, inbox, *_ = app_env
    a, b = new_user(client, "alice"), new_user(client, "bob")
    make_audio(inbox / "a.flac", freq=500)
    job = client.post("/imports", json={"path": "a.flac", "license_code": "CC0-1.0", "can_stream": True},
                      headers=bearer(a)).json()
    assert job["status"] == "PUBLISHED"
    assert len(client.get("/library", headers=bearer(a)).json()) == 1
    assert client.get("/library", headers=bearer(b)).json() == []          # bibliothèque isolée
    assert client.get(f"/imports/{job['job_id']}", headers=bearer(b)).status_code == 404  # pas d'IDOR
    # Même contenu importé par bob : rien n'est révélé de la bibliothèque d'alice
    (inbox / "copie.flac").write_bytes((inbox / "a.flac").read_bytes())
    dup = client.post("/imports", json={"path": "copie.flac"}, headers=bearer(b)).json()
    assert dup["status"] == "DUPLICATE" and "audio_file_id" not in dup and "library" not in dup["reason"]


def test_admin_sees_all(app_env):
    client, inbox, *_ = app_env
    m, adm = new_user(client, "member1"), new_user(client, "root", "admin")
    make_audio(inbox / "x.flac", freq=700)
    job = client.post("/imports", json={"path": "x.flac", "license_code": "CC0-1.0", "can_stream": True},
                      headers=bearer(m)).json()
    assert client.get(f"/imports/{job['job_id']}", headers=bearer(adm)).status_code == 200
    assert len(client.get("/library", headers=bearer(adm)).json()) == 1


def test_migration_from_v1_database(tmp_path):
    from importlib.resources import files
    p = tmp_path / "old.db"
    old = sqlite3.connect(p)
    old.executescript(files("rose_core").joinpath("schema.sql").read_text(encoding="utf-8"))
    old.execute("INSERT INTO import_job(submitted_path, status) VALUES ('ancien.flac', 'REJECTED')")
    old.commit(); old.close()
    db = connect(p)
    assert db.execute("PRAGMA user_version").fetchone()[0] == max(MIGRATIONS)
    assert db.execute("SELECT submitted_path, owner_id FROM import_job").fetchone() == ("ancien.flac", None)
    connect(p)  # ré-ouverture idempotente

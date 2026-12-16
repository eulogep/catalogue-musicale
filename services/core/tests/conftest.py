import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from rose_core.api import create_app

import secrets

# Générés à l'exécution : aucune valeur sensible écrite en dur dans le dépôt
TOKEN = secrets.token_urlsafe(32)
PASSWORD = secrets.token_urlsafe(16)


def make_audio(path: Path, freq=440, title="Rose Test", fmt_args=("-c:a", "flac")):
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency={freq}:duration=1:sample_rate=8000",
                    "-ac", "1", *fmt_args, "-metadata", f"title={title}", "-metadata", "artist=Rose Tests",
                    "-fflags", "+bitexact", "-flags:a", "+bitexact", str(path)], check=True)
    return path


def bearer(t):
    return {"Authorization": f"Bearer {t}"}


def new_user(client, username, role="member"):
    r = client.post("/users", json={"username": username, "password": PASSWORD, "role": role}, headers=bearer(TOKEN))
    assert r.status_code == 201, r.text
    r = client.post("/auth/login", json={"username": username, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return r.json()["token"]


@pytest.fixture
def app_env(tmp_path):
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        pytest.skip("ffmpeg/ffprobe requis")
    inbox, store = tmp_path / "inbox", tmp_path / "store"
    inbox.mkdir(); store.mkdir()
    app = create_app(token=TOKEN, db_path=str(tmp_path / "core.db"), inbox=str(inbox), store=str(store))
    return TestClient(app), inbox, store, tmp_path


@pytest.fixture
def env(app_env):
    """Client connecté en tant qu'admin (rétro-compatibilité des tests d'import)."""
    client, inbox, store, tmp = app_env
    client.headers["Authorization"] = f"Bearer {new_user(client, 'admin1', 'admin')}"
    return client, inbox, store, tmp

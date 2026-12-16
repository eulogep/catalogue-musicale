import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from rose_core.api import create_app

TOKEN = "t" * 32


def make_audio(path: Path, freq=440, title="Rose Test", fmt_args=("-c:a", "flac")):
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency={freq}:duration=1:sample_rate=8000",
                    "-ac", "1", *fmt_args, "-metadata", f"title={title}", "-metadata", "artist=Rose Tests",
                    "-fflags", "+bitexact", "-flags:a", "+bitexact", str(path)], check=True)
    return path


@pytest.fixture
def env(tmp_path):
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        pytest.skip("ffmpeg/ffprobe requis")
    inbox, store = tmp_path / "inbox", tmp_path / "store"
    inbox.mkdir(); store.mkdir()
    app = create_app(token=TOKEN, db_path=str(tmp_path / "core.db"), inbox=str(inbox), store=str(store))
    client = TestClient(app)
    client.headers["Authorization"] = f"Bearer {TOKEN}"
    return client, inbox, store, tmp_path

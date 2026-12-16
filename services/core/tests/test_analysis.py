"""Analyse audio (tempo, tonalité) et ordre DJ, sur des morceaux synthétiques au tempo et à la tonalité connus."""
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
import pytest

from conftest import bearer, new_user
from rose_core import analysis as an

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
from eval_audio_analysis import SR, song  # noqa: E402


def write_wav(path: Path, y: np.ndarray) -> Path:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())
    return path


@pytest.mark.parametrize("bpm,tonic,mode,camelot", [
    (128, 9, "minor", "8A"),    # la mineur
    (95, 0, "major", "8B"),     # do majeur
    (174, 7, "major", "9B"),    # sol majeur
    (72, 4, "minor", "9A"),     # mi mineur
])
def test_signal_analysis(bpm, tonic, mode, camelot):
    a = an.analyze_signal(song(bpm, tonic, mode, seed=7))
    assert abs(a.bpm - bpm) / bpm <= 0.04
    assert a.key == f"{an.NOTES[tonic]} {mode}" and a.camelot == camelot
    assert 0 <= a.bpm_confidence <= 1 and 0 <= a.key_confidence <= 1


def test_camelot_and_dj_order_units():
    assert an.camelot_distance("8A", "8A") == 0
    assert an.camelot_distance("8A", "9A") == 1 and an.camelot_distance("12B", "1B") == 1
    assert an.camelot_distance("8A", "8B") == 1 and an.camelot_distance("8A", "2A") == 6
    assert an.bpm_gap(128, 64) == 0 and an.bpm_gap(0, 120) == 1.0
    tracks = [{"id": 1, "bpm": 120, "camelot": "8A"}, {"id": 2, "bpm": 140, "camelot": "3B"},
              {"id": 3, "bpm": 122, "camelot": "9A"}, {"id": 4, "bpm": 124, "camelot": "9B"}]
    order = an.dj_order(tracks, start=1)
    assert [t["id"] for t in order] == [1, 3, 4, 2]
    assert order[0]["transition"] is None and order[1]["transition"]["quality"] == "fluide"
    assert order[-1]["transition"]["quality"] == "risquée"
    assert an.dj_order([]) == []


def test_short_or_broken_file_refused(tmp_path):
    with pytest.raises(an.AnalysisError):
        an.analyze(write_wav(tmp_path / "court.wav", song(120, 0, "major", seconds=3)))
    (tmp_path / "faux.mp3").write_bytes(b"pas de l'audio")
    with pytest.raises(an.AnalysisError):
        an.analyze(tmp_path / "faux.mp3")


def test_api_analyze_dj_and_isolation(env):
    client, inbox, *_ = env
    write_wav(inbox / "a.wav", song(120, 9, "minor", seed=1))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(write_wav(inbox / "b.wav", song(124, 4, "minor", seed=2))),
                    "-c:a", "libmp3lame", "-b:a", "128k", str(inbox / "b.mp3")], check=True)
    write_wav(inbox / "c.wav", song(150, 1, "major", seed=3))
    lic = {"license_code": "CC0-1.0", "can_stream": True}
    ids = [client.post("/imports", json={"path": p, **lic}).json()["audio_file_id"] for p in ("a.wav", "b.mp3", "c.wav")]
    assert client.get(f"/audio/{ids[0]}/analysis").status_code == 404
    assert client.post("/dj/order", json={"audio_ids": ids}).status_code == 404  # pas encore analysés
    results = [client.post(f"/audio/{i}/analyze").json() for i in ids]
    assert [r["camelot"] for r in results] == ["8A", "9A", "3B"]
    assert abs(results[1]["bpm"] - 124) <= 124 * 0.04  # après encodage MP3
    assert client.get(f"/audio/{ids[1]}/analysis").json()["musical_key"] == "E minor"
    order = client.post("/dj/order", json={"audio_ids": ids, "start": ids[0]}).json()
    assert [t["id"] for t in order] == ids and order[1]["transition"]["quality"] == "fluide"
    # isolation : un autre membre ne voit ni n'analyse ces fichiers
    other = new_user(client, "zoe")
    assert client.post(f"/audio/{ids[0]}/analyze", headers=bearer(other)).status_code == 404
    assert client.get(f"/audio/{ids[0]}/analysis", headers=bearer(other)).status_code == 404
    assert client.post("/dj/order", json={"audio_ids": ids}, headers=bearer(other)).status_code == 404

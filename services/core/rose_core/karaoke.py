"""Karaoké : séparation voix / instrumental (Demucs, MIT) et paroles horodatées (Whisper, MIT), en local sur le Mac.

Règles (D-020) :
- seulement sur TES fichiers publiés dans ta bibliothèque ; résultats privés (404 pour les autres), rangés hors de
  ``library/`` : Navidrome ne les voit pas et ne les redistribue pas ;
- paroles transcrites depuis l'audio (jamais récupérées sur un site de paroles) ;
- outils lancés sans shell, avec délai ; désactivé si ``demucs`` / ``whisper`` ne sont pas installés.
"""
from __future__ import annotations

import json
import os
import shutil
import sqlite3
import subprocess
import threading
from pathlib import Path
from typing import Callable

TIMEOUT_S = int(os.environ.get("ROSE_KARAOKE_TIMEOUT_S", "1800"))
DEMUCS_MODEL = os.environ.get("ROSE_DEMUCS_MODEL", "htdemucs")
WHISPER_MODEL = os.environ.get("ROSE_WHISPER_MODEL", "small")

Runner = Callable[[list[str]], None]


class KaraokeUnavailable(Exception):
    pass


def tools_available() -> dict:
    return {"demucs": shutil.which("demucs") is not None, "whisper": shutil.which("whisper") is not None}


def _run(cmd: list[str]) -> None:
    r = subprocess.run(cmd, capture_output=True, timeout=TIMEOUT_S, check=False, stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise RuntimeError(f"{Path(cmd[0]).name} a échoué (code {r.returncode})")


def process(db: sqlite3.Connection, lock: threading.Lock, store: Path, job_id: int, runner: Runner = _run,
            language: str | None = None) -> None:
    with lock:
        row = db.execute("SELECT k.audio_file_id, f.stored_path, f.sha256 FROM karaoke_job k JOIN audio_file f"
                         " ON f.id=k.audio_file_id WHERE k.id=?", (job_id,)).fetchone()
        db.execute("UPDATE karaoke_job SET status='RUNNING' WHERE id=?", (job_id,))
        db.commit()
    audio_id, stored, sha = row
    out = store / "karaoke" / sha[:2] / sha
    try:
        out.mkdir(parents=True, exist_ok=True)
        src = store / stored
        runner(["demucs", "--two-stems=vocals", "-n", DEMUCS_MODEL, "-o", str(out), "--", str(src)])
        stem_dir = out / DEMUCS_MODEL / src.stem
        vocals, instrumental = stem_dir / "vocals.wav", stem_dir / "no_vocals.wav"
        if not vocals.is_file() or not instrumental.is_file():
            raise RuntimeError("Demucs n'a pas produit les pistes attendues")
        cmd = ["whisper", str(vocals), "--model", WHISPER_MODEL, "--output_format", "json",
               "--output_dir", str(out), "--word_timestamps", "True", "--fp16", "False"]
        if language:
            cmd += ["--language", language]
        runner(cmd)
        data = json.loads((out / "vocals.json").read_text(encoding="utf-8"))
        lines = [(float(s["start"]), float(s["end"]), " ".join(str(s.get("text", "")).split())[:500])
                 for s in data.get("segments", []) if str(s.get("text", "")).strip()]
        with lock:
            db.execute("DELETE FROM lyric_line WHERE audio_file_id=?", (audio_id,))
            db.executemany("INSERT INTO lyric_line(audio_file_id, start_s, end_s, text) VALUES (?,?,?,?)",
                           [(audio_id, *ln) for ln in lines])
            db.execute("UPDATE karaoke_job SET status='DONE', instrumental_path=?, vocals_path=?, error=NULL,"
                       " finished_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=?",
                       (str(instrumental.relative_to(store)), str(vocals.relative_to(store)), job_id))
            db.commit()
    except (RuntimeError, subprocess.TimeoutExpired, OSError, ValueError, KeyError) as e:
        with lock:
            db.execute("UPDATE karaoke_job SET status='FAILED', error=?, finished_at=strftime('%Y-%m-%dT%H:%M:%fZ','now')"
                       " WHERE id=?", (str(e)[:300] if isinstance(e, RuntimeError) else type(e).__name__, job_id))
            db.commit()


def to_lrc(lines: list[tuple[float, str]]) -> str:
    def ts(s: float) -> str:
        return f"[{int(s // 60):02d}:{s % 60:05.2f}]"
    return "\n".join(f"{ts(start)}{text}" for start, text in lines) + "\n"

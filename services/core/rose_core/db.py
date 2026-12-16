import sqlite3
from importlib.resources import files
from pathlib import Path


def connect(path: Path | str) -> sqlite3.Connection:
    db = sqlite3.connect(path, check_same_thread=False)
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(files("rose_core").joinpath("schema.sql").read_text(encoding="utf-8"))
    return db

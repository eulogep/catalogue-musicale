from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from importlib import resources


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(path: str) -> sqlite3.Connection:
    con = sqlite3.connect(path, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(resources.files("lse").joinpath("schema.sql").read_text(encoding="utf-8"))
    return con

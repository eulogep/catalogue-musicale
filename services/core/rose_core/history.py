"""Historique d'écoute : réception au format ListenBrainz (Navidrome sait l'envoyer), statistiques, export, effacement.

L'historique ne quitte jamais le serveur : aucune transmission à ListenBrainz.org ni à un fournisseur d'IA.
"""
from __future__ import annotations

import hashlib
import secrets
import sqlite3
import time

MAX_LISTENS_PER_REQUEST = 1000
FIELD_MAX = 512


class ListenError(Exception):
    pass


def new_listen_token(db: sqlite3.Connection, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    db.execute("INSERT INTO listen_token(token_sha256, user_id) VALUES (?,?)",
               (hashlib.sha256(token.encode()).hexdigest(), user_id))
    db.commit()
    return token


def resolve_listen_token(db: sqlite3.Connection, token: str):
    return db.execute("SELECT u.id, u.username FROM listen_token t JOIN app_user u ON u.id=t.user_id"
                      " WHERE t.token_sha256=? AND u.disabled=0",
                      (hashlib.sha256(token.encode()).hexdigest(),)).fetchone()


def _clean(v, n=FIELD_MAX):
    return str(v).strip()[:n] if v not in (None, "") else None


def ingest(db: sqlite3.Connection, user_id: int, payload: dict) -> int:
    """Enregistre des écoutes (listen_type single/import). « playing_now » est accepté mais non stocké."""
    kind = payload.get("listen_type")
    listens = payload.get("payload")
    if kind not in ("single", "import", "playing_now") or not isinstance(listens, list):
        raise ListenError("format ListenBrainz invalide")
    if kind == "playing_now":
        return 0
    if len(listens) > MAX_LISTENS_PER_REQUEST:
        raise ListenError("trop d'écoutes dans une requête")
    now = int(time.time())
    stored = 0
    for item in listens:
        meta = (item or {}).get("track_metadata") or {}
        extra = meta.get("additional_info") or {}
        artist, title = _clean(meta.get("artist_name")), _clean(meta.get("track_name"))
        at = item.get("listened_at")
        if not artist or not title or not isinstance(at, int) or not (0 < at <= now + 300):
            raise ListenError("écoute incomplète (artiste, titre, listened_at)")
        mbid = _clean(extra.get("recording_mbid"), 36)
        dur = extra.get("duration_ms") if isinstance(extra.get("duration_ms"), int) else None
        match = None
        if mbid:
            match = db.execute("SELECT id FROM audio_file WHERE owner_id=? AND recording_mbid=? LIMIT 1", (user_id, mbid)).fetchone()
        if match is None:
            match = db.execute("SELECT id FROM audio_file WHERE owner_id=? AND title=? COLLATE NOCASE AND artist=? COLLATE NOCASE LIMIT 1",
                               (user_id, title, artist)).fetchone()
        cur = db.execute(
            "INSERT OR IGNORE INTO listening_event(user_id, listened_at, artist, title, album, recording_mbid, duration_ms, client, audio_file_id)"
            " VALUES (?,?,?,?,?,?,?,?,?)",
            (user_id, at, artist, title, _clean(meta.get("release_name")), mbid, dur,
             _clean(extra.get("submission_client") or extra.get("media_player"), 64), match[0] if match else None))
        stored += cur.rowcount
    db.commit()
    return stored


def stats(db: sqlite3.Connection, user_id: int, days: int) -> dict:
    since = int(time.time()) - days * 86400
    q = lambda sql: db.execute(sql, (user_id, since)).fetchall()
    total = q("SELECT COUNT(*), COALESCE(SUM(duration_ms),0) FROM listening_event WHERE user_id=? AND listened_at>=?")[0]
    return {
        "days": days,
        "listens": total[0],
        "listening_minutes": round(total[1] / 60000, 1),
        "top_artists": [{"artist": a, "listens": n} for a, n in q(
            "SELECT artist, COUNT(*) n FROM listening_event WHERE user_id=? AND listened_at>=?"
            " GROUP BY artist COLLATE NOCASE ORDER BY n DESC, artist LIMIT 10")],
        "top_tracks": [{"artist": a, "title": t, "listens": n} for a, t, n in q(
            "SELECT artist, title, COUNT(*) n FROM listening_event WHERE user_id=? AND listened_at>=?"
            " GROUP BY artist COLLATE NOCASE, title COLLATE NOCASE ORDER BY n DESC, title LIMIT 10")],
        "per_day": [{"day": d, "listens": n} for d, n in q(
            "SELECT date(listened_at,'unixepoch') d, COUNT(*) FROM listening_event WHERE user_id=? AND listened_at>=?"
            " GROUP BY d ORDER BY d")],
    }

"""Connexion SQLite + migrations versionnées (PRAGMA user_version)."""
import sqlite3
from importlib.resources import files
from pathlib import Path

MIGRATIONS = {
    # v2 : comptes utilisateurs, sessions, propriétaire des imports et fichiers
    2: """
    CREATE TABLE IF NOT EXISTS app_user (
      id            INTEGER PRIMARY KEY AUTOINCREMENT,
      username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
      password_hash TEXT NOT NULL,
      role          TEXT NOT NULL CHECK (role IN ('admin','member')),
      created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
      disabled      INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS user_session (
      token_sha256 TEXT PRIMARY KEY,               -- le jeton en clair n'est jamais stocké
      user_id      INTEGER NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
      expires_at   REAL NOT NULL
    );
    ALTER TABLE import_job ADD COLUMN owner_id INTEGER REFERENCES app_user(id);
    ALTER TABLE audio_file ADD COLUMN owner_id INTEGER REFERENCES app_user(id);
    CREATE INDEX IF NOT EXISTS ix_import_job_owner ON import_job(owner_id);
    CREATE INDEX IF NOT EXISTS ix_audio_file_owner ON audio_file(owner_id, location);
    """,
    # v3 : empreintes acoustiques et doublons probables (Phase 2)
    3: """
    CREATE TABLE IF NOT EXISTS audio_fingerprint (
      audio_file_id INTEGER PRIMARY KEY REFERENCES audio_file(id) ON DELETE CASCADE,
      algorithm     TEXT NOT NULL DEFAULT 'chromaprint',
      fingerprint   BLOB NOT NULL,
      duration_s    REAL NOT NULL
    );
    CREATE TABLE IF NOT EXISTS duplicate_candidate (
      file_a     INTEGER NOT NULL REFERENCES audio_file(id) ON DELETE CASCADE,
      file_b     INTEGER NOT NULL REFERENCES audio_file(id) ON DELETE CASCADE,
      score      REAL NOT NULL,
      status     TEXT NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN','CONFIRMED','DISMISSED')),
      found_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
      PRIMARY KEY (file_a, file_b),
      CHECK (file_a < file_b)
    );
    """,
    # v4 : identifiants externes et propositions MusicBrainz (Phase 2)
    4: """
    ALTER TABLE audio_file ADD COLUMN recording_mbid TEXT;
    ALTER TABLE audio_file ADD COLUMN artist_mbid TEXT;
    ALTER TABLE audio_file ADD COLUMN release_mbid TEXT;
    ALTER TABLE audio_file ADD COLUMN isrc TEXT;
    CREATE INDEX IF NOT EXISTS ix_audio_file_recording ON audio_file(recording_mbid);
    CREATE TABLE IF NOT EXISTS metadata_suggestion (
      id             INTEGER PRIMARY KEY AUTOINCREMENT,
      audio_file_id  INTEGER NOT NULL REFERENCES audio_file(id) ON DELETE CASCADE,
      provider       TEXT NOT NULL DEFAULT 'musicbrainz',
      recording_mbid TEXT NOT NULL,
      artist_mbid    TEXT, release_mbid TEXT,
      title TEXT, artist TEXT, album TEXT, isrc TEXT, duration_s REAL,
      score          REAL NOT NULL,
      status         TEXT NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN','ACCEPTED','REJECTED')),
      created_at     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
      UNIQUE (audio_file_id, recording_mbid)
    );
    """,
    # v5 : historique d'écoute (compatible ListenBrainz) et jetons d'écoute longue durée
    5: """
    CREATE TABLE IF NOT EXISTS listen_token (
      token_sha256 TEXT PRIMARY KEY,
      user_id      INTEGER NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
      created_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
    );
    CREATE TABLE IF NOT EXISTS listening_event (
      id             INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id        INTEGER NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
      listened_at    INTEGER NOT NULL,              -- secondes Unix (UTC)
      artist         TEXT NOT NULL,
      title          TEXT NOT NULL,
      album          TEXT,
      recording_mbid TEXT,
      duration_ms    INTEGER,
      client         TEXT,
      audio_file_id  INTEGER REFERENCES audio_file(id) ON DELETE SET NULL,
      UNIQUE (user_id, listened_at, artist, title)  -- idempotence des renvois
    );
    CREATE INDEX IF NOT EXISTS ix_listening_user_time ON listening_event(user_id, listened_at DESC);
    """,
    # v6 : podcasts autorisés (flux RSS approuvés par un admin ; métadonnées seulement, pas de fichiers)
    6: """
    CREATE TABLE IF NOT EXISTS podcast_feed (
      id            INTEGER PRIMARY KEY AUTOINCREMENT,
      owner_id      INTEGER NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
      url           TEXT NOT NULL,
      title         TEXT,
      site_url      TEXT,
      status        TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING','APPROVED','REJECTED')),
      attestation   TEXT,                           -- ex. « flux officiel publié sur le site de l'éditeur »
      decided_by    TEXT,
      decided_at    TEXT,
      etag          TEXT,
      last_modified TEXT,
      last_fetched  REAL,
      created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
      UNIQUE (owner_id, url)
    );
    CREATE TABLE IF NOT EXISTS podcast_episode (
      id               INTEGER PRIMARY KEY AUTOINCREMENT,
      feed_id          INTEGER NOT NULL REFERENCES podcast_feed(id) ON DELETE CASCADE,
      guid             TEXT NOT NULL,
      title            TEXT NOT NULL,
      published_at     INTEGER,
      duration_s       INTEGER,
      enclosure_url    TEXT NOT NULL,                -- URL officielle de l'éditeur ; jamais téléchargée par Rose Core
      enclosure_type   TEXT,
      enclosure_length INTEGER,
      UNIQUE (feed_id, guid)
    );
    CREATE INDEX IF NOT EXISTS ix_podcast_episode_feed ON podcast_episode(feed_id, published_at DESC);
    """,
    # v7 : analyse audio locale (tempo, tonalité, notation Camelot) — Phase 3
    7: """
    CREATE TABLE IF NOT EXISTS audio_analysis (
      audio_file_id  INTEGER PRIMARY KEY REFERENCES audio_file(id) ON DELETE CASCADE,
      bpm            REAL NOT NULL,
      bpm_confidence REAL NOT NULL,
      musical_key    TEXT NOT NULL,
      camelot        TEXT NOT NULL,
      key_confidence REAL NOT NULL,
      analyzer       TEXT NOT NULL,
      analyzed_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
    );
    """,
    # v8 : fournisseurs d'IA (activation admin, consentement par utilisateur, connexion ChatGPT chiffrée)
    8: """
    CREATE TABLE IF NOT EXISTS ai_kv (key TEXT PRIMARY KEY, value TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS ai_provider (
      provider_id  TEXT PRIMARY KEY,
      enabled      INTEGER NOT NULL DEFAULT 0,
      accept_costs INTEGER NOT NULL DEFAULT 0,
      changed_by   TEXT,
      changed_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
    );
    CREATE TABLE IF NOT EXISTS ai_consent (
      user_id       INTEGER NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
      provider_id   TEXT NOT NULL,
      share_profile INTEGER NOT NULL DEFAULT 0,      -- 1 = envoyer aussi artistes/titres préférés
      granted_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
      PRIMARY KEY (user_id, provider_id)
    );
    CREATE TABLE IF NOT EXISTS ai_oauth_pending (
      state_sha256 TEXT PRIMARY KEY,
      user_id      INTEGER NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
      nonce        TEXT NOT NULL,
      verifier     BLOB NOT NULL,                    -- chiffré
      created_at   REAL NOT NULL
    );
    CREATE TABLE IF NOT EXISTS chatgpt_link (
      user_id       INTEGER PRIMARY KEY REFERENCES app_user(id) ON DELETE CASCADE,
      client_id     TEXT NOT NULL,
      account_sub   TEXT,
      account_email TEXT,
      access_token  BLOB,                            -- chiffré (ROSE_SECRETS_KEY)
      refresh_token BLOB,                            -- chiffré
      expires_at    REAL NOT NULL DEFAULT 0
    );
    """,
    # v9 : recherche sémantique (plongements CLAP) et karaoké (pistes séparées, paroles horodatées)
    9: """
    CREATE TABLE IF NOT EXISTS audio_embedding (
      audio_file_id INTEGER PRIMARY KEY REFERENCES audio_file(id) ON DELETE CASCADE,
      model         TEXT NOT NULL,
      dim           INTEGER NOT NULL,
      vector        BLOB NOT NULL                    -- float32 normalisé
    );
    CREATE TABLE IF NOT EXISTS karaoke_job (
      id                INTEGER PRIMARY KEY AUTOINCREMENT,
      audio_file_id     INTEGER NOT NULL REFERENCES audio_file(id) ON DELETE CASCADE,
      owner_id          INTEGER REFERENCES app_user(id) ON DELETE CASCADE,
      status            TEXT NOT NULL DEFAULT 'QUEUED' CHECK (status IN ('QUEUED','RUNNING','DONE','FAILED')),
      instrumental_path TEXT, vocals_path TEXT, error TEXT,
      created_at        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
      finished_at       TEXT
    );
    CREATE INDEX IF NOT EXISTS ix_karaoke_audio ON karaoke_job(audio_file_id, id DESC);
    CREATE TABLE IF NOT EXISTS lyric_line (
      id            INTEGER PRIMARY KEY AUTOINCREMENT,
      audio_file_id INTEGER NOT NULL REFERENCES audio_file(id) ON DELETE CASCADE,
      start_s REAL NOT NULL, end_s REAL NOT NULL, text TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS ix_lyric_audio ON lyric_line(audio_file_id, start_s);
    """,
}


def connect(path: Path | str) -> sqlite3.Connection:
    db = sqlite3.connect(path, check_same_thread=False)
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(files("rose_core").joinpath("schema.sql").read_text(encoding="utf-8"))
    version = db.execute("PRAGMA user_version").fetchone()[0] or 1
    for target in sorted(MIGRATIONS):
        if version < target:
            db.executescript(f"BEGIN; {MIGRATIONS[target]} PRAGMA user_version = {target}; COMMIT;")
            version = target
    return db

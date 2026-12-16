-- Rose Core — schéma MVP (SQLite). Couches : RAW (import_job), BRONZE (audio_file), SILVER/GOLD : phases suivantes.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS content_source (
  id          TEXT PRIMARY KEY,                -- ex. 'user_upload', 'jamendo'
  label       TEXT NOT NULL,
  enabled     INTEGER NOT NULL DEFAULT 0,      -- désactivée par défaut (ADR-0003)
  rejected    INTEGER NOT NULL DEFAULT 0       -- source interdite (téléchargeurs, P2P…)
);

CREATE TABLE IF NOT EXISTS content_license (
  id                 INTEGER PRIMARY KEY AUTOINCREMENT,
  source_id          TEXT NOT NULL REFERENCES content_source(id),
  origin_url         TEXT,
  license_code       TEXT,                     -- SPDX/CC ou 'personal-owned' ; NULL = inconnu
  rights_holder      TEXT,
  authorization_ref  TEXT,                     -- preuve ou référence d'autorisation
  declared_by        TEXT,                     -- utilisateur ayant attesté
  declared_at        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  can_stream         INTEGER NOT NULL DEFAULT 0,
  can_download       INTEGER NOT NULL DEFAULT 0,
  can_redistribute   INTEGER NOT NULL DEFAULT 0,
  territories        TEXT                      -- NULL = pas de restriction connue
);

CREATE TABLE IF NOT EXISTS import_job (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  submitted_path TEXT NOT NULL,
  sha256        TEXT,
  status        TEXT NOT NULL CHECK (status IN ('PENDING','QUARANTINE','PUBLISHED','REJECTED','DUPLICATE','FAILED')),
  reason        TEXT,
  license_id    INTEGER REFERENCES content_license(id),
  audio_file_id INTEGER REFERENCES audio_file(id),
  created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  updated_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE INDEX IF NOT EXISTS ix_import_job_status ON import_job(status);

CREATE TABLE IF NOT EXISTS audio_file (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  sha256      TEXT NOT NULL UNIQUE,            -- identité physique du fichier
  stored_path TEXT NOT NULL UNIQUE,            -- chemin relatif sous quarantine/ ou library/
  location    TEXT NOT NULL CHECK (location IN ('quarantine','library')),
  format      TEXT NOT NULL,
  duration_s  REAL,
  size_bytes  INTEGER NOT NULL,
  title       TEXT, artist TEXT, album TEXT,   -- tags bruts normalisés (BRONZE), entrées non fiables
  license_id  INTEGER NOT NULL REFERENCES content_license(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS audit_log (
  id      INTEGER PRIMARY KEY AUTOINCREMENT,
  at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  actor   TEXT NOT NULL,
  action  TEXT NOT NULL,
  target  TEXT,
  detail  TEXT
);

INSERT OR IGNORE INTO content_source(id, label, enabled, rejected) VALUES
  ('user_upload', 'Fichiers personnels importés par l''utilisateur', 1, 0),
  ('jamendo', 'Jamendo (streaming officiel uniquement, pas d''import local)', 0, 0),
  ('youtube', 'YouTube / YouTube Music', 0, 1),
  ('spotify', 'Spotify', 0, 1),
  ('deezer', 'Deezer', 0, 1),
  ('soundcloud', 'SoundCloud', 0, 1),
  ('p2p', 'Soulseek / P2P / Usenet', 0, 1);

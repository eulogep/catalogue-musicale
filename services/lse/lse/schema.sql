-- Love Song Engine — prototype SQLite. Mesures automatiques et réponses humaines sont dans des tables séparées.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS generation (
  id INTEGER PRIMARY KEY,
  created_at TEXT NOT NULL,
  batch_id TEXT NOT NULL,
  candidate_id TEXT NOT NULL,
  backend TEXT NOT NULL,            -- ex. rules-v1
  analysis_version TEXT NOT NULL,
  seed INTEGER,
  brief_json TEXT NOT NULL,         -- « prompt » + paramètres
  blueprint_json TEXT NOT NULL,     -- contraintes
  lyrics TEXT NOT NULL,
  scores_json TEXT NOT NULL,
  refusals_json TEXT NOT NULL DEFAULT '[]',
  human_lyrics TEXT,                -- modification humaine éventuelle
  human_edited_at TEXT
);

CREATE TABLE IF NOT EXISTS experiment (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  description TEXT NOT NULL DEFAULT '',
  varied_dimensions TEXT NOT NULL DEFAULT '[]',  -- JSON : hook, groove, melody, arrangement, structure
  window_days INTEGER NOT NULL DEFAULT 14 CHECK (window_days BETWEEN 1 AND 60),
  consent_text TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','open','closed')),
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS variant (
  id INTEGER PRIMARY KEY,
  experiment_id INTEGER NOT NULL REFERENCES experiment(id) ON DELETE CASCADE,
  label TEXT NOT NULL,              -- A..E, jamais montré aux participants
  name TEXT NOT NULL,               -- ex. « Emotional Pop »
  metadata_json TEXT NOT NULL DEFAULT '{}',  -- générateur, prompt, tempo, tonalité…
  rights_status TEXT NOT NULL CHECK (rights_status IN ('own_work','licensed','generated_terms_checked')),
  rights_note TEXT NOT NULL,
  audio_sha256 TEXT, audio_path TEXT, audio_mime TEXT, audio_bytes INTEGER,
  UNIQUE (experiment_id, label)
);

CREATE TABLE IF NOT EXISTS auto_metric (      -- mesures automatiques (séparées des réponses humaines)
  variant_id INTEGER NOT NULL REFERENCES variant(id) ON DELETE CASCADE,
  name TEXT NOT NULL, value REAL, version TEXT NOT NULL, computed_at TEXT NOT NULL,
  PRIMARY KEY (variant_id, name, version)
);

CREATE TABLE IF NOT EXISTS participant (
  id INTEGER PRIMARY KEY,
  experiment_id INTEGER NOT NULL REFERENCES experiment(id) ON DELETE CASCADE,
  pseudonym TEXT NOT NULL,          -- jamais de nom, e-mail ou téléphone
  token_sha256 TEXT NOT NULL UNIQUE,
  language TEXT NOT NULL DEFAULT 'und',
  consent_status TEXT NOT NULL DEFAULT 'pending' CHECK (consent_status IN ('pending','accepted','refused','withdrawn')),
  consent_at TEXT,
  exposure_at TEXT,
  order_json TEXT NOT NULL,         -- ordre aléatoire des variantes pour ce participant
  created_at TEXT NOT NULL,
  UNIQUE (experiment_id, pseudonym)
);

CREATE TABLE IF NOT EXISTS play_event (
  id INTEGER PRIMARY KEY,
  participant_id INTEGER NOT NULL REFERENCES participant(id) ON DELETE CASCADE,
  variant_id INTEGER NOT NULL REFERENCES variant(id) ON DELETE CASCADE,
  at TEXT NOT NULL,
  voluntary INTEGER NOT NULL CHECK (voluntary IN (0,1)),   -- 0 = exposition imposée, 1 = réécoute volontaire
  completed INTEGER NOT NULL DEFAULT 0,
  skipped INTEGER NOT NULL DEFAULT 0,
  position_s REAL
);

CREATE TABLE IF NOT EXISTS human_rating (
  id INTEGER PRIMARY KEY,
  participant_id INTEGER NOT NULL REFERENCES participant(id) ON DELETE CASCADE,
  variant_id INTEGER NOT NULL REFERENCES variant(id) ON DELETE CASCADE,
  phase TEXT NOT NULL CHECK (phase IN ('first','delayed')),
  at TEXT NOT NULL,
  preference_rating INTEGER CHECK (preference_rating BETWEEN 1 AND 7),
  emotional_rating INTEGER CHECK (emotional_rating BETWEEN 1 AND 7),
  danceability_rating INTEGER CHECK (danceability_rating BETWEEN 1 AND 7),
  groove_rating INTEGER CHECK (groove_rating BETWEEN 1 AND 7),
  intelligibility_rating INTEGER CHECK (intelligibility_rating BETWEEN 1 AND 7),
  originality_rating INTEGER CHECK (originality_rating BETWEEN 1 AND 7),
  replay_intent INTEGER CHECK (replay_intent BETWEEN 1 AND 7),
  hook_recall TEXT,                 -- ce que le participant se rappelle du refrain (texte libre court)
  hook_recall_correct INTEGER CHECK (hook_recall_correct IN (0,1)),  -- codé ensuite par un humain
  UNIQUE (participant_id, variant_id, phase)
);

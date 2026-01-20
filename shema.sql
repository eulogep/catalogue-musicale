-- Activation des contraintes de clés étrangères (Obligatoire pour SQLite)
PRAGMA foreign_keys = ON;

-- ===================================================================
-- 1. Table Artiste
-- ===================================================================
CREATE TABLE IF NOT EXISTS Artiste (
                                       id INTEGER PRIMARY KEY AUTOINCREMENT,
                                       nom TEXT NOT NULL,
                                       biographie TEXT,
                                       followers INTEGER DEFAULT 0
);

-- ===================================================================
-- 1.1. Table Genre (NOUVEAU)
-- ===================================================================
CREATE TABLE IF NOT EXISTS Genre (
                                     id INTEGER PRIMARY KEY AUTOINCREMENT,
                                     nom TEXT NOT NULL UNIQUE
);

-- ===================================================================
-- 2. Table Album
-- ===================================================================
CREATE TABLE IF NOT EXISTS Album (
                                     id INTEGER PRIMARY KEY AUTOINCREMENT,
                                     titre TEXT NOT NULL,
                                     annee INTEGER,
                                     cover_path TEXT,
                                     id_artiste_fk INTEGER,
                                     FOREIGN KEY(id_artiste_fk) REFERENCES Artiste(id) ON DELETE CASCADE
);

-- ===================================================================
-- 3. Table Musique
-- ===================================================================
CREATE TABLE IF NOT EXISTS Musique (
                                       id INTEGER PRIMARY KEY AUTOINCREMENT,
                                       titre TEXT NOT NULL,
                                       duree_secondes INTEGER,
                                       -- genre TEXT, -- (Obsolète, remplacé par FK)
                                       imagePath TEXT,
                                       num_piste INTEGER,
                                       annee INTEGER,
                                       file_path TEXT UNIQUE NOT NULL,

    -- Clés étrangères
                                       id_album_fk INTEGER,
                                       id_artiste_fk INTEGER,
                                       id_genre_fk INTEGER, -- NOUVEAU
                                       play_count INTEGER DEFAULT 0,
                                       last_played TEXT,

                                       FOREIGN KEY(id_album_fk) REFERENCES Album(id) ON DELETE SET NULL,
                                       FOREIGN KEY(id_artiste_fk) REFERENCES Artiste(id) ON DELETE SET NULL,
                                       FOREIGN KEY(id_genre_fk) REFERENCES Genre(id) ON DELETE SET NULL
);

-- ===================================================================
-- 4. Table Paroles
-- ===================================================================
CREATE TABLE IF NOT EXISTS Paroles (
                                       id INTEGER PRIMARY KEY AUTOINCREMENT,
                                       langue TEXT,
                                       chemin_fichier_txt TEXT,
                                       id_musique_fk INTEGER UNIQUE,
                                       FOREIGN KEY(id_musique_fk) REFERENCES Musique(id) ON DELETE CASCADE
);

-- ===================================================================
-- 5. Table LigneParole
-- ===================================================================
CREATE TABLE IF NOT EXISTS LigneParole (
                                           id INTEGER PRIMARY KEY AUTOINCREMENT,
                                           timestamp_ms INTEGER,
                                           texte TEXT,
                                           
                                           id_paroles_fk INTEGER,
                                           id_suivante_fk INTEGER, -- NOUVEAU (Liste chainée)

                                           FOREIGN KEY(id_paroles_fk) REFERENCES Paroles(id) ON DELETE CASCADE,
                                           FOREIGN KEY(id_suivante_fk) REFERENCES LigneParole(id) ON DELETE SET NULL
);

-- ===================================================================
-- 6. Table Playlist
-- ===================================================================
CREATE TABLE IF NOT EXISTS Playlist (
                                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                                        nom TEXT NOT NULL UNIQUE,
                                        date_creation TEXT,
                                        nombre_pistes INTEGER DEFAULT 0,
                                        duree_totale INTEGER DEFAULT 0
);

-- ===================================================================
-- 7. Table MaillonPlaylist
-- ===================================================================
CREATE TABLE IF NOT EXISTS MaillonPlaylist (
                                               id INTEGER PRIMARY KEY AUTOINCREMENT,
                                               id_playlist_fk INTEGER,
                                               id_musique_fk INTEGER,
                                               position INTEGER NOT NULL,
                                               FOREIGN KEY(id_playlist_fk) REFERENCES Playlist(id) ON DELETE CASCADE,
                                               FOREIGN KEY(id_musique_fk) REFERENCES Musique(id) ON DELETE CASCADE
);
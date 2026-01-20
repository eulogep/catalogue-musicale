#include "database/db_manager.h"
#include <stdio.h>
#include <stdlib.h>

// Variable statique : accessible uniquement dans ce fichier (Singleton)
static sqlite3 *db_instance = NULL;

int db_init(const char *db_filename) {
  // 1. Ouverture de la connexion
  if (sqlite3_open(db_filename, &db_instance) != SQLITE_OK) {
    fprintf(stderr, "Erreur ouverture DB: %s\n", sqlite3_errmsg(db_instance));
    return -1;
  }

  // 2. Activation des clés étrangères (Indispensable pour SQLite !)
  // Sans ça, ON DELETE CASCADE ne marche pas.
  sqlite3_exec(db_instance, "PRAGMA foreign_keys = ON;", NULL, NULL, NULL);

  // 3. Script de création des tables (DDL)
  const char *sql_creation =
      // Table GENRE
      "CREATE TABLE IF NOT EXISTS Genre ("
      "   id INTEGER PRIMARY KEY AUTOINCREMENT,"
      "   nom TEXT NOT NULL UNIQUE"
      ");"

      // Table ARTISTE
      "CREATE TABLE IF NOT EXISTS Artiste ("
      "   id INTEGER PRIMARY KEY AUTOINCREMENT,"
      "   nom TEXT NOT NULL,"
      "   biographie TEXT"
      ");"

      // Table ALBUM (Manquait dans le code précédent, implicitement gérée ?)
      "CREATE TABLE IF NOT EXISTS Album ("
      "   id INTEGER PRIMARY KEY AUTOINCREMENT,"
      "   titre TEXT NOT NULL,"
      "   id_artiste_fk INTEGER,"
      "   cover_path TEXT,"
      "   FOREIGN KEY(id_artiste_fk) REFERENCES Artiste(id) ON DELETE SET NULL"
      ");"

      // Table MUSIQUE (Avec lien vers Artiste et Genre)
      "CREATE TABLE IF NOT EXISTS Musique ("
      "   id INTEGER PRIMARY KEY AUTOINCREMENT,"
      "   titre TEXT NOT NULL,"
      "   duree_secondes INTEGER DEFAULT 0,"
      "   imagePath TEXT,"
      "   file_path TEXT NOT NULL,"
      "   annee INTEGER DEFAULT 0,"
      "   id_artiste_fk INTEGER,"
      "   id_album_fk INTEGER,"
      "   id_genre_fk INTEGER,"
      "   play_count INTEGER DEFAULT 0,"
      "   last_played TEXT,"
      "   FOREIGN KEY(id_artiste_fk) REFERENCES Artiste(id) ON DELETE SET NULL,"
      "   FOREIGN KEY(id_genre_fk) REFERENCES Genre(id) ON DELETE SET NULL"
      ");"

      // Table PLAYLIST
      "CREATE TABLE IF NOT EXISTS Playlist ("
      "   id INTEGER PRIMARY KEY AUTOINCREMENT,"
      "   nom TEXT NOT NULL,"
      "   date_creation TEXT"
      ");"

      // Table de liaison (PLAYLIST <-> MUSIQUE)
      "CREATE TABLE IF NOT EXISTS MaillonPlaylist ("
      "   id_playlist_fk INTEGER,"
      "   id_musique_fk INTEGER,"
      "   position INTEGER,"
      "   PRIMARY KEY (id_playlist_fk, position),"
      "   FOREIGN KEY(id_playlist_fk) REFERENCES Playlist(id) ON DELETE "
      "CASCADE,"
      "   FOREIGN KEY(id_musique_fk) REFERENCES Musique(id) ON DELETE CASCADE"
      ");"

      // Table PAROLES (Meta)
      "CREATE TABLE IF NOT EXISTS Paroles ("
      "   id INTEGER PRIMARY KEY AUTOINCREMENT,"
      "   id_musique_fk INTEGER NOT NULL,"
      "   langue TEXT,"
      "   FOREIGN KEY(id_musique_fk) REFERENCES Musique(id) ON DELETE CASCADE"
      ");"

      // Table LIGNE_PAROLE (Contenu)
      "CREATE TABLE IF NOT EXISTS LigneParole ("
      "   id INTEGER PRIMARY KEY AUTOINCREMENT,"
      "   id_parole_fk INTEGER NOT NULL,"
      "   timestamp_start INTEGER,"
      "   timestamp_end INTEGER,"
      "   texte TEXT,"
      "   id_suivante_fk INTEGER,"
      "   FOREIGN KEY(id_parole_fk) REFERENCES Paroles(id) ON DELETE CASCADE"
      ");";

  // 4. Exécution du script de création
  char *error_msg = NULL;
  int rc = sqlite3_exec(db_instance, sql_creation, NULL, NULL, &error_msg);

  if (rc != SQLITE_OK) {
    fprintf(stderr, "Erreur SQL Création Tables: %s\n", error_msg);
    sqlite3_free(error_msg);
    db_close(); // On nettoie si ça plante
    return -1;
  }

  printf("[DB] Base de données initialisée avec succès.\n");
  return 0;
}

void db_close() {
  if (db_instance != NULL) {
    sqlite3_close(db_instance);
    db_instance = NULL;
    printf("[DB] Connexion fermée.\n");
  }
}

sqlite3 *db_get_connexion() { return db_instance; }
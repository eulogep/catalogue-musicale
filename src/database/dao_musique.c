#include "database/dao_musique.h"
#include "database/db_manager.h"
#include <sqlite3.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// Vérifie si une musique identique existe déjà (peu importe le fichier)
// Renvoie l'ID de la musique si elle existe, sinon 0
int musique_existe_deja(sqlite3 *db, const char *titre, int id_artiste,
                        int duree) {
  sqlite3_stmt *stmt;
  int id_trouve = 0;

  // On cherche une musique qui a les mêmes infos
  // On accepte une marge d'erreur de 1 ou 2 secondes pour la durée (encodage
  // parfois différent)
  const char *sql = "SELECT id FROM Musique WHERE titre = ? AND id_artiste_fk "
                    "= ? AND ABS(duree_secondes - ?) <= 2;";

  if (sqlite3_prepare_v2(db, sql, -1, &stmt, 0) == SQLITE_OK) {
    sqlite3_bind_text(stmt, 1, titre, -1, SQLITE_STATIC);
    sqlite3_bind_int(stmt, 2, id_artiste);
    sqlite3_bind_int(stmt, 3, duree);

    if (sqlite3_step(stmt) == SQLITE_ROW) {
      id_trouve = sqlite3_column_int(stmt, 0);
    }
  }
  sqlite3_finalize(stmt);
  return id_trouve;
}

// --- FONCTION INTERNE : GESTION ARTISTE ---
int get_or_create_artiste_id(sqlite3 *db, const char *nom_artiste) {
  sqlite3_stmt *stmt;
  int id_artiste = -1;

  // A. VÉRIFICATION DE L'EXISTANCE
  const char *sql_search = "SELECT id FROM Artiste WHERE nom = ?;";

  if (sqlite3_prepare_v2(db, sql_search, -1, &stmt, 0) != SQLITE_OK) {
    fprintf(stderr, "❌ [DEBUG] Erreur Prépa Recherche Artiste: %s\n",
            sqlite3_errmsg(db));
    return -1;
  }

  sqlite3_bind_text(stmt, 1, nom_artiste, -1, SQLITE_STATIC);

  if (sqlite3_step(stmt) == SQLITE_ROW) {
    id_artiste = sqlite3_column_int(stmt, 0);
  }
  sqlite3_finalize(stmt);

  if (id_artiste != -1)
    return id_artiste;

  // B. CRÉATION SI INEXISTANT
  const char *sql_insert = "INSERT INTO Artiste (nom) VALUES (?);";

  if (sqlite3_prepare_v2(db, sql_insert, -1, &stmt, 0) != SQLITE_OK) {
    fprintf(stderr, "❌ [DEBUG] Erreur Prépa Création Artiste: %s\n",
            sqlite3_errmsg(db));
    return -1;
  }

  sqlite3_bind_text(stmt, 1, nom_artiste, -1, SQLITE_STATIC);

  if (sqlite3_step(stmt) == SQLITE_DONE) {
    id_artiste = (int)sqlite3_last_insert_rowid(db);
    printf("➕ [BDD] Nouvel artiste créé : %s (ID: %d)\n", nom_artiste,
           id_artiste);
  } else {
    fprintf(stderr, "❌ [DEBUG] Échec insertion Artiste: %s\n",
            sqlite3_errmsg(db));
  }
  sqlite3_finalize(stmt);

  return id_artiste;
}

// --- HELPER COVER ---
#include <sys/stat.h>
static char *find_cover_in_directory(const char *music_path) {
  // 1. Isolate directory
  char *dir = strdup(music_path);
  char *last_slash = strrchr(dir, '/');
  if (last_slash)
    *last_slash = '\0';
  else {
    free(dir);
    return NULL;
  }

  // 2. Candidates
  const char *candidates[] = {"cover.jpg",  "Cover.jpg", "folder.jpg",
                              "Folder.jpg", "cover.png", "front.jpg"};
  char *found_path = NULL;

  for (int i = 0; i < 6; i++) {
    char full_path[1024];
    snprintf(full_path, 1024, "%s/%s", dir, candidates[i]);
    struct stat st;
    if (stat(full_path, &st) == 0) {
      found_path = strdup(full_path);
      break;
    }
  }
  free(dir);
  return found_path;
}

// --- FONCTION INTERNE : GESTION ALBUM ---
int get_or_create_album_id(sqlite3 *db, const char *nom_album, int id_artiste,
                           const char *cover_path_hint) {
  sqlite3_stmt *stmt;
  int id_album = -1;

  // A. VÉRIFICATION DE L'EXISTANCE
  const char *sql_search =
      "SELECT id FROM Album WHERE titre = ? AND id_artiste_fk = ?;";

  if (sqlite3_prepare_v2(db, sql_search, -1, &stmt, 0) != SQLITE_OK) {
    return -1;
  }

  sqlite3_bind_text(stmt, 1, nom_album, -1, SQLITE_STATIC);
  sqlite3_bind_int(stmt, 2, id_artiste);

  if (sqlite3_step(stmt) == SQLITE_ROW) {
    id_album = sqlite3_column_int(stmt, 0);
    // TODO: Update cover if NULL and hint provided?
  }
  sqlite3_finalize(stmt);

  if (id_album != -1)
    return id_album;

  // B. CREATE
  const char *sql_insert =
      "INSERT INTO Album (titre, id_artiste_fk, cover_path) VALUES (?, ?, ?);";
  if (sqlite3_prepare_v2(db, sql_insert, -1, &stmt, 0) != SQLITE_OK) {
    return -1;
  }

  sqlite3_bind_text(stmt, 1, nom_album, -1, SQLITE_STATIC);
  sqlite3_bind_int(stmt, 2, id_artiste);
  if (cover_path_hint)
    sqlite3_bind_text(stmt, 3, cover_path_hint, -1, SQLITE_STATIC);
  else
    sqlite3_bind_null(stmt, 3);

  if (sqlite3_step(stmt) == SQLITE_DONE) {
    id_album = (int)sqlite3_last_insert_rowid(db);
  }
  sqlite3_finalize(stmt);

  return id_album;
}

// --- FONCTION PRINCIPALE : AJOUT MUSIQUE ---
void dao_ajouter_musique(const char *titre, const char *artiste,
                         const char *album, const char *genre, int annee,
                         int duree, const char *chemin) {
  sqlite3 *db = db_get_connexion();
  if (!db)
    return;

  // 1. On gère l'artiste
  const char *artiste_safe =
      (artiste && strlen(artiste) > 0) ? artiste : "Artiste Inconnu";
  int id_artiste = get_or_create_artiste_id(db, artiste_safe);

  // 2. On gère l'album
  const char *album_safe =
      (album && strlen(album) > 0) ? album : "Album Inconnu";

  // Detection cover pour l'album
  char *cover_path = find_cover_in_directory(chemin);
  int id_album = get_or_create_album_id(db, album_safe, id_artiste, cover_path);
  if (cover_path)
    free(cover_path);

// 3. On gère le genre (NOUVEAU)
#include "../../include/database/dao_genre.h" // Include localement ou en haut
  const char *genre_safe =
      (genre && strlen(genre) > 0) ? genre : "Genre Inconnu";
  int id_genre = get_or_create_genre(db, genre_safe);

  // 4. On vérifie les doublons
  int id_existant = musique_existe_deja(db, titre, id_artiste, duree);

  if (id_existant != 0) {
    printf("⚠️ [BDD] Doublon détecté pour '%s'. Ignoré.\n", titre);
    return;
  }

  // 5. Insertion Musique
  const char *sql =
      "INSERT INTO Musique (titre, duree_secondes, file_path, id_artiste_fk, "
      "id_album_fk, id_genre_fk, annee) VALUES (?, ?, ?, ?, ?, ?, ?);";
  sqlite3_stmt *stmt;

  if (sqlite3_prepare_v2(db, sql, -1, &stmt, 0) == SQLITE_OK) {
    sqlite3_bind_text(stmt, 1, titre, -1, SQLITE_STATIC);
    sqlite3_bind_int(stmt, 2, duree);
    sqlite3_bind_text(stmt, 3, chemin, -1, SQLITE_STATIC);
    sqlite3_bind_int(stmt, 4, id_artiste);
    sqlite3_bind_int(stmt, 5, id_album);
    sqlite3_bind_int(stmt, 6, id_genre);
    sqlite3_bind_int(stmt, 7, annee);

    if (sqlite3_step(stmt) == SQLITE_DONE) {
      printf("✅ [BDD] Musique sauvegardée : %s (Album: %s, Genre: %s)\n",
             titre, album_safe, genre_safe);
    } else {
      fprintf(stderr, "❌ Erreur insertion : %s\n", sqlite3_errmsg(db));
    }
    sqlite3_finalize(stmt);
  }
}

// --- FONCTION LISTER ALBUMS ---
void dao_lister_albums(MusiqueCallback callback, void *user_data) {
  sqlite3 *db = db_get_connexion();
  if (!db)
    return;

  // On récupère Album + Artiste correspondant
  const char *sql =
      "SELECT AL.id, AL.titre, AR.nom, 0, '' " // 0 et '' car on n'a pas
                                               // durée/chemin ici
      "FROM Album AL "
      "LEFT JOIN Artiste AR ON AL.id_artiste_fk = AR.id "
      "ORDER BY AL.titre ASC;";

  sqlite3_stmt *stmt;
  if (sqlite3_prepare_v2(db, sql, -1, &stmt, 0) != SQLITE_OK)
    return;

  while (sqlite3_step(stmt) == SQLITE_ROW) {
    int id = sqlite3_column_int(stmt, 0);
    const char *titre = (const char *)sqlite3_column_text(stmt, 1);
    const char *artiste = (const char *)sqlite3_column_text(stmt, 2);

    // On réutilise le callback générique (Titre = Nom Album, Artiste = Nom
    // Artiste)
    if (callback)
      callback(id, titre, artiste, 0, NULL, user_data);
  }
  sqlite3_finalize(stmt);
}

// --- FONCTION LECTURE ---
void dao_lister_tout() {
  sqlite3 *db = db_get_connexion();
  if (!db)
    return;

  const char *sql = "SELECT id, titre, id_artiste_fk FROM Musique";
  sqlite3_stmt *stmt;

  printf("\n🔍 --- ÉTAT DE LA BASE DE DONNÉES ---\n");
  if (sqlite3_prepare_v2(db, sql, -1, &stmt, 0) == SQLITE_OK) {
    int count = 0;
    while (sqlite3_step(stmt) == SQLITE_ROW) {
      count++;
      printf("📌 ID: %d | Titre: %s | Artiste_FK: %d\n",
             sqlite3_column_int(stmt, 0), sqlite3_column_text(stmt, 1),
             sqlite3_column_int(stmt, 2));
    }
    if (count == 0)
      printf("⚠️ La table Musique est VIDE.\n");
  } else {
    printf("❌ Erreur lecture: %s\n", sqlite3_errmsg(db));
  }
  printf("------------------------------------\n");
  sqlite3_finalize(stmt);
}

// --- FONCTION POUR L'INTERFACE (UI) ---
void dao_loop_musiques(MusiqueCallback callback, void *user_data) {
  sqlite3 *db = db_get_connexion();
  if (!db)
    return;

  // Requête avec JOIN pour récupérer le nom de l'artiste
  // On utilise LEFT JOIN pour avoir la musique même si l'artiste a été supprimé
  // (cas rare)
  const char *sql =
      "SELECT M.id, M.titre, A.nom, M.duree_secondes, M.file_path "
      "FROM Musique M "
      "LEFT JOIN Artiste A ON M.id_artiste_fk = A.id "
      "ORDER BY M.id DESC;"; // Les plus récentes en haut

  sqlite3_stmt *stmt;

  if (sqlite3_prepare_v2(db, sql, -1, &stmt, 0) != SQLITE_OK) {
    fprintf(stderr, "❌ [ERREUR SQL] Préparation Loop: %s\n",
            sqlite3_errmsg(db));
    return;
  }

  while (sqlite3_step(stmt) == SQLITE_ROW) {
    int id = sqlite3_column_int(stmt, 0);
    const char *titre = (const char *)sqlite3_column_text(stmt, 1);
    const char *artiste = (const char *)sqlite3_column_text(stmt, 2);
    int duree = sqlite3_column_int(stmt, 3);
    const char *chemin = (const char *)sqlite3_column_text(stmt, 4);

    // C'est ici qu'on envoie les données à l'interface !
    if (callback) {
      callback(id, titre, artiste, duree, chemin, user_data);
    }
  }

  sqlite3_finalize(stmt);
}

// --- STATISTIQUES ---

void dao_increment_play_count(int id_musique) {
  sqlite3 *db = db_get_connexion();
  if (!db)
    return;

  // Update play count and last played timestamp
  const char *sql = "UPDATE Musique SET play_count = play_count + 1, "
                    "last_played = datetime('now', 'localtime') WHERE id = ?;";

  sqlite3_stmt *stmt;
  if (sqlite3_prepare_v2(db, sql, -1, &stmt, 0) == SQLITE_OK) {
    sqlite3_bind_int(stmt, 1, id_musique);
    if (sqlite3_step(stmt) != SQLITE_DONE) {
      fprintf(stderr, "❌ Erreur update stats: %s\n", sqlite3_errmsg(db));
    }
    sqlite3_finalize(stmt);
  }
}

int dao_get_play_count(int id_musique) {
  sqlite3 *db = db_get_connexion();
  if (!db)
    return 0;

  const char *sql = "SELECT play_count FROM Musique WHERE id = ?;";
  int count = 0;

  sqlite3_stmt *stmt;
  if (sqlite3_prepare_v2(db, sql, -1, &stmt, 0) == SQLITE_OK) {
    sqlite3_bind_int(stmt, 1, id_musique);
    if (sqlite3_step(stmt) == SQLITE_ROW) {
      count = sqlite3_column_int(stmt, 0);
    }
    sqlite3_finalize(stmt);
  }
  return count;
}

void dao_increment_play_count_by_path(const char *path) {
  sqlite3 *db = db_get_connexion();
  if (!db || !path)
    return;

  // Update play count and last played timestamp based on file path
  const char *sql =
      "UPDATE Musique SET play_count = play_count + 1, last_played = "
      "datetime('now', 'localtime') WHERE file_path = ?;";

  sqlite3_stmt *stmt;
  if (sqlite3_prepare_v2(db, sql, -1, &stmt, 0) == SQLITE_OK) {
    sqlite3_bind_text(stmt, 1, path, -1, SQLITE_STATIC);

    if (sqlite3_step(stmt) != SQLITE_DONE) {
      fprintf(stderr, "❌ Erreur update stats by path: %s\n",
              sqlite3_errmsg(db));
    } else {
      // Debug
      // printf("📊 [STATS] Play count incremented for: %s\n", path);
    }
    sqlite3_finalize(stmt);
  }
}

static void dao_fetch_musiques_generic(const char *sql,
                                       MusiqueCallback callback,
                                       void *user_data, int limit) {
  sqlite3 *db = db_get_connexion();
  if (!db)
    return;

  sqlite3_stmt *stmt;
  if (sqlite3_prepare_v2(db, sql, -1, &stmt, 0) == SQLITE_OK) {
    if (limit > 0)
      sqlite3_bind_int(stmt, 1, limit);

    while (sqlite3_step(stmt) == SQLITE_ROW) {
      int id = sqlite3_column_int(stmt, 0);
      const char *titre = (const char *)sqlite3_column_text(stmt, 1);
      const char *artiste = (const char *)sqlite3_column_text(stmt, 2);
      int duree = sqlite3_column_int(stmt, 3);
      const char *chemin = (const char *)sqlite3_column_text(stmt, 4);

      if (callback)
        callback(id, titre, artiste, duree, chemin, user_data);
    }
    sqlite3_finalize(stmt);
  } else {
    fprintf(stderr, "❌ Erreur fetch stats: %s\n", sqlite3_errmsg(db));
  }
}

void dao_get_top_tracks(MusiqueCallback callback, void *user_data, int limit) {
  const char *sql = "SELECT M.id, M.titre, A.nom, M.duree_secondes, "
                    "M.file_path, M.play_count "
                    "FROM Musique M "
                    "LEFT JOIN Artiste A ON M.id_artiste_fk = A.id "
                    "ORDER BY M.play_count DESC LIMIT ?;";
  dao_fetch_musiques_generic(sql, callback, user_data, limit);
}

void dao_get_recent_tracks(MusiqueCallback callback, void *user_data,
                           int limit) {
  const char *sql =
      "SELECT M.id, M.titre, A.nom, M.duree_secondes, M.file_path "
      "FROM Musique M "
      "LEFT JOIN Artiste A ON M.id_artiste_fk = A.id "
      "WHERE M.last_played IS NOT NULL "
      "ORDER BY M.last_played DESC LIMIT ?;";
  dao_fetch_musiques_generic(sql, callback, user_data, limit);
}

int dao_get_total_play_time() {
  // TODO: Could be sum of duration * play_count ?? Or just tracked explicitly?
  // For now, let's sum duration for all tracks (Library duration)
  sqlite3 *db = db_get_connexion();
  if (!db)
    return 0;

  const char *sql = "SELECT SUM(duree_secondes) FROM Musique;";
  sqlite3_stmt *stmt;
  int total = 0;

  if (sqlite3_prepare_v2(db, sql, -1, &stmt, 0) == SQLITE_OK) {
    if (sqlite3_step(stmt) == SQLITE_ROW) {
      total = sqlite3_column_int(stmt, 0);
    }
    sqlite3_finalize(stmt);
  }
  return total;
}

// Récupérer le chemin de la cover d'une musique via son album
// Retourne une chaine allouée par strdup, à libérer avec free() ou g_free()
char *dao_get_album_cover(int id_musique) {
  sqlite3 *db = db_get_connexion();
  if (!db)
    return NULL;

  // Jointure Musique -> Album pour choper cover_path
  const char *sql = "SELECT A.cover_path FROM Musique M "
                    "JOIN Album A ON M.id_album_fk = A.id "
                    "WHERE M.id = ?;";

  sqlite3_stmt *stmt;
  char *path = NULL;

  if (sqlite3_prepare_v2(db, sql, -1, &stmt, 0) == SQLITE_OK) {
    sqlite3_bind_int(stmt, 1, id_musique);

    if (sqlite3_step(stmt) == SQLITE_ROW) {
      const char *res = (const char *)sqlite3_column_text(stmt, 0);
      if (res) {
        path = strdup(res);
      }
    }
    sqlite3_finalize(stmt);
  }
  return path;
}

// Pochette de l'album d'un fichier (NULL si inconnue). A libérer avec free().
char *dao_get_album_cover_by_path(const char *path) {
  sqlite3 *db = db_get_connexion();
  if (!db || !path)
    return NULL;

  const char *sql = "SELECT A.cover_path FROM Musique M "
                    "JOIN Album A ON M.id_album_fk = A.id "
                    "WHERE M.file_path = ?;";
  sqlite3_stmt *stmt;
  char *cover = NULL;
  if (sqlite3_prepare_v2(db, sql, -1, &stmt, 0) == SQLITE_OK) {
    sqlite3_bind_text(stmt, 1, path, -1, SQLITE_STATIC);
    if (sqlite3_step(stmt) == SQLITE_ROW) {
      const char *res = (const char *)sqlite3_column_text(stmt, 0);
      if (res)
        cover = strdup(res);
    }
    sqlite3_finalize(stmt);
  }
  return cover;
}

// Nom de l'artiste d'un fichier (NULL si inconnu). A libérer avec free().
char *dao_get_artist_by_path(const char *path) {
  sqlite3 *db = db_get_connexion();
  if (!db || !path)
    return NULL;

  const char *sql = "SELECT A.nom FROM Musique M "
                    "JOIN Artiste A ON M.id_artiste_fk = A.id "
                    "WHERE M.file_path = ?;";
  sqlite3_stmt *stmt;
  char *nom = NULL;
  if (sqlite3_prepare_v2(db, sql, -1, &stmt, 0) == SQLITE_OK) {
    sqlite3_bind_text(stmt, 1, path, -1, SQLITE_STATIC);
    if (sqlite3_step(stmt) == SQLITE_ROW) {
      const char *res = (const char *)sqlite3_column_text(stmt, 0);
      if (res)
        nom = strdup(res);
    }
    sqlite3_finalize(stmt);
  }
  return nom;
}

// Compte les lignes d'une table connue (Musique, Album, Artiste, Playlist).
int dao_count(const char *table) {
  static const char *allowed[] = {"Musique", "Album", "Artiste", "Playlist"};
  sqlite3 *db = db_get_connexion();
  if (!db || !table)
    return 0;
  const char *sql = NULL;
  for (size_t i = 0; i < sizeof(allowed) / sizeof(allowed[0]); i++) {
    if (strcmp(table, allowed[i]) == 0)
      sql = allowed[i];
  }
  if (!sql)
    return 0; // table non autorisée : pas de SQL dynamique arbitraire

  char query[64];
  snprintf(query, sizeof(query), "SELECT COUNT(*) FROM %s;", sql);
  sqlite3_stmt *stmt;
  int n = 0;
  if (sqlite3_prepare_v2(db, query, -1, &stmt, 0) == SQLITE_OK) {
    if (sqlite3_step(stmt) == SQLITE_ROW)
      n = sqlite3_column_int(stmt, 0);
    sqlite3_finalize(stmt);
  }
  return n;
}

// --- RECHERCHE & FILTRES ---

void dao_search_musiques(const char *keyword, int genre_filter_id,
                         MusiqueCallback callback, void *user_data) {
  sqlite3 *db = db_get_connexion();
  if (!db)
    return;

  // Construction dynamique de la requête
  char sql[2048];
  const char *base_sql =
      "SELECT M.id, M.titre, A.nom, M.duree_secondes, M.file_path "
      "FROM Musique M "
      "LEFT JOIN Artiste A ON M.id_artiste_fk = A.id "
      "LEFT JOIN Album AL ON M.id_album_fk = AL.id "
      "WHERE (M.titre LIKE ? OR A.nom LIKE ? OR AL.titre LIKE ?)";

  if (genre_filter_id > 0) {
    snprintf(sql, sizeof(sql),
             "%s AND M.id_genre_fk = %d ORDER BY M.titre ASC;", base_sql,
             genre_filter_id);
  } else {
    snprintf(sql, sizeof(sql), "%s ORDER BY M.titre ASC;", base_sql);
  }

  sqlite3_stmt *stmt;
  if (sqlite3_prepare_v2(db, sql, -1, &stmt, 0) == SQLITE_OK) {
    char pattern[256];
    if (keyword)
      snprintf(pattern, sizeof(pattern), "%%%s%%", keyword);
    else
      snprintf(pattern, sizeof(pattern), "%%");

    sqlite3_bind_text(stmt, 1, pattern, -1, SQLITE_TRANSIENT);
    sqlite3_bind_text(stmt, 2, pattern, -1, SQLITE_TRANSIENT);
    sqlite3_bind_text(stmt, 3, pattern, -1, SQLITE_TRANSIENT);

    while (sqlite3_step(stmt) == SQLITE_ROW) {
      int id = sqlite3_column_int(stmt, 0);
      const char *titre = (const char *)sqlite3_column_text(stmt, 1);
      const char *artiste = (const char *)sqlite3_column_text(stmt, 2);
      int duree = sqlite3_column_int(stmt, 3);
      const char *chemin = (const char *)sqlite3_column_text(stmt, 4);

      if (callback)
        callback(id, titre, artiste, duree, chemin, user_data);
    }
    sqlite3_finalize(stmt);
  } else {
    fprintf(stderr, "❌ Erreur search: %s\n", sqlite3_errmsg(db));
  }
}

void dao_lister_artistes(MusiqueCallback callback, void *user_data) {
  sqlite3 *db = db_get_connexion();
  if (!db)
    return;

  const char *sql = "SELECT id, nom FROM Artiste ORDER BY nom ASC;";
  sqlite3_stmt *stmt;

  if (sqlite3_prepare_v2(db, sql, -1, &stmt, 0) == SQLITE_OK) {
    while (sqlite3_step(stmt) == SQLITE_ROW) {
      int id = sqlite3_column_int(stmt, 0);
      const char *nom = (const char *)sqlite3_column_text(stmt, 1);

      // On utilise le callback générique, avec Titre=Nom Artiste
      if (callback)
        callback(id, nom, "Artiste", 0, NULL, user_data);
    }
    sqlite3_finalize(stmt);
  }
}

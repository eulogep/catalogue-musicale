#include <stdio.h>
#include <string.h>
#include <sqlite3.h>
#include "../../include/database/db_manager.h"
#include "../../include/database/dao_playlist.h"

int dao_creer_playlist(const char* nom) {
    sqlite3* db = db_get_connexion();
    if (!db) return -1;

    // 1. On prépare la requête
    const char* sql = "INSERT INTO Playlist (nom, date_creation) VALUES (?, datetime('now'));";
    sqlite3_stmt* stmt;

    if (sqlite3_prepare_v2(db, sql, -1, &stmt, 0) != SQLITE_OK) {
        fprintf(stderr, "❌ [BDD] Erreur prépa playlist: %s\n", sqlite3_errmsg(db));
        return -1;
    }

    // 2. On remplit les ?
    sqlite3_bind_text(stmt, 1, nom, -1, SQLITE_STATIC);

    // 3. On exécute
    int id = -1;
    if (sqlite3_step(stmt) == SQLITE_DONE) {
        id = (int)sqlite3_last_insert_rowid(db);
        printf("✅ [BDD] Playlist '%s' créée (ID: %d)\n", nom, id);
    } else {
        fprintf(stderr, "❌ [BDD] Erreur création playlist (Doublon ?): %s\n", sqlite3_errmsg(db));
    }

    sqlite3_finalize(stmt);
    return id;
}

void dao_ajouter_musique_playlist(int id_playlist, int id_musique) {
    sqlite3* db = db_get_connexion();
    if (!db) return;

    // On calcule la position (pour mettre à la fin)
    // Astuce SQL : On prend MAX(position) + 1. 
    // Pour simplifier ici, on met 0 ou on laisse la base gérer si on avait un AUTOINC, 
    // mais notre schéma demande 'position'. On va mettre 0 pour l'instant (ordre d'ajout).
    
    const char* sql = "INSERT INTO MaillonPlaylist (id_playlist_fk, id_musique_fk, position) VALUES (?, ?, 0);";
    sqlite3_stmt* stmt;

    if (sqlite3_prepare_v2(db, sql, -1, &stmt, 0) != SQLITE_OK) return;

    sqlite3_bind_int(stmt, 1, id_playlist);
    sqlite3_bind_int(stmt, 2, id_musique);

    if (sqlite3_step(stmt) == SQLITE_DONE) {
        printf("🔗 [BDD] Musique %d ajoutée à Playlist %d\n", id_musique, id_playlist);
    } // else erreur silencieuse (déjà dedans ?)

    sqlite3_finalize(stmt);
}

void dao_lister_playlists(PlaylistCallback callback, void* user_data) {
    sqlite3* db = db_get_connexion();
    if (!db) return;

    const char* sql = "SELECT id, nom FROM Playlist ORDER BY id DESC;";
    sqlite3_stmt* stmt;

    if (sqlite3_prepare_v2(db, sql, -1, &stmt, 0) == SQLITE_OK) {
        while (sqlite3_step(stmt) == SQLITE_ROW) {
            int id = sqlite3_column_int(stmt, 0);
            const char* nom = (const char*)sqlite3_column_text(stmt, 1);
            if (callback) callback(id, nom, user_data);
        }
        sqlite3_finalize(stmt);
    }
}

void dao_lister_musiques_playlist(int id_playlist, MusiqueCallback callback, void* user_data) {
    sqlite3* db = db_get_connexion();
    if (!db) return;

    // Jointure : MaillonPlaylist -> Musique -> Artiste
    const char* sql = 
        "SELECT M.id, M.titre, A.nom, M.duree_secondes, M.file_path "
        "FROM MaillonPlaylist MP "
        "JOIN Musique M ON MP.id_musique_fk = M.id "
        "LEFT JOIN Artiste A ON M.id_artiste_fk = A.id "
        "WHERE MP.id_playlist_fk = ? "
        "ORDER BY MP.position ASC;";

    sqlite3_stmt* stmt;
    if (sqlite3_prepare_v2(db, sql, -1, &stmt, 0) == SQLITE_OK) {
        sqlite3_bind_int(stmt, 1, id_playlist);

        while (sqlite3_step(stmt) == SQLITE_ROW) {
            int id = sqlite3_column_int(stmt, 0);
            const char* titre = (const char*)sqlite3_column_text(stmt, 1);
            const char* artiste = (const char*)sqlite3_column_text(stmt, 2);
            int duree = sqlite3_column_int(stmt, 3);
            const char* chemin = (const char*)sqlite3_column_text(stmt, 4);

            if (callback) callback(id, titre, artiste, duree, chemin, user_data);
        }
        sqlite3_finalize(stmt);
    } else {
        fprintf(stderr, "❌ [BDD] Erreur lecture playlist items: %s\n", sqlite3_errmsg(db));
    }
}

#include <stdio.h>
#include <string.h>
#include <sqlite3.h>
#include "../../include/database/dao_genre.h"

int get_or_create_genre(sqlite3* db, const char* nom_genre) {
    if (!nom_genre || strlen(nom_genre) == 0) return -1; // Genre nul -> pas d'ID

    sqlite3_stmt* stmt;
    int id_genre = -1;

    // A. Recherche
    const char* sql_search = "SELECT id FROM Genre WHERE nom = ?;";
    if (sqlite3_prepare_v2(db, sql_search, -1, &stmt, 0) == SQLITE_OK) {
        sqlite3_bind_text(stmt, 1, nom_genre, -1, SQLITE_STATIC);
        if (sqlite3_step(stmt) == SQLITE_ROW) {
            id_genre = sqlite3_column_int(stmt, 0);
        }
        sqlite3_finalize(stmt);
    }
    
    if (id_genre != -1) return id_genre;

    // B. Création
    const char* sql_insert = "INSERT INTO Genre (nom) VALUES (?);";
    if (sqlite3_prepare_v2(db, sql_insert, -1, &stmt, 0) == SQLITE_OK) {
        sqlite3_bind_text(stmt, 1, nom_genre, -1, SQLITE_STATIC);
        if (sqlite3_step(stmt) == SQLITE_DONE) {
            id_genre = (int)sqlite3_last_insert_rowid(db);
        }
        sqlite3_finalize(stmt);
    }

    return id_genre;
}

void dao_lister_genres(GenreCallback callback, void* user_data) {
    sqlite3* db = db_get_connexion();
    if (!db) return;

    const char* sql = "SELECT id, nom FROM Genre ORDER BY nom ASC;";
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

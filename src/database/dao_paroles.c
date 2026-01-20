#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <sqlite3.h>
#include "../../include/database/dao_paroles.h"

int dao_ajouter_paroles(int id_musique, const char* lang, const char* chemin_fichier) {
    sqlite3* db = db_get_connexion();
    if (!db) return -1;

    const char* sql = "INSERT INTO Paroles (langue, chemin_fichier_txt, id_musique_fk) VALUES (?, ?, ?);";
    sqlite3_stmt* stmt;
    int id_paroles = -1;

    if (sqlite3_prepare_v2(db, sql, -1, &stmt, 0) == SQLITE_OK) {
        sqlite3_bind_text(stmt, 1, lang, -1, SQLITE_STATIC);
        sqlite3_bind_text(stmt, 2, chemin_fichier, -1, SQLITE_STATIC);
        sqlite3_bind_int(stmt, 3, id_musique);

        if (sqlite3_step(stmt) == SQLITE_DONE) {
            id_paroles = (int)sqlite3_last_insert_rowid(db);
        }
        sqlite3_finalize(stmt);
    }
    return id_paroles;
}

int dao_ajouter_ligne_parole(int id_paroles, int timestamp_ms, const char* texte, int id_precedente) {
    sqlite3* db = db_get_connexion();
    if (!db) return -1;

    // 1. Insérer la nouvelle ligne
    const char* sql = "INSERT INTO LigneParole (timestamp_ms, texte, id_paroles_fk) VALUES (?, ?, ?);";
    sqlite3_stmt* stmt;
    int id_nouvelle = -1;

    if (sqlite3_prepare_v2(db, sql, -1, &stmt, 0) == SQLITE_OK) {
        sqlite3_bind_int(stmt, 1, timestamp_ms);
        sqlite3_bind_text(stmt, 2, texte, -1, SQLITE_STATIC);
        sqlite3_bind_int(stmt, 3, id_paroles);

        if (sqlite3_step(stmt) == SQLITE_DONE) {
            id_nouvelle = (int)sqlite3_last_insert_rowid(db);
        }
        sqlite3_finalize(stmt);
    }

    // 2. Mettre à jour la précédente pour pointer vers nous (Liste chainée)
    if (id_nouvelle != -1 && id_precedente != -1) {
        const char* sql_update = "UPDATE LigneParole SET id_suivante_fk = ? WHERE id = ?;";
        if (sqlite3_prepare_v2(db, sql_update, -1, &stmt, 0) == SQLITE_OK) {
            sqlite3_bind_int(stmt, 1, id_nouvelle);
            sqlite3_bind_int(stmt, 2, id_precedente);
            sqlite3_step(stmt);
            sqlite3_finalize(stmt);
        }
    }

    return id_nouvelle;
}

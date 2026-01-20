// src/database/dao_artiste.c
#include "database/dao_artiste.h"
#include <stdio.h>
#include <string.h>

int dao_artiste_create(sqlite3* db, Artiste* a) {
    const char* sql = "INSERT INTO Artiste (nom, biographie) VALUES (?, ?);";
    sqlite3_stmt* stmt;

    // Préparation (Sécurité ANSSI contre injections)
    if (sqlite3_prepare_v2(db, sql, -1, &stmt, NULL) != SQLITE_OK) {
        fprintf(stderr, "[DAO] Erreur Prepare: %s\n", sqlite3_errmsg(db));
        return -1;
    }

    // Binding
    sqlite3_bind_text(stmt, 1, a->nom, -1, SQLITE_STATIC);

    if (strlen(a->biographie) > 0) {
        sqlite3_bind_text(stmt, 2, a->biographie, -1, SQLITE_STATIC);
    } else {
        sqlite3_bind_null(stmt, 2);
    }

    // Exécution
    int rc = sqlite3_step(stmt);
    if (rc == SQLITE_DONE) {
        a->id = (int)sqlite3_last_insert_rowid(db);
    }

    sqlite3_finalize(stmt); // Indispensable pour éviter les fuites mémoire
    return (rc == SQLITE_DONE) ? 0 : -1;
}
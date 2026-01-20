#include "app_context.h"
#include <stdlib.h>
#include <string.h>

void app_context_init(AppContext* ctx, sqlite3* db, GtkApplication* app) {
    if (!ctx) return;

    // Infrastructure
    ctx->db = db;
    ctx->app = app;

    // État Données
    //ctx->liste_musiques = NULL;
    ctx->nombre_musiques = 0;

    // État Lecteur
   // ctx->musique_en_cours = NULL; // Rien ne joue au début
    ctx->est_en_lecture = 0;

    // Filtres
    ctx->filtre_recherche[0] = '\0';
}

void app_context_free(AppContext* ctx) {
    if (!ctx) return;

    // 1. Libérer le cache des musiques
    /*if (ctx->liste_musiques != NULL) {
        for (int i = 0; i < ctx->nombre_musiques; i++) {
            musique_free(ctx->liste_musiques[i]); // On libère chaque musique
        }
        free(ctx->liste_musiques); // On libère le tableau lui-même
        ctx->liste_musiques = NULL;
    }*/

    // 2. Note sur la DB et l'App :
    // On ne ferme PAS la DB ici, car c'est le main() ou db_manager qui s'en occupe.
    // On ne free PAS ctx->app, c'est GTK qui gère.

    // 3. Reset des compteurs
    ctx->nombre_musiques = 0;
}
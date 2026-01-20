// src/services/artiste_service.c
#include "services/artiste_service.h"
#include "database/dao_artiste.h"
#include "models/artiste.h"
#include <string.h>

// Codes de retour pour l'UI
#define SERVICE_OK 1
#define SERVICE_ERR_INVALID_DATA 0
#define SERVICE_ERR_DB -1

int service_creer_artiste(AppContext* ctx, const char* nom, const char* bio) {
    // --- RÈGLE MÉTIER 1 : Validation ---
    if (!nom || strlen(nom) == 0) {
        return SERVICE_ERR_INVALID_DATA; // Le nom ne peut pas être vide
    }

    // --- RÈGLE MÉTIER 2 : Création de l'entité ---
    Artiste* a = artiste_new(nom);
    if (!a) return SERVICE_ERR_DB;

    if (bio) {
        strncpy(a->biographie, bio, 1023);
        a->biographie[1023] = '\0';
    }

    // --- RÈGLE MÉTIER 3 : Persistance ---
    int result = dao_artiste_create(ctx->db, a);

    // Nettoyage (l'objet a été sauvegardé, on n'en a plus besoin en RAM ici)
    artiste_free(a);

    return (result == 0) ? SERVICE_OK : SERVICE_ERR_DB;
}
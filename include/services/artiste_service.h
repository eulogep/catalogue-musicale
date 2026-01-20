#ifndef ARTISTE_SERVICE_H
#define ARTISTE_SERVICE_H

#include "app_context.h"
#include "models/artiste.h"

// Codes de retour pour savoir ce qui s'est passé
#define ARTISTE_SERVICE_OK 1
#define ARTISTE_SERVICE_ERR_INVALID 0   // Données invalides (ex: nom vide)
#define ARTISTE_SERVICE_ERR_DB -1       // Erreur technique BDD

/**
 * @brief Crée un nouvel artiste après validation des règles métier.
 * @param ctx Le contexte de l'application (pour accéder à la DB).
 * @param nom Nom de l'artiste (Obligatoire).
 * @param bio Biographie (Optionnel, peut être NULL).
 * @return 1 si succès, 0 si validation échouée, -1 si erreur BDD.
 */
// Ce doit être le même nom que dans le fichier .c !
int service_creer_artiste(AppContext* ctx, const char* nom, const char* bio);

/**
 * @brief Récupère un artiste par son ID.
 * @return Pointeur vers l'artiste ou NULL si non trouvé.
 * @note L'appelant doit libérer la mémoire avec artiste_free().
 */
Artiste* service_get_artiste(AppContext* ctx, int id);

// Tu pourras ajouter plus tard : service_supprimer_artiste, service_rechercher_artiste...

#endif // ARTISTE_SERVICE_H
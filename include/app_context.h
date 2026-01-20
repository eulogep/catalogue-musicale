#ifndef APP_CONTEXT_H
#define APP_CONTEXT_H

#include <gtk/gtk.h>
#include <sqlite3.h>
#include "models/musique.h"

/**
 * @brief Structure contenant l'ÉTAT GLOBAL de l'application.
 * Elle est passée en paramètre à presque toutes les fonctions (callbacks, services).
 */
typedef struct {
    // --- 1. INFRASTRUCTURE ---
    sqlite3* db;              // La connexion ouverte vers la BDD (Vital !)
    GtkApplication* app;      // Pointeur vers l'objet GTK principal

    // --- 2. ÉTAT DES DONNÉES (CACHE) ---
    // Pour éviter de refaire des SELECT SQL à chaque clic, on garde la liste en mémoire.
    //Musique* liste_musiques; // Tableau dynamique de musiques affichées
    int nombre_musiques;      // Nombre d'éléments dans le tableau

    // --- 3. ÉTAT DU LECTEUR (PLAYER) ---
    //Musique* musique_en_cours; // Ce qui est joué actuellement
    int est_en_lecture;        // 1 = Play, 0 = Pause

    // --- 4. NAVIGATION ---
    // Exemple : stocker l'ID de la playlist ouverte, ou un filtre de recherche
    char filtre_recherche[256];

} AppContext;

/**
 * @brief Initialise le contexte avec des valeurs par défaut (NULL, 0).
 */
void app_context_init(AppContext* ctx, sqlite3* db, GtkApplication* app);

/**
 * @brief Nettoie proprement la mémoire (libère le cache de musiques).
 */
void app_context_free(AppContext* ctx);

#endif // APP_CONTEXT_H
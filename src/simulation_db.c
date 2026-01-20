#include <stdio.h>
#include "../include/database/database.h"

void db_sauvegarder_musique(Musique *m) {
    printf("[SIMULATION BDD] Sauvegarde de : %s (Artiste: %s)\n", m->titre, m->artiste);
    printf("   -> Ajouté à la table 'musiques'\n");
}

// --- AJOUTS OBLIGATOIRES POUR LE MAIN ---

// Simule la connexion (on renvoie NULL car c'est une simulation)
void *db_get_connexion() {
    return NULL;
}

// Simule le démarrage de la BDD
int db_init() {
    printf("🔌 [SIMULATION] Base de données initialisée.\n");
    return 1; // 1 = Succès
}

// Simule la fermeture
void db_close() {
    printf("🔌 [SIMULATION] Base de données fermée.\n");
}
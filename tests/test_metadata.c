#include <stdio.h>
#include "../include/models/musique.h" // On va chercher la structure
#include "../include/metadata.h"       // On va chercher les fonctions

int main(int argc, char *argv[]) {
    // Vérification : L'utilisateur a-t-il donné un fichier ?
    if (argc < 2) {
        printf("Usage: %s <chemin_du_fichier_audio>\n", argv[0]);
        return 1;
    }

    Musique m;
    printf("🔍 Analyse du fichier : %s\n", argv[1]);

    // 1. Appel de ta fonction (Le Cerveau)
    extraire_metadonnees(argv[1], &m);

    // 2. Appel de ta fonction d'affichage (Le Rapport)
    afficher_infos_musique(&m);

    return 0;
}
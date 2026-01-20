#include <stdio.h>
#include "../include/files.h"

int main(int argc, char *argv[]) {
    // On vérifie que l'utilisateur a bien mis un dossier en argument
    if (argc < 2) {
        printf("Usage: %s <dossier>\n", argv[0]);
        return 1;
    }

    printf("--- Début du scan ---\n");
    
    // On lance la fonction
    scanner_dossier(argv[1]);

    printf("--- Fin du scan ---\n");
    return 0;
}
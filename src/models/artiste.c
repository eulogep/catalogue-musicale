// src/models/artiste.c
#include "models/artiste.h"
#include <stdlib.h>
#include <string.h>

Artiste* artiste_new(const char* nom) {
    Artiste* a = malloc(sizeof(Artiste));
    if (!a) return NULL;
    memset(a, 0, sizeof(Artiste)); // Sécurité : tout à 0

    if (nom) {
        strncpy(a->nom, nom, 255);
        a->nom[255] = '\0'; // Toujours forcer la fin de chaîne
    }
    return a;
}

void artiste_free(Artiste* a) {
    if (a) free(a);
}
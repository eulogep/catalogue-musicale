#ifndef METADATA_H
#define METADATA_H

#include "models/musique.h" // Important pour connaître la structure Musique

// Prototypes (La liste des fonctions disponibles)
void extraire_metadonnees(const char *chemin, Musique *m);

// C'EST CETTE LIGNE QUI MANQUAIT :
void afficher_infos_musique(const Musique *m);

#endif
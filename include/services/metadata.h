#ifndef METADATA_H
#define METADATA_H

#include "../models/musique.h"

// Extrait les métadonnées d'un fichier audio (MP3, WAV, FLAC, OGG)
// Remplit la structure Musique passée en pointeur.
void extraire_metadonnees(const char *chemin, Musique *m);

void afficher_infos_musique(const Musique *m);

#endif

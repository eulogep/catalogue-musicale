#ifndef DATABASE_H
#define DATABASE_H

#include "../models/musique.h" // On a besoin de connaître la structure Musique

// Le Contrat : Ta camarade devra coder cette fonction.
// Toi, tu l'appelles juste.
void db_sauvegarder_musique(Musique *m);

#endif
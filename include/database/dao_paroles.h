#ifndef DAO_PAROLES_H
#define DAO_PAROLES_H

#include <sqlite3.h>
#include "db_manager.h"

// Ajoute les métadonnées globales des paroles pour une musique
int dao_ajouter_paroles(int id_musique, const char* lang, const char* chemin_fichier);

// Ajoute une ligne de parole (avec timestamp)
// Retourne l'ID de la ligne créée
int dao_ajouter_ligne_parole(int id_paroles, int timestamp_ms, const char* texte, int id_precedente);

#endif

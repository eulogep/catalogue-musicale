#ifndef DAO_GENRE_H
#define DAO_GENRE_H

#include <sqlite3.h>
#include "db_manager.h"

// Récupère l'ID d'un genre, le crée s'il n'existe pas.
int get_or_create_genre(sqlite3* db, const char* nom_genre);

// Liste tous les genres (pour le ComboBox)
// Callback format: void cb(int id, const char* nom, void* user_data)
typedef void (*GenreCallback)(int id, const char* nom, void* user_data);
void dao_lister_genres(GenreCallback callback, void* user_data);

#endif

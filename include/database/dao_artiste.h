#ifndef DAO_ARTISTE_H
#define DAO_ARTISTE_H

#include <sqlite3.h>
#include "models/artiste.h"

int dao_artiste_create(sqlite3* db, Artiste* a);

#endif
#ifndef DB_MANAGER_H
#define DB_MANAGER_H

#include <sqlite3.h>

/**
 * @brief Initialise la connexion à la base de données.
 * Crée le fichier et les tables si nécessaire.
 * @param db_filename Chemin vers le fichier .db (ex: "data/music.db")
 * @return 0 si succès, -1 si erreur.
 */
int db_init(const char* db_filename);

/**
 * @brief Ferme proprement la connexion.
 */
void db_close();

/**
 * @brief Récupère l'instance unique de la connexion.
 * @return Pointeur vers la connexion SQLite ouverte.
 */
sqlite3* db_get_connexion();

#endif // DB_MANAGER_H
#ifndef DAO_PLAYLIST_H
#define DAO_PLAYLIST_H

#include "dao_musique.h" // Pour MusiqueCallback

// Crée une nouvelle playlist. Retourne l'ID de la playlist créée, ou -1 si erreur.
int dao_creer_playlist(const char* nom);

// Ajoute une musique à une playlist.
void dao_ajouter_musique_playlist(int id_playlist, int id_musique);

// Récupère toutes les playlists. 
// callback(id, nom, user_data)
typedef void (*PlaylistCallback)(int id, const char* nom, void* user_data);
void dao_lister_playlists(PlaylistCallback callback, void* user_data);

// Récupère les musiques d'une playlist
void dao_lister_musiques_playlist(int id_playlist, MusiqueCallback callback, void* user_data);

#endif

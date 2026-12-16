#ifndef DAO_MUSIQUE_H
#define DAO_MUSIQUE_H

// Définition du "type" de fonction qu'on va appeler pour chaque ligne
// (ID, Titre, Artiste, Durée, Données perso)
typedef void (*MusiqueCallback)(int id, const char *titre, const char *artiste,
                                int duree, const char *chemin, void *user_data);

// Ajoute une musique (avec gestion automatique artiste/album/genre)
void dao_ajouter_musique(const char *titre, const char *artiste,
                         const char *album, const char *genre, int annee,
                         int duree, const char *chemin);

// Nouvelle fonction pour récupérer la liste
void dao_loop_musiques(MusiqueCallback callback, void *user_data);

// Récupère tous les albums
void dao_lister_albums(MusiqueCallback callback, void *user_data);

// Fonction de debug (tu l'as déjà)
void dao_lister_tout();

// Statisques
void dao_increment_play_count(int id_musique);
void dao_increment_play_count_by_path(const char *path);
int dao_get_play_count(int id_musique);

void dao_get_top_tracks(MusiqueCallback callback, void *user_data, int limit);
void dao_get_recent_tracks(MusiqueCallback callback, void *user_data,
                           int limit);
int dao_get_total_play_time();

// Album Artwork
char *dao_get_album_cover(int id_musique);
char *dao_get_album_cover_by_path(const char *path);
char *dao_get_artist_by_path(const char *path);
int dao_count(const char *table);

// Recherche & Filtres
void dao_search_musiques(const char *keyword, int genre_filter_id,
                         MusiqueCallback callback, void *user_data);
void dao_lister_artistes(MusiqueCallback callback, void *user_data);

#endif
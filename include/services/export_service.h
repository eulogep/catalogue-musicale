#ifndef EXPORT_SERVICE_H
#define EXPORT_SERVICE_H

// Exporte une playlist au format M3U
// Retourne 0 si succès, -1 si erreur
int export_playlist_m3u(int playlist_id, const char *filepath);

#endif

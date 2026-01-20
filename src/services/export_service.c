#include "services/export_service.h"
#include "database/dao_musique.h"
#include "database/dao_playlist.h"
#include <stdio.h>
#include <stdlib.h>

// Helper callback to write lines to file
static void write_m3u_entry(int id, const char *titre, const char *artiste,
                            int duree, const char *chemin, void *user_data) {
  FILE *f = (FILE *)user_data;
  if (f) {
    // EXTINF:seconds,Artist - Title
    fprintf(f, "#EXTINF:%d,%s - %s\n", duree, artiste ? artiste : "Unknown",
            titre ? titre : "Unknown");
    fprintf(f, "%s\n", chemin);
  }
}

int export_playlist_m3u(int playlist_id, const char *filepath) {
  FILE *f = fopen(filepath, "w");
  if (!f) {
    perror("Error opening file for export");
    return -1;
  }

  // M3U Header
  fprintf(f, "#EXTM3U\n");

  // Iterate over playlist tracks and write them
  dao_lister_musiques_playlist(playlist_id, write_m3u_entry, f);

  fclose(f);
  printf("✅ Playlist exported to: %s\n", filepath);
  return 0;
}

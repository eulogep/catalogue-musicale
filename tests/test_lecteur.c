/* Tests du lecteur : validation des chemins et cycle de vie du processus mpg123.
 * Sortie non nulle = échec. */
#include "../include/audio/lecteur.h"
#include <dirent.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

static int echecs = 0;
#define VERIFIER(cond, msg)                                                    \
  do {                                                                         \
    if (cond) {                                                                \
      printf("OK   %s\n", msg);                                                \
    } else {                                                                   \
      printf("ECHEC %s\n", msg);                                               \
      echecs++;                                                                \
    }                                                                          \
  } while (0)

/* Cherche la FIFO créée par le lecteur dans base/rose-XXXXXX/player.fifo */
static int trouver_fifo(const char *base, char *out, size_t n) {
  DIR *d = opendir(base);
  if (!d)
    return 0;
  struct dirent *e;
  int trouve = 0;
  while ((e = readdir(d)) != NULL) {
    if (strncmp(e->d_name, "rose-", 5) == 0) {
      snprintf(out, n, "%s/%s", base, e->d_name);
      trouve = 1;
      break;
    }
  }
  closedir(d);
  return trouve;
}

int main(void) {
  /* 1. Validation des chemins */
  VERIFIER(lecteur_chemin_valide("/musique/Artiste/titre.mp3"), "chemin normal accepté");
  VERIFIER(lecteur_chemin_valide("/musique/Café – été.flac"), "chemin UTF-8 accepté");
  VERIFIER(!lecteur_chemin_valide(NULL), "NULL refusé");
  VERIFIER(!lecteur_chemin_valide(""), "chemin vide refusé");
  VERIFIER(!lecteur_chemin_valide("/a.mp3\nstop"), "saut de ligne refusé (injection)");
  VERIFIER(!lecteur_chemin_valide("/a.mp3\rquit"), "retour chariot refusé");
  VERIFIER(!lecteur_chemin_valide("/a\x7f.mp3"), "DEL refusé");
  char long_chemin[1000];
  memset(long_chemin, 'a', sizeof(long_chemin) - 1);
  long_chemin[sizeof(long_chemin) - 1] = '\0';
  VERIFIER(!lecteur_chemin_valide(long_chemin), "chemin > 900 octets refusé");

  /* 2. FIFO privée (répertoire 0700, FIFO 0600), sans dépendre de mpg123 */
  char base[] = "/tmp/rose-test-XXXXXX";
  if (mkdtemp(base) == NULL) {
    perror("mkdtemp");
    return 1;
  }
  setenv("XDG_RUNTIME_DIR", base, 1);
  lecteur_init();
  char dir[256];
  int trouve = trouver_fifo(base, dir, sizeof(dir));
  VERIFIER(trouve, "répertoire privé rose-XXXXXX créé");
  if (trouve) {
    struct stat st;
    VERIFIER(stat(dir, &st) == 0 && (st.st_mode & 0777) == 0700, "répertoire en 0700");
    char fifo[300];
    snprintf(fifo, sizeof(fifo), "%s/player.fifo", dir);
    /* mpg123 peut recréer la FIFO avec son propre mode : on exige seulement
       qu'elle ne soit pas inscriptible par le groupe ni les autres (le
       répertoire 0700 bloque de toute façon l'accès). */
    VERIFIER(stat(fifo, &st) == 0 && S_ISFIFO(st.st_mode) && (st.st_mode & 022) == 0,
             "FIFO non inscriptible par groupe/autres");
  }
  /* 3. Processus mpg123 réel (seulement si ROSE_TEST_MPG123=1, ex. en CI) */
  if (getenv("ROSE_TEST_MPG123") != NULL) {
    VERIFIER(lecteur_actif(), "mpg123 démarré et FIFO ouverte");
    lecteur_jouer("/chemin/inexistant\nquit");
    VERIFIER(lecteur_actif(), "chemin piégé refusé, lecteur toujours actif");
  }
  lecteur_cleanup();
  VERIFIER(!lecteur_actif(), "lecteur arrêté après nettoyage");
  VERIFIER(!trouver_fifo(base, dir, sizeof(dir)), "FIFO et répertoire supprimés au nettoyage");
  rmdir(base);

  printf("%d échec(s)\n", echecs);
  return echecs == 0 ? 0 : 1;
}

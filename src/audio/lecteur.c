#include "../../include/audio/lecteur.h"
#include <errno.h>
#include <fcntl.h>
#include <math.h>
#include <mpg123.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

// FIFO privée : répertoire 0700 créé par mkdtemp, FIFO 0600 (plus de chemin fixe partagé)
static char fifo_dir[64] = "";
static char fifo_path[96] = "";

// --- VARIABLES GLOBALES (AUDIO STATE) ---
static char **queue_chemins = NULL;
static int queue_size = 0;
static int queue_index = -1;
static bool shuffle_mode = false;
static bool is_paused = false;

// State
static int fifo_fd = -1;
static int current_position = 0; // in seconds
static int current_duration = 0; // in seconds
static int current_volume = 100; // 0-100
static char current_title[256] = "No track loaded";
static pid_t player_pid = -1;

// --- INTERNAL HELPERS ---

bool lecteur_chemin_valide(const char *chemin) {
  // Refuse les chemins vides, trop longs ou contenant des caractères de
  // contrôle : un saut de ligne injecterait une commande dans le protocole
  // texte de mpg123 (« load <chemin>\n »).
  if (chemin == NULL || chemin[0] == '\0')
    return false;
  size_t len = strlen(chemin);
  if (len > 900)
    return false;
  for (size_t i = 0; i < len; i++) {
    unsigned char c = (unsigned char)chemin[i];
    if (c < 0x20 || c == 0x7f)
      return false;
  }
  return true;
}

static void stop_player_process(void) {
  if (fifo_fd != -1) {
    // Arrêt propre : commande « quit » du mode remote de mpg123
    dprintf(fifo_fd, "quit\n");
    close(fifo_fd);
    fifo_fd = -1;
  }
  if (player_pid > 0) {
    // On ne termine que NOTRE processus mpg123, pas ceux des autres programmes.
    // Attente bornée : quit/SIGTERM pendant 1 s, puis SIGKILL.
    int termine = 0;
    for (int essai = 0; essai < 20 && !termine; essai++) {
      if (essai == 10)
        kill(player_pid, SIGTERM);
      if (waitpid(player_pid, NULL, WNOHANG) == player_pid)
        termine = 1;
      else
        usleep(50000);
    }
    if (!termine) {
      kill(player_pid, SIGKILL);
      waitpid(player_pid, NULL, 0);
    }
    player_pid = -1;
  }
}

static void send_cmd(const char *cmd) {
  if (fifo_fd != -1) {
    // mpg123 remote commands end with newline
    dprintf(fifo_fd, "%s\n", cmd);
    // printf("DEBUG: Sent command '%s'\n", cmd);
  }
}

// Start the mpg123 process in background reading from FIFO
static void start_player_process() {
  // Check if FIFO exists, create if not
  if (fifo_path[0] == '\0') {
    const char *base = getenv("XDG_RUNTIME_DIR");
    if (base == NULL || base[0] != '/' || strlen(base) > 40)
      base = "/tmp";
    snprintf(fifo_dir, sizeof(fifo_dir), "%s/rose-XXXXXX", base);
    if (mkdtemp(fifo_dir) == NULL) { // crée le répertoire en 0700
      perror("mkdtemp");
      fifo_dir[0] = '\0';
      return;
    }
    snprintf(fifo_path, sizeof(fifo_path), "%s/player.fifo", fifo_dir);
    if (mkfifo(fifo_path, 0600) != 0) {
      perror("mkfifo");
      rmdir(fifo_dir);
      fifo_dir[0] = '\0';
      fifo_path[0] = '\0';
      return;
    }
  }

  // Un seul processus mpg123 appartenant à Rose : on arrête le précédent.

  // Kill previous instance if any
  stop_player_process();

  // Launch mpg123 in Remote mode reading from FIFO
  // -R: Remote mode
  // --fifo: Path to fifo
  // --keep-open: Don't terminate when file ends (keep remote active) (Not
  // standard in all versions, checking manually handled by queue) Actually -R
  // reads from stdin usually, but --fifo specifies path.
  // fork/exec sans shell : aucun risque d'injection, PID connu.
  pid_t pid = fork();
  if (pid < 0) {
    perror("fork");
    return;
  }
  if (pid == 0) {
    int devnull = open("/dev/null", O_RDWR);
    if (devnull >= 0) {
      dup2(devnull, STDIN_FILENO);
      dup2(devnull, STDOUT_FILENO);
      dup2(devnull, STDERR_FILENO);
      if (devnull > STDERR_FILENO)
        close(devnull);
    }
    // Module de sortie optionnel (ex. « dummy » pour les tests sans carte son,
    // « pulse », « coreaudio »). Seuls les caractères [a-z0-9] sont acceptés.
    const char *sortie = getenv("ROSE_MPG123_OUTPUT");
    bool sortie_ok = sortie != NULL && sortie[0] != '\0' && strlen(sortie) < 32;
    for (const char *c = sortie; sortie_ok && *c; c++)
      if (!((*c >= 'a' && *c <= 'z') || (*c >= '0' && *c <= '9')))
        sortie_ok = false;
    if (sortie_ok)
      execlp("mpg123", "mpg123", "-o", sortie, "-R", "--fifo", fifo_path, (char *)NULL);
    else
      execlp("mpg123", "mpg123", "-R", "--fifo", fifo_path, (char *)NULL);
    _exit(127);
  }
  player_pid = pid;

  // Open FIFO for writing
  // We open in non-blocking mode first to not hang if mpg123 failed
  // mpg123 doit avoir ouvert la FIFO en lecture : on réessaie jusqu'à ~2 s.
  fifo_fd = open(fifo_path, O_WRONLY | O_NONBLOCK);
  for (int essai = 0; fifo_fd == -1 && essai < 20; essai++) {
    usleep(100000);
    fifo_fd = open(fifo_path, O_WRONLY | O_NONBLOCK);
  }

  if (fifo_fd != -1) {
    // Set flags back to blocking usually safer so we don't lose commands?
    // Actually DPRINTF might handle it.
    // Let's ensure volume is set
    char vol_cmd[32];
    snprintf(vol_cmd, 32, "volume %d", current_volume);
    send_cmd(vol_cmd);
  } else {
    perror("Failed to open FIFO");
  }
}

// Helper to get file duration using mpg123 strictly for metadata
static int get_file_duration(const char *filepath) {
  mpg123_handle *temp_mh = mpg123_new(NULL, NULL);
  if (!temp_mh)
    return 0;

  if (mpg123_open(temp_mh, filepath) != MPG123_OK) {
    mpg123_delete(temp_mh);
    return 0;
  }

  off_t length = mpg123_length(temp_mh);
  long rate;
  int channels, encoding;
  mpg123_getformat(temp_mh, &rate, &channels, &encoding);

  int duration = (rate > 0) ? (int)(length / rate) : 0;

  mpg123_close(temp_mh);
  mpg123_delete(temp_mh);
  return duration;
}

bool lecteur_actif(void) { return fifo_fd != -1 && player_pid > 0; }

void lecteur_init() {
  mpg123_init();
  start_player_process();
}

void lecteur_cleanup() {
  stop_player_process();
  if (fifo_path[0] != '\0') {
    unlink(fifo_path);
    rmdir(fifo_dir);
    fifo_path[0] = '\0';
    fifo_dir[0] = '\0';
  }
  mpg123_exit();
}

// --- CONTROLS ---

static void jouer_interne() {
  if (queue_index < 0 || queue_index >= queue_size)
    return;

  const char *chemin = queue_chemins[queue_index];
  if (!lecteur_chemin_valide(chemin)) {
    fprintf(stderr, "[LECTEUR] Chemin refusé (caractères de contrôle ou trop long)\n");
    return;
  }

  // Update info
  const char *basename = strrchr(chemin, '/');
  snprintf(current_title, 256, "%s", basename ? basename + 1 : chemin);
  current_duration = get_file_duration(chemin);
  current_position = 0;

  // Send LOAD command
  char cmd[1024];
  snprintf(cmd, 1024, "load %s", chemin);
  send_cmd(cmd);

  printf("🎵 [LECTEUR] Play %d/%d : %s\n", queue_index + 1, queue_size, chemin);
  is_paused = false;
}

void lecteur_jouer(const char *chemin_fichier) {
  // Reset queue
  if (queue_chemins) {
    for (int i = 0; i < queue_size; i++)
      free(queue_chemins[i]);
    free(queue_chemins);
  }
  queue_chemins = malloc(sizeof(char *) * 1);
  queue_chemins[0] = strdup(chemin_fichier);
  queue_size = 1;
  queue_index = 0;

  // Ensure player is running
  if (fifo_fd == -1)
    start_player_process();

  jouer_interne();
}

void lecteur_charger_file(const char **chemins, int count) {
  if (!chemins || count <= 0)
    return;

  // send_cmd("stop"); // Stop current

  if (queue_chemins) {
    for (int i = 0; i < queue_size; i++)
      free(queue_chemins[i]);
    free(queue_chemins);
  }

  queue_size = count;
  queue_chemins = malloc(sizeof(char *) * count);
  for (int i = 0; i < count; i++) {
    queue_chemins[i] = strdup(chemins[i]);
  }

  queue_index = 0;
  if (fifo_fd == -1)
    start_player_process();

  jouer_interne();
}

void lecteur_pause() {
  if (fifo_fd == -1)
    return;

  send_cmd("pause");
  is_paused = !is_paused;

  if (is_paused)
    printf("⏸️ [LECTEUR] Pause\n");
  else
    printf("⏯️ [LECTEUR] Resume\n");
}

void lecteur_stop() {
  send_cmd("stop");
  queue_index = -1;
  is_paused = false;
  current_position = 0;
  snprintf(current_title, 256, "Stopped");
}

void lecteur_control_next() {
  if (queue_size == 0)
    return;

  if (shuffle_mode) {
    queue_index = rand() % queue_size;
  } else {
    queue_index++;
    if (queue_index >= queue_size)
      queue_index = 0;
  }
  jouer_interne();
}

void lecteur_control_prev() {
  if (queue_size == 0)
    return;

  if (queue_index > 0)
    queue_index--;
  else
    queue_index = queue_size - 1;

  jouer_interne();
}

void lecteur_set_shuffle(bool active) {
  shuffle_mode = active;
  printf("🔀 [LECTEUR] Shuffle : %s\n", active ? "ON" : "OFF");
}

void lecteur_play_index(int index) {
  if (queue_size == 0 || index < 0 || index >= queue_size)
    return;
  queue_index = index;
  jouer_interne();
}

// --- STATE & EQ ---

int lecteur_get_position() { return current_position; }
int lecteur_get_duration() { return current_duration; }

void lecteur_seek(int seconds) {
  if (seconds < 0)
    seconds = 0;
  if (seconds > current_duration)
    seconds = current_duration;

  // Jump is relative or absolute? jump +/- <val> or jump <frame>.
  // Remote 'jump' usually frames. 'seek' is sample.
  // Actually simpler: "jump <frame>" or "jump +<frame>".
  // We need frame count. Frame is roughly 26ms.
  // Better: "seek <sample>". Sample rate 44100.
  // Let's try sending "jump 0" then seeking forward?
  // Easier: Just restart track at position?
  // mpg123 remote command `jump <frame>`

  // Approximation: 38.28 frames per second (for 44.1kHz MP3)
  long frame = (long)(seconds * 38.2811);
  char cmd[64];
  snprintf(cmd, 64, "jump %ld", frame);
  send_cmd(cmd);

  current_position = seconds;
}

void lecteur_set_volume(int percent) {
  if (percent < 0)
    percent = 0;
  if (percent > 100)
    percent = 100;
  current_volume = percent;

  // mpg123 remote volume is 0-100
  char cmd[32];
  snprintf(cmd, 32, "volume %d", percent);
  send_cmd(cmd);
}

int lecteur_get_volume() { return current_volume; }
const char *lecteur_get_current_title() { return current_title; }

// Called by UI timer to increment tick
void lecteur_update_position() {
  if (!is_paused && queue_index >= 0 && current_position < current_duration) {
    // Checking real position from mpg123 stdout would need a reader thread.
    // We will simulate it for now as before.
    current_position++;
  }
}

const char *lecteur_get_current_path() {
  if (queue_index >= 0 && queue_index < queue_size && queue_chemins) {
    return queue_chemins[queue_index];
  }
  return NULL;
}

// Equalizer
// band_idx: 0 to 9 (UI) -> Mapped to 32 bands
// value: 0.5 to 3.0? Remote 'eq <channel> <band> <val>'
// channel: 1 (left), 2 (right), 3 (both) -> We use board defaults (probably 32
// sliders) wait, remote 'eq' command sets a factor. We'll map 10 bands to the
// 32 available in mpg123. 32 bands are ISO standard. Simple mapping: Band 0
// (UI) -> Bands 0-2 (MPG) Band 1 -> 3-5
// ...
void lecteur_set_eq(int band_idx, double value) {
  // mpg123 eq: eq <band> <val>
  // band is 0..31
  // value is factor (1.0 = normal, 0 = silence, >1 boost)

  // We cover 32 bands with 10 sliders.
  int start_band = band_idx * 3;
  int end_band = start_band + 3;
  if (end_band > 32)
    end_band = 32;

  char cmd[64];
  for (int i = start_band; i < end_band; i++) {
    snprintf(cmd, 64, "eq %d %.2f", i, value);
    send_cmd(cmd);
  }
}

#ifndef LECTEUR_H
#define LECTEUR_H

#include <stdbool.h>

void lecteur_init();
void lecteur_jouer(const char *chemin_fichier);
void lecteur_pause(); // Bascule Pause/Resume
void lecteur_stop();

// Nouvelles fonctions de contrôle
void lecteur_charger_file(const char **chemins, int count);
void lecteur_control_next();
void lecteur_control_prev();
void lecteur_set_shuffle(bool active);
void lecteur_play_index(int index);

// New functions for progress bar and volume control
int lecteur_get_position();              // Get current position in seconds
int lecteur_get_duration();              // Get total duration in seconds
void lecteur_seek(int seconds);          // Seek to position in seconds
void lecteur_set_volume(int percent);    // Set volume 0-100
int lecteur_get_volume();                // Get current volume
const char *lecteur_get_current_title(); // Get current track title
const char *lecteur_get_current_path();  // Get current track path
void lecteur_update_position(); // Increment position (called by UI timer)

// Equalizer
// band_idx: 0-9
// value: 0.0 (silent) to 2.0 (boost), default 1.0
void lecteur_set_eq(int band_idx, double value);
void lecteur_cleanup(); // Nettoyage FIFO

// Vrai si le chemin peut être transmis à mpg123 sans risque d'injection
bool lecteur_chemin_valide(const char *chemin);
// Vrai si le processus mpg123 de Rose tourne et que la FIFO est ouverte
bool lecteur_actif(void);

#endif

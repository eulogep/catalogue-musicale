#include "../include/app_context.h"
#include "../include/audio/lecteur.h"
#include "../include/database/dao_playlist.h" // On inclut pour tester
#include "../include/database/db_manager.h" // <--- Important : On inclut le gestionnaire BDD
#include "../include/gui/window.h"
#include <gtk/gtk.h>
#include <stdio.h>

// Prototype manuel pour pouvoir appeler la fonction
void dao_lister_tout();

// Fonction qui se lance quand l'app démarre
static void on_activate(GtkApplication *app, gpointer user_data) {
  printf("🖥️ [GUI] Ouverture de la fenêtre principale...\n");

  // On lance la fenêtre
  window_create(app);
}

int main(int argc, char **argv) {

  // --- 1. INITIALISATION DE LA VRAIE BASE DE DONNÉES ---
  // On crée (ou ouvre) le fichier music.db
  printf("🔌 [BDD] Connexion à la base de données...\n");

  // db_init renvoie 0 si tout va bien (selon le code de ta camarade)
  if (db_init("music.db") != 0) {
    fprintf(
        stderr,
        "❌ Erreur critique : Impossible d'initialiser la base de données.\n");
    return -1; // On arrête tout si pas de BDD
  }

  // --- 2. LANCEMENT DE L'INTERFACE GTK ---
  GtkApplication *app;
  int status;

  app = gtk_application_new("org.cameroun.music", G_APPLICATION_FLAGS_NONE);
  g_signal_connect(app, "activate", G_CALLBACK(on_activate), NULL);

  // Cette fonction BLOQUE le programme tant que la fenêtre est ouverte
  status = g_application_run(G_APPLICATION(app), argc, argv);

  // --- 3. NETTOYAGE À LA FERMETURE ---
  g_object_unref(app);

  // On nettoie le lecteur (FIFO, process)
  lecteur_cleanup();

  // On ferme la connexion SQL proprement
  db_close();

  printf("👋 Fin du programme.\n");
  return status;
}
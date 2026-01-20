#include "app_context.h"
#include "audio/lecteur.h"
#include "database/dao_musique.h"
#include "database/dao_playlist.h"
#include "files.h"
#include "services/export_service.h"
#include <gtk/gtk.h>

// --- VARIABLES GLOBALES (Locales à ce fichier) ---
static GtkWidget *liste_details_ui = NULL;
static int current_playlist_id = -1;

// --- CALLBACKS ---

// Callback pour ajouter une ligne dans la liste des détails
static void ajouter_ligne_details_ui(int id, const char *titre,
                                     const char *artiste, int duree,
                                     const char *chemin, void *user_data) {
  if (!liste_details_ui)
    return;

  GtkWidget *row_box = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 10);
  GtkWidget *icon = gtk_image_new_from_icon_name("audio-x-generic");

  char texte_complet[256];
  snprintf(texte_complet, 256, "<b>%s</b>\n<small>%s</small>", titre, artiste);
  GtkWidget *label = gtk_label_new(NULL);
  gtk_label_set_markup(GTK_LABEL(label), texte_complet);
  gtk_widget_set_hexpand(label, TRUE);
  gtk_widget_set_halign(label, GTK_ALIGN_START);

  GtkWidget *lbl_duree = gtk_label_new(NULL);
  char duree_txt[32];
  snprintf(duree_txt, 32, "%d:%02d", duree / 60, duree % 60);
  gtk_label_set_text(GTK_LABEL(lbl_duree), duree_txt);

  gtk_box_append(GTK_BOX(row_box), icon);
  gtk_box_append(GTK_BOX(row_box), label);
  gtk_box_append(GTK_BOX(row_box), lbl_duree);

  // Stockage du chemin pour lecture
  g_object_set_data_full(G_OBJECT(row_box), "file_path", g_strdup(chemin),
                         g_free);

  gtk_list_box_append(GTK_LIST_BOX(liste_details_ui), row_box);
}

// Rafraichir la liste
static void rafraichir_details() {
  if (!liste_details_ui || current_playlist_id == -1)
    return;

  // Vider
  GtkWidget *child = gtk_widget_get_first_child(liste_details_ui);
  while (child != NULL) {
    GtkWidget *next = gtk_widget_get_next_sibling(child);
    gtk_list_box_remove(GTK_LIST_BOX(liste_details_ui), child);
    child = next;
  }

  // Remplir
  dao_lister_musiques_playlist(current_playlist_id, ajouter_ligne_details_ui,
                               NULL);
}

// Helper : Récupérer tous les chemins de la liste UI
// Retourne un tableau de strings (à free)
static char **get_playlist_paths(int *count) {
  if (!liste_details_ui) {
    *count = 0;
    return NULL;
  }

  // Compter les items
  int n = 0;
  GtkWidget *child = gtk_widget_get_first_child(liste_details_ui);
  while (child != NULL) {
    n++;
    child = gtk_widget_get_next_sibling(child);
  }

  if (n == 0) {
    *count = 0;
    return NULL;
  }

  char **paths = malloc(sizeof(char *) * n);

  child = gtk_widget_get_first_child(liste_details_ui);
  int i = 0;
  while (child != NULL) {
    const char *p = g_object_get_data(G_OBJECT(child), "file_path");
    // Attention: p appartient au widget, on doit le dupliquer si on veut le
    // garder longtemps Mais lecteur_charger_file va le dupliquer lui-même.
    // strdup juste pour être safe ici si besoin, ou direct const char* si l'API
    // le permettait. lecteur_charger_file prend const char**, donc c'est bon.
    paths[i] = (char *)p; // Cast simple car on ne modifie pas
    child = gtk_widget_get_next_sibling(child);
    i++;
  }

  *count = n;
  return paths;
}

// Callback clic sur une musique de la playlist
static void on_row_activated(GtkListBox *box, GtkListBoxRow *row,
                             gpointer user_data) {
  // 1. Charger toute la playlist dans le lecteur
  int count = 0;
  char **paths = get_playlist_paths(&count);

  if (count > 0 && paths != NULL) {
    // Attention : lecteur_charger_file lance la lecture à 0 par défaut.
    // On va devoir modifier ça ou juste charger et jump.
    // Modif: lecteur_charger_file lance index 0.
    // On veut l'index cliqué.
    int index_clicked = gtk_list_box_row_get_index(row);

    lecteur_charger_file((const char **)paths, count);
    lecteur_set_shuffle(false); // Mode normal
    lecteur_play_index(index_clicked);

    free(paths);
  }
}

// Callback "Shuffle"
static void on_shuffle_clicked(GtkWidget *btn, gpointer user_data) {
  int count = 0;
  char **paths = get_playlist_paths(&count);

  if (count > 0 && paths != NULL) {
    lecteur_charger_file((const char **)paths, count);
    lecteur_set_shuffle(true);
    lecteur_control_next(); // Lance un titre hasard
    free(paths);

    g_print("🔀 Lecture aléatoire activée !\n");
  }
}

// --- AJOUT DE MUSIQUE (Dialog) ---

// Callback quand on clique sur une musique dans le dialog d'ajout
static void on_music_to_add_activated(GtkListBox *box, GtkListBoxRow *row,
                                      GtkDialog *dialog) {
  GtkWidget *child = gtk_list_box_row_get_child(row);
  // On a stocké l'ID dans le row_box
  int id_musique =
      GPOINTER_TO_INT(g_object_get_data(G_OBJECT(child), "music_id"));

  if (id_musique > 0 && current_playlist_id != -1) {
    dao_ajouter_musique_playlist(current_playlist_id, id_musique);
    rafraichir_details();
    gtk_window_destroy(GTK_WINDOW(dialog));
  }
}

// Helper pour remplir la liste du dialog
static void ajouter_ligne_dialog(int id, const char *titre, const char *artiste,
                                 int duree, const char *chemin,
                                 void *user_data) {
  GtkWidget *list_box = GTK_WIDGET(user_data);
  GtkWidget *row_box = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 10);

  char texte[256];
  snprintf(texte, 256, "%s - %s", titre, artiste);
  GtkWidget *label = gtk_label_new(texte);
  gtk_widget_set_halign(label, GTK_ALIGN_START);

  gtk_box_append(GTK_BOX(row_box), label);

  g_object_set_data(G_OBJECT(row_box), "music_id", GINT_TO_POINTER(id));
  gtk_list_box_append(GTK_LIST_BOX(list_box), row_box);
}

static void on_add_clicked(GtkWidget *btn, gpointer user_data) {
  GtkWindow *parent = GTK_WINDOW(gtk_widget_get_root(btn));
  GtkWidget *dialog = gtk_window_new();
  gtk_window_set_title(GTK_WINDOW(dialog), "Ajouter une musique");
  gtk_window_set_modal(GTK_WINDOW(dialog), TRUE);
  gtk_window_set_transient_for(GTK_WINDOW(dialog), parent);
  gtk_window_set_default_size(GTK_WINDOW(dialog), 400, 500);

  GtkWidget *box = gtk_box_new(GTK_ORIENTATION_VERTICAL, 10);
  GtkWidget *scrolled = gtk_scrolled_window_new();
  gtk_widget_set_vexpand(scrolled, TRUE);

  GtkWidget *list = gtk_list_box_new();
  gtk_scrolled_window_set_child(GTK_SCROLLED_WINDOW(scrolled), list);

  // Remplir avec TOUTES les musiques (pour choisir)
  dao_loop_musiques(ajouter_ligne_dialog, list);

  g_signal_connect(list, "row-activated", G_CALLBACK(on_music_to_add_activated),
                   dialog);

  gtk_box_append(GTK_BOX(box), gtk_label_new("Cliquez pour ajouter :"));
  gtk_box_append(GTK_BOX(box), scrolled);

  gtk_window_set_child(GTK_WINDOW(dialog), box);
  gtk_window_present(GTK_WINDOW(dialog));
}

// --- EXPORT ---

static void on_save_response(GtkDialog *dialog, int response,
                             gpointer user_data) {
  if (response == GTK_RESPONSE_ACCEPT) {
    GtkFileChooser *chooser = GTK_FILE_CHOOSER(dialog);
    GFile *file = gtk_file_chooser_get_file(chooser);
    char *path = g_file_get_path(file);

    if (path && current_playlist_id != -1) {
      export_playlist_m3u(current_playlist_id, path);
      g_free(path);
    }
    g_object_unref(file);
  }
  gtk_window_destroy(GTK_WINDOW(dialog));
}

static void on_export_clicked(GtkWidget *btn, gpointer user_data) {
  GtkWindow *parent = GTK_WINDOW(gtk_widget_get_root(btn));
  GtkWidget *dialog = gtk_file_chooser_dialog_new(
      "Exporter Playlist", parent, GTK_FILE_CHOOSER_ACTION_SAVE, "_Annuler",
      GTK_RESPONSE_CANCEL, "_Sauvegarder", GTK_RESPONSE_ACCEPT, NULL);

  gtk_file_chooser_set_current_name(GTK_FILE_CHOOSER(dialog), "playlist.m3u");
  gtk_window_set_modal(GTK_WINDOW(dialog), TRUE);
  g_signal_connect(dialog, "response", G_CALLBACK(on_save_response), NULL);
  gtk_widget_set_visible(dialog, TRUE);
}

// --- CREATION DE LA PAGE ---

GtkWidget *page_playlist_details_create(int playlist_id,
                                        const char *nom_playlist) {
  current_playlist_id = playlist_id;

  GtkWidget *box = gtk_box_new(GTK_ORIENTATION_VERTICAL, 10);
  gtk_widget_set_margin_top(box, 20);
  gtk_widget_set_margin_start(box, 20);
  gtk_widget_set_margin_end(box, 20);

  // Header
  GtkWidget *header = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 10);

  GtkWidget *btn_back = gtk_button_new_from_icon_name("go-previous");
  // Note: Le "Back" sera géré par la stack (voir pages_library.c)
  // On peut lui ajouter un tag pour le reconnaître
  g_object_set_data(G_OBJECT(btn_back), "action", "back");

  char titre_full[256];
  snprintf(titre_full, 256, "<span size='x-large' weight='bold'>%s</span>",
           nom_playlist);
  GtkWidget *title = gtk_label_new(NULL);
  gtk_label_set_markup(GTK_LABEL(title), titre_full);

  GtkWidget *btn_shuffle =
      gtk_button_new_from_icon_name("media-playlist-shuffle");
  GtkWidget *btn_add = gtk_button_new_from_icon_name("list-add");
  GtkWidget *btn_export = gtk_button_new_from_icon_name("document-save-as");
  gtk_widget_set_tooltip_text(btn_export, "Exporter M3U");

  g_signal_connect(btn_shuffle, "clicked", G_CALLBACK(on_shuffle_clicked),
                   NULL);
  g_signal_connect(btn_add, "clicked", G_CALLBACK(on_add_clicked), NULL);
  g_signal_connect(btn_export, "clicked", G_CALLBACK(on_export_clicked), NULL);

  gtk_box_append(GTK_BOX(header), btn_back);
  gtk_box_append(GTK_BOX(header), title);
  gtk_box_append(GTK_BOX(header), btn_shuffle);
  gtk_box_append(GTK_BOX(header), btn_add);
  gtk_box_append(GTK_BOX(header), btn_export);

  gtk_box_append(GTK_BOX(box), header);

  // Liste
  GtkWidget *scrolled = gtk_scrolled_window_new();
  gtk_widget_set_vexpand(scrolled, TRUE);

  liste_details_ui = gtk_list_box_new();
  gtk_widget_add_css_class(liste_details_ui, "navigation-sidebar"); // Style
  g_signal_connect(liste_details_ui, "row-activated",
                   G_CALLBACK(on_row_activated), NULL);

  gtk_scrolled_window_set_child(GTK_SCROLLED_WINDOW(scrolled),
                                liste_details_ui);
  gtk_box_append(GTK_BOX(box), scrolled);

  // Chargement initial
  rafraichir_details();

  return box;
}

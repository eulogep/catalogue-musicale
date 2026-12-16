#include "../pages.h"
#include "app_context.h"
#include "audio/lecteur.h"
#include "database/dao_musique.h"  // INDISPENSABLE
#include "database/dao_playlist.h" // Pour les playlists
#include "files.h"
#include "gui/dialog.h"
#include "gui/import_dialog.h"
#include "gui/rose_ui.h"
#include <stdlib.h>
#include <gtk/gtk.h>

// Variable globale pour la liste
static GtkWidget *liste_musiques_ui = NULL;
static GtkWidget *liste_playlists_ui =
    NULL; // Nouvelle liste pour les playlists
static GtkWidget *lbl_current_song =
    NULL; // Label global pour le titre en cours

// --- GLOBALS UI (moved from below) ---
static GtkWidget *btn_playlists_global = NULL;
static GtkWidget *btn_albums_global = NULL;
static GtkWidget *btn_musiques_global = NULL;

// Forward declaration
static void on_show_playlists_clicked(GtkWidget *btn, gpointer user_data);

// --- NAVIGATION (Stack) ---
static GtkWidget *stack_library =
    NULL; // Le stack qui contient "Liste" et "Détails"

// ============================================================
// --- 1. FONCTIONS D'AFFICHAGE (Doivent être en premier) ---
// ============================================================

// Cette fonction est appelée par la BDD pour chaque musique trouvée
static void ajouter_ligne_ui(int id, const char *titre, const char *artiste,
                             int duree, const char *chemin, void *user_data) {
  // 1. On crée une ligne horizontale (Box)
  GtkWidget *row_box = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 14);

  // 2. Pochette (image de l'album ou tuile colorée)
  char *cover_path = dao_get_album_cover(id);
  GtkWidget *icon = rose_cover_new(titre, cover_path, 40);
  free(cover_path);

  // 3. Titre et Artiste
  char texte_complet[256];
  char *t_esc = g_markup_escape_text(titre ? titre : "Inconnu", -1);
  char *a_esc = g_markup_escape_text(artiste ? artiste : "Inconnu", -1);
  snprintf(texte_complet, 256, "<b>%s</b>\n<small>%s</small>", t_esc, a_esc);
  g_free(t_esc);
  g_free(a_esc);

  GtkWidget *label = gtk_label_new(NULL);
  gtk_label_set_markup(GTK_LABEL(label), texte_complet);
  gtk_widget_set_hexpand(label, TRUE);
  gtk_widget_set_halign(label, GTK_ALIGN_START);

  // 4. Durée (Conversion secondes -> MM:SS)
  char texte_duree[32];
  snprintf(texte_duree, 32, "%d:%02d", duree / 60, duree % 60);
  GtkWidget *lbl_duree = gtk_label_new(texte_duree);
  gtk_widget_add_css_class(lbl_duree, "muted");

  // 5. Assemblage
  gtk_box_append(GTK_BOX(row_box), icon);
  gtk_box_append(GTK_BOX(row_box), label);
  gtk_box_append(GTK_BOX(row_box), lbl_duree);

  // 6. Ajout à la liste principale
  if (liste_musiques_ui) {
    gtk_list_box_append(GTK_LIST_BOX(liste_musiques_ui), row_box);

    // --- ASTUCE : On stocke le chemin du fichier DANS le widget de la ligne
    // --- Mais gtk_list_box_append ne retourne pas la GtkListBoxRow...
    // Heureusement, row_box est l'enfant de la Row qui sera crée
    // automatiquement. On va plutôt stocker le chemin sur row_box, et on le
    // récupérera au clic.
    g_object_set_data_full(G_OBJECT(row_box), "file_path", g_strdup(chemin),
                           g_free);
    g_object_set_data(G_OBJECT(row_box), "music_id", GINT_TO_POINTER(id));
  }
}

// Callback quand on clique sur une ligne
static void on_row_activated(GtkListBox *box, GtkListBoxRow *row,
                             gpointer user_data) {
  // On récupère l'enfant de la ligne (notre row_box)
  GtkWidget *child = gtk_list_box_row_get_child(row);

  // On récupère le chemin caché dedans
  const char *chemin = g_object_get_data(G_OBJECT(child), "file_path");

  if (chemin) {
    g_print("▶️ Lecture demandée : %s\n", chemin);
    lecteur_jouer(chemin);

    // On essaye de récupérer le titre depuis la ligne
    // GtkWidget *label =
    // gtk_widget_get_next_sibling(gtk_widget_get_first_child(child)); (Unused)
    // C'est un peu "hacky" de traverser les widgets comme ça, mais pour
    // l'instant ça dépanne
    if (lbl_current_song) {
      gtk_label_set_text(GTK_LABEL(lbl_current_song),
                         "Lecture en cours..."); // Amélioration possible:
                                                 // passer le titre en param
    }
  }
}

static void on_stop_clicked(GtkWidget *btn, gpointer data) {
  lecteur_stop();
  if (lbl_current_song)
    gtk_label_set_text(GTK_LABEL(lbl_current_song), "Arrêté");
}

static void on_play_pause_clicked(GtkWidget *btn, gpointer data) {
  lecteur_pause();
  // Idéalement on change l'icône ici, mais en mode système c'est dur de savoir
  // l'état réel !
}

// Fonction pour vider et recharger la liste
static void rafraichir_liste_interface() {
  if (!liste_musiques_ui)
    return;

  // A. On vide la liste actuelle
  GtkWidget *child = gtk_widget_get_first_child(liste_musiques_ui);
  while (child != NULL) {
    GtkWidget *next = gtk_widget_get_next_sibling(child);
    gtk_list_box_remove(GTK_LIST_BOX(liste_musiques_ui), child);
    child = next;
  }

  // B. On demande à la BDD de nous donner les infos
  // C'est ici que ça plantait avant : maintenant 'ajouter_ligne_ui' est connue
  // !
  dao_loop_musiques(ajouter_ligne_ui, NULL);
}

// Fonction appelée pour chaque playlist trouvée en BDD
static void ajouter_playlist_ui(int id, const char *nom, void *user_data) {
  if (!liste_playlists_ui)
    return;

  GtkWidget *row_box = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 10);
  GtkWidget *icon = gtk_image_new_from_icon_name("folder-music");
  GtkWidget *label = gtk_label_new(nom);
  gtk_widget_set_halign(label, GTK_ALIGN_START);

  gtk_box_append(GTK_BOX(row_box), icon);
  gtk_box_append(GTK_BOX(row_box), label);

  gtk_list_box_append(GTK_LIST_BOX(liste_playlists_ui), row_box);
}

static void rafraichir_playlists_interface() {
  if (!liste_playlists_ui)
    return;

  // Vider la liste
  GtkWidget *child = gtk_widget_get_first_child(liste_playlists_ui);
  while (child != NULL) {
    GtkWidget *next = gtk_widget_get_next_sibling(child);
    gtk_list_box_remove(GTK_LIST_BOX(liste_playlists_ui), child);
    child = next;
  }

  // Remplir la liste via la DAO
  dao_lister_playlists(ajouter_playlist_ui, NULL);
}

// ============================================================
// --- 2. CALLBACKS (Les actions des boutons) ---
// ============================================================

static void on_dossier_choisi(GtkDialog *dialog, int response,
                              gpointer user_data) {
  if (response == GTK_RESPONSE_ACCEPT) {
    GtkFileChooser *chooser = GTK_FILE_CHOOSER(dialog);
    GFile *folder = gtk_file_chooser_get_file(chooser);

    if (folder) {
      char *chemin = g_file_get_path(folder);
      g_print("📂 [GUI] Lancement du scan sur : %s\n", chemin);

      // 1. On scanne (ça remplit la BDD)
      scanner_dossier(chemin);

      // 2. On met à jour l'affichage immédiatement
      rafraichir_liste_interface();

      g_free(chemin);
      g_object_unref(folder);
    }
  }
  gtk_window_destroy(GTK_WINDOW(dialog));
}

static void on_btn_import_clicked(GtkWidget *btn, gpointer user_data) {
  GtkWindow *parent = GTK_WINDOW(gtk_widget_get_root(btn));
  GtkWidget *dialog = gtk_file_chooser_dialog_new(
      "Choisir votre dossier de musique", parent,
      GTK_FILE_CHOOSER_ACTION_SELECT_FOLDER, "_Annuler", GTK_RESPONSE_CANCEL,
      "_Ouvrir", GTK_RESPONSE_ACCEPT, NULL);
  gtk_window_set_modal(GTK_WINDOW(dialog), TRUE);
  g_signal_connect(dialog, "response", G_CALLBACK(on_dossier_choisi), NULL);
  gtk_widget_set_visible(dialog, TRUE);
}

/*
static void on_add_artiste_clicked(GtkWidget* btn, gpointer data) {
    // GtkWindow* parent = GTK_WINDOW(gtk_widget_get_root(btn)); // (Commenté
pour éviter le warning unused)
    // ui_show_dialog_add_artiste(parent, (AppContext*)data);
    g_print("Action: Ajouter Artiste (À venir)\n");
}
*/

// --- HELPERS FILTER ---
#include "database/dao_genre.h"

static void ajouter_genre_combo(int id, const char *nom, void *user_data) {
  GtkComboBoxText *combo = GTK_COMBO_BOX_TEXT(user_data);
  char id_str[16];
  snprintf(id_str, 16, "%d", id);
  gtk_combo_box_text_append(combo, id_str, nom);
}

// Forward declaration
static void on_search_changed(GtkSearchEntry *entry, gpointer user_data);
static GtkWidget *library_search_entry = NULL;

// Lance une recherche dans la bibliothèque depuis une autre page (ex. Accueil)
void page_library_search(const char *text) {
  if (!library_search_entry)
    return;
  if (stack_library)
    gtk_stack_set_visible_child_name(GTK_STACK(stack_library), "main_view");
  gtk_editable_set_text(GTK_EDITABLE(library_search_entry), text ? text : "");
  // Filtre immédiat (sans attendre le délai de frappe du GtkSearchEntry)
  on_search_changed(GTK_SEARCH_ENTRY(library_search_entry), NULL);
  gtk_widget_grab_focus(library_search_entry);
  gtk_editable_set_position(GTK_EDITABLE(library_search_entry), -1);
}

static void on_filter_changed(GtkComboBox *combo, gpointer user_data) {
  GtkSearchEntry *search = GTK_SEARCH_ENTRY(user_data);
  on_search_changed(search, NULL);
}

static void on_search_changed(GtkSearchEntry *entry, gpointer user_data) {
  const char *text = gtk_editable_get_text(GTK_EDITABLE(entry));

  // Genre filter
  int genre_id = 0;
  GtkWidget *combo = g_object_get_data(G_OBJECT(entry), "combo_genre");
  if (combo) {
    const char *aid = gtk_combo_box_get_active_id(GTK_COMBO_BOX(combo));
    if (aid)
      genre_id = atoi(aid);
  }

  // Vider la liste actuelle
  if (!liste_musiques_ui)
    return;

  GtkWidget *child = gtk_widget_get_first_child(liste_musiques_ui);
  while (child != NULL) {
    GtkWidget *next = gtk_widget_get_next_sibling(child);
    gtk_list_box_remove(GTK_LIST_BOX(liste_musiques_ui), child);
    child = next;
  }

  if ((text && strlen(text) > 0) || genre_id > 0) {
    if (!text || strlen(text) == 0)
      text = NULL;
    g_print("🔍 Recherche : '%s' | Genre: %d\n", text ? text : "ALL", genre_id);
    dao_search_musiques(text, genre_id, ajouter_ligne_ui, NULL);
  } else {
    dao_loop_musiques(ajouter_ligne_ui, NULL);
  }
}

// --- CALLBACKS PLAYLISTS ---

static void on_playlist_created(const char *text, void *user_data) {
  if (text) {
    dao_creer_playlist(text);
    // Callback après création réussie
    g_print("Playlist créée : %s\n", text);
    // On rafraichit la vue pour afficher la nouvelle playlist
    // On simule un clic sur le bouton "Playlists" si on est dans la vue
    // principale
    if (btn_playlists_global) {
      on_show_playlists_clicked(btn_playlists_global, NULL);
    }
  }
}

static void on_import_success(void *user_data) {
  g_print("✅ Import terminé avec succès !\n");
  // On pourrait rafraichir la liste des musiques si on était dessus
}

static void on_action_add_playlist(GtkWidget *btn, gpointer user_data) {
  GtkWidget *popover = GTK_WIDGET(user_data);
  gtk_popover_popdown(GTK_POPOVER(popover));

  // On cherche le parent pour le dialog
  GtkWindow *parent = GTK_WINDOW(gtk_widget_get_root(btn));
  ui_show_input_dialog(parent, "Nouvelle Playlist", on_playlist_created, NULL);
}

static void on_action_import_music(GtkWidget *btn, gpointer user_data) {
  GtkWidget *popover = GTK_WIDGET(user_data);
  gtk_popover_popdown(GTK_POPOVER(popover));

  GtkWindow *parent = GTK_WINDOW(gtk_widget_get_root(btn));
  ui_show_import_dialog(parent, on_import_success, NULL);
}

// Globals for buttons (btn_playlists_global / btn_albums_global declared above)
static GtkWidget *btn_top_global = NULL;
static GtkWidget *btn_recent_global = NULL;

// Helper pour gérer le style "actif"
static void set_active_button(GtkWidget *active_btn) {
  if (btn_playlists_global)
    gtk_widget_remove_css_class(btn_playlists_global, "suggested-action");
  if (btn_albums_global)
    gtk_widget_remove_css_class(btn_albums_global, "suggested-action");
  if (btn_top_global)
    gtk_widget_remove_css_class(btn_top_global, "suggested-action");
  if (btn_recent_global)
    gtk_widget_remove_css_class(btn_recent_global, "suggested-action");

  if (active_btn)
    gtk_widget_add_css_class(active_btn, "suggested-action");
}

// Helper pour vider la liste principale
static void vider_liste_principale() {
  if (!liste_musiques_ui)
    return;
  GtkWidget *child = gtk_widget_get_first_child(liste_musiques_ui);
  while (child != NULL) {
    GtkWidget *next = gtk_widget_get_next_sibling(child);
    gtk_list_box_remove(GTK_LIST_BOX(liste_musiques_ui), child);
    child = next;
  }
}

// Callback pour afficher un album (Row UI)
static void ajouter_album_ui(int id, const char *titre, const char *artiste,
                             int duree, const char *chemin, void *user_data) {
  if (!liste_musiques_ui)
    return;

  GtkWidget *row_box = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 10);
  GtkWidget *icon = gtk_image_new_from_icon_name("media-optical"); // Icône CD

  char texte[256];
  snprintf(texte, 256, "<b>%s</b>\n<small>%s</small>", titre, artiste);
  GtkWidget *label = gtk_label_new(NULL);
  gtk_label_set_markup(GTK_LABEL(label), texte);
  gtk_widget_set_halign(label, GTK_ALIGN_START);

  gtk_box_append(GTK_BOX(row_box), icon);
  gtk_box_append(GTK_BOX(row_box), label);

  // On peut stocker l'ID de l'album pour un futur clic
  // g_object_set_data(G_OBJECT(row_box), "album_id", GINT_TO_POINTER(id));

  gtk_list_box_append(GTK_LIST_BOX(liste_musiques_ui), row_box);
}

// Adapter pour ajouter une playlist dans la liste principale
static void ajouter_playlist_main_list_adapter(int id, const char *nom,
                                               void *user_data) {
  if (!liste_musiques_ui)
    return;
  GtkWidget *row_box = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 10);
  GtkWidget *icon = gtk_image_new_from_icon_name("folder-music");
  GtkWidget *label = gtk_label_new(nom);
  gtk_widget_set_halign(label, GTK_ALIGN_START);

  gtk_box_append(GTK_BOX(row_box), icon);
  gtk_box_append(GTK_BOX(row_box), label);

  // Pour le clic : on stocke l'ID et "type=playlist"
  g_object_set_data(G_OBJECT(row_box), "item_type", "playlist");
  g_object_set_data(G_OBJECT(row_box), "item_id", GINT_TO_POINTER(id));
  // On garde le nom aussi pour le titre
  g_object_set_data_full(G_OBJECT(row_box), "item_name", g_strdup(nom), g_free);

  gtk_list_box_append(GTK_LIST_BOX(liste_musiques_ui), row_box);
}

// Callback clic sur une ligne de la liste PRINCIPALE
// (Overwrite de l'ancien callback 'on_row_activated' ou modification ?)
// Le plus simple est de modifier l'ancien 'on_row_activated' (ligne 63)
// Mais ici je vais créer une nouvelle logique de clic centralisée.

// ACTIONS BOUTONS
static void on_show_playlists_clicked(GtkWidget *btn, gpointer user_data) {
  g_print("🔘 Click sur Playlists ! \n");
  vider_liste_principale();
  set_active_button(btn);
  // On appelle la DAO avec notre adapter
  if (liste_musiques_ui == NULL)
    g_print("❌ liste_musiques_ui est NULL !\n");
  dao_lister_playlists(ajouter_playlist_main_list_adapter, NULL);
}

static void on_show_albums_clicked(GtkWidget *btn, gpointer user_data) {
  g_print("🔘 Click sur Albums ! \n");
  vider_liste_principale();
  set_active_button(btn);
  if (liste_musiques_ui == NULL)
    g_print("❌ liste_musiques_ui est NULL !\n");
  dao_lister_albums(ajouter_album_ui, NULL);
}

static void on_show_top_clicked(GtkWidget *btn, gpointer user_data) {
  g_print("🔘 Click sur Top Titres ! \n");
  vider_liste_principale();
  set_active_button(btn);
  // Limit to 50 top tracks
  dao_get_top_tracks(ajouter_ligne_ui, NULL, 50);
}

static void on_show_recent_clicked(GtkWidget *btn, gpointer user_data) {
  g_print("🔘 Click sur Récemment écoutés ! \n");
  vider_liste_principale();
  set_active_button(btn);
  // Limit to 50 recent tracks
  dao_get_recent_tracks(ajouter_ligne_ui, NULL, 50);
}

// Helper pour le bouton back
static void on_back_to_main(GtkWidget *btn, gpointer user_data) {
  if (stack_library) {
    gtk_stack_set_visible_child_name(GTK_STACK(stack_library), "main_view");

    // Nettoyage : On pourrait retirer la page "details" du stack pour
    // économiser la RAM GtkWidget *details =
    // gtk_stack_get_child_by_name(GTK_STACK(stack_library), "details"); if
    // (details) gtk_stack_remove(GTK_STACK(stack_library), details);
  }
}

// UPDATE DE LA FONCTION CLICK (Correction du bloc précèdent)
static void on_main_list_row_activated_real(GtkListBox *box, GtkListBoxRow *row,
                                            gpointer user_data) {
  GtkWidget *child = gtk_list_box_row_get_child(row);
  const char *type =
      (const char *)g_object_get_data(G_OBJECT(child), "item_type");

  if (type && strcmp(type, "playlist") == 0) {
    int id = GPOINTER_TO_INT(g_object_get_data(G_OBJECT(child), "item_id"));
    const char *nom =
        (const char *)g_object_get_data(G_OBJECT(child), "item_name");

    // Création page
    GtkWidget *details_page = page_playlist_details_create(id, nom);

    // Nettoyage préventif pour éviter "duplicate child name"
    GtkWidget *old_details =
        gtk_stack_get_child_by_name(GTK_STACK(stack_library), "details");
    if (old_details) {
      gtk_stack_remove(GTK_STACK(stack_library), old_details);
    }

    // Connexion Back
    // Le bouton back est le 1er enfant du Header (qui est le 1er enfant de la
    // box)
    GtkWidget *header = gtk_widget_get_first_child(details_page);
    GtkWidget *btn_back = gtk_widget_get_first_child(header);
    g_signal_connect(btn_back, "clicked", G_CALLBACK(on_back_to_main), NULL);

    // Ajout au stack et affichage
    gtk_stack_add_named(GTK_STACK(stack_library), details_page, "details");
    gtk_stack_set_visible_child_name(GTK_STACK(stack_library), "details");
  } else {
    on_row_activated(box, row, user_data);
  }
}

GtkWidget *page_get_current_library() {
  // 1. LE STACK
  stack_library = gtk_stack_new();
  gtk_stack_set_transition_type(GTK_STACK(stack_library),
                                GTK_STACK_TRANSITION_TYPE_SLIDE_LEFT_RIGHT);

  // 2. LA VUE PRINCIPALE (Ce qu'on avait avant)
  GtkWidget *main_view = gtk_box_new(GTK_ORIENTATION_VERTICAL, 14);
  rose_page_margins(main_view);

  gtk_box_append(GTK_BOX(main_view), rose_page_header("Ta collection", "Bibliothèque"));

  GtkWidget *header = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 10);

  GtkWidget *search = gtk_search_entry_new();
  g_object_set(search, "placeholder-text", "Rechercher dans la bibliothèque…", NULL);
  gtk_widget_set_hexpand(search, TRUE);

  GtkWidget *btn_add = gtk_menu_button_new(); // Changé en MenuButton
  gtk_menu_button_set_icon_name(GTK_MENU_BUTTON(btn_add), "list-add");
  gtk_widget_set_tooltip_text(btn_add, "Ajouter...");
  gtk_widget_add_css_class(btn_add, "accent");

  // Création du Popover manuel (Box avec boutons)
  GtkWidget *popover = gtk_popover_new();
  GtkWidget *pop_box = gtk_box_new(GTK_ORIENTATION_VERTICAL, 5);
  gtk_widget_set_margin_top(pop_box, 10);
  gtk_widget_set_margin_bottom(pop_box, 10);
  gtk_widget_set_margin_start(pop_box, 10);
  gtk_widget_set_margin_end(pop_box, 10);

  GtkWidget *btn_p = gtk_button_new_with_label("Nouvelle Playlist");
  GtkWidget *btn_i = gtk_button_new_with_label("Importer Musique");

  // On enlève le cadre pour faire style "menu item"
  gtk_button_set_has_frame(GTK_BUTTON(btn_p), FALSE);
  gtk_button_set_has_frame(GTK_BUTTON(btn_i), FALSE);

  gtk_box_append(GTK_BOX(pop_box), btn_p);
  gtk_box_append(GTK_BOX(pop_box), btn_i);

  gtk_popover_set_child(GTK_POPOVER(popover), pop_box);
  gtk_menu_button_set_popover(GTK_MENU_BUTTON(btn_add), popover);

  // Connexion des signaux (on passe le popover pour le fermer)
  g_signal_connect(btn_p, "clicked", G_CALLBACK(on_action_add_playlist),
                   popover);
  g_signal_connect(btn_i, "clicked", G_CALLBACK(on_action_import_music),
                   popover);

  // CONNEXION RECHERCHE
  g_signal_connect(search, "search-changed", G_CALLBACK(on_search_changed),
                   NULL);
  library_search_entry = search;

  // --- FILTRE GENRE --- (NOUVEAU)
  // On utilise un ComboBoxText pour avoir ID et Nom
  GtkWidget *combo_genre = gtk_combo_box_text_new();
  gtk_widget_set_tooltip_text(combo_genre, "Filtrer par genre");
  gtk_combo_box_text_append(GTK_COMBO_BOX_TEXT(combo_genre), "0",
                            "Tous les genres");
  gtk_combo_box_set_active_id(GTK_COMBO_BOX(combo_genre), "0"); // Default

  // Sauvegarde globale pour usage dans on_search_changed
  g_object_set_data(G_OBJECT(search), "combo_genre", combo_genre);
  g_object_set_data(G_OBJECT(combo_genre), "search_entry",
                    search); // Reciprocal

  // Fonction pour remplir le combo
  dao_lister_genres((GenreCallback)ajouter_genre_combo, combo_genre);

  // Connexion signal
  g_signal_connect(combo_genre, "changed", G_CALLBACK(on_filter_changed),
                   search);

  gtk_box_append(GTK_BOX(header), search);
  gtk_box_append(GTK_BOX(header), combo_genre); // Add to UI
  gtk_box_append(GTK_BOX(header), btn_add);

  gtk_box_append(GTK_BOX(main_view), header);

  // --- BOUTONS NAVIGATION (Playlist / Album) ---
  GtkWidget *nav_buttons_box = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 10);
  gtk_widget_set_margin_start(nav_buttons_box, 0);

  GtkWidget *btn_playlists = gtk_button_new_with_label("Playlists");
  GtkWidget *btn_albums = gtk_button_new_with_label("Albums");
  GtkWidget *btn_top = gtk_button_new_with_label("Top 50");
  GtkWidget *btn_recent = gtk_button_new_with_label("Récents");

  // Sauvegarde des globaux pour le style
  btn_playlists_global = btn_playlists;
  btn_albums_global = btn_albums;
  btn_top_global = btn_top;
  btn_recent_global = btn_recent;

  g_signal_connect(btn_playlists, "clicked",
                   G_CALLBACK(on_show_playlists_clicked), NULL);
  g_signal_connect(btn_albums, "clicked", G_CALLBACK(on_show_albums_clicked),
                   NULL);
  g_signal_connect(btn_top, "clicked", G_CALLBACK(on_show_top_clicked), NULL);
  g_signal_connect(btn_recent, "clicked", G_CALLBACK(on_show_recent_clicked),
                   NULL);

  gtk_box_append(GTK_BOX(nav_buttons_box), btn_playlists);
  gtk_box_append(GTK_BOX(nav_buttons_box), btn_albums);
  gtk_box_append(GTK_BOX(nav_buttons_box), btn_top);
  gtk_box_append(GTK_BOX(nav_buttons_box), btn_recent);

  gtk_box_append(GTK_BOX(main_view), nav_buttons_box);

  // --- LISTE (DROITE) ---
  GtkWidget *right_panel = gtk_box_new(GTK_ORIENTATION_VERTICAL, 10);
  gtk_widget_set_hexpand(right_panel, TRUE);
  gtk_widget_set_margin_top(right_panel, 6);

  GtkWidget *scrolled_window = gtk_scrolled_window_new();
  gtk_widget_set_vexpand(scrolled_window, TRUE);

  liste_musiques_ui = gtk_list_box_new();
  gtk_widget_add_css_class(liste_musiques_ui, "navigation-sidebar");

  // CONNEXION DU CLIC (NOUVEAU CALLBACK UNIFIÉ)
  g_signal_connect(liste_musiques_ui, "row-activated",
                   G_CALLBACK(on_main_list_row_activated_real), NULL);

  gtk_scrolled_window_set_child(GTK_SCROLLED_WINDOW(scrolled_window),
                                liste_musiques_ui);

  GtkWidget *lbl_mes = gtk_label_new("Mes musiques");
  gtk_widget_add_css_class(lbl_mes, "section-title");
  gtk_widget_set_halign(lbl_mes, GTK_ALIGN_START);
  gtk_box_append(GTK_BOX(right_panel), lbl_mes);
  gtk_box_append(GTK_BOX(right_panel), scrolled_window);

  gtk_box_append(GTK_BOX(main_view), right_panel);

  // Chargement initial des musiques
  rafraichir_liste_interface();

  // 3. ON AJOUTE LA VUE AU STACK
  gtk_stack_add_named(GTK_STACK(stack_library), main_view, "main_view");

  return stack_library;
}

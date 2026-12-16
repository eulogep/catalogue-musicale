#include "../../include/audio/lecteur.h"
#include "../../include/database/dao_musique.h"
#include "pages/pages.h"
#include "gui/rose_ui.h"
#include <gtk/gtk.h>
#include <stdlib.h>
#include <string.h>

// --- Widgets de la barre de lecture ---
static GtkWidget *progress_scale = NULL;
static GtkWidget *lbl_current_time = NULL;
static GtkWidget *lbl_total_time = NULL;
static GtkWidget *lbl_now_playing = NULL;
static GtkWidget *lbl_now_artist = NULL;
static GtkWidget *cover_slot = NULL;
static GtkWidget *btn_play = NULL;
static GtkWidget *volume_scale = NULL;
static guint update_timer_id = 0;
static bool seeking = false;

// --- Pochette : image si l'album en a une, sinon tuile colorée + initiale ---
GtkWidget *rose_cover_new(const char *title, const char *image_path, int size) {
  if (image_path && g_file_test(image_path, G_FILE_TEST_IS_REGULAR)) {
    GtkWidget *pic = gtk_picture_new_for_filename(image_path);
    gtk_picture_set_content_fit(GTK_PICTURE(pic), GTK_CONTENT_FIT_COVER);
    gtk_widget_set_size_request(pic, size, size);
    gtk_widget_set_overflow(pic, GTK_OVERFLOW_HIDDEN);
    gtk_widget_add_css_class(pic, "cover");
    if (size < 80)
      gtk_widget_add_css_class(pic, "small");
    return pic;
  }

  char initial[8] = "♪";
  if (title && *title) {
    gunichar c = g_unichar_toupper(g_utf8_get_char_validated(title, -1));
    if (c != (gunichar)-1 && c != (gunichar)-2) {
      int n = g_unichar_to_utf8(c, initial);
      initial[n] = '\0';
    }
  }
  GtkWidget *tile = gtk_label_new(initial);
  gtk_widget_set_size_request(tile, size, size);
  gtk_widget_add_css_class(tile, "cover");
  if (size < 80)
    gtk_widget_add_css_class(tile, "small");
  // Couleur stable par titre (même titre = même tuile)
  static const char *variants[] = {NULL, "c1", "c2", "c3", "c4", "c5"};
  guint v = title ? g_str_hash(title) % 6 : 0;
  if (variants[v])
    gtk_widget_add_css_class(tile, variants[v]);
  return tile;
}

static void set_play_icon(void) {
  if (!btn_play)
    return;
  bool playing = lecteur_get_current_path() != NULL && !lecteur_est_en_pause();
  gtk_button_set_icon_name(GTK_BUTTON(btn_play),
                           playing ? "media-playback-pause-symbolic"
                                   : "media-playback-start-symbolic");
  gtk_widget_set_tooltip_text(btn_play, playing ? "Pause" : "Lecture");
}

static void refresh_now_playing(const char *path) {
  const char *title = lecteur_get_current_title();
  gtk_label_set_text(GTK_LABEL(lbl_now_playing),
                     title && *title ? title : "Aucun titre");

  char *artist = path ? dao_get_artist_by_path(path) : NULL;
  gtk_label_set_text(GTK_LABEL(lbl_now_artist),
                     artist ? artist : (path ? "Artiste inconnu" : "Rose"));

  char *cover = path ? dao_get_album_cover_by_path(path) : NULL;
  GtkWidget *old = gtk_widget_get_first_child(cover_slot);
  if (old)
    gtk_box_remove(GTK_BOX(cover_slot), old);
  gtk_box_append(GTK_BOX(cover_slot), rose_cover_new(title, cover, 52));

  free(artist);
  free(cover);
}

// Mise à jour périodique (1 s)
static gboolean update_progress(gpointer data) {
  (void)data;
  if (seeking)
    return G_SOURCE_CONTINUE;

  lecteur_update_position();

  // STATS : changement de morceau => compteur d'écoutes + infos à l'écran
  static char last_path[1024] = "";
  const char *current_path = lecteur_get_current_path();

  if (current_path && strcmp(last_path, current_path) != 0) {
    g_strlcpy(last_path, current_path, sizeof(last_path));
    g_print("📊 [STATS] Nouvelle lecture détectée : %s\n", current_path);
    dao_increment_play_count_by_path(current_path);
    refresh_now_playing(current_path);
  } else if (!current_path && last_path[0]) {
    last_path[0] = '\0';
    refresh_now_playing(NULL);
  }
  set_play_icon();

  int position = lecteur_get_position();
  int duration = lecteur_get_duration();

  if (duration > 0) {
    double progress = (double)position / duration * 100.0;
    gtk_range_set_value(GTK_RANGE(progress_scale), progress);

    char current_str[16], total_str[16];
    snprintf(current_str, 16, "%d:%02d", position / 60, position % 60);
    snprintf(total_str, 16, "%d:%02d", duration / 60, duration % 60);
    gtk_label_set_text(GTK_LABEL(lbl_current_time), current_str);
    gtk_label_set_text(GTK_LABEL(lbl_total_time), total_str);
  }

  return G_SOURCE_CONTINUE;
}

// --- Callbacks barre de lecture ---
static void on_prev_clicked(GtkWidget *btn, gpointer data) {
  (void)btn; (void)data;
  lecteur_control_prev();
}

static void on_play_pause_clicked(GtkWidget *btn, gpointer data) {
  (void)btn; (void)data;
  if (!lecteur_get_current_path())
    return;
  lecteur_pause();
  set_play_icon();
}

static void on_next_clicked(GtkWidget *btn, gpointer data) {
  (void)btn; (void)data;
  lecteur_control_next();
}

static void on_stop_clicked(GtkWidget *btn, gpointer data) {
  (void)btn; (void)data;
  lecteur_stop();
  refresh_now_playing(NULL);
  gtk_label_set_text(GTK_LABEL(lbl_now_playing), "Arrêté");
  set_play_icon();
}

static void on_shuffle_toggled(GtkToggleButton *btn, gpointer data) {
  (void)data;
  lecteur_set_shuffle(gtk_toggle_button_get_active(btn));
}

static gboolean on_progress_change_value(GtkRange *range, GtkScrollType scroll,
                                         gdouble value, gpointer data) {
  (void)range; (void)scroll; (void)data;
  int duration = lecteur_get_duration();
  if (duration > 0)
    lecteur_seek((int)(value / 100.0 * duration));
  return FALSE;
}

static void on_progress_button_press(gpointer data) { (void)data; seeking = true; }
static void on_progress_button_release(gpointer data) { (void)data; seeking = false; }

static void on_volume_changed(GtkRange *range, gpointer data) {
  (void)data;
  lecteur_set_volume((int)gtk_range_get_value(range));
}

// --- Thème ---
static GtkWidget *main_window = NULL;

typedef struct {
  const char *id;    // valeur enregistrée / ROSE_THEME
  const char *name;  // nom affiché
  const char *klass; // classe CSS ajoutée à la fenêtre (NULL = défaut)
} RoseTheme;

static const RoseTheme THEMES[] = {
    {"nuit", "Rose Nuit", NULL},
    {"papier", "Papier & Encre", "papier"},
    {"graphite", "Studio Graphite", "graphite"},
};
#define N_THEMES ((int)(sizeof(THEMES) / sizeof(THEMES[0])))

static int current_theme = 0;
static GtkWidget *theme_button = NULL;   // barre latérale
static GtkWidget *theme_dropdown = NULL; // Paramètres
static bool theme_syncing = false;

static char *settings_path(void) {
  return g_build_filename(g_get_user_config_dir(), "rose", "settings.ini", NULL);
}

static int theme_index(const char *id) {
  if (g_strcmp0(id, "light") == 0) // ancien nom de la variante claire
    id = "papier";
  for (int i = 0; i < N_THEMES; i++)
    if (g_strcmp0(id, THEMES[i].id) == 0)
      return i;
  return -1;
}

static int load_saved_theme(void) {
  int idx = theme_index(g_getenv("ROSE_THEME")); // prioritaire (captures, tests)
  if (idx >= 0)
    return idx;
  char *path = settings_path();
  GKeyFile *kf = g_key_file_new();
  if (g_key_file_load_from_file(kf, path, G_KEY_FILE_NONE, NULL)) {
    char *id = g_key_file_get_string(kf, "ui", "theme", NULL);
    idx = theme_index(id);
    g_free(id);
  }
  g_key_file_free(kf);
  g_free(path);
  return idx >= 0 ? idx : 0;
}

static void save_theme(int idx) {
  char *path = settings_path();
  char *dir = g_path_get_dirname(path);
  g_mkdir_with_parents(dir, 0700);
  GKeyFile *kf = g_key_file_new();
  g_key_file_load_from_file(kf, path, G_KEY_FILE_KEEP_COMMENTS, NULL);
  g_key_file_set_string(kf, "ui", "theme", THEMES[idx].id);
  g_key_file_save_to_file(kf, path, NULL);
  g_key_file_free(kf);
  g_free(dir);
  g_free(path);
}

static void apply_theme(int idx, bool persist) {
  if (idx < 0 || idx >= N_THEMES)
    idx = 0;
  for (int i = 0; i < N_THEMES; i++)
    if (THEMES[i].klass)
      gtk_widget_remove_css_class(main_window, THEMES[i].klass);
  if (THEMES[idx].klass)
    gtk_widget_add_css_class(main_window, THEMES[idx].klass);
  current_theme = idx;

  theme_syncing = true;
  if (theme_button) {
    char *label = g_strdup_printf("Thème : %s", THEMES[idx].name);
    gtk_button_set_label(GTK_BUTTON(theme_button), label);
    g_free(label);
  }
  if (theme_dropdown)
    gtk_drop_down_set_selected(GTK_DROP_DOWN(theme_dropdown), (guint)idx);
  theme_syncing = false;

  if (persist)
    save_theme(idx);
}

// Bouton de la barre latérale : passe au thème suivant
static void on_theme_cycle(GtkButton *btn, gpointer data) {
  (void)btn; (void)data;
  apply_theme((current_theme + 1) % N_THEMES, true);
}

// Liste déroulante des Paramètres
static void on_theme_selected(GObject *dd, GParamSpec *pspec, gpointer data) {
  (void)pspec; (void)data;
  if (!theme_syncing)
    apply_theme((int)gtk_drop_down_get_selected(GTK_DROP_DOWN(dd)), true);
}

static void load_css(void) {
  GtkCssProvider *provider = gtk_css_provider_new();
  // Thème embarqué (build CMake) ; sinon fichier source (build gcc du README)
  if (g_resources_get_info("/org/rose/music/style.css", G_RESOURCE_LOOKUP_FLAGS_NONE,
                           NULL, NULL, NULL))
    gtk_css_provider_load_from_resource(provider, "/org/rose/music/style.css");
  else
    gtk_css_provider_load_from_path(provider, "src/gui/style.css");
  // Icône de l'appli (fenêtre, barre des tâches) : thème d'icônes embarqué
  gtk_icon_theme_add_resource_path(gtk_icon_theme_get_for_display(gdk_display_get_default()),
                                   "/org/rose/music/icons");
  gtk_window_set_default_icon_name("rose");

  gtk_style_context_add_provider_for_display(
      gdk_display_get_default(), GTK_STYLE_PROVIDER(provider),
      GTK_STYLE_PROVIDER_PRIORITY_APPLICATION);
  g_object_unref(provider);
}

// --- Barre latérale ---
static void on_nav_selected(GtkListBox *box, GtkListBoxRow *row, gpointer stack) {
  (void)box;
  if (!row)
    return;
  const char *name = g_object_get_data(G_OBJECT(row), "page");
  if (name)
    gtk_stack_set_visible_child_name(GTK_STACK(stack), name);
}

static GtkWidget *nav_list = NULL;

void rose_navigate(const char *page) {
  if (!nav_list || !page)
    return;
  for (int i = 0;; i++) {
    GtkListBoxRow *r = gtk_list_box_get_row_at_index(GTK_LIST_BOX(nav_list), i);
    if (!r)
      break;
    if (g_strcmp0(g_object_get_data(G_OBJECT(r), "page"), page) == 0) {
      gtk_list_box_select_row(GTK_LIST_BOX(nav_list), r); // déclenche on_nav_selected
      break;
    }
  }
}

static void add_nav_row(GtkWidget *list, const char *icon, const char *label,
                        const char *page) {
  GtkWidget *box = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 12);
  gtk_box_append(GTK_BOX(box), gtk_image_new_from_icon_name(icon));
  GtkWidget *lbl = gtk_label_new(label);
  gtk_widget_set_halign(lbl, GTK_ALIGN_START);
  gtk_box_append(GTK_BOX(box), lbl);

  GtkWidget *row = gtk_list_box_row_new();
  gtk_list_box_row_set_child(GTK_LIST_BOX_ROW(row), box);
  g_object_set_data_full(G_OBJECT(row), "page", g_strdup(page), g_free);
  gtk_list_box_append(GTK_LIST_BOX(list), row);
}

static GtkWidget *build_sidebar(GtkWidget *stack) {
  GtkWidget *side = gtk_box_new(GTK_ORIENTATION_VERTICAL, 18);
  gtk_widget_add_css_class(side, "sidebar");
  gtk_widget_set_size_request(side, 210, -1);

  GtkWidget *brand = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 10);
  gtk_widget_set_margin_start(brand, 8);
  // Logo « Rose sonore » (embarqué) ; pastille de couleur si indisponible
  GtkWidget *dot;
  if (g_resources_get_info("/org/rose/music/logo-mark.svg", G_RESOURCE_LOOKUP_FLAGS_NONE,
                           NULL, NULL, NULL)) {
    dot = gtk_picture_new_for_resource("/org/rose/music/logo-mark.svg");
    gtk_picture_set_content_fit(GTK_PICTURE(dot), GTK_CONTENT_FIT_CONTAIN);
    gtk_widget_set_size_request(dot, 34, 34);
    gtk_widget_add_css_class(dot, "brand-logo");
  } else {
    dot = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 0);
    gtk_widget_add_css_class(dot, "brand-dot");
  }
  gtk_widget_set_valign(dot, GTK_ALIGN_CENTER);
  GtkWidget *name = gtk_label_new("Rose");
  gtk_widget_add_css_class(name, "brand");
  gtk_box_append(GTK_BOX(brand), dot);
  gtk_box_append(GTK_BOX(brand), name);
  gtk_box_append(GTK_BOX(side), brand);

  GtkWidget *nav = gtk_list_box_new();
  nav_list = nav;
  gtk_list_box_set_selection_mode(GTK_LIST_BOX(nav), GTK_SELECTION_BROWSE);
  add_nav_row(nav, "user-home-symbolic", "Accueil", "home");
  add_nav_row(nav, "folder-music-symbolic", "Bibliothèque", "library");
  add_nav_row(nav, "x-office-presentation-symbolic", "Statistiques", "stats");
  add_nav_row(nav, "applications-multimedia-symbolic", "Égaliseur", "equalizer");
  add_nav_row(nav, "document-edit-symbolic", "Créateur", "creator");
  add_nav_row(nav, "preferences-system-symbolic", "Paramètres", "settings");
  g_signal_connect(nav, "row-selected", G_CALLBACK(on_nav_selected), stack);
  gtk_box_append(GTK_BOX(side), nav);

  // Page de départ (ROSE_START_PAGE sert aux captures d'écran)
  const char *start = g_getenv("ROSE_START_PAGE");
  GtkListBoxRow *sel = gtk_list_box_get_row_at_index(GTK_LIST_BOX(nav), 0);
  for (int i = 0; start; i++) {
    GtkListBoxRow *r = gtk_list_box_get_row_at_index(GTK_LIST_BOX(nav), i);
    if (!r)
      break;
    if (g_strcmp0(g_object_get_data(G_OBJECT(r), "page"), start) == 0)
      sel = r;
  }
  gtk_list_box_select_row(GTK_LIST_BOX(nav), sel);

  // Bas de la barre : bouton de thème (clic = thème suivant)
  GtkWidget *spacer = gtk_box_new(GTK_ORIENTATION_VERTICAL, 0);
  gtk_widget_set_vexpand(spacer, TRUE);
  gtk_box_append(GTK_BOX(side), spacer);
  theme_button = gtk_button_new_with_label("Thème");
  gtk_widget_add_css_class(theme_button, "theme-button");
  gtk_widget_set_tooltip_text(theme_button,
                              "Changer de thème : Rose Nuit → Papier & Encre → Studio Graphite");
  g_signal_connect(theme_button, "clicked", G_CALLBACK(on_theme_cycle), NULL);
  gtk_box_append(GTK_BOX(side), theme_button);
  return side;
}

// --- Barre de lecture ---
static GtkWidget *icon_button(const char *icon, const char *tooltip) {
  GtkWidget *b = gtk_button_new_from_icon_name(icon);
  gtk_widget_add_css_class(b, "icon-button");
  gtk_widget_set_valign(b, GTK_ALIGN_CENTER);
  gtk_widget_set_tooltip_text(b, tooltip);
  return b;
}

static GtkWidget *build_player_bar(void) {
  GtkWidget *bar = gtk_center_box_new();
  gtk_widget_add_css_class(bar, "player-bar");

  // Gauche : pochette + titre/artiste
  GtkWidget *now = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 12);
  gtk_widget_set_size_request(now, 280, -1);
  cover_slot = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 0);
  gtk_widget_set_valign(cover_slot, GTK_ALIGN_CENTER);
  gtk_box_append(GTK_BOX(cover_slot), rose_cover_new(NULL, NULL, 52));
  GtkWidget *texts = gtk_box_new(GTK_ORIENTATION_VERTICAL, 2);
  gtk_widget_set_valign(texts, GTK_ALIGN_CENTER);
  lbl_now_playing = gtk_label_new("Aucun titre");
  gtk_widget_add_css_class(lbl_now_playing, "now-title");
  lbl_now_artist = gtk_label_new("Rose");
  gtk_widget_add_css_class(lbl_now_artist, "now-artist");
  for (GtkWidget *l = lbl_now_playing; l; l = (l == lbl_now_playing ? lbl_now_artist : NULL)) {
    gtk_widget_set_halign(l, GTK_ALIGN_START);
    gtk_label_set_ellipsize(GTK_LABEL(l), PANGO_ELLIPSIZE_END);
    gtk_label_set_max_width_chars(GTK_LABEL(l), 24);
    gtk_box_append(GTK_BOX(texts), l);
  }
  gtk_box_append(GTK_BOX(now), cover_slot);
  gtk_box_append(GTK_BOX(now), texts);

  // Centre : contrôles + progression
  GtkWidget *center = gtk_box_new(GTK_ORIENTATION_VERTICAL, 4);
  GtkWidget *controls = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 14);
  gtk_widget_set_halign(controls, GTK_ALIGN_CENTER);

  GtkWidget *btn_shuffle = gtk_toggle_button_new();
  gtk_button_set_icon_name(GTK_BUTTON(btn_shuffle), "media-playlist-shuffle-symbolic");
  gtk_widget_add_css_class(btn_shuffle, "icon-button");
  gtk_widget_set_valign(btn_shuffle, GTK_ALIGN_CENTER);
  gtk_widget_set_tooltip_text(btn_shuffle, "Aléatoire");
  GtkWidget *btn_prev = icon_button("media-skip-backward-symbolic", "Précédent");
  btn_play = gtk_button_new_from_icon_name("media-playback-start-symbolic");
  gtk_widget_add_css_class(btn_play, "play-button");
  gtk_widget_set_tooltip_text(btn_play, "Lecture");
  GtkWidget *btn_next = icon_button("media-skip-forward-symbolic", "Suivant");
  GtkWidget *btn_stop = icon_button("media-playback-stop-symbolic", "Arrêter");

  g_signal_connect(btn_prev, "clicked", G_CALLBACK(on_prev_clicked), NULL);
  g_signal_connect(btn_play, "clicked", G_CALLBACK(on_play_pause_clicked), NULL);
  g_signal_connect(btn_next, "clicked", G_CALLBACK(on_next_clicked), NULL);
  g_signal_connect(btn_stop, "clicked", G_CALLBACK(on_stop_clicked), NULL);
  g_signal_connect(btn_shuffle, "toggled", G_CALLBACK(on_shuffle_toggled), NULL);

  gtk_box_append(GTK_BOX(controls), btn_shuffle);
  gtk_box_append(GTK_BOX(controls), btn_prev);
  gtk_box_append(GTK_BOX(controls), btn_play);
  gtk_box_append(GTK_BOX(controls), btn_next);
  gtk_box_append(GTK_BOX(controls), btn_stop);

  GtkWidget *progress_row = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 10);
  gtk_widget_set_size_request(progress_row, 460, -1);
  lbl_current_time = gtk_label_new("0:00");
  lbl_total_time = gtk_label_new("0:00");
  gtk_widget_add_css_class(lbl_current_time, "time");
  gtk_widget_add_css_class(lbl_total_time, "time");
  gtk_widget_set_size_request(lbl_current_time, 36, -1);
  gtk_widget_set_size_request(lbl_total_time, 36, -1);

  progress_scale = gtk_scale_new_with_range(GTK_ORIENTATION_HORIZONTAL, 0, 100, 1);
  gtk_widget_set_hexpand(progress_scale, TRUE);
  gtk_scale_set_draw_value(GTK_SCALE(progress_scale), FALSE);
  g_signal_connect(progress_scale, "change-value",
                   G_CALLBACK(on_progress_change_value), NULL);
  GtkGesture *press = gtk_gesture_click_new();
  gtk_gesture_single_set_button(GTK_GESTURE_SINGLE(press), GDK_BUTTON_PRIMARY);
  g_signal_connect_swapped(press, "pressed", G_CALLBACK(on_progress_button_press), NULL);
  g_signal_connect_swapped(press, "released", G_CALLBACK(on_progress_button_release), NULL);
  gtk_widget_add_controller(progress_scale, GTK_EVENT_CONTROLLER(press));

  gtk_box_append(GTK_BOX(progress_row), lbl_current_time);
  gtk_box_append(GTK_BOX(progress_row), progress_scale);
  gtk_box_append(GTK_BOX(progress_row), lbl_total_time);
  gtk_box_append(GTK_BOX(center), controls);
  gtk_box_append(GTK_BOX(center), progress_row);

  // Droite : volume
  GtkWidget *right = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 8);
  gtk_widget_set_size_request(right, 280, -1);
  gtk_widget_set_halign(right, GTK_ALIGN_END);
  GtkWidget *vol_icon = gtk_image_new_from_icon_name("audio-volume-high-symbolic");
  gtk_widget_add_css_class(vol_icon, "muted");
  volume_scale = gtk_scale_new_with_range(GTK_ORIENTATION_HORIZONTAL, 0, 100, 1);
  gtk_widget_add_css_class(volume_scale, "volume");
  gtk_widget_set_size_request(volume_scale, 110, -1);
  gtk_scale_set_draw_value(GTK_SCALE(volume_scale), FALSE);
  gtk_range_set_value(GTK_RANGE(volume_scale), 100);
  g_signal_connect(volume_scale, "value-changed", G_CALLBACK(on_volume_changed), NULL);
  gtk_widget_set_hexpand(right, FALSE);
  GtkWidget *spacer = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 0);
  gtk_widget_set_hexpand(spacer, TRUE);
  gtk_box_append(GTK_BOX(right), spacer);
  gtk_box_append(GTK_BOX(right), vol_icon);
  gtk_box_append(GTK_BOX(right), volume_scale);

  gtk_center_box_set_start_widget(GTK_CENTER_BOX(bar), now);
  gtk_center_box_set_center_widget(GTK_CENTER_BOX(bar), center);
  gtk_center_box_set_end_widget(GTK_CENTER_BOX(bar), right);
  return bar;
}

// --- Page Paramètres ---
static GtkWidget *build_settings_page(void) {
  GtkWidget *page = gtk_box_new(GTK_ORIENTATION_VERTICAL, 16);
  rose_page_margins(page);

  gtk_box_append(GTK_BOX(page), rose_page_header("Réglages", "Paramètres"));

  GtkWidget *card = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 12);
  gtk_widget_add_css_class(card, "card");
  gtk_widget_set_size_request(card, 480, -1);
  gtk_widget_set_halign(card, GTK_ALIGN_START);
  GtkWidget *texts = gtk_box_new(GTK_ORIENTATION_VERTICAL, 2);
  gtk_widget_set_hexpand(texts, TRUE);
  GtkWidget *t = gtk_label_new("Thème");
  gtk_widget_add_css_class(t, "now-title");
  GtkWidget *s = gtk_label_new("Rose Nuit (sombre), Papier & Encre (clair) ou Studio Graphite.");
  gtk_widget_add_css_class(s, "tile-sub");
  gtk_widget_set_halign(t, GTK_ALIGN_START);
  gtk_widget_set_halign(s, GTK_ALIGN_START);
  gtk_box_append(GTK_BOX(texts), t);
  gtk_box_append(GTK_BOX(texts), s);

  const char *names[N_THEMES + 1];
  for (int i = 0; i < N_THEMES; i++)
    names[i] = THEMES[i].name;
  names[N_THEMES] = NULL;
  theme_dropdown = gtk_drop_down_new_from_strings(names);
  gtk_widget_set_valign(theme_dropdown, GTK_ALIGN_CENTER);
  g_signal_connect(theme_dropdown, "notify::selected", G_CALLBACK(on_theme_selected), NULL);

  gtk_box_append(GTK_BOX(card), texts);
  gtk_box_append(GTK_BOX(card), theme_dropdown);
  gtk_box_append(GTK_BOX(page), card);
  return page;
}

// --- Helpers partagés par les pages ---
void rose_page_margins(GtkWidget *page) {
  gtk_widget_set_margin_top(page, 28);
  gtk_widget_set_margin_bottom(page, 20);
  gtk_widget_set_margin_start(page, 34);
  gtk_widget_set_margin_end(page, 34);
}

GtkWidget *rose_page_header(const char *eyebrow, const char *title) {
  GtkWidget *box = gtk_box_new(GTK_ORIENTATION_VERTICAL, 2);
  if (eyebrow) {
    char *up = g_utf8_strup(eyebrow, -1);
    GtkWidget *e = gtk_label_new(up);
    g_free(up);
    gtk_widget_add_css_class(e, "eyebrow");
    gtk_widget_set_halign(e, GTK_ALIGN_START);
    gtk_box_append(GTK_BOX(box), e);
  }
  GtkWidget *t = gtk_label_new(title);
  gtk_widget_add_css_class(t, "page-title");
  gtk_widget_set_halign(t, GTK_ALIGN_START);
  gtk_box_append(GTK_BOX(box), t);
  return box;
}

void window_create(GtkApplication *app) {
  load_css();

  GtkWidget *window = gtk_application_window_new(app);
  main_window = window;
  gtk_widget_add_css_class(window, "rose");
  gtk_window_set_title(GTK_WINDOW(window), "Rose");
  gtk_window_set_default_size(GTK_WINDOW(window), 1100, 720);

  GtkWidget *global_vbox = gtk_box_new(GTK_ORIENTATION_VERTICAL, 0);
  gtk_window_set_child(GTK_WINDOW(window), global_vbox);

  GtkWidget *main_layout = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 0);
  gtk_widget_set_vexpand(main_layout, TRUE);

  GtkWidget *content_area = gtk_stack_new();
  gtk_widget_add_css_class(content_area, "content");
  gtk_stack_set_transition_type(GTK_STACK(content_area),
                                GTK_STACK_TRANSITION_TYPE_CROSSFADE);
  gtk_stack_set_transition_duration(GTK_STACK(content_area), 150);
  gtk_widget_set_hexpand(content_area, TRUE);
  gtk_widget_set_vexpand(content_area, TRUE);

  // Pages
  gtk_stack_add_named(GTK_STACK(content_area), page_accueil_create(), "home");
  gtk_stack_add_named(GTK_STACK(content_area), page_get_current_library(), "library");
  gtk_stack_add_named(GTK_STACK(content_area), page_stats_create(), "stats");
  gtk_stack_add_named(GTK_STACK(content_area), page_equalizer_create(), "equalizer");
  gtk_stack_add_named(GTK_STACK(content_area), page_creator_create(), "creator");
  gtk_stack_add_named(GTK_STACK(content_area), build_settings_page(), "settings");

  gtk_box_append(GTK_BOX(main_layout), build_sidebar(content_area));
  gtk_box_append(GTK_BOX(main_layout), content_area);
  gtk_box_append(GTK_BOX(global_vbox), main_layout);
  gtk_box_append(GTK_BOX(global_vbox), build_player_bar());

  apply_theme(load_saved_theme(), false); // thème mémorisé (défaut : Rose Nuit)

  update_timer_id = g_timeout_add_seconds(1, update_progress, NULL);
  gtk_window_present(GTK_WINDOW(window));
}

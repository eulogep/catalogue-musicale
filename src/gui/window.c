#include "../../include/audio/lecteur.h"
#include "../../include/database/dao_musique.h"
#include "pages/pages.h"
#include <gtk/gtk.h>

static GtkWidget *progress_scale = NULL;
static GtkWidget *lbl_current_time = NULL;
static GtkWidget *lbl_total_time = NULL;
static GtkWidget *lbl_now_playing = NULL;
static GtkWidget *img_cover = NULL;
static GtkWidget *volume_scale = NULL;
static guint update_timer_id = 0;
static bool seeking = false;

// Update progress bar periodically
static gboolean update_progress(gpointer data) {
  if (seeking)
    return G_SOURCE_CONTINUE;

  // Update position counter
  lecteur_update_position();

  // STATS: Check if track changed (to increment play count)
  static char last_path[1024] = "";
  const char *current_path = lecteur_get_current_path();

  if (current_path && strcmp(last_path, current_path) != 0) {
    // New track started!
    strncpy(last_path, current_path, 1024);

    // Increment stats in DB
    g_print("📊 [STATS] Nouvelle lecture détectée : %s\n", current_path);
    dao_increment_play_count_by_path(current_path);
  } else if (!current_path) {
    // Stopped
    last_path[0] = '\0';
  }

  int position = lecteur_get_position();
  int duration = lecteur_get_duration();

  if (duration > 0) {
    double progress = (double)position / duration * 100.0;
    gtk_range_set_value(GTK_RANGE(progress_scale), progress);

    // Update time labels
    char current_str[16], total_str[16];
    snprintf(current_str, 16, "%d:%02d", position / 60, position % 60);
    snprintf(total_str, 16, "%d:%02d", duration / 60, duration % 60);

    gtk_label_set_text(GTK_LABEL(lbl_current_time), current_str);
    gtk_label_set_text(GTK_LABEL(lbl_total_time), total_str);
  }

  // Update now playing label
  const char *title = lecteur_get_current_title();
  if (title && lbl_now_playing) {
    gtk_label_set_text(GTK_LABEL(lbl_now_playing), title);
  }

  return G_SOURCE_CONTINUE;
}

// Callbacks boutons Play Bar
static void on_prev_clicked(GtkWidget *btn, gpointer data) {
  lecteur_control_prev();
}

static void on_play_pause_clicked(GtkWidget *btn, gpointer data) {
  lecteur_pause();
}

static void on_next_clicked(GtkWidget *btn, gpointer data) {
  lecteur_control_next();
}

static void on_stop_clicked(GtkWidget *btn, gpointer data) {
  lecteur_stop();
  if (lbl_now_playing)
    gtk_label_set_text(GTK_LABEL(lbl_now_playing), "Stopped");
}

static void on_shuffle_toggled(GtkToggleButton *btn, gpointer data) {
  bool active = gtk_toggle_button_get_active(btn);
  lecteur_set_shuffle(active);
}

// Progress bar seek callback
static void on_progress_change_value(GtkRange *range, GtkScrollType scroll,
                                     gdouble value, gpointer data) {
  int duration = lecteur_get_duration();
  if (duration > 0) {
    int seek_pos = (int)(value / 100.0 * duration);
    lecteur_seek(seek_pos);
  }
}

static gboolean on_progress_button_press(GtkWidget *widget, gpointer data) {
  seeking = true;
  return FALSE;
}

static gboolean on_progress_button_release(GtkWidget *widget, gpointer data) {
  seeking = false;
  return FALSE;
}

// Volume slider callback
static void on_volume_changed(GtkRange *range, gpointer data) {
  double value = gtk_range_get_value(range);
  lecteur_set_volume((int)value);
}

// --- GLOBALS ---
static GtkCssProvider *css_provider = NULL;
static GtkWidget *main_window = NULL;

static void toggle_dark_mode(GtkSwitch *sw, gboolean state, gpointer data) {
  if (state) {
    gtk_widget_add_css_class(main_window, "dark-theme");
    g_print("🌙 Dark Mode: ON\n");
  } else {
    gtk_widget_remove_css_class(main_window, "dark-theme");
    g_print("☀️ Dark Mode: OFF\n");
  }
}

static void load_css() {
  css_provider = gtk_css_provider_new();
  gtk_css_provider_load_from_path(css_provider, "src/gui/style.css");

  // Apply to screen
  GdkDisplay *display = gdk_display_get_default();
  gtk_style_context_add_provider_for_display(
      display, GTK_STYLE_PROVIDER(css_provider),
      GTK_STYLE_PROVIDER_PRIORITY_APPLICATION);
}

void window_create(GtkApplication *app) {
  load_css(); // Load styles

  GtkWidget *window = gtk_application_window_new(app);
  main_window = window; // Save for generic access
  gtk_window_set_title(GTK_WINDOW(window), "Music Catalog");
  gtk_window_set_default_size(GTK_WINDOW(window), 1000, 700);

  // --- LAYOUT GLOBAL (Vertical) ---
  GtkWidget *global_vbox = gtk_box_new(GTK_ORIENTATION_VERTICAL, 0);
  gtk_window_set_child(GTK_WINDOW(window), global_vbox);

  // --- PARTIE HAUTE (Template) ---
  GtkWidget *main_layout = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 0);
  gtk_widget_set_vexpand(main_layout, TRUE);

  // Navbar
  GtkWidget *content_area = gtk_stack_new();
  gtk_stack_set_transition_type(GTK_STACK(content_area),
                                GTK_STACK_TRANSITION_TYPE_SLIDE_UP_DOWN);
  gtk_widget_set_hexpand(content_area, TRUE);
  gtk_widget_set_vexpand(content_area, TRUE);

  GtkWidget *navbar = gtk_stack_sidebar_new();
  gtk_stack_sidebar_set_stack(GTK_STACK_SIDEBAR(navbar),
                              GTK_STACK(content_area));

  gtk_box_append(GTK_BOX(main_layout), navbar);
  gtk_box_append(GTK_BOX(main_layout),
                 gtk_separator_new(GTK_ORIENTATION_VERTICAL));
  gtk_box_append(GTK_BOX(main_layout), content_area);

  gtk_box_append(GTK_BOX(global_vbox), main_layout);

  // --- LIGNE SEPARATION ---
  gtk_box_append(GTK_BOX(global_vbox),
                 gtk_separator_new(GTK_ORIENTATION_HORIZONTAL));

  // --- PLAY BAR (Enhanced) ---
  GtkWidget *play_bar_vbox = gtk_box_new(GTK_ORIENTATION_VERTICAL, 5);
  gtk_widget_set_margin_top(play_bar_vbox, 10);
  gtk_widget_set_margin_bottom(play_bar_vbox, 10);
  gtk_widget_set_margin_start(play_bar_vbox, 20);
  gtk_widget_set_margin_end(play_bar_vbox, 20);

  // Progress bar row
  GtkWidget *progress_row = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 10);

  lbl_current_time = gtk_label_new("0:00");
  gtk_widget_set_size_request(lbl_current_time, 50, -1);

  progress_scale =
      gtk_scale_new_with_range(GTK_ORIENTATION_HORIZONTAL, 0, 100, 1);
  gtk_widget_set_hexpand(progress_scale, TRUE);
  gtk_scale_set_draw_value(GTK_SCALE(progress_scale), FALSE);
  g_signal_connect(progress_scale, "change-value",
                   G_CALLBACK(on_progress_change_value), NULL);

  GtkGesture *press_gesture = gtk_gesture_click_new();
  gtk_gesture_single_set_button(GTK_GESTURE_SINGLE(press_gesture),
                                GDK_BUTTON_PRIMARY);
  g_signal_connect_swapped(press_gesture, "pressed",
                           G_CALLBACK(on_progress_button_press), NULL);
  g_signal_connect_swapped(press_gesture, "released",
                           G_CALLBACK(on_progress_button_release), NULL);
  gtk_widget_add_controller(progress_scale,
                            GTK_EVENT_CONTROLLER(press_gesture));

  lbl_total_time = gtk_label_new("0:00");
  gtk_widget_set_size_request(lbl_total_time, 50, -1);

  gtk_box_append(GTK_BOX(progress_row), lbl_current_time);
  gtk_box_append(GTK_BOX(progress_row), progress_scale);
  gtk_box_append(GTK_BOX(progress_row), lbl_total_time);

  // Controls row
  GtkWidget *controls_row = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 10);

  // Playback buttons
  GtkWidget *btn_shuffle = gtk_toggle_button_new();
  gtk_button_set_icon_name(GTK_BUTTON(btn_shuffle), "media-playlist-shuffle");

  GtkWidget *btn_prev = gtk_button_new_from_icon_name("media-skip-backward");
  GtkWidget *btn_play = gtk_button_new_from_icon_name("media-playback-start");
  GtkWidget *btn_stop = gtk_button_new_from_icon_name("media-playback-stop");
  GtkWidget *btn_next = gtk_button_new_from_icon_name("media-skip-forward");

  g_signal_connect(btn_prev, "clicked", G_CALLBACK(on_prev_clicked), NULL);
  g_signal_connect(btn_play, "clicked", G_CALLBACK(on_play_pause_clicked),
                   NULL);
  g_signal_connect(btn_next, "clicked", G_CALLBACK(on_next_clicked), NULL);
  g_signal_connect(btn_stop, "clicked", G_CALLBACK(on_stop_clicked), NULL);
  g_signal_connect(btn_shuffle, "toggled", G_CALLBACK(on_shuffle_toggled),
                   NULL);

  // Now playing label
  lbl_now_playing = gtk_label_new("Ready to play");
  gtk_widget_set_hexpand(lbl_now_playing, TRUE);
  gtk_label_set_ellipsize(GTK_LABEL(lbl_now_playing), PANGO_ELLIPSIZE_END);

  // Cover Image
  img_cover = gtk_image_new_from_icon_name("audio-x-generic");
  gtk_image_set_pixel_size(GTK_IMAGE(img_cover), 48);

  // Volume control
  GtkWidget *volume_icon = gtk_image_new_from_icon_name("audio-volume-high");
  volume_scale =
      gtk_scale_new_with_range(GTK_ORIENTATION_HORIZONTAL, 0, 100, 1);
  gtk_widget_set_size_request(volume_scale, 100, -1);
  gtk_scale_set_draw_value(GTK_SCALE(volume_scale), FALSE);
  gtk_range_set_value(GTK_RANGE(volume_scale), 100);
  g_signal_connect(volume_scale, "value-changed", G_CALLBACK(on_volume_changed),
                   NULL);

  gtk_box_append(GTK_BOX(controls_row), btn_shuffle);
  gtk_box_append(GTK_BOX(controls_row),
                 gtk_separator_new(GTK_ORIENTATION_VERTICAL));
  gtk_box_append(GTK_BOX(controls_row), btn_prev);
  gtk_box_append(GTK_BOX(controls_row), btn_play);
  gtk_box_append(GTK_BOX(controls_row), btn_stop);
  gtk_box_append(GTK_BOX(controls_row), btn_next);

  // Layout for Now Playing (Image + Title)
  GtkWidget *now_playing_box = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 10);
  gtk_widget_set_hexpand(now_playing_box, TRUE);
  gtk_box_append(GTK_BOX(now_playing_box), img_cover);
  gtk_box_append(GTK_BOX(now_playing_box), lbl_now_playing);

  gtk_box_append(GTK_BOX(controls_row), now_playing_box);

  gtk_box_append(GTK_BOX(controls_row), volume_icon);
  gtk_box_append(GTK_BOX(controls_row), volume_scale);

  gtk_box_append(GTK_BOX(play_bar_vbox), progress_row);
  gtk_box_append(GTK_BOX(play_bar_vbox), controls_row);

  gtk_box_append(GTK_BOX(global_vbox), play_bar_vbox);

  // --- INJECTION DES PAGES ---
  GtkWidget *p_home = page_accueil_create();
  gtk_stack_add_titled(GTK_STACK(content_area), p_home, "home", "Accueil");

  GtkWidget *p_playlist = page_get_current_library();
  gtk_stack_add_titled(GTK_STACK(content_area), p_playlist, "playlists",
                       "Playlists");

  GtkWidget *p_stats = page_stats_create();
  gtk_stack_add_titled(GTK_STACK(content_area), p_stats, "stats",
                       "Statistiques");

  GtkWidget *p_eq = page_equalizer_create();
  gtk_stack_add_titled(GTK_STACK(content_area), p_eq, "equalizer", "Equalizer");

  // --- PAGE PARAMETRES (SETTINGS) ---
  GtkWidget *p_settings = gtk_box_new(GTK_ORIENTATION_VERTICAL, 20);
  gtk_widget_set_margin_top(p_settings, 20);
  gtk_widget_set_margin_start(p_settings, 20);

  GtkWidget *lbl_set = gtk_label_new("Paramètres de l'application");
  gtk_widget_add_css_class(lbl_set, "title-1");
  gtk_box_append(GTK_BOX(p_settings), lbl_set);

  // Row Dark Mode
  GtkWidget *row_dark = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 10);
  GtkWidget *lbl_dark = gtk_label_new("Mode Sombre");
  GtkWidget *switch_dark = gtk_switch_new();

  g_signal_connect(switch_dark, "state-set", G_CALLBACK(toggle_dark_mode),
                   NULL);

  gtk_box_append(GTK_BOX(row_dark), lbl_dark);
  gtk_box_append(GTK_BOX(row_dark), switch_dark);

  gtk_box_append(GTK_BOX(p_settings), row_dark);

  gtk_stack_add_titled(GTK_STACK(content_area), p_settings, "settings",
                       "Paramètres");

  // --- PAGE CREATEUR ---
  GtkWidget *p_creator = page_creator_create();
  gtk_stack_add_titled(GTK_STACK(content_area), p_creator, "creator",
                       "Créateur");

  // Start update timer (update every second)
  update_timer_id = g_timeout_add_seconds(1, update_progress, NULL);

  gtk_window_present(GTK_WINDOW(window));
}

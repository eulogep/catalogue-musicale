#include "pages.h"
#include "app_context.h"
#include "audio/lecteur.h"
#include "database/dao_musique.h"
#include "gui/rose_ui.h"
#include <gtk/gtk.h>
#include <stdlib.h>

// Accueil : salutation, recherche rapide, chiffres clés, derniers ajouts.

#define HOME_TILES 5

typedef struct {
  GtkWidget *grid;
  int count;
} TilesCtx;

static void on_tile_clicked(GtkGestureClick *g, int n, double x, double y,
                            gpointer path) {
  (void)g; (void)n; (void)x; (void)y;
  if (path && lecteur_chemin_valide(path))
    lecteur_jouer(path);
}

static void free_path(gpointer data, GClosure *closure) {
  (void)closure;
  g_free(data);
}

static void add_tile(int id, const char *titre, const char *artiste, int duree,
                     const char *chemin, void *user_data) {
  (void)duree;
  TilesCtx *ctx = user_data;
  if (ctx->count >= HOME_TILES)
    return;
  ctx->count++;

  GtkWidget *tile = gtk_box_new(GTK_ORIENTATION_VERTICAL, 0);
  gtk_widget_set_size_request(tile, 140, -1);
  gtk_widget_set_cursor_from_name(tile, "pointer");
  char *cover = dao_get_album_cover(id);
  gtk_box_append(GTK_BOX(tile), rose_cover_new(titre, cover, 140));
  free(cover);

  GtkWidget *t = gtk_label_new(titre ? titre : "Sans titre");
  gtk_widget_add_css_class(t, "tile-title");
  GtkWidget *a = gtk_label_new(artiste ? artiste : "Artiste inconnu");
  gtk_widget_add_css_class(a, "tile-sub");
  for (GtkWidget *l = t; l; l = (l == t ? a : NULL)) {
    gtk_widget_set_halign(l, GTK_ALIGN_START);
    gtk_label_set_ellipsize(GTK_LABEL(l), PANGO_ELLIPSIZE_END);
    gtk_label_set_max_width_chars(GTK_LABEL(l), 16);
    gtk_box_append(GTK_BOX(tile), l);
  }

  GtkGesture *click = gtk_gesture_click_new();
  g_signal_connect_data(click, "released", G_CALLBACK(on_tile_clicked),
                        g_strdup(chemin), free_path, 0);
  gtk_widget_add_controller(tile, GTK_EVENT_CONTROLLER(click));

  gtk_flow_box_append(GTK_FLOW_BOX(ctx->grid), tile);
}

static GtkWidget *stat_card(const char *value, const char *label) {
  GtkWidget *card = gtk_box_new(GTK_ORIENTATION_VERTICAL, 0);
  gtk_widget_add_css_class(card, "stat-card");
  gtk_widget_set_size_request(card, 130, -1);
  GtkWidget *v = gtk_label_new(value);
  gtk_widget_add_css_class(v, "stat-value");
  GtkWidget *l = gtk_label_new(label);
  gtk_widget_add_css_class(l, "stat-label");
  gtk_widget_set_halign(v, GTK_ALIGN_START);
  gtk_widget_set_halign(l, GTK_ALIGN_START);
  gtk_box_append(GTK_BOX(card), v);
  gtk_box_append(GTK_BOX(card), l);
  return card;
}

static const char *greeting(void) {
  GDateTime *now = g_date_time_new_now_local();
  int h = g_date_time_get_hour(now);
  g_date_time_unref(now);
  if (h >= 5 && h < 12)
    return "Bonjour";
  if (h >= 12 && h < 18)
    return "Bon après-midi";
  return "Bonsoir";
}

// Entrée dans la recherche de l'accueil : ouvre la Bibliothèque filtrée
static void on_home_search_activate(GtkSearchEntry *entry, gpointer data) {
  (void)data;
  const char *text = gtk_editable_get_text(GTK_EDITABLE(entry));
  if (!text || !*text)
    return;
  char *query = g_strdup(text);
  rose_navigate("library");
  page_library_search(query);
  g_free(query);
}

static GtkWidget *build_home_content(void) {
  GtkWidget *box = gtk_box_new(GTK_ORIENTATION_VERTICAL, 16);
  rose_page_margins(box);

  gtk_box_append(GTK_BOX(box), rose_page_header(greeting(), "Ta musique, chez toi."));

  GtkWidget *search = gtk_search_entry_new();
  g_object_set(search, "placeholder-text",
               "Rechercher un titre, un artiste, un album… (Entrée)", NULL);
  g_signal_connect(search, "activate", G_CALLBACK(on_home_search_activate), NULL);
  gtk_widget_set_size_request(search, 520, -1);
  gtk_widget_set_halign(search, GTK_ALIGN_START);
  gtk_box_append(GTK_BOX(box), search);

  // Chiffres clés (lus dans la base locale)
  GtkWidget *stats = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 12);
  char buf[32];
  snprintf(buf, sizeof buf, "%d", dao_count("Musique"));
  gtk_box_append(GTK_BOX(stats), stat_card(buf, "titres"));
  snprintf(buf, sizeof buf, "%d", dao_count("Album"));
  gtk_box_append(GTK_BOX(stats), stat_card(buf, "albums"));
  snprintf(buf, sizeof buf, "%d", dao_count("Artiste"));
  gtk_box_append(GTK_BOX(stats), stat_card(buf, "artistes"));
  int secs = dao_get_total_play_time();
  if (secs >= 3600)
    snprintf(buf, sizeof buf, "%d h %02d", secs / 3600, (secs % 3600) / 60);
  else
    snprintf(buf, sizeof buf, "%d min", secs / 60);
  gtk_box_append(GTK_BOX(stats), stat_card(buf, "de musique"));
  gtk_box_append(GTK_BOX(box), stats);

  // Derniers ajouts
  GtkWidget *sec = gtk_label_new("Ajoutés récemment");
  gtk_widget_add_css_class(sec, "section-title");
  gtk_widget_set_halign(sec, GTK_ALIGN_START);
  gtk_box_append(GTK_BOX(box), sec);

  GtkWidget *grid = gtk_flow_box_new();
  gtk_flow_box_set_selection_mode(GTK_FLOW_BOX(grid), GTK_SELECTION_NONE);
  gtk_flow_box_set_homogeneous(GTK_FLOW_BOX(grid), TRUE);
  gtk_flow_box_set_column_spacing(GTK_FLOW_BOX(grid), 18);
  gtk_flow_box_set_row_spacing(GTK_FLOW_BOX(grid), 18);
  gtk_flow_box_set_max_children_per_line(GTK_FLOW_BOX(grid), HOME_TILES);
  gtk_widget_set_halign(grid, GTK_ALIGN_START);

  TilesCtx ctx = {grid, 0};
  dao_loop_musiques(add_tile, &ctx); // trié du plus récent au plus ancien

  if (ctx.count == 0) {
    GtkWidget *empty = gtk_label_new(
        "Ta bibliothèque est vide. Va dans Bibliothèque → + → Importer musique.");
    gtk_widget_add_css_class(empty, "empty-state");
    gtk_widget_set_halign(empty, GTK_ALIGN_START);
    gtk_box_append(GTK_BOX(box), empty);
    g_object_ref_sink(grid);
    g_object_unref(grid);
  } else {
    gtk_box_append(GTK_BOX(box), grid);
  }

  return box;
}

// Reconstruit l'accueil à chaque affichage : chiffres et derniers ajouts à jour
// après un import, sans redémarrer l'appli.
static void on_home_map(GtkWidget *scroll, gpointer data) {
  (void)data;
  gtk_scrolled_window_set_child(GTK_SCROLLED_WINDOW(scroll), build_home_content());
}

GtkWidget *page_accueil_create() {
  GtkWidget *scroll = gtk_scrolled_window_new();
  gtk_scrolled_window_set_policy(GTK_SCROLLED_WINDOW(scroll),
                                 GTK_POLICY_NEVER, GTK_POLICY_AUTOMATIC);
  gtk_scrolled_window_set_child(GTK_SCROLLED_WINDOW(scroll), build_home_content());
  g_signal_connect(scroll, "map", G_CALLBACK(on_home_map), NULL);
  return scroll;
}

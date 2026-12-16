#include "../../../include/database/dao_musique.h"
#include "../../../include/gui/rose_ui.h"
#include <gtk/gtk.h>

// --- CALLBACKS ---
static void add_stat_row(int id, const char *titre, const char *artiste,
                         int duree, const char *chemin, void *user_data) {
  GtkWidget *list_box = GTK_WIDGET(user_data);

  char texte[256];
  // Retrieve play count for display? The generic callback doesn't pass it.
  // We might need a specialized callback or just fetch it here (inefficient but
  // works)
  int count = dao_get_play_count(id);

  char *t_esc = g_markup_escape_text(titre ? titre : "Inconnu", -1);
  char *a_esc = g_markup_escape_text(artiste ? artiste : "Inconnu", -1);
  snprintf(texte, 256, "<b>%s</b>\n<small>%s · écouté %d fois</small>", t_esc,
           a_esc, count);
  g_free(t_esc);
  g_free(a_esc);

  GtkWidget *row = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 14);
  (void)duree; (void)chemin;
  gtk_box_append(GTK_BOX(row), rose_cover_new(titre, NULL, 40));
  GtkWidget *label = gtk_label_new(NULL);
  gtk_label_set_markup(GTK_LABEL(label), texte);

  gtk_box_append(GTK_BOX(row), label);
  gtk_list_box_append(GTK_LIST_BOX(list_box), row);
}

// --- CREATION ---
GtkWidget *page_stats_create() {
  GtkWidget *scroll = gtk_scrolled_window_new();
  gtk_scrolled_window_set_policy(GTK_SCROLLED_WINDOW(scroll), GTK_POLICY_NEVER,
                                 GTK_POLICY_AUTOMATIC);
  GtkWidget *vbox = gtk_box_new(GTK_ORIENTATION_VERTICAL, 12);
  rose_page_margins(vbox);
  gtk_scrolled_window_set_child(GTK_SCROLLED_WINDOW(scroll), vbox);

  gtk_box_append(GTK_BOX(vbox), rose_page_header("Tes écoutes", "Statistiques"));

  // Top Tracks
  GtkWidget *lbl_top = gtk_label_new("Top 10 des titres les plus écoutés");
  gtk_widget_add_css_class(lbl_top, "section-title");
  gtk_widget_set_halign(lbl_top, GTK_ALIGN_START);
  gtk_box_append(GTK_BOX(vbox), lbl_top);

  GtkWidget *list_top = gtk_list_box_new();
  gtk_widget_add_css_class(list_top, "content-view");
  dao_get_top_tracks(add_stat_row, list_top, 10);
  gtk_box_append(GTK_BOX(vbox), list_top);

  // Recent Tracks
  GtkWidget *lbl_recent = gtk_label_new("Écoutés récemment");
  gtk_widget_add_css_class(lbl_recent, "section-title");
  gtk_widget_set_halign(lbl_recent, GTK_ALIGN_START);
  gtk_box_append(GTK_BOX(vbox), lbl_recent);

  GtkWidget *list_recent = gtk_list_box_new();
  gtk_widget_add_css_class(list_recent, "content-view");
  dao_get_recent_tracks(add_stat_row, list_recent, 10);
  gtk_box_append(GTK_BOX(vbox), list_recent);

  return scroll;
}

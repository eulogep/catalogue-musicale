#include "../../../include/database/dao_musique.h"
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

  snprintf(texte, 256, "<b>%s</b> - %s\n<small>Écouté %d fois</small>", titre,
           artiste, count);

  GtkWidget *row = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 10);
  GtkWidget *label = gtk_label_new(NULL);
  gtk_label_set_markup(GTK_LABEL(label), texte);

  gtk_box_append(GTK_BOX(row), label);
  gtk_list_box_append(GTK_LIST_BOX(list_box), row);
}

// --- CREATION ---
GtkWidget *page_stats_create() {
  GtkWidget *vbox = gtk_box_new(GTK_ORIENTATION_VERTICAL, 20);
  gtk_widget_set_margin_top(vbox, 20);
  gtk_widget_set_margin_start(vbox, 20);
  gtk_widget_set_margin_end(vbox, 20);

  GtkWidget *label_title = gtk_label_new(NULL);
  gtk_label_set_markup(
      GTK_LABEL(label_title),
      "<span size='xx-large' weight='bold'>Statistiques</span>");
  gtk_box_append(GTK_BOX(vbox), label_title);

  // Top Tracks
  GtkWidget *lbl_top = gtk_label_new("<b>Top 10 Titres les plus écoutés</b>");
  gtk_label_set_use_markup(GTK_LABEL(lbl_top), TRUE);
  gtk_widget_set_halign(lbl_top, GTK_ALIGN_START);
  gtk_box_append(GTK_BOX(vbox), lbl_top);

  GtkWidget *list_top = gtk_list_box_new();
  gtk_widget_add_css_class(list_top, "content-view");
  dao_get_top_tracks(add_stat_row, list_top, 10);
  gtk_box_append(GTK_BOX(vbox), list_top);

  // Recent Tracks
  GtkWidget *lbl_recent = gtk_label_new("<b>Récemment écoutés</b>");
  gtk_label_set_use_markup(GTK_LABEL(lbl_recent), TRUE);
  gtk_widget_set_halign(lbl_recent, GTK_ALIGN_START);
  gtk_box_append(GTK_BOX(vbox), lbl_recent);

  GtkWidget *list_recent = gtk_list_box_new();
  gtk_widget_add_css_class(list_recent, "content-view");
  dao_get_recent_tracks(add_stat_row, list_recent, 10);
  gtk_box_append(GTK_BOX(vbox), list_recent);

  // Refresh button
  GtkWidget *btn_refresh = gtk_button_new_with_label("Actualiser");
  // Simple way to refresh: just destroy and recreate?
  // For now, static load is fine.

  return vbox;
}

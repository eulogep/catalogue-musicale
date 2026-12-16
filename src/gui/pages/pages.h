#ifndef PAGES_H
#define PAGES_H

#include "app_context.h"
#include <gtk/gtk.h>

GtkWidget *page_accueil_create();
GtkWidget *page_get_current_library();
void page_library_search(const char *text);
GtkWidget *page_playlist_details_create(int playlist_id,
                                        const char *nom_playlist);
GtkWidget *page_stats_create();
GtkWidget *page_equalizer_create();
GtkWidget *page_creator_create();

#endif
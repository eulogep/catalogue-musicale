#ifndef ROSE_UI_H
#define ROSE_UI_H

#include <gtk/gtk.h>

// Petits composants partagés par les pages (voir src/gui/window.c).
GtkWidget *rose_cover_new(const char *title, const char *image_path, int size);
void rose_page_margins(GtkWidget *page);
GtkWidget *rose_page_header(const char *eyebrow, const char *title);
// Affiche une page (home, library, stats, ...) et met à jour la barre latérale
void rose_navigate(const char *page);

#endif

#ifndef WINDOW_H
#define WINDOW_H

#include "app_context.h"
#include <gtk/gtk.h>


/**
 * @brief Lance la fenêtre principale de l'application.
 * @param app L'instance GtkApplication.
 */
void window_create(GtkApplication *app);

#endif // WINDOW_H
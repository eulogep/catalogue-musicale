#ifndef DIALOGS_H
#define DIALOGS_H

#include <gtk/gtk.h>
#include "app_context.h"

/**
 * @brief Ouvre la fenêtre de dialogue pour ajouter un artiste.
 * @param parent La fenêtre principale (pour centrer le dialogue dessus).
 * @param ctx Le contexte de l'application (pour accéder à la BDD).
 */
void ui_show_dialog_add_artiste(GtkWindow* parent, AppContext* ctx);

// Callback pour récuperer le texte saisi
typedef void (*InputDialogCallback)(const char *text, void *user_data);

// Affiche une boite de dialogue simple avec un champ texte
void ui_show_input_dialog(GtkWindow *parent, const char *title, InputDialogCallback callback, void *user_data);

#endif // DIALOGS_H
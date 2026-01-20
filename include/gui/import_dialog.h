#ifndef IMPORT_DIALOG_H
#define IMPORT_DIALOG_H

#include <gtk/gtk.h>

// Affiche la boîte de dialogue d'importation
// parent: La fenêtre parente (pour le modal)
// on_success_callback: Fonction appelée quand l'import est réussi (pour rafraîchir l'UI)
typedef void (*ImportSuccessCallback)(void *user_data);

void ui_show_import_dialog(GtkWindow *parent, ImportSuccessCallback callback, void *user_data);

#endif

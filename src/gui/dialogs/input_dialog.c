#include <gtk/gtk.h>
#include "../../../include/gui/dialog.h"

// Structure pour passer les données au callback
typedef struct {
    GtkWidget *entry;
    GtkWidget *dialog;
    InputDialogCallback callback;
    void *user_data;
} InputDialogData;

static void on_input_response(GtkDialog *dialog, int response, gpointer user_data) {
    InputDialogData *data = (InputDialogData*)user_data;
    
    if (response == GTK_RESPONSE_ACCEPT) {
        GtkEditable *editable = GTK_EDITABLE(data->entry);
        const char *text = gtk_editable_get_text(editable);
        if (text && strlen(text) > 0) {
            data->callback(text, data->user_data);
        }
    }
    
    gtk_window_destroy(GTK_WINDOW(dialog));
    g_free(data);
}

void ui_show_input_dialog(GtkWindow *parent, const char *title, InputDialogCallback callback, void *user_data) {
    GtkWidget *dialog = gtk_dialog_new_with_buttons(title, parent, 
                                                    GTK_DIALOG_MODAL,
                                                    "_Annuler", GTK_RESPONSE_CANCEL,
                                                    "_Créer", GTK_RESPONSE_ACCEPT,
                                                    NULL);

    GtkWidget *content_area = gtk_dialog_get_content_area(GTK_DIALOG(dialog));
    GtkWidget *entry = gtk_entry_new();
    gtk_entry_set_placeholder_text(GTK_ENTRY(entry), "Nom...");
    gtk_entry_set_activates_default(GTK_ENTRY(entry), TRUE);
    
    gtk_box_append(GTK_BOX(content_area), entry);
    gtk_widget_set_margin_top(entry, 10);
    gtk_widget_set_margin_bottom(entry, 10);
    gtk_widget_set_margin_start(entry, 10);
    gtk_widget_set_margin_end(entry, 10);
    
    // Pour que "Entrée" valide le dialog
    gtk_window_set_default_widget(GTK_WINDOW(dialog), content_area); // Astuce GTK4 pour le focus

    InputDialogData *data = g_malloc(sizeof(InputDialogData));
    data->entry = entry;
    data->dialog = dialog;
    data->callback = callback;
    data->user_data = user_data;

    g_signal_connect(dialog, "response", G_CALLBACK(on_input_response), data);

    gtk_widget_set_visible(dialog, TRUE);
}

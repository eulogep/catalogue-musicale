#include <gtk/gtk.h>
#include <string.h>
#include <stdlib.h>
#include "gui/import_dialog.h"
#include "models/musique.h"
#include "database/dao_musique.h"
#include "database/dao_paroles.h"
#include "database/dao_genre.h"
#include "database/dao_playlist.h"
#include "services/metadata.h"

typedef struct {
    GtkWidget *dialog;
    GtkWidget *entry_titre;
    GtkWidget *entry_artiste;
    GtkWidget *entry_album;
    GtkWidget *entry_genre; 
    GtkWidget *entry_annee;
    
    // Labels pour afficher le chemin choisi
    GtkWidget *lbl_audio_path;
    GtkWidget *lbl_lyrics_path;
    
    char chemin_audio[1024];
    char chemin_paroles[1024];
    int duree_estimee;

    ImportSuccessCallback callback;
    void *user_data;
} ImportDialogData;

// --- CALLBACKS FICHIERS (AUDIO) ---
static void on_audio_file_response(GtkDialog *dialog, int response, gpointer user_data) {
    ImportDialogData *data = (ImportDialogData*)user_data;
    if (response == GTK_RESPONSE_ACCEPT) {
        GtkFileChooser *chooser = GTK_FILE_CHOOSER(dialog);
        GFile *file = gtk_file_chooser_get_file(chooser);
        if (file) {
            char *path = g_file_get_path(file);
            if (path) {
                strncpy(data->chemin_audio, path, 1023);
                // Mise à jour UI
                char *basename = g_path_get_basename(path);
                gtk_label_set_text(GTK_LABEL(data->lbl_audio_path), basename);
                g_free(basename);

                // Extraction Métadonnées
                Musique m;
                extraire_metadonnees(path, &m);
                
                gtk_editable_set_text(GTK_EDITABLE(data->entry_titre), m.titre);
                gtk_editable_set_text(GTK_EDITABLE(data->entry_artiste), m.artiste);
                gtk_editable_set_text(GTK_EDITABLE(data->entry_album), m.album);
                gtk_editable_set_text(GTK_EDITABLE(data->entry_genre), m.genre);
                
                char buffer_annee[16];
                snprintf(buffer_annee, 16, "%d", m.annee);
                gtk_editable_set_text(GTK_EDITABLE(data->entry_annee), m.annee > 0 ? buffer_annee : "");
                
                data->duree_estimee = m.duree;
                
                g_free(path);
            }
            g_object_unref(file);
        }
    }
    gtk_window_destroy(GTK_WINDOW(dialog));
}

static void on_btn_choose_audio_clicked(GtkWidget *btn, gpointer user_data) {
    ImportDialogData *data = (ImportDialogData*)user_data;
    GtkWidget *dialog = gtk_file_chooser_dialog_new("Choisir Audio",
                                                    GTK_WINDOW(data->dialog),
                                                    GTK_FILE_CHOOSER_ACTION_OPEN,
                                                    "_Annuler", GTK_RESPONSE_CANCEL,
                                                    "_Ouvrir", GTK_RESPONSE_ACCEPT,
                                                    NULL);
    gtk_window_set_modal(GTK_WINDOW(dialog), TRUE);
    g_signal_connect(dialog, "response", G_CALLBACK(on_audio_file_response), data);
    gtk_widget_set_visible(dialog, TRUE);
}

// --- CALLBACKS FICHIERS (PAROLES) ---
static void on_lyrics_file_response(GtkDialog *dialog, int response, gpointer user_data) {
    ImportDialogData *data = (ImportDialogData*)user_data;
    if (response == GTK_RESPONSE_ACCEPT) {
        GtkFileChooser *chooser = GTK_FILE_CHOOSER(dialog);
        GFile *file = gtk_file_chooser_get_file(chooser);
        if (file) {
            char *path = g_file_get_path(file);
            if (path) {
                strncpy(data->chemin_paroles, path, 1023);
                char *basename = g_path_get_basename(path);
                gtk_label_set_text(GTK_LABEL(data->lbl_lyrics_path), basename);
                g_free(basename);
                g_free(path);
            }
            g_object_unref(file);
        }
    }
    gtk_window_destroy(GTK_WINDOW(dialog));
}

static void on_btn_choose_lyrics_clicked(GtkWidget *btn, gpointer user_data) {
    ImportDialogData *data = (ImportDialogData*)user_data;
    GtkWidget *dialog = gtk_file_chooser_dialog_new("Choisir Paroles",
                                                    GTK_WINDOW(data->dialog),
                                                    GTK_FILE_CHOOSER_ACTION_OPEN,
                                                    "_Annuler", GTK_RESPONSE_CANCEL,
                                                    "_Ouvrir", GTK_RESPONSE_ACCEPT,
                                                    NULL);
    gtk_window_set_modal(GTK_WINDOW(dialog), TRUE);
    g_signal_connect(dialog, "response", G_CALLBACK(on_lyrics_file_response), data);
    gtk_widget_set_visible(dialog, TRUE);
}

// --- SAUVEGARDE ---
static void on_save_clicked(GtkWidget *btn, gpointer user_data) {
    ImportDialogData *data = (ImportDialogData*)user_data;
    
    const char *titre = gtk_editable_get_text(GTK_EDITABLE(data->entry_titre));
    const char *artiste = gtk_editable_get_text(GTK_EDITABLE(data->entry_artiste));
    const char *album = gtk_editable_get_text(GTK_EDITABLE(data->entry_album));
    const char *genre = gtk_editable_get_text(GTK_EDITABLE(data->entry_genre));
    const char *annee_str = gtk_editable_get_text(GTK_EDITABLE(data->entry_annee));
    int annee = atoi(annee_str);

    if (strlen(data->chemin_audio) == 0) {
        GtkWidget *msg = gtk_message_dialog_new(GTK_WINDOW(data->dialog), GTK_DIALOG_MODAL, GTK_MESSAGE_ERROR, GTK_BUTTONS_OK, "Veuillez sélectionner un fichier audio.");
        g_signal_connect_swapped(msg, "response", G_CALLBACK(gtk_window_destroy), msg);
        gtk_widget_set_visible(msg, TRUE);
        return;
    }

    dao_ajouter_musique(titre, artiste, album, genre, annee, data->duree_estimee, data->chemin_audio);

    if (strlen(data->chemin_paroles) > 0) {
         printf("📝 [IMPORT] Paroles : %s\n", data->chemin_paroles);
         // Todo: Implement linking
    }

    if (data->callback) {
        data->callback(data->user_data);
    }
    
    gtk_window_destroy(GTK_WINDOW(data->dialog));
}

void ui_show_import_dialog(GtkWindow *parent, ImportSuccessCallback callback, void *user_data) {
    GtkWidget *dialog = gtk_window_new();
    gtk_window_set_title(GTK_WINDOW(dialog), "Importer une Musique");
    gtk_window_set_modal(GTK_WINDOW(dialog), TRUE);
    gtk_window_set_transient_for(GTK_WINDOW(dialog), parent);
    gtk_window_set_default_size(GTK_WINDOW(dialog), 450, 550);

    GtkWidget *vbox = gtk_box_new(GTK_ORIENTATION_VERTICAL, 10);
    gtk_widget_set_margin_top(vbox, 20);
    gtk_widget_set_margin_bottom(vbox, 20);
    gtk_widget_set_margin_start(vbox, 20);
    gtk_widget_set_margin_end(vbox, 20);
    gtk_window_set_child(GTK_WINDOW(dialog), vbox);

    ImportDialogData *data = g_malloc0(sizeof(ImportDialogData));
    data->dialog = dialog;
    data->callback = callback;
    data->user_data = user_data;
    
    // --- Audio File ---
    GtkWidget *hbox_audio = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 10);
    GtkWidget *lbl_audio = gtk_label_new("Audio :");
    GtkWidget *btn_audio = gtk_button_new_with_label("Choisir Fichier...");
    data->lbl_audio_path = gtk_label_new("Aucun fichier sélectionné");
    gtk_label_set_ellipsize(GTK_LABEL(data->lbl_audio_path), PANGO_ELLIPSIZE_END);
    gtk_widget_set_hexpand(data->lbl_audio_path, TRUE);
    gtk_widget_set_halign(data->lbl_audio_path, GTK_ALIGN_START);
    
    g_signal_connect(btn_audio, "clicked", G_CALLBACK(on_btn_choose_audio_clicked), data);

    gtk_box_append(GTK_BOX(hbox_audio), lbl_audio);
    gtk_box_append(GTK_BOX(hbox_audio), btn_audio);
    
    gtk_box_append(GTK_BOX(vbox), hbox_audio);
    gtk_box_append(GTK_BOX(vbox), data->lbl_audio_path);

    // --- Champs Metadata ---
    data->entry_titre = gtk_entry_new(); gtk_entry_set_placeholder_text(GTK_ENTRY(data->entry_titre), "Titre");
    data->entry_artiste = gtk_entry_new(); gtk_entry_set_placeholder_text(GTK_ENTRY(data->entry_artiste), "Artiste");
    data->entry_album = gtk_entry_new(); gtk_entry_set_placeholder_text(GTK_ENTRY(data->entry_album), "Album");
    data->entry_genre = gtk_entry_new(); gtk_entry_set_placeholder_text(GTK_ENTRY(data->entry_genre), "Genre");
    data->entry_annee = gtk_entry_new(); gtk_entry_set_placeholder_text(GTK_ENTRY(data->entry_annee), "Année");

    gtk_box_append(GTK_BOX(vbox), data->entry_titre);
    gtk_box_append(GTK_BOX(vbox), data->entry_artiste);
    gtk_box_append(GTK_BOX(vbox), data->entry_album);
    gtk_box_append(GTK_BOX(vbox), data->entry_genre);
    gtk_box_append(GTK_BOX(vbox), data->entry_annee);

    // --- Lyrics File ---
    GtkWidget *hbox_lyrics = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 10);
    GtkWidget *lbl_lyrics = gtk_label_new("Paroles :");
    GtkWidget *btn_lyrics = gtk_button_new_with_label("Choisir (Optionnel)...");
    data->lbl_lyrics_path = gtk_label_new("-");
    gtk_label_set_ellipsize(GTK_LABEL(data->lbl_lyrics_path), PANGO_ELLIPSIZE_END);
    gtk_widget_set_hexpand(data->lbl_lyrics_path, TRUE);
    gtk_widget_set_halign(data->lbl_lyrics_path, GTK_ALIGN_START);

    g_signal_connect(btn_lyrics, "clicked", G_CALLBACK(on_btn_choose_lyrics_clicked), data);

    gtk_box_append(GTK_BOX(hbox_lyrics), lbl_lyrics);
    gtk_box_append(GTK_BOX(hbox_lyrics), btn_lyrics);
    
    gtk_box_append(GTK_BOX(vbox), hbox_lyrics);
    gtk_box_append(GTK_BOX(vbox), data->lbl_lyrics_path);

    // --- Boutons Action ---
    GtkWidget *bbox = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 10);
    gtk_widget_set_halign(bbox, GTK_ALIGN_END);
    gtk_widget_set_margin_top(bbox, 20);
    
    GtkWidget *btn_cancel = gtk_button_new_with_label("Annuler");
    GtkWidget *btn_save = gtk_button_new_with_label("Importer");
    gtk_widget_add_css_class(btn_save, "suggested-action");

    g_signal_connect_swapped(btn_cancel, "clicked", G_CALLBACK(gtk_window_destroy), dialog);
    g_signal_connect(btn_save, "clicked", G_CALLBACK(on_save_clicked), data);

    gtk_box_append(GTK_BOX(bbox), btn_cancel);
    gtk_box_append(GTK_BOX(bbox), btn_save);
    gtk_box_append(GTK_BOX(vbox), bbox);
    
    g_signal_connect(dialog, "destroy", G_CALLBACK(g_free), data);

    gtk_widget_set_visible(dialog, TRUE);
}

// End of file

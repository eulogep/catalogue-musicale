#include "gui/dialog.h"
#include "services/artiste_service.h" // L'UI parle au SERVICE (pas au DAO)
#include <gtk/gtk.h>

// Petite structure pour passer nos widgets au bouton "Enregistrer"
typedef struct {
    AppContext* ctx;
    GtkWidget* dialog;
    GtkWidget* entry_nom;
    GtkWidget* text_bio;
} DialogWidgets;

// --- LE CALLBACK (Action du bouton) ---
static void on_save_clicked(GtkWidget* btn, gpointer user_data) {
    DialogWidgets* w = (DialogWidgets*)user_data;

    // 1. Récupération du Nom
    GtkEntryBuffer* buf_nom = gtk_entry_get_buffer(GTK_ENTRY(w->entry_nom));
    const char* nom = gtk_entry_buffer_get_text(buf_nom);

    // 2. Récupération de la Bio (un peu plus verbeux en GTK)
    GtkTextBuffer* buf_bio = gtk_text_view_get_buffer(GTK_TEXT_VIEW(w->text_bio));
    GtkTextIter start, end;
    gtk_text_buffer_get_bounds(buf_bio, &start, &end);
    char* bio = gtk_text_buffer_get_text(buf_bio, &start, &end, FALSE);

    // 3. APPEL AU SERVICE (Le Cerveau)
    // C'est ici qu'on sauvegarde dans la vraie BDD "music.db"
    int result = service_creer_artiste(w->ctx, nom, bio);

    // 4. Gestion du résultat
    if (result == ARTISTE_SERVICE_OK) {
        // Succès : On ferme la fenêtre
        g_print("[UI] Artiste '%s' ajouté avec succès !\n", nom);
        gtk_window_destroy(GTK_WINDOW(w->dialog));
    }
    else if (result == ARTISTE_SERVICE_ERR_INVALID) {
        // Erreur validation : On colore le champ en rouge (via CSS classe error)
        gtk_widget_add_css_class(w->entry_nom, "error");
        g_print("[UI] Erreur : Le nom est vide.\n");
    }
    else {
        // Erreur technique
        g_print("[UI] Erreur base de données.\n");
    }

    g_free(bio); // Nettoyage mémoire GTK
}

// --- CONSTRUCTION DE LA FENÊTRE ---
void ui_show_dialog_add_artiste(GtkWindow* parent, AppContext* ctx) {
    // 1. Création de la fenêtre dialogue
    GtkWidget* dialog = gtk_window_new();
    gtk_window_set_title(GTK_WINDOW(dialog), "Nouvel Artiste");
    gtk_window_set_modal(GTK_WINDOW(dialog), TRUE); // Bloque la fenêtre parent
    gtk_window_set_transient_for(GTK_WINDOW(dialog), parent); // Reste au dessus
    gtk_window_set_default_size(GTK_WINDOW(dialog), 400, 300);

    // 2. Création du conteneur vertical (Box)
    GtkWidget* box = gtk_box_new(GTK_ORIENTATION_VERTICAL, 10);
    gtk_widget_set_margin_top(box, 20);
    gtk_widget_set_margin_bottom(box, 20);
    gtk_widget_set_margin_start(box, 20);
    gtk_widget_set_margin_end(box, 20);
    gtk_window_set_child(GTK_WINDOW(dialog), box);

    // 3. Champ NOM
    GtkWidget* label_nom = gtk_label_new("Nom de l'artiste (Obligatoire) :");
    gtk_widget_set_halign(label_nom, GTK_ALIGN_START);

    GtkWidget* entry_nom = gtk_entry_new();
    gtk_entry_set_placeholder_text(GTK_ENTRY(entry_nom), "Ex: PNL, Daft Punk...");

    // 4. Champ BIO
    GtkWidget* label_bio = gtk_label_new("Biographie :");
    gtk_widget_set_halign(label_bio, GTK_ALIGN_START);

    GtkWidget* text_bio = gtk_text_view_new();
    GtkWidget* frame_bio = gtk_frame_new(NULL); // Cadre pour faire joli
    gtk_frame_set_child(GTK_FRAME(frame_bio), text_bio);
    gtk_widget_set_size_request(text_bio, -1, 100); // Hauteur min

    // 5. Bouton ENREGISTRER
    GtkWidget* btn_save = gtk_button_new_with_label("Enregistrer");
    gtk_widget_add_css_class(btn_save, "suggested-action"); // Style bleu standard

    // 6. Assemblage
    gtk_box_append(GTK_BOX(box), label_nom);
    gtk_box_append(GTK_BOX(box), entry_nom);
    gtk_box_append(GTK_BOX(box), label_bio);
    gtk_box_append(GTK_BOX(box), frame_bio);
    gtk_box_append(GTK_BOX(box), btn_save);

    // 7. Connexion des signaux
    // On doit stocker les pointeurs pour les retrouver dans le callback
    DialogWidgets* w = g_new(DialogWidgets, 1);
    w->ctx = ctx;
    w->dialog = dialog;
    w->entry_nom = entry_nom;
    w->text_bio = text_bio;

    // Quand on clique, on appelle on_save_clicked avec la structure w
    g_signal_connect(btn_save, "clicked", G_CALLBACK(on_save_clicked), w);

    // Nettoyage de la structure w quand la fenêtre se ferme
    g_signal_connect_swapped(dialog, "destroy", G_CALLBACK(g_free), w);

    // 8. Affichage
    gtk_window_present(GTK_WINDOW(dialog));
}
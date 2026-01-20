#include "pages.h"
#include "app_context.h"
#include <gtk/gtk.h>



GtkWidget* page_accueil_create() {
    GtkWidget *box = gtk_box_new(GTK_ORIENTATION_VERTICAL, 10);
    gtk_widget_set_margin_top(box, 20);
    gtk_widget_set_margin_start(box, 20);
    gtk_widget_set_margin_end(box, 20);

    GtkWidget *label = gtk_label_new("Accueil");
    gtk_widget_set_halign(label, GTK_ALIGN_CENTER);

    GtkWidget *search = gtk_search_entry_new();
    
    gtk_box_append(GTK_BOX(box), label);
    gtk_box_append(GTK_BOX(box), search);

    return box;

}
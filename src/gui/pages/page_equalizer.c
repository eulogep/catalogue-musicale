#include "../../../include/audio/lecteur.h"
#include <gtk/gtk.h>

// 10 bandes d'égaliseur
// Frequencies: 60, 170, 310, 600, 1K, 3K, 6K, 12K, 14K, 16K
static const char *EQ_LABELS[] = {"60Hz", "170Hz", "310Hz", "600Hz", "1kHz",
                                  "3kHz", "6kHz",  "12kHz", "14kHz", "16kHz"};

static void on_eq_change(GtkRange *range, gpointer user_data) {
  int band = GPOINTER_TO_INT(user_data);
  double value = gtk_range_get_value(range);

  // Value 0..20 -> 0.0 .. 2.0 (factor)
  // Center is 10 (1.0)
  double factor = value / 10.0;

  // g_print("EQ Band %d: %.2f\n", band, factor);
  lecteur_set_eq(band, factor);
}

static void on_reset_clicked(GtkButton *btn, gpointer user_data) {
  // Reset sliders to 10 (1.0)
  GtkWidget *grid = GTK_WIDGET(user_data);
  GtkWidget *child = gtk_widget_get_first_child(grid);

  // Iterate over VBox columns
  int band = 0;
  while (child) {
    // Child is VBox
    GtkWidget *vbox_child = gtk_widget_get_first_child(child);
    while (vbox_child) {
      if (GTK_IS_SCALE(vbox_child)) {
        gtk_range_set_value(GTK_RANGE(vbox_child), 10.0); // Reset UI
        // Signal will trigger update
      }
      vbox_child = gtk_widget_get_next_sibling(vbox_child);
    }
    child = gtk_widget_get_next_sibling(child);
  }
}

GtkWidget *page_equalizer_create() {
  GtkWidget *container = gtk_box_new(GTK_ORIENTATION_VERTICAL, 20);
  gtk_widget_set_margin_top(container, 20);
  gtk_widget_set_margin_bottom(container, 20);
  gtk_widget_set_margin_start(container, 20);
  gtk_widget_set_margin_end(container, 20);

  GtkWidget *lbl_title = gtk_label_new("Equalizer (10 Bands)");
  gtk_widget_add_css_class(lbl_title, "title-1");
  gtk_box_append(GTK_BOX(container), lbl_title);

  // Grid or HBox for sliders
  GtkWidget *sliders_box = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 15);
  gtk_widget_set_halign(sliders_box, GTK_ALIGN_CENTER);
  gtk_widget_set_vexpand(sliders_box, TRUE);

  for (int i = 0; i < 10; i++) {
    GtkWidget *vbox = gtk_box_new(GTK_ORIENTATION_VERTICAL, 5);

    // Scale (Vertical)
    // Range 0.0 to 20.0 (Factor 0 to 2)
    // Step 0.1
    GtkWidget *scale =
        gtk_scale_new_with_range(GTK_ORIENTATION_VERTICAL, 0.0, 20.0, 0.1);
    gtk_range_set_inverted(GTK_RANGE(scale), TRUE); // Top is high
    gtk_widget_set_size_request(scale, -1, 200);
    gtk_range_set_value(GTK_RANGE(scale), 10.0); // Default flat
    gtk_scale_set_draw_value(GTK_SCALE(scale), FALSE);

    // Marks
    gtk_scale_add_mark(GTK_SCALE(scale), 10.0, GTK_POS_RIGHT, "-");

    g_signal_connect(scale, "value-changed", G_CALLBACK(on_eq_change),
                     GINT_TO_POINTER(i));

    // Label
    GtkWidget *label = gtk_label_new(EQ_LABELS[i]);
    gtk_widget_add_css_class(label, "small-label");

    gtk_box_append(GTK_BOX(vbox), scale);
    gtk_box_append(GTK_BOX(vbox), label);

    gtk_box_append(GTK_BOX(sliders_box), vbox);
  }

  gtk_box_append(GTK_BOX(container), sliders_box);

  // Reset Button
  GtkWidget *btn_reset = gtk_button_new_with_label("Reset to Flat");
  g_signal_connect(btn_reset, "clicked", G_CALLBACK(on_reset_clicked),
                   sliders_box);
  gtk_widget_set_halign(btn_reset, GTK_ALIGN_CENTER);

  gtk_box_append(GTK_BOX(container), btn_reset);

  return container;
}

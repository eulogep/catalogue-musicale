#include <gtk/gtk.h>
#include <unistd.h>

GtkWidget *page_creator_create() {
  GtkWidget *container = gtk_box_new(GTK_ORIENTATION_VERTICAL, 20);
  gtk_widget_set_margin_top(container, 40);
  gtk_widget_set_margin_bottom(container, 40);
  gtk_widget_set_margin_start(container, 40);
  gtk_widget_set_margin_end(container, 40);
  gtk_widget_set_halign(container, GTK_ALIGN_CENTER);
  gtk_widget_set_valign(container, GTK_ALIGN_CENTER);

  // 1. Image Profil
  GtkWidget *image = NULL;

  // Check if file exists (PNG or JPG)
  const char *img_path = "euloge.png";
  if (access(img_path, F_OK) != 0) {
    if (access("euloge.jpg", F_OK) == 0) {
      img_path = "euloge.jpg";
    }
  }

  if (access(img_path, F_OK) == 0) {
    GdkTexture *texture = gdk_texture_new_from_filename(img_path, NULL);
    if (texture) {
      image = gtk_picture_new_for_paintable(GDK_PAINTABLE(texture));
      gtk_widget_set_size_request(image, 200, 200);
      gtk_picture_set_content_fit(GTK_PICTURE(image), GTK_CONTENT_FIT_COVER);
      g_object_unref(texture);
    }
  }

  // Fallback if no image or fail
  if (!image) {
    image = gtk_image_new_from_icon_name("avatar-default");
    gtk_widget_set_size_request(image, 128, 128);
  }

  gtk_box_append(GTK_BOX(container), image);

  // 2. Name
  GtkWidget *lbl_name = gtk_label_new("Euloge");
  // Add CSS class title-1 via code or helper
  // Since we don't have easy helper access, we use standard calls
  gtk_widget_add_css_class(lbl_name, "title-1");
  gtk_label_set_justify(GTK_LABEL(lbl_name), GTK_JUSTIFY_CENTER);
  gtk_box_append(GTK_BOX(container), lbl_name);

  // 3. Role/Context
  GtkWidget *lbl_role = gtk_label_new("Développeur C / Interface Graphique");
  gtk_widget_add_css_class(lbl_role, "title-2");
  gtk_box_append(GTK_BOX(container), lbl_role);

  // 4. Description (Recruitment)
  GtkWidget *lbl_desc =
      gtk_label_new("Ce projet a été réalisé par moi-même.\n"
                    "Je suis actuellement à la recherche d'une Alternance.\n"
                    "N'hésitez pas à me contacter !");
  gtk_label_set_justify(GTK_LABEL(lbl_desc), GTK_JUSTIFY_CENTER);
  gtk_label_set_wrap(GTK_LABEL(lbl_desc), TRUE);
  gtk_label_set_max_width_chars(GTK_LABEL(lbl_desc), 40);
  gtk_box_append(GTK_BOX(container), lbl_desc);

  return container;
}

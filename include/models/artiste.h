#ifndef ARTISTE_H
#define ARTISTE_H

typedef struct {
    int id;
    char nom[256];
    char biographie[1024];
    int followers;
} Artiste;

Artiste* artiste_new(const char* nom);
void artiste_free(Artiste* a);

#endif
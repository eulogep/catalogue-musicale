#include <stdio.h>
#include <string.h>
#include <strings.h> // Pour strcasecmp (comparaison insensible à la casse)
#include <sndfile.h> // Pour WAV, OGG, FLAC
#include <mpg123.h>  // Pour MP3

// On inclut TA structure qui est maintenant bien rangée
#include "../include/models/musique.h" 

// ============================================================
// 1. LA SÉCURITÉ (Règle ANSSI)
// ============================================================

/*
 * Cette fonction remplace strcpy (qui est interdite).
 * Elle copie le texte de 'src' vers 'dest' sans jamais déborder.
 * Elle garantit qu'il y a toujours un caractère de fin '\0'.
 */
void copier_texte_securise(char *dest, const char *src, size_t taille_max) {
    // Si la source est vide ou n'existe pas, on met "Inconnu"
    if (src == NULL || strlen(src) == 0) {
        strncpy(dest, "Inconnu", taille_max - 1);
        dest[taille_max - 1] = '\0';
        return;
    }

    // Sinon, on copie en s'arrêtant juste avant la fin du tableau
    strncpy(dest, src, taille_max - 1);
    
    // IMPORTANT : On force le caractère de fin.
    // C'est ça qui empêche le programme de lire la mémoire voisine.
    dest[taille_max - 1] = '\0';
}

// ============================================================
// 2. GESTION DES FORMATS (Logique Métier)
// ============================================================

// Fonction interne pour les MP3 (utilise mpg123)
void traiter_mp3(const char *chemin, Musique *m) {
    mpg123_handle *mh;
    int erreur;

    mpg123_init(); // On démarre la librairie
    mh = mpg123_new(NULL, &erreur);

    // On tente d'ouvrir le fichier
    if (mpg123_open(mh, chemin) == MPG123_OK) {
        mpg123_scan(mh); // On scanne pour trouver la durée exacte

        // Lecture des TAGS (v1 et v2)
        mpg123_id3v1 *v1;
        mpg123_id3v2 *v2;
        
        if (mpg123_id3(mh, &v1, &v2) == MPG123_OK) {
            // Si on a des tags v2 (plus complets), on les prend
            if (v2 != NULL) {
                if (v2->title)  copier_texte_securise(m->titre,   v2->title->p,  sizeof(m->titre));
                if (v2->artist) copier_texte_securise(m->artiste, v2->artist->p, sizeof(m->artiste));
                if (v2->album)  copier_texte_securise(m->album,   v2->album->p,  sizeof(m->album));
            } 
            // Sinon, on regarde les vieux tags v1
            else if (v1 != NULL) {
                copier_texte_securise(m->titre,   v1->title,  sizeof(m->titre));
                copier_texte_securise(m->artiste, v1->artist, sizeof(m->artiste));
                copier_texte_securise(m->album,   v1->album,  sizeof(m->album));
            }
        }

        // Calcul de la durée
        long longueur = mpg123_length(mh);
        long taux; 
        int channels, encoding;
        mpg123_getformat(mh, &taux, &channels, &encoding);

        if (taux > 0) {
            m->duree = (int)(longueur / taux);
        }

        mpg123_close(mh); // Toujours fermer le fichier !
    } else {
        printf("⚠️ Impossible de lire le MP3 : %s\n", chemin);
    }
    
    mpg123_delete(mh); // Nettoyage mémoire
    mpg123_exit();
}

// Fonction interne pour WAV/OGG/FLAC (utilise libsndfile)
void traiter_sndfile(const char *chemin, Musique *m) {
    SF_INFO sfinfo;
    memset(&sfinfo, 0, sizeof(sfinfo)); // On met tout à zéro par sécurité

    SNDFILE *fichier = sf_open(chemin, SFM_READ, &sfinfo);

    if (fichier) {
        // On récupère les infos une par une
        copier_texte_securise(m->titre,   sf_get_string(fichier, SF_STR_TITLE),  sizeof(m->titre));
        copier_texte_securise(m->artiste, sf_get_string(fichier, SF_STR_ARTIST), sizeof(m->artiste));
        copier_texte_securise(m->album,   sf_get_string(fichier, SF_STR_ALBUM),  sizeof(m->album));
        copier_texte_securise(m->genre,   sf_get_string(fichier, SF_STR_GENRE),  sizeof(m->genre));

        // Calcul durée : Nombre de trames / Fréquence (ex: 44100 Hz)
        if (sfinfo.samplerate > 0) {
            m->duree = (int)(sfinfo.frames / sfinfo.samplerate);
        }

        sf_close(fichier); // Toujours fermer !
    } else {
        printf("⚠️ Format non reconnu par libsndfile : %s\n", chemin);
    }
}

// ============================================================
// 3. FONCTIONS PUBLIQUES (Celles que tu appelles depuis le main)
// ============================================================

void extraire_metadonnees(const char *chemin, Musique *m) {
    // 1. Initialisation : On met des valeurs par défaut pour éviter les bugs
    memset(m, 0, sizeof(Musique)); 
    copier_texte_securise(m->chemin_fichier, chemin, sizeof(m->chemin_fichier));
    copier_texte_securise(m->titre, "Titre Inconnu", sizeof(m->titre));
    copier_texte_securise(m->artiste, "Artiste Inconnu", sizeof(m->artiste));
    
    // 2. Détection de l'extension (.mp3 ou autre ?)
    const char *extension = strrchr(chemin, '.'); // Trouve le dernier point

    if (extension != NULL) {
        if (strcasecmp(extension, ".mp3") == 0) {
            traiter_mp3(chemin, m);
        } else {
            // Pour tout le reste (WAV, FLAC, OGG), on utilise libsndfile
            traiter_sndfile(chemin, m);
        }
    }
}

void afficher_infos_musique(const Musique *m) {
    printf("Musique : %s\n", m->titre);
    printf("Artiste : %s\n", m->artiste);
    printf("Album   : %s\n", m->album);
    printf("Durée   : %d secondes\n", m->duree);
    printf("Chemin  : %s\n", m->chemin_fichier);
    printf("----------------------------------------\n");
}
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <dirent.h>   // Pour gérer les répertoires
#include <sys/stat.h> // Pour savoir si c'est un fichier ou un dossier
#include <strings.h>  // Pour strcasecmp

#include "../include/files.h"
#include "../include/metadata.h" 
#include "../include/database/dao_musique.h" 



// Petite fonction pour vérifier si l'extension est bonne
int est_fichier_audio(const char *nom_fichier) {
    const char *extension = strrchr(nom_fichier, '.'); // Trouve le dernier point
    
    if (extension == NULL) return 0; // Pas d'extension

    // On compare l'extension (ignorance majuscule/minuscule)
    if (strcasecmp(extension, ".mp3") == 0 || 
        strcasecmp(extension, ".wav") == 0 || 
        strcasecmp(extension, ".flac") == 0) {
        return 1;
    }
    return 0;
}

void scanner_dossier(const char *chemin_dossier) {
    // 1. On essaie d'ouvrir le dossier
    DIR *d = opendir(chemin_dossier);
    
    if (d == NULL) {
        return; 
    }

    struct dirent *entree;
    char chemin_complet[1024]; // On prévoit de la place pour le chemin

    // 2. On lit le dossier élément par élément
    while ((entree = readdir(d)) != NULL) {
        
        // On saute les dossiers "." et ".."
        if (strcmp(entree->d_name, ".") == 0 || strcmp(entree->d_name, "..") == 0) {
            continue;
        }

        // On fabrique le chemin entier
        snprintf(chemin_complet, 1024, "%s/%s", chemin_dossier, entree->d_name);

        // 3. On récupère les infos sur cet élément
        struct stat infos;
        if (stat(chemin_complet, &infos) == 0) {
            
            // SI C'EST UN DOSSIER -> On rentre dedans (Récursivité)
            if (S_ISDIR(infos.st_mode)) {
                scanner_dossier(chemin_complet);
            }
            // SI C'EST UN FICHIER -> On regarde si c'est de la musique
            else if (S_ISREG(infos.st_mode)) {
                if (est_fichier_audio(entree->d_name)) {
                    
                    // Extraction des métadonnées
                    Musique m;
                    extraire_metadonnees(chemin_complet, &m);
                    
                    // Affichage de contrôle
                    printf("|Titre: %s | Artiste: %s |  Durée: %d sec | Chemin: %s\n", m.titre, m.artiste, m.duree, m.chemin_fichier);
                    
                    // --- CORRECTION ICI ---
                    // On appelle la nouvelle fonction DAO qui gère la BDD réelle
                    // Elle va créer l'artiste/album s'ils n'existent pas, puis ajouter la musique
                    dao_ajouter_musique(m.titre, m.artiste, m.album, m.genre, m.annee, m.duree, m.chemin_fichier);
                }
            }
        }
    }
    // 4. On ferme le dossier
    closedir(d);
}
#ifndef MODELS_MUSIQUE_H
#define MODELS_MUSIQUE_H

typedef struct {
    int id;                   
    
    char titre[256];          
    char artiste[256];        
    char album[256];          
    char genre[64];           
    
    int duree;               
    int annee;                
    
    char chemin_fichier[512]; 
} Musique;

#endif 
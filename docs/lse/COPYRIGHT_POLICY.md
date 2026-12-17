# Politique droits et originalité (v0.1)

1. **Corpus** : une chanson n'entre que si elle a un `rights_status` (synthetic, own_work, licensed, public_domain, research_only) et une `data_provenance` non vide. Sinon : refus à l'import (`lse/corpus.py`).
2. **research_only** (ex. musiXmatch sac de mots : « research only, strictly non-commercial ») : statistiques agrégées seulement ; jamais pour un produit commercial ni pour entraîner un modèle commercial.
3. **Aucune parole protégée n'est stockée** dans le dépôt. Le corpus fourni est synthétique. BiMMuDa contient des paroles de titres Billboard : pas d'import des paroles sans droits.
4. **Les statistiques ne servent jamais à reconstituer des vers.** Le générateur n'utilise que des gabarits écrits pour le projet.
5. **Similarité** : chaque candidat est comparé (n-grammes, containment, suite exacte) à l'index légalement disponible (œuvres de l'utilisateur via `LSE_REFERENCE_DIR`, générations précédentes). « pass » ≠ garantie juridique : l'index ne contient pas les œuvres commerciales.
6. **Pas d'imitation d'artiste** : le vecteur de style décrit des paramètres ; le negative prompt exporté exclut l'imitation d'un artiste ou d'une voix.
7. **Audio du Lab** : attestation de droits obligatoire par version (own_work / licensed / generated_terms_checked : conditions du générateur vérifiées par l'utilisateur).
8. **Avant toute commercialisation** : revue humaine, et si besoin avis juridique. Le système ne délivre pas de « certificat de non-plagiat ».

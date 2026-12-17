# Protocole Replay-50 (v0.1, à valider avant tout recrutement)

Replay-50 est un programme d'expériences. Ce n'est pas une promesse de 50 écoutes.

## Experiment 001 — Global Romantic Pop
Cinq versions originales d'une même chanson (même thème, langue, récit, niveau de production) : A Emotional Pop, B Late Night R&B, C Global Dance Pop, D Dream Pop, E Euphoric Pop. Dimensions qui varient : hook, groove, mélodie, arrangement, structure. **Limite :** comme 5 dimensions varient en même temps, une différence ne peut pas être attribuée à une dimension en particulier. Des expériences à une seule dimension variable sont prévues ensuite (LSE-B17).

## Déroulé (implémenté dans le Lab)
1. L'organisateur crée l'expérience (`/lab`), importe les 5 fichiers audio avec une attestation de droits, ouvre l'expérience.
2. Il crée un lien personnel par participant (pseudonyme uniquement) et le lui transmet lui-même.
3. Le participant lit le texte de consentement et accepte ou refuse. Sans accord, aucune écoute ni donnée.
4. Exposition : les 5 morceaux, nommés « Morceau 1 … 5 » dans un ordre aléatoire propre à chaque participant. Il écoute chacun et répond (notes 1–7 + ce dont il se souvient du refrain).
5. Fenêtre de 7 à 14 jours : le participant peut revenir sur son lien et réécouter **s'il en a envie**. Chaque écoute est horodatée ; une pause avant 90 % compte comme saut.
6. Mesure différée (phase « delayed ») : questionnaire de rappel du refrain et notes. L'API l'accepte ; l'écran participant dédié est au backlog (LSE-B18).
7. Analyse : `/api/experiments/{id}/results`.

## Données enregistrées (minimisation)
pseudonyme, langue déclarée, statut et date de consentement, ordre des morceaux, écoutes (date, volontaire ou non, terminée, sautée, position), notes 1–7, rappel du refrain (280 caractères max). Pas de nom, d'e-mail, d'adresse IP, d'appareil. Retrait possible à tout moment depuis le lien : suppression des écoutes et réponses.

## Points à régler avant un vrai lancement (responsabilité de l'organisateur)
- Base légale RGPD et information des participants si des personnes réelles hors cercle privé participent ; durée de conservation.
- Taille d'échantillon : avec 5 variantes et correction de Holm, 10 participants ne détectent que des écarts très forts. Une analyse de puissance sur pilote est nécessaire avant de conclure.
- Le serveur doit être accessible aux participants (aujourd'hui : local). Exposition sur Internet = décision utilisateur + HTTPS + jeton admin (pas de déploiement prod sans accord).
- Biais : participants recrutés dans l'entourage, effet de nouveauté, contexte d'écoute non contrôlé.

## Interprétation
Ne jamais présenter la variante gagnante comme un futur succès. Un résultat non significatif après correction ne permet pas de conclure. Les mesures automatiques (scores de paroles) restent séparées des réponses humaines.

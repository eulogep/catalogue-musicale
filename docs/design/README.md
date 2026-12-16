# Design de Rose (desktop GTK4)

Identité propre à Rose : aucun logo, police, icône ou visuel repris d'une autre plateforme.
Icônes : thème système (Adwaita, symboliques). Pochettes manquantes : tuile en dégradé + initiale.

## Directions proposées (maquettes)
- `direction-A.png` — **Rose Nuit** : sombre prune, accent rose corail (appliquée par défaut, en attente de validation).
- `direction-B.png` — **Papier & Encre** : clair crème, accent framboise (sert de base à la variante claire).
- `direction-C.png` — **Studio Graphite** : graphite, accent menthe.

## Implémentation
- Toutes les couleurs sont dans `src/gui/style.css` (`@define-color rose_*` + bloc `window.rose.light`).
  Changer de direction = changer ces valeurs.
- Le CSS est embarqué dans le binaire (GResource `src/gui/rose.gresource.xml`) : plus de dépendance au dossier courant.
- Composants partagés : `include/gui/rose_ui.h` (pochette, marges, en-tête de page).
- Variables utiles pour les captures : `ROSE_START_PAGE=home|library|stats|equalizer|creator|settings`, `ROSE_THEME=light`.

## Captures actuelles
`rose-nuit-accueil.png`, `rose-nuit-bibliotheque.png`, `rose-clair.png` (données de démonstration).

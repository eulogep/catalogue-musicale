# Design de Rose (desktop GTK4)

Identité propre à Rose : aucun logo, police, icône ou visuel repris d'une autre plateforme.
Icônes : thème système (Adwaita, symboliques). Pochettes manquantes : tuile en dégradé + initiale.

## Directions proposées (maquettes)
- `direction-A.png` — **Rose Nuit** : sombre prune, accent rose corail. **Choisie (défaut).**
- `direction-B.png` — **Papier & Encre** : clair crème, titres à empattements, accent framboise.
- `direction-C.png` — **Studio Graphite** : graphite, titres mono, accent menthe.

Les trois sont disponibles dans l'appli : bouton « Thème » en bas de la barre latérale (clic = thème suivant)
ou liste déroulante dans Paramètres. Le choix est mémorisé dans `~/.config/rose/settings.ini` (`[ui] theme=nuit|papier|graphite`).

## Implémentation
- Toutes les couleurs sont dans `src/gui/style.css` : `@define-color rose_*` (A) et les blocs `window.rose.papier` (B) / `window.rose.graphite` (C).
- Le CSS est embarqué dans le binaire (GResource `src/gui/rose.gresource.xml`) : plus de dépendance au dossier courant.
- Composants partagés : `include/gui/rose_ui.h` (pochette, marges, en-tête de page).
- Variables utiles pour les captures : `ROSE_START_PAGE=home|library|stats|equalizer|creator|settings`, `ROSE_THEME=nuit|papier|graphite` (prioritaire sur le choix mémorisé).

## Captures actuelles
`rose-nuit-accueil.png`, `rose-nuit-bibliotheque.png`, `themes-a-b-c.png` (données de démonstration).

## Logo « Rose sonore »
Une forme d'onde radiale qui dessine une rose à cinq pétales, avec un bouton Play au cœur.
- Icône d'appli : `src/gui/icons/hicolor/scalable/apps/rose.svg` (nom d'icône `rose`, embarquée en GResource)
- Marque de la barre latérale : `src/gui/logo-mark.svg`
- Généré par `docs/assets/logo_gen.py` (SVG pur, aucun actif tiers). Les pistes écartées sont dans le dossier de projet.

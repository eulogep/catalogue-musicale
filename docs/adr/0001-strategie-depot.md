# ADR-0001 — Stratégie de dépôt pour Euloge Music OS

- Statut : **PROPOSED** (validation humaine requise)
- Date : 2026-12-16
- Contexte : audit `docs/audits/catalogue-musicale-audit.md`

## Contexte
Le dépôt existant est une application de bureau C/GTK 4 qui ne compile pas, sans API, sans authentification ni client web.
Euloge Music OS vise une plateforme web/PWA auto-hébergée. Le dépôt n'a pas de LICENSE et cite deux auteurs tiers.

## Options
| Option | Pour | Contre |
|---|---|---|
| A. Étendre le dépôt existant | Historique et diagrammes conservés ; pas de dépôt concurrent | Mélange de deux stacks sans rapport |
| B. Nouveau dépôt connecté | Séparation nette | Dispersion ; contraire à « pas de dépôt concurrent » avant validation |
| C. Extraire des modules partagés | — | Rien de réutilisable en code (le C ne compile pas) |
| D. Migration progressive | Préserve l'existant | Seulement pertinente combinée à A ou B |

## Décision proposée
**A + D** : conserver ce dépôt comme source de vérité unique.
1. Le code C reste **en place, inchangé** (aucune suppression). Un déplacement vers `legacy/desktop-gtk/` pourra être proposé dans une PR séparée et réversible.
2. Euloge Music OS est ajouté dans de nouveaux dossiers : `apps/web` (PWA), `services/core` (API Euloge Core), `deploy/` (Docker Compose), `docs/`.
3. Les concepts utiles (schéma, playlists ordonnées, paroles synchronisées, UML) sont repris dans le nouveau métamodèle.

## Conséquences
- Réversible : tout est ajout de fichiers ; rollback par revert de PR.
- À clarifier par l'utilisateur : droits sur le code C des auteurs cités, licence du dépôt, provenance de `test.mp3`/`test2.wav`.
- Si l'utilisateur préfère un dépôt dédié (option B), seule l'arborescence change ; les ADR restent valides.

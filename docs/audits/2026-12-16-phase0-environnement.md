# Phase 0 — Inventaire de l'environnement et des permissions

Date : 2026-12-16 · Statut global : PARTIAL

## 1. Environnement d'exécution (VERIFIED)

| Élément | Valeur constatée | Commande |
|---|---|---|
| Machine | Conteneur cloud Linux x86_64, 4 vCPU, 15 Gio RAM, ~60 Gio disque libre | `uname -a; nproc; free -h; df -h` |
| Outils présents | docker, node 22, python3, go, ffmpeg | `which …` |
| Dépôt | `eulogep/catalogue-musicale`, branche `claude/project-thread-cd6yca`, arbre propre | `git status` |
| Réseau | Liste blanche (GitHub, PyPI, npm, Docker Hub, apt Ubuntu…) | proxy de session |
| Accès GitHub | Limité à `eulogep/catalogue-musicale` | portée de session |

Le conteneur est éphémère : seul ce qui est poussé sur la branche est conservé.

## 2. Poste local de l'utilisateur (BLOCKED)

Un Mac (darwin/arm64) est relié à la session. La liste des dossiers du répertoire personnel est visible
(noms seulement) et montre notamment `Hermes`, `ELOS-Hermes`, `.hermes`, `Projects`, `Developer`, `.ollama`, `.supabase`.
La demande d'accès **en lecture seule** à `~/Hermes`, `~/ELOS-Hermes`, `~/.hermes`, `~/Projects`, `~/Developer`
a été **refusée** le 2026-12-16. Aucun contenu local n'a donc été lu.

Conséquences :
- Copies locales du catalogue : non inventoriées (BLOCKED).
- Installation Hermes : présence probable (noms de dossiers), contenu non audité (BLOCKED).
- Ollama : un dossier `~/.ollama` existe ; version et modèles non vérifiés (BLOCKED).

Accès nécessaire pour débloquer : lecture seule sur les dossiers ci-dessus, ou un export (arborescence + fichiers de config sans secrets) déposé dans le projet.

## 3. Euloge Cloud et VPS Contabo (BLOCKED)

Aucun accès SSH, API, tableau de bord ou documentation n'est disponible dans cette session.
Rien n'a été inventorié ni modifié. Informations nécessaires : liste des services Docker, reverse proxy en place
(Caddy/Traefik/Nginx), domaines, volumes, ressources (CPU/RAM/disque), stratégie de sauvegarde, système d'authentification existant.

## 4. Référentiels personnels (BLOCKED / introuvables)

Recherchés : EAES V4.3, EMP, REA, « Architecture parfaite projet », principes Soufflet Malt / Maltimize.

| Lieu cherché | Résultat |
|---|---|
| Dépôt `catalogue-musicale` (tous fichiers) | Absents |
| Mémoire du projet Claude | Vide |
| Poste local / mémoires Hermes | Accès refusé — non cherché |
| Google Drive | Aucun outil de recherche Drive disponible dans la session |

Aucune définition n'a été inventée. Les travaux suivent uniquement les principes explicitement listés dans le master prompt
(source de vérité unique, modularité, Raw→Bronze→Silver→Gold si utile, validation humaine, observabilité,
sécurité par conception, boucle Prediction→Actual→Evaluation→Feedback, réversibilité).

## 5. Connecteurs disponibles (VERIFIED, non utilisés)

Supabase, Figma, Canva, Hugging Face, Google Drive (accès limité), GitHub. Aucun n'a été utilisé pour écrire quoi que ce soit.
Supabase n'est pas retenu à ce stade (dépendance externe non nécessaire au MVP auto-hébergé, voir ADR-0002).

## 6. Plan de sauvegarde / restauration pour cette phase

- Aucune modification du code existant : seuls des fichiers de documentation sont ajoutés.
- Checkpoint : commit `3602d72` sur `main` (état initial). Rollback = fermer la PR / `git revert`.
- Aucun push sur `main`, aucun push forcé.

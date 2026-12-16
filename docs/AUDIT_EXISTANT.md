# Audit du dépôt existant `eulogep/catalogue-musicale`

Date : 2026-12-16 · Commit audité : `3602d7280ecef6b837ae1346c34e37534f1360e6` (unique commit, 2026-01-20) · Auditeur : Claude (session cloud)

## 1. Résumé

Application **de bureau** en **C99 + GTK 4 + SQLite**, issue d'un « technical challenge » (README : application « Rose »,
auteurs cités : Helle Carmelle, Rivrin Clement). ~4 000 lignes de C, 91 fichiers suivis.
Elle ne comporte **ni API, ni serveur, ni authentification, ni client web/mobile**.

**Fait majeur : le code ne compile pas en l'état** (6 erreurs, voir §4). Les fonctionnalités annoncées dans le README
ne peuvent donc pas être considérées comme disponibles.

## 2. Architecture constatée (VERIFIED par lecture du code)

| Couche | Fichiers | Remarque |
|---|---|---|
| GUI | `src/gui/` (window, pages, dialogs, style.css) | GTK 4, nombreuses API dépréciées (GtkComboBoxText, GtkFileChooserDialog) |
| Accès données | `src/database/dao_*.c`, `db_manager.c` | DAO SQLite, 71 appels `prepare/bind` (requêtes paramétrées) |
| Modèles | `src/models/` | Musique, Album, Artiste, Playlist (liste chaînée), Paroles, LigneParole |
| Audio | `src/audio/lecteur.c` | Lance `mpg123 -R` via `system()` et pilote une FIFO |
| Métadonnées | `src/metadata.c` | libmpg123 (ID3) + libsndfile (WAV/FLAC/OGG) |
| Scanner | `src/files.c` | Parcours récursif de dossier |
| Tests | `tests/*.c` | 3 programmes manuels, aucun framework, aucune assertion automatisée, pas de CI |
| Docs | `docs/*.puml`, `Document_uml.pdf` | 8 diagrammes PlantUML (cas d'utilisation, import, lecteur, karaoké) |

## 3. Modèle de données (VERIFIED, `shema.sql`)

Tables : `Artiste`, `Genre`, `Album`, `Musique`, `Paroles`, `LigneParole`, `Playlist`, `MaillonPlaylist`.
- Points positifs : clés étrangères, `ON DELETE` explicites, `file_path UNIQUE`, paroles synchronisées (timestamp_ms).
- Limites : une seule notion « Musique » (pas de distinction œuvre / enregistrement / fichier), aucun identifiant externe
  (MBID, ISRC, empreinte, hash), aucune notion d'utilisateur, de source ou de licence de contenu, pas d'index secondaires,
  `Playlist.nombre_pistes`/`duree_totale` dénormalisés sans trigger.
- `identifier.md` est en réalité une **base SQLite binaire** (schéma plus ancien, 0 ligne) nommée `.md` — source de confusion.

## 4. Build et tests (VERIFIED — commandes exécutées)

```
apt-get install libgtk-4-dev libsqlite3-dev libmpg123-dev libsndfile1-dev   # OK
gcc <commande du README> …                                                  # ÉCHEC : 6 erreurs
cmake -S . -B /tmp/cmk && cmake --build /tmp/cmk                            # ÉCHEC : mêmes erreurs
```
Erreurs principales :
- `src/gui/pages/library/pages_library.c:214` — code orphelin après un bloc commenté (`gtk_window_destroy(win); }` hors fonction).
- `pages_library.c:307-308` — redéfinition de `btn_playlists_global` / `btn_albums_global`.
- `src/gui/window.c:239` — `img_cover` non déclaré.
- `src/gui/pages/page_stats.c:1` — include `../../include/database/dao_musique.h` introuvable (chemin relatif faux).
- `CMakeLists.txt` ne lie ni `mpg123` ni `sndfile` (échec de link prévisible même après correction).

Tests : non exécutables (dépendent de la compilation ; pas de runner). Statut : FAILED.

## 5. Sécurité et qualité (VERIFIED par lecture, non testé dynamiquement)

| Constat | Gravité | Détail |
|---|---|---|
| `system("pkill mpg123")` | Moyenne | Tue **tous** les processus mpg123 de l'utilisateur |
| Chemins de fichiers envoyés à mpg123 via FIFO (`LOAD <path>\n`) | Moyenne | Un nom de fichier contenant un saut de ligne injecte une commande mpg123 |
| FIFO créée en `0666` dans un chemin fixe | Faible/Moyenne | Écriture possible par d'autres utilisateurs locaux |
| Binaire `test_app` (ELF x86-64) versionné | Faible | Artefact de build non reproductible dans Git |
| Fichiers audio versionnés (`test.mp3` 4,3 Mo, `test2.wav` 6,8 Mo) **sans tags ni provenance** | **Juridique** | Droits inconnus : à confirmer ou retirer de l'historique public |
| `.idea/` versionné | Faible | Config IDE personnelle |
| Pas de fichier LICENSE | **Juridique** | README : « educational purposes » ; auteurs tiers cités → droits de réutilisation à clarifier |
| Recherche de secrets (grep clé/token/password) | OK | Aucun résultat ; gitleaks non exécuté (à faire en Phase 1) |
| SQL | OK | Requêtes paramétrées ; seul `genre_filter_id` (entier) est formaté |

## 6. Matrice de réutilisation

| Fonctionnalité existante | État réel | Qualité | Réutilisation | Modification nécessaire | Risque |
|---|---|---|---|---|---|
| Schéma relationnel Artiste/Album/Musique/Genre | Présent | Moyenne | **Concepts** repris dans le métamodèle | Séparer œuvre/enregistrement/fichier, ajouter IDs externes, utilisateurs, licences | Faible |
| Playlists ordonnées (`MaillonPlaylist.position`) | Présent, non testé | Moyenne | Concept | Ajouter propriétaire, contraintes d'unicité de position | Faible |
| Paroles synchronisées (LigneParole) | Présent, non testé | Bonne idée | Concept (format LRC) | Ajouter licence des paroles | Moyen (droits paroles) |
| Extraction de métadonnées (mpg123/sndfile) | Code présent, non compilé | Moyenne | Non (remplacée par Navidrome + mutagen) | — | — |
| Scanner récursif | Code présent, non compilé | Basique | Non (Navidrome scanne) | — | — |
| Lecteur (mpg123 via system/FIFO) | Non fonctionnel (build KO) | Faible | Non | — | Sécurité |
| GUI GTK 4 | Non compilable | Faible | Non (cible web/PWA) | — | — |
| Diagrammes UML (PlantUML) | Présents | Bonne base | Oui, comme référence | Mettre à jour vers le nouveau métamodèle | Faible |
| Données de test audio | Présentes | — | **Non tant que les droits sont inconnus** | Remplacer par audio synthétique | Juridique |

## 6 bis. Baseline puis correctifs minimaux (Axe 3 du brief « Rose ») — TESTED

Baseline enregistrée **avant** modification : build gcc et CMake en échec (6 erreurs), voir §4.
Correctifs appliqués dans un commit séparé (diff : 4 fichiers, ~15 lignes, fins de ligne CRLF préservées) :

| Fichier | Correctif | Cause |
|---|---|---|
| `src/gui/pages/library/pages_library.c` | Suppression de 2 lignes orphelines après un bloc commenté | Erreur de syntaxe |
| idem | Suppression de la 2ᵉ déclaration de `btn_playlists_global` / `btn_albums_global` | Redéfinition |
| idem | Suppression de l'appel en double à `gtk_menu_button_set_popover` | **Segfault au démarrage** : le 2ᵉ appel détruisait le popover puis le réattachait (backtrace gdb : `pages_library.c:515`) |
| `src/gui/window.c` | Déclaration `static GtkWidget *img_cover` | Identifiant non déclaré |
| `src/gui/pages/page_stats.c` | Chemin d'include corrigé (`../../../include/…`) | Fichier introuvable |
| `CMakeLists.txt` | Lien `libmpg123` + `sndfile` ; exclusion de `src/simulation_db.c` (bouchon qui redéfinit `db_init`) | Échecs de link |

Résultats mesurés (conteneur Ubuntu 24.04 x86_64, GTK 4.14.5) :
- `cmake -S . -B build && cmake --build build` → **OK** (binaire `music_catalog`).
- Commande `gcc` du README → **OK** (26 avertissements, surtout API GTK dépréciées).
- `xvfb-run ./music_catalog` pendant 10 s → démarre, crée `music.db`, **0 message CRITICAL**, pas de crash (arrêt par timeout). Interactions UI non testées.
- `tests/test_metadata` sur les 3 fichiers audio → OK : `test_tags.wav` lu (« Mon Super Test » / « Moi », 5 s) ; `test.mp3` et `test2.wav` sans tags (134 s, 38 s).
- `tests/test_scan.c` → échec de link (dépendances manquantes dans la commande de test) : non corrigé, inscrit au backlog.

## 7. Recommandation

Voir [ADR-0001](adr/0001-strategie-depot.md) : **étendre ce dépôt (option A) avec une migration progressive (option D)** —
le code C est figé comme « legacy », sans suppression, et Euloge Music OS est construit à côté dans le même dépôt.

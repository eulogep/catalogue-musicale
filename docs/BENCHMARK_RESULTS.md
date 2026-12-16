# BENCHMARK_RESULTS

Aucun benchmark de performance n'a encore été exécuté. **Aucun chiffre n'est inventé.**

## Mesures réellement effectuées (2026-12-16)
| Mesure | Matériel | Version | Méthode | Résultat | Limites |
|---|---|---|---|---|---|
| Build Rose (avant correctifs) | Conteneur Ubuntu 24.04 x86_64, 4 vCPU, 15 Gio | commit 3602d72, GTK 4.14.5 | commande gcc du README + CMake | **Échec** (6 erreurs) | — |
| Build Rose (après correctifs) | idem | branche claude/project-thread-cd6yca | CMake + gcc | **Succès**, 26 avertissements (gcc -Wall) | Pas de macOS testé |
| Démarrage Rose | idem, Xvfb | idem | `xvfb-run` 10 s, 1 itération | Démarre, 0 CRITICAL, pas de crash | UI non exercée |
| Extraction métadonnées | idem | idem | `tests/test_metadata` sur 3 fichiers | 3/3 lus, durées 5 s / 134 s / 38 s | 3 fichiers seulement |

## Protocole prévu (Phase 1–3)
Jeux de données : audio **synthétique** (générée par FFmpeg : sinusoïdes, bruit, tags aléatoires) aux tailles 100 / 1 000 / 10 000 titres.
Mesures : temps d'indexation, latence de recherche p50/p95, CPU/RAM, temps avant premier octet audio, transcodage, déduplication.
Chaque résultat consigne matériel, configuration, version, dataset, méthode, itérations, résultats, limites.

## Phase 1 — Navidrome sur bibliothèques synthétiques (2026-12-16)

Matériel : conteneur cloud Ubuntu 24.04 x86_64, 4 vCPU, 15 Gio RAM, disque réseau. Navidrome **v0.65.0** (`deluan/navidrome@sha256:9e53a54a…`, via miroir mirror.gcr.io),
limites 2 CPU / 512 Mio. Datasets : `tools/gen_synthetic_library.py --seed 42` (FLAC/MP3/Ogg/Opus/M4A, 2–6 s, 22,05 kHz mono, 2 % de doublons de signal, 2 fichiers tronqués) — génération bit à bit reproductible (vérifié : SHA-256 identiques sur 2 exécutions à 100 titres).
Méthode : `tools/bench_navidrome.py` (graine 7), 1 itération par taille, 200 requêtes `search3`, 30 streams.

| Mesure | 1 000 titres (19 Mio) | 10 000 titres (428 Mio) |
|---|---|---|
| Génération du dataset | — | 167 s (4 processus FFmpeg) |
| Scan complet (log Navidrome) | 1,93 s | 17,17 s |
| Titres indexés | 1 000 (2 corrompus ignorés) | **10 002** (les 2 fichiers tronqués ont été indexés) |
| `search3` p50 / p95 / max | 7,6 / 9,1 / 13,9 ms | 24,2 / 54,2 / 64,2 ms |
| Premier octet, stream brut p50 / p95 | 2,2 / 2,6 ms | 2,8 / 3,7 ms |
| Premier octet, transcodage MP3 128k p50 / p95 | 37,2 / 52,8 ms | 42,6 / 59,9 ms |
| Requête Range `bytes=100-199` | 206, 100 octets | 206, 100 octets |
| Mémoire du conteneur **après** le bench | 67,7 Mio | 53,8 Mio |

Lecture : l'objectif proposé « recherche p95 < 500 ms sur 10 000 titres » est respecté **dans ces conditions** (requêtes locales, fichiers courts, 1 itération).
Limites : pas de pic mémoire mesuré pendant le scan, pas de concurrence, réseau loopback (pas de mesure iPhone/Wi-Fi), titres très courts (le transcodage de morceaux réels coûtera plus), une seule machine x86. À refaire sur le Mac (arm64) et sur la cible d'hébergement.

## Phase 1 — Rose Core
| Mesure | Résultat |
|---|---|
| Tests pytest | 26/26 OK (dont 10 sur l'authentification et l'isolation), couverture 95 % (`coverage`, seuil CI 80 %) |
| pip-audit | Aucune vulnérabilité connue |
| Bout en bout (uvicorn local + Navidrome) | 20 fichiers soumis : 10 avec licence CC0 → PUBLISHED, 10 sans licence → QUARANTINE ; Navidrome monté sur `library/` indexe **exactement les 10 titres publiés** |
| Image Docker | **Non construite localement** (dépôts apt Debian hors liste réseau de la session) ; construite par la CI GitHub |

## Phase 1 — Rose desktop
| Mesure | Résultat |
|---|---|
| CTest (lecteur, métadonnées, scan) | 3/3 OK |
| Lecteur avec mpg123 réel (sortie `dummy`) | démarre, FIFO ouverte, chemin piégé `…\nquit` refusé, arrêt propre ; un autre processus mpg123 de l'utilisateur **n'est plus tué** |
| cppcheck (warning, portability, performance) | 0 constat |
| Gitleaks (historique complet) | 0 fuite |

## Phase 1 — client iPhone simulé (2026-12-16)
`tools/sim_ios_client.py` rejoue contre Navidrome v0.65.0 (dataset synthétique 1 000 titres + 1 pochette) les appels OpenSubsonic d'une appli iOS type Amperfy.
Résultat : **28/28 vérifications réussies** (1 exécution), notamment :
- authentification jeton+sel, mauvais mot de passe refusé (code 40), 8 extensions OpenSubsonic annoncées ;
- navigation artistes → albums → titres, `search3`, pochette 300 px (image/jpeg) ;
- stream brut identique octet pour octet au fichier d'origine (SHA-256), `Accept-Ranges: bytes`, réponses 206 pour `bytes=0-1` (sonde AVPlayer) et `bytes=N-` (reprise) ;
- transcodage MP3 et Opus 128k décodables par ffprobe, durée ±0,1 s ;
- scrobble (en cours + terminé → compteur), favoris, playlists (création, modification, suppression), file d'attente sauvegardée et restaurée à 42 s, 5 streams transcodés en parallèle, endpoint `download`.

**Non couvert (nécessite un iPhone réel)** : lecture en arrière-plan, contrôles de l'écran verrouillé, Bluetooth/AirPlay/CarPlay, coupures réseau Wi-Fi ↔ 4G, cache hors ligne de l'appli, comportement des applis tierces elles-mêmes.
Remarque droits : Navidrome sert `download` à tout utilisateur connecté ; c'est acceptable parce que seuls les fichiers validés par Rose Core sont exposés (D-009), mais une restriction par licence n'existe pas encore côté Navidrome.

## Phase 2 — Rose Core (2026-12-16)
| Mesure | Résultat |
|---|---|
| Tests pytest | 37/37 OK, couverture 95 % |
| pip-audit | Aucune vulnérabilité connue |
| Doublons entre formats | Le même enregistrement (mélodie synthétique 20 s) en plusieurs formats est signalé comme doublon probable (test) ; un son pur sans empreinte est toléré |
| MusicBrainz | Analyse des réponses et limite 1 req/s testées avec des réponses simulées ; **aucun appel réel** (hôte non autorisé) |
| Navidrome v0.65.0 → Rose Core | 1 scrobble Subsonic (`/rest/scrobble`) → 1 écoute enregistrée, stats correctes (1 exécution) |
| Podcasts (PR 3) | 50/50 tests OK, couverture 94 % ; anti-SSRF, redirections, XML hostile, isolation testés avec un faux réseau ; aucun flux réel récupéré (pas de DNS direct dans l'environnement cloud) |

## Phase 3 — recommandations de référence (2026-12-16)
Protocole : `tools/gen_synthetic_history.py --evaluate --seed 1..10` (300 sessions, 6 « goûts », 192 titres, ~2 200 écoutes par graine). Pour chacune des 20 dernières sessions, le modèle ne voit que le passé ; vérité terrain = titres de la session ; K = 10. Moyenne ± écart-type sur 10 graines.

| Stratégie | Precision@10 | Recall@10 | NDCG@10 |
|---|---|---|---|
| popularité (décroissance 30 j) | 0,138 ± 0,015 | 0,235 ± 0,031 | 0,212 ± 0,045 |
| hybride | 0,104 ± 0,028 | 0,172 ± 0,048 | 0,155 ± 0,042 |
| co-écoute | 0,085 ± 0,023 | 0,140 ± 0,036 | 0,125 ± 0,037 |
| hasard (référence) | 0,037 ± 0,013 | 0,056 ± 0,019 | 0,045 ± 0,017 |

Lecture : toutes les stratégies battent le hasard (×2 à ×4,7 en NDCG). Sur ces données, la popularité est la meilleure, d'où son choix par défaut. Limite : dans le générateur, chaque session tire un goût indépendamment de la précédente, ce qui désavantage la co-écoute ; **ces chiffres ne disent rien de ton usage réel**. À refaire sur ton historique.

## Phase 3 — analyse audio (2026-12-16)
Protocole : `PYTHONPATH=services/core python3 tools/eval_audio_analysis.py --seed-base {0,100,200}`. 216 morceaux synthétiques de 30 s par série : 9 tempos (70 à 174 BPM) × 24 tonalités ; accords I–IV–V–I, mélodie aléatoire dans la gamme, percussion sur les temps.

| Mesure | Résultat (3 séries, 648 morceaux) |
|---|---|
| Tempo à ±4 % | 648/648 |
| Tonalité exacte (note + mode) | 648/648 |
| Version initiale (FFT 2048 pour la tonalité) | 73 % de tonalités justes, surtout des confusions à la quinte ; corrigé par une FFT 8192 (résolution suffisante pour les demi-tons graves) |

Limite : ces morceaux sont « faciles » (harmonie et rythme nets). Aucune mesure sur de la vraie musique : il faudrait un jeu annoté dont les droits le permettent (ex. tes propres morceaux, dont tu connais tempo et tonalité).

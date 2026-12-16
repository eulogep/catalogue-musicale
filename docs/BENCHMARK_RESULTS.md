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

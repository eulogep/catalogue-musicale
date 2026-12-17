# LICENSE_AUDIT — Phase 0

## 1. Le dépôt lui-même — RÉSOLU (2026-12-16)
- Le propriétaire du dépôt a déclaré être **seul détenteur des droits** et a demandé une licence open source.
- Licence retenue : **GPL-3.0-or-later** (`LICENSE`, texte GNU officiel, SHA-256 `3972dc97…986`).
- Pourquoi : compatible avec les bibliothèques liées (GTK, libmpg123, libsndfile : LGPL ; SQLite : domaine public) et avec les briques
  copyleft prévues dans Rose Core (mutagen GPL-2.0-or-later, Essentia AGPL-3.0 via combinaison GPL-3/AGPL-3). Une licence permissive (MIT)
  aurait été possible pour le code C seul, mais aurait imposé de contourner mutagen/Essentia ensuite. Le propriétaire étant seul titulaire, il peut relicencier plus tard.

## 2. Contenus présents dans le dépôt
| Fichier | Constat | Action proposée |
|---|---|---|
| `test.mp3` (134 s, 256 kb/s, aucun tag) | Propriétaire (2026-12-16) : « juste des fichiers de musique pour tester » — titulaire des droits non identifié | Les tests n'en dépendent plus (fixture synthétique) ; retrait du dépôt public proposé, en attente d'accord |
| `test2.wav` (38 s, aucun tag) | idem | idem |
| `test_tags.wav` (5 s, tags « Moi / Mon Super Test ») | Fichier de test personnel probable | Conserver si confirmé |
| `euloge.jpg` | Image personnelle probable | Confirmer |

Le retrait d'un fichier de l'historique Git public exige une réécriture d'historique : **non fait**, nécessite accord explicite.

## 3. Bibliothèques, modèles, poids
Voir `MUSIC_TOOLS_REGISTRY.json` (colonnes `license_code` et `license_weights`). Points d'attention :
- **Non commercial** : poids Essentia (CC BY-NC-SA 4.0), MusicGen (CC BY-NC 4.0), API Jamendo (gratuite en non commercial). Compatibles avec l'usage personnel (scénario A) ; bloquants pour le scénario C.
- **Copyleft réseau** : Essentia (AGPL-3.0) → isoler dans un worker ; ne pas exposer publiquement un service modifié sans publier ses sources.
- **GPL** : Navidrome, mutagen, Picard, pytaglib → usage en processus séparé ; aucune redistribution binaire prévue.
- Données d'entraînement des modèles (CLAP, Whisper, ACE-Step) : non auditées → statut « à vérifier », aucun entraînement sur contenus non autorisés.

## 4. Sources de contenus
Voir `SOURCE_REGISTRY.md`. Aucune source externe n'est activée.

## Phase 3 — briques IA (2026-12-17)
| Composant | Licence | Vérifié |
|---|---|---|
| CLAP `laion/clap-htsat-unfused` | Apache-2.0 | fiche Hugging Face |
| Demucs 4.1.0 | MIT | PyPI |
| openai-whisper 20250625 | MIT | PyPI |
| Qwen3 via Ollama | Apache-2.0 (Qwen3) ; Ollama MIT | non revérifié aujourd'hui |

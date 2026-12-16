# LICENSE_AUDIT — Phase 0

## 1. Le dépôt lui-même — BLOCKED (décision humaine)
- **Aucun fichier LICENSE.** README : « developed for educational purposes as part of a technical challenge ».
- Auteurs cités dans le README : Helle Carmelle, Rivrin Clement ; commit unique par le propriétaire du dépôt.
- À confirmer par l'utilisateur : droit de modifier et publier ce code, choix d'une licence.

## 2. Contenus présents dans le dépôt
| Fichier | Constat | Action proposée |
|---|---|---|
| `test.mp3` (134 s, 256 kb/s, aucun tag) | Provenance inconnue | Confirmer la provenance, sinon retirer et remplacer par audio synthétique |
| `test2.wav` (38 s, aucun tag) | Provenance inconnue | idem |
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

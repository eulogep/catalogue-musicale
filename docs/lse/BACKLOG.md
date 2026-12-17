# Backlog Love Song Engine

Format abrégé : ID · titre · objectif · dépendances · critère d'acceptation · risques · rollback · statut.

## Phase 0–1 (fait dans ce lot)
| ID | Titre | Critère d'acceptation | Statut |
|---|---|---|---|
| LSE-B01 | Audit préalable | rapport + sources vérifiées | DONE (docs absents) |
| LSE-B02 | Stats lexicales | tests TF/log-odds/NPMI verts | DONE |
| LSE-B03 | Rimes/HHI/clichés | tests FR/EN verts, langues non gérées → None | DONE |
| LSE-B04 | Similarité | copie → review, sans rapport → pass | DONE |
| LSE-B05 | Song Creator + export manuel | 8 rubriques exportées | DONE |
| LSE-B06 | Replay-50 Lab (aveugle, consentement, stats) | parcours complet testé | DONE |

## Suite proposée
| ID | Titre | Objectif | Dépend de | Acceptation | Risques | Rollback |
|---|---|---|---|---|---|---|
| LSE-B07 | Calibrer les seuils de similarité | seuils fondés sur paires annotées | œuvres de l'utilisateur | taux de faux positifs/négatifs mesuré | peu de données | revenir aux seuils v0.1 |
| LSE-B08 | Lire les 4 documents de conception | aligner J(P) et décisions | dépôt des fichiers par l'utilisateur | écarts listés dans DECISION_LOG | contradictions | — |
| LSE-B09 | Backend LLM optionnel | paroles plus naturelles, mêmes contraintes | `rose_core.ai` (consentement, coûts) | comparé à rules-v1 sur mêmes briefs | coût, homogénéisation | désactivé par défaut |
| LSE-B10 | Pistes bibliographiques §4.2 | statut vérifié par entrée | réseau | SOURCE_REGISTRY à jour | références inexistantes | — |
| LSE-B11 | Corpus réel autorisé | stats sur données sous licence | décision usage (commercial ou non) | 100 % provenance | licences | retirer la source |
| LSE-B12 | Phonétique par langue | syllabes/accent fiables FR/EN | audit d'un outil (ex. phonémiseur) | erreur mesurée sur liste annotée | licences des dictionnaires | règles actuelles |
| LSE-B13 | Mesures audio automatiques des variantes | tempo/tonalité/énergie via `rose_core.analysis` | — | stockées dans `auto_metric` | — | — |
| LSE-B14 | Intelligibilité (WER Whisper sur le Mac) | proxy d'intelligibilité | `karaoke.py`, Mac | WER par variante | qualité ASR sur chant | — |
| LSE-B15 | Modèle de comptage à effets mixtes | analyse adaptée aux réécoutes | audit statsmodels | résultats cohérents avec simulation | dépendance lourde | tests de permutation |
| LSE-B16 | Apprentissage des poids J | poids appris sur préférences | données Replay-50 réelles | validation croisée | sur-apprentissage | poids v0.1 |
| LSE-B17 | Expériences à une dimension | isoler un effet (ex. hook seul) | B06 | plan pré-enregistré | — | — |
| LSE-B18 | Écran participant phase différée | rappel J+7 | B06 | testé navigateur | — | — |
| LSE-B19 | Export CSV/PDF des résultats | dossier d'expérience | B06 | fichiers générés | — | — |

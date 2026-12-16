# SKILLS_REGISTRY — compétences musicales Hermes (contrats proposés)

Statut : **PROPOSED**. Ce sont des contrats à implémenter après audit de Hermes, pas des outils existants.

| Outil MCP | Entrée | Sortie | Droit | Phase |
|---|---|---|---|---|
| search_music | `query`, `limit≤50`, `filters` | liste de titres disponibles et autorisés | lecture | 2 |
| get_track / get_artist / get_album | `id` | fiche + licence + disponibilité | lecture | 2 |
| create_playlist | `name`, `track_ids[]` | `playlist_id` | écriture limitée | 3 |
| add_to_playlist | `playlist_id`, `track_ids[]` | ok | écriture limitée | 3 |
| recommend_music | `seed`, `context`, `k` | titres + raison + score | lecture | 3 |
| natural_language_search | `text` (ex. « calme pour travailler ») | titres via CLAP + règles | lecture | 3 |
| analyze_audio | `track_id` | BPM, tonalité, énergie (estimations) | job | 3 |
| dj_transition_plan | `playlist_id` | ordre par BPM/tonalité (Camelot) | lecture | 3 |
| karaoke_prepare | `track_id` | stems + paroles alignées (fichier perso uniquement) | job | 3 |
| get_listening_stats | `period` | agrégats | lecture | 3 |
| get_import_status | `job_id` | état, erreurs, quarantaine | lecture | 2 |
| get_storage_usage / get_service_health | — | métriques | lecture | 5 |

Règles : réponses ne contenant que des titres disponibles ; un titre absent est signalé explicitement ; aucune suppression sans validation ; aucune commande shell ; secrets jamais renvoyés.

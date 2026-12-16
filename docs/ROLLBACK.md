# ROLLBACK

| Changement | Procédure inverse | Testé |
|---|---|---|
| Documentation Phase 0 | Fermer la PR ou `git revert` du commit de docs | Trivial |
| Correctifs de build C (commit séparé) | `git revert <commit>` → retour exact à l'état initial (build en échec) | Oui : le diff ne touche que 4 fichiers, fins de ligne CRLF préservées |
| Workflow CI | Supprimer `.github/workflows/rose-build.yml` | Trivial |
| Licence GPL-3.0 | `git revert` du commit de licence (le titulaire unique peut relicencier) | Trivial |
| Lecteur Rose sécurisé | `git revert` du commit `fix(lecteur)` | Oui (CTest repasse sur l'ancien code moins le test) |
| Navidrome Docker (dev) | `docker compose -f deploy/compose.dev.yml down` **sans `-v`** ; musique montée en lecture seule, jamais modifiée | Oui (up/down répétés sur datasets synthétiques) |
| Rose Core | Arrêter le service ; la boîte de dépôt est en lecture seule et n'est jamais modifiée ; supprimer `ROSE_STORE_DIR` efface uniquement les copies | Oui (bout en bout) |
| Futur : skill Hermes | Désinstallation documentée dans `docs/hermes/` avant installation | À faire Phase 5 |

Règle : jamais de `docker compose down -v` sur des données existantes sans autorisation ; une sauvegarde n'est valable qu'après une restauration testée.

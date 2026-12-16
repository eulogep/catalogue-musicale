# ROLLBACK

| Changement | Procédure inverse | Testé |
|---|---|---|
| Documentation Phase 0 | Fermer la PR ou `git revert` du commit de docs | Trivial |
| Correctifs de build C (commit séparé) | `git revert <commit>` → retour exact à l'état initial (build en échec) | Oui : le diff ne touche que 4 fichiers, fins de ligne CRLF préservées |
| Workflow CI | Supprimer `.github/workflows/rose-build.yml` | Trivial |
| Futur : Navidrome Docker | `docker compose down` **sans `-v`** ; volume musique monté en lecture seule, jamais modifié | À tester Phase 1 |
| Futur : skill Hermes | Désinstallation documentée dans `docs/hermes/` avant installation | À faire Phase 5 |

Règle : jamais de `docker compose down -v` sur des données existantes sans autorisation ; une sauvegarde n'est valable qu'après une restauration testée.

# Love Song Engine — prototype (lse-0.1.0)

Statistiques de paroles, moteur de rimes/clichés, contrôle de similarité, Song Creator avec export manuel pour générateur musical, et Replay-50 Lab (écoute à l'aveugle, réécoutes volontaires, statistiques). Hors ligne, gratuit, aucune API payante.

```
pip install -e ".[test]" && pytest
LSE_ADMIN_TOKEN=change-moi uvicorn lse.api:create_app --factory --host 127.0.0.1 --port 8090
```
Variables : `LSE_DATA` (dossier des données, défaut `./lse-data`), `LSE_ADMIN_TOKEN`, `LSE_MAX_AUDIO_MB` (60), `LSE_CORPUS` (JSONL au schéma LSE), `LSE_REFERENCE_DIR` (vos textes .txt pour le contrôle de similarité).

Documentation : `docs/lse/`. Les scores sont descriptifs et provisoires ; aucun ne prédit un succès.

# Rose Core (MVP)

Service qui contrôle les droits avant qu'un morceau n'entre dans la bibliothèque servie par Navidrome.
Règles : `docs/adr/0003-gouvernance-contenus.md`. Licence : GPL-3.0-or-later.

## Démarrage local
```bash
export ROSE_CORE_TOKEN="$(python3 -c 'import secrets;print(secrets.token_urlsafe(32))')"   # ne jamais commiter
export ROSE_INBOX_DIR=~/rose/inbox ROSE_STORE_DIR=~/rose/store MUSIC_DIR=~/rose/store/library
docker compose -f deploy/compose.dev.yml --profile core up -d --build
```

## Premier compte, connexion, import
```bash
# 1. créer l'admin avec le jeton de service (seul usage de ce jeton)
curl -s -H "Authorization: Bearer $ROSE_CORE_TOKEN" -H 'Content-Type: application/json' \
  -d '{"username":"euloge","password":"<12 caractères minimum>","role":"admin"}' http://127.0.0.1:8080/users
# 2. se connecter → jeton de session (24 h)
SESSION=$(curl -s -H 'Content-Type: application/json' -d '{"username":"euloge","password":"…"}' \
  http://127.0.0.1:8080/auth/login | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])')
# 3. importer un fichier déposé dans la boîte de dépôt
curl -s -H "Authorization: Bearer $SESSION" -H 'Content-Type: application/json' \
  -d '{"path":"mon-titre.flac","license_code":"personal-owned","can_stream":true,"authorization_ref":"CD acheté"}' \
  http://127.0.0.1:8080/imports
```
Sans licence reconnue, l'import part en **quarantaine** ; un admin le valide avec `POST /imports/{id}/approve`.

## Podcasts autorisés (désactivé par défaut)
`ROSE_PODCASTS_ENABLED=1`, puis :
1. `POST /podcasts {"url": "https://…/feed.xml"}` : l'abonnement est **en attente** ;
2. un admin : `POST /podcasts/{id}/decision {"status": "APPROVED", "attestation": "flux officiel publié par l'éditeur"}` ;
3. `POST /podcasts/{id}/refresh` (une fois toutes les 15 min au plus), puis `GET /podcasts/{id}/episodes`.

Rose Core ne télécharge aucun épisode : `enclosure_url` est l'adresse officielle de l'éditeur, lue directement par le client.


```bash
pip install -e ".[test]" coverage && coverage run --source=rose_core -m pytest -q && coverage report
```

# Installer les briques IA de Rose sur ton Mac

Recherche en langage naturel (CLAP), assistant local (Ollama) et karaoké (Demucs + Whisper).
Tout tourne **sur ton Mac** : aucune musique ni aucun historique ne part ailleurs.

> Statut : code TESTED avec des modèles simulés dans la CI. **Rien de tout cela n'a encore tourné avec les vrais
> modèles** (l'environnement de développement ne peut pas les télécharger). Ton premier essai est le vrai test.

## Avant de commencer
- Mac Apple Silicon (M1 ou plus récent) conseillé. Mémoire : 16 Go confortable, 8 Go possible avec de petits modèles.
  Ces chiffres sont des estimations, pas des mesures.
- Espace disque : environ 6 à 10 Go (PyTorch, modèles CLAP, Demucs, Whisper, un modèle Ollama).
- Docker sur Mac n'a pas accès à la puce graphique : pour ces briques, lance Rose Core **directement sur le Mac**
  (étape 1), pas dans le conteneur.

## 1. Rose Core en natif avec les extras IA
```bash
brew install python@3.13 ffmpeg chromaprint
cd catalogue-musicale/services/core
python3.13 -m venv .venv && source .venv/bin/activate
pip install -e ".[ai]"
pip install demucs==4.1.0 openai-whisper==20250625   # karaoké (licences MIT)
pip-audit                                             # vérifier les vulnérabilités connues
export ROSE_CORE_TOKEN=$(python -c 'import secrets;print(secrets.token_urlsafe(32))')
export ROSE_SECRETS_KEY=$(python -m rose_core.secretbox)
export ROSE_INBOX=~/RoseInbox ROSE_STORE=~/RoseStore
uvicorn --factory rose_core.api:create_app --host 127.0.0.1 --port 8080
```
Garde `ROSE_SECRETS_KEY` en lieu sûr (gestionnaire de mots de passe) : sans elle, les jetons ChatGPT chiffrés sont perdus.

## 2. Recherche en langage naturel
- Sans rien installer de plus, `POST /search {"q": "quelque chose de calme en mineur"}` marche déjà : Rose comprend
  le tempo (« calme », « énergique », « 128 bpm »), le mode (« triste », « majeur »), la tonalité (« sol mineur ») et
  les mots du titre ou de l'artiste. Analyse d'abord tes titres : `POST /audio/{id}/analyze`.
- Pour comparer au **son** (« piano feutré », « guitare saturée ») : `export ROSE_CLAP_ENABLED=1`, redémarre, puis
  `POST /audio/{id}/embed` pour chaque titre. Le modèle `laion/clap-htsat-unfused` (Apache-2.0, ≈ 600 Mo) est
  téléchargé une fois depuis Hugging Face.

## 3. Assistant local (Ollama)
```bash
brew install ollama && ollama serve &
ollama pull qwen3:8b        # modèle ouvert (Apache-2.0) ; qwen3:4b si 8 Go de mémoire
export ROSE_OLLAMA_URL=http://127.0.0.1:11434/v1 ROSE_AI_MODEL_OLLAMA=qwen3:8b
```
Puis (admin) `POST /ai/providers/ollama/settings {"enabled": true}`, (toi) `PUT /ai/consent/ollama {}` et
`POST /assistant/playlist {"message": "une heure de musique pour cuisiner, plutôt joyeuse"}`.
L'assistant ne choisit que des titres de ta bibliothèque, et les remet dans un ordre de mixage (tonalité, tempo).

## 4. Karaoké
`GET /karaoke/status` doit répondre `available: true`. Ensuite `POST /audio/{id}/karaoke {"language": "fr"}`, puis
`GET /audio/{id}/karaoke` (paroles horodatées), `/karaoke/instrumental` (piste sans voix) et `/karaoke/lyrics.lrc`.
Compte quelques minutes par titre au premier passage. Les résultats restent privés et hors de la bibliothèque
partagée par Navidrome.

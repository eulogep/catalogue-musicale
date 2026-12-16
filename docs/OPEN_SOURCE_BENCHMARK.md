# OPEN_SOURCE_BENCHMARK — audit des briques open source (Phase 0)

> Aucune mesure de performance n'a encore été faite : ce document est un **audit documentaire**. Les mesures iront dans `BENCHMARK_RESULTS.md`.

Date : 2026-12-16. Méthode : pages GitHub (via outil de lecture web), registres officiels interrogés en direct
(PyPI JSON, proxy Go, registre Docker Hub pour les architectures). Le nombre d'étoiles n'est pas utilisé comme critère.

Légende des sources : **[R]** registre interrogé par commande ce jour · **[G]** page GitHub lue ce jour (copie ≤ 3 mois) ·
**[M]** connaissance antérieure non revérifiée ce jour (à confirmer avant adoption).

Non réalisé à ce stade (prévu Phase 1–2) : scan de vulnérabilités (OSV-Scanner/Trivy), mesures CPU/RAM, lecture des issues critiques,
analyse des dépendances transitives. Ces colonnes sont donc absentes plutôt qu'estimées.

## 1. Règle de tri préalable : droits sur le contenu (section 6 du master prompt)

Tout composant dont **la fonction principale est de récupérer de l'audio depuis une plateforme sans autorisation du titulaire**
(YouTube, YouTube Music, Spotify→YouTube, Soulseek…) est **REJECT pour toute fonction d'acquisition**, quelle que soit sa licence logicielle.
Une licence open source couvre le code, pas les œuvres.

## 2. Périmètre principal

| Dépôt | Version / date | Licence SPDX | Fonction | Décision | Justification |
|---|---|---|---|---|---|
| navidrome/navidrome | v0.65.0 — 2026-11-29 [R] | GPL-3.0 [G] | Serveur musical Go, API Subsonic/OpenSubsonic, transcodage à la volée (Opus), scan de bibliothèque | **ADOPT** (service séparé) | Couvre scan, indexation, streaming, transcodage, playlists, favoris, multi-utilisateur. Image Docker amd64/arm64/arm/riscv64 [R]. Utilisé comme processus distinct via API → pas d'intégration de code GPL dans Euloge Core. |
| jellyfin/jellyfin | — | GPL-2.0 [G] | Serveur multimédia .NET (vidéo d'abord) | **REJECT (MVP)** / alternative de repli | Plus lourd, orienté vidéo ; la musique n'est pas son cœur. Images amd64/arm64 [R]. |
| FFmpeg/FFmpeg | miroir de git.ffmpeg.org [G] | LGPL-2.1-or-later, parties GPL optionnelles [G][M] | Décodage/transcodage | **ADOPT** (binaire, worker isolé) | Déjà embarqué par Navidrome. Utiliser une build LGPL ; exécuter avec limites CPU/RAM/temps, sans réseau. |
| quodlibet/mutagen | 1.48.1 — 2026-06-25 [R] | GPL-2.0-or-later [R] | Lecture/écriture de tags (MP3, FLAC, MP4, Ogg, Opus…) | **ADAPT** | Utile pour le pipeline d'import (Bronze). Licence GPL : acceptable en auto-hébergement ; à isoler dans un worker si redistribution envisagée. Alternative à évaluer : `tinytag` (MIT, lecture seule) [M]. |
| henriquesebastiao/downtify | pas de release publiée [G] | AGPL-3.0 [G] | Téléchargeur auto-hébergé : métadonnées Spotify, **audio depuis YouTube Music/YouTube/SoundCloud/Soulseek** | **REJECT** (acquisition) · STUDY (UI du lecteur) | Fonction principale incompatible avec la section 6. |
| dx616b/downtify-ng | **non vérifié** | non vérifié | Dérivé présumé de Downtify | **REJECT** (par défaut) | La page n'a pas pu être lue (limite du service de lecture web, 2 essais) ; même famille fonctionnelle supposée → à confirmer. |
| yt-dlp/yt-dlp | 2026.12.12 — 2026-12-13 [R] | Unlicense (binaires PyInstaller : GPL-3.0-or-later) [G] | Téléchargeur audio/vidéo multi-sites | **REJECT** | Récupération d'audio hors autorisation. Pas d'usage, même « pour les métadonnées ». |
| sigma67/ytmusicapi | 1.12.4 — 2026-11-17 [R] | MIT [R] | API **non officielle** YouTube Music émulant le client web avec les cookies de l'utilisateur [G] | **REJECT** | Repose sur l'émulation d'un client avec cookies personnels : risque CGU + fuite de secrets. Pour les liens YouTube, n'utiliser que la redirection vers la lecture officielle. |
| spotDL/spotify-downloader | 4.6.0 — 2026-10-26 [R] | MIT [R] | Cherche les titres Spotify sur YouTube et les télécharge via yt-dlp [G] | **REJECT** | Acquisition non autorisée. |

## 3. Périmètre complémentaire

| Dépôt | Version / date | Licence | Décision | Justification |
|---|---|---|---|---|
| opensubsonic/open-subsonic-api | spécification | [M] à confirmer | **ADOPT** (contrat) | Interface stable entre Euloge et le moteur musical → moteur remplaçable (Navidrome, Gonic, LMS…). |
| jeffvli/feishin | — | GPL-3.0 [G] | **STUDY** | Client Electron/web pour Navidrome/Jellyfin/OpenSubsonic, image Docker ghcr. Référence UX ; peut servir de client de test pendant la Phase 1. Ne pas forker : identité Euloge originale. |
| metabrainz/picard | 3.0.6 — 2026-12-01 [R] | GPL-2.0-or-later [R] | **STUDY** | Application de bureau ; on consomme directement l'API MusicBrainz plutôt que Picard. Picard reste un outil manuel recommandé à l'utilisateur. |
| MusicBrainz API (`musicbrainzngs`) | 0.7.1 — 2020-01-11 [R] | BSD-2-Clause [R] | **ADAPT** (Phase 2) | Client Python peu maintenu (2020) → préférer appels HTTP directs avec limitation à 1 req/s et User-Agent générique [M]. |
| metabrainz/listenbrainz-server | — | GPL-2.0 [M] | **STUDY** / ADAPT optionnel | Envoi d'écoutes uniquement avec consentement explicite (confidentialité, section 19). |
| MTG/essentia | 2.1b6.dev1438 — 2026-05-19 [R] | Code AGPL-3.0-only [R] ; **modèles CC BY-NC-SA 4.0** (licence propriétaire sur demande) [G] | **ADAPT** (Phase 3) | BPM, tonalité, énergie, embeddings. Usage personnel non commercial compatible ; scénario C (multi-utilisateur) bloqué sans licence. Worker isolé. |
| acoustid/chromaprint | — | LGPL-2.1-or-later [M] ; binaire GPL si compilé avec FFTW3 [G] | **ADAPT** (Phase 2) | Empreinte acoustique (`fpcalc`) pour la déduplication. Le service AcoustID (API) a ses propres conditions et nécessite une clé [M] → à vérifier avant usage. `pyacoustid` 1.3.1 MIT [R]. |
| DroppedNeedle/DroppedNeedle | — | AGPL-3.0 [site officiel] | **REJECT** (acquisition) · STUDY (UX de recherche MusicBrainz) | Pilote des clients de téléchargement (slskd/Soulseek, SABnzbd) → acquisition sans garantie de droits. |
| facebookresearch/faiss | faiss-cpu 1.16.1 — 2026-12-04 [R] | MIT [R] | **STUDY** | Surdimensionné pour < 100 000 titres ; une recherche exacte en NumPy ou pgvector suffit. |
| pgvector/pgvector | ext. Postgres ; image amd64/arm64 [R] | PostgreSQL License [M] | **ADAPT** (Phase 3, si PostgreSQL) | Recherche vectorielle dans la base unique, sans service supplémentaire. |
| ollama/ollama | image amd64/arm64 [R] | MIT [M] | **ADAPT** (Phase 3) | LLM local pour l'assistant ; un dossier `~/.ollama` existe sur le Mac (contenu non vérifié). Aucune donnée d'écoute envoyée à un fournisseur externe sans consentement. |
| ggml-org/llama.cpp | — | MIT [M] | **STUDY** | Moteur sous-jacent d'Ollama ; utile seulement si Ollama ne convient pas. |

## 3 bis. Briques ajoutées par le brief « Rose Music Intelligence OS »

Versions PyPI et licences Hugging Face interrogées le 2026-12-16 [R]. **Licence du code ≠ licence des poids** : les deux sont listées.

| Brique | Rôle | Version | Licence code | Licence poids/modèles | Décision | Remarque |
|---|---|---|---|---|---|---|
| beets | Organisation de bibliothèque, plugins MusicBrainz/Chromaprint | 2.15.0 (2026-12-06) | MIT | — | **ADAPT** (Phase 2) | Peut remplir RAW→SILVER (tags, déduplication) sans code maison |
| MusicBrainz Picard | Étiquetage manuel | 3.0.6 | GPL-2.0-or-later | — | STUDY | Outil utilisateur, pas une brique |
| TagLib / pytaglib | Lecture/écriture de tags (C++) | pytaglib 3.2.0 | LGPL-2.1/MPL-1.1 [M] ; pytaglib GPL-3.0-or-later [R] | — | **ADAPT** pour Rose (C) | Remplacerait mpg123/sndfile pour les tags dans l'appli C (couvre MP4/Opus/ID3) |
| miniaudio | Lecture audio en bibliothèque C, un seul header | — | Public domain / MIT-0 [M] | — | **ADAPT** pour Rose (C) | Remplacerait `system("mpg123 …")` + FIFO (sécurité + contrôle) |
| FFmpeg | Décodage/transcodage | — | LGPL/GPL | — | ADOPT | voir §2 |
| librosa | Analyse audio (BPM, chroma, onset) | 1.1.0 (2026-12-14) | ISC | — | **ADOPT** (Phase 3) | Baseline simple avant Essentia |
| Essentia | Analyse audio avancée | 2.1b6.dev1438 | AGPL-3.0-only | CC BY-NC-SA 4.0 | ADAPT (perso uniquement) | voir §3 |
| Chromaprint | Empreinte acoustique | — | LGPL-2.1+ [M] | — | ADAPT | voir §3 |
| CLAP (`laion/clap-htsat-unfused`) | Embeddings audio-texte → recherche en langage naturel | laion-clap 1.1.7 (2025-05) | Apache-2.0 [R] | Apache-2.0 [HF] | **ADAPT** (Phase 3) | Base de la recherche « morceau calme pour travailler » ; données d'entraînement à auditer (LAION-Audio) |
| Demucs | Séparation de pistes (karaoké) | 4.1.0 (2026-07-11) | MIT | MIT [M] | **ADAPT** (Phase 3, karaoké) | GPU conseillé ; usage sur fichiers personnels uniquement |
| Whisper (`whisper-large-v3-turbo`) | Transcription de paroles | openai-whisper 20250625 | MIT | MIT [HF] | **ADAPT** | Paroles transcrites = œuvre dérivée : usage privé seulement |
| WhisperX | Alignement mot à mot (karaoké synchronisé) | 3.8.6 (2026-05-25) | BSD-2-Clause | dépend des modèles d'alignement [M] | **ADAPT** | Alimente `LigneParole.timestamp_ms` existant |
| ACE-Step 1.5 (`ACE-Music/Ace-Step1.5`) | Génération musicale locale | modèle maj. 2026-02-03 | MIT/Apache-2.0 [M] | **MIT** [HF] | **ADAPT** (Studio IA, isolé) | Candidat principal « alternative locale à Suno » ; ressources GPU à mesurer |
| YuE (`m-a-p/YuE-s1-7B…`) | Génération chanson avec paroles | 6,2 Md paramètres | Apache-2.0 [M] | Apache-2.0 [HF] | STUDY | Très lourd (7B) ; à tester seulement si GPU disponible |
| MusicGen (`facebook/musicgen-small`) | Génération instrumentale | audiocraft 1.3.0 (2024-06, peu actif) | MIT | **CC BY-NC 4.0** [HF] | STUDY | Poids non commerciaux ; dépôt peu actif |
| Ollama / LM Studio / DeepSeek / OpenRouter | LLM pour l'assistant | — | Ollama MIT [M] ; LM Studio propriétaire [M] | variable | Ollama **ADAPT** ; autres STUDY | Local d'abord ; OpenRouter/DeepSeek = envoi de données à un tiers → consentement + coût |

## 4. Alternatives repérées (à évaluer, non auditées)

- **Gonic** et **LMS (Lightweight Music Server)** : serveurs compatibles Subsonic plus légers que Navidrome → candidats de repli grâce au contrat OpenSubsonic [M].
- **tinytag** (MIT) : lecture de tags sans contrainte GPL [M].
- **beets** (MIT) : organisation de bibliothèque + plugins MusicBrainz/Chromaprint ; à étudier pour le pipeline d'import [M].

## 5. Sources de contenus (voir aussi SOURCE_REGISTRY.md)

- **Jamendo API** : gratuite en usage non commercial ; attribution obligatoire (artiste + Jamendo + lien vers la page du titre) ;
  les applications **ne doivent pas être conçues pour mettre en cache ni offrir d'accès hors ligne** ; usage commercial sur devis [G : devportal.jamendo.com/api_terms_of_use].
  → Streaming officiel uniquement, pas d'import local, pas de mode hors ligne.
- Free Music Archive, Internet Archive, Wikimedia Commons : licence **par œuvre** à lire et conserver ; non vérifiés ce jour.

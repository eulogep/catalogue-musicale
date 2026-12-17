# DECISIONS (journal)

| Date | ID | Décision | Statut |
|---|---|---|---|
| 2026-12-16 | ADR-0001 | Étendre ce dépôt + migration progressive ; code C conservé | PROPOSED |
| 2026-12-16 | ADR-0002 | Navidrome (service) + Rose Core (FastAPI) + clients (Rose desktop / OpenSubsonic / PWA) ; SQLite d'abord | PROPOSED |
| 2026-12-16 | ADR-0003 | Gouvernance des contenus : aucun téléchargeur, quarantaine par défaut | PROPOSED (règles fermes) |
| 2026-12-16 | D-004 | Correctifs de build minimaux appliqués au code C (4 fichiers) après baseline | IMPLEMENTED, TESTED |
| 2026-12-16 | D-005 | yt-dlp, spotDL, ytmusicapi, Downtify(-ng), DroppedNeedle : REJECT | VERIFIED (licences/fonctions lues) |
| 2026-12-16 | D-006 | Client principal : Rose desktop (C/GTK) d'abord, iPhone via client OpenSubsonic ; PWA en Phase 4 seulement si le besoin se confirme (choix de l'utilisateur) | VERIFIED (décision humaine) |
| 2026-12-16 | D-007 | Licence du dépôt : GPL-3.0-or-later (propriétaire seul titulaire des droits, demande d'une licence open source) | IMPLEMENTED |
| 2026-12-16 | D-008 | Rose Core sans ORM (sqlite3 standard) et sans mutagen : ffprobe pour valider et lire les tags (moins de dépendances, pas de GPL importé) | IMPLEMENTED |
| 2026-12-16 | D-009 | Navidrome ne voit que `library/` (fichiers validés par Rose Core), jamais la boîte de dépôt ni la quarantaine | IMPLEMENTED, TESTED |
| 2026-12-16 | D-010 | Comptes Rose Core : scrypt (bibliothèque standard), jetons de session opaques hachés en base, rôles admin/member, isolation par propriétaire ; pas de JWT (révocation simple) | IMPLEMENTED, TESTED |
| 2026-12-16 | D-011 | `test.mp3` / `test2.wav` conservés dans le dépôt (refus du propriétaire de les retirer ; risque R1 accepté par lui) | VERIFIED (décision humaine) |
| 2026-12-16 | D-012 | Alerte GitGuardian sur `tests/test_auth.py` (commit 96d609b) = faux positif : chaîne de test, jamais utilisée comme vrai mot de passe. Tests corrigés pour générer leurs valeurs ; historique non réécrit | IMPLEMENTED |
| 2026-12-16 | D-013 | Doublons : Chromaprint local (similarité ≥ 0,80, décalage ≤ 40 trames) ; aucune fusion ni suppression automatique, décision humaine | IMPLEMENTED, TESTED |
| 2026-12-16 | D-014 | MusicBrainz désactivé par défaut (`ROSE_MB_ENABLED=1`), 1 requête/s, simples propositions à valider ; aucun envoi d'empreinte à AcoustID | IMPLEMENTED |
| 2026-12-16 | D-015 | Historique : Rose Core expose une API compatible ListenBrainz que Navidrome utilise comme « serveur ListenBrainz » ; données locales, rien vers ListenBrainz.org ; opt-in `ROSE_SCROBBLE` avec Last.fm/Deezer/Spotify coupés | IMPLEMENTED, TESTED |
| 2026-12-16 | D-016 | Podcasts : abonnement RSS en attente jusqu'à approbation d'un admin avec attestation ; Rose Core lit le flux (métadonnées) mais ne télécharge aucun épisode, le client lit l'URL officielle ; désactivé par défaut (`ROSE_PODCASTS_ENABLED=1`) | IMPLEMENTED, TESTED |
| 2026-12-16 | D-017 | Recommandations : référence déterministe d'abord, par utilisateur uniquement (pas de filtrage collaboratif entre comptes) ; stratégie par défaut = popularité, la meilleure mesurée (NDCG@10 0,212 vs 0,045 au hasard, données synthétiques) | IMPLEMENTED, TESTED |
| 2026-12-16 | D-018 | Analyse audio en numpy seul (algorithmes classiques : flux spectral + autocorrélation, chroma + profils de Krumhansl) plutôt qu'Essentia (AGPL) ou librosa (dépendances lourdes : numba/llvmlite) ; à revoir si la précision sur de la vraie musique est insuffisante | IMPLEMENTED, TESTED (synthétique) |
| 2026-12-16 | D-019 | IA multi-fournisseurs (demande de l'utilisateur) : US (ChatGPT via abonnement, OpenAI, Claude, Gemini), Chine (DeepSeek, Qwen, Kimi, GLM), local (Ollama) ; désactivés par défaut, coûts acceptés par un admin, consentement par fournisseur et pour le profil d'écoute ; clés en variables d'environnement, jetons ChatGPT chiffrés (Fernet) | IMPLEMENTED, TESTED (simulé) |
| 2026-12-17 | D-020 | Briques IA lourdes (CLAP, Demucs, Whisper, LLM via Ollama) exécutées sur le Mac de l'utilisateur, en natif (Docker sur Mac sans accès GPU) ; dépendances optionnelles, jamais requises par la CI ; karaoké privé, paroles transcrites depuis l'audio (aucun site de paroles) ; l'assistant ne peut choisir que des titres de la bibliothèque | IMPLEMENTED, TESTED (simulé) |

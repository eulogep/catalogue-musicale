# BACKLOG priorisé (Phase 0 → Phase 1)

Priorité : P0 = bloquant, P1 = MVP, P2 = après MVP.

| ID | Item | Prio | Phase | Dépend de |
|---|---|---|---|---|
| B01 | Valider ADR-0001/0002/0003 (client principal : décidé, D-006) | P0 | 0 | utilisateur |
| B02 | Clarifier licence du dépôt et droits sur le code C des auteurs cités | P0 | 0 | utilisateur | **FAIT (GPL-3.0-or-later)** |
| B03 | Confirmer provenance de `test.mp3`, `test2.wav`, `euloge.jpg` ; sinon remplacer par audio synthétique | P0 | 0 | utilisateur |
| B04 | Donner accès lecture seule à Hermes / dossiers projets (ou export) pour l'inventaire | P0 | 0 | utilisateur |
| B05 | CI GitHub Actions : build CMake Rose + smoke test Xvfb | P1 | 1 | — (proposée dans cette PR) | **FAIT** |
| B06 | Ajouter Gitleaks, Semgrep, OSV-Scanner, SBOM (Syft) en CI | P1 | 1 | B05 | **PARTIEL (Gitleaks, cppcheck, pip-audit ; SBOM/Trivy à faire)** |
| B07 | Lecteur Rose : supprimer `system()`/FIFO 0666, valider les chemins (S1–S3), évaluer miniaudio | P1 | 1 | — | **FAIT (mpg123 conservé ; miniaudio : à évaluer)** |
| B08 | Réparer la commande de build de `tests/test_scan.c` ; tests automatisés (CTest) | P1 | 1 | B05 | **FAIT** |
| B09 | Retirer `test_app` et `.idea/` du suivi Git (sans réécrire l'historique) | P1 | 1 | — | **FAIT** |
| B10 | `deploy/compose.dev.yml` : Navidrome épinglé + volume musique en lecture seule + healthcheck | P1 | 1 | B01 | **FAIT** |
| B11 | Dataset audio synthétique reproductible (FFmpeg) 100/1 000/10 000 titres | P1 | 1 | — | **FAIT** |
| B12 | Rose Core (FastAPI) : auth, `ContentSource`/`ContentLicense`, import local → quarantaine → publication | P1 | 1 | B01 | **PARTIEL (gouvernance + import + API à jeton ; comptes utilisateurs à faire)** |
| B13 | Test iPhone via client OpenSubsonic sur réseau local | P1 | 1 | B10 |
| B14 | Métamodèle détaillé + diagrammes (classes, ER, séquences, déploiement) dans `docs/data/` | P1 | 1 | B01 |
| B15 | Benchmarks Navidrome sur B11 | P1 | 1 | B10, B11 | **FAIT (1 000 / 10 000)** |
| B16 | MusicBrainz + Chromaprint + beets (déduplication) | P2 | 2 | B12 | **PARTIEL (MusicBrainz + Chromaprint + doublons faits ; beets pas retenu pour le moment)** |
| B17 | Reco baseline + métriques Precision@K/NDCG@K | P2 | 3 | historique | **FAIT (mesuré sur données synthétiques)** |
| B18 | CLAP : recherche en langage naturel, évaluée vs recherche par tags | P2 | 3 | B17 | **FAIT (règles + CLAP optionnel ; évaluation réelle à faire sur le Mac)** |
| B19 | Karaoké : Demucs + WhisperX → `LigneParole` | P2 | 3 | — | **FAIT (Whisper ; WhisperX si l'alignement au mot est insuffisant)** |
| B20 | Assistant DJ : BPM/tonalité (librosa) + ordre Camelot | P2 | 3 | B18 | **FAIT (numpy au lieu de librosa ; vérifié sur synthétique seulement)** |
| B21 | Studio IA ACE-Step 1.5 isolé (mesure GPU/RAM d'abord) | P2 | 4 | matériel |
| B22 | Skills Hermes (contrats `SKILLS_REGISTRY.md`) | P2 | 5 | B04 |
| B23 | Audit Euloge Cloud / Contabo | P2 | 5 | accès |
| B24 | Liste des abonnements payants remplaçables (axe 24) | P2 | 3 | liste des abonnements de l'utilisateur |
| B25 | Comptes utilisateurs + rôles dans Rose Core, isolation par propriétaire, tests IDOR | P1 | 1 | — | **FAIT** |
| B26 | Navidrome indexe des fichiers tronqués à 10 000 titres : n'exposer à Navidrome que `library/` validé par Rose Core | P1 | 1 | B12 |
| B27 | Rose desktop ↔ Rose Core (import via l'API au lieu du scan direct) | P2 | 2 | B25 |
| B28 | Pipeline SBOM + Trivy quand le débit Docker Hub le permet (ou via la CI) | P1 | 1 | — |
| B29 | Historique d'écoute (ListenBrainz-compatible) + stats/export/effacement | P2 | 2 | B12 | **FAIT** |
| B30 | Podcasts autorisés (flux RSS validés par l'utilisateur, gouvernance ADR-0003) | P2 | 2 | B12 | **FAIT (test réseau réel à faire)** |
| B31 | Test MusicBrainz réel (autoriser musicbrainz.org dans l'environnement) | P2 | 2 | utilisateur |
| B32 | Podcasts dans l'appli iPhone (aujourd'hui disponibles via l'API Rose Core seulement) | P2 | 4 | B30 |

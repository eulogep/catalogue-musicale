# BACKLOG priorisé (Phase 0 → Phase 1)

Priorité : P0 = bloquant, P1 = MVP, P2 = après MVP.

| ID | Item | Prio | Phase | Dépend de |
|---|---|---|---|---|
| B01 | Valider ADR-0001/0002/0003 (client principal : décidé, D-006) | P0 | 0 | utilisateur |
| B02 | Clarifier licence du dépôt et droits sur le code C des auteurs cités | P0 | 0 | utilisateur |
| B03 | Confirmer provenance de `test.mp3`, `test2.wav`, `euloge.jpg` ; sinon remplacer par audio synthétique | P0 | 0 | utilisateur |
| B04 | Donner accès lecture seule à Hermes / dossiers projets (ou export) pour l'inventaire | P0 | 0 | utilisateur |
| B05 | CI GitHub Actions : build CMake Rose + smoke test Xvfb | P1 | 1 | — (proposée dans cette PR) |
| B06 | Ajouter Gitleaks, Semgrep, OSV-Scanner, SBOM (Syft) en CI | P1 | 1 | B05 |
| B07 | Lecteur Rose : supprimer `system()`/FIFO 0666, valider les chemins (S1–S3), évaluer miniaudio | P1 | 1 | — |
| B08 | Réparer la commande de build de `tests/test_scan.c` ; tests automatisés (CTest) | P1 | 1 | B05 |
| B09 | Retirer `test_app` et `.idea/` du suivi Git (sans réécrire l'historique) | P1 | 1 | — |
| B10 | `deploy/compose.dev.yml` : Navidrome épinglé + volume musique en lecture seule + healthcheck | P1 | 1 | B01 |
| B11 | Dataset audio synthétique reproductible (FFmpeg) 100/1 000/10 000 titres | P1 | 1 | — |
| B12 | Rose Core (FastAPI) : auth, `ContentSource`/`ContentLicense`, import local → quarantaine → publication | P1 | 1 | B01 |
| B13 | Test iPhone via client OpenSubsonic sur réseau local | P1 | 1 | B10 |
| B14 | Métamodèle détaillé + diagrammes (classes, ER, séquences, déploiement) dans `docs/data/` | P1 | 1 | B01 |
| B15 | Benchmarks Navidrome sur B11 | P1 | 1 | B10, B11 |
| B16 | MusicBrainz + Chromaprint + beets (déduplication) | P2 | 2 | B12 |
| B17 | Reco baseline + métriques Precision@K/NDCG@K | P2 | 3 | historique |
| B18 | CLAP : recherche en langage naturel, évaluée vs recherche par tags | P2 | 3 | B17 |
| B19 | Karaoké : Demucs + WhisperX → `LigneParole` | P2 | 3 | — |
| B20 | Assistant DJ : BPM/tonalité (librosa) + ordre Camelot | P2 | 3 | B18 |
| B21 | Studio IA ACE-Step 1.5 isolé (mesure GPU/RAM d'abord) | P2 | 4 | matériel |
| B22 | Skills Hermes (contrats `SKILLS_REGISTRY.md`) | P2 | 5 | B04 |
| B23 | Audit Euloge Cloud / Contabo | P2 | 5 | accès |
| B24 | Liste des abonnements payants remplaçables (axe 24) | P2 | 3 | liste des abonnements de l'utilisateur |

# ROADMAP

| Phase | Contenu | Statut |
|---|---|---|
| 0 — Découverte et audit | Inventaire, audit Rose, audit OSS/licences, architecture, backlog, baseline + build réparé | **PARTIAL** (local, Hermes, Contabo BLOCKED) |
| 1 — MVP fonctionnel | CI (build Rose + scans), Navidrome en Docker local sur une bibliothèque de test, Rose Core (auth, gouvernance, import local en quarantaine), accès iPhone via client OpenSubsonic, sécurité lecteur Rose (S1–S3) | PARTIAL (livré, test iPhone réel OK) |
| 2 — Enrichissement | MusicBrainz, Chromaprint, beets, déduplication, historique, podcasts autorisés | PARTIAL (MusicBrainz, Chromaprint, doublons, historique, stats, podcasts faits ; beets pas retenu ; tests réseau réels à faire) |
| 3 — Intelligence musicale | Recos déterministes (baseline) → librosa/Essentia → CLAP (recherche NL) → assistant Ollama ; karaoké (Demucs + WhisperX) ; assistant DJ | PARTIAL (recos de référence, analyse tempo/tonalité, assistant DJ faits ; CLAP, assistant, karaoké à faire) |
| 4 — Studio IA & mobile | Studio ACE-Step isolé ; PWA si validée | NOT STARTED |
| 5 — Écosystème | Skills Hermes, Euloge Cloud, monitoring, sauvegardes | NOT STARTED (audit Hermes requis) |
| 6 — Staging/production | Audit final, charge, rollback testé, Contabo après approbation | NOT STARTED |

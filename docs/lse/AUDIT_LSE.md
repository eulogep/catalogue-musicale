# Love Song Engine V5.0 — Audit préalable (Phase 0)

Date : 2026-12-17 · Branche : `claude/project-thread-rynggz` · Statut : **PARTIAL** (documents de conception absents)

Ce rapport répond à la section 3 du master prompt « Love Song Engine V5.0 » et trie ce qui, dans ce prompt, peut réellement servir au projet avec les accès et le budget actuels (0 €).

## 1. Répertoire de travail et ressources

| Élément | Constat |
|---|---|
| Dépôt | `eulogep/catalogue-musicale` (seul dépôt accessible). Rose : appli bureau C/GTK4/SQLite + service Python `services/core` (FastAPI, « Rose Core »). Licence GPL-3.0-or-later. |
| Implémentation antérieure de Love Song Engine | **Aucune.** Recherche plein texte de « love song », « replay-50 », des noms des 4 documents : zéro résultat dans le dépôt et dans le dossier partagé du projet. |
| Briques réutilisables déjà présentes | `rose_core/analysis.py` (BPM/tonalité en numpy), `history.py` (historique d'écoute type ListenBrainz : base naturelle des mesures de réécoute), `governance.py` + `importer.py` (provenance, quarantaine, droits), `ai.py` (fournisseurs IA désactivés par défaut, consentement + acceptation des coûts), `karaoke.py` (Demucs/Whisper sur le Mac : utile plus tard pour l'intelligibilité). |
| Baseline tests | `services/core` : **47 passés, 26 ignorés** (tests qui exigent ffmpeg/fpcalc/modèles lourds), 9,7 s, Python 3 du conteneur, 2026-12-17. CI GitHub : `core.yml`, `rose-build.yml`, `security.yml` (gitleaks, cppcheck, pip-audit). |
| Machine de l'utilisateur | Aucun dossier connecté à ce fil. Les accès à `~/Hermes`, `~/Projects`, `~/Developer`… ont été refusés le 2026-12-16 ; pas de nouvelle demande sans accord. |

## 2. Les quatre documents de conception — **BLOQUÉ**

| Fichier | Trouvé ? |
|---|---|
| `architecture_algorithme.md` | Non |
| `constats_recherche.md` | Non |
| `compass_artifact_wf-221e806f-7ff3-58c1-b873-a7c29622f164_text_markdown.md` | Non |
| `Dossier de conception — analyse de chansons d'amour et générateur lexical original.md` | Non |

Cherchés dans : le dépôt, le dossier partagé du projet (`design-rose/` seulement), le disque du conteneur. **Ils n'ont pas été lus.** Toute conclusion qui viendrait d'eux (notamment la fonction J(P) de la section 13, « reprise de nos dossiers ») reste donc à confronter quand l'utilisateur les aura déposés.

## 3. Vérification des publications prioritaires (§4.1)

Vérifiées sur la page arXiv / la page éditeur le 2026-12-17. « Vérifié » = la publication existe avec ce titre et ces auteurs ; **les résultats ne sont pas reproduits**, ce sont ceux annoncés par les auteurs.

| Réf. donnée | Statut | Titre exact, auteurs, date | Remarque |
|---|---|---|---|
| arXiv 2610.24223 | VÉRIFIÉ (prépublication) | *Language Models are Lazy Poets: Creative Mode Collapse at Scale* — J. A. Matthews, S. Hamilton — 2026-10-20 | 1,1 M poèmes, 16 modèles ouverts : sur-usage de quelques mots, incipits et rimes. Justifie directement le module rimes/HHI. |
| arXiv 2610.26253 | VÉRIFIÉ (prépublication) | *Structural Context from Audio and Lyric Evidence for Music Structure Analysis Using the New SheetSage-MSA Dataset* — H. Li, Y. Ju — 2026-10-20 | Méthode SCALE + jeu SheetSage-MSA (~13 880 extraits, 9 010 chansons). Licence du jeu à vérifier. |
| arXiv 2609.16315 | VÉRIFIÉ (prépublication) | *SongCraft: Unified Song Generation and Editing with Reconstructive Learning* — H. Liu et al. — 2026-09-14 | Modèle génératif lourd (flow matching) ; intérêt : idée d'édition locale et alignement phonémique. Pas intégrable sans poids publiés et GPU. |
| arXiv 2611.07485 | VÉRIFIÉ (prépublication) | *A Unified Multi-Encoder Framework for Music Lyric Intelligibility Assessment: Bridging Invasive and Non-Invasive Paradigms* — J. Yang et al. — 2026-11-06 | Données Cadenza (ICASSP 2026). En attendant, un WER Whisper (déjà dans `karaoke.py`) est un proxy simple. |
| arXiv 2611.21809 | VÉRIFIÉ (prépublication) | *Evaluating the Evaluation of Music Generation Models with Generative Psychometrics* — J. C. Santana Silveira, C. Von Rondow Morais, F. Pedrosa, L. N. Ferreira — 2026-11-18 | Six dimensions : rythme, mélodie, audio, composition, structure, paroles. Utile pour le questionnaire Replay-50. |
| arXiv 2612.11348 | **TITRE DIFFÉRENT** | La v2 (2026-12-11) s'intitule *GroovaScore: A Benchmark for Music Aesthetic Evaluation of Human-Created and AI-Generated Vocal and Instrumental Music* — X. Wu et al. | Le prompt l'appelle « MusicJudge ». À citer sous le titre GroovaScore ; vérifier si « MusicJudge » était le titre de la v1. 10 532 pistes annotées, protocole d'annotation en 3 étapes. |
| arXiv 2612.01638 | VÉRIFIÉ (prépublication) | *MiguMusic V1.0: Full-Song Generation and Rearrangement via Dual-Codebook Modeling and Cascaded Acoustic Refinement* — Z. Du et al. — 2026-12-02 | Générateur industriel ; intérêt surtout comme candidat au « Music Generator Profiler », pas comme brique. |
| Million Song Dataset / musiXmatch | VÉRIFIÉ | 237 662 titres en sac de mots sur 5 000 mots | **« Research only, strictly non-commercial »** : utilisable pour l'étude statistique, interdit pour un produit commercial ou l'entraînement d'un modèle commercial. Pas de paroles intégrales (bien). |
| BiMMuDa (TISMIR) | VÉRIFIÉ (revue, 2024) | *The Billboard Melodic Music Dataset (BiMMuDa)* — M. Hamilton, A. Clemente, E. Hall, M. Pearce | 371 chansons (top 5 Billboard 1950–2022), MIDI des mélodies + **paroles en texte**. Article CC BY 4.0, mais les paroles et mélodies restent des œuvres protégées : ne pas redistribuer, usage d'analyse seulement. Biais : États-Unis uniquement. |
| WASABI (Springer LRE) | NON VÉRIFIÉ ici | Page éditeur inaccessible depuis le conteneur | À revérifier ; les paroles intégrales WASABI ne sont pas redistribuées librement d'après nos souvenirs, à confirmer. |
| MusicBrainz | Déjà connu du projet | Données CC0 (cœur) ; API limitée à 1 req/s | Intégré dans Rose Core (désactivé par défaut) ; musicbrainz.org bloqué depuis le conteneur. |

Les pistes du §4.2 (Muse, SegTune, ARIA, MIRA, MADlibs, SongGLM, SongComposer, LYRA, GRPO de rimes…) **ne sont pas encore recherchées** : à faire dans `docs/lse/SOURCE_REGISTRY.md` avec un statut par entrée.

## 4. Contradictions et doublons avec l'existant

1. **Noms de fichiers en collision.** Le prompt demande `docs/MASTER_REPORT.md`, `SOURCE_REGISTRY.md`, `BACKLOG.md`, `ROADMAP.md`, `SECURITY_AUDIT.md`… qui existent déjà pour Rose. Décision : tous les livrables Love Song Engine vont dans **`docs/lse/`**, rien n'est écrasé.
2. **Répertoires `backend/ frontend/ data/ models/…` à la racine** : contradiction avec la structure actuelle (C à la racine, Python dans `services/`). Proposition : `services/lse/` (backend, tests, configs, scripts, données de démo), sans toucher à `services/core`.
3. **Frontend Next.js/React** : Rose est une appli GTK ; ajouter Node + React double la pile. Proposition MVP : pages HTML servies par FastAPI (zéro dépendance front) ; Next.js seulement si le besoin est démontré.
4. **Corpus 1951–2025 de paroles** : aucune source légale de paroles intégrales et commercialisables n'est disponible. Possible : statistiques sur sac de mots musiXmatch (recherche non commerciale), métadonnées MusicBrainz (CC0), œuvres de l'utilisateur, corpus synthétique documenté.
5. **11 agents** : le prompt lui-même dit de ne pas les créer sans gain mesuré. Proposition : modules Python avec contrats d'entrée/sortie, pas d'agents.
6. **DPO/GRPO, Self-Improving loop, Generator Profiler automatique** : supposent des données de préférences et des API qui n'existent pas encore (Suno/Udio : pas d'API publique d'automatisation autorisée connue). Reportés ; export manuel à la place.
7. **Licence du code** : GPL-3.0-or-later s'applique au nouveau module ; dépendances à auditer avant ajout (règle du projet).

## 5. Tri : ce qui peut aider maintenant

| Priorité | Brique | Pourquoi | Faisable à 0 € dans le conteneur ? |
|---|---|---|---|
| 1 | **Replay-50 Lab** (import manuel de 5 versions audio, écoute à l'aveugle randomisée, notes, réécoutes volontaires sur 7–14 j, stats bootstrap + modèle de comptage) | Cœur scientifique du prompt ; marche sans aucun générateur ; réutilise l'historique d'écoute de Rose | Oui |
| 2 | **Statistiques lexicales** (TF plafonné, DF, dispersion, log-odds avec a priori de Dirichlet, PMI/NPMI) sur corpus de démo légal | Phase 1–2 du prompt, reproductible et testable | Oui (numpy seul) |
| 3 | **Moteur rimes / clichés** (finales phonétiques FR/EN simplifiées, HHI des paires de rimes) + **contrôle de similarité** (n-grammes, Jaccard, MinHash) | Répond au risque « lazy poets » vérifié ci-dessus et au volet copyright | Oui |
| 4 | **Song Creator → Blueprint → export manuel** (paroles + prompt de style + structure + tempo + tonalité pour un générateur que l'utilisateur pilote lui-même) | Rend l'outil utile tout de suite, sans API payante | Oui (génération de paroles par LLM : optionnelle, via `ai.py`, coûts approuvés) |
| 5 | Chantabilité (syllabes, accents), intelligibilité (WER Whisper) | Utile, mais nécessite outils phonétiques par langue et le Mac pour Whisper | Partiel |
| Plus tard | Corpus historique, classifieur multi-étiquette entraîné, embeddings, graphe lexical, profiler de générateurs, optimisation multi-objectifs, DPO/GRPO | Dépend de données ou d'accès absents | Non pour l'instant |

## 6. Informations manquantes / décisions utilisateur

- Déposer les 4 documents de conception (dossier partagé du projet ou dépôt).
- Confirmer le périmètre du premier incrément (proposé : priorités 1 à 4 dans `services/lse/`).
- Usage prévu : recherche personnelle ou commercialisation ? Cela change les corpus permis (musiXmatch = non commercial).
- Participants Replay-50 : qui, combien, consentement (RGPD si personnes réelles).

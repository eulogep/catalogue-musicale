# MASTER_REPORT — Phase 0 (Rose Music Intelligence OS / Euloge Music OS)

Date : 2026-12-16 · Branche : `claude/project-thread-cd6yca` · Statut de phase : **PARTIAL**

## Objectif
Audit en lecture seule, baseline reproductible, choix d'architecture et backlog, avant toute implémentation du MVP.

## État initial
Dépôt C/GTK4/SQLite (« Rose »), 1 commit, **ne compile pas**, aucun test automatisé, aucune CI, pas de LICENSE.

## Travail effectué
| Étape | Statut | Livrable |
|---|---|---|
| 1. Environnement et permissions | VERIFIED | `audits/2026-12-16-phase0-environnement.md` |
| 2. Référentiels EAES V4.3 / EMP / REA / Architecture parfaite / Maltimize | **BLOCKED** — introuvables dans le dépôt et la mémoire ; accès local refusé | idem §4 |
| 3. Audit du dépôt | VERIFIED | `AUDIT_EXISTANT.md` |
| 3 bis. Baseline + correctifs de build minimaux | IMPLEMENTED, TESTED | `AUDIT_EXISTANT.md` §6 bis, `BENCHMARK_RESULTS.md` |
| 4. Hermes, Euloge Cloud, Contabo | **BLOCKED** | environnement §2–3 |
| 4 bis. Bibliothèque GitHub/plugins/skills de l'utilisateur (axe 4) | **BLOCKED** — accès GitHub limité à ce dépôt | — |
| 5. Audit open source (36 briques) | VERIFIED (licences/versions) ; performances NOT STARTED | `OPEN_SOURCE_BENCHMARK.md`, `MUSIC_TOOLS_REGISTRY.json` |
| 6. Matrice de réutilisation | VERIFIED | `AUDIT_EXISTANT.md` §6 |
| 7. Architectures comparées + ADR | PROPOSED | `ARCHITECTURE_TARGET.md`, `adr/0001–0003` |
| 8. Backlog priorisé | PROPOSED | `BACKLOG.md`, `ROADMAP.md` |
| 9. Workspace isolé | VERIFIED | branche dédiée, aucun push sur `main` |
| CI | IMPLEMENTED (non encore exécutée sur GitHub au moment de la rédaction) | `.github/workflows/rose-build.yml` |
| Sécurité / licences / sources / agents / skills / rollback / risques | PROPOSED | `SECURITY_AUDIT.md`, `LICENSE_AUDIT.md`, `SOURCE_REGISTRY.md`, `AGENTS_REGISTRY.md`, `SKILLS_REGISTRY.md`, `ROLLBACK.md`, `RISK_REGISTER.md` |

## Composants réutilisés
Aucun installé. Décisions : Navidrome, FFmpeg, OpenSubsonic → ADOPT ; mutagen/TagLib/miniaudio/beets/Chromaprint/librosa/CLAP/Demucs/WhisperX/ACE-Step/Ollama → ADAPT (phases ultérieures) ;
yt-dlp, spotDL, ytmusicapi, Downtify, DroppedNeedle → REJECT (droits sur les contenus).

## Tests exécutés et résultats mesurés
Build CMake et gcc : échec (6 erreurs) → succès après correctifs. Démarrage sous Xvfb 10 s : OK, 0 CRITICAL (un segfault au démarrage a été trouvé et corrigé). Extraction de métadonnées : 3/3 fichiers.
Aucun benchmark de performance.

## Échecs
- Lecture de la page `dx616b/downtify-ng` impossible (limite du service de lecture web, 2 essais) → décision par défaut REJECT, à confirmer.
- `tests/test_scan.c` ne se lie pas (non corrigé, B08).

## Risques résiduels
Voir `RISK_REGISTER.md` (droits des fichiers audio versionnés, licence du dépôt, inventaire Hermes impossible).

## Coûts
0 €. Aucun service payant, aucun abonnement.

## Fichiers modifiés
Code : `CMakeLists.txt`, `src/gui/window.c`, `src/gui/pages/page_stats.c`, `src/gui/pages/library/pages_library.c` (correctifs minimes).
Ajoutés : `docs/*` (ce rapport et les livrables), `.github/workflows/rose-build.yml`.

## Fonctionnalités réellement disponibles
Application Rose desktop : **compile et démarre** (Linux). Les fonctions UI (import, lecture, playlists) ne sont **pas** encore testées → statut PARTIAL.
Aucune fonctionnalité Euloge/Rose OS (serveur, iPhone, IA) n'existe encore.

## Validations humaines nécessaires
1. Client principal et nom du produit (carte de décision dans le fil).
2. Licence du dépôt et droits du code des auteurs cités (B02).
3. Provenance des fichiers audio versionnés (B03).
4. Accès lecture seule à Hermes / dossiers projets, et informations Contabo / Euloge Cloud (B04, B23).
5. Feu vert pour la Phase 1 (MVP).

## Prochaines étapes (si validé)
B05–B15 du backlog : CI de sécurité, lecteur Rose sécurisé, Navidrome local sur dataset synthétique, Rose Core avec gouvernance, test iPhone, premiers benchmarks.

---

# Phase 1 — premier incrément (2026-12-16) · Statut : **PARTIAL**

Feu vert donné par l'utilisateur le 2026-12-16 (titulaire unique des droits, licence open source demandée).

| Livrable | Statut | Preuve |
|---|---|---|
| Licence GPL-3.0-or-later | IMPLEMENTED | `LICENSE`, `LICENSE_AUDIT.md` §1 |
| Lecteur Rose sécurisé (S1–S3) | IMPLEMENTED, TESTED | `tests/test_lecteur.c`, CTest |
| Tests automatisés C (CTest) | TESTED | 3/3 |
| Nettoyage du suivi Git | IMPLEMENTED | `test_app`, `.idea/` retirés (historique intact) |
| CI sécurité (Gitleaks, cppcheck, pip-audit) | IMPLEMENTED | `.github/workflows/security.yml`, `core.yml` |
| Dataset synthétique reproductible | TESTED | `tools/gen_synthetic_library.py` |
| Navidrome en Docker local + benchmarks | TESTED | `deploy/compose.dev.yml`, `BENCHMARK_RESULTS.md` |
| Rose Core (gouvernance, import, quarantaine, validation humaine) | TESTED (16 tests, 93 %) | `services/core/` |
| Chaîne bout en bout Rose Core → Navidrome | TESTED | 10 publiés visibles, 10 en quarantaine invisibles |
| Comptes utilisateurs / rôles + isolation (IDOR) | TESTED (26 tests au total, couverture 95 %) | `services/core/rose_core/auth.py`, `tests/test_auth.py` |
| Client iPhone simulé (API OpenSubsonic) | TESTED (28/28) | `tools/sim_ios_client.py`, `BENCHMARK_RESULTS.md` |
| Test sur iPhone réel | **PARTIAL** — retour du propriétaire le 2026-12-16 : « ça marche plutôt bien » ; appli : Amperfy ; détails (arrière-plan, écran verrouillé, Bluetooth, 4G) non rapportés | procédure ci-dessous |
| SBOM / Trivy | NOT STARTED | B28 |

Coûts : 0 €. Fonctionnalités réellement disponibles : Rose desktop (Linux) ; Navidrome + Rose Core en local via Docker Compose.

## Test iPhone (à faire par toi, ~10 min)
1. Sur le Mac : `MUSIC_DIR=~/Music/<dossier de test> docker compose -f deploy/compose.dev.yml up -d`.
2. Pour l'accès depuis l'iPhone sur le même Wi-Fi, remplacer temporairement `127.0.0.1:4533:4533` par `4533:4533` (exposition réseau local seulement).
3. Ouvrir `http://<IP-du-Mac>:4533` une fois pour créer le compte admin.
4. Sur l'iPhone, un client OpenSubsonic (ex. Amperfy, gratuit et open source ; ou play:Sub / Substreamer) → serveur `http://<IP-du-Mac>:4533`.
5. Vérifier : lecture, écran verrouillé, reprise. Remettre `127.0.0.1` ensuite.
Je n'ai pas vérifié ces applications iOS sur un appareil réel.

## Validations humaines nécessaires
- Provenance de `test.mp3` / `test2.wav` (toujours ouverte).
- Accès Hermes / Contabo (toujours BLOCKED).
- `test.mp3` / `test2.wav` : conservés (décision du propriétaire, D-011).

# Phase 2 — enrichissement (2026-12-16) · Statut : **PARTIAL**

Feu vert (« go ») donné par l'utilisateur le 2026-12-16. Périmètre annoncé : MusicBrainz, doublons par empreinte audio, historique d'écoute.

| Livrable | Statut | Preuve |
|---|---|---|
| Empreintes Chromaprint (`fpcalc`) + doublons entre formats, décision humaine (garder / pas un doublon) | TESTED | `rose_core/fingerprint.py`, `tests/test_fingerprint.py` |
| Propositions de métadonnées MusicBrainz (désactivé par défaut, 1 requête/s, jamais appliqué sans validation) | TESTED hors ligne (réponses simulées) ; **appel réel non testé** (musicbrainz.org hors liste réseau de la session) | `rose_core/musicbrainz.py`, `tests/test_musicbrainz.py` |
| Historique d'écoute compatible ListenBrainz (jeton par utilisateur, isolation) | TESTED | `rose_core/history.py`, `tests/test_history.py` |
| Navidrome → Rose Core (scrobbles transférés) | TESTED bout en bout : lien du jeton accepté par Navidrome v0.65.0, 1 scrobble Subsonic → 1 écoute dans `/history` et `/stats` | opt-in `ROSE_SCROBBLE=true` dans `deploy/compose.dev.yml` |
| Statistiques (top artistes/titres, minutes, par jour), export JSON, effacement de son historique | TESTED | `GET /stats`, `GET /history/export`, `DELETE /history` |
| beets | NOT STARTED (pas nécessaire pour l'instant : Rose Core couvre import + MusicBrainz + doublons) | — |
| Podcasts autorisés (flux RSS approuvés par un admin avec attestation ; épisodes lus à la source, jamais copiés) | TESTED avec un faux réseau ; **récupération réelle non testée** (pas de résolution DNS directe dans l'environnement cloud) | `rose_core/podcasts.py`, `tests/test_podcasts.py` (PR 3) |

Mesures : 37 tests pytest OK, couverture 95 % (PR 2) ; avec les podcasts : 50 tests, couverture 94 % (PR 3) ; pip-audit : aucune vulnérabilité connue. Coûts : 0 €.
Confidentialité : l'historique reste dans la base locale de Rose Core ; rien n'est envoyé à ListenBrainz.org ni à un fournisseur d'IA.

## Validations humaines nécessaires
- Autoriser `musicbrainz.org` dans le réseau de l'environnement pour un test réel (facultatif).
- Pour activer l'historique depuis l'iPhone : `ROSE_SCROBBLE=true`, profil `core`, puis coller le jeton de `POST /me/listen-token` dans Navidrome (Paramètres personnels → ListenBrainz). Amperfy envoie déjà les scrobbles à Navidrome.

# Phase 3 — intelligence musicale, incrément 1 (2026-12-16) · Statut : **PARTIAL**

Feu vert donné par l'utilisateur le 2026-12-16 (« t'as mon feu vert »). Premier incrément : recommandations de référence **sans IA**, mesurées avant toute approche plus lourde.

| Livrable | Statut | Preuve |
|---|---|---|
| Recommandations déterministes (popularité avec décroissance, co-écoute par session, hybride + redécouverte de la bibliothèque), chaque résultat avec sa raison | TESTED | `rose_core/reco.py`, `tests/test_reco.py`, `GET /recommendations` |
| Évaluation Precision@K / Recall@K / NDCG@K (prédiction de la session suivante) | TESTED sur historique **synthétique** ; à refaire sur ton vrai historique (`GET /recommendations/evaluation`) | `tools/gen_synthetic_history.py`, `BENCHMARK_RESULTS.md` |
| Analyse audio locale : tempo (BPM), tonalité, notation Camelot | TESTED sur 648 morceaux **synthétiques** (3 séries × 216) : tempo à ±4 % 648/648, tonalité exacte 648/648 ; **non vérifié sur de la vraie musique** | `rose_core/analysis.py`, `tools/eval_audio_analysis.py`, `POST /audio/{id}/analyze` |
| Assistant DJ : ordre de lecture (tonalités compatibles, tempos proches), qualité de chaque transition | TESTED | `POST /dj/order` |
| Recherche en langage naturel (CLAP), assistant local, karaoké | NOT STARTED | B18, B19 |

Confidentialité : calcul local, à partir de ton seul historique ; aucun mélange entre utilisateurs, rien envoyé à un tiers.
Tests : 61 pytest OK, couverture 94 %. Nouvelle dépendance : numpy 2.5.5 (BSD-3-Clause, pip-audit sans alerte).

## Phase 3 — fournisseurs d'IA multiples (2026-12-16) · demande de l'utilisateur
| Livrable | Statut | Preuve |
|---|---|---|
| Interface commune : ChatGPT (abonnement), OpenAI, Claude, Gemini (US) ; DeepSeek, Qwen, Kimi, GLM (CN) ; Ollama (local) | TESTED avec un réseau simulé ; **aucun appel réel** (hôtes non autorisés depuis l'environnement cloud) | `rose_core/ai.py`, `tests/test_ai.py` |
| « Sign in with ChatGPT » (OAuth + PKCE, parcours open source local, jetons chiffrés, rafraîchissement, révocation) | TESTED (simulé) ; à essayer sur ton Mac | `POST /ai/chatgpt/login`, `/auth/callback` |
| Garde-fous : désactivé par défaut, acceptation des coûts par un admin, consentement par fournisseur, second consentement pour le profil d'écoute, audit sans contenu | TESTED | D-019 |

Nouvelle dépendance : cryptography 51.0.1 (Apache-2.0/BSD, pip-audit sans alerte). Tests : 67 pytest OK, couverture 93 %.
Points à vérifier au premier essai réel : nom exact du paramètre de retour portant le `client_id` délivré par OpenAI, et liste des modèles de ton compte. OpenAI présente « Sign in with ChatGPT » comme un aperçu.

## Phase 3 — recherche, assistant, karaoké (2026-12-17) · feu vert : « oui tout »
| Livrable | Statut | Preuve |
|---|---|---|
| Recherche en langage naturel : règles (tempo, mode, tonalité, mots) sur l'analyse audio + CLAP optionnel | Règles TESTED sur vrais fichiers synthétiques ; CLAP TESTED avec un faux modèle, **jamais exécuté avec le vrai** | `rose_core/search.py`, `POST /search` |
| Assistant playlist (Ollama local par défaut), limité aux titres de la bibliothèque, remis en ordre DJ | TESTED avec Ollama simulé | `POST /assistant/playlist` |
| Karaoké : Demucs (voix/instrumental) + Whisper (paroles horodatées, LRC), privé | TESTED avec Demucs/Whisper simulés ; **jamais exécuté avec les vrais outils** | `rose_core/karaoke.py`, `docs/INSTALL_MAC_IA.md` |

Tests : 73 pytest OK, couverture 92 %. Extras `[ai]` (torch, transformers) et Demucs/Whisper : installés seulement sur le Mac, non audités ici (le guide demande `pip-audit`).

## Love Song Engine
Module séparé `services/lse` : voir [docs/lse/README.md](lse/README.md).

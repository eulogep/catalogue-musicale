# Architecture — prototype lse-0.1.0

```
services/lse/
  lse/text.py         tokenisation FR/EN, détection de langue heuristique
  lse/lexical.py      TF/DF, dispersion, log-odds, PMI/NPMI
  lse/rhyme.py        clés de rime, schéma, HHI, clichés, répétition intentionnelle
  lse/prosody.py      syllabes (approximation), adéquation au nombre cible
  lse/similarity.py   n-grammes, Jaccard, containment, MinHash, suite exacte
  lse/blueprint.py    Brief → Blueprint (sections, objectifs, énergie, schémas) → export manuel
  lse/generator.py    backend « rules-v1 » + planificateur de rimes anti-effondrement + évaluateur
  lse/corpus.py       chargement JSONL au schéma §5.1, refus sans provenance/droits
  lse/replay.py       Replay-50 : expériences, variantes, participants, écoutes, notes, statistiques
  lse/api.py          FastAPI + pages HTML (accueil, Song Creator, Lab, page participant)
  lse/data/demo_corpus.jsonl   240 chansons SYNTHÉTIQUES (scripts/make_demo_corpus.py)
  lse/themes.py       thèmes prêts à l'emploi (tags, description, réglages, vers et fins de vers propres)
  tests/              31 tests
```

## Chaîne de génération (prompt §8) et ce qui existe
| Étape | État |
|---|---|
| User intent → Creative brief | formulaire Song Creator (18 champs du §22) |
| Song blueprint, section planner | `blueprint.plan` : structures pop/ballad/konpa/rap/gospel/instrumental ou liste libre ; objectifs, énergie, nb de lignes, syllabes cibles, schéma de rimes par section |
| Style vector | `blueprint.style_vector` (14 dimensions, aucune référence à un artiste) |
| Lexical & emotional planner | partiel : lexique de démonstration ; pas d'émotions par mot |
| Rhyme/prosody planner | familles de rimes pondérées par usage (créativité ↑ ⇒ familles déjà prises pénalisées, y compris entre candidats), évitement des paires clichés |
| Lyric generator | `rules-v1` (gabarits écrits pour le projet). Le résultat est grammaticalement correct mais souvent incohérent sémantiquement : c'est un banc d'essai, pas un parolier |
| Lyric evaluator | `generator.evaluate` + front de Pareto |
| Music arrangement planner | objectifs par section dans l'export |
| Audio generator adapter | **export manuel** (Lyrics, Style/Negative prompt, Structure, Tempo, Key, Vocal direction, Arrangement) ; aucun appel à Suno/Udio |
| Audio evaluator | non implémenté (LSE-B13/B14) |
| Human review | édition des paroles enregistrée à côté de la version générée |

## Données
SQLite (`LSE_DATA/lse.sqlite`). Tables : `generation` (brief, contraintes, moteur, version, graine, paroles, scores, refus, version humaine), `experiment`, `variant` (attestation de droits obligatoire, empreinte SHA-256 de l'audio), `auto_metric` (mesures automatiques), `participant`, `play_event`, `human_rating` (réponses humaines, séparées). Couches RAW→GOLD du prompt : RAW = fichiers JSONL/audio importés avec provenance ; SILVER = tables ; GOLD = résultats calculés à la demande.

## Sécurité
- Écoute sur 127.0.0.1 par défaut ; administration par `LSE_ADMIN_TOKEN` (comparaison à temps constant) ou machine locale seulement.
- Participants : lien à jeton aléatoire 192 bits, seul le SHA-256 est stocké ; consentement obligatoire avant toute écoute ; retrait = suppression des écoutes et réponses ; pseudonymes, refus des e-mails.
- Audio : type vérifié par signature (wav, mp3, flac, ogg, m4a), taille max `LSE_MAX_AUDIO_MB` (60), stockage par empreinte ; nom de fichier neutre côté participant (aveugle).
- Pages : tout contenu dynamique inséré via `textContent` (pas d'injection HTML).
- Aucun appel réseau sortant, aucune nouvelle dépendance (mêmes versions que `services/core`).

## Lancer
```
cd services/lse && pip install -e ".[test]" && pytest
LSE_ADMIN_TOKEN=change-moi uvicorn lse.api:create_app --factory --host 127.0.0.1 --port 8090
```
Puis ouvrir http://127.0.0.1:8090/ (Song Creator : /creator ; Replay-50 Lab : /lab).

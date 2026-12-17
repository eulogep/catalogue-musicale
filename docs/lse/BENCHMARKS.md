# Résultats reproductibles (2026-12-17, conteneur Linux, Python 3)

Commande : `cd services/lse && coverage run --source=lse -m pytest -q && coverage report`

| Mesure | Résultat |
|---|---|
| Tests | 31 passés, 0 échec, 2,7 s |
| Couverture de `lse/` | 95 % |
| Spécificité FR sur le corpus synthétique | les mots des fragments « amour » sortent en tête, aucun mot des fragments témoins dans le top 15 (test `test_specificity_on_demo_corpus_ranks_love_words_first`) |
| Génération | 5 candidats distincts, reproductibles à graine fixe ; rimes tenues ≥ 0,5 pour tous (test) |
| Similarité | copie exacte → « review » ; texte sans rapport → « pass » ; regénération identique → « review » |
| Statistiques Replay-50 (données **simulées**, 14 participants, A réécoutée 4–6 fois vs 0–1) | A-B p_Holm < 0,05 ; B-C p_Holm > 0,05 ; fenêtre T exclut une écoute à J+9 pour T = 7 |
| Parcours navigateur (Chromium headless) | Song Creator → export ; Lab → import 5 WAV → ouverture → lien participant → consentement → lecteurs : 0 erreur JavaScript |

Ces chiffres valident le **code**, pas une hypothèse scientifique : les données sont synthétiques ou simulées.

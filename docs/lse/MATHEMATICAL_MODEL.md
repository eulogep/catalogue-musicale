# Modèle mathématique — ce qui est implémenté (lse-0.1.0)

**Règle :** toutes les mesures ci-dessous sont descriptives. Aucune n'a été validée comme prédicteur de préférence ou de réécoute. Les poids du score combiné sont provisoires et posés à la main.

## 1. Objectif Replay-50
θ\* = argmax_θ E[R_T(θ)], θ = paramètres d'un morceau, R_T = réécoute volontaire sur la fenêtre T (7–14 jours).
On n'optimise pas θ directement : on **mesure** R_T sur des variantes contrôlées (plan intra-sujet) avant tout apprentissage.

Indicateurs séparés, calculés par variante (`lse/replay.py::results`) :
| Indicateur | Définition | Incertitude |
|---|---|---|
| Réécoutes par auditeur exposé | Σ réécoutes volontaires dans [t_exposition, t_exposition + T] / nb exposés | IC 95 % bootstrap (2 000 tirages) |
| Part d'auditeurs ayant réécouté ≥ 1 fois | k / n | IC de Wilson 95 % |
| Jours distincts de réécoute | moyenne du nombre de dates distinctes | — |
| Taux de saut | sauts / écoutes | — |
| Notes humaines (1–7) | préférence, émotion, groove, dansabilité, intelligibilité, originalité, envie de réécouter ; phases « first » et « delayed » | n affiché |
| Mémorisation du refrain | texte libre codé correct/incorrect par un humain | — |

Une écoute est **volontaire** seulement après que le participant a terminé l'exposition initiale (toutes les versions notées).

**Comparaisons :** pour chaque paire de variantes, test de permutation apparié (inversion de signe des différences de réécoutes par participant, 5 000 permutations), puis correction de Holm. Non calculé sous 10 participants exposés. Pas encore implémenté : modèle de comptage à effets mixtes (binomiale négative, effet participant aléatoire), effet de nouveauté, analyses par sous-groupe (backlog LSE-B15).

## 2. Statistiques lexicales (`lse/lexical.py`)
- TF(w,s) = c(w,s) / |s|, avec c plafonné (`cap`) pour qu'un refrain répété ne domine pas.
- DF(w) = nombre de chansons contenant w.
- D(w) : entropie normalisée de la répartition de w entre groupes (artistes par défaut) ∈ [0,1].
- Spécificité au thème amoureux : log-odds ratio avec a priori de Dirichlet informatif (Monroe, Colaresi & Quinn 2008), δ_w = log[(y_wR+α_w)/(n_R+α_0−y_wR−α_w)] − log[(y_wB+α_w)/(n_B+α_0−y_wB−α_w)], σ² ≈ 1/(y_wR+α_w) + 1/(y_wB+α_w), z = δ/σ.
- S(w) = z × D(w) × Q(w), Q = 1 par défaut (la provenance est filtrée à l'import).
- Associations : PMI = log p(a,b)/(p(a)p(b)) sur fenêtre glissante de 4 mots par ligne, NPMI = PMI / −log p(a,b) ∈ [−1,1].
- Limites : pas de lemmatisation, détection de langue par mots outils, corpus de démonstration synthétique (ses résultats ne disent rien des vraies chansons).

## 3. Rimes et clichés (`lse/rhyme.py`)
- Clé de rime : règles orthographiques FR/EN (finale vocalique + consonnes). Autres langues : aucune clé (rien d'inventé).
- HHI_rhyme = Σ p_i², sur les familles de rimes et sur les paires. 1/n = maximum de diversité ; 1 = une seule famille.
- Un HHI élevé n'est pas « mauvais » en soi : un refrain répété l'élève volontairement. On distingue répétition **intentionnelle** (lignes répétées dans refrain/hook) et **non intentionnelle** (ailleurs).
- Clichés : liste générique de paires très répandues (amour/toujours, heart/apart…), complétable à partir d'un corpus autorisé.

## 4. Score combiné provisoire J(P)
J = 0,25·prosodie + 0,20·rimes tenues + 0,15·(1−HHI_familles) + 0,15·diversité lexicale + 0,25·originalité − 0,10·min(1, clichés/3).
- prosodie : adéquation moyenne du nombre de syllabes au nombre cible de la section, 1 − |c−cible|/cible.
- rimes tenues : part des lignes qui riment là où le schéma le prévoit.
- diversité lexicale : rapport types/occurrences hors refrain.
- originalité : 1 − containment maximal de n-grammes (n=5) contre l'index de référence et les candidats précédents.
Les poids servent uniquement à trier des candidats de démonstration. Le front de Pareto (prosodie, rimes tenues, diversité, originalité) est aussi fourni pour ne pas dépendre de ces poids. Les termes Salience, Coherence, UserFit et les scores audio (Hook, Groove, Melody, VocalClarity, Replay) ne sont **pas** implémentés : ils demandent des données que nous n'avons pas.

**Apprentissage des poids** (plus tard, LSE-B16) : seulement quand des préférences humaines Replay-50 existent ; d'abord régression ordinale / Bradley-Terry sur paires, puis éventuellement optimisation bayésienne. DPO/GRPO exclus tant qu'il n'y a ni modèle génératif entraînable ni données de préférences fiables.

## 5. Similarité (`lse/similarity.py`)
Shingles de 5 mots ; Jaccard ; containment = |S∩R|/|S| ; MinHash 64 permutations (blake2b) pour le préfiltrage ; plus longue suite de mots identique. Seuils provisoires non calibrés : Jaccard ≥ 0,15, containment ≥ 0,25 ou 7 mots identiques d'affilée ⇒ « review ».

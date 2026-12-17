"""Statistiques lexicales : TF plafonné, DF, dispersion, log-odds de Monroe et al. (2008), PMI/NPMI.

Référence méthodologique : Monroe, Colaresi & Quinn, « Fightin' Words », Political Analysis 16(4), 2008
(log-odds ratio avec a priori de Dirichlet informatif, puis z-score).
"""
from __future__ import annotations

import math
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Iterable, Sequence

from .text import STOPWORDS, tokens


@dataclass(frozen=True)
class Doc:
    doc_id: str
    text: str
    group: str = ""      # ex. artiste, décennie, genre — pour la dispersion
    language: str = "und"


def capped_counts(toks: Sequence[str], cap: int | None) -> Counter:
    c = Counter(toks)
    if cap is not None:
        for w in c:
            c[w] = min(c[w], cap)
    return c


def term_frequency(text: str, cap: int | None = None) -> dict[str, float]:
    """TF(w,s) = c(w,s)/|s| ; si cap, c est plafonné (limite l'effet d'un refrain répété)."""
    c = capped_counts(tokens(text), cap)
    n = sum(c.values())
    return {w: k / n for w, k in c.items()} if n else {}


def corpus_counts(docs: Iterable[Doc], cap: int | None = None) -> tuple[Counter, Counter]:
    """Renvoie (fréquences brutes plafonnées par document, document frequency)."""
    tf, df = Counter(), Counter()
    for d in docs:
        c = capped_counts(tokens(d.text), cap)
        tf.update(c)
        df.update(c.keys())
    return tf, df


def dispersion(docs: Sequence[Doc], cap: int | None = None) -> dict[str, float]:
    """Entropie normalisée de la répartition d'un mot entre groupes (0 = un seul groupe, 1 = uniforme).

    Mesure D(w) : un mot propre à un seul artiste ne doit pas passer pour « typique du thème ».
    """
    by_group: dict[str, Counter] = defaultdict(Counter)
    for d in docs:
        by_group[d.group or d.doc_id].update(capped_counts(tokens(d.text), cap))
    groups = list(by_group)
    g = len(groups)
    out: dict[str, float] = {}
    vocab = set().union(*by_group.values()) if by_group else set()
    for w in vocab:
        counts = [by_group[k][w] for k in groups]
        tot = sum(counts)
        h = -sum((c / tot) * math.log(c / tot) for c in counts if c)
        out[w] = h / math.log(g) if g > 1 else 0.0
    return out


def log_odds_dirichlet(target: Counter, background: Counter, prior: Counter | None = None,
                       prior_scale: float = 0.01) -> dict[str, tuple[float, float]]:
    """z-score du log-odds ratio (target vs background) avec a priori de Dirichlet.

    Renvoie {mot: (delta, z)}. Par défaut l'a priori est le corpus réuni, mis à l'échelle.
    """
    if prior is None:
        prior = target + background
        total = sum(prior.values()) or 1
        prior = Counter({w: max(prior_scale * c * 1000 / total, 0.01) for w, c in prior.items()})
    a0 = sum(prior.values())
    n1, n2 = sum(target.values()), sum(background.values())
    out = {}
    for w in set(target) | set(background):
        aw = prior.get(w, 0.01)
        y1, y2 = target.get(w, 0), background.get(w, 0)
        l1 = math.log((y1 + aw) / (n1 + a0 - y1 - aw))
        l2 = math.log((y2 + aw) / (n2 + a0 - y2 - aw))
        var = 1.0 / (y1 + aw) + 1.0 / (y2 + aw)
        delta = l1 - l2
        out[w] = (delta, delta / math.sqrt(var))
    return out


def specificity(target_docs: Sequence[Doc], background_docs: Sequence[Doc], cap: int | None = 3,
                min_df: int = 2, quality: dict[str, float] | None = None) -> list[dict]:
    """S(w) = z_logodds(w; R, B) × D(w) × Q(w). Q vaut 1 par défaut (provenance déjà filtrée en amont)."""
    tR, dfR = corpus_counts(target_docs, cap)
    tB, _ = corpus_counts(background_docs, cap)
    lo = log_odds_dirichlet(tR, tB)
    disp = dispersion(target_docs, cap)
    rows = []
    for w, (delta, z) in lo.items():
        if dfR.get(w, 0) < min_df:
            continue
        d = disp.get(w, 0.0)
        q = (quality or {}).get(w, 1.0)
        rows.append({"word": w, "z": round(z, 4), "delta": round(delta, 4), "dispersion": round(d, 4),
                     "quality": q, "score": round(z * d * q, 4), "df": dfR[w], "count": tR[w]})
    rows.sort(key=lambda r: r["score"], reverse=True)
    return rows


def ngrams(toks: Sequence[str], n: int) -> list[tuple[str, ...]]:
    return [tuple(toks[i:i + n]) for i in range(len(toks) - n + 1)]


def associations(docs: Sequence[Doc], window: int = 4, min_count: int = 3,
                 drop_stopwords: bool = True) -> list[dict]:
    """PMI et NPMI de cooccurrence dans une fenêtre glissante (skip-grams), par ligne.

    NPMI ∈ [-1, 1] (Bouma 2009). Ne sert qu'à décrire des associations agrégées :
    jamais à reconstituer des vers.
    """
    from .text import lines as split_lines
    uni, pair = Counter(), Counter()
    n_windows = 0
    for d in docs:
        sw = STOPWORDS.get(d.language, set()) if drop_stopwords else set()
        for ln in split_lines(d.text):
            toks = [t for t in tokens(ln) if t not in sw]
            for i, w in enumerate(toks):
                uni[w] += 1
                for v in toks[i + 1:i + window]:
                    if v != w:
                        pair[tuple(sorted((w, v)))] += 1
                        n_windows += 1
    n_uni = sum(uni.values()) or 1
    rows = []
    for (a, b), c in pair.items():
        if c < min_count:
            continue
        p_ab = c / n_windows
        p_a, p_b = uni[a] / n_uni, uni[b] / n_uni
        pmi = math.log(p_ab / (p_a * p_b))
        npmi = pmi / -math.log(p_ab) if p_ab < 1 else 1.0
        rows.append({"a": a, "b": b, "count": c, "pmi": round(pmi, 4), "npmi": round(npmi, 4)})
    rows.sort(key=lambda r: r["npmi"], reverse=True)
    return rows

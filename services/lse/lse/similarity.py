"""Contrôle de similarité texte : n-grammes de mots, Jaccard, containment, MinHash, plus longue séquence commune.

L'index de référence ne contient que des textes dont on a le droit (œuvres de l'utilisateur, corpus sous
licence, générations précédentes). Un résultat « pass » n'est PAS une garantie juridique : revue humaine
avant toute exploitation commerciale (docs/lse/COPYRIGHT_POLICY.md).
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

from .text import tokens

N_PERM = 64
_MASK = (1 << 61) - 1


def shingles(text: str, n: int = 5) -> set[tuple[str, ...]]:
    t = tokens(text)
    return {tuple(t[i:i + n]) for i in range(max(0, len(t) - n + 1))} or ({tuple(t)} if t else set())


def _h(s: tuple[str, ...], seed: int) -> int:
    d = hashlib.blake2b((str(seed) + "\x1f" + "\x1e".join(s)).encode(), digest_size=8).digest()
    return int.from_bytes(d, "big") & _MASK


def minhash(sh: set, n_perm: int = N_PERM) -> list[int]:
    return [min((_h(s, k) for s in sh), default=_MASK) for k in range(n_perm)]


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a or b else 0.0


def longest_common_run(a: str, b: str) -> int:
    """Longueur (en mots) de la plus longue suite de mots identique — détecte une citation exacte."""
    x, y = tokens(a), tokens(b)
    best, prev = 0, [0] * (len(y) + 1)
    for i in range(1, len(x) + 1):
        cur = [0] * (len(y) + 1)
        for j in range(1, len(y) + 1):
            if x[i - 1] == y[j - 1]:
                cur[j] = prev[j - 1] + 1
                best = max(best, cur[j])
        prev = cur
    return best


@dataclass
class Thresholds:
    jaccard_review: float = 0.15
    containment_review: float = 0.25
    exact_run_review: int = 7      # 7 mots identiques d'affilée => revue humaine
    # Seuils provisoires, NON calibrés : à recalibrer sur paires annotées (backlog LSE-B07).


@dataclass
class SimilarityIndex:
    n: int = 5
    docs: dict[str, str] = field(default_factory=dict)
    _sh: dict[str, set] = field(default_factory=dict)
    _mh: dict[str, list[int]] = field(default_factory=dict)

    def add(self, doc_id: str, text: str) -> None:
        self.docs[doc_id] = text
        self._sh[doc_id] = shingles(text, self.n)
        self._mh[doc_id] = minhash(self._sh[doc_id])

    def check(self, text: str, th: Thresholds | None = None, top: int = 5) -> dict:
        th = th or Thresholds()
        sh = shingles(text, self.n)
        mh = minhash(sh)
        hits = []
        for did, ref_sh in self._sh.items():
            est = sum(a == b for a, b in zip(mh, self._mh[did])) / len(mh)
            if est < 0.02 and not (sh & ref_sh):
                continue
            j = jaccard(sh, ref_sh)
            cont = len(sh & ref_sh) / len(sh) if sh else 0.0
            run = longest_common_run(text, self.docs[did])
            flag = j >= th.jaccard_review or cont >= th.containment_review or run >= th.exact_run_review
            hits.append({"doc_id": did, "minhash_est": round(est, 3), "jaccard": round(j, 3),
                         "containment": round(cont, 3), "longest_exact_run": run, "review": flag})
        hits.sort(key=lambda h: (h["review"], h["containment"], h["jaccard"]), reverse=True)
        verdict = "review" if any(h["review"] for h in hits) else "pass"
        return {"verdict": verdict, "index_size": len(self.docs), "hits": hits[:top],
                "note": "pass = aucune proximité détectée dans l'index disponible, pas une garantie juridique"}

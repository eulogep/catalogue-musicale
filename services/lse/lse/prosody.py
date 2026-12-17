"""Chantabilité — niveau texte uniquement (syllabes approximées, densité).

Pas d'alignement notes/phonèmes ni d'accent lexical ici : nécessite une mélodie (MIDI) et des outils
phonétiques par langue (backlog LSE-B12). Les comptes sont des approximations orthographiques.
"""
from __future__ import annotations

import re

from .text import tokens

_FR_V = "aeiouyàâéèêëîïôûùœæ"
_EN_V = "aeiouy"


def syllables_word(w: str, language: str) -> int:
    w = w.lower().replace("'", "")
    if not w:
        return 0
    if language == "fr":
        w2 = re.sub(r"(es|ent|e)$", "", w) if len(w) > 3 else w
        n = len(re.findall(rf"[{_FR_V}]+", w2))
        return max(1, n)
    if language == "en":
        w2 = w[:-1] if w.endswith("e") and not w.endswith(("le", "ee")) and len(w) > 2 else w
        w2 = re.sub(r"(ed)$", "d", w2) if len(w2) > 3 and not w2.endswith(("ted", "ded")) else w2
        return max(1, len(re.findall(rf"[{_EN_V}]+", w2)))
    return max(1, len(re.findall(r"[aeiouy]+", w)))  # repli grossier, signalé comme tel


def syllables_line(line: str, language: str) -> int:
    return sum(syllables_word(t, language) for t in tokens(line) if not t.endswith("'"))  # élisions FR (« l' ») : 0 syllabe


def line_profile(lines: list[str], language: str, target: int | None = None) -> dict:
    counts = [syllables_line(l, language) for l in lines]
    if not counts:
        return {"syllables": [], "mean": 0, "spread": 0, "fit": None}
    mean = sum(counts) / len(counts)
    spread = max(counts) - min(counts)
    fit = None
    if target:
        fit = round(sum(max(0.0, 1 - abs(c - target) / target) for c in counts) / len(counts), 3)
    return {"syllables": counts, "mean": round(mean, 2), "spread": spread, "fit": fit,
            "method": "approximation orthographique" if language in ("fr", "en") else "repli non fiable"}

"""Moteur rimes / clichés.

Les finales « phonétiques » sont des approximations orthographiques (règles), pas une transcription
API : fiables pour les cas réguliers FR/EN, fausses sur les exceptions (ex. EN « love »/« move »).
Aucune règle n'est appliquée à d'autres langues : `rhyme_key` renvoie None si la langue n'est pas gérée.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

from .text import tokens

_FR_RULES = [  # (graphie finale, son) — ordre : plus long d'abord
    ("eaux", "o"), ("eau", "o"), ("aux", "o"), ("ault", "o"), ("aut", "o"), ("au", "o"), ("ot", "o"), ("os", "o"),
    ("oirs", "waʁ"), ("oir", "waʁ"), ("oient", "wa"), ("oie", "wa"), ("ois", "wa"), ("oit", "wa"), ("oix", "wa"), ("oi", "wa"),
    ("aient", "ɛ"), ("ais", "ɛ"), ("ait", "ɛ"), ("ai", "e"), ("ès", "ɛ"), ("et", "ɛ"), ("êt", "ɛ"), ("est", "ɛ"),
    ("ée", "e"), ("ées", "e"), ("és", "e"), ("é", "e"), ("er", "e"), ("ez", "e"),
    ("ains", "ɛ̃"), ("aint", "ɛ̃"), ("ain", "ɛ̃"), ("eint", "ɛ̃"), ("ein", "ɛ̃"), ("ins", "ɛ̃"), ("int", "ɛ̃"), ("in", "ɛ̃"), ("un", "ɛ̃"),
    ("ants", "ɑ̃"), ("ant", "ɑ̃"), ("ents", "ɑ̃"), ("ent", "ɑ̃"), ("ans", "ɑ̃"), ("an", "ɑ̃"), ("ens", "ɑ̃"), ("emps", "ɑ̃"), ("en", "ɑ̃"),
    ("onds", "ɔ̃"), ("om", "ɔ̃"), ("um", "ɛ̃"), ("ords", "ɔʁ"), ("ord", "ɔʁ"), ("ond", "ɔ̃"), ("ont", "ɔ̃"), ("ons", "ɔ̃"), ("on", "ɔ̃"),
    ("ours", "uʁ"), ("our", "uʁ"), ("ous", "u"), ("out", "u"), ("ou", "u"),
    ("œurs", "œʁ"), ("œur", "œʁ"), ("eurs", "œʁ"), ("eur", "œʁ"), ("eux", "ø"), ("eu", "ø"),
    ("ire", "iʁ"), ("ir", "iʁ"), ("is", "i"), ("it", "i"), ("ie", "i"), ("ies", "i"), ("i", "i"), ("y", "i"),
    ("ure", "yʁ"), ("ur", "yʁ"), ("ue", "y"), ("us", "y"), ("ut", "y"), ("u", "y"),
    ("as", "a"), ("at", "a"), ("à", "a"), ("a", "a"),
    ("elle", "ɛl"), ("el", "ɛl"), ("ille", "ij"), ("ail", "aj"), ("aille", "aj"),
    ("ière", "jɛʁ"), ("aire", "ɛʁ"), ("ère", "ɛʁ"), ("erre", "ɛʁ"), ("er", "e"),
    ("ort", "ɔʁ"), ("ors", "ɔʁ"), ("or", "ɔʁ"), ("orps", "ɔʁ"),
    ("ime", "im"), ("imes", "im"), ("ine", "in"), ("ines", "in"), ("ise", "iz"), ("ises", "iz"),
    ("ade", "ad"), ("age", "aʒ"), ("ages", "aʒ"), ("ange", "ɑ̃ʒ"), ("anges", "ɑ̃ʒ"), ("ence", "ɑ̃s"), ("ance", "ɑ̃s"),
]
_FR_RULES.sort(key=lambda r: len(r[0]), reverse=True)

_EN_SUBS = [("ight", "ait"), ("ite", "ait"), ("ire", "air"), ("igh", "ai"), ("y", "i"), ("ie", "i"), ("ee", "i"), ("ea", "i"),
            ("ay", "ei"), ("ain", "ein"), ("ane", "ein"), ("ame", "eim"), ("ove", "ʌv"), ("ue", "u"), ("oo", "u"),
            ("ew", "u"), ("oon", "un"), ("une", "un"), ("ow", "ou"), ("oe", "ou"), ("one", "oun"), ("art", "art"), ("eart", "art")]
_EN_VOWELS = "aeiouʌ"


def _fr_key(word: str) -> str | None:
    w = word
    if w.endswith("es") and len(w) > 3 and not any(w.endswith(r) for r, _ in _FR_RULES[:5]):
        w = w[:-1]
    for graph, sound in _FR_RULES:
        if w.endswith(graph):
            return sound
    w = re.sub(r"[sxtdp]+$", "", w)          # consonnes finales muettes fréquentes
    m = re.search(r"[aeiouyàâéèêëîïôûùœ]+[^aeiouyàâéèêëîïôûùœ]*e?$", w)
    return m.group(0).rstrip("e") or m.group(0) if m else w[-2:] or None


def _en_key(word: str) -> str | None:
    w = word.rstrip("s") if len(word) > 3 and not word.endswith("ss") else word
    w = w.replace("'", "")
    for a, b in sorted(_EN_SUBS, key=lambda x: len(x[0]), reverse=True):
        if w.endswith(a):
            w = w[: -len(a)] + b
            break
    else:
        if w.endswith("e") and len(w) > 2 and w[-2] not in _EN_VOWELS:
            w = w[:-1]
    m = re.search(rf"[{_EN_VOWELS}]+[^{_EN_VOWELS}]*$", w)
    return m.group(0) if m else w


def rhyme_key(word: str, language: str) -> str | None:
    word = word.lower()
    if language == "fr":
        return _fr_key(word)
    if language == "en":
        return _en_key(word)
    return None  # langue non gérée : ne rien inventer


def last_word(line: str) -> str | None:
    t = [x for x in tokens(line) if not x.endswith("'")]
    return t[-1] if t else None


@dataclass
class RhymeReport:
    scheme: str
    keys: list[str | None]
    pairs: list[tuple[str, str]]
    hhi_pairs: float
    hhi_families: float
    cliche_pairs: list[tuple[str, str]]
    supported: bool


# Paires très répandues (listes génériques, aucune citation d'œuvre). Complétable par le corpus.
CLICHE_PAIRS = {
    "en": {("desire", "fire"), ("apart", "heart"), ("above", "love"), ("night", "right"), ("light", "night"),
           ("eyes", "skies"), ("forever", "together"), ("me", "free"), ("start", "heart"), ("you", "true")},
    "fr": {("amour", "toujours"), ("cœur", "douleur"), ("cœur", "bonheur"), ("cœur", "peur"), ("toi", "moi"),
           ("nuit", "vie"), ("jamais", "aimais"), ("yeux", "cieux"), ("larmes", "âme")},
}


def hhi(counter: Counter) -> float:
    """HHI = Σ p_i² ; 1/n (diversité maximale) à 1 (une seule famille)."""
    tot = sum(counter.values())
    return round(sum((c / tot) ** 2 for c in counter.values()), 4) if tot else 0.0


def analyze(lines_: list[str], language: str) -> RhymeReport:
    words = [last_word(l) for l in lines_]
    keys = [rhyme_key(w, language) if w else None for w in words]
    letters: dict[str, str] = {}
    scheme = []
    for k in keys:
        if k is None:
            scheme.append("-")
            continue
        if k not in letters:
            letters[k] = chr(ord("A") + len(letters) % 26)
        scheme.append(letters[k])
    pairs: list[tuple[str, str]] = []
    for i, ki in enumerate(keys):  # une rime = ligne qui reprend la finale d'une des 3 lignes précédentes
        if ki is None:
            continue
        for j in range(max(0, i - 3), i):
            if keys[j] == ki and words[j] != words[i]:
                pairs.append(tuple(sorted((words[j], words[i]))))
                break
    fam = Counter(keys[i] for i in range(len(keys)) if keys[i] and scheme.count(scheme[i]) > 1)
    cl = CLICHE_PAIRS.get(language, set())
    return RhymeReport(scheme="".join(scheme), keys=keys, pairs=pairs, hhi_pairs=hhi(Counter(pairs)),
                       hhi_families=hhi(fam), cliche_pairs=[p for p in pairs if p in cl],
                       supported=language in ("fr", "en"))


def repetition_profile(sections: list[tuple[str, list[str]]]) -> dict:
    """Sépare la répétition intentionnelle (refrain, hook) de la répétition ailleurs (signe possible d'effondrement)."""
    seen: Counter = Counter()
    where: dict[str, set[str]] = {}
    for kind, ls in sections:
        for l in ls:
            key = " ".join(tokens(l))
            seen[key] += 1
            where.setdefault(key, set()).add(kind)
    repeated = {k: c for k, c in seen.items() if c > 1}
    unintended = [k for k in repeated if not (where[k] & {"chorus", "post_chorus", "hook", "refrain"})]
    total = sum(seen.values()) or 1
    return {"repeated_line_ratio": round(sum(repeated.values()) / total, 4),
            "unintended_repeats": unintended}

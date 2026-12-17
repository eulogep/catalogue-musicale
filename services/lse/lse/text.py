"""Tokenisation simple FR/EN (sans dépendance). Pas de lemmatisation : limite documentée."""
from __future__ import annotations

import re
import unicodedata

_WORD = re.compile(r"[a-zà-öø-ÿœæ]+(?:['’][a-zà-öø-ÿœæ]+)?", re.IGNORECASE)

# Mots outils courts : servent à exclure les associations triviales, pas à filtrer les fréquences.
STOPWORDS = {
    "en": set("a an the and or but of to in on at for with is are was were be been am i you he she it we they me my your our their this that so as by from not no do don't just".split()),
    "fr": set("le la les un une des de du et ou mais à au aux en dans sur pour par avec est sont été suis je tu il elle on nous vous ils elles me te se mon ma mes ton ta tes son sa ses notre votre leur ce cette ces que qui ne pas plus y l' d' j' qu' n' c' s' m' t'".split()),
}


def normalize(text: str) -> str:
    return unicodedata.normalize("NFC", text).lower().replace("’", "'")


def tokens(text: str) -> list[str]:
    out: list[str] = []
    for m in _WORD.finditer(normalize(text)):
        w = m.group(0)
        # « l'amour » -> « l' », « amour » ; « don't » reste entier (anglais)
        if "'" in w:
            head, tail = w.split("'", 1)
            if len(head) <= 2 and head in {"l", "d", "j", "qu", "n", "c", "s", "m", "t"}:
                out.extend([head + "'", tail])
                continue
        out.append(w)
    return out


def lines(text: str) -> list[str]:
    return [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("[")]


def detect_language(text: str) -> str:
    """Heuristique par mots outils ; renvoie 'fr', 'en' ou 'und'. Confiance faible sur textes courts."""
    toks = tokens(text)
    if not toks:
        return "und"
    score = {lang: sum(t in sw for t in toks) for lang, sw in STOPWORDS.items()}
    best = max(score, key=score.get)
    return best if score[best] >= max(2, 0.05 * len(toks)) else "und"

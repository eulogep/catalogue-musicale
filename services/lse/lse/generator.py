"""Génération de paroles par règles/gabarits + planificateur de rimes anti-effondrement, puis évaluation.

Backend par défaut : « rules-v1 » (déterministe à graine fixée, hors ligne, gratuit). Un backend LLM
pourra se brancher via la même interface (`LyricBackend`) en réutilisant le module IA de Rose Core,
avec consentement et acceptation des coûts (backlog LSE-B09). Le LLM ne remplace pas les contraintes :
le planificateur de rimes et l'évaluateur restent appliqués à sa sortie.
"""
from __future__ import annotations

import math
import random
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from . import ANALYSIS_VERSION
from .blueprint import Blueprint, Brief, plan
from .lexicon import ALIASES, END_WORDS, TEMPLATES
from .themes import end_words_for, templates_for
from .prosody import line_profile
from .rhyme import CLICHE_PAIRS, analyze, repetition_profile, rhyme_key
from .similarity import SimilarityIndex
from .text import tokens

# Poids PROVISOIRES du score combiné : fixés à la main pour trier des candidats de démonstration.
# Ils ne sont pas appris et ne prédisent pas la réécoute (docs/lse/MATHEMATICAL_MODEL.md §4).
PROVISIONAL_WEIGHTS = {"prosody": 0.25, "rhyme_adherence": 0.2, "rhyme_diversity": 0.15,
                       "lexical_diversity": 0.15, "originality": 0.25, "cliche_penalty": 0.1}


def families(language: str, words: list[str] | None = None) -> dict[str, list[str]]:
    fam: dict[str, list[str]] = defaultdict(list)
    for w in words or END_WORDS.get(language, []):
        k = rhyme_key(w, language)
        if k:
            fam[k].append(w)
    return {k: v for k, v in fam.items() if len(v) >= 2}


@dataclass
class Candidate:
    candidate_id: str
    seed: int
    backend: str
    lyrics: str
    sections: list[tuple[str, list[str]]]
    scores: dict = field(default_factory=dict)
    refusals: list[str] = field(default_factory=list)


class RulesBackend:
    name = "rules-v1"

    def generate(self, bp: Blueprint, seed: int, family_usage: Counter) -> Candidate:
        b = bp.brief
        lang = b.language if b.language in TEMPLATES else "en"
        rng = random.Random(seed)
        fams = families(lang, end_words_for(b.theme_id, lang))
        used_words: set[str] = set()
        cliches = CLICHE_PAIRS.get(lang, set())
        sections: list[tuple[str, list[str]]] = []
        cache: dict[int, list[str]] = {}
        base_tpl = templates_for(b.theme_id, lang) or TEMPLATES[lang]

        def tpls(kind: str) -> list[str]:
            k = ALIASES.get(kind, kind)
            return list(base_tpl.get(k) or TEMPLATES[lang].get(k) or TEMPLATES[lang]["verse"])

        def pick_family(n_needed: int, avoid: set[str]) -> str:
            opts = [k for k, ws in fams.items() if len([w for w in ws if w not in used_words]) >= n_needed and k not in avoid]
            if not opts:
                opts = list(fams)
            # créativité élevée => pénalise fortement les familles déjà utilisées (ici et dans les autres candidats)
            weights = [math.exp(-3.0 * b.creativity_level * family_usage[k]) for k in opts]
            return rng.choices(opts, weights=weights)[0]

        def pick_word(fam: str, prev: str | None) -> str:
            ws = [w for w in fams[fam] if w not in used_words] or fams[fam]
            if prev and b.creativity_level >= 0.5:
                ws = [w for w in ws if tuple(sorted((prev, w))) not in cliches] or ws
            w = rng.choice(ws)
            used_words.add(w)
            return w

        for s in bp.sections:
            if s.lyric_lines == 0:
                sections.append((s.kind, []))
                continue
            if s.repeat_of is not None and s.repeat_of in cache:
                ls = list(cache[s.repeat_of])
                if b.repetition_level < 0.8 and ls:   # reprise variée : seule la dernière ligne change
                    tpl = tpls(s.kind)
                    last_key = rhyme_key(ls[-1].split()[-1], lang)
                    fam = last_key if last_key in fams else pick_family(1, set())
                    ls[-1] = rng.choice(tpl).format(E=pick_word(fam, None))
                sections.append((s.kind, ls))
                continue
            tpl = tpls(s.kind)
            rng.shuffle(tpl)
            scheme = (s.rhyme_scheme or "ABCB")[: s.lyric_lines].ljust(s.lyric_lines, "X")
            need = Counter(scheme)
            letter_fam: dict[str, str] = {}
            taken: set[str] = set()
            last_by_letter: dict[str, str] = {}
            out = []
            for i, letter in enumerate(scheme):
                if letter not in letter_fam:
                    letter_fam[letter] = pick_family(need[letter], taken)
                    taken.add(letter_fam[letter])
                    family_usage[letter_fam[letter]] += 1
                w = pick_word(letter_fam[letter], last_by_letter.get(letter))
                last_by_letter[letter] = w
                out.append(tpl[i % len(tpl)].format(E=w))
            if s.kind in ("chorus", "hook") and b.hook and not any(s.kind == k for k, _ in sections):
                out[0] = b.hook
            cache[s.index] = out
            sections.append((s.kind, out))
        text = "\n\n".join(f"[{k}]\n" + "\n".join(ls) for k, ls in sections if ls)
        return Candidate(f"rules-{seed}", seed, self.name, text, sections)


def evaluate(c: Candidate, bp: Blueprint, index: SimilarityIndex | None = None) -> dict:
    lang = bp.brief.language
    lyric_secs = [(k, ls) for k, ls in c.sections if ls]
    # rimes : par section, puis agrégées
    planned = adherent = 0
    pair_counter, fam_counter, clich = Counter(), Counter(), []
    for (k, ls), s in zip(lyric_secs, [s for s in bp.sections if s.lyric_lines]):
        rep = analyze(ls, lang)
        scheme = s.rhyme_scheme[: len(ls)]
        for i, ch in enumerate(scheme):
            if scheme.count(ch) > 1 and i != scheme.index(ch):
                planned += 1
                j = scheme.index(ch)
                adherent += int(rep.keys[i] is not None and rep.keys[i] == rep.keys[j])
        pair_counter.update(rep.pairs)
        fam_counter.update(k2 for k2 in rep.keys if k2)
        clich += rep.cliche_pairs
    hhi_f = sum((v / sum(fam_counter.values())) ** 2 for v in fam_counter.values()) if fam_counter else 0.0
    # prosodie (texte) : adéquation au nombre de syllabes cible par section
    fits = []
    for (k, ls), s in zip(lyric_secs, [s for s in bp.sections if s.lyric_lines]):
        p = line_profile(ls, lang, s.syllables_per_line)
        if p["fit"] is not None:
            fits.append(p["fit"])
    non_chorus = [t for k, ls in lyric_secs if k not in ("chorus", "hook", "post_chorus") for l in ls for t in tokens(l)]
    ttr = len(set(non_chorus)) / len(non_chorus) if non_chorus else 0.0
    rep = repetition_profile(lyric_secs)
    sim = index.check(c.lyrics) if index else {"verdict": "not_checked", "hits": []}
    max_cont = max((h["containment"] for h in sim["hits"]), default=0.0)
    m = {
        "prosody": round(sum(fits) / len(fits), 3) if fits else None,
        "rhyme_adherence": round(adherent / planned, 3) if planned else None,
        "rhyme_diversity": round(1 - hhi_f, 3),
        "hhi_families": round(hhi_f, 3),
        "hhi_pairs": round(sum((v / sum(pair_counter.values())) ** 2 for v in pair_counter.values()), 3) if pair_counter else 0.0,
        "lexical_diversity": round(ttr, 3),
        "cliche_pairs": [list(p) for p in clich],
        "unintended_repeats": rep["unintended_repeats"],
        "originality": round(1 - max_cont, 3),
        "similarity": sim,
    }
    w = PROVISIONAL_WEIGHTS
    parts = {k: (m[k] if m[k] is not None else 0.0) for k in ("prosody", "rhyme_adherence", "rhyme_diversity", "lexical_diversity", "originality")}
    j = sum(w[k] * v for k, v in parts.items()) - w["cliche_penalty"] * min(1.0, len(clich) / 3)
    m["provisional_J"] = round(j, 4)
    m["weights"] = dict(w)
    m["analysis_version"] = ANALYSIS_VERSION
    m["disclaimer"] = "score descriptif provisoire, non validé expérimentalement ; ne prédit ni la réécoute ni le succès"
    return m


def pareto_front(cands: list[Candidate], keys=("prosody", "rhyme_adherence", "rhyme_diversity", "originality")) -> list[str]:
    def v(c, k):
        x = c.scores.get(k)
        return x if x is not None else 0.0
    front = []
    for a in cands:
        dominated = any(all(v(b, k) >= v(a, k) for k in keys) and any(v(b, k) > v(a, k) for k in keys)
                        for b in cands if b is not a)
        if not dominated:
            front.append(a.candidate_id)
    return front


def generate_candidates(brief: Brief, n: int = 5, base_seed: int = 1, index: SimilarityIndex | None = None,
                        backend: RulesBackend | None = None) -> dict:
    """Génère n candidats, les évalue, les classe. Chaque candidat est vérifié contre l'index ET contre les autres."""
    backend = backend or RulesBackend()
    bp = plan(brief)
    usage: Counter = Counter()
    cands = [backend.generate(bp, base_seed + i, usage) for i in range(n)]
    idx = SimilarityIndex()
    if index:
        for did, txt in index.docs.items():
            idx.add(did, txt)
    for c in cands:
        if brief.language not in ("fr", "en"):
            c.refusals.append("langue non gérée par le backend rules-v1 : texte anglais de repli, à ne pas utiliser tel quel")
        c.scores = evaluate(c, bp, idx)
        idx.add(c.candidate_id, c.lyrics)   # les suivants sont comparés aux précédents (anti-collapse)
    ranked = sorted(cands, key=lambda c: c.scores["provisional_J"], reverse=True)
    return {"blueprint": bp.to_dict(), "backend": backend.name, "analysis_version": ANALYSIS_VERSION,
            "pareto_front": pareto_front(cands),
            "candidates": [{"candidate_id": c.candidate_id, "seed": c.seed, "lyrics": c.lyrics, "scores": c.scores,
                            "refusals": c.refusals} for c in ranked]}

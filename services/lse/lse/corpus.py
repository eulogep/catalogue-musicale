"""Chargement d'un corpus au schéma LSE (JSONL). Refuse toute entrée sans provenance ni statut de droits.

Par défaut : corpus de démonstration SYNTHÉTIQUE (lse/data/demo_corpus.jsonl), généré par
scripts/make_demo_corpus.py, sans aucune parole existante. Il sert à tester la chaîne ; ses
statistiques ne disent rien des vraies chansons.
"""
from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass, field
from importlib import resources

from .lexical import Doc

REQUIRED = ["song_id", "recording_id", "work_id", "title", "artist_id", "year", "decade", "language", "territory",
            "genre", "subgenre", "popularity_source", "popularity_score", "love_labels", "rights_status",
            "source_license", "data_provenance", "lyric_features", "audio_features", "structural_features",
            "analysis_version"]
ALLOWED_RIGHTS = {"synthetic", "own_work", "licensed", "public_domain", "research_only"}


class CorpusError(ValueError):
    pass


@dataclass
class Corpus:
    docs: list[Doc] = field(default_factory=list)
    meta: dict[str, dict] = field(default_factory=dict)
    provenance: str = ""

    def summary(self) -> dict:
        m = list(self.meta.values())
        return {"provenance": self.provenance, "n_songs": len(m),
                "by_language": Counter(x["language"] for x in m), "by_decade": Counter(x["decade"] for x in m),
                "by_rights_status": Counter(x["rights_status"] for x in m),
                "n_love": sum(x["is_love"] for x in m), "n_control": sum(not x["is_love"] for x in m),
                "labels": Counter(l for x in m for l in x["love_labels"])}


def validate(rec: dict) -> None:
    missing = [k for k in REQUIRED if k not in rec]
    if missing:
        raise CorpusError(f"{rec.get('song_id', '?')}: champs manquants {missing}")
    if rec["rights_status"] not in ALLOWED_RIGHTS:
        raise CorpusError(f"{rec['song_id']}: statut de droits inconnu « {rec['rights_status']} » (entrée refusée)")
    if not rec["data_provenance"]:
        raise CorpusError(f"{rec['song_id']}: provenance vide (entrée refusée)")


def load_corpus(path: str | None = None) -> Corpus:
    if path:
        text = open(path, encoding="utf-8").read()
        prov = path
    else:
        text = resources.files("lse").joinpath("data/demo_corpus.jsonl").read_text(encoding="utf-8")
        prov = "lse/data/demo_corpus.jsonl (synthétique)"
    c = Corpus(provenance=prov)
    seen = set()
    for line in text.splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        validate(rec)
        if rec["song_id"] in seen:
            continue  # dédoublonnage par identifiant
        seen.add(rec["song_id"])
        body = rec.get("lyrics", "")
        c.docs.append(Doc(rec["song_id"], body, group=rec["artist_id"], language=rec["language"]))
        c.meta[rec["song_id"]] = {k: rec[k] for k in ("language", "decade", "rights_status", "love_labels", "genre")}
        c.meta[rec["song_id"]]["is_love"] = bool(rec["love_labels"]) and rec["love_labels"] != ["autre"]
    return c

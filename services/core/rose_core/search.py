"""Recherche en langage naturel dans la bibliothèque (« quelque chose de calme en mineur autour de 90 BPM »).

Deux moteurs, combinés :
1. ``rules`` (toujours disponible, sans modèle) : comprend des mots de tempo, d'ambiance, de mode, des tempos et
   tonalités explicites, et des mots du titre / de l'artiste / de l'album ; s'appuie sur l'analyse tempo/tonalité.
2. ``clap`` (optionnel) : plongements texte-audio CLAP (LAION, Apache-2.0) via ``transformers`` si installé
   (``pip install 'rose-core[ai]'`` sur le Mac). Les plongements audio sont calculés une fois par fichier et stockés.

Tout est local : aucune requête ne quitte la machine.
"""
from __future__ import annotations

import os
import re
import sqlite3
import unicodedata
from dataclasses import dataclass, field
from typing import Protocol

import numpy as np

from . import analysis as ana


def _fold(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c))


# mot → contrainte (bpm min, bpm max) ou mode
TEMPO_WORDS = {
    "lent": (0, 90), "lente": (0, 90), "calme": (0, 100), "doux": (0, 100), "douce": (0, 100), "chill": (0, 105),
    "relax": (0, 100), "detente": (0, 100), "slow": (0, 90), "calm": (0, 100),
    "modere": (90, 120), "moyen": (90, 120),
    "rapide": (125, 999), "energique": (120, 999), "dansant": (110, 135), "danse": (110, 135), "fete": (115, 999),
    "sport": (125, 999), "course": (140, 999), "running": (140, 999), "fast": (125, 999), "upbeat": (115, 999),
}
MODE_WORDS = {"mineur": "minor", "minor": "minor", "triste": "minor", "sombre": "minor", "melancolique": "minor",
              "sad": "minor", "dark": "minor", "majeur": "major", "major": "major", "joyeux": "major",
              "joyeuse": "major", "gai": "major", "lumineux": "major", "happy": "major", "bright": "major"}
STOP = {"de", "la", "le", "les", "un", "une", "des", "du", "en", "et", "a", "au", "aux", "avec", "pour", "quelque",
        "chose", "chanson", "chansons", "musique", "morceau", "morceaux", "titre", "titres", "son", "sons", "je",
        "veux", "voudrais", "mets", "moi", "me", "du", "plus", "tres", "un", "peu", "autour", "vers", "environ",
        "bpm", "something", "song", "songs", "music", "the", "with", "some", "in", "of", "for", "tonalite", "cle"}
NOTE_ALIASES = {"do": 0, "c": 0, "re": 2, "d": 2, "mi": 4, "e": 4, "fa": 5, "f": 5, "sol": 7, "g": 7, "la": 9, "a": 9,
                "si": 11, "b": 11}


@dataclass
class Query:
    bpm_min: float = 0
    bpm_max: float = 999
    mode: str | None = None
    key: str | None = None
    words: list[str] = field(default_factory=list)
    understood: list[str] = field(default_factory=list)
    explicit_bpm: bool = False  # tempo chiffré : on tolère le double/la moitié (comptage différent)


def parse(text: str) -> Query:
    q, t = Query(), _fold(text)
    m = re.search(r"(\d{2,3})\s*(?:bpm)?", t)
    if m and 40 <= int(m.group(1)) <= 220:
        bpm = int(m.group(1))
        q.bpm_min, q.bpm_max, q.explicit_bpm = bpm * 0.94, bpm * 1.06, True
        q.understood.append(f"tempo ≈ {bpm} BPM")
        t = t.replace(m.group(0), " ")
    m = re.search(r"\b(do|re|mi|fa|sol|la|si|[a-g])\s*(#|diese|b|bemol)?\s+(majeur|mineur|major|minor)\b", t)
    if m:
        semis = (NOTE_ALIASES[m.group(1)] + (1 if m.group(2) in ("#", "diese") else -1 if m.group(2) in ("b", "bemol") else 0)) % 12
        q.mode = "minor" if m.group(3).startswith("min") else "major"
        q.key = f"{ana.NOTES[semis]} {q.mode}"
        q.understood.append(f"tonalité {q.key}")
        t = t.replace(m.group(0), " ")
    for word in re.findall(r"[a-z0-9#]+", t):
        if word in TEMPO_WORDS and q.bpm_min == 0 and q.bpm_max == 999:
            q.bpm_min, q.bpm_max = TEMPO_WORDS[word]
            q.understood.append(f"« {word} » → tempo {q.bpm_min:g}–{q.bpm_max:g}" if q.bpm_max < 999 else f"« {word} » → tempo ≥ {q.bpm_min:g}")
        elif word in MODE_WORDS and q.mode is None:
            q.mode = MODE_WORDS[word]
            q.understood.append(f"« {word} » → mode {'mineur' if q.mode == 'minor' else 'majeur'}")
        elif word not in STOP and word not in TEMPO_WORDS and word not in MODE_WORDS and len(word) > 1:
            q.words.append(word)
    return q


class Embedder(Protocol):
    name: str

    def text(self, text: str) -> np.ndarray: ...
    def audio(self, path) -> np.ndarray: ...


class ClapEmbedder:
    """CLAP via transformers (chargé à la demande ; modèle téléchargé une fois depuis Hugging Face sur le Mac)."""

    def __init__(self, model_id: str | None = None):
        from transformers import ClapModel, ClapProcessor  # import paresseux : dépendance optionnelle
        self.model_id = model_id or os.environ.get("ROSE_CLAP_MODEL", "laion/clap-htsat-unfused")
        self.name = "clap:" + self.model_id
        self.model = ClapModel.from_pretrained(self.model_id).eval()
        self.proc = ClapProcessor.from_pretrained(self.model_id)

    def text(self, text: str) -> np.ndarray:
        import torch
        with torch.no_grad():
            v = self.model.get_text_features(**self.proc(text=[text], return_tensors="pt", padding=True))
        return v[0].numpy().astype(np.float32)

    def audio(self, path) -> np.ndarray:
        import torch
        y = ana.decode(path)
        # CLAP attend du 48 kHz : rééchantillonnage linéaire suffisant pour un plongement global
        y48 = np.interp(np.linspace(0, len(y) - 1, int(len(y) * 48000 / ana.SR)), np.arange(len(y)), y)[: 48000 * 30]
        with torch.no_grad():
            v = self.model.get_audio_features(**self.proc(audios=[y48], sampling_rate=48000, return_tensors="pt"))
        return v[0].numpy().astype(np.float32)


def load_embedder() -> Embedder | None:
    if os.environ.get("ROSE_CLAP_ENABLED") != "1":
        return None
    return ClapEmbedder()


def _unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / n if n else v


def store_embedding(db: sqlite3.Connection, audio_id: int, vector: np.ndarray, model: str) -> None:
    db.execute("INSERT OR REPLACE INTO audio_embedding(audio_file_id, model, dim, vector) VALUES (?,?,?,?)",
               (audio_id, model, len(vector), _unit(vector).astype("<f4").tobytes()))
    db.commit()


def search(db: sqlite3.Connection, user_id: int | None, text: str, limit: int = 20,
           embedder: Embedder | None = None) -> dict:
    """``user_id`` None = admin (toute la bibliothèque)."""
    q = parse(text)
    where, args = ("1=1", ()) if user_id is None else ("f.owner_id=?", (user_id,))
    rows = db.execute(
        "SELECT f.id, f.title, f.artist, f.album, x.bpm, x.musical_key, x.camelot FROM audio_file f"
        f" LEFT JOIN audio_analysis x ON x.audio_file_id=f.id WHERE f.location='library' AND {where}", args).fetchall()
    sem: dict[int, float] = {}
    if embedder is not None:
        tv = _unit(embedder.text(text))
        for aid, blob in db.execute("SELECT audio_file_id, vector FROM audio_embedding WHERE model=?",
                                    (embedder.name,)).fetchall():
            sem[aid] = float(np.frombuffer(blob, dtype="<f4") @ tv)
    results = []
    for aid, title, artist, album, bpm, key, camelot in rows:
        score, why = 0.0, []
        meta = _fold(" ".join(x for x in (title, artist, album) if x))
        hits = [w for w in q.words if w in meta]
        if q.words:
            score += 0.5 * len(hits) / len(q.words)
            if hits:
                why.append("mots trouvés : " + ", ".join(hits))
        if q.bpm_min > 0 or q.bpm_max < 999:
            if bpm is None:
                continue  # contrainte de tempo demandée, titre pas encore analysé
            ok = any(q.bpm_min <= b <= q.bpm_max for b in ((bpm, bpm / 2, bpm * 2) if q.explicit_bpm else (bpm,)))
            if not ok:
                continue
            score += 0.3
            why.append(f"{bpm:g} BPM")
        if q.key:
            if key != q.key:
                continue
            score += 0.3
            why.append(key)
        elif q.mode:
            if key is None or not key.endswith(q.mode):
                continue
            score += 0.2
            why.append(key)
        if aid in sem:
            score += 0.5 * max(0.0, sem[aid])
            why.append(f"proximité sonore {sem[aid]:.2f}")
        if q.words and not hits and aid not in sem and not (q.bpm_min > 0 or q.bpm_max < 999 or q.mode):
            continue
        if score <= 0 and not sem:
            continue
        results.append({"id": aid, "title": title, "artist": artist, "album": album, "bpm": bpm, "key": key,
                        "camelot": camelot, "score": round(score, 4), "why": why})
    results.sort(key=lambda r: (-r["score"], r["id"]))
    return {"query": text, "understood": q.understood, "words": q.words,
            "engine": "rules+clap" if embedder else "rules", "results": results[:limit]}

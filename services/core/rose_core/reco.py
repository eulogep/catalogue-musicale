"""Recommandations déterministes (baseline Phase 3), calculées uniquement à partir de l'historique de l'utilisateur.

Aucune IA, aucun service tiers, aucun mélange entre utilisateurs (l'historique d'autrui n'influence jamais
tes recommandations). Chaque recommandation porte une raison lisible.

Stratégies :
- ``popularity`` : tes titres les plus écoutés (avec décroissance : demi-vie de 30 jours) ;
- ``cooccurrence`` : titres écoutés dans les mêmes sessions (pause > 30 min = nouvelle session) que tes
  écoutes récentes, similarité cosinus ;
- ``hybrid`` : 0,6 × co-écoute + 0,3 × popularité + 0,1 × affinité artiste ; ajoute les titres de ta
  bibliothèque jamais écoutés d'artistes que tu écoutes (redécouverte).
- ``random`` : référence pour l'évaluation (graine fixe).

Par défaut : ``popularity``, la meilleure sur l'historique synthétique (voir BENCHMARK_RESULTS.md) ; à
réévaluer sur ton vrai historique avec ``GET /recommendations/evaluation``.

Évaluation hors ligne (``evaluate``) : prédiction de la session suivante ; pour chaque session de test, le modèle
n'apprend que sur les écoutes antérieures ; Precision@K, Recall@K et NDCG@K moyennés sur les sessions.
"""
from __future__ import annotations

import math
import random
import sqlite3
import time
from collections import Counter, defaultdict
from dataclasses import dataclass

SESSION_GAP_S = 30 * 60
HALF_LIFE_S = 30 * 86400
SEED_EVENTS = 20
STRATEGIES = ("popularity", "cooccurrence", "hybrid", "random")

Key = tuple[str, str]  # (artiste, titre) normalisés


def _key(artist: str, title: str) -> Key:
    return (" ".join(artist.lower().split()), " ".join(title.lower().split()))


@dataclass
class Rec:
    artist: str
    title: str
    score: float
    reason: str
    audio_file_id: int | None = None


def _events(db: sqlite3.Connection, user_id: int, before: int | None = None):
    sql = "SELECT listened_at, artist, title FROM listening_event WHERE user_id=?"
    args: tuple = (user_id,)
    if before is not None:
        sql += " AND listened_at < ?"
        args += (before,)
    return db.execute(sql + " ORDER BY listened_at, id", args).fetchall()


def _library(db: sqlite3.Connection, user_id: int) -> dict[Key, tuple[int, str, str]]:
    rows = db.execute("SELECT id, artist, title FROM audio_file WHERE owner_id=? AND location='library'"
                      " AND artist IS NOT NULL AND title IS NOT NULL", (user_id,)).fetchall()
    return {_key(a, t): (i, a, t) for i, a, t in rows}


def _sessions(events) -> list[list[Key]]:
    sessions, current, last = [], [], None
    for at, artist, title in events:
        if last is not None and at - last > SESSION_GAP_S:
            sessions.append(current)
            current = []
        current.append(_key(artist, title))
        last = at
    if current:
        sessions.append(current)
    return sessions


def _normalise(scores: dict[Key, float]) -> dict[Key, float]:
    top = max(scores.values(), default=0.0)
    return {k: v / top for k, v in scores.items()} if top > 0 else {}


class Model:
    """Statistiques d'un utilisateur à un instant donné (``now``)."""

    def __init__(self, events, library: dict[Key, tuple[int, str, str]], now: float):
        self.library = library
        self.display: dict[Key, tuple[str, str]] = {k: (a, t) for k, (_, a, t) in library.items()}
        self.popularity: dict[Key, float] = defaultdict(float)
        self.artist_weight: dict[str, float] = defaultdict(float)
        for at, artist, title in events:
            k = _key(artist, title)
            self.display.setdefault(k, (artist, title))
            w = 0.5 ** (max(0.0, now - at) / HALF_LIFE_S)
            self.popularity[k] += w
            self.artist_weight[k[0]] += w
        self.count = Counter()
        self.pairs: dict[Key, Counter] = defaultdict(Counter)
        for session in _sessions(events):
            unique = set(session)
            for a in unique:
                self.count[a] += 1
                for b in unique:
                    if a != b:
                        self.pairs[a][b] += 1
        self.seeds = [_key(a, t) for _, a, t in events[-SEED_EVENTS:]]

    def cooccurrence(self) -> dict[Key, tuple[float, Key]]:
        """Score et graine la plus contributive (pour expliquer la recommandation)."""
        total: dict[Key, float] = defaultdict(float)
        best: dict[Key, tuple[float, Key]] = {}
        for rank, seed in enumerate(reversed(self.seeds)):
            recency = 1.0 / (1 + rank * 0.1)  # les écoutes les plus récentes pèsent davantage
            for other, n in self.pairs.get(seed, {}).items():
                sim = n / math.sqrt(self.count[seed] * self.count[other]) * recency
                total[other] += sim
                if sim > best.get(other, (0.0, seed))[0]:
                    best[other] = (sim, seed)
        return {key: (total[key], best[key][1]) for key in total}


def recommend(model: Model, k: int = 20, strategy: str = "hybrid", exclude: set[Key] | None = None,
              seed: int = 0) -> list[Rec]:
    if strategy not in STRATEGIES:
        raise ValueError("stratégie inconnue")
    exclude = exclude or set()
    known = set(model.display)
    reasons: dict[Key, str] = {}
    if strategy == "random":
        pool = sorted(known - exclude)
        random.Random(seed).shuffle(pool)
        scores = {key: 1.0 / (i + 1) for i, key in enumerate(pool[:k])}
        reasons = {key: "tirage au hasard (référence)" for key in scores}
    elif strategy == "popularity":
        scores = dict(model.popularity)
        reasons = {key: "parmi tes titres les plus écoutés" for key in scores}
    else:
        co = model.cooccurrence()
        co_norm = _normalise({key: s for key, (s, _) in co.items()})
        if strategy == "cooccurrence":
            scores = co_norm
        else:
            pop = _normalise(dict(model.popularity))
            art = _normalise(dict(model.artist_weight))
            scores = {}
            for key in known:
                s = 0.6 * co_norm.get(key, 0.0) + 0.3 * pop.get(key, 0.0) + 0.1 * art.get(key[0], 0.0)
                if key in model.library and key not in model.popularity:
                    s += 0.15 * art.get(key[0], 0.0)  # redécouverte : jamais écouté, artiste apprécié
                if s > 0:
                    scores[key] = s
        for key in scores:
            if key in co and co[key][0] > 0:
                reasons[key] = "souvent écouté avec « %s »" % model.display[co[key][1]][1]
            elif key in model.library and key not in model.popularity:
                reasons[key] = "dans ta bibliothèque, jamais écouté, d'un artiste que tu écoutes"
            else:
                reasons[key] = "parmi tes titres les plus écoutés"
    ranked = sorted((kv for kv in scores.items() if kv[0] not in exclude), key=lambda kv: (-kv[1], kv[0]))[:k]
    out = []
    for key, s in ranked:
        artist, title = model.display[key]
        lib = model.library.get(key)
        out.append(Rec(artist, title, round(s, 4), reasons[key], lib[0] if lib else None))
    return out


def for_user(db: sqlite3.Connection, user_id: int, k: int = 20, strategy: str = "popularity",
             exclude_recent_h: float = 0, now: float | None = None) -> list[Rec]:
    now = time.time() if now is None else now
    events = _events(db, user_id)
    model = Model(events, _library(db, user_id), now)
    exclude = {_key(a, t) for at, a, t in events if now - at < exclude_recent_h * 3600} if exclude_recent_h else set()
    return recommend(model, k, strategy, exclude)


# --- Évaluation hors ligne -------------------------------------------------------------------

def _ndcg(ranked: list[Key], relevant: set[Key], k: int) -> float:
    dcg = sum(1 / math.log2(i + 2) for i, key in enumerate(ranked[:k]) if key in relevant)
    ideal = sum(1 / math.log2(i + 2) for i in range(min(k, len(relevant))))
    return dcg / ideal if ideal else 0.0


def evaluate(db: sqlite3.Connection, user_id: int, k: int = 10, test_sessions: int = 20) -> dict:
    """Prédiction de la session suivante : pour chacune des ``test_sessions`` dernières sessions, le modèle ne voit
    que les écoutes antérieures ; la vérité terrain = titres de la session. Moyenne sur les sessions."""
    events = _events(db, user_id)
    starts = [i for i, e in enumerate(events) if i == 0 or e[0] - events[i - 1][0] > SESSION_GAP_S]
    if len(starts) < 10:
        return {"k": k, "events": len(events), "error": "au moins 10 sessions d'écoute sont nécessaires"}
    test_idx = starts[-min(test_sessions, len(starts) // 2):]
    library = _library(db, user_id)
    sums = {s: {"precision": 0.0, "recall": 0.0, "ndcg": 0.0} for s in STRATEGIES}
    for n, begin in enumerate(test_idx):
        end = test_idx[n + 1] if n + 1 < len(test_idx) else len(events)
        relevant = {_key(a, t) for _, a, t in events[begin:end]}
        model = Model(events[:begin], library, events[begin][0])
        for strategy in STRATEGIES:
            ranked = [_key(r.artist, r.title) for r in recommend(model, k, strategy, seed=n)]
            hits = sum(1 for key in ranked if key in relevant)
            sums[strategy]["precision"] += hits / k
            sums[strategy]["recall"] += hits / len(relevant)
            sums[strategy]["ndcg"] += _ndcg(ranked, relevant, k)
    results = {s: {m: round(v / len(test_idx), 4) for m, v in ms.items()} for s, ms in sums.items()}
    return {"k": k, "events": len(events), "sessions": len(starts), "test_sessions": len(test_idx),
            "protocol": "session suivante (le modèle ne voit que le passé)", "results": results}

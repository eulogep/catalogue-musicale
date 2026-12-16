#!/usr/bin/env python3
"""Historique d'écoute SYNTHÉTIQUE et reproductible pour évaluer les recommandations (aucune donnée réelle).

Modèle : N artistes répartis en « goûts » (groupes) ; chaque session choisit un goût, puis enchaîne des
titres de ce goût (avec 15 % de titres au hasard). Les goûts préférés de l'utilisateur dérivent lentement.
Sortie : charge utile ListenBrainz (``listen_type=import``), découpée en lots de 1 000.

Usage : python3 tools/gen_synthetic_history.py --seed 1 --sessions 300 > history.json
Évaluation directe : python3 tools/gen_synthetic_history.py --evaluate  (nécessite services/core installé)
"""
from __future__ import annotations

import argparse
import json
import random
import sys


def generate(seed: int = 1, sessions: int = 300, tastes: int = 6, artists_per_taste: int = 4,
             tracks_per_artist: int = 8, start: int = 1_765_000_000) -> list[dict]:
    rng = random.Random(seed)
    catalogue = {t: [(f"Artiste {t}-{a}", f"Titre {t}-{a}-{n}") for a in range(artists_per_taste)
                     for n in range(tracks_per_artist)] for t in range(tastes)}
    everything = [x for v in catalogue.values() for x in v]
    # chaque goût a ses « tubes » (loi de puissance) : plus réaliste qu'un tirage uniforme
    weights = {t: [1 / (i + 1) ** 0.8 for i in range(len(v))] for t, v in catalogue.items()}
    for t in catalogue:
        rng.shuffle(weights[t])
    preferred = [rng.random() for _ in range(tastes)]
    listens, now = [], start
    for _ in range(sessions):
        preferred = [max(0.01, p + rng.uniform(-0.05, 0.05)) for p in preferred]  # dérive lente
        taste = rng.choices(range(tastes), weights=preferred)[0]
        for _ in range(rng.randint(3, 12)):
            artist, title = (rng.choice(everything) if rng.random() < 0.15
                             else rng.choices(catalogue[taste], weights=weights[taste])[0])
            listens.append({"listened_at": now, "track_metadata": {
                "artist_name": artist, "track_name": title,
                "additional_info": {"duration_ms": 180_000, "submission_client": "synthetic"}}})
            now += 180 + rng.randint(0, 30)
        now += rng.randint(2, 30) * 3600  # pause entre sessions
    return listens


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--sessions", type=int, default=300)
    ap.add_argument("--evaluate", action="store_true", help="charge l'historique dans une base temporaire et évalue")
    ap.add_argument("-k", type=int, default=10)
    args = ap.parse_args()
    listens = generate(args.seed, args.sessions)
    if not args.evaluate:
        json.dump({"listen_type": "import", "payload": listens}, sys.stdout, ensure_ascii=False)
        return 0
    import tempfile
    from rose_core import db as dbmod, history, reco
    with tempfile.TemporaryDirectory() as d:
        conn = dbmod.connect(f"{d}/eval.db")
        conn.execute("INSERT INTO app_user(username, password_hash, role) VALUES ('synthetic','-','member')")
        for i in range(0, len(listens), 1000):
            history.ingest(conn, 1, {"listen_type": "import", "payload": listens[i:i + 1000]})
        print(json.dumps(reco.evaluate(conn, 1, args.k), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

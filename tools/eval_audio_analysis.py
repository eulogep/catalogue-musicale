#!/usr/bin/env python3
"""Morceaux SYNTHÉTIQUES au tempo et à la tonalité connus, pour mesurer l'analyse audio de Rose Core.

Chaque morceau : accords I–IV–V–I de la tonalité, mélodie tirée de la gamme, percussion sur chaque temps.
C'est un test de justesse du code, pas une mesure sur de la vraie musique.

Usage : PYTHONPATH=services/core python3 tools/eval_audio_analysis.py [--seed-base 100]
"""
from __future__ import annotations

import argparse
import json

import numpy as np

SR = 22_050
MAJOR = [0, 2, 4, 5, 7, 9, 11]
MINOR = [0, 2, 3, 5, 7, 8, 10]


def _tone(freq: float, dur: float) -> np.ndarray:
    t = np.arange(int(SR * dur)) / SR
    env = np.minimum(1, t * 50) * np.exp(-t * 1.5)
    return sum(np.sin(2 * np.pi * freq * h * t) / h for h in (1, 2, 3)) * env


def _add(y: np.ndarray, start: int, s: np.ndarray) -> None:
    y[start:start + len(s)] += s[:max(0, len(y) - start)]


def song(bpm: float, tonic: int, mode: str, seconds: float = 30, seed: int = 0) -> np.ndarray:
    """tonic : 0 = do … 11 = si ; mode : major / minor."""
    rng = np.random.default_rng(seed)
    y, beat = np.zeros(int(SR * seconds)), 60 / bpm
    scale = MAJOR if mode == "major" else MINOR
    n, t = 0, 0.0
    while t < seconds - 2 * beat:
        root = [0, 3, 4, 0][(n // 4) % 4]
        i = int(t * SR)
        for step in (0, 2, 4):
            semi = scale[(root + step) % 7] + 12 * ((root + step) // 7)
            _add(y, i, _tone(261.63 * 2 ** ((tonic + semi) / 12) / 2, beat * 0.95) * 0.3)
        _add(y, int((t + beat / 2) * SR), _tone(261.63 * 2 ** ((tonic + scale[rng.integers(7)]) / 12), beat * 0.45) * 0.2)
        k = int(SR * 0.05)
        _add(y, i, np.exp(-np.arange(k) / (SR * 0.008)) * rng.standard_normal(k) * 0.8)
        t, n = t + beat, n + 1
    return y / np.max(np.abs(y)) * 0.8


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed-base", type=int, default=100)
    args = ap.parse_args()
    from rose_core import analysis as an
    total = bpm_ok = key_ok = camelot_ok = 0
    failures = []
    for bpm in (70, 85, 100, 110, 120, 128, 140, 160, 174):
        for tonic in range(12):
            for mode in ("major", "minor"):
                a = an.analyze_signal(song(bpm, tonic, mode, seed=args.seed_base + tonic))
                expected = f"{an.NOTES[tonic]} {mode}"
                b, k = abs(a.bpm - bpm) / bpm <= 0.04, a.key == expected
                total, bpm_ok, key_ok = total + 1, bpm_ok + b, key_ok + k
                if not (b and k):
                    failures.append({"bpm": bpm, "key": expected, "got_bpm": a.bpm, "got_key": a.key})
    print(json.dumps({"songs": total, "bpm_within_4pct": bpm_ok, "key_exact": key_ok, "failures": failures[:20]},
                     indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

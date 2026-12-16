"""Analyse audio locale : tempo (BPM) et tonalité, plus l'ordre de lecture « harmonique » pour l'assistant DJ.

Choix (D-018) : algorithmes classiques et lisibles, en numpy seulement (pas d'Essentia, AGPL ; pas de librosa, qui
tire numba/llvmlite). Précision vérifiée sur des signaux synthétiques au tempo et à la tonalité connus ; **non
vérifiée sur de la vraie musique** (aucun jeu annoté autorisé disponible pour l'instant).

- décodage : ffmpeg sans shell, mono 22 050 Hz, 120 s au plus, limites CPU/mémoire ;
- tempo : flux spectral (onsets) → autocorrélation sur 60–200 BPM, préférence douce autour de 120 BPM ;
- tonalité : chromagramme haute résolution (FFT 8192, 55 Hz–2 kHz) corrélé aux profils de Krumhansl-Kessler (24 tonalités) ;
- Camelot : notation des DJ (8B = do majeur, 8A = la mineur) ; voisins compatibles = même numéro, ±1.
"""
from __future__ import annotations

import resource
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np

SR = 22_050
N_FFT = 2048
HOP = 512
MAX_SECONDS = 120
VERSION = "rose-analysis/1"
NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
# Camelot : numéro de la tonalité majeure par note (C=8B … ) ; la relative mineure porte le même numéro (lettre A)
CAMELOT_MAJOR = {0: 8, 7: 9, 2: 10, 9: 11, 4: 12, 11: 1, 6: 2, 1: 3, 8: 4, 3: 5, 10: 6, 5: 7}


class AnalysisError(Exception):
    pass


@dataclass
class Analysis:
    bpm: float
    bpm_confidence: float
    key: str          # ex. « A minor »
    camelot: str      # ex. « 8A »
    key_confidence: float


def _limits():
    resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
    resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))


def decode(path: Path, timeout_s: int = 40) -> np.ndarray:
    try:
        r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-t", str(MAX_SECONDS),
                            "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                           capture_output=True, timeout=timeout_s, preexec_fn=_limits, check=False)
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        raise AnalysisError("décodage impossible") from e
    if r.returncode != 0 or len(r.stdout) < SR * 4 * 5:
        raise AnalysisError("fichier illisible ou trop court (5 s minimum)")
    return np.frombuffer(r.stdout, dtype="<f4").astype(np.float64)


def _stft_mag(y: np.ndarray, n_fft: int = N_FFT, hop: int = HOP) -> np.ndarray:
    frames = 1 + (len(y) - n_fft) // hop
    idx = np.arange(n_fft)[None, :] + hop * np.arange(frames)[:, None]
    return np.abs(np.fft.rfft(y[idx] * np.hanning(n_fft), axis=1))  # (trames, fréquences)


def tempo(mag: np.ndarray) -> tuple[float, float]:
    flux = np.maximum(0.0, np.diff(np.log1p(mag), axis=0)).sum(axis=1)
    flux = flux - flux.mean()
    if not np.any(flux):
        return 0.0, 0.0
    fps = SR / HOP
    ac = np.correlate(flux, flux, mode="full")[len(flux) - 1:]
    ac = ac / ac[0]
    best, best_score = 0.0, -1.0
    for lag in range(int(fps * 60 / 200), int(fps * 60 / 60) + 1):
        bpm = 60 * fps / lag
        # préférence douce pour 80–160 BPM (évite les confusions moitié/double)
        weight = np.exp(-0.5 * (np.log2(bpm / 120) / 0.9) ** 2)
        score = ac[lag] * weight
        if score > best_score:
            best, best_score = lag, score
    lag = int(best)
    # affinage sub-trame par interpolation parabolique
    if 1 <= lag < len(ac) - 1:
        a, b, c = ac[lag - 1], ac[lag], ac[lag + 1]
        denom = a - 2 * b + c
        shift = 0.5 * (a - c) / denom if denom else 0.0
    else:
        shift = 0.0
    bpm = 60 * fps / (lag + shift)
    return round(float(bpm), 1), round(float(max(0.0, min(1.0, ac[lag]))), 3)


CHROMA_FFT = 8192  # 2,7 Hz par case : indispensable pour séparer les demi-tons graves (≈ 8 Hz à 130 Hz)


def chroma(y: np.ndarray) -> np.ndarray:
    mag = _stft_mag(y, CHROMA_FFT, CHROMA_FFT // 2)
    freqs = np.fft.rfftfreq(CHROMA_FFT, 1 / SR)
    band = (freqs >= 55) & (freqs <= 2000)
    pitch = np.round(12 * np.log2(freqs[band] / 440.0) + 9).astype(int) % 12  # 0 = do
    energy = (mag[:, band] ** 2).sum(axis=0)
    out = np.bincount(pitch, weights=energy, minlength=12)
    return out / out.sum() if out.sum() else out


def key_of(profile: np.ndarray) -> tuple[str, str, float]:
    scores = []
    for tonic in range(12):
        for mode, template in (("major", MAJOR), ("minor", MINOR)):
            scores.append((float(np.corrcoef(profile, np.roll(template, tonic))[0, 1]), tonic, mode))
    scores.sort(reverse=True)
    r, tonic, mode = scores[0]
    margin = r - scores[1][0]
    number = CAMELOT_MAJOR[tonic] if mode == "major" else CAMELOT_MAJOR[(tonic + 3) % 12]
    return f"{NOTES[tonic]} {mode}", f"{number}{'B' if mode == 'major' else 'A'}", round(max(0.0, min(1.0, margin * 5)), 3)


def analyze_signal(y: np.ndarray) -> Analysis:
    mag = _stft_mag(y)
    bpm, bconf = tempo(mag)
    key, camelot, kconf = key_of(chroma(y))
    return Analysis(bpm, bconf, key, camelot, kconf)


def analyze(path: Path) -> Analysis:
    return analyze_signal(decode(path))


# --- Assistant DJ : ordre de lecture -----------------------------------------------------------

def camelot_distance(a: str, b: str) -> int:
    """0 = identique ; 1 = compatible (±1 même lettre, ou même numéro autre lettre) ; plus = plus risqué."""
    na, la, nb, lb = int(a[:-1]), a[-1], int(b[:-1]), b[-1]
    step = min((na - nb) % 12, (nb - na) % 12)
    return step + (0 if la == lb else 1)


def bpm_gap(a: float, b: float) -> float:
    """Écart relatif de tempo, en tolérant le mixage moitié/double."""
    if a <= 0 or b <= 0:
        return 1.0
    return min(abs(a - b * f) / a for f in (0.5, 1.0, 2.0))


def dj_order(tracks: list[dict], start: int | None = None) -> list[dict]:
    """Ordre glouton : à chaque étape, le titre le plus compatible (tonalité Camelot, puis tempo).
    ``tracks`` : dicts avec id, bpm, camelot. Renvoie les titres dans l'ordre, avec la qualité de chaque transition."""
    if not tracks:
        return []
    remaining = {t["id"]: t for t in tracks}
    current = remaining.pop(start if start in remaining else min(remaining, key=lambda i: (remaining[i]["bpm"], i)))
    order = [dict(current, transition=None)]
    while remaining:
        def cost(t):
            return camelot_distance(current["camelot"], t["camelot"]) + 10 * bpm_gap(current["bpm"], t["bpm"])
        nxt = min(remaining.values(), key=lambda t: (cost(t), t["id"]))
        remaining.pop(nxt["id"])
        kd, bg = camelot_distance(current["camelot"], nxt["camelot"]), bpm_gap(current["bpm"], nxt["bpm"])
        quality = "fluide" if kd <= 1 and bg <= 0.06 else ("possible" if kd <= 2 and bg <= 0.12 else "risquée")
        order.append(dict(nxt, transition={"key_steps": kd, "bpm_gap_pct": round(100 * bg, 1), "quality": quality}))
        current = nxt
    return order

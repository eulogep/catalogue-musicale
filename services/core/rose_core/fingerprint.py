"""Empreintes acoustiques Chromaprint (fpcalc) et comparaison locale.

Aucun appel réseau : l'empreinte sert à repérer qu'un même enregistrement existe dans plusieurs fichiers
(formats, débits ou volumes différents), ce que le SHA-256 ne voit pas. Le service AcoustID n'est pas utilisé.
"""
from __future__ import annotations

import json
import resource
import struct
import subprocess
from pathlib import Path

DEFAULT_THRESHOLD = 0.80  # similarité minimale (1 - taux d'erreur binaire) pour signaler un doublon probable
MAX_OFFSET = 40           # décalage maximal testé, en trames (~0,12 s chacune) : débuts décalés jusqu'à ~5 s
MIN_OVERLAP = 20          # trames communes minimales pour conclure


class FingerprintError(Exception):
    pass


def _limits():
    resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
    resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))


def compute(path: Path, timeout_s: int = 40) -> tuple[list[int], float]:
    """Renvoie (empreinte brute, durée). Lève FingerprintError si le signal ne permet pas d'empreinte."""
    try:
        r = subprocess.run(["fpcalc", "-raw", "-json", "-length", "120", "--", str(path)],
                           capture_output=True, text=True, timeout=timeout_s, preexec_fn=_limits, check=False)
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        raise FingerprintError(f"fpcalc indisponible ou trop long : {e}") from e
    if r.returncode != 0:
        raise FingerprintError((r.stderr or "empreinte impossible").strip()[:200])
    data = json.loads(r.stdout)
    fp = [int(x) & 0xFFFFFFFF for x in data.get("fingerprint", [])]
    if not fp:
        raise FingerprintError("empreinte vide")
    return fp, float(data.get("duration", 0))


def pack(fp: list[int]) -> bytes:
    return struct.pack(f"<{len(fp)}I", *fp)


def unpack(blob: bytes) -> list[int]:
    return list(struct.unpack(f"<{len(blob) // 4}I", blob))


def similarity(a: list[int], b: list[int], max_offset: int = MAX_OFFSET) -> float:
    """Meilleure similarité (0..1) entre deux empreintes, en testant de petits décalages."""
    best = 0.0
    for off in range(-max_offset, max_offset + 1):
        pairs = list(zip(a[max(0, off):], b[max(0, -off):]))
        if len(pairs) < MIN_OVERLAP:
            continue
        errors = sum(bin(x ^ y).count("1") for x, y in pairs)
        best = max(best, 1.0 - errors / (32 * len(pairs)))
    return best

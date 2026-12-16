#!/usr/bin/env python3
"""Génère une bibliothèque audio SYNTHÉTIQUE et reproductible (aucun contenu protégé).

Chaque titre est une sinusoïde/bruit court produit par FFmpeg, avec des tags inventés.
Le manifeste JSON (graine, version FFmpeg, liste des fichiers + SHA-256) permet de
reproduire et vérifier le jeu de données.

Usage : python3 tools/gen_synthetic_library.py --tracks 1000 --out /data/synth-1000 [--seed 42] [--jobs 4]
Licence des fichiers produits : CC0 (générés de zéro).
"""
import argparse
import concurrent.futures as cf
import hashlib
import json
import random
import subprocess
import sys
from pathlib import Path

FORMATS = [  # (extension, arguments du codec)
    ("mp3", ["-c:a", "libmp3lame", "-b:a", "64k"]),
    ("flac", ["-c:a", "flac"]),
    ("ogg", ["-c:a", "libvorbis", "-q:a", "1"]),
    ("opus", ["-c:a", "libopus", "-b:a", "32k"]),
    ("m4a", ["-c:a", "aac", "-b:a", "64k"]),
]
GENRES = ["Electro", "Hip-Hop", "Jazz", "Rock", "Classique", "Ambient", "Afrobeat", "Pop"]
SYLLABES = ["ka", "lo", "mi", "ra", "zu", "te", "no", "vi", "sa", "do", "lu", "fe"]


def mot(rng, n):
    return "".join(rng.choice(SYLLABES) for _ in range(n)).capitalize()


def plan(n_tracks, seed):
    rng = random.Random(seed)
    tracks = []
    n_artists = max(1, n_tracks // 40)
    artists = [f"{mot(rng, 2)} {mot(rng, 3)}" for _ in range(n_artists)]
    i = 0
    while i < n_tracks:
        artist = rng.choice(artists)
        album = f"{mot(rng, 3)} {rng.randint(1, 99)}"
        year = rng.randint(1960, 2026)
        genre = rng.choice(GENRES)
        ext, _ = rng.choice(FORMATS)
        for track_no in range(1, rng.randint(6, 14) + 1):
            if i >= n_tracks:
                break
            tracks.append({
                "index": i,
                "artist": artist, "album": album, "year": year, "genre": genre,
                "title": f"{mot(rng, rng.randint(2, 4))}", "track": track_no,
                "ext": ext,
                "freq": rng.randint(110, 1760),
                "duration": round(rng.uniform(2.0, 6.0), 2),
                "kind": rng.choice(["sine", "sine", "anoisesrc"]),
            })
            i += 1
    # ~2 % de doublons audio (même signal, tags différents) pour tester la déduplication
    for t in rng.sample(tracks, k=max(1, n_tracks // 50)):
        t["duplicate_of_signal"] = True
        t["freq"], t["duration"], t["kind"] = 440, 3.0, "sine"
    return tracks


def render(t, out_dir):
    rel = Path(f"{t['artist']}/{t['album']}/{t['track']:02d} - {t['title']}.{t['ext']}")
    path = out_dir / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    if t["kind"] == "sine":
        src = f"sine=frequency={t['freq']}:duration={t['duration']}:sample_rate=22050"
    else:
        src = f"anoisesrc=color=pink:duration={t['duration']}:sample_rate=22050:seed={t['index']}"
    codec = dict(FORMATS)[t["ext"]]
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", src, "-ac", "1", *codec,
           "-metadata", f"title={t['title']}", "-metadata", f"artist={t['artist']}",
           "-metadata", f"album={t['album']}", "-metadata", f"date={t['year']}",
           "-metadata", f"genre={t['genre']}", "-metadata", f"track={t['track']}",
           "-fflags", "+bitexact", "-flags:a", "+bitexact", str(path)]
    subprocess.run(cmd, check=True)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return {**t, "path": str(rel), "sha256": digest, "bytes": path.stat().st_size}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tracks", type=int, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--corrupt", type=int, default=2, help="fichiers volontairement endommagés")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    tracks = plan(a.tracks, a.seed)
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        done = list(ex.map(lambda t: render(t, a.out), tracks))
    # Fichiers endommagés (en-tête valide, contenu tronqué) pour tester la robustesse
    bad = []
    for k in range(a.corrupt):
        src = a.out / done[k]["path"]
        dst = a.out / "_corrompus" / f"tronque-{k}{src.suffix}"
        dst.parent.mkdir(exist_ok=True)
        dst.write_bytes(src.read_bytes()[:200])
        bad.append(str(dst.relative_to(a.out)))
    ffv = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0]
    manifest = {"generator": "tools/gen_synthetic_library.py", "seed": a.seed, "tracks": len(done),
                "ffmpeg": ffv, "licence": "CC0-1.0 (synthétique)", "corrupted": bad, "items": done}
    (a.out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
    print(f"{len(done)} titres + {len(bad)} fichiers corrompus -> {a.out}", file=sys.stderr)


if __name__ == "__main__":
    main()

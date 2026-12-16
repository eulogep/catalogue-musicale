"""Pipeline d'import : soumission → permissions → validation → empreinte → doublons → décision → quarantaine/bibliothèque.

Sécurité : chemins confinés à la boîte de dépôt, liens symboliques refusés, ffprobe lancé sans shell
avec limites de temps/CPU/mémoire, tags traités comme entrées non fiables. Le fichier d'origine
n'est jamais modifié ni supprimé.
"""
from __future__ import annotations

import hashlib
import json
import os
import resource
import shutil
import sqlite3
import subprocess
from dataclasses import dataclass
from pathlib import Path

from . import fingerprint as fpmod
from .governance import Decision, LicenseClaim, SourceInfo, decide

ALLOWED_FORMATS = {"mp3": "mp3", "flac": "flac", "ogg": "ogg", "wav": "wav", "mov,mp4,m4a,3gp,3g2,mj2": "m4a"}
MAX_TAG_LEN = 512


class ImportRefused(Exception):
    pass


@dataclass
class Settings:
    inbox: Path          # seul dossier d'où l'on accepte des fichiers
    store: Path          # contient quarantine/ et library/
    max_bytes: int = 500 * 1024 * 1024
    ffprobe_timeout_s: int = 20


def _limits():  # exécuté dans le processus enfant ffprobe
    resource.setrlimit(resource.RLIMIT_CPU, (15, 15))
    resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))


def confine(settings: Settings, submitted: str) -> Path:
    inbox = settings.inbox.resolve()
    candidate = (inbox / submitted) if not os.path.isabs(submitted) else Path(submitted)
    if candidate.is_symlink():
        raise ImportRefused("lien symbolique refusé")
    resolved = candidate.resolve()
    if not resolved.is_relative_to(inbox):
        raise ImportRefused("chemin hors de la boîte de dépôt")
    if not resolved.is_file():
        raise ImportRefused("fichier introuvable")
    return resolved


def probe(settings: Settings, path: Path) -> dict:
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=format_name,duration:format_tags=title,artist,album",
             "-of", "json", "--", str(path)],
            capture_output=True, text=True, timeout=settings.ffprobe_timeout_s, preexec_fn=_limits, check=False)
    except subprocess.TimeoutExpired as e:
        raise ImportRefused("analyse trop longue") from e
    if r.returncode != 0:
        raise ImportRefused("fichier audio illisible ou endommagé")
    fmt = json.loads(r.stdout or "{}").get("format", {})
    kind = ALLOWED_FORMATS.get(fmt.get("format_name", ""))
    if kind is None:
        raise ImportRefused(f"format non autorisé : {fmt.get('format_name')}")
    try:
        duration = float(fmt.get("duration", 0))
    except ValueError:
        duration = 0.0
    if duration <= 0:
        raise ImportRefused("durée nulle (fichier endommagé ?)")
    tags = {k.lower(): str(v)[:MAX_TAG_LEN] for k, v in (fmt.get("tags") or {}).items()}
    return {"format": kind, "duration": duration, "tags": tags}


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def audit(db: sqlite3.Connection, actor: str, action: str, target: str, detail: str = "") -> None:
    db.execute("INSERT INTO audit_log(actor, action, target, detail) VALUES (?,?,?,?)", (actor, action, target, detail))


def submit(db: sqlite3.Connection, settings: Settings, submitted_path: str, source_id: str,
           claim: LicenseClaim, actor: str, owner_id: int | None = None) -> dict:
    """Soumet un fichier. Idempotent : un même contenu (SHA-256) n'est stocké qu'une fois."""
    job_id = db.execute("INSERT INTO import_job(submitted_path, status, owner_id) VALUES (?, 'PENDING', ?)",
                        (submitted_path, owner_id)).lastrowid

    def finish(status: str, reason: str, **cols) -> dict:
        sets = ", ".join(f"{k}=?" for k in cols)
        db.execute(f"UPDATE import_job SET status=?, reason=?, updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now')"
                   f"{', ' + sets if sets else ''} WHERE id=?", (status, reason, *cols.values(), job_id))
        audit(db, actor, f"import.{status.lower()}", f"import_job:{job_id}", reason)
        db.commit()
        return {"job_id": job_id, "status": status, "reason": reason, **cols}

    row = db.execute("SELECT id, enabled, rejected FROM content_source WHERE id=?", (source_id,)).fetchone()
    if row is None:
        return finish("REJECTED", f"source inconnue : {source_id}")
    source = SourceInfo(row[0], bool(row[1]), bool(row[2]))
    if source.rejected or not source.enabled:  # avant même de lire le fichier
        decision, reason = decide(source, claim)
        return finish(decision.value, reason)

    try:
        path = confine(settings, submitted_path)
        size = path.stat().st_size
        if size > settings.max_bytes:
            raise ImportRefused("fichier trop volumineux")
        info = probe(settings, path)
    except ImportRefused as e:
        return finish("REJECTED", str(e))

    digest = sha256_of(path)
    existing = db.execute("SELECT id, location, owner_id FROM audio_file WHERE sha256=?", (digest,)).fetchone()
    if existing:
        if existing[2] == owner_id:
            return finish("DUPLICATE", f"contenu déjà présent ({existing[1]})", sha256=digest, audio_file_id=existing[0])
        # Ne rien révéler de la bibliothèque d'un autre utilisateur (ni identifiant ni emplacement)
        return finish("DUPLICATE", "contenu déjà présent sur le serveur")

    lic_id = db.execute(
        "INSERT INTO content_license(source_id, license_code, authorization_ref, declared_by, can_stream)"
        " VALUES (?,?,?,?,?)",
        (source_id, claim.license_code, claim.authorization_ref, claim.declared_by, int(claim.can_stream))).lastrowid
    decision, reason = decide(source, claim)
    location = "library" if decision is Decision.PUBLISH else "quarantine"
    rel = Path(location) / digest[:2] / f"{digest}.{info['format']}"  # nom régénéré, jamais celui d'origine
    dest = settings.store / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(path, dest)  # l'original reste intact dans la boîte de dépôt
    t = info["tags"]
    af_id = db.execute(
        "INSERT INTO audio_file(sha256, stored_path, location, format, duration_s, size_bytes, title, artist, album,"
        " license_id, owner_id) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (digest, str(rel), location, info["format"], info["duration"], size,
         t.get("title"), t.get("artist"), t.get("album"), lic_id, owner_id)).lastrowid
    dups = record_fingerprint(db, dest, af_id, owner_id)
    result = finish(decision.value, reason, sha256=digest, audio_file_id=af_id, license_id=lic_id)
    result["possible_duplicates"] = dups
    return result


def record_fingerprint(db: sqlite3.Connection, path: Path, af_id: int, owner_id: int | None) -> list[dict]:
    """Calcule l'empreinte et signale (sans bloquer) les enregistrements probablement identiques du même propriétaire."""
    try:
        fp, duration = fpmod.compute(path)
    except fpmod.FingerprintError:
        return []  # signal sans empreinte exploitable (silence, sinusoïde pure…) : pas de comparaison
    db.execute("INSERT OR REPLACE INTO audio_fingerprint(audio_file_id, fingerprint, duration_s) VALUES (?,?,?)",
               (af_id, fpmod.pack(fp), duration))
    candidates = db.execute(
        "SELECT f.audio_file_id, f.fingerprint FROM audio_fingerprint f JOIN audio_file a ON a.id=f.audio_file_id"
        " WHERE f.audio_file_id != ? AND a.owner_id IS ? AND ABS(f.duration_s - ?) <= 10",
        (af_id, owner_id, duration)).fetchall()
    found = []
    for other_id, blob in candidates:
        score = fpmod.similarity(fp, fpmod.unpack(blob))
        if score >= fpmod.DEFAULT_THRESHOLD:
            a, b = sorted((af_id, other_id))
            db.execute("INSERT OR IGNORE INTO duplicate_candidate(file_a, file_b, score) VALUES (?,?,?)", (a, b, round(score, 4)))
            found.append({"audio_file_id": other_id, "score": round(score, 3)})
    db.commit()
    return found


def approve(db: sqlite3.Connection, settings: Settings, job_id: int, actor: str, authorization_ref: str) -> dict:
    """Validation humaine d'un import en quarantaine : déplace le fichier vers library/."""
    row = db.execute("SELECT j.status, a.id, a.stored_path, a.license_id FROM import_job j"
                     " JOIN audio_file a ON a.id=j.audio_file_id WHERE j.id=?", (job_id,)).fetchone()
    if row is None or row[0] != "QUARANTINE":
        raise ImportRefused("aucun import en quarantaine avec cet identifiant")
    _, af_id, stored, lic_id = row
    new_rel = Path("library") / Path(stored).relative_to("quarantine")
    (settings.store / new_rel).parent.mkdir(parents=True, exist_ok=True)
    os.replace(settings.store / stored, settings.store / new_rel)
    db.execute("UPDATE audio_file SET location='library', stored_path=? WHERE id=?", (str(new_rel), af_id))
    db.execute("UPDATE content_license SET authorization_ref=?, can_stream=1 WHERE id=?", (authorization_ref, lic_id))
    db.execute("UPDATE import_job SET status='PUBLISHED', reason=?, updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=?",
               (f"validé par {actor}", job_id))
    audit(db, actor, "import.approve", f"import_job:{job_id}", authorization_ref)
    db.commit()
    return {"job_id": job_id, "status": "PUBLISHED"}

"""API HTTP de Rose Core (MVP).

Authentification MVP : jeton de service unique (en-tête Authorization: Bearer …) fourni par
la variable ROSE_CORE_TOKEN. Les comptes utilisateurs et rôles arrivent dans un incrément suivant.
"""
from __future__ import annotations

import os
import secrets
import threading
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from . import db as dbmod
from .governance import LicenseClaim
from .importer import ImportRefused, Settings, approve, submit


class ImportRequest(BaseModel):
    path: str = Field(max_length=1024, description="Chemin relatif à la boîte de dépôt")
    source: str = Field(default="user_upload", max_length=64)
    license_code: str | None = Field(default=None, max_length=64)
    can_stream: bool = False
    authorization_ref: str | None = Field(default=None, max_length=512)


class ApproveRequest(BaseModel):
    authorization_ref: str = Field(min_length=3, max_length=512)


def create_app(token: str | None = None, db_path: str | None = None,
               inbox: str | None = None, store: str | None = None) -> FastAPI:
    token = token or os.environ.get("ROSE_CORE_TOKEN")
    if not token or len(token) < 24:
        raise RuntimeError("ROSE_CORE_TOKEN manquant ou trop court (24 caractères minimum)")
    settings = Settings(inbox=Path(inbox or os.environ.get("ROSE_INBOX", "/inbox")),
                        store=Path(store or os.environ.get("ROSE_STORE", "/store")))
    conn = dbmod.connect(db_path or os.environ.get("ROSE_DB", str(settings.store / "rose-core.db")))
    lock = threading.Lock()  # SQLite : une écriture à la fois
    app = FastAPI(title="Rose Core", version="0.1.0")

    def auth(authorization: str = Header(default="")) -> str:
        scheme, _, value = authorization.partition(" ")
        if scheme.lower() != "bearer" or not secrets.compare_digest(value, token):
            raise HTTPException(status_code=401, detail="non authentifié")
        return "service"

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/imports", status_code=201)
    def create_import(req: ImportRequest, actor: str = Depends(auth)):
        claim = LicenseClaim(req.license_code, req.can_stream, actor, req.authorization_ref)
        with lock:
            return submit(conn, settings, req.path, req.source, claim, actor)

    @app.get("/imports/{job_id}")
    def get_import(job_id: int, actor: str = Depends(auth)):
        row = conn.execute("SELECT id, status, reason, sha256, created_at FROM import_job WHERE id=?", (job_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "introuvable")
        return dict(zip(["job_id", "status", "reason", "sha256", "created_at"], row))

    @app.post("/imports/{job_id}/approve")
    def approve_import(job_id: int, req: ApproveRequest, actor: str = Depends(auth)):
        with lock:
            try:
                return approve(conn, settings, job_id, actor, req.authorization_ref)
            except ImportRefused as e:
                raise HTTPException(409, str(e)) from e

    @app.get("/library")
    def library(limit: int = 50, offset: int = 0, actor: str = Depends(auth)):
        limit = max(1, min(limit, 200))
        rows = conn.execute(
            "SELECT a.id, a.title, a.artist, a.album, a.format, a.duration_s, l.license_code, l.source_id"
            " FROM audio_file a JOIN content_license l ON l.id=a.license_id WHERE a.location='library'"
            " ORDER BY a.id LIMIT ? OFFSET ?", (limit, max(0, offset))).fetchall()
        keys = ["id", "title", "artist", "album", "format", "duration_s", "license", "source"]
        return [dict(zip(keys, r)) for r in rows]

    return app

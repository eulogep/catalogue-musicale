"""API HTTP de Rose Core.

Authentification :
- jeton de service (ROSE_CORE_TOKEN) : uniquement pour l'administration des comptes (création du premier admin) ;
- comptes utilisateurs (rôles admin / member) : connexion par mot de passe, jeton de session opaque de 24 h.
Isolation : un membre ne voit que ses propres imports et sa bibliothèque ; un objet d'autrui répond 404.
"""
from __future__ import annotations

import os
import secrets
import threading
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from . import db as dbmod
from .auth import AuthError, Authenticator, User, create_user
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


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=64, pattern=r"^[A-Za-z0-9._-]+$")
    password: str = Field(min_length=12, max_length=256)
    role: str = Field(default="member", pattern=r"^(admin|member)$")


class DuplicateDecision(BaseModel):
    status: str = Field(pattern=r"^(CONFIRMED|DISMISSED)$")


class LoginRequest(BaseModel):
    username: str = Field(max_length=64)
    password: str = Field(max_length=256)


def create_app(token: str | None = None, db_path: str | None = None,
               inbox: str | None = None, store: str | None = None) -> FastAPI:
    token = token or os.environ.get("ROSE_CORE_TOKEN")
    if not token or len(token) < 24:
        raise RuntimeError("ROSE_CORE_TOKEN manquant ou trop court (24 caractères minimum)")
    settings = Settings(inbox=Path(inbox or os.environ.get("ROSE_INBOX", "/inbox")),
                        store=Path(store or os.environ.get("ROSE_STORE", "/store")))
    conn = dbmod.connect(db_path or os.environ.get("ROSE_DB", str(settings.store / "rose-core.db")))
    authn = Authenticator(conn)
    lock = threading.Lock()  # SQLite : une écriture à la fois
    app = FastAPI(title="Rose Core", version="0.2.0")

    def bearer(authorization: str = Header(default="")) -> str:
        scheme, _, value = authorization.partition(" ")
        if scheme.lower() != "bearer" or not value:
            raise HTTPException(401, "non authentifié")
        return value

    def principal(value: str = Depends(bearer)) -> User:
        if secrets.compare_digest(value, token):
            return User(None, "service", "service")
        with lock:
            user = authn.resolve(value)
        if user is None:
            raise HTTPException(401, "non authentifié")
        return user

    def person(user: User = Depends(principal)) -> User:
        if user.role == "service":
            raise HTTPException(403, "le jeton de service ne sert qu'à l'administration des comptes")
        return user

    def admin(user: User = Depends(person)) -> User:
        if user.role != "admin":
            raise HTTPException(403, "réservé aux administrateurs")
        return user

    def scope(user: User, column: str = "owner_id"):
        """Clause SQL d'isolation : un admin voit tout, un membre ne voit que ses objets."""
        return ("1=1", ()) if user.role == "admin" else (f"{column} = ?", (user.id,))

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/users", status_code=201)
    def add_user(req: UserCreate, user: User = Depends(principal)):
        if user.role not in ("service", "admin"):
            raise HTTPException(403, "réservé aux administrateurs")
        with lock:
            try:
                uid = create_user(conn, req.username, req.password, req.role)
            except AuthError as e:
                raise HTTPException(409, str(e)) from e
            conn.execute("INSERT INTO audit_log(actor, action, target) VALUES (?,?,?)",
                         (user.username, "user.create", f"user:{uid}:{req.role}"))
            conn.commit()
        return {"id": uid, "username": req.username, "role": req.role}

    @app.post("/auth/login")
    def login(req: LoginRequest):
        with lock:
            try:
                session, expires = authn.login(req.username, req.password)
            except AuthError as e:
                raise HTTPException(401, str(e)) from e
        return {"token": session, "expires_at": expires}

    @app.post("/auth/logout", status_code=204)
    def logout(value: str = Depends(bearer), _: User = Depends(person)):
        with lock:
            authn.logout(value)

    @app.get("/me")
    def me(user: User = Depends(person)):
        return {"id": user.id, "username": user.username, "role": user.role}

    @app.post("/imports", status_code=201)
    def create_import(req: ImportRequest, user: User = Depends(person)):
        claim = LicenseClaim(req.license_code, req.can_stream, user.username, req.authorization_ref)
        with lock:
            return submit(conn, settings, req.path, req.source, claim, user.username, owner_id=user.id)

    @app.get("/imports/{job_id}")
    def get_import(job_id: int, user: User = Depends(person)):
        where, args = scope(user)
        row = conn.execute(f"SELECT id, status, reason, sha256, created_at FROM import_job WHERE id=? AND {where}",
                           (job_id, *args)).fetchone()
        if row is None:
            raise HTTPException(404, "introuvable")
        return dict(zip(["job_id", "status", "reason", "sha256", "created_at"], row))

    @app.post("/imports/{job_id}/approve")
    def approve_import(job_id: int, req: ApproveRequest, user: User = Depends(admin)):
        with lock:
            try:
                return approve(conn, settings, job_id, user.username, req.authorization_ref)
            except ImportRefused as e:
                raise HTTPException(409, str(e)) from e

    @app.get("/library")
    def library(limit: int = 50, offset: int = 0, user: User = Depends(person)):
        limit = max(1, min(limit, 200))
        where, args = scope(user, "a.owner_id")
        rows = conn.execute(
            "SELECT a.id, a.title, a.artist, a.album, a.format, a.duration_s, l.license_code, l.source_id"
            " FROM audio_file a JOIN content_license l ON l.id=a.license_id"
            f" WHERE a.location='library' AND {where} ORDER BY a.id LIMIT ? OFFSET ?",
            (*args, limit, max(0, offset))).fetchall()
        keys = ["id", "title", "artist", "album", "format", "duration_s", "license", "source"]
        return [dict(zip(keys, r)) for r in rows]

    @app.get("/duplicates")
    def duplicates(status: str = "OPEN", user: User = Depends(person)):
        where, args = scope(user, "a.owner_id")
        rows = conn.execute(
            "SELECT d.file_a, d.file_b, d.score, d.status, a.title, a.artist, a.format, b.title, b.artist, b.format"
            " FROM duplicate_candidate d JOIN audio_file a ON a.id=d.file_a JOIN audio_file b ON b.id=d.file_b"
            f" WHERE d.status=? AND {where} ORDER BY d.score DESC LIMIT 200", (status, *args)).fetchall()
        return [{"file_a": {"id": r[0], "title": r[4], "artist": r[5], "format": r[6]},
                 "file_b": {"id": r[1], "title": r[7], "artist": r[8], "format": r[9]},
                 "score": r[2], "status": r[3]} for r in rows]

    @app.post("/duplicates/{file_a}/{file_b}")
    def decide_duplicate(file_a: int, file_b: int, req: DuplicateDecision, user: User = Depends(person)):
        a, b = sorted((file_a, file_b))
        where, args = scope(user, "x.owner_id")
        with lock:
            ok = conn.execute(f"SELECT 1 FROM duplicate_candidate d JOIN audio_file x ON x.id=d.file_a"
                              f" WHERE d.file_a=? AND d.file_b=? AND {where}", (a, b, *args)).fetchone()
            if ok is None:
                raise HTTPException(404, "introuvable")
            conn.execute("UPDATE duplicate_candidate SET status=? WHERE file_a=? AND file_b=?", (req.status, a, b))
            conn.execute("INSERT INTO audit_log(actor, action, target) VALUES (?,?,?)",
                         (user.username, f"duplicate.{req.status.lower()}", f"{a}:{b}"))
            conn.commit()
        return {"file_a": a, "file_b": b, "status": req.status}

    return app

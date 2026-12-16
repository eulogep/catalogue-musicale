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

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from . import db as dbmod
from .auth import AuthError, Authenticator, User, create_user
from .governance import LicenseClaim
from .importer import ImportRefused, Settings, approve, submit
from .musicbrainz import MusicBrainzClient
from . import history as hist
from . import podcasts as pod
from . import reco
from . import analysis as ana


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


class SuggestionDecision(BaseModel):
    status: str = Field(pattern=r"^(ACCEPTED|REJECTED)$")


class FeedCreate(BaseModel):
    url: str = Field(min_length=10, max_length=2048)


class FeedDecision(BaseModel):
    status: str = Field(pattern=r"^(APPROVED|REJECTED)$")
    attestation: str | None = Field(default=None, min_length=3, max_length=512,
                                     description="Pourquoi ce flux est autorisé (ex. flux officiel de l'éditeur)")


class DjRequest(BaseModel):
    audio_ids: list[int] = Field(min_length=2, max_length=200)
    start: int | None = None


class LoginRequest(BaseModel):
    username: str = Field(max_length=64)
    password: str = Field(max_length=256)


def create_app(token: str | None = None, db_path: str | None = None,
               inbox: str | None = None, store: str | None = None,
               musicbrainz: MusicBrainzClient | None = None, podcasts_enabled: bool | None = None,
               podcast_transport=None, podcast_resolve=None, podcast_min_interval_s: int | None = None) -> FastAPI:
    token = token or os.environ.get("ROSE_CORE_TOKEN")
    if not token or len(token) < 24:
        raise RuntimeError("ROSE_CORE_TOKEN manquant ou trop court (24 caractères minimum)")
    settings = Settings(inbox=Path(inbox or os.environ.get("ROSE_INBOX", "/inbox")),
                        store=Path(store or os.environ.get("ROSE_STORE", "/store")))
    conn = dbmod.connect(db_path or os.environ.get("ROSE_DB", str(settings.store / "rose-core.db")))
    authn = Authenticator(conn)
    if musicbrainz is None and os.environ.get("ROSE_MB_ENABLED") == "1":
        musicbrainz = MusicBrainzClient()
    if podcasts_enabled is None:
        podcasts_enabled = os.environ.get("ROSE_PODCASTS_ENABLED") == "1"
    net = {k: v for k, v in (("transport", podcast_transport), ("resolve", podcast_resolve)) if v is not None}
    pod_interval = pod.MIN_REFRESH_S if podcast_min_interval_s is None else podcast_min_interval_s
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

    @app.post("/audio/{audio_id}/enrich")
    def enrich(audio_id: int, user: User = Depends(person)):
        if musicbrainz is None:
            raise HTTPException(409, "MusicBrainz désactivé (ROSE_MB_ENABLED=1 pour l'activer : titres et artistes sont alors envoyés à musicbrainz.org)")
        where, args = scope(user)
        row = conn.execute(f"SELECT title, artist, duration_s FROM audio_file WHERE id=? AND {where}", (audio_id, *args)).fetchone()
        if row is None:
            raise HTTPException(404, "introuvable")
        try:
            found = musicbrainz.search_recordings(row[0] or "", row[1], row[2])
        except Exception as e:  # réseau, quota, réponse invalide
            raise HTTPException(502, f"MusicBrainz indisponible : {type(e).__name__}") from e
        kept = [f for f in found if f.score >= 0.3]
        with lock:
            for f in kept:
                conn.execute(
                    "INSERT OR IGNORE INTO metadata_suggestion(audio_file_id, recording_mbid, artist_mbid, release_mbid,"
                    " title, artist, album, isrc, duration_s, score) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (audio_id, f.recording_mbid, f.artist_mbid, f.release_mbid, f.title, f.artist, f.album, f.isrc,
                     f.duration_s, f.score))
            conn.commit()
        return suggestions(status="OPEN", audio_id=audio_id, user=user)

    @app.get("/suggestions")
    def suggestions(status: str = "OPEN", audio_id: int | None = None, user: User = Depends(person)):
        where, args = scope(user, "a.owner_id")
        extra, extra_args = ("AND s.audio_file_id=?", (audio_id,)) if audio_id is not None else ("", ())
        rows = conn.execute(
            "SELECT s.id, s.audio_file_id, a.title, a.artist, s.title, s.artist, s.album, s.recording_mbid, s.isrc, s.score"
            " FROM metadata_suggestion s JOIN audio_file a ON a.id=s.audio_file_id"
            f" WHERE s.status=? AND {where} {extra} ORDER BY s.audio_file_id, s.score DESC LIMIT 200",
            (status, *args, *extra_args)).fetchall()
        return [{"id": r[0], "audio_file_id": r[1], "current": {"title": r[2], "artist": r[3]},
                 "proposed": {"title": r[4], "artist": r[5], "album": r[6], "recording_mbid": r[7], "isrc": r[8]},
                 "score": r[9]} for r in rows]

    @app.post("/suggestions/{suggestion_id}")
    def decide_suggestion(suggestion_id: int, req: SuggestionDecision, user: User = Depends(person)):
        where, args = scope(user, "a.owner_id")
        with lock:
            row = conn.execute(
                "SELECT s.audio_file_id, s.title, s.artist, s.album, s.recording_mbid, s.artist_mbid, s.release_mbid, s.isrc"
                f" FROM metadata_suggestion s JOIN audio_file a ON a.id=s.audio_file_id WHERE s.id=? AND s.status='OPEN' AND {where}",
                (suggestion_id, *args)).fetchone()
            if row is None:
                raise HTTPException(404, "introuvable")
            conn.execute("UPDATE metadata_suggestion SET status=? WHERE id=?", (req.status, suggestion_id))
            if req.status == "ACCEPTED":
                af = row[0]
                conn.execute("UPDATE audio_file SET title=?, artist=?, album=COALESCE(?, album), recording_mbid=?,"
                             " artist_mbid=?, release_mbid=?, isrc=? WHERE id=?", (*row[1:], af))
                conn.execute("UPDATE metadata_suggestion SET status='REJECTED' WHERE audio_file_id=? AND status='OPEN'", (af,))
            conn.execute("INSERT INTO audit_log(actor, action, target) VALUES (?,?,?)",
                         (user.username, f"suggestion.{req.status.lower()}", f"suggestion:{suggestion_id}"))
            conn.commit()
        return {"id": suggestion_id, "status": req.status}

    # --- Historique d'écoute -------------------------------------------------------------
    @app.post("/me/listen-token", status_code=201)
    def create_listen_token(user: User = Depends(person)):
        """Jeton longue durée à coller dans Navidrome (Paramètres personnels → ListenBrainz). Affiché une seule fois."""
        with lock:
            return {"token": hist.new_listen_token(conn, user.id)}

    def lb_user(authorization: str = Header(default="")):
        scheme, _, value = authorization.partition(" ")
        if scheme.lower() != "token" or not value:
            return None
        with lock:
            return hist.resolve_listen_token(conn, value)

    @app.get("/listenbrainz/1/validate-token")
    def lb_validate(row=Depends(lb_user)):
        if row is None:
            return JSONResponse({"code": 200, "message": "Token invalid.", "valid": False}, status_code=200)
        return {"code": 200, "message": "Token valid.", "valid": True, "user_name": row[1]}

    @app.post("/listenbrainz/1/submit-listens")
    async def lb_submit(request: Request, row=Depends(lb_user)):
        if row is None:
            return JSONResponse({"code": 401, "error": "Invalid authorization token."}, status_code=401)
        body = await request.body()
        if len(body) > 1_000_000:
            return JSONResponse({"code": 413, "error": "Payload too large."}, status_code=413)
        try:
            import json as _json
            payload = _json.loads(body)
            with lock:
                hist.ingest(conn, row[0], payload)
        except (ValueError, hist.ListenError) as e:
            return JSONResponse({"code": 400, "error": str(e)}, status_code=400)
        return {"status": "ok"}

    @app.get("/history")
    def history(limit: int = 50, offset: int = 0, user: User = Depends(person)):
        rows = conn.execute("SELECT listened_at, artist, title, album, audio_file_id FROM listening_event WHERE user_id=?"
                            " ORDER BY listened_at DESC LIMIT ? OFFSET ?",
                            (user.id, max(1, min(limit, 500)), max(0, offset))).fetchall()
        return [dict(zip(["listened_at", "artist", "title", "album", "audio_file_id"], r)) for r in rows]

    @app.get("/stats")
    def stats(days: int = 30, user: User = Depends(person)):
        return hist.stats(conn, user.id, max(1, min(days, 3650)))

    @app.get("/history/export")
    def export_history(user: User = Depends(person)):
        """Export complet (portabilité des données)."""
        rows = conn.execute("SELECT listened_at, artist, title, album, recording_mbid, duration_ms, client"
                            " FROM listening_event WHERE user_id=? ORDER BY listened_at", (user.id,)).fetchall()
        keys = ["listened_at", "artist", "title", "album", "recording_mbid", "duration_ms", "client"]
        return {"user": user.username, "listens": [dict(zip(keys, r)) for r in rows]}

    @app.delete("/history")
    def delete_history(user: User = Depends(person)):
        """Effacement de l'historique de l'utilisateur (droit à l'effacement)."""
        with lock:
            n = conn.execute("DELETE FROM listening_event WHERE user_id=?", (user.id,)).rowcount
            conn.execute("INSERT INTO audit_log(actor, action, target, detail) VALUES (?,?,?,?)",
                         (user.username, "history.delete", f"user:{user.id}", str(n)))
            conn.commit()
        return {"deleted": n}

    # --- Podcasts autorisés ----------------------------------------------------------------
    def podcasts_on():
        if not podcasts_enabled:
            raise HTTPException(409, "Podcasts désactivés (ROSE_PODCASTS_ENABLED=1 : Rose Core contactera alors"
                                     " les serveurs des flux approuvés)")

    def own_feed(feed_id: int, user: User):
        where, args = scope(user)
        row = conn.execute(f"SELECT id FROM podcast_feed WHERE id=? AND {where}", (feed_id, *args)).fetchone()
        if row is None:
            raise HTTPException(404, "introuvable")

    feed_cols = ["id", "url", "title", "site_url", "status", "attestation", "decided_by", "created_at"]

    @app.post("/podcasts", status_code=201)
    def add_podcast(req: FeedCreate, user: User = Depends(person)):
        podcasts_on()
        try:
            feed_id = pod.add_feed(conn, user.id, req.url, **({"resolve": net["resolve"]} if "resolve" in net else {}))
        except pod.PodcastError as e:
            raise HTTPException(400, str(e)) from e
        return {"id": feed_id, "status": "PENDING"}

    @app.get("/podcasts")
    def list_podcasts(status: str | None = None, user: User = Depends(person)):
        where, args = scope(user)
        extra, extra_args = ("AND status=?", (status,)) if status else ("", ())
        rows = conn.execute(f"SELECT {', '.join(feed_cols)} FROM podcast_feed WHERE {where} {extra} ORDER BY id",
                            (*args, *extra_args)).fetchall()
        return [dict(zip(feed_cols, r)) for r in rows]

    @app.post("/podcasts/{feed_id}/decision")
    def decide_podcast(feed_id: int, req: FeedDecision, user: User = Depends(admin)):
        with lock:
            try:
                ok = pod.decide_feed(conn, feed_id, req.status, user.username, req.attestation)
            except pod.PodcastError as e:
                raise HTTPException(400, str(e)) from e
            if not ok:
                raise HTTPException(404, "introuvable")
            conn.execute("INSERT INTO audit_log(actor, action, target, detail) VALUES (?,?,?,?)",
                         (user.username, f"podcast.{req.status.lower()}", f"podcast_feed:{feed_id}", req.attestation))
            conn.commit()
        return {"id": feed_id, "status": req.status}

    @app.post("/podcasts/{feed_id}/refresh")
    def refresh_podcast(feed_id: int, user: User = Depends(person)):
        podcasts_on()
        own_feed(feed_id, user)
        try:
            return pod.refresh_feed(conn, feed_id, lock=lock, min_interval_s=pod_interval, **net)
        except pod.PodcastRefused as e:
            raise HTTPException(409, str(e)) from e
        except pod.PodcastError as e:  # flux injoignable ou invalide
            raise HTTPException(502, str(e)) from e
        except OSError as e:  # réseau
            raise HTTPException(502, f"Flux injoignable : {type(e).__name__}") from e

    @app.get("/podcasts/{feed_id}/episodes")
    def podcast_episodes(feed_id: int, limit: int = 50, offset: int = 0, user: User = Depends(person)):
        own_feed(feed_id, user)
        keys = ["id", "title", "published_at", "duration_s", "enclosure_url", "enclosure_type"]
        rows = conn.execute(f"SELECT {', '.join(keys)} FROM podcast_episode WHERE feed_id=?"
                            " ORDER BY published_at DESC, id DESC LIMIT ? OFFSET ?",
                            (feed_id, max(1, min(limit, 200)), max(0, offset))).fetchall()
        # enclosure_url = lecture officielle chez l'éditeur ; Rose Core ne copie pas les fichiers.
        return [dict(zip(keys, r)) for r in rows]

    @app.delete("/podcasts/{feed_id}")
    def delete_podcast(feed_id: int, user: User = Depends(person)):
        own_feed(feed_id, user)
        with lock:
            conn.execute("DELETE FROM podcast_feed WHERE id=?", (feed_id,))
            conn.commit()
        return {"deleted": feed_id}

    # --- Recommandations (baseline déterministe, Phase 3) -----------------------------------
    @app.get("/recommendations")
    def recommendations(k: int = 20, strategy: str = "popularity", exclude_recent_h: float = 24,
                        user: User = Depends(person)):
        """Calculées seulement à partir de TON historique ; rien n'est envoyé à un tiers."""
        if strategy not in reco.STRATEGIES:
            raise HTTPException(400, f"stratégie inconnue ({', '.join(reco.STRATEGIES)})")
        with lock:
            recs = reco.for_user(conn, user.id, max(1, min(k, 100)), strategy, max(0.0, min(exclude_recent_h, 720)))
        return [r.__dict__ for r in recs]

    @app.get("/recommendations/evaluation")
    def recommendations_evaluation(k: int = 10, user: User = Depends(person)):
        with lock:
            return reco.evaluate(conn, user.id, max(1, min(k, 100)))

    # --- Analyse audio et assistant DJ (Phase 3) -------------------------------------------
    an_cols = ["bpm", "bpm_confidence", "musical_key", "camelot", "key_confidence", "analyzer"]

    @app.post("/audio/{audio_id}/analyze")
    def analyze_audio(audio_id: int, user: User = Depends(person)):
        where, args = scope(user)
        row = conn.execute(f"SELECT stored_path FROM audio_file WHERE id=? AND {where}", (audio_id, *args)).fetchone()
        if row is None:
            raise HTTPException(404, "introuvable")
        try:
            a = ana.analyze(settings.store / row[0])  # calcul local, hors verrou
        except ana.AnalysisError as e:
            raise HTTPException(422, str(e)) from e
        with lock:
            conn.execute("INSERT OR REPLACE INTO audio_analysis(audio_file_id, bpm, bpm_confidence, musical_key, camelot,"
                         " key_confidence, analyzer) VALUES (?,?,?,?,?,?,?)",
                         (audio_id, a.bpm, a.bpm_confidence, a.key, a.camelot, a.key_confidence, ana.VERSION))
            conn.commit()
        return get_analysis(audio_id, user)

    @app.get("/audio/{audio_id}/analysis")
    def get_analysis(audio_id: int, user: User = Depends(person)):
        where, args = scope(user, "f.owner_id")
        row = conn.execute(f"SELECT {', '.join('x.' + c for c in an_cols)} FROM audio_analysis x"
                           f" JOIN audio_file f ON f.id=x.audio_file_id WHERE x.audio_file_id=? AND {where}",
                           (audio_id, *args)).fetchone()
        if row is None:
            raise HTTPException(404, "pas encore analysé (POST /audio/{id}/analyze)")
        return {"audio_file_id": audio_id, **dict(zip(an_cols, row))}

    @app.post("/dj/order")
    def dj_order(req: DjRequest, user: User = Depends(person)):
        """Ordre de lecture qui enchaîne des tonalités compatibles (Camelot) et des tempos proches."""
        where, args = scope(user, "f.owner_id")
        ids = sorted(set(req.audio_ids))
        marks = ",".join("?" * len(ids))
        rows = conn.execute(f"SELECT f.id, f.title, f.artist, x.bpm, x.camelot, x.musical_key FROM audio_file f"
                            f" JOIN audio_analysis x ON x.audio_file_id=f.id WHERE f.id IN ({marks}) AND {where}",
                            (*ids, *args)).fetchall()
        found = {r[0] for r in rows}
        if missing := [i for i in ids if i not in found]:
            raise HTTPException(404, f"introuvables ou non analysés : {missing}")
        tracks = [dict(zip(["id", "title", "artist", "bpm", "camelot", "key"], r)) for r in rows]
        return ana.dj_order(tracks, req.start)

    return app

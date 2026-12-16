"""Comptes, mots de passe (scrypt) et sessions à jeton opaque."""
from __future__ import annotations

import hashlib
import hmac
import secrets
import sqlite3
import time
from collections import defaultdict, deque
from dataclasses import dataclass

SESSION_TTL_S = 24 * 3600
SCRYPT = {"n": 2**14, "r": 8, "p": 1, "dklen": 32}
MAX_FAILURES, WINDOW_S = 5, 60


@dataclass(frozen=True)
class User:
    id: int | None
    username: str
    role: str  # 'admin', 'member' ou 'service'


class AuthError(Exception):
    pass


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode(), salt=salt, **SCRYPT)
    return f"scrypt${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, salt_hex, dk_hex = stored.split("$")
    except ValueError:
        return False
    if algo != "scrypt":
        return False
    dk = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt_hex), **SCRYPT)
    return hmac.compare_digest(dk.hex(), dk_hex)


def create_user(db: sqlite3.Connection, username: str, password: str, role: str) -> int:
    if role not in ("admin", "member"):
        raise AuthError("rôle invalide")
    if len(password) < 12:
        raise AuthError("mot de passe trop court (12 caractères minimum)")
    try:
        uid = db.execute("INSERT INTO app_user(username, password_hash, role) VALUES (?,?,?)",
                         (username, hash_password(password), role)).lastrowid
    except sqlite3.IntegrityError as e:
        raise AuthError("nom d'utilisateur déjà pris") from e
    db.commit()
    return uid


class Authenticator:
    def __init__(self, db: sqlite3.Connection):
        self.db = db
        self.failures: dict[str, deque] = defaultdict(deque)
        # hash factice : même coût de calcul quand l'utilisateur n'existe pas (pas d'énumération par le temps)
        self._dummy = hash_password(secrets.token_urlsafe(16))

    def _throttled(self, key: str) -> bool:
        q, now = self.failures[key], time.monotonic()
        while q and now - q[0] > WINDOW_S:
            q.popleft()
        return len(q) >= MAX_FAILURES

    def login(self, username: str, password: str) -> tuple[str, float]:
        key = username.lower()
        if self._throttled(key):
            raise AuthError("trop de tentatives, réessayer dans une minute")
        row = self.db.execute("SELECT id, password_hash, disabled FROM app_user WHERE username=?", (username,)).fetchone()
        ok = verify_password(password, row[1] if row else self._dummy) and row is not None and not row[2]
        if not ok:
            if len(self.failures) > 10_000:  # borne mémoire face à une rafale de noms différents
                self.failures.clear()
            self.failures[key].append(time.monotonic())
            raise AuthError("identifiants invalides")
        self.failures.pop(key, None)
        token = secrets.token_urlsafe(32)
        expires = time.time() + SESSION_TTL_S
        self.db.execute("DELETE FROM user_session WHERE expires_at < ?", (time.time(),))
        self.db.execute("INSERT INTO user_session(token_sha256, user_id, expires_at) VALUES (?,?,?)",
                        (hashlib.sha256(token.encode()).hexdigest(), row[0], expires))
        self.db.commit()
        return token, expires

    def resolve(self, token: str) -> User | None:
        row = self.db.execute(
            "SELECT u.id, u.username, u.role FROM user_session s JOIN app_user u ON u.id=s.user_id"
            " WHERE s.token_sha256=? AND s.expires_at > ? AND u.disabled=0",
            (hashlib.sha256(token.encode()).hexdigest(), time.time())).fetchone()
        return User(*row) if row else None

    def logout(self, token: str) -> None:
        self.db.execute("DELETE FROM user_session WHERE token_sha256=?", (hashlib.sha256(token.encode()).hexdigest(),))
        self.db.commit()

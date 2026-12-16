"""Fournisseurs d'IA multiples (américains, chinois, locaux) derrière une interface commune.

Règles (D-019) :
- chaque fournisseur est DÉSACTIVÉ par défaut ; un admin l'active (et accepte les coûts pour les fournisseurs payants) ;
- chaque utilisateur donne son consentement fournisseur par fournisseur ; le partage de son profil d'écoute
  (artistes et titres préférés) est un second consentement, distinct ;
- les clés API viennent de l'environnement (jamais de l'API ni de la base) ; les jetons ChatGPT sont chiffrés
  (ROSE_SECRETS_KEY) ;
- le journal d'audit enregistre fournisseur, modèle et tailles, jamais le contenu des messages ;
- aucun nom de modèle n'est figé : on liste ceux du compte (GET /ai/providers/{id}/models) ou on fixe
  ROSE_AI_MODEL_<FOURNISSEUR>.

Connexion ChatGPT : « Sign in with ChatGPT », parcours libre-service pour applis open source locales
(OAuth 2.0 + PKCE, redirection sur 127.0.0.1, pas de secret client), requêtes imputées sur l'abonnement
Plus/Pro de l'utilisateur. Réf. : https://developers.openai.com/siwc
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import sqlite3
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Callable

from .secretbox import SecretBox

MESSAGE_MAX = 4000
TIMEOUT_S = 60


@dataclass(frozen=True)
class Provider:
    id: str
    label: str
    origin: str            # « US », « CN » ou « local »
    kind: str              # openai_compat | anthropic | chatgpt_plan
    base_url: str
    key_env: str | None    # variable d'environnement de la clé API (None : pas de clé)
    paid: bool             # facturé à l'usage (clé API) ; ChatGPT : sur l'abonnement ; local : gratuit


PROVIDERS: dict[str, Provider] = {p.id: p for p in [
    Provider("chatgpt", "ChatGPT (ton abonnement Plus/Pro)", "US", "chatgpt_plan", "https://api.openai.com/v1", None, False),
    Provider("openai", "OpenAI (clé API)", "US", "openai_compat", "https://api.openai.com/v1", "OPENAI_API_KEY", True),
    Provider("anthropic", "Claude (Anthropic, clé API)", "US", "anthropic", "https://api.anthropic.com/v1", "ANTHROPIC_API_KEY", True),
    Provider("gemini", "Gemini (Google, clé API)", "US", "openai_compat",
             "https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY", True),
    Provider("deepseek", "DeepSeek (clé API)", "CN", "openai_compat", "https://api.deepseek.com", "DEEPSEEK_API_KEY", True),
    Provider("qwen", "Qwen (Alibaba Cloud Model Studio, clé API)", "CN", "openai_compat",
             "https://dashscope-intl.aliyuncs.com/compatible-mode/v1", "DASHSCOPE_API_KEY", True),
    Provider("kimi", "Kimi (Moonshot AI, clé API)", "CN", "openai_compat", "https://api.moonshot.ai/v1", "MOONSHOT_API_KEY", True),
    Provider("glm", "GLM (Z.ai / Zhipu, clé API)", "CN", "openai_compat", "https://api.z.ai/api/paas/v4", "ZAI_API_KEY", True),
    Provider("ollama", "Modèles ouverts en local via Ollama (Qwen, DeepSeek…)", "local", "openai_compat",
             os.environ.get("ROSE_OLLAMA_URL", "http://ollama:11434/v1"), None, False),
]}


class AIError(Exception):
    """Erreur présentable (sans détail sensible)."""


class AIRefused(AIError):
    """Refus par les règles : fournisseur désactivé, consentement absent, configuration manquante."""


@dataclass
class HTTPResponse:
    status: int
    body: bytes = b""
    headers: dict = field(default_factory=dict)


Transport = Callable[[str, str, dict, bytes | None], HTTPResponse]


def http_transport(method: str, url: str, headers: dict, body: bytes | None) -> HTTPResponse:
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
            return HTTPResponse(r.status, r.read(5_000_000), {k.lower(): v for k, v in r.headers.items()})
    except urllib.error.HTTPError as e:
        return HTTPResponse(e.code, e.read(100_000) if e.fp else b"", {})
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise AIError(f"fournisseur injoignable ({type(e).__name__})") from None


def _json(resp: HTTPResponse, what: str) -> dict:
    if resp.status == 429:
        raise AIError(f"{what} : quota ou limite atteinte (429)")
    if resp.status in (401, 403):
        raise AIError(f"{what} : accès refusé ({resp.status}) — clé ou connexion à vérifier")
    if resp.status != 200:
        raise AIError(f"{what} : réponse {resp.status}")
    try:
        return json.loads(resp.body)
    except ValueError:
        raise AIError(f"{what} : réponse illisible") from None


# --- Appels aux modèles ----------------------------------------------------------------------

def _api_key(p: Provider) -> str | None:
    if p.key_env is None:
        return None
    key = os.environ.get(p.key_env, "").strip()
    if not key:
        raise AIRefused(f"{p.label} : clé absente (variable {p.key_env})")
    return key


def list_models(p: Provider, transport: Transport, bearer: str | None = None) -> list[str]:
    if p.kind == "chatgpt_plan":
        data = _json(transport("GET", f"{p.base_url}/models", {"Authorization": f"Bearer {bearer}"}, None), p.label)
        return sorted(m["slug"] for m in data.get("models", []) if m.get("visibility") == "list" and m.get("slug"))
    if p.kind == "anthropic":
        headers = {"x-api-key": _api_key(p) or "", "anthropic-version": "2023-06-01"}
    else:
        key = _api_key(p)
        headers = {"Authorization": f"Bearer {key}"} if key else {}
    data = _json(transport("GET", f"{p.base_url}/models", headers, None), p.label)
    return sorted(str(m["id"]) for m in data.get("data", []) if m.get("id"))


def _parse_sse(body: bytes) -> str:
    """Flux SSE de l'API Responses : seul « response.completed » vaut succès."""
    text, done = [], False
    for line in body.decode("utf-8", "replace").splitlines():
        if not line.startswith("data:"):
            continue
        payload = line[5:].strip()
        if not payload or payload == "[DONE]":
            continue
        try:
            event = json.loads(payload)
        except ValueError:
            continue
        kind = event.get("type")
        if kind == "response.output_text.delta":
            text.append(str(event.get("delta", "")))
        elif kind == "response.completed":
            done = True
        elif kind in ("response.failed", "response.incomplete", "error"):
            err = (event.get("response") or {}).get("error") or event.get("error") or {}
            code = err.get("code") if isinstance(err, dict) else None
            if code == "subscription_sharing_usage_limit_exceeded":
                raise AIError("plafond d'usage de ton abonnement ChatGPT atteint pour Rose (réglable dans ChatGPT)")
            raise AIError(f"ChatGPT : réponse interrompue ({code or kind})")
    if not done:
        raise AIError("ChatGPT : réponse incomplète")
    return "".join(text)


def complete(p: Provider, model: str, system: str, user_message: str, transport: Transport,
             bearer: str | None = None) -> str:
    if p.kind == "chatgpt_plan":
        body = {"model": model, "store": False, "stream": True, "instructions": system,
                "input": [{"role": "user", "content": user_message}]}
        resp = transport("POST", f"{p.base_url}/responses",
                         {"Authorization": f"Bearer {bearer}", "Content-Type": "application/json"},
                         json.dumps(body).encode())
        if resp.status != 200:
            _json(resp, p.label)
        return _parse_sse(resp.body)
    if p.kind == "anthropic":
        body = {"model": model, "max_tokens": 1024, "system": system,
                "messages": [{"role": "user", "content": user_message}]}
        data = _json(transport("POST", f"{p.base_url}/messages",
                               {"x-api-key": _api_key(p) or "", "anthropic-version": "2023-06-01",
                                "Content-Type": "application/json"}, json.dumps(body).encode()), p.label)
        return "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
    key = _api_key(p)
    headers = {"Content-Type": "application/json", **({"Authorization": f"Bearer {key}"} if key else {})}
    body = {"model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user_message}]}
    data = _json(transport("POST", f"{p.base_url}/chat/completions", headers, json.dumps(body).encode()), p.label)
    try:
        return str(data["choices"][0]["message"]["content"] or "")
    except (KeyError, IndexError, TypeError):
        raise AIError(f"{p.label} : réponse inattendue") from None


# --- Connexion « Sign in with ChatGPT » --------------------------------------------------------

AUTH_ISSUER = "https://auth.openai.com"
AUTHORIZE_URL = f"{AUTH_ISSUER}/api/accounts/authorize"
TOKEN_URL = f"{AUTH_ISSUER}/api/accounts/oauth/token"
DISCOVERY_URL = f"{AUTH_ISSUER}/.well-known/openid-configuration"
RESOURCE = "https://api.openai.com/v1"
SCOPES = "openid profile email offline_access resource.invoke chatgpt.tokens.use.direct"
REDIRECT_URI = os.environ.get("ROSE_CHATGPT_REDIRECT_URI", "http://127.0.0.1:1455/auth/callback")
PENDING_TTL_S = 600


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _jwt_claims(token: str) -> dict:
    try:
        payload = token.split(".")[1]
        return json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    except (IndexError, ValueError):
        raise AIError("jeton d'identité illisible") from None


class ChatGPTAuth:
    def __init__(self, db: sqlite3.Connection, box: SecretBox, transport: Transport, lock: threading.Lock):
        self.db, self.box, self.transport, self.lock = db, box, transport, lock
        self._refresh_lock = threading.Lock()

    def _host_id(self) -> str:
        row = self.db.execute("SELECT value FROM ai_kv WHERE key='ext_agent_host_id'").fetchone()
        if row:
            return row[0]
        host = "rose-" + secrets.token_hex(12)
        self.db.execute("INSERT INTO ai_kv(key, value) VALUES ('ext_agent_host_id', ?)", (host,))
        self.db.commit()
        return host

    def start(self, user_id: int) -> str:
        if not self.box.available:
            raise AIRefused("ROSE_SECRETS_KEY absente : Rose ne peut pas conserver tes jetons ChatGPT chiffrés")
        state, nonce, verifier = secrets.token_urlsafe(24), secrets.token_urlsafe(24), secrets.token_urlsafe(48)
        with self.lock:
            self.db.execute("DELETE FROM ai_oauth_pending WHERE created_at < ?", (time.time() - PENDING_TTL_S,))
            self.db.execute("INSERT INTO ai_oauth_pending(state_sha256, user_id, nonce, verifier, created_at)"
                            " VALUES (?,?,?,?,?)", (hashlib.sha256(state.encode()).hexdigest(), user_id,
                                                    nonce, self.box.seal(verifier), time.time()))
            known = self.db.execute("SELECT client_id FROM chatgpt_link WHERE user_id=?", (user_id,)).fetchone()
            host = self._host_id()
            self.db.commit()
        params = {"response_type": "code", "redirect_uri": REDIRECT_URI, "scope": SCOPES, "resource": RESOURCE,
                  "state": state, "nonce": nonce, "code_challenge_method": "S256",
                  "code_challenge": _b64url(hashlib.sha256(verifier.encode()).digest()),
                  "ext_agent_host_id": host}
        if known and known[0]:
            params["client_id"] = known[0]
        else:
            params.update(client_id="dynamic_agent_client", agent_name_hint="Rose Music")
        return f"{AUTHORIZE_URL}?{urllib.parse.urlencode(params)}"

    def callback(self, state: str, code: str, issued_client_id: str | None) -> int:
        with self.lock:
            row = self.db.execute("SELECT user_id, nonce, verifier, created_at FROM ai_oauth_pending WHERE state_sha256=?",
                                  (hashlib.sha256(state.encode()).hexdigest(),)).fetchone()
            self.db.execute("DELETE FROM ai_oauth_pending WHERE state_sha256=?",
                            (hashlib.sha256(state.encode()).hexdigest(),))  # usage unique
            self.db.commit()
        if row is None or time.time() - row[3] > PENDING_TTL_S:
            raise AIRefused("demande de connexion inconnue ou expirée : recommence")
        user_id, nonce, verifier = row[0], row[1], self.box.open(row[2])
        with self.lock:
            known = self.db.execute("SELECT client_id FROM chatgpt_link WHERE user_id=?", (user_id,)).fetchone()
        client_id = issued_client_id or (known[0] if known else None)
        if not client_id or client_id == "dynamic_agent_client" or len(client_id) > 200:
            raise AIError("identifiant client ChatGPT manquant dans la réponse")
        form = {"grant_type": "authorization_code", "code": code, "redirect_uri": REDIRECT_URI,
                "client_id": client_id, "code_verifier": verifier}
        tokens = _json(self.transport("POST", TOKEN_URL, {"Content-Type": "application/x-www-form-urlencoded"},
                                      urllib.parse.urlencode(form).encode()), "Connexion ChatGPT")
        claims = _jwt_claims(tokens.get("id_token", ""))
        # Jetons reçus directement du serveur d'OpenAI en TLS : on vérifie les revendications (OIDC Core §3.1.3.7)
        aud = claims.get("aud")
        if (claims.get("iss") != AUTH_ISSUER or client_id not in (aud if isinstance(aud, list) else [aud])
                or claims.get("nonce") != nonce or float(claims.get("exp", 0)) < time.time()):
            raise AIError("jeton d'identité ChatGPT invalide")
        if "chatgpt.tokens.use.direct" not in str(tokens.get("scope", "")).split():
            raise AIRefused("autorisation d'utiliser ton abonnement non accordée")
        self._store(user_id, client_id, tokens, claims)
        return user_id

    def _store(self, user_id: int, client_id: str, tokens: dict, claims: dict | None = None) -> None:
        with self.lock:
            self.db.execute(
                "INSERT INTO chatgpt_link(user_id, client_id, account_sub, account_email, access_token, refresh_token,"
                " expires_at) VALUES (?,?,?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET client_id=excluded.client_id,"
                " account_sub=COALESCE(excluded.account_sub, account_sub),"
                " account_email=COALESCE(excluded.account_email, account_email), access_token=excluded.access_token,"
                " refresh_token=excluded.refresh_token, expires_at=excluded.expires_at",
                (user_id, client_id, (claims or {}).get("sub"), (claims or {}).get("email"),
                 self.box.seal(tokens["access_token"]), self.box.seal(tokens["refresh_token"]),
                 time.time() + int(tokens.get("expires_in", 3600))))
            self.db.commit()

    def status(self, user_id: int) -> dict:
        row = self.db.execute("SELECT account_email, expires_at, access_token FROM chatgpt_link WHERE user_id=?",
                              (user_id,)).fetchone()
        return {"connected": bool(row and row[2]), "account": row[0] if row else None}

    def access_token(self, user_id: int) -> str:
        with self._refresh_lock:  # un seul rafraîchissement à la fois (jeton tournant)
            with self.lock:
                row = self.db.execute("SELECT client_id, access_token, refresh_token, expires_at FROM chatgpt_link"
                                      " WHERE user_id=?", (user_id,)).fetchone()
            if row is None or row[1] is None:
                raise AIRefused("ChatGPT non connecté : utilise « Continuer avec ChatGPT »")
            client_id, access, refresh, expires = row
            if expires - time.time() > 300:
                return self.box.open(access)
            form = {"grant_type": "refresh_token", "client_id": client_id, "refresh_token": self.box.open(refresh),
                    "resource": RESOURCE}
            tokens = _json(self.transport("POST", TOKEN_URL, {"Content-Type": "application/x-www-form-urlencoded"},
                                          urllib.parse.urlencode(form).encode()), "Connexion ChatGPT")
            self._store(user_id, client_id, tokens)
            return tokens["access_token"]

    def disconnect(self, user_id: int) -> bool:
        """Révoque le jeton chez OpenAI puis l'efface ; renvoie False si la révocation n'a pas pu être confirmée."""
        with self.lock:
            row = self.db.execute("SELECT client_id, refresh_token FROM chatgpt_link WHERE user_id=?", (user_id,)).fetchone()
        if row is None or row[1] is None:
            return True
        confirmed = False
        try:
            disco = _json(self.transport("GET", DISCOVERY_URL, {}, None), "Connexion ChatGPT")
            endpoint = disco.get("revocation_endpoint", "")
            if endpoint.startswith(AUTH_ISSUER + "/"):
                form = {"token": self.box.open(row[1]), "token_type_hint": "refresh_token", "client_id": row[0]}
                resp = self.transport("POST", endpoint, {"Content-Type": "application/x-www-form-urlencoded"},
                                      urllib.parse.urlencode(form).encode())
                confirmed = resp.status == 200
        except AIError:
            confirmed = False
        with self.lock:  # on garde client_id (réutilisé à la prochaine connexion), on efface les jetons
            self.db.execute("UPDATE chatgpt_link SET access_token=NULL, refresh_token=NULL, expires_at=0 WHERE user_id=?",
                            (user_id,))
            self.db.commit()
        return confirmed


# --- Règles d'usage : activation, consentement, profil -----------------------------------------

def provider_or_404(provider_id: str) -> Provider:
    p = PROVIDERS.get(provider_id)
    if p is None:
        raise KeyError(provider_id)
    return p


def is_enabled(db: sqlite3.Connection, provider_id: str) -> bool:
    row = db.execute("SELECT enabled FROM ai_provider WHERE provider_id=?", (provider_id,)).fetchone()
    return bool(row and row[0])


def consent_of(db: sqlite3.Connection, user_id: int, provider_id: str) -> dict | None:
    row = db.execute("SELECT share_profile, granted_at FROM ai_consent WHERE user_id=? AND provider_id=?",
                     (user_id, provider_id)).fetchone()
    return {"share_profile": bool(row[0]), "granted_at": row[1]} if row else None


def listening_profile(db: sqlite3.Connection, user_id: int, days: int = 90) -> str:
    since = int(time.time()) - days * 86400
    artists = db.execute("SELECT artist, COUNT(*) c FROM listening_event WHERE user_id=? AND listened_at>=?"
                         " GROUP BY artist ORDER BY c DESC LIMIT 10", (user_id, since)).fetchall()
    tracks = db.execute("SELECT artist, title, COUNT(*) c FROM listening_event WHERE user_id=? AND listened_at>=?"
                        " GROUP BY artist, title ORDER BY c DESC LIMIT 10", (user_id, since)).fetchall()
    if not artists:
        return ""
    return ("Artistes les plus écoutés (90 jours) : " + ", ".join(a for a, _ in artists) +
            ".\nTitres les plus écoutés : " + "; ".join(f"{t} — {a}" for a, t, _ in tracks) + ".")


SYSTEM_PROMPT = ("Tu es l'assistant musical de Rose, une bibliothèque musicale personnelle. Réponds en français, "
                 "brièvement. Ne propose jamais de télécharger de la musique depuis des sources non autorisées : "
                 "oriente vers l'écoute officielle ou la bibliothèque de l'utilisateur.")

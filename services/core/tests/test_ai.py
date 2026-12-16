"""Fournisseurs d'IA : activation admin, consentement, profil d'écoute, clés, connexion ChatGPT (réseau simulé)."""
import base64
import json
import time
import urllib.parse

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from rose_core import ai
from rose_core.api import create_app

from conftest import TOKEN, bearer, new_user


def jwt(claims: dict) -> str:
    enc = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()
    return f"{enc({'alg': 'RS256'})}.{enc(claims)}.signature"


class FakeAI:
    """Simule DeepSeek (compatible OpenAI), Anthropic, l'API Responses (SSE) et le serveur OAuth d'OpenAI."""

    def __init__(self):
        self.calls, self.nonce, self.revoked, self.refreshes = [], None, False, 0
        self.client_id = "oaiapp_test123"

    def __call__(self, method, url, headers, body):
        self.calls.append((method, url, dict(headers), body))
        if url == "https://api.deepseek.com/chat/completions":
            req = json.loads(body)
            echo = req["messages"][0]["content"]
            return ai.HTTPResponse(200, json.dumps({"choices": [{"message": {"content": "DS:" + echo[-60:]}}]}).encode())
        if url == "https://api.deepseek.com/models":
            return ai.HTTPResponse(200, json.dumps({"data": [{"id": "deepseek-b"}, {"id": "deepseek-a"}]}).encode())
        if url == "https://api.anthropic.com/v1/messages":
            assert headers["x-api-key"] == "sk-ant-test" and headers["anthropic-version"] == "2023-06-01"
            return ai.HTTPResponse(200, json.dumps({"content": [{"type": "text", "text": "Bonjour de Claude"}]}).encode())
        if url == "http://ollama:11434/v1/chat/completions":
            assert "Authorization" not in headers  # local : aucune clé
            return ai.HTTPResponse(200, json.dumps({"choices": [{"message": {"content": "local"}}]}).encode())
        if url == ai.TOKEN_URL:
            form = dict(urllib.parse.parse_qsl(body.decode()))
            assert form["client_id"] == self.client_id
            if form["grant_type"] == "refresh_token":
                assert form["resource"] == ai.RESOURCE
                self.refreshes += 1
            return ai.HTTPResponse(200, json.dumps({
                "access_token": f"at-{self.refreshes}", "refresh_token": f"rt-{self.refreshes}", "expires_in": 3600,
                "scope": ai.SCOPES, "id_token": jwt({"iss": ai.AUTH_ISSUER, "aud": self.client_id, "sub": "user-1",
                                                     "email": "ghost@example.org", "nonce": self.nonce,
                                                     "exp": time.time() + 600})}).encode())
        if url == "https://api.openai.com/v1/responses":
            req = json.loads(body)
            assert req["store"] is False and req["stream"] is True
            assert headers["Authorization"].startswith("Bearer at-")
            events = [{"type": "response.output_text.delta", "delta": "Salut "},
                      {"type": "response.output_text.delta", "delta": "GHOST"}, {"type": "response.completed"}]
            return ai.HTTPResponse(200, "".join(f"data: {json.dumps(e)}\n\n" for e in events).encode())
        if url == "https://api.openai.com/v1/models":
            return ai.HTTPResponse(200, json.dumps({"models": [{"slug": "gpt-x", "visibility": "list"},
                                                               {"slug": "hidden", "visibility": "hide"}]}).encode())
        if url == ai.DISCOVERY_URL:
            return ai.HTTPResponse(200, json.dumps({"revocation_endpoint": ai.AUTH_ISSUER + "/oauth/revoke"}).encode())
        if url == ai.AUTH_ISSUER + "/oauth/revoke":
            self.revoked = True
            return ai.HTTPResponse(200)
        raise AssertionError(f"appel inattendu : {method} {url}")


@pytest.fixture
def ai_env(tmp_path, monkeypatch):
    for v in ("DEEPSEEK_API_KEY", "ANTHROPIC_API_KEY", "OPENAI_API_KEY", "ROSE_AI_MODEL_DEEPSEEK"):
        monkeypatch.delenv(v, raising=False)
    (tmp_path / "inbox").mkdir(); (tmp_path / "store").mkdir()
    fake = FakeAI()
    app = create_app(token=TOKEN, db_path=str(tmp_path / "core.db"), inbox=str(tmp_path / "inbox"),
                     store=str(tmp_path / "store"), ai_transport=fake, secrets_key=Fernet.generate_key().decode())
    client = TestClient(app)
    return client, fake, new_user(client, "admin", "admin"), new_user(client, "alice"), monkeypatch


def test_provider_needs_admin_costs_consent_and_key(ai_env):
    client, fake, adm, alice, mp = ai_env
    ids = {p["id"]: p for p in client.get("/ai/providers", headers=bearer(alice)).json()}
    assert {"chatgpt", "anthropic", "gemini", "deepseek", "qwen", "kimi", "glm", "ollama"} <= set(ids)
    assert ids["deepseek"]["origin"] == "CN" and ids["anthropic"]["origin"] == "US" and ids["ollama"]["origin"] == "local"
    assert not any(p["enabled"] for p in ids.values())  # tout désactivé par défaut
    chat = {"provider": "deepseek", "model": "deepseek-a", "message": "Une idée de playlist calme ?"}
    assert client.post("/ai/chat", json=chat, headers=bearer(alice)).status_code == 409
    assert client.post("/ai/providers/deepseek/settings", json={"enabled": True}, headers=bearer(alice)).status_code == 403
    assert client.post("/ai/providers/deepseek/settings", json={"enabled": True}, headers=bearer(adm)).status_code == 400
    assert client.post("/ai/providers/deepseek/settings", json={"enabled": True, "accept_costs": True},
                       headers=bearer(adm)).status_code == 200
    assert client.post("/ai/chat", json=chat, headers=bearer(alice)).status_code == 403  # pas de consentement
    assert client.put("/ai/consent/deepseek", json={}, headers=bearer(alice)).json()["share_profile"] is False
    r = client.post("/ai/chat", json=chat, headers=bearer(alice))
    assert r.status_code == 409 and "DEEPSEEK_API_KEY" in r.json()["detail"]  # clé absente
    mp.setenv("DEEPSEEK_API_KEY", "sk-test")
    r = client.post("/ai/chat", json=chat, headers=bearer(alice))
    assert r.status_code == 200 and r.json()["answer"].startswith("DS:")
    assert fake.calls[-1][2]["Authorization"] == "Bearer sk-test"
    assert client.get("/ai/providers/deepseek/models", headers=bearer(alice)).json() == ["deepseek-a", "deepseek-b"]
    no_model = {k: v for k, v in chat.items() if k != "model"}
    assert client.post("/ai/chat", json=no_model, headers=bearer(alice)).status_code == 400
    mp.setenv("ROSE_AI_MODEL_DEEPSEEK", "deepseek-b")
    assert client.post("/ai/chat", json=no_model, headers=bearer(alice)).json()["model"] == "deepseek-b"
    assert client.delete("/ai/consent/deepseek", headers=bearer(alice)).status_code == 200
    assert client.post("/ai/chat", json=chat, headers=bearer(alice)).status_code == 403


def test_listening_profile_only_with_second_consent(ai_env):
    client, fake, adm, alice, mp = ai_env
    mp.setenv("DEEPSEEK_API_KEY", "sk-test")
    client.post("/ai/providers/deepseek/settings", json={"enabled": True, "accept_costs": True}, headers=bearer(adm))
    lt = client.post("/me/listen-token", headers=bearer(alice)).json()["token"]
    client.post("/listenbrainz/1/submit-listens", headers={"Authorization": f"Token {lt}"}, json={
        "listen_type": "single", "payload": [{"listened_at": int(time.time()) - 60,
                                              "track_metadata": {"artist_name": "Artiste Secret", "track_name": "Titre"}}]})
    client.put("/ai/consent/deepseek", json={"share_profile": False}, headers=bearer(alice))
    msg = {"provider": "deepseek", "model": "m", "message": "Que me conseilles-tu ?"}
    assert client.post("/ai/chat", json={**msg, "share_profile": True}, headers=bearer(alice)).status_code == 403
    client.post("/ai/chat", json=msg, headers=bearer(alice))
    assert b"Artiste Secret" not in fake.calls[-1][3]  # rien de l'historique sans accord
    client.put("/ai/consent/deepseek", json={"share_profile": True}, headers=bearer(alice))
    client.post("/ai/chat", json={**msg, "share_profile": True}, headers=bearer(alice))
    assert b"Artiste Secret" in fake.calls[-1][3]


def test_anthropic_and_local_ollama(ai_env):
    client, fake, adm, alice, mp = ai_env
    mp.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    for pid, extra in (("anthropic", {"accept_costs": True}), ("ollama", {})):
        assert client.post(f"/ai/providers/{pid}/settings", json={"enabled": True, **extra},
                           headers=bearer(adm)).status_code == 200
        client.put(f"/ai/consent/{pid}", json={}, headers=bearer(alice))
    assert client.post("/ai/chat", json={"provider": "anthropic", "model": "claude-x", "message": "Salut"},
                       headers=bearer(alice)).json()["answer"] == "Bonjour de Claude"
    assert client.post("/ai/chat", json={"provider": "ollama", "model": "qwen", "message": "Salut"},
                       headers=bearer(alice)).json()["answer"] == "local"


def test_chatgpt_sign_in_refresh_and_logout(ai_env):
    client, fake, adm, alice, _ = ai_env
    client.post("/ai/providers/chatgpt/settings", json={"enabled": True}, headers=bearer(adm))  # abonnement : pas de coût API
    client.put("/ai/consent/chatgpt", json={}, headers=bearer(alice))
    assert client.post("/ai/chat", json={"provider": "chatgpt", "model": "gpt-x", "message": "Salut"},
                       headers=bearer(alice)).status_code == 409  # pas encore connecté
    url = client.post("/ai/chatgpt/login", headers=bearer(alice)).json()["authorize_url"]
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
    assert url.startswith(ai.AUTHORIZE_URL) and q["client_id"] == "dynamic_agent_client"
    assert q["code_challenge_method"] == "S256" and q["redirect_uri"] == "http://127.0.0.1:1455/auth/callback"
    assert "chatgpt.tokens.use.direct" in q["scope"] and q["resource"] == ai.RESOURCE
    fake.nonce = q["nonce"]
    # state inconnu → refus, sans fuite de détails
    assert client.get("/auth/callback", params={"state": "x", "code": "c", "client_id": fake.client_id}).status_code == 400
    r = client.get("/auth/callback", params={"state": q["state"], "code": "c0de", "client_id": fake.client_id})
    assert r.status_code == 200 and "connecté" in r.text
    form = dict(urllib.parse.parse_qsl([c for c in fake.calls if c[1] == ai.TOKEN_URL][-1][3].decode()))
    assert form["code_verifier"] and form["grant_type"] == "authorization_code"
    # state à usage unique
    assert client.get("/auth/callback", params={"state": q["state"], "code": "c0de"}).status_code == 400
    assert client.get("/ai/chatgpt/status", headers=bearer(alice)).json() == {"connected": True, "account": "ghost@example.org"}
    r = client.post("/ai/chat", json={"provider": "chatgpt", "model": "gpt-x", "message": "Salut"}, headers=bearer(alice))
    assert r.status_code == 200 and r.json()["answer"] == "Salut GHOST"
    assert client.get("/ai/providers/chatgpt/models", headers=bearer(alice)).json() == ["gpt-x"]
    # jetons chiffrés en base
    conn_rows = [c for c in fake.calls if c[1] == ai.TOKEN_URL]
    assert len(conn_rows) == 1
    # reconnexion : le client_id délivré est réutilisé
    q2 = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(
        client.post("/ai/chatgpt/login", headers=bearer(alice)).json()["authorize_url"]).query))
    assert q2["client_id"] == fake.client_id and q2["ext_agent_host_id"] == q["ext_agent_host_id"]
    out = client.post("/ai/chatgpt/logout", headers=bearer(alice)).json()
    assert out["revoked_at_openai"] is True and fake.revoked
    assert client.get("/ai/chatgpt/status", headers=bearer(alice)).json()["connected"] is False


def test_tokens_encrypted_and_refreshed(tmp_path):
    from rose_core import db as dbmod
    import threading
    from rose_core.secretbox import SecretBox, SecretsUnavailable
    conn = dbmod.connect(tmp_path / "c.db")
    conn.execute("INSERT INTO app_user(username, password_hash, role) VALUES ('u','-','member')")
    fake = FakeAI()
    auth = ai.ChatGPTAuth(conn, SecretBox(Fernet.generate_key().decode()), fake, threading.Lock())
    auth._store(1, fake.client_id, {"access_token": "at-old", "refresh_token": "rt-old", "expires_in": 10})
    raw = conn.execute("SELECT access_token, refresh_token FROM chatgpt_link").fetchone()
    assert b"at-old" not in raw[0] and b"rt-old" not in raw[1]
    assert auth.access_token(1) == "at-1" and fake.refreshes == 1  # expirait dans 10 s → rafraîchi
    assert auth.access_token(1) == "at-1" and fake.refreshes == 1  # encore valide
    with pytest.raises(ai.AIRefused):  # sans clé de chiffrement, aucune connexion ChatGPT possible
        ai.ChatGPTAuth(conn, SecretBox(""), fake, threading.Lock()).start(1)
    with pytest.raises(SecretsUnavailable):
        SecretBox("").seal("x")
    with pytest.raises(SecretsUnavailable):
        SecretBox("pas-une-cle")


def test_sse_failures_and_errors():
    limit = b'data: {"type":"response.failed","response":{"error":{"code":"subscription_sharing_usage_limit_exceeded"}}}\n'
    with pytest.raises(ai.AIError, match="plafond"):
        ai._parse_sse(limit)
    with pytest.raises(ai.AIError, match="incomplète"):
        ai._parse_sse(b'data: {"type":"response.output_text.delta","delta":"a"}\n')
    with pytest.raises(ai.AIError, match="429"):
        ai._json(ai.HTTPResponse(429), "X")
    with pytest.raises(ai.AIError, match="401"):
        ai._json(ai.HTTPResponse(401), "X")

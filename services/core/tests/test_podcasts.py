"""Podcasts autorisés : approbation humaine, anti-SSRF, XML non fiable, aucune copie des épisodes."""
import pytest
from fastapi.testclient import TestClient

from rose_core import podcasts as pod
from rose_core.api import create_app

from conftest import TOKEN, bearer, new_user

FEED_URL = "https://podcast.example.org/feed.xml"

RSS = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd">
<channel>
  <title>Rose Podcast   de test</title>
  <link>https://podcast.example.org/</link>
  <item>
    <title>Episode 1</title><guid>ep-1</guid>
    <pubDate>Tue, 15 Dec 2026 08:00:00 +0000</pubDate>
    <itunes:duration>01:02:03</itunes:duration>
    <enclosure url="https://cdn.example.org/ep1.mp3" type="audio/mpeg" length="12345"/>
  </item>
  <item>
    <title>Episode 2</title><guid>ep-2</guid>
    <itunes:duration>754</itunes:duration>
    <enclosure url="https://cdn.example.org/ep2.mp3" type="audio/mpeg" length="abc"/>
  </item>
  <item><title>Sans fichier</title><guid>ep-3</guid></item>
  <item><title>Lien piege</title><enclosure url="javascript:alert(1)" type="audio/mpeg"/></item>
  <item><title>Pas audio</title><enclosure url="https://cdn.example.org/x.exe" type="application/octet-stream"/></item>
</channel>
</rss>"""


def public_resolve(host):
    return {"podcast.example.org": ["93.184.215.14"], "cdn.example.org": ["93.184.215.15"],
            "internal.example.org": ["10.0.0.5"], "v6local.example.org": ["::1"]}.get(host, [])


class FakeNet:
    def __init__(self, routes):
        self.routes, self.calls = routes, []

    def __call__(self, url, headers):
        self.calls.append((url, dict(headers)))
        resp = self.routes[url]
        return resp(headers) if callable(resp) else resp


@pytest.fixture
def pod_env(tmp_path):
    inbox, store = tmp_path / "inbox", tmp_path / "store"
    inbox.mkdir(); store.mkdir()
    net = FakeNet({FEED_URL: pod.Response(200, {"etag": '"v1"'}, RSS)})
    app = create_app(token=TOKEN, db_path=str(tmp_path / "core.db"), inbox=str(inbox), store=str(store),
                     podcasts_enabled=True, podcast_transport=net, podcast_resolve=public_resolve,
                     podcast_min_interval_s=0)
    client = TestClient(app)
    return client, net, new_user(client, "admin", "admin"), new_user(client, "alice"), new_user(client, "bob")


def test_feed_needs_admin_approval_then_lists_episodes(pod_env):
    client, net, adm, alice, _ = pod_env
    r = client.post("/podcasts", json={"url": FEED_URL}, headers=bearer(alice))
    assert r.status_code == 201 and r.json()["status"] == "PENDING"
    fid = r.json()["id"]
    # pas de réseau tant que le flux n'est pas approuvé
    assert client.post(f"/podcasts/{fid}/refresh", headers=bearer(alice)).status_code == 409
    assert net.calls == []
    # un membre ne peut pas s'auto-approuver ; un admin doit fournir une attestation
    assert client.post(f"/podcasts/{fid}/decision", json={"status": "APPROVED", "attestation": "ok ok"},
                       headers=bearer(alice)).status_code == 403
    assert client.post(f"/podcasts/{fid}/decision", json={"status": "APPROVED"}, headers=bearer(adm)).status_code == 400
    r = client.post(f"/podcasts/{fid}/decision", json={"status": "APPROVED", "attestation": "Flux officiel de l'éditeur"},
                    headers=bearer(adm))
    assert r.status_code == 200
    r = client.post(f"/podcasts/{fid}/refresh", headers=bearer(alice))
    assert r.status_code == 200, r.text
    assert r.json() == {"changed": True, "new_episodes": 2, "episodes_in_feed": 2}
    eps = client.get(f"/podcasts/{fid}/episodes", headers=bearer(alice)).json()
    assert [e["title"] for e in eps] == ["Episode 1", "Episode 2"]
    assert eps[0]["duration_s"] == 3723 and eps[1]["duration_s"] == 754
    assert eps[0]["enclosure_url"] == "https://cdn.example.org/ep1.mp3"
    # seul le flux a été demandé : aucun épisode n'est téléchargé par Rose Core
    assert [c[0] for c in net.calls] == [FEED_URL]
    feeds = client.get("/podcasts", headers=bearer(alice)).json()
    assert feeds[0]["title"] == "Rose Podcast de test" and feeds[0]["status"] == "APPROVED"


def test_conditional_get_and_rate_limit(tmp_path):
    from rose_core import db as dbmod
    conn = dbmod.connect(tmp_path / "c.db")
    conn.execute("INSERT INTO app_user(username, password_hash, role) VALUES ('u','x','member')")
    fid = pod.add_feed(conn, 1, FEED_URL, resolve=public_resolve)
    pod.decide_feed(conn, fid, "APPROVED", "admin", "officiel")
    seen = []

    def transport(url, headers):
        seen.append(headers.get("If-None-Match"))
        return pod.Response(304) if headers.get("If-None-Match") == '"v1"' else pod.Response(200, {"etag": '"v1"'}, RSS)

    kw = dict(transport=transport, resolve=public_resolve)
    assert pod.refresh_feed(conn, fid, now=1000, **kw)["new_episodes"] == 2
    with pytest.raises(pod.PodcastRefused):
        pod.refresh_feed(conn, fid, now=1000 + 60, **kw)
    assert pod.refresh_feed(conn, fid, now=1000 + 901, **kw) == {"changed": False, "new_episodes": 0}
    assert seen == [None, '"v1"']


@pytest.mark.parametrize("url", [
    "http://podcast.example.org/feed.xml",          # pas de HTTPS
    "https://internal.example.org/feed.xml",        # adresse privée
    "https://v6local.example.org/feed.xml",         # boucle locale IPv6
    "https://user:pw@podcast.example.org/feed",     # identifiants dans l'URL
    "https://podcast.example.org:8443/feed",        # port non standard
    "https://unknown.example.org/feed",             # hôte introuvable
    "file:///etc/passwd",
])
def test_unsafe_urls_refused(url):
    with pytest.raises(pod.PodcastError):
        pod.validate_feed_url(url, public_resolve)


def test_redirects_revalidated_and_bounded():
    internal = pod.Response(302, {"location": "https://internal.example.org/x"})
    with pytest.raises(pod.PodcastError, match="privée"):
        pod.fetch_feed(FEED_URL, transport=lambda u, h: internal, resolve=public_resolve)
    loop = pod.Response(301, {"location": FEED_URL})
    with pytest.raises(pod.PodcastError, match="redirections"):
        pod.fetch_feed(FEED_URL, transport=lambda u, h: loop, resolve=public_resolve)
    hops = {FEED_URL: pod.Response(301, {"location": "/moved.xml"}),
            "https://podcast.example.org/moved.xml": pod.Response(200, {}, RSS)}
    assert pod.fetch_feed(FEED_URL, transport=lambda u, h: hops[u], resolve=public_resolve).body == RSS


def test_hostile_xml_refused():
    bomb = b'<?xml version="1.0"?><!DOCTYPE r [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;">]><rss><channel/></rss>'
    with pytest.raises(pod.PodcastError, match="DOCTYPE"):
        pod.parse_feed(bomb)
    with pytest.raises(pod.PodcastError):
        pod.parse_feed(b"<html><body>pas un flux</body></html>")
    with pytest.raises(pod.PodcastError):
        pod.parse_feed(b"<rss><channel>")
    with pytest.raises(pod.PodcastError, match="volumineux"):
        pod.fetch_feed(FEED_URL, transport=lambda u, h: pod.Response(200, {}, b"x" * (pod.MAX_BYTES + 1)),
                       resolve=public_resolve)
    with pytest.raises(pod.PodcastError, match="500"):
        pod.fetch_feed(FEED_URL, transport=lambda u, h: pod.Response(500), resolve=public_resolve)


def test_isolation_and_delete(pod_env):
    client, _, adm, alice, bob = pod_env
    fid = client.post("/podcasts", json={"url": FEED_URL}, headers=bearer(alice)).json()["id"]
    assert client.post("/podcasts", json={"url": FEED_URL}, headers=bearer(alice)).status_code == 400  # doublon
    assert client.get("/podcasts", headers=bearer(bob)).json() == []
    assert client.get(f"/podcasts/{fid}/episodes", headers=bearer(bob)).status_code == 404
    assert client.post(f"/podcasts/{fid}/refresh", headers=bearer(bob)).status_code == 404
    assert client.delete(f"/podcasts/{fid}", headers=bearer(bob)).status_code == 404
    assert len(client.get("/podcasts?status=PENDING", headers=bearer(adm)).json()) == 1  # file d'attente admin
    assert client.post("/podcasts/999/decision", json={"status": "REJECTED"}, headers=bearer(adm)).status_code == 404
    assert client.delete(f"/podcasts/{fid}", headers=bearer(alice)).status_code == 200
    assert client.get("/podcasts", headers=bearer(alice)).json() == []


def test_disabled_by_default(app_env):
    client, *_ = app_env
    user = new_user(client, "carol")
    assert client.post("/podcasts", json={"url": FEED_URL}, headers=bearer(user)).status_code == 409

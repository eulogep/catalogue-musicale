"""Podcasts autorisés : abonnements RSS validés par un humain, métadonnées seulement.

Règles (ADR-0003) :
- un flux ajouté est EN ATTENTE ; seul un admin peut l'approuver (attestation : flux officiel de l'éditeur) ;
- désactivé par défaut (ROSE_PODCASTS_ENABLED=1) : récupérer un flux contacte un serveur tiers ;
- Rose Core ne lit que le flux RSS ; les épisodes NE SONT PAS téléchargés : le client lit l'URL officielle
  de l'éditeur (redirection vers la lecture officielle) ;
- protections réseau : HTTPS uniquement, adresses privées / locales refusées (anti-SSRF), redirections
  revalidées une par une (3 au plus), 5 Mo et 15 s au plus, une récupération par flux toutes les 15 min ;
- le XML est une entrée non fiable : DOCTYPE / entités refusés, champs tronqués, 500 épisodes au plus.
"""
from __future__ import annotations

import ipaddress
import re
import socket
import sqlite3
import contextlib
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from email.utils import parsedate_to_datetime
from typing import Callable

MAX_BYTES = 5_000_000
MAX_EPISODES = 500
MAX_REDIRECTS = 3
MIN_REFRESH_S = 15 * 60
TEXT_MAX = 512
URL_MAX = 2048
ITUNES = "{http://www.itunes.com/dtds/podcast-1.0.dtd}"
USER_AGENT = "RoseMusic/0.4 (podcasts)"


class PodcastError(Exception):
    """Erreur présentable à l'utilisateur (aucun détail interne)."""


class PodcastRefused(PodcastError):
    """Action refusée par les règles (flux non approuvé, récupération trop fréquente)."""


@dataclass
class Response:
    status: int
    headers: dict = field(default_factory=dict)
    body: bytes = b""


Transport = Callable[[str, dict], Response]
Resolver = Callable[[str], list[str]]


def _system_resolve(host: str) -> list[str]:
    return sorted({info[4][0] for info in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)})


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # on suit les redirections nous-mêmes, après validation
        return None


def _http_transport(url: str, headers: dict) -> Response:
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(urllib.request.Request(url, headers=headers), timeout=15) as r:
            body = r.read(MAX_BYTES + 1)
            return Response(r.status, {k.lower(): v for k, v in r.headers.items()}, body)
    except urllib.error.HTTPError as e:  # 3xx/304/4xx/5xx arrivent ici
        return Response(e.code, {k.lower(): v for k, v in (e.headers or {}).items()}, b"")


def validate_feed_url(url: str, resolve: Resolver = _system_resolve) -> str:
    """HTTPS, port standard, hôte public uniquement. Renvoie l'URL normalisée."""
    if not isinstance(url, str) or len(url) > URL_MAX or any(ord(c) < 0x21 for c in url):
        raise PodcastError("URL invalide")
    parts = urllib.parse.urlsplit(url.strip())
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
        raise PodcastError("Seules les URL https:// sans identifiants sont acceptées")
    if parts.port not in (None, 443):
        raise PodcastError("Port non autorisé")
    try:
        addresses = resolve(parts.hostname)
    except OSError:
        raise PodcastError("Nom d'hôte introuvable") from None
    if not addresses:
        raise PodcastError("Nom d'hôte introuvable")
    for a in addresses:
        ip = ipaddress.ip_address(a.split("%")[0])
        if not ip.is_global or ip.is_multicast:
            raise PodcastError("Adresse privée ou locale refusée")
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc.lower(), parts.path or "/", parts.query, ""))


def fetch_feed(url: str, etag: str | None = None, last_modified: str | None = None,
               transport: Transport = _http_transport, resolve: Resolver = _system_resolve) -> Response:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/rss+xml, application/xml;q=0.9, text/xml;q=0.8"}
    if etag:
        headers["If-None-Match"] = etag
    if last_modified:
        headers["If-Modified-Since"] = last_modified
    current = url
    for _ in range(MAX_REDIRECTS + 1):
        current = validate_feed_url(current, resolve)
        resp = transport(current, headers)
        if resp.status in (301, 302, 303, 307, 308):
            location = resp.headers.get("location")
            if not location:
                raise PodcastError("Redirection sans destination")
            current = urllib.parse.urljoin(current, location)
            continue
        if resp.status == 304:
            return resp
        if resp.status != 200:
            raise PodcastError(f"Le serveur du flux a répondu {resp.status}")
        if len(resp.body) > MAX_BYTES:
            raise PodcastError("Flux trop volumineux (5 Mo maximum)")
        return resp
    raise PodcastError("Trop de redirections")


def _text(el, path: str) -> str | None:
    found = el.find(path)
    if found is None or found.text is None:
        return None
    value = " ".join(found.text.split())
    return value[:TEXT_MAX] or None


def _duration(raw: str | None) -> int | None:
    if not raw:
        return None
    if re.fullmatch(r"\d{1,6}", raw):
        return int(raw)
    m = re.fullmatch(r"(?:(\d{1,3}):)?(\d{1,2}):(\d{1,2})", raw)
    if not m:
        return None
    h, mi, s = (int(x) if x else 0 for x in m.groups())
    return h * 3600 + mi * 60 + s


def _published(raw: str | None) -> int | None:
    if not raw:
        return None
    try:
        return int(parsedate_to_datetime(raw).timestamp())
    except (TypeError, ValueError, IndexError, OverflowError):
        return None


@dataclass
class Episode:
    guid: str
    title: str
    published_at: int | None
    duration_s: int | None
    enclosure_url: str
    enclosure_type: str | None
    enclosure_length: int | None


def parse_feed(body: bytes) -> tuple[str | None, str | None, list[Episode]]:
    """Analyse un flux RSS 2.0. Renvoie (titre, site officiel, épisodes)."""
    head = body[:4096].lower()
    if b"<!doctype" in head or b"<!entity" in body.lower():
        raise PodcastError("Flux refusé : DOCTYPE ou entités XML non autorisés")
    try:
        root = ET.fromstring(body)
    except ET.ParseError:
        raise PodcastError("Flux RSS illisible") from None
    channel = root.find("channel")
    if root.tag != "rss" or channel is None:
        raise PodcastError("Ce n'est pas un flux RSS")
    title, link = _text(channel, "title"), _text(channel, "link")
    if link and urllib.parse.urlsplit(link).scheme not in ("http", "https"):
        link = None
    episodes: list[Episode] = []
    for item in channel.findall("item"):
        enc = item.find("enclosure")
        if enc is None:
            continue
        enc_url = (enc.get("url") or "").strip()
        if len(enc_url) > URL_MAX or urllib.parse.urlsplit(enc_url).scheme not in ("http", "https"):
            continue
        enc_type = (enc.get("type") or "")[:64] or None
        if enc_type and not enc_type.startswith(("audio/", "video/")):
            continue
        length = enc.get("length") or ""
        guid = _text(item, "guid") or enc_url
        episodes.append(Episode(
            guid=guid[:TEXT_MAX],
            title=_text(item, "title") or "(sans titre)",
            published_at=_published(_text(item, "pubDate")),
            duration_s=_duration(_text(item, f"{ITUNES}duration")),
            enclosure_url=enc_url,
            enclosure_type=enc_type,
            enclosure_length=int(length) if length.isdigit() and len(length) < 13 else None,
        ))
        if len(episodes) >= MAX_EPISODES:
            break
    return title, link, episodes


# --- Persistance ---------------------------------------------------------------------------

def add_feed(conn: sqlite3.Connection, owner_id: int, url: str, resolve: Resolver = _system_resolve) -> int:
    url = validate_feed_url(url, resolve)
    try:
        cur = conn.execute("INSERT INTO podcast_feed(owner_id, url) VALUES (?, ?)", (owner_id, url))
    except sqlite3.IntegrityError:
        raise PodcastError("Tu es déjà abonné à ce flux") from None
    conn.commit()
    return cur.lastrowid


def decide_feed(conn: sqlite3.Connection, feed_id: int, status: str, admin: str, attestation: str | None) -> bool:
    if status == "APPROVED" and not attestation:
        raise PodcastError("Une attestation est requise pour approuver un flux")
    n = conn.execute("UPDATE podcast_feed SET status=?, decided_by=?, attestation=?, "
                     "decided_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=?",
                     (status, admin, attestation, feed_id)).rowcount
    conn.commit()
    return n == 1


def refresh_feed(conn: sqlite3.Connection, feed_id: int, *, transport: Transport = _http_transport,
                 resolve: Resolver = _system_resolve, now: float | None = None,
                 min_interval_s: int = MIN_REFRESH_S, lock=None) -> dict:
    """Récupère le flux (hors verrou : jusqu'à 15 s de réseau) puis enregistre les nouveaux épisodes."""
    guard = lock or contextlib.nullcontext()
    now = time.time() if now is None else now
    with guard:
        row = conn.execute("SELECT url, status, etag, last_modified, last_fetched FROM podcast_feed WHERE id=?",
                           (feed_id,)).fetchone()
        if row is None:
            raise KeyError(feed_id)
        url, status, etag, last_modified, last_fetched = row
        if status != "APPROVED":
            raise PodcastRefused("Flux non approuvé : un admin doit d'abord le valider")
        if last_fetched and now - last_fetched < min_interval_s:
            raise PodcastRefused("Flux déjà récupéré récemment (une fois toutes les 15 minutes au plus)")
        conn.execute("UPDATE podcast_feed SET last_fetched=? WHERE id=?", (now, feed_id))
        conn.commit()
    resp = fetch_feed(url, etag, last_modified, transport, resolve)
    if resp.status == 304:
        return {"changed": False, "new_episodes": 0}
    title, link, episodes = parse_feed(resp.body)
    new = 0
    with guard:
        for e in episodes:
            cur = conn.execute(
                "INSERT OR IGNORE INTO podcast_episode(feed_id, guid, title, published_at, duration_s,"
                " enclosure_url, enclosure_type, enclosure_length) VALUES (?,?,?,?,?,?,?,?)",
                (feed_id, e.guid, e.title, e.published_at, e.duration_s, e.enclosure_url, e.enclosure_type,
                 e.enclosure_length))
            new += cur.rowcount
        conn.execute("UPDATE podcast_feed SET title=COALESCE(?, title), site_url=?, etag=?, last_modified=? WHERE id=?",
                     (title, link, (resp.headers.get("etag") or "")[:256] or None,
                      (resp.headers.get("last-modified") or "")[:64] or None, feed_id))
        conn.commit()
    return {"changed": True, "new_episodes": new, "episodes_in_feed": len(episodes)}

"""Client MusicBrainz minimal : recherche d'enregistrements et propositions de métadonnées.

Règles :
- désactivé par défaut (ROSE_MB_ENABLED=1 pour l'activer) : on envoie des titres et artistes à un service tiers ;
- 1 requête par seconde au plus (règle publique de l'API MusicBrainz) ;
- User-Agent d'application, contact facultatif via ROSE_MB_CONTACT (aucune donnée personnelle par défaut) ;
- les réponses sont des entrées non fiables : champs tronqués, seuls les identifiants au format UUID sont gardés ;
- un résultat n'est qu'une PROPOSITION ; rien n'est appliqué sans validation.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Callable

UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
ISRC = re.compile(r"^[A-Z]{2}[A-Z0-9]{3}\d{7}$")
BASE_URL = "https://musicbrainz.org/ws/2/"


def _lucene(text: str) -> str:
    return re.sub(r'([+\-&|!(){}\[\]^"~*?:\\/])', r"\\\1", text)[:200]


@dataclass
class Suggestion:
    recording_mbid: str
    title: str
    artist: str
    artist_mbid: str | None
    release_mbid: str | None
    album: str | None
    isrc: str | None
    duration_s: float | None
    score: float  # 0..1 : score MusicBrainz pondéré par l'écart de durée


class MusicBrainzClient:
    def __init__(self, fetch: Callable[[str, dict], bytes] | None = None, min_interval_s: float = 1.0):
        contact = os.environ.get("ROSE_MB_CONTACT", "").strip()
        self.user_agent = "RoseMusic/0.3" + (f" ( {contact} )" if contact else "")
        self.fetch = fetch or self._http
        self.min_interval_s = min_interval_s
        self._lock, self._last = threading.Lock(), 0.0

    def _http(self, url: str, headers: dict) -> bytes:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=15) as r:
            return r.read(2_000_000)

    def _get(self, path: str, params: dict) -> dict:
        with self._lock:  # limitation de débit globale
            wait = self.min_interval_s - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
        url = BASE_URL + path + "?" + urllib.parse.urlencode({**params, "fmt": "json"})
        return json.loads(self.fetch(url, {"User-Agent": self.user_agent, "Accept": "application/json"}))

    def search_recordings(self, title: str, artist: str | None, duration_s: float | None, limit: int = 5) -> list[Suggestion]:
        if not title or not title.strip():
            return []
        q = f'recording:"{_lucene(title)}"'
        if artist:
            q += f' AND artist:"{_lucene(artist)}"'
        data = self._get("recording", {"query": q, "limit": limit})
        out = []
        for rec in data.get("recordings", [])[:limit]:
            mbid = str(rec.get("id", ""))
            if not UUID.match(mbid):
                continue
            credit = (rec.get("artist-credit") or [{}])[0]
            art = credit.get("artist") or {}
            rel = (rec.get("releases") or [{}])[0]
            length = rec.get("length")
            dur = length / 1000 if isinstance(length, (int, float)) else None
            score = min(max(float(rec.get("score", 0)) / 100, 0.0), 1.0)
            if duration_s and dur:  # pénalité si la durée diffère (autre version, live, remix…)
                score *= max(0.0, 1 - abs(dur - duration_s) / 30)
            isrcs = [i for i in rec.get("isrcs", []) if isinstance(i, str) and ISRC.match(i)]
            out.append(Suggestion(
                recording_mbid=mbid, title=str(rec.get("title", ""))[:512],
                artist=str(credit.get("name") or art.get("name") or "")[:512],
                artist_mbid=art.get("id") if UUID.match(str(art.get("id", ""))) else None,
                release_mbid=rel.get("id") if UUID.match(str(rel.get("id", ""))) else None,
                album=str(rel.get("title"))[:512] if rel.get("title") else None,
                isrc=isrcs[0] if isrcs else None, duration_s=dur, score=round(score, 3)))
        return sorted(out, key=lambda s: s.score, reverse=True)

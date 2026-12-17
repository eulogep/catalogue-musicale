"""Replay-50 Lab : variantes, participants pseudonymes, écoute à l'aveugle, réécoutes volontaires, statistiques.

Plan intra-sujet : chaque participant entend toutes les variantes (ordre aléatoire propre à lui).
Statistiques implémentées sans dépendance : moyennes + IC bootstrap 95 %, proportions + IC de Wilson,
tests de permutation appariés (inversion de signe) avec correction de Holm. Les modèles à effets mixtes
et binomiaux négatifs sont au backlog (LSE-B15) : ils demandent statsmodels, non encore audité.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import secrets
import sqlite3
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from .db import now

AUDIO_MAGIC = [  # (préfixe ou test, mime, extension)
    (lambda b: b[:4] == b"RIFF" and b[8:12] == b"WAVE", "audio/wav", "wav"),
    (lambda b: b[:3] == b"ID3" or (len(b) > 1 and b[0] == 0xFF and (b[1] & 0xE0) == 0xE0), "audio/mpeg", "mp3"),
    (lambda b: b[:4] == b"fLaC", "audio/flac", "flac"),
    (lambda b: b[:4] == b"OggS", "audio/ogg", "ogg"),
    (lambda b: b[4:8] == b"ftyp", "audio/mp4", "m4a"),
]
MIN_PARTICIPANTS_FOR_TESTS = 10
DEFAULT_CONSENT = (
    "Vous participez à une étude sur l'écoute de chansons originales. Vous écouterez plusieurs versions "
    "d'un même morceau sans savoir laquelle est laquelle, puis vous pourrez les réécouter librement pendant "
    "la période indiquée. Nous enregistrons uniquement : un pseudonyme, vos notes, vos écoutes (date, "
    "réécoute volontaire ou non, saut) et ce dont vous vous souvenez du refrain. Aucun nom, e-mail ni "
    "adresse IP n'est conservé. Vous pouvez retirer votre participation à tout moment : vos données sont "
    "alors supprimées."
)


class LabError(ValueError):
    pass


def sniff_audio(data: bytes) -> tuple[str, str]:
    for test, mime, ext in AUDIO_MAGIC:
        if test(data[:16]):
            return mime, ext
    raise LabError("format audio non reconnu (wav, mp3, flac, ogg, m4a acceptés)")


def create_experiment(con: sqlite3.Connection, name: str, description: str = "", varied=None,
                      window_days: int = 14, consent_text: str | None = None) -> int:
    cur = con.execute("INSERT INTO experiment(name, description, varied_dimensions, window_days, consent_text, created_at)"
                      " VALUES (?,?,?,?,?,?)", (name, description, json.dumps(varied or []), window_days,
                                               consent_text or DEFAULT_CONSENT, now()))
    con.commit()
    return cur.lastrowid


def add_variant(con, exp_id: int, label: str, name: str, rights_status: str, rights_note: str,
                metadata: dict | None = None) -> int:
    if not rights_note.strip():
        raise LabError("attestation de droits obligatoire (rights_note)")
    cur = con.execute("INSERT INTO variant(experiment_id, label, name, metadata_json, rights_status, rights_note)"
                      " VALUES (?,?,?,?,?,?)", (exp_id, label, name, json.dumps(metadata or {}), rights_status, rights_note))
    con.commit()
    return cur.lastrowid


def attach_audio(con, variant_id: int, data: bytes, store: Path, max_bytes: int) -> dict:
    if len(data) > max_bytes:
        raise LabError(f"fichier trop gros (> {max_bytes // 1_000_000} Mo)")
    mime, ext = sniff_audio(data)
    digest = hashlib.sha256(data).hexdigest()
    store.mkdir(parents=True, exist_ok=True)
    path = store / f"{digest}.{ext}"
    if not path.exists():
        path.write_bytes(data)
    con.execute("UPDATE variant SET audio_sha256=?, audio_path=?, audio_mime=?, audio_bytes=? WHERE id=?",
                (digest, str(path), mime, len(data), variant_id))
    con.commit()
    return {"sha256": digest, "mime": mime, "bytes": len(data)}


def open_experiment(con, exp_id: int) -> None:
    vs = con.execute("SELECT label, audio_path FROM variant WHERE experiment_id=?", (exp_id,)).fetchall()
    if len(vs) < 2:
        raise LabError("au moins 2 variantes sont nécessaires")
    missing = [v["label"] for v in vs if not v["audio_path"]]
    if missing:
        raise LabError(f"audio manquant pour : {', '.join(missing)}")
    con.execute("UPDATE experiment SET status='open' WHERE id=?", (exp_id,))
    con.commit()


def add_participant(con, exp_id: int, pseudonym: str, language: str = "und") -> str:
    if "@" in pseudonym or any(ch.isdigit() for ch in pseudonym) and len(pseudonym) >= 9:
        raise LabError("le pseudonyme ne doit pas être un e-mail ni un numéro")
    variants = [r["id"] for r in con.execute("SELECT id FROM variant WHERE experiment_id=? ORDER BY label", (exp_id,))]
    order = variants[:]
    random.Random(secrets.randbits(64)).shuffle(order)
    token = secrets.token_urlsafe(24)
    con.execute("INSERT INTO participant(experiment_id, pseudonym, token_sha256, language, order_json, created_at)"
                " VALUES (?,?,?,?,?,?)", (exp_id, pseudonym, _h(token), language, json.dumps(order), now()))
    con.commit()
    return token


def _h(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def participant_by_token(con, token: str):
    p = con.execute("SELECT * FROM participant WHERE token_sha256=?", (_h(token),)).fetchone()
    if p is None:
        raise LabError("lien de participation invalide")
    return p


def set_consent(con, p, accepted: bool) -> None:
    con.execute("UPDATE participant SET consent_status=?, consent_at=? WHERE id=?",
                ("accepted" if accepted else "refused", now(), p["id"]))
    con.commit()


def withdraw(con, p) -> None:
    """Retrait : suppression des écoutes et notes, le participant reste marqué « withdrawn » sans données."""
    con.execute("DELETE FROM play_event WHERE participant_id=?", (p["id"],))
    con.execute("DELETE FROM human_rating WHERE participant_id=?", (p["id"],))
    con.execute("UPDATE participant SET consent_status='withdrawn', language='und' WHERE id=?", (p["id"],))
    con.commit()


def _require_consent(p):
    if p["consent_status"] != "accepted":
        raise LabError("consentement requis avant toute écoute ou réponse")


def slot_variant(p, slot: int) -> int:
    order = json.loads(p["order_json"])
    if not 1 <= slot <= len(order):
        raise LabError("morceau inconnu")
    return order[slot - 1]


def record_play(con, p, slot: int, completed: bool, skipped: bool, position_s: float | None, at: str | None = None) -> bool:
    """Une écoute est volontaire si le participant avait déjà fini l'exposition initiale (toutes notées en phase « first »)."""
    _require_consent(p)
    vid = slot_variant(p, slot)
    exp = con.execute("SELECT status FROM experiment WHERE id=?", (p["experiment_id"],)).fetchone()
    if exp["status"] != "open":
        raise LabError("expérience fermée")
    voluntary = p["exposure_at"] is not None
    con.execute("INSERT INTO play_event(participant_id, variant_id, at, voluntary, completed, skipped, position_s)"
                " VALUES (?,?,?,?,?,?,?)", (p["id"], vid, at or now(), int(voluntary), int(completed), int(skipped), position_s))
    con.commit()
    return voluntary


RATING_FIELDS = ("preference_rating", "emotional_rating", "danceability_rating", "groove_rating",
                 "intelligibility_rating", "originality_rating", "replay_intent")


def record_rating(con, p, slot: int, phase: str, values: dict) -> None:
    _require_consent(p)
    vid = slot_variant(p, slot)
    clean = {k: values.get(k) for k in RATING_FIELDS}
    for k, v in clean.items():
        if v is not None and not (isinstance(v, int) and 1 <= v <= 7):
            raise LabError(f"{k} doit être un entier de 1 à 7")
    recall = (values.get("hook_recall") or "")[:280] or None
    con.execute(f"INSERT OR REPLACE INTO human_rating(participant_id, variant_id, phase, at, {', '.join(RATING_FIELDS)}, hook_recall)"
                f" VALUES (?,?,?,?,{','.join('?' * len(RATING_FIELDS))},?)",
                (p["id"], vid, phase, now(), *clean.values(), recall))
    if phase == "first" and p["exposure_at"] is None:
        n = con.execute("SELECT COUNT(*) FROM human_rating WHERE participant_id=? AND phase='first'", (p["id"],)).fetchone()[0]
        if n >= len(json.loads(p["order_json"])):
            con.execute("UPDATE participant SET exposure_at=? WHERE id=?", (now(), p["id"]))
    con.commit()


# ---------- statistiques ----------

def bootstrap_ci(xs: list[float], n_boot: int = 2000, seed: int = 0, alpha: float = 0.05) -> tuple[float, float] | None:
    if len(xs) < 2:
        return None
    rng = random.Random(seed)
    means = sorted(sum(rng.choice(xs) for _ in xs) / len(xs) for _ in range(n_boot))
    return round(means[int(alpha / 2 * n_boot)], 4), round(means[int((1 - alpha / 2) * n_boot) - 1], 4)


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float] | None:
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(c - h, 4), round(c + h, 4)


def paired_permutation(diffs: list[float], n_perm: int = 5000, seed: int = 0) -> float:
    """p-valeur bilatérale du test de permutation par inversion de signe (moyenne des différences appariées)."""
    if not diffs:
        return 1.0
    obs = abs(sum(diffs) / len(diffs))
    rng = random.Random(seed)
    hits = sum(abs(sum(d if rng.random() < 0.5 else -d for d in diffs) / len(diffs)) >= obs - 1e-12 for _ in range(n_perm))
    return (hits + 1) / (n_perm + 1)


def holm(pvals: dict) -> dict:
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m, out, running = len(items), {}, 0.0
    for i, (k, p) in enumerate(items):
        running = max(running, min(1.0, (m - i) * p))
        out[k] = round(running, 4)
    return out


def results(con, exp_id: int) -> dict:
    exp = con.execute("SELECT * FROM experiment WHERE id=?", (exp_id,)).fetchone()
    if exp is None:
        raise LabError("expérience inconnue")
    variants = con.execute("SELECT id, label, name FROM variant WHERE experiment_id=? ORDER BY label", (exp_id,)).fetchall()
    parts = con.execute("SELECT id, exposure_at FROM participant WHERE experiment_id=? AND consent_status='accepted'"
                        " AND exposure_at IS NOT NULL", (exp_id,)).fetchall()
    exposed = {p["id"]: p["exposure_at"] for p in parts}
    window = exp["window_days"]
    replays: dict[int, dict[int, int]] = defaultdict(lambda: defaultdict(int))
    days: dict[int, dict[int, set]] = defaultdict(lambda: defaultdict(set))
    skips: dict[int, list[int]] = defaultdict(lambda: [0, 0])
    for e in con.execute("SELECT pe.* FROM play_event pe JOIN participant p ON p.id=pe.participant_id WHERE p.experiment_id=?", (exp_id,)):
        if e["participant_id"] not in exposed:
            continue
        skips[e["variant_id"]][1] += 1
        skips[e["variant_id"]][0] += e["skipped"]
        if not e["voluntary"]:
            continue
        t0 = datetime.fromisoformat(exposed[e["participant_id"]])
        t = datetime.fromisoformat(e["at"])
        if (t - t0).total_seconds() > window * 86400:
            continue  # hors fenêtre d'observation T
        replays[e["variant_id"]][e["participant_id"]] += 1
        days[e["variant_id"]][e["participant_id"]].add(t.date())
    ratings = defaultdict(lambda: defaultdict(list))
    for r in con.execute("SELECT hr.* FROM human_rating hr JOIN participant p ON p.id=hr.participant_id WHERE p.experiment_id=?", (exp_id,)):
        if r["participant_id"] not in exposed:
            continue
        for k in RATING_FIELDS:
            if r[k] is not None:
                ratings[(r["variant_id"], r["phase"])][k].append(r[k])
        if r["hook_recall_correct"] is not None:
            ratings[(r["variant_id"], r["phase"])]["hook_recall_correct"].append(r["hook_recall_correct"])
    pids = sorted(exposed)
    per_variant = []
    for v in variants:
        counts = [replays[v["id"]][pid] for pid in pids]
        k_any = sum(c > 0 for c in counts)
        dd = [len(days[v["id"]][pid]) for pid in pids]
        row = {"label": v["label"], "name": v["name"], "n_exposed": len(pids),
               "replays_per_listener": round(sum(counts) / len(pids), 4) if pids else None,
               "replays_ci95_bootstrap": bootstrap_ci([float(c) for c in counts]),
               "share_replayed_at_least_once": round(k_any / len(pids), 4) if pids else None,
               "share_ci95_wilson": wilson(k_any, len(pids)),
               "distinct_days_mean": round(sum(dd) / len(pids), 4) if pids else None,
               "skip_rate": round(skips[v["id"]][0] / skips[v["id"]][1], 4) if skips[v["id"]][1] else None,
               "human": {}}
        for phase in ("first", "delayed"):
            row["human"][phase] = {k: {"mean": round(sum(x) / len(x), 3), "n": len(x)} for k, x in ratings[(v["id"], phase)].items() if x}
        per_variant.append(row)
    comparisons = {}
    if len(pids) >= MIN_PARTICIPANTS_FOR_TESTS:
        raw = {}
        for i, a in enumerate(variants):
            for b in variants[i + 1:]:
                diffs = [replays[a["id"]][pid] - replays[b["id"]][pid] for pid in pids]
                raw[f"{a['label']}-{b['label']}"] = paired_permutation([float(d) for d in diffs])
        adj = holm(raw)
        comparisons = {k: {"p_raw": round(raw[k], 4), "p_holm": adj[k]} for k in raw}
    return {"experiment": {"id": exp["id"], "name": exp["name"], "status": exp["status"], "window_days": window},
            "n_participants_exposed": len(pids), "variants": per_variant,
            "pairwise_replay_tests": comparisons or f"non calculé : moins de {MIN_PARTICIPANTS_FOR_TESTS} participants exposés",
            "notes": ["Les labels A–E ne sont jamais montrés aux participants.",
                      "Une différence non significative après correction de Holm ne permet pas de conclure.",
                      "Aucun résultat ici ne prédit un succès commercial."]}

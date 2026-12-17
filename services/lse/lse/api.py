"""API et pages web du prototype Love Song Engine — Music Intelligence Studio.

Sécurité :
- écoute sur 127.0.0.1 par défaut (voir README) ;
- endpoints d'administration (créateur, labo) : jeton LSE_ADMIN_TOKEN dans l'en-tête X-LSE-Admin ;
  sans jeton configuré, seules les requêtes venant de la machine locale sont admises ;
- participants : lien personnel à jeton aléatoire (seul son SHA-256 est stocké), consentement obligatoire ;
- aucun appel réseau sortant : aucune donnée n'est envoyée à un fournisseur tiers.
"""
from __future__ import annotations

import hmac
import json
import os
import threading
import uuid
from dataclasses import asdict
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse
from pydantic import BaseModel, Field

from . import ANALYSIS_VERSION
from . import replay as rp
from .blueprint import Brief, manual_export, plan
from .corpus import load_corpus
from .db import connect, now
from .generator import generate_candidates
from .lexical import associations, specificity
from .pages import CREATOR_HTML, INDEX_HTML, LAB_HTML, PARTICIPANT_HTML
from .similarity import SimilarityIndex
from .themes import list_themes

EXPERIMENT_001 = [
    ("A", "Emotional Pop"), ("B", "Late Night R&B"), ("C", "Global Dance Pop"), ("D", "Dream Pop"), ("E", "Euphoric Pop"),
]


class BriefIn(BaseModel):
    language: str = Field("fr", max_length=8)
    secondary_language: str | None = Field(None, max_length=8)
    theme: str = Field("déclaration", max_length=80)
    emotion: str = Field("tendresse", max_length=80)
    audience: str = Field("grand public", max_length=80)
    genre: str = Field("pop", max_length=40)
    subgenre: str = Field("", max_length=40)
    tempo: int = Field(100, ge=30, le=260)
    key: str = Field("C major", max_length=20)
    time_signature: str = Field("4/4", max_length=8)
    energy: float = Field(0.6, ge=0, le=1)
    danceability: float = Field(0.5, ge=0, le=1)
    vocal_type: str = Field("voix solo", max_length=60)
    length_s: int = Field(200, ge=30, le=900)
    structure: str | list[str] = "pop"
    rhyme_density: float = Field(0.7, ge=0, le=1)
    repetition_level: float = Field(0.5, ge=0, le=1)
    creativity_level: float = Field(0.5, ge=0, le=1)
    hook: str = Field("", max_length=120)
    story: str = Field("", max_length=1200)
    theme_id: str = Field("", max_length=40)
    tags: list[str] = Field(default_factory=list, max_length=30)


class GenerateIn(BaseModel):
    brief: BriefIn = BriefIn()
    n: int = Field(5, ge=1, le=10)
    seed: int = Field(1, ge=0, le=2**31)


class EditIn(BaseModel):
    lyrics: str = Field(max_length=8000)


class TextIn(BaseModel):
    text: str = Field(max_length=8000)


class ExperimentIn(BaseModel):
    name: str = Field(max_length=120)
    description: str = Field("", max_length=2000)
    varied_dimensions: list[str] = []
    window_days: int = Field(14, ge=1, le=60)


class VariantIn(BaseModel):
    label: str = Field(pattern=r"^[A-J]$")
    name: str = Field(max_length=80)
    rights_status: str = Field(pattern=r"^(own_work|licensed|generated_terms_checked)$")
    rights_note: str = Field(min_length=3, max_length=500)
    metadata: dict = {}


class ParticipantIn(BaseModel):
    pseudonym: str = Field(min_length=2, max_length=40, pattern=r"^[\w\- ]+$")
    language: str = Field("und", max_length=8)


class ConsentIn(BaseModel):
    accepted: bool


class PlayIn(BaseModel):
    slot: int = Field(ge=1, le=10)
    completed: bool = False
    skipped: bool = False
    position_s: float | None = Field(None, ge=0, le=7200)


class RatingIn(BaseModel):
    slot: int = Field(ge=1, le=10)
    phase: str = Field("first", pattern=r"^(first|delayed)$")
    preference_rating: int | None = None
    emotional_rating: int | None = None
    danceability_rating: int | None = None
    groove_rating: int | None = None
    intelligibility_rating: int | None = None
    originality_rating: int | None = None
    replay_intent: int | None = None
    hook_recall: str | None = Field(None, max_length=280)


def create_app(db_path: str | None = None, data_dir: str | None = None) -> FastAPI:
    data = Path(data_dir or os.environ.get("LSE_DATA", "./lse-data"))
    data.mkdir(parents=True, exist_ok=True)
    con = connect(db_path or str(data / "lse.sqlite"))
    lock = threading.Lock()
    max_audio = int(float(os.environ.get("LSE_MAX_AUDIO_MB", "60")) * 1_000_000)
    admin_token = os.environ.get("LSE_ADMIN_TOKEN", "")
    corpus = load_corpus(os.environ.get("LSE_CORPUS"))
    data_dir_audio = data / "audio"
    app = FastAPI(title="Love Song Engine — Music Intelligence Studio", version=ANALYSIS_VERSION)
    app.state.con = con

    def admin(request: Request, x_lse_admin: str | None = Header(default=None)):
        if admin_token:
            if not x_lse_admin or not hmac.compare_digest(x_lse_admin, admin_token):
                raise HTTPException(401, "jeton administrateur requis (en-tête X-LSE-Admin)")
            return
        host = request.client.host if request.client else ""
        if host not in ("127.0.0.1", "::1", "localhost"):
            raise HTTPException(401, "sans LSE_ADMIN_TOKEN, l'administration n'est ouverte qu'en local")

    def lab_err(fn, *a, **k):
        try:
            with lock:
                return fn(*a, **k)
        except rp.LabError as e:
            raise HTTPException(400, str(e))

    def ref_index() -> SimilarityIndex:
        idx = SimilarityIndex()
        ref = os.environ.get("LSE_REFERENCE_DIR")  # textes dont l'utilisateur a les droits (ses œuvres)
        if ref and Path(ref).is_dir():
            for p in sorted(Path(ref).glob("*.txt"))[:5000]:
                idx.add(f"ref:{p.name}", p.read_text(encoding="utf-8", errors="replace")[:20000])
        for r in con.execute("SELECT candidate_id, batch_id, COALESCE(human_lyrics, lyrics) AS t FROM generation ORDER BY id DESC LIMIT 2000"):
            idx.add(f"gen:{r['batch_id']}:{r['candidate_id']}", r["t"])
        return idx

    @app.get("/health")
    def health():
        return {"status": "ok", "version": ANALYSIS_VERSION}

    @app.get("/", response_class=HTMLResponse)
    def index():
        return INDEX_HTML

    @app.get("/creator", response_class=HTMLResponse)
    def creator_page():
        return CREATOR_HTML

    @app.get("/lab", response_class=HTMLResponse)
    def lab_page():
        return LAB_HTML

    @app.get("/api/themes")
    def themes(language: str = "fr"):
        return list_themes(language)

    # ---------- Lyric intelligence ----------
    @app.get("/api/corpus/summary", dependencies=[Depends(admin)])
    def corpus_summary():
        return corpus.summary()

    @app.get("/api/lexicon/specificity", dependencies=[Depends(admin)])
    def lex_spec(language: str = "fr", top: int = 30):
        r = [d for d in corpus.docs if d.language == language and corpus.meta[d.doc_id]["is_love"]]
        b = [d for d in corpus.docs if d.language == language and not corpus.meta[d.doc_id]["is_love"]]
        return {"language": language, "n_love": len(r), "n_control": len(b), "corpus": corpus.provenance,
                "rows": specificity(r, b)[: max(1, min(top, 200))]}

    @app.get("/api/lexicon/associations", dependencies=[Depends(admin)])
    def lex_assoc(language: str = "fr", top: int = 30):
        docs = [d for d in corpus.docs if d.language == language and corpus.meta[d.doc_id]["is_love"]]
        return {"language": language, "corpus": corpus.provenance, "rows": associations(docs)[: max(1, min(top, 200))]}

    # ---------- Song Creator ----------
    @app.post("/api/generate", dependencies=[Depends(admin)])
    def generate(body: GenerateIn):
        brief = Brief(**body.brief.model_dump())
        out = generate_candidates(brief, n=body.n, base_seed=body.seed, index=ref_index())
        batch = uuid.uuid4().hex[:12]
        with lock:
            for c in out["candidates"]:
                con.execute("INSERT INTO generation(created_at, batch_id, candidate_id, backend, analysis_version, seed, brief_json,"
                            " blueprint_json, lyrics, scores_json, refusals_json) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                            (now(), batch, c["candidate_id"], out["backend"], out["analysis_version"], c["seed"],
                             json.dumps(asdict(brief), ensure_ascii=False), json.dumps(out["blueprint"], ensure_ascii=False),
                             c["lyrics"], json.dumps(c["scores"], ensure_ascii=False), json.dumps(c["refusals"], ensure_ascii=False)))
            con.commit()
        out["batch_id"] = batch
        return out

    def _gen(batch: str, cand: str):
        r = con.execute("SELECT * FROM generation WHERE batch_id=? AND candidate_id=?", (batch, cand)).fetchone()
        if r is None:
            raise HTTPException(404, "génération inconnue")
        return r

    @app.post("/api/generations/{batch}/{cand}/edit", dependencies=[Depends(admin)])
    def edit(batch: str, cand: str, body: EditIn):
        _gen(batch, cand)
        with lock:
            con.execute("UPDATE generation SET human_lyrics=?, human_edited_at=? WHERE batch_id=? AND candidate_id=?",
                        (body.lyrics, now(), batch, cand))
            con.commit()
        return {"ok": True}

    @app.get("/api/generations/{batch}/{cand}/export", dependencies=[Depends(admin)])
    def export(batch: str, cand: str, format: str = "md"):
        r = _gen(batch, cand)
        brief = Brief(**json.loads(r["brief_json"]))
        lyrics = r["human_lyrics"] or r["lyrics"]
        if format == "json":
            return {"batch_id": batch, "candidate_id": cand, "backend": r["backend"], "analysis_version": r["analysis_version"],
                    "seed": r["seed"], "brief": asdict(brief), "blueprint": json.loads(r["blueprint_json"]), "lyrics": lyrics,
                    "human_edited": r["human_lyrics"] is not None, "scores": json.loads(r["scores_json"]),
                    "refusals": json.loads(r["refusals_json"])}
        return PlainTextResponse(manual_export(plan(brief), lyrics), media_type="text/markdown; charset=utf-8")

    @app.post("/api/similarity", dependencies=[Depends(admin)])
    def similarity(body: TextIn):
        return ref_index().check(body.text)

    # ---------- Replay-50 Lab (administration) ----------
    @app.post("/api/experiments", dependencies=[Depends(admin)])
    def new_experiment(body: ExperimentIn):
        return {"id": lab_err(rp.create_experiment, con, body.name, body.description, body.varied_dimensions, body.window_days)}

    @app.post("/api/experiments/template/001", dependencies=[Depends(admin)])
    def experiment_001():
        def mk():
            eid = rp.create_experiment(con, "Replay-50 Experiment 001 — Global Romantic Pop",
                                       "Cinq versions originales d'une même chanson ; thème et récit constants.",
                                       ["hook", "groove", "melody", "arrangement", "structure"], 14)
            return eid
        eid = lab_err(mk)
        return {"id": eid, "variants_to_add": [{"label": l, "name": n} for l, n in EXPERIMENT_001]}

    @app.get("/api/experiments", dependencies=[Depends(admin)])
    def list_experiments():
        return [dict(r) for r in con.execute("SELECT id, name, status, window_days, created_at FROM experiment ORDER BY id DESC")]

    @app.post("/api/experiments/{eid}/variants", dependencies=[Depends(admin)])
    def new_variant(eid: int, body: VariantIn):
        return {"id": lab_err(rp.add_variant, con, eid, body.label, body.name, body.rights_status, body.rights_note, body.metadata)}

    @app.put("/api/experiments/{eid}/variants/{label}/audio", dependencies=[Depends(admin)])
    async def upload_audio(eid: int, label: str, request: Request):
        cl = int(request.headers.get("content-length") or 0)
        if cl > max_audio:
            raise HTTPException(413, "fichier trop gros")
        data = bytearray()
        async for chunk in request.stream():
            data += chunk
            if len(data) > max_audio:
                raise HTTPException(413, "fichier trop gros")
        v = con.execute("SELECT id FROM variant WHERE experiment_id=? AND label=?", (eid, label)).fetchone()
        if v is None:
            raise HTTPException(404, "variante inconnue")
        return lab_err(rp.attach_audio, con, v["id"], bytes(data), data_dir_audio, max_audio)

    @app.post("/api/experiments/{eid}/open", dependencies=[Depends(admin)])
    def open_exp(eid: int):
        lab_err(rp.open_experiment, con, eid)
        return {"ok": True}

    @app.post("/api/experiments/{eid}/close", dependencies=[Depends(admin)])
    def close_exp(eid: int):
        with lock:
            con.execute("UPDATE experiment SET status='closed' WHERE id=?", (eid,))
            con.commit()
        return {"ok": True}

    @app.post("/api/experiments/{eid}/participants", dependencies=[Depends(admin)])
    def new_participant(eid: int, body: ParticipantIn):
        token = lab_err(rp.add_participant, con, eid, body.pseudonym, body.language)
        return {"link": f"/p/{token}", "note": "lien personnel : à transmettre au participant, non récupérable ensuite"}

    @app.get("/api/experiments/{eid}/results", dependencies=[Depends(admin)])
    def exp_results(eid: int):
        return lab_err(rp.results, con, eid)

    @app.post("/api/experiments/{eid}/recall/{rating_id}", dependencies=[Depends(admin)])
    def code_recall(eid: int, rating_id: int, correct: bool):
        with lock:
            con.execute("UPDATE human_rating SET hook_recall_correct=? WHERE id=?", (int(correct), rating_id))
            con.commit()
        return {"ok": True}

    # ---------- Replay-50 Lab (participants) ----------
    def part(token: str):
        try:
            return rp.participant_by_token(con, token)
        except rp.LabError:
            raise HTTPException(404, "lien invalide")

    @app.get("/p/{token}", response_class=HTMLResponse)
    def participant_page(token: str):
        part(token)
        return PARTICIPANT_HTML

    @app.get("/p/{token}/state")
    def participant_state(token: str):
        p = part(token)
        exp = con.execute("SELECT name, consent_text, status, window_days FROM experiment WHERE id=?", (p["experiment_id"],)).fetchone()
        n = len(json.loads(p["order_json"]))
        rated = {r["variant_id"] for r in con.execute("SELECT variant_id FROM human_rating WHERE participant_id=? AND phase='first'", (p["id"],))}
        order = json.loads(p["order_json"])
        return {"experiment": exp["name"], "status": exp["status"], "consent_text": exp["consent_text"],
                "consent_status": p["consent_status"], "tracks": n, "exposure_done": p["exposure_at"] is not None,
                "rated_first": [i + 1 for i, vid in enumerate(order) if vid in rated], "window_days": exp["window_days"]}

    @app.post("/p/{token}/consent")
    def consent(token: str, body: ConsentIn):
        lab_err(rp.set_consent, con, part(token), body.accepted)
        return {"ok": True}

    @app.post("/p/{token}/withdraw")
    def withdraw(token: str):
        lab_err(rp.withdraw, con, part(token))
        return {"ok": True, "message": "vos écoutes et réponses ont été supprimées"}

    @app.get("/p/{token}/audio/{slot}")
    def audio(token: str, slot: int):
        p = part(token)
        if p["consent_status"] != "accepted":
            raise HTTPException(403, "consentement requis")
        vid = lab_err(rp.slot_variant, p, slot)
        v = con.execute("SELECT audio_path, audio_mime FROM variant WHERE id=?", (vid,)).fetchone()
        if not v["audio_path"]:
            raise HTTPException(404, "audio absent")
        # nom neutre : ne révèle ni le label ni le nom de la variante
        return FileResponse(v["audio_path"], media_type=v["audio_mime"], filename=f"morceau-{slot}{Path(v['audio_path']).suffix}",
                            headers={"Cache-Control": "no-store"})

    @app.post("/p/{token}/play")
    def play(token: str, body: PlayIn):
        voluntary = lab_err(rp.record_play, con, part(token), body.slot, body.completed, body.skipped, body.position_s)
        return {"ok": True, "voluntary": voluntary}

    @app.post("/p/{token}/rating")
    def rating(token: str, body: RatingIn):
        vals = body.model_dump()
        lab_err(rp.record_rating, con, part(token), vals.pop("slot"), vals.pop("phase"), vals)
        return {"ok": True}

    return app

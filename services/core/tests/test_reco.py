"""Recommandations déterministes : raisons lisibles, isolation entre utilisateurs, évaluation reproductible."""
import sys
from pathlib import Path

from rose_core import db as dbmod, history, reco

from conftest import bearer, new_user

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
from gen_synthetic_history import generate  # noqa: E402

T0 = 1_765_000_000


def listen(at, artist, title):
    return {"listened_at": at, "track_metadata": {"artist_name": artist, "track_name": title}}


def sessions(*groups, start=T0):
    """Chaque groupe = une session (3 min entre titres, 5 h entre sessions)."""
    out, at = [], start
    for group in groups:
        for artist, title in group:
            out.append(listen(at, artist, title))
            at += 180
        at += 5 * 3600
    return out


A, B, C, D = ("Rose", "Aube"), ("Rose", "Brume"), ("Lune", "Cendre"), ("Lune", "Dune")


def test_cooccurrence_explains_and_popularity_ranks(tmp_path):
    conn = dbmod.connect(tmp_path / "r.db")
    conn.execute("INSERT INTO app_user(username, password_hash, role) VALUES ('u','-','member')")
    history.ingest(conn, 1, {"listen_type": "import",
                             "payload": sessions([A, B], [A, B], [C, D], [C, C], [A])})
    model = reco.Model(reco._events(conn, 1), {}, T0 + 30 * 3600)
    co = reco.recommend(model, 5, "cooccurrence")
    assert co[0].title == "Brume" and "Aube" in co[0].reason  # dernière écoute = Aube → Brume
    assert "Dune" in {r.title for r in co}  # liée à Cendre, écoutée plus tôt : rang inférieur
    pop = reco.recommend(model, 4, "popularity")
    assert {r.title for r in pop[:2]} == {"Aube", "Cendre"}  # 3 écoutes chacun, devant Brume (2) et Dune (1)
    assert pop[-1].title == "Dune"
    assert reco.recommend(model, 4, "random") == reco.recommend(model, 4, "random")  # graine fixe
    excluded = reco.recommend(model, 4, "popularity", exclude={reco._key(*A)})
    assert "Aube" not in [r.title for r in excluded]


def test_api_isolation_rediscovery_and_validation(app_env):
    client, *_ = app_env
    alice, bob = new_user(client, "alice"), new_user(client, "bob")
    lb = {}
    for name, tok in (("alice", alice), ("bob", bob)):
        lb[name] = client.post("/me/listen-token", headers=bearer(tok)).json()["token"]
    def submit(name, payload):
        r = client.post("/listenbrainz/1/submit-listens", json={"listen_type": "import", "payload": payload},
                        headers={"Authorization": f"Token {lb[name]}"})
        assert r.status_code == 200, r.text
    submit("alice", sessions([A, B], [A, B]))
    submit("bob", sessions(*[[C, D]] * 10))
    recs = client.get("/recommendations?strategy=hybrid&exclude_recent_h=0", headers=bearer(alice)).json()
    titles = {r["title"] for r in recs}
    assert titles == {"Aube", "Brume"}  # l'historique de Bob n'influence jamais Alice
    assert client.get("/recommendations?strategy=magic", headers=bearer(alice)).status_code == 400
    assert client.get("/recommendations", headers=bearer(alice)).status_code == 200
    ev = client.get("/recommendations/evaluation", headers=bearer(alice)).json()
    assert "error" in ev  # trop peu de sessions pour une mesure honnête


def test_rediscovery_from_library(tmp_path):
    conn = dbmod.connect(tmp_path / "r.db")
    conn.execute("INSERT INTO app_user(username, password_hash, role) VALUES ('u','-','member')")
    history.ingest(conn, 1, {"listen_type": "import", "payload": sessions([A, B])})
    library = {reco._key("Rose", "Crépuscule"): (42, "Rose", "Crépuscule"),
               reco._key("Autre", "Inconnu"): (43, "Autre", "Inconnu")}
    model = reco.Model(reco._events(conn, 1), library, T0 + 3600)
    recs = {r.title: r for r in reco.recommend(model, 10, "hybrid")}
    assert recs["Crépuscule"].audio_file_id == 42 and "jamais écouté" in recs["Crépuscule"].reason
    assert "Inconnu" not in recs  # artiste jamais écouté : pas de recommandation gratuite


def test_evaluation_on_synthetic_history_beats_random(tmp_path):
    conn = dbmod.connect(tmp_path / "r.db")
    conn.execute("INSERT INTO app_user(username, password_hash, role) VALUES ('u','-','member')")
    listens = generate(seed=1, sessions=120)
    for i in range(0, len(listens), 1000):
        history.ingest(conn, 1, {"listen_type": "import", "payload": listens[i:i + 1000]})
    first = reco.evaluate(conn, 1, k=10)
    assert first == reco.evaluate(conn, 1, k=10)  # reproductible
    res = first["results"]
    assert first["test_sessions"] == 20 and set(res) == set(reco.STRATEGIES)
    assert res["popularity"]["ndcg"] > res["random"]["ndcg"]
    assert all(0 <= m <= 1 for r in res.values() for m in r.values())

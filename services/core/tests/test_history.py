import time

from conftest import bearer, make_audio, new_user


def lb(token):
    return {"Authorization": f"Token {token}"}


def listen(title, artist="Rose Tests", at=None, album=None, mbid=None):
    info = {"submission_client": "Navidrome", "duration_ms": 180000}
    if mbid:
        info["recording_mbid"] = mbid
    return {"listened_at": at or int(time.time()) - 60,
            "track_metadata": {"artist_name": artist, "track_name": title, "release_name": album, "additional_info": info}}


def test_listenbrainz_flow_and_stats(app_env):
    client, inbox, *_ = app_env
    s = new_user(client, "alice")
    lt = client.post("/me/listen-token", headers=bearer(s)).json()["token"]
    v = client.get("/listenbrainz/1/validate-token", headers=lb(lt)).json()
    assert v["valid"] is True and v["user_name"] == "alice"
    assert client.get("/listenbrainz/1/validate-token", headers=lb("faux")).json()["valid"] is False
    make_audio(inbox / "a.flac", title="Rose Test")
    client.post("/imports", json={"path": "a.flac", "license_code": "CC0-1.0", "can_stream": True}, headers=bearer(s))
    now = int(time.time())
    payload = {"listen_type": "import", "payload": [listen("Rose Test", at=now - 100), listen("Rose Test", at=now - 50),
                                                     listen("Autre", artist="Quelqu'un", at=now - 10)]}
    assert client.post("/listenbrainz/1/submit-listens", json=payload, headers=lb(lt)).status_code == 200
    assert client.post("/listenbrainz/1/submit-listens", json=payload, headers=lb(lt)).status_code == 200  # renvoi idempotent
    assert client.post("/listenbrainz/1/submit-listens", json={"listen_type": "playing_now", "payload": [listen("X")]},
                       headers=lb(lt)).status_code == 200
    h = client.get("/history", headers=bearer(s)).json()
    assert [e["title"] for e in h] == ["Autre", "Rose Test", "Rose Test"]
    assert h[1]["audio_file_id"] is not None and h[0]["audio_file_id"] is None  # rattachement à la bibliothèque
    st = client.get("/stats?days=7", headers=bearer(s)).json()
    assert st["listens"] == 3 and st["top_artists"][0] == {"artist": "Rose Tests", "listens": 2}
    assert st["listening_minutes"] == 9.0


def test_invalid_listens_rejected(app_env):
    client, *_ = app_env
    lt = client.post("/me/listen-token", headers=bearer(new_user(client, "bob"))).json()["token"]
    bad = [{"listen_type": "single"}, {"listen_type": "single", "payload": [{"listened_at": 1}]},
           {"listen_type": "single", "payload": [listen("X", at=int(time.time()) + 86400)]}]
    for p in bad:
        assert client.post("/listenbrainz/1/submit-listens", json=p, headers=lb(lt)).status_code == 400
    assert client.post("/listenbrainz/1/submit-listens", content=b"{pas du json", headers=lb(lt)).status_code == 400
    assert client.post("/listenbrainz/1/submit-listens", json={"listen_type": "single", "payload": []},
                       headers=lb("faux")).status_code == 401


def test_history_isolation_export_and_delete(app_env):
    client, *_ = app_env
    a, b = new_user(client, "alice"), new_user(client, "bob")
    lt = client.post("/me/listen-token", headers=bearer(a)).json()["token"]
    client.post("/listenbrainz/1/submit-listens", json={"listen_type": "single", "payload": [listen("Secret")]}, headers=lb(lt))
    assert client.get("/history", headers=bearer(b)).json() == []
    assert client.get("/stats", headers=bearer(b)).json()["listens"] == 0
    exp = client.get("/history/export", headers=bearer(a)).json()
    assert exp["user"] == "alice" and exp["listens"][0]["title"] == "Secret"
    assert client.delete("/history", headers=bearer(a)).json() == {"deleted": 1}
    assert client.get("/history", headers=bearer(a)).json() == []

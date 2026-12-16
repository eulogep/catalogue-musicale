from conftest import bearer, make_audio, make_melody, new_user
from rose_core import fingerprint as fp


def test_same_recording_across_formats_detected(env):
    client, inbox, *_ = env
    make_melody(inbox / "m.flac")
    make_melody(inbox / "m.mp3", codec=("-c:a", "libmp3lame", "-b:a", "96k"))
    make_melody(inbox / "m.opus", codec=("-c:a", "libopus", "-b:a", "32k"), start=0.5)
    make_melody(inbox / "autre.flac", speed=3, step=2)
    lic = {"license_code": "CC0-1.0", "can_stream": True}
    first = client.post("/imports", json={"path": "m.flac", **lic}).json()
    assert first["possible_duplicates"] == []
    mp3 = client.post("/imports", json={"path": "m.mp3", **lic}).json()
    assert [d["audio_file_id"] for d in mp3["possible_duplicates"]] == [first["audio_file_id"]]
    assert mp3["possible_duplicates"][0]["score"] >= 0.95
    opus = client.post("/imports", json={"path": "m.opus", **lic}).json()  # début coupé de 0,5 s
    assert len(opus["possible_duplicates"]) == 2
    other = client.post("/imports", json={"path": "autre.flac", **lic}).json()
    assert other["possible_duplicates"] == []  # mélodie différente : pas de faux positif
    dups = client.get("/duplicates").json()
    assert len(dups) == 3 and all(d["score"] >= fp.DEFAULT_THRESHOLD for d in dups)


def test_duplicate_decision_and_isolation(app_env):
    client, inbox, *_ = app_env
    alice, bob = new_user(client, "alice"), new_user(client, "bob")
    make_melody(inbox / "x.flac")
    make_melody(inbox / "x.mp3", codec=("-c:a", "libmp3lame", "-b:a", "128k"))
    lic = {"license_code": "CC0-1.0", "can_stream": True}
    a = client.post("/imports", json={"path": "x.flac", **lic}, headers=bearer(alice)).json()
    b = client.post("/imports", json={"path": "x.mp3", **lic}, headers=bearer(alice)).json()
    pair = (a["audio_file_id"], b["audio_file_id"])
    assert client.get("/duplicates", headers=bearer(bob)).json() == []
    assert client.post(f"/duplicates/{pair[0]}/{pair[1]}", json={"status": "DISMISSED"}, headers=bearer(bob)).status_code == 404
    r = client.post(f"/duplicates/{pair[1]}/{pair[0]}", json={"status": "CONFIRMED"}, headers=bearer(alice))
    assert r.status_code == 200 and r.json()["status"] == "CONFIRMED"
    assert client.get("/duplicates", headers=bearer(alice)).json() == []
    assert len(client.get("/duplicates?status=CONFIRMED", headers=bearer(alice)).json()) == 1


def test_signal_without_fingerprint_is_tolerated(env):
    client, inbox, *_ = env
    make_audio(inbox / "sine.flac")  # sinusoïde pure : fpcalc ne produit pas d'empreinte
    r = client.post("/imports", json={"path": "sine.flac", "license_code": "CC0-1.0", "can_stream": True}).json()
    assert r["status"] == "PUBLISHED" and r["possible_duplicates"] == []


def test_similarity_unit():
    x = [0x12345678] * 50
    assert fp.similarity(x, x) == 1.0
    assert fp.similarity(x, [v ^ 0xFFFFFFFF for v in x]) == 0.0
    assert fp.unpack(fp.pack(x)) == x

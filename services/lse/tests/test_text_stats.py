from collections import Counter

import pytest

from lse.corpus import CorpusError, load_corpus, validate
from lse.lexical import Doc, associations, dispersion, log_odds_dirichlet, specificity, term_frequency
from lse.prosody import line_profile, syllables_word
from lse.rhyme import analyze, hhi, repetition_profile, rhyme_key
from lse.text import detect_language, tokens


def test_tokens_elision_and_language():
    assert tokens("L'amour, toujours") == ["l'", "amour", "toujours"]
    assert detect_language("je pense à toi et à nous dans la nuit") == "fr"
    assert detect_language("i think of you and the night is long") == "en"


def test_tf_cap_limits_chorus_repetition():
    t = "\n".join(["love love love love", "night"])
    assert term_frequency(t)["love"] == pytest.approx(0.8)
    assert term_frequency(t, cap=1)["love"] == pytest.approx(0.5)


def test_log_odds_sign_and_magnitude():
    r = Counter({"amour": 50, "ville": 5})
    b = Counter({"amour": 5, "ville": 50})
    lo = log_odds_dirichlet(r, b)
    assert lo["amour"][1] > 2 and lo["ville"][1] < -2


def test_dispersion_bounds():
    docs = [Doc("1", "a b", "x"), Doc("2", "a c", "y")]
    d = dispersion(docs)
    assert d["a"] == pytest.approx(1.0) and d["b"] == 0.0


def test_specificity_on_demo_corpus_ranks_love_words_first():
    c = load_corpus()
    love = [d for d in c.docs if d.language == "fr" and c.meta[d.doc_id]["is_love"]]
    ctrl = [d for d in c.docs if d.language == "fr" and not c.meta[d.doc_id]["is_love"]]
    top = [r["word"] for r in specificity(love, ctrl)[:15]]
    assert {"toi", "cœur", "amour"} & set(top)
    assert not {"train", "marché", "bus"} & set(top)


def test_npmi_range():
    docs = [Doc(str(i), "rouge soleil couchant\nbleu océan calme", language="fr") for i in range(5)]
    rows = associations(docs, min_count=2)
    assert rows and all(-1 <= r["npmi"] <= 1.0001 for r in rows)


def test_rhyme_keys_fr_en():
    assert rhyme_key("bateau", "fr") == rhyme_key("piano", "fr")
    assert rhyme_key("horizon", "fr") == rhyme_key("pardon", "fr")
    assert rhyme_key("night", "en") == rhyme_key("light", "en")
    assert rhyme_key("rain", "en") == rhyme_key("lane", "en")
    assert rhyme_key("mbote", "ln") is None  # lingala : non géré, rien d'inventé


def test_hhi_and_cliches():
    assert hhi(Counter({"a": 1})) == 1.0
    assert hhi(Counter({"a": 1, "b": 1, "c": 1, "d": 1})) == 0.25
    rep = analyze(["tu es mon amour", "pour toujours"], "fr")
    assert rep.scheme == "AA" and rep.cliche_pairs == [("amour", "toujours")]


def test_repetition_intended_vs_unintended():
    r = repetition_profile([("chorus", ["reste ici"]), ("chorus", ["reste ici"]), ("verse", ["la pluie", "la pluie"])])
    assert r["unintended_repeats"] == ["la pluie"]


def test_syllables():
    assert syllables_word("amour", "fr") == 2
    assert syllables_word("chanson", "fr") == 2
    assert syllables_word("tonight", "en") == 2
    assert line_profile(["je t'aime encore"], "fr", 4)["fit"] is not None


def test_corpus_refuses_missing_provenance():
    rec = {k: "" for k in ["song_id", "recording_id", "work_id", "title", "artist_id", "year", "decade", "language",
                            "territory", "genre", "subgenre", "popularity_source", "popularity_score", "love_labels",
                            "rights_status", "source_license", "data_provenance", "lyric_features", "audio_features",
                            "structural_features", "analysis_version"]}
    rec["rights_status"] = "unknown"
    with pytest.raises(CorpusError):
        validate(rec)
    rec["rights_status"] = "synthetic"
    with pytest.raises(CorpusError):
        validate(rec)


def test_demo_corpus_is_all_synthetic_and_balanced():
    s = load_corpus().summary()
    assert s["by_rights_status"] == {"synthetic": 240}
    assert s["n_love"] == s["n_control"] == 120

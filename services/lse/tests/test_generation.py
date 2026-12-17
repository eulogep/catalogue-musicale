from lse.blueprint import Brief, manual_export, plan
from lse.generator import generate_candidates
from lse.similarity import SimilarityIndex, longest_common_run


def test_blueprint_structures_and_warnings():
    bp = plan(Brief(structure="konpa"))
    assert [s.kind for s in bp.sections][:3] == ["intro", "verse", "chorus"]
    bp = plan(Brief(structure="inconnu", language="ln", tempo=300))
    assert len(bp.warnings) == 3
    custom = plan(Brief(structure=["intro", "verse", "chorus", "outro"]))
    assert len(custom.sections) == 4


def test_chorus_repeat_follows_repetition_level():
    bp = plan(Brief(repetition_level=0.9))
    ch = [s for s in bp.sections if s.kind == "chorus"]
    assert ch[0].repeat_of is None and all(s.repeat_of == ch[0].index for s in ch[1:])
    assert all(s.repeat_of is None for s in plan(Brief(repetition_level=0.1)).sections)


def test_generation_is_reproducible_and_diverse():
    a = generate_candidates(Brief(language="fr"), n=5, base_seed=7)
    b = generate_candidates(Brief(language="fr"), n=5, base_seed=7)
    assert [c["lyrics"] for c in a["candidates"]] == [c["lyrics"] for c in b["candidates"]]
    assert len({c["lyrics"] for c in a["candidates"]}) == 5
    assert a["pareto_front"]
    for c in a["candidates"]:
        s = c["scores"]
        assert 0 <= s["rhyme_diversity"] <= 1 and s["rhyme_adherence"] >= 0.5
        assert "non validé" in s["disclaimer"]


def test_hook_and_english():
    r = generate_candidates(Brief(language="en", hook="Stay until the morning"), n=2)
    assert "Stay until the morning" in r["candidates"][0]["lyrics"]


def test_unsupported_language_is_flagged():
    r = generate_candidates(Brief(language="ln"), n=1)
    assert r["candidates"][0]["refusals"]


def test_similarity_flags_copy_and_passes_unrelated():
    idx = SimilarityIndex()
    ref = "sur le quai désert je compte les bateaux qui ne reviennent pas avant l'hiver"
    idx.add("ref1", ref)
    assert idx.check(ref)["verdict"] == "review"
    assert idx.check("le soleil danse sur la place et les enfants rient fort")["verdict"] == "pass"
    assert longest_common_run(ref, "je compte les bateaux qui ne reviennent pas") == 8


def test_generation_checked_against_reference_index():
    idx = SimilarityIndex()
    first = generate_candidates(Brief(), n=1, base_seed=3)["candidates"][0]["lyrics"]
    idx.add("mine", first)
    again = generate_candidates(Brief(), n=1, base_seed=3, index=idx)["candidates"][0]
    assert again["scores"]["similarity"]["verdict"] == "review" and again["scores"]["originality"] < 0.5


def test_manual_export_has_all_sections():
    bp = plan(Brief())
    md = manual_export(bp, "la la")
    for h in ["## Lyrics", "## Style Prompt", "## Negative Prompt", "## Structure", "## Tempo", "## Key",
              "## Vocal Direction", "## Arrangement Instructions"]:
        assert h in md


def test_theme_amour_impossible_fills_tags_description_and_lines():
    from lse.themes import THEMES, list_themes
    t = list_themes("fr")[0]
    assert t["id"] == "amour_impossible" and "amour impossible" in t["tags"]
    b = Brief(language="fr", theme_id="amour_impossible", **{k: v for k, v in THEMES["amour_impossible"]["brief"].items()})
    r = generate_candidates(b, n=3)
    assert r["blueprint"]["brief"]["tags"] and "jamais être ensemble" in r["blueprint"]["narrative"]
    fr_lines = {l.split(" {E}")[0].rsplit(" ", 1)[0] for ls in THEMES["amour_impossible"]["templates"]["fr"].values() for l in ls}
    lyrics = r["candidates"][0]["lyrics"]
    assert any(prefix in lyrics for prefix in fr_lines)
    md = manual_export(plan(b), lyrics)
    assert "## Tags" in md and "amour non partagé" in md and "## Description" in md


def test_unknown_theme_warns():
    assert any("thème inconnu" in w for w in plan(Brief(theme_id="xyz")).warnings)

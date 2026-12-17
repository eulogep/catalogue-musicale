"""Song Creator : brief → blueprint → plan des sections → export manuel pour générateur musical."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

from .themes import THEMES

# Formats proposés ; l'utilisateur peut fournir sa propre liste de sections.
STRUCTURES = {
    "pop": ["intro", "verse", "pre_chorus", "chorus", "verse", "pre_chorus", "chorus", "bridge", "chorus", "outro"],
    "ballad": ["intro", "verse", "chorus", "verse", "chorus", "bridge", "chorus", "outro"],
    "konpa": ["intro", "verse", "chorus", "verse", "chorus", "instrumental_break", "chorus", "outro"],
    "rap": ["intro", "hook", "verse", "hook", "verse", "hook", "outro"],
    "gospel": ["intro", "verse", "chorus", "verse", "chorus", "bridge", "chorus", "chorus", "outro"],
    "instrumental": ["intro", "theme_a", "theme_b", "theme_a", "instrumental_break", "theme_a", "outro"],
}

SECTION_GOALS = {
    "intro": "installer la couleur sonore et le tempo, sans paroles ou avec une phrase courte",
    "verse": "raconter : détails concrets, faits, images ; énergie contenue",
    "pre_chorus": "faire monter la tension vers le refrain",
    "chorus": "porter le hook : phrase courte, mémorisable, répétée volontairement",
    "post_chorus": "prolonger le hook par un motif simple",
    "hook": "phrase clé répétée, rythmique",
    "bridge": "contraste : changement de point de vue, d'harmonie ou d'énergie",
    "instrumental_break": "respiration instrumentale, solo ou groove",
    "theme_a": "motif principal", "theme_b": "motif contrastant",
    "outro": "résoudre ou laisser en suspens ; rappel du hook possible",
}
LYRIC_LINES = {"verse": 4, "pre_chorus": 2, "chorus": 4, "post_chorus": 2, "hook": 2, "bridge": 4, "outro": 2}
ENERGY_CURVE = {"intro": 0.4, "verse": 0.5, "pre_chorus": 0.7, "chorus": 0.9, "post_chorus": 0.85, "hook": 0.9,
                "bridge": 0.6, "instrumental_break": 0.7, "outro": 0.4, "theme_a": 0.6, "theme_b": 0.7}


@dataclass
class Brief:
    language: str = "fr"
    secondary_language: str | None = None
    theme: str = "déclaration"
    emotion: str = "tendresse"
    audience: str = "grand public"
    genre: str = "pop"
    subgenre: str = ""
    tempo: int = 100
    key: str = "C major"
    time_signature: str = "4/4"
    energy: float = 0.6
    danceability: float = 0.5
    vocal_type: str = "voix solo"
    length_s: int = 200
    structure: list[str] | str = "pop"
    rhyme_density: float = 0.7      # 0 = vers libres, 1 = toutes les lignes riment
    repetition_level: float = 0.5   # 0 = refrain varié, 1 = refrain identique à chaque passage
    creativity_level: float = 0.5   # 0 = choix fréquents, 1 = choix rares (anti-cliché)
    hook: str = ""
    story: str = ""
    theme_id: str = ""              # thème prêt à l'emploi (lse/themes.py), facultatif
    tags: list[str] = field(default_factory=list)


@dataclass
class Section:
    index: int
    kind: str
    goal: str
    energy: float
    lyric_lines: int
    syllables_per_line: int
    rhyme_scheme: str
    repeat_of: int | None = None


@dataclass
class Blueprint:
    brief: Brief
    sections: list[Section]
    style_vector: dict
    hook: str
    narrative: str
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def style_vector(b: Brief) -> dict:
    """Vecteur de style contrôlable. Il décrit des paramètres, jamais l'identité d'un artiste."""
    return {
        "tempo": b.tempo, "groove": "straight" if b.danceability < 0.6 else "syncopated",
        "rhythmic_density": round(0.3 + 0.6 * b.danceability, 2),
        "syllable_density": round(min(2.0, 1.0 + b.tempo / 200), 2),
        "rhyme_density": b.rhyme_density, "lexical_complexity": round(0.3 + 0.5 * b.creativity_level, 2),
        "repetition_rate": b.repetition_level, "vocal_delivery": b.vocal_type,
        "emotional_intensity": round(0.4 + 0.6 * b.energy, 2), "harmonic_complexity": 0.4,
        "instrumentation": [], "production_texture": b.subgenre or b.genre,
        "code_switching": bool(b.secondary_language), "structural_profile": b.structure if isinstance(b.structure, str) else "custom",
    }


def plan(b: Brief) -> Blueprint:
    warnings = []
    kinds = STRUCTURES.get(b.structure, None) if isinstance(b.structure, str) else list(b.structure)
    if kinds is None:
        warnings.append(f"structure inconnue « {b.structure} », format pop utilisé")
        kinds = STRUCTURES["pop"]
    if not 40 <= b.tempo <= 220:
        warnings.append("tempo hors plage usuelle 40–220 BPM")
    if b.language not in ("fr", "en"):
        warnings.append("rimes et syllabes non gérées pour cette langue : contrôles désactivés")
    # syllabes cibles : plus le tempo est lent, plus la ligne peut être longue (heuristique, non validée)
    base = 8 if b.tempo >= 110 else 10 if b.tempo >= 80 else 12
    first_seen: dict[str, int] = {}
    sections = []
    for i, k in enumerate(kinds):
        repeat = first_seen.get(k) if k in ("chorus", "hook", "post_chorus") and b.repetition_level >= 0.5 else None
        first_seen.setdefault(k, i)
        n = LYRIC_LINES.get(k, 0)
        if n == 2:
            scheme = "AA" if b.rhyme_density >= 0.4 else "AB"
        else:
            scheme = ("AABB" if b.rhyme_density >= 0.75 else "ABAB" if b.rhyme_density >= 0.4 else "ABCB")[:n] if n else ""
        syl = base - 2 if k in ("chorus", "hook") else base
        sections.append(Section(i, k, SECTION_GOALS.get(k, "objectif libre"), ENERGY_CURVE.get(k, 0.6) * (0.6 + 0.4 * b.energy) / 0.84,
                                n, syl, scheme, repeat))
    for s in sections:
        s.energy = round(min(1.0, s.energy), 2)
    if b.theme_id and b.theme_id not in THEMES:
        warnings.append(f"thème inconnu « {b.theme_id} » : vers génériques utilisés")
    if not b.story and b.theme_id in THEMES:
        b.story = THEMES[b.theme_id]["description"].get(b.language, THEMES[b.theme_id]["description"]["en"])
    if not b.tags and b.theme_id in THEMES:
        b.tags = list(THEMES[b.theme_id]["tags"].get(b.language, THEMES[b.theme_id]["tags"]["en"]))
    narrative = b.story or f"{b.theme} — {b.emotion}, raconté à la première personne"
    return Blueprint(b, sections, style_vector(b), b.hook, narrative, warnings)


def manual_export(bp: Blueprint, lyrics: str) -> str:
    """Bloc à copier dans un générateur musical que l'utilisateur pilote lui-même (aucune API appelée)."""
    b = bp.brief
    structure = " / ".join(s.kind.upper() for s in bp.sections)
    style = ", ".join(x for x in [b.genre, b.subgenre, f"{b.tempo} BPM", b.key, b.emotion,
                                   f"énergie {b.energy:.1f}", b.vocal_type, *b.tags] if x)
    return "\n".join([
        "## Description", bp.narrative, "",
        "## Tags", ", ".join(b.tags) if b.tags else "(aucun)", "",
        "## Lyrics", lyrics.strip(), "",
        "## Style Prompt", style, "",
        "## Negative Prompt", "no imitation of a specific artist or voice, no existing melody or lyric quotation", "",
        "## Structure", structure, "",
        f"## Tempo\n{b.tempo} BPM ({b.time_signature})", "",
        f"## Key\n{b.key}", "",
        "## Vocal Direction", f"{b.vocal_type}; intensité {bp.style_vector['emotional_intensity']}", "",
        "## Arrangement Instructions",
        *[f"- {s.kind}: {s.goal} (énergie {s.energy})" for s in bp.sections],
    ])

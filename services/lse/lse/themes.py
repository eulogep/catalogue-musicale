"""Thèmes prêts à l'emploi pour le Song Creator : tags, description, réglages suggérés et vers propres au thème.

Les vers sont écrits pour ce projet (aucune citation d'œuvre existante). Un thème ne fait que pré-remplir le
brief : l'utilisateur peut tout modifier.
"""
from __future__ import annotations

THEMES: dict[str, dict] = {
    "amour_impossible": {
        "label": {"fr": "Amour impossible", "en": "Impossible love"},
        "description": {
            "fr": ("Chanson pour une fille que j'aime en silence et avec qui je sais qu'on ne pourra jamais être "
                   "ensemble. Pas de colère ni de reproche : de la tendresse, de la pudeur et de la lucidité. "
                   "Les couplets racontent des moments simples où on se croise ; le refrain dit ce qu'on ne lui "
                   "dira jamais ; le pont lui souhaite d'être heureuse, même loin."),
            "en": ("A song for a girl I love in silence, knowing we can never be together. No anger, no blame: "
                   "tenderness, restraint and clear eyes. Verses tell small everyday moments when we cross paths; "
                   "the chorus says what I will never tell her; the bridge wishes her happiness, even far away."),
        },
        "tags": {
            "fr": ["amour impossible", "amour non partagé", "mélancolie", "tendresse", "pudeur", "nostalgie",
                   "ballade", "nuit", "voix douce", "piano", "guitare acoustique"],
            "en": ["impossible love", "unrequited love", "melancholy", "tender", "restraint", "nostalgic",
                   "ballad", "late night", "soft vocals", "piano", "acoustic guitar"],
        },
        "love_labels": ["amour non partagé", "manque", "nostalgie"],
        "brief": {"theme": "amour impossible", "emotion": "mélancolie tendre", "tempo": 76, "key": "A minor",
                  "energy": 0.4, "danceability": 0.25, "structure": "ballad", "vocal_type": "voix douce, proche du micro",
                  "rhyme_density": 0.6, "repetition_level": 0.6, "creativity_level": 0.7},
        # Fins de vers choisies pour le thème (regroupées par rime automatiquement)
        "end_words": {
            "fr": ("secret regret reflet espoir soir miroir couloir sourire soupir désir avenir adieu aveu feu jeu "
                   "chagrin chemin destin matin refrain cœur bonheur chœur frisson horizon pardon prénom été passé côté").split(),
            "en": ("night light tonight rain again remain train glow window shadow snow dawn lawn moon tune "
                   "heart start chart stone phone fire wire desire").split(),
        },
        "templates": {
            "fr": {
                "verse": ["Tu passes devant moi, je garde le silence sur mon {E}",
                          "Tu parles de ta vie, je souris pour cacher mon {E}",
                          "On rit pour un rien, je range ça dans mon {E}",
                          "Je connais tes habitudes mieux que mon propre {E}",
                          "Tu dis à demain, je rentre seul avec mon {E}",
                          "Entre nous il y a un mur bâti sur notre {E}"],
                "pre_chorus": ["Je sais bien que tu n'es pas mon {E}",
                               "Je n'ai pas le droit d'espérer un {E}",
                               "Alors je me tais et je garde mon {E}"],
                "chorus": ["On ne sera jamais ensemble, je le sais depuis le premier {E}",
                           "Je t'aime de loin, c'est mon seul {E}",
                           "Tu ne sauras jamais, et c'est mon {E}",
                           "Pas dans cette vie, peut-être dans un autre {E}"],
                "bridge": ["Si j'avais pu choisir le monde, j'aurais changé notre {E}",
                           "Je te souhaite heureuse, même loin de mon {E}",
                           "Un jour j'oublierai peut-être ton {E}",
                           "Je ne t'en veux de rien, tu n'as rien su de mon {E}"],
                "outro": ["Je te laisse partir avec mon {E}",
                          "Et je garde pour moi ce dernier {E}"],
            },
            "en": {
                "verse": ["You walk right past me and I keep quiet about the {E}",
                          "You talk about your life, I smile to hide the {E}",
                          "We laugh at nothing and I keep it like the {E}",
                          "I know your little habits better than my own {E}",
                          "You say see you tomorrow, I walk home with the {E}",
                          "Between us stands a wall that's made of {E}"],
                "pre_chorus": ["I know that you were never mine, just the {E}",
                               "I have no right to hope for the {E}",
                               "So I stay quiet and I keep the {E}"],
                "chorus": ["We'll never be together, I knew it from the {E}",
                           "I love you from a distance, that's my only {E}",
                           "You'll never know, and that's my {E}",
                           "Not in this life, maybe in another {E}"],
                "bridge": ["If I could choose the world I'd change the {E}",
                           "I hope you're happy, even far from the {E}",
                           "Someday I might forget the {E}",
                           "It isn't on you, you never knew about the {E}"],
                "outro": ["I let you go and keep the {E}",
                          "And I hold on to one last {E}"],
            },
        },
    },
}


def list_themes(language: str = "fr") -> list[dict]:
    lang = language if language in ("fr", "en") else "fr"
    return [{"id": k, "label": t["label"][lang], "description": t["description"][lang], "tags": t["tags"][lang],
             "love_labels": t["love_labels"], "brief": t["brief"]} for k, t in THEMES.items()]


def end_words_for(theme_id: str | None, language: str) -> list[str] | None:
    t = THEMES.get(theme_id or "")
    return t.get("end_words", {}).get(language) if t else None


def templates_for(theme_id: str | None, language: str) -> dict | None:
    t = THEMES.get(theme_id or "")
    return t["templates"].get(language) if t else None

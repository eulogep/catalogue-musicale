"""Génère le corpus de démonstration SYNTHÉTIQUE de Love Song Engine (déterministe, graine fixe).

Aucune parole existante : phrases combinées à partir de fragments écrits pour ce projet.
Usage : python scripts/make_demo_corpus.py > lse/data/demo_corpus.jsonl
"""
import json
import random

rng = random.Random(20261217)
FR_LOVE = {
    "déclaration": ["je t'aime depuis ce matin", "ton regard m'a dit oui", "je veux vivre près de toi", "mon cœur a choisi ton nom"],
    "manque": ["ta voix me manque la nuit", "la chambre est vide sans toi", "j'attends ton retour", "ton absence pèse sur mon cœur"],
    "séparation": ["on s'est quittés sans un mot", "tu as fermé la porte", "notre histoire s'efface", "adieu mon amour d'hier"],
    "passion": ["ta peau brûle sous mes doigts", "on s'embrasse comme un orage", "ton corps contre le mien", "le désir nous emporte"],
    "nostalgie": ["je repense à notre été", "nos photos jaunissent", "le parfum de nos vingt ans", "souvenir de nos baisers"],
}
FR_CTRL = ["le train part à midi", "la ville se réveille", "le marché sent le pain chaud", "on travaille jusqu'au soir",
           "la mer frappe le port", "les enfants jouent dehors", "le bus est en retard", "la montagne est blanche",
           "on danse au bal du village", "la radio parle du match", "le ciel annonce la pluie", "le moteur tousse"]
EN_LOVE = {
    "declaration": ["i love you since this morning", "your eyes told me yes", "i want to live close to you", "my heart chose your name"],
    "longing": ["i miss your voice at night", "the room is empty without you", "waiting for you to come home", "your absence weighs on my heart"],
    "breakup": ["we split without a word", "you closed the door", "our story fades away", "goodbye my love of yesterday"],
    "passion": ["your skin burns under my hands", "we kiss like a storm", "your body close to mine", "desire carries us away"],
    "nostalgia": ["i think about our summer", "our pictures turn yellow", "the scent of being twenty", "memory of your kisses"],
}
EN_CTRL = ["the train leaves at noon", "the city wakes up", "the market smells of bread", "we work until the evening",
           "the sea hits the harbour", "the kids play outside", "the bus is running late", "the mountain is white",
           "we dance at the village fair", "the radio talks about the game", "the sky says rain", "the engine coughs"]


def song(lang, i, love):
    pool = FR_LOVE if lang == "fr" else EN_LOVE
    ctrl = FR_CTRL if lang == "fr" else EN_CTRL
    labels = rng.sample(sorted(pool), k=rng.choice([1, 1, 2])) if love else ["autre"]
    lines = []
    for _ in range(rng.randint(8, 14)):
        if love and rng.random() < 0.7:
            lines.append(rng.choice(pool[rng.choice(labels)]))
        else:
            lines.append(rng.choice(ctrl))
    chorus = lines[:2]
    body = "\n".join(lines + chorus + chorus)   # refrain répété : teste le plafonnement de TF
    year = rng.randint(1951, 2025)
    sid = f"demo-{lang}-{'L' if love else 'C'}-{i:03d}"
    return {
        "song_id": sid, "recording_id": sid + "-rec", "work_id": sid + "-work", "title": f"Démo {sid}",
        "artist_id": f"synth-artist-{rng.randint(1, 15):02d}", "year": year, "decade": year // 10 * 10,
        "language": lang, "territory": "XX", "genre": rng.choice(["pop", "ballad", "konpa", "rnb"]), "subgenre": "",
        "popularity_source": "none (synthetic)", "popularity_score": None, "love_labels": labels,
        "rights_status": "synthetic", "source_license": "GPL-3.0-or-later (généré pour ce dépôt)",
        "data_provenance": "scripts/make_demo_corpus.py seed=20261217", "lyric_features": {}, "audio_features": {},
        "structural_features": {}, "analysis_version": "lse-0.1.0", "lyrics": body,
    }


for lang in ("fr", "en"):
    for i in range(60):
        print(json.dumps(song(lang, i, True), ensure_ascii=False))
    for i in range(60):
        print(json.dumps(song(lang, i, False), ensure_ascii=False))

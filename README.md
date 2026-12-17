<p align="center">
  <img src="docs/assets/banner.png" alt="Rose : ta musique, chez toi" width="100%">
</p>

<p align="center">
  <a href="https://github.com/eulogep/catalogue-musicale/actions/workflows/rose-build.yml"><img alt="Build" src="https://github.com/eulogep/catalogue-musicale/actions/workflows/rose-build.yml/badge.svg"></a>
  <a href="https://github.com/eulogep/catalogue-musicale/actions/workflows/core.yml"><img alt="Rose Core" src="https://github.com/eulogep/catalogue-musicale/actions/workflows/core.yml/badge.svg"></a>
  <a href="https://github.com/eulogep/catalogue-musicale/actions/workflows/lse.yml"><img alt="Love Song Engine" src="https://github.com/eulogep/catalogue-musicale/actions/workflows/lse.yml/badge.svg"></a>
  <a href="https://github.com/eulogep/catalogue-musicale/actions/workflows/security.yml"><img alt="Sécurité" src="https://github.com/eulogep/catalogue-musicale/actions/workflows/security.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="Licence GPL-3.0-or-later" src="https://img.shields.io/badge/licence-GPL--3.0--or--later-ff5c8a"></a>
  <img alt="C · GTK 4 · SQLite" src="https://img.shields.io/badge/C-GTK%204%20%C2%B7%20SQLite-2a222e">
</p>

<p align="center">
  <b>Rose</b> est un lecteur et une bibliothèque musicale <b>libres</b>, pensés pour <b>ta</b> collection :<br>
  tes fichiers, ta base de données, ton serveur. Pas de pub, pas de pistage, pas d'abonnement.
</p>

<p align="center">
  <a href="#-démarrer-en-2-minutes">Démarrer</a> ·
  <a href="#-ce-que-fait-rose">Fonctionnalités</a> ·
  <a href="#-trois-ambiances">Thèmes</a> ·
  <a href="#-sur-ton-iphone">iPhone</a> ·
  <a href="#-ia-locale-sur-ton-mac">IA locale</a> ·
  <a href="#-love-song-engine">Love Song Engine</a> ·
  <a href="#-architecture">Architecture</a> ·
  <a href="#-feuille-de-route">Feuille de route</a>
</p>

<br>

<p align="center">
  <img src="docs/assets/hero.png" alt="L'interface de Rose : accueil et bibliothèque, thème Rose Nuit" width="92%">
</p>

---

## ✨ Ce que fait Rose

<table>
<tr>
<td width="50%" valign="top">

### 🎧 Écouter
- Lecteur intégré : lecture, pause, précédent, suivant, aléatoire, recherche dans le titre
- Barre de lecture avec pochette, titre et artiste du morceau en cours
- Égaliseur 10 bandes
- Formats **MP3**, **WAV**, **FLAC**, **OGG**

</td>
<td width="50%" valign="top">

### 📚 Organiser
- Import de fichiers ou de dossiers entiers, avec lecture des tags (titre, artiste, album, année, genre)
- Bibliothèque SQLite : artistes, albums, genres, playlists, paroles
- Recherche instantanée depuis l'accueil ou la bibliothèque
- Détection des doublons

</td>
</tr>
<tr>
<td valign="top">

### 📊 Comprendre
- Accueil avec tes chiffres clés et tes derniers ajouts
- Top des titres les plus écoutés, écoutes récentes
- Historique compatible ListenBrainz, exportable et effaçable
- Tempo, tonalité et ordre de lecture « DJ » (roue Camelot), calculés en local

</td>
<td valign="top">

### 🔒 Rester maître
- Tout reste chez toi : fichiers, base et réglages
- **Rose Core** vérifie les droits avant qu'un titre n'entre dans la bibliothèque partagée
- Comptes séparés, données isolées par utilisateur
- Fonctions en ligne (MusicBrainz, IA, podcasts) **désactivées par défaut**

</td>
</tr>
<tr>
<td valign="top">

### 🔎 Demander
- Recherche en langage naturel : « quelque chose de calme en mineur », « 128 bpm énergique »
- Recherche par le son (« piano feutré ») avec CLAP, en option
- Assistant playlist local (Ollama), sans envoyer tes écoutes ailleurs
- Mode karaoké : voix séparée (Demucs) et paroles horodatées (Whisper)

</td>
<td valign="top">

### 💘 Créer et expérimenter
- **Love Song Engine** : statistiques de mots, rimes et clichés, contrôle de similarité
- Song Creator : du brief aux paroles candidates, notées et exportables vers ton générateur musical
- Replay-50 Lab : compare 5 versions d'une chanson à l'aveugle et mesure les réécoutes
- Hors ligne, gratuit, aucune API payante obligatoire

</td>
</tr>
</table>

> [!NOTE]
> Rose ne télécharge pas de musique depuis des plateformes de streaming, et n'en téléchargera jamais.
> Tu y mets ce que tu possèdes ou ce que tu as le droit d'écouter (voir [`docs/SOURCE_REGISTRY.md`](docs/SOURCE_REGISTRY.md)).

---

## 🎨 Trois ambiances

<p align="center">
  <img src="docs/assets/themes.png" alt="Les trois thèmes : Rose Nuit, Papier & Encre, Studio Graphite" width="100%">
</p>

<p align="center">
  <b>Rose Nuit</b> (par défaut) · <b>Papier & Encre</b> · <b>Studio Graphite</b>
</p>

Pour changer de thème, clique sur le bouton **Thème** en bas de la barre latérale, ou va dans **Paramètres**.
Rose retient ton choix pour la prochaine fois.

---

## 🚀 Démarrer en 2 minutes

### 1. Dépendances (Debian / Ubuntu)

```bash
sudo apt install build-essential cmake pkg-config \
  libgtk-4-dev libsqlite3-dev libmpg123-dev libsndfile1-dev mpg123
```

### 2. Compiler

```bash
git clone https://github.com/eulogep/catalogue-musicale.git
cd catalogue-musicale
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
```

### 3. Lancer

```bash
./build/music_catalog
```

La bibliothèque est créée dans `music.db`, dans le dossier d'où tu lances l'appli.
Pour ajouter ta musique : **Bibliothèque → + → Importer musique**.

<details>
<summary><b>Lancer les tests</b></summary>

```bash
ctest --test-dir build --output-on-failure
```

</details>

<details>
<summary><b>Options utiles</b></summary>

| Variable | Effet |
| --- | --- |
| `ROSE_THEME=nuit\|papier\|graphite` | Impose un thème au démarrage |
| `ROSE_START_PAGE=home\|library\|stats\|equalizer\|creator\|settings` | Page ouverte au démarrage |

Le thème choisi est enregistré dans `~/.config/rose/settings.ini`.

</details>

---

## 📱 Sur ton iPhone

Rose s'appuie sur **[Navidrome](https://www.navidrome.org/)**, un serveur musical libre compatible avec le protocole OpenSubsonic.
Tu installes Navidrome chez toi, puis une appli iPhone compatible (testé avec **Amperfy**) lit ta bibliothèque à distance.

```bash
export MUSIC_DIR=~/rose/store/library
docker compose -f deploy/compose.dev.yml up -d
# puis ouvre http://127.0.0.1:4533 et crée ton compte
```

Le service **Rose Core** (FastAPI) vérifie les droits et range les morceaux avant que Navidrome ne les serve.
Tout est expliqué dans [`services/core/README.md`](services/core/README.md).

---

## 🧠 IA locale sur ton Mac

La recherche en langage naturel, l'assistant playlist et le karaoké sont dans **Rose Core** (`POST /search`, `POST /assistant/playlist`, `/karaoke/…`).
La recherche par mots-clés marche tout de suite. Les modèles lourds (CLAP, Ollama, Demucs, Whisper) tournent **sur ton Mac**, jamais dans le cloud,
et sont désactivés tant que tu ne les actives pas (`ROSE_CLAP_ENABLED=1`, `ROSE_OLLAMA_URL`…).

Installation pas à pas : [`docs/INSTALL_MAC_IA.md`](docs/INSTALL_MAC_IA.md).

> [!IMPORTANT]
> Ces briques sont testées avec des modèles simulés. Elles n'ont pas encore tourné avec les vrais modèles : ton premier essai sur le Mac est le vrai test.

---

## 💘 Love Song Engine

Un atelier pour **comprendre, écrire et tester** des chansons, dans un module séparé : [`services/lse`](services/lse).

| Écran | Ce que tu fais |
| --- | --- |
| **Song Creator** (`/creator`) | Tu remplis un brief (langue, thème, émotion, tempo, structure pop, konpa, rap, gospel…). Le moteur propose jusqu'à 10 paroles, les note (syllabes, rimes, diversité, clichés, originalité), tu corriges, puis tu exportes paroles + prompt de style à coller dans ton générateur musical. |
| **Replay-50 Lab** (`/lab`) | Tu importes 5 versions audio d'une même chanson et tu crées un lien par auditeur. Chacun donne son accord, écoute « Morceau 1 à 5 » sans savoir lequel est lequel, note, puis réécoute s'il en a envie pendant 7 à 14 jours. Le Lab calcule réécoutes, intervalles de confiance et tests statistiques. |

```bash
cd services/lse
pip install -e ".[test]" && pytest
LSE_ADMIN_TOKEN=change-moi uvicorn lse.api:create_app --factory --host 127.0.0.1 --port 8090
# puis ouvre http://127.0.0.1:8090
```

> [!WARNING]
> C'est un prototype. Le moteur gratuit écrit des vers qui riment mais n'ont souvent pas de sens : c'est un banc d'essai.
> Les scores sont provisoires et **ne prédisent pas un succès**. Aucune parole existante n'est stockée : le corpus de démonstration est synthétique.

Méthode, protocole et limites : [`docs/lse/`](docs/lse/README.md).

---

## 🏗️ Architecture

```mermaid
flowchart LR
    subgraph Ordinateur["💻 Ton ordinateur"]
        A["Rose desktop<br/>C · GTK 4"] --> B[("SQLite<br/>music.db")]
        A --> C["Lecteur<br/>mpg123 · libsndfile"]
    end
    subgraph Serveur["🏠 Ton serveur"]
        D["Rose Core<br/>FastAPI"] --> E[("Bibliothèque<br/>validée")]
        E --> F["Navidrome<br/>OpenSubsonic"]
    end
    F --> G["📱 iPhone<br/>Amperfy"]
    H["📥 Dépôt de fichiers"] --> D
    subgraph Mac["🍎 Ton Mac (optionnel)"]
        I["CLAP · Ollama<br/>Demucs · Whisper"]
    end
    D -. "IA locale" .-> I
    J["💘 Love Song Engine<br/>FastAPI"] --> K[("SQLite<br/>lse.sqlite")]
```

<details>
<summary><b>Organisation du code</b></summary>

```
catalogue-musicale/
├── src/
│   ├── gui/            Interface GTK 4 (fenêtre, pages, dialogues, thème CSS)
│   ├── audio/          Lecteur (file de lecture, aléatoire, égaliseur)
│   ├── database/       Accès aux données (artistes, albums, playlists, paroles)
│   ├── services/       Métadonnées et logique métier
│   └── models/         Modèles de données
├── include/            En-têtes C
├── services/core/      Rose Core (FastAPI) : droits, imports, historique, recommandations, recherche, assistant, karaoké
├── services/lse/       Love Song Engine (FastAPI) : paroles, rimes, similarité, Song Creator, Replay-50 Lab
├── deploy/             Docker Compose (Navidrome + Rose Core)
├── tests/              Tests C (CTest) et jeux de test
├── tools/              Données synthétiques, bancs d'essai
└── docs/               Décisions, audits, feuille de route, design
```

</details>

Les choix techniques sont expliqués dans [`docs/adr/`](docs/adr), et l'état du projet dans [`docs/MASTER_REPORT.md`](docs/MASTER_REPORT.md).

---

## 🗺️ Feuille de route

- [x] Bibliothèque, playlists, paroles, import de dossiers
- [x] Lecteur avec aléatoire et égaliseur 10 bandes
- [x] Nouvelle interface et trois thèmes
- [x] Recherche depuis l'accueil
- [x] Navidrome + iPhone (OpenSubsonic)
- [x] Rose Core : droits, comptes, historique, doublons, recommandations
- [x] Tempo, tonalité et ordre « DJ »
- [x] Recherche en langage naturel (« quelque chose de calme pour travailler »), CLAP en option
- [x] Assistant playlist local (Ollama)
- [x] Mode karaoké (Demucs + Whisper)
- [x] Love Song Engine : Song Creator et Replay-50 Lab (prototype)
- [ ] Premier essai des modèles IA sur le Mac
- [ ] Première expérience Replay-50 avec de vrais auditeurs
- [ ] Love Song Engine : moteur de paroles par LLM (optionnel), corpus réel sous licence

---

## 🤝 Contribuer

Les contributions sont les bienvenues : un bug, une idée ou une amélioration, ouvre une *issue* ou une *pull request*.
Avant de proposer du code, lance les tests (`ctest --test-dir build`, et `pytest` dans `services/core` ou `services/lse`). Le code C suit le style déjà présent dans `src/`.

## 👥 Auteurs

- **Euloge Mabiala**
- **Helle Carmelle**
- **Rivrin Clement**

## 📄 Licence

Copyright © 2026 Euloge Mabiala.

Rose est un logiciel libre sous licence **[GNU GPL v3 ou ultérieure](LICENSE)** : tu peux l'utiliser, l'étudier, le modifier et le partager.
Les composants tiers gardent leur propre licence (voir [`docs/MUSIC_TOOLS_REGISTRY.json`](docs/MUSIC_TOOLS_REGISTRY.json)).
Les contenus audio ne sont **pas** couverts par cette licence (voir [`docs/SOURCE_REGISTRY.md`](docs/SOURCE_REGISTRY.md)).

<p align="center"><br><img src="docs/assets/logo.svg" width="56" alt=""><br><sub>Fait avec ❤️ en C et GTK 4</sub></p>

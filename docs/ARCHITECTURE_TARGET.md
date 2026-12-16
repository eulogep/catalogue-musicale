# ARCHITECTURE_TARGET — Rose / Euloge Music (proposition)

Statut : **PROPOSED**. Détail des options comparées : [ADR-0002](adr/0002-architecture-mvp.md). Règles de contenu : [ADR-0003](adr/0003-gouvernance-contenus.md).

## Principes appliqués
Source de vérité unique · monolithe modulaire + quelques services isolés · local avant distribué · moteur audio, logique métier,
IA, interfaces et orchestration agentique séparés · RAW→BRONZE→SILVER→GOLD seulement là où c'est utile (import et IA) ·
0 € de dépense sans validation.

## Vue cible
```
 Clients                                           Orchestration
 ┌──────────────────────┐ ┌───────────────────┐   ┌────────────────────────────┐
 │ Rose desktop (C/GTK4) │ │ iPhone : client    │   │ Hermes Agent (skills MCP)   │
 │ réparé, conservé      │ │ OpenSubsonic puis  │   │ compte de service minimal   │
 │                       │ │ PWA Euloge (option)│   └──────────────┬─────────────┘
 └──────────┬───────────┘ └─────────┬─────────┘                  │ MCP (contrats docs/hermes)
            │ HTTP (Phase 2+)        │ OpenSubsonic / HTTPS        ▼
            ▼                        ▼                ┌────────────────────────────┐
 ┌─────────────────────────────────────────────┐     │ Rose Core (FastAPI, Python)  │
 │ Navidrome (Docker, image épinglée)           │◄────┤ gouvernance contenus, import │
 │ scan, index, streaming Range, transcodage    │ API │ jobs, stats, recommandations │
 └─────────────────────┬───────────────────────┘     │ recherche NL, contrats MCP   │
                       │ lecture seule                └───────┬─────────┬──────────┘
                       ▼                                      │         │ jobs isolés
              [ /music  bibliothèque validée ] ◄── publication ┘         ▼
              [ /quarantine  imports en attente ]                ┌──────────────────────┐
                                                                  │ Workers IA (option)   │
 Base : SQLite (MVP) → PostgreSQL + pgvector si mesuré utile      │ librosa/Essentia, CLAP│
                                                                  │ Demucs, WhisperX      │
                                                                  └──────────────────────┘
 Studio de génération (ACE-Step 1.5) : service séparé, sorties étiquetées « généré par IA », jamais mélangées sans marquage.
```

## Couches de données
| Couche | Contenu | Où |
|---|---|---|
| RAW | Fichier déposé tel quel + tags d'origine + preuve d'autorisation | `/quarantine`, table `import_job` |
| BRONZE | Tags normalisés, type vérifié (ffprobe), hash SHA-256 | table `audio_file` |
| SILVER | Catalogue dédupliqué : Work → Recording → Release → AudioFile, MBID/ISRC/empreinte | tables catalogue |
| GOLD | Stats, caractéristiques audio, embeddings, recommandations, playlists intelligentes | tables `audio_feature`, `recommendation` |

Les fichiers audio ne sont jamais dupliqués entre couches : seules les métadonnées progressent ; le fichier est déplacé une fois de `/quarantine` vers `/music`.

## Métamodèle (extrait, à détailler en Phase 1 dans docs/data/)
`User`, `Role`, `Artist`, `Work` (œuvre), `Recording` (enregistrement), `Release`/`Album`, `Track` (position d'un enregistrement dans une release),
`AudioFile` (fichier physique, hash), `Genre`, `Playlist`, `PlaylistTrack`, `Favorite`, `PlaybackSession`, `ListeningEvent`,
`Podcast`, `PodcastEpisode`, `ContentSource`, `ContentLicense`, `ImportJob`, `AudioFeature`, `Recommendation`, `RecommendationFeedback`,
`Device`, `AuditLog`, `Lyrics`/`LyricLine` (repris de Rose).

## Boucle IA
Prediction (reco/playlist générée) → Actual (écoutes, sauts, sauvegardes) → Evaluation (Precision@K, NDCG@K, couverture, diversité, taux de saut vs baseline « popularité personnelle + récence ») → Feedback (pondérations). Un modèle plus complexe n'est promu que s'il bat la baseline.

## Points ouverts (validation humaine)
1. ~~Client principal~~ — **décidé le 2026-12-16** : Rose desktop d'abord + iPhone via client OpenSubsonic ; PWA en Phase 4 si besoin confirmé (D-006).
2. Nom produit : « Rose » ou « Euloge Music ».
3. Hébergement : Mac local, Contabo, ou les deux (Contabo non audité).

# ADR-0002 — Architecture du MVP : Navidrome + Euloge Core + PWA

- Statut : **PROPOSED**
- Date : 2026-12-16

## Contexte
Principe directeur : réutiliser l'existant, monolithe modulaire, 0 € de dépense, moteur musical remplaçable.

## Architectures candidates comparées
| Critère | 1. Tout sur mesure | 2. Navidrome seul + client existant (Feishin) | **3. Navidrome + Euloge Core + PWA** | 4. Jellyfin + Core |
|---|---|---|---|---|
| Temps jusqu'à un lecteur fonctionnel | Long (scan, transcodage, streaming à réécrire) | Immédiat | Court | Court |
| Gouvernance des droits (section 6) | Oui | **Non** (aucune notion de licence/source) | Oui (Core) | Oui (Core) |
| Recommandations / Hermes / stats | Oui | Non | Oui | Oui |
| Identité Euloge originale | Oui | Non | Oui | Oui |
| Empreinte | Variable | Très faible [G : « very low resource usage », non mesuré] | Faible | Plus élevée (.NET, vidéo) |
| Remplaçabilité du moteur | — | — | **Oui via OpenSubsonic** | Partielle |
| Risque | Élevé | Faible mais périmètre insuffisant | Faible/moyen | Moyen |

## Décision proposée : option 3
```
[PWA Euloge (React + Vite + TypeScript)]
        │ HTTPS (cookie de session)
        ▼
[Euloge Core — FastAPI (Python)]  ── SQLite (MVP) → PostgreSQL + pgvector (Phase 3 si mesuré utile)
  • auth & rôles, gouvernance des contenus (ContentSource, ContentLicense)
  • pipeline d'import (RAW→BRONZE→SILVER), file de quarantaine
  • stats, recommandations (GOLD), contrats MCP pour Hermes
        │ API OpenSubsonic (compte de service)          │ fichiers validés
        ▼                                               ▼
[Navidrome (Docker, image épinglée)] ◄── lit ── [/music (volume en lecture seule pour Navidrome)]
  scan, index, streaming HTTP Range, transcodage FFmpeg
```
- **Clients** : Rose desktop (C/GTK, réparé) conservé ; iPhone via client OpenSubsonic dès la Phase 1 ; PWA React + Vite + TypeScript en option si validée (le choix du client principal est ouvert). Next.js non retenu : le SSR n'apporte rien à une appli derrière authentification.
- **Backend** : FastAPI, car l'écosystème audio/ML (mutagen, chromaprint, essentia, numpy) est en Python. NestJS non retenu pour cette raison.
- **Streaming** : délégué à Navidrome (Range, transcodage, files d'attente côté client). La PWA peut lire directement les URL de stream signées, proxifiées par Core pour contrôler l'accès.
- **Données** : une seule base applicative (SQLite en MVP). Redis non introduit tant que non mesuré nécessaire ; jobs d'import via une table de jobs.
- **Stockage** : volume local pour le MVP ; S3-compatible / Euloge Cloud évalués Phase 5.
- **Mobile** : PWA d'abord ; les clients OpenSubsonic existants (ex. Symfonium, Feishin) fonctionnent dès J1 sur Navidrome.

## Conséquences
- Navidrome (GPL-3.0) reste un processus séparé → pas d'obligation GPL sur le code Euloge du seul fait de l'appel réseau.
- Double source d'utilisateurs (Core + Navidrome) : Core est maître, Navidrome utilise un compte de service ; à valider en Phase 1.
- Réversible : remplacer Navidrome par Gonic/LMS ne touche que l'adaptateur OpenSubsonic.

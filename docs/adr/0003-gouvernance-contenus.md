# ADR-0003 — Gouvernance des contenus musicaux

- Statut : **PROPOSED** (règles fermes issues de la section 6 du master prompt)
- Date : 2026-12-16

## Décision
1. **Aucune fonction de téléchargement depuis YouTube, YouTube Music, Spotify, Deezer, SoundCloud ou réseaux P2P.**
   yt-dlp, spotDL, ytmusicapi, Downtify, DroppedNeedle sont REJECT pour l'acquisition.
2. Les liens Spotify/Deezer/YouTube peuvent servir uniquement à **identifier des métadonnées** (si les conditions le permettent) ou à **rediriger vers la lecture officielle**.
3. Chaque `AudioFile` est rattaché à une `ContentLicense` avec : source, URL d'origine, licence, titulaire, date d'import,
   preuve d'autorisation, permissions stream / download / redistribution, restrictions territoriales.
4. Statut par défaut d'un import : **QUARANTINE**. Publication dans la bibliothèque seulement si la licence est connue et compatible, ou après validation humaine.
5. Sources externes désactivées par défaut ; chaque adaptateur doit avoir une fiche dans `SOURCE_REGISTRY.md` validée avant activation.
6. Fichiers personnels importés par l'utilisateur : source `user_upload`, déclaration d'autorisation horodatée par l'utilisateur, visibilité privée par défaut (aucune exposition publique).

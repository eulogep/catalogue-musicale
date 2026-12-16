# SOURCE_REGISTRY — sources de contenus

Toutes les sources sont **désactivées** par défaut (ADR-0003).

| Source | Type | Conditions vérifiées | Import audio local | Streaming | Statut |
|---|---|---|---|---|---|
| Fichiers personnels de l'utilisateur | user_upload | Déclaration d'autorisation horodatée | Oui, après quarantaine | Privé | PROPOSED |
| Jamendo API | API | Gratuit non commercial ; attribution artiste + Jamendo + lien ; pas de conception orientée cache/hors ligne ; commercial sur devis (devportal.jamendo.com/api_terms_of_use, lu le 2026-12-16) | **Non** | Lecture officielle uniquement | PROPOSED (Phase 2) |
| MusicBrainz | Métadonnées | Données cœur CC0, 1 req/s, User-Agent identifié [à vérifier] | — | — | PROPOSED (Phase 2) |
| Free Music Archive | CC par œuvre | Non vérifié | Selon licence de chaque titre | — | NOT STARTED |
| Internet Archive | Domaine public / CC par œuvre | Non vérifié | Selon licence | — | NOT STARTED |
| Wikimedia Commons | CC / domaine public par fichier | Non vérifié | Selon licence | — | NOT STARTED |
| Flux RSS de podcasts | RSS | Conditions par podcast | Selon conditions | Oui | NOT STARTED |
| YouTube / YouTube Music / Spotify / Deezer / SoundCloud | Plateformes | Pas d'autorisation de récupération audio | **Interdit** | Redirection vers lecture officielle uniquement | REJECTED |
| Soulseek / P2P / Usenet | Réseaux | Droits non garantis | **Interdit** | — | REJECTED |

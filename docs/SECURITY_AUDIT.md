# SECURITY_AUDIT — Phase 0

Périmètre : code C existant (lecture), dépôt Git, choix d'architecture. Aucun test actif n'a été mené. Outils : Gitleaks + cppcheck en CI (Phase 1, IMPLEMENTED) ; pip-audit pour Rose Core (IMPLEMENTED) ; Trivy/Syft (SBOM) : NOT STARTED (registre Docker Hub limité en débit depuis la session) ; Semgrep : NOT STARTED.

## Constats sur le code existant
| # | Constat | Gravité | Statut |
|---|---|---|---|
| S1 | `system("pkill mpg123")` tue tous les mpg123 de l'utilisateur | Moyenne | **Corrigé** (fork/exec, PID suivi, arrêt borné) — TESTED |
| S2 | Commande `LOAD <chemin>` écrite dans la FIFO mpg123 : un nom de fichier avec `\n` injecte des commandes mpg123 | Moyenne | **Corrigé** (`lecteur_chemin_valide`) — TESTED |
| S3 | FIFO créée en `0666` à chemin fixe | Faible/Moyenne | **Corrigé** (répertoire `mkdtemp` 0700) — TESTED |
| S4 | Binaire `test_app` versionné | Faible | **Corrigé** (retiré du suivi) |
| S5 | Segfault au démarrage (double `set_popover`, use-after-free) | Haute (disponibilité) | **Corrigé** et vérifié sous Xvfb |
| S6 | `strncpy` sécurisé via `copier_texte_securise` | — | Bonne pratique constatée |
| S7 | Requêtes SQL paramétrées (71 prepare/bind) | — | Bonne pratique constatée |
| S8 | Recherche simple de secrets (grep) : aucun résultat | — | Gitleaks à lancer en CI |

## Exigences pour les nouveaux composants (threat model résumé)
- Auth : sessions côté serveur, cookies `HttpOnly; Secure; SameSite=Lax`, CSRF sur mutations.
- Autorisation : chaque requête filtrée par `owner_id` → tests IDOR automatisés.
- Import : taille max, type vérifié par ffprobe (pas par extension), noms de fichiers régénérés, chemins canoniques sous `/quarantine`, worker sans réseau, limites CPU/RAM/temps.
- Métadonnées, pochettes, paroles, transcriptions = entrées non fiables (XSS, prompt injection pour Hermes).
- SSRF : aucune URL arbitraire récupérée côté serveur ; liste blanche par adaptateur de source.
- Docker : pas de socket Docker monté, bases non exposées, images épinglées par digest.
- Hermes : compte de service lecture seule par défaut, aucune commande shell, suppression soumise à validation.

## Rose Core (Phase 1) — contrôles en place et testés
- Jeton de service (≥ 24 caractères, comparaison à temps constant) limité à l'administration des comptes (403 ailleurs).
- Comptes `admin` / `member` : mots de passe scrypt salés (≥ 12 caractères), sessions opaques 24 h dont seul le SHA-256 est stocké, déconnexion, 5 échecs/minute par compte puis blocage temporaire, même message et même coût de calcul pour un compte inexistant.
- Isolation : un membre ne voit que ses imports et sa bibliothèque ; l'objet d'un autre répond **404** ; un doublon importé par un autre utilisateur ne révèle ni identifiant ni emplacement. Validation de quarantaine réservée aux admins. Couvert par des tests IDOR.
- Limites connues : pas de HTTPS intégré (à placer derrière un reverse proxy TLS), pas de rotation automatique des sessions, limiteur de tentatives en mémoire (remis à zéro au redémarrage).
- Import confiné à la boîte de dépôt montée en lecture seule ; `../`, chemins absolus externes et liens symboliques refusés (tests).
- `ffprobe` sans shell, `--` avant le chemin, limites CPU 15 s / mémoire 1 Gio / délai 20 s ; tags tronqués à 512 caractères.
- Fichiers stockés sous un nom dérivé du SHA-256 (jamais le nom d'origine).
- Conteneur : utilisateur non root, système de fichiers en lecture seule, `cap_drop: ALL`, `no-new-privileges`, port lié à 127.0.0.1.

## Rose Core (Phase 2) — contrôles ajoutés
- `fpcalc` lancé sans shell avec les mêmes limites que `ffprobe` ; empreinte calculée localement, jamais envoyée à un tiers.
- MusicBrainz : désactivé par défaut, User-Agent identifiable, 1 requête/s, identifiants (UUID, ISRC) validés, textes tronqués ; les réponses ne modifient jamais la base sans décision humaine.
- Historique : jeton d'écoute distinct de la session (seul son SHA-256 est stocké), régénérable ; corps ≤ 1 Mo, ≤ 1 000 écoutes par requête, champs validés ; un utilisateur ne lit, n'exporte et n'efface que son propre historique (tests).
- Navidrome : activer le scrobbler impose `EnableExternalServices=true` ; la configuration opt-in coupe explicitement Last.fm, Deezer, Spotify et ne garde que l'agent ListenBrainz pointé vers `http://core:8080` (réseau Docker interne). Vérifié dans les journaux de Navidrome v0.65.0.
- Podcasts : HTTPS uniquement, port 443, pas d'identifiants dans l'URL ; toutes les adresses résolues doivent être publiques (anti-SSRF : 10.x, 127.x, ::1, link-local… refusés) ; redirections suivies à la main et revalidées (3 au plus) ; 5 Mo et 15 s au plus ; DOCTYPE/entités XML refusés avant analyse ; 500 épisodes et 512 caractères par champ au plus ; liens d'épisode limités à http(s) et aux types audio/vidéo ; une récupération par flux toutes les 15 min, requêtes conditionnelles (ETag). Risque résiduel : DNS rebinding entre la vérification et la connexion (faible, à traiter par un proxy sortant en production).
- Analyse audio : décodage par `ffmpeg` sans shell (`--` implicite via `-i` sur un chemin interne dérivé du SHA-256), limites CPU 30 s / mémoire 1 Gio / délai 40 s, 120 s d'audio au plus ; calcul hors du verrou de la base ; isolation par propriétaire (404) testée.
- IA : clés API uniquement par variables d'environnement (jamais par l'API ni en base) ; jetons ChatGPT et vérificateur PKCE chiffrés (Fernet, `ROSE_SECRETS_KEY`) ; `state` haché, à usage unique, 10 min ; revendications du jeton d'identité vérifiées (émetteur, audience, nonce, expiration ; jeton reçu directement du serveur d'OpenAI en TLS) ; portée `chatgpt.tokens.use.direct` exigée ; rafraîchissements sérialisés ; révocation à la déconnexion ; page de retour sans détail d'erreur ; journal d'audit sans contenu des messages. Transfert de données vers des fournisseurs situés aux États-Unis ou en Chine : uniquement après consentement explicite, fournisseur par fournisseur.
- Phase 3 : recherche et assistant locaux par défaut ; assistant vers un fournisseur distant seulement avec l'accord « share_profile » ; identifiants proposés par le modèle filtrés (seuls ceux de la bibliothèque de l'utilisateur sont gardés) ; Demucs et Whisper lancés sans shell, `--` avant le chemin, délai 30 min ; pistes de karaoké servies seulement si leur chemin résolu reste sous le stockage ; 404 pour les autres utilisateurs (tests).

# SECURITY_AUDIT — Phase 0

Périmètre : code C existant (lecture), dépôt Git, choix d'architecture. Aucun test actif n'a été mené. Outils (Trivy, Semgrep, Gitleaks, OSV-Scanner, Syft/Grype) : **NOT STARTED** (prévus en CI, Phase 1).

## Constats sur le code existant
| # | Constat | Gravité | Statut |
|---|---|---|---|
| S1 | `system("pkill mpg123")` tue tous les mpg123 de l'utilisateur | Moyenne | Ouvert → remplacer par miniaudio ou fork/exec avec PID |
| S2 | Commande `LOAD <chemin>` écrite dans la FIFO mpg123 : un nom de fichier avec `\n` injecte des commandes mpg123 | Moyenne | Ouvert → rejeter les chemins contenant des caractères de contrôle |
| S3 | FIFO créée en `0666` à chemin fixe | Faible/Moyenne | Ouvert → `0600` dans `$XDG_RUNTIME_DIR` |
| S4 | Binaire `test_app` versionné | Faible | Ouvert |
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

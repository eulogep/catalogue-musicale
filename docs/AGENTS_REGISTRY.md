# AGENTS_REGISTRY — organisation multi-agents (proposition)

Statut : **PROPOSED**. Hermes n'a pas pu être inspecté (accès local refusé) : ces rôles ne sont **pas** installés et rien n'est supposé exister.
Pendant la Phase 0, une seule session Claude a tenu tous les rôles successivement ; aucun sous-agent n'a été lancé et aucune revue indépendante n'a eu lieu.

| Agent | Responsabilité | Droits par défaut | Activation |
|---|---|---|---|
| MUSIC-ORCHESTRATOR | Coordination, routage des demandes | Lecture | Phase 5 |
| OSS-SCOUT | Veille et audit open source | Lecture web | À la demande |
| MUSIC-ARCHITECT | ADR, cohérence d'architecture | Lecture dépôt | À la demande |
| CATALOG-ENGINEER | Métadonnées, déduplication | Écriture catalogue limitée | Phase 2 |
| AUDIO-ENGINEER | Streaming, transcodage, analyse | Lecture fichiers | Phase 2–3 |
| AI-ENGINEER | Recommandations, évaluation vs baseline | Lecture stats | Phase 3 |
| LICENSE-AUDITOR | Licences code/poids/contenus, quarantaine | Lecture + validation | Dès Phase 1 |
| SECURITY-AUDITOR | Scans CI, threat model | Lecture | Dès Phase 1 |
| QA-ENGINEER | Tests, critères d'acceptation | Lecture + exécution tests | Dès Phase 1 |
| DEVOPS-ENGINEER | Docker, sauvegardes, rollback | Staging uniquement | Phase 5–6 |
| FINOPS-AGENT | Coûts, quotas API | Lecture | Phase 3+ |
| REVIEWER | Revue indépendante (ne valide pas sur la seule parole de l'implémenteur) | Lecture | Chaque PR |

Règle : parallélisme uniquement pour des tâches indépendantes ; pas de lancement systématique de tous les agents.

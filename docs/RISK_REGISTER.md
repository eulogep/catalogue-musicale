# RISK_REGISTER

| ID | Risque | Probabilité | Impact | Mitigation | Statut |
|---|---|---|---|---|---|
| R1 | Fichiers audio de provenance inconnue dans un dépôt public | Moyenne | Juridique | Conservés par décision du propriétaire (D-011) | Accepté |
| R2 | Licence du dépôt / droits des auteurs tiers non clarifiés | Moyenne | Juridique | B02 | Ouvert |
| R3 | Poids IA non commerciaux utilisés hors scénario personnel | Faible | Juridique | Registre `license_weights`, blocage scénario C | Ouvert |
| R4 | Fuite de l'historique d'écoute vers un LLM distant | Moyenne | Vie privée | Ollama local par défaut, consentement explicite | Ouvert |
| R5 | Parsers multimédias exploitables via fichiers malveillants | Faible | Sécurité | Workers isolés, limites, pas de réseau | Ouvert |
| R6 | Dépendance à Navidrome | Faible | Technique | Contrat OpenSubsonic, alternatives Gonic/LMS | Mitigé |
| R7 | Inventaire Hermes/Contabo impossible → intégration à l'aveugle | Haute | Planning | Aucune intégration avant audit (B04, B23) | Ouvert |
| R8 | Lecteur Rose : injection de commandes mpg123 via nom de fichier | Moyenne | Sécurité locale | B07 | Ouvert |
| R-IA1 | Données envoyées à un fournisseur d'IA (US ou Chine) | Moyenne | Confidentialité | Désactivé par défaut, consentement par fournisseur, profil d'écoute soumis à un second accord ; Ollama local recommandé pour la confidentialité | Ouvert (maîtrisé) |
| R-IA2 | Coûts des clés API | Faible | Budget | Activation par un admin avec `accept_costs` ; aucun appel automatique | Ouvert (maîtrisé) |

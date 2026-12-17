# Journal des décisions

| Date | Décision | Alternatives écartées | Raison |
|---|---|---|---|
| 2026-12-17 | Module séparé `services/lse` | dossiers `backend/ frontend/…` à la racine | ne pas casser la structure de Rose |
| 2026-12-17 | Docs dans `docs/lse/` | écrire `docs/MASTER_REPORT.md` etc. | ces fichiers existent déjà pour Rose |
| 2026-12-17 | Pages HTML servies par FastAPI | Next.js/React + TypeScript | zéro dépendance front pour un prototype ; à revoir si besoin démontré |
| 2026-12-17 | Aucune nouvelle dépendance (fastapi/uvicorn épinglés comme Rose Core) | pandas, scikit-learn, spaCy, statsmodels | « aucune installation non auditée » ; les calculs actuels tiennent en Python standard |
| 2026-12-17 | Générateur par règles par défaut | LLM par défaut | gratuit, hors ligne, reproductible ; LLM optionnel plus tard |
| 2026-12-17 | Pas d'agents | 11 agents | le prompt demande un gain mesuré ; des modules suffisent |
| 2026-12-17 | Export manuel vers générateurs | adaptateurs Suno/Udio | pas d'API d'automatisation autorisée connue |
| 2026-12-17 | Utilisateur : « les 4 briques ensemble » | Lab seul / paroles seules / audit seul | choix sur carte de décision |

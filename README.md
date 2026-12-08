# Projet ST2DSO – coffre de documents Portelune

Service de dépôt de pièces justificatives, livré et exploité par une chaîne DevSecOps. Énoncé : `enonces/Projet - Chaîne DevSecOps.pdf`.

| Dossier | Contenu |
|---|---|
| `app/` | API du coffre (FastAPI), tests, Dockerfile |
| `infra/` | Terraform : stockage, Container App, job de purge, alertes |
| `policy/` | Règles Rego sur le plan Terraform, et leurs tests |
| `.github/workflows/` | `ci.yml` (PR), `release.yml` (main : publication, signature, déploiement), `nightly.yml` (CVE, dérive), `dependabot-auto.yml` |
| `scripts/` | Installation des outils (versions et SHA-256 fixés), protections du dépôt |
| `docs/projet/` | Livrables : `menaces.md`, `chaine.md`, `decisions.md`, `architecture.svg`, `mise-en-service.md` |

Lancer les tests : `cd app && pip install -r requirements-dev.txt && python -m pytest`.

Support de présentation et vidéo de secours de la démo : dans `docs/projet/` avant 9 h 10 le 10/12.

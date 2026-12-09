# Projet ST2DSO – coffre de documents Portelune

Service de dépôt de pièces justificatives, livré et exploité par une chaîne DevSecOps. Énoncé : `enonces/Projet - Chaîne DevSecOps.pdf`.

| Dossier | Contenu |
|---|---|
| `app/` | API du coffre (FastAPI), tests, Dockerfile |
| `infra/` | Terraform : stockage, Container App, job de purge |
| `policy/` | Règles Rego sur le plan Terraform, et leurs tests |
| `.github/workflows/` | `ci.yml` (PR), `release.yml` (main : publication, signature, déploiement), `nightly.yml` (CVE, dérive), `dependabot-auto.yml` |
| `scripts/` | Installation des outils (versions et SHA-256 fixés), protections du dépôt |
| `demo/` | Serveur et scénario de démonstration (faux émetteur Entra ID local, démo uniquement), générateur du support et de la vidéo |
| `docs/projet/` | Livrables : `menaces.md`, `chaine.md`, `decisions.md`, `architecture.svg`, `mise-en-service.md` |

Lancer les tests : `cd app && pip install -r requirements-dev.txt && python -m pytest`.

Support de présentation : `docs/projet/presentation.pdf` (10 diapositives, généré par `demo/rendre.py`),  modifiable `docs/projet/presentation.pptx` (11 diapositives, vidéo intégrée) et vidéo de la démo (`docs/projet/demo.mp4`, 2 min 43, sans voix, à commenter en direct) : déposés pour 9 h 10 le 10/12. La vidéo est un enregistrement réel d'un navigateur (`demo/enregistrer.mjs`, Playwright) : le service local (`demo/serveur_demo.py`, faux émetteur Entra ID, démo uniquement) puis des runs GitHub Actions réels.

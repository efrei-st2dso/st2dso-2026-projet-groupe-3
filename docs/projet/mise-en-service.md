# Mise en service

Le dépôt contient tout ce qui construit, contrôle, signe et déploie le coffre. L'accès à Azure a été préparé par le formateur (voir `AZURE.md`) : deux identités fédérées par OIDC, sans secret, sur le resource group `rg-st2dso-projet-groupe-3`.

| Identité | Variable du dépôt | Acceptée pour | Droits |
|---|---|---|---|
| Plan | `AZURE_CLIENT_ID_PLAN` | jobs de la branche `main` et des pull requests | lecture seule (resource group, environnement partagé, état Terraform) |
| Déploiement | `AZURE_CLIENT_ID_DEPLOY` | uniquement les jobs de l'environnement `production` | Contributor sur le resource group |

## Réglages côté GitHub (une fois, par un administrateur du dépôt)

```bash
SALARIES="login1 login2 login3" scripts/appliquer-protections.sh
```

Effet : `main` protégée (PR obligatoire, relecture d'un propriétaire du code, approbation du dernier push par une autre personne, contrôles obligatoires, administrateurs inclus, pas de push forcé) ; environnement `production` avec les seuls salariés comme relecteurs, auteur exclu, sans contournement par les administrateurs ; Dependabot et secret scanning activés.

## Ce qui reste à fournir

L'API vérifie les jetons Microsoft Entra ID des agents. Il faut pour cela une inscription d'application dans l'annuaire (audience `api://...`) et les agents comme utilisateurs ; les variables `AUTH_TENANT_ID` et `AUTH_AUDIENCE` s'y rapportent. À défaut, le workflow utilise l'annuaire du dépôt et l'audience `api://coffre-portelune-g3` : le service se déploie et répond (`/health`), mais aucun agent ne peut encore obtenir un jeton accepté.

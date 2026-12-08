# Mise en service (une fois)

Le dépôt contient tout ce qui construit, contrôle, signe et déploie le coffre. Quatre réglages dépendent d'un administrateur ou du formateur : ils ne peuvent pas être versionnés dans le dépôt.

Tant que les variables `AZURE_*` n'existent pas, le job de déploiement de `release.yml` est **ignoré** (pas en échec) : la publication, la signature et les contrôles tournent quand même.

## 1. Protections du dépôt (E1)

Administrateur du dépôt, après la fusion de la première PR :

```bash
SALARIES="login1 login2 login3" scripts/appliquer-protections.sh
```

Effet : `main` protégée (PR obligatoire, relecture d'un propriétaire du code, approbation du dernier push par une autre personne, contrôles obligatoires, administrateurs inclus, pas de push forcé) ; environnement `production` avec les seuls salariés comme relecteurs, auteur exclu ; Dependabot et secret scanning activés. Le développeur de l'ESN n'est ni relecteur ni propriétaire (`.github/CODEOWNERS` à ajuster avec les vrais logins).

## 2. Identités Azure (E1, E2)

Deux identités fédérées par OIDC, sans secret, sur le resource group du groupe :

| Identité | Sujet GitHub autorisé | Rôle |
|---|---|---|
| Déploiement | `repo:efrei-st2dso/st2dso-2026-projet-groupe-3:environment:production` | Contributeur + attribution de rôles sur le resource group, accès à l'état Terraform |
| Lecture (dérive) | `repo:efrei-st2dso/st2dso-2026-projet-groupe-3:environment:derive` | Lecteur sur le resource group, lecture de l'état |

L'identité fédérée du TP 3 est liée au dépôt `st2dso-2026-groupe-3` : elle ne fonctionne pas ici. C'est voulu (une identité = un dépôt = un environnement), mais le formateur doit ajouter ces deux identifiants fédérés.

## 3. Variables du dépôt (valeurs publiques, pas de secret)

`AZURE_CLIENT_ID`, `AZURE_CLIENT_ID_LECTURE`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `AZURE_RESOURCE_GROUP`, `TFSTATE_RESOURCE_GROUP`, `TFSTATE_STORAGE_ACCOUNT`, `TFSTATE_CONTAINER`, `AUTH_TENANT_ID`, `AUTH_AUDIENCE`, `ALERT_EMAIL`.

## 4. Application Entra ID des agents

Une inscription d'application (audience `api://…`) dans le tenant, avec les agents comme utilisateurs. L'API valide les jetons avec ses clés publiques : aucun secret n'est nécessaire côté API.

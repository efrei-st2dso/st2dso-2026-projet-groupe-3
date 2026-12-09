# Chaîne DevSecOps

## Architecture de l'infrastructure en production

![Architecture de l'infrastructure en production](architecture.svg)

Composants : une Container App (API) et un job planifié (purge) qui partagent la même image, un compte de stockage Blob privé. Flux : candidats et agents en HTTPS vers l'API ; l'API et le job vers le stockage ; l'API vers Entra ID pour les clés publiques de vérification des jetons ; le pipeline vers Azure par OIDC. Identités : identité managée de l'API et du job (rôle *Storage Blob Data Contributor* sur le seul compte de stockage), identité fédérée du pipeline limitée à l'environnement `production`, comptes Entra des agents. Aucun secret n'existe dans la chaîne.

## Chaîne, du commit à l'exploitation

```mermaid
flowchart LR
  A[Commit sur branche<br/>push protection] --> B[Pull request<br/>ci.yml]
  B -->|relecture d'un salarié<br/>contrôles verts| C[Fusion sur main]
  C --> D[release.yml : tests, Gitleaks,<br/>build, Trivy, SBOM]
  D --> E[Publication GHCR<br/>signature, SBOM, provenance<br/>vérifiées dans le run]
  E --> F{{Approbation<br/>environnement production}}
  F --> G[Vérification du digest<br/>puis plan Terraform]
  G --> H[Règles Rego sur le plan]
  H --> I[Apply par digest]
  I --> J[Exploitation :<br/>traces d'audit]
  K[nightly.yml : scan des CVE,<br/>dérive Terraform] -.-> J
  L[Dependabot<br/>correction automatique] -.-> B
```

### Contrôles

Un contrôle **bloque** quand il peut s'appuyer sur un fait vérifiable sans jugement et que le corriger est possible ; il **alerte** quand le problème existe sans correctif (bloquer reviendrait à désactiver le contrôle) ou quand il apparaît hors d'une modification (périodique).

| Contrôle | Étape | Ce qu'il détecte | Bloque, alerte ou périodique | Pourquoi |
|---|---|---|---|---|
| Protection de `main` + CODEOWNERS | Fusion | Code non relu, relu par son auteur ou par le développeur de l'ESN | Bloque | E1 : personne ne fusionne seul. Appliquée par `scripts/appliquer-protections.sh` |
| Secret scanning + push protection | Push | Secret connu dans un commit | Bloque le push | Arrête la fuite avant l'historique ; complète Gitleaks (E2) |
| Gitleaks (historique complet) | PR, main | Secret dans n'importe quel commit | Bloque | Un secret dans l'historique est compromis, il n'y a pas de faux positif toléré |
| Tests pytest (21) | PR, main | Régression d'accès (cloisonnement, jetons forgés, liens, formats, purge) | Bloque | Les menaces M1 à M4 sont des règles du service : un test rouge est un défaut, pas un risque à arbitrer |
| Dependency review | PR | Dépendance ajoutée ou montée avec vulnérabilité HIGH ou plus | Bloque | Empêche l'entrée du problème, au moment où il est le moins cher à éviter (E4) |
| Trivy – image | PR, main | Vulnérabilité CRITICAL **avec correctif** dans l'image | Bloque | Corrigeable immédiatement. Sans correctif ou HIGH : rapport dans le run, scan nocturne |
| SBOM CycloneDX | PR, main | Rien : nomenclature de l'image (138 composants) | Ne bloque pas | E3 : répondre « sommes-nous touchés ? » sans rouvrir l'image ; conservé en artefact et attaché à l'image |
| `terraform fmt` et `validate` | PR | Code d'infrastructure invalide | Bloque | Échec garanti plus tard, autant l'avoir à la PR |
| Checkov | PR | Configuration Azure à risque connue | Bloque (7 exceptions justifiées dans `.checkov.yaml`) | Scanner générique ; les exceptions sont explicites, relues en PR (E5) |
| `conftest verify` (11 tests) | PR | Règles Rego R1 à R6 qui n'interdisent plus ce qu'elles doivent interdire | Bloque | Une règle non testée peut être désactivée sans que personne le voie |
| Signature, SBOM, provenance | main | Rien : produit la preuve de l'origine (commit, workflow, runner), vérifiée dans le même run | Bloque si la vérification échoue | E3 (décision 3) |
| Vérification de l'image avant plan | Déploiement | Image dont la signature ou la provenance ne vient pas de `release.yml` sur `main` | Bloque | Un registre compromis ne suffit pas pour déployer (M10) |
| Règles Rego sur le plan réel | Déploiement | Configuration dangereuse du plan : HTTP, TLS, stockage public, clé de compte, secret, tag mobile, identité absente | Bloque avant apply | E5 : le plan est ce qui sera réellement créé, scanné après les variables résolues |
| Approbation de l'environnement `production` | Déploiement | Rien : décision humaine d'un salarié autre que l'auteur | Bloque | E1 : le deuxième regard sur le déploiement, pas seulement sur le code |
| Dependabot + fusion automatique | Continu | Dépendance, image de base, action ou module Terraform en retard ou vulnérable | Alerte (PR) puis fusion si verts, hors majeures | E4 : tenir 72 h week-end compris sans attendre une personne (décision 1) |
| Scan nocturne Trivy | Périodique (04:17 UTC) | Vulnérabilité CRITICAL avec correctif publiée **après** la publication | Alerte (issue + échec du run) | E4 : une CVE publiée samedi n'a pas de commit pour la déclencher |
| Plan `refresh-only` nocturne | Périodique (04:17 UTC) | Modification manuelle dans Azure (**en échec** : l'identité de lecture ne rafraîchit pas les Container Apps, voir résultats) | Alerte (issue + échec du run) | E5 : bloquer est impossible, la modification a déjà eu lieu |
| Traces d'audit applicatives | Exploitation | Lecture de document, décision, accès refusé, lien inconnu | Journal | Permet d'enquêter après coup (détection en production hors périmètre : E6 écartée) |

### Budget de minutes d'exécution

Mesuré sur les runs réels du dépôt (somme des durées des jobs, qui tournent en parallèle) : une pull request consomme environ 2 minutes (tests 12 s, Gitleaks 4 s, revue des dépendances 7 s, image 39 s, infrastructure 38 s), une fusion sur `main` environ 2 minutes (publication signée), et chaque nuit le scan des CVE et le plan de dérive quelques minutes (le plan de dérive ne tourne qu'une fois Azure configuré). Les mises à jour de Dependabot ajoutent une exécution de la pull request par montée de version. Le budget exact sera confirmé en séance ; ces mesures permettent d'y répondre. Les contrôles ne tournent qu'à l'ouverture ou à la mise à jour d'une pull request et sur `main`, jamais à chaque push de branche sans PR. Pas de cache d'outils pour l'instant : c'est un levier si le budget est serré.

### Résultats

Premier run de la PR (`afb2fdf`) : <https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48094751589>. Run après corrections (`b00d2e7`), tous les contrôles verts : <https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48095186983>.

| Résultat | Contrôle | Corrigé ou accepté | Justification | Lien |
|---|---|---|---|---|
| Revue des dépendances en échec (`Forbidden`) : le graphe de dépendances du dépôt n'était pas activé | Dependency review | Corrigé | Alertes de sécurité et Dependabot activés sur le dépôt ; le contrôle passe au run suivant | [run 1](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48094751589), [run 2](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48095186983) |
| Trivy : 86 vulnérabilités dans l'image (84 HIGH, 2 CRITICAL), toutes dans des paquets Debian, aucune dans les 32 paquets Python | Trivy – image | Voir les trois lignes suivantes | Les dépendances Python ne portent aucune vulnérabilité : les versions du `requirements.txt` sont récentes | [run 1](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48094751589) |
| 3 HIGH avec correctif Debian publié : `libpam-modules`, `libzstd1`, `zlib1g` | Trivy – image | Corrigé | `apt-get upgrade` dans le `Dockerfile` : 86 → 80 vulnérabilités | [`b00d2e7`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/commit/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a), [run 2](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48095186983) |
| 2 CRITICAL sans correctif : `libsqlite3-0` CVE-2025-7458, `zlib1g` CVE-2023-45853 (`will_not_fix` chez Debian) | Trivy – image | Accepté | Le contrôle bloquant exige un correctif, il n'y en a pas. SQLite n'est pas utilisé par le service (aucune base) ; la faille de zlib est dans `minizip`, non appelé. Surveillés chaque nuit : un correctif publié fait échouer le scan | [run 2](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48095186983) |
| 78 HIGH sans correctif (util-linux, krb5, ncurses, systemd…) | Trivy – image | Accepté | Paquets de l'image de base, non exposés (pas de `mount`, de KDC ni de shell dans le service ; utilisateur sans privilèges). Dependabot propose le nouveau digest de base dès que Debian publie | [run 2](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48095186983) |
| Checkov : 9 échecs sur 7 contrôles (14 réussis) | Checkov | Accepté pour 7 contrôles, 0 échec restant | `CKV_AZURE_59`, `CKV2_AZURE_33` : pas de réseau privé dans l'environnement partagé, l'accès repose sur Entra ID et l'absence de clé. `CKV_AZURE_33` : pas de files d'attente. `CKV_AZURE_206` : LRS suffisant pour des données de test. `CKV2_AZURE_38` : pas de suppression récupérable, car les documents doivent vraiment disparaître à J+30. `CKV2_AZURE_21` : lecture tracée par l'application. `CKV2_AZURE_1` : clés gérées par Microsoft | [`.checkov.yaml`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/.checkov.yaml), [run 1](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48094751589) |
| Aucune trace de **qui lit quel document** (motif de `CKV2_AZURE_21`) | Revue du run Checkov | Corrigé | Ajout de la trace `evenement_audit=lecture_document` et de son test | [`b00d2e7`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/commit/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a) |
| Gitleaks : aucun secret ; tests : 21 réussis ; `conftest verify` : 12 réussis (11 depuis le retrait de la règle R7, liée à E6) ; `terraform validate` : valide | Gitleaks, pytest, Rego, Terraform | Rien à corriger | — | [run 2](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48095186983) |
| PR de démonstration volontairement dangereuse (dépendance `requests==2.19.0`, conteneur de documents public) : **bloquée** par la revue des dépendances (« vulnerable packages »), Checkov (`CKV_AZURE_34`), les tests et le build (conflit de dépendances) ; Gitleaks vert | Dependency review, Checkov, tests, image | Rien à corriger : la PR n'a jamais été fusionnée | Preuve que les contrôles bloquent réellement ce qu'ils annoncent ; sert de démo (`demo.mp4`, enregistrement réel du navigateur) | [run rouge](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48100265457), [PR n°2](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/pull/2) |
| Publication, signature, SBOM attaché, provenance, vérification des trois : exécutés sur `main` après la fusion, tous verts | `release.yml` (job `image`) | Rien à corriger | Preuve de l'origine de l'image produite par le workflow, vérifiée dans le même run | [run de publication](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48121415027) |
| Déploiement sur Azure par le pipeline : image vérifiée (signature et provenance du digest), plan Terraform (9 ressources), règles Rego sur le plan (9 réussies, 0 échec), apply, puis `GET /health` : HTTP 200. Approuvé par un salarié autre que celui qui a déclenché le run | `release.yml` (job `deploiement`) | Rien à corriger | Preuve que le service tourne à partir d'une image dont l'origine est vérifiée. Service en ligne : https://projet-g3-coffre.wonderfulcliff-67725120.francecentral.azurecontainerapps.io (digest `sha256:c08f66190f3208ca3a90edb72d51a46653247565546935fc4552458b895a2e52`) | [run de déploiement](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48369810565) |
| Dérive nocturne : **en échec**. L'identité de lecture fournie ne peut pas rafraîchir les Container Apps (403 sur la lecture des secrets), même en limitant le plan au stockage | `nightly.yml` (job `derive`) | Non résolu, accepté | Le plan `refresh-only` nocturne ne peut pas s'exécuter avec cette identité : une modification manuelle n'est donc pas repérée la nuit. Les règles sur le plan et la vérification de l'image restent faites à chaque déploiement, et le scan des failles de l'image tourne chaque nuit | [run du 09/12 (échec)](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48404749402) |

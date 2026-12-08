# Décisions

Les liens « commit » pointent vers le commit [`b00d2e7`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/commit/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a) de la pull request n°1 ; les « run » vers [le run vert de cette PR](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48095186983). Ce qui ne peut s'exécuter qu'après la fusion sur `main` ou avec la configuration Azure est dit comme tel.

## 1. Ce qui bloque la mise en production (E1, E4)

### Contexte

E1 : personne ne fait arriver seul du code en production, et le développeur de l'ESN n'a aucun accès à la production. E4 : une vulnérabilité critique publiée dans une dépendance est corrigée en production en moins de 72 h, week-end compris. Les deux exigences tirent en sens contraire : E1 ajoute des humains dans le chemin, E4 exige qu'il avance un samedi.

### Options étudiées

- A. Pousser sur `main` librement entre salariés, relecture « après coup ».
- B. Deux relectures obligatoires sur chaque PR.
- C. Une relecture obligatoire d'un salarié (propriétaire du code, autre que l'auteur et que celui qui a poussé en dernier) + un environnement `production` dont seuls les salariés approuvent le déploiement.
- D. Tout automatique pour les corrections de dépendances, déploiement compris.
- E. Corriger à la main quand une alerte arrive.

### Choix

**C**, plus une voie rapide pour E4 : Dependabot (quotidien pour pip et Docker) ouvre la PR de correction ; si elle n'est pas une mise à jour majeure, elle est approuvée et fusionnée automatiquement dès que tous les contrôles sont verts. Le déploiement reste soumis à l'approbation d'un salarié d'astreinte. Un scan nocturne ouvre une issue et fait échouer un run quand une critique avec correctif apparaît après la publication (pas de commit pour la déclencher). Le développeur de l'ESN n'est ni propriétaire du code, ni relecteur de l'environnement, et n'a aucun accès Azure (décision 2) : il écrit du code, et ce code ne s'exécute qu'après deux regards de salariés (relecture, puis approbation du déploiement).

### Options écartées et pourquoi

- A : un compte compromis ou un salarié malveillant suffit, c'est exactement ce que E1 interdit.
- B : avec trois salariés, deux relectures sur chaque PR, week-end compris, rendraient E4 irréalisable et pousseraient l'équipe à contourner la règle.
- D : sans approbation, une dépendance compromise qui passe les tests irait en production sans qu'aucun humain ne la voie.
- E : une alerte un vendredi soir sans automatisme dépasse 72 h.

### Risque accepté

- Le respect des 72 h le week-end dépend de la disponibilité d'un salarié d'astreinte pour approuver le déploiement ; il n'y a pas de déploiement sans humain, par choix.
- Les mises à jour mineures et correctifs de Dependabot sont fusionnés sans relecture humaine : une version malveillante qui passe les tests, Dependency review et Trivy irait jusqu'à la PR d'approbation de déploiement. Les montées majeures sont relues.
- Deux salariés peuvent s'entendre. Aucune règle technique ne l'empêche.
- Les protections de `main` et de l'environnement s'appliquent avec `scripts/appliquer-protections.sh`, lancé par un administrateur **après** la première fusion (les contrôles obligatoires doivent exister). Avant cela, la règle est celle du dépôt, pas encore celle du serveur.

### Trace (commit ou run)

[`.github/CODEOWNERS`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/.github/CODEOWNERS), [`scripts/appliquer-protections.sh`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/scripts/appliquer-protections.sh), [`dependabot.yml`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/.github/dependabot.yml), [`dependabot-auto.yml`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/.github/workflows/dependabot-auto.yml), [`nightly.yml`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/.github/workflows/nightly.yml), job `deploiement` de [`release.yml`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/.github/workflows/release.yml). Activation de Dependabot, du secret scanning et de la fusion automatique sur le dépôt : faite le 08/12 (réglages du dépôt). Le scan nocturne et l'approbation de production n'ont pas encore tourné (voir `chaine.md`).

## 2. Accès du pipeline à la plateforme et secrets (E2)

### Contexte

E2 : aucun secret de production dans le dépôt ni connu d'un développeur. Le pipeline doit pourtant déployer sur Azure, l'API doit lire le stockage, les agents doivent s'authentifier.

### Options étudiées

- A. Un principal de service Azure avec un secret client dans les *secrets* GitHub.
- B. Un coffre de secrets (Key Vault) alimenté puis lu par l'application.
- C. Clé de compte ou SAS pour le stockage, clés d'API par agent.
- D. Aucun secret créé : identité fédérée OIDC pour le pipeline, identité managée pour l'application, jetons Microsoft Entra ID validés par clés publiques pour les agents, signature sans clé.

### Choix

**D**. Le pipeline se connecte à Azure avec un jeton OIDC de courte durée ; l'identité fédérée n'accepte que le sujet `environment:production` (l'ESN et les PR n'y accèdent pas). L'API et le job de purge accèdent au stockage par identité managée, avec un rôle limité à ce compte ; le compte n'a pas de clé (`shared_access_key_enabled = false`). Les agents présentent un jeton Entra ID, vérifié (signature, émetteur, audience, expiration) avec les clés publiques du tenant : l'API ne détient rien de secret. Le jeton du lien de candidat n'est jamais stocké, seule son empreinte SHA-256 l'est.

### Options écartées et pourquoi

- A : le secret existe, doit tourner, et il est lisible par quiconque peut écrire un workflow.
- B : déplace le problème (qui lit le coffre ?) et ajoute un composant à protéger pour un service qui n'a rien à y mettre.
- C : une clé de compte ou une SAS donne tout le stockage ; on ne peut pas dire qui l'a vue.

### Risque accepté

- Un workflow modifié et fusionné s'exécute avec les droits de l'identité de déploiement après approbation : d'où CODEOWNERS sur `.github/`, `infra/` et `policy/`, et l'approbation humaine de l'environnement.
- Dépendance totale à Entra ID et à GitHub OIDC : une compromission du tenant ouvre l'API.
- L'identité de déploiement a besoin de pouvoir attribuer des rôles sur le resource group (attribution aux identités managées), donc de droits plus larges que ce que fait l'API.
- Les identités fédérées et l'application Entra des agents doivent être créées par le formateur ou un administrateur (`mise-en-service.md`) : sans elles, le job de déploiement est ignoré.

### Trace (commit ou run)

[`infra/main.tf`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/infra/main.tf) (stockage sans clé, identités managées, rôles), [`app/coffre/auth.py`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/app/coffre/auth.py) et ses 6 tests (jeton forgé, mauvaise audience, expiré, `alg=none`, échec fermé), règles Rego R3 et R4, Gitleaks et tests verts dans le [run](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48095186983). La connexion OIDC par environnement est décrite dans `release.yml` (non encore exécutée, voir `mise-en-service.md`) ; le même mécanisme OIDC a servi au TP 3.

## 3. Preuve de ce qui tourne en production (E3)

### Contexte

E3 : pour la version en production, dire quel code, quelles dépendances et quel pipeline l'ont produite. Au TP 4, un tag mobile (`latest`) et un jeton de registre suffisaient à faire déployer une image que le groupe n'avait pas construite.

### Options étudiées

- A. Déployer le tag du commit et s'y fier.
- B. Un SBOM seul.
- C. Signature avec une clé longue durée du groupe.
- D. Signature sans clé (identité du workflow) + SBOM attaché à l'image + provenance de construction, vérifiés avant de déployer le **digest**.

### Choix

**D**. À chaque fusion sur `main`, `release.yml` publie l'image, la signe par son digest avec l'identité du workflow, y attache le SBOM CycloneDX (les dépendances : 138 composants, paquets Debian et Python) et une attestation de provenance (commit, workflow, runner). Il vérifie les trois dans le même run, puis le job de déploiement revérifie la signature et la provenance du digest exact avant tout plan, et ne passe à Terraform que ce digest (règle Rego R5 : tout tag est refusé). La réponse à E3 pour une version : le digest en production → la provenance donne le commit et le run, le SBOM les dépendances, la signature atteste que c'est `release.yml` sur `main`.

### Options écartées et pourquoi

- A : c'est la faille du TP 4.
- B : un SBOM est un document, il ne prouve pas que l'image qui tourne est celle qu'il décrit.
- C : une clé à stocker et à protéger va à l'encontre de E2 ; sa fuite permet de signer n'importe quoi.

### Risque accepté

- Azure Container Apps ne vérifie pas les signatures : le contrôle est dans le pipeline. Quelqu'un qui déploie à la main avec des droits Azure le contourne ; seul le scan de dérive nocturne le verrait (décision 4).
- La signature sans clé publie l'identité du workflow (dépôt, branche) dans un journal de transparence public. Acceptable ici : le dépôt et l'image sont publics.
- La provenance prouve l'origine, pas l'innocuité du code ; le SBOM ne liste pas ce qui n'est pas installé par `apt` ou `pip` (binaire copié à la main).
- La confiance repose sur GitHub et Sigstore.

### Trace (commit ou run)

[`release.yml`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/.github/workflows/release.yml) (job `image`, job `deploiement`), [`policy/coffre.rego`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/policy/coffre.rego) (R5), SBOM produit par le [run de la PR](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48095186983) (artefact `sbom-cyclonedx`). Exécuté sur `main` après la fusion : [run de publication](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48121415027) (tests, Gitleaks, build, Trivy, SBOM, signature, provenance, vérification des trois : tous verts ; le déploiement est ignoré tant qu'Azure n'est pas configuré). Même mécanisme déjà exécuté et prouvé au TP 4 : [signature, attestation et vérification](https://github.com/efrei-st2dso/st2dso-2026-groupe-3/actions/runs/48077408036), [déploiement bloqué sur image non signée](https://github.com/efrei-st2dso/st2dso-2026-groupe-3/actions/runs/48077267437), [déploiement réussi par digest](https://github.com/efrei-st2dso/st2dso-2026-groupe-3/actions/runs/48077797293).

## 4. Décision libre : empêcher une configuration dangereuse et repérer une modification manuelle (E5)

### Contexte

E5 : une configuration dangereuse ne se déploie pas, et une modification à la main est repérée. Un scanner générique ne connaît pas nos règles (par exemple « aucun conteneur public » pour des pièces d'identité).

### Options étudiées

- A. Checkov seul, en non bloquant.
- B. Azure Policy en refus sur l'abonnement.
- C. Règles Rego (Conftest) sur le plan Terraform, bloquantes avant l'apply, plus Checkov bloquant avec exceptions explicites, plus un plan `refresh-only` nocturne pour la dérive.
- D. Relecture humaine du plan.

### Choix

**C**. Sept règles propres au service (R1 à R7 : HTTP, TLS, stockage public ou à clé de compte, secret, image sans digest, identité managée, alerte de détection) sont testées en CI (12 tests : au moins un refus par règle et un plan sain) et évaluées sur le **plan réel** avant l'apply. Checkov complète avec 7 exceptions écrites et justifiées dans `.checkov.yaml`. Le plan `refresh-only` nocturne ouvre une issue quand l'état et Azure divergent.

### Options écartées et pourquoi

- A : un scanner qui n'arrête rien finit ignoré ; au TP 3, Checkov ratait des réglages que nos règles voient.
- B : plus fort (il bloque aussi les modifications au portail), mais l'identité du groupe n'a des droits que sur son resource group, dans un abonnement partagé.
- D : ne passe pas à l'échelle et ne s'exécute pas la nuit.

### Risque accepté

- Les règles lisent le plan, pas Azure : un réglage non couvert par une règle passe. La couverture est celle des sept règles.
- La dérive est repérée la nuit suivante, pas à l'instant : une modification manuelle peut durer jusqu'à 24 h avant l'alerte.
- Le scan de dérive et le plan réel demandent la configuration Azure (`mise-en-service.md`) ; sans elle, seuls les tests des règles et Checkov tournent.

### Trace (commit ou run)

[`policy/coffre.rego`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/policy/coffre.rego) et [`coffre_test.rego`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/policy/coffre_test.rego), [`.checkov.yaml`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/.checkov.yaml), `conftest verify` : 12 tests réussis et Checkov bloquant à 0 échec dans le [run](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48095186983). Le premier run, où Checkov remontait 9 échecs, est [ici](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48094751589). Dérive : job `derive` de `nightly.yml` (non encore exécuté).

## 5. Décision libre : détecter une attaque en production et prévenir une personne (E6)

### Contexte

E6 : une attaque est détectée et une personne est prévenue. Les attaques plausibles contre ce service sont un jeton d'agent rejoué, des liens de dépôt devinés, un dossier ciblé par énumération, un dépôt de fichiers piégés, un déni de service.

### Options étudiées

- A. Journaux seuls, consultés après coup.
- B. Log Analytics avec requêtes KQL planifiées sur les journaux de l'application.
- C. Microsoft Defender for Cloud / Sentinel.
- D. Alertes Azure Monitor sur les métriques de la plateforme (nombre de 4xx et de 5xx de l'application), groupe d'actions par e-mail, et traces applicatives structurées pour l'enquête.

### Choix

**D**. Deux alertes sur la Container App (plus de 30 réponses 4xx en 5 minutes ; plus de 5 réponses 5xx en 5 minutes) envoient un e-mail à l'astreinte. L'application journalise des événements structurés : `acces_refuse`, `auth_invalide`, `lien_inconnu`, `depot_type_refuse`, `lecture_document`, `decision`, `purge`. Une règle Rego (R7) refuse tout plan qui déploie le service sans alerte.

### Options écartées et pourquoi

- A : personne n'est prévenu, c'est le contraire de E6.
- B : les journaux de l'application vont dans l'espace de travail de l'environnement partagé, que l'identité du groupe ne peut pas interroger ; en créer un autre dupliquerait les journaux (et les noms des candidats).
- C : coût et périmètre disproportionnés pour un service de cette taille, et droits d'abonnement que le groupe n'a pas.

### Risque accepté

- Les seuils (30 et 5) sont posés sans trafic réel : trop bas, l'astreinte est submergée ; trop hauts, une attaque lente passe.
- Un agent légitime au jeton volé qui lit des dossiers sans erreur ne déclenche aucune alerte : seule la trace `lecture_document` permet de le retrouver après coup.
- Une alerte e-mail suppose qu'une personne la lise : pas de rotation d'astreinte ni de relance outillées.
- L'adresse e-mail est une variable du dépôt (`ALERT_EMAIL`) ; non renseignée, le déploiement ne se fait pas.

### Trace (commit ou run)

[`infra/main.tf`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/infra/main.tf) (groupe d'actions, deux alertes), règle R7 et son test, [`app/coffre/service.py`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/app/coffre/service.py) et [`api.py`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/app/coffre/api.py) (traces), tests `test_la_lecture_d_un_document_est_tracee` et `test_un_acces_refuse_est_trace` dans le [run](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48095186983). Le déclenchement réel d'une alerte n'a pas été démontré (pas de déploiement Azure à ce stade).

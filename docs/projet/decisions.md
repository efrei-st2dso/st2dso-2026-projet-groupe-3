# Décisions

Les liens « commit » pointent vers le commit [`b00d2e7`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/commit/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a) de la pull request n°1 ; les « run » vers [le run vert de cette PR](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48095186983). Ce qui ne peut s'exécuter qu'après la fusion sur `main` ou avec la configuration Azure est dit comme tel.

## Plateforme retenue (choix libre, justifié)

**GitHub** (dépôt, Actions, GHCR, Dependabot) pour le code et le pipeline ; **Azure** (Container Apps, stockage Blob, Entra ID) et **Terraform** pour l'exécution.

- *Pourquoi* : GitHub Actions parle nativement OIDC à Azure (aucun secret de déploiement), GHCR et la signature sans clé s'y intègrent, et Dependabot, le secret scanning et la protection de branche couvrent E1, E2 et E4 sans outil de plus. Azure apporte des identités managées (aucune clé de stockage) et Entra ID, que les agents d'une entreprise utilisent déjà. Un environnement Container Apps partagé et un état Terraform commun sont fournis par le formateur : le groupe n'a pas à payer ni à opérer un cluster.
- *Écarté* : un PaaS à tableau de bord (secrets saisis à la main, pas d'identité managée) ; un cluster Kubernetes ou des machines à nous (charge d'exploitation disproportionnée pour trois salariés et un développeur de l'ESN) ; un autre cloud public (même modèle, mais il fallait tout reconstruire sans gain pour les exigences).
- *Risque accepté* : dépendance à l'abonnement du formateur, qui a créé les identités du pipeline (`AZURE.md`), et à GitHub, Sigstore et Entra ID comme tiers de confiance.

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
- Les protections de `main` et de l'environnement ont été appliquées le 08/12 avec `scripts/appliquer-protections.sh`, après la première fusion (les contrôles obligatoires devaient exister). Limite : les administrateurs du dépôt peuvent contourner l'approbation de l'environnement `production` (réglage GitHub), et le compte du développeur de l'ESN doit être rétrogradé de « admin » à « write » pour que E1 tienne.

### Trace (commit ou run)

[`.github/CODEOWNERS`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/.github/CODEOWNERS), [`scripts/appliquer-protections.sh`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/scripts/appliquer-protections.sh), [`dependabot.yml`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/.github/dependabot.yml), [`dependabot-auto.yml`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/.github/workflows/dependabot-auto.yml), [`nightly.yml`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/.github/workflows/nightly.yml), job `deploiement` de [`release.yml`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/.github/workflows/release.yml). Activation de Dependabot, du secret scanning et de la fusion automatique sur le dépôt : faite le 08/12 (réglages du dépôt). L'approbation de production et le déploiement ont tourné (voir `chaine.md`).

## 2. Accès du pipeline à la plateforme et secrets (E2)

### Contexte

E2 : aucun secret de production dans le dépôt ni connu d'un développeur. Le pipeline doit pourtant déployer sur Azure, l'API doit lire le stockage, les agents doivent s'authentifier.

### Options étudiées

- A. Un principal de service Azure avec un secret client dans les *secrets* GitHub.
- B. Un coffre de secrets (Key Vault) alimenté puis lu par l'application.
- C. Clé de compte ou SAS pour le stockage, clés d'API par agent.
- D. Aucun secret créé : identité fédérée OIDC pour le pipeline, identité managée pour l'application, jetons Microsoft Entra ID validés par clés publiques pour les agents, signature sans clé.

### Choix

**D**. Le pipeline se connecte à Azure avec un jeton OIDC de courte durée ; deux identités fédérées existent : celle de déploiement n'accepte que le sujet `environment:production` (l'ESN et les PR n'y accèdent pas), celle de plan est en lecture seule. L'API et le job de purge accèdent au stockage par identité managée, avec un rôle limité à ce compte ; le compte n'a pas de clé (`shared_access_key_enabled = false`). Les agents présentent un jeton Entra ID, vérifié (signature, émetteur, audience, expiration) avec les clés publiques du tenant : l'API ne détient rien de secret. Le jeton du lien de candidat n'est jamais stocké, seule son empreinte SHA-256 l'est.

### Options écartées et pourquoi

- A : le secret existe, doit tourner, et il est lisible par quiconque peut écrire un workflow.
- B : déplace le problème (qui lit le coffre ?) et ajoute un composant à protéger pour un service qui n'a rien à y mettre.
- C : une clé de compte ou une SAS donne tout le stockage ; on ne peut pas dire qui l'a vue.

### Risque accepté

- Un workflow modifié et fusionné s'exécute avec les droits de l'identité de déploiement après approbation : d'où CODEOWNERS sur `.github/`, `infra/` et `policy/`, et l'approbation humaine de l'environnement.
- Dépendance totale à Entra ID et à GitHub OIDC : une compromission du tenant ouvre l'API.
- L'identité de déploiement a besoin de pouvoir attribuer des rôles sur le resource group (attribution aux identités managées), donc de droits plus larges que ce que fait l'API.
- Les identités du pipeline sont fournies par le formateur. Il manque l'application Entra ID des agents (`mise-en-service.md`) : le service se déploie, mais aucun agent ne peut encore obtenir de jeton accepté.

### Trace (commit ou run)

[`infra/main.tf`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/infra/main.tf) (stockage sans clé, identités managées, rôles), [`app/coffre/auth.py`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/app/coffre/auth.py) et ses 6 tests (jeton forgé, mauvaise audience, expiré, `alg=none`, échec fermé), règles Rego R3 et R4, Gitleaks et tests verts dans le [run](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48095186983). La connexion OIDC par environnement est utilisée dans `release.yml` : elle a fonctionné au [run de déploiement](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48369810565), sans aucun secret.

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

- Azure Container Apps ne vérifie pas les signatures : le contrôle est dans le pipeline. Quelqu'un qui déploie à la main avec des droits Azure le contourne ; seul le scan de dérive nocturne le verrait, s'il fonctionnait (il est en échec, voir `chaine.md`) (décision 4).
- La signature sans clé publie l'identité du workflow (dépôt, branche) dans un journal de transparence public. Acceptable ici : le dépôt et l'image sont publics.
- La provenance prouve l'origine, pas l'innocuité du code ; le SBOM ne liste pas ce qui n'est pas installé par `apt` ou `pip` (binaire copié à la main).
- La confiance repose sur GitHub et Sigstore.

### Trace (commit ou run)

[`release.yml`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/.github/workflows/release.yml) (job `image`, job `deploiement`), [`policy/coffre.rego`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/policy/coffre.rego) (R5), SBOM produit par le [run de la PR](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48095186983) (artefact `sbom-cyclonedx`). Exécuté sur `main` après la fusion : [run de publication](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48121415027) (tests, Gitleaks, build, Trivy, SBOM, signature, provenance, vérification des trois : tous verts ; le déploiement n'avait pas encore d'accès Azure). Depuis l'accès fourni par le formateur, [le run de déploiement](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48369810565) a vérifié le digest, planifié, contrôlé le plan avec les règles Rego, appliqué et obtenu HTTP 200 sur `/health` (https://projet-g3-coffre.wonderfulcliff-67725120.francecentral.azurecontainerapps.io). Même mécanisme déjà exécuté et prouvé au TP 4 : [signature, attestation et vérification](https://github.com/efrei-st2dso/st2dso-2026-groupe-3/actions/runs/48077408036), [déploiement bloqué sur image non signée](https://github.com/efrei-st2dso/st2dso-2026-groupe-3/actions/runs/48077267437), [déploiement réussi par digest](https://github.com/efrei-st2dso/st2dso-2026-groupe-3/actions/runs/48077797293).

## 4. Décision libre : empêcher une configuration dangereuse et repérer une modification manuelle (E5)

### Contexte

E5 : une configuration dangereuse ne se déploie pas, et une modification à la main est repérée. Un scanner générique ne connaît pas nos règles (par exemple « aucun conteneur public » pour des pièces d'identité).

### Options étudiées

- A. Checkov seul, en non bloquant.
- B. Azure Policy en refus sur l'abonnement.
- C. Règles Rego (Conftest) sur le plan Terraform, bloquantes avant l'apply, plus Checkov bloquant avec exceptions explicites, plus un plan `refresh-only` nocturne pour la dérive.
- D. Relecture humaine du plan.

### Choix

**C**. Six règles propres au service (R1 à R6 : HTTP, TLS, stockage public ou à clé de compte, secret, image sans digest, identité managée) sont testées en CI (11 tests : au moins un refus par règle et un plan sain) et évaluées sur le **plan réel** avant l'apply. Checkov complète avec 7 exceptions écrites et justifiées dans `.checkov.yaml`. Le plan `refresh-only` nocturne ouvre une issue quand l'état et Azure divergent.

### Options écartées et pourquoi

- A : un scanner qui n'arrête rien finit ignoré ; au TP 3, Checkov ratait des réglages que nos règles voient.
- B : plus fort (il bloque aussi les modifications au portail), mais l'identité du groupe n'a des droits que sur son resource group, dans un abonnement partagé.
- D : ne passe pas à l'échelle et ne s'exécute pas la nuit.

### Risque accepté

- Les règles lisent le plan, pas Azure : un réglage non couvert par une règle passe. La couverture est celle des six règles.
- La dérive est repérée la nuit suivante, pas à l'instant : une modification manuelle peut durer jusqu'à 24 h avant d'être signalée.
- Le plan de dérive nocturne échoue : l'identité de lecture fournie ne peut pas rafraîchir les Container Apps (403 sur la lecture des secrets), même en le limitant au stockage. Une modification manuelle n'est donc pas repérée la nuit ; les règles sont évaluées à chaque déploiement.

### Trace (commit ou run)

[`policy/coffre.rego`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/policy/coffre.rego) et [`coffre_test.rego`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/policy/coffre_test.rego), [`.checkov.yaml`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/b00d2e7af5e46211c1c2e9a60f7328b1d87bda3a/.checkov.yaml), `conftest verify` : 12 tests réussis et Checkov bloquant à 0 échec dans le [run](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48095186983). Le premier run, où Checkov remontait 9 échecs, est [ici](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48094751589). Dérive : job `derive` de `nightly.yml` (en échec, voir `chaine.md`).

## 5. Décision libre : protéger les données des candidats dans le service (liens, cloisonnement, conservation)

L'exigence E6 (détection d'une attaque en production) est écartée pour ce projet, sur indication du formateur. La seconde décision libre porte sur ce qui protège réellement les dossiers : le service lui-même.

### Contexte

Le client a déjà subi une fuite de centaines de dossiers par une boîte e-mail compromise. Le service doit donc éviter qu'un lien ou un jeton volé donne accès à plus que nécessaire : le candidat dépose sans compte, l'agent consulte avec son compte Entra ID, et personne d'autre ne doit rien lire.

### Options étudiées

- A. Dépôt direct dans le stockage par un lien signé (SAS) remis au candidat.
- B. Dépôt par l'API avec un jeton aléatoire dans le lien, dont seule l'empreinte est conservée ; accès des agents par leur jeton Entra ID, validé par l'API.
- C. Un compte par candidat dans le service.

### Choix

**B**. Le lien contient un jeton de 256 bits ; seule son empreinte SHA-256 est stockée, donc une lecture du stockage ne permet pas de forger un lien. Le lien expire après 14 jours et se ferme dès la décision. Le type du fichier est vérifié sur son contenu (PDF, PNG, JPEG), la taille est limitée (5 Mo, 10 documents) et le nom de stockage est généré, jamais celui du client. Un agent ne voit que ses dossiers : un dossier d'un autre agent répond 404, comme un dossier absent. Les jetons Entra ID sont vérifiés par signature (RS256), audience et émetteur ; sans configuration, le service refuse tout (échec fermé). Un job quotidien supprime les documents 30 jours après la décision. Le stockage n'a aucune clé de compte : l'accès se fait par identité managée.

### Options écartées et pourquoi

- A : un lien SAS donne un accès direct au stockage, sans contrôle de type de fichier ni de limite, et exigerait une clé de compte ou une délégation que la règle R2 interdit.
- C : alourdit le candidat (création de compte) pour un dépôt ponctuel, et crée des mots de passe à protéger.

### Risque accepté

- Le lien n'est pas lié à une personne : quiconque le possède peut déposer pendant 14 jours (il ne peut rien lire).
- Un dossier qui n'est jamais décidé n'est jamais purgé (la conservation court à partir de la décision).
- La purge supprime les documents, pas la fiche du dossier (nom du candidat et décision restent).
- Le chiffrement du stockage est géré par Microsoft, sans clé propre au client (exception Checkov `CKV2_AZURE_1` justifiée).
- Aucune détection d'attaque en production : E6 est hors périmètre. Seules des traces d'audit structurées (`lecture_document`, `decision`, `acces_refuse`, `lien_inconnu`) permettent une enquête après coup.

### Trace (commit ou run)

[`app/coffre/service.py`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/main/app/coffre/service.py) et [`auth.py`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/main/app/coffre/auth.py), [`infra/main.tf`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/main/infra/main.tf) (stockage sans clé, identités managées), et les 21 tests de [`app/tests/test_coffre.py`](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/blob/main/app/tests/test_coffre.py) (dont `test_le_jeton_du_lien_n_est_pas_stocke_en_clair`, `test_un_autre_agent_ne_voit_ni_ne_lit_le_dossier`, `test_refuse_un_executable_deguise_en_pdf`, `test_lien_expire`, `test_lien_ferme_apres_decision`, `test_purge_apres_30_jours_seulement`, `test_pas_de_purge_sans_decision`) verts dans le [run de la PR](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3/actions/runs/48095186983).

# Menaces

## Périmètre

Méthode du TP 1 : schéma des flux, zones de confiance, STRIDE sur chaque flux, puis priorité = probabilité × impact.

**Dans le périmètre**
- *Service* : l'API du coffre (création de dossier, dépôt par lien, consultation, décision, purge), le stockage des dossiers et des documents, l'authentification des agents.
- *Chaîne de livraison* : le dépôt GitHub, le pipeline GitHub Actions, le registre GHCR, la plateforme Azure (Container Apps, Storage, état Terraform).

**Zones de confiance** : Internet (candidats, attaquants) → API (publique) → stockage (privé, accessible seulement à l'identité de l'API et du job de purge). Côté chaîne : poste du développeur → dépôt → pipeline → registre → Azure.

**Hors périmètre** (confiance accordée) : GitHub, Azure et Microsoft Entra ID en tant que plateformes, les postes de travail des agents, l'envoi du lien au candidat (par l'agent, hors du service).

**Acteurs** : trois développeurs salariés, un développeur de l'ESN (contribue au code, aucun accès à la production), les agents de Portelune, les candidats, un attaquant externe.

Priorité : **P1** = à traiter avant la mise en production, **P2** = traitée mais acceptable si le contrôle est partiel, **P3** = suivie.

## Menaces retenues

| Menace | Cible (service ou chaîne) | Exigence concernée | Priorité | Contrôle qui la couvre |
|---|---|---|---|---|
| **M1** Un agent lit les documents d'un dossier qui n'est pas le sien (énumération d'identifiants, I) | Service | Besoin métier « seul l'agent en charge » | P1 | Tests de cloisonnement (`test_un_autre_agent_ne_voit_ni_ne_lit_le_dossier`) ; réponse 404 identique à un dossier absent ; trace `acces_refuse` |
| **M2** Un jeton d'agent volé ou forgé est rejoué (S) | Service | E2 | P1 | Validation RS256 contre les clés Entra, audience et émetteur imposés, `alg=none` refusé (tests) ; échec fermé sans configuration |
| **M3** Lien de dépôt deviné ou réutilisé, ou dépôt d'un fichier piégé / énorme (T, D) | Service | Besoin métier | P1 | Jeton de 256 bits, seule son empreinte est stockée ; lien valable 14 jours et fermé après décision ; type vérifié par signature (PDF, PNG, JPEG), 5 Mo, 10 documents ; nom de stockage généré |
| **M4** Documents conservés au-delà de 30 jours (I, conformité) | Service | Besoin métier | P2 | Job `purge` quotidien et son test ; trace `purge` |
| **M5** Fuite par le stockage : conteneur public, clé de compte volée, TLS faible (I) | Service | E2, E5 | P1 | Aucune clé de compte, accès par identité managée ; règles Rego R2, R3 ; Checkov |
| **M6** Rafale de requêtes ou de tentatives (force brute, déni de service) (D) | Service | — (E6 écartée) | P2 | Non détectée : risque accepté. Seul le plafond de 2 réplicas limite l'effet |
| **M7** Un développeur (ou celui de l'ESN) fait arriver seul du code malveillant en production (T, E) | Chaîne | E1 | P1 | Protection de `main` + relecture d'un salarié (CODEOWNERS), environnement `production` à relecteurs, ESN sans accès Azure |
| **M8** Un secret de production est lu dans le dépôt, les journaux ou le pipeline (I) | Chaîne | E2 | P1 | Aucun secret créé (OIDC, identités managées, signature sans clé) ; Gitleaks ; secret scanning avec push protection ; règle Rego R4 |
| **M9** Dépendance vulnérable ou compromise, ajoutée ou publiée après coup (T) | Chaîne | E4, E3 | P1 | Dependency review (PR) ; Trivy (build) ; scan nocturne ; Dependabot ; SBOM |
| **M10** Image substituée dans le registre (jeton GHCR volé, tag déplacé) (T) | Chaîne | E3 | P1 | Déploiement par digest ; signature sans clé + provenance vérifiées avant déploiement ; règle Rego R5 |
| **M11** Action GitHub ou outil du pipeline compromis (tag déplacé, binaire remplacé) (T) | Chaîne | E3, E2 | P2 | Actions épinglées par SHA, outils par version + SHA-256, image de base par digest, Dependabot |
| **M12** Configuration dangereuse déployée, ou modification manuelle dans Azure (T) | Chaîne | E5 | P1 | Règles Rego R1 à R6 sur le plan (bloquant), Checkov, `terraform validate` ; plan `refresh-only` nocturne qui ouvre une alerte |
| **M13** L'identité du pipeline est utilisée depuis une PR, une branche ou un fork pour toucher Azure (E) | Chaîne | E1, E2 | P1 | Identifiants fédérés limités à l'environnement `production` ; déploiement seulement sur `main` ; PR sans accès Azure |
| **M14** Une attaque en cours n'est vue par personne (R, répudiation) | Service | — (E6 écartée) | P1, risque accepté | Pas de détection en production (hors périmètre) ; traces d'audit `lecture_document`, `decision`, `acces_refuse` |

#!/usr/bin/env bash
# Applique les réglages du dépôt qui portent E1 : protection de main et environnement de production.
# À lancer une fois, par un administrateur du dépôt, après la fusion de la première pull request
# (les contrôles obligatoires doivent déjà exister).
#
#   SALARIES="login1 login2 login3" scripts/appliquer-protections.sh
#
# SALARIES : les développeurs salariés de Portelune, seuls relecteurs de la production.
# Le développeur de l'ESN n'y figure pas : il écrit du code, il n'approuve ni ne déploie.
set -euo pipefail

: "${SALARIES:?Renseigner SALARIES, par exemple SALARIES=\"alice bob chloe\"}"
REPO="${REPO:-efrei-st2dso/st2dso-2026-projet-groupe-3}"

echo "Protection de main"
gh api -X PUT "repos/$REPO/branches/main/protection" --input - <<JSON
{
  "required_status_checks": {
    "strict": true,
    "contexts": [
      "Tests de l'application",
      "Gitleaks (secrets dans l'historique)",
      "Revue des dépendances ajoutées",
      "Image (build, scan, SBOM)",
      "Infrastructure (format, validation, scanner, règles)"
    ]
  },
  "enforce_admins": true,
  "required_pull_request_reviews": {
    "required_approving_review_count": 1,
    "require_code_owner_reviews": true,
    "dismiss_stale_reviews": true,
    "require_last_push_approval": true
  },
  "restrictions": null,
  "required_linear_history": true,
  "allow_force_pushes": false,
  "allow_deletions": false
}
JSON

echo "Environnement production (relecteurs : $SALARIES)"
ids=()
for login in $SALARIES; do
  ids+=("{\"type\":\"User\",\"id\":$(gh api "users/$login" --jq .id)}")
done
reviewers=$(IFS=,; echo "${ids[*]}")
gh api -X PUT "repos/$REPO/environments/production" --input - <<JSON
{
  "reviewers": [$reviewers],
  "prevent_self_review": true,
  "can_admins_bypass": false,
  "deployment_branch_policy": {"protected_branches": true, "custom_branch_policies": false}
}
JSON

echo "Environnement derive (lecture seule, sans relecteur)"
gh api -X PUT "repos/$REPO/environments/derive" --input - <<JSON
{"deployment_branch_policy": {"protected_branches": true, "custom_branch_policies": false}}
JSON

echo "Alertes et corrections automatiques de dépendances, fusion automatique"
gh api -X PUT "repos/$REPO/vulnerability-alerts"
gh api -X PUT "repos/$REPO/automated-security-fixes"
gh api -X PATCH "repos/$REPO" -F allow_auto_merge=true -F delete_branch_on_merge=true > /dev/null
echo "Terminé."

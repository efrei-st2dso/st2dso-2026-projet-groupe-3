#!/usr/bin/env bash
# Installe les outils de contrôle du pipeline : version précise et somme SHA-256 vérifiée pour chaque binaire.
# Usage : scripts/install-outils.sh gitleaks trivy conftest
set -euo pipefail

GITLEAKS_VERSION="8.30.1"
GITLEAKS_SHA256="551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb"
TRIVY_VERSION="0.76.2"
TRIVY_SHA256="bc0fc726e017b8927a62b2d3531d7a84ee01769daf5c99ed866dced54089fdbf"
CONFTEST_VERSION="0.71.1"
CONFTEST_SHA256="c3f6b2a753bd56e377a1e51a95ae3e057f926f2e9139f7d5b5dfbbaf810f7985"

BIN="${RUNNER_TEMP:-/tmp}/bin"
mkdir -p "$BIN"
TMP="$(mktemp -d)"

installer() { # nom url sha256 binaire
  curl -fsSL -o "$TMP/$1.tgz" "$2"
  echo "$3  $TMP/$1.tgz" | sha256sum -c -
  tar -xzf "$TMP/$1.tgz" -C "$BIN" "$4"
}

for outil in "$@"; do
  case "$outil" in
    gitleaks) installer gitleaks "https://github.com/gitleaks/gitleaks/releases/download/v${GITLEAKS_VERSION}/gitleaks_${GITLEAKS_VERSION}_linux_x64.tar.gz" "$GITLEAKS_SHA256" gitleaks ;;
    trivy) installer trivy "https://github.com/aquasecurity/trivy/releases/download/v${TRIVY_VERSION}/trivy_${TRIVY_VERSION}_Linux-64bit.tar.gz" "$TRIVY_SHA256" trivy ;;
    conftest) installer conftest "https://github.com/open-policy-agent/conftest/releases/download/v${CONFTEST_VERSION}/conftest_${CONFTEST_VERSION}_Linux_x86_64.tar.gz" "$CONFTEST_SHA256" conftest ;;
    *) echo "outil inconnu : $outil" >&2; exit 1 ;;
  esac
done

rm -rf "$TMP"
[ -n "${GITHUB_PATH:-}" ] && echo "$BIN" >> "$GITHUB_PATH"
exit 0

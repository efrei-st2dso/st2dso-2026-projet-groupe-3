# Image de base officielle, épinglée par digest (le tag reste lisible).
FROM python:3.15.2-slim-bookworm@sha256:498829c717b1e59fc42f0e7865eafe4e04ca0f70a3769d4ae70ba218df54507c

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Correctifs de sécurité Debian publiés depuis la construction de l'image de base (le rapport Trivy du
# 08/12 en montrait trois : libpam-modules, libzstd1, zlib1g). La reproductibilité est portée par le digest
# de l'image de base et par le SBOM de chaque build.
RUN apt-get update \
    && apt-get -y --no-install-recommends upgrade \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /srv

COPY requirements.txt .
RUN pip install -r requirements.txt

# Uniquement le code d'exécution : ni tests, ni documentation.
COPY coffre ./coffre

# Utilisateur sans privilèges, sans shell ni répertoire personnel.
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin coffre
USER 10001

EXPOSE 8000

# L'API par défaut ; la purge planifiée utilise la même image : python -m coffre.purge
CMD ["uvicorn", "coffre.api:app", "--host", "0.0.0.0", "--port", "8000"]

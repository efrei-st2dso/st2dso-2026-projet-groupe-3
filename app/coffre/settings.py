"""Configuration lue dans l'environnement. Aucun secret : l'accès au stockage passe par l'identité managée."""
import os

STORAGE_ACCOUNT_URL = os.environ.get("STORAGE_ACCOUNT_URL", "")
DATA_DIR = os.environ.get("DATA_DIR", "/tmp/coffre")
PUBLIC_BASE_URL = os.environ.get("PUBLIC_BASE_URL", "http://localhost:8000")

# Authentification des agents : jeton Microsoft Entra ID (valeurs publiques, pas de secret).
AUTH_TENANT_ID = os.environ.get("AUTH_TENANT_ID", "")
AUTH_AUDIENCE = os.environ.get("AUTH_AUDIENCE", "")

MAX_DOCUMENT_OCTETS = 5 * 1024 * 1024
MAX_DOCUMENTS_PAR_DOSSIER = 10
VALIDITE_LIEN_JOURS = 14
CONSERVATION_APRES_DECISION_JOURS = 30

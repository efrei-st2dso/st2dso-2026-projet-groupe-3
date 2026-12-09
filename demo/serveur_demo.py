"""Serveur de démonstration : le vrai code de l'API, avec un faux émetteur Entra ID local.

POUR LA DÉMO UNIQUEMENT. En production, la clé qui signe les jetons est celle du tenant Entra ID (auth.py).
Ici une clé RSA éphémère est générée, sa partie privée est écrite dans un fichier pour que le scénario
fabrique des jetons d'agents, et la vérification de signature de l'API est branchée sur sa partie publique.

Usage (depuis la racine du dépôt) :
    python demo/serveur_demo.py <dossier_de_donnees> <fichier_cle_privee> [port]
"""
import os
import sys
from pathlib import Path

donnees, fichier_cle = Path(sys.argv[1]), Path(sys.argv[2])
port = int(sys.argv[3]) if len(sys.argv) > 3 else 8765

os.environ.update(
    AUTH_TENANT_ID="tenant-demo",
    AUTH_AUDIENCE="api://coffre-demo",
    DATA_DIR=str(donnees),
    PUBLIC_BASE_URL=f"http://127.0.0.1:{port}",
)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

import uvicorn  # noqa: E402
from cryptography.hazmat.primitives import serialization  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import rsa  # noqa: E402

from coffre import auth  # noqa: E402
from coffre.api import app  # noqa: E402

cle = rsa.generate_private_key(public_exponent=65537, key_size=2048)
fichier_cle.write_bytes(
    cle.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    )
)
auth.cle_de_signature = lambda token: cle.public_key()

# Interface Swagger, démo uniquement : la production la désactive (api.py).
from fastapi.openapi.docs import get_swagger_ui_html  # noqa: E402
from fastapi.openapi.utils import get_openapi  # noqa: E402



def _schema():
    s = get_openapi(title=app.title, version="demo", routes=app.routes)
    s.setdefault("components", {})["securitySchemes"] = {"jeton": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT Entra ID"}}
    for chemin, ops in s["paths"].items():
        if not chemin.startswith("/dossiers"):
            continue
        for op in ops.values():
            op["security"] = [{"jeton": []}]
    return s


app.add_api_route("/openapi.json", _schema, include_in_schema=False)
app.add_api_route("/docs", lambda: get_swagger_ui_html(openapi_url="/openapi.json", title=app.title), include_in_schema=False)

uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")

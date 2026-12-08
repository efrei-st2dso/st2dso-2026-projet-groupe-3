"""Authentification des agents : jeton Microsoft Entra ID (JWT RS256) vérifié avec les clés publiques du tenant.

Sans AUTH_TENANT_ID ni AUTH_AUDIENCE, tout accès agent est refusé (échec fermé).
"""
import functools
import logging

import jwt
from fastapi import Header, HTTPException

from . import settings

journal = logging.getLogger("coffre.securite")


@functools.lru_cache(maxsize=1)
def _jwks() -> jwt.PyJWKClient:
    url = f"https://login.microsoftonline.com/{settings.AUTH_TENANT_ID}/discovery/v2.0/keys"
    return jwt.PyJWKClient(url, cache_keys=True)


def cle_de_signature(token: str):
    return _jwks().get_signing_key_from_jwt(token).key


def agent_courant(authorization: str | None = Header(default=None)) -> str:
    """Retourne l'identifiant (oid) de l'agent, ou refuse la requête."""
    if not settings.AUTH_TENANT_ID or not settings.AUTH_AUDIENCE:
        raise HTTPException(503, "authentification non configurée")
    if not authorization or not authorization.lower().startswith("bearer "):
        journal.warning("evenement_securite=auth_absente")
        raise HTTPException(401, "jeton manquant")
    token = authorization[7:].strip()
    try:
        claims = jwt.decode(
            token,
            cle_de_signature(token),
            algorithms=["RS256"],
            audience=settings.AUTH_AUDIENCE,
            issuer=f"https://login.microsoftonline.com/{settings.AUTH_TENANT_ID}/v2.0",
            options={"require": ["exp", "iss", "aud", "oid"]},
        )
    except Exception:  # noqa: BLE001 - tout échec de vérification est un refus, sans détail au client
        journal.warning("evenement_securite=auth_invalide")
        raise HTTPException(401, "jeton invalide") from None
    return claims["oid"]

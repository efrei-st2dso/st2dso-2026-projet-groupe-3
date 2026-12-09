"""Fabrique les jetons d'agents de la démo, signés par la clé éphémère du serveur de démo.

Usage : python demo/jetons.py <fichier_cle_privee> <sortie.json>
"""
import json
import sys
import time
from pathlib import Path

import jwt

cle = Path(sys.argv[1]).read_bytes()


def jeton(oid):
    return jwt.encode(
        {"oid": oid, "aud": "api://coffre-demo", "iss": "https://login.microsoftonline.com/tenant-demo/v2.0", "exp": int(time.time()) + 1800},
        cle, algorithm="RS256",
    )


Path(sys.argv[2]).write_text(json.dumps({"agent1": jeton("agent-1"), "agent2": jeton("agent-2")}), encoding="utf-8")

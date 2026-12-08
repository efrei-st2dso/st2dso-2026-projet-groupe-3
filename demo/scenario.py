"""Scénario de démonstration joué contre le serveur de démo. Écrit les échanges réels dans un fichier JSON.

Usage : python demo/scenario.py <fichier_cle_privee> <dossier_de_donnees> <sortie.json> [port]
Les documents sont des documents de test.
"""
import json
import sys
import time
from datetime import timedelta
from pathlib import Path

import httpx
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

cle_privee = Path(sys.argv[1]).read_bytes()
donnees = Path(sys.argv[2])
sortie = Path(sys.argv[3])
port = int(sys.argv[4]) if len(sys.argv) > 4 else 8765
base = f"http://127.0.0.1:{port}"

PDF = b"%PDF-1.4\n%piece justificative de test\n"
etapes = []


def jeton(oid, cle=cle_privee, **surcharge):
    claims = {
        "oid": oid,
        "aud": "api://coffre-demo",
        "iss": "https://login.microsoftonline.com/tenant-demo/v2.0",
        "exp": int(time.time()) + 600,
    } | surcharge
    return jwt.encode(claims, cle, algorithm="RS256")


def court(texte, n=70):
    return texte if len(texte) <= n else texte[: n - 1] + "…"


def jouer(titre, acteur, commande, reponse, note=""):
    corps = reponse.text if reponse.headers.get("content-type", "").startswith("application/json") else f"<{len(reponse.content)} octets, {reponse.headers.get('content-type')}>"
    try:
        corps = json.dumps(reponse.json(), ensure_ascii=False, indent=1)
    except Exception:  # noqa: BLE001
        pass
    etapes.append({"titre": titre, "acteur": acteur, "commande": commande, "statut": reponse.status_code, "corps": corps, "note": note})
    print(f"{reponse.status_code} {titre}")
    return reponse


agent1 = {"Authorization": f"Bearer {jeton('agent-1')}"}
agent2 = {"Authorization": f"Bearer {jeton('agent-2')}"}

with httpx.Client(base_url=base) as c:
    jouer("Le service répond", "—", "GET /health", c.get("/health"))

    r = jouer("L'agent crée une demande de dossier", "Agent 1", 'POST /dossiers {"candidat": "Camille Test"}  (jeton Entra ID)',
              c.post("/dossiers", json={"candidat": "Camille Test"}, headers=agent1))
    dossier = r.json()
    lien = dossier["lien_depot"]
    chemin = "/depot/" + lien.rsplit("/", 1)[1]

    jouer("Le candidat ouvre son lien, sans compte", "Candidat", f"GET {court(chemin, 40)}", c.get(chemin))
    jouer("Le candidat dépose une pièce (PDF)", "Candidat", f"POST {court(chemin, 40)}  fichier=cni.pdf",
          c.post(chemin, files={"fichier": ("cni.pdf", PDF, "application/pdf")}))
    jouer("Un exécutable renommé en .pdf est refusé", "Candidat", f"POST {court(chemin, 40)}  fichier=facture.pdf (en réalité un .exe)",
          c.post(chemin, files={"fichier": ("facture.pdf", b"MZ\x90\x00 programme", "application/pdf")}),
          "Le type est vérifié sur le contenu, pas sur le nom")

    d = c.get(f"/dossiers/{dossier['id']}", headers=agent1)
    jouer("L'agent en charge consulte le dossier", "Agent 1", f"GET /dossiers/{court(dossier['id'], 12)}", d)
    doc_id = d.json()["documents"][0]["id"]
    jouer("L'agent télécharge la pièce", "Agent 1", f"GET /dossiers/…/documents/{court(doc_id, 12)}",
          c.get(f"/dossiers/{dossier['id']}/documents/{doc_id}", headers=agent1))

    jouer("Un autre agent ne voit pas le dossier", "Agent 2", f"GET /dossiers/{court(dossier['id'], 12)}",
          c.get(f"/dossiers/{dossier['id']}", headers=agent2), "404, comme si le dossier n'existait pas")
    jouer("Sans jeton", "Inconnu", "GET /dossiers", c.get("/dossiers"))
    cle_pirate = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    faux = jwt.encode({"oid": "agent-1", "aud": "api://coffre-demo", "iss": "https://login.microsoftonline.com/tenant-demo/v2.0", "exp": int(time.time()) + 600}, cle_pirate, algorithm="RS256")
    jouer("Jeton forgé avec une autre clé", "Attaquant", "GET /dossiers  (jeton signé par une clé inconnue)",
          c.get("/dossiers", headers={"Authorization": f"Bearer {faux}"}))

    jouer("L'agent décide : retenu", "Agent 1", f"POST /dossiers/{court(dossier['id'], 12)}/decision  retenu",
          c.post(f"/dossiers/{dossier['id']}/decision", json={"decision": "retenu"}, headers=agent1))
    jouer("Une seconde décision est refusée", "Agent 1", "POST …/decision  non_retenu",
          c.post(f"/dossiers/{dossier['id']}/decision", json={"decision": "non_retenu"}, headers=agent1))
    jouer("Le lien de dépôt est fermé après la décision", "Candidat", f"POST {court(chemin, 40)}",
          c.post(chemin, files={"fichier": ("cni2.pdf", PDF, "application/pdf")}))

# Purge : 31 jours après la décision (le temps est avancé dans ce processus, les fichiers sont ceux du serveur).
import os  # noqa: E402

os.environ["DATA_DIR"] = str(donnees)
from coffre import service, settings  # noqa: E402

settings.DATA_DIR = str(donnees)
avant = sorted(str(p.relative_to(donnees)) for p in (donnees / "documents").rglob("*") if p.is_file())
service.purger(service.maintenant() + timedelta(days=29))
j29 = sorted(str(p.relative_to(donnees)) for p in (donnees / "documents").rglob("*") if p.is_file())
n = service.purger(service.maintenant() + timedelta(days=31))
apres = sorted(str(p.relative_to(donnees)) for p in (donnees / "documents").rglob("*") if p.is_file())
etapes.append({
    "titre": "Les documents sont supprimés 30 jours après la décision", "acteur": "Job de purge",
    "commande": "python -m coffre.purge   (jour 29, puis jour 31)", "statut": 0,
    "corps": f"jour 29 : {len(j29)} document(s) conservé(s)\njour 31 : {n} dossier purgé, {len(apres)} document restant\n(avant : {len(avant)} document)",
    "note": "",
})
print("purge", len(avant), len(j29), len(apres))
sortie.write_text(json.dumps(etapes, ensure_ascii=False, indent=1), encoding="utf-8")

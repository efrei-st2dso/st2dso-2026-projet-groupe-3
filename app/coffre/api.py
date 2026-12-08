"""API du coffre de documents Portelune."""
import logging

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from . import auth, service, settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")

app = FastAPI(title="Coffre Portelune", docs_url=None, redoc_url=None, openapi_url=None)


class NouvelleDemande(BaseModel):
    candidat: str = Field(min_length=1, max_length=100)


class Decision(BaseModel):
    decision: str = Field(pattern="^(retenu|non_retenu)$")


def _public(d: dict) -> dict:
    return {k: d[k] for k in ("id", "candidat", "statut", "cree_le", "decide_le")} | {
        "documents": [{"id": x["id"], "nom": x["nom"], "type": x["type"], "taille": x["taille"]} for x in d["documents"]]
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/dossiers", status_code=201)
def creer(demande: NouvelleDemande, agent: str = Depends(auth.agent_courant)):
    dossier, token = service.creer_dossier(agent, demande.candidat)
    return _public(dossier) | {"lien_depot": f"{settings.PUBLIC_BASE_URL}/depot/{token}"}


@app.get("/dossiers")
def lister(agent: str = Depends(auth.agent_courant)):
    return [_public(d) for d in service.dossiers_de(agent)]


@app.get("/dossiers/{dossier_id}")
def lire(dossier_id: str, agent: str = Depends(auth.agent_courant)):
    d = service.dossier_de_agent(dossier_id, agent)
    if d is None:
        raise HTTPException(404, "dossier introuvable")
    return _public(d)


@app.get("/dossiers/{dossier_id}/documents/{doc_id}")
def document(dossier_id: str, doc_id: str, agent: str = Depends(auth.agent_courant)):
    d = service.dossier_de_agent(dossier_id, agent)
    resultat = service.lire_document(d, doc_id) if d else None
    if resultat is None:
        raise HTTPException(404, "document introuvable")
    contenu, mime = resultat
    # Trace d'audit : qui a lu quel document (une lecture de masse est un signal d'attaque).
    service.journal.info("evenement_audit=lecture_document agent=%s dossier=%s document=%s", agent, dossier_id, doc_id)
    return Response(contenu, media_type=mime, headers={"Content-Disposition": "attachment", "Cache-Control": "no-store"})


@app.post("/dossiers/{dossier_id}/decision")
def decider(dossier_id: str, corps: Decision, agent: str = Depends(auth.agent_courant)):
    d = service.dossier_de_agent(dossier_id, agent)
    if d is None:
        raise HTTPException(404, "dossier introuvable")
    try:
        return _public(service.decider(d, corps.decision))
    except ValueError as erreur:
        raise HTTPException(409, str(erreur)) from None


@app.get("/depot/{token}")
def verifier_lien(token: str):
    d = service.dossier_du_lien(token)
    if d is None:
        raise HTTPException(404, "lien invalide ou expiré")
    return {"candidat": d["candidat"], "documents_deposes": len(d["documents"])}


@app.post("/depot/{token}", status_code=201)
async def deposer(token: str, fichier: UploadFile = File(...)):
    contenu = await fichier.read(settings.MAX_DOCUMENT_OCTETS + 1)
    try:
        d = service.deposer(token, fichier.filename or "document", contenu)
    except LookupError:
        raise HTTPException(404, "lien invalide ou expiré") from None
    except ValueError as erreur:
        raise HTTPException(422, str(erreur)) from None
    return {"documents_deposes": len(d["documents"])}

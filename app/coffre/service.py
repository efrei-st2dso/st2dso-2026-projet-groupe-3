"""Règles métier du coffre : dossiers, liens de dépôt, documents, décision, suppression."""
import hashlib
import json
import logging
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from . import settings, storage

journal = logging.getLogger("coffre.securite")

TYPES = {
    b"%PDF-": ("application/pdf", "pdf"),
    b"\x89PNG\r\n\x1a\n": ("image/png", "png"),
    b"\xff\xd8\xff": ("image/jpeg", "jpg"),
}


def maintenant() -> datetime:
    return datetime.now(timezone.utc)


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _lire(dossier_id: str) -> dict | None:
    brut = storage.get(storage.DOSSIERS, f"{dossier_id}.json")
    return json.loads(brut) if brut else None


def _ecrire(dossier: dict) -> None:
    storage.put(storage.DOSSIERS, f"{dossier['id']}.json", json.dumps(dossier).encode())


def creer_dossier(agent: str, candidat: str) -> tuple[dict, str]:
    """Crée un dossier. Le jeton du lien n'est jamais stocké : seule son empreinte l'est."""
    token = secrets.token_urlsafe(32)
    expire = maintenant() + timedelta(days=settings.VALIDITE_LIEN_JOURS)
    dossier = {
        "id": uuid.uuid4().hex,
        "agent": agent,
        "candidat": candidat,
        "statut": "en_attente",
        "cree_le": maintenant().isoformat(),
        "documents": [],
        "decide_le": None,
    }
    _ecrire(dossier)
    storage.put(
        storage.JETONS,
        _hash(token),
        json.dumps({"dossier": dossier["id"], "expire": expire.isoformat()}).encode(),
    )
    return dossier, token


def dossiers_de(agent: str) -> list[dict]:
    resultats = []
    for nom in storage.names(storage.DOSSIERS):
        d = _lire(nom.removesuffix(".json"))
        if d and d["agent"] == agent:
            resultats.append(d)
    return resultats


def dossier_de_agent(dossier_id: str, agent: str) -> dict | None:
    """Seul l'agent en charge lit un dossier. Un autre agent obtient le même résultat qu'un dossier absent."""
    d = _lire(dossier_id)
    if d is None or d["agent"] != agent:
        journal.warning("evenement_securite=acces_refuse dossier=%s", dossier_id)
        return None
    return d


def dossier_du_lien(token: str) -> dict | None:
    brut = storage.get(storage.JETONS, _hash(token))
    if brut is None:
        journal.warning("evenement_securite=lien_inconnu")
        return None
    lien = json.loads(brut)
    if datetime.fromisoformat(lien["expire"]) < maintenant():
        journal.warning("evenement_securite=lien_expire")
        return None
    d = _lire(lien["dossier"])
    if d is None or d["statut"] not in ("en_attente", "depose"):
        return None
    return d


def type_reconnu(contenu: bytes) -> tuple[str, str] | None:
    for signature, resultat in TYPES.items():
        if contenu.startswith(signature):
            return resultat
    return None


def deposer(token: str, nom_original: str, contenu: bytes) -> dict:
    d = dossier_du_lien(token)
    if d is None:
        raise LookupError("lien invalide")
    if len(contenu) > settings.MAX_DOCUMENT_OCTETS:
        raise ValueError("document trop volumineux")
    if len(d["documents"]) >= settings.MAX_DOCUMENTS_PAR_DOSSIER:
        raise ValueError("nombre maximal de documents atteint")
    reconnu = type_reconnu(contenu)
    if reconnu is None:
        journal.warning("evenement_securite=depot_type_refuse")
        raise ValueError("format refusé (PDF, PNG ou JPEG uniquement)")
    mime, extension = reconnu
    doc_id = uuid.uuid4().hex
    # Le nom de stockage est généré : le nom fourni par le candidat n'est jamais utilisé comme chemin.
    storage.put(storage.DOCUMENTS, f"{d['id']}/{doc_id}.{extension}", contenu)
    d["documents"].append(
        {"id": doc_id, "nom": nom_original[:100], "type": mime, "extension": extension, "taille": len(contenu)}
    )
    d["statut"] = "depose"
    _ecrire(d)
    return d


def lire_document(dossier: dict, doc_id: str) -> tuple[bytes, str] | None:
    for doc in dossier["documents"]:
        if doc["id"] == doc_id:
            contenu = storage.get(storage.DOCUMENTS, f"{dossier['id']}/{doc_id}.{doc['extension']}")
            return (contenu, doc["type"]) if contenu is not None else None
    return None


def decider(dossier: dict, decision: str) -> dict:
    if dossier["statut"] in ("retenu", "non_retenu"):
        raise ValueError("décision déjà prise")
    dossier["statut"] = decision
    dossier["decide_le"] = maintenant().isoformat()
    _ecrire(dossier)
    journal.info("evenement_audit=decision dossier=%s decision=%s", dossier["id"], decision)
    return dossier


def purger(reference: datetime | None = None) -> int:
    """Supprime les documents des dossiers décidés depuis plus de 30 jours. Retourne le nombre de dossiers purgés."""
    reference = reference or maintenant()
    limite = reference - timedelta(days=settings.CONSERVATION_APRES_DECISION_JOURS)
    purges = 0
    for nom in storage.names(storage.DOSSIERS):
        d = _lire(nom.removesuffix(".json"))
        if not d or not d["decide_le"] or not d["documents"]:
            continue
        if datetime.fromisoformat(d["decide_le"]) <= limite:
            for doc in d["documents"]:
                storage.delete(storage.DOCUMENTS, f"{d['id']}/{doc['id']}.{doc['extension']}")
            d["documents"] = []
            _ecrire(d)
            journal.info("evenement_audit=purge dossier=%s", d["id"])
            purges += 1
    return purges

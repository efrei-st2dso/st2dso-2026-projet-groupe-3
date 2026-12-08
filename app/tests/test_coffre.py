import time
from datetime import timedelta

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from coffre import auth, service, settings
from coffre.api import app

TENANT = "tenant-test"
AUDIENCE = "api://coffre-test"
PDF = b"%PDF-1.4\n%document de test\n"
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 20

CLE = rsa.generate_private_key(public_exponent=65537, key_size=2048)
AUTRE_CLE = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def jeton(oid="agent-1", cle=CLE, **surcharge):
    claims = {
        "oid": oid,
        "aud": AUDIENCE,
        "iss": f"https://login.microsoftonline.com/{TENANT}/v2.0",
        "exp": int(time.time()) + 600,
    } | surcharge
    return jwt.encode(claims, cle, algorithm="RS256")


def entetes(oid="agent-1", **kw):
    return {"Authorization": f"Bearer {jeton(oid, **kw)}"}


@pytest.fixture(autouse=True)
def environnement(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr(settings, "STORAGE_ACCOUNT_URL", "")
    monkeypatch.setattr(settings, "AUTH_TENANT_ID", TENANT)
    monkeypatch.setattr(settings, "AUTH_AUDIENCE", AUDIENCE)
    monkeypatch.setattr(auth, "cle_de_signature", lambda token: CLE.public_key())


@pytest.fixture
def client():
    return TestClient(app)


def creer(client, oid="agent-1", candidat="Camille Test"):
    r = client.post("/dossiers", json={"candidat": candidat}, headers=entetes(oid))
    assert r.status_code == 201
    return r.json()


def jeton_du_lien(reponse):
    return reponse["lien_depot"].rsplit("/", 1)[1]


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


# --- E1/E2 : authentification des agents -----------------------------------------------------

def test_refuse_sans_jeton(client):
    assert client.get("/dossiers").status_code == 401


def test_refuse_jeton_signe_par_une_autre_cle(client):
    r = client.get("/dossiers", headers=entetes(cle=AUTRE_CLE))
    assert r.status_code == 401


def test_refuse_mauvaise_audience(client):
    r = client.get("/dossiers", headers=entetes(aud="api://autre"))
    assert r.status_code == 401


def test_refuse_jeton_expire(client):
    r = client.get("/dossiers", headers=entetes(exp=int(time.time()) - 10))
    assert r.status_code == 401


def test_refuse_algorithme_none(client):
    forge = jwt.encode({"oid": "agent-1", "aud": AUDIENCE, "exp": int(time.time()) + 60}, None, algorithm="none")
    assert client.get("/dossiers", headers={"Authorization": f"Bearer {forge}"}).status_code == 401


def test_echec_ferme_si_authentification_non_configuree(client, monkeypatch):
    monkeypatch.setattr(settings, "AUTH_TENANT_ID", "")
    assert client.get("/dossiers", headers=entetes()).status_code == 503


# --- Parcours du service ---------------------------------------------------------------------

def test_parcours_complet(client):
    dossier = creer(client)
    token = jeton_du_lien(dossier)
    assert client.get(f"/depot/{token}").json()["candidat"] == "Camille Test"

    r = client.post(f"/depot/{token}", files={"fichier": ("cni.pdf", PDF, "application/pdf")})
    assert r.status_code == 201 and r.json()["documents_deposes"] == 1

    detail = client.get(f"/dossiers/{dossier['id']}", headers=entetes()).json()
    assert detail["statut"] == "depose"
    doc_id = detail["documents"][0]["id"]
    contenu = client.get(f"/dossiers/{dossier['id']}/documents/{doc_id}", headers=entetes())
    assert contenu.content == PDF and contenu.headers["content-type"] == "application/pdf"

    r = client.post(f"/dossiers/{dossier['id']}/decision", json={"decision": "retenu"}, headers=entetes())
    assert r.json()["statut"] == "retenu"
    assert client.post(f"/dossiers/{dossier['id']}/decision", json={"decision": "non_retenu"}, headers=entetes()).status_code == 409


def test_le_jeton_du_lien_n_est_pas_stocke_en_clair(client, tmp_path):
    token = jeton_du_lien(creer(client))
    for fichier in tmp_path.rglob("*"):
        if fichier.is_file():
            assert token not in fichier.read_text(errors="ignore") and token not in fichier.name


# --- Cloisonnement : seul l'agent en charge lit les documents --------------------------------

def test_un_autre_agent_ne_voit_ni_ne_lit_le_dossier(client):
    dossier = creer(client, oid="agent-1")
    client.post(f"/depot/{jeton_du_lien(dossier)}", files={"fichier": ("a.pdf", PDF, "application/pdf")})
    doc_id = client.get(f"/dossiers/{dossier['id']}", headers=entetes("agent-1")).json()["documents"][0]["id"]

    assert client.get("/dossiers", headers=entetes("agent-2")).json() == []
    assert client.get(f"/dossiers/{dossier['id']}", headers=entetes("agent-2")).status_code == 404
    assert client.get(f"/dossiers/{dossier['id']}/documents/{doc_id}", headers=entetes("agent-2")).status_code == 404
    assert client.post(f"/dossiers/{dossier['id']}/decision", json={"decision": "retenu"}, headers=entetes("agent-2")).status_code == 404


def test_la_lecture_d_un_document_est_tracee(client, caplog):
    dossier = creer(client)
    client.post(f"/depot/{jeton_du_lien(dossier)}", files={"fichier": ("a.pdf", PDF, "application/pdf")})
    doc_id = client.get(f"/dossiers/{dossier['id']}", headers=entetes()).json()["documents"][0]["id"]
    with caplog.at_level("INFO", logger="coffre.securite"):
        client.get(f"/dossiers/{dossier['id']}/documents/{doc_id}", headers=entetes())
    assert "evenement_audit=lecture_document agent=agent-1" in caplog.text


def test_un_acces_refuse_est_trace(client, caplog):
    dossier = creer(client, oid="agent-1")
    with caplog.at_level("WARNING", logger="coffre.securite"):
        client.get(f"/dossiers/{dossier['id']}", headers=entetes("agent-2"))
    assert "evenement_securite=acces_refuse" in caplog.text


# --- Dépôt par le candidat -------------------------------------------------------------------

def test_lien_inconnu(client):
    assert client.get("/depot/inconnu").status_code == 404
    assert client.post("/depot/inconnu", files={"fichier": ("a.pdf", PDF, "application/pdf")}).status_code == 404


def test_lien_expire(client, monkeypatch):
    token = jeton_du_lien(creer(client))
    futur = service.maintenant() + timedelta(days=settings.VALIDITE_LIEN_JOURS + 1)
    monkeypatch.setattr(service, "maintenant", lambda: futur)
    assert client.get(f"/depot/{token}").status_code == 404


def test_lien_ferme_apres_decision(client):
    dossier = creer(client)
    token = jeton_du_lien(dossier)
    client.post(f"/dossiers/{dossier['id']}/decision", json={"decision": "non_retenu"}, headers=entetes())
    assert client.post(f"/depot/{token}", files={"fichier": ("a.pdf", PDF, "application/pdf")}).status_code == 404


def test_refuse_un_executable_deguise_en_pdf(client):
    token = jeton_du_lien(creer(client))
    r = client.post(f"/depot/{token}", files={"fichier": ("facture.pdf", b"MZ\x90\x00 exe", "application/pdf")})
    assert r.status_code == 422


def test_refuse_document_trop_gros(client, monkeypatch):
    monkeypatch.setattr(settings, "MAX_DOCUMENT_OCTETS", 100)
    token = jeton_du_lien(creer(client))
    r = client.post(f"/depot/{token}", files={"fichier": ("a.pdf", PDF + b"0" * 200, "application/pdf")})
    assert r.status_code == 422


def test_limite_du_nombre_de_documents(client, monkeypatch):
    monkeypatch.setattr(settings, "MAX_DOCUMENTS_PAR_DOSSIER", 2)
    token = jeton_du_lien(creer(client))
    codes = [client.post(f"/depot/{token}", files={"fichier": ("a.png", PNG, "image/png")}).status_code for _ in range(3)]
    assert codes == [201, 201, 422]


def test_nom_de_fichier_malveillant_n_atteint_pas_le_disque(client, tmp_path):
    token = jeton_du_lien(creer(client))
    r = client.post(f"/depot/{token}", files={"fichier": ("../../evasion.pdf", PDF, "application/pdf")})
    assert r.status_code == 201
    assert not list(tmp_path.parent.glob("evasion*")) and not list(tmp_path.rglob("evasion*"))


# --- Suppression 30 jours après la décision --------------------------------------------------

def test_purge_apres_30_jours_seulement(client, tmp_path):
    dossier = creer(client)
    client.post(f"/depot/{jeton_du_lien(dossier)}", files={"fichier": ("a.pdf", PDF, "application/pdf")})
    client.post(f"/dossiers/{dossier['id']}/decision", json={"decision": "retenu"}, headers=entetes())

    assert service.purger(service.maintenant() + timedelta(days=29)) == 0
    assert list((tmp_path / "documents").rglob("*.pdf"))

    assert service.purger(service.maintenant() + timedelta(days=31)) == 1
    assert not list((tmp_path / "documents").rglob("*.pdf"))
    assert client.get(f"/dossiers/{dossier['id']}", headers=entetes()).json()["documents"] == []


def test_pas_de_purge_sans_decision(client, tmp_path):
    dossier = creer(client)
    client.post(f"/depot/{jeton_du_lien(dossier)}", files={"fichier": ("a.pdf", PDF, "application/pdf")})
    assert service.purger(service.maintenant() + timedelta(days=365)) == 0
    assert list((tmp_path / "documents").rglob("*.pdf"))

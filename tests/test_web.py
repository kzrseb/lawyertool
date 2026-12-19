"""Parcours complet de l'API web sur un dossier fictif."""
import json
from pathlib import Path

import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

DOSSIER = Path(__file__).parent.parent / "data" / "synthetique" / "SYN-020"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("LAWYERTOOL_DATA", str(tmp_path))
    monkeypatch.setenv("LAWYERTOOL_HTTPS", "0")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    from lawyertool.web.app import app
    from lawyertool.web.auth import creer_utilisateur
    from lawyertool.web.db import initialiser
    initialiser()
    creer_utilisateur("jm@cabinet.fr", "JM", "motdepasse-solide", "Cabinet A")
    creer_utilisateur("autre@cabinet.fr", "Autre", "motdepasse-solide", "Cabinet B")
    with TestClient(app) as c:
        yield c


def connecter(c, email="jm@cabinet.fr"):
    r = c.post("/api/auth/connexion", json={"email": email, "mot_de_passe": "motdepasse-solide"})
    assert r.status_code == 200


def test_connexion_requise(client):
    assert client.get("/api/dossiers").status_code == 401
    assert client.post("/api/auth/connexion", json={"email": "jm@cabinet.fr", "mot_de_passe": "faux"}).status_code == 401


def test_parcours(client):
    connecter(client)
    fichiers = [("fichiers", (p.name, p.read_bytes(), "application/pdf")) for p in sorted(DOSSIER.glob("*.pdf"))]
    r = client.post("/api/dossiers", data={"reference": "SYN-020", "client": "Client test",
                                           "extracteur": "heuristique"}, files=fichiers)
    assert r.status_code == 201, r.text
    did = r.json()["id"]

    d = client.get(f"/api/dossiers/{did}").json()
    assert d["statut"] == "a_verifier"
    assert {x["genre"] for x in d["documents"]} == {"bail", "decompte"}
    assert d["donnees"]["bail"]["date_signature"] != "1900-01-01"

    # Correction manuelle puis analyse
    donnees = d["donnees"]
    donnees["date_analyse"] = json.load(open(DOSSIER / "verite.json"))["date_analyse"]
    assert client.put(f"/api/dossiers/{did}", json={"donnees": donnees}).status_code == 200
    res = client.post(f"/api/dossiers/{did}/analyse").json()["resultat"]
    attendu = json.load(open(DOSSIER / "verite.json"))
    assert len(res["anomalies"]) >= len(attendu["attendu"])
    assert res["totaux"]["non_du"] > 0

    # La liste indique où en est le parcours
    l = client.get("/api/dossiers").json()[0]
    assert l["a_valider"] > 0 and l["reclame"] > 0 and l["a_trancher"] is not None

    # Écarter un point fait baisser le total
    a = next(x for x in res["anomalies"] if x["type"] == "non_du" and x["montant"] > 0 and not x["prescrit"])
    r2 = client.put(f"/api/dossiers/{did}/decisions/{a['cle']}", json={"decision": "ecartee", "note": "vu"}).json()
    assert r2["totaux"]["non_du"] < res["totaux"]["non_du"]
    assert r2["compte"]["ecartee"] == 1

    # Un point « à trancher » retenu part dans la lettre
    amb = next((x for x in res["anomalies"] if x["type"] == "ambigu" and not x["prescrit"]), None)
    if amb:
        import io
        from docx import Document
        texte = lambda: "\n".join(p.text for p in Document(io.BytesIO(
            client.get(f"/api/dossiers/{did}/export/lettre.docx").content)).paragraphs)
        assert "Autres sommes contestées" not in texte()
        client.put(f"/api/dossiers/{did}/decisions/{amb['cle']}", json={"decision": "retenue", "note": ""})
        assert "Autres sommes contestées" in texte()

    # Exports
    for nom in ("rapport.docx", "lettre.docx", "rapport.html"):
        e = client.get(f"/api/dossiers/{did}/export/{nom}")
        assert e.status_code == 200 and len(e.content) > 1000
    assert client.get(f"/api/dossiers/{did}/documents/bail.pdf").status_code == 200
    assert client.get(f"/api/dossiers/{did}/documents/..%2Fx.pdf").status_code == 404

    # Cloisonnement entre cabinets
    client.post("/api/auth/deconnexion")
    connecter(client, "autre@cabinet.fr")
    assert client.get(f"/api/dossiers/{did}").status_code == 404
    assert client.get("/api/dossiers").json() == []


def test_refus_non_pdf(client):
    connecter(client)
    r = client.post("/api/dossiers", data={"reference": "X"}, files=[("fichiers", ("a.pdf", b"pas un pdf", "application/pdf"))])
    assert r.status_code == 422


def test_liens():
    from lawyertool.web.liens import liens
    l = liens("Art. R145-36 C. com. ; art. 1353 C. civ. ; Cass. 3e civ., 29 janv. 2026, n° 24-16.270 ; CA Reims, RG 25/00565")
    assert [x["libelle"] for x in l] == ["Art. R145-36 C. com.", "Art. 1353 C. civ.", "Cass. n° 24-16.270", "CA, RG 25/00565"]

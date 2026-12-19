"""API web et service de l'interface.

    lawyertool web serve            # http://127.0.0.1:8000
"""
from __future__ import annotations

import json
import shutil
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import (BackgroundTasks, Cookie, Depends, FastAPI, File, Form, HTTPException, Response, UploadFile)
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ValidationError

from .. import __version__
from ..models import CleRepartition, Dossier
from ..rapport import rendre_html
from ..regles import charger_yaml, taxonomie
from . import services
from .auth import COOKIE, fermer_session, ouvrir_session, utilisateur_courant
from .config import DUREE_SESSION_JOURS, TAILLE_MAX_FICHIER, cookie_securise, ia_disponible
from .db import initialiser, j, maintenant, transaction
from .export import lettre_docx, rapport_docx

STATIC = Path(__file__).parent / "static"
Utilisateur = Annotated[dict, Depends(utilisateur_courant)]

@asynccontextmanager
async def _cycle(_app):
    initialiser()
    yield


app = FastAPI(title="lawyertool", version=__version__, docs_url="/api/docs", openapi_url="/api/openapi.json",
              lifespan=_cycle)


@app.middleware("http")
async def _entetes(request, call_next):
    r = await call_next(request)
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["Referrer-Policy"] = "same-origin"
    if not request.url.path.startswith("/api/dossiers/") or "/documents/" not in request.url.path:
        r.headers["X-Frame-Options"] = "DENY"
    return r


# --- Authentification ------------------------------------------------------
class Identifiants(BaseModel):
    email: str
    mot_de_passe: str


@app.post("/api/auth/connexion")
def connexion(body: Identifiants, response: Response):
    jeton = ouvrir_session(body.email, body.mot_de_passe)
    if not jeton:
        raise HTTPException(401, "Email ou mot de passe incorrect.")
    response.set_cookie(COOKIE, jeton, httponly=True, samesite="strict", secure=cookie_securise(),
                        max_age=DUREE_SESSION_JOURS * 86400, path="/")
    return {"ok": True}


@app.post("/api/auth/deconnexion")
def deconnexion(response: Response, lt_session: Annotated[str | None, Cookie()] = None):
    if lt_session:
        fermer_session(lt_session)
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@app.get("/api/auth/moi")
def moi(u: Utilisateur):
    return {k: u[k] for k in ("email", "nom", "cabinet")} | {"ia_disponible": ia_disponible(), "version": __version__}


# --- Référentiels ----------------------------------------------------------
@app.get("/api/reference")
def reference(u: Utilisateur):
    regles = charger_yaml("regles.yaml")["regles"]
    return {
        "categories": [{"code": k, "libelle": v.get("libelle", k), "interdit": bool(v.get("interdit")),
                        "a_verifier": bool(v.get("a_verifier"))} for k, v in taxonomie().items()],
        "cles": [c.value for c in CleRepartition],
        "regles": {k: {"titre": v["titre"], "type": v["type"], "statut": v.get("statut")} for k, v in regles.items()},
    }


# --- Dossiers ----------------------------------------------------------------
def _dossier(cx, did: str, u: dict):
    try:
        services.repertoire(did)
    except ValueError:
        raise HTTPException(404, "Dossier introuvable")
    r = cx.execute("SELECT * FROM dossier WHERE id = ? AND cabinet_id = ?", (did, u["cabinet_id"])).fetchone()
    if not r:
        raise HTTPException(404, "Dossier introuvable")
    return r


@app.get("/api/dossiers")
def liste(u: Utilisateur):
    with transaction() as cx:
        rows = cx.execute(
            """SELECT d.id, d.reference, d.client, d.statut, d.anomalies, d.donnees, d.decisions, d.modifie_le,
                      d.cree_le, u.nom AS auteur, (SELECT COUNT(*) FROM document WHERE dossier_id = d.id) AS nb_docs
               FROM dossier d LEFT JOIN utilisateur u ON u.id = d.cree_par
               WHERE d.cabinet_id = ? ORDER BY d.modifie_le DESC""", (u["cabinet_id"],)).fetchall()
    out = []
    for r in rows:
        res = services.resultat(r) if r["anomalies"] else None
        out.append({
            "id": r["id"], "reference": r["reference"], "client": r["client"], "statut": r["statut"],
            "modifie_le": r["modifie_le"], "cree_le": r["cree_le"], "auteur": r["auteur"], "nb_docs": r["nb_docs"],
            "totaux": res["totaux"] if res else None,
            "nb_anomalies": len(res["anomalies"]) if res else None,
            "a_examiner": res["compte"]["a_examiner"] if res else None,
            **services.avancement(res),
        })
    return out


@app.post("/api/dossiers", status_code=201)
async def creer(
    u: Utilisateur,
    taches: BackgroundTasks,
    reference: Annotated[str, Form(min_length=1, max_length=120)],
    fichiers: Annotated[list[UploadFile], File()],
    client: Annotated[str, Form(max_length=200)] = "",
    partie: Annotated[str, Form(pattern="^(locataire|bailleur)$")] = "locataire",
    regime_propriete: Annotated[str, Form(pattern="^(copropriete|monopropriete|inconnu|)$")] = "",
    perimetre_bailleur: Annotated[str, Form(pattern="^(lot_unique|plusieurs_lots|immeuble_entier|inconnu|)$")] = "",
    regime_pinel: Annotated[str, Form(pattern="^(auto|avant|apres|)$")] = "",
    genres: Annotated[str, Form()] = "{}",
    extracteur: Annotated[str, Form(pattern="^(ia|heuristique)$")] = "ia",
):
    if not fichiers:
        raise HTTPException(422, "Ajoutez au moins un document.")
    contenus = []
    for f in fichiers:
        data = await f.read()
        if len(data) > TAILLE_MAX_FICHIER:
            raise HTTPException(413, f"« {f.filename} » dépasse 30 Mo.")
        contenus.append((f.filename or "document.pdf", data))
    try:
        g = json.loads(genres)
        situation = {"regime_propriete": regime_propriete, "perimetre_bailleur": perimetre_bailleur,
                     "regime_pinel": "" if regime_pinel == "auto" else regime_pinel}
        did = services.creer_dossier(u["cabinet_id"], u["id"], reference.strip(), client.strip(), partie,
                                     situation, contenus, g if isinstance(g, dict) else {}, extracteur)
    except (ValueError, json.JSONDecodeError) as e:
        raise HTTPException(422, str(e))
    taches.add_task(services.lire_documents, did)
    return {"id": did}


@app.get("/api/dossiers/{did}")
def detail(did: str, u: Utilisateur):
    with transaction() as cx:
        r = _dossier(cx, did, u)
        docs = cx.execute("SELECT nom, genre, pages FROM document WHERE dossier_id = ? ORDER BY genre, nom",
                          (did,)).fetchall()
    return {
        "id": r["id"], "reference": r["reference"], "client": r["client"], "statut": r["statut"],
        "erreur": r["erreur"], "extracteur": r["extracteur"], "modifie_le": r["modifie_le"],
        "documents": [dict(d) for d in docs],
        "donnees": json.loads(r["donnees"]) if r["donnees"] else None,
        "resultat": services.resultat(r),
    }


class MajDossier(BaseModel):
    reference: str | None = None
    client: str | None = None
    donnees: dict | None = None


@app.put("/api/dossiers/{did}")
def maj(did: str, body: MajDossier, u: Utilisateur):
    with transaction() as cx:
        r = _dossier(cx, did, u)
        if r["statut"] == "extraction":
            raise HTTPException(409, "Lecture des documents en cours.")
        donnees = r["donnees"]
        if body.donnees is not None:
            try:
                dossier = Dossier.model_validate(body.donnees)
            except ValidationError as e:
                raise HTTPException(422, [{"champ": ".".join(map(str, x["loc"])), "message": x["msg"]}
                                          for x in e.errors()])
            if body.reference:
                dossier.reference = body.reference
            donnees = dossier.model_dump_json()
        cx.execute("UPDATE dossier SET reference = COALESCE(?, reference), client = COALESCE(?, client), "
                   "donnees = ?, modifie_le = ? WHERE id = ?",
                   (body.reference, body.client, donnees, maintenant(), did))
    return detail(did, u)


@app.post("/api/dossiers/{did}/analyse")
def lancer_analyse(did: str, u: Utilisateur):
    with transaction() as cx:
        r = _dossier(cx, did, u)
        if r["statut"] == "extraction":
            raise HTTPException(409, "Lecture des documents en cours.")
        d = Dossier.model_validate_json(r["donnees"])
        if d.bail.date_signature.year < 1950:
            raise HTTPException(422, "Saisissez la date de signature du bail avant de lancer l'analyse.")
    services.analyser_dossier(did)
    return detail(did, u)


class Decision(BaseModel):
    decision: str  # a_examiner | retenue | ecartee
    note: str = ""


@app.put("/api/dossiers/{did}/decisions/{cle:path}")
def decider(did: str, cle: str, body: Decision, u: Utilisateur):
    if body.decision not in ("a_examiner", "retenue", "ecartee"):
        raise HTTPException(422, "Décision inconnue")
    with transaction() as cx:
        r = _dossier(cx, did, u)
        dec = json.loads(r["decisions"] or "{}")
        dec[cle] = {"decision": body.decision, "note": body.note[:2000]}
        cx.execute("UPDATE dossier SET decisions = ?, modifie_le = ? WHERE id = ?", (j(dec), maintenant(), did))
        r = _dossier(cx, did, u)
    return services.resultat(r)


@app.delete("/api/dossiers/{did}", status_code=204)
def supprimer(did: str, u: Utilisateur):
    with transaction() as cx:
        _dossier(cx, did, u)
        cx.execute("DELETE FROM dossier WHERE id = ?", (did,))
    shutil.rmtree(services.repertoire(did), ignore_errors=True)
    return Response(status_code=204)


@app.get("/api/dossiers/{did}/documents/{nom}")
def document(did: str, nom: str, u: Utilisateur):
    with transaction() as cx:
        _dossier(cx, did, u)
        ok = cx.execute("SELECT 1 FROM document WHERE dossier_id = ? AND nom = ?", (did, nom)).fetchone()
    if not ok:
        raise HTTPException(404, "Document introuvable")
    return FileResponse(services.repertoire(did) / nom, media_type="application/pdf",
                        headers={"Content-Disposition": "inline"})


def _export(did: str, u: dict):
    with transaction() as cx:
        r = _dossier(cx, did, u)
    if not r["anomalies"]:
        raise HTTPException(409, "Lancez l'analyse avant d'exporter.")
    return r, *services.anomalies_gardees(r)


@app.get("/api/dossiers/{did}/export/rapport.docx")
def export_rapport(did: str, u: Utilisateur):
    r, dossier, gardees, notes = _export(did, u)
    return Response(rapport_docx(dossier, gardees, notes, u["cabinet"]),
                    media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    headers={"Content-Disposition": f'attachment; filename="rapport-{did[:8]}.docx"'})


@app.get("/api/dossiers/{did}/export/lettre.docx")
def export_lettre(did: str, u: Utilisateur):
    r, dossier, gardees, _ = _export(did, u)
    return Response(lettre_docx(dossier, gardees, u["cabinet"], u["nom"], services.ambigus_retenus(r)),
                    media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    headers={"Content-Disposition": f'attachment; filename="lettre-{did[:8]}.docx"'})


@app.get("/api/dossiers/{did}/export/rapport.html", response_class=HTMLResponse)
def export_html(did: str, u: Utilisateur):
    r, dossier, gardees, _ = _export(did, u)
    return rendre_html(dossier, gardees)


@app.exception_handler(ValueError)
def _valeur(_, exc: ValueError):
    return JSONResponse({"detail": str(exc)}, status_code=422)


# --- Interface (SPA) -----------------------------------------------------------
if (STATIC / "assets").exists():
    app.mount("/assets", StaticFiles(directory=STATIC / "assets"), name="assets")


@app.get("/{chemin:path}", include_in_schema=False)
def spa(chemin: str):
    if chemin.startswith("api/"):
        raise HTTPException(404)
    index = STATIC / "index.html"
    if not index.exists():
        return HTMLResponse("<p>Interface non construite : <code>cd frontend && npm run build</code></p>")
    return FileResponse(index)

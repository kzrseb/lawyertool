"""Logique métier de l'application : dépôt des pièces, lecture, analyse, décisions."""
from __future__ import annotations

import json
import re
import shutil
import uuid
from datetime import date
from pathlib import Path

from ..extract import heuristique
from ..extract.pdf import lire_pdf, type_document
from ..models import Anomalie, Bail, Dossier, Partie, Situation
from ..regles import analyser, situation_effective, totaux
from .config import dossier_donnees, ia_disponible
from .db import j, maintenant, transaction
from .liens import liens

GENRES = ("bail", "decompte", "autre")


def repertoire(dossier_id: str) -> Path:
    if not re.fullmatch(r"[0-9a-f]{32}", dossier_id):
        raise ValueError("identifiant invalide")
    return dossier_donnees() / "dossiers" / dossier_id


def nom_sur(nom: str) -> str:
    """Nom de fichier sans chemin ni caractère spécial, toujours en .pdf."""
    base = Path(nom).name
    base = re.sub(r"[^\w.\- ]", "_", base, flags=re.UNICODE).strip(" .") or "document"
    if not base.lower().endswith(".pdf"):
        base += ".pdf"
    return base[:120]


def deviner_genre(chemin: Path) -> tuple[str, int]:
    try:
        doc = lire_pdf(chemin)
    except Exception:
        return ("bail" if "bail" in chemin.name.lower() else "decompte"), 0
    g = type_document(doc)
    if g == "autre" and not doc.texte.strip():  # PDF scanné : se fier au nom
        g = "bail" if "bail" in chemin.name.lower() else "decompte"
    return g, len(doc.pages)


def squelette(reference: str, partie: Partie, situation: Situation) -> Dossier:
    """Dossier vide à compléter à la main (date 01/01/1900 = « à saisir »)."""
    return Dossier(reference=reference, partie=partie, situation=situation,
                   bail=Bail(date_signature=date(1900, 1, 1)))


def creer_dossier(cabinet_id: int, utilisateur_id: int, reference: str, client: str, partie: str,
                  situation: dict, fichiers: list[tuple[str, bytes]], genres: dict[str, str],
                  extracteur: str) -> str:
    did = uuid.uuid4().hex
    rep = repertoire(did)
    rep.mkdir(parents=True)
    docs = []
    for nom, contenu in fichiers:
        if not contenu.startswith(b"%PDF"):
            shutil.rmtree(rep)
            raise ValueError(f"« {nom} » n'est pas un PDF.")
        n = nom_sur(nom)
        i = 2
        while (rep / n).exists():
            n = f"{Path(nom_sur(nom)).stem} ({i}).pdf"
            i += 1
        (rep / n).write_bytes(contenu)
        g, pages = deviner_genre(rep / n)
        g = genres.get(nom, g) if genres.get(nom) in GENRES else g
        docs.append((n, g, pages))
    if extracteur == "ia" and not ia_disponible():
        extracteur = "heuristique"
    sit = Situation(**{k: v for k, v in situation.items() if v}, origine="declare" if any(situation.values()) else "extrait")
    base = squelette(reference, Partie(partie), sit)
    with transaction() as cx:
        cx.execute(
            """INSERT INTO dossier (id, cabinet_id, cree_par, reference, client, statut, extracteur, donnees,
               cree_le, modifie_le) VALUES (?, ?, ?, ?, ?, 'extraction', ?, ?, ?, ?)""",
            (did, cabinet_id, utilisateur_id, reference, client, extracteur, base.model_dump_json(),
             maintenant(), maintenant()),
        )
        cx.executemany("INSERT INTO document (dossier_id, nom, genre, pages) VALUES (?, ?, ?, ?)",
                       [(did, n, g, p) for n, g, p in docs])
    return did


def lire_documents(did: str) -> None:
    """Lecture des pièces (lancée en tâche de fond). Le dossier passe ensuite « à vérifier »."""
    with transaction() as cx:
        d = cx.execute("SELECT * FROM dossier WHERE id = ?", (did,)).fetchone()
        docs = cx.execute("SELECT nom, genre FROM document WHERE dossier_id = ?", (did,)).fetchall()
    base = Dossier.model_validate_json(d["donnees"])
    rep = repertoire(did)
    avertissements = []
    try:
        bail, decomptes = None, []
        if d["extracteur"] == "ia":
            from ..extract import ia
            client = ia._client()
            lire_bail = lambda p: ia.extraire_bail(client, p)  # noqa: E731
            lire_decompte = lambda p: ia.extraire_decompte(client, p)  # noqa: E731
        else:
            lire_bail = lambda p: heuristique.extraire_bail(lire_pdf(p))  # noqa: E731
            lire_decompte = lambda p: heuristique.extraire_decompte(lire_pdf(p))  # noqa: E731
        for doc in docs:
            chemin = rep / doc["nom"]
            try:
                if doc["genre"] == "bail":
                    bail = lire_bail(chemin) or bail
                elif doc["genre"] == "decompte":
                    dec = lire_decompte(chemin)
                    if dec:
                        decomptes.append(dec)
            except Exception as e:  # une pièce illisible ne bloque pas le dossier
                avertissements.append(f"{doc['nom']} : lecture impossible ({type(e).__name__}).")
        if bail is None:
            avertissements.append("Bail non lu : informations du bail à saisir.")
            bail = base.bail
        decomptes.sort(key=lambda x: x.annee)
        dossier = base.model_copy(update={
            "bail": bail, "decomptes": decomptes,
            "annees_provisions": sorted({x.annee for x in decomptes}),
        })
        with transaction() as cx:
            cx.execute("UPDATE dossier SET statut='a_verifier', donnees=?, erreur=?, modifie_le=? WHERE id=?",
                       (dossier.model_dump_json(), "\n".join(avertissements) or None, maintenant(), did))
    except Exception as e:
        with transaction() as cx:
            cx.execute("UPDATE dossier SET statut='a_verifier', erreur=?, modifie_le=? WHERE id=?",
                       (f"Lecture automatique impossible ({type(e).__name__}) : saisir les données à la main.",
                        maintenant(), did))


def cle(a: Anomalie, vus: dict[str, int]) -> str:
    k = f"{a.regle_id}|{a.annee or ''}|{a.poste or ''}"
    vus[k] = vus.get(k, 0) + 1
    return k if vus[k] == 1 else f"{k}|{vus[k]}"


def analyser_dossier(did: str) -> None:
    with transaction() as cx:
        d = cx.execute("SELECT donnees FROM dossier WHERE id = ?", (did,)).fetchone()
        dossier = Dossier.model_validate_json(d["donnees"])
        anomalies = analyser(dossier)
        cx.execute("UPDATE dossier SET statut='analyse', anomalies=?, modifie_le=? WHERE id=?",
                   (j([a.model_dump(mode="json") for a in anomalies]), maintenant(), did))


def resultat(row) -> dict | None:
    """Anomalies enrichies (clé, décision, liens) et totaux selon les décisions."""
    if not row["anomalies"]:
        return None
    dossier = Dossier.model_validate_json(row["donnees"])
    decisions = json.loads(row["decisions"] or "{}")
    anomalies = [Anomalie.model_validate(a) for a in json.loads(row["anomalies"])]
    vus: dict[str, int] = {}
    liste = []
    for a in anomalies:
        k = cle(a, vus)
        dec = decisions.get(k, {})
        liste.append({**a.model_dump(mode="json"), "cle": k, "decision": dec.get("decision", "a_examiner"),
                      "note": dec.get("note", ""), "liens": liens(a.fondement)})
    gardees = [a for a, x in zip(anomalies, liste) if x["decision"] != "ecartee"]
    retenues = [a for a, x in zip(anomalies, liste) if x["decision"] == "retenue"]
    return {
        "anomalies": liste,
        "totaux": totaux(gardees),
        "totaux_retenus": totaux(retenues),
        "situation": situation_effective(dossier),
        "compte": {
            "a_examiner": sum(x["decision"] == "a_examiner" for x in liste),
            "retenue": sum(x["decision"] == "retenue" for x in liste),
            "ecartee": sum(x["decision"] == "ecartee" for x in liste),
        },
    }


def avancement(res: dict | None) -> dict:
    """Où en est le parcours : points à valider, points à trancher, montant de la lettre."""
    if not res:
        return {"a_valider": None, "a_trancher": None, "reclame": None}
    l = res["anomalies"]
    actifs = [a for a in l if not a["prescrit"] and a["montant"] > 0]
    lettre = [Anomalie.model_validate({k: v for k, v in a.items() if k not in ("cle", "decision", "note", "liens")})
              for a in l if a["decision"] != "ecartee" and (a["type"] != "ambigu" or a["decision"] == "retenue")]
    return {
        "a_valider": sum(a["type"] != "ambigu" and a["decision"] == "a_examiner" for a in actifs),
        "a_trancher": sum(a["type"] == "ambigu" and a["decision"] == "a_examiner" for a in actifs),
        "reclame": round(sum(totaux(lettre).values()), 2),
    }


def anomalies_gardees(row) -> tuple[Dossier, list[Anomalie], dict]:
    r = resultat(row) or {"anomalies": []}
    dossier = Dossier.model_validate_json(row["donnees"])
    gardees = [Anomalie.model_validate({k: v for k, v in a.items()
                                        if k not in ("cle", "decision", "note", "liens")})
               for a in r["anomalies"] if a["decision"] != "ecartee"]
    notes = {i: a["note"] for i, a in enumerate(x for x in r["anomalies"] if x["decision"] != "ecartee")}
    return dossier, gardees, notes


def ambigus_retenus(row) -> list[Anomalie]:
    """Points « à trancher » que l'avocat a retenus : ils rejoignent la lettre au bailleur."""
    r = resultat(row) or {"anomalies": []}
    return [Anomalie.model_validate({k: v for k, v in a.items() if k not in ("cle", "decision", "note", "liens")})
            for a in r["anomalies"] if a["type"] == "ambigu" and a["decision"] == "retenue" and not a["prescrit"]]

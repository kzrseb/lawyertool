"""Mesure de la qualité sur les dossiers synthétiques (verite.json).

Une anomalie attendue est « trouvée » si l'outil produit la même règle, la même année
et la même catégorie (quand elles sont précisées). On mesure aussi le type et le montant.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from .models import Anomalie, Dossier
from .regles import analyser


@dataclass
class Resultat:
    reference: str
    attendues: int = 0
    trouvees: int = 0
    produites: int = 0
    faux_positifs: list[str] = field(default_factory=list)
    manquees: list[str] = field(default_factory=list)
    erreurs_type: list[str] = field(default_factory=list)
    erreurs_montant: list[str] = field(default_factory=list)


def _correspond(att: dict, a: Anomalie) -> bool:
    if a.regle_id != att["regle_id"]:
        return False
    if att.get("annee") is not None and a.annee != att["annee"]:
        return False
    if att.get("categorie") is not None and a.categorie != att["categorie"]:
        return False
    return True


def comparer(reference: str, anomalies: list[Anomalie], attendu: list[dict], tol: float = 1.0) -> Resultat:
    r = Resultat(reference, attendues=len(attendu), produites=len(anomalies))
    libres = list(anomalies)
    for att in attendu:
        a = next((x for x in libres if _correspond(att, x)), None)
        lib = f"{att['regle_id']} {att.get('annee') or ''} {att.get('categorie') or ''}".strip()
        if a is None:
            r.manquees.append(lib)
            continue
        libres.remove(a)
        r.trouvees += 1
        if att.get("type") and a.type.value != att["type"]:
            r.erreurs_type.append(f"{lib} : {a.type.value} au lieu de {att['type']}")
        if att.get("montant") is not None and abs(a.montant - att["montant"]) > tol:
            r.erreurs_montant.append(f"{lib} : {a.montant:.2f} au lieu de {att['montant']:.2f}")
    r.faux_positifs = [f"{a.regle_id} {a.annee or ''} {a.categorie or ''}".strip() for a in libres]
    return r


def evaluer(racine: Path, mode: str = "structure") -> list[Resultat]:
    """mode = 'structure' (dossier.json, teste le moteur seul) | 'heuristique' | 'ia' (PDF -> moteur)."""
    resultats = []
    for rep in sorted(p for p in racine.iterdir() if (p / "verite.json").exists()):
        verite = json.loads((rep / "verite.json").read_text(encoding="utf-8"))
        if mode == "structure":
            dossier = Dossier.model_validate_json((rep / "dossier.json").read_text(encoding="utf-8"))
        else:
            if mode == "ia":
                from .extract.ia import extraire_dossier
            else:
                from .extract.heuristique import extraire_dossier
            dossier = extraire_dossier(
                rep, annees_provisions=verite["annees_provisions"],
                date_analyse=date.fromisoformat(verite["date_analyse"]),
            )
        resultats.append(comparer(rep.name, analyser(dossier), verite["attendu"]))
    return resultats


def synthese(resultats: list[Resultat]) -> str:
    att = sum(r.attendues for r in resultats)
    tr = sum(r.trouvees for r in resultats)
    fp = sum(len(r.faux_positifs) for r in resultats)
    et = sum(len(r.erreurs_type) for r in resultats)
    em = sum(len(r.erreurs_montant) for r in resultats)
    lignes = [
        f"Dossiers : {len(resultats)}",
        f"Anomalies attendues : {att} · trouvées : {tr} ({tr / att:.0%})" if att else "Aucune anomalie attendue",
        f"Fausses alertes : {fp}",
        f"Mauvais type : {et} · Mauvais montant : {em}",
    ]
    for r in resultats:
        pb = r.manquees or r.faux_positifs or r.erreurs_type or r.erreurs_montant
        if pb:
            lignes.append(f"\n[{r.reference}]")
            lignes += [f"  manquée      : {x}" for x in r.manquees]
            lignes += [f"  fausse alerte: {x}" for x in r.faux_positifs]
            lignes += [f"  type         : {x}" for x in r.erreurs_type]
            lignes += [f"  montant      : {x}" for x in r.erreurs_montant]
    return "\n".join(lignes)

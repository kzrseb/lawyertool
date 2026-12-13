"""Rapport HTML (et JSON) des anomalies."""
from __future__ import annotations

import json
from pathlib import Path

from jinja2 import Environment, PackageLoader, select_autoescape

from . import __version__
from .models import Anomalie, Dossier
from .regles import situation_effective, taxonomie, totaux


def eur(x: float) -> str:
    return f"{x:,.2f} €".replace(",", " ").replace(".", ",")


def rendre_html(dossier: Dossier, anomalies: list[Anomalie]) -> str:
    env = Environment(loader=PackageLoader("lawyertool", "templates"), autoescape=select_autoescape())
    taxo = taxonomie()
    env.filters["libelle"] = lambda code: taxo.get(code, {}).get("libelle", code)
    t = totaux(anomalies)
    return env.get_template("rapport.html").render(
        d=dossier, anomalies=anomalies, sit=situation_effective(dossier), t=type("T", (), t), eur=eur, version=__version__
    )


def ecrire(dossier: Dossier, anomalies: list[Anomalie], sortie: Path) -> None:
    sortie.parent.mkdir(parents=True, exist_ok=True)
    if sortie.suffix == ".json":
        sortie.write_text(json.dumps({
            "dossier": dossier.reference,
            "totaux": totaux(anomalies),
            "anomalies": [a.model_dump(mode="json") for a in anomalies],
        }, indent=2, ensure_ascii=False), encoding="utf-8")
    else:
        sortie.write_text(rendre_html(dossier, anomalies), encoding="utf-8")

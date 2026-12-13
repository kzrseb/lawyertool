"""Génère les données de la démo en ligne (frontend/src/demo/fixtures.json).

Passe chaque dossier fictif par la vraie API (lecture simple + moteur de règles), puis
exporte le résultat et le texte des pièces. Aucun document réel.

    python -m synth.demo_fixtures
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

RACINE = Path(__file__).parent.parent
SORTIE = RACINE / "frontend" / "src" / "demo" / "fixtures.json"

# (dossier fictif, référence, client, analysé ?, décisions déjà prises)
# Référence et client sont repris des pièces fictives (preneur, adresse) pour rester cohérents.
DOSSIERS = [
    ("SYN-018", "2026-052", True, 3),
    ("SYN-020", "2026-041", True, 0),
    ("SYN-006", "2026-033", True, 1),
    ("SYN-005", "2026-058", False, 0),
]
DEPOT_SIMULE = ("SYN-025", "2026-061", False, 0)


def parties(rep: Path) -> tuple[str, str]:
    import re
    from lawyertool.extract.pdf import lire_pdf
    t = lire_pdf(sorted(rep.glob("decompte_*.pdf"))[0]).texte
    preneur = re.search(r"Preneur : ([^\n]+)", t).group(1).strip()
    adresse = re.search(r"Immeuble : ([^\n]+)", t).group(1).strip()
    return preneur, adresse


def main() -> None:
    os.environ["LAWYERTOOL_DATA"] = tempfile.mkdtemp()
    os.environ["LAWYERTOOL_HTTPS"] = "0"
    os.environ.pop("ANTHROPIC_API_KEY", None)
    from fastapi.testclient import TestClient
    from lawyertool.extract.pdf import lire_pdf
    from lawyertool.web.app import app
    from lawyertool.web.auth import creer_utilisateur
    from lawyertool.web.db import initialiser

    initialiser()
    creer_utilisateur("demo@lawyertool.fr", "Compte démo", "demo-demo-demo", "Cabinet de démonstration")
    out = {"dossiers": [], "textes": {}, "depot": None}
    with TestClient(app) as c:
        c.post("/api/auth/connexion", json={"email": "demo@lawyertool.fr", "mot_de_passe": "demo-demo-demo"})
        out["reference"] = c.get("/api/reference").json()

        def deposer(syn, num, analyser, nb_dec):
            rep = RACINE / "data" / "synthetique" / syn
            client, adresse = parties(rep)
            ref = f"{num} {adresse}"
            verite = json.loads((rep / "verite.json").read_text())
            files = [("fichiers", (p.name, p.read_bytes(), "application/pdf")) for p in sorted(rep.glob("*.pdf"))]
            did = c.post("/api/dossiers", data={"reference": ref, "client": client, "extracteur": "heuristique"},
                         files=files).json()["id"]
            d = c.get(f"/api/dossiers/{did}").json()
            d["donnees"]["date_analyse"] = verite["date_analyse"]
            d["donnees"]["annees_provisions"] = verite["annees_provisions"]
            c.put(f"/api/dossiers/{did}", json={"donnees": d["donnees"]})
            if analyser:
                r = c.post(f"/api/dossiers/{did}/analyse").json()["resultat"]
                for a in r["anomalies"][:nb_dec]:
                    c.put(f"/api/dossiers/{did}/decisions/{a['cle']}", json={"decision": "retenue", "note": ""})
            d = c.get(f"/api/dossiers/{did}").json()
            if not analyser:  # résultat précalculé, montré quand l'utilisateur lance l'analyse
                d["_resultat"] = c.post(f"/api/dossiers/{did}/analyse").json()["resultat"]
            out["textes"][did] = {p.name: [pg.texte for pg in lire_pdf(p).pages] for p in sorted(rep.glob("*.pdf"))}
            return d

        for syn, num, analyser, nb in DOSSIERS:
            out["dossiers"].append(deposer(syn, num, analyser, nb))
        out["depot"] = deposer(*DEPOT_SIMULE)
    SORTIE.write_text(json.dumps(out, ensure_ascii=False))
    print(f"{SORTIE} : {len(out['dossiers'])} dossiers, {SORTIE.stat().st_size // 1024} Ko")


if __name__ == "__main__":
    main()

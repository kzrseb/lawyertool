"""Ligne de commande.

  lawyertool analyser <dossier_pdf> [-o rapport.html] [--partie bailleur] [--extracteur ia]
  lawyertool evaluer data/synthetique [--mode structure|heuristique|ia]
"""
from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from .models import Partie
from .rapport import ecrire, eur
from .regles import analyser, totaux


def _annees(s: str | None) -> list[int] | None:
    if not s:
        return None
    if "-" in s:
        a, b = s.split("-")
        return list(range(int(a), int(b) + 1))
    return [int(x) for x in s.split(",")]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="lawyertool", description="Contrôle des charges de baux commerciaux")
    sub = ap.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("analyser", help="Analyser un dossier (répertoire de PDF)")
    a.add_argument("repertoire", type=Path)
    a.add_argument("-o", "--sortie", type=Path, help="rapport .html ou .json")
    a.add_argument("--partie", choices=[p.value for p in Partie], default="locataire")
    a.add_argument("--extracteur", choices=["heuristique", "ia"], default="heuristique")
    a.add_argument("--annees-provisions", help="Années où des provisions ont été payées, ex. 2021-2025")
    a.add_argument("--date-analyse", type=date.fromisoformat)

    e = sub.add_parser("evaluer", help="Mesurer la qualité sur des dossiers synthétiques")
    e.add_argument("racine", type=Path)
    e.add_argument("--mode", choices=["structure", "heuristique", "ia"], default="structure")

    args = ap.parse_args(argv)

    if args.cmd == "analyser":
        if args.extracteur == "ia":
            from .extract.ia import extraire_dossier
        else:
            from .extract.heuristique import extraire_dossier
        dossier = extraire_dossier(
            args.repertoire, partie=Partie(args.partie),
            annees_provisions=_annees(args.annees_provisions), date_analyse=args.date_analyse,
        )
        anomalies = analyser(dossier)
        t = totaux(anomalies)
        print(f"{dossier.reference} : {len(anomalies)} anomalie(s)")
        print(f"  non dû       : {eur(t['non_du'])}")
        print(f"  non justifié : {eur(t['non_justifie'])}")
        print(f"  ambigu       : {eur(t['ambigu'])}")
        if args.sortie:
            ecrire(dossier, anomalies, args.sortie)
            print(f"Rapport : {args.sortie}")
        return 0

    from .evaluation import evaluer, synthese
    res = evaluer(args.racine, args.mode)
    print(synthese(res))
    ok = all(not (r.manquees or r.faux_positifs or r.erreurs_type or r.erreurs_montant) for r in res)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

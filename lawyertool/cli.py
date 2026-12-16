"""Ligne de commande.

  lawyertool analyser <dossier_pdf> [-o rapport.html] [--partie bailleur] [--extracteur ia]
  lawyertool evaluer data/synthetique [--mode structure|heuristique|ia]
"""
from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from .models import Partie, PerimetreBailleur, RegimePinel, RegimePropriete, Situation
from .rapport import ecrire, eur
from .regles import analyser, situation_effective, totaux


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
    g = a.add_argument_group("situation (l'emporte sur ce qui est lu dans le bail)")
    g.add_argument("--propriete", choices=["copropriete", "monopropriete"],
                   help="Immeuble en copropriété ou en mono-propriété")
    g.add_argument("--perimetre", choices=["lot_unique", "plusieurs_lots", "immeuble_entier"],
                   help="Le bailleur possède : uniquement les locaux loués, plusieurs lots, ou tout l'immeuble")
    g.add_argument("--pinel", choices=["avant", "apres"],
                   help="Bail signé (ou renouvelé) avant ou après la loi Pinel ; par défaut déduit des dates")

    e = sub.add_parser("evaluer", help="Mesurer la qualité sur des dossiers synthétiques")
    e.add_argument("racine", type=Path)
    e.add_argument("--mode", choices=["structure", "heuristique", "ia"], default="structure")

    w = sub.add_parser("web", help="Application web")
    wsub = w.add_subparsers(dest="web_cmd", required=True)
    ws = wsub.add_parser("serve", help="Lancer le serveur web")
    ws.add_argument("--hote", default="127.0.0.1")
    ws.add_argument("--port", type=int, default=8000)
    wu = wsub.add_parser("utilisateur", help="Créer un compte")
    wu.add_argument("--email", required=True)
    wu.add_argument("--nom", required=True)
    wu.add_argument("--cabinet", required=True)

    args = ap.parse_args(argv)

    if args.cmd == "web":
        from .web.db import initialiser
        initialiser()
        if args.web_cmd == "serve":
            import uvicorn
            uvicorn.run("lawyertool.web.app:app", host=args.hote, port=args.port)
            return 0
        import getpass
        import os
        from .web.auth import creer_utilisateur
        mdp = os.environ.get("LAWYERTOOL_MDP") or getpass.getpass("Mot de passe (10 caractères min.) : ")
        creer_utilisateur(args.email, args.nom, mdp, args.cabinet)
        print(f"Compte créé : {args.email} ({args.cabinet})")
        return 0

    if args.cmd == "analyser":
        if args.extracteur == "ia":
            from .extract.ia import extraire_dossier
        else:
            from .extract.heuristique import extraire_dossier
        declare = any((args.propriete, args.perimetre, args.pinel))
        situation = Situation(
            regime_propriete=RegimePropriete(args.propriete or "inconnu"),
            perimetre_bailleur=PerimetreBailleur(args.perimetre or "inconnu"),
            regime_pinel=RegimePinel(args.pinel or "auto"),
            origine="declare" if declare else "extrait",
        )
        dossier = extraire_dossier(
            args.repertoire, partie=Partie(args.partie),
            annees_provisions=_annees(args.annees_provisions), date_analyse=args.date_analyse,
            situation=situation,
        )
        anomalies = analyser(dossier)
        t = totaux(anomalies)
        sit = situation_effective(dossier)
        print(f"{dossier.reference} : {sit['propriete']} · {sit['perimetre']} · bail {sit['pinel']} Pinel")
        for q in sit["manquant"]:
            print(f"  ! à préciser : {q}")
        print(f"{len(anomalies)} anomalie(s)")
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

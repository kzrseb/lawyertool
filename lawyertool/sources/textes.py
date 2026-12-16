"""Régénère docs/textes_officiels.md depuis Légifrance (API PISTE).

    python -m lawyertool.sources.textes docs/textes_officiels.md
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

from .piste import Piste

# (source, numéro, règles concernées). Source : nom du code, ou (LEGITEXT, titre court).
ARTICLES = [
    ("Code de commerce", "L145-40-2", "R01, R02, R08, R09, R11, R12, R13, R16, R19, R20"),
    ("Code de commerce", "R145-35", "R03, R04, R05, R06, R07, R19, R21"),
    ("Code de commerce", "R145-36", "R08, R09, R10"),
    ("Code de commerce", "R145-37", "(travaux triennaux, non contrôlé)"),
    ("Code de commerce", "L145-15", "R01, R03-R07 (clauses réputées non écrites)"),
    ("Code de commerce", "L145-60", "R18 (prescription biennale du statut)"),
    ("Code de commerce", "L110-4", "R18"),
    ("Code civil", "606", "R03, R04, R21"),
    ("Code civil", "1103", "R12"),
    ("Code civil", "1353", "R09, R10, R20"),
    ("Code civil", "2224", "R18"),
    (("LEGITEXT000006068256", "Loi n° 65-557 du 10 juillet 1965"), "14-2", "R21 (plan pluriannuel de travaux)"),
    (("LEGITEXT000006068256", "Loi n° 65-557 du 10 juillet 1965"), "14-2-1", "R21 (fonds de travaux)"),
    (("LEGITEXT000029102880", "Loi n° 2014-626 du 18 juin 2014 (Pinel)"), "21", "R17 (application de L145-40-2)"),
    (("LEGITEXT000029704021", "Décret n° 2014-1317 du 3 novembre 2014"), "8", "R17 (application de R145-35 à R145-37)"),
]


def generer(sortie: Path) -> None:
    p = Piste()
    jour = date.today()
    lignes = [
        "# Textes officiels cités par les règles",
        "",
        f"Texte en vigueur au {jour:%d/%m/%Y}, récupéré automatiquement sur Légifrance (API PISTE).",
        "Régénérer : `python -m lawyertool.sources.textes docs/textes_officiels.md`.",
        "",
        "| Article | Version en vigueur depuis | Règles |",
        "|---|---|---|",
    ]
    blocs = []
    for source, num, regles in ARTICLES:
        if isinstance(source, tuple):
            art = p.article_texte(source[0], num)
            titre = f"Art. {num}, {source[1]}"
        else:
            art = p.article_code(source, num)
            titre = f"Art. {num} {source}"
        depuis = f"{art.date_debut:%d/%m/%Y}" if art.date_debut else "?"
        ancre = titre.lower().replace(" ", "-").replace(",", "").replace(".", "").replace("°", "").replace("(", "").replace(")", "")
        lignes.append(f"| [{titre}](#{ancre}) | {depuis} | {regles} |")
        texte = "\n".join(f"> {l}" if l.strip() else ">" for l in art.texte.splitlines())
        blocs += [
            f"## {titre}", "",
            f"Version en vigueur depuis le {depuis} ({art.etat}) — [{art.id}]({art.url})", "",
            texte, "",
        ]
    sortie.write_text("\n".join(lignes + [""] + blocs), encoding="utf-8")


if __name__ == "__main__":
    generer(Path(sys.argv[1] if len(sys.argv) > 1 else "docs/textes_officiels.md"))

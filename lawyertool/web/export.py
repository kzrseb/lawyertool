"""Exports Word : rapport d'analyse et brouillon de lettre de contestation."""
from __future__ import annotations

import io
from datetime import date

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor

from ..models import Anomalie, Dossier, TypeAnomalie
from ..rapport import eur
from ..regles import situation_effective, totaux

TITRES = {
    TypeAnomalie.NON_DU: "Charges non dues",
    TypeAnomalie.NON_JUSTIFIE: "Charges non justifiées",
    TypeAnomalie.AMBIGU: "Points à examiner",
}
GRIS = RGBColor(0x5B, 0x64, 0x75)


def _base() -> Document:
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Calibri"
    st.font.size = Pt(10.5)
    return doc


def _petit(p, texte: str):
    r = p.add_run(texte)
    r.font.size = Pt(9)
    r.font.color.rgb = GRIS
    return r


def rapport_docx(dossier: Dossier, anomalies: list[Anomalie], notes: dict[int, str], cabinet: str) -> bytes:
    doc = _base()
    doc.add_heading(f"Contrôle des charges — {dossier.reference}", level=0)
    sit = situation_effective(dossier)
    p = doc.add_paragraph()
    _petit(p, f"{cabinet} · analyse du {date.today():%d/%m/%Y} · point de vue {dossier.partie.value}\n"
              f"Immeuble : {sit['propriete']} · {sit['perimetre']} · bail {sit['pinel']} la loi Pinel")

    t = totaux([a for a in anomalies])
    tab = doc.add_table(rows=2, cols=3)
    tab.style = "Light Grid Accent 1"
    for i, (lib, cle) in enumerate([("Non dû", "non_du"), ("Non justifié", "non_justifie"), ("À examiner", "ambigu")]):
        tab.cell(0, i).text = lib
        tab.cell(1, i).text = eur(t[cle])

    doc.add_paragraph()
    avert = doc.add_paragraph()
    _petit(avert, "Document de travail généré par lawyertool. Chaque point doit être vérifié par un avocat "
                  "avant toute réclamation. Les points écartés lors de la revue ne figurent pas dans ce rapport.")

    for type_, titre in TITRES.items():
        liste = [(i, a) for i, a in enumerate(anomalies) if a.type == type_]
        if not liste:
            continue
        doc.add_heading(f"{titre} ({len(liste)})", level=1)
        for i, a in liste:
            h = doc.add_paragraph()
            r = h.add_run(a.titre + (f" — {a.poste}" if a.poste else ""))
            r.bold = True
            if a.montant:
                h.add_run(f"   {eur(a.montant)}").bold = True
            meta = []
            if a.annee:
                meta.append(f"Exercice {a.annee}")
            if a.source:
                meta.append(a.source.document + (f", p. {a.source.page}" if a.source.page else ""))
            if a.prescrit:
                meta.append("prescrit")
            meta.append(f"règle {a.regle_id}")
            _petit(doc.add_paragraph(), " · ".join(meta))
            doc.add_paragraph(a.explication)
            f = doc.add_paragraph()
            _petit(f, "Fondement : " + a.fondement)
            if notes.get(i):
                n = doc.add_paragraph()
                n.add_run("Note : ").italic = True
                n.add_run(notes[i]).italic = True
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def lettre_docx(dossier: Dossier, anomalies: list[Anomalie], cabinet: str, signataire: str,
                tranches: list[Anomalie] | tuple = ()) -> bytes:
    """Brouillon de lettre au bailleur : points non dus et non justifiés non prescrits,
    plus les points « à trancher » que l'avocat a retenus (``tranches``)."""
    doc = _base()
    dus = [a for a in anomalies if a.type == TypeAnomalie.NON_DU and not a.prescrit]
    justif = [a for a in anomalies if a.type == TypeAnomalie.NON_JUSTIFIE and not a.prescrit]
    t = totaux(dus + justif)

    p = doc.add_paragraph()
    p.add_run(f"{cabinet}\n").bold = True
    p.add_run(f"{signataire}")
    d = doc.add_paragraph(f"Le {date.today():%d/%m/%Y}")
    d.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    doc.add_paragraph("[Bailleur — nom et adresse]\n\nLettre recommandée avec demande d'avis de réception")
    o = doc.add_paragraph()
    o.add_run(f"Objet : contestation des charges locatives — dossier {dossier.reference}").bold = True
    doc.add_paragraph("Madame, Monsieur,")
    doc.add_paragraph(
        "Nous intervenons pour le compte de notre client, preneur des locaux objet du bail commercial du "
        f"{dossier.bail.date_signature:%d/%m/%Y}. L'examen des états récapitulatifs de charges qui lui ont été "
        "adressés appelle les observations suivantes."
    )
    if dus:
        doc.add_heading("1. Sommes non dues", level=2)
        doc.add_paragraph(f"Les sommes suivantes, d'un montant total de {eur(t['non_du'])}, ont été imputées à "
                          "notre client sans fondement :")
        for a in dus:
            doc.add_paragraph(
                f"{a.poste or a.titre}{f' ({a.annee})' if a.annee else ''} : {eur(a.montant)} — {a.titre.lower()}. "
                f"{a.fondement}", style="List Bullet")
    if justif:
        doc.add_heading(f"{2 if dus else 1}. Sommes non justifiées", level=2)
        doc.add_paragraph("Conformément à l'article R. 145-36 du code de commerce, nous vous remercions de nous "
                          "adresser les pièces justificatives des postes suivants :")
        for a in justif:
            doc.add_paragraph(
                f"{a.poste or a.titre}{f' ({a.annee})' if a.annee else ''}"
                f"{f' : {eur(a.montant)}' if a.montant else ''} — {a.titre.lower()}.", style="List Bullet")
    if tranches:
        n = 1 + bool(dus) + bool(justif)
        doc.add_heading(f"{n}. Autres sommes contestées", level=2)
        for a in tranches:
            doc.add_paragraph(
                f"{a.poste or a.titre}{f' ({a.annee})' if a.annee else ''}"
                f"{f' : {eur(a.montant)}' if a.montant else ''} — {a.titre.lower()}. {a.fondement}", style="List Bullet")
    doc.add_paragraph(
        "Nous vous demandons en conséquence de procéder au remboursement des sommes indûment perçues"
        + (" et de nous communiquer les justificatifs sollicités" if justif else "")
        + " dans un délai de trente jours à compter de la réception de la présente. À défaut, notre client se "
          "réserve la possibilité de saisir la juridiction compétente."
    )
    doc.add_paragraph("Nous vous prions d'agréer, Madame, Monsieur, l'expression de nos salutations distinguées.")
    doc.add_paragraph(f"\n{signataire}")
    b = doc.add_paragraph()
    _petit(b, "Brouillon généré automatiquement : à relire, compléter et adapter avant envoi.")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()

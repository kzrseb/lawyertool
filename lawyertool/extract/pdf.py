"""Lecture brute des PDF."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pdfplumber


@dataclass
class Page:
    numero: int
    texte: str
    tableaux: list[list[list[str | None]]]


@dataclass
class Document:
    nom: str
    pages: list[Page]

    @property
    def texte(self) -> str:
        return "\n".join(p.texte for p in self.pages)


def lire_pdf(chemin: Path) -> Document:
    pages = []
    with pdfplumber.open(chemin) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            pages.append(Page(numero=i, texte=page.extract_text() or "", tableaux=page.extract_tables() or []))
    # Texte vide partout = PDF scanné : il faudra de l'OCR (non géré dans cette version).
    return Document(nom=chemin.name, pages=pages)


def type_document(doc: Document) -> str:
    tete = doc.texte.lower()[:400]
    if any(m in tete for m in ("récapitulatif", "décompte", "decompte", "régularisation", "reddition")):
        return "decompte"
    if "bail" in tete and ("preneur" in tete or "locataire" in tete):
        return "bail"
    return "autre"

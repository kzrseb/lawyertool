"""Outils texte : normalisation et classement d'un libellé dans la taxonomie."""
from __future__ import annotations

import re
import unicodedata

from .regles import taxonomie


def normaliser(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = s.lower().replace("’", "'")
    return re.sub(r"\s+", " ", s).strip()


def classer_libelle(libelle: str) -> str:
    """Renvoie le code de catégorie dont le mot-clé le plus long apparaît dans le libellé."""
    txt = normaliser(libelle)
    meilleur, longueur = "inconnue", 0
    for code, cat in taxonomie().items():
        for mot in cat.get("mots_cles", []):
            if re.search(rf"\b{re.escape(mot)}(?:s|x)?\b", txt) and len(mot) > longueur:
                meilleur, longueur = code, len(mot)
    return meilleur


def montant(s: str | None) -> float | None:
    """'12 345,67 €' -> 12345.67"""
    if s is None:
        return None
    s = s.replace(" ", " ").replace("\xa0", " ").replace("€", "").strip()
    m = re.search(r"-?[\d ]+(?:[.,]\d{1,2})?", s)
    if not m or not m.group().strip():
        return None
    return float(m.group().replace(" ", "").replace(",", "."))

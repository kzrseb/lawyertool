"""Configuration par variables d'environnement."""
from __future__ import annotations

import os
from pathlib import Path


def dossier_donnees() -> Path:
    """Base SQLite et fichiers déposés. Ne jamais placer dans le dépôt git."""
    p = Path(os.environ.get("LAWYERTOOL_DATA", "var")).resolve()
    (p / "dossiers").mkdir(parents=True, exist_ok=True)
    return p


def ia_disponible() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def cookie_securise() -> bool:
    """Cookie de session « Secure » (HTTPS). Désactiver seulement en local : LAWYERTOOL_HTTPS=0."""
    return os.environ.get("LAWYERTOOL_HTTPS", "1") != "0"


DUREE_SESSION_JOURS = 14
TAILLE_MAX_FICHIER = 30 * 1024 * 1024  # 30 Mo par PDF

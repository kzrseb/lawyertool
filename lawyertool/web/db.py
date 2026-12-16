"""Stockage SQLite. Une connexion par requête ; le schéma est créé au démarrage."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Iterator

from .config import dossier_donnees

SCHEMA = """
CREATE TABLE IF NOT EXISTS cabinet (
    id INTEGER PRIMARY KEY,
    nom TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS utilisateur (
    id INTEGER PRIMARY KEY,
    cabinet_id INTEGER NOT NULL REFERENCES cabinet(id),
    email TEXT NOT NULL UNIQUE,
    nom TEXT NOT NULL,
    mot_de_passe TEXT NOT NULL,
    cree_le TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS session (
    jeton TEXT PRIMARY KEY,
    utilisateur_id INTEGER NOT NULL REFERENCES utilisateur(id) ON DELETE CASCADE,
    expire_le TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dossier (
    id TEXT PRIMARY KEY,
    cabinet_id INTEGER NOT NULL REFERENCES cabinet(id),
    cree_par INTEGER REFERENCES utilisateur(id),
    reference TEXT NOT NULL,
    client TEXT NOT NULL DEFAULT '',
    statut TEXT NOT NULL,           -- extraction | a_verifier | analyse | erreur
    erreur TEXT,
    extracteur TEXT NOT NULL,
    donnees TEXT,                   -- Dossier (JSON) lu puis corrigé
    anomalies TEXT,                 -- liste d'Anomalie (JSON), dernière analyse
    decisions TEXT NOT NULL DEFAULT '{}',  -- {cle anomalie: {"decision": "retenue|ecartee", "note": ""}}
    cree_le TEXT NOT NULL,
    modifie_le TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS document (
    id INTEGER PRIMARY KEY,
    dossier_id TEXT NOT NULL REFERENCES dossier(id) ON DELETE CASCADE,
    nom TEXT NOT NULL,
    genre TEXT NOT NULL,            -- bail | decompte | autre
    pages INTEGER NOT NULL DEFAULT 0,
    UNIQUE (dossier_id, nom)
);
"""


def maintenant() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connecter() -> sqlite3.Connection:
    cx = sqlite3.connect(dossier_donnees() / "lawyertool.db", timeout=10)
    cx.row_factory = sqlite3.Row
    cx.execute("PRAGMA foreign_keys = ON")
    cx.execute("PRAGMA journal_mode = WAL")
    return cx


def initialiser() -> None:
    with connecter() as cx:
        cx.executescript(SCHEMA)


@contextmanager
def transaction() -> Iterator[sqlite3.Connection]:
    cx = connecter()
    try:
        yield cx
        cx.commit()
    finally:
        cx.close()


def j(v) -> str:
    return json.dumps(v, ensure_ascii=False, default=str)

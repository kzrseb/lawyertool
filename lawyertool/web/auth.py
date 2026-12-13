"""Comptes, mots de passe (scrypt) et sessions (jeton aléatoire en cookie HttpOnly)."""
from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Cookie, HTTPException, Request

from .config import DUREE_SESSION_JOURS
from .db import maintenant, transaction

COOKIE = "lt_session"


def hacher(mdp: str) -> str:
    sel = secrets.token_bytes(16)
    h = hashlib.scrypt(mdp.encode(), salt=sel, n=2**14, r=8, p=1)
    return f"scrypt${sel.hex()}${h.hex()}"


def verifier(mdp: str, stocke: str) -> bool:
    try:
        _, sel, h = stocke.split("$")
    except ValueError:
        return False
    calc = hashlib.scrypt(mdp.encode(), salt=bytes.fromhex(sel), n=2**14, r=8, p=1)
    return hmac.compare_digest(calc.hex(), h)


def creer_utilisateur(email: str, nom: str, mdp: str, cabinet: str) -> int:
    if len(mdp) < 10:
        raise ValueError("Le mot de passe doit faire au moins 10 caractères.")
    with transaction() as cx:
        cx.execute("INSERT OR IGNORE INTO cabinet (nom) VALUES (?)", (cabinet,))
        cab = cx.execute("SELECT id FROM cabinet WHERE nom = ?", (cabinet,)).fetchone()["id"]
        cur = cx.execute(
            "INSERT INTO utilisateur (cabinet_id, email, nom, mot_de_passe, cree_le) VALUES (?, ?, ?, ?, ?)",
            (cab, email.strip().lower(), nom, hacher(mdp), maintenant()),
        )
        return cur.lastrowid


def ouvrir_session(email: str, mdp: str) -> str | None:
    with transaction() as cx:
        u = cx.execute("SELECT * FROM utilisateur WHERE email = ?", (email.strip().lower(),)).fetchone()
        if not u or not verifier(mdp, u["mot_de_passe"]):
            return None
        jeton = secrets.token_urlsafe(32)
        expire = datetime.now(timezone.utc) + timedelta(days=DUREE_SESSION_JOURS)
        cx.execute("INSERT INTO session VALUES (?, ?, ?)", (jeton, u["id"], expire.isoformat()))
        cx.execute("DELETE FROM session WHERE expire_le < ?", (maintenant(),))
        return jeton


def fermer_session(jeton: str) -> None:
    with transaction() as cx:
        cx.execute("DELETE FROM session WHERE jeton = ?", (jeton,))


def utilisateur_courant(request: Request, lt_session: str | None = Cookie(default=None)) -> dict:
    if not lt_session:
        raise HTTPException(401, "Non connecté")
    with transaction() as cx:
        r = cx.execute(
            """SELECT u.id, u.email, u.nom, u.cabinet_id, c.nom AS cabinet, s.expire_le
               FROM session s JOIN utilisateur u ON u.id = s.utilisateur_id JOIN cabinet c ON c.id = u.cabinet_id
               WHERE s.jeton = ?""",
            (lt_session,),
        ).fetchone()
    if not r or r["expire_le"] < maintenant():
        raise HTTPException(401, "Session expirée")
    return dict(r)

"""Client minimal des API PISTE : Légifrance (textes) et Judilibre (jurisprudence).

Authentification OAuth2 « client_credentials » sur oauth.piste.gouv.fr :
- dans l'environnement cloud « lawyertool », les identifiants sont ajoutés par le proxy
  réseau (secret « PISTE OAuth client ») : aucun identifiant dans le code ;
- ailleurs, renseigner PISTE_CLIENT_ID et PISTE_CLIENT_SECRET.

Ne jamais afficher ni enregistrer le jeton.
"""
from __future__ import annotations

import json
import os
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone

OAUTH = "https://oauth.piste.gouv.fr/api/oauth/token"
LEGIFRANCE = "https://api.piste.gouv.fr/dila/legifrance/lf-engine-app"
JUDILIBRE = "https://api.piste.gouv.fr/cassation/judilibre/v1.0"

_jeton: tuple[str, float] | None = None


def jeton() -> str:
    global _jeton
    if _jeton and _jeton[1] > time.time() + 60:
        return _jeton[0]
    donnees = {"grant_type": "client_credentials", "scope": "openid"}
    if os.environ.get("PISTE_CLIENT_ID"):
        donnees |= {"client_id": os.environ["PISTE_CLIENT_ID"], "client_secret": os.environ["PISTE_CLIENT_SECRET"]}
    req = urllib.request.Request(OAUTH, data=urllib.parse.urlencode(donnees).encode(), method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        rep = json.load(r)
    _jeton = (rep["access_token"], time.time() + int(rep.get("expires_in", 3600)))
    return _jeton[0]


def _appel(url: str, corps: dict | None = None) -> dict:
    entetes = {"Authorization": f"Bearer {jeton()}", "Accept": "application/json"}
    data = None
    if corps is not None:
        entetes["Content-Type"] = "application/json"
        data = json.dumps(corps).encode()
    req = urllib.request.Request(url, data=data, headers=entetes, method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


# ---------------------------------------------------------------- Légifrance

CODES = {
    "C. com.": "Code de commerce",
    "C. civ.": "Code civil",
}


def chercher_article_code(code: str, numero: str, a_la_date: date | None = None) -> str | None:
    """Renvoie l'identifiant LEGIARTI de l'article en vigueur à la date donnée."""
    jour = a_la_date or date.today()
    ms = int(datetime(jour.year, jour.month, jour.day, tzinfo=timezone.utc).timestamp() * 1000)
    corps = {
        "fond": "CODE_DATE",
        "recherche": {
            "champs": [{"typeChamp": "NUM_ARTICLE", "operateur": "ET",
                        "criteres": [{"typeRecherche": "EXACTE", "valeur": numero, "operateur": "ET"}]}],
            "filtres": [{"facette": "NOM_CODE", "valeurs": [code]},
                        {"facette": "DATE_VERSION", "singleDate": ms}],
            "pageNumber": 1, "pageSize": 5, "operateur": "ET", "sort": "PERTINENCE",
            "typePagination": "ARTICLE",
        },
    }
    for res in _appel(f"{LEGIFRANCE}/search", corps).get("results", []):
        for section in res.get("sections", []):
            for ext in section.get("extracts", []):
                if ext.get("num") == numero:
                    return ext["id"]
    return None


def article(id_article: str) -> dict:
    a = _appel(f"{LEGIFRANCE}/consult/getArticle", {"id": id_article}).get("article", {})

    def jour(ms):
        return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).date().isoformat() if ms else None

    return {
        "id": a.get("id"),
        "num": a.get("num"),
        "texte": a.get("texte", "").strip(),
        "etat": a.get("etat"),
        "debut": jour(a.get("dateDebut")),
        "fin": jour(a.get("dateFin")) if a.get("dateFin", 0) < 32503680000000 else None,
        "section": a.get("sectionParentTitre"),
        "nota": (a.get("nota") or "").strip(),
        "lien": f"https://www.legifrance.gouv.fr/codes/article_lc/{a.get('id')}",
    }


def article_texte_loi(cid_texte: str, numero: str) -> dict | None:
    """Article d'une loi ou d'un décret (hors code), ex. loi 65-557 art. 14-2."""
    t = _appel(f"{LEGIFRANCE}/consult/legiPart", {"textId": cid_texte, "date": int(time.time() * 1000)})

    def parcourir(noeud):
        for art in noeud.get("articles", []) or []:
            yield art
        for s in noeud.get("sections", []) or []:
            yield from parcourir(s)

    for art in parcourir(t):
        if art.get("num") == numero and art.get("etat") in (None, "VIGUEUR"):
            return article(art["id"])
    return None


# ---------------------------------------------------------------- Judilibre


def judilibre_recherche(requete: str, **params) -> dict:
    q = {"query": requete, "page_size": 10, **params}
    return _appel(f"{JUDILIBRE}/search?{urllib.parse.urlencode(q, doseq=True)}")


def judilibre_decision(id_decision: str) -> dict:
    return _appel(f"{JUDILIBRE}/decision?{urllib.parse.urlencode({'id': id_decision})}")

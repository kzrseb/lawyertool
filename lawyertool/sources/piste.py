"""Client minimal de l'API PISTE : Légifrance (textes) et Judilibre (décisions).

Authentification OAuth2 « client_credentials » sur oauth.piste.gouv.fr.
Les identifiants sont lus dans PISTE_CLIENT_ID / PISTE_CLIENT_SECRET. Dans
l'environnement de développement distant, ils sont injectés par le proxy réseau
(en-tête Authorization Basic) : les variables peuvent alors être absentes.
Aucune valeur d'identifiant n'est jamais écrite sur disque ni affichée.

Seule la bibliothèque standard est utilisée (pas de dépendance ajoutée).

    from lawyertool.sources.piste import Piste
    p = Piste()
    art = p.article_code("Code de commerce", "R145-35")
    print(art.texte, art.date_debut, art.url)
    for d in p.judilibre_recherche("R. 145-35 taxe foncière", chambre="civ3"):
        print(d["number"], d["decision_date"])
"""
from __future__ import annotations

import base64
import html
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime, timezone

OAUTH_URL = "https://oauth.piste.gouv.fr/api/oauth/token"
API_URL = "https://api.piste.gouv.fr"
LEGIFRANCE = API_URL + "/dila/legifrance/lf-engine-app"
JUDILIBRE = API_URL + "/cassation/judilibre/v1.0"

# Identifiants Légifrance des textes non codifiés utilisés par les règles.
TEXTES = {
    "loi 65-557": "LEGITEXT000006068256",  # loi n° 65-557 du 10 juillet 1965 (copropriété)
}


class PisteErreur(RuntimeError):
    pass


@dataclass
class Article:
    id: str                 # LEGIARTI...
    num: str
    texte: str              # texte brut (HTML retiré)
    etat: str               # VIGUEUR, ABROGE, MODIFIE...
    date_debut: date | None
    date_fin: date | None
    source: str             # nom du code ou du texte
    fond: str = "codes"     # "codes" ou "loda" (lois et décrets non codifiés)

    @property
    def url(self) -> str:
        return f"https://www.legifrance.gouv.fr/{self.fond}/article_lc/{self.id}"


def _date_ms(v) -> date | None:
    if v is None:
        return None
    if isinstance(v, (int, float)):
        d = datetime.fromtimestamp(v / 1000, tz=timezone.utc).date()
    else:
        d = date.fromisoformat(str(v)[:10])
    return None if d.year >= 2999 else d


def texte_brut(h: str | None) -> str:
    if not h:
        return ""
    h = re.sub(r"<br\s*/?>|</p>", "\n", h, flags=re.I)
    h = re.sub(r"<[^>]+>", "", h)
    h = html.unescape(h)
    return re.sub(r"\n\s*\n+", "\n\n", re.sub(r"[ \t]+", " ", h)).strip()


class Piste:
    def __init__(self, client_id: str | None = None, client_secret: str | None = None, timeout: int = 30):
        # Valeur factice si absente : le proxy de l'environnement remplace l'en-tête.
        self._id = client_id or os.environ.get("PISTE_CLIENT_ID") or "proxy-injected"
        self._secret = client_secret or os.environ.get("PISTE_CLIENT_SECRET") or "proxy-injected"
        self.timeout = timeout
        self._token: str | None = None
        self._expire = 0.0

    # --- OAuth -------------------------------------------------------------
    def token(self) -> str:
        if self._token and time.time() < self._expire - 60:
            return self._token
        basic = base64.b64encode(f"{self._id}:{self._secret}".encode()).decode()
        req = urllib.request.Request(
            OAUTH_URL,
            data=urllib.parse.urlencode({"grant_type": "client_credentials", "scope": "openid"}).encode(),
            headers={"Authorization": f"Basic {basic}",
                     "Content-Type": "application/x-www-form-urlencoded"},
        )
        d = self._envoyer(req)
        self._token = d["access_token"]
        self._expire = time.time() + int(d.get("expires_in", 3600))
        return self._token

    def _envoyer(self, req: urllib.request.Request) -> dict:
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            corps = e.read().decode("utf-8", "replace")[:300]
            raise PisteErreur(f"{req.full_url} : HTTP {e.code} {corps}") from None

    def _post(self, url: str, corps: dict) -> dict:
        req = urllib.request.Request(
            url, data=json.dumps(corps).encode(),
            headers={"Authorization": f"Bearer {self.token()}", "Content-Type": "application/json",
                     "Accept": "application/json"},
        )
        return self._envoyer(req)

    def _get(self, url: str, params: dict) -> dict:
        q = urllib.parse.urlencode([(k, x) for k, v in params.items() if v is not None
                                    for x in (v if isinstance(v, list) else [v])])
        req = urllib.request.Request(f"{url}?{q}", headers={
            "Authorization": f"Bearer {self.token()}", "Accept": "application/json"})
        return self._envoyer(req)

    # --- Légifrance --------------------------------------------------------
    def article(self, legiarti: str) -> Article:
        d = self._post(LEGIFRANCE + "/consult/getArticle", {"id": legiarti}).get("article")
        if not d:
            raise PisteErreur(f"article {legiarti} introuvable")
        source = ""
        if d.get("textTitles"):
            source = d["textTitles"][0].get("titre") or d["textTitles"][0].get("titreLong") or ""
        return Article(
            id=d["id"], num=d.get("num") or "", texte=texte_brut(d.get("texteHtml") or d.get("texte")),
            etat=d.get("etat") or "", date_debut=_date_ms(d.get("dateDebut")),
            date_fin=_date_ms(d.get("dateFin")), source=source,
        )

    def chercher_article(self, num: str, code: str | None = None, fond: str = "CODE_DATE",
                         texte: str | None = None, a_la_date: date | None = None) -> str:
        """Renvoie l'identifiant LEGIARTI de l'article `num` en vigueur à la date donnée."""
        jour = a_la_date or date.today()
        ms = int(datetime(jour.year, jour.month, jour.day, tzinfo=timezone.utc).timestamp() * 1000)
        filtres = [{"facette": "DATE_VERSION", "singleDate": ms}]
        if code:
            filtres.append({"facette": "NOM_CODE", "valeurs": [code]})
        if texte:
            filtres.append({"facette": "TEXT_LEGAL_STATUS", "valeur": "VIGUEUR"})
        champs = [{"typeChamp": "NUM_ARTICLE", "operateur": "ET",
                   "criteres": [{"typeRecherche": "EXACTE", "valeur": num, "operateur": "ET"}]}]
        if texte:
            champs.append({"typeChamp": "TITLE", "operateur": "ET",
                           "criteres": [{"typeRecherche": "TOUS_LES_MOTS_DANS_UN_CHAMP",
                                         "valeur": texte, "operateur": "ET"}]})
        res = self._post(LEGIFRANCE + "/search", {"fond": fond, "recherche": {
            "champs": champs, "filtres": filtres, "pageNumber": 1, "pageSize": 10,
            "operateur": "ET", "sort": "PERTINENCE", "typePagination": "ARTICLE"}})
        for r in res.get("results", []):
            for s in r.get("sections", []):
                for x in s.get("extracts", []):
                    if x.get("num") == num and x.get("id", "").startswith("LEGIARTI"):
                        return x["id"]
        raise PisteErreur(f"article {num} ({code or texte}) introuvable")

    def article_code(self, code: str, num: str, a_la_date: date | None = None) -> Article:
        """Article d'un code, ex. article_code("Code de commerce", "L145-40-2")."""
        return self.article(self.chercher_article(num, code=code, a_la_date=a_la_date))

    def article_texte(self, legitext: str, num: str, a_la_date: date | None = None) -> Article:
        """Article d'un texte non codifié (loi, décret), via le sommaire du texte."""
        jour = (a_la_date or date.today()).isoformat()
        d = self._post(LEGIFRANCE + "/consult/legiPart", {"textId": legitext, "date": jour})

        def parcourir(noeud):
            for a in noeud.get("articles") or []:
                if a.get("num") == num and a.get("etat", "VIGUEUR") in ("VIGUEUR", "VIGUEUR_DIFF"):
                    return a["id"]
            for s in noeud.get("sections") or []:
                r = parcourir(s)
                if r:
                    return r
            return None

        legiarti = parcourir(d)
        if not legiarti:
            raise PisteErreur(f"article {num} introuvable dans {legitext}")
        art = self.article(legiarti)
        art.fond = "loda"
        return art

    # --- Judilibre ---------------------------------------------------------
    def judilibre_recherche(self, requete: str, *, juridiction: str | list[str] | None = "cc",
                            chambre: str | None = None, date_debut: str | None = None,
                            date_fin: str | None = None, taille: int = 10, page: int = 0,
                            operateur: str = "and") -> list[dict]:
        """Recherche plein texte. juridiction : cc (Cour de cassation), ca (cours d'appel)."""
        d = self._get(JUDILIBRE + "/search", {
            "query": requete, "jurisdiction": juridiction, "chamber": chambre,
            "date_start": date_debut, "date_end": date_fin, "page_size": taille, "page": page,
            "operator": operateur, "sort": "date", "order": "desc", "resolve_references": "true",
        })
        return d.get("results", [])

    def judilibre_decision(self, id_: str) -> dict:
        return self._get(JUDILIBRE + "/decision", {"id": id_, "resolve_references": "true"})

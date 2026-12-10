"""Moteur de règles : lit un Dossier, renvoie la liste des anomalies.

Une fonction par règle de regles.yaml. Le texte affiché (titre, fondement,
explication, type) vient du YAML : JM peut le modifier sans toucher au code.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from importlib import resources
from typing import Callable, Iterator

import yaml

from .models import Anomalie, CleRepartition, Decompte, Dossier, PosteCharge, TypeAnomalie

# Règles fondées sur l'art. R145-35 : rétrogradées en « ambigu » si le bail est antérieur à Pinel.
REGLES_R145_35 = {"R03", "R05", "R06", "R07"}
CATEGORIE_VERS_REGLE_INTERDITE = {
    "gros_travaux": "R03",
    "impots_bailleur": "R06",
    "honoraires_gestion_loyers": "R05",
    "locaux_vacants": "R07",
}


@lru_cache
def charger_yaml(nom: str) -> dict:
    return yaml.safe_load(resources.files("lawyertool").joinpath(nom).read_text(encoding="utf-8"))


def taxonomie() -> dict:
    return charger_yaml("taxonomie.yaml")["categories"]


@dataclass
class Contexte:
    dossier: Dossier
    params: dict
    regles: dict

    def anomalie(self, regle_id: str, **kwargs) -> Anomalie:
        r = self.regles[regle_id]
        champs = dict(
            regle_id=regle_id,
            type=TypeAnomalie(r["type"]),
            titre=r["titre"],
            explication=r["explication"],
            fondement=r["fondement"],
            gravite=r.get("gravite", "moyenne"),
            statut_regle=r.get("statut", "a_valider"),
        )
        champs.update(kwargs)
        if "montant" in champs:
            champs["montant"] = round(max(0.0, champs["montant"]), 2)
        return Anomalie(**champs)

    @property
    def tol(self) -> float:
        return float(self.params["tolerance_euros"])


def _poste_kw(d: Decompte, p: PosteCharge) -> dict:
    return dict(annee=d.annee, poste=p.libelle, categorie=p.categorie, source=p.source)


def quote_part_selon_bail(ctx: Contexte, p: PosteCharge) -> float | None:
    """Quote-part théorique avec la clé surface du bail, sur la surface TOTALE de l'immeuble."""
    b = ctx.dossier.bail
    if b.cle_repartition != CleRepartition.SURFACE or p.montant_immeuble is None:
        return None
    if not b.surface_lot_m2 or not b.surface_totale_immeuble_m2:
        return None
    return p.montant_immeuble * b.surface_lot_m2 / b.surface_totale_immeuble_m2


# ---------------------------------------------------------------- règles bail


def r01_inventaire(ctx: Contexte) -> Iterator[Anomalie]:
    b = ctx.dossier.bail
    if not b.inventaire:
        yield ctx.anomalie("R01", source=b.sources[0] if b.sources else None)


def r11_cle_absente(ctx: Contexte) -> Iterator[Anomalie]:
    if ctx.dossier.bail.cle_repartition == CleRepartition.NON_PRECISEE:
        yield ctx.anomalie("R11")


def r17_regime(ctx: Contexte) -> Iterator[Anomalie]:
    if not regime_pinel(ctx):
        yield ctx.anomalie("R17")


def regime_pinel(ctx: Contexte) -> bool:
    b = ctx.dossier.bail
    seuil = ctx.params["date_regime_pinel"]
    if isinstance(seuil, str):
        seuil = date.fromisoformat(seuil)
    reference = max(d for d in (b.date_signature, b.date_dernier_renouvellement) if d)
    return reference >= seuil


# ---------------------------------------------------------------- règles par poste


def r_postes(ctx: Contexte) -> Iterator[Anomalie]:
    taxo = taxonomie()
    b = ctx.dossier.bail
    for d in ctx.dossier.decomptes:
        for p in d.postes:
            kw = _poste_kw(d, p)
            cat = taxo.get(p.categorie)

            # Catégories interdites (R03, R05, R06, R07)
            if p.categorie in CATEGORIE_VERS_REGLE_INTERDITE:
                regle = CATEGORIE_VERS_REGLE_INTERDITE[p.categorie]
                yield ctx.anomalie(regle, montant=p.quote_part, **kw)
            elif p.categorie == "travaux_vetuste_conformite":
                yield ctx.anomalie("R04", montant=p.quote_part, **kw)
            elif cat is None or p.categorie == "frais_divers":
                yield ctx.anomalie("R16", montant=p.quote_part, **kw)
            elif p.categorie not in b.inventaire:
                a = ctx.anomalie("R02", montant=p.quote_part, **kw)
                if not b.inventaire:
                    # Pas d'inventaire du tout : principe défavorable au bailleur, mais à apprécier.
                    a.type = TypeAnomalie.AMBIGU
                    a.explication += " Le bail ne contient qu'une clause générale : à apprécier."
                yield a

            if not p.justificatif:
                yield ctx.anomalie("R10", montant=p.quote_part, **kw)

            # Clé appliquée différente de celle du bail
            if (
                b.cle_repartition != CleRepartition.NON_PRECISEE
                and p.cle_appliquee != CleRepartition.NON_PRECISEE
                and p.cle_appliquee != b.cle_repartition
            ):
                attendu = None
                if p.montant_immeuble is not None and b.cle_repartition == CleRepartition.SURFACE:
                    attendu = quote_part_selon_bail(ctx, p)
                ecart = (p.quote_part - attendu) if attendu is not None else 0.0
                yield ctx.anomalie("R12", montant=ecart, **kw)


def r07_vacants(ctx: Contexte) -> Iterator[Anomalie]:
    b = ctx.dossier.bail
    if not b.surface_totale_immeuble_m2 or b.cle_repartition != CleRepartition.SURFACE:
        return
    for d in ctx.dossier.decomptes:
        if not d.surface_repartition_m2 or d.surface_repartition_m2 >= b.surface_totale_immeuble_m2 - 0.5:
            continue
        excedent = 0.0
        for p in d.postes:
            if p.cle_appliquee == CleRepartition.SURFACE and p.categorie not in CATEGORIE_VERS_REGLE_INTERDITE:
                attendu = quote_part_selon_bail(ctx, p)
                if attendu is not None:
                    excedent += p.quote_part - attendu
        if excedent > ctx.tol:
            yield ctx.anomalie(
                "R07",
                annee=d.annee,
                categorie="locaux_vacants",
                montant=excedent,
                explication=(
                    ctx.regles["R07"]["explication"]
                    + f" Surface de répartition : {d.surface_repartition_m2:g} m² au lieu de "
                    f"{b.surface_totale_immeuble_m2:g} m²."
                ),
            )


# ---------------------------------------------------------------- règles annuelles


def r08_retard(ctx: Contexte) -> Iterator[Anomalie]:
    mois, jour = (int(x) for x in ctx.params["jour_limite_etat_recap"].split("-"))
    for d in ctx.dossier.decomptes:
        limite = date(d.annee + 1, mois, jour)
        if d.date_envoi and d.date_envoi > limite:
            yield ctx.anomalie(
                "R08",
                annee=d.annee,
                explication=ctx.regles["R08"]["explication"]
                + f" Envoyé le {d.date_envoi:%d/%m/%Y}, limite le {limite:%d/%m/%Y}.",
            )


def r09_sans_regularisation(ctx: Contexte) -> Iterator[Anomalie]:
    faites = {d.annee for d in ctx.dossier.decomptes}
    prov = ctx.dossier.bail.provision_trimestrielle
    for annee in sorted(set(ctx.dossier.annees_provisions) - faites):
        if annee >= ctx.dossier.date_analyse.year:
            continue  # année en cours : pas encore régularisable
        if annee + 1 == ctx.dossier.date_analyse.year:
            mois, jour = (int(x) for x in ctx.params["jour_limite_etat_recap"].split("-"))
            if ctx.dossier.date_analyse <= date(annee + 1, mois, jour):
                continue  # délai pas encore expiré
        yield ctx.anomalie("R09", annee=annee, montant=(prov or 0) * 4)


def r13_r14_evolution(ctx: Contexte) -> Iterator[Anomalie]:
    seuil = float(ctx.params["seuil_hausse"])
    par_annee: dict[int, dict[str, PosteCharge]] = defaultdict(dict)
    decomptes = {d.annee: d for d in ctx.dossier.decomptes}
    for d in ctx.dossier.decomptes:
        for p in d.postes:
            par_annee[d.annee][p.categorie] = p
    for annee in sorted(par_annee):
        prec = par_annee.get(annee - 1)
        if not prec:
            continue
        for cat, p in par_annee[annee].items():
            q = prec.get(cat)
            if q is None:
                continue
            kw = _poste_kw(decomptes[annee], p)
            if (
                p.cle_appliquee != q.cle_appliquee
                and CleRepartition.NON_PRECISEE not in (p.cle_appliquee, q.cle_appliquee)
            ):
                yield ctx.anomalie(
                    "R13",
                    explication=ctx.regles["R13"]["explication"]
                    + f" {annee - 1} : {q.cle_appliquee.value} ; {annee} : {p.cle_appliquee.value}.",
                    **kw,
                )
            if q.quote_part > 0 and (p.quote_part - q.quote_part) / q.quote_part > seuil:
                hausse = (p.quote_part - q.quote_part) / q.quote_part
                yield ctx.anomalie(
                    "R14",
                    montant=p.quote_part - q.quote_part,
                    explication=ctx.regles["R14"]["explication"]
                    + f" {q.quote_part:,.2f} € → {p.quote_part:,.2f} € (+{hausse:.0%}).".replace(",", " "),
                    **kw,
                )


def r15_solde(ctx: Contexte) -> Iterator[Anomalie]:
    for d in ctx.dossier.decomptes:
        if d.solde_annonce is None or d.provisions_versees is None:
            continue
        calcule = d.total_quote_parts - d.provisions_versees
        ecart = d.solde_annonce - calcule
        if ecart > ctx.tol:
            yield ctx.anomalie(
                "R15",
                annee=d.annee,
                montant=ecart,
                explication=ctx.regles["R15"]["explication"]
                + f" Annoncé : {d.solde_annonce:.2f} € ; calculé : {calcule:.2f} €.",
            )


REGLES: list[Callable[[Contexte], Iterator[Anomalie]]] = [
    r17_regime,
    r01_inventaire,
    r11_cle_absente,
    r_postes,
    r07_vacants,
    r08_retard,
    r09_sans_regularisation,
    r13_r14_evolution,
    r15_solde,
]


def analyser(dossier: Dossier) -> list[Anomalie]:
    conf = charger_yaml("regles.yaml")
    ctx = Contexte(dossier=dossier, params=conf["parametres"], regles=conf["regles"])
    actives = {k for k, v in ctx.regles.items() if v.get("statut") != "rejete"}

    anomalies = [a for regle in REGLES for a in regle(ctx) if a.regle_id in actives]

    if not regime_pinel(ctx):
        for a in anomalies:
            if a.regle_id in REGLES_R145_35 and a.type == TypeAnomalie.NON_DU:
                a.type = TypeAnomalie.AMBIGU
                a.explication += " (Bail antérieur à Pinel : interdiction non applicable d'office.)"

    limite = dossier.date_analyse.year - int(ctx.params["prescription_annees"])
    prescrites = sorted({a.annee for a in anomalies if a.annee is not None and a.annee < limite})
    for a in anomalies:
        if a.annee is not None and a.annee < limite:
            a.prescrit = True
    if prescrites and "R18" in actives:
        anomalies.append(
            ctx.anomalie(
                "R18",
                explication=ctx.regles["R18"]["explication"]
                + " Années concernées : " + ", ".join(map(str, prescrites)) + ".",
            )
        )

    ordre = {TypeAnomalie.NON_DU: 0, TypeAnomalie.NON_JUSTIFIE: 1, TypeAnomalie.AMBIGU: 2}
    anomalies.sort(key=lambda a: (ordre[a.type], a.annee or 0, -a.montant))
    return anomalies


def totaux(anomalies: list[Anomalie]) -> dict[str, float]:
    """Totaux par type, sans double comptage d'un même poste.

    Un même poste peut déclencher plusieurs règles (ex. absent de l'inventaire ET sans
    justificatif) : pour chaque type, on retient le montant le plus élevé par (année, poste).
    Un poste compté en « non dû » n'est pas recompté dans les autres types.
    """
    res: dict[str, float] = {}
    deja: set[tuple] = set()
    for t in (TypeAnomalie.NON_DU, TypeAnomalie.NON_JUSTIFIE, TypeAnomalie.AMBIGU):
        par_cle: dict[tuple, float] = {}
        for i, a in enumerate(anomalies):
            if a.type != t or a.prescrit or a.montant <= 0:
                continue
            cle = (a.annee, a.poste) if a.poste else (a.annee, a.regle_id, i)
            if cle in deja:
                continue
            par_cle[cle] = max(par_cle.get(cle, 0.0), a.montant)
        res[t.value] = round(sum(par_cle.values()), 2)
        deja |= set(par_cle)
    return res

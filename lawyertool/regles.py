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

from .models import (
    Anomalie, CleRepartition, Decompte, Dossier, PerimetreBailleur, PosteCharge, RegimePinel,
    RegimePropriete, TypeAnomalie,
)

# Règles fondées sur l'art. R145-35 : rétrogradées en « ambigu » si le bail est antérieur à Pinel.
REGLES_R145_35 = {"R03", "R05", "R06", "R07"}
# Règles issues de L145-40-2 (loi Pinel, baux à compter du 1/09/2014) : supprimées avant.
REGLES_LOI_PINEL = {"R19"}
# Règles issues de R145-36 (décret, baux à compter du 5/11/2014) : supprimées avant.
REGLES_DECRET_PINEL = {"R08"}
# Règles fondées sur R145-36 mais aussi sur l'art. 1353 C. civ. : rétrogradées en « ambigu » avant le décret.
REGLES_R145_36 = {"R22"}
# Postes qui ne transitent pas par le syndic (impôts du lot, frais propres au bailleur).
HORS_SYNDIC = {"taxe_fonciere", "teom", "taxe_bureaux", "honoraires_gestion_loyers", "impots_bailleur"}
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
    """Quote-part théorique selon la clé du bail (surface totale ou tantièmes)."""
    b = ctx.dossier.bail
    if p.montant_immeuble is None:
        return None
    if b.cle_repartition == CleRepartition.SURFACE and b.surface_lot_m2 and b.surface_totale_immeuble_m2:
        return p.montant_immeuble * b.surface_lot_m2 / b.surface_totale_immeuble_m2
    if b.cle_repartition == CleRepartition.TANTIEMES and b.tantiemes_lot and b.tantiemes_total:
        return p.montant_immeuble * b.tantiemes_lot / b.tantiemes_total
    return None


# ---------------------------------------------------------------- situation


def propriete(ctx: Contexte) -> RegimePropriete:
    s = ctx.dossier.situation.regime_propriete
    return s if s != RegimePropriete.INCONNU else ctx.dossier.bail.regime_propriete


def perimetre(ctx: Contexte) -> PerimetreBailleur:
    s = ctx.dossier.situation.perimetre_bailleur
    p = s if s != PerimetreBailleur.INCONNU else ctx.dossier.bail.perimetre_bailleur
    if p == PerimetreBailleur.INCONNU and propriete(ctx) == RegimePropriete.MONOPROPRIETE:
        # Mono-propriété = un seul propriétaire pour tout l'immeuble.
        return PerimetreBailleur.IMMEUBLE_ENTIER
    return p


def plusieurs_locataires(ctx: Contexte) -> bool:
    return perimetre(ctx) in (PerimetreBailleur.PLUSIEURS_LOTS, PerimetreBailleur.IMMEUBLE_ENTIER)


# ---------------------------------------------------------------- règles bail


def r01_inventaire(ctx: Contexte) -> Iterator[Anomalie]:
    b = ctx.dossier.bail
    if not b.inventaire:
        yield ctx.anomalie("R01", source=b.sources[0] if b.sources else None)


def r11_cle_absente(ctx: Contexte) -> Iterator[Anomalie]:
    if ctx.dossier.bail.cle_repartition != CleRepartition.NON_PRECISEE:
        return
    a = ctx.anomalie("R11")
    if perimetre(ctx) == PerimetreBailleur.LOT_UNIQUE:
        a.gravite = "basse"
        a.explication = ("Le bailleur ne possède que le lot loué : la répartition entre locataires ne se pose pas, "
                         "mais le bail devrait préciser la base (quote-part de copropriété du lot, tantièmes).")
    yield a


def r19_cle_surface(ctx: Contexte) -> Iterator[Anomalie]:
    cle = ctx.dossier.bail.cle_repartition
    if plusieurs_locataires(ctx) and cle not in (CleRepartition.SURFACE, CleRepartition.NON_PRECISEE):
        yield ctx.anomalie(
            "R19", explication=ctx.regles["R19"]["explication"] + f" Clé prévue : {cle.value}."
        )


def r20_plafond_syndic(ctx: Contexte) -> Iterator[Anomalie]:
    if propriete(ctx) != RegimePropriete.COPROPRIETE or perimetre(ctx) != PerimetreBailleur.LOT_UNIQUE:
        return
    for d in ctx.dossier.decomptes:
        if d.charges_syndic_lot is None:
            continue
        refacture = sum(p.quote_part for p in d.postes
                        if p.categorie not in HORS_SYNDIC and p.cle_appliquee != CleRepartition.LOT)
        depassement = refacture - d.charges_syndic_lot
        if depassement > ctx.tol:
            yield ctx.anomalie(
                "R20", annee=d.annee, montant=depassement,
                explication=ctx.regles["R20"]["explication"]
                + f" Refacturé : {refacture:.2f} € ; appelé par le syndic : {d.charges_syndic_lot:.2f} €.",
            )


def r17_regime(ctx: Contexte) -> Iterator[Anomalie]:
    if not regime_pinel(ctx):
        a = ctx.anomalie("R17")
        if ctx.dossier.situation.regime_pinel == RegimePinel.AVANT:
            a.explication = a.explication.replace("Le bail a été conclu", "Selon la déclaration, le bail a été conclu")
        elif loi_pinel(ctx):
            a.explication += (f" Le bail ({_date_reference(ctx):%d/%m/%Y}) se situe entre le 1er septembre et le"
                              " 4 novembre 2014 : l'art. L145-40-2 (inventaire, répartition à la surface) s'applique,"
                              " mais pas les art. R145-35 à R145-37.")
        yield a


def _date_reference(ctx: Contexte) -> date:
    b = ctx.dossier.bail
    return max(d for d in (b.date_signature, b.date_dernier_renouvellement) if d)


def _param_date(ctx: Contexte, nom: str) -> date:
    v = ctx.params[nom]
    return date.fromisoformat(v) if isinstance(v, str) else v


def regime_pinel(ctx: Contexte) -> bool:
    """Bail soumis au décret Pinel (R145-35 à R145-37), conclu ou renouvelé à compter du 5/11/2014."""
    declare = ctx.dossier.situation.regime_pinel
    if declare != RegimePinel.AUTO:
        return declare == RegimePinel.APRES
    return _date_reference(ctx) >= _param_date(ctx, "date_regime_pinel")


def loi_pinel(ctx: Contexte) -> bool:
    """Bail soumis à L145-40-2 (loi Pinel), conclu ou renouvelé à compter du 1/09/2014."""
    declare = ctx.dossier.situation.regime_pinel
    if declare != RegimePinel.AUTO:
        return declare == RegimePinel.APRES
    return _date_reference(ctx) >= _param_date(ctx, "date_loi_pinel")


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
            elif p.categorie == "fonds_travaux":
                yield ctx.anomalie("R21", montant=p.quote_part, **kw)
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
                and p.cle_appliquee not in (CleRepartition.NON_PRECISEE, CleRepartition.LOT)
                and p.cle_appliquee != b.cle_repartition
            ):
                attendu = quote_part_selon_bail(ctx, p)
                ecart = (p.quote_part - attendu) if attendu is not None else 0.0
                yield ctx.anomalie("R12", montant=ecart, **kw)


def r07_vacants(ctx: Contexte) -> Iterator[Anomalie]:
    b = ctx.dossier.bail
    if not b.surface_totale_immeuble_m2 or b.cle_repartition != CleRepartition.SURFACE:
        return
    if perimetre(ctx) == PerimetreBailleur.LOT_UNIQUE:
        return  # un seul lot : pas d'autres locaux du bailleur dont la vacance pourrait être reportée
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


def r22_justificatifs(ctx: Contexte) -> Iterator[Anomalie]:
    for d in ctx.dossier.decomptes:
        if d.justificatifs_demandes_le is None or d.justificatifs_adresses is not False:
            continue
        detail = f" Demande du {d.justificatifs_demandes_le:%d/%m/%Y}."
        for p in d.postes:
            if p.quote_part <= 0:
                continue
            yield ctx.anomalie("R22", montant=p.quote_part, **_poste_kw(d, p),
                               explication=ctx.regles["R22"]["explication"] + detail)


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
    r19_cle_surface,
    r20_plafond_syndic,
    r_postes,
    r07_vacants,
    r08_retard,
    r09_sans_regularisation,
    r22_justificatifs,
    r13_r14_evolution,
    r15_solde,
]


def analyser(dossier: Dossier) -> list[Anomalie]:
    conf = charger_yaml("regles.yaml")
    ctx = Contexte(dossier=dossier, params=conf["parametres"], regles=conf["regles"])
    actives = {k for k, v in ctx.regles.items() if v.get("statut") != "rejete"}

    anomalies = [a for regle in REGLES for a in regle(ctx) if a.regle_id in actives]

    if not loi_pinel(ctx):
        anomalies = [a for a in anomalies if a.regle_id not in REGLES_LOI_PINEL]
    if not regime_pinel(ctx):
        anomalies = [a for a in anomalies if a.regle_id not in REGLES_DECRET_PINEL]
        for a in anomalies:
            if a.regle_id in REGLES_R145_35 and a.type == TypeAnomalie.NON_DU:
                a.type = TypeAnomalie.AMBIGU
                a.explication += " (Bail antérieur au décret Pinel du 5/11/2014 : interdiction non applicable d'office.)"
            elif a.regle_id in REGLES_R145_36 and a.type == TypeAnomalie.NON_JUSTIFIE:
                a.type = TypeAnomalie.AMBIGU
                a.explication += (" (Bail antérieur au décret Pinel du 5/11/2014 : l'obligation d'adresser les"
                                  " justificatifs de R145-36 ne s'applique pas ; reste la charge de la preuve, art. 1353 C. civ.)")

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


LIBELLES_SITUATION = {
    "copropriete": "copropriété", "monopropriete": "mono-propriété", "inconnu": "inconnu",
    "lot_unique": "bailleur propriétaire du seul lot loué",
    "plusieurs_lots": "bailleur propriétaire de plusieurs lots",
    "immeuble_entier": "bailleur propriétaire de tout l'immeuble",
}


def situation_effective(dossier: Dossier) -> dict:
    """Les trois données de contexte retenues pour l'analyse, et ce qui reste à préciser."""
    conf = charger_yaml("regles.yaml")
    ctx = Contexte(dossier=dossier, params=conf["parametres"], regles=conf["regles"])
    pr, pe = propriete(ctx), perimetre(ctx)
    manquant = []
    if pr == RegimePropriete.INCONNU:
        manquant.append("copropriété ou mono-propriété (--propriete)")
    if pe == PerimetreBailleur.INCONNU:
        manquant.append("le bailleur possède-t-il d'autres lots ? (--perimetre)")
    if pr == RegimePropriete.MONOPROPRIETE and pe == PerimetreBailleur.LOT_UNIQUE:
        manquant.append("incohérence : mono-propriété mais bailleur propriétaire d'un seul lot")
    pinel = regime_pinel(ctx)
    return {
        "propriete": LIBELLES_SITUATION[pr.value],
        "perimetre": LIBELLES_SITUATION[pe.value],
        "pinel": "après" if pinel else "avant",
        "pinel_origine": "déclaré" if dossier.situation.regime_pinel != RegimePinel.AUTO else "déduit des dates",
        "origine": "déclarée" if dossier.situation.origine == "declare" else "lue dans le bail",
        "manquant": manquant,
    }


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

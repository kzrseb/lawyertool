"""Génère des dossiers de charges FICTIFS avec des anomalies connues.

Chaque dossier produit :
  bail.pdf, decompte_AAAA.pdf   -> ce que l'outil lit
  dossier.json                  -> la donnée structurée exacte (pour tester le moteur seul)
  verite.json                   -> les anomalies attendues (la « réponse » du test)

Toutes les parties, adresses et montants sont inventés.

Usage : python -m synth.generer --sortie data/synthetique --nombre 20 --graine 42
"""
from __future__ import annotations

import argparse
import json
import random
import shutil
from datetime import date, timedelta
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from lawyertool.models import (
    Bail, CleRepartition, Decompte, Dossier, PerimetreBailleur, PosteCharge, RegimePropriete, Source,
)

DATE_ANALYSE = date(2026, 11, 15)

# Trois situations immobilières :
#   mono            : mono-propriété, le bailleur possède tout l'immeuble (clé surface)
#   copro_plusieurs : copropriété, le bailleur possède plusieurs lots (clé surface sur ses lots)
#   copro_lot       : copropriété, le bailleur ne possède que le lot loué (clé tantièmes)
TYPES = ["mono", "copro_plusieurs", "copro_lot"]
# Postes qui ne passent pas par le syndic : refacturés à 100 % du montant propre au lot.
HORS_SYNDIC = {"taxe_fonciere", "teom", "taxe_bureaux", "honoraires_gestion_loyers", "impots_bailleur"}
ANNEES = [2022, 2023, 2024]

# Libellés réalistes par catégorie (plusieurs variantes pour tester le classement).
LIBELLES = {
    "nettoyage_parties_communes": ["Nettoyage des parties communes", "Ménage et propreté des communs"],
    "entretien_parties_communes": ["Entretien courant des parties communes", "Menues réparations parties communes"],
    "ascenseur": ["Contrat d'entretien ascenseur", "Maintenance ascenseurs"],
    "chauffage_climatisation": ["Chauffage collectif", "Maintenance climatisation / CVC"],
    "eau": ["Eau parties communes", "Consommation d'eau générale"],
    "electricite_parties_communes": ["Électricité parties communes", "Éclairage des communs"],
    "gardiennage_securite": ["Gardiennage", "Surveillance et sécurité incendie"],
    "espaces_verts": ["Entretien des espaces verts", "Jardinage"],
    "assurance_immeuble": ["Assurance multirisque immeuble", "Prime d'assurance immeuble"],
    "honoraires_syndic": ["Honoraires de syndic", "Gestion technique de l'immeuble"],
    "taxe_fonciere": ["Taxe foncière", "Taxe foncière et taxes additionnelles"],
    "teom": ["Taxe d'enlèvement des ordures ménagères", "TEOM"],
    "taxe_bureaux": ["Taxe sur les bureaux"],
}
BASE_IMMEUBLE = {  # coût annuel immeuble (€) min, max
    "nettoyage_parties_communes": (18000, 45000),
    "entretien_parties_communes": (6000, 20000),
    "ascenseur": (4000, 12000),
    "chauffage_climatisation": (15000, 60000),
    "eau": (2000, 8000),
    "electricite_parties_communes": (3000, 12000),
    "gardiennage_securite": (25000, 70000),
    "espaces_verts": (3000, 10000),
    "assurance_immeuble": (8000, 25000),
    "honoraires_syndic": (6000, 18000),
    "taxe_fonciere": (30000, 120000),
    "teom": (5000, 20000),
    "taxe_bureaux": (8000, 30000),
}
LIBELLE_CLAUSE = {
    "nettoyage_parties_communes": "le nettoyage des parties communes",
    "entretien_parties_communes": "l'entretien courant et les menues réparations des parties communes",
    "ascenseur": "l'entretien et la maintenance des ascenseurs",
    "chauffage_climatisation": "le chauffage et la climatisation (exploitation et entretien)",
    "eau": "les consommations d'eau des parties communes",
    "electricite_parties_communes": "l'électricité des parties communes",
    "gardiennage_securite": "le gardiennage, la surveillance et la sécurité incendie",
    "espaces_verts": "l'entretien des espaces verts",
    "assurance_immeuble": "la prime d'assurance de l'immeuble",
    "honoraires_syndic": "les honoraires de syndic au titre de la gestion technique de l'immeuble",
    "taxe_fonciere": "la taxe foncière et les taxes additionnelles",
    "teom": "la taxe d'enlèvement des ordures ménagères",
    "taxe_bureaux": "la taxe sur les bureaux, locaux commerciaux et de stockage",
}
BAILLEURS = ["SCI Les Tilleuls", "SCI Horizon Patrimoine", "Foncière du Parc", "SCI Saint-Roch", "SAS Immo Delta"]
LOCATAIRES = [
    "SARL Boulangerie des Halles", "SAS Optique Lumière", "Cabinet Dentaire du Centre",
    "SARL Fleurs & Co", "SAS Pharmacie de la Gare", "EURL Atelier Vélo", "SARL Le Comptoir",
    "Cabinet d'Expertise Comptable Martin", "SAS Franchise BioMarché",
]
VILLES = ["Lyon", "Nantes", "Bordeaux", "Lille", "Rennes", "Toulouse", "Montpellier"]


def r2(x: float) -> float:
    return round(x + 1e-9, 2)


class Fabrique:
    def __init__(self, ref: str, rng: random.Random, type_immeuble: str = "mono"):
        self.ref = ref
        self.type = type_immeuble
        self.rng = rng
        self.attendu: list[dict] = []
        self.meta = {
            "bailleur": rng.choice(BAILLEURS),
            "locataire": rng.choice(LOCATAIRES),
            "ville": rng.choice(VILLES),
            "adresse": f"{rng.randint(2, 120)} rue {rng.choice(['de la République', 'Victor Hugo', 'des Arts', 'du Commerce', 'Pasteur'])}",
        }
        surface_totale = rng.choice([1800, 2400, 3200, 4000, 5500])
        if type_immeuble == "copro_plusieurs":
            surface_totale = rng.choice([600, 900, 1200, 1500])  # surface des lots du bailleur
        self.bail = Bail(
            date_signature=date(rng.randint(2015, 2021), rng.randint(1, 12), rng.randint(1, 28)),
            surface_lot_m2=float(rng.choice([85, 120, 150, 210, 320, 400])),
            surface_totale_immeuble_m2=float(surface_totale),
            inventaire=[],
            cle_repartition=CleRepartition.SURFACE,
            regime_propriete=RegimePropriete.MONOPROPRIETE if type_immeuble == "mono" else RegimePropriete.COPROPRIETE,
            perimetre_bailleur={
                "mono": PerimetreBailleur.IMMEUBLE_ENTIER,
                "copro_plusieurs": PerimetreBailleur.PLUSIEURS_LOTS,
                "copro_lot": PerimetreBailleur.LOT_UNIQUE,
            }[type_immeuble],
        )
        self.lot_numero = rng.randint(3, 60)
        if type_immeuble == "copro_lot":
            self.bail.surface_totale_immeuble_m2 = None
            self.bail.cle_repartition = CleRepartition.TANTIEMES
            self.bail.tantiemes_lot = float(rng.choice([120, 180, 250, 340, 480]))
            self.bail.tantiemes_total = 10000.0
        self.surfacturation: dict[int, float] = {}
        cats = list(LIBELLES)
        rng.shuffle(cats)
        self.categories = sorted(cats[: rng.randint(7, 10)])
        self.bail.inventaire = list(self.categories)
        self.base = {c: rng.uniform(*BASE_IMMEUBLE[c]) for c in self.categories}
        self.libelles = {c: rng.choice(LIBELLES[c]) for c in self.categories}
        self.croissance = {c: rng.uniform(0.0, 0.04) for c in self.categories}
        self.decomptes: dict[int, Decompte] = {}
        self.annees_provisions = list(ANNEES)
        self.erreurs_solde: dict[int, float] = {}
        self.annees_retard: set[int] = set()

    # ---------------------------------------------------------- construction normale
    def ratio(self, surface_repartition: float | None = None) -> float:
        if self.type == "copro_lot":
            return self.bail.tantiemes_lot / self.bail.tantiemes_total
        return self.bail.surface_lot_m2 / (surface_repartition or self.bail.surface_totale_immeuble_m2)

    def au_lot(self, categorie: str) -> bool:
        return self.type == "copro_lot" and categorie in HORS_SYNDIC

    def montant_stocke(self, montant: float, categorie: str) -> float:
        """Montant affiché dans la colonne « montant » : celui du lot pour les postes propres au lot."""
        return montant * self.ratio() if self.au_lot(categorie) else montant

    def qp(self, montant_stocke: float, categorie: str, surface_repartition: float | None = None) -> float:
        return montant_stocke if self.au_lot(categorie) else montant_stocke * self.ratio(surface_repartition)

    def cle(self, categorie: str) -> CleRepartition:
        if self.type == "copro_lot":
            return CleRepartition.LOT if categorie in HORS_SYNDIC else CleRepartition.TANTIEMES
        return CleRepartition.SURFACE

    def construire(self):
        n = 0
        for annee in ANNEES:
            postes = []
            for c in self.categories:
                montant = r2(self.montant_stocke(self.base[c] * (1 + self.croissance[c]) ** (annee - ANNEES[0]), c))
                n += 1
                postes.append(
                    PosteCharge(
                        libelle=self.libelles[c],
                        categorie=c,
                        montant_immeuble=montant,
                        quote_part=r2(self.qp(montant, c)),
                        cle_appliquee=self.cle(c),
                        justificatif=f"FAC-{annee}-{n:04d}",
                    )
                )
            self.decomptes[annee] = Decompte(
                annee=annee,
                date_envoi=date(annee + 1, self.rng.randint(3, 6), self.rng.randint(1, 28)),
                surface_repartition_m2=self.bail.surface_totale_immeuble_m2,
                postes=postes,
            )
        total_moyen = sum(p.quote_part for p in self.decomptes[ANNEES[0]].postes)
        self.bail.provision_trimestrielle = float(round(total_moyen / 4 * self.rng.uniform(0.9, 1.05), -1))

    def finaliser(self):
        for d in self.decomptes.values():
            if self.type != "mono":
                # Copropriété : délai = 3 mois après l'approbation des comptes par l'AG (R145-36).
                if d.annee in self.annees_retard:
                    d.date_reddition_copro = date(d.annee + 1, 4, self.rng.randint(1, 30))
                else:
                    d.date_reddition_copro = d.date_envoi - timedelta(days=self.rng.randint(15, 60))
            d.provisions_versees = r2(self.bail.provision_trimestrielle * 4)
            d.solde_annonce = r2(d.total_quote_parts - d.provisions_versees + self.erreurs_solde.get(d.annee, 0))
            if self.type == "copro_lot":
                d.charges_syndic_lot = r2(
                    sum(p.quote_part for p in d.postes if p.categorie not in HORS_SYNDIC)
                    - self.surfacturation.get(d.annee, 0)
                )
        for att in self.attendu:  # montants calculés après toutes les injections
            if callable(att["montant"]):
                att["montant"] = r2(att["montant"]())

    def attendre(self, regle_id: str, annee=None, categorie=None, montant=None, type_=None):
        self.attendu.append(
            {"regle_id": regle_id, "annee": annee, "categorie": categorie,
             "montant": montant if (montant is None or callable(montant)) else r2(montant), "type": type_}
        )

    # ---------------------------------------------------------- injecteurs
    def _ajouter_poste(self, annee, libelle, categorie, montant_immeuble, justificatif=True):
        montant = r2(self.montant_stocke(montant_immeuble, categorie))
        p = PosteCharge(
            libelle=libelle, categorie=categorie, montant_immeuble=montant,
            quote_part=r2(self.qp(montant, categorie)), cle_appliquee=self.cle(categorie),
            justificatif=f"FAC-{annee}-9{self.rng.randint(100, 999)}" if justificatif else None,
        )
        self.decomptes[annee].postes.append(p)
        return p

    def inj_gros_travaux(self):
        a = self.rng.choice(ANNEES)
        p = self._ajouter_poste(a, self.rng.choice(["Réfection de la toiture", "Travaux de charpente et couverture"]),
                                "gros_travaux", self.rng.uniform(40000, 150000))
        self.attendre("R03", a, "gros_travaux", p.quote_part, "non_du")

    def inj_honoraires_gestion(self):
        base = self.rng.uniform(8000, 20000)
        for i, a in enumerate(ANNEES):
            p = self._ajouter_poste(a, "Honoraires de gestion locative", "honoraires_gestion_loyers",
                                    base * 1.02 ** i)
            self.attendre("R05", a, "honoraires_gestion_loyers", p.quote_part, "non_du")

    def inj_impot_bailleur(self):
        a = self.rng.choice(ANNEES)
        p = self._ajouter_poste(a, "Contribution économique territoriale (CET)", "impots_bailleur",
                                self.rng.uniform(5000, 15000))
        self.attendre("R06", a, "impots_bailleur", p.quote_part, "non_du")

    def inj_vetuste(self):
        a = self.rng.choice(ANNEES)
        p = self._ajouter_poste(a, "Mise en conformité accessibilité PMR", "travaux_vetuste_conformite",
                                self.rng.uniform(15000, 50000))
        self.attendre("R04", a, "travaux_vetuste_conformite", p.quote_part, "ambigu")

    def inj_divers(self):
        a = self.rng.choice(ANNEES)
        p = self._ajouter_poste(a, "Frais divers", "frais_divers", self.rng.uniform(2000, 9000))
        self.attendre("R16", a, "frais_divers", p.quote_part, "ambigu")

    def inj_hors_inventaire(self):
        candidats = [c for c in self.categories]
        c = self.rng.choice(candidats)
        self.bail.inventaire.remove(c)
        for a in ANNEES:
            p = next(p for p in self.decomptes[a].postes if p.categorie == c)
            self.attendre("R02", a, c, lambda p=p: p.quote_part, "non_du")

    def inj_sans_justificatif(self):
        a = self.rng.choice(ANNEES)
        p = self.rng.choice(self.decomptes[a].postes[: len(self.categories)])
        p.justificatif = None
        self.attendre("R10", a, p.categorie, lambda p=p: p.quote_part, "non_justifie")

    def inj_hausse(self):
        a = ANNEES[-1]
        p = self.rng.choice(self.decomptes[a].postes[: len(self.categories)])
        prec = next(q for q in self.decomptes[a - 1].postes if q.categorie == p.categorie)
        p.montant_immeuble = r2(p.montant_immeuble * 1.45)
        p.quote_part = r2(self.qp(p.montant_immeuble, p.categorie))
        self.attendre("R14", a, p.categorie, p.quote_part - prec.quote_part, "ambigu")

    def inj_vacants(self):
        a = self.rng.choice(ANNEES[1:])
        d = self.decomptes[a]
        d.surface_repartition_m2 = float(round(self.bail.surface_totale_immeuble_m2 * 0.85))
        exces = 0.0
        for p in d.postes:
            if p.categorie in self.categories:
                juste = p.quote_part
                p.quote_part = r2(self.qp(p.montant_immeuble, p.categorie, d.surface_repartition_m2))
                exces += p.quote_part - juste
        self.attendre("R07", a, "locaux_vacants", exces, "non_du")

    def inj_cle_changee(self):
        a = ANNEES[-1]
        p = self.rng.choice(self.decomptes[a].postes[: len(self.categories)])
        juste = p.quote_part
        p.cle_appliquee = CleRepartition.TANTIEMES
        p.quote_part = r2(juste * 1.15)
        self.attendre("R12", a, p.categorie, p.quote_part - juste, "non_du")
        self.attendre("R13", a, p.categorie, None, "ambigu")

    def inj_retard(self):
        a = self.rng.choice(ANNEES)
        self.decomptes[a].date_envoi = date(a + 1, 12, self.rng.randint(1, 20))
        self.annees_retard.add(a)
        self.attendre("R08", a, None, None, "non_justifie")

    def inj_sans_regularisation(self):
        self.annees_provisions.append(2025)
        self.attendre("R09", 2025, None, self.bail.provision_trimestrielle * 4, "non_justifie")

    def inj_solde_errone(self):
        a = self.rng.choice(ANNEES)
        self.erreurs_solde[a] = 350.0
        self.attendre("R15", a, None, 350.0, "non_du")

    def inj_surfacturation(self):
        """Copropriété, lot unique : un poste refacturé plus cher que l'appel du syndic."""
        a = self.rng.choice(ANNEES)
        p = self.rng.choice([q for q in self.decomptes[a].postes[: len(self.categories)] if q.categorie not in HORS_SYNDIC])
        delta = r2(p.quote_part * 0.12)
        p.quote_part = r2(p.quote_part + delta)
        self.surfacturation[a] = delta
        self.attendre("R20", a, None, delta, "non_du")

    def inj_fonds_travaux(self):
        a = self.rng.choice(ANNEES)
        p = self._ajouter_poste(a, "Cotisation au fonds de travaux (loi ALUR)", "fonds_travaux",
                                self.rng.uniform(6000, 20000))
        self.attendre("R21", a, "fonds_travaux", p.quote_part, "ambigu")

    INJECTEURS = [
        "gros_travaux", "honoraires_gestion", "impot_bailleur", "vetuste", "divers", "hors_inventaire",
        "sans_justificatif", "hausse", "vacants", "cle_changee", "retard", "sans_regularisation", "solde_errone",
        "surfacturation", "fonds_travaux",
    ]
    INTERDITS_PAR_TYPE = {
        "mono": {"surfacturation", "fonds_travaux"},
        "copro_plusieurs": {"surfacturation"},
        "copro_lot": {"vacants", "cle_changee"},
    }

    def injecteurs_possibles(self) -> list[str]:
        return [n for n in self.INJECTEURS if n not in self.INTERDITS_PAR_TYPE[self.type]]

    # ---------------------------------------------------------- scénarios entiers
    def scen_clause_generale(self):
        self.bail.inventaire = []
        self.bail.clause_generale = True
        self.attendre("R01", type_="ambigu")
        # Bail post-Pinel : une clause générale ne vaut pas inventaire -> non dû (L145-40-2).
        type_r02 = "non_du" if self.bail.date_signature >= date(2014, 9, 1) else "ambigu"
        for a in ANNEES:
            for p in self.decomptes[a].postes:
                self.attendre("R02", a, p.categorie, lambda p=p: p.quote_part, type_r02)

    def scen_cle_absente(self):
        self.bail.cle_repartition = CleRepartition.NON_PRECISEE
        self.attendre("R11", type_="ambigu")

    def scen_cle_chiffre_affaires(self):
        """Plusieurs locataires, mais clé au chiffre d'affaires au lieu de la surface exploitée."""
        self.bail.cle_repartition = CleRepartition.CHIFFRE_AFFAIRES
        for d in self.decomptes.values():
            for p in d.postes:
                p.cle_appliquee = CleRepartition.CHIFFRE_AFFAIRES
        self.attendre("R19", type_="ambigu")

    def scen_ante_pinel(self):
        self.bail.date_signature = date(2011, 4, 1)
        self.attendre("R17", type_="ambigu")

    # ---------------------------------------------------------- sortie
    def dossier(self) -> Dossier:
        self.bail.sources = [Source(document="bail.pdf", page=1)]
        for a, d in self.decomptes.items():
            d.sources = [Source(document=f"decompte_{a}.pdf", page=1)]
        return Dossier(
            reference=self.ref, date_analyse=DATE_ANALYSE, bail=self.bail,
            decomptes=[self.decomptes[a] for a in sorted(self.decomptes)],
            annees_provisions=sorted(set(self.annees_provisions)),
        )


# ====================================================================== PDF

STYLES = getSampleStyleSheet()


def _p(txt, style="BodyText"):
    return Paragraph(txt, STYLES[style])


def eur(x: float) -> str:
    return f"{x:,.2f} €".replace(",", " ").replace(".", ",")


def pdf_bail(f: Fabrique, chemin: Path):
    b, m = f.bail, f.meta
    el = [
        _p("BAIL COMMERCIAL", "Title"),
        _p(f"Entre les soussignés : <b>{m['bailleur']}</b>, ci-après « le Bailleur », "
           f"et <b>{m['locataire']}</b>, ci-après « le Preneur »."),
        _p(f"Fait à {m['ville']}, le {b.date_signature:%d/%m/%Y}."),
        _p("ARTICLE 1 – DÉSIGNATION", "Heading3"),
        _p(f"Local commercial situé {m['adresse']}, {m['ville']}, d'une surface exploitée de {b.surface_lot_m2:g} m²."),
        _p(designation_situation(f)),
        _p("ARTICLE 2 – DURÉE", "Heading3"),
        _p("Le bail est consenti pour une durée de neuf années entières et consécutives."),
        _p("ARTICLE 3 – LOYER", "Heading3"),
        _p("Le loyer est payable trimestriellement et d'avance."),
        _p("ARTICLE 4 – CHARGES, IMPÔTS ET TAXES", "Heading3"),
    ]
    if b.clause_generale and not b.inventaire:
        el.append(_p("Le Preneur supportera l'ensemble des charges, impôts, taxes et prestations "
                     "de toute nature afférents à l'immeuble et aux locaux loués, sans exception ni réserve."))
    else:
        el.append(_p("Conformément à l'article L145-40-2 du Code de commerce, le Preneur remboursera au "
                     "Bailleur les seules catégories de charges, impôts et taxes suivantes :"))
        for c in b.inventaire:
            el.append(_p(f"- {LIBELLE_CLAUSE[c]} ;"))
        el.append(_p("Toute autre charge reste à la charge exclusive du Bailleur."))
    if b.cle_repartition == CleRepartition.SURFACE:
        base = "des lots du Bailleur" if f.type == "copro_plusieurs" else "de l'immeuble"
        el.append(_p(f"Répartition : les charges communes sont réparties au prorata de la surface exploitée "
                     f"par le Preneur ({b.surface_lot_m2:g} m²) rapportée à la surface totale {base} "
                     f"({b.surface_totale_immeuble_m2:g} m²)."))
    elif b.cle_repartition == CleRepartition.TANTIEMES:
        el.append(_p(f"Répartition : les charges de copropriété sont refacturées selon les tantièmes du lot "
                     f"({b.tantiemes_lot:g}/{b.tantiemes_total:g}èmes) ; les impôts et taxes propres au lot "
                     "sont refacturés en totalité."))
    elif b.cle_repartition == CleRepartition.CHIFFRE_AFFAIRES:
        el.append(_p("Répartition : les charges communes sont réparties entre les locataires au prorata "
                     "du chiffre d'affaires réalisé par chacun."))
    el.append(_p(f"Le Preneur versera une provision trimestrielle sur charges de {eur(b.provision_trimestrielle)}, "
                 "régularisée chaque année au vu de l'état récapitulatif annuel."))
    el.append(_p("ARTICLE 5 – TRAVAUX", "Heading3"))
    el.append(_p("Les grosses réparations visées à l'article 606 du Code civil demeurent à la charge du Bailleur."))
    SimpleDocTemplate(str(chemin), pagesize=A4, title="Bail commercial").build(el)


def designation_situation(f: Fabrique) -> str:
    b = f.bail
    if f.type == "mono":
        return (f"Le Bailleur est seul propriétaire de l'ensemble de l'immeuble, d'une surface totale de "
                f"{b.surface_totale_immeuble_m2:g} m², qu'il donne à bail à plusieurs locataires.")
    if f.type == "copro_plusieurs":
        return (f"L'immeuble est soumis au statut de la copropriété. Le Bailleur y est propriétaire de plusieurs "
                f"lots, d'une surface totale de {b.surface_totale_immeuble_m2:g} m², dont le lot n° {f.lot_numero} loué au Preneur.")
    return (f"L'immeuble est soumis au statut de la copropriété. Le Bailleur est propriétaire du seul lot loué "
            f"(lot n° {f.lot_numero}, représentant {b.tantiemes_lot:g}/{b.tantiemes_total:g}èmes des parties communes générales).")


def pdf_decompte(f: Fabrique, d: Decompte, chemin: Path):
    m = f.meta
    lignes = [["Poste", "Montant immeuble", "Clé", "Quote-part preneur", "Justificatif"]]
    for p in d.postes:
        lignes.append([p.libelle, eur(p.montant_immeuble), p.cle_appliquee.value, eur(p.quote_part),
                       p.justificatif or "—"])
    t = Table(lignes, colWidths=[6.2 * cm, 3.2 * cm, 2 * cm, 3.2 * cm, 2.8 * cm])
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
    ]))
    solde = d.solde_annonce
    libelle_solde = "Solde à régler par le preneur" if solde >= 0 else "Solde en faveur du preneur"
    el = [
        _p(f"ÉTAT RÉCAPITULATIF ANNUEL DES CHARGES – Exercice {d.annee}", "Title"),
        _p(f"Bailleur : {m['bailleur']} — Preneur : {m['locataire']}"),
        _p(f"Immeuble : {m['adresse']}, {m['ville']}"),
        _p(f"Établi le {d.date_envoi:%d/%m/%Y}"),
        _p(f"Surface de répartition : {d.surface_repartition_m2:g} m² — Surface du lot : {f.bail.surface_lot_m2:g} m²"
           if d.surface_repartition_m2 else
           f"Lot n° {f.lot_numero} — {f.bail.tantiemes_lot:g}/{f.bail.tantiemes_total:g}èmes"),
        Spacer(1, 0.4 * cm), t, Spacer(1, 0.4 * cm),
        *([_p(f"Comptes de copropriété approuvés par l'assemblée générale le {d.date_reddition_copro:%d/%m/%Y}")]
          if d.date_reddition_copro else []),
        *([_p(f"Charges appelées par le syndic pour le lot : {eur(d.charges_syndic_lot)}")]
          if d.charges_syndic_lot is not None else []),
        _p(f"Total quote-part : {eur(d.total_quote_parts)}"),
        _p(f"Provisions versées : {eur(d.provisions_versees)}"),
        _p(f"{libelle_solde} : {eur(abs(solde))}"),
    ]
    SimpleDocTemplate(str(chemin), pagesize=A4, title=f"Décompte {d.annee}").build(el)


# ====================================================================== orchestration


def generer(sortie: Path, nombre: int, graine: int) -> list[str]:
    rng = random.Random(graine)
    if sortie.exists():
        shutil.rmtree(sortie)
    sortie.mkdir(parents=True)
    refs = []
    # (scénario, type d'immeuble) des premiers dossiers ; ensuite tirage aléatoire.
    scenarios = [
        ("propre", "mono"), ("propre", "copro_plusieurs"), ("propre", "copro_lot"),
        ("clause_generale", "mono"), ("cle_absente", "mono"), ("ante_pinel", "mono"),
        ("cle_chiffre_affaires", "copro_plusieurs"), ("ante_pinel", "copro_lot"),
    ]
    for i in range(nombre):
        ref = f"SYN-{i + 1:03d}"
        scen, type_immeuble = scenarios[i] if i < len(scenarios) else ("aleatoire", rng.choice(TYPES))
        f = Fabrique(ref, rng, type_immeuble)
        f.construire()
        if scen == "clause_generale":
            f.scen_clause_generale()
        elif scen == "cle_absente":
            f.scen_cle_absente()
            f.inj_sans_justificatif()
        elif scen == "ante_pinel":
            f.scen_ante_pinel()
            f.inj_gros_travaux()  # attendu rétrogradé en « ambigu »
            f.attendu[-1]["type"] = "ambigu"
        elif scen == "cle_chiffre_affaires":
            f.scen_cle_chiffre_affaires()
        elif scen == "aleatoire":
            choix = rng.sample(f.injecteurs_possibles(), rng.randint(2, 5))
            # Ces injections modifient les mêmes quote-parts : une seule à la fois.
            exclusifs = [n for n in choix if n in ("vacants", "hausse", "cle_changee", "surfacturation")]
            choix = [n for n in choix if n not in exclusifs[1:]]
            for nom in choix:
                getattr(f, f"inj_{nom}")()
        f.finaliser()
        dossier = f.dossier()
        rep = sortie / ref
        rep.mkdir()
        pdf_bail(f, rep / "bail.pdf")
        for d in dossier.decomptes:
            pdf_decompte(f, d, rep / f"decompte_{d.annee}.pdf")
        (rep / "dossier.json").write_text(dossier.model_dump_json(indent=2), encoding="utf-8")
        verite = {"scenario": scen, "type_immeuble": type_immeuble, "annees_provisions": dossier.annees_provisions,
                  "date_analyse": DATE_ANALYSE.isoformat(), "attendu": f.attendu}
        (rep / "verite.json").write_text(json.dumps(verite, indent=2, ensure_ascii=False), encoding="utf-8")
        refs.append(ref)
    return refs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sortie", type=Path, default=Path("data/synthetique"))
    ap.add_argument("--nombre", type=int, default=20)
    ap.add_argument("--graine", type=int, default=42)
    a = ap.parse_args()
    refs = generer(a.sortie, a.nombre, a.graine)
    print(f"{len(refs)} dossiers générés dans {a.sortie}")


if __name__ == "__main__":
    main()

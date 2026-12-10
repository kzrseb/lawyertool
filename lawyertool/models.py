"""Modèle de données d'un dossier de charges.

Tout ce que l'extraction (IA ou heuristique) produit doit tenir dans ces objets.
Le moteur de règles ne lit QUE ces objets, jamais les PDF : on peut donc tester
les règles indépendamment de la qualité de l'extraction.
"""
from __future__ import annotations

from datetime import date
from enum import Enum

from pydantic import BaseModel, Field


class Partie(str, Enum):
    LOCATAIRE = "locataire"
    BAILLEUR = "bailleur"


class CleRepartition(str, Enum):
    SURFACE = "surface"
    TANTIEMES = "tantiemes"
    CHIFFRE_AFFAIRES = "chiffre_affaires"
    USAGE = "usage"
    FORFAIT = "forfait"
    NON_PRECISEE = "non_precisee"


class Source(BaseModel):
    """D'où vient une information : document, page, extrait cité."""

    document: str
    page: int | None = None
    extrait: str | None = None


class Bail(BaseModel):
    date_signature: date
    date_dernier_renouvellement: date | None = None
    surface_lot_m2: float | None = Field(None, description="Surface exploitée par le locataire")
    surface_totale_immeuble_m2: float | None = None
    # Catégories de charges listées par le bail (codes de taxonomie.yaml).
    inventaire: list[str] = Field(default_factory=list)
    # Le bail contient-il une formule générale type « toutes charges » ?
    clause_generale: bool = False
    cle_repartition: CleRepartition = CleRepartition.NON_PRECISEE
    provision_trimestrielle: float | None = None
    sources: list[Source] = Field(default_factory=list)


class PosteCharge(BaseModel):
    libelle: str
    categorie: str = Field(description="Code de taxonomie.yaml, ou 'inconnue'")
    montant_immeuble: float | None = Field(None, description="Coût total pour l'immeuble")
    quote_part: float = Field(description="Montant facturé au locataire")
    cle_appliquee: CleRepartition = CleRepartition.NON_PRECISEE
    justificatif: str | None = Field(None, description="Référence de la pièce, None si absente")
    source: Source | None = None


class Decompte(BaseModel):
    """État récapitulatif annuel / régularisation d'une année."""

    annee: int
    date_envoi: date | None = None
    # Surface utilisée comme dénominateur de la clé surface (détecte les locaux vacants).
    surface_repartition_m2: float | None = None
    postes: list[PosteCharge] = Field(default_factory=list)
    provisions_versees: float | None = None
    solde_annonce: float | None = Field(None, description="> 0 : le locataire doit payer ; < 0 : remboursement")
    sources: list[Source] = Field(default_factory=list)

    @property
    def total_quote_parts(self) -> float:
        return round(sum(p.quote_part for p in self.postes), 2)


class Dossier(BaseModel):
    reference: str
    partie: Partie = Partie.LOCATAIRE
    date_analyse: date = Field(default_factory=date.today)
    bail: Bail
    decomptes: list[Decompte] = Field(default_factory=list)
    # Années pour lesquelles des provisions ont été payées (même sans décompte reçu).
    annees_provisions: list[int] = Field(default_factory=list)


class TypeAnomalie(str, Enum):
    NON_DU = "non_du"
    NON_JUSTIFIE = "non_justifie"
    AMBIGU = "ambigu"


class Anomalie(BaseModel):
    regle_id: str
    type: TypeAnomalie
    titre: str
    explication: str
    fondement: str
    annee: int | None = None
    poste: str | None = None
    categorie: str | None = None
    montant: float = 0.0
    prescrit: bool = False
    gravite: str = "moyenne"
    statut_regle: str = "a_valider"
    source: Source | None = None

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
    LOT = "lot"  # 100 % du montant propre au lot (ex. taxe foncière du lot en copropriété)
    NON_PRECISEE = "non_precisee"


class RegimePropriete(str, Enum):
    COPROPRIETE = "copropriete"
    MONOPROPRIETE = "monopropriete"
    INCONNU = "inconnu"


class PerimetreBailleur(str, Enum):
    """Ce que possède le bailleur dans l'immeuble."""

    LOT_UNIQUE = "lot_unique"  # uniquement les locaux loués
    PLUSIEURS_LOTS = "plusieurs_lots"  # d'autres lots en plus de celui loué
    IMMEUBLE_ENTIER = "immeuble_entier"
    INCONNU = "inconnu"


class RegimePinel(str, Enum):
    """Bail signé (ou renouvelé) avant ou après l'entrée en vigueur de la loi Pinel."""

    AUTO = "auto"  # déduit des dates du bail
    AVANT = "avant"
    APRES = "apres"


class Situation(BaseModel):
    """Les trois données de contexte qui changent les règles applicables.

    Elles peuvent être déclarées par l'utilisateur (questionnaire / options de la ligne
    de commande) ou extraites du bail. Une valeur déclarée l'emporte toujours.
    """

    regime_propriete: RegimePropriete = RegimePropriete.INCONNU
    perimetre_bailleur: PerimetreBailleur = PerimetreBailleur.INCONNU
    regime_pinel: RegimePinel = RegimePinel.AUTO
    origine: str = Field("extrait", description="'declare' si saisi par l'utilisateur, 'extrait' si lu dans le bail")


class Source(BaseModel):
    """D'où vient une information : document, page, extrait cité."""

    document: str
    page: int | None = None
    extrait: str | None = None


class Bail(BaseModel):
    date_signature: date
    date_dernier_renouvellement: date | None = None
    surface_lot_m2: float | None = Field(None, description="Surface exploitée par le locataire")
    surface_totale_immeuble_m2: float | None = Field(
        None, description="Surface servant de base à la répartition : immeuble entier, ou ensemble des lots du bailleur"
    )
    tantiemes_lot: float | None = Field(None, description="Copropriété : tantièmes du lot loué")
    tantiemes_total: float | None = Field(None, description="Copropriété : total des tantièmes (ex. 10 000)")
    regime_propriete: RegimePropriete = RegimePropriete.INCONNU
    perimetre_bailleur: PerimetreBailleur = PerimetreBailleur.INCONNU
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
    # Copropriété : total des charges appelées par le syndic pour le(s) lot(s) loué(s) (relevé individuel).
    charges_syndic_lot: float | None = None
    postes: list[PosteCharge] = Field(default_factory=list)
    provisions_versees: float | None = None
    # Justificatifs (R145-36) : date de la demande du locataire, et réponse du bailleur.
    justificatifs_demandes_le: date | None = None
    justificatifs_adresses: bool | None = Field(
        None, description="True : adressés ; False : non adressés ou seulement « tenus à disposition » ; None : inconnu")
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
    situation: Situation = Field(default_factory=Situation)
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

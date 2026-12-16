"""Extracteur IA : Claude lit chaque PDF (y compris scanné) et remplit le modèle.

L'IA ne fait QUE de l'extraction et du classement. Elle ne décide jamais si une charge
est due : c'est le moteur de règles (regles.py) qui tranche, de façon traçable.

Confidentialité : le contenu des PDF est envoyé à l'API Anthropic. Pour des dossiers
clients réels, vérifier le cadre contractuel (zéro conservation des données) avant usage.

Prérequis : pip install 'lawyertool[ia]' puis `ant auth login` (ou ANTHROPIC_API_KEY).
"""
from __future__ import annotations

import base64
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from ..models import (
    Bail, CleRepartition, Decompte, Dossier, Partie, PerimetreBailleur, PosteCharge, RegimePropriete,
    Situation, Source,
)
from ..regles import taxonomie

MODELE = "claude-opus-5-5"

Cle = Literal["surface", "tantiemes", "chiffre_affaires", "usage", "forfait", "lot", "non_precisee"]


class ExtractionBail(BaseModel):
    est_un_bail: bool
    date_signature: str = Field(description="AAAA-MM-JJ")
    date_dernier_renouvellement: str | None = Field(description="AAAA-MM-JJ ou null")
    surface_lot_m2: float | None
    surface_totale_immeuble_m2: float | None = Field(
        description="Surface servant de base à la répartition (immeuble, ou ensemble des lots du bailleur)")
    tantiemes_lot: float | None
    tantiemes_total: float | None
    regime_propriete: Literal["copropriete", "monopropriete", "inconnu"] = Field(
        description="Immeuble soumis au statut de la copropriété, ou appartenant à un propriétaire unique")
    perimetre_bailleur: Literal["lot_unique", "plusieurs_lots", "immeuble_entier", "inconnu"] = Field(
        description="Ce que le bailleur possède dans l'immeuble, s'il est indiqué")
    inventaire: list[str] = Field(description="Codes de catégories que le bail met EXPRESSÉMENT à la charge du preneur")
    clause_generale: bool = Field(description="Le bail contient une formule générale type « toutes charges »")
    cle_repartition: Cle
    provision_trimestrielle: float | None
    page_clause_charges: int | None
    extrait_clause_charges: str | None = Field(description="Citation exacte, 300 caractères max")


class ExtractionPoste(BaseModel):
    libelle: str
    categorie: str
    montant_immeuble: float | None
    quote_part: float
    cle_appliquee: Cle
    justificatif: str | None
    page: int | None


class ExtractionDecompte(BaseModel):
    est_un_decompte: bool
    annee: int
    date_envoi: str | None = Field(description="AAAA-MM-JJ ou null")
    surface_repartition_m2: float | None
    date_reddition_copro: str | None = Field(
        description="Copropriété : date d'approbation des comptes de copropriété par l'AG (AAAA-MM-JJ), ou null")
    charges_syndic_lot: float | None = Field(
        description="Copropriété : total appelé par le syndic pour le lot, s'il figure au document")
    postes: list[ExtractionPoste]
    provisions_versees: float | None
    solde_annonce: float | None = Field(description="Positif si le preneur doit payer, négatif s'il est remboursé")


def _consigne_categories() -> str:
    lignes = [f"- {code} : {c['libelle']}" for code, c in taxonomie().items()]
    lignes.append("- inconnue : aucune catégorie ne correspond")
    return "\n".join(lignes)


SYSTEME = """Tu extrais des données de documents de baux commerciaux français (bail, état récapitulatif
annuel des charges, décompte de régularisation). Tu recopies fidèlement ce qui est écrit : tu n'inventes
aucune valeur, tu mets null quand l'information est absente. Tu ne juges pas si une charge est due.

Catégories de charges autorisées (utilise uniquement ces codes) :
{categories}
"""


def _client():
    try:
        import anthropic
    except ImportError as e:
        raise SystemExit("Extracteur IA : installer d'abord `pip install 'lawyertool[ia]'`.") from e
    return anthropic.Anthropic()


def _appel(client, pdf: Path, consigne: str, schema: type[BaseModel]):
    donnees = base64.standard_b64encode(pdf.read_bytes()).decode()
    reponse = client.beta.messages.parse(
        model=MODELE,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": "medium"},
        system=SYSTEME.format(categories=_consigne_categories()),
        messages=[{
            "role": "user",
            "content": [
                {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": donnees}},
                {"type": "text", "text": consigne},
            ],
        }],
        output_format=schema,
    )
    if reponse.stop_reason == "refusal":
        raise RuntimeError(f"Extraction refusée pour {pdf.name}")
    return reponse.parsed_output


def _d(s: str | None) -> date | None:
    try:
        return date.fromisoformat(s) if s else None
    except ValueError:
        return None


def extraire_dossier(
    repertoire: Path,
    reference: str | None = None,
    partie: Partie = Partie.LOCATAIRE,
    annees_provisions: list[int] | None = None,
    date_analyse: date | None = None,
    situation: Situation | None = None,
) -> Dossier:
    client = _client()
    codes = set(taxonomie())
    bail: Bail | None = None
    decomptes: list[Decompte] = []
    for pdf in sorted(repertoire.glob("*.pdf")):
        nom = pdf.name.lower()
        if "bail" in nom:
            e = _appel(client, pdf, "Ce document est-il un bail ? Si oui, extrais les informations demandées.", ExtractionBail)
            if not e.est_un_bail:
                continue
            bail = Bail(
                date_signature=_d(e.date_signature) or date(1900, 1, 1),
                date_dernier_renouvellement=_d(e.date_dernier_renouvellement),
                surface_lot_m2=e.surface_lot_m2,
                surface_totale_immeuble_m2=e.surface_totale_immeuble_m2,
                tantiemes_lot=e.tantiemes_lot,
                tantiemes_total=e.tantiemes_total,
                regime_propriete=RegimePropriete(e.regime_propriete),
                perimetre_bailleur=PerimetreBailleur(e.perimetre_bailleur),
                inventaire=[c for c in e.inventaire if c in codes],
                clause_generale=e.clause_generale,
                cle_repartition=CleRepartition(e.cle_repartition),
                provision_trimestrielle=e.provision_trimestrielle,
                sources=[Source(document=pdf.name, page=e.page_clause_charges, extrait=e.extrait_clause_charges)],
            )
        else:
            e = _appel(client, pdf, "Si ce document est un décompte ou état récapitulatif annuel de charges, "
                       "extrais chaque poste facturé au preneur.", ExtractionDecompte)
            if not e.est_un_decompte:
                continue
            decomptes.append(Decompte(
                annee=e.annee,
                date_envoi=_d(e.date_envoi),
                surface_repartition_m2=e.surface_repartition_m2,
                date_reddition_copro=_d(e.date_reddition_copro),
                charges_syndic_lot=e.charges_syndic_lot,
                provisions_versees=e.provisions_versees,
                solde_annonce=e.solde_annonce,
                sources=[Source(document=pdf.name)],
                postes=[PosteCharge(
                    libelle=p.libelle,
                    categorie=p.categorie if p.categorie in codes else "inconnue",
                    montant_immeuble=p.montant_immeuble,
                    quote_part=p.quote_part,
                    cle_appliquee=CleRepartition(p.cle_appliquee),
                    justificatif=p.justificatif,
                    source=Source(document=pdf.name, page=p.page, extrait=p.libelle),
                ) for p in e.postes],
            ))
    if bail is None:
        raise ValueError(f"Aucun bail trouvé dans {repertoire} (le nom du fichier doit contenir « bail »)")
    decomptes.sort(key=lambda d: d.annee)
    kw = {"date_analyse": date_analyse} if date_analyse else {}
    return Dossier(
        reference=reference or repertoire.name, partie=partie, bail=bail, decomptes=decomptes,
        annees_provisions=annees_provisions or [d.annee for d in decomptes],
        situation=situation or Situation(), **kw,
    )

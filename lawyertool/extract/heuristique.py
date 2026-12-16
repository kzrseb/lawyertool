"""Extracteur sans IA.

Fonctionne sur des documents « propres » : PDF texte, décomptes en tableau, inventaire
du bail en liste à tirets. Sur de vrais dossiers, utiliser l'extracteur IA.
"""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from ..models import (
    Bail, CleRepartition, Decompte, Dossier, Partie, PerimetreBailleur, PosteCharge, RegimePropriete,
    Situation, Source,
)
from ..texte import classer_libelle, montant, normaliser
from .pdf import Document, lire_pdf, type_document

RE_DATE = r"(\d{2})/(\d{2})/(\d{4})"


def _date(m: re.Match | None) -> date | None:
    if not m:
        return None
    j, mo, a = (int(x) for x in m.groups()[-3:])
    return date(a, mo, j)


def _nombre(motif: str, texte: str) -> float | None:
    m = re.search(motif, texte, re.I | re.S)
    return montant(m.group(1)) if m else None


def _cle(txt: str) -> CleRepartition:
    t = normaliser(txt)
    if "tantieme" in t:
        return CleRepartition.TANTIEMES
    if "chiffre d'affaires" in t or t == "chiffre_affaires":
        return CleRepartition.CHIFFRE_AFFAIRES
    if "prorata de la surface" in t or t == "surface":
        return CleRepartition.SURFACE
    if t in {"usage", "forfait", "lot"}:
        return CleRepartition(t)
    return CleRepartition.NON_PRECISEE


def lire_regime_propriete(tn: str) -> RegimePropriete:
    """tn : texte normalisé (minuscules, sans accents)."""
    if re.search(r"statut de la copropriete|regime de la copropriete|reglement de copropriete|syndicat des coproprietaires", tn):
        return RegimePropriete.COPROPRIETE
    if re.search(r"(seul|unique) proprietaire de (l'ensemble de )?l'immeuble|proprietaire de l'ensemble de l'immeuble|monopropriete", tn):
        return RegimePropriete.MONOPROPRIETE
    return RegimePropriete.INCONNU


def lire_perimetre(tn: str) -> PerimetreBailleur:
    if re.search(r"proprietaire du seul lot|proprietaire uniquement du lot|seul lot loue", tn):
        return PerimetreBailleur.LOT_UNIQUE
    if re.search(r"proprietaire de plusieurs lots|proprietaire d'autres lots", tn):
        return PerimetreBailleur.PLUSIEURS_LOTS
    if re.search(r"proprietaire de l'ensemble de l'immeuble|(seul|unique) proprietaire de (l'ensemble de )?l'immeuble", tn):
        return PerimetreBailleur.IMMEUBLE_ENTIER
    return PerimetreBailleur.INCONNU


def extraire_bail(doc: Document) -> Bail:
    t = re.sub(r"\s+", " ", doc.texte)
    signature = _date(re.search(r"le " + RE_DATE, t))
    renouv = _date(re.search(r"renouvel\w* (?:le|à compter du) " + RE_DATE, t, re.I))
    inventaire: list[str] = []
    m = re.search(r"(?:suivantes|ci-après)\s*:(.*?)(?:Toute autre charge|Répartition|Le Preneur versera|ARTICLE)", t, re.S)
    if m:
        for item in re.split(r"\s-\s|^-\s", " " + m.group(1)):
            item = item.strip(" ;.")
            if item:
                c = classer_libelle(item)
                if c != "inconnue" and c not in inventaire:
                    inventaire.append(c)
    tn = normaliser(t)
    clause_generale = bool(re.search(r"l'ensemble des charges|toutes (?:les )?charges|charges de toute nature", tn))
    cle = CleRepartition.NON_PRECISEE
    m_rep = re.search(r"(répart\w+[^.]*\.)", t, re.I)
    if m_rep:
        cle = _cle(m_rep.group(1))
    tant = re.search(r"(\d+(?:[.,]\d+)?)\s*/\s*(\d[\d  ]*)\s*(?:è|e)mes", t)
    return Bail(
        tantiemes_lot=montant(tant.group(1)) if tant else None,
        tantiemes_total=montant(tant.group(2)) if tant else None,
        regime_propriete=lire_regime_propriete(tn),
        perimetre_bailleur=lire_perimetre(tn),
        date_signature=signature or date(1900, 1, 1),
        date_dernier_renouvellement=renouv,
        surface_lot_m2=_nombre(r"surface exploitée de ([\d  ,.]+) m", t),
        surface_totale_immeuble_m2=_nombre(r"surface totale de ([\d  ,.]+) m", t),
        inventaire=inventaire,
        clause_generale=clause_generale,
        cle_repartition=cle,
        provision_trimestrielle=_nombre(r"provision trimestrielle sur charges de ([\d  ,.]+ ?€)", t),
        sources=[Source(document=doc.nom, page=1)],
    )


def extraire_decompte(doc: Document) -> Decompte:
    t = re.sub(r"[ \t]+", " ", doc.texte)
    annee = int(re.search(r"Exercice (\d{4})", t).group(1))
    postes: list[PosteCharge] = []
    for page in doc.pages:
        for tab in page.tableaux:
            if not tab or not tab[0] or "poste" not in (tab[0][0] or "").lower():
                continue
            entete = [normaliser(c or "") for c in tab[0]]

            def col(nom: str) -> int | None:
                return next((i for i, c in enumerate(entete) if nom in c), None)

            i_mi, i_cle, i_qp, i_j = col("montant"), col("cle"), col("quote"), col("justif")
            for ligne in tab[1:]:
                libelle = (ligne[0] or "").replace("\n", " ").strip()
                if not libelle or i_qp is None:
                    continue
                just = (ligne[i_j] or "").strip() if i_j is not None else ""
                postes.append(
                    PosteCharge(
                        libelle=libelle,
                        categorie=classer_libelle(libelle),
                        montant_immeuble=montant(ligne[i_mi]) if i_mi is not None else None,
                        quote_part=montant(ligne[i_qp]) or 0.0,
                        cle_appliquee=_cle(ligne[i_cle] or "") if i_cle is not None else CleRepartition.NON_PRECISEE,
                        justificatif=just if just and just not in {"—", "-", "–"} else None,
                        source=Source(document=doc.nom, page=page.numero, extrait=libelle),
                    )
                )
    solde = _nombre(r"Solde à régler par le preneur : ([\d  ,.]+)", t)
    if solde is None:
        s = _nombre(r"Solde en faveur du preneur : ([\d  ,.]+)", t)
        solde = -s if s is not None else None
    return Decompte(
        annee=annee,
        date_envoi=_date(re.search(r"Établi le " + RE_DATE, t)),
        surface_repartition_m2=_nombre(r"Surface de répartition : ([\d  ,.]+) m", t),
        date_reddition_copro=_date(re.search(r"approuvés par l'assemblée générale le " + RE_DATE, t)),
        charges_syndic_lot=_nombre(r"appelées par le syndic[^:]*: ([\d  ,.]+)", t),
        postes=postes,
        provisions_versees=_nombre(r"Provisions versées : ([\d  ,.]+)", t),
        solde_annonce=solde,
        sources=[Source(document=doc.nom, page=1)],
    )


def extraire_dossier(
    repertoire: Path,
    reference: str | None = None,
    partie: Partie = Partie.LOCATAIRE,
    annees_provisions: list[int] | None = None,
    date_analyse: date | None = None,
    situation: Situation | None = None,
) -> Dossier:
    bail = None
    decomptes = []
    for pdf in sorted(repertoire.glob("*.pdf")):
        doc = lire_pdf(pdf)
        genre = type_document(doc)
        if genre == "bail":
            bail = extraire_bail(doc)
        elif genre == "decompte":
            decomptes.append(extraire_decompte(doc))
    if bail is None:
        raise ValueError(f"Aucun bail trouvé dans {repertoire}")
    decomptes.sort(key=lambda d: d.annee)
    kw = {"date_analyse": date_analyse} if date_analyse else {}
    return Dossier(
        reference=reference or repertoire.name,
        partie=partie,
        bail=bail,
        decomptes=decomptes,
        annees_provisions=annees_provisions or [d.annee for d in decomptes],
        situation=situation or Situation(),
        **kw,
    )

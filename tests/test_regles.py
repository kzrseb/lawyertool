"""Tests unitaires du moteur : un cas minimal par règle."""
from datetime import date

import pytest

from lawyertool.models import Bail, CleRepartition, Decompte, Dossier, PosteCharge, TypeAnomalie
from lawyertool.regles import analyser, totaux


def poste(cat, qp=1000.0, mi=10000.0, cle=CleRepartition.SURFACE, just="F1", lib=None):
    return PosteCharge(libelle=lib or cat, categorie=cat, montant_immeuble=mi, quote_part=qp,
                       cle_appliquee=cle, justificatif=just)


def dossier(postes_par_annee=None, **bail_kw):
    b = dict(date_signature=date(2018, 1, 1), surface_lot_m2=100, surface_totale_immeuble_m2=1000,
             inventaire=["nettoyage_parties_communes", "taxe_fonciere"], cle_repartition=CleRepartition.SURFACE,
             provision_trimestrielle=250)
    b.update(bail_kw)
    postes_par_annee = postes_par_annee or {2023: [poste("nettoyage_parties_communes")]}
    decs = []
    for annee, postes in postes_par_annee.items():
        total = sum(p.quote_part for p in postes)
        decs.append(Decompte(annee=annee, date_envoi=date(annee + 1, 4, 1), surface_repartition_m2=1000,
                             postes=postes, provisions_versees=1000, solde_annonce=round(total - 1000, 2)))
    return Dossier(reference="T", date_analyse=date(2026, 11, 15), bail=Bail(**b), decomptes=decs,
                   annees_provisions=list(postes_par_annee))


def ids(d):
    return sorted(a.regle_id for a in analyser(d))


def test_dossier_propre():
    assert ids(dossier()) == []


@pytest.mark.parametrize("cat,regle", [
    ("gros_travaux", "R03"), ("travaux_vetuste_conformite", "R04"), ("honoraires_gestion_loyers", "R05"),
    ("impots_bailleur", "R06"), ("frais_divers", "R16"), ("espaces_verts", "R02"),
])
def test_categories(cat, regle):
    d = dossier({2023: [poste("nettoyage_parties_communes"), poste(cat, qp=500)]})
    a = [x for x in analyser(d) if x.regle_id == regle]
    assert len(a) == 1 and a[0].montant == 500


def test_clause_generale():
    d = dossier(inventaire=[], clause_generale=True)
    r = analyser(d)
    assert {"R01", "R02"} <= {a.regle_id for a in r}
    assert all(a.type == TypeAnomalie.AMBIGU for a in r)


def test_sans_justificatif():
    d = dossier({2023: [poste("nettoyage_parties_communes", just=None)]})
    assert ids(d) == ["R10"]


def test_vacants():
    d = dossier({2023: [poste("nettoyage_parties_communes", qp=1250, mi=10000)]})
    d.decomptes[0].surface_repartition_m2 = 800
    d.decomptes[0].solde_annonce = 250
    a = [x for x in analyser(d) if x.regle_id == "R07"]
    assert a and a[0].montant == 250  # 1250 facturés au lieu de 1000


def test_cle_differente_et_changee():
    d = dossier({2022: [poste("nettoyage_parties_communes")],
                 2023: [poste("nettoyage_parties_communes", qp=1150, cle=CleRepartition.TANTIEMES)]})
    r = {a.regle_id: a for a in analyser(d)}
    assert r["R12"].montant == 150 and "R13" in r


def test_hausse():
    d = dossier({2022: [poste("nettoyage_parties_communes", qp=1000)],
                 2023: [poste("nettoyage_parties_communes", qp=1400, mi=14000)]})
    r = [a for a in analyser(d) if a.regle_id == "R14"]
    assert r and r[0].montant == 400


def test_retard_et_solde():
    d = dossier()
    d.decomptes[0].date_envoi = date(2024, 12, 15)
    d.decomptes[0].solde_annonce += 300
    r = {a.regle_id: a for a in analyser(d)}
    assert "R08" in r and r["R15"].montant == 300


def test_provisions_sans_regularisation():
    d = dossier()
    d.annees_provisions = [2023, 2025]
    r = [a for a in analyser(d) if a.regle_id == "R09"]
    assert len(r) == 1 and r[0].annee == 2025 and r[0].montant == 1000


def test_ante_pinel_retrograde():
    d = dossier({2023: [poste("nettoyage_parties_communes"), poste("gros_travaux")]},
                date_signature=date(2010, 1, 1))
    r = {a.regle_id: a for a in analyser(d)}
    assert "R17" in r and r["R03"].type == TypeAnomalie.AMBIGU


def test_renouvellement_pinel():
    d = dossier({2023: [poste("gros_travaux")]}, date_signature=date(2010, 1, 1),
                date_dernier_renouvellement=date(2019, 1, 1), inventaire=[])
    r = {a.regle_id: a for a in analyser(d)}
    assert "R17" not in r and r["R03"].type == TypeAnomalie.NON_DU


def test_prescription():
    d = dossier({2019: [poste("gros_travaux")]})
    r = analyser(d)
    assert any(a.regle_id == "R18" for a in r)
    assert totaux(r)["non_du"] == 0


def test_totaux_sans_double_comptage():
    # Absent de l'inventaire ET sans justificatif : compté une seule fois.
    d = dossier({2023: [poste("espaces_verts", qp=700, just=None)]})
    t = totaux(analyser(d))
    assert t["non_du"] == 700 and t["non_justifie"] == 0


# ---------------------------------------------------------------- situation (copropriété, périmètre, Pinel)
from lawyertool.models import PerimetreBailleur, RegimePinel, RegimePropriete, Situation  # noqa: E402


def test_vacants_ignore_si_lot_unique():
    d = dossier({2023: [poste("nettoyage_parties_communes", qp=1250, mi=10000)]},
                perimetre_bailleur=PerimetreBailleur.LOT_UNIQUE)
    d.decomptes[0].surface_repartition_m2 = 800
    d.decomptes[0].solde_annonce = 250
    assert "R07" not in ids(d)


def test_cle_non_surface_plusieurs_locataires():
    d = dossier({2023: [poste("nettoyage_parties_communes", cle=CleRepartition.CHIFFRE_AFFAIRES)]},
                cle_repartition=CleRepartition.CHIFFRE_AFFAIRES,
                perimetre_bailleur=PerimetreBailleur.PLUSIEURS_LOTS)
    assert "R19" in ids(d)
    d.bail.perimetre_bailleur = PerimetreBailleur.LOT_UNIQUE
    assert "R19" not in ids(d)


def test_monopropriete_implique_immeuble_entier():
    d = dossier({2023: [poste("nettoyage_parties_communes", cle=CleRepartition.TANTIEMES)]},
                cle_repartition=CleRepartition.TANTIEMES)
    d.situation = Situation(regime_propriete=RegimePropriete.MONOPROPRIETE, origine="declare")
    assert "R19" in ids(d)


def test_plafond_syndic_copro_lot_unique():
    d = dossier({2023: [poste("nettoyage_parties_communes", qp=1100, cle=CleRepartition.TANTIEMES),
                        poste("taxe_fonciere", qp=900, cle=CleRepartition.LOT)]},
                cle_repartition=CleRepartition.TANTIEMES, tantiemes_lot=100, tantiemes_total=1000,
                regime_propriete=RegimePropriete.COPROPRIETE, perimetre_bailleur=PerimetreBailleur.LOT_UNIQUE)
    d.decomptes[0].charges_syndic_lot = 1000
    r = [a for a in analyser(d) if a.regle_id == "R20"]
    assert len(r) == 1 and r[0].montant == 100  # la taxe foncière n'entre pas dans le plafond


def test_fonds_travaux():
    d = dossier({2023: [poste("nettoyage_parties_communes"), poste("fonds_travaux", qp=300)]},
                regime_propriete=RegimePropriete.COPROPRIETE)
    r = [a for a in analyser(d) if a.regle_id == "R21"]
    assert r and r[0].type == TypeAnomalie.AMBIGU and r[0].montant == 300


def test_pinel_declare_l_emporte_sur_les_dates():
    d = dossier({2023: [poste("gros_travaux")]})  # signé en 2018
    d.decomptes[0].date_envoi = date(2024, 12, 15)
    d.situation = Situation(regime_pinel=RegimePinel.AVANT, origine="declare")
    r = {a.regle_id: a for a in analyser(d)}
    assert "R17" in r and r["R03"].type == TypeAnomalie.AMBIGU
    assert "R08" not in r  # délai du 30 septembre : régime Pinel uniquement
    d.situation = Situation(regime_pinel=RegimePinel.APRES, origine="declare")
    d.bail.date_signature = date(2010, 1, 1)
    r = {a.regle_id: a for a in analyser(d)}
    assert "R17" not in r and r["R03"].type == TypeAnomalie.NON_DU


@pytest.mark.parametrize("signature,r19,r08,r03", [
    (date(2014, 8, 31), False, False, TypeAnomalie.AMBIGU),   # avant la loi
    (date(2014, 10, 1), True, False, TypeAnomalie.AMBIGU),    # entre loi (1/09) et décret (5/11)
    (date(2014, 11, 5), True, True, TypeAnomalie.NON_DU),     # après le décret
])
def test_deux_dates_pinel(signature, r19, r08, r03):
    d = dossier({2023: [poste("nettoyage_parties_communes", cle=CleRepartition.CHIFFRE_AFFAIRES),
                        poste("gros_travaux")]},
                date_signature=signature, cle_repartition=CleRepartition.CHIFFRE_AFFAIRES,
                perimetre_bailleur=PerimetreBailleur.PLUSIEURS_LOTS)
    d.decomptes[0].date_envoi = date(2024, 12, 15)
    r = {a.regle_id: a for a in analyser(d)}
    assert ("R19" in r) is r19 and ("R08" in r) is r08 and r["R03"].type == r03
    assert ("R17" in r) is (signature < date(2014, 11, 5))
    if signature == date(2014, 10, 1):
        assert "entre le 1er septembre et le 4 novembre 2014" in r["R17"].explication


def test_justificatifs_non_adresses():
    d = dossier({2023: [poste("nettoyage_parties_communes", qp=800), poste("taxe_fonciere", qp=400, just=None),
                        poste("espaces_verts", qp=300)]})
    dec = d.decomptes[0]
    dec.justificatifs_demandes_le = date(2024, 5, 2)
    assert "R22" not in ids(d)                       # réponse inconnue : rien
    dec.justificatifs_adresses = True
    assert "R22" not in ids(d)                       # adressés : rien
    dec.justificatifs_adresses = False
    r = analyser(d)
    r22 = [a for a in r if a.regle_id == "R22"]
    assert len(r22) == 3 and all(a.type == TypeAnomalie.NON_JUSTIFIE for a in r22)
    assert "02/05/2024" in r22[0].explication
    # Espaces verts (300) déjà non dû, taxe foncière (400) déjà R10 : pas de double comptage
    t = totaux(r)
    assert t["non_du"] == 300 and t["non_justifie"] == 1200


def test_justificatifs_avant_decret_retrograde():
    d = dossier(date_signature=date(2012, 1, 1))
    d.decomptes[0].justificatifs_demandes_le = date(2024, 5, 2)
    d.decomptes[0].justificatifs_adresses = False
    r22 = [a for a in analyser(d) if a.regle_id == "R22"]
    assert r22 and all(a.type == TypeAnomalie.AMBIGU for a in r22)

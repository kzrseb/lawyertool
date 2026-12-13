"""Bout en bout : génère des dossiers fictifs, les relit depuis les PDF, compare à la vérité."""
from datetime import date

from lawyertool.evaluation import evaluer
from synth.generer import generer


def test_bout_en_bout(tmp_path):
    generer(tmp_path, nombre=24, graine=7)
    for mode in ("structure", "heuristique"):
        res = evaluer(tmp_path, mode)
        assert all(not r.manquees for r in res), mode
        assert all(not r.faux_positifs for r in res), mode
        assert all(not r.erreurs_montant for r in res), mode

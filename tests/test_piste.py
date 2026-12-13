"""Tests hors ligne du client PISTE (aucun appel réseau)."""
from datetime import date

from lawyertool.sources.piste import Article, _date_ms, texte_brut


def test_texte_brut():
    assert texte_brut("<p>Ne peuvent &ecirc;tre imput&eacute;s :</p><p>1&deg; Les</p>") == "Ne peuvent être imputés :\n1° Les"


def test_date_ms():
    assert _date_ms(1415145600000) == date(2014, 11, 5)
    assert _date_ms("2014-06-20T00:00:00.000+0000") == date(2014, 6, 20)
    assert _date_ms(32472144000000) is None  # 2999-01-01 = pas de fin


def test_url():
    a = Article("LEGIARTI000029704677", "R145-35", "", "VIGUEUR", None, None, "Code de commerce")
    assert a.url.endswith("/codes/article_lc/LEGIARTI000029704677")
    a.fond = "loda"
    assert "/loda/" in a.url

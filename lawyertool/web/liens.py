"""Transforme les références d'un fondement en liens Légifrance / Judilibre.

Identifiants relevés sur Légifrance et Judilibre le 13/12/2026 (voir docs/textes_officiels.md
et docs/jurisprudence.md).
"""
from __future__ import annotations

import re

LEGI = "https://www.legifrance.gouv.fr/codes/article_lc/"
LODA = "https://www.legifrance.gouv.fr/loda/article_lc/"
JUDI = "https://www.courdecassation.fr/decision/"

COMMERCE = {
    "L145-40-2": "LEGIARTI000029103688", "R145-35": "LEGIARTI000029704677",
    "R145-36": "LEGIARTI000029704640", "R145-37": "LEGIARTI000029704642",
    "L145-15": "LEGIARTI000054142457", "L145-60": "LEGIARTI000006222196",
    "L110-4": "LEGIARTI000027725867",
}
CIVIL = {
    "606": "LEGIARTI000006429505", "1103": "LEGIARTI000032040777", "1190": "LEGIARTI000032041260",
    "1353": "LEGIARTI000032042341", "1720": "LEGIARTI000006442784", "2224": "LEGIARTI000019017112",
}
DECISIONS = {
    "25-17.523": "6afed33c6c2e177812e42f30", "24-14.982": "697b041acdc6046d4711649f",
    "24-16.270": "697b041fcdc6046d47116578", "25-10.221": "6a211556cdc6046d470a61c6",
    "25-17.245": "6afed3396c2e177812e42e8d", "22-19.830": "6645a25b98cdd00008065056",
    "21-17.985": "63d0db3293de8405dea53158", "21-20.294": "6333ea25e5004d05dab7c0b4",
    "20-14.160": "60b8701d7418a41b2a7fcb9f", "20-12.844": "60cae522b4ddf981c0180e27",
    "20-12.821": "60dc08b8f6c5197026403e9a", "21-10.016": "63748eca40f124dcd102fc6e",
    "20-11.746": "604b7b9fd94342699a69ff95", "19-14.168": "5fca352bd26a814644e9d7f1",
    "23-18.643": "6791e5dffebfd77128ddee1a", "16-24.701": "5fca7091c468a05c4aab5ec5",
    "RG 25/00545": "69eafecacdc6046d4757903b", "RG 22/03233": "6a48ab6693c619cd1f4df033",
    "RG 25/03299": "6affeac06c2e177812ee64f3", "RG 24/02293": "6ace2c8c7a10202137305f2b",
    "RG 21/15255": "6b1294e86c2e1778129003cc", "RG 25/03554": "6afe99296c2e177812e1b896",
    "RG 25/01810": "69c37b32cdc6046d47db2870", "RG 25/00565": "6a167d1dcdc6046d4710ae83",
    "RG 22/09638": "69fd78f5cdc6046d4703b546",
}
TEXTES = {
    "14-2-1": ("Loi 1965, art. 14-2-1", LODA + "LEGIARTI000043967792"),
    "2014-626": ("Loi Pinel, art. 21", LODA + "LEGIARTI000029102923"),
    "2014-1317": ("Décret 2014-1317, art. 8", LODA + "LEGIARTI000029704046"),
}


def liens(fondement: str) -> list[dict]:
    """Liste ordonnée et sans doublon de {libelle, url} trouvés dans le texte."""
    vus: dict[str, str] = {}
    for m in re.finditer(r"\b([LR])\.? ?(\d{3}-\d+(?:-\d+)?)", fondement):
        code = f"{m.group(1)}{m.group(2)}"
        if code in COMMERCE:
            vus.setdefault(f"Art. {code} C. com.", LEGI + COMMERCE[code])
    for m in re.finditer(r"\b(\d{3,4}) C\. ?civ", fondement):
        if m.group(1) in CIVIL:
            vus.setdefault(f"Art. {m.group(1)} C. civ.", LEGI + CIVIL[m.group(1)])
    for cle, (lib, url) in TEXTES.items():
        if cle in fondement:
            vus.setdefault(lib, url)
    for m in re.finditer(r"n° (\d{2}-\d{2}\.\d{3})|(RG \d{2}/\d{5})", fondement):
        num = m.group(1) or m.group(2)
        if num in DECISIONS:
            lib = f"Cass. n° {num}" if m.group(1) else f"CA, {num}"
            vus.setdefault(lib, JUDI + DECISIONS[num])
    return [{"libelle": k, "url": v} for k, v in vus.items()]

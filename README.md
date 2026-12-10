# lawyertool — contrôle des charges de baux commerciaux

L'outil lit les documents de charges d'un local commercial (bail, décomptes annuels) et signale
ce qui **n'est pas dû**, ce qui **n'est pas justifié** et ce qui est **ambigu**. Chaque point est
chiffré et renvoie à la clause du bail ou à l'article de loi qui le fonde.

> Version 0.1 — les règles sont **à valider** par l'avocat (voir `docs/NOTE_JM.md`).

## Comment ça marche

```
PDF  ──►  extraction  ──►  données structurées  ──►  moteur de règles  ──►  rapport
          (IA ou sans IA)   (lawyertool/models.py)    (regles.py + regles.yaml)   (HTML / JSON)
```

- **L'IA ne décide rien.** Elle lit les documents et les range dans un modèle de données.
  Les décisions sont prises par des règles écrites, traçables, relisibles par un juriste.
- **Les règles sont dans un fichier texte** (`lawyertool/regles.yaml`) : titre, fondement, explication,
  type, seuils. L'avocat peut les corriger sans toucher au code.
- **La taxonomie des charges** (`lawyertool/taxonomie.yaml`) liste les catégories, celles interdites
  par l'art. R145-35 C. com., et les mots-clés de reconnaissance.

## Installation

```bash
pip install -e '.[dev]'          # moteur + tests
pip install -e '.[ia]'           # + extracteur IA (Claude)
```

## Utilisation

Analyser un dossier (un répertoire contenant `bail.pdf` et les décomptes) :

```bash
lawyertool analyser data/synthetique/SYN-020 --annees-provisions 2022-2025 -o rapport.html
```

Options : `--partie bailleur` (le total devient un « risque »), `--extracteur ia` pour de vrais documents.

Mesurer la qualité sur les dossiers fictifs :

```bash
python -m synth.generer --sortie data/synthetique --nombre 20
lawyertool evaluer data/synthetique --mode heuristique
pytest
```

## Données de test

Aucun dossier client n'est utilisé. `synth/generer.py` fabrique des dossiers **fictifs** (parties,
adresses et montants inventés) dans lesquels des erreurs connues sont glissées volontairement.
Chaque dossier contient `verite.json`, la liste des anomalies que l'outil doit trouver.

Résultats actuels (20 dossiers, 94 anomalies attendues) :

| Mode | Trouvées | Fausses alertes | Montants faux |
|---|---|---|---|
| Moteur seul (`structure`) | 94/94 | 0 | 0 |
| PDF → extraction sans IA → moteur | 94/94 | 0 | 0 |

Ces chiffres valident la logique, **pas la robustesse sur de vrais documents** : l'extracteur sans IA
est calibré sur le format des dossiers fictifs. Les vrais dossiers passeront par l'extracteur IA.

## Confidentialité

- `dossiers_reels/` est exclu du dépôt : ne jamais commiter de document client.
- L'extracteur IA envoie le contenu des PDF à l'API Anthropic. Pour des dossiers réels, prévoir un
  contrat zéro conservation des données ou une exécution locale.

## Arborescence

```
lawyertool/
  models.py         modèle de données (bail, décompte, poste, anomalie)
  regles.yaml       texte et paramètres des règles  ← pour l'avocat
  taxonomie.yaml    catégories de charges           ← pour l'avocat
  regles.py         logique des règles
  extract/          lecture PDF, extracteur heuristique, extracteur IA
  rapport.py        rapport HTML / JSON
  evaluation.py     comparaison avec verite.json
synth/generer.py    générateur de dossiers fictifs
tests/              tests unitaires et bout en bout
docs/               note pour l'avocat, exemple de rapport
```

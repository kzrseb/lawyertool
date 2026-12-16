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

### Les trois données de situation

Elles changent les règles applicables. L'outil essaie de les lire dans le bail ; une valeur
déclarée en option l'emporte toujours. Si elles manquent, le rapport le signale.

| Option | Valeurs | Effet |
|---|---|---|
| `--propriete` | `copropriete`, `monopropriete` | Copropriété : contrôle du plafond « appel du syndic » (R20), fonds de travaux (R21). Mono-propriété : le bailleur possède forcément tout l'immeuble. |
| `--perimetre` | `lot_unique`, `plusieurs_lots`, `immeuble_entier` | Plusieurs locataires : répartition à la surface exploitée exigée (R19), contrôle des locaux vacants (R07). Lot unique : pas de vacance à contrôler, plafond syndic. |
| `--pinel` | `avant`, `apres` | Avant : interdictions de R145-35 rétrogradées en « ambigu », pas de contrôle du délai de l'état récapitulatif ni de la clé surface, clause générale en « ambigu ». Par défaut : déduit des dates de signature / renouvellement. |

```bash
lawyertool analyser mon_dossier/ --propriete copropriete --perimetre lot_unique --pinel apres -o rapport.html
```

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

Les dossiers couvrent les trois situations : mono-propriété, copropriété avec plusieurs lots du
bailleur, copropriété avec le seul lot loué ; baux avant et après Pinel.

Résultats actuels (30 dossiers, 134 anomalies attendues ; idem sur 4 × 50 dossiers tirés au hasard) :

| Mode | Trouvées | Fausses alertes | Montants faux |
|---|---|---|---|
| Moteur seul (`structure`) | 134/134 | 0 | 0 |
| PDF → extraction sans IA → moteur | 134/134 | 0 | 0 |

Ces chiffres valident la logique, **pas la robustesse sur de vrais documents** : l'extracteur sans IA
est calibré sur le format des dossiers fictifs. Les vrais dossiers passeront par l'extracteur IA.

## Sources juridiques (PISTE)

`lawyertool/sources/piste.py` interroge Légifrance et Judilibre via l'API PISTE :
`chercher_article_code("Code de commerce", "L145-40-2")`, `article(id)`, `judilibre_recherche(...)`.
Dans l'environnement cloud « lawyertool », l'identifiant PISTE est injecté par le proxy : aucun secret
dans le code. En local, définir `PISTE_CLIENT_ID` et `PISTE_CLIENT_SECRET`.

Textes et décisions utilisés : `docs/textes_officiels.md`, `docs/jurisprudence.md`.

Le moteur applique deux dates Pinel distinctes : **1/09/2014** pour L145-40-2 (inventaire, surface
exploitée) et **5/11/2014** pour R145-35 à R145-37 (charges interdites, délai de l'état récapitulatif).
En copropriété, le délai de l'état récapitulatif court 3 mois après l'approbation des comptes par l'AG.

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
docs/               note pour l'avocat, exemples de rapports
```

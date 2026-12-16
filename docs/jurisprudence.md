# Jurisprudence utilisée par les règles

Décisions récupérées via l'API Judilibre (PISTE) le 16/12/2026. Les sommaires de la Cour de cassation
sont cités tels que publiés ; les analyses des arrêts d'appel sont les nôtres, **à valider par JM**.

Lien : `https://www.courdecassation.fr/decision/<identifiant>`.

## Cour de cassation (3e chambre civile, arrêts publiés au Bulletin)

| Date | N° | Solution | Ce qu'il faut retenir | Règles |
|---|---|---|---|---|
| 29/01/2026 | [24-16.270](https://www.courdecassation.fr/decision/697b041fcdc6046d4711664a) | Rejet | Le bailleur qui n'envoie pas l'état récapitulatif dans le délai de R145-36 (ou du bail) ne doit pas pour autant restituer les provisions s'il justifie des charges. Le retard n'est donc pas, à lui seul, une cause de remboursement. | R08, R09 |
| 29/01/2026 | [24-14.982](https://www.courdecassation.fr/decision/697b041acdc6046d4711649f) | Cassation | Pour satisfaire à l'obligation de R145-36 dernier alinéa, le bailleur doit **communiquer** les justificatifs au locataire qui les demande ; il ne suffit pas de les tenir à disposition. | R10 |
| 05/11/2014 | [13-24.451](https://www.courdecassation.fr/decision/60797fa99ba5988459c4a2e9) | Rejet | L'absence de régularisation des charges rend sans cause les provisions appelées : le locataire peut en obtenir le remboursement. | R09 |
| 17/09/2020 | [19-14.168](https://www.courdecassation.fr/decision/5fca352bd26a814644e9d7f1) | Rejet | Pour conserver les provisions, le bailleur doit justifier du montant des dépenses ; ce n'est pas une inversion de la charge de la preuve. | R09, R10 |
| 13/06/2012 | [11-17.114](https://www.courdecassation.fr/decision/6079749e9ba5988459c49e91) | Cassation | La TEOM ne peut être mise à la charge du preneur qu'en vertu d'une stipulation du bail. | R02 |
| 19/12/2012 | [11-25.414](https://www.courdecassation.fr/decision/607977cd9ba5988459c49fd0) | Cassation | Le ravalement incombe au bailleur sauf stipulation expresse contraire ; une clause générale ne suffit pas. | R02 |
| 28/05/2020 | [19-10.056](https://www.courdecassation.fr/decision/5fca57e1c23d672238d0a68d) | Rejet | Bail verbal : le transfert de la taxe foncière résulte de l'accord des parties, constaté souverainement par les juges. | R01 (bail sans écrit) |
| 09/05/2019 | [16-24.701](https://www.courdecassation.fr/decision/5fca7091c468a05c4aab5ec5) | Rejet | L'action en répétition de charges de copropriété payées sans stipulation n'est pas soumise à l'ancien art. 2277 C. civ. | R18 |
| 10/07/2013 | [12-14.569](https://www.courdecassation.fr/decision/607973ac9ba5988459c49e33) | Cassation | Une clause de répartition réputée non écrite ne vaut que pour l'avenir (à compter de la décision définitive). | R12, R13, R19 |

## Cours d'appel

| Date | Juridiction, n° | Ce qu'on en retient (analyse à valider) | Règles |
|---|---|---|---|
| 25/06/2026 | [CA Aix-en-Provence, 22/03233](https://www.courdecassation.fr/decision/6a48ab6693c619cd1f4df033) | Une formule générale du type « tous impôts et taxes » ne constitue pas l'inventaire précis et limitatif de L145-40-2 : taxe foncière non due. | R01, R02 |
| 03/09/2026 | [CA Aix-en-Provence, 22/06090](https://www.courdecassation.fr/decision/6a9a6a78195da062e01828ce) | Honoraires de gestion locative refacturés au preneur. | R05 |
| 29/09/2022 | [CA Lyon, 19/01558](https://www.courdecassation.fr/decision/633686f524cc0c3e2e3be74f) | Après renouvellement soumis à Pinel, les honoraires de gestion ne sont plus dus. | R05, R17 |
| 20/06/2024 | [CA Versailles, 23/06378](https://www.courdecassation.fr/decision/6675197c2a983144d72f446f) | L'inventaire s'apprécie par catégories : « charges de ville » couvre la taxe foncière. Limite à R02 : une catégorie large peut couvrir un poste. | R02 |
| 28/03/2023 | [CA Montpellier, 20/05424](https://www.courdecassation.fr/decision/6423d8d178684f04f58142ce) | Taxe foncière refacturée sur une surface supérieure à celle louée : excédent non dû. | Règle proposée R22 |
| 16/02/2023 | [CA Amiens, 22/01462](https://www.courdecassation.fr/decision/63ef2b360b119f05de484ea0) | Décision relevée lors de la recherche, non encore exploitée. | - |

## Conséquences intégrées au moteur

- **R08** (retard) reste « non justifié » mais l'explication précise que le retard ne fait pas perdre les charges si le bailleur les justifie (Cass. 24-16.270).
- **R08 en copropriété** : délai de 3 mois après la reddition des charges de copropriété (R145-36) ; si la date d'approbation des comptes est inconnue, pas d'alerte.
- **R02 avec une simple clause générale** : « non dû » pour les baux soumis à L145-40-2 (depuis le 1/09/2014), « ambigu » avant.
- **R19** (répartition à la surface exploitée) s'applique dès le 1/09/2014 (L145-40-2) ; **R08** et les exclusions de R145-35 dès le 5/11/2014 (décret).

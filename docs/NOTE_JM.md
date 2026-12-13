# Note pour JM — règles à valider

Les 21 règles sont dans `lawyertool/regles.yaml`. Les textes ont été rédigés **sans accès à Légifrance**
depuis l'environnement de développement : chaque référence est à vérifier.

Pour chaque règle, il suffit de dire : **valide / à corriger (comment) / à supprimer**.

| Id | Règle | Type | Fondement proposé |
|---|---|---|---|
| R01 | Inventaire absent ou clause « toutes charges » | ambigu | L145-40-2 |
| R02 | Charge absente de l'inventaire | non dû | L145-40-2, interprétation stricte |
| R03 | Gros travaux art. 606 | non dû | R145-35 1° |
| R04 | Vétusté / mise en conformité | ambigu | R145-35 2° |
| R05 | Honoraires de gestion des loyers | non dû | R145-35 4° |
| R06 | Impôts du bailleur (CET, CFE…) | non dû | R145-35 3° |
| R07 | Charges des locaux vacants | non dû | R145-35 5° |
| R08 | État récapitulatif après le 30/09 N+1 | non justifié | L145-40-2, R145-36 |
| R09 | Provisions payées sans régularisation | non justifié | jurisprudence |
| R10 | Poste sans justificatif | non justifié | R145-36, 1353 C. civ. |
| R11 | Clé de répartition absente du bail | ambigu | L145-40-2 |
| R12 | Clé appliquée ≠ clé du bail | non dû | 1103 C. civ. |
| R13 | Clé modifiée d'une année sur l'autre | ambigu | R145-38 (?) |
| R14 | Hausse d'un poste > 25 % | ambigu | contrôle de cohérence |
| R15 | Erreur de calcul du solde | non dû | arithmétique |
| R16 | Poste au libellé vague | ambigu | L145-40-2 |
| R17 | Bail antérieur au 5/11/2014 non renouvelé | ambigu | loi Pinel + décret 2014-1317 |
| R18 | Prescription 5 ans | — | 2224 C. civ., L110-4 C. com. |
| R19 | Plusieurs locataires, clé ≠ surface exploitée | ambigu | L145-40-2 al. 3 |
| R20 | Copropriété, lot unique : refacturé > appel du syndic | non dû | dépenses réellement exposées |
| R21 | Cotisation fonds de travaux (ALUR) refacturée | ambigu | art. 14-2 loi 1965, R145-35 1° |

## Situation du dossier : ce qui change selon les trois données

| Donnée | Valeur | Conséquence dans l'outil |
|---|---|---|
| Propriété | copropriété | R20 (plafond = relevé individuel du syndic) si lot unique ; R21 fonds de travaux |
| Propriété | mono-propriété | le bailleur est réputé propriétaire de tout l'immeuble |
| Bailleur | seul lot loué | pas de contrôle des vacants (R07) ni de la clé surface (R19) ; R11 en gravité basse |
| Bailleur | plusieurs lots / tout l'immeuble | R07 vacants, R19 clé surface exploitée |
| Pinel | avant | R03-R07 rétrogradés en « ambigu » ; R08 et R19 désactivés ; R02 maintenu (interprétation stricte des clauses) |
| Pinel | après | toutes les règles |

## Questions ouvertes

1. **Clé de répartition** : le brief dit « rien n'est imposé par défaut », mais L145-40-2 prévoit une
   répartition « en fonction de la surface exploitée ». Quelle lecture retenir ?
2. **Retard de l'état récapitulatif (R08)** : quelle sanction ? Perte du droit au solde, ou simple irrégularité ?
3. **Clause générale sans inventaire (R01/R02)** : tout est-il non dû, ou faut-il apprécier au cas par cas ?
   Aujourd'hui l'outil classe en « ambigu ».
4. **Date d'entrée en vigueur** : 5 novembre 2014 pour L145-40-2 *et* R145-35, ou dates distinctes ?
5. **Seuil de hausse (R14)** : 25 % par défaut. Quel seuil lui paraît utile ?
6. **Taxe foncière** : refacturable seulement si le bail la cite expressément — confirmer.
7. **Honoraires de syndic** : refacturables s'ils sont à l'inventaire, hors part « gestion locative » ?
8. **Copropriété, lot unique** : le plafond « ce que le syndic a appelé » (R20) est-il le bon contrôle ?
   Quels postes du relevé du syndic sont, selon lui, jamais refacturables (ex. honoraires de syndic pour
   travaux, frais de contentieux du syndicat) ?
9. **Fonds de travaux (R21)** : non dû d'office, ou ambigu ?
10. **Avant Pinel** : quelles règles garder ? L'outil garde R02 (clause expresse), R09, R10, R12, R15 ;
    il rétrograde R03-R07 et supprime R08, R19. D'accord ?
11. **Pinel** : retenir la date du décret (5/11/2014) pour tout, ou 1/09/2014 pour l'art. L145-40-2 ?
12. **Règles manquantes** : quelles vérifications fait-il à la main qui ne sont pas dans la liste ?

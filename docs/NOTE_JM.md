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
| R13 | Clé modifiée d'une année sur l'autre | ambigu | L145-40-2 (information du locataire) |
| R14 | Hausse d'un poste > 25 % | ambigu | contrôle de cohérence |
| R15 | Erreur de calcul du solde | non dû | arithmétique |
| R16 | Poste au libellé vague | ambigu | L145-40-2 |
| R17 | Bail antérieur au 1/09/2014 (L145-40-2) ou au 5/11/2014 (décret) | ambigu | loi 2014-626 art. 21 II ; décret 2014-1317 art. 8 |
| R18 | Prescription 5 ans | — | 2224 C. civ., L110-4 C. com. |
| R19 | Plusieurs locataires, clé ≠ surface exploitée | ambigu | L145-40-2 al. 3 |
| R20 | Copropriété, lot unique : refacturé > appel du syndic | non dû | dépenses réellement exposées |
| R21 | Cotisation fonds de travaux (ALUR) refacturée | ambigu | art. 14-2-1 loi 1965, R145-35 1° |

## Situation du dossier : ce qui change selon les trois données

| Donnée | Valeur | Conséquence dans l'outil |
|---|---|---|
| Propriété | copropriété | R20 (plafond = relevé individuel du syndic) si lot unique ; R21 fonds de travaux |
| Propriété | mono-propriété | le bailleur est réputé propriétaire de tout l'immeuble |
| Bailleur | seul lot loué | pas de contrôle des vacants (R07) ni de la clé surface (R19) ; R11 en gravité basse |
| Bailleur | plusieurs lots / tout l'immeuble | R07 vacants, R19 clé surface exploitée |
| Pinel | avant | Avant le 5/11/2014 : R03-R07 rétrogradés en « ambigu », R08 désactivé. Avant le 1/09/2014 : R19 désactivé, R02 sur clause générale en « ambigu ». Le choix déclaré vaut pour les deux dates. |
| Pinel | après | toutes les règles |

## Réponses apportées par les textes (16/12/2026, via Légifrance et Judilibre)

Textes complets : `docs/textes_officiels.md`. Décisions : `docs/jurisprudence.md`.

| Question initiale | Ce que disent les textes | Ce que fait l'outil |
|---|---|---|
| Clé de répartition | L145-40-2 : dans un ensemble à plusieurs locataires, « cette répartition est fonction de la surface exploitée ». R145-35 permet une pondération conventionnelle portée à la connaissance des locataires. | R19 si plusieurs locataires et clé autre que la surface (ambigu, car pondération possible). |
| Sanction du retard (R08) | Cass. 3e civ., 29 janv. 2026, n° 24-16.270 : le retard n'oblige pas à restituer les provisions si le bailleur justifie des charges. | R08 = argument de négociation, pas de récupération automatique. |
| Délai en copropriété | R145-36 : 3 mois après la reddition des charges de copropriété. | R08 utilise la date d'approbation des comptes par l'AG ; pas d'alerte si elle est inconnue. |
| Clause générale sans inventaire | CA Aix, 25 juin 2026, n° 22/03233 (« tous impôts » ≠ inventaire) ; Cass. 3e civ., 19 déc. 2012, n° 11-25.414. | R02 = **non dû** si bail soumis à L145-40-2, **ambigu** avant. |
| Date d'entrée en vigueur | Deux dates : L145-40-2 au 1/09/2014 (loi 2014-626, art. 21 II) ; R145-35 à R145-37 au 5/11/2014 (décret 2014-1317, art. 8). | Le moteur applique les deux dates séparément. |
| Taxe foncière | Imputable (R145-35 3°) mais seulement si le bail la stipule (Cass. 2012 pour la TEOM, raisonnement identique) ; l'inventaire peut la viser par catégorie (CA Versailles, 20 juin 2024). | R02 si absente de l'inventaire, avec la réserve « catégorie large ». |
| Fonds de travaux | Art. 14-2-1 loi 1965 (et non 14-2). Il finance des travaux, dont souvent des gros travaux (606). | R21 = ambigu. |

## Questions qui restent pour JM

1. **Seuil de hausse (R14)** : 25 % par défaut. Quel seuil est utile en pratique ?
2. **Honoraires de syndic** : refacturables s'ils sont à l'inventaire, hors part « gestion locative » ?
3. **Copropriété, lot unique** : le plafond « ce que le syndic a appelé » (R20) est-il le bon contrôle ?
   Quels postes du relevé du syndic ne sont jamais refacturables (honoraires de syndic pour travaux,
   frais de contentieux du syndicat…) ?
4. **Fonds de travaux (R21)** : ambigu, ou non dû d'office ?
5. **Avant Pinel** : l'outil garde R02 (clause expresse), R09, R10, R12, R15 ; il rétrograde R03-R07 en
   « ambigu » et supprime R08 et R19. D'accord ?
6. **R08** : faut-il le garder en « non justifié » ou le passer en « ambigu » depuis l'arrêt du 29/01/2026 ?
7. **Règles manquantes** : quelles vérifications fait-il à la main qui ne sont pas dans la liste ?

## Règles proposées (pas encore codées, à valider)

| Id | Contrôle | Fondement |
|---|---|---|
| R22 | Taxe foncière refacturée au-delà du local occupé et de la quote-part de parties communes nécessaires | L145-40-2 ; CA Montpellier, 28 mars 2023, n° 20/05424 |
| R23 | État prévisionnel et état récapitulatif triennal des travaux non communiqués | L145-40-2 ; R145-37 |
| R24 | Pondération de la répartition non portée à la connaissance du locataire | R145-35 |
| R25 | Justificatifs demandés et non communiqués (et pas seulement « tenus à disposition ») | R145-36 ; Cass. 3e civ., 29 janv. 2026, n° 24-14.982 |

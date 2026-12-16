# Note pour JM — règles à valider

Les 21 règles sont dans `lawyertool/regles.yaml`. Les fondements ont été **vérifiés le 13/12/2026 sur
Légifrance et Judilibre** (API PISTE). Textes en vigueur : `docs/textes_officiels.md`. Décisions :
`docs/jurisprudence.md`. L'interprétation reste à valider.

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
| R09 | Provisions payées sans régularisation | non justifié | 1353 C. civ. ; Cass. 3e civ. 19-14.168, 24-14.982 |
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

## Réponses tirées des textes et de la jurisprudence (13/12/2026)

Ce sont des éléments de réponse. La décision reste à JM.

1. **Clé de répartition** : L145-40-2 al. 3 est impératif : « dans un ensemble immobilier comportant
   plusieurs locataires, le contrat de location précise la répartition […]. Cette répartition est fonction
   de la surface exploitée. » R145-35 (avant-dernier al.) permet une **pondération conventionnelle**,
   portée à la connaissance des locataires. Sans stipulation, la surface exploitée s'applique (CA Reims,
   26 mai 2026, RG 25/00565). Le « rien n'est imposé » du brief ne vaut donc que pour un **lot unique**
   (un seul locataire). Les impôts doivent correspondre « strictement au local occupé » et à la quote-part
   des parties communes nécessaires à l'exploitation.
2. **Retard de l'état récapitulatif (R08)** : tranché. Le bailleur en retard **n'est pas tenu de restituer
   les provisions** s'il justifie, même devant le juge, l'existence et le montant des charges (Cass. 3e civ.,
   29 janv. 2026, n° 24-16.270, publié). Seuls des dommages-intérêts sont possibles (CA Versailles, 24 mars
   2026 : 1 500 €). R145-36 prévoit aussi un **délai propre à la copropriété** (trois mois après la
   reddition des charges du syndic), désormais contrôlé par l'outil (M1, codé).
3. **Clause générale sans inventaire** : la jurisprudence exige une clause « claire et précise » pour
   chaque impôt ou taxe (TEOM : Cass. 3e civ., 16 mai 2024, n° 22-19.830 ; taxes d'urbanisme : 25 janv. 2023,
   n° 21-17.985). Pour un bail ancien, une clause « toutes charges, quelle qu'en soit la nature », assortie
   d'exclusions, a été jugée efficace pour des charges courantes (3 juin 2021, n° 20-14.160). L'absence
   d'inventaire ne rend pas le bail nul (19 nov. 2026, n° 25-17.523). Le « au cas par cas » est donc
   justifié : non dû pour impôts et taxes non cités ; ambigu pour les charges courantes.
4. **Dates d'entrée en vigueur** : **distinctes**. L145-40-2 s'applique aux baux conclus ou renouvelés
   à compter du **1er septembre 2014** (loi 2014-626, art. 21 II : « premier jour du troisième mois suivant
   la promulgation », loi du 18 juin 2014). R145-35 à R145-37 s'appliquent à compter du **5 novembre 2014**,
   date de publication du décret au JO (décret 2014-1317, art. 8 ; Cass. 3e civ., 17 juin 2021,
   n° 20-12.844, publié).
6. **Taxe foncière** : R145-35 3° permet de l'imputer. L145-40-2 impose qu'elle figure à l'inventaire. La
   jurisprudence exige une clause expresse (CA Aix, 25 juin 2026 ; CA Grenoble, 23 avr. 2026 :
   l'inventaire annexé l'emporte sur les conditions générales). Le bailleur doit communiquer l'avis
   d'imposition (CA Grenoble, 19 nov. 2026). **Confirmé.**
7. **Honoraires de syndic** : R145-35 4° ne vise que les honoraires « liés à la gestion des loyers ».
   Les autres honoraires sont refacturables s'ils sont **expressément** prévus (Cass. 3e civ., 11 mars 2021,
   n° 20-11.746 ; CA Nîmes, 9 oct. 2026 : honoraires de gestion technique non dus sans mention).
   Honoraires liés à des travaux de l'art. 606 : interdits (R145-35 1°).
9. **Fonds de travaux (R21)** : l'article a changé. Le fonds est à l'**art. 14-2-1** de la loi de 1965
   depuis le 1er janvier 2023 (l'art. 14-2 traite désormais du plan pluriannuel de travaux). Il n'est
   obligatoire que dans les immeubles « à destination totale ou partielle d'habitation ». Les sommes
   versées « entrent définitivement […] dans le patrimoine du syndicat » (III). Aucune décision récente
   trouvée sur sa refacturation au locataire commercial : « ambigu » reste prudent.
11. **Date Pinel** : voir 4. Proposition : 1/09/2014 pour R01, R02, R08 (inventaire, état récapitulatif)
    et R19 (surface exploitée) ; 5/11/2014 pour les interdictions R03 à R07 et le délai du 30 septembre
    (R145-36). **Codé (M2)** : R19 et la clause générale suivent le 1/09/2014 ; R03 à R07 et R08 suivent le 5/11/2014.
    Reste à trancher : R08 relève-t-il du 1/09 (état récapitulatif, L145-40-2) ou du 5/11 (délai R145-36) ?
    L'outil retient le 5/11, date du texte qui fixe le délai.

Les questions 5, 8, 10 et 12 restent ouvertes : aucun texte ne les tranche.

## Règles manquantes proposées (non codées)

| Id | Règle proposée | Type | Fondement |
|---|---|---|---|
| M1 (codé) | Copropriété : état récapitulatif au-delà de 3 mois après la reddition des charges du syndic (au lieu du 30/09) | non justifié | R145-36 |
| M2 (codé) | Deux dates Pinel : 1/09/2014 (L145-40-2) et 5/11/2014 (R145-35 à 37) | paramètre | loi 2014-626 art. 21 II ; décret 2014-1317 art. 8 |
| M3 | Impôts (taxe foncière) répartis sur une base autre que le local occupé + parties communes nécessaires (ex. revenu cadastral de tout le centre) | ambigu | L145-40-2 al. 3 ; CA Reims 25/00565 |
| M4 | Contradiction entre les conditions générales et l'inventaire annexé : retenir la lecture favorable au locataire | non dû | L145-40-2 ; art. 1190 C. civ. ; CA Grenoble 25/00545 |
| M5 | Justificatifs demandés par le locataire et non adressés (seulement « tenus à disposition ») | non justifié | R145-36 ; Cass. 24-14.982 |
| M6 | Charge, impôt ou taxe **nouveau** en cours de bail sans information du locataire | ambigu | L145-40-2 al. 1, dernière phrase |
| M7 | États triennaux des travaux (prévisionnel et réalisé) non communiqués | ambigu (signal) | L145-40-2 al. 2 ; R145-37 ; CA Paris 22/09638 |
| M8 | Fonds de travaux refacturé alors que l'immeuble n'a aucune destination d'habitation (fonds non obligatoire) | ambigu | art. 14-2-1 loi 1965 |
| M9 | Charges exorbitantes : signaler pour la négociation du loyer au renouvellement (minoration de la valeur locative) | info | Cass. 3e civ. 25-17.245 |

## Mise à jour du 16/12/2026 (moteur)

- **M1 codé** : en copropriété, R08 compare la date d'envoi à la date d'approbation des comptes par l'AG
  + 3 mois. Si cette date n'apparaît pas dans les pièces, pas d'alerte (on ne conclut pas sans la date).
- **M2 codé** : deux dates distinctes (paramètres `date_L145_40_2` et `date_regime_pinel` dans `regles.yaml`).
- **Clause générale (R02)** : pour un bail soumis à L145-40-2, chaque poste facturé est classé **non dû**
  (une formule générale ne vaut pas inventaire : CA Aix, 25 juin 2026, n° 22/03233) ; avant, **ambigu**.
  Question pour JM : faut-il garder « ambigu » pour les charges courantes même après Pinel, et « non dû »
  seulement pour les impôts et taxes (lecture prudente du point 3) ?

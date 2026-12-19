import type { Anomalie, DossierResume, Resultat, Statut } from "./api";
import { totaux } from "./totaux";

/** Les 4 étapes du parcours. */
export const ETAPES = ["Déposer", "Vérifier", "Décider", "Lettre"] as const;

/** Ce qui part dans la lettre : comme l'export Word. */
export const dansLettre = (a: Anomalie) =>
  a.decision !== "ecartee" && !a.prescrit && (a.type !== "ambigu" || a.decision === "retenue");

/** Points qui comptent (avec un montant, pas prescrits). */
export const actif = (a: Anomalie) => !a.prescrit && a.montant > 0;

export function avancement(r: Resultat | null) {
  if (!r) return { a_valider: null, a_trancher: null, reclame: null };
  const l = r.anomalies.filter(actif);
  const t = totaux(r.anomalies.filter(dansLettre));
  return {
    a_valider: l.filter((a) => a.type !== "ambigu" && a.decision === "a_examiner").length,
    a_trancher: l.filter((a) => a.type === "ambigu" && a.decision === "a_examiner").length,
    reclame: Math.round((t.non_du + t.non_justifie + t.ambigu) * 100) / 100,
  };
}

export type Ton = "attente" | "action" | "fini" | "erreur";
export interface Etape { libelle: string; action: string | null; ton: Ton; chemin: string }

/** Où en est le dossier, et quel bouton proposer. */
export function etapeDossier(d: { id: string; statut: Statut; a_valider: number | null; a_trancher: number | null }): Etape {
  const base = `/dossiers/${d.id}`;
  if (d.statut === "extraction") return { libelle: "Lecture en cours", action: null, ton: "attente", chemin: base };
  if (d.statut === "erreur") return { libelle: "Problème de lecture", action: "Voir", ton: "erreur", chemin: base };
  if (d.statut === "a_verifier" || d.a_valider == null) return { libelle: "Prêt à analyser", action: "Analyser", ton: "action", chemin: base };
  if (d.a_valider > 0) return { libelle: "À vérifier", action: "Vérifier", ton: "action", chemin: `${base}/verifier` };
  if ((d.a_trancher ?? 0) > 0) return { libelle: `${d.a_trancher} point${d.a_trancher! > 1 ? "s" : ""} à décider`, action: "Décider", ton: "action", chemin: `${base}/decider` };
  return { libelle: "Lettre prête", action: "Voir la lettre", ton: "fini", chemin: `${base}/lettre` };
}

export const etapeResume = (d: DossierResume) => etapeDossier(d);

/** Un motif = une règle : toutes les années et tous les postes regroupés sur une seule carte. */
export interface Motif { cle: string; regle: string; type: Anomalie["type"]; lignes: Anomalie[]; total: number; annees: number[] }

export function motifs(l: Anomalie[]): Motif[] {
  const m = new Map<string, Motif>();
  for (const a of l) {
    const cle = `${a.type}|${a.regle_id}`;
    if (!m.has(cle)) m.set(cle, { cle, regle: a.regle_id, type: a.type, lignes: [], total: 0, annees: [] });
    const g = m.get(cle)!;
    g.lignes.push(a); g.total += a.montant;
    if (a.annee && !g.annees.includes(a.annee)) g.annees.push(a.annee);
  }
  return [...m.values()].map((g) => ({ ...g, annees: g.annees.sort() })).sort((a, b) => b.total - a.total);
}

/**
 * Chaque règle en langage courant : un titre et une phrase.
 * Le texte juridique complet (fondement) reste dans regles.yaml, affiché dans « Détails ».
 */
export const SIMPLE: Record<string, { titre: string; phrase: string; question?: string }> = {
  R01: { titre: "Le bail ne liste pas les charges", phrase: "Sans liste précise, beaucoup de charges ne devraient pas vous être facturées." },
  R02: { titre: "Charges non prévues par le bail", phrase: "Le bail ne les mentionne pas : vous n'avez pas à les payer." },
  R03: { titre: "Gros travaux", phrase: "Toiture, murs, structure : c'est au propriétaire de payer.", question: "Ces travaux touchent-ils la structure du bâtiment ?" },
  R04: { titre: "Travaux de vétusté ou de mise aux normes", phrase: "En principe pour le propriétaire, sauf si le bail les met clairement à votre charge.", question: "Le bail met-il clairement ces travaux à votre charge ? Si non, contestez." },
  R05: { titre: "Frais de gestion du propriétaire", phrase: "Les honoraires de gestion des loyers ne peuvent pas vous être facturés." },
  R06: { titre: "Impôts du propriétaire", phrase: "Certains impôts restent à la charge du propriétaire." },
  R07: { titre: "Part des locaux vides", phrase: "On vous fait payer la part des locaux inoccupés." },
  R08: { titre: "Décompte envoyé en retard", phrase: "Le propriétaire devait l'envoyer avant le 30 septembre." },
  R09: { titre: "Avances jamais régularisées", phrase: "Vous avez payé des provisions mais le propriétaire n'a jamais fait les comptes." },
  R10: { titre: "Charges sans facture", phrase: "Aucune facture ne prouve ces dépenses." },
  R11: { titre: "Partage des charges non prévu", phrase: "Le bail ne dit pas comment partager les charges entre occupants." },
  R12: { titre: "Mauvais calcul de votre part", phrase: "Le partage n'utilise pas la règle prévue par le bail." },
  R13: { titre: "Règle de partage changée", phrase: "La façon de calculer votre part a changé sans explication.", question: "Le propriétaire vous a-t-il prévenu de ce changement ? Si non, contestez." },
  R14: { titre: "Hausse anormale", phrase: "Cette charge a fortement augmenté d'une année sur l'autre.", question: "Le propriétaire a-t-il expliqué cette hausse ? Si non, contestez." },
  R15: { titre: "Erreur de calcul", phrase: "Le solde réclamé ne correspond pas au calcul." },
  R16: { titre: "Charges impossibles à identifier", phrase: "On ne sait pas à quoi correspondent ces lignes.", question: "Savez-vous à quoi correspond cette charge ? Si non, contestez." },
  R17: { titre: "Bail ancien", phrase: "Bail signé avant la loi Pinel : certaines protections ne s'appliquent pas." },
  R18: { titre: "Sommes trop anciennes", phrase: "Plus de 5 ans : elles ne peuvent plus être réclamées." },
  R19: { titre: "Partage pas fait à la surface", phrase: "La loi impose de partager selon la surface occupée." },
  R20: { titre: "Plus que ce que le syndic a demandé", phrase: "Le propriétaire vous facture plus qu'il n'a lui-même payé." },
  R21: { titre: "Fonds de travaux de la copropriété", phrase: "Cette épargne reste au propriétaire : vous la facturer est discutable.", question: "Voulez-vous contester cette cotisation ? Aucun tribunal n'a encore tranché." },
  R22: { titre: "Factures demandées, jamais reçues", phrase: "Vous avez demandé les justificatifs et ne les avez pas reçus." },
};

export const simple = (a: Pick<Anomalie, "regle_id" | "titre" | "explication">) =>
  SIMPLE[a.regle_id] ?? { titre: a.titre, phrase: a.explication };

import type { Anomalie, Totaux, TypeAnomalie } from "./api";

/** Même calcul que lawyertool.regles.totaux : pas de double comptage d'un poste. */
export function totaux(liste: Anomalie[]): Totaux {
  const res = {} as Totaux;
  const deja = new Set<string>();
  for (const t of ["non_du", "non_justifie", "ambigu"] as TypeAnomalie[]) {
    const parCle = new Map<string, number>();
    liste.forEach((a, i) => {
      if (a.type !== t || a.prescrit || a.montant <= 0) return;
      const cle = a.poste ? `${a.annee}|${a.poste}` : `${a.annee}|${a.regle_id}|${i}`;
      if (deja.has(cle)) return;
      parCle.set(cle, Math.max(parCle.get(cle) ?? 0, a.montant));
    });
    res[t] = Math.round([...parCle.values()].reduce((s, x) => s + x, 0) * 100) / 100;
    parCle.forEach((_, k) => deja.add(k));
  }
  return res;
}

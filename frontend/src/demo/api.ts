// API simulée pour la démo en ligne : mêmes signatures que l'API réelle, données en mémoire.
import type { Anomalie, Decision, Donnees, DossierDetail, DossierResume, Moi, Reference, Resultat, Totaux, TypeAnomalie } from "../api";
import fixtures from "./fixtures.json";

type Fixture = DossierDetail & { _resultat?: Resultat };
const F = fixtures as unknown as { dossiers: Fixture[]; depot: Fixture; textes: Record<string, Record<string, string[]>>; reference: Reference };
const store: Fixture[] = structuredClone(F.dossiers);
const attendre = (ms = 250) => new Promise((r) => setTimeout(r, ms));
const maintenant = () => new Date().toISOString();

export const textes = F.textes;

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

function recalculer(r: Resultat): Resultat {
  const l = r.anomalies;
  return {
    ...r,
    totaux: totaux(l.filter((a) => a.decision !== "ecartee")),
    totaux_retenus: totaux(l.filter((a) => a.decision === "retenue")),
    compte: {
      a_examiner: l.filter((a) => a.decision === "a_examiner").length,
      retenue: l.filter((a) => a.decision === "retenue").length,
      ecartee: l.filter((a) => a.decision === "ecartee").length,
    },
  };
}

const trouver = (id: string) => {
  const d = store.find((x) => x.id === id);
  if (!d) throw new Error("Dossier introuvable");
  return d;
};
const copie = (d: Fixture): DossierDetail => structuredClone(d);

export const api = {
  moi: async (): Promise<Moi> => ({ email: "demo@lawyertool.fr", nom: "Maître Démo", cabinet: "Cabinet de démonstration", ia_disponible: false, version: "0.1.0 · démo" }),
  connexion: async (_e: string, _m: string) => ({ ok: true }),
  deconnexion: async () => ({ ok: true }),
  reference: async () => F.reference,
  dossiers: async (): Promise<DossierResume[]> => store.map((d) => ({
    id: d.id, reference: d.reference, client: d.client, statut: d.statut, modifie_le: d.modifie_le, cree_le: d.modifie_le,
    auteur: "Compte démo", nb_docs: d.documents.length, totaux: d.resultat?.totaux ?? null,
    nb_anomalies: d.resultat?.anomalies.length ?? null, a_examiner: d.resultat?.compte.a_examiner ?? null,
  })).sort((a, b) => b.modifie_le.localeCompare(a.modifie_le)),
  dossier: async (id: string) => copie(trouver(id)),
  creer: async (f: FormData) => {
    await attendre(500);
    const base = structuredClone(F.depot);
    const id = (crypto.randomUUID?.() ?? String(Date.now())).replace(/-/g, "");
    textes[id] = textes[F.depot.id];
    const d: Fixture = { ...base, id, reference: String(f.get("reference") || "Nouveau dossier"), client: String(f.get("client") || ""), statut: "extraction", modifie_le: maintenant() };
    if (d.donnees) d.donnees.reference = d.reference;
    store.push(d);
    setTimeout(() => { d.statut = "a_verifier"; d.modifie_le = maintenant(); }, 2500);
    return { id };
  },
  maj: async (id: string, body: { reference?: string; client?: string; donnees?: Donnees }) => {
    await attendre();
    const d = trouver(id);
    if (body.donnees) d.donnees = structuredClone(body.donnees);
    d.modifie_le = maintenant();
    return copie(d);
  },
  analyser: async (id: string) => {
    await attendre(700);
    const d = trouver(id);
    if (!d.resultat && d._resultat) d.resultat = recalculer(structuredClone(d._resultat));
    d.statut = "analyse";
    d.modifie_le = maintenant();
    return copie(d);
  },
  decider: async (id: string, cle: string, decision: Decision, note: string) => {
    const d = trouver(id);
    const a = d.resultat!.anomalies.find((x) => x.cle === cle)!;
    a.decision = decision; a.note = note;
    d.resultat = recalculer(d.resultat!);
    d.modifie_le = maintenant();
    return structuredClone(d.resultat);
  },
  supprimer: async (id: string) => { store.splice(store.findIndex((x) => x.id === id), 1); },
  urlDocument: (_id: string, _nom: string, _page?: number | null) => "",
};

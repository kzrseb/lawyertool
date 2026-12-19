export type TypeAnomalie = "non_du" | "non_justifie" | "ambigu";
export type Decision = "a_examiner" | "retenue" | "ecartee";
export type Totaux = Record<TypeAnomalie, number>;

export interface Moi { email: string; nom: string; cabinet: string; ia_disponible: boolean; version: string }
export interface Source { document: string; page?: number | null; extrait?: string | null }
export interface Poste {
  libelle: string; categorie: string; montant_immeuble: number | null; quote_part: number;
  cle_appliquee: string; justificatif: string | null; source?: Source | null;
}
export interface Decompte {
  annee: number; date_envoi: string | null; surface_repartition_m2: number | null;
  charges_syndic_lot: number | null; postes: Poste[]; provisions_versees: number | null;
  solde_annonce: number | null; sources: Source[];
  justificatifs_demandes_le?: string | null; justificatifs_adresses?: boolean | null;
}
export interface Bail {
  date_signature: string; date_dernier_renouvellement: string | null; surface_lot_m2: number | null;
  surface_totale_immeuble_m2: number | null; tantiemes_lot: number | null; tantiemes_total: number | null;
  regime_propriete: string; perimetre_bailleur: string; inventaire: string[]; clause_generale: boolean;
  cle_repartition: string; provision_trimestrielle: number | null; sources: Source[];
}
export interface Donnees {
  reference: string; partie: "locataire" | "bailleur"; date_analyse: string; bail: Bail;
  situation: { regime_propriete: string; perimetre_bailleur: string; regime_pinel: string; origine: string };
  decomptes: Decompte[]; annees_provisions: number[];
}
export interface Anomalie {
  cle: string; regle_id: string; type: TypeAnomalie; titre: string; explication: string; fondement: string;
  annee: number | null; poste: string | null; categorie: string | null; montant: number; prescrit: boolean;
  gravite: string; statut_regle: string; source: Source | null; decision: Decision; note: string;
  liens: { libelle: string; url: string }[];
}
export interface Resultat {
  anomalies: Anomalie[]; totaux: Totaux; totaux_retenus: Totaux;
  situation: { propriete: string; perimetre: string; pinel: string; pinel_origine: string; manquant: string[] };
  compte: Record<Decision, number>;
}
export interface DocumentPiece { nom: string; genre: "bail" | "decompte" | "autre"; pages: number }
export interface DossierDetail {
  id: string; reference: string; client: string; statut: Statut; erreur: string | null; extracteur: string;
  modifie_le: string; documents: DocumentPiece[]; donnees: Donnees | null; resultat: Resultat | null;
}
export type Statut = "extraction" | "a_verifier" | "analyse" | "erreur";
export interface DossierResume {
  id: string; reference: string; client: string; statut: Statut; modifie_le: string; cree_le: string;
  auteur: string | null; nb_docs: number; totaux: Totaux | null; nb_anomalies: number | null; a_examiner: number | null;
  a_valider: number | null; a_trancher: number | null; reclame: number | null;
}
export interface Reference {
  categories: { code: string; libelle: string; interdit: boolean; a_verifier: boolean }[];
  cles: string[];
  regles: Record<string, { titre: string; type: TypeAnomalie; statut: string }>;
}

export class ErreurApi extends Error {
  constructor(public status: number, message: string, public details?: unknown) { super(message); }
}

async function appel<T>(methode: string, url: string, corps?: unknown): Promise<T> {
  const init: RequestInit = { method: methode, credentials: "same-origin", headers: {} };
  if (corps instanceof FormData) init.body = corps;
  else if (corps !== undefined) {
    init.body = JSON.stringify(corps);
    (init.headers as Record<string, string>)["Content-Type"] = "application/json";
  }
  const r = await fetch(url, init);
  if (r.status === 204) return undefined as T;
  const data = await r.json().catch(() => ({}));
  if (!r.ok) {
    const d = (data as { detail?: unknown }).detail;
    const msg = typeof d === "string" ? d : Array.isArray(d) ? "Certaines données sont invalides." : `Erreur ${r.status}`;
    if (r.status === 401 && !url.endsWith("/connexion")) window.dispatchEvent(new Event("lt:deconnecte"));
    throw new ErreurApi(r.status, msg, d);
  }
  return data as T;
}

const apiReelle = {
  moi: () => appel<Moi>("GET", "/api/auth/moi"),
  connexion: (email: string, mot_de_passe: string) => appel("POST", "/api/auth/connexion", { email, mot_de_passe }),
  deconnexion: () => appel("POST", "/api/auth/deconnexion"),
  reference: () => appel<Reference>("GET", "/api/reference"),
  dossiers: () => appel<DossierResume[]>("GET", "/api/dossiers"),
  dossier: (id: string) => appel<DossierDetail>("GET", `/api/dossiers/${id}`),
  creer: (f: FormData) => appel<{ id: string }>("POST", "/api/dossiers", f),
  maj: (id: string, body: { reference?: string; client?: string; donnees?: Donnees }) =>
    appel<DossierDetail>("PUT", `/api/dossiers/${id}`, body),
  analyser: (id: string) => appel<DossierDetail>("POST", `/api/dossiers/${id}/analyse`),
  decider: (id: string, cle: string, decision: Decision, note: string) =>
    appel<Resultat>("PUT", `/api/dossiers/${id}/decisions/${encodeURIComponent(cle)}`, { decision, note }),
  supprimer: (id: string) => appel("DELETE", `/api/dossiers/${id}`),
  urlDocument: (id: string, nom: string, page?: number | null) =>
    `/api/dossiers/${id}/documents/${encodeURIComponent(nom)}${page ? `#page=${page}` : ""}`,
};

import { api as apiDemo } from "@demo";
export const DEMO = import.meta.env.VITE_DEMO === "1";
export const api: typeof apiReelle = DEMO ? (apiDemo as unknown as typeof apiReelle) : apiReelle;

/** Confirmation : la démo en ligne ne peut pas ouvrir de boîte de dialogue du navigateur. */
export const demander = (message: string) => DEMO || window.confirm(message);

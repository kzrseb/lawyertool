export const eur = (x: number | null | undefined) =>
  x == null ? "—" : new Intl.NumberFormat("fr-FR", { style: "currency", currency: "EUR" }).format(x);

export const eurCourt = (x: number | null | undefined) =>
  x == null ? "—" : new Intl.NumberFormat("fr-FR", { style: "currency", currency: "EUR", maximumFractionDigits: 0 }).format(x);

export const dateFr = (s: string | null | undefined) => {
  if (!s) return "—";
  const d = new Date(s.length === 10 ? s + "T12:00:00" : s);
  return d.toLocaleDateString("fr-FR", { day: "numeric", month: "short", year: "numeric" });
};

export const depuis = (s: string) => {
  const ms = Date.now() - new Date(s).getTime();
  const min = Math.round(ms / 60000);
  if (min < 1) return "à l'instant";
  if (min < 60) return `il y a ${min} min`;
  const h = Math.round(min / 60);
  if (h < 24) return `il y a ${h} h`;
  return dateFr(s);
};

export const TYPES = {
  non_du: { libelle: "Non dû", long: "Charges non dues", aide: "récupérable", couleur: "text-du", fond: "bg-du-fond", barre: "bg-du" },
  non_justifie: { libelle: "Non justifié", long: "Charges non justifiées", aide: "à contester", couleur: "text-justif", fond: "bg-justif-fond", barre: "bg-justif" },
  ambigu: { libelle: "À examiner", long: "Points ambigus", aide: "à apprécier", couleur: "text-ambigu", fond: "bg-ambigu-fond", barre: "bg-ambigu" },
} as const;

export const CLES: Record<string, string> = {
  surface: "Surface", tantiemes: "Tantièmes", chiffre_affaires: "Chiffre d'affaires", usage: "Usage",
  forfait: "Forfait", lot: "Lot (100 %)", non_precisee: "Non précisée",
};

export const STATUTS = {
  extraction: { libelle: "Lecture en cours", classe: "bg-ambigu-fond text-ambigu" },
  a_verifier: { libelle: "À vérifier", classe: "bg-justif-fond text-justif" },
  analyse: { libelle: "Analysé", classe: "bg-ok-fond text-ok" },
  erreur: { libelle: "Erreur", classe: "bg-du-fond text-du" },
} as const;

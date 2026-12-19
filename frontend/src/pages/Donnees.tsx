import { AlertTriangle, ArrowRight, Eye, Plus, Save, Trash2 } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, demander, ErreurApi, type Decompte, type Donnees as D, type DossierDetail, type Poste } from "../api";
import { Alerte, Bouton, Carte, Champ, cx, Liste, Saisie, Segment } from "../components/ui";
import { CLES, eur } from "../format";
import { useSession } from "../session";
import type { Ouvrir } from "./Dossier";

const DATE_VIDE = "1900-01-01";

export default function Donnees({ d, onMaj, ouvrir }: { d: DossierDetail; onMaj: (d: DossierDetail) => void; ouvrir: Ouvrir }) {
  const nav = useNavigate();
  const [v, setV] = useState<D>(() => structuredClone(d.donnees!));
  const [sale, setSale] = useState(false);
  const [charge, setCharge] = useState<"" | "save" | "analyse">("");
  const [erreur, setErreur] = useState("");
  const [annees, setAnnees] = useState(v.annees_provisions.join(", "));

  useEffect(() => {
    const h = (e: BeforeUnloadEvent) => { if (sale) e.preventDefault(); };
    window.addEventListener("beforeunload", h);
    return () => window.removeEventListener("beforeunload", h);
  }, [sale]);

  const maj = (f: (x: D) => void) => { setV((old) => { const n = structuredClone(old); f(n); return n; }); setSale(true); };
  const bail = v.bail;
  const docBail = d.documents.find((x) => x.genre === "bail")?.nom;
  const dateManquante = !bail.date_signature || bail.date_signature === DATE_VIDE;

  async function enregistrer(analyser: boolean) {
    setErreur(""); setCharge(analyser ? "analyse" : "save");
    const donnees = { ...v, annees_provisions: annees.split(/[,\s;]+/).map(Number).filter((n) => n > 1900) };
    try {
      let r = await api.maj(d.id, { donnees });
      setSale(false);
      if (analyser) { r = await api.analyser(d.id); onMaj(r); nav(`/dossiers/${d.id}/verifier`); }
      else onMaj(r);
    } catch (x) {
      setErreur(x instanceof ErreurApi ? x.message : "Enregistrement impossible.");
    } finally { setCharge(""); }
  }

  return (
    <div className="space-y-6 pb-24">
      {d.erreur && <Alerte ton="attention"><div className="flex gap-2"><AlertTriangle className="size-4 shrink-0 mt-0.5" /><div className="whitespace-pre-line">{d.erreur}</div></div></Alerte>}
      <Alerte ton="info">Vérifiez ce que l'outil a lu dans les pièces et corrigez si besoin. Cliquez sur <Eye className="inline size-3.5" /> pour afficher la pièce à côté.</Alerte>

      <Carte className="p-6">
        <Entete titre="Le bail" action={docBail && <VoirPiece onClick={() => ouvrir(docBail, bail.sources[0]?.page)} />} />
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <Champ label="Date de signature *" erreur={dateManquante ? "À saisir : non trouvée dans le bail" : undefined}>
            <Saisie type="date" invalide={dateManquante} value={dateManquante ? "" : bail.date_signature}
              onChange={(e) => maj((x) => { x.bail.date_signature = e.target.value || DATE_VIDE; })} />
          </Champ>
          <Champ label="Dernier renouvellement">
            <Saisie type="date" value={bail.date_dernier_renouvellement ?? ""} onChange={(e) => maj((x) => { x.bail.date_dernier_renouvellement = e.target.value || null; })} />
          </Champ>
          <Champ label="Clé de répartition du bail">
            <Liste value={bail.cle_repartition} onChange={(e) => maj((x) => { x.bail.cle_repartition = e.target.value; })}>
              {Object.entries(CLES).map(([k, l]) => <option key={k} value={k}>{l}</option>)}
            </Liste>
          </Champ>
          <Nombre label="Surface exploitée (m²)" valeur={bail.surface_lot_m2} onChange={(n) => maj((x) => { x.bail.surface_lot_m2 = n; })} />
          <Nombre label="Surface de référence (m²)" aide="Immeuble entier ou lots du bailleur" valeur={bail.surface_totale_immeuble_m2} onChange={(n) => maj((x) => { x.bail.surface_totale_immeuble_m2 = n; })} />
          <Nombre label="Provision trimestrielle (€)" valeur={bail.provision_trimestrielle} onChange={(n) => maj((x) => { x.bail.provision_trimestrielle = n; })} />
          <Nombre label="Tantièmes du lot" valeur={bail.tantiemes_lot} onChange={(n) => maj((x) => { x.bail.tantiemes_lot = n; })} />
          <Nombre label="Total des tantièmes" valeur={bail.tantiemes_total} onChange={(n) => maj((x) => { x.bail.tantiemes_total = n; })} />
        </div>
        <label className="mt-5 flex items-start gap-3 rounded-lg border border-ligne px-4 py-3 cursor-pointer hover:bg-papier/60">
          <input type="checkbox" className="mt-0.5 size-4 accent-marine" checked={bail.clause_generale}
            onChange={(e) => maj((x) => { x.bail.clause_generale = e.target.checked; })} />
          <span><span className="text-sm font-medium">Le bail contient une clause générale</span>
            <span className="block text-xs text-gris">Formule du type « toutes charges, impôts et taxes » au lieu d'un inventaire précis.</span></span>
        </label>
        <Inventaire valeur={bail.inventaire} onChange={(l) => maj((x) => { x.bail.inventaire = l; })} />
      </Carte>

      <Carte className="p-6">
        <Entete titre="Situation et paramètres" sous="Une réponse saisie ici l'emporte sur ce qui est lu dans le bail." />
        <div className="grid gap-4">
          <Ligne label="Immeuble">
            <Segment taille="sm" valeur={v.situation.regime_propriete} onChange={(s) => maj((x) => { x.situation.regime_propriete = s; x.situation.origine = "declare"; })}
              options={[{ v: "copropriete", l: "Copropriété" }, { v: "monopropriete", l: "Mono-propriété" }, { v: "inconnu", l: "Lu dans le bail" }]} />
          </Ligne>
          <Ligne label="Le bailleur possède">
            <Segment taille="sm" valeur={v.situation.perimetre_bailleur} onChange={(s) => maj((x) => { x.situation.perimetre_bailleur = s; x.situation.origine = "declare"; })}
              options={[{ v: "lot_unique", l: "Le seul local loué" }, { v: "plusieurs_lots", l: "Plusieurs lots" }, { v: "immeuble_entier", l: "Tout l'immeuble" }, { v: "inconnu", l: "Lu dans le bail" }]} />
          </Ligne>
          <Ligne label="Régime Pinel">
            <Segment taille="sm" valeur={v.situation.regime_pinel} onChange={(s) => maj((x) => { x.situation.regime_pinel = s; })}
              options={[{ v: "auto", l: "Déduit des dates" }, { v: "apres", l: "Après Pinel" }, { v: "avant", l: "Avant Pinel" }]} />
          </Ligne>
          <Ligne label="Point de vue">
            <Segment taille="sm" valeur={v.partie} onChange={(s) => maj((x) => { x.partie = s; })}
              options={[{ v: "locataire", l: "Locataire" }, { v: "bailleur", l: "Bailleur" }]} />
          </Ligne>
          <div className="grid sm:grid-cols-2 gap-4 pt-2">
            <Champ label="Date de l'analyse" aide="Sert au calcul de la prescription (5 ans).">
              <Saisie type="date" value={v.date_analyse} onChange={(e) => maj((x) => { x.date_analyse = e.target.value; })} />
            </Champ>
            <Champ label="Années où des provisions ont été payées" aide="Ex. 2021, 2022, 2023. Une année sans décompte est signalée.">
              <Saisie value={annees} onChange={(e) => { setAnnees(e.target.value); setSale(true); }} />
            </Champ>
          </div>
        </div>
      </Carte>

      <div className="flex items-end gap-3">
        <div>
          <h2 className="font-serif text-2xl font-semibold">Décomptes de charges</h2>
          <p className="text-sm text-gris">{v.decomptes.length} exercice{v.decomptes.length > 1 ? "s" : ""}</p>
        </div>
        <Bouton variante="secondaire" taille="sm" className="ml-auto" onClick={() => maj((x) => {
          const an = Math.max(new Date().getFullYear() - 1, ...x.decomptes.map((y) => y.annee + 1));
          x.decomptes.push({ annee: an, date_envoi: null, surface_repartition_m2: null, charges_syndic_lot: null, postes: [], provisions_versees: null, solde_annonce: null, sources: [] });
        })}><Plus className="size-4" /> Ajouter un exercice</Bouton>
      </div>
      {v.decomptes.map((dec, i) => (
        <CarteDecompte key={i} dec={dec} ouvrir={ouvrir}
          onChange={(f) => maj((x) => f(x.decomptes[i]))}
          onSuppr={() => maj((x) => { x.decomptes.splice(i, 1); })} />
      ))}
      {v.decomptes.length === 0 && <Carte className="p-8 text-center text-sm text-gris">Aucun décompte lu. Ajoutez un exercice pour saisir les postes.</Carte>}

      <div className="fixed bottom-0 inset-x-0 md:left-16 z-10 border-t border-ligne bg-carte/95 backdrop-blur">
        <div className="max-w-[1200px] px-6 md:px-12 h-16 flex items-center gap-3">
          {erreur ? <span className="text-sm text-erreur">{erreur}</span>
            : sale ? <span className="text-sm text-justif">Modifications non enregistrées</span>
            : <span className="text-sm text-gris">Données enregistrées</span>}
          <div className="ml-auto flex gap-2">
            <Bouton variante="secondaire" disabled={!sale} charge={charge === "save"} onClick={() => enregistrer(false)}><Save className="size-4" /> Enregistrer</Bouton>
            <Bouton disabled={dateManquante} charge={charge === "analyse"} onClick={() => enregistrer(true)}>
              {d.resultat ? "Relancer l'analyse" : "Lancer l'analyse"} <ArrowRight className="size-4" />
            </Bouton>
          </div>
        </div>
      </div>
    </div>
  );
}

function CarteDecompte({ dec, onChange, onSuppr, ouvrir }: { dec: Decompte; onChange: (f: (d: Decompte) => void) => void; onSuppr: () => void; ouvrir: Ouvrir }) {
  const { ref } = useSession();
  const total = dec.postes.reduce((s, p) => s + (Number(p.quote_part) || 0), 0);
  const calc = dec.provisions_versees != null ? total - dec.provisions_versees : null;
  const ecart = calc != null && dec.solde_annonce != null && Math.abs(calc - dec.solde_annonce) > 1;
  const doc = dec.sources[0]?.document;
  const majPoste = (i: number, f: (p: Poste) => void) => onChange((d) => f(d.postes[i]));
  return (
    <Carte className="overflow-hidden">
      <div className="flex flex-wrap items-center gap-4 px-6 py-4 border-b border-ligne bg-papier/50">
        <div className="flex items-center gap-2">
          <span className="text-sm text-gris">Exercice</span>
          <Saisie type="number" className="w-24 h-9 font-mono text-[15px]" value={dec.annee} onChange={(e) => onChange((d) => { d.annee = Number(e.target.value); })} />
        </div>
        {doc && <VoirPiece onClick={() => ouvrir(doc, dec.sources[0]?.page)} libelle={doc} />}
        <button onClick={() => { if (demander(`Retirer l'exercice ${dec.annee} ?`)) onSuppr(); }} className="ml-auto p-2 rounded-md text-gris hover:text-erreur hover:bg-erreur-fond cursor-pointer" title="Retirer l'exercice"><Trash2 className="size-4" /></button>
      </div>
      <div className="p-6 grid sm:grid-cols-3 lg:grid-cols-5 gap-4">
        <Champ label="Date d'envoi"><Saisie type="date" value={dec.date_envoi ?? ""} onChange={(e) => onChange((d) => { d.date_envoi = e.target.value || null; })} /></Champ>
        <Nombre label="Surface de répartition" valeur={dec.surface_repartition_m2} onChange={(n) => onChange((d) => { d.surface_repartition_m2 = n; })} />
        <Nombre label="Appelé par le syndic" valeur={dec.charges_syndic_lot} onChange={(n) => onChange((d) => { d.charges_syndic_lot = n; })} />
        <Nombre label="Provisions versées" valeur={dec.provisions_versees} onChange={(n) => onChange((d) => { d.provisions_versees = n; })} />
        <Nombre label="Solde annoncé" aide="> 0 : à payer" valeur={dec.solde_annonce} onChange={(n) => onChange((d) => { d.solde_annonce = n; })} />
        <Champ label="Justificatifs demandés le" aide="Courrier du locataire, s'il existe">
          <Saisie type="date" value={dec.justificatifs_demandes_le ?? ""} onChange={(e) => onChange((d) => { d.justificatifs_demandes_le = e.target.value || null; })} />
        </Champ>
        <Champ label="Réponse du bailleur" className="sm:col-span-2">
          <Liste disabled={!dec.justificatifs_demandes_le}
            value={dec.justificatifs_adresses == null ? "" : dec.justificatifs_adresses ? "oui" : "non"}
            onChange={(e) => onChange((d) => { d.justificatifs_adresses = e.target.value === "" ? null : e.target.value === "oui"; })}>
            <option value="">Je ne sais pas</option>
            <option value="oui">Justificatifs adressés</option>
            <option value="non">Non adressés, ou seulement « tenus à disposition »</option>
          </Liste>
        </Champ>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-[11px] uppercase tracking-wide text-gris border-y border-ligne-2">
              <th className="font-medium pl-6 pr-2 py-2">Poste</th>
              <th className="font-medium px-2 py-2">Catégorie</th>
              <th className="font-medium px-2 py-2 text-right">Coût immeuble</th>
              <th className="font-medium px-2 py-2 text-right">Quote-part</th>
              <th className="font-medium px-2 py-2">Clé</th>
              <th className="font-medium px-2 py-2">Justificatif</th>
              <th className="w-16" />
            </tr>
          </thead>
          <tbody>
            {dec.postes.map((p, i) => (
              <tr key={i} className={cx("border-b border-ligne-2 group", p.categorie === "inconnue" && "bg-justif-fond/40")}>
                <td className="pl-6 pr-2 py-1.5"><Cellule value={p.libelle} onChange={(s) => majPoste(i, (x) => { x.libelle = s; })} className="min-w-64" /></td>
                <td className="px-2 py-1.5">
                  <select value={p.categorie} onChange={(e) => majPoste(i, (x) => { x.categorie = e.target.value; })}
                    className={cx("h-8 w-full min-w-40 max-w-56 rounded-md border border-transparent bg-transparent px-1.5 text-[13px] hover:border-ligne focus:border-marine focus:outline-none", p.categorie === "inconnue" && "text-justif font-medium")}>
                    <option value="inconnue">Non identifiée</option>
                    {ref?.categories.map((c) => <option key={c.code} value={c.code}>{c.libelle}</option>)}
                  </select>
                </td>
                <td className="px-2 py-1.5"><CelluleNombre value={p.montant_immeuble} onChange={(n) => majPoste(i, (x) => { x.montant_immeuble = n; })} /></td>
                <td className="px-2 py-1.5"><CelluleNombre value={p.quote_part} onChange={(n) => majPoste(i, (x) => { x.quote_part = n ?? 0; })} fort /></td>
                <td className="px-2 py-1.5">
                  <select value={p.cle_appliquee} onChange={(e) => majPoste(i, (x) => { x.cle_appliquee = e.target.value; })}
                    className="h-8 rounded-md border border-transparent bg-transparent px-1.5 text-[13px] hover:border-ligne focus:border-marine focus:outline-none">
                    {Object.entries(CLES).map(([k, l]) => <option key={k} value={k}>{l}</option>)}
                  </select>
                </td>
                <td className="px-2 py-1.5"><Cellule value={p.justificatif ?? ""} placeholder="aucun" onChange={(s) => majPoste(i, (x) => { x.justificatif = s || null; })} className="w-28" /></td>
                <td className="pr-4 text-right whitespace-nowrap">
                  {p.source?.document && <button onClick={() => ouvrir(p.source!.document, p.source!.page)} className="p-1.5 rounded text-gris hover:text-marine cursor-pointer" title="Voir dans la pièce"><Eye className="size-3.5" /></button>}
                  <button onClick={() => onChange((d) => { d.postes.splice(i, 1); })} className="p-1.5 rounded text-gris opacity-0 group-hover:opacity-100 hover:text-erreur cursor-pointer" title="Retirer"><Trash2 className="size-3.5" /></button>
                </td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr>
              <td className="pl-4 py-2" colSpan={3}>
                <Bouton variante="fantome" taille="sm" onClick={() => onChange((d) => { d.postes.push({ libelle: "", categorie: "inconnue", montant_immeuble: null, quote_part: 0, cle_appliquee: "non_precisee", justificatif: null, source: null }); })}><Plus className="size-3.5" /> Ajouter un poste</Bouton>
              </td>
              <td className="px-2 py-2 text-right chiffres font-semibold pr-3">{eur(total)}</td>
              <td colSpan={3} className="px-2 text-xs">
                {calc != null && <span className={ecart ? "text-erreur font-medium" : "text-gris"}>Solde calculé {eur(calc)}{ecart && " ≠ annoncé"}</span>}
              </td>
            </tr>
          </tfoot>
        </table>
      </div>
    </Carte>
  );
}

function Inventaire({ valeur, onChange }: { valeur: string[]; onChange: (l: string[]) => void }) {
  const { ref } = useSession();
  const [tout, setTout] = useState(false);
  const cats = useMemo(() => ref?.categories ?? [], [ref]);
  const visibles = tout ? cats : cats.filter((c) => valeur.includes(c.code));
  return (
    <div className="mt-5">
      <div className="flex items-center gap-3 mb-2">
        <span className="text-[13px] font-medium text-encre-2">Inventaire des charges du bail</span>
        <span className="text-xs text-gris">{valeur.length} catégorie{valeur.length > 1 ? "s" : ""}</span>
        <button onClick={() => setTout(!tout)} className="ml-auto text-xs text-marine hover:underline cursor-pointer">{tout ? "Masquer les autres" : "Modifier l'inventaire"}</button>
      </div>
      <div className="flex flex-wrap gap-1.5">
        {visibles.map((c) => {
          const on = valeur.includes(c.code);
          return (
            <button key={c.code} disabled={!tout} onClick={() => onChange(on ? valeur.filter((x) => x !== c.code) : [...valeur, c.code])}
              className={cx("rounded-full px-3 py-1 text-[12.5px] border transition", tout && "cursor-pointer",
                on ? "bg-marine text-white border-marine" : "bg-carte text-encre-2 border-ligne hover:border-gris/50",
                c.interdit && on && "bg-erreur border-erreur")}
              title={c.interdit ? "Catégorie interdite par l'art. R145-35 C. com." : undefined}>
              {c.libelle}
            </button>
          );
        })}
        {visibles.length === 0 && <span className="text-sm text-gris">Aucune catégorie : le bail ne liste pas les charges refacturables.</span>}
      </div>
    </div>
  );
}

function Nombre({ label, aide, valeur, onChange }: { label: string; aide?: string; valeur: number | null; onChange: (n: number | null) => void }) {
  return (
    <Champ label={label} aide={aide}>
      <Saisie type="number" step="any" inputMode="decimal" className="chiffres" value={valeur ?? ""}
        onChange={(e) => onChange(e.target.value === "" ? null : Number(e.target.value))} />
    </Champ>
  );
}

function Cellule({ value, onChange, className, placeholder }: { value: string; onChange: (s: string) => void; className?: string; placeholder?: string }) {
  return <input value={value} placeholder={placeholder} onChange={(e) => onChange(e.target.value)}
    className={cx("h-8 w-full rounded-md border border-transparent bg-transparent px-1.5 text-[13px] hover:border-ligne focus:border-marine focus:bg-carte focus:outline-none placeholder:text-erreur/60", className)} />;
}

function CelluleNombre({ value, onChange, fort }: { value: number | null; onChange: (n: number | null) => void; fort?: boolean }) {
  return <input type="number" step="any" value={value ?? ""} onChange={(e) => onChange(e.target.value === "" ? null : Number(e.target.value))}
    className={cx("h-8 w-28 rounded-md border border-transparent bg-transparent px-1.5 text-[13px] text-right chiffres hover:border-ligne focus:border-marine focus:bg-carte focus:outline-none", fort && "font-medium")} />;
}

function Entete({ titre, sous, action }: { titre: string; sous?: string; action?: React.ReactNode }) {
  return (
    <div className="flex items-start gap-3 mb-5">
      <div><h2 className="font-serif text-[19px] font-semibold">{titre}</h2>{sous && <p className="text-sm text-gris mt-0.5">{sous}</p>}</div>
      <div className="ml-auto">{action}</div>
    </div>
  );
}

function Ligne({ label, children }: { label: string; children: React.ReactNode }) {
  return <div className="flex flex-wrap items-center gap-x-6 gap-y-2"><span className="w-40 text-[13px] font-medium text-encre-2">{label}</span>{children}</div>;
}

function VoirPiece({ onClick, libelle = "Voir la pièce" }: { onClick: () => void; libelle?: string }) {
  return <Bouton variante="secondaire" taille="sm" onClick={onClick}><Eye className="size-3.5" /> {libelle}</Bouton>;
}

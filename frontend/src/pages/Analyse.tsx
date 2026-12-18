import { ChevronDown, Download, ExternalLink, Eye, FileSignature, MessageSquare, Printer } from "lucide-react";
import { useMemo, useState } from "react";
import { api, DEMO, type Anomalie, type Decision, type DossierDetail, type Resultat, type TypeAnomalie } from "../api";
import { Alerte, Bouton, COULEURS_TYPES, cx, Legende } from "../components/ui";
import { eur, eurCourt, TYPES } from "../format";
import type { Ouvrir } from "./Dossier";
import { FenetreExport } from "../components/Demo";

const FOND: Record<TypeAnomalie, string> = { non_du: "bg-du-fond", non_justifie: "bg-justif-fond", ambigu: "bg-ambigu-fond" };
const ORDRE: TypeAnomalie[] = ["non_justifie", "non_du", "ambigu"];

/** Contestée : ni écartée ni prescrite (sert aux graphiques et aux totaux de groupe). */
const conteste = (a: Anomalie) => a.decision !== "ecartee" && !a.prescrit;
/** Part dans la lettre : comme l'export Word (non dû et non justifié gardés, « à trancher » seulement si retenu). */
const dansLettre = (a: Anomalie) => conteste(a) && (a.type !== "ambigu" || a.decision === "retenue");

interface Groupe { cle: string; titre: string; type: TypeAnomalie; lignes: Anomalie[] }
type Decider = (a: Anomalie, d: Decision, note?: string) => Promise<void>;

export default function Analyse({ d, onResultat, ouvrir }: { d: DossierDetail; onResultat: (r: Resultat) => void; ouvrir: Ouvrir }) {
  const r = d.resultat!;
  const locataire = d.donnees?.partie !== "bailleur";
  const decider: Decider = async (a, decision, note = a.note) => onResultat(await api.decider(d.id, a.cle, decision, note));

  const groupes = useMemo(() => {
    const m = new Map<string, Groupe>();
    for (const a of r.anomalies) {
      const cle = `${a.type}|${a.regle_id}|${a.titre}`;
      if (!m.has(cle)) m.set(cle, { cle, titre: a.titre, type: a.type, lignes: [] });
      m.get(cle)!.lignes.push(a);
    }
    const somme = (g: Groupe) => g.lignes.filter(conteste).reduce((s, a) => s + a.montant, 0);
    return [...m.values()].sort((a, b) => ORDRE.indexOf(a.type) - ORDRE.indexOf(b.type) || somme(b) - somme(a));
  }, [r]);

  const somme = (f: (a: Anomalie) => boolean) => r.anomalies.filter(f).reduce((s, a) => s + a.montant, 0);
  const reclame = somme(dansLettre);
  const ouverts = r.anomalies.filter((a) => a.type === "ambigu" && a.decision === "a_examiner" && !a.prescrit);
  const aTrancher = ouverts.reduce((s, a) => s + a.montant, 0);
  const prescrit = somme((a) => a.prescrit);
  const faits = r.compte.retenue + r.compte.ecartee;

  const base = `/api/dossiers/${d.id}/export`;
  const [exp, setExp] = useState<"" | "rapport" | "lettre" | "imprimer">("");
  const Lien = ({ href, cle, children }: { href: string; cle: "rapport" | "lettre" | "imprimer"; children: React.ReactNode }) =>
    DEMO ? <span onClick={() => setExp(cle)}>{children}</span> : <a href={href} target={cle === "imprimer" ? "_blank" : undefined} rel="noreferrer">{children}</a>;

  return (
    <div className="space-y-6">
      <p className="text-[13px] text-gris">
        Immeuble en {r.situation.propriete} · {r.situation.perimetre} · bail {r.situation.pinel} la loi Pinel ({r.situation.pinel_origine})
      </p>
      {r.situation.manquant.length > 0 && (
        <Alerte ton="info">À préciser dans « Données lues » pour fiabiliser l'analyse : {r.situation.manquant.map((m) => m.replace(/ \(--\w+\)/, "")).join(" ; ")}.</Alerte>
      )}

      <p className="text-[17px] leading-relaxed max-w-3xl">
        {locataire ? "Vous pouvez réclamer " : "Risque de restitution au locataire : "}
        <b className="text-du chiffres">{eur(reclame)}</b>{locataire ? " au bailleur." : "."}
        {ouverts.length > 0 && <> {ouverts.length === 1 ? "Un point reste" : `${ouverts.length} points restent`} à trancher ({eur(aTrancher)}).</>}
        {locataire && " Cochez ce qui part dans la lettre."}
      </p>

      <div className="flex flex-wrap gap-5 items-start">
        <ParMotif groupes={groupes} />
        <ParAnnee d={d} />
      </div>

      {exp && (
        <FenetreExport titre={{ rapport: "Rapport Word", lettre: "Lettre au bailleur", imprimer: "Version imprimable" }[exp]} onFermer={() => setExp("")}>
          <p>Dans la version installée, ce bouton {exp === "imprimer" ? "ouvre le rapport prêt à imprimer ou à enregistrer en PDF" : "télécharge un fichier Word modifiable"}.</p>
          {exp === "lettre"
            ? <p>La lettre reprend les {eur(reclame)} cochés, avec leur fondement, la demande de remboursement et la demande de justificatifs (art. R. 145-36 C. com.).</p>
            : <p>Le rapport reprend la situation du dossier, les totaux et chaque point non écarté, avec son fondement et vos notes.</p>}
          <p className="text-gris text-[13px]">Les téléchargements ne sont pas possibles dans cette démo en ligne.</p>
        </FenetreExport>
      )}

      <div className="space-y-4">
        {groupes.map((g) => <BlocGroupe key={g.cle} g={g} decider={decider} ouvrir={ouvrir} />)}
        {groupes.length === 0 && <div className="rounded-2xl bg-ok-fond p-10 text-center">Aucune anomalie : les charges facturées sont conformes au bail.</div>}
      </div>

      <div className="rounded-2xl bg-foret text-[#f3efe7] px-5 py-4 flex flex-wrap items-center gap-3">
        <div className="mr-auto">
          <div>{locataire ? "Total réclamé dans la lettre" : "Total contestable"} : <b className="text-lg chiffres">{eur(reclame)}</b></div>
          <div className="text-[13px] text-[#f3efe7]/80">
            {faits} point{faits > 1 ? "s" : ""} décidé{faits > 1 ? "s" : ""} sur {r.anomalies.length} · sommes prescrites : {prescrit ? eur(prescrit) : "aucune"}
          </div>
        </div>
        <Lien href={`${base}/rapport.html`} cle="imprimer"><Bouton variante="fantome" taille="sm" className="!text-[#f3efe7] hover:!bg-foret-2"><Printer className="size-4" /> Imprimer</Bouton></Lien>
        <Lien href={`${base}/rapport.docx`} cle="rapport"><Bouton variante="secondaire" taille="sm"><Download className="size-4" /> Rapport Word</Bouton></Lien>
        {locataire && <Lien href={`${base}/lettre.docx`} cle="lettre"><Bouton taille="sm" className="!bg-or !text-foret hover:!bg-[#f6c9b6]"><FileSignature className="size-4" /> Lettre au bailleur</Bouton></Lien>}
      </div>
    </div>
  );
}

function ParMotif({ groupes }: { groupes: Groupe[] }) {
  const parts = groupes.map((g) => ({ g, m: g.lignes.filter(conteste).reduce((s, a) => s + a.montant, 0) })).filter((x) => x.m > 0);
  const t = parts.reduce((s, x) => s + x.m, 0);
  return (
    <section className="flex-[3_1_420px] min-w-0 rounded-2xl border border-ligne bg-carte p-5 space-y-4">
      <h2 className="font-serif text-[19px] font-semibold">D'où vient l'argent</h2>
      {t === 0 ? <p className="text-gris">Aucune somme contestée.</p> : (
        <div role="img" aria-label={parts.map((x) => `${x.g.titre} : ${Math.round(x.m)} €`).join(", ")} className="flex gap-1">
          {parts.map((x) => (
            <div key={x.g.cle} className="min-w-0 flex flex-col gap-1.5" style={{ width: `${(x.m / t) * 100}%` }}>
              <span className="h-[18px] rounded-[5px]" style={{ background: COULEURS_TYPES[x.g.type] }} />
              {x.m / t >= 0.1 && <>
                <span className="text-[13px] leading-[17px] text-encre-2 line-clamp-2">{x.g.titre}</span>
                <span className="font-semibold chiffres text-sm">{eurCourt(x.m)}</span>
              </>}
            </div>
          ))}
        </div>
      )}
      <Legende />
    </section>
  );
}

function ParAnnee({ d }: { d: DossierDetail }) {
  const r = d.resultat!;
  const annees = useMemo(() => {
    const fact = new Map<number, number>();
    for (const dec of d.donnees?.decomptes ?? []) fact.set(dec.annee, dec.postes.reduce((s, p) => s + (p.quote_part || 0), 0));
    const cont = new Map<number, Record<TypeAnomalie, number>>();
    for (const a of r.anomalies) {
      if (!a.annee || !conteste(a)) continue;
      const c = cont.get(a.annee) ?? { non_du: 0, non_justifie: 0, ambigu: 0 };
      c[a.type] += a.montant;
      cont.set(a.annee, c);
    }
    return [...new Set([...fact.keys(), ...cont.keys()])].sort().map((an) => {
      const c = cont.get(an) ?? { non_du: 0, non_justifie: 0, ambigu: 0 };
      const contest = c.non_du + c.non_justifie + c.ambigu;
      return { an, c, contest, total: Math.max(fact.get(an) ?? 0, contest) };
    });
  }, [d, r]);
  if (annees.length === 0) return null;
  const max = Math.max(1, ...annees.map((a) => a.total));
  const H = 150;
  return (
    <section className="flex-[2_1_300px] min-w-0 rounded-2xl border border-ligne bg-carte p-5 space-y-3.5">
      <h2 className="font-serif text-[19px] font-semibold">Année après année</h2>
      <div role="img" className="flex items-end gap-2.5"
        aria-label={annees.map((a) => `${a.an} : ${Math.round(a.contest)} € contestables sur ${Math.round(a.total)} € facturés`).join(". ")}>
        {annees.map((a) => (
          <div key={a.an} className="flex-1 min-w-0 flex flex-col items-center gap-1.5">
            <span className="text-sm font-semibold chiffres whitespace-nowrap">{eurCourt(a.contest)}</span>
            <div className="w-full max-w-12 flex flex-col justify-end" style={{ height: H }}>
              <div className="rounded-t-[8px] rounded-b-[3px] overflow-hidden flex flex-col">
                <div className="bg-[#e9e3d8]" style={{ height: ((a.total - a.contest) / max) * H }} />
                {(["ambigu", "non_justifie", "non_du"] as const).map((k) => a.c[k] > 0 &&
                  <div key={k} style={{ height: (a.c[k] / max) * H, background: COULEURS_TYPES[k] }} />)}
              </div>
            </div>
            <span className="font-mono text-[13px] text-gris">{a.an}</span>
          </div>
        ))}
      </div>
      <p className="text-[13px] text-gris">En beige, la part des charges facturées qui n'est pas contestée.</p>
    </section>
  );
}

function BlocGroupe({ g, decider, ouvrir }: { g: Groupe; decider: Decider; ouvrir: Ouvrir }) {
  const total = g.lignes.filter(conteste).reduce((s, a) => s + a.montant, 0);
  return (
    <section className="rounded-2xl border border-ligne bg-carte overflow-hidden">
      <header className={cx("flex flex-wrap items-center justify-between gap-2 px-5 py-3.5", FOND[g.type])}>
        <h3 className="font-serif text-[17px] font-semibold">{g.titre}</h3>
        <span className="flex items-center gap-4">
          <span className="inline-flex items-center gap-1.5 text-sm"><span className="size-2.5 rounded-[3px]" style={{ background: COULEURS_TYPES[g.type] }} />{TYPES[g.type].libelle}</span>
          <b className="chiffres">{eur(total)}</b>
        </span>
      </header>
      <ul>{g.lignes.map((a) => <Ligne key={a.cle} a={a} decider={decider} ouvrir={ouvrir} />)}</ul>
    </section>
  );
}

const DECALAGE = "sm:ml-[104px]";

function Ligne({ a, decider, ouvrir }: { a: Anomalie; decider: Decider; ouvrir: Ouvrir }) {
  const [ouvert, setOuvert] = useState(false);
  const [noteOuverte, setNoteOuverte] = useState(!!a.note);
  const [note, setNote] = useState(a.note);
  const [charge, setCharge] = useState(false);
  const coche = dansLettre(a);
  const basculer = async () => {
    setCharge(true);
    try { await decider(a, coche ? "ecartee" : "retenue", note); } finally { setCharge(false); }
  };
  const lien = a.liens[0];
  const barre = a.prescrit || a.decision === "ecartee";

  return (
    <li className={cx("border-t border-ligne px-5 py-3.5", a.decision === "ecartee" && "bg-papier")}>
      <div className="grid grid-cols-[24px_48px_minmax(0,1fr)_auto] sm:grid-cols-[24px_56px_minmax(0,1fr)_auto_120px] gap-x-4 gap-y-1 items-center">
        <input type="checkbox" checked={coche} disabled={charge || a.prescrit} onChange={basculer}
          aria-label={`Réclamer : ${a.poste ?? a.titre}${a.annee ? `, ${a.annee}` : ""}`}
          className="size-[18px] accent-marine cursor-pointer disabled:cursor-not-allowed" />
        <span className="font-mono text-[13px] text-gris">{a.annee ?? "—"}</span>
        <button onClick={() => setOuvert(!ouvert)} aria-expanded={ouvert} className="text-left min-w-0 cursor-pointer group">
          <span className={cx(barre && "text-gris line-through")}>{a.poste ?? a.titre}</span>
          {a.prescrit && <span className="ml-2 text-[13px] text-gris">prescrit</span>}
          {a.decision === "ecartee" && <span className="ml-2 text-[13px] text-gris">écarté</span>}
          {a.type === "ambigu" && a.decision === "a_examiner" && <span className="ml-2 text-[13px] text-ambigu">à trancher</span>}
          <ChevronDown className={cx("inline size-4 ml-1 text-gris transition group-hover:text-encre", ouvert && "rotate-180")} aria-hidden />
        </button>
        <span className="hidden sm:block font-mono text-[13px] whitespace-nowrap">
          {lien ? <a href={lien.url} target="_blank" rel="noreferrer" className="text-marine hover:underline">{lien.libelle}</a> : <span className="text-gris">contrôle de cohérence</span>}
        </span>
        <span className={cx("text-right chiffres whitespace-nowrap", barre && "text-gris line-through")}>{a.montant > 0 ? eur(a.montant) : "—"}</span>
      </div>

      {ouvert && (
        <div className={cx("mt-3 space-y-2.5", DECALAGE)}>
          <p className="text-encre-2 leading-relaxed">{a.explication}</p>
          <p className="text-[13px] text-gris leading-relaxed">{a.fondement}</p>
          <div className="flex flex-wrap gap-2">
            {a.liens.map((l) => (
              <a key={l.url} href={l.url} target="_blank" rel="noreferrer"
                className="inline-flex items-center gap-1 rounded-[8px] border border-ligne bg-carte px-2.5 py-1 text-[13px] text-encre-2 hover:border-marine hover:text-marine">
                {l.libelle} <ExternalLink className="size-3" aria-hidden />
              </a>
            ))}
            {a.source?.document && (
              <button onClick={() => ouvrir(a.source!.document, a.source!.page)}
                className="inline-flex items-center gap-1.5 rounded-[8px] border border-ligne bg-carte px-2.5 py-1 text-[13px] text-encre-2 hover:border-marine hover:text-marine cursor-pointer">
                <Eye className="size-3.5" aria-hidden /> {a.source.document}{a.source.page ? `, p. ${a.source.page}` : ""}
              </button>
            )}
          </div>
          {a.statut_regle !== "valide" && <p className="text-[13px] text-gris">Règle en cours de validation juridique.</p>}
          {a.decision !== "a_examiner" && (
            <button onClick={() => decider(a, "a_examiner", note)} className="text-[13px] text-encre-2 underline cursor-pointer">Remettre à examiner</button>
          )}
        </div>
      )}

      {noteOuverte ? (
        <textarea value={note} onChange={(e) => setNote(e.target.value)} onBlur={() => note !== a.note && decider(a, a.decision, note)}
          aria-label="Note interne" placeholder="Note interne, reprise dans le rapport Word" rows={2}
          className={cx("mt-2.5 w-full sm:w-[calc(100%-104px)] rounded-[10px] bg-du-fond px-3 py-2 text-sm focus:outline-2 focus:outline-marine", DECALAGE)} />
      ) : (
        <button onClick={() => setNoteOuverte(true)} className={cx("mt-1 inline-flex items-center gap-1.5 text-[13px] text-gris hover:text-encre cursor-pointer", DECALAGE)}>
          <MessageSquare className="size-3.5" aria-hidden /> Ajouter une note
        </button>
      )}
    </li>
  );
}

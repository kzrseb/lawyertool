import { BookOpen, Check, ChevronDown, Download, ExternalLink, Eye, FileSignature, MessageSquare, Printer, RotateCcw, X } from "lucide-react";
import { useMemo, useState } from "react";
import { api, DEMO, type Anomalie, type Decision, type DossierDetail, type Resultat, type TypeAnomalie } from "../api";
import { Alerte, Bouton, Carte, cx, Pastille, Segment } from "../components/ui";
import { eur, TYPES } from "../format";
import { useLibelleCategorie } from "../session";
import type { Ouvrir } from "./Dossier";
import { FenetreExport } from "../components/Demo";

type FiltreType = "tous" | TypeAnomalie;
type FiltreDecision = "toutes" | Decision;

export default function Analyse({ d, onResultat, ouvrir }: { d: DossierDetail; onResultat: (r: Resultat) => void; ouvrir: Ouvrir }) {
  const r = d.resultat!;
  const [ft, setFt] = useState<FiltreType>("tous");
  const [fd, setFd] = useState<FiltreDecision>("toutes");
  const locataire = d.donnees?.partie !== "bailleur";

  const liste = useMemo(() => r.anomalies.filter((a) =>
    (ft === "tous" || a.type === ft) && (fd === "toutes" || a.decision === fd)), [r, ft, fd]);

  const decider = async (a: Anomalie, decision: Decision, note = a.note) => onResultat(await api.decider(d.id, a.cle, decision, note));
  const total = r.anomalies.length;
  const faits = r.compte.retenue + r.compte.ecartee;
  const base = `/api/dossiers/${d.id}/export`;
  const [exp, setExp] = useState<"" | "rapport" | "lettre" | "imprimer">("");
  const Lien = ({ href, cle, children }: { href: string; cle: "rapport" | "lettre" | "imprimer"; children: React.ReactNode }) =>
    DEMO ? <span onClick={() => setExp(cle)}>{children}</span> : <a href={href} target={cle === "imprimer" ? "_blank" : undefined} rel="noreferrer">{children}</a>;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center gap-x-5 gap-y-2 text-sm text-encre-2">
        <span>Immeuble en <b className="font-medium">{r.situation.propriete}</b></span>
        <span className="text-ligne">|</span>
        <span>{r.situation.perimetre}</span>
        <span className="text-ligne">|</span>
        <span>Bail <b className="font-medium">{r.situation.pinel}</b> la loi Pinel <span className="text-gris">({r.situation.pinel_origine})</span></span>
      </div>
      {r.situation.manquant.length > 0 && (
        <Alerte ton="attention">À préciser dans l'onglet « Données lues » pour fiabiliser l'analyse : {r.situation.manquant.map((m) => m.replace(/ \(--\w+\)/, "")).join(" ; ")}.</Alerte>
      )}

      <div className="grid sm:grid-cols-3 gap-4">
        {(Object.keys(TYPES) as TypeAnomalie[]).map((t) => (
          <button key={t} onClick={() => setFt(ft === t ? "tous" : t)}
            className={cx("text-left rounded-xl border bg-carte p-5 transition cursor-pointer relative overflow-hidden",
              ft === t ? "border-encre/40 ring-1 ring-encre/20" : "border-ligne hover:border-gris/40")}>
            <span className={cx("absolute inset-y-0 left-0 w-1", TYPES[t].barre)} />
            <div className="text-xs text-gris">{TYPES[t].libelle} · {t === "non_du" && !locataire ? "risque de restitution" : TYPES[t].aide}</div>
            <div className={cx("font-serif text-[30px] chiffres mt-1", TYPES[t].couleur)}>{eur(r.totaux[t])}</div>
            <div className="text-xs text-gris mt-1">
              {r.anomalies.filter((a) => a.type === t).length} point(s) · retenus {eur(r.totaux_retenus[t])}
            </div>
          </button>
        ))}
      </div>

      <Carte className="px-5 py-4 flex flex-wrap items-center gap-5">
        <div className="flex-1 min-w-60">
          <div className="flex justify-between text-sm mb-1.5">
            <span className="font-medium">Revue des points</span>
            <span className="text-gris chiffres">{faits} / {total} traités</span>
          </div>
          <div className="h-2 rounded-full bg-ligne-2 overflow-hidden flex">
            <div className="bg-ok h-full transition-all" style={{ width: `${(r.compte.retenue / total) * 100}%` }} />
            <div className="bg-gris/40 h-full transition-all" style={{ width: `${(r.compte.ecartee / total) * 100}%` }} />
          </div>
          <div className="flex gap-4 text-xs text-gris mt-1.5">
            <span className="flex items-center gap-1.5"><span className="size-2 rounded-full bg-ok" />{r.compte.retenue} retenu(s)</span>
            <span className="flex items-center gap-1.5"><span className="size-2 rounded-full bg-gris/40" />{r.compte.ecartee} écarté(s)</span>
            <span>{r.compte.a_examiner} à examiner</span>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <Lien href={`${base}/rapport.docx`} cle="rapport"><Bouton variante="secondaire" taille="sm"><Download className="size-3.5" /> Rapport Word</Bouton></Lien>
          {locataire && <Lien href={`${base}/lettre.docx`} cle="lettre"><Bouton variante="secondaire" taille="sm"><FileSignature className="size-3.5" /> Lettre au bailleur</Bouton></Lien>}
          <Lien href={`${base}/rapport.html`} cle="imprimer"><Bouton variante="secondaire" taille="sm"><Printer className="size-3.5" /> Imprimer</Bouton></Lien>
        </div>
      </Carte>

      <div className="flex flex-wrap items-center gap-3">
        <Segment taille="sm" valeur={ft} onChange={setFt} options={[{ v: "tous", l: `Tous (${total})` },
          ...(Object.keys(TYPES) as TypeAnomalie[]).map((t) => ({ v: t, l: TYPES[t].libelle }))]} />
        <Segment taille="sm" valeur={fd} onChange={setFd} options={[{ v: "toutes", l: "Toutes décisions" }, { v: "a_examiner", l: "À examiner" }, { v: "retenue", l: "Retenues" }, { v: "ecartee", l: "Écartées" }]} />
      </div>

      {exp && (
        <FenetreExport titre={{ rapport: "Rapport Word", lettre: "Lettre au bailleur", imprimer: "Version imprimable" }[exp]} onFermer={() => setExp("")}>
          <p>Dans la version installée, ce bouton {exp === "imprimer" ? "ouvre le rapport prêt à imprimer ou à enregistrer en PDF" : "télécharge un fichier Word modifiable"}.</p>
          {exp === "lettre"
            ? <p>La lettre reprend les charges non dues et non justifiées encore retenues ({eur(r.totaux.non_du)} non dus ici), avec leur fondement, la demande de remboursement et la demande de justificatifs (art. R. 145-36 C. com.).</p>
            : <p>Le rapport reprend la situation du dossier, les trois totaux et chaque point non écarté, avec son fondement et vos notes.</p>}
          <p className="text-gris text-xs">Les téléchargements ne sont pas possibles dans cette démo en ligne.</p>
        </FenetreExport>
      )}

      <div className="space-y-3">
        {liste.map((a) => <CarteAnomalie key={a.cle} a={a} decider={decider} ouvrir={ouvrir} />)}
        {liste.length === 0 && <Carte className="p-10 text-center text-sm text-gris">Aucun point pour ce filtre.</Carte>}
      </div>
    </div>
  );
}

function CarteAnomalie({ a, decider, ouvrir }: { a: Anomalie; decider: (a: Anomalie, d: Decision, note?: string) => Promise<void>; ouvrir: Ouvrir }) {
  const [ouvert, setOuvert] = useState(false);
  const [noteOuverte, setNoteOuverte] = useState(!!a.note);
  const [note, setNote] = useState(a.note);
  const [charge, setCharge] = useState(false);
  const libelleCat = useLibelleCategorie();
  const t = TYPES[a.type];
  const act = async (dec: Decision) => { setCharge(true); try { await decider(a, a.decision === dec ? "a_examiner" : dec, note); } finally { setCharge(false); } };

  return (
    <Carte className={cx("relative overflow-hidden transition", a.decision === "ecartee" && "opacity-55", a.decision === "retenue" && "ring-1 ring-ok/40")}>
      <span className={cx("absolute inset-y-0 left-0 w-1", t.barre)} />
      <div className="pl-6 pr-5 py-4">
        <div className="flex items-start gap-4">
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <Pastille className={cx(t.fond, t.couleur)}>{t.libelle}</Pastille>
              {a.annee && <span className="text-xs text-gris">Exercice {a.annee}</span>}
              <span className="text-xs text-gris/70">règle {a.regle_id}</span>
              {a.prescrit && <Pastille className="bg-ligne-2 text-gris">prescrit</Pastille>}
              {a.decision === "retenue" && <Pastille className="bg-ok-fond text-ok"><Check className="size-3" />retenu</Pastille>}
              {a.decision === "ecartee" && <Pastille className="bg-ligne-2 text-gris">écarté</Pastille>}
            </div>
            <h3 className="font-medium mt-1.5 leading-snug">
              {a.titre}
              {a.poste && <span className="text-encre-2 font-normal"> — {a.poste}</span>}
            </h3>
            {a.categorie && a.categorie !== "inconnue" && <div className="text-xs text-gris mt-0.5">{libelleCat(a.categorie)}</div>}
          </div>
          {a.montant > 0 && <div className={cx("font-serif text-xl chiffres whitespace-nowrap", t.couleur, a.prescrit && "line-through opacity-60")}>{eur(a.montant)}</div>}
        </div>

        <p className="text-sm text-encre-2 mt-2.5 leading-relaxed">{a.explication}</p>

        <div className="mt-3 flex flex-wrap items-center gap-2">
          <button onClick={() => setOuvert(!ouvert)} className="inline-flex items-center gap-1.5 text-[13px] text-marine hover:underline cursor-pointer">
            <BookOpen className="size-3.5" /> Fondement <ChevronDown className={cx("size-3.5 transition", ouvert && "rotate-180")} />
          </button>
          {a.source?.document && (
            <button onClick={() => ouvrir(a.source!.document, a.source!.page)} className="inline-flex items-center gap-1.5 text-[13px] text-marine hover:underline cursor-pointer ml-3">
              <Eye className="size-3.5" /> {a.source.document}{a.source.page ? `, p. ${a.source.page}` : ""}
            </button>
          )}
        </div>
        {ouvert && (
          <div className="mt-3 rounded-lg bg-papier border border-ligne-2 px-4 py-3">
            <p className="text-[13px] text-encre-2 leading-relaxed">{a.fondement}</p>
            {a.liens.length > 0 && (
              <div className="flex flex-wrap gap-1.5 mt-2.5">
                {a.liens.map((l) => (
                  <a key={l.url} href={l.url} target="_blank" rel="noreferrer"
                    className="inline-flex items-center gap-1 rounded-md border border-ligne bg-carte px-2 py-1 text-xs text-encre-2 hover:border-marine hover:text-marine">
                    {l.libelle} <ExternalLink className="size-3" />
                  </a>
                ))}
              </div>
            )}
            {a.statut_regle !== "valide" && <p className="text-[11.5px] text-gris mt-2">Règle en cours de validation juridique.</p>}
          </div>
        )}

        {noteOuverte && (
          <textarea value={note} onChange={(e) => setNote(e.target.value)} onBlur={() => note !== a.note && decider(a, a.decision, note)}
            placeholder="Note interne (reprise dans le rapport Word)…" rows={2}
            className="mt-3 w-full rounded-lg border border-ligne bg-carte px-3 py-2 text-sm focus:outline-none focus:border-marine focus:ring-3 focus:ring-marine/10" />
        )}

        <div className="mt-3.5 pt-3 border-t border-ligne-2 flex flex-wrap items-center gap-2">
          <Bouton taille="sm" variante={a.decision === "retenue" ? "principal" : "secondaire"} disabled={charge} onClick={() => act("retenue")}
            className={a.decision === "retenue" ? "!bg-ok hover:!bg-ok/90" : ""}><Check className="size-3.5" /> Retenir</Bouton>
          <Bouton taille="sm" variante="secondaire" disabled={charge} onClick={() => act("ecartee")}
            className={a.decision === "ecartee" ? "!bg-ligne-2" : ""}><X className="size-3.5" /> Écarter</Bouton>
          {a.decision !== "a_examiner" && <Bouton taille="sm" variante="fantome" disabled={charge} onClick={() => decider(a, "a_examiner", note)}><RotateCcw className="size-3.5" /> Annuler</Bouton>}
          {!noteOuverte && <Bouton taille="sm" variante="fantome" onClick={() => setNoteOuverte(true)} className="ml-auto"><MessageSquare className="size-3.5" /> Ajouter une note</Bouton>}
        </div>
      </div>
    </Carte>
  );
}

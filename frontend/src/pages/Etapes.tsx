import { ChevronDown, Download, Eye, FileText } from "lucide-react";
import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, DEMO, type Anomalie, type Decision, type DossierDetail, type Resultat } from "../api";
import { FenetreExport } from "../components/Demo";
import { EnteteEtape } from "../components/Etape";
import { cx } from "../components/ui";
import { eur } from "../format";
import { actif, dansLettre, motifs, simple, type Motif } from "../parcours";
import type { Ouvrir } from "./Dossier";

interface Props { d: DossierDetail; onResultat: (r: Resultat) => void; ouvrir: Ouvrir }

/** Enregistre les choix : chaque ligne d'un motif coché est retenue, sinon écartée. */
async function enregistrer(d: DossierDetail, groupes: Motif[], coche: Record<string, boolean>): Promise<Resultat | null> {
  let r: Resultat | null = null;
  for (const g of groupes)
    for (const a of g.lignes) {
      const voulu: Decision = coche[g.cle] ? "retenue" : "ecartee";
      if (a.decision !== voulu) r = await api.decider(d.id, a.cle, voulu, a.note);
    }
  return r;
}

const fond = { non_du: "bg-du", non_justifie: "bg-justif-vif", ambigu: "bg-ambigu-vif" } as const;

function useChoix(groupes: Motif[], parDefaut: (g: Motif) => boolean) {
  const [coche, setCoche] = useState<Record<string, boolean>>(() =>
    Object.fromEntries(groupes.map((g) => [g.cle, parDefaut(g)])));
  return [coche, (cle: string) => setCoche((c) => ({ ...c, [cle]: !c[cle] }))] as const;
}

const somme = (groupes: Motif[], coche: Record<string, boolean>) =>
  groupes.filter((g) => coche[g.cle]).reduce((s, g) => s + g.total, 0);

// ------------------------------------------------------------------ Étape 2

export function Verifier({ d, onResultat, ouvrir }: Props) {
  const nav = useNavigate();
  const r = d.resultat!;
  const groupes = useMemo(() => motifs(r.anomalies.filter((a) => actif(a) && a.type !== "ambigu")), [r]);
  const [coche, basculer] = useChoix(groupes, (g) => g.lignes.some((a) => a.decision !== "ecartee"));
  const [charge, setCharge] = useState(false);
  const aDecider = r.anomalies.some((a) => actif(a) && a.type === "ambigu");
  const locataire = d.donnees?.partie !== "bailleur";

  async function suite() {
    setCharge(true);
    const n = await enregistrer(d, groupes, coche);
    if (n) onResultat(n);
    nav(`/dossiers/${d.id}/${aDecider ? "decider" : "lettre"}`);
  }

  return (
    <>
      <EnteteEtape num={2} nom={d.reference}
        titre={groupes.length ? `On a trouvé ${eur(somme(groupes, coche))}` : "Rien d'anormal"}
        sous={groupes.length ? (locataire ? "que vous pouvez réclamer. Décochez ce qui vous semble faux." : "que le locataire pourrait vous réclamer. Décochez ce qui vous semble faux.")
          : "Aucune charge clairement contestable."}
        suite={{ libelle: "Valider", onClick: suite, charge }} />
      <div className="space-y-3">
        {groupes.map((g) => <Carte key={g.cle} g={g} coche={coche[g.cle]} onBascule={() => basculer(g.cle)} ouvrir={ouvrir} />)}
      </div>
      <ASavoir r={r} />
      <CorrigerLien d={d} />
    </>
  );
}

// ------------------------------------------------------------------ Étape 3

export function Decider({ d, onResultat, ouvrir }: Props) {
  const nav = useNavigate();
  const r = d.resultat!;
  const groupes = useMemo(() => motifs(r.anomalies.filter((a) => actif(a) && a.type === "ambigu")), [r]);
  const [coche, basculer] = useChoix(groupes, (g) => g.lignes.some((a) => a.decision === "retenue"));
  const [charge, setCharge] = useState(false);
  const base = r.anomalies.filter((a) => dansLettre(a) && a.type !== "ambigu").reduce((s, a) => s + a.montant, 0);

  async function suite() {
    setCharge(true);
    const n = await enregistrer(d, groupes, coche);
    if (n) onResultat(n);
    nav(`/dossiers/${d.id}/lettre`);
  }

  return (
    <>
      <EnteteEtape num={3} nom={d.reference} titre="À vous de décider"
        sous={<>{groupes.length > 1 ? `Ces ${groupes.length} points sont discutables.` : "Ce point est discutable."} Cochez ce que vous voulez contester.</>}
        retour={{ onClick: () => nav(`/dossiers/${d.id}/verifier`) }}
        suite={{ libelle: "Voir la lettre", onClick: suite, charge }} />
      <div className="space-y-3">
        {groupes.map((g) => <Carte key={g.cle} g={g} coche={coche[g.cle]} onBascule={() => basculer(g.cle)} ouvrir={ouvrir} question />)}
      </div>
      <p className="mt-6 text-[17px]">Avec vos choix : <b className="text-du chiffres">{eur(base + somme(groupes, coche))}</b> à réclamer.</p>
    </>
  );
}

// ------------------------------------------------------------------ Étape 4

export function Lettre({ d }: Props) {
  const nav = useNavigate();
  const r = d.resultat!;
  const locataire = d.donnees?.partie !== "bailleur";
  const lettre = r.anomalies.filter(dansLettre);
  const groupes = motifs(lettre);
  const total = groupes.reduce((s, g) => s + g.total, 0);
  const aDecider = r.anomalies.some((a) => actif(a) && a.type === "ambigu");
  const [demo, setDemo] = useState<"" | "lettre" | "rapport">("");
  const base = `/api/dossiers/${d.id}/export`;
  const telecharger = (f: "lettre" | "rapport") => DEMO ? setDemo(f) : (window.location.href = `${base}/${f}.docx`);

  return (
    <>
      <EnteteEtape num={4} nom={d.reference}
        titre={locataire ? (total ? "Votre lettre est prête" : "Rien à réclamer") : "Votre rapport est prêt"}
        sous={locataire && total ? <>Vous réclamez <b className="text-du chiffres">{eur(total)}</b> au propriétaire.</> : undefined}
        retour={{ onClick: () => nav(`/dossiers/${d.id}/${aDecider ? "decider" : "verifier"}`) }}
        suite={locataire && total
          ? { libelle: "Télécharger la lettre", onClick: () => telecharger("lettre"), icone: <Download className="size-4" /> }
          : { libelle: "Télécharger le rapport", onClick: () => telecharger("rapport"), icone: <Download className="size-4" /> }} />

      {locataire && total > 0 && (
        <article className="bg-white border border-ligne rounded-2xl shadow-[0_1px_0_#e7e1d6] px-8 md:px-14 py-12 max-w-[760px] text-[15px] leading-relaxed">
          <p className="text-gris text-[13px] mb-6">Aperçu · le fichier Word reprend aussi les références juridiques</p>
          <p className="font-semibold">Objet : contestation des charges locatives · {d.reference}</p>
          <p className="mt-5">Madame, Monsieur,</p>
          <p className="mt-3">Après examen du bail et des décomptes de charges, nous contestons les sommes suivantes :</p>
          <ul className="mt-4 space-y-2">
            {groupes.map((g) => (
              <li key={g.cle} className="flex gap-3">
                <span className={cx("mt-2 size-2 rounded-full shrink-0", fond[g.type])} />
                <span className="flex-1">{simple(g.lignes[0]).titre}{g.annees.length > 0 && <span className="text-gris"> ({g.annees.join(", ")})</span>}</span>
                <span className="chiffres font-semibold whitespace-nowrap">{eur(g.total)}</span>
              </li>
            ))}
          </ul>
          <p className="mt-4 flex border-t border-ligne pt-3 font-semibold"><span className="flex-1">Total</span><span className="chiffres">{eur(total)}</span></p>
          <p className="mt-5">Nous vous demandons de rembourser ces sommes sous trente jours et de nous adresser les justificatifs des charges facturées.</p>
          <p className="mt-3">Veuillez agréer, Madame, Monsieur, nos salutations distinguées.</p>
        </article>
      )}
      <button onClick={() => telecharger("rapport")} className="mt-5 inline-flex items-center gap-1.5 text-[15px] text-encre-2 underline underline-offset-4 hover:text-encre cursor-pointer">
        <FileText className="size-4" /> Rapport détaillé (Word)
      </button>

      {demo && (
        <FenetreExport titre={demo === "lettre" ? "Lettre au propriétaire" : "Rapport détaillé"} onFermer={() => setDemo("")}>
          <p>Dans la version en ligne, ce bouton télécharge un fichier Word modifiable{demo === "lettre" ? " : la lettre ci-dessus, avec les articles de loi et la jurisprudence." : " : chaque point, son explication et son fondement juridique."}</p>
          <p className="text-gris text-[13px]">Pas de téléchargement dans cette démo.</p>
        </FenetreExport>
      )}
    </>
  );
}

// ------------------------------------------------------------------ éléments communs

function Carte({ g, coche, onBascule, ouvrir, question }: { g: Motif; coche: boolean; onBascule: () => void; ouvrir: Ouvrir; question?: boolean }) {
  const [ouvert, setOuvert] = useState(false);
  const s = simple(g.lignes[0]);
  return (
    <div className={cx("bg-carte border rounded-2xl transition", question ? (coche ? "border-marine ring-1 ring-marine" : "border-ligne") : (coche ? "border-ligne" : "border-ligne opacity-60"))}>
      <div className="flex items-start gap-4 px-5 py-4">
        <label className="flex flex-1 items-start gap-4 cursor-pointer min-w-0">
          <input type="checkbox" checked={coche} onChange={onBascule} className="mt-1 size-[22px] accent-marine cursor-pointer shrink-0" />
          <span className="min-w-0">
            <span className="flex items-center gap-2">
              <span className={cx("size-2.5 rounded-full shrink-0", fond[g.type])} />
              <span className="font-semibold text-[17px]">{question && s.question ? s.question : s.titre}</span>
            </span>
            <span className="block text-encre-2 mt-0.5">{question && s.question ? s.titre + " : " + s.phrase.charAt(0).toLowerCase() + s.phrase.slice(1) : s.phrase}</span>
            {g.annees.length > 0 && <span className="block text-[13px] text-gris mt-1 font-mono">{g.annees.join(" · ")}</span>}
          </span>
        </label>
        <div className="text-right">
          <div className={cx("font-semibold chiffres text-[17px]", !coche && !question && "line-through")}>{eur(g.total)}</div>
          <button onClick={() => setOuvert(!ouvert)} aria-expanded={ouvert}
            className="mt-1 inline-flex items-center gap-1 text-[13px] text-gris hover:text-encre cursor-pointer">
            Détails <ChevronDown className={cx("size-3.5 transition", ouvert && "rotate-180")} />
          </button>
        </div>
      </div>
      {ouvert && <Details lignes={g.lignes} ouvrir={ouvrir} />}
    </div>
  );
}

function Details({ lignes, ouvrir }: { lignes: Anomalie[]; ouvrir: Ouvrir }) {
  return (
    <div className="border-t border-ligne-2 px-5 py-4 pl-[60px] space-y-3 text-[14px]">
      <ul className="space-y-1">
        {lignes.map((a) => (
          <li key={a.cle} className="flex items-center gap-3">
            <span className="font-mono text-[13px] text-gris w-10">{a.annee ?? ""}</span>
            <span className="flex-1 truncate">{a.poste ?? simple(a).titre}</span>
            {a.source && <button onClick={() => ouvrir(a.source!.document, a.source!.page)} title="Voir dans la pièce"
              className="p-1 rounded text-gris hover:text-marine cursor-pointer"><Eye className="size-3.5" /></button>}
            <span className="chiffres w-24 text-right">{eur(a.montant)}</span>
          </li>
        ))}
      </ul>
      <p className="text-[13px] text-gris leading-relaxed">{lignes[0].fondement}</p>
    </div>
  );
}

function ASavoir({ r }: { r: Resultat }) {
  const infos = [...new Set(r.anomalies.filter((a) => !actif(a) && !a.prescrit).map((a) => a.regle_id))];
  const prescrit = r.anomalies.filter((a) => a.prescrit).reduce((s, a) => s + a.montant, 0);
  if (!infos.length && !prescrit) return null;
  return (
    <div className="mt-6 rounded-2xl bg-papier-2 px-5 py-4 text-[14px] text-encre-2 space-y-1">
      <div className="font-semibold text-encre">À savoir</div>
      {infos.map((id) => { const s = simple(r.anomalies.find((a) => a.regle_id === id)!); return <p key={id}>{s.titre} : {s.phrase.charAt(0).toLowerCase() + s.phrase.slice(1)}</p>; })}
      {prescrit > 0 && <p>{eur(prescrit)} datent de plus de 5 ans : ils ne sont pas comptés.</p>}
    </div>
  );
}

function CorrigerLien({ d }: { d: DossierDetail }) {
  const nav = useNavigate();
  return (
    <p className="mt-6 text-[14px] text-gris">
      Un montant vous paraît mal lu ?{" "}
      <button onClick={() => nav(`/dossiers/${d.id}/donnees`)} className="underline underline-offset-4 hover:text-encre cursor-pointer">Corriger les informations lues</button>
    </p>
  );
}


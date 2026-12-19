import { FileText, Loader2, PanelRightClose } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { Navigate, Route, Routes, useNavigate, useParams } from "react-router-dom";
import { api, DEMO, demander, ErreurApi, type DossierDetail } from "../api";
import { TexteDocument } from "../components/Demo";
import { EnteteEtape } from "../components/Etape";
import { Alerte, Bouton, Chargement, Champ, cx, Saisie } from "../components/ui";
import { avancement, etapeDossier } from "../parcours";
import Donnees from "./Donnees";
import { Decider, Lettre, Verifier } from "./Etapes";

export interface Ouvrir { (nom: string, page?: number | null): void }

const DATE_VIDE = "1900-01-01";

export default function DossierPage() {
  const { id } = useParams<{ id: string }>();
  const nav = useNavigate();
  const [d, setD] = useState<DossierDetail | null>(null);
  const [introuvable, setIntrouvable] = useState(false);
  const [piece, setPiece] = useState<{ nom: string; page?: number | null } | null>(null);

  const charger = useCallback(() => api.dossier(id!).then(setD).catch(() => setIntrouvable(true)), [id]);
  useEffect(() => { charger(); }, [charger]);
  useEffect(() => {
    if (d?.statut !== "extraction") return;
    const t = setInterval(charger, 1500);
    return () => clearInterval(t);
  }, [d?.statut, charger]);

  if (introuvable) return <Navigate to="/" replace />;
  if (!d) return <Chargement />;

  const ouvrir: Ouvrir = (nom, page) => setPiece({ nom, page });
  const supprimer = async () => {
    if (!demander(`Supprimer le dossier « ${d.reference} » et ses pièces ?`)) return;
    await api.supprimer(d.id);
    nav("/");
  };
  const props = { d, ouvrir, onResultat: (r: NonNullable<DossierDetail["resultat"]>) => setD({ ...d, resultat: r }) };

  let contenu: React.ReactNode;
  if (d.statut === "extraction") contenu = <Lecture />;
  else if (!d.resultat) contenu = <Preparer d={d} onPret={setD} />;
  else {
    const e = etapeDossier({ id: d.id, statut: d.statut, ...avancement(d.resultat) });
    contenu = (
      <Routes>
        <Route path="verifier" element={<Verifier {...props} />} />
        <Route path="decider" element={<Decider {...props} />} />
        <Route path="lettre" element={<Lettre {...props} />} />
        <Route path="donnees" element={<>
          <EnteteEtape num={2} nom={d.reference} titre="Corriger les informations lues"
            sous="Modifiez ce qui a été mal lu, puis relancez l'analyse."
            retour={{ onClick: () => nav(`/dossiers/${d.id}/verifier`) }} />
          <Donnees d={d} onMaj={setD} ouvrir={ouvrir} />
        </>} />
        <Route path="*" element={<Navigate to={e.chemin} replace />} />
      </Routes>
    );
  }

  return (
    <div className="pb-10">
      <div className={cx("grid gap-6 items-start", piece && "xl:grid-cols-[minmax(0,1fr)_minmax(0,0.85fr)]")}>
        <div className="min-w-0">{contenu}</div>
        {piece && (
          <aside className="xl:sticky xl:top-20 mt-8 h-[calc(100vh-7rem)] flex flex-col rounded-2xl border border-ligne bg-carte overflow-hidden">
            <div className="flex items-center gap-2 px-3 h-11 border-b border-ligne text-sm">
              <FileText className="size-4 text-gris" />
              <span className="font-medium truncate">{piece.nom}</span>
              {piece.page && <span className="text-gris text-xs">page {piece.page}</span>}
              <button onClick={() => setPiece(null)} className="ml-auto p-1.5 rounded-md text-gris hover:bg-ligne-2 cursor-pointer" title="Fermer"><PanelRightClose className="size-4" /></button>
            </div>
            {DEMO ? <TexteDocument dossier={d.id} nom={piece.nom} page={piece.page} /> : <iframe key={piece.nom + piece.page} title={piece.nom} src={api.urlDocument(d.id, piece.nom, piece.page)} className="flex-1 w-full bg-ligne-2" />}
          </aside>
        )}
      </div>
      <button onClick={supprimer} className="mt-10 text-[13px] text-gris hover:text-erreur underline underline-offset-4 cursor-pointer">Supprimer ce dossier</button>
    </div>
  );
}

function Lecture() {
  return (
    <div className="py-24 text-center">
      <Loader2 className="size-10 animate-spin text-marine mx-auto" />
      <h1 className="font-serif text-[28px] font-bold mt-6">On lit vos documents</h1>
      <p className="text-encre-2 text-[17px] mt-2">Ça prend en général moins d'une minute. Vous pouvez rester sur cette page.</p>
    </div>
  );
}

/** Après la lecture : demande la seule info indispensable si elle manque, puis lance l'analyse tout seul. */
function Preparer({ d, onPret }: { d: DossierDetail; onPret: (d: DossierDetail) => void }) {
  const manque = !d.donnees || !d.donnees.bail.date_signature || d.donnees.bail.date_signature === DATE_VIDE;
  const [date, setDate] = useState("");
  const [erreur, setErreur] = useState(d.statut === "erreur" ? (d.erreur || "Les documents n'ont pas pu être lus.") : "");
  const [charge, setCharge] = useState(false);
  const lance = useRef(false);

  const analyser = useCallback(async (dateSignature?: string) => {
    setCharge(true); setErreur("");
    try {
      if (dateSignature && d.donnees) {
        const donnees = structuredClone(d.donnees);
        donnees.bail.date_signature = dateSignature;
        await api.maj(d.id, { donnees });
      }
      onPret(await api.analyser(d.id));
    } catch (x) {
      setErreur(x instanceof ErreurApi ? x.message : "L'analyse a échoué.");
      setCharge(false);
    }
  }, [d, onPret]);

  useEffect(() => {
    if (!manque && d.statut !== "erreur" && !lance.current) { lance.current = true; analyser(); }
  }, [manque, d.statut, analyser]);

  if (!manque && !erreur) return <Lecture />;
  return (
    <>
      <EnteteEtape num={1} nom={d.reference} titre={manque && d.donnees ? "Une information manque" : "Un problème est survenu"}
        sous={manque && d.donnees ? "On n'a pas trouvé la date de signature dans le bail." : undefined}
        suite={manque && d.donnees ? { libelle: "Continuer", onClick: () => analyser(date), charge, desactive: !date } : undefined} />
      {manque && d.donnees && (
        <div className="max-w-sm"><Champ label="Date de signature du bail"><Saisie type="date" value={date} onChange={(e) => setDate(e.target.value)} autoFocus /></Champ></div>
      )}
      {erreur && <Alerte ton="erreur">{erreur}</Alerte>}
      {(!d.donnees) && <Bouton className="mt-5" variante="secondaire" onClick={() => history.back()}>Retour</Bouton>}
    </>
  );
}

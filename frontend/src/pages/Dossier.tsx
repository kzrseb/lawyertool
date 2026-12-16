import { ArrowLeft, FileText, Loader2, PanelRightClose, Trash2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link, Navigate, NavLink, Route, Routes, useNavigate, useParams } from "react-router-dom";
import { api, DEMO, demander, type DossierDetail } from "../api";
import { TexteDocument } from "../components/Demo";
import { Bouton, Chargement, cx, Pastille } from "../components/ui";
import { depuis, STATUTS } from "../format";
import Analyse from "./Analyse";
import Donnees from "./Donnees";

export interface Ouvrir { (nom: string, page?: number | null): void }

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
    if (!demander(`Supprimer définitivement le dossier « ${d.reference} » et ses pièces ?`)) return;
    await api.supprimer(d.id);
    nav("/");
  };

  return (
    <div className={cx("mx-auto px-6 py-8", piece ? "max-w-[1600px]" : "max-w-[1200px]")}>
      <Link to="/" className="inline-flex items-center gap-1.5 text-sm text-gris hover:text-encre"><ArrowLeft className="size-4" /> Dossiers</Link>
      <div className="flex flex-wrap items-start gap-4 mt-3 mb-6">
        <div className="min-w-0">
          <div className="flex items-center gap-3">
            <h1 className="font-serif text-[30px] leading-tight truncate">{d.reference}</h1>
            <Pastille className={STATUTS[d.statut].classe}>{STATUTS[d.statut].libelle}</Pastille>
          </div>
          <p className="text-gris text-sm mt-1">
            {d.client || "Client non renseigné"} · {d.donnees?.partie === "bailleur" ? "pour le bailleur" : "pour le locataire"} · modifié {depuis(d.modifie_le)}
          </p>
        </div>
        <div className="ml-auto flex items-center gap-2">
          <Bouton variante="danger" taille="sm" onClick={supprimer}><Trash2 className="size-4" /> Supprimer</Bouton>
        </div>
      </div>

      {d.statut === "extraction" ? <Lecture d={d} /> : (
        <>
          <nav className="flex items-center gap-1 border-b border-ligne mb-6">
            <Onglet to="donnees" num={1} libelle="Données lues" />
            <Onglet to="analyse" num={2} libelle="Analyse" desactive={!d.resultat} />
            <div className="ml-auto flex gap-1.5 pb-2 overflow-x-auto">
              {d.documents.map((doc) => (
                <button key={doc.nom} onClick={() => ouvrir(doc.nom)}
                  className={cx("inline-flex items-center gap-1.5 h-7 px-2.5 rounded-md text-xs border whitespace-nowrap cursor-pointer transition",
                    piece?.nom === doc.nom ? "border-marine text-marine bg-marine/5" : "border-ligne text-encre-2 hover:border-gris/40 bg-carte")}>
                  <FileText className="size-3.5" /> {doc.nom}
                </button>
              ))}
            </div>
          </nav>
          <div className={cx("grid gap-6 items-start", piece && "xl:grid-cols-[minmax(0,1fr)_minmax(0,0.85fr)]")}>
            <div className="min-w-0">
              <Routes>
                <Route path="donnees" element={<Donnees d={d} onMaj={setD} ouvrir={ouvrir} />} />
                <Route path="analyse" element={d.resultat ? <Analyse d={d} onResultat={(r) => setD({ ...d, resultat: r })} ouvrir={ouvrir} /> : <Navigate to="../donnees" replace />} />
                <Route path="*" element={<Navigate to={d.resultat ? "analyse" : "donnees"} replace />} />
              </Routes>
            </div>
            {piece && (
              <aside className="xl:sticky xl:top-4 h-[calc(100vh-2rem)] flex flex-col rounded-xl border border-ligne bg-carte overflow-hidden shadow-sm">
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
        </>
      )}
    </div>
  );
}

function Onglet({ to, num, libelle, desactive }: { to: string; num: number; libelle: string; desactive?: boolean }) {
  if (desactive) return (
    <span className="flex items-center gap-2 px-4 h-11 text-sm text-gris/60 cursor-not-allowed" title="Lancez d'abord l'analyse">
      <span className="grid place-items-center size-5 rounded-full border border-current text-[11px]">{num}</span>{libelle}
    </span>
  );
  return (
    <NavLink to={to} className={({ isActive }) => cx("flex items-center gap-2 px-4 h-11 text-sm -mb-px border-b-2 transition",
      isActive ? "border-marine text-encre font-medium" : "border-transparent text-gris hover:text-encre")}>
      {({ isActive }) => <>
        <span className={cx("grid place-items-center size-5 rounded-full text-[11px]", isActive ? "bg-marine text-white" : "border border-current")}>{num}</span>{libelle}
      </>}
    </NavLink>
  );
}

function Lecture({ d }: { d: DossierDetail }) {
  return (
    <div className="rounded-xl border border-ligne bg-carte py-16 px-6 text-center">
      <Loader2 className="size-8 animate-spin text-marine mx-auto" />
      <h2 className="font-serif text-2xl mt-5">Lecture des documents</h2>
      <p className="text-gris text-sm mt-1.5">
        {d.extracteur === "ia" ? "La lecture intelligente prend environ 20 à 60 secondes par pièce." : "Quelques secondes."}
      </p>
      <ul className="inline-flex flex-col gap-2 mt-6 text-left">
        {d.documents.map((doc) => (
          <li key={doc.nom} className="flex items-center gap-2.5 text-sm text-encre-2">
            <FileText className="size-4 text-gris" /> {doc.nom}
            <Pastille className="bg-ligne-2 text-gris">{doc.genre === "bail" ? "bail" : doc.genre === "decompte" ? "décompte" : "autre"}</Pastille>
          </li>
        ))}
      </ul>
    </div>
  );
}

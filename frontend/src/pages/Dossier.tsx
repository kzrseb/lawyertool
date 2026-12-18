import { ArrowLeft, FileText, Loader2, PanelRightClose, Trash2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link, Navigate, NavLink, Route, Routes, useNavigate, useParams } from "react-router-dom";
import { api, DEMO, demander, type DossierDetail } from "../api";
import { TexteDocument } from "../components/Demo";
import { Bouton, Chargement, cx, Etat, Pastille } from "../components/ui";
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
    <div className={cx("px-6 md:px-12 py-9", piece ? "max-w-[1600px]" : "max-w-[1200px]")}>
      <Link to="/" className="inline-flex items-center gap-1.5 text-[13px] text-encre-2 hover:text-encre"><ArrowLeft className="size-4" /> Dossiers</Link>
      <div className="flex flex-wrap items-end gap-4 mt-2 mb-6">
        <div className="min-w-0">
          <h1 className="font-serif text-[30px] leading-9 font-bold tracking-tight">{d.reference}</h1>
          <p className="text-[13px] text-gris mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-1">
            <Etat genre={STATUTS[d.statut].etat}><span className="text-encre-2">{STATUTS[d.statut].libelle}</span></Etat>
            <span>·</span><span>{d.client || "Client non renseigné"}</span>
            <span>·</span><span>{d.donnees?.partie === "bailleur" ? "pour le bailleur" : "pour le locataire"}</span>
            <span>·</span><span>modifié {depuis(d.modifie_le)}</span>
          </p>
        </div>
        <div className="ml-auto flex items-center gap-2">
          <Bouton variante="danger" taille="sm" onClick={supprimer}><Trash2 className="size-4" /> Supprimer</Bouton>
        </div>
      </div>

      {d.statut === "extraction" ? <Lecture d={d} /> : (
        <>
          <nav className="flex flex-wrap items-center gap-x-7 border-b border-ligne mb-7">
            <Onglet to={`/dossiers/${d.id}/analyse`} libelle="Trop-perçus" desactive={!d.resultat} />
            <Onglet to={`/dossiers/${d.id}/donnees`} libelle="Données lues" />
            <div className="ml-auto flex gap-1.5 pb-2 overflow-x-auto">
              {d.documents.map((doc) => (
                <button key={doc.nom} onClick={() => ouvrir(doc.nom)}
                  className={cx("inline-flex items-center gap-1.5 h-8 px-3 rounded-[8px] text-[13px] border whitespace-nowrap cursor-pointer transition",
                    piece?.nom === doc.nom ? "border-marine text-marine bg-du-fond" : "border-ligne text-encre-2 hover:border-encre-2 bg-carte")}>
                  <FileText className="size-3.5" /> {doc.nom}
                </button>
              ))}
            </div>
          </nav>
          <div className={cx("grid gap-6 items-start", piece && "xl:grid-cols-[minmax(0,1fr)_minmax(0,0.85fr)]")}>
            <div className="min-w-0">
              <Routes>
                <Route path="donnees" element={<Donnees d={d} onMaj={setD} ouvrir={ouvrir} />} />
                <Route path="analyse" element={d.resultat ? <Analyse d={d} onResultat={(r) => setD({ ...d, resultat: r })} ouvrir={ouvrir} /> : <Navigate to={`/dossiers/${d.id}/donnees`} replace />} />
                <Route path="*" element={<Navigate to={`/dossiers/${d.id}/${d.resultat ? "analyse" : "donnees"}`} replace />} />
              </Routes>
            </div>
            {piece && (
              <aside className="xl:sticky xl:top-4 h-[calc(100vh-2rem)] flex flex-col rounded-2xl border border-ligne bg-carte overflow-hidden">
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

function Onglet({ to, libelle, desactive }: { to: string; libelle: string; desactive?: boolean }) {
  if (desactive) return <span className="h-11 flex items-center text-gris/70 cursor-not-allowed" title="Relisez les données puis lancez l'analyse">{libelle}</span>;
  return (
    <NavLink to={to} className={({ isActive }) => cx("h-11 flex items-center -mb-px border-b-[3px] transition",
      isActive ? "border-marine text-encre font-semibold" : "border-transparent text-encre-2 hover:text-encre")}>
      {libelle}
    </NavLink>
  );
}

function Lecture({ d }: { d: DossierDetail }) {
  return (
    <div className="rounded-2xl bg-du-fond py-16 px-6 text-center">
      <Loader2 className="size-8 animate-spin text-marine mx-auto" />
      <h2 className="font-serif text-2xl font-semibold mt-5">Lecture des pièces en cours</h2>
      <p className="text-encre-2 mt-1.5">
        {d.extracteur === "ia" ? "La lecture intelligente prend environ 20 à 60 secondes par pièce." : "Quelques secondes."}
      </p>
      <ul className="inline-flex flex-col gap-2 mt-6 text-left">
        {d.documents.map((doc) => (
          <li key={doc.nom} className="flex items-center gap-2.5 text-encre-2">
            <FileText className="size-4 text-gris" /> {doc.nom}
            <Pastille className="bg-carte text-encre-2">{doc.genre === "bail" ? "bail" : doc.genre === "decompte" ? "décompte" : "autre"}</Pastille>
          </li>
        ))}
      </ul>
    </div>
  );
}

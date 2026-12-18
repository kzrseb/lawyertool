import { FolderOpen, Plus, Search } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, type DossierResume } from "../api";
import { Bouton, Chargement, Etat, Legende, Repartition, Saisie } from "../components/ui";
import { depuis, eur, STATUTS } from "../format";
import { useSession } from "../session";

const GRILLE = "grid grid-cols-[minmax(220px,2fr)_minmax(160px,1.1fr)_minmax(150px,1.3fr)_120px] gap-x-6 items-center";

export default function Dossiers() {
  const { moi } = useSession();
  const [liste, setListe] = useState<DossierResume[] | null>(null);
  const [q, setQ] = useState("");
  const nav = useNavigate();

  useEffect(() => {
    api.dossiers().then(setListe);
    const t = setInterval(() => api.dossiers().then(setListe).catch(() => {}), 8000);
    return () => clearInterval(t);
  }, []);

  const filtres = useMemo(() => (liste ?? []).filter((d) =>
    (d.reference + " " + d.client).toLowerCase().includes(q.toLowerCase())), [liste, q]);

  const analyses = (liste ?? []).filter((d) => d.totaux);
  const total = analyses.reduce((s, d) => s + d.totaux!.non_du + d.totaux!.non_justifie + d.totaux!.ambigu, 0);
  const prenom = (moi?.nom ?? "").split(/\s+/)[0];

  return (
    <div className="max-w-[1200px] px-6 md:px-12 py-9 space-y-7">
      <div className="flex flex-wrap items-end gap-4">
        <div>
          <h1 className="font-serif text-[30px] leading-9 font-bold tracking-tight">Bonjour{prenom ? ` ${prenom}` : ""}</h1>
          <p className="text-encre-2 mt-1.5">
            {analyses.length === 0 ? "Aucun dossier analysé pour l'instant."
              : <>{analyses.length} dossier{analyses.length > 1 ? "s" : ""} analysé{analyses.length > 1 ? "s" : ""} : <b className="text-du chiffres">{eur(total)}</b> de trop-perçu identifié pour vos clients.</>}
          </p>
        </div>
        <Bouton className="ml-auto" onClick={() => nav("/nouveau")}><Plus className="size-4" /> Nouveau dossier</Bouton>
      </div>

      {!liste ? <Chargement /> : liste.length === 0 ? (
        <div className="rounded-2xl bg-du-fond py-16 px-6 text-center">
          <span className="mx-auto grid place-items-center size-14 rounded-2xl bg-carte mb-4"><FolderOpen className="size-6 text-du" /></span>
          <h2 className="font-serif text-xl font-semibold">Aucun dossier pour l'instant</h2>
          <p className="text-encre-2 mt-1.5 mb-6 max-w-sm mx-auto">Déposez un bail et ses décomptes de charges : l'analyse prend environ une minute.</p>
          <Bouton onClick={() => nav("/nouveau")}><Plus className="size-4" /> Créer le premier dossier</Bouton>
        </div>
      ) : (
        <>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="relative w-full max-w-sm">
              <Search className="size-4 text-gris absolute left-3 top-1/2 -translate-y-1/2" aria-hidden />
              <Saisie aria-label="Rechercher" placeholder="Rechercher une adresse ou un client" value={q} onChange={(e) => setQ(e.target.value)} className="pl-9" />
            </div>
            <Legende />
          </div>
          <div className="rounded-2xl border border-ligne overflow-x-auto bg-carte">
            <ul className="min-w-[760px]">
              <li className={`${GRILLE} px-5 py-2.5 text-[13px] text-gris bg-papier-2 border-b border-ligne`}>
                <span>Dossier</span><span>État</span><span>D'où vient le trop-perçu</span><span className="text-right">Trop-perçu</span>
              </li>
              {filtres.map((d) => {
                const t = d.totaux ? d.totaux.non_du + d.totaux.non_justifie + d.totaux.ambigu : null;
                return (
                  <li key={d.id} onClick={() => nav(`/dossiers/${d.id}`)}
                    className={`${GRILLE} px-5 py-4 border-b border-ligne last:border-b-0 hover:bg-papier cursor-pointer`}>
                    <div className="min-w-0">
                      <Link to={`/dossiers/${d.id}`} onClick={(e) => e.stopPropagation()} className="font-semibold text-[16px] text-encre hover:underline">{d.reference}</Link>
                      <div className="text-[13px] text-gris mt-0.5 truncate">
                        {d.client || "Client non renseigné"} · {d.nb_docs} pièce{d.nb_docs > 1 ? "s" : ""} · {depuis(d.modifie_le)}
                      </div>
                    </div>
                    <Etat genre={STATUTS[d.statut].etat}>{STATUTS[d.statut].libelle}</Etat>
                    <Repartition totaux={d.totaux} />
                    <span className="text-right font-semibold chiffres">{t == null ? "—" : eur(t)}</span>
                  </li>
                );
              })}
              {filtres.length === 0 && <li className="text-center text-gris py-10">Aucun dossier ne correspond.</li>}
            </ul>
          </div>
        </>
      )}
    </div>
  );
}

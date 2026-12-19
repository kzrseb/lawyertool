import { ArrowRight, Loader2, Plus, Search } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, type DossierResume } from "../api";
import { Bouton, Chargement, cx, Saisie } from "../components/ui";
import { eur } from "../format";
import { etapeResume, type Ton } from "../parcours";

const PASTILLE: Record<Ton, string> = {
  attente: "bg-ligne-2 text-encre-2",
  action: "bg-justif-fond text-justif",
  fini: "bg-ok-fond text-ok",
  erreur: "bg-erreur-fond text-erreur",
};

export default function Dossiers() {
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
  if (!liste) return <Chargement />;

  const aFaire = liste.filter((d) => etapeResume(d).ton === "action").length;
  const total = liste.reduce((s, d) => s + (d.reclame ?? 0), 0);

  return (
    <div className="py-10 space-y-6">
      <div>
        <h1 className="font-serif text-[32px] leading-10 font-bold tracking-tight">Mes dossiers</h1>
        {liste.length > 0 && (
          <p className="text-encre-2 mt-1 text-[17px]">
            {aFaire > 0 ? <><b>{aFaire}</b> en attente de vous</> : "Tout est à jour"}
            {total > 0 && <> · <b className="text-du chiffres">{eur(total)}</b> à réclamer au total</>}
          </p>
        )}
      </div>

      {liste.length === 0 ? (
        <div className="rounded-2xl bg-du-fond px-6 py-16 text-center">
          <h2 className="font-serif text-2xl font-semibold">Commencez par déposer un bail et ses décomptes</h2>
          <p className="text-encre-2 mt-2">On vous dit en une minute ce que vous pouvez réclamer.</p>
          <Bouton className="mt-6" onClick={() => nav("/nouveau")}><Plus className="size-4" /> Nouveau dossier</Bouton>
        </div>
      ) : (
        <>
          {liste.length > 6 && (
            <div className="relative max-w-sm">
              <Search className="size-4 text-gris absolute left-3.5 top-1/2 -translate-y-1/2" />
              <Saisie value={q} onChange={(e) => setQ(e.target.value)} placeholder="Rechercher" className="pl-10" />
            </div>
          )}
          <ul className="space-y-3">
            {filtres.map((d) => {
              const e = etapeResume(d);
              return (
                <li key={d.id}>
                  <button onClick={() => nav(e.chemin)}
                    className="w-full text-left bg-carte border border-ligne rounded-2xl px-5 py-4 flex flex-wrap items-center gap-x-6 gap-y-3 hover:border-encre-2 transition cursor-pointer">
                    <div className="min-w-0 flex-1 basis-64">
                      <div className="font-semibold text-[17px] truncate">{d.reference}</div>
                      {d.client && <div className="text-[13px] text-gris truncate">{d.client}</div>}
                    </div>
                    <span className={cx("inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-[13px] font-semibold", PASTILLE[e.ton])}>
                      {e.ton === "attente" && <Loader2 className="size-3.5 animate-spin" />}{e.libelle}
                    </span>
                    <div className="w-32 text-right">
                      {d.reclame != null && (() => {
                        const max = d.totaux ? d.totaux.non_du + d.totaux.non_justifie + d.totaux.ambigu : 0;
                        const jusqua = d.reclame === 0 && max > 0;
                        return <>
                          <div className="font-semibold chiffres text-[17px]">{eur(jusqua ? max : d.reclame)}</div>
                          <div className="text-[12px] text-gris">{jusqua ? "en jeu" : "à réclamer"}</div>
                        </>;
                      })()}
                    </div>
                    <span className={cx("w-36 h-10 rounded-[10px] inline-flex items-center justify-center gap-1.5 font-semibold text-[15px]",
                      e.action ? (e.ton === "fini" ? "border border-[#c9c1b3] text-encre" : "bg-marine text-white") : "invisible")}>
                      {e.action}{e.action && <ArrowRight className="size-4" />}
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
        </>
      )}
    </div>
  );
}

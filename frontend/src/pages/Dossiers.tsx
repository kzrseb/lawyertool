import { FileText, FolderOpen, Plus, Search } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, type DossierResume } from "../api";
import { Bouton, Carte, Chargement, Pastille, Saisie } from "../components/ui";
import { depuis, eurCourt, STATUTS } from "../format";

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

  const total = (liste ?? []).reduce((s, d) => s + (d.totaux?.non_du ?? 0), 0);
  const aExaminer = (liste ?? []).reduce((s, d) => s + (d.a_examiner ?? 0), 0);

  return (
    <div className="mx-auto max-w-[1200px] px-6 py-10">
      <div className="flex flex-wrap items-end gap-4 mb-8">
        <div>
          <h1 className="font-serif text-[32px] leading-tight">Dossiers</h1>
          <p className="text-gris text-sm mt-1">Contrôles de charges du cabinet</p>
        </div>
        <div className="ml-auto flex gap-3">
          <Bouton onClick={() => nav("/nouveau")}><Plus className="size-4" /> Nouveau dossier</Bouton>
        </div>
      </div>

      {liste && liste.length > 0 && (
        <div className="grid sm:grid-cols-3 gap-4 mb-8">
          <Stat libelle="Dossiers" valeur={String(liste.length)} />
          <Stat libelle="Charges non dues relevées" valeur={eurCourt(total)} ton="text-du" />
          <Stat libelle="Points à examiner" valeur={String(aExaminer)} ton="text-ambigu" />
        </div>
      )}

      {!liste ? <Chargement /> : liste.length === 0 ? (
        <Carte className="py-16 px-6 text-center">
          <span className="mx-auto grid place-items-center size-14 rounded-2xl bg-ligne-2 mb-4"><FolderOpen className="size-6 text-gris" /></span>
          <h2 className="font-serif text-xl">Aucun dossier pour l'instant</h2>
          <p className="text-gris text-sm mt-1.5 mb-6 max-w-sm mx-auto">Créez un dossier avec le bail et les décomptes de charges : l'analyse prend quelques secondes.</p>
          <Bouton onClick={() => nav("/nouveau")}><Plus className="size-4" /> Créer le premier dossier</Bouton>
        </Carte>
      ) : (
        <Carte className="overflow-hidden">
          <div className="p-3 border-b border-ligne flex items-center gap-3">
            <div className="relative w-full max-w-xs">
              <Search className="size-4 text-gris absolute left-3 top-1/2 -translate-y-1/2" />
              <Saisie placeholder="Rechercher un dossier ou un client" value={q} onChange={(e) => setQ(e.target.value)} className="pl-9 h-9" />
            </div>
          </div>
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs uppercase tracking-wide text-gris">
                <th className="font-medium px-5 py-3">Dossier</th>
                <th className="font-medium px-3 py-3">Statut</th>
                <th className="font-medium px-3 py-3 text-right">Non dû</th>
                <th className="font-medium px-3 py-3 text-right">Non justifié</th>
                <th className="font-medium px-3 py-3 text-right">À examiner</th>
                <th className="font-medium px-5 py-3 text-right">Modifié</th>
              </tr>
            </thead>
            <tbody>
              {filtres.map((d) => (
                <tr key={d.id} className="border-t border-ligne-2 hover:bg-papier/60 cursor-pointer" onClick={() => nav(`/dossiers/${d.id}`)}>
                  <td className="px-5 py-3.5">
                    <Link to={`/dossiers/${d.id}`} className="font-medium text-encre hover:underline">{d.reference}</Link>
                    <div className="text-gris text-xs mt-0.5 flex items-center gap-1.5">
                      {d.client || "—"} <span className="text-ligne">•</span> <FileText className="size-3" /> {d.nb_docs} pièce{d.nb_docs > 1 ? "s" : ""}
                    </div>
                  </td>
                  <td className="px-3"><Pastille className={STATUTS[d.statut].classe}>{STATUTS[d.statut].libelle}</Pastille></td>
                  <td className="px-3 text-right chiffres font-medium text-du">{d.totaux ? eurCourt(d.totaux.non_du) : "—"}</td>
                  <td className="px-3 text-right chiffres text-justif">{d.totaux ? eurCourt(d.totaux.non_justifie) : "—"}</td>
                  <td className="px-3 text-right chiffres text-encre-2">{d.a_examiner ?? "—"}</td>
                  <td className="px-5 text-right text-gris text-xs whitespace-nowrap">{depuis(d.modifie_le)}</td>
                </tr>
              ))}
              {filtres.length === 0 && <tr><td colSpan={6} className="text-center text-gris py-10">Aucun résultat</td></tr>}
            </tbody>
          </table>
        </Carte>
      )}
    </div>
  );
}

function Stat({ libelle, valeur, ton }: { libelle: string; valeur: string; ton?: string }) {
  return (
    <Carte className="px-5 py-4">
      <div className="text-xs text-gris">{libelle}</div>
      <div className={`font-serif text-[28px] mt-0.5 chiffres ${ton ?? ""}`}>{valeur}</div>
    </Carte>
  );
}

import { FileText, X } from "lucide-react";
import { useEffect, useRef } from "react";
import { textes } from "@demo";
import { Bouton } from "./ui";

/** Pièce affichée en texte (la démo en ligne ne peut pas embarquer de PDF). */
export function TexteDocument({ dossier, nom, page }: { dossier: string; nom: string; page?: number | null }) {
  const pages = textes[dossier]?.[nom] ?? [];
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    ref.current?.querySelector(`[data-page="${page ?? 1}"]`)?.scrollIntoView({ block: "start" });
  }, [nom, page]);
  return (
    <div ref={ref} className="flex-1 overflow-y-auto bg-ligne-2 p-5 space-y-5">
      {pages.map((t, i) => (
        <div key={i} data-page={i + 1} className="bg-white shadow-sm rounded-sm px-9 py-8 mx-auto max-w-[640px] scroll-mt-5">
          <div className="text-[10px] text-gris mb-4 text-right">page {i + 1} / {pages.length}</div>
          <pre className="whitespace-pre-wrap font-mono text-[12.5px] leading-relaxed text-encre">{t}</pre>
        </div>
      ))}
      <p className="text-center text-[11px] text-gris">Démo : texte de la pièce fictive. La version installée affiche le PDF d'origine.</p>
    </div>
  );
}

export function BandeauDemo() {
  return (
    <div className="bg-justif-fond border-b border-ligne text-[13px] text-encre-2">
      <div className="px-6 md:px-12 py-2 flex items-center gap-2">
        <FileText className="size-3.5 text-justif" />
        <span><b className="font-medium">Démo</b> · dossiers et pièces fictifs, analyses calculées par le vrai moteur de règles. Vos actions ne sont pas enregistrées.</span>
      </div>
    </div>
  );
}

export function FenetreExport({ titre, onFermer, children }: { titre: string; onFermer: () => void; children: React.ReactNode }) {
  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-encre/40 p-4" onClick={onFermer}>
      <div className="bg-carte rounded-2xl shadow-xl max-w-md w-full p-6" onClick={(e) => e.stopPropagation()}>
        <div className="flex items-start gap-3">
          <h3 className="font-serif text-xl font-semibold flex-1">{titre}</h3>
          <button onClick={onFermer} className="p-1 rounded text-gris hover:bg-ligne-2 cursor-pointer"><X className="size-4" /></button>
        </div>
        <div className="text-sm text-encre-2 mt-3 space-y-2 leading-relaxed">{children}</div>
        <Bouton className="mt-5 w-full" onClick={onFermer}>Compris</Bouton>
      </div>
    </div>
  );
}

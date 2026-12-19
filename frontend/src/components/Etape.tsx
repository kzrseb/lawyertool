import { ArrowLeft, ArrowRight } from "lucide-react";
import { ETAPES } from "../parcours";
import { Bouton, cx } from "./ui";

/** En-tête de chaque étape : où on en est, le titre, et les boutons de navigation (toujours en haut). */
export function EnteteEtape({ num, titre, sous, retour, suite, nom }: {
  num: 1 | 2 | 3 | 4; titre: string; sous?: React.ReactNode; nom?: string;
  retour?: { libelle?: string; onClick: () => void };
  suite?: { libelle: string; onClick: () => void; charge?: boolean; desactive?: boolean; icone?: React.ReactNode };
}) {
  return (
    <div className="pt-8 pb-6">
      <div className="flex items-center gap-3 text-[13px] text-gris">
        <div className="flex gap-1" aria-hidden>
          {ETAPES.map((_, i) => <span key={i} className={cx("h-1.5 w-7 rounded-full", i < num ? "bg-marine" : "bg-ligne")} />)}
        </div>
        <span>Étape {num} sur 4 · {ETAPES[num - 1]}</span>
        {nom && <span className="truncate hidden sm:inline">· {nom}</span>}
      </div>
      <div className="flex flex-wrap items-start gap-4 mt-4">
        <div className="min-w-0 flex-1 basis-80">
          <h1 className="font-serif text-[32px] leading-10 font-bold tracking-tight">{titre}</h1>
          {sous && <p className="text-encre-2 text-[17px] mt-1.5">{sous}</p>}
        </div>
        <div className="flex items-center gap-2">
          {retour && <Bouton variante="secondaire" onClick={retour.onClick}><ArrowLeft className="size-4" /> {retour.libelle ?? "Retour"}</Bouton>}
          {suite && (
            <Bouton onClick={suite.onClick} charge={suite.charge} disabled={suite.desactive}>
              {suite.libelle} {suite.icone ?? <ArrowRight className="size-4" />}
            </Bouton>
          )}
        </div>
      </div>
    </div>
  );
}

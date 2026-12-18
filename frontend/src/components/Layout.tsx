import { FolderOpen, LogOut, Plus } from "lucide-react";
import { NavLink, useNavigate } from "react-router-dom";
import { useSession } from "../session";
import { DEMO } from "../api";
import { BandeauDemo } from "./Demo";
import { cx } from "./ui";

function Entree({ to, libelle, icone, fin }: { to: string; libelle: string; icone: React.ReactNode; fin?: boolean }) {
  return (
    <NavLink to={to} end={fin}
      className={({ isActive }) => cx(
        "flex md:flex-col items-center gap-1.5 md:gap-1 rounded-[10px] px-3 md:px-0 md:w-[52px] py-2 text-[11px] leading-tight text-[#f3efe7] transition",
        isActive ? "bg-foret-2" : "hover:bg-foret-2/60",
      )}>
      {icone}<span className="text-[13px] md:text-[11px]">{libelle}</span>
    </NavLink>
  );
}

export default function Layout({ children }: { children: React.ReactNode }) {
  const { moi, quitter } = useSession();
  const nav = useNavigate();
  const initiales = (moi?.nom ?? "?").split(/\s+/).map((x) => x[0]).slice(0, 2).join("").toUpperCase();
  return (
    <div className="min-h-screen flex flex-col md:flex-row">
      <nav aria-label="Navigation"
        className="bg-foret flex md:flex-col items-center gap-2 px-3 py-2 md:px-0 md:py-4 md:w-16 md:shrink-0 md:sticky md:top-0 md:h-screen">
        <span className="font-serif text-lg font-bold text-or md:mb-3 px-1" aria-label="lawyertool">lt</span>
        <Entree to="/" fin libelle="Dossiers" icone={<FolderOpen className="size-5" />} />
        <Entree to="/nouveau" libelle="Nouveau" icone={<Plus className="size-5" />} />
        <div className="ml-auto md:ml-0 md:mt-auto flex md:flex-col items-center gap-2">
          <span title={`${moi?.nom ?? ""} · ${moi?.cabinet ?? ""}`}
            className="grid place-items-center size-9 rounded-full bg-or text-foret text-xs font-bold">{initiales}</span>
          {!DEMO && (
            <button onClick={async () => { await quitter(); nav("/connexion"); }} aria-label="Se déconnecter" title="Se déconnecter"
              className="grid place-items-center size-10 rounded-[10px] text-[#f3efe7]/75 hover:text-white hover:bg-foret-2 cursor-pointer">
              <LogOut className="size-4" />
            </button>
          )}
        </div>
      </nav>
      <div className="flex-1 min-w-0 flex flex-col">
        {DEMO && <BandeauDemo />}
        <main className="flex-1">{children}</main>
        <footer className="px-6 md:px-12 py-6 text-[13px] text-gris">
          Outil d'aide à l'analyse : chaque point doit être validé par un avocat. v{moi?.version}
        </footer>
      </div>
    </div>
  );
}

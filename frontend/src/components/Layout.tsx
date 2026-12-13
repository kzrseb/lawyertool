import { LogOut, Scale } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { useSession } from "../session";
import { DEMO } from "../api";
import { BandeauDemo } from "./Demo";

export default function Layout({ children }: { children: React.ReactNode }) {
  const { moi, quitter } = useSession();
  const nav = useNavigate();
  const initiales = (moi?.nom ?? "?").split(/\s+/).map((x) => x[0]).slice(0, 2).join("").toUpperCase();
  return (
    <div className="min-h-screen flex flex-col">
      <header className="bg-marine text-white">
        <div className="mx-auto max-w-[1400px] px-6 h-14 flex items-center gap-6">
          <Link to="/" className="flex items-center gap-2.5">
            <span className="grid place-items-center size-8 rounded-lg bg-white/10"><Scale className="size-4.5 text-or" /></span>
            <span className="font-serif text-[19px] tracking-tight">lawyertool</span>
          </Link>
          <span className="text-white/50 text-sm hidden sm:inline">Contrôle des charges locatives</span>
          <div className="ml-auto flex items-center gap-3">
            <div className="text-right leading-tight hidden sm:block">
              <div className="text-sm">{moi?.nom}</div>
              <div className="text-xs text-white/55">{moi?.cabinet}</div>
            </div>
            <span className="grid place-items-center size-8 rounded-full bg-or/90 text-marine text-xs font-semibold">{initiales}</span>
            {!DEMO && <button
              onClick={async () => { await quitter(); nav("/connexion"); }}
              className="p-2 rounded-lg text-white/60 hover:text-white hover:bg-white/10 cursor-pointer" title="Se déconnecter"
            ><LogOut className="size-4" /></button>}
          </div>
        </div>
      </header>
      {DEMO && <BandeauDemo />}
      <main className="flex-1">{children}</main>
      <footer className="text-center text-xs text-gris py-6">
        Outil d'aide à l'analyse — chaque point doit être validé par un avocat. v{moi?.version}
      </footer>
    </div>
  );
}

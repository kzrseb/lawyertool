import { LogOut, Plus } from "lucide-react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { useSession } from "../session";
import { DEMO } from "../api";
import { BandeauDemo } from "./Demo";
import { cx } from "./ui";

export default function Layout({ children }: { children: React.ReactNode }) {
  const { moi, quitter } = useSession();
  const nav = useNavigate();
  const initiales = (moi?.nom ?? "?").split(/\s+/).map((x) => x[0]).slice(0, 2).join("").toUpperCase();
  return (
    <div className="min-h-screen flex flex-col">
      <header className="bg-foret text-[#f3efe7] sticky top-0 z-30">
        <nav aria-label="Navigation" className="max-w-[1100px] mx-auto px-5 md:px-8 h-16 flex items-center gap-2">
          <Link to="/" className="font-serif text-xl font-bold text-or mr-4" aria-label="Accueil">lt</Link>
          <NavLink to="/" end className={({ isActive }) => cx("px-3 h-10 grid place-items-center rounded-[10px] text-[15px] transition",
            isActive ? "bg-foret-2 text-white font-semibold" : "text-[#f3efe7]/80 hover:text-white hover:bg-foret-2/60")}>
            Mes dossiers
          </NavLink>
          <div className="ml-auto flex items-center gap-2">
            <Link to="/nouveau" className="h-10 px-4 rounded-[10px] bg-or text-foret font-semibold inline-flex items-center gap-1.5 hover:bg-[#f6c9b6] transition">
              <Plus className="size-4" /> <span className="hidden sm:inline">Nouveau dossier</span>
            </Link>
            <span title={`${moi?.nom ?? ""} · ${moi?.cabinet ?? ""}`}
              className="grid place-items-center size-9 rounded-full bg-foret-2 text-[#f3efe7] text-xs font-bold ml-1">{initiales}</span>
            {!DEMO && (
              <button onClick={async () => { await quitter(); nav("/connexion"); }} aria-label="Se déconnecter" title="Se déconnecter"
                className="grid place-items-center size-10 rounded-[10px] text-[#f3efe7]/75 hover:text-white hover:bg-foret-2 cursor-pointer">
                <LogOut className="size-4" />
              </button>
            )}
          </div>
        </nav>
      </header>
      {DEMO && <BandeauDemo />}
      <main className="flex-1 w-full max-w-[1100px] mx-auto px-5 md:px-8">{children}</main>
      <footer className="w-full max-w-[1100px] mx-auto px-5 md:px-8 py-6 text-[13px] text-gris">
        Outil d'aide : en cas de doute, faites relire par un avocat. v{moi?.version}
      </footer>
    </div>
  );
}

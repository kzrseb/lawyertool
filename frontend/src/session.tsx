import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, type Moi, type Reference } from "./api";

interface Ctx { moi: Moi | null; ref: Reference | null; charge: boolean; recharger: () => Promise<void>; quitter: () => Promise<void> }
const SessionCtx = createContext<Ctx>(null!);

export function SessionProvider({ children }: { children: React.ReactNode }) {
  const [moi, setMoi] = useState<Moi | null>(null);
  const [ref, setRef] = useState<Reference | null>(null);
  const [charge, setCharge] = useState(false);

  const recharger = useCallback(async () => {
    try {
      const [m, r] = await Promise.all([api.moi(), api.reference()]);
      setMoi(m); setRef(r);
    } catch { setMoi(null); }
    setCharge(true);
  }, []);

  const quitter = useCallback(async () => {
    await api.deconnexion().catch(() => {});
    setMoi(null);
  }, []);

  useEffect(() => {
    recharger();
    const h = () => setMoi(null);
    window.addEventListener("lt:deconnecte", h);
    return () => window.removeEventListener("lt:deconnecte", h);
  }, [recharger]);

  return <SessionCtx.Provider value={{ moi, ref, charge, recharger, quitter }}>{children}</SessionCtx.Provider>;
}

export const useSession = () => useContext(SessionCtx);

export function useLibelleCategorie() {
  const { ref } = useSession();
  return (code: string | null | undefined) =>
    !code ? "—" : code === "inconnue" ? "Non identifiée" : ref?.categories.find((c) => c.code === code)?.libelle ?? code;
}

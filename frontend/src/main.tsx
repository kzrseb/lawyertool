import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import "./index.css";
import { SessionProvider, useSession } from "./session";
import Layout from "./components/Layout";
import Connexion from "./pages/Connexion";
import Dossiers from "./pages/Dossiers";
import Nouveau from "./pages/Nouveau";
import DossierPage from "./pages/Dossier";
import { Chargement } from "./components/ui";

function Protege({ children }: { children: React.ReactNode }) {
  const { moi, charge } = useSession();
  if (!charge) return <Chargement plein />;
  if (!moi) return <Navigate to="/connexion" replace />;
  return <Layout>{children}</Layout>;
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <SessionProvider>
        <Routes>
          <Route path="/connexion" element={<Connexion />} />
          <Route path="/" element={<Protege><Dossiers /></Protege>} />
          <Route path="/nouveau" element={<Protege><Nouveau /></Protege>} />
          <Route path="/dossiers/:id/*" element={<Protege><DossierPage /></Protege>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </SessionProvider>
    </BrowserRouter>
  </StrictMode>,
);

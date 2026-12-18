import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { api, ErreurApi } from "../api";
import { Alerte, Bouton, Champ, Saisie } from "../components/ui";
import { useSession } from "../session";

export default function Connexion() {
  const { moi, recharger } = useSession();
  const nav = useNavigate();
  const [email, setEmail] = useState("");
  const [mdp, setMdp] = useState("");
  const [erreur, setErreur] = useState("");
  const [charge, setCharge] = useState(false);
  if (moi) return <Navigate to="/" replace />;

  async function envoyer(e: React.FormEvent) {
    e.preventDefault();
    setErreur(""); setCharge(true);
    try {
      await api.connexion(email, mdp);
      await recharger();
      nav("/");
    } catch (x) {
      setErreur(x instanceof ErreurApi ? x.message : "Connexion impossible.");
    } finally { setCharge(false); }
  }

  return (
    <div className="min-h-screen grid lg:grid-cols-[1.1fr_1fr]">
      <div className="hidden lg:flex flex-col justify-between bg-foret text-[#f3efe7] p-12">
        <div className="flex items-center gap-2.5">
          <span className="font-serif text-2xl font-bold text-or">lt</span>
          <span className="font-serif text-xl font-semibold">lawyertool</span>
        </div>
        <div className="max-w-md">
          <p className="font-serif text-[36px] leading-tight font-bold tracking-tight">Ce que le locataire ne doit pas, chiffré et fondé.</p>
          <p className="mt-5 text-[#f3efe7]/80 leading-relaxed">
            Déposez le bail et les décomptes. L'outil relève les charges non dues, non justifiées ou ambiguës,
            chacune rattachée à sa clause et à son texte.
          </p>
        </div>
        <ul className="grid grid-cols-3 gap-4 text-sm text-[#f3efe7]/80">
          <li><span className="block font-serif text-2xl font-bold text-or">21</span>règles de contrôle</li>
          <li><span className="block font-serif text-2xl font-bold text-or">L145-40-2</span>R145-35 et suivants</li>
          <li><span className="block font-serif text-2xl font-bold text-or">Word</span>rapport et lettre</li>
        </ul>
      </div>
      <div className="flex items-center justify-center p-6">
        <form onSubmit={envoyer} className="w-full max-w-sm">
          <h1 className="font-serif text-3xl font-bold tracking-tight">Connexion</h1>
          <p className="text-encre-2 mt-1.5 mb-8">Accès réservé aux membres du cabinet.</p>
          <div className="space-y-4">
            <Champ label="Adresse email">
              <Saisie type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} autoFocus />
            </Champ>
            <Champ label="Mot de passe">
              <Saisie type="password" autoComplete="current-password" required value={mdp} onChange={(e) => setMdp(e.target.value)} />
            </Champ>
            {erreur && <Alerte ton="erreur">{erreur}</Alerte>}
            <Bouton type="submit" charge={charge} className="w-full">Se connecter</Bouton>
          </div>
        </form>
      </div>
    </div>
  );
}

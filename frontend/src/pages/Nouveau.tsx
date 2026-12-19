import { X } from "lucide-react";
import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, DEMO, ErreurApi } from "../api";
import { EnteteEtape } from "../components/Etape";
import { Alerte, Carte, Champ, cx, Etat, Saisie, Segment } from "../components/ui";
import { useSession } from "../session";

type Genre = "bail" | "decompte" | "autre";
interface Piece { fichier: File; genre: Genre }


export default function Nouveau() {
  const { moi } = useSession();
  const nav = useNavigate();
  const [reference, setReference] = useState("");
  const [partie, setPartie] = useState<"locataire" | "bailleur">("locataire");
  const [pieces, setPieces] = useState<Piece[]>([]);
  const [erreur, setErreur] = useState("");
  const [charge, setCharge] = useState(false);

  function ajouter(fs: FileList | null, genre: Genre) {
    if (!fs) return;
    const nouveaux = Array.from(fs).filter((f) => f.type === "application/pdf" || f.name.toLowerCase().endsWith(".pdf"));
    setErreur(nouveaux.length < fs.length ? "Seuls les fichiers PDF sont acceptés." : "");
    setPieces((p) => [...p, ...nouveaux.filter((n) => !p.some((x) => x.fichier.name === n.name))
      .map((f) => ({ fichier: f, genre }))]);
  }
  const retirer = (nom: string) => setPieces((l) => l.filter((x) => x.fichier.name !== nom));
  const pret = Boolean(reference.trim()) && (DEMO || pieces.length > 0);

  async function creer() {
    setErreur(""); setCharge(true);
    const f = new FormData();
    f.set("reference", reference.trim());
    f.set("client", "");
    f.set("partie", partie);
    f.set("regime_propriete", "");
    f.set("perimetre_bailleur", "");
    f.set("regime_pinel", "auto");
    f.set("extracteur", moi?.ia_disponible ? "ia" : "heuristique");
    f.set("genres", JSON.stringify(Object.fromEntries(pieces.map((p) => [p.fichier.name, p.genre]))));
    pieces.forEach((p) => f.append("fichiers", p.fichier));
    try {
      const { id } = await api.creer(f);
      nav(`/dossiers/${id}`);
    } catch (x) {
      setErreur(x instanceof ErreurApi ? x.message : "Envoi impossible.");
      setCharge(false);
    }
  }

  return (
    <div className="pb-10">
      <EnteteEtape num={1} titre="Déposez votre dossier" sous="Le bail et les décomptes de charges, en PDF."
        suite={{ libelle: "Analyser", onClick: creer, charge, desactive: !pret }} />
      <div className="space-y-5">
        <Carte className="p-6 grid sm:grid-cols-2 gap-5 items-end">
          <Champ label="Nom du dossier"><Saisie value={reference} onChange={(e) => setReference(e.target.value)} placeholder="ex. Boutique rue Pasteur" autoFocus /></Champ>
          <div>
            <span className="block text-sm font-semibold mb-1.5">Vous êtes</span>
            <Segment valeur={partie} onChange={setPartie} options={[{ v: "locataire", l: "Locataire" }, { v: "bailleur", l: "Propriétaire" }]} />
          </div>
        </Carte>
        <div className="grid md:grid-cols-2 gap-5">
          <ZoneDepot titre="Le bail" aide="Avec ses avenants s'il y en a." couleur="du"
            pieces={pieces.filter((p) => p.genre === "bail")} onAjout={(f) => ajouter(f, "bail")} onRetrait={retirer} />
          <ZoneDepot titre="Les décomptes de charges" aide="Un PDF par année, factures comprises si vous les avez." couleur="justif"
            pieces={pieces.filter((p) => p.genre !== "bail")} onAjout={(f) => ajouter(f, "decompte")} onRetrait={retirer} />
        </div>
        {erreur && <Alerte ton="erreur">{erreur}</Alerte>}
        {DEMO && <p className="text-[13px] text-gris">Démo : vos fichiers ne sont pas lus, un dossier fictif les remplace. Donnez juste un nom et cliquez sur Analyser.</p>}
        {!DEMO && moi?.ia_disponible && <p className="text-[13px] text-gris">Vos documents sont lus par une IA (Anthropic) pour en extraire les montants.</p>}
      </div>
    </div>
  );
}

function ZoneDepot({ titre, aide, couleur, pieces, onAjout, onRetrait }: {
  titre: string; aide: string; couleur: "du" | "justif"; pieces: Piece[];
  onAjout: (f: FileList | null) => void; onRetrait: (nom: string) => void;
}) {
  const entree = useRef<HTMLInputElement>(null);
  const [survol, setSurvol] = useState(false);
  const c = couleur === "du"
    ? { fond: "bg-du-fond", texte: "text-du", bord: "border-du" }
    : { fond: "bg-justif-fond", texte: "text-justif", bord: "border-justif-vif" };
  return (
    <section className={cx("rounded-2xl p-5 flex flex-col gap-3.5", c.fond)}>
      <h2 className="font-serif text-[20px] font-semibold">{titre}</h2>
      <p className="text-sm text-encre-2 -mt-1.5">{aide}</p>
      {pieces.length > 0 && (
        <ul className="flex flex-col gap-1.5">
          {pieces.map((p) => (
            <li key={p.fichier.name} className="flex items-center gap-2 bg-carte rounded-[10px] px-3 py-2">
              <Etat genre="ok"><span className="text-sm truncate max-w-[220px]" title={p.fichier.name}>{p.fichier.name}</span></Etat>
              <span className="ml-auto text-[13px] text-gris chiffres">{(p.fichier.size / 1024).toFixed(0)} Ko</span>
              <button onClick={() => onRetrait(p.fichier.name)} aria-label={`Retirer ${p.fichier.name}`}
                className="p-1.5 rounded-md text-gris hover:text-erreur hover:bg-erreur-fond cursor-pointer"><X className="size-4" /></button>
            </li>
          ))}
        </ul>
      )}
      <button type="button"
        onDragOver={(e) => { e.preventDefault(); setSurvol(true); }}
        onDragLeave={() => setSurvol(false)}
        onDrop={(e) => { e.preventDefault(); setSurvol(false); onAjout(e.dataTransfer.files); }}
        onClick={() => entree.current?.click()}
        className={cx("rounded-[12px] border-2 border-dashed px-4 py-5 text-center font-medium cursor-pointer transition", c.bord,
          survol ? "bg-carte" : "bg-carte/50 hover:bg-carte")}>
        Déposer des PDF ici ou <span className={cx("underline underline-offset-2", c.texte)}>parcourir</span>
        <span className="block text-[13px] font-normal text-gris mt-0.5">30 Mo maximum par fichier</span>
      </button>
      <input ref={entree} type="file" accept="application/pdf,.pdf" multiple hidden onChange={(e) => { onAjout(e.target.files); e.target.value = ""; }} />
    </section>
  );
}

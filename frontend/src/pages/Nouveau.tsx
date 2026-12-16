import { ArrowLeft, FileText, Sparkles, Upload, X } from "lucide-react";
import { useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, DEMO, ErreurApi } from "../api";
import { Alerte, Bouton, Carte, Champ, cx, Liste, Saisie, Segment } from "../components/ui";
import { useSession } from "../session";

type Genre = "bail" | "decompte" | "autre";
interface Piece { fichier: File; genre: Genre }

const devine = (nom: string): Genre => (/bail/i.test(nom) ? "bail" : "decompte");

export default function Nouveau() {
  const { moi } = useSession();
  const nav = useNavigate();
  const entree = useRef<HTMLInputElement>(null);
  const [reference, setReference] = useState("");
  const [client, setClient] = useState("");
  const [partie, setPartie] = useState<"locataire" | "bailleur">("locataire");
  const [pieces, setPieces] = useState<Piece[]>([]);
  const [survol, setSurvol] = useState(false);
  const [propriete, setPropriete] = useState("");
  const [perimetre, setPerimetre] = useState("");
  const [pinel, setPinel] = useState("auto");
  const [extracteur, setExtracteur] = useState(moi?.ia_disponible ? "ia" : "heuristique");
  const [erreur, setErreur] = useState("");
  const [charge, setCharge] = useState(false);

  function ajouter(fs: FileList | null) {
    if (!fs) return;
    const nouveaux = Array.from(fs).filter((f) => f.type === "application/pdf" || f.name.toLowerCase().endsWith(".pdf"));
    if (nouveaux.length < fs.length) setErreur("Seuls les fichiers PDF sont acceptés.");
    setPieces((p) => [...p, ...nouveaux.filter((n) => !p.some((x) => x.fichier.name === n.name))
      .map((f) => ({ fichier: f, genre: devine(f.name) }))]);
  }

  const aBail = pieces.some((p) => p.genre === "bail");
  const pret = reference.trim() && (DEMO || pieces.length > 0);

  async function creer() {
    setErreur(""); setCharge(true);
    const f = new FormData();
    f.set("reference", reference.trim());
    f.set("client", client.trim());
    f.set("partie", partie);
    f.set("regime_propriete", propriete);
    f.set("perimetre_bailleur", perimetre);
    f.set("regime_pinel", pinel);
    f.set("extracteur", extracteur);
    f.set("genres", JSON.stringify(Object.fromEntries(pieces.map((p) => [p.fichier.name, p.genre]))));
    pieces.forEach((p) => f.append("fichiers", p.fichier));
    try {
      const { id } = await api.creer(f);
      nav(`/dossiers/${id}`);
    } catch (x) {
      setErreur(x instanceof ErreurApi ? x.message : "Création impossible.");
      setCharge(false);
    }
  }

  return (
    <div className="mx-auto max-w-[1100px] px-6 py-10">
      <Link to="/" className="inline-flex items-center gap-1.5 text-sm text-gris hover:text-encre"><ArrowLeft className="size-4" /> Dossiers</Link>
      <h1 className="font-serif text-[32px] mt-3 mb-8">Nouveau dossier</h1>

      <div className="grid lg:grid-cols-[1fr_300px] gap-6 items-start">
        <div className="space-y-6">
          <Section num={1} titre="Le dossier">
            <div className="grid sm:grid-cols-2 gap-4">
              <Champ label="Référence *"><Saisie value={reference} onChange={(e) => setReference(e.target.value)} placeholder="ex. 2026-041 Boulangerie Martin" autoFocus /></Champ>
              <Champ label="Client"><Saisie value={client} onChange={(e) => setClient(e.target.value)} placeholder="Nom du client" /></Champ>
            </div>
            <div className="mt-4">
              <span className="block text-[13px] font-medium text-encre-2 mb-1.5">Vous défendez</span>
              <Segment valeur={partie} onChange={setPartie} options={[{ v: "locataire", l: "Le locataire" }, { v: "bailleur", l: "Le bailleur" }]} />
              <p className="text-xs text-gris mt-1.5">{partie === "locataire" ? "Les montants sont présentés comme récupérables." : "Les montants sont présentés comme un risque de restitution."}</p>
            </div>
          </Section>

          <Section num={2} titre="Les pièces" sous="Le bail et les décomptes annuels de charges, en PDF.">
            <div
              onDragOver={(e) => { e.preventDefault(); setSurvol(true); }}
              onDragLeave={() => setSurvol(false)}
              onDrop={(e) => { e.preventDefault(); setSurvol(false); ajouter(e.dataTransfer.files); }}
              onClick={() => entree.current?.click()}
              className={cx("rounded-xl border-2 border-dashed px-6 py-9 text-center cursor-pointer transition",
                survol ? "border-marine bg-marine/5" : "border-ligne hover:border-gris/40 hover:bg-papier")}
            >
              <span className="mx-auto grid place-items-center size-11 rounded-xl bg-ligne-2 mb-3"><Upload className="size-5 text-encre-2" /></span>
              <div className="text-sm font-medium">Glissez les PDF ici ou <span className="text-marine underline underline-offset-2">parcourez</span></div>
              <div className="text-xs text-gris mt-1">30 Mo maximum par fichier</div>
              <input ref={entree} type="file" accept="application/pdf,.pdf" multiple hidden onChange={(e) => { ajouter(e.target.files); e.target.value = ""; }} />
            </div>
            {pieces.length > 0 && (
              <ul className="mt-4 divide-y divide-ligne-2 border border-ligne rounded-xl">
                {pieces.map((p, i) => (
                  <li key={p.fichier.name} className="flex items-center gap-3 px-4 py-2.5">
                    <FileText className="size-4 text-gris shrink-0" />
                    <span className="text-sm truncate flex-1" title={p.fichier.name}>{p.fichier.name}</span>
                    <span className="text-xs text-gris chiffres">{(p.fichier.size / 1024).toFixed(0)} Ko</span>
                    <Liste value={p.genre} className="h-8 w-36 text-[13px]"
                      onChange={(e) => setPieces((l) => l.map((x, j) => j === i ? { ...x, genre: e.target.value as Genre } : x))}>
                      <option value="bail">Bail</option>
                      <option value="decompte">Décompte</option>
                      <option value="autre">Autre pièce</option>
                    </Liste>
                    <button onClick={() => setPieces((l) => l.filter((_, j) => j !== i))} className="p-1.5 rounded-md text-gris hover:text-du hover:bg-du-fond cursor-pointer" title="Retirer"><X className="size-4" /></button>
                  </li>
                ))}
              </ul>
            )}
            {pieces.length > 0 && !aBail && <Alerte ton="attention" className="mt-3">Aucun document n'est marqué comme bail. Vous pourrez saisir ses informations à la main.</Alerte>}
          </Section>

          <Section num={3} titre="La situation de l'immeuble" sous="Ces trois réponses changent les règles applicables. En cas de doute, laissez « je ne sais pas » : l'outil essaiera de le lire dans le bail.">
            <Question titre="L'immeuble est-il en copropriété ?">
              <Segment valeur={propriete} onChange={setPropriete} options={[
                { v: "copropriete", l: "Oui, copropriété" }, { v: "monopropriete", l: "Non, un seul propriétaire" }, { v: "", l: "Je ne sais pas" }]} />
            </Question>
            <Question titre="Que possède le bailleur dans l'immeuble ?">
              <Segment valeur={perimetre} onChange={setPerimetre} options={[
                { v: "lot_unique", l: "Seulement le local loué" }, { v: "plusieurs_lots", l: "Plusieurs lots" },
                { v: "immeuble_entier", l: "Tout l'immeuble" }, { v: "", l: "Je ne sais pas" }]} />
            </Question>
            <Question titre="Le bail a-t-il été signé ou renouvelé après la loi Pinel ?" aide="Par défaut, déduit des dates du bail (1er sept. et 5 nov. 2014).">
              <Segment valeur={pinel} onChange={setPinel} options={[
                { v: "auto", l: "Déduire des dates" }, { v: "apres", l: "Après" }, { v: "avant", l: "Avant" }]} />
            </Question>
          </Section>
        </div>

        <aside className="lg:sticky lg:top-6 space-y-4">
          <Carte className="p-5">
            <h3 className="font-medium text-sm mb-3">Lecture des documents</h3>
            <div className="space-y-2">
              <Choix actif={extracteur === "ia"} desactive={!moi?.ia_disponible} onClick={() => setExtracteur("ia")}
                titre={<><Sparkles className="size-3.5 text-or" /> Lecture intelligente</>}
                texte={moi?.ia_disponible ? "Pour les vrais documents (formats variés)." : "Non configurée sur ce serveur."} />
              <Choix actif={extracteur === "heuristique"} onClick={() => setExtracteur("heuristique")}
                titre="Lecture simple" texte="Sans IA, pour des documents au format standard." />
            </div>
            {extracteur === "ia" && <p className="text-[11.5px] text-gris mt-3 leading-relaxed">Le contenu des PDF est transmis à l'API Anthropic pour la lecture. Vérifiez votre accord de confidentialité.</p>}
          </Carte>
          {DEMO && <Alerte ton="info">Démo : les pièces ajoutées ne sont pas lues. Un dossier fictif est utilisé à leur place.</Alerte>}
          {erreur && <Alerte ton="erreur">{erreur}</Alerte>}
          <Bouton className="w-full h-11" disabled={!pret} charge={charge} onClick={creer}>Créer et lire les documents</Bouton>
          {!pret && <p className="text-xs text-gris text-center">Indiquez une référence et ajoutez au moins une pièce.</p>}
        </aside>
      </div>
    </div>
  );
}

function Section({ num, titre, sous, children }: { num: number; titre: string; sous?: string; children: React.ReactNode }) {
  return (
    <Carte className="p-6">
      <div className="flex gap-3 mb-5">
        <span className="grid place-items-center size-7 rounded-full bg-marine text-white text-xs font-semibold shrink-0">{num}</span>
        <div>
          <h2 className="font-serif text-xl leading-7">{titre}</h2>
          {sous && <p className="text-sm text-gris mt-0.5">{sous}</p>}
        </div>
      </div>
      {children}
    </Carte>
  );
}

function Question({ titre, aide, children }: { titre: string; aide?: string; children: React.ReactNode }) {
  return (
    <div className="py-3.5 border-t border-ligne-2 first:border-t-0 first:pt-0">
      <div className="text-sm font-medium mb-2">{titre}</div>
      {children}
      {aide && <p className="text-xs text-gris mt-1.5">{aide}</p>}
    </div>
  );
}

function Choix({ actif, desactive, onClick, titre, texte }: { actif: boolean; desactive?: boolean; onClick: () => void; titre: React.ReactNode; texte: string }) {
  return (
    <button type="button" disabled={desactive} onClick={onClick}
      className={cx("w-full text-left rounded-lg border px-3.5 py-2.5 transition cursor-pointer disabled:cursor-not-allowed disabled:opacity-50",
        actif ? "border-marine bg-marine/[0.04] ring-1 ring-marine" : "border-ligne hover:border-gris/40")}>
      <div className="text-sm font-medium flex items-center gap-1.5">{titre}</div>
      <div className="text-xs text-gris mt-0.5">{texte}</div>
    </button>
  );
}

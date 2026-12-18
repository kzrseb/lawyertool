import { Loader2 } from "lucide-react";
import type { Totaux } from "../api";
import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes } from "react";

const cx = (...c: (string | false | null | undefined)[]) => c.filter(Boolean).join(" ");
export { cx };

type Variante = "principal" | "secondaire" | "fantome" | "danger";
const VARIANTES: Record<Variante, string> = {
  principal: "bg-marine text-white hover:bg-marine-2",
  secondaire: "bg-carte text-encre border border-[#c9c1b3] hover:border-encre-2",
  fantome: "text-encre-2 hover:bg-ligne-2",
  danger: "text-erreur hover:bg-erreur-fond",
};

export function Bouton({ variante = "principal", charge, taille = "md", className, children, ...p }:
  ButtonHTMLAttributes<HTMLButtonElement> & { variante?: Variante; charge?: boolean; taille?: "sm" | "md" }) {
  return (
    <button
      {...p}
      disabled={p.disabled || charge}
      className={cx(
        "inline-flex items-center justify-center gap-2 rounded-[10px] font-semibold transition-colors",
        "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-marine",
        "disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer",
        taille === "sm" ? "h-9 px-3.5 text-sm" : "h-11 px-5 text-[15px]",
        VARIANTES[variante], className,
      )}
    >
      {charge && <Loader2 className="size-4 animate-spin" />}
      {children}
    </button>
  );
}

export function Carte({ className, children }: { className?: string; children: ReactNode }) {
  return <div className={cx("bg-carte rounded-2xl border border-ligne", className)}>{children}</div>;
}

export function Champ({ label, aide, erreur, children, className }:
  { label: string; aide?: ReactNode; erreur?: string; children: ReactNode; className?: string }) {
  return (
    <label className={cx("block", className)}>
      <span className="block text-sm font-semibold text-encre mb-1.5">{label}</span>
      {children}
      {aide && !erreur && <span className="block text-[13px] text-gris mt-1">{aide}</span>}
      {erreur && <span className="block text-[13px] text-erreur mt-1">{erreur}</span>}
    </label>
  );
}

const BASE_INPUT = "h-10 rounded-[10px] border border-[#b9b1a3] bg-carte px-3 text-[15px] text-encre placeholder:text-gris " +
  "focus:outline-none focus:border-marine focus:ring-3 focus:ring-marine/10 transition";

export function Saisie({ className, invalide, ...p }: InputHTMLAttributes<HTMLInputElement> & { invalide?: boolean }) {
  return <input {...p} className={cx(BASE_INPUT, !/\bw-/.test(className ?? "") && "w-full", invalide && "border-erreur ring-3 ring-erreur/10", className)} />;
}

export function Liste({ className, children, ...p }: SelectHTMLAttributes<HTMLSelectElement>) {
  return <select {...p} className={cx(BASE_INPUT, !/\bw-/.test(className ?? "") && "w-full", "pr-8 appearance-auto", className)}>{children}</select>;
}

export function Segment<T extends string>({ valeur, options, onChange, taille = "md" }:
  { valeur: T; options: { v: T; l: string; aide?: string }[]; onChange: (v: T) => void; taille?: "sm" | "md" }) {
  return (
    <div className="inline-flex flex-wrap gap-1 rounded-[12px] bg-papier-2 border border-ligne p-1">
      {options.map((o) => (
        <button
          type="button" key={o.v} title={o.aide} onClick={() => onChange(o.v)}
          className={cx(
            "rounded-md font-medium transition cursor-pointer",
            taille === "sm" ? "px-3 h-8 text-[13px]" : "px-3.5 h-9 text-sm",
            valeur === o.v ? "bg-marine text-white" : "text-encre-2 hover:text-encre hover:bg-carte",
          )}
        >{o.l}</button>
      ))}
    </div>
  );
}

export function Pastille({ className, children }: { className?: string; children: ReactNode }) {
  return <span className={cx("inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11.5px] font-medium whitespace-nowrap", className)}>{children}</span>;
}

export function Chargement({ plein, texte }: { plein?: boolean; texte?: string }) {
  return (
    <div className={cx("flex items-center justify-center gap-3 text-gris text-sm", plein ? "min-h-screen" : "py-16")}>
      <Loader2 className="size-5 animate-spin" /> {texte}
    </div>
  );
}

export function Alerte({ ton = "info", children, className }: { ton?: "info" | "attention" | "erreur"; children: ReactNode; className?: string }) {
  const t = { info: "bg-ambigu-fond text-ambigu border-ambigu/15", attention: "bg-justif-fond text-justif border-justif/20", erreur: "bg-erreur-fond text-erreur border-erreur/20" }[ton];
  return <div className={cx("rounded-xl border px-4 py-3 text-sm leading-relaxed", t, className)}>{children}</div>;
}

/** Statut : toujours une icône et un mot. */
export function Etat({ genre, children }: { genre: "ok" | "partiel" | "manquant" | "attente"; children: ReactNode }) {
  const icone = {
    ok: <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="7" fill="#2f8f5b" /><path d="M5 8.2l2 2 4-4.2" stroke="#fff" strokeWidth="1.6" fill="none" /></svg>,
    partiel: <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.2" stroke="#8c7bd1" strokeWidth="1.6" fill="none" /><path d="M8 1.8a6.2 6.2 0 0 1 0 12.4z" fill="#8c7bd1" /></svg>,
    manquant: <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.2" stroke="#b4423a" strokeWidth="1.6" fill="none" /><path d="M8 4.5v4.2M8 10.8v.4" stroke="#b4423a" strokeWidth="1.6" /></svg>,
    attente: <Loader2 className="size-4 animate-spin text-marine" />,
  }[genre];
  return <span className="inline-flex items-center gap-1.5 whitespace-nowrap">{icone}{children}</span>;
}

export const COULEURS_TYPES = { non_du: "#12695f", non_justifie: "#e8925a", ambigu: "#8c7bd1" } as const;

/** Barre de répartition non dû / non justifié / à trancher. */
export function Repartition({ totaux, hauteur = 10, className }: { totaux: Totaux | null; hauteur?: number; className?: string }) {
  const t = totaux ? totaux.non_du + totaux.non_justifie + totaux.ambigu : 0;
  if (!totaux || !t) return <span className="text-[13px] text-gris">{totaux ? "Rien à contester" : "Pas encore analysé"}</span>;
  const parts = (["non_du", "non_justifie", "ambigu"] as const).filter((k) => totaux[k] > 0);
  return (
    <span role="img" aria-label={`Non dû ${Math.round(totaux.non_du)} €, non justifié ${Math.round(totaux.non_justifie)} €, à trancher ${Math.round(totaux.ambigu)} €`}
      className={cx("flex gap-[3px] w-full", className)} style={{ height: hauteur }}>
      {parts.map((k) => <span key={k} className="rounded-[3px]" style={{ width: `${(totaux[k] / t) * 100}%`, background: COULEURS_TYPES[k] }} />)}
    </span>
  );
}

export function Legende({ className }: { className?: string }) {
  const l: [string, string][] = [[COULEURS_TYPES.non_du, "Non dû"], [COULEURS_TYPES.non_justifie, "Non justifié"], [COULEURS_TYPES.ambigu, "À trancher"]];
  return (
    <div className={cx("flex flex-wrap gap-4 text-[13px] text-gris", className)}>
      {l.map(([c, t]) => <span key={t} className="inline-flex items-center gap-1.5"><span className="size-2.5 rounded-[3px]" style={{ background: c }} />{t}</span>)}
    </div>
  );
}

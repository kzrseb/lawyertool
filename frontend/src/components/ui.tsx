import { Loader2 } from "lucide-react";
import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes } from "react";

const cx = (...c: (string | false | null | undefined)[]) => c.filter(Boolean).join(" ");
export { cx };

type Variante = "principal" | "secondaire" | "fantome" | "danger";
const VARIANTES: Record<Variante, string> = {
  principal: "bg-marine text-white hover:bg-marine-2 shadow-sm",
  secondaire: "bg-carte text-encre border border-ligne hover:border-gris/50 shadow-xs",
  fantome: "text-encre-2 hover:bg-ligne-2",
  danger: "text-du hover:bg-du-fond",
};

export function Bouton({ variante = "principal", charge, taille = "md", className, children, ...p }:
  ButtonHTMLAttributes<HTMLButtonElement> & { variante?: Variante; charge?: boolean; taille?: "sm" | "md" }) {
  return (
    <button
      {...p}
      disabled={p.disabled || charge}
      className={cx(
        "inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-colors",
        "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-marine",
        "disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer",
        taille === "sm" ? "h-8 px-3 text-[13px]" : "h-10 px-4 text-sm",
        VARIANTES[variante], className,
      )}
    >
      {charge && <Loader2 className="size-4 animate-spin" />}
      {children}
    </button>
  );
}

export function Carte({ className, children }: { className?: string; children: ReactNode }) {
  return <div className={cx("bg-carte rounded-xl border border-ligne shadow-[0_1px_2px_rgba(22,32,47,.04)]", className)}>{children}</div>;
}

export function Champ({ label, aide, erreur, children, className }:
  { label: string; aide?: ReactNode; erreur?: string; children: ReactNode; className?: string }) {
  return (
    <label className={cx("block", className)}>
      <span className="block text-[13px] font-medium text-encre-2 mb-1.5">{label}</span>
      {children}
      {aide && !erreur && <span className="block text-xs text-gris mt-1">{aide}</span>}
      {erreur && <span className="block text-xs text-du mt-1">{erreur}</span>}
    </label>
  );
}

const BASE_INPUT = "h-10 rounded-lg border border-ligne bg-carte px-3 text-sm text-encre placeholder:text-gris/60 " +
  "focus:outline-none focus:border-marine focus:ring-3 focus:ring-marine/10 transition";

export function Saisie({ className, invalide, ...p }: InputHTMLAttributes<HTMLInputElement> & { invalide?: boolean }) {
  return <input {...p} className={cx(BASE_INPUT, !/\bw-/.test(className ?? "") && "w-full", invalide && "border-du ring-3 ring-du/10", className)} />;
}

export function Liste({ className, children, ...p }: SelectHTMLAttributes<HTMLSelectElement>) {
  return <select {...p} className={cx(BASE_INPUT, !/\bw-/.test(className ?? "") && "w-full", "pr-8 appearance-auto", className)}>{children}</select>;
}

export function Segment<T extends string>({ valeur, options, onChange, taille = "md" }:
  { valeur: T; options: { v: T; l: string; aide?: string }[]; onChange: (v: T) => void; taille?: "sm" | "md" }) {
  return (
    <div className="inline-flex flex-wrap gap-1 rounded-lg bg-ligne-2 p-1">
      {options.map((o) => (
        <button
          type="button" key={o.v} title={o.aide} onClick={() => onChange(o.v)}
          className={cx(
            "rounded-md font-medium transition cursor-pointer",
            taille === "sm" ? "px-2.5 h-7 text-xs" : "px-3.5 h-8 text-[13px]",
            valeur === o.v ? "bg-carte text-encre shadow-sm" : "text-gris hover:text-encre",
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
  const t = { info: "bg-ambigu-fond text-ambigu border-ambigu/15", attention: "bg-justif-fond text-justif border-justif/20", erreur: "bg-du-fond text-du border-du/20" }[ton];
  return <div className={cx("rounded-lg border px-3.5 py-2.5 text-[13px] leading-relaxed", t, className)}>{children}</div>;
}

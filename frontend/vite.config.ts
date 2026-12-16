import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { fileURLToPath } from "node:url";

// `npm run build:demo` : démo autonome (données fictives, sans serveur) dans dist-demo/.
export default defineConfig(({ mode }) => {
  const demo = mode === "demo";
  return {
  base: demo ? "./" : "/",
  plugins: [react(), tailwindcss(), {
    name: "meta-demo",
    transformIndexHtml: (html: string) => demo ? html.replace("</title>", "</title>\n    <meta name=\"claude:search\" content=\"Démo cliquable d'un outil de contrôle des charges de baux commerciaux pour avocats. On parcourt des dossiers fictifs, on vérifie les données lues dans le bail et les décomptes, puis on retient ou écarte chaque charge non due, non justifiée ou ambiguë, avec son fondement juridique. Interface sobre bleu marine sur fond papier, façon logiciel métier.\">") : html,
  }],
  define: { "import.meta.env.VITE_DEMO": JSON.stringify(demo ? "1" : "0") },
  resolve: { alias: { "@demo": fileURLToPath(new URL(demo ? "./src/demo/api.ts" : "./src/demo/vide.ts", import.meta.url)) } },
  build: demo ? { outDir: "dist-demo", emptyOutDir: true } : { outDir: "../lawyertool/web/static", emptyOutDir: true },
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
  };
});

import { defineConfig, loadEnv } from "vite";

// Le front appelle l'API avec des chemins relatifs (./llm/ask, ./database/...).
// Le serveur Vite (dev ou preview, port 3000) les redirige vers le backend FastAPI,
// quel que soit le préfixe ajouté devant par un proxy (ex. /proxy/3000/ de la Webconsole).
const API_ROUTE = /\/(llm|database)\/|\/(health|openapi\.json)$/;

export default defineConfig(({ command, mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  const backend = env.BACKEND_URL || "http://localhost:8001";

  const apiProxy = {
    // Toute URL contenant /llm/, /database/ ou finissant par /health ou /openapi.json part
    // vers l'API, débarrassée de l'éventuel préfixe placé devant.
    "^/(.*/)?(llm|database)/|/(health|openapi\\.json)$": {
      target: backend,
      changeOrigin: true,
      rewrite: path => path.slice(path.search(API_ROUTE)),
    },
  };

  return {
    // Build : chemins relatifs, le site fonctionne sous n'importe quel préfixe.
    // Dev : préfixe à préciser dans BASE_PATH si la page est servie sous un sous-chemin
    // conservé par le proxy (ex. BASE_PATH=/absproxy/3000/).
    base: command === "build" ? "./" : env.BASE_PATH || "/",
    // strictPort : échoue clairement si le port 3000 est déjà pris, au lieu d'en changer en silence
    server: { port: 3000, strictPort: true, host: true, proxy: apiProxy },
    preview: { port: 3000, strictPort: true, host: true, proxy: apiProxy },
    build: { outDir: "dist", sourcemap: false },
  };
});

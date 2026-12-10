import { defineConfig, loadEnv } from "vite";

// En développement, Vite sert le front sur le port 3000 et redirige les routes de l'API
// (backend/main.py) vers le backend FastAPI, comme le fera Nginx en production.
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  const backend = env.BACKEND_URL || "http://localhost:8001";
  return {
    server: {
      port: 3000,
      host: true,
      proxy: {
        "/llm": backend,
        "/database": backend,
        "/openapi.json": backend,
      },
    },
    preview: { port: 3000, host: true },
    build: { outDir: "dist", sourcemap: false },
  };
});

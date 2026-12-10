/* Appels au backend FastAPI (backend/main.py). Les routes utilisées sont décrites dans docs/API.md. */
import { API_URL, ANSWER_TIMEOUT_S } from "../config.js";

export class ApiError extends Error {
  /**
   * code   : NETWORK | TIMEOUT | QUOTA | EMPTY | INVALID | NOT_FOUND | SERVER
   * detail : message renvoyé par le backend (champ « detail » de FastAPI), s'il y en a un
   */
  constructor(code, message, status, detail = "") {
    super(message || code);
    this.code = code;
    this.status = status;
    this.detail = detail;
  }
}

function codeFor(status, detail) {
  // 404 avec un message : /llm/ask n'a trouvé aucun document (RAG vide).
  // 404 « Not Found » : la route n'existe pas (mauvaise adresse d'API).
  if (status === 404) return detail && detail !== "Not Found" ? "EMPTY" : "NOT_FOUND";
  if (status === 422) return "INVALID";        // validation Pydantic (question vide ou trop longue)
  if (status === 429) return "QUOTA";          // quota du LLM dépassé
  if (status === 502 || status === 503) return "NETWORK";   // proxy qui n'atteint pas le backend
  if (status === 504) return "TIMEOUT";        // le LLM n'a pas répondu à temps
  return "SERVER";                              // 500 : erreur du LLM ou du serveur
}

async function request(path, { method = "GET", body, timeoutS = 10 } = {}) {
  let res;
  try {
    res = await fetch(API_URL + path, {
      method,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
      signal: AbortSignal.timeout(timeoutS * 1000),
    });
  } catch (e) {
    if (e.name === "TimeoutError" || e.name === "AbortError") throw new ApiError("TIMEOUT");
    throw new ApiError("NETWORK", e.message);
  }

  if (!res.ok) {
    let detail = "";
    try {
      const d = (await res.json()).detail;
      detail = typeof d === "string" ? d : "";
    } catch { /* corps vide ou non JSON */ }
    throw new ApiError(codeFor(res.status, detail), detail || `${res.status} ${res.statusText}`, res.status, detail);
  }
  return res.json();
}

/**
 * Pose une question au RAG + LLM : POST /llm/ask.
 * history : échanges précédents de la conversation, [{ role: "user" | "assistant", content }],
 *           pour que le LLM comprenne les questions de suivi.
 * Réponse : { answer, sources: [{ document_id, document_name, chunk_index, content_preview }], latency_ms }
 */
export async function askQuestion(question, history = []) {
  const t0 = performance.now();
  const r = await request("/llm/ask", { method: "POST", body: { question, history }, timeoutS: ANSWER_TIMEOUT_S });
  return {
    answer: r.result ?? "",
    sources: Array.isArray(r.sources) ? r.sources : [],
    latency_ms: Math.round(performance.now() - t0),
  };
}

/* Fiches des documents sources, gardées en mémoire pour ne les demander qu'une fois. */
const documents = new Map();

/** GET /database/document/get-by-id/{id} — null si la fiche n'est pas disponible. */
export function getDocument(id) {
  if (!documents.has(id)) {
    documents.set(id, request(`/database/document/get-by-id/${encodeURIComponent(id)}`)
      .then(r => r.result ?? null)
      .catch(() => null));
  }
  return documents.get(id);
}

/** Vérifie que le backend répond (schéma OpenAPI publié par FastAPI). */
export async function ping() {
  await request("/openapi.json", { timeoutS: 5 });
  return true;
}

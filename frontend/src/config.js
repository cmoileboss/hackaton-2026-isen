/* Configuration lue au moment de la compilation (fichier .env, voir .env.example). */

// Par défaut "." : l'API est appelée relativement à la page (./llm/ask), ce qui fonctionne
// derrière un proxy à préfixe comme celui de la Webconsole. Sinon, adresse ou préfixe explicite.
export const API_URL = (import.meta.env.VITE_API_URL || ".").replace(/\/$/, "");
export const ANSWER_TIMEOUT_S = Number(import.meta.env.VITE_ANSWER_TIMEOUT_S) || 150;

export const HEALTH_POLL_MS = 20_000;   // fréquence du contrôle de disponibilité du backend
export const MAX_CONVERSATIONS = 30;    // conversations gardées dans le navigateur
export const MAX_QUESTION_LENGTH = 2000; // limite fixée par QuestionRequest (backend/api/schemas.py)
export const HISTORY_EXCHANGES = 3;     // échanges (question + réponse) précédents envoyés au LLM

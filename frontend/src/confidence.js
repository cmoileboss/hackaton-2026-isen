/*
 * Indice de confiance estimé dans le front, à partir du texte de la réponse et de ses sources.
 *
 * Le backend ne renvoie pas de score : on s'appuie sur les règles imposées au LLM par le
 * prompt (backend/api/endpoints/llm_endpoints.py) :
 *   - répondre exactement « Je ne sais pas. » quand le contexte ne contient pas la réponse ;
 *   - citer les sources à la fin, au format « Sources : [nom_du_document] ».
 * et sur les formulations hésitantes du LLM. C'est une estimation, pas une mesure.
 */

export const LEVELS = { HIGH: "high", MEDIUM: "medium", LOW: "low", UNKNOWN: "unknown" };

// Seuils appliqués au score estimé (entre 0 et 1)
const HIGH_FROM = 0.8;
const MEDIUM_FROM = 0.5;

// Pénalités
const PENALTY_HEDGE = 0.3;        // par formulation hésitante (au plus 2 comptées)
const PENALTY_NO_CITATION = 0.25; // pas de ligne « Sources : »
const PENALTY_MISMATCH = 0.25;    // documents cités absents des sources renvoyées
const PENALTY_NO_SOURCES = 0.4;   // aucune source renvoyée

const UNKNOWN_ANSWER = /^\W*(je ne sais pas|i do ?n[o']?t know)\b/i;

// Formulations qui signalent une réponse incertaine ou incomplète (français et anglais).
// Les apostrophes droites et typographiques sont acceptées.
const HEDGE_PHRASES = [
  "il (?:me )?sembl(?:e|erait)", "semble-t-il", "probablement", "sans doute", "peut-être",
  "pourrai(?:t|ent)", "il est possible", "je (?:ne )?suis pas (?:sûr|certain)e?",
  "(?:n['’]est|ne sont) pas (?:précisé|mentionné|indiqué|détaillé|spécifié)e?s?",
  "ne (?:précise|mentionne|indique|détaille) pas", "(?:pas|aucune) d['’]informations?",
  "aucune information", "pas explicitement", "ne figure pas", "à vérifier", "je ne sais pas",
  "it (?:seems|appears)", "probably", "might", "not (?:specified|mentioned|stated)",
];
// \b ne gère pas les lettres accentuées en JavaScript : on borne les mots avec \p{L}
const HEDGES = HEDGE_PHRASES.map(p => new RegExp(`(?<!\\p{L})(?:${p})(?!\\p{L})`, "iu"));

const normalize = s => String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
const withoutExtension = name => name.replace(/\.[a-z0-9]{2,5}$/, "");

/**
 * @param {string} answer  texte de la réponse du LLM
 * @param {Array} sources  sources renvoyées par /llm/ask
 * @returns {{ level: string, reasons: string[] }}
 *   level   : high | medium | low | unknown (« je ne sais pas »)
 *   reasons : clés de traduction expliquant une confiance réduite
 */
export function estimateConfidence(answer, sources = []) {
  const text = String(answer || "").trim();
  if (!text) return { level: LEVELS.LOW, reasons: ["confEmpty"] };
  if (UNKNOWN_ANSWER.test(text)) return { level: LEVELS.UNKNOWN, reasons: [] };

  let score = 1;
  const reasons = [];

  const hedges = HEDGES.filter(re => re.test(text)).length;
  if (hedges) {
    score -= Math.min(hedges, 2) * PENALTY_HEDGE;
    reasons.push("confHedging");
  }

  if (!sources.length) {
    score -= PENALTY_NO_SOURCES;
    reasons.push("confNoSources");
  }

  const citation = text.match(/sources?\s*:\s*(.+)$/im);
  if (!citation) {
    score -= PENALTY_NO_CITATION;
    reasons.push("confNoCitation");
  } else {
    // Les noms de documents ne sont renvoyés que par les versions récentes du backend
    const names = sources.map(s => normalize(s.document_name)).filter(n => n && n !== "nom inconnu");
    const cited = normalize(citation[1]);
    if (names.length && !names.some(n => cited.includes(n) || cited.includes(withoutExtension(n)))) {
      score -= PENALTY_MISMATCH;
      reasons.push("confCitationMismatch");
    }
  }

  const level = score >= HIGH_FROM ? LEVELS.HIGH : score >= MEDIUM_FROM ? LEVELS.MEDIUM : LEVELS.LOW;
  return { level, reasons };
}

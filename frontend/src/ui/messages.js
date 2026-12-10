/* Rendu des messages : question de l'utilisateur, réponse avec ses sources, erreur. */
import { getDocument } from "../api/client.js";
import { estimateConfidence, LEVELS } from "../confidence.js";
import { t, has } from "../i18n/index.js";
import { $, $$, esc } from "../utils/dom.js";

export function userMessage(text) {
  const el = document.createElement("div");
  el.className = "msg user";
  el.innerHTML = `<div class="bubble">${esc(text)}</div>`;
  return el;
}

export function thinkingMessage() {
  const el = document.createElement("div");
  el.className = "msg bot";
  el.innerHTML = `<div class="thinking" role="status" aria-label="${esc(t("thinking"))}"><span></span><span></span><span></span></div>`;
  return el;
}

/**
 * Message de l'assistant.
 * m.kind : "answer" (réponse du LLM) ou "error".
 * handlers : { onRetry(m) }
 */
export function botMessage(m, { onRetry }) {
  const el = document.createElement("div");
  el.className = "msg bot";
  const d = m.data || {};
  const isAnswer = m.kind === "answer";
  const confidence = isAnswer ? estimateConfidence(d.answer, d.sources) : null;

  const body = isAnswer ? answerBody(d, confidence) : errorBody(d);

  el.innerHTML = `<div class="content">${body}
    <div class="meta">
      ${isAnswer ? confidenceBadge(confidence) : ""}
      ${isAnswer && d.latency_ms != null ? `<span>${(d.latency_ms / 1000).toFixed(1)} s</span>` : ""}
      ${isAnswer ? `<span class="actions"><button class="link-btn" data-copy>${esc(t("copy"))}</button></span>` : ""}
    </div></div>`;

  $$(".source", el).forEach(btn => btn.addEventListener("click", () => {
    const open = btn.getAttribute("aria-expanded") === "true";
    btn.setAttribute("aria-expanded", String(!open));
    btn.nextElementSibling.hidden = open;
  }));
  $("[data-copy]", el)?.addEventListener("click", e => {
    navigator.clipboard?.writeText(d.answer || "");
    e.target.textContent = t("copied");
  });
  $("[data-retry]", el)?.addEventListener("click", () => { el.remove(); onRetry(m); });

  fillDocumentNames(el);
  return el;
}

/** Réponse du LLM, avec un avertissement si elle est peu certaine. */
function answerBody(d, confidence) {
  // « Je ne sais pas » : la documentation ne contient pas la réponse
  if (confidence.level === LEVELS.UNKNOWN) {
    return `<div class="note warn"><strong>${esc(t("unknownTitle"))}</strong><span>${esc(t("unknownText"))}</span></div>
      ${sources(d.sources, t("closestSources"))}`;
  }
  const warning = confidence.level === LEVELS.LOW
    ? `<div class="note warn"><strong>${esc(t("lowConfTitle"))}</strong><span>${esc(t("lowConfText"))}</span>
        ${confidence.reasons.length ? `<ul class="reasons">${confidence.reasons.map(r => `<li>${esc(t(r))}</li>`).join("")}</ul>` : ""}</div>`
    : "";
  return `<div class="answer">${formatAnswer(d.answer)}</div>${warning}${sources(d.sources)}`;
}

/** Pastille de confiance affichée sous la réponse ; le détail des raisons est en infobulle. */
function confidenceBadge(confidence) {
  const label = t("conf_" + confidence.level);
  const tip = [t("confTitle"), ...confidence.reasons.map(r => "• " + t(r))].join("\n");
  return `<span class="conf ${confidence.level}" title="${esc(tip)}"><span class="dot"></span>${esc(label)}</span>`;
}

function errorBody(d) {
  // Aucun document trouvé : ce n'est pas une panne, la documentation ne couvre pas la question
  if (d.code === "EMPTY") {
    return `<div class="note warn"><strong>${esc(t("emptyTitle"))}</strong><span>${esc(t("err_EMPTY"))}</span>
      ${d.detail ? `<span class="muted">${esc(d.detail)}</span>` : ""}</div>`;
  }
  const message = has("err_" + d.code) ? t("err_" + d.code) : t("err_SERVER");
  return `<div class="note danger"><strong>${esc(t("err_title"))}</strong><span>${esc(message)}</span>
    ${d.detail ? `<span class="muted">${esc(d.detail)}</span>` : ""}
    <div class="row"><button class="btn btn-ghost" data-retry>${esc(t("retry"))}</button></div></div>`;
}

/** Liste des passages utilisés par le LLM (sources renvoyées par /llm/ask). */
function sources(list, title = t("sources")) {
  if (!list?.length) return `<p class="muted">${esc(t("noSources"))}</p>`;
  return `<div class="sources-title">${esc(title)}</div><div class="sources">${list.map((s, i) => `
    <button class="source" aria-expanded="false">
      <span class="n">${i + 1}</span>
      <span class="sec"><span class="doc" data-doc-id="${esc(s.document_id)}">${esc(s.document_name && s.document_name !== "nom inconnu" ? s.document_name : t("documentN", { id: s.document_id }))}</span>
        — ${esc(t("passageN", { n: Number(s.chunk_index) + 1 }))}<span class="doc-meta" data-doc-meta="${esc(s.document_id)}"></span></span>
    </button>
    <div class="src-excerpt" hidden>${esc(s.content_preview || "")}</div>`).join("")}</div>`;
}

/** Remplace « Document n°X » par le nom du fichier, sa référence et le véhicule concerné. */
function fillDocumentNames(el) {
  const ids = new Set($$("[data-doc-id]", el).map(n => n.dataset.docId));
  ids.forEach(async id => {
    const doc = await getDocument(id);
    if (!doc) return;
    $$(`[data-doc-id="${CSS.escape(id)}"]`, el).forEach(n => { n.textContent = doc.filename || n.textContent; });
    const ref = [doc.reference_code, doc.revision ? `${t("revision")} ${doc.revision}` : "", doc.vehicle].filter(Boolean).join(" · ");
    if (ref) $$(`[data-doc-meta="${CSS.escape(id)}"]`, el).forEach(n => { n.textContent = ` · ${ref}`; });
  });
}

/**
 * Texte de la réponse. Le LLM écrit en Markdown : on garde l'essentiel (gras, code,
 * titres, listes) sans jamais injecter de HTML venant de la réponse.
 */
function formatAnswer(text) {
  return esc(text || "")
    .replace(/^#{1,6}\s+(.+)$/gm, "<strong>$1</strong>")
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/`([^`\n]+)`/g, "<code>$1</code>")
    .replace(/^(\s*)[-*]\s+/gm, "$1• ");
}

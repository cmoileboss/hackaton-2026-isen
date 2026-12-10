/* Conversation : envoi des questions, affichage des réponses et reprise sur erreur. */
import { askQuestion } from "../api/client.js";
import { HISTORY_EXCHANGES, MAX_QUESTION_LENGTH } from "../config.js";
import { state } from "../state.js";
import { t } from "../i18n/index.js";
import { $, $$, esc } from "../utils/dom.js";
import * as history from "./history.js";
import { refreshHealth } from "./health.js";
import { userMessage, botMessage, thinkingMessage } from "./messages.js";
import { toast } from "./toast.js";

const thread = () => $("#threadInner");
const input = () => $("#input");
const handlers = { onRetry: retry };

export function showConversation(id) {
  history.setCurrentId(id);
  history.renderHistory();
  thread().innerHTML = "";
  const conv = history.current();
  if (!conv) return renderWelcome();
  conv.messages.forEach(m => thread().append(m.role === "user" ? userMessage(m.content) : botMessage(m, handlers)));
  scrollDown(false);
}

function renderWelcome() {
  thread().innerHTML = `
    <div class="welcome">
      <h2>${esc(t("welcomeTitle"))} <span class="serif">${esc(t("welcomeTitle2"))}</span></h2>
      <p>${esc(t("welcomeText"))}</p>
      <div class="suggestions">${["sugg1", "sugg2", "sugg3"].map(k => `<button class="suggestion">${esc(t(k))}</button>`).join("")}</div>
    </div>`;
  $$(".suggestion").forEach(b => b.addEventListener("click", () => send(b.textContent)));
}

async function send(text) {
  text = (text || "").trim();
  if (!text || state.busy) return;
  if (text.length > MAX_QUESTION_LENGTH) return toast(t("tooLong", { max: MAX_QUESTION_LENGTH }));
  input().value = "";
  autoGrow();

  let conv = history.current();
  if (!conv) {
    conv = history.create(text);
    thread().innerHTML = "";
  }
  conv.messages.push({ role: "user", content: text });
  thread().append(userMessage(text));
  history.renderHistory();
  history.save();
  await answer(conv, text);
}

async function answer(conv, question) {
  setBusy(true);
  const wait = thinkingMessage();
  thread().append(wait);
  scrollDown();

  let msg;
  try {
    // Échanges précédents : tous les messages sauf la question en cours, la dernière de la liste
    const data = await askQuestion(question, previousExchanges(conv.messages.slice(0, -1)));
    msg = { role: "assistant", kind: "answer", question, data };
  } catch (err) {
    msg = { role: "assistant", kind: "error", question, data: { code: err.code || "SERVER", detail: err.detail || "" } };
    if (err.code === "NETWORK") refreshHealth();
  }

  wait.remove();
  conv.messages.push(msg);
  history.save();
  if (history.getCurrentId() === conv.id) {
    thread().append(botMessage(msg, handlers));
    scrollDown();
  }
  setBusy(false);
  input().focus();
}

/**
 * Historique envoyé au backend : les derniers échanges complets (question + réponse du LLM),
 * au format { role, content } attendu par QuestionRequest.history (backend/api/schemas.py).
 * Les questions restées sans réponse (erreur, serveur injoignable) ne sont pas envoyées.
 */
function previousExchanges(messages) {
  const exchanges = [];
  messages.forEach((m, i) => {
    const reply = messages[i + 1];
    if (m.role === "user" && reply?.kind === "answer" && reply.data?.answer) {
      exchanges.push({ role: "user", content: m.content }, { role: "assistant", content: reply.data.answer });
    }
  });
  return exchanges.slice(-HISTORY_EXCHANGES * 2);
}

function retry(m) {
  const conv = history.current();
  if (!conv || state.busy) return;
  const i = conv.messages.indexOf(m);
  if (i >= 0) conv.messages.splice(i, 1);
  answer(conv, m.question);
}

function setBusy(busy) {
  state.busy = busy;
  updateSend();
}

function autoGrow() {
  const el = input();
  el.style.height = "auto";
  el.style.height = Math.min(el.scrollHeight, 200) + "px";
  el.style.overflowY = el.scrollHeight > 200 ? "auto" : "hidden";
  updateSend();
}

const updateSend = () => { $("#send").disabled = state.busy || !input().value.trim(); };

function scrollDown(smooth = true) {
  const el = $("#thread");
  el.scrollTo({ top: el.scrollHeight, behavior: smooth ? "smooth" : "auto" });
}

export function bindChat() {
  input().maxLength = MAX_QUESTION_LENGTH;
  input().addEventListener("input", autoGrow);
  input().addEventListener("keydown", e => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(input().value); }
  });
  $("#form").addEventListener("submit", e => { e.preventDefault(); send(input().value); });

  $("#convs").addEventListener("click", e => {
    const b = e.target.closest("button[data-id]");
    if (b && !state.busy) showConversation(b.dataset.id);
  });
  $("#newChat").addEventListener("click", () => {
    if (state.busy) return;
    showConversation(null);
    input().focus();
  });
  $("#exportPdf").addEventListener("click", () => {
    if (!history.current()) return toast(t("nothingToExport"));
    window.print();
  });
}

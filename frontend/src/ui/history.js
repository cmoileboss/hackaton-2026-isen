/* Conversations, gardées dans le navigateur (localStorage). */
import { MAX_CONVERSATIONS } from "../config.js";
import { t } from "../i18n/index.js";
import { $, esc } from "../utils/dom.js";

const STORAGE_KEY = "convs";

function load() {
  try { return JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]"); }
  catch { return []; }
}

let convs = load();
let currentId = null;

export const current = () => convs.find(c => c.id === currentId) ?? null;
export const getCurrentId = () => currentId;
export const setCurrentId = id => { currentId = id; };

export function save() {
  convs = convs.slice(-MAX_CONVERSATIONS);
  try { localStorage.setItem(STORAGE_KEY, JSON.stringify(convs)); } catch { /* stockage plein */ }
}

/** Crée une conversation à partir de sa première question et la rend courante. */
export function create(firstQuestion) {
  const conv = {
    id: "c" + Date.now(),
    title: firstQuestion.length > 60 ? firstQuestion.slice(0, 58) + "…" : firstQuestion,
    createdAt: new Date().toISOString(),
    messages: [],
  };
  convs.push(conv);
  currentId = conv.id;
  return conv;
}

export function renderHistory() {
  const list = [...convs].reverse();
  $("#convs").innerHTML = list.length
    ? list.map(c => `<li><button data-id="${esc(c.id)}" title="${esc(c.title)}"
        ${c.id === currentId ? 'aria-current="true"' : ""}>${esc(c.title)}</button></li>`).join("")
    : `<li class="none">${esc(t("noHistory"))}</li>`;
}

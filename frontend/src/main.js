/* Point d'entrée du front. */
import "@fontsource/inter/latin-400.css";
import "@fontsource/inter/latin-500.css";
import "@fontsource/inter/latin-600.css";
import "@fontsource/instrument-serif/latin-400-italic.css";
import "./styles/main.css";

import { getLang, setLang, applyI18n, t } from "./i18n/index.js";
import { $ } from "./utils/dom.js";
import { bindChat, showConversation } from "./ui/chat.js";
import { renderHealth, startHealthPolling } from "./ui/health.js";
import { getCurrentId } from "./ui/history.js";

function bindLanguage() {
  $("#langToggle").addEventListener("click", () => {
    setLang(getLang() === "fr" ? "en" : "fr");
    $("#langToggle").textContent = t("langToggle");
    renderHealth();
    showConversation(getCurrentId());
  });
}

function init() {
  applyI18n();
  $("#langToggle").textContent = t("langToggle");
  bindChat();
  bindLanguage();
  showConversation(null);
  startHealthPolling();
  $("#input").focus();
}

init();

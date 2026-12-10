/* Disponibilité du backend : voyant dans la barre latérale et bandeau d'alerte. */
import { ping } from "../api/client.js";
import { HEALTH_POLL_MS } from "../config.js";
import { state } from "../state.js";
import { t } from "../i18n/index.js";
import { $, esc } from "../utils/dom.js";

export async function refreshHealth() {
  try {
    await ping();
    state.online = true;
  } catch {
    state.online = false;
  }
  renderHealth();
}

export function startHealthPolling() {
  refreshHealth();
  setInterval(refreshHealth, HEALTH_POLL_MS);
}

export function renderHealth() {
  const cls = state.online === true ? "ok" : state.online === false ? "down" : "warn";
  const label = state.online === true ? t("online") : state.online === false ? t("offline") : t("checking");
  $("#health").innerHTML = `<span class="health-item"><span class="dot ${cls}"></span><span class="lbl">${esc(label)}</span></span>`;

  $("#globalBanner").innerHTML = state.online === false
    ? `<div class="banner"><span class="dot down"></span>${esc(t("bannerOffline"))}</div>`
    : "";
}

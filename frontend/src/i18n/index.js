/* Traduction de l'interface (français par défaut, anglais en option). */
import fr from "./fr.js";
import en from "./en.js";

const DICTS = { fr, en };
let lang = localStorage.getItem("lang") === "en" ? "en" : "fr";

export const getLang = () => lang;

/** Texte traduit ; {nom} est remplacé par vars.nom. */
export function t(key, vars = {}) {
  const s = DICTS[lang][key] ?? fr[key] ?? key;
  return s.replace(/\{(\w+)\}/g, (_, v) => vars[v] ?? "");
}

/** true si la clé existe (utile pour les libellés de catégories inconnues). */
export const has = key => key in DICTS[lang] || key in fr;

export function setLang(next) {
  lang = next === "en" ? "en" : "fr";
  localStorage.setItem("lang", lang);
  applyI18n();
}

/** Remplit les éléments marqués data-i18n, data-i18n-ph (placeholder) et data-i18n-aria. */
export function applyI18n(root = document) {
  document.documentElement.lang = lang;
  root.querySelectorAll("[data-i18n]").forEach(el => { el.textContent = t(el.dataset.i18n); });
  root.querySelectorAll("[data-i18n-ph]").forEach(el => { el.placeholder = t(el.dataset.i18nPh); });
  root.querySelectorAll("[data-i18n-aria]").forEach(el => { el.setAttribute("aria-label", t(el.dataset.i18nAria)); });
}

/* Message bref affiché en bas de l'écran. */
import { $ } from "../utils/dom.js";

let timer;

export function toast(message) {
  const el = $("#toast");
  $("div", el).textContent = message;
  el.classList.add("show");
  clearTimeout(timer);
  timer = setTimeout(() => el.classList.remove("show"), 3000);
}

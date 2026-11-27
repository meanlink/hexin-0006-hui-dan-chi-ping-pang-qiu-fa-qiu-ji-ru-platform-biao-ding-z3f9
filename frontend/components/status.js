import {esc, flash} from "/ui.js";
import {coordinate, feedLabels, mountLabels, states} from "../counter.js";

export function status(state) {
  return `<span class="profile-state s-${esc(state)}">${esc(states[state] || state)}</span>`;
}

export function settings(row) {
  return `<dl class="dial-readout">
    <div><dt>轮速</dt><dd>${row.rpm} rpm</dd></div>
    <div><dt>俯仰</dt><dd>${row.tilt}°</dd></div>
    <div><dt>机位</dt><dd>${mountLabels[row.mount_point]}</dd></div>
    <div><dt>出球</dt><dd>${feedLabels[row.feed]}</dd></div></dl>`;
}

export function heading(title, subtitle) {
  return `<header class="bounce-heading"><div><p>望江乒训站</p><h1>${title}</h1></div><span>${subtitle}</span></header>`;
}

export async function action(button, target, callback) {
  if (button.disabled) return;
  button.disabled = true;
  flash(target, "处理中…");
  try {
    await callback();
    flash(target, "");
  } catch(error) {
    flash(target, error.message, "error");
  } finally {
    button.disabled = false;
  }
}

export const point = row => `${coordinate(row.observed_x)} / ${coordinate(row.observed_y)} cm`;

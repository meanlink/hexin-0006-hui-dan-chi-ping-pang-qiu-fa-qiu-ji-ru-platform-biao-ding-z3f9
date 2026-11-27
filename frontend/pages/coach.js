import {can, esc} from "/ui.js";
import {dateLabel} from "../counter.js";
import {action, heading, settings, status} from "../components/status.js";
import {handPreset, loadProfiles, retirePreset} from "../workbench.js";

function receipt(row) {
  return `<article class="coach-ticket">
    <header><div><h3>${esc(row.training_group)}</h3><span>${esc(row.code)} · ${esc(row.zone_code)}</span></div>${status(row.state)}</header>
    ${settings(row)}
    ${row.locked_at ? `<p>锁定：${dateLabel(row.locked_at)} · ${esc(row.locked_by)}</p>` : ""}
    ${row.received_by ? `<p>接手：${esc(row.received_by)} · ${dateLabel(row.received_at)}</p>` : ""}
    ${row.state === "locked" && can("operator","admin") ? `<form data-hand="${esc(row.code)}">
      <label>接手教练<input name="coach" minlength="2" maxlength="80" required placeholder="球馆 周教练"></label>
      <button type="submit">登记交接</button></form>` : ""}
    ${row.state !== "retired" && can("admin") ? `<button class="quiet" type="button" data-retire="${esc(row.code)}">退役此档</button>` : ""}
    <p role="status" data-status hidden></p></article>`;
}

export async function coachPage(root) {
  const rows = await loadProfiles();
  const queued = rows.filter(row => row.state === "locked");
  const archive = rows.filter(row => row.state !== "locked");
  root.innerHTML = `<div class="bounce coach-page">${heading("教练交接", "同组同区保留一个生效预设")}
    <div class="coach-layout"><section class="court-side"><h2>待交预设</h2>
    ${queued.map(receipt).join("") || '<p>当前没有待交的预设。训练档完成复测并锁定后在这里签收。</p><a href="#dial">前往档位配球 →</a>'}
    </section><section class="court-side"><h2>预设档案</h2>${archive.map(receipt).join("") || '<p>暂无训练档案。</p>'}</section></div></div>`;
  root.querySelectorAll("[data-hand]").forEach(form => {
    form.onsubmit = event => {
      event.preventDefault();
      action(event.submitter, form.closest(".coach-ticket"), async () => {
        await handPreset(form.dataset.hand,new FormData(form).get("coach"));
        await coachPage(root);
      });
    };
  });
  root.querySelectorAll("[data-retire]").forEach(button => {
    button.onclick = () => action(button, button.closest(".coach-ticket"), async () => {
      await retirePreset(button.dataset.retire);
      await coachPage(root);
    });
  });
}

import {can, esc} from "/ui.js";
import {dateLabel, isStaleProfile} from "../counter.js";
import {action, heading, settings, status} from "../components/status.js";
import {handPreset, loadProfiles, retirePreset} from "../workbench.js";

function usedSweeps(row) {
  const used = row.sweeps || row.used_sweeps || [];
  if (!used.length) return "";
  return `<details class="used-sweeps-details" data-used-sweeps data-count="${used.length}">
    <summary>本档实际使用 ${used.length} 组参考扫档</summary>
    <p class="sweep-chips">${used.map(code => `<code data-used-sweep="${esc(code)}">${esc(code)}</code>`).join("")}</p>
  </details>`;
}

function receipt(row) {
  const stale = isStaleProfile(row);
  return `<article class="coach-ticket ${stale ? "ticket-stale" : ""}" data-profile-code="${esc(row.code)}">
    <header><div><h3>${esc(row.training_group)}</h3><span>${esc(row.code)} · ${esc(row.zone_code)}</span></div>${status(row.state)}</header>
    ${stale ? `<p class="stale-banner" role="alert" data-profile-stale><strong>此荐档已因参考扫档撤出而失效。</strong>${esc(row.stale_reason || "请勿交接，应重新搜索并标定。")}</p>` : ""}
    ${settings(row)}
    ${usedSweeps(row)}
    ${row.locked_at ? `<p>锁定：${dateLabel(row.locked_at)} · ${esc(row.locked_by)}</p>` : ""}
    ${row.received_by ? `<p>接手：${esc(row.received_by)} · ${dateLabel(row.received_at)}</p>` : ""}
    ${row.state === "locked" && !stale && can("operator","admin") ? `<form data-hand="${esc(row.code)}">
      <label>接手教练<input name="coach" minlength="2" maxlength="80" required placeholder="球馆 周教练"></label>
      <button type="submit">登记交接</button></form>` : ""}
    ${row.state !== "retired" && can("admin") ? `<button class="quiet" type="button" data-retire="${esc(row.code)}">${stale ? "清理此失效档（退役）" : "退役此档"}</button>` : ""}
    <p role="status" data-status hidden></p></article>`;
}

export async function coachPage(root) {
  const rows = await loadProfiles();
  const queued = rows.filter(row => row.state === "locked" && !isStaleProfile(row));
  const archive = rows.filter(row => !(row.state === "locked" && !isStaleProfile(row)));
  root.innerHTML = `<div class="bounce coach-page">${heading("教练交接", "同组同区保留一个生效预设；失效荐档需重算")}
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

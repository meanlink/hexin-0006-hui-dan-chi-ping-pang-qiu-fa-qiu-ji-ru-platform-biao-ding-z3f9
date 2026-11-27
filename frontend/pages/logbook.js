import {can, esc, table} from "/ui.js";
import {coordinate, dateLabel, feedLabels, mountLabels} from "../counter.js";
import {loadTrials, restoreSweep, withdrawSweep} from "../workbench.js";
import {action, heading} from "../components/status.js";

function coverageBanner(ref) {
  if (ref.insufficient_samples) {
    return `<p class="sample-warning" role="alert" data-sample-warning>
      <strong>缺样：</strong>撤出后在训参考扫档仅剩
      <strong data-active-count>${ref.active_sweeps}</strong> 组，不满
      ${ref.minimum_sweeps || 20} 组，无法拟合荐档；请恢复部分扫档或补录后再搜索。</p>`;
  }
  return `<p class="coverage-note" data-coverage>在训参考扫档
    <strong data-active-count>${ref.active_sweeps ?? ref.sweeps}</strong> / ${ref.sweeps} 组
    · 已撤出 ${ref.withdrawn_sweeps ?? 0} 组 · 满 20 组即可荐档</p>`;
}

function pointCell(group) {
  const balls = group.observations || [];
  if (!balls.length) return "—";
  return `<ul class="sweep-points">${balls.map((row, index) =>
    `<li title="${esc(row.code)}"><span class="ball-index">${index + 1}号球</span>
      ${coordinate(row.observed_x)} / ${coordinate(row.observed_y)} cm</li>`).join("")}</ul>`;
}

function sweepRow(group) {
  const withdrawn = group.withdrawn;
  const admin = can("admin");
  const actionCell = withdrawn
    ? (admin
      ? `<button type="button" class="quiet" data-restore-sweep="${esc(group.sweep_code)}"
           aria-label="恢复 ${esc(group.sweep_code)} 参加训练">恢复入训</button>`
      : '<span class="muted">已撤出</span>')
    : (admin
      ? `<button type="button" class="warn-quiet" data-withdraw-sweep="${esc(group.sweep_code)}"
           aria-label="撤出训练 ${esc(group.sweep_code)}">撤出训练</button>`
      : '<span class="muted">—</span>');
  return `<tr data-sweep-code="${esc(group.sweep_code)}" class="${withdrawn ? "row-withdrawn" : "row-active"}">
    <td><strong>${esc(group.sweep_code)}</strong><span class="muted"> · ${group.ball_count} 球</span></td>
    <td>${group.rpm} rpm · ${group.tilt}°<br><span class="muted">${esc(mountLabels[group.mount_point] || group.mount_point)} · ${esc(feedLabels[group.feed] || group.feed)}</span></td>
    <td>${pointCell(group)}</td>
    <td>${withdrawn
      ? '<span class="tag tag-off" data-sweep-state="withdrawn">已撤出训练</span>'
      : '<span class="tag tag-on" data-sweep-state="active">在训</span>'}
      ${withdrawn && group.withdrawn_by ? `<br><span class="muted small">${esc(group.withdrawn_by)}</span>` : ""}</td>
    <td>${actionCell}</td>
  </tr>`;
}

export async function logbookPage(root) {
  const data = await loadTrials();
  const ui = {query: "", status: "all", kind: "all"};

  function draw() {
    const ref = data.reference;
    const repeats = data.recent.filter(row => row.profile_code).length;
    const groups = (data.sweeps || []).filter(group => {
      if (ui.status === "active" && group.withdrawn) return false;
      if (ui.status === "withdrawn" && !group.withdrawn) return false;
      if (ui.query && !group.sweep_code.toLowerCase().includes(ui.query.toLowerCase())) return false;
      return true;
    });
    const rows = data.recent.filter(row =>
      ui.kind === "all" || (ui.kind === "repeats" ? row.profile_code : !row.profile_code));

    root.innerHTML = `<div class="bounce logbook-page">${heading("发球落点簿", "整组撤出错误参考扫档，原始落点始终可查")}
      <div class="log-strip log-strip-wide">
        <div><strong>${ref.sweeps}</strong><span>参考扫档组</span></div>
        <div><strong data-strip-active>${ref.active_sweeps ?? ref.sweeps}</strong><span>在训扫档组</span></div>
        <div><strong data-strip-withdrawn>${ref.withdrawn_sweeps ?? 0}</strong><span>已撤出组</span></div>
        <div><strong>${ref.samples}</strong><span>原始参考落点</span></div>
        <div><strong>${repeats}</strong><span>近期重复球</span></div>
      </div>
      ${coverageBanner(ref)}
      <section class="log-panel sweep-panel" data-sweep-panel>
        <div class="log-toolbar"><h2>参考扫档组 · 撤出训练</h2>
          <label>搜索组号<input id="sweep-search" type="search" placeholder="如 SV-001" value="${esc(ui.query)}" aria-label="搜索扫档组号"></label>
          <label>状态<select id="sweep-status" aria-label="按状态筛选扫档组">
            ${Object.entries({all: "全部", active: "在训", withdrawn: "已撤出"}).map(([value, text]) =>
              `<option value="${value}"${ui.status === value ? " selected" : ""}>${text}</option>`).join("")}
          </select></label>
        </div>
        <p class="hint">撤出只把整组球移出模型训练集，不会删除落点记录；已算出但未交接交付的荐档会同时失效。</p>
        <p role="status" data-status hidden></p>
        <div class="table-frame sweep-table-frame">
          <table class="sweep-table">
            <thead><tr><th scope="col">扫档组</th><th scope="col">档位参数</th><th scope="col">原始落点 (距网 / 横向)</th><th scope="col">训练状态</th><th scope="col">负责人操作</th></tr></thead>
            <tbody>${groups.map(sweepRow).join("") ||
              '<tr><td colspan="5" class="empty">没有匹配的扫档组。</td></tr>'}</tbody>
          </table>
        </div>
      </section>
      <section class="log-panel recent-panel">
        <div class="log-toolbar"><h2>最近 30 次记录</h2><label>类型
        <select id="filter-log">
          ${Object.entries({all: "全部", repeats: "重复球", reference: "参考扫档"}).map(([value, text]) =>
            `<option value="${value}"${ui.kind === value ? " selected" : ""}>${text}</option>`).join("")}
        </select></label></div>
        ${tableOrEmpty(rows)}
      </section></div>`;

    const search = root.querySelector("#sweep-search");
    if (search) {
      search.oninput = event => {
        ui.query = event.target.value.trim();
        const focused = document.activeElement === search;
        draw();
        if (focused) {
          const next = root.querySelector("#sweep-search");
          next?.focus();
          next?.setSelectionRange(next.value.length, next.value.length);
        }
      };
    }
    const statusSel = root.querySelector("#sweep-status");
    if (statusSel) statusSel.onchange = event => { ui.status = event.target.value; draw(); };
    root.querySelector("#filter-log").onchange = event => { ui.kind = event.target.value; draw(); };

    root.querySelectorAll("[data-withdraw-sweep]").forEach(button => {
      button.onclick = () => {
        const code = button.dataset.withdrawSweep;
        const panel = root.querySelector("[data-sweep-panel]");
        action(button, panel, async () => {
          await withdrawSweep(code, "负责人在落点簿撤出录错的参考扫档组");
          Object.assign(data, await loadTrials());
          draw();
        });
      };
    });
    root.querySelectorAll("[data-restore-sweep]").forEach(button => {
      button.onclick = () => {
        const code = button.dataset.restoreSweep;
        const panel = root.querySelector("[data-sweep-panel]");
        action(button, panel, async () => {
          await restoreSweep(code);
          Object.assign(data, await loadTrials());
          draw();
        });
      };
    });
  }

  function tableOrEmpty(rows) {
    return recentTable(rows);
  }

  draw();
}

function recentTable(rows) {
  return table(["记录 / 预设", "机位", "出球", "转速", "俯仰角", "距网 / 横向 (cm)", "登记时刻", "状态"],
    rows.map(row => [
      row.profile_code ? `${row.code} / ${row.profile_code}` : row.code,
      mountLabels[row.mount_point], feedLabels[row.feed],
      row.rpm, row.tilt,
      `${coordinate(row.observed_x)} / ${coordinate(row.observed_y)}`,
      dateLabel(row.recorded_at),
      row.withdrawn ? {html: '<span class="tag tag-off">该组已撤出</span>'} : "",
    ]));
}

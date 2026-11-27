import {esc, table} from "/ui.js";
import {coordinate, dateLabel, feedLabels, mountLabels} from "../counter.js";
import {loadTrials} from "../workbench.js";
import {heading} from "../components/status.js";

export async function logbookPage(root) {
  const data = await loadTrials();
  function draw(kind = "all") {
    const rows = data.recent.filter(row => kind === "all" || (kind === "repeats" ? row.profile_code : !row.profile_code));
    root.innerHTML = `<div class="bounce logbook-page">${heading("发球落点簿", "查看校准扫档与当班重复球记录")}
      <div class="log-strip"><div><strong>${data.reference.sweeps}</strong><span>参考扫档</span></div>
        <div><strong>${data.reference.samples}</strong><span>参考落点</span></div>
        <div><strong>${data.recent.filter(row=>row.profile_code).length}</strong><span>近期重复球</span></div></div>
      <section class="log-panel"><div class="log-toolbar"><h2>最近 30 次记录</h2><label>类型
        <select id="filter-log">
          ${Object.entries({all:"全部",repeats:"重复球",reference:"参考扫档"}).map(([value,text])=>`<option value="${value}"${kind===value?" selected":""}>${text}</option>`).join("")}
        </select></label></div>
        ${table(["记录 / 预设","机位","出球","转速","俯仰角","距网 / 横向 (cm)","登记时刻"],rows.map(row => [
          row.profile_code ? `${row.code} / ${row.profile_code}` : row.code, mountLabels[row.mount_point], feedLabels[row.feed],
          row.rpm, row.tilt, `${coordinate(row.observed_x)} / ${coordinate(row.observed_y)}`, dateLabel(row.recorded_at)
        ]))}
      </section></div>`;
    root.querySelector("#filter-log").onchange = event => draw(event.target.value);
  }
  draw();
}

import {can, esc} from "/ui.js";
import {board} from "../components/board.js";
import {action, heading, point, settings, status} from "../components/status.js";
import {coordinate} from "../counter.js";
import {details, loadProfiles, loadZones, lockPreset, profileChoice, recordBall, recommend, rememberPreset, rememberZone, zoneChoice} from "../workbench.js";

function controls(zone, zones) {
  if (!can("operator","admin") || !zone) return "";
  return `<form id="dial-form">
    <label>训练目标<select name="zone">${zones.map(row => `<option value="${esc(row.code)}"${row.code===zone.code?" selected":""}>${esc(row.label)}</option>`).join("")}</select></label>
    <label>训练组<input name="training_group" value="周三体验班" minlength="2" maxlength="50" required></label>
    <div class="compact-controls"><label>机位<select name="mount_point"><option value="center">中轨</option><option value="left">左轨</option><option value="right">右轨</option></select></label>
    <label>出球方式<select name="feed"><option value="flat">平球</option><option value="topspin">上旋</option></select></label></div>
    <button type="submit">搜索可用档位</button>
  </form>`;
}

function repeatPanel(preset, observations) {
  if (!preset) return '<p>先选目标区、机位，再生成一个标定草稿。</p>';
  const mayRecord = preset.state === "draft" && can("operator","admin");
  return `<div class="recipe-name"><strong>${esc(preset.training_group)}</strong> ${status(preset.state)}</div>
    ${settings(preset)}<p>落点 ${coordinate(preset.predicted_x)} / ${coordinate(preset.predicted_y)} cm</p>
    <p class="validation-note">${preset.sweep_count} 组扫档 · 留出误差 ${coordinate(preset.mae_x)} / ${coordinate(preset.mae_y)} cm</p>
    <ol class="repeats">${observations.map(row => `<li>${point(row)}</li>`).join("")}</ol>
    ${mayRecord ? `<form id="repeat-form"><div class="compact-controls">
      <label>距网 (cm)<input name="observed_x" type="number" min="-20" max="170" step=".1" value="${coordinate(preset.predicted_x)}" required></label>
      <label>横向 (cm)<input name="observed_y" type="number" min="-100" max="100" step=".1" value="${coordinate(preset.predicted_y)}" required></label></div>
      <button type="submit">记录重复球</button></form>` : ""}
    ${preset.state === "draft" && can("admin") ? '<button class="quiet" type="button" data-lock>锁定预设</button>' : ""}
    ${preset.state === "locked" ? '<a class="court-link" href="#coach">前往教练交接 →</a>' : ""}`;
}

export async function dialPage(root) {
  const [zones, profiles] = await Promise.all([loadZones(), loadProfiles()]);
  let selected = zoneChoice(zones);
  const initial = profileChoice(profiles);
  let result = initial ? await details(initial.code) : null;
  function draw() {
    const preset = result?.profile;
    const balls = result?.observations || [];
    root.innerHTML = `<div class="bounce dial-page">${heading("档位配球", "找档位、复测，然后锁定给训练组")}
      <div class="dial-layout"><aside class="court-side"><h2>搜索条件</h2>
      ${controls(selected,zones)}<p role="status" data-status hidden></p>
      ${profiles.length ? `<label class="profile-picker">已有预设<select id="preset-select">${profiles.map(row => `<option value="${esc(row.code)}"${row.code===preset?.code?" selected":""}>${esc(row.training_group)} · ${esc(row.zone_code)}</option>`).join("")}</select></label>` : ""}
      </aside><section class="court-focus"><h2>预测与重复球</h2>${board(zones,preset?.zone_code || selected?.code,preset,balls)}</section></div>
      <section class="court-side repeat-panel"><h2>预设标定单</h2>${repeatPanel(preset,balls)}<p role="status" data-status hidden></p></section>
    </div>`;
    const form = root.querySelector("#dial-form");
    if (form) form.onsubmit = event => {
      event.preventDefault();
      action(event.submitter, form.parentElement, async () => {
        const {zone, ...inputs} = Object.fromEntries(new FormData(form));
        result = await recommend(zone, inputs);
        profiles.unshift(result.profile);
        rememberPreset(result.profile.code);
        rememberZone(zone);
        selected = zoneChoice(zones);
        draw();
      });
    };
    const picker = root.querySelector("#preset-select");
    if (picker) picker.onchange = async event => {
      rememberPreset(event.target.value);
      result = await details(event.target.value);
      draw();
    };
    const repeat = root.querySelector("#repeat-form");
    if (repeat) repeat.onsubmit = event => {
      event.preventDefault();
      action(event.submitter, repeat.parentElement, async () => {
        const inputs = Object.fromEntries(new FormData(repeat));
        await recordBall(preset.code, inputs);
        result = await details(preset.code);
        draw();
      });
    };
    const lock = root.querySelector("[data-lock]");
    if (lock) lock.onclick = () => action(lock, lock.parentElement, async () => {
      result.profile = await lockPreset(preset.code);
      draw();
    });
  }
  draw();
}

import {esc} from "/ui.js";
import {board} from "../components/board.js";
import {heading} from "../components/status.js";
import {loadZones, rememberZone, zoneChoice} from "../workbench.js";

export async function zonesPage(root) {
  const list = await loadZones();
  function draw() {
    const zone = zoneChoice(list);
    root.innerHTML = `<div class="bounce zones-page">${heading("球台目标板", "长度与横向刻度按厘米显示")}
      <div class="court-layout"><section class="court-focus"><h2>发球目标半场</h2>${board(list, zone?.code)}</section>
      <aside class="court-side"><h2>训练落点</h2>
      ${list.map(item => `<button class="zone-control" data-zone="${esc(item.code)}" type="button" aria-pressed="${item.code===zone?.code}">
        <strong>${esc(item.label)}</strong><span>${item.x_min}–${item.x_max} / ${item.y_min}–${item.y_max} cm</span></button>`).join("")}
      ${zone ? '<a class="court-link" href="#dial">为选中目标区标定 →</a>' : '<p>目标区建档后可开始标定。</p>'}</aside></div>
    </div>`;
    root.querySelectorAll("[data-zone]").forEach(button => {
      button.onclick = () => {
        rememberZone(button.dataset.zone);
        draw();
        root.querySelector('[aria-pressed="true"]').focus();
      };
    });
  }
  draw();
}

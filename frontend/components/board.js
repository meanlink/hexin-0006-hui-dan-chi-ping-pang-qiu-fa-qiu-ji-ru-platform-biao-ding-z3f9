import {esc} from "/ui.js";

const x = distance => 56 + 3.55 * distance;
const y = lateral => 176 + 1.7 * lateral;

export function board(zones, selected, forecast, observations = []) {
  const plotted = observations.filter(row => row.observed_x >= -10 && row.observed_x <= 156 && Math.abs(row.observed_y) <= 94);
  return `<div class="court-board">
    <svg viewBox="0 0 620 348" role="img" aria-label="球台半场示意">
      <rect class="court-bed" x="56" y="46.8" width="486.4" height="258.4" rx="2"/>
      <path class="court-line" d="M56 46.8H542.4V305.2H56Z M56 176H542.4"/>
      <path class="court-net" d="M56 35V317"/>
      <text class="court-note" x="22" y="30">球网</text>
      <text class="court-note" x="472" y="330">底线 137 cm</text>
      ${zones.map(zone => `<g class="target-box ${zone.code === selected ? "target-focus" : ""}">
        <rect x="${x(zone.x_min)}" y="${y(zone.y_min)}" width="${x(zone.x_max)-x(zone.x_min)}" height="${y(zone.y_max)-y(zone.y_min)}"/>
        <text x="${x(zone.x_min)+8}" y="${y(zone.y_min)+18}">${esc(zone.label)}</text>
      </g>`).join("")}
      ${forecast ? `<path class="forecast-path" d="M56 ${y(0)} Q${x(38)} ${y(forecast.predicted_y)-27} ${x(forecast.predicted_x)} ${y(forecast.predicted_y)}"/>
        <circle class="forecast-dot" cx="${x(forecast.predicted_x)}" cy="${y(forecast.predicted_y)}" r="6"/>` : ""}
      ${plotted.map(row => `<circle class="measured-dot" cx="${x(row.observed_x)}" cy="${y(row.observed_y)}" r="4.5"><title>${esc(row.code)} · ${row.observed_x} / ${row.observed_y} cm</title></circle>`).join("")}
    </svg>
    <div class="board-legend"><span>距离从球网起算</span><span>横向以中线为零</span>${forecast ? '<span><i></i> 模型落点</span>' : ""}${plotted.length ? '<span><i></i> 实测落点</span>' : ""}</div>
  </div>`;
}

export const mountLabels = {left: "左轨", center: "中轨", right: "右轨"};
export const feedLabels = {flat: "平球", topspin: "上旋"};
export const states = {
  draft: "待标定",
  locked: "已锁定",
  handed: "已交教练",
  retired: "已退役",
  stale: "已失效",
  invalid: "已失效",
  invalidated: "已失效",
};

export const isStaleProfile = row => Boolean(
  row && (row.stale === true || row.invalid === true ||
    row.state === "stale" || row.state === "invalid" || row.state === "invalidated"),
);

export const coordinate = value => Number(value).toFixed(1);
export const dateLabel = value => value ? value.replace("T", " ").slice(0, 16) + " UTC" : "—";

export const newRequestKey = () =>
  "rk-" + Date.now().toString(36) + "-" + Math.random().toString(16).slice(2, 10);

export const mountLabels = {left: "左轨", center: "中轨", right: "右轨"};
export const feedLabels = {flat: "平球", topspin: "上旋"};
export const states = {draft: "待标定", locked: "已锁定", handed: "已交教练", retired: "已退役"};

export const coordinate = value => Number(value).toFixed(1);
export const dateLabel = value => value ? value.replace("T"," ").slice(0,16) + " UTC" : "—";

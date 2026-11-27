import {api, pollJob} from "/ui.js";

let chosenZone;
let chosenProfile;
export const rememberZone = value => { chosenZone = value; };
export const rememberPreset = value => { chosenProfile = value; };
export const zoneChoice = zones => zones.find(row => row.code === chosenZone) || zones.find(row => row.code === "BS-NEAR") || zones[0];
export const profileChoice = profiles => profiles.find(row => row.code === chosenProfile) || profiles[0];
const post = (path, data) => api(path, {method: "POST", body: data});
const profilePath = code => "/profiles/" + encodeURIComponent(code);

export const loadZones = () => api("/zones");
export const loadProfiles = () => api("/profiles");
export const loadTrials = () => api("/observations");
export const loadSweeps = () => api("/sweeps");
export const details = code => api(profilePath(code));

export async function recommend(code, inputs) {
  const {id} = await post("/zones/" + encodeURIComponent(code) + "/suggest", inputs);
  const result = await pollJob(id);
  // 交付前回读一次详情，确保拿到最新的失效状态与实际用档快照。
  const profileCode = result?.profile?.code || result?.code;
  if (profileCode) {
    try {
      return await details(profileCode);
    } catch {
      return result;
    }
  }
  return result;
}

export const withdrawSweep = (sweepCode, reason = "") =>
  post("/sweeps/" + encodeURIComponent(sweepCode) + "/withdraw", {reason: reason || null});
export const restoreSweep = sweepCode =>
  post("/sweeps/" + encodeURIComponent(sweepCode) + "/restore", {});
export const sweepUsedByProfile = code => api(profilePath(code) + "/sweeps");

export const recordBall = (code, inputs) => post(profilePath(code) + "/trials", inputs);
export const lockPreset = code => post(profilePath(code) + "/lock", {});
export const handPreset = (code, coach) => post(profilePath(code) + "/handover", {coach});
export const retirePreset = code => post(profilePath(code) + "/retire", {});

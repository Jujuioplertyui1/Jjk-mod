// Short names for the pack's files, and scenes that several sheets share.
const R = "/graveshift/RP/", E = R + "models/entity/", T = R + "textures/entity/", A = R + "animations/";
/** e("drum", "drum", "draw", 0.6, { pos: [0, 0, 0] }): one entity. The animation can be a list of [name, time]. */
export const e = (geo, tex, anim, time = 0, o = {}) => ({
  geo: E + geo + ".geo.json", tex: tex ? T + tex + ".png" : undefined, material: "emissive_alpha",
  anims: (Array.isArray(anim) ? anim : anim ? [[anim, time]] : []).map(([n, t]) => ({ file: `${A}${o.file ?? geo}.animation.json`, name: n.startsWith("animation.") ? n : `animation.gs.${o.file ?? geo}.${n}`, time: t })), ...o });
export const fx = (name, time, o = {}) => ({ file: `${R}particles/${name}.json`, time, pos: [0, 0, 0], ...o });
export const ORDER = ["umbrella", "bell", "ramen", "key", "bath", "fish", "clock", "lamp", "glasses", "star"];
const DOOR = { umbrella: "stand", fish: "crates", ramen: "stool", lamp: "board", bell: "pots", key: "board", glasses: "pots", bath: "stool", clock: "crates", star: "stand" };
export function street(lit, open = [], more = []) {
  const r = [];
  ORDER.forEach((k, i) => { const side = i < 5 ? -1 : 1, o = { pos: [side * 8, 0, ((i % 5) - 2) * 7], yaw: side < 0 ? -90 : 90 };
    r.push(e("shopfront", `street/shopfront_${k}_${lit ? "on" : "off"}`, "sway", i, { ...o, hide: Object.values(DOOR).filter((p) => p !== DOOR[k]).map((p) => "p_" + p) }));
    r.push(e("shutter_bay", `shutter/bay_${k}`, open.includes(i) ? "open" : "closed", 0, o)); });
  for (let i = 0; i < 5; i++) r.push(e("arch", `street/arch_${lit ? "on" : "off"}`, "sway", i, { pos: [0, 0, -17.5 + i * 7] }));
  r.push(e("board", `street/board_${lit ? "a" : "off"}`, null, 0, { pos: [0, 0, 17.5] }), e("drum", "drum", lit ? "draw" : "idle", 0.7, { pos: [0, 0.75, 15.2], scale: 2.1 }), e("shutter_bay", "shutter/bay_raffle", "closed", 0, { pos: [0, 0, -17.6], yaw: 180, scale: 2.2 }));
  return [...r, ...more];
}

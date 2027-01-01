import { e } from "./lib.mjs";
const N = { ring: 8, star: 6, crack: 8, slash: 5, dash: 4 }, LEN = { ring: .5, star: .3, crack: 3, slash: .25, dash: .25 };
/** A flipbook effect at a moment of its life. */
export const flat = (kind, tint, t, o = {}) => e("fx_" + kind, `fx/${kind}_${tint}`, [[`animation.gs.fx.${kind === "ring" || kind === "star" ? kind : "flat"}`, t]], 0, { file: "fx", frames: [Math.min(N[kind] - 1, Math.floor(t / LEN[kind] * N[kind])), N[kind]], ...o });
export const solid = (geo, tex, anim, t, o = {}) => e("fx_" + geo, "fx/" + tex, [[`animation.gs.fx.${anim}`, t]], 0, { file: "fx", ...o });
export const ghost = (pose, t, o = {}) => solid("ghost", "ghost", "ghost_" + pose, t, { frames: [Math.min(3, Math.floor(t / .5 * 4)), 4], ...o });

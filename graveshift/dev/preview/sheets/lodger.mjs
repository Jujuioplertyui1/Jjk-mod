import { e } from "./lib.mjs";
const p = (k, a, t, o = {}) => e("person_" + k, "people/person_" + k, [[`animation.gs.person.${a}`, t]], 0, { file: "person", ...o });
const c = (k, a, t, o = {}) => ({ label: `${a} ${t}`, entities: [p(k, a, t)], ...o });
const shut = ["inside", "li_*", "long*", "lhand", "lf*", "seam", "smile", "rays"];
export default { cols: 4, w: 400, h: 290, base: { light: [.6, .6, .7], bg: "#1c2440", ground: { kind: "night", size: 16 }, camera: { pos: [1.9, 1.9, -4], look: [0, 1.15, -.4], fov: 46 } }, cells: [
  c("clerk", "l_idle", .6), c("nurse", "l_walk", .4), c("clerk", "l_reach", .42), c("clerk", "l_reach", .58, { camera: { pos: [6, 2, -4], look: [0, 1.3, -3], fov: 56 } }),
  c("baker", "l_keys", .44), c("student", "l_slam", .46), c("student", "l_slam", .6), c("courier", "l_leave", .55), c("grandma", "l_death", .3),
  { label: "dazed", entities: [p("courier", "dazed", 2.2, { hide: shut })] }, { label: "talk, wave, cower", entities: [p("student", "talk", .5, { hide: shut, pos: [1.1, 0, 0] }), p("grandma", "wave", .5, { hide: shut }), p("clerk", "cower", .1, { hide: shut, pos: [-1.1, 0, 0] })] },
  { label: "core run", camera: { pos: [1.2, 1.2, -2.2], look: [0, .5, 0], fov: 46 }, entities: [e("lodger_core", "lodger_core", "run", .1)] }] };

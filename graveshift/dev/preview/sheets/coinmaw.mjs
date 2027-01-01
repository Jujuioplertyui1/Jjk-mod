import { e } from "./lib.mjs";
const c = (a, t, o = {}) => ({ label: `${a} ${t}`, entities: [e("coinmaw", "coinmaw", a, t)], ...o });
export default { cols: 5, w: 300, h: 300, base: { light: [1, 1, 1], bg: "#39456a", ground: { kind: "stone", size: 12 }, camera: { pos: [2.1, 2.2, -4.6], look: [0, 1.25, 0], fov: 46 } }, cells: [
  c("disguise", 0), c("wake", .75), c("idle", 1.1), c("walk", 0), c("throw", .72),
  c("tip", .5), c("tip", 1.3, { camera: { pos: [4, 2.6, -4.6], look: [0, .8, -1], fov: 50 } }), c("coil", .46, { camera: { pos: [6.5, 2.6, -4], look: [0, 1, -3], fov: 56 } }), c("death", .88), c("idle", 1.1, { label: "night", light: [.22, .22, .32], bg: "#0c1020" })] };

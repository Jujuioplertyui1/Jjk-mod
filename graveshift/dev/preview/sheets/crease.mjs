import { e } from "./lib.mjs";
const N = (k) => ["n1", "n2", "n3", "n4"].filter((n) => n !== "n" + k);
const c = (a, t, n = 0, o = {}) => ({ label: `${a} ${t}`, entities: [e("crease", "crease", a, t, { hide: N(n) })], ...o });
export default { cols: 5, w: 300, h: 300, base: { light: [1, 1, 1], bg: "#39456a", ground: { kind: "stone", size: 12 }, camera: { pos: [1.5, 2.1, -3.9], look: [0, 1.35, 0], fov: 46 } }, cells: [
  c("idle", .6), c("walk", .26), c("peel", .55), c("count", .7, 3), c("cut_r", .13, 2),
  c("fold", .32), c("dive", .15, 0, { camera: { pos: [1.5, 2.6, -3], look: [0, 1, 0], fov: 50 } }), c("soggy", 1), c("death", .35), { label: "back + coil", camera: { pos: [5, 2.6, -5.4], look: [0, 1, -2.6], fov: 60 }, entities: [e("crease", "crease", "idle", .6, { hide: N(0), yaw: 180, pos: [1.6, 0, -2] }), e("coinmaw", "coinmaw", "coil", .46)] }] };

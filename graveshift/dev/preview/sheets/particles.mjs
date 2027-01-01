import { fx } from "./lib.mjs";
const c = (n, t, o = {}) => ({ label: `${n} ${t}`, particles: [].concat(n).map((k) => fx(k, t, { pos: [0, o.y ?? 1, 0] })), ...o });
export default { cols: 6, w: 250, h: 220, base: { light: [.6, .6, .7], bg: "#18203a", ground: { kind: "stone", size: 14 }, camera: { pos: [0, 1.7, -4.6], look: [0, 1.1, 0], fov: 50 } }, cells: [
  c("sparks_verm", .12), c("motes_in_brass", .22), c("flash_brass", .06), c("aura_blue", .3, { y: 0 }), c("aura_violet", .35, { y: 0 }), c("pulse_gold", .15, { y: 0 }),
  c("slam_stone", .18, { y: 0 }), c("slam_sand", .4, { y: 0 }), c("puff_dirt", .2, { y: 0 }), c(["confetti_0", "confetti_1", "confetti_2", "confetti_3", "confetti_4"], .5, { y: .5 }), c("tickets", 1.2, { y: 3 }), c("ticket_pop", .2),
  c("scraps", .25), c("fizz", .15), c("steam", .35), c("smoke", .4, { y: 0 }), c("heal", .4, { y: 0 }), c("coins", .3), c("rust", .2, { y: 0 }), c("drip", .2, { y: 0 }), c("twinkles", .2, { y: 0 }), c("notes", .15, { y: 0 }), c("locks", .1, { y: 0 }), c("lamp_dust", .6)] };

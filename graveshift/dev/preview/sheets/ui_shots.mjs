// The pictures on the menu cards, taken from the real models. Drawn twice (black and white behind) so that gsart/ui_art.py can cut them out.
import { e, street } from "./lib.mjs";
import { flat, ghost, solid } from "./lib_fx.mjs";
const H = ["inside", "li_*", "long*", "lhand", "lf*", "seam", "smile", "rays"];
const you = (clip, t, o = {}) => e("person_student", "people/person_student", [["animation.gs.player." + clip, t]], 0, { file: "player", hide: H, yaw: 180, ...o });
const them = (k, clip, t, o = {}) => e("person_" + k, "people/person_" + k, [["animation.gs.person." + clip, t]], 0, { file: "person", hide: H, ...o });
const ball = (c, pos, scale = 1.6) => e("ball", "ball/" + c, "fly", .2, { pos, scale });
const small = (k, clip, t, o = {}) => e("shutter_small", "shutter/small_" + k, clip, t, o);
const shot = (entities, pos, look, fov, o = {}) => ({ entities, camera: { pos, look, fov }, ...o });

export const SHOTS = {
  lucky_draw: shot([e("drum", "drum", "draw", 1.0, { yaw: 205, pos: [-.25, 0, 0] }), ball("gold", [1.0, .55, -1.7], .95)], [1.3, 1.7, -4.8], [.05, 1.05, 0], 36),
  fan: shot([e("drum", "drum", "fever", .3, { yaw: 180, pos: [0, .35, .8] }), ...["blue", "red", "gold", "green", "white"].map((c, i) => ball(c, [(i - 2) * .62, .35 + Math.abs(i - 2) * .2, -1.4 - (2 - Math.abs(i - 2)) * .25], .8))], [0, 2, -5.4], [0, 1.05, 0], 38),
  closing_time: shot([small("star", "slam", .2, { yaw: 200 }), e("crease", "crease", [["animation.gs.crease.idle", .6]], 0, { yaw: 215, pos: [0, 0, .1] })], [1.1, 1.5, -5.6], [0, 1.55, 0], 38),
  half_shut: shot([small("star", "half", .5, { yaw: 222, pos: [-.5, 0, -.5] }), you("half", .3, { yaw: 222, pos: [.75, 0, .45] }), flat("star", "steel", .1, { pos: [-1.35, 1.5, -1.3], yaw: 180, scale: .55 })], [-.9, 1.9, -5.6], [-.05, 1.5, 0], 38),
  side_door: shot([small("key", "fling", .5, { yaw: 180, pos: [-.9, 0, .6] }), solid("gap", "gap", "gap", .2, { pos: [-.9, .05, .55], yaw: 180 }), ghost("run", .1, { pos: [-.5, 0, 0], yaw: 235 }), you("step", .3, { yaw: 235, pos: [.75, 0, -.3] })], [1.2, 1.7, -5.6], [-.05, 1.45, 0], 38),
  trapdoor: shot([small("plain", "trap", .5, { yaw: 180, pos: [0, .02, -1.5] }), them("courier", "cower", .2, { pos: [0, .5, .1], yaw: 170 })], [1.3, 3.1, -4.6], [0, .85, 0], 36),
  bell_ringer: shot([e("bell", "bell", "strike", .22, { yaw: 90, pos: [-1.0, 0, 0], scale: 1.15 }), flat("star", "brass", .1, { pos: [.75, 1.1, -.5], yaw: 180, scale: .7 })], [.4, 1.7, -5.6], [-.1, 1.25, 0], 38),
  ring_out: shot([solid("wave", "fx_wave", "wave", .28, { pos: [0, .1, 0], scale: .42 }), you("ring", .3, { yaw: 180 })], [0, 2.4, -5], [0, .95, 0], 36),
  coinmaw: shot([e("coinmaw", "coinmaw", "wake", .75, { yaw: 205, pos: [0, 0, .3] })], [.5, 1.5, -4.6], [0, 1.15, 0], 42),
  crease: shot([e("crease", "crease", "count", .7, { yaw: 195, hide: ["n1", "n2", "n4"] })], [.4, 1.5, -4.8], [0, 1.5, 0], 42),
  lodger: shot([e("person_clerk", "people/person_clerk", [["animation.gs.person.reveal", 12.2]], 0, { file: "person", yaw: 180 + 140 })], [-1.1, 1.5, -3.9], [.15, 1.5, 0], 38),
  dial: shot([e("held_hex_sense", "held/held_hex_sense", null, 0, { yaw: 200, scale: 2.4 })], [0, 1.2, -4], [0, .9, 0], 40),
};
export const FACES = Object.fromEntries(["clerk", "student", "baker", "courier", "grandma", "nurse"].map((k) => [k, shot([them(k, "idle", .5, { yaw: 190 })], [.25, 1.72, -1.75], [0, 1.66, 0], 32)]));
export const WIDE = { street: { entities: [...street(true, [2, 7]), e("show_ramen", "street/show_ramen", "play", 1, { pos: [-8, 0, 0], yaw: -90 }), ...[-2.75, 0, 2.75].map((x) => ball("gold", [x, 7.81, 16.5], 2.2))], camera: { pos: [0, 2.6, -9], look: [0, 4.4, 17], fov: 66 }, light: [1, .96, .9], ground: { kind: "tile", size: 40 } } };
const bg = process.env.BG ?? "#3a4468";
export default process.env.WIDE ? { cols: 1, w: 520, h: 620, base: { bg: "#120c1a" }, cells: [WIDE.street] } : { cols: 4, w: 320, h: 280, base: { light: [1, 1, 1], bg }, cells: Object.values(process.env.FACES ? FACES : SHOTS) };


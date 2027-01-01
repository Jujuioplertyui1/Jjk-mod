import { e } from "./lib.mjs";
const H = ["inside", "li_*", "long*", "lhand", "lf*", "seam", "smile", "rays"];
const c = (n, t, yaw = 205) => ({ label: `${n} ${t}`, entities: [e("person_student", "people/person_student", [["animation.gs.player." + n, t]], 0, { file: "player", hide: H, yaw })] });
export default { cols: 8, w: 200, h: 230, base: { light: [1, 1, 1], bg: "#5a6a92", ground: { kind: "grid", size: 6 }, camera: { pos: [0, 1.5, -4.2], look: [0, 1.05, 0], fov: 46 } }, cells: [
  c("draw", .2, 240), c("draw", .38, 240), c("draw", .45, 240), c("fan", .33, 240), c("fan", .46, 240), c("close", .18, 240), c("close", .32, 240), c("half", .2, 240),
  c("kick", .17, 240), c("step", .16, 240), c("step", .3, 240), c("stamp", .18, 240), c("stamp", .28, 240), c("bell1", .05, 200), c("bell1", .14, 200), c("bell2", .14, 200),
  c("bell3", .18, 240), c("bell3", .28, 240), c("ring", .3), c("open", .5, 240), c("open", 1.16, 240), c("open", 1.6), c("sense", .5, 220), c("point", .3, 240),
  c("cheer", .3), c("cheer", .44), c("groove", .1), c("groove", .5)] };

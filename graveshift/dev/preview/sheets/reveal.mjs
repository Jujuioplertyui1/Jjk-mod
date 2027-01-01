import { e } from "./lib.mjs";
// The thief's big scene, shot by shot. The body starts turned 140 degrees away; the head finds you first.
const who = (k, t, o = {}) => e("person_" + k, "people/person_" + k, [[`animation.gs.person.reveal`, t]], 0, { file: "person", yaw: 180 + (o.turn ?? 140), ...o });
const shot = (label, t, pos, look, fov, k = "clerk", o = {}) => ({ label: `${t}s ${label}`, entities: [who(k, t)], camera: { pos, look, fov }, ...o });
const night = { light: [.5, .5, .62], bg: "#161c30" };
export default { cols: 4, w: 400, h: 260, base: { ...night, ground: { kind: "night", size: 16 } }, cells: [
  shot("head turns", 1.6, [.9, 1.8, -3.2], [0, 1.45, 0], 42), shot("too far", 2.8, [.5, 1.8, -2.4], [0, 1.6, 0], 38), shot("smile", 4.3, [0, 1.76, -1.5], [0, 1.75, 0], 32), shot("line", 5.2, [0, 1.76, -1.3], [0, 1.75, 0], 32),
  shot("knock", 5.87, [.9, 1.8, -1.8], [-.1, 1.6, 0], 42), shot("opens", 7.5, [0, 1.76, -1.4], [0, 1.75, 0], 34), shot("opens", 8.1, [.12, 1.78, -1.3], [0, 1.75, 0], 32), shot("the room", 9.6, [.06, 1.77, -.95], [0, 1.73, .2], 30),
  shot("him", 10.05, [.02, 1.75, -.62], [0, 1.72, .2], 30), shot("out", 10.95, [1.9, 1.3, -3.6], [0, 1.4, -.6], 46), shot("wide", 12.2, [-2.2, .7, -3.8], [0, 1.5, 0], 48, "nurse"), shot("another", 9.6, [.06, 1.77, -.95], [0, 1.73, .2], 30, "grandma")] };

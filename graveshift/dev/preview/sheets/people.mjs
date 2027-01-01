import { e } from "./lib.mjs";
export const L = ["clerk", "student", "baker", "courier", "grandma", "nurse"];
const shut = ["inside", "li_*", "long*", "lhand", "lf*", "seam", "smile", "rays"];
const p = (k, o = {}) => e("person_" + k, "people/person_" + k, null, 0, { hide: shut, ...o });
export default { cols: 3, w: 520, h: 380, base: { light: [1, 1, 1], bg: "#6d86b8", ground: { kind: "stone", size: 12 }, camera: { pos: [0, 1.9, -5.2], look: [0, 1.05, 0], fov: 44 } }, cells: [
  { label: "front", entities: L.slice(0, 3).map((k, i) => p(k, { pos: [(1 - i) * 1.35, 0, 0], yaw: 168 })) }, { label: "front", entities: L.slice(3).map((k, i) => p(k, { pos: [(1 - i) * 1.35, 0, 0], yaw: 168 })) },
  { label: "back", entities: L.slice(0, 3).map((k, i) => p(k, { pos: [(1 - i) * 1.35, 0, 0], yaw: 25 })) }, { label: "faces", camera: { pos: [0, 1.75, -2.7], look: [0, 1.72, 0], fov: 40 }, entities: L.slice(0, 3).map((k, i) => p(k, { pos: [(1 - i) * .72, 0, 0] })) },
  { label: "faces", camera: { pos: [0, 1.75, -2.7], look: [0, 1.72, 0], fov: 40 }, entities: L.slice(3).map((k, i) => p(k, { pos: [(1 - i) * .72, 0, 0] })) },
  { label: "core", camera: { pos: [.9, 1.1, -2], look: [0, .55, 0], fov: 44 }, light: [.5, .5, .6], bg: "#141828", entities: [e("lodger_core", "lodger_core")] }] };

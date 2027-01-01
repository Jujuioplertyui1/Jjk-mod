import { street } from "./lib.mjs";
export default { cols: 2, w: 760, h: 440, base: { light: [.75, .72, .78], bg: "#05060c", ground: { kind: "stone", size: 40 }, camera: { pos: [0, 2.6, -13], look: [0, 4, 12], fov: 70 } }, cells: [
  { label: "open street, lit", entities: street(true) }, { label: "dark", light: [.3, .3, .4], entities: street(false) },
  { label: "one shop", camera: { pos: [1, 2.5, 3], look: [-8, 4, 0], fov: 70 }, entities: street(true, [2]) }, { label: "stage", camera: { pos: [0, 3.5, 5], look: [0, 4.4, 17], fov: 60 }, entities: street(true) }] };

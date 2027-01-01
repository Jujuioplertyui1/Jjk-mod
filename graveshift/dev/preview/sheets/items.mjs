import { e } from "./lib.mjs";
const K = ["shift_book", "lucky_draw", "closing_time", "side_door", "bell_ringer", "open_arcade", "hex_sense"];
export default { cols: 4, w: 320, h: 300, base: { light: [1, 1, 1], bg: "#46557e", camera: { pos: [1.1, 2.0, -2.6], look: [0, 1.6, 0], fov: 46 } },
  cells: K.map((k) => ({ label: k, entities: [e("held_" + k, "held/held_" + k, null, 0)] })) };

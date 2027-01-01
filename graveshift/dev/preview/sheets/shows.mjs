import { e } from "./lib.mjs";
const cells = [];
for (const [k, ts] of [["umbrella", [["play", .3], ["play", 1.75], ["win", .5], ["lose", 1.2]]], ["fish", [["play", .7], ["play", 2.4], ["win", 1.2], ["lose", .4]]], ["ramen", [["play", .9], ["play", 2.9], ["win", 1], ["lose", 1]]], ["lamp", [["play", 1], ["play", 1.9], ["win", .9], ["lose", 1.3]]]])
  for (const [a, t] of ts) cells.push({ label: `${k} ${a} ${t}`, entities: [e("show_" + k, "street/show_" + k, a, t), e("shutter_bay", "shutter/bay_plain", "open", 0)] });
export default { cols: 4, w: 380, h: 290, base: { light: [.9, .88, .9], bg: "#05060c", camera: { pos: [0, 2.6, -4.6], look: [0, 2.3, 0], fov: 60 } }, cells };

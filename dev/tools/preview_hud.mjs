#!/usr/bin/env node
/**
 * The HUD as the game would show it: our menu files, fed with the lines the real scripts send, laid out and drawn.
 *
 *     node dev/tools/preview_hud.mjs                 checks it and writes docs/preview/hud.png
 *     node dev/tools/preview_hud.mjs --game <folder> are the names we hook into there in these copies of the game's hud_screen.json?
 */
import { readFileSync, readdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { complaints, draw, layout, loadUi, misfits, scene, Sheet, SCREENS } from "./preview_ui.mjs";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "../..");
const SCREEN = "jjk_hud.screen";

/** Our controls, on a screen put together the way the hook does it. */
export function loadHud() {
  const ui = loadUi(), parts = (name) => ui.get(name).props.modifications.flatMap((m) => m.value);
  const stack = { type: "stack_panel", orientation: "vertical", size: ["40%", "100%"], anchor_from: "top_left", anchor_to: "top_left", controls: parts("hud.root_panel/chat_stack") };
  ui.set(SCREEN, { props: { type: "panel", size: ["100%", "100%"], controls: [...parts("hud.root_panel"), { chat_stack: stack }] } });
  return ui;
}
/** @param {string} line what the script sent as a title */
export const layoutHud = (ui, line, dim) => layout(ui, { title: line, buttons: Array.from({ length: 9 }, () => ({ text: "" })) }, dim, SCREEN);

/** Whether the game would show such a title itself. */
export function titleShows(ui, title) {
  const { source_property_name: said } = ui.get("hud.hud_title_text").props.bindings.find((b) => b.target_property_name === "#visible"), mark = /- '(.+?)'/.exec(said)[1];
  return title.split(mark).join("") === title;
}

/** Lines of real players at work. */
export async function examples() {
  const { solo } = await import("../tests/helpers.mjs"), out = {};
  const one = async (name, { grade, technique, hp, ce, max, ...more }) => {
    const { W, p, st } = await solo({ grade }), s = st();
    s.settings.particles = "low"; if (technique !== "limitless") { await W.run(120); W.abilities.changeTechnique(p.$h, technique); } W.abilities.giveKit(p.$h); await W.run(20);
    s.ce = ce * [100, 150, 225, 325, 450][grade]; s.maximum = max; p.hp = hp * p.maxHp; more.wait?.forEach((ticks, i) => { const key = W.state.movesOf(s)[i]; if (ticks) s.cooldowns[key] = W.tick + ticks; });
    s.armed = !!more.armed; if (more.speed) { s.speed = more.speed; s.speedUntil = W.tick + 400; } if (more.infinity) s.infinity = true; if (more.zone) s.zoneUntil = W.tick + 400; if (more.burnout) s.burnoutUntil = W.tick + more.burnout; if (more.domain) s.domainUntil = W.tick + 400; await W.run(5); out[name] = W.$.titles.at(-1).text;
  };
  await one("Grade 4", { grade: 0, technique: "limitless", hp: 1, ce: 1, max: 0 });
  await one("Grade 3", { grade: 1, technique: "shrine", hp: 0.72, ce: 0.4, max: 38, wait: [22] });
  await one("Grade 2", { grade: 2, technique: "boogie_woogie", hp: 0.35, ce: 0.66, max: 71, zone: true });
  await one("Grade 1", { grade: 3, technique: "limitless", hp: 0.9, ce: 0.82, max: 100, infinity: true, wait: [0, 85] });
  await one("Grade 1, running", { grade: 3, technique: "projection", hp: 0.8, ce: 0.7, max: 64, speed: 2, wait: [6, 0, 70] });
  await one("Special Grade, at full speed", { grade: 4, technique: "projection", hp: 0.45, ce: 0.9, max: 100, armed: true, speed: 3 });
  await one("Special Grade", { grade: 4, technique: "limitless", hp: 0.6, ce: 0.55, max: 100, armed: true, domain: true });
  return out;
}

async function main() {
  const ui = loadHud(), args = process.argv.slice(2);
  if (args[0] === "--game") {
    const files = readdirSync(args[1], { recursive: true }).map(String).filter((f) => f.endsWith("hud_screen.json"));
    for (const f of files) { const text = readFileSync(join(args[1], f), "utf8"); console.log(f, ["root_panel", "chat_stack", "non_centered_gui_padding", "hud_title_text", "gui_hotbar_slot_button_prototype"].filter((n) => !new RegExp(`"${n}(@[\\w.]+)?":`).test(text)).map((n) => `no ${n}`).join(", ") || "has everything"); }
    return;
  }
  const lines = await examples(), wrong = complaints(ui);
  for (const [who, line] of Object.entries(lines)) for (const [name, dim] of Object.entries(SCREENS)) for (const m of misfits(layoutHud(ui, line, dim), dim)) wrong.push(`${who}, ${name}: ${m}`);
  for (const m of new Set(wrong)) console.log(m);
  const k = 2, dim = SCREENS.phone, [w, h] = [dim[0] * k, dim[1] * k], tall = 108, sheet = new Sheet(w, h + 3 * (tall * k + 8));
  scene(sheet, w, h, 0, 0); draw(sheet, layoutHud(ui, lines["Special Grade"], dim), dim, k);
  // The others two by two, each cut from its own screen: the panel, and the buttons moved next to it.
  Object.values(lines).slice(0, -1).forEach((line, i) => {
    const part = [dim[0] / 2 - 2, tall], left = (i % 2) * (w / 2 + 4), top = h + 8 + Math.floor(i / 2) * (tall * k + 8), items = layoutHud(ui, line, dim), high = Math.min(...items.filter((x) => x.x > 500).map((x) => x.y));
    sheet.rect(left, top, left + part[0] * k, top + part[1] * k, [40, 50, 46]); draw(sheet, items.flatMap((x) => (x.x < 170 ? [x] : x.x > 500 ? [{ ...x, x: x.x - dim[0] + part[0], y: x.y - high + 4 }] : [])), part, k, left, top);
  });
  sheet.write(args[0] ?? join(ROOT, "docs/preview/hud.png")); console.log(`${wrong.length} complaints`);
}
if (process.argv[1] === fileURLToPath(import.meta.url)) await main();

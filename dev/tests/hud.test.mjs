// The panel at the top left and the buttons for the thumb: what the scripts send, read by the menu files the game would load.
import { test } from "node:test";
import { existsSync } from "node:fs";
import { assert, clean, dummy, lang, solo, strip } from "./helpers.mjs";
import { complaints, misfits, SCREENS } from "../tools/preview_ui.mjs";
import { layoutHud, loadHud, titleShows } from "../tools/preview_hud.mjs";

const ui = loadHud(), PHONE = SCREENS.phone, RP = new URL("../../JJK_RP/", import.meta.url).pathname;
const line = (W) => W.$.titles.at(-1)?.text ?? "";
const see = (W, dim = PHONE) => layoutHud(ui, line(W), dim);
const end = (path) => path.split("/").at(-1);
/** What picture a part of the panel shows right now. */
const shows = (W, part) => see(W).find((i) => i.kind === "image" && end(i.path) === part)?.texture.split("/").at(-1);
const says = (W, part) => strip(see(W).find((i) => i.kind === "label" && end(i.path) === part)?.lines.join("") ?? "").trim();
const taps = (W, dim) => see(W, dim).filter((i) => i.kind === "tap").map((t) => ({ button: Number(/button(\d)/.exec(t.path)[1]), slot: t.index, side: /\/(left|right)\//.exec(t.path)[1] }));
const face = (W, i) => see(W).find((x) => x.kind === "image" && x.path.endsWith(`button${i}/face`))?.texture.split("/").at(-1);
const casts = (W, p, key) => (W.st(p).cooldowns[key] ?? 0) > W.tick;
async function ready(o = {}) { const { W, p, st } = await solo({ grade: 3, ...o }); if (o.technique) W.technique(p, o.technique, o.grade ?? 3); else W.abilities.giveKit(p.$h); await W.run(30); return { W, p, st, slot: (item) => p.inv.slots.findIndex((s) => s?.typeId === item) }; }

test("panel: every part shows what the player has", async () => {
  const { W, p, st } = await ready(); p.hp = 10; await W.run(30); st().ce = 65; st().maximum = 42; await W.run(5);
  assert.deepEqual(["housing", "crest", "emblem", "state", "health", "energy", "maximum"].map((part) => shows(W, part)), ["f3", "k3", "t0", "s0", "h20", "c08", "m08"]);
  assert.deepEqual(["name", "health_text", "energy_text", "maximum_text"].map((part) => says(W, part)), [lang["jjk.technique.limitless"], "10/20", `${Math.floor(st().ce)}/325`, "42"]);
  p.hp = 0.4; st().ce = 0.4; st().maximum = 99.9; await W.run(5); assert.deepEqual([shows(W, "health"), shows(W, "maximum")], ["h01", "m19"], "a rest is never empty, almost full is not full"); assert.equal(says(W, "health_text"), "1/20");
  st().infinity = true; await W.run(5); assert.equal(shows(W, "state"), "s1"); st().zoneUntil = W.tick + 90; await W.run(5); assert.equal(shows(W, "state"), "s2"); st().burnoutUntil = W.tick + 90; await W.run(5); assert.equal(shows(W, "state"), "s3"); st().domainUntil = W.tick + 90; await W.run(5); assert.equal(shows(W, "state"), "s4"); clean(W);
});

test("panel: every run in a row fills a third of the rim, and it empties when the speed is gone", async () => {
  const { W, p, st } = await ready({ technique: "projection" }), seen = [shows(W, "state")]; assert.deepEqual([shows(W, "emblem"), says(W, "name")], ["t3", lang["jjk.technique.projection"]]);
  for (let i = 0; i < 4; i++) { st().ce = 200; W.use(p, "jjk:frame_run"); await W.run(16); seen.push(shows(W, "state")); } assert.deepEqual(seen, ["s0", "s5", "s6", "s7", "s7"]); await W.run(W.config.SPEED.lasts); assert.equal(shows(W, "state"), "s0"); clean(W);
});

test("panel: the health just lost stays in sight for a moment", async () => {
  const { W, p } = await ready(); p.hp = 20; await W.run(20); p.hp = 12; await W.run(5); assert.deepEqual([shows(W, "health"), shows(W, "lost")], ["h24", "g40"]); await W.run(25); assert.deepEqual([shows(W, "health"), shows(W, "lost")], ["h24", "g24"]);
});

test("panel: there is a picture for every grade, technique, state and step", async () => {
  const { W, p, st } = await ready(), missing = new Set(), look = () => { for (const i of see(W)) if (i.kind === "image" && !existsSync(`${RP}${i.texture}.png`)) missing.add(i.texture); };
  for (const technique of ["limitless", "shrine", "boogie_woogie", "projection", "ten_shadows"]) for (let grade = 0; grade < 5; grade++) { W.technique(p, technique, grade); st().burnoutUntil = 0; for (const [k, share] of [0, 0.01, 0.13, 0.5, 0.77, 0.99, 1].entries()) { p.hp = share * 20; st().ce = share * [100, 150, 225, 325, 450][grade]; st().maximum = share * 100; st().armed = k % 2 === 1; st().cooldowns = k % 3 === 0 ? Object.fromEntries(W.state.movesOf(st()).map((key) => [key, W.tick + 2500])) : {}; if (p.hp > 0) await W.run(5); look(); } st().burnoutUntil = W.tick + 500; await W.run(5); look(); }
  assert.deepEqual([...missing], []); assert.deepEqual(complaints(ui), []); clean(W);
});

test("panel: everything fits on every screen, whatever the numbers", async () => {
  const { W, p, st } = await ready({ grade: 4 }), wrong = []; p.maxHp = 40; for (const technique of ["limitless", "shrine", "boogie_woogie", "projection", "ten_shadows"]) for (const hp of [40, 7]) { W.technique(p, technique, 4); p.hp = hp; st().maximum = hp === 7 ? 88 : 100; await W.run(5); for (const [name, dim] of Object.entries(SCREENS)) for (const m of misfits(see(W, dim), dim)) wrong.push(`${technique}, ${name}: ${m}`); }
  assert.deepEqual([...new Set(wrong)].slice(0, 8), []);
});

test("panel: our line stays out of sight as a title, everybody else's titles do not", async () => {
  const { W } = await ready(); assert.ok(!titleShows(ui, line(W))); assert.ok(!titleShows(ui, W.hud.HIDDEN)); for (const title of ["You win", "", "Day 5", "jjk"]) assert.ok(titleShows(ui, title), title);
  assert.equal(layoutHud(ui, "You win", PHONE).length, 0, "somebody else's title draws no panel");
});

test("panel: the hearts step aside only while it is there, and it can be switched off", async () => {
  const { W, p, st } = await solo(), { HudElement, HudVisibility } = await import("@minecraft/server"), parts = () => W.$.hudParts.map((x) => [x.how, x.which.includes(HudElement.Health)]);
  W.changeDim(p, "nether"); W.changeDim(p, "overworld"); W.die(p); W.resetLogs(); W.respawn(p); await W.run(10); assert.deepEqual(parts(), [[HudVisibility.Hide, true]], "a respawn says it again");
  for (const hud of ["simple", "off"]) { st().settings.hud = "new"; await W.run(10); W.resetLogs(); st().settings.hud = hud; await W.run(60); assert.deepEqual(parts(), [[HudVisibility.Reset, true]], hud); assert.equal(W.$.titles.length, 1, "said once, then quiet"); assert.equal(see(W).length, 0, "nothing of it is left"); }
  assert.ok(W.$.actionbars.length === 0); st().settings.hud = "simple"; st().ce = 50; await W.run(20); assert.ok(W.$.actionbars.length > 0, "the simple one is the line above the hotbar"); clean(W);
});

test("panel: it is renewed often enough and not more often than needed", async () => {
  const { W, p } = await ready(); p.hp = 20; await W.run(60); W.resetLogs(); await W.run(200); const n = W.$.titles.length; assert.ok(n >= 4 && n <= 7, `${n} lines in ten seconds of rest`);
});

test("buttons: each one reaches the slot its item lies in, wherever the player keeps it", async () => {
  const { W, p, slot } = await ready(), items = ["jjk:blue", "jjk:red", "jjk:infinity", "jjk:hollow_purple", "jjk:maximum"];
  for (const order of [[0, 1, 2, 3, 4, 5], [8, 3, 6, 0, 1, 2], [5, 4, 20, 2, 1, 0]]) {
    for (const item of [...items, "jjk:handbook"]) p.inv.setItem(slot(item), undefined); const { ItemStack } = W.mc; [...items, "jjk:handbook"].forEach((item, i) => p.inv.setItem(order[i], new ItemStack(item))); await W.run(5);
    const want = items.map((item, button) => ({ button, slot: slot(item), side: "right" })).filter((t) => t.slot < 9); assert.deepEqual(taps(W).sort((a, b) => a.button - b.button), want);
  }
});

test("buttons: only on a touch screen, on the side the player chose", async () => {
  const { W, p, st } = await ready(); assert.ok(taps(W).length === 5 && taps(W).every((t) => t.side === "right")); st().settings.buttons = "left"; await W.run(5); assert.ok(taps(W).length === 5 && taps(W).every((t) => t.side === "left"));
  st().settings.buttons = "off"; await W.run(5); assert.equal(taps(W).length, 0); st().settings.buttons = "right"; p.inputMode = "KeyboardAndMouse"; await W.run(5); assert.equal(taps(W).length, 0); clean(W);
});

test("buttons: they show what each move is up to", async () => {
  const { W, p, st } = await ready(); await W.run(5); assert.deepEqual([0, 1, 2, 3, 4].map((i) => face(W, i)), ["b000", "b010", "b020", "b030", "bmx0"]);
  st().cooldowns.blue = W.tick + 100; st().ce = 30; st().infinity = true; st().maximum = 100; await W.run(3); assert.deepEqual([0, 1, 2, 3, 4].map((i) => face(W, i)), ["b001", "b010", "b023", "b032", "bmx1"]);
  assert.equal(strip(see(W).find((x) => x.path.endsWith("button0/wait")).lines.join("")).trim(), "5"); W.touch(p, p.inv.slots.findIndex((s) => s?.typeId === "jjk:maximum")); await W.run(5); assert.deepEqual([1, 4].map((i) => face(W, i)), ["b014", "bmx2"]); clean(W);
});

test("tap to cast: a tap casts at once and the hand goes back to what it held", async () => {
  const { W, p, slot } = await ready(); const { ItemStack } = W.mc; const sword = [...Array(9).keys()].find((i) => !p.inv.getItem(i)); p.inv.setItem(sword, new ItemStack("minecraft:iron_sword")); p.slot = sword; dummy(W, 6);
  W.touch(p, slot("jjk:blue")); await W.run(2); assert.ok(casts(W, p, "blue")); assert.equal(p.selectedSlotIndex, sword); await W.run(60); W.touch(p, slot("jjk:red")); await W.run(2); assert.ok(casts(W, p, "red")); assert.equal(p.selectedSlotIndex, sword); clean(W);
});

test("tap to cast: never leaves a move in the hand, and our own way back casts nothing", async () => {
  const { W, p, st, slot } = await ready(); p.slot = slot("jjk:blue"); W.touch(p, slot("jjk:infinity")); await W.run(3); assert.ok(st().infinity); assert.ok(!["jjk:blue", "jjk:red", "jjk:infinity", "jjk:hollow_purple", "jjk:maximum"].includes(p.inv.getItem(p.selectedSlotIndex)?.typeId)); assert.ok(!casts(W, p, "blue"), "the way back is not a tap");
});

test("tap to cast: a move that is already in the hand can be tapped too", async () => {
  const { W, p, slot } = await ready(), moves = ["jjk:blue", "jjk:red", "jjk:infinity", "jjk:hollow_purple", "jjk:maximum"]; p.slot = slot("jjk:blue"); await W.run(6); assert.ok(!moves.includes(p.inv.getItem(p.selectedSlotIndex)?.typeId), "the hand rests elsewhere"); assert.ok(!casts(W, p, "blue")); W.touch(p, slot("jjk:blue")); await W.run(2); assert.ok(casts(W, p, "blue"));
  p.inputMode = "KeyboardAndMouse"; p.slot = slot("jjk:red"); await W.run(20); assert.equal(p.selectedSlotIndex, slot("jjk:red"), "with a mouse it stays in the hand"); clean(W);
});

test("tap to cast: sneaking makes it the other form", async () => {
  const { W, p, slot } = await ready(); p.isSneaking = true; const from = { ...p.loc }; W.touch(p, slot("jjk:blue")); await W.run(5); assert.ok(p.loc.z > from.z + 3, "that was no warp");
});

test("tap to cast: not with a mouse or a controller, not when it is off, not for other things", async () => {
  for (const [mode, side] of [["KeyboardAndMouse", "right"], ["Gamepad", "right"], ["Touch", "off"]]) { const { W, p, st, slot } = await ready(); p.inputMode = mode; st().settings.buttons = side; const at = slot("jjk:blue"); p.slot = 8; W.touch(p, at); await W.run(5); assert.ok(!casts(W, p, "blue"), `${mode}, ${side}`); assert.equal(p.selectedSlotIndex, at, "the slot stays chosen"); }
  const { W, p, slot } = await ready(); p.slot = 8; W.touch(p, slot("jjk:handbook")); await W.run(5); assert.equal(p.selectedSlotIndex, slot("jjk:handbook")); assert.equal(p.forms.length, 0, "the book opens with Use, as ever"); clean(W);
});

test("settings from before v0.4 still count", async () => {
  for (const [old, now] of [[true, "new"], [false, "off"], [undefined, "new"], ["simple", "simple"], ["nonsense", "new"]]) { const { W, p } = await solo(); W.leave(p); await W.run(2); p.dyn?.set?.("jjk:save", JSON.stringify({ v: 1, gradeIndex: 1, settings: { hud: old } })); const q = await W.join("Yuji"); await W.run(5); assert.deepEqual([W.st(q).settings.hud, W.st(q).settings.buttons], [now, "right"], String(old)); }
});

// Our own look for the menus: the files the game would load, laid out on four screens with the forms the scripts really send.
import { test } from "node:test";
import { readdirSync, readFileSync, statSync } from "node:fs";
import { assert, clean, lang, render, solo, strip } from "./helpers.mjs";
import { complaints, layout, loadUi, misfits, parse, received, SCREENS } from "../tools/preview_ui.mjs";

const RP = new URL("../../JJK_RP/", import.meta.url).pathname, ui = loadUi();
const words = (items) => items.filter((i) => i.kind === "label" && strip(i.lines.join("")).trim());
const taps = (items) => items.filter((i) => i.kind === "tap");

/** Every page there is to find by tapping, each once, as the menu gets it. */
async function everyPage(W, p) {
  const pages = new Map(), todo = [[]];
  while (todo.length) {
    const path = todo.shift(); let last, step = 0;
    p.formResponder = (form) => { last = form; return step < path.length ? { selection: path[step++] } : { canceled: true, cancelationReason: "UserClosed" }; };
    W.use(p, "jjk:handbook"); for (let i = 0; i < 40 && W.handbook && (step < path.length || i < 3); i++) await W.run(2); await W.run(3);
    if (last?.kind !== "action" && last?.parts.every((x) => x.type !== "button")) continue;
    const page = received(last, render), name = strip(page.title), key = JSON.stringify([name, page.buttons.map((b) => b.icon ?? strip(b.text))]); if (pages.has(key)) continue; pages.set(key, { name, page });
    if (path.length < 2) page.buttons.forEach((b, i) => { if (i > 3 && (b.icon || strip(b.text)) && !/^(Use this|Settings)/.test(strip(b.text))) todo.push([...path, i]); else if (!path.length && i < 4) todo.push([i]); });
  }
  return [...pages.values()];
}

/** @type {[string, { grade: number, technique: string, journal: Record<string, number>, creative?: boolean }][]} */
const PLAYERS = [
  ["a beginner", { grade: 0, technique: "limitless", journal: {} }],
  ["half way", { grade: 2, technique: "shrine", journal: { "jjk:flyhead": 120, "jjk:lurker": 0, "jjk:mimic": 3 } }],
  ["at the end, in creative", { grade: 4, technique: "boogie_woogie", journal: { "jjk:flyhead": 999, "jjk:lurker": 999, "jjk:mimic": 999, "jjk:slit_woman": 999, "jjk:latchkey": 999, "jjk:ganesha": 999 }, creative: true }],
];
for (const [who, { grade, technique, journal, creative }] of PLAYERS) test(`screens: every page fits on every screen for ${who}`, async () => {
  const { W, p, st } = await solo({ grade }); st().technique = technique; st().journal = { ...journal }; st().xp = [40, 0, 620, 0, 99999][grade]; if (creative) p.gameMode = "Creative"; await W.run(10);
  const pages = await everyPage(W, p), wrong = []; assert.ok(pages.length >= 30, `only ${pages.length} pages`); assert.equal(pages.some(({ name }) => name === lang["jjk.book.test"]), !!creative);
  for (const { name, page } of pages) for (const [screen, dim] of Object.entries(SCREENS)) {
    const items = layout(ui, page, dim), say = (m) => wrong.push(`${name}, ${screen}: ${m}`); misfits(items, dim).forEach(say);
    assert.equal(page.buttons.length, W.handbook.SLOTS); const seen = new Set(items.filter((i) => i.kind !== "tap").map((i) => i.index)), hit = new Set(taps(items).map((t) => t.index));
    page.buttons.forEach((b, i) => { const there = !!(b.text.replace(/§./g, "") || b.icon); if (there && !seen.has(i)) say(`button ${i} (${strip(b.text)}) is not to be seen`); if (!there && (seen.has(i) || hit.has(i))) say(`place ${i} is empty but shows`); });
    if (page.body && !words(items).some((w) => w.index === undefined && strip(page.body).startsWith(w.lines[0]))) say("its text is missing");
    if (!taps(items).some((t) => t.press === "button.menu_exit")) say("no close button");
    if (screen.startsWith("phone")) for (const i of [...words(items), ...taps(items)]) if (i.x < dim[0] * 0.1 - 3 && i.kind === "tap" || i.x + (i.kind === "tap" ? i.w : 0) > dim[0] * 0.9 + 3) say(`${i.path} could be under the notch`);
  }
  assert.deepEqual([...new Set(wrong)].slice(0, 12), []); clean(W);
});

test("screens: her question fits with two, three and four answers, whatever she says", async () => {
  const { W } = await solo(), all = (part) => Object.entries(lang).filter(([k]) => k.startsWith(`jjk.slit_woman.${part}.`)).map(([, v]) => v), longest = (list) => list.reduce((a, b) => (b.length > a.length ? b : a));
  const says = [...all("ask"), ...all("even")], answers = ["yes", "no", "soso", "sweet"].map((part) => longest(all(part))), wrong = []; assert.ok(says.length >= 4);
  for (const face of ["masked", "bare"]) for (const body of says) for (const count of [2, 3, 4]) for (const [screen, dim] of Object.entries(SCREENS)) {
    const page = { title: W.forms.SKIN[`talk_${face}`] + lang[`jjk.slit_woman.${face}`], body, buttons: answers.slice(-count).map((text) => ({ text })) }, items = layout(ui, page, dim);
    misfits(items, dim).forEach((m) => wrong.push(`${face}, ${count}, ${screen}: ${m}`)); assert.deepEqual(taps(items).map((t) => t.press).sort(), [...Array(count).fill("button.form_button_click"), "button.menu_exit"]); assert.deepEqual(items.filter((i) => /talk_/.test(i.texture)).map((i) => i.texture), [`textures/ui/jjk_talk_${face}`]);
    assert.ok(items.find((i) => i.texture === "textures/ui/jjk_talk").y > dim[1] * 0.4, "the world has to stay in sight");
  }
  assert.deepEqual([...new Set(wrong)].slice(0, 8), []);
});

test("screens: forms without our mark stay the game's own, forms with it are ours alone", async () => {
  const { W } = await solo(), { namespace, ...hook } = JSON.parse(readFileSync(`${RP}ui/server_form.json`, "utf8")); assert.equal(namespace, "server_form"); assert.deepEqual(Object.keys(hook), ["main_screen_content", "long_form"]);
  assert.deepEqual(Object.keys(hook.long_form), ["modifications"]); assert.deepEqual(Object.keys(hook.main_screen_content), ["size", "modifications"]); for (const { modifications } of Object.values(hook)) for (const m of modifications) assert.equal(m.operation, "insert_back");
  const { binding_type, source_property_name, target_property_name } = hook.long_form.modifications[0].value[1]; assert.deepEqual([binding_type, target_property_name], ["view", "#visible"]);
  const stays = (title) => { let left = title; for (const [, mark] of source_property_name.matchAll(/'([^']+)'/g)) left = left.split(mark).join(""); return left === title; }; parse(source_property_name);
  for (const title of ["Shop", "", "§6Kit§r", "§0§lMenu", "The Handbook"]) { assert.ok(stays(title), title); assert.deepEqual(layout(ui, { title, body: "x", buttons: [{ text: "a" }, { text: "b" }] }, [640, 295]), []); }
  for (const mark of Object.values(W.forms.SKIN)) assert.ok(!stays(`${mark}x`)); const marks = [...Object.values(W.forms.SKIN), ...Object.values(W.handbook.PAGE), ...Object.values(W.handbook.FLAG)];
  for (const a of marks) { assert.match(a, /^(§[0-9a-f])+§r$/); for (const b of marks) if (a !== b) assert.ok(!a.includes(b), `${a} holds ${b}`); }
});

test("screens: the check finds each of the six things the game writes into its log", () => {
  assert.deepEqual(complaints(ui), []); const bad = (name, props, base) => { const one = new Map(ui), look = ui.get("jjk_book.look"); one.set("jjk_book.bad", { base, props: { type: "panel", ...props } }); one.set("jjk_book.look", { ...look, props: { ...look.props, controls: [{ "bad@jjk_book.bad": {} }] } }); assert.ok(complaints(one).length > 0, name); };
  bad("an unresolved name", { controls: [{ "x@jjk_book.nobody": {} }] }); bad("an unresolved base", {}, "common.nobody"); bad("an invalid anchor", { anchor_from: "middle" }); bad("an unknown type", { type: "picture" });
  bad("a size that needs itself", { size: ["100%", "100%c"], controls: [{ x: { type: "panel", size: ["100%", "50%"] } }] }); bad("a malformed expression", { bindings: [{ binding_name: "#title_text" }, { binding_type: "view", source_property_name: "((#title_text - 'a') = #title_text", target_property_name: "#visible" }] });
  bad("a loop", { bindings: [{ binding_type: "view", source_property_name: "(not #b)", target_property_name: "#a" }, { binding_type: "view", source_property_name: "(not #a)", target_property_name: "#b" }] });
});

test("screens: the pictures stay small", () => {
  const files = readdirSync(`${RP}textures/ui`).filter((f) => f.endsWith(".png")), total = files.reduce((n, f) => n + statSync(`${RP}textures/ui/${f}`).size, 0); assert.ok(total < 250 * 1024, `${total} bytes`);
});

test("toasts: a second one shows at once, and the news it pushed aside comes back", async () => {
  const { W, p } = await solo(); await W.run(30); const t = W.tick, at = (key) => { const part = strip(lang[key]).split("%")[0].trim(); return W.$.actionbars.filter((a) => a.tick >= t && strip(a.text).includes(part)).map((a) => a.tick - t); };
  W.ui.toast(p.$h, "jjk.toast.exorcised", ["jjk", "15"]); await W.run(6); W.ui.toast(p.$h, "jjk.toast.saved", undefined, "good"); await W.run(80); const news = at("jjk.toast.exorcised"), saved = at("jjk.toast.saved");
  assert.ok(saved.length && saved[0] <= 12, `the second waits: ${saved[0]}`); assert.ok(news.some((n) => n < saved[0]), "the first shows"); assert.ok(news.some((n) => n > saved.at(-1)), "and comes back"); clean(W);
});

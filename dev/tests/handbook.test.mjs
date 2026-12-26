/** The Handbook: every page at every grade, in our own look and as the game's plain list, and what each tap leads to. */
import test from "node:test";
import { assert, clean, lang, render, solo, strip, toastSeen } from "./helpers.mjs";

const buttons = (form) => form.parts.filter((x) => x.type === "button");
const words = (raw) => strip(render(raw ?? "")).trim();
const first = (button) => words(button.label).split("\n")[0];
const title = (form) => words(form.title);
const TABS = ["Skill Tree", "Moves", "Journal", "Guide"];
const COUNT = { tree: 21, moves: 21, journal: 23, guide: 17, page: 8, topic: 8 };
/** Places that hold only words or a picture in our look, so that nothing there can be tapped. */
const STILL = { moves: (i) => i > 4 && i % 4 !== 1, journal: (i) => i > 4 && i % 3 !== 2, page: (i) => i === 5 };
const kindOf = (W, form) => Object.keys(W.handbook.PAGE).find((k) => render(form.title).startsWith(W.forms.SKIN.book + W.handbook.PAGE[k]));

/** Opens the book, taps along `path` and answers with the page that is open at the end (undefined: the book closed on the way). */
async function follow(W, p, path, sneak = false) {
  const seen = []; let step = 0;
  p.formResponder = (form) => { seen.push(form); const tap = path[step++]; return tap === undefined || form.kind !== "action" ? { canceled: true, cancelationReason: "UserClosed" } : { selection: tap }; };
  W.use(p, "jjk:handbook", { sneak }); await W.run(path.length * 4 + 8); p.isSneaking = false;
  return seen.length === path.length + 1 ? seen.at(-1) : undefined;
}

/** Every page there is, each with one way to it. */
async function crawl(W, p, sneak) {
  const pages = new Map(), todo = [[]];
  while (todo.length) {
    const path = todo.shift(), form = await follow(W, p, path, sneak); if (!form) continue;
    const key = `${render(form.title)}|${form.parts.map((x) => render(x.label ?? "")).join("|")}`; if (pages.has(key)) continue;
    pages.set(key, { path, form }); if (form.kind === "action") buttons(form).forEach((b, i) => { if (!/§0§e§r/.test(render(b.label)) && !/^(Use this technique|Grade \d|Special grade)$/.test(first(b)) || first(b).startsWith("Grade") && i === 4) todo.push([...path, i]); });
  }
  return [...pages.values()];
}

test("handbook: every page at every grade, in our look and plain: the same pages, whole texts, the right number of buttons", async () => {
  for (const technique of ["limitless", "shrine", "boogie_woogie"]) for (const grade of technique === "shrine" ? [0, 1, 2, 3, 4] : [0, 4]) {
    const { W, p, st } = await solo({ grade }); W.state.setTechnique(p.$h, technique); st().journal = { "jjk:flyhead": 12, "jjk:lurker": 0 };
    const { SLOTS } = W.handbook, look = await crawl(W, p, false), plain = await crawl(W, p, true), at = `${technique} ${grade}`;
    for (const { form } of look) {
      if (form.kind !== "action") continue; const kind = kindOf(W, form); assert.ok(kind, `${at}: ${JSON.stringify(render(form.title))} has no layout`); assert.equal(buttons(form).length, SLOTS); const used = buttons(form).findLastIndex((b) => !render(b.label).includes(W.handbook.FLAG.empty)) + 1; assert.ok(used <= COUNT[kind], `${at}: ${title(form)} uses ${used} places of ${COUNT[kind]}`);
      assert.deepEqual(buttons(form).slice(0, 4).map(first), TABS); if (kind === "tree") assert.equal(used, 21);
    }
    for (const { form } of plain) { if (form.kind !== "action") continue; for (const b of buttons(form)) assert.ok(first(b), `${at}: an empty button in the plain list of ${title(form)}`); assert.doesNotMatch(render(form.title) + buttons(form).map((b) => render(b.label)).join(""), /§[01]/); }
    for (const { form } of [...look, ...plain]) for (const part of [form.title, ...form.parts.map((x) => x.label)]) assert.doesNotMatch(words(part), /jjk\.|%\d|%s|undefined|NaN|\{|\}/, `${at}: ${title(form)}`);
    const names = (pages) => [...new Set(pages.map(({ form }) => title(form)))].sort(); assert.deepEqual(names(plain), names(look), at); assert.equal(names(look).length, 1 + 3 + 12 + 1 + 3 + 1 + 1 + 9 + 1, `book, techniques, moves, journal, curses, stats, guide, topics, settings: ${names(look)}`); clean(W);
  }
});

test("handbook: every tap leads where it says", async () => {
  const { W, p, st } = await solo({ grade: 2 }); st().journal = { "jjk:flyhead": 1, "jjk:lurker": 0 }; const top = { "Skill Tree": "Sorcerer's Handbook", Moves: "Limitless" };
  for (const sneak of [false, true]) for (const { path, form } of await crawl(W, p, sneak)) {
    if (form.kind !== "action") continue;
    for (const [i, b] of buttons(form).entries()) {
      const name = first(b); if (name === "Use this technique") continue; const next = await follow(W, p, [...path, i], sneak); assert.ok(next, `${title(form)} > ${name} closed the book`);
      if (!name || STILL[kindOf(W, form)]?.(i)) { assert.equal(title(next), title(form), "a place without a button turns no page"); continue; }
      if (name === "Back") { assert.notEqual(title(next), title(form)); continue; }
      const want = !sneak && i < 4 || TABS.includes(name) ? top[name] ?? name : /^Grade \d$/.test(name) ? "Stats" : name.replace(/^Met.*/, ""); assert.equal(title(next), want, `${title(form)} > ${name}`);
    }
  }
  clean(W);
});

test("handbook: plain lists put what can be tapped first and the tabs last; Back stands at the end", async () => {
  const { W, p } = await solo({ grade: 1 });
  for (const { form } of await crawl(W, p, true)) { if (form.kind !== "action") continue; const names = buttons(form).map(first), at = names.findIndex((n) => n === "Back" || TABS.includes(n)); assert.ok(at >= 0, title(form)); assert.ok(names.slice(at).every((n) => n === "Back" || TABS.includes(n)), `${title(form)}: ${names}`); assert.ok(names.at(-1) === "Back" ? names.filter((n) => TABS.includes(n)).length === 0 : names.length - at === 3, `${title(form)}: ${names}`); }
});

test("handbook: sneaking and the setting both open plain menus, and the setting can be switched back there", async () => {
  const { W, p, st } = await solo(); const mark = (form) => render(form.title).includes(W.forms.SKIN.book);
  assert.ok(mark(await follow(W, p, []))); assert.ok(!mark(await follow(W, p, [], true))); assert.ok(p.inv.slots.some((s) => s?.typeId === "jjk:handbook"));
  const settings = async (sneak, plain) => { const list = await crawl(W, p, sneak); const { path } = list.find(({ form }) => form.kind === "modal"); let step = 0; p.formResponder = (form) => form.kind === "modal" ? { formValues: [1, 2, 1, true, plain] } : { selection: path[step++] }; W.use(p, "jjk:handbook", { sneak }); await W.run(40); p.isSneaking = false; };
  await settings(false, true); assert.deepEqual(st().settings, { particles: "medium", hud: "off", buttons: "left", ambience: true, plain: true }); assert.ok(!mark(await follow(W, p, []))); assert.ok(toastSeen(W, p, "saved"));
  await settings(false, false); assert.equal(st().settings.plain, false); assert.ok(mark(await follow(W, p, []))); clean(W);
});

test("handbook: the item says how to get plain menus, and is still the only one", async () => {
  const { W, p } = await solo(); await follow(W, p, []); await follow(W, p, []); const books = p.inv.slots.filter((s) => s?.typeId === "jjk:handbook"); assert.equal(books.length, 1); clean(W);
});

test("handbook: taking a technique, and jumping to a grade in creative only", async () => {
  const { W, p, st } = await solo(); const pages = await crawl(W, p, false), shrine = pages.find(({ form }) => title(form) === "Shrine"); assert.ok(!pages.some(({ form }) => title(form) === "Test grade"));
  const use = buttons(shrine.form).findIndex((b) => first(b) === "Use this technique"); assert.equal(use, 6); assert.equal(await follow(W, p, [...shrine.path, use]), undefined); assert.equal(st().technique, "shrine"); await W.run(100);
  p.gameMode = "Creative"; { const test = (await crawl(W, p, false)).find(({ form }) => title(form) === "Test grade"); assert.ok(test); await follow(W, p, [...test.path, 8]); assert.equal(st().gradeIndex, 3); } clean(W);
});

test("handbook: the tree says what comes next and the beads count the way there", async () => {
  const { W, p, st } = await solo(); st().bookTries = -1; const body = (f) => words(f.parts.find((x) => x.type === "body").label), beads = (f) => Number(/ring_(\d+)/.exec(buttons(f)[5].icon)[1]);
  let form = await follow(W, p, []); assert.equal(body(form), "Next: Red at Grade 3, 100 XP to go"); assert.equal(beads(form), 0); assert.match(words(buttons(form)[5].label), /^Grade 4\n0 \/ 100 XP$/);
  st().xp = 99; form = await follow(W, p, []); assert.equal(beads(form), 11); assert.equal(body(form), "Next: Red at Grade 3, 1 XP to go"); W.grade(p, 3); form = await follow(W, p, []); assert.equal(body(form), "Next: Special grade, 1100 XP to go"); W.grade(p, 4); form = await follow(W, p, []); assert.equal(body(form), lang["jjk.tree.done"]); assert.equal(beads(form), 12);
  const flags = (f) => buttons(f).slice(7, 11).map((b) => Object.entries(W.handbook.FLAG).find(([, c]) => render(b.label).startsWith(c))?.[0]); W.grade(p, 1); assert.deepEqual(flags(await follow(W, p, [])), ["lit", "lit", "next", "dim"]); clean(W);
});

test("handbook: where our look never answers, it asks once in the game's own menu, and both answers hold", async () => {
  const open = async (W, p, tap) => { const seen = []; p.formResponder = (form) => { seen.push(form); const at = seen.length === 1 ? tap : undefined; return at === undefined ? { canceled: true, cancelationReason: "UserClosed" } : { selection: at }; }; W.use(p, "jjk:handbook"); await W.run(20); return seen; };
  const ours = (W, form) => render(form.title).startsWith(W.forms.SKIN.book), asks = (form) => buttons(form).length === 2 && /can you see/.test(words(form.parts.find((x) => x.type !== "button")?.label ?? form.body));
  for (const answer of [0, 1]) {
    const { W, p, st } = await solo({ grade: 1 }); for (let i = 0; i < 2; i++) { const [form] = await open(W, p); assert.ok(ours(W, form)); }
    let seen = await open(W, p); assert.equal(seen.length, 1, "closing the question opens nothing"); assert.ok(!ours(W, seen[0]) && asks(seen[0]), "no question"); seen = await open(W, p, answer); assert.ok(asks(seen[0])); assert.equal(ours(W, seen[1]), answer === 0); assert.equal(st().settings.plain, answer === 1);
    for (let i = 0; i < 4; i++) { seen = await open(W, p); assert.ok(seen.length === 1 && !asks(seen[0]) && ours(W, seen[0]) === (answer === 0), "asked again"); } clean(W);
  }
  const { W, p, st } = await solo({ grade: 1 }); await open(W, p); await open(W, p, 1); assert.equal(st().bookTries, -1, "a tap proves it"); for (let i = 0; i < 4; i++) assert.ok(ours(W, (await open(W, p))[0])); clean(W);
});

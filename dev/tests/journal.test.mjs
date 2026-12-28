/** The Journal: four sections, the spirits by grade, and what opens when. */
import test from "node:test";
import { existsSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { assert, clean, lang, render, solo, strip } from "./helpers.mjs";
import { find, follow, layout, loadUi, misfits, plainly, received, SCREENS } from "../tools/preview_ui.mjs";

const RP = fileURLToPath(new URL("../../JJK_RP/", import.meta.url)), OWN = 7, ROW = 5;
const text = (b) => strip(b.text).trim(), first = (b) => text(b).split("\n")[0];
const KEYS = ["flyhead", "lurker", "mimic", "slit_woman", "latchkey", "ganesha"], GRADES = ["Grade 4", "Grade 3", "Grade 2", "Grade 1", "Special grade"];
const open = async (who, path, sneak = false) => { const form = await follow(who, ["Journal", ...path], sneak); assert.ok(form, `the book closed on the way to ${path}`); const page = received(form, render); return { ...page, title: plainly(page.title), body: strip(page.body) }; };
const reader = async (technique, grade, journal = {}) => { const who = await solo({ grade }); who.W.state.setTechnique(who.p.$h, technique); who.st().journal = { ...journal }; return who; };
const all = (count) => (count === undefined ? {} : Object.fromEntries(KEYS.map((k) => [`jjk:${k}`, count])));
/** The buttons of a page with a button and a note for each thing. */
const pairs = (page) => { const own = page.buttons.slice(OWN); return Array.from({ length: Math.floor(own.length / 2) }, (_, i) => ({ name: text(own[2 * i]), note: text(own[2 * i + 1]), icon: own[2 * i].icon, lit: own[2 * i].text })).filter(({ name }) => name); };

test("journal: four sections, each with how far one has come", async () => {
  const say = async (who) => pairs(await open(who, [])).map(({ name, note }) => `${name}: ${note}`);
  const who = await reader("limitless", 0); assert.deepEqual(await say(who), ["Cursed spirits: 0 of 6 met", "Cursed tools: 0 of 3 found", "Curse users: 1 of 6 known", "Sorcerers: 3 of 8 known"]);
  who.st().journal = { "jjk:flyhead": 4, "jjk:lurker": 0, "jjk:slit_woman": 1 }; who.W.grade(who.p, 2); assert.deepEqual(await say(who), ["Cursed spirits: 3 of 6 met", "Cursed tools: 1 of 3 found", "Curse users: 3 of 6 known", "Sorcerers: 5 of 8 known"]);
  who.st().journal = all(2); who.W.grade(who.p, 4); assert.deepEqual(await say(who), ["Cursed spirits: All 6 exorcised", "Cursed tools: 3 of 3 found", "Curse users: 6 of 6 known", "Sorcerers: 8 of 8 known"]);
  assert.ok((await say(await reader("shrine", 0))).includes("Curse users: 2 of 7 known"), "with her own technique one more"); clean(who.W);
});

test("journal: the spirits stand by grade, as a shape, as a portrait, and beaten", async () => {
  const who = await reader("shrine", 0), { W, st } = who, { CURSES } = W.config, { FLAG } = W.handbook; assert.deepEqual(Object.keys(CURSES).map((t) => t.slice(4)).sort(), [...KEYS].sort(), "a new curse needs a portrait and a line in the journal");
  for (const count of [undefined, 0, 1, 37]) {
    st().journal = all(count); const page = await open(who, ["Cursed spirits"]), rows = GRADES.map((_, i) => page.buttons.slice(OWN + ROW + ROW * i, OWN + ROW * (i + 2))); assert.deepEqual(page.buttons.slice(OWN, OWN + ROW).map(text), GRADES); assert.equal(page.body, `Exorcised ${count ? 6 : 0} of 6`);
    for (const [rank, row] of rows.entries()) {
      const here = KEYS.filter((k) => W.config.GRADES[rank].id === CURSES[`jjk:${k}`].gradeId); assert.ok(here.length, GRADES[rank]); assert.deepEqual(row.slice(here.length).map((b) => b.text), Array(ROW - here.length).fill(FLAG.empty));
      for (const [i, key] of here.entries()) {
        const card = row[i], name = lang[`entity.jjk:${key}.name`], met = count !== undefined; assert.equal(card.icon, `textures/ui/jjk_curse_${key}${met ? "" : "_dark"}.png`); assert.equal(first(card), met ? name : "Not met yet"); assert.deepEqual([FLAG.lit, FLAG.next].map((f) => card.text.includes(f)), [count > 0, count === 0]);
        assert.equal(text(card).split("\n")[1], !met ? lang[`jjk.journal.${key}`] : count === 0 ? "Not exorcised yet" : `Exorcised: ${count}`);
        const own = await open(who, ["Cursed spirits", OWN + ROW + ROW * rank + i]), about = own.body; assert.equal(own.title, met ? name : "Not met yet"); assert.equal(own.buttons[OWN].icon, card.icon); assert.ok(text(own.buttons[OWN]).startsWith(GRADES[rank]));
        assert.equal(about.includes(lang["jjk.journal.how_later"]), count === 0); assert.equal(about.includes(strip(lang[`jjk.curse.${key}.what`])), met); assert.equal(about.includes(strip(lang[`jjk.curse.${key}.how`])), count > 0); assert.equal(about.includes(strip(lang[`jjk.curse.${key}.hint`])), !met);
        if (!met) assert.ok(!`${own.title}${about}${text(own.buttons[OWN])}`.includes(name), `${key} gives its name away`);
      }
    }
  }
  clean(W);
});

test("journal: a grade with five curses still fits, one without a portrait still has its page, and a sixth is in the plain list", async () => {
  const who = await reader("limitless", 1), { W, st } = who, { CURSES } = W.config, { FLAG } = W.handbook, ui = loadUi(), extra = ["one", "two", "three", "four", "five"].map((k) => `jjk:${k}`), journal = { ...all(3), "jjk:one": 5, "jjk:two": 0 };
  try {
    for (const n of [2, 3, 5]) {
      const more = extra.slice(0, n); for (const k of more) CURSES[k] = { gradeId: "2", xp: 1, size: 1, weight: 1, grip: 1 }; st().journal = { ...journal }; const page = await open(who, ["Cursed spirits"]), at = OWN + ROW + ROW * 2, row = page.buttons.slice(at, at + ROW); // with the Mimic there are n + 1 of Grade 2
      assert.equal(page.buttons.length, W.handbook.SLOTS); assert.equal(row.filter((b) => b.text !== FLAG.empty).length, Math.min(ROW, n + 1)); assert.ok(row.every((b) => !b.text.includes(FLAG.wide)), "no names when there are more than two"); assert.equal(first(page.buttons[at + ROW]), lang["entity.jjk:slit_woman.name"], "the next grade stays in its row");
      const form = received(await follow(who, ["Journal", "Cursed spirits"]), render); for (const [screen, dim] of Object.entries(SCREENS)) { const items = layout(ui, form, dim); assert.deepEqual(misfits(items, dim, 28), [], screen); assert.equal(new Set(items.filter((i) => i.kind === "tap" && i.index >= at && i.index < at + ROW).map((i) => i.index)).size, Math.min(ROW, n + 1)); }
      for (let i = 1; i < Math.min(ROW, n + 1); i++) assert.equal((await open(who, ["Cursed spirits", at + i])).buttons[OWN].icon, undefined); const plain = await open(who, ["Cursed spirits"], true); assert.equal(plain.buttons.length, 6 + n + 1, "all of them, and Back"); for (const k of more) delete CURSES[k];
    }
    assert.deepEqual(W.$.errors, []);
  } finally { for (const k of extra) delete CURSES[k]; }
});

test("journal: a tool stays dark until the first exorcism of the curse that leaves it", async () => {
  const from = { shears: "slit_woman", spare_key: "latchkey", tusk: "ganesha" }, who = await reader("boogie_woogie", 3), { W, st } = who; assert.deepEqual(Object.keys(W.config.TOOLS), Object.keys(from));
  for (const [i, [key, curse]] of Object.entries(from).entries()) for (const count of [undefined, 0, 1, 9]) {
    st().journal = { ...all(5) }; if (count === undefined) delete st().journal[`jjk:${curse}`]; else st().journal[`jjk:${curse}`] = count; const found = count > 0, page = await open(who, ["Cursed tools"]), list = pairs(page), one = list[i], name = lang[`item.jjk:tool_${key}`], by = lang[`entity.jjk:${curse}.name`]; assert.equal(list.length, 3);
    const grade = GRADES[W.config.GRADES.findIndex(({ id }) => id === W.config.CURSES[`jjk:${curse}`].gradeId)]; assert.equal(one.name, found ? name : "Not found yet"); assert.equal(one.icon, found ? `textures/items/jjk_tool_${key}.png` : `textures/ui/jjk_tool_${key}_dark.png`); assert.ok(existsSync(RP + one.icon)); assert.equal(one.lit.startsWith(W.handbook.FLAG.lit), found);
    assert.ok(found ? one.note.endsWith(`Left by: ${by}`) : one.note === `Left behind by a ${grade} curse`, one.note); const own = await open(who, ["Cursed tools", OWN + 2 * i]); assert.equal(own.title, found ? name : "Not found yet"); assert.equal(own.body.includes(strip(lang[`jjk.lore.${{ shears: "shears", spare_key: "key", tusk: "tusk" }[key]}`])), found); assert.equal(own.body.includes("always leaves it behind"), !found);
    if (!found) for (const word of [name, by]) assert.ok(!`${own.title}${own.body}${text(own.buttons[OWN])}${one.name}${one.note}`.includes(word), `${word} is given away`);
  }
  // The numbers in the texts are those of the tools.
  const { shears, spare_key, tusk } = W.config.TOOLS; st().journal = all(1); assert.ok((await open(who, ["Cursed tools", OWN])).body.includes(`bleeds for ${(shears.wound.times * shears.wound.every) / 20} seconds`)); assert.ok((await open(who, ["Cursed tools", OWN + 2])).body.includes(`reaches ${spare_key.range} blocks and holds for ${spare_key.ticks / 20} seconds`)); assert.ok((await open(who, ["Cursed tools", OWN + 4])).body.includes(`carries you ${tusk.range} blocks`)); clean(W);
});

test("journal: people are heard of grade by grade; the one with the player's own technique first, and only there", async () => {
  const own = { limitless: ["Sorcerers", "Satoru Gojo"], shrine: ["Curse users", "Ryomen Sukuna"], boogie_woogie: ["Sorcerers", "Aoi Todo"], projection: ["Sorcerers", "Naoya Zen'in"], ten_shadows: ["Sorcerers", "Megumi Fushiguro"] }, wielders = Object.values(own).map(([, name]) => name), known = new Map();
  for (const technique of Object.keys(own)) for (let grade = 0; grade < 5; grade++) for (const side of ["Sorcerers", "Curse users"]) {
    const who = await reader(technique, grade), page = await open(who, [side]), list = page.buttons.map((b, i) => ({ i, b, name: text(b) })).slice(OWN).filter(({ name }) => name); assert.equal(page.title, side); const [home, wielder] = own[technique]; if (side === home) assert.equal(list[0].name, wielder); assert.ok(!list.some(({ name }) => wielders.includes(name) && name !== wielder));
    for (const { i, b, name } of list) {
      const later = /^You will hear of them at (.+)$/.exec(name); assert.ok(existsSync(RP + b.icon), b.icon); assert.equal(b.icon.endsWith("_dark.png"), !!later); assert.equal(b.text.startsWith(who.W.handbook.FLAG.lit), !later); if (later) assert.ok(GRADES.indexOf(later[1]) > grade, `${name} at ${GRADES[grade]}`);
      if (!later) known.set(name, Math.min(known.get(name) ?? 9, grade)); if (grade % 2) continue; const one = await open(who, [side, i]); assert.equal(one.title, later ? "Not heard of yet" : name); assert.equal(one.buttons[OWN].icon, b.icon); if (later) assert.equal(one.body, name); else assert.ok(one.body.length > 50 && one.body.length < 190, `${name}: ${one.body.length} letters`);
    }
    clean(who.W);
  }
  assert.deepEqual(Object.fromEntries(known), { "Satoru Gojo": 0, "Ryomen Sukuna": 0, "Aoi Todo": 0, "Naoya Zen'in": 0, "Yuji Itadori": 0, "Maki Zen'in": 0, "Juzo Kumiya": 0, "Nobara Kugisaki": 1, "Haruta Shigemo": 1, "Megumi Fushiguro": 0, Panda: 2, "Suguru Geto": 2, "Toge Inumaki": 3, "Kento Nanami": 3, "Toji Fushiguro": 3, Uraume: 3, "Yuta Okkotsu": 4, Kenjaku: 4 });
  for (const [key, words] of Object.entries(lang)) if (key.startsWith("jjk.who.")) assert.doesNotMatch(words, /\b(clan|family|appears?|fight (him|her|them)|meet)\b/i, key);
});

test("journal: the plain list has the same pages in the same order", async () => {
  const who = await reader("limitless", 0, { "jjk:flyhead": 3, "jjk:mimic": 0 }), names = (page) => page.buttons.map(first).filter((n) => n !== "Back"); assert.deepEqual(names(await open(who, [], true)).slice(0, 4), ["Cursed spirits", "Cursed tools", "Curse users", "Sorcerers"]);
  assert.deepEqual(names(await open(who, ["Cursed spirits"], true)), ["Flyhead", "Not met yet", "Mimic", "Not met yet", "Not met yet", "Not met yet"]); const fly = await open(who, ["Cursed spirits", 0], true); assert.match(fly.body, /^Grade 4\nExorcised: 3\n\n/); assert.deepEqual(fly.buttons.map(first), ["Back"]);
  assert.deepEqual(names(await open(who, ["Cursed tools"], true)), Array(3).fill("Not found yet")); assert.deepEqual(names(await open(who, ["Sorcerers"], true)).slice(0, 4), ["Satoru Gojo", "Yuji Itadori", "Maki Zen'in", "You will hear of them at Grade 3"]); clean(who.W);
});

test("journal: a save from before the journal opens with every page dark", async () => {
  const { W, p } = await solo(); W.leave(p); p.dyn?.set?.("jjk:save", JSON.stringify({ v: 1, ce: 80, xp: 40, gradeIndex: 0, technique: "shrine", kills: 9, blackFlashes: 1, bestChain: 1, settings: { particles: "low", hud: true, ambience: false } }));
  const q = await W.join("Yuji"); await W.run(60); const st = W.state.getState(q.$h); assert.equal(st.kills, 9, "the old save was not read"); assert.equal(st.chosen, true, "somebody who has played is not asked again"); const page = await open({ W, p: q }, ["Cursed spirits"]); assert.equal(page.body, "Exorcised 0 of 6"); assert.ok(find(page, "Not met yet") > OWN); clean(W);
});

test("journal: every curse has its two pictures", () => { for (const key of KEYS) for (const end of ["", "_dark"]) assert.ok(existsSync(`${RP}textures/ui/jjk_curse_${key}${end}.png`), `${key}${end}`); });

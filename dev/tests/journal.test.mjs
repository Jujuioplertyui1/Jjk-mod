/** The Journal: a dark shape and a hint, then who it is, then how to beat it. */
import test from "node:test";
import { existsSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { assert, clean, lang, render, solo, strip } from "./helpers.mjs";

const RP = fileURLToPath(new URL("../../JJK_RP/", import.meta.url));
const buttons = (form) => form.parts.filter((x) => x.type === "button");
const words = (raw) => strip(render(raw ?? "")).trim();
const body = (form) => words(form.parts.find((x) => x.type === "body")?.label);
const KEYS = ["flyhead", "lurker", "mimic", "slit_woman", "latchkey", "ganesha"];

async function open(W, p, path, sneak = false) {
  const seen = []; let step = 0; p.formResponder = (form) => { seen.push(form); const tap = path[step++]; return tap === undefined ? { canceled: true, cancelationReason: "UserClosed" } : { selection: tap }; };
  W.use(p, "jjk:handbook", { sneak }); await W.run(path.length * 4 + 8); p.isSneaking = false; assert.equal(seen.length, path.length + 1); return seen.at(-1);
}
const JOURNAL = 2, CARD = (i) => 5 + 3 * i;

test("journal: every curse in order of grade, as a shape, as a portrait, and beaten", async () => {
  const { W, p, st } = await solo(); assert.deepEqual(Object.keys(W.config.CURSES).map((t) => t.slice(4)).sort(), [...KEYS].sort(), "a new curse needs a portrait and a line in the journal");
  for (const [n, count] of [undefined, 0, 1, 37].entries()) {
    st().journal = count === undefined ? {} : Object.fromEntries(KEYS.map((k) => [`jjk:${k}`, count])); const page = await open(W, p, [JOURNAL]); assert.equal(buttons(page).length, CARD(6));
    assert.equal(body(page), n === 0 ? "Met 0 and exorcised 0 of 6" : n === 1 ? "Met 6 and exorcised 0 of 6" : lang["jjk.journal.complete"]);
    for (const [i, key] of KEYS.entries()) {
      const card = buttons(page)[CARD(i)], note = words(buttons(page)[CARD(i) + 1].label), name = lang[`entity.jjk:${key}.name`]; assert.equal(words(card.label), count === undefined ? "Not met yet" : name); assert.equal(card.icon, `textures/ui/jjk_curse_${key}${count === undefined ? "_dark" : ""}.png`);
      assert.equal(note, count === undefined ? lang[`jjk.journal.${key}`] : count === 0 ? "Not exorcised yet" : `Exorcised: ${count}`);
      const own = await open(W, p, [JOURNAL, CARD(i)]), text = body(own); assert.equal(words(own.title), count === undefined ? "Not met yet" : name); assert.equal(buttons(own)[5].icon, card.icon);
      assert.equal(text.includes(lang["jjk.journal.how_later"]), count === 0); if (lang[`jjk.curse.${key}.how`] !== "...") { assert.equal(text.includes(strip(lang[`jjk.curse.${key}.what`])), count !== undefined); assert.equal(text.includes(strip(lang[`jjk.curse.${key}.how`])), count > 0); assert.equal(text.includes(strip(lang[`jjk.curse.${key}.hint`])), count === undefined); }
      if (count === undefined) assert.ok(!`${words(own.title)}${text}${words(buttons(own)[5].label)}`.includes(name), `${key} gives its name away`);
    }
  }
  clean(W);
});

test("journal: the plain list has the same pages in the same order", async () => {
  const { W, p, st } = await solo(); st().journal = { "jjk:flyhead": 3, "jjk:mimic": 0 }; const home = await open(W, p, [], true), at = buttons(home).findIndex((b) => words(b.label) === "Journal"), page = await open(W, p, [at], true);
  assert.deepEqual(buttons(page).slice(0, 6).map((b) => words(b.label).split("\n")[0]), ["Flyhead", "Not met yet", "Mimic", "Not met yet", "Not met yet", "Not met yet"]); const fly = await open(W, p, [at, 0], true); assert.match(body(fly), /^Grade 4\nExorcised: 3\n\n/); assert.equal(buttons(fly).length, 1); clean(W);
});

test("journal: a curse without a portrait still has its card and its page", async () => {
  const { W, p, st } = await solo(); const { "jjk:ganesha": last } = W.config.CURSES; delete W.config.CURSES["jjk:ganesha"]; W.config.CURSES["jjk:nobody"] = { gradeId: "2", xp: 1, size: 1, weight: 1, grip: 1 };
  try { for (const count of [undefined, 0, 2]) { st().journal = count === undefined ? {} : { "jjk:nobody": count }; const page = await open(W, p, [JOURNAL]), i = buttons(page).findIndex((b, n) => n >= 5 && n % 3 === 2 && !b.icon); assert.ok(i > 0); assert.equal(buttons(page).length, W.handbook.SLOTS); const own = await open(W, p, [JOURNAL, i]); assert.equal(buttons(own)[5].icon, undefined); await open(W, p, [JOURNAL], true); } assert.deepEqual(W.$.errors, []); }
  finally { delete W.config.CURSES["jjk:nobody"]; W.config.CURSES["jjk:ganesha"] = last; }
});

test("journal: a save from before the journal opens with every page dark", async () => {
  const { W, p } = await solo(); W.leave(p); p.dyn?.set?.("jjk:save", JSON.stringify({ v: 1, ce: 80, xp: 40, gradeIndex: 0, technique: "shrine", kills: 9, blackFlashes: 1, bestChain: 1, settings: { particles: "low", hud: true, ambience: false } }));
  const q = await W.join("Yuji"); await W.run(60); const page = await open(W, q, [JOURNAL]); assert.equal(body(page), "Met 0 and exorcised 0 of 6"); assert.equal(W.state.getState(q.$h).kills, 9, "the old save was not read"); clean(W);
});

test("journal: every curse has its two pictures", () => { for (const key of KEYS) for (const end of ["", "_dark"]) assert.ok(existsSync(`${RP}textures/ui/jjk_curse_${key}${end}.png`), `${key}${end}`); });

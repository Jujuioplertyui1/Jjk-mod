/** The Slit-Mouthed Woman: every answer, silence, manners, and every attack: taken once, dodged once, broken off once. */
import test from "node:test";
import { assert, boot, checkEffects, checkEffectsAnywhere, clean, countItem, dealtTo, lang, render, solo } from "./helpers.mjs";
import { SLIT_WOMAN as S } from "../../JJK_BP/scripts/config.js";

const TYPE = "jjk:slit_woman", SHEARS = "jjk:slit_woman_shears";
const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const night = (W) => { W.$.timeOfDay = 18000; W.ov.light = W.ov.sky = 4; };
const labels = (form) => form.parts.filter((x) => x.type === "button").map((x) => x.label.translate);
const kinds = (form) => labels(form).map((k) => /^jjk\.slit_woman\.(\w+)\.\d$/.exec(k)?.[1]);
const hers = (W) => W.$.formLog.filter((f) => f.kind === "action" && kinds(f).every(Boolean));
const bodies = (W, type) => [...W.$.entities.values()].filter((e) => !e.gone && e.typeId === type);
const shown = (W, key) => [...W.$.actionbars, ...W.$.titles, ...W.$.messages].some((a) => `${a.text}\n${a.sub ?? ""}`.includes(lang[key].split("%")[0].trim()));

/** Answers her, one word per question; when there are no more words the form is closed. */
const say = (p, words, after = 5) => { p.formResponder = (form) => { const word = words.shift(); return word ? { selection: kinds(form).indexOf(word), after } : { canceled: true, cancelationReason: "UserClosed", after }; }; };

/** She stands four blocks in front of the player, at night. */
async function met({ z = 4.5, ...o } = {}) {
  const { W, p, st } = await solo({ grade: 2, ...o }); night(W); W.$.creatureTimers = true; const e = W.spawn(TYPE, { x: .5, y: 64, z });
  const mind = () => W.brain.mindOf(e.$h), data = () => mind()?.data, until = async (when, most = 400) => { const t = W.tick; while (!when()) { assert.ok(W.tick - t < most, `waited ${most} ticks for ${when}`); await W.run(1); p.hp = Math.max(p.hp, 12); } return W.tick - t; };
  return { W, p, st, e, mind, data, until, doing: (name) => W.brain.isDoing(mind(), name), asked: () => until(() => p.formOpen, 120) };
}
/** Already fighting, and only one attack is allowed: everything else has to wait. The player stands `far` blocks away. */
async function fighting(only, far, o = {}) {
  const f = await met(o); const { W, p, e, data } = f; W.attack(p, e, 1); assert.equal(data().stage, "fight"); if (o.hp) e.hp = o.hp;
  data().first = false; for (const k of ["step", "throw", "cuts"]) data().ready[k] = k === only ? 0 : Infinity;
  p.loc = { x: .5, y: 64, z: e.loc.z - far }; e.rot = { x: 0, y: 180 }; await f.until(() => f.doing(only), 40); return { ...f, start: f.mind().doing.since };
}
/** Her chunk goes and comes back: the script forgets her and starts again from what she remembers. */
const unload = async (W, e) => { W.mc.fire("entityRemove", () => ({ removedEntityId: e.$h.id, typeId: e.typeId })); W.mc.flush(); await W.run(20); W.reload(e); await W.run(4); };
const hits = (W, p, from) => dealtTo(W, p, from).map((d) => [d.tick - from, d.dealt]);

test("arrival: at night, 18 to 24 blocks away, she looks, then comes closer and asks once she is near", async () => {
  const only = (c) => { c.SPAWN.chance = 1; for (const k of Object.keys(c.SPAWN.kinds)) c.SPAWN.kinds[k].chance = k === TYPE ? 1 : 0; };
  const W = await boot({ noCurses: false, config: only }), p = await W.join("Yuji"); await W.run(20); W.grade(p, 2); W.ov.light = W.ov.sky = 4;
  W.$.timeOfDay = 1000; await W.run(400); assert.equal(bodies(W, TYPE).length, 0, "by day"); W.$.timeOfDay = 18000;
  for (let i = 0; i < 80 && !bodies(W, TYPE).length; i++) { for (const x of bodies(W, "jjk:flyhead")) W.mc.gone(x); await W.run(20); }
  const [e] = bodies(W, TYPE); assert.ok(e, "she never came"); const far = flat(e.loc, p.loc); assert.ok(far >= S.stage.least - .8 && far <= S.stage.most + .8, `${far} blocks away`);
  W.config.SPAWN.chance = 0; for (const x of bodies(W, "jjk:flyhead")) W.mc.gone(x); const { data } = W.brain.mindOf(e.$h); assert.equal(data.who, p.$h.id); assert.ok(p.$h.hasTag("jjk:asked"));
  p.formResponder = () => ({ selection: 0, after: 500 }); await W.run(S.look - 20); assert.equal(data.stage, "stand", "she is in no hurry"); await W.run(30); assert.equal(data.stage, "walk"); assert.equal(hers(W).length, 0);
  e.loc = { x: p.loc.x, y: 64, z: p.loc.z + 4 }; await W.run(12 + S.tilt + 14); assert.equal(data.stage, "ask"); assert.equal(hers(W).length, 1); assert.ok(p.formOpen); clean(W);
});

test("the question: every answer in every order, readable without our look, and never twice the same", async () => {
  const seen = new Set(), orders = new Set();
  for (let seed = 1; seed <= 10; seed++) {
    const { W, p, asked } = await met({ seed }); W.st(p).bookTries = -1; p.inv.setItem(12, new W.mc.ItemStack("minecraft:cookie", 2)); p.formResponder = () => ({ selection: 0, after: Infinity }); await asked();
    const [form] = hers(W); assert.deepEqual([...kinds(form)].sort(), ["no", "soso", "sweet", "yes"]); orders.add(kinds(form).join()); for (const k of labels(form)) seen.add(k);
    for (const x of [form.title, ...form.parts.map((y) => y.label)]) { const text = render(x); assert.ok(text.trim() && !text.includes("jjk."), text); } assert.ok(render(form.title).startsWith(W.forms.SKIN.talk_masked)); clean(W);
  }
  assert.ok(orders.size >= 5, `${orders.size} orders`); assert.ok(seen.size >= 10, `${seen.size} wordings`);
  const { W, p, asked } = await met(); p.formResponder = () => ({ selection: 0, after: Infinity }); await asked(); assert.ok(!kinds(hers(W)[0]).includes("sweet"), "nothing sweet, nothing to offer");
});

test("no: the scream, she is furious, and the first attack comes at once", async () => {
  for (const far of [4, 9]) {
    const { W, p, e, data, asked, until, doing } = await met(); say(p, ["no"]); await asked(); await until(() => data().stage === "fight"); assert.ok(data().rage && e.props.get("jjk:rage")); assert.ok(doing("reveal"));
    const t = W.tick; p.loc.z = e.loc.z - far; const waited = await until(() => dealtTo(W, p, t).length); assert.equal(hits(W, p, t)[0][1], S.snip.damage); assert.ok(waited >= S.reveal.length + S.snip.tell && waited <= S.reveal.length + 45, `first hit after ${waited}`);
    await until(() => !doing("snip") && !doing("step")); assert.ok(e.props.get("jjk:rage"), "still furious"); clean(W);
  }
});

test("yes: the mask comes off, and she asks again; yes makes you like her, no makes her furious", async () => {
  const { W, p, e, data, asked, until, doing } = await met(); W.st(p).bookTries = -1; say(p, ["yes", "yes"]); await asked(); const t = W.tick; await until(() => hers(W).length === 2); assert.ok(W.tick - t >= S.unmask + S.tilt, "too soon");
  const [, second] = hers(W); assert.ok(render(second.title).startsWith(W.forms.SKIN.talk_bare)); assert.deepEqual([...kinds(second)].sort(), ["no", "yes"]);
  await until(() => data().stage === "fight"); assert.ok(shown(W, "jjk.slit_woman.same")); assert.ok(!data().rage && !e.props.get("jjk:rage")); await until(() => doing("snip"), 20); const from = W.tick; await until(() => dealtTo(W, p, from).length); assert.ok(W.tick - from >= S.snip.tell - 1, "without a warning"); clean(W);
  const b = await met(); say(b.p, ["yes", "no"]); await b.until(() => b.data().stage === "fight"); assert.ok(b.data().rage); clean(b.W);
  const c = await met(); say(c.p, ["yes"]); await c.until(() => c.data().stage === "fight"); assert.ok(c.data().rage, "closing the second question is a no"); clean(c.W);
});

test("so-so: she puzzles for six seconds; walk away, or she asks again and then shrugs; hitting her starts a calm fight", async () => {
  const a = await met(); say(a.p, ["soso"]); await a.until(() => a.data().stage === "confused"); await a.W.run(S.confused - 10); assert.equal(hers(a.W).length, 1); a.p.loc.z -= 14; await a.until(() => a.data().stage === "leave", 20); await a.until(() => a.e.gone, S.leaving + 60); assert.equal(dealtTo(a.W, a.p).length, 0); clean(a.W);
  const b = await met(); say(b.p, ["soso", "soso"]); await b.until(() => hers(b.W).length === 2, 300); await b.until(() => b.data().stage === "leave", 300); assert.ok(shown(b.W, "jjk.slit_woman.shrug")); await b.until(() => b.e.gone, S.leaving + 60); clean(b.W);
  const c = await met(); say(c.p, ["soso"]); await c.until(() => c.data().stage === "confused"); await c.W.run(20); c.W.attack(c.p, c.e, 5); assert.equal(c.data().stage, "fight"); assert.ok(!c.data().rage); assert.ok(c.e.hp < c.e.maxHp); clean(c.W);
});

test("something sweet: she takes one, it is worth a little, she counts as met and goes", async () => {
  const { W, p, st, e, data, until } = await met(); p.inv.setItem(20, new W.mc.ItemStack("minecraft:cookie", 3)); const xp = st().xp; say(p, ["sweet"]); await until(() => data().stage === "leave"); W.attack(p, e, 9); assert.equal(e.hp, e.maxHp, "hurt while she takes it"); await W.run(S.takes + 4);
  assert.equal(countItem(p, "minecraft:cookie"), 2); assert.equal(st().xp - xp, S.sweetXp); assert.ok(Object.hasOwn(st().journal, TYPE)); assert.ok(shown(W, "jjk.slit_woman.thanks")); assert.ok(!shown(W, "jjk.toast.met"), "one line hides the other"); await W.run(50); assert.ok(shown(W, "jjk.toast.met")); await until(() => e.gone, S.taking + S.leaving + 60); assert.equal(st().xp - xp, S.sweetXp); assert.equal(dealtTo(W, p).length, 0); clean(W);
  const b = await met(); b.p.inv.setItem(20, new b.W.mc.ItemStack("minecraft:sugar", 1)); say(b.p, ["sweet"], 40); await b.asked(); await b.W.run(10); b.p.inv.setItem(20, undefined); await b.until(() => b.data().stage === "confused", 60); clean(b.W); // eaten in the meantime
  const c = await met(); c.p.inv.setItem(20, new c.W.mc.ItemStack("minecraft:sugar", 1)); say(c.p, ["sweet"]); await c.until(() => c.data().stage === "leave"); assert.equal(countItem(c.p, "minecraft:sugar"), 0); clean(c.W);
});

test("closing the question, or eight seconds of silence, is a no", async () => {
  const a = await met(); say(a.p, []); await a.asked(); await a.until(() => a.data().stage === "fight", 40); assert.ok(a.data().rage); assert.ok(shown(a.W, "jjk.slit_woman.silent")); clean(a.W);
  const c = await met(); say(c.p, [], 60); await c.asked(); await c.W.run(20); c.p.$h.applyDamage(1); await c.until(() => !c.p.formOpen, 80); await c.W.run(4); assert.equal(c.data().stage, "stand", "something bit them: that is no answer"); assert.ok(!c.data().rage); clean(c.W);
  const b = await met(); b.p.formResponder = () => ({ selection: 0, after: Infinity }); await b.asked(); const waited = await b.until(() => b.data().stage === "fight", 300); assert.ok(waited >= S.silence - 4 && waited <= S.silence + 6, `after ${waited}`); assert.ok(!b.p.formOpen, "her question is still on the screen"); assert.ok(b.data().rage); clean(b.W);
});

test("manners: not while they are hurt, near other monsters, asleep in a menu, or gone", async () => {
  const { W, p, e, data } = await met(); say(p, ["soso"]); p.$h.applyDamage(1); await W.run(S.calmFor - 6); assert.equal(hers(W).length, 0, "hurt a moment ago"); const z = W.spawn("minecraft:zombie", { x: 3.5, y: 64, z: .5 }); await W.run(200); assert.equal(hers(W).length, 0, "a zombie next to them");
  W.mc.gone(z); const fly = W.spawn("jjk:flyhead", { x: 7.5, y: 66, z: .5 }); await W.run(60); p.hp = 20; assert.equal(hers(W).length, 0, "another curse close by"); W.mc.gone(fly); await W.run(S.calmFor + S.wait * 2 + S.tilt + 20); assert.equal(hers(W).length, 1); assert.ok(!e.gone && data()); clean(W);
});

test("another screen is open: hers never opens over it, and never closes it", async () => {
  const { W, p, data, until } = await met(); let theirs = "open"; p.formResponder = (f) => f.title === "chest" ? { selection: 0, after: 420 } : { selection: kinds(f).indexOf("soso"), after: 5 };
  void new W.sui.ActionFormData().title("chest").button("ok").show(p.$h).then((r) => { theirs = r.selection; }); await W.run(400); assert.equal(theirs, "open", "she closed their screen"); assert.equal(dealtTo(W, p).length, 0, "being busy is not a no"); assert.notEqual(data().stage, "fight");
  await W.run(30); assert.equal(theirs, 0); await until(() => data().stage === "confused", 200); clean(W);
  // she has only just tilted her head when they open a book and walk off with it
  const c = await met(); await c.until(() => c.data().stage === "ask"); let book = "open"; c.p.formResponder = () => ({ selection: 0, after: 100 }); void new c.W.sui.ActionFormData().title("book").button("ok").show(c.p.$h).then((r) => { book = r.selection; }); await c.W.run(3); c.p.loc.z -= 20; await c.W.run(40); assert.equal(c.data().stage, "stand"); assert.equal(book, "open", "she closed their book"); await c.W.run(80); assert.equal(book, 0); clean(c.W);
  // the same with the mask already off: she waits for the second answer, but not for ever
  const b = await met(); b.p.formResponder = (f) => f.title === "chest" ? { selection: 0, after: 90 } : { selection: kinds(f).indexOf(kinds(f).length === 2 ? "no" : "yes"), after: 5 }; await b.until(() => b.e.props.get("jjk:mood") === 3); let chest; void new b.W.sui.ActionFormData().title("chest").button("ok").show(b.p.$h).then((r) => { chest = r.selection; }); await b.W.run(80); assert.equal(b.data().stage, "ask"); assert.equal(chest, undefined); await b.until(() => b.data().stage === "fight", 120); assert.equal(chest, 0); clean(b.W);
});

test("while she asks, neither can hurt the other", async () => {
  const { W, p, e, data, asked } = await met(); p.formResponder = () => ({ selection: 0, after: Infinity }); await asked(); await W.run(10); W.attack(p, e, 12); e.$h.applyDamage(7); assert.equal(e.hp, e.maxHp); assert.equal(data().stage, "ask");
  const hp = p.hp; assert.equal(W.brain.strike(e.$h, p.$h, 6), false); assert.equal(p.hp, hp); W.curses.scatterCurses(W.ov.$h, p.loc, 10); assert.equal(data().stage, "ask", "a Black Flash is no answer"); const z = W.spawn("minecraft:cow", { x: 3.5, y: 64, z: 3.5 }); W.attack(p, z, 2); assert.ok(z.hp < z.maxHp, "only she is safe"); clean(W);
});

test("they leave, die, or walk off while the question is open", async () => {
  const a = await met(); a.p.formResponder = () => ({ selection: 0, after: Infinity }); await a.asked(); a.W.leave(a.p); await a.W.run(20); assert.notEqual(a.data().stage, "ask"); await a.until(() => a.e.gone, S.lostFor + 80); clean(a.W);
  const b = await met(); b.p.formResponder = () => ({ selection: 0, after: Infinity }); await b.asked(); b.W.die(b.p); await b.W.run(10); assert.equal(b.data().stage, "stand"); assert.ok(!b.p.formOpen); b.W.respawn(b.p); say(b.p, ["soso"]); await b.until(() => b.data().stage === "confused", 200); clean(b.W);
  const c = await met(); c.p.formResponder = () => ({ selection: 0, after: Infinity }); await c.asked(); c.p.loc.z -= 20; await c.W.run(10); assert.equal(c.data().stage, "stand"); assert.ok(!c.p.formOpen, "her question is still on the screen"); clean(c.W);
  const d = await met(); d.p.formResponder = () => ({ selection: 0, after: Infinity }); await d.asked(); d.W.mc.gone(d.e); await d.W.run(10); assert.ok(!d.p.formOpen, "she is gone, her question is not"); assert.ok(!d.p.$h.hasTag("jjk:asked")); await d.W.run(200); clean(d.W);
});

test("two players: she cares about one; whoever hits her takes their place", async () => {
  const { W, p, e, data, until } = await met(); const q = await W.join("Nobara", { x: 4.5, y: 64, z: 1.5 }); q.formResponder = () => assert.fail("asked the wrong one"); say(p, ["soso"]); await until(() => data().stage === "confused"); assert.equal(q.forms.filter((f) => kinds(f).every(Boolean) && f.kind === "action").length, 0); assert.ok(p.$h.hasTag("jjk:asked") && !q.$h.hasTag("jjk:asked"));
  W.attack(q, e, 2); assert.equal(data().stage, "fight"); assert.equal(data().who, q.$h.id); assert.ok(q.$h.hasTag("jjk:asked") && !p.$h.hasTag("jjk:asked")); W.leave(q); await until(() => e.gone, S.lostFor + 120); assert.equal(bodies(W, SHEARS).length, 0); clean(W);
});

test("snip: twelve ticks of warning, a wound; sneak under it, or be somewhere else", async () => {
  const run = async (dodge) => { const { W, p, e, until, doing, start } = await fighting("snip", 2.6); while (W.tick - start < S.snip.tell - 5) await W.run(1); dodge?.(p, e); await until(() => !doing("snip")); return { W, p, start }; };
  const { W, p, start } = await run(); assert.deepEqual(hits(W, p, start)[0], [S.snip.tell, S.snip.damage]); await W.run(70); assert.ok(hits(W, p, start).filter(([, n]) => n === S.snip.bleeds).length >= 2, "no wound"); clean(W);
  for (const [name, dodge] of Object.entries({ sneaking: (q) => { q.isSneaking = true; }, "behind her": (q, e) => { q.loc.z = e.loc.z + 1.6; }, "far off": (q) => { q.loc.z -= 3; } })) { const r = await run(dodge); assert.deepEqual(hits(r.W, r.p, r.start), [], name); clean(r.W); }
});

test("step: she stands two blocks behind you, a heel clicks, and you have most of a second", async () => {
  const { W, p, e, start, until, doing } = await fighting("step", 8); while (W.tick - start < S.step.apart + 1) await W.run(1); assert.ok(Math.abs(flat(e.loc, p.loc) - S.step.behind) < .3, `${flat(e.loc, p.loc)} away`); assert.ok(e.loc.z < p.loc.z, "not behind"); assert.ok(W.$.sounds.some((s) => /slit_woman_heel/.test(s.id ?? s.name ?? JSON.stringify(s)) && s.tick >= start + S.step.apart));
  await until(() => !doing("step")); const [first, ...more] = hits(W, p, start); assert.deepEqual(first, [S.step.apart + S.step.tell, S.snip.damage]); assert.ok(more.every(([, n]) => n === S.snip.bleeds), "no opening after it"); assert.ok(W.tick - start - first[0] >= 40); clean(W);
  const b = await fighting("step", 8); await b.until(() => b.data().open); await b.W.run(3); b.W.attack(b.p, b.e, 1); assert.ok(b.doing("stagger"), "a blow did not break it off"); await b.W.run(20); assert.deepEqual(hits(b.W, b.p, b.start), []); clean(b.W);
  for (const [name, dodge] of Object.entries({ running: (q) => { q.loc.z += 4; }, "a step aside": (q) => { q.loc.x += 1.4; }, sneaking: (q) => { q.isSneaking = true; } })) { const c = await fighting("step", 8); await c.until(() => c.data().open); await c.W.run(6); dodge(c.p); await c.until(() => !c.doing("step")); assert.deepEqual(hits(c.W, c.p, c.start), [], name); clean(c.W); }
  const d = await fighting("step", 8); for (let x = -4; x <= 4; x++) for (let z = -8; z <= -4; z++) for (const y of [64, 65, 66]) if (z < d.p.loc.z - 1 || Math.abs(x) > 1) d.W.ov.blocks.set(`${x},${y},${z}`, "minecraft:stone"); const at = { ...d.e.loc }; await d.until(() => d.data().open || !d.doing("step")); assert.ok(flat(d.e.loc, at) < .6 || !d.W.ov.solidAt(d.e.loc), "stands in a wall"); clean(d.W);
});

test("thrown shears: down the lane and back, once each; a step aside is enough", async () => {
  const { W, p, e, start, until, doing } = await fighting("throw", 9); let most = 0; await until(() => { most = Math.max(most, bodies(W, SHEARS).length); return !doing("throw"); }); assert.equal(most, 1); const got = hits(W, p, start).filter(([, n]) => n === S.throw.damage); assert.equal(got.length, 2, JSON.stringify(hits(W, p, start))); assert.ok(got[0][0] >= S.throw.tell && got[1][0] - got[0][0] >= S.throw.stuck); assert.equal(bodies(W, SHEARS).length, 0, "they lie around"); assert.ok(e.events.some((x) => (x.id ?? x) === "jjk:catch") || e.props.get("jjk:mood") >= 10); clean(W);
  const b = await fighting("throw", 9); await b.W.run(6); b.p.loc.x += 1.8; await b.until(() => !b.doing("throw")); assert.deepEqual(hits(b.W, b.p, b.start), []); clean(b.W);
  const c = await fighting("throw", 9); await c.until(() => bodies(c.W, SHEARS).length === 1); await c.W.run(3); c.W.curses.scatterCurses(c.W.ov.$h, c.e.loc, 10); assert.ok(c.doing("stagger")); await c.W.run(2); assert.equal(bodies(c.W, SHEARS).length, 0); clean(c.W);
  const d = await fighting("throw", 9); for (let x = -3; x <= 3; x++) for (const y of [64, 65, 66]) d.W.ov.blocks.set(`${x},${y},0`, "minecraft:stone"); await d.until(() => !d.doing("throw")); assert.deepEqual(hits(d.W, d.p, d.start), [], "through a wall"); clean(d.W);
});

test("three line cuts below 40 percent: one after the other, each with its warning, then she is out of breath", async () => {
  const { W, p, e, start, until, doing } = await fighting("cuts", 6, { hp: 35 }); await until(() => !doing("cuts")); assert.deepEqual(hits(W, p, start), [1, 2, 3].map((n) => [n * S.cuts.tell, S.cuts.damage])); assert.ok(W.tick - start - 3 * S.cuts.tell >= 40, "no opening"); assert.ok(!e.gone); clean(W);
  const b = await fighting("cuts", 6, { hp: 35 }); for (let i = 0; i < 3; i++) { await b.W.run(4); b.p.loc.x += 2.2; await b.W.run(S.cuts.tell - 4); } await b.until(() => !b.doing("cuts")); assert.deepEqual(hits(b.W, b.p, b.start), [], "a step aside is not enough"); clean(b.W);
  const c = await met(); c.W.attack(c.p, c.e, 1); c.data().first = false; Object.assign(c.data().ready, { step: Infinity, throw: Infinity, cuts: 0 }); c.p.loc.z = c.e.loc.z - 6; await c.W.run(80); assert.ok(!c.doing("cuts"), "at full health"); clean(c.W);
});

test("a Black Flash close by: the shears lie on the ground for a second", async () => {
  const { W, p, e, data, doing, until } = await met(); W.attack(p, e, 1); await until(() => doing("snip"), 40); await W.run(4); const t = W.tick; W.curses.scatterCurses(W.ov.$h, p.loc, 10); assert.ok(doing("stagger")); await W.run(S.stagger + 4); assert.deepEqual(hits(W, p, t), []); assert.ok(!doing("stagger")); assert.equal(data().stage, "fight"); clean(W);
  const b = await met(); say(b.p, ["soso"]); await b.until(() => b.data().stage === "confused"); b.W.curses.scatterCurses(b.W.ov.$h, b.p.loc, 10); assert.equal(b.data().stage, "fight"); assert.ok(b.doing("stagger")); clean(b.W);
});

test("dawn: she puts the mask back on and is gone, whatever she was doing", async () => {
  const a = await met({ z: 14.5 }); await a.W.run(40); a.W.$.timeOfDay = 1000; a.W.ov.light = a.W.ov.sky = 15; await a.until(() => a.e.gone, S.dawn + 80); clean(a.W);
  const b = await met(); b.W.attack(b.p, b.e, 1); await b.W.run(30); b.W.$.timeOfDay = 1000; b.W.ov.light = b.W.ov.sky = 15; b.p.loc.z = b.e.loc.z - 20; await b.until(() => b.e.props.get("jjk:mood") === 20, 300); await b.until(() => b.e.gone, S.mend + 60); assert.ok(!b.p.$h.hasTag("jjk:asked")); clean(b.W);
});

test("far away: once she stands in their way again, then she gives up", async () => {
  const { W, p, e, data, until } = await met({ z: 14.5 }); await W.run(20); p.loc = { x: 80.5, y: 64, z: .5 }; await until(() => data().again, 60); const far = flat(e.loc, p.loc); assert.ok(far >= S.stage.again.least - .8 && far <= S.stage.again.most + .8, `${far} away`); assert.equal(data().stage, "stand"); await W.run(20); p.loc = { x: -80.5, y: 64, z: .5 }; await until(() => e.gone, 80); clean(W);
});

test("her chunk unloads: a fight stays a fight, a question starts again", async () => {
  const a = await met(); say(a.p, ["no"]); await a.until(() => a.data().stage === "fight" && !a.doing("reveal")); await unload(a.W, a.e); assert.equal(a.data().stage, "fight"); assert.ok(a.p.$h.hasTag("jjk:asked"), "she would not follow them any more"); assert.ok(a.data().rage && a.e.props.get("jjk:rage")); assert.equal(a.data().who, a.p.$h.id); clean(a.W);
  const b = await met(); b.p.formResponder = () => ({ selection: 0, after: Infinity }); await b.asked(); await unload(b.W, b.e); assert.equal(b.data().stage, "stand"); assert.ok(!b.p.formOpen); say(b.p, ["soso"]); await b.until(() => b.data().stage === "confused", 200); clean(b.W);
});

const EFFECTS = (W) => {
  const h = W.ov.$h, at = { x: .5, y: 65, z: 5 }, way = { x: 0, y: 0, z: -1 };
  const flying = (args) => ({ *[Symbol.iterator]() { let m; try { m = W.spawn(SHEARS, { x: .5, y: 65, z: 5 }).$h; } catch { /* nobody is there to load the chunk */ } yield* args(m); }, map(f) { return [...this].map(f); } }); // a fresh pair for every call: they do not live long
  return { arrive: [h, at], heel: [h, at], asks: [h, at, way], domain: [h, at, { x: .5, y: 65, z: 1 }, 0], unmask: [h, at, way], puzzled: [h, at], takes: [h, at, way], crack: [h, at], scream: [h, at, way], open: [h, at], snip: [h, at, way], wound: [h, at, way], apart: [h, at], behind: [h, at, way, S.snip.reach, S.step.width, S.step.tell], aims: [h, at, way, 12, S.throw.width, S.throw.tell], shears: [h, at, way],
    carry: flying((m) => [m, { x: .5, y: 65, z: 4.2 }, 0]), sticks: flying((m) => [h, m, at]), returns: flying((m) => [h, m, at]), caught: [h, at, way], lost: flying((m) => [m]), draws: [h, at, way, S.cuts.length, S.cuts.width, S.cuts.tell, 1], cut: [h, at, way, S.cuts.length], drops: [h, at], fades: [h, at], falls: [h, at, { x: .5, y: 64, z: 1 }] };
};
test("slit_woman_fx: budgets", () => checkEffects("slit_woman_fx", EFFECTS));
test("slit_woman_fx: never throws", () => checkEffectsAnywhere("slit_woman_fx", EFFECTS));

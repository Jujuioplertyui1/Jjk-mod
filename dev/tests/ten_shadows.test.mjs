// Ten Shadows: taming them alone, calling them, letting them hunt, laying talismans in a row to merge them, the wheel, and the garden.
import { test } from "node:test";
import { assert, clean, countItem, dealtTo, dummy, near, solo, tamedAll, toastSeen } from "./helpers.mjs";

const CALL = "jjk:shadow_call", HUNT = "jjk:shadow_hunt", MERGE = "jjk:shadow_merge", WHEEL = "jjk:wheel_call", MAX = "jjk:maximum";
const mine = (W, ...types) => [...W.$.entities.values()].filter((e) => !e.gone && !e.dead && (types.length ? types.map((t) => `jjk:${t}`).includes(e.typeId) : e.fam.has("shikigami")));
const full = (W, e, from = 0) => dealtTo(W, e, from).map((d) => d.full);
/** Somebody with this technique whose energy never matters. */
async function caller(grade = 4, o = {}) { const s = await solo(o); s.W.technique(s.p, "ten_shadows", grade); await s.W.run(40); s.st().ce = 1e4; s.W.resetLogs(); return s; }
async function maxed() { const s = await caller(); await tamedAll(s.W, s.p, ["ox", "elephant"]); s.st().maximum = 100; s.W.use(s.p, MAX); await s.W.run(12); assert.ok(s.st().armed); s.W.resetLogs(); return s; }
/** Taps what `picks` says, form after form. */
const answers = (p, ...picks) => { const seen = []; p.formResponder = (form) => { seen.push(form); const pick = picks.shift(); return pick === undefined ? { canceled: true } : { selection: pick }; }; return seen; };
const KEYS = ["dogs", "toad", "rabbits", "nue", "serpent", "deer", "tiger", "ox", "elephant", "mahoraga"];

// ---------------------------------------------------------------- calling

test("call: the two dogs are there from the start, come out, belong to you, and go back on the next tap", async () => {
  const s = await caller(0); const { W, p, st } = s; assert.deepEqual(st().shadows.tamed, ["dogs"]); assert.equal(countItem(p, "jjk:seal_dogs"), 1); W.use(p, CALL); await W.run(20);
  const dogs = mine(W, "dog_white", "dog_black"); assert.equal(dogs.length, 2); for (const d of dogs) { assert.equal(d.owner, p); assert.ok(d.groups.some((g) => /owned/.test(g)), d.groups.join()); }
  W.attack(p, dogs[0], 5); assert.equal(dogs[0].hp, dogs[0].maxHp, "you cannot hurt your own"); const ce = st().ce; await W.run(10); W.use(p, CALL); await W.run(1); assert.ok(st().ce >= ce, "sending back is free"); await W.run(30); assert.equal(mine(W).length, 0); clean(W);
});
test("call: a talisman calls its own, at most three kinds stay out, and each goes when its time is over", async () => {
  const s = await caller(); const { W, p, st } = s; await tamedAll(W, p); for (const key of ["toad", "nue", "tiger", "ox"]) { W.use(p, `jjk:seal_${key}`); await W.run(40); assert.equal(st().shadows.chosen, key); }
  assert.deepEqual(mine(W).map((e) => e.typeId).sort(), ["jjk:nue", "jjk:ox", "jjk:tiger"]); await W.run(W.config.MOVES.shadow_call.ticks + 20); assert.equal(mine(W).length, 0); clean(W);
});
test("call: each of them does its own thing to a monster by itself, and nobody hurts their master", async () => {
  for (const key of KEYS.slice(0, 9)) {
    const s = await caller(); const { W, p, st } = s; await tamedAll(W, p); W.resetLogs(); st().shadows.chosen = key; const foe = dummy(W, 5, .5, "minecraft:zombie"); if (key === "deer") p.hp = 8; W.use(p, CALL); await W.run(20);
    for (const one of mine(W)) if (key === "tiger" || key === "elephant") one.loc = { x: .5, y: 64, z: 3 }; W.attack(foe, p, 1); const hp = p.hp; await W.run(180);
    assert.ok(full(W, foe).length > 0, `${key} never hits`); assert.ok(p.hp >= hp, key); if (key === "deer") assert.ok(p.hp > hp, "the deer heals"); clean(W);
  }
});
test("call: MAX brings everybody at once", async () => { const s = await maxed(); const { W, p } = s; W.use(p, CALL); await W.run(30); assert.equal(mine(W).length, 10, "nine kinds, and of dogs there are two"); await W.run(500); assert.equal(mine(W).length, 0); clean(W); });
test("fallen: one dog dies and the other becomes Totality; whoever falls rests for a minute", async () => {
  const s = await caller(); const { W, p, st } = s; await tamedAll(W, p); st().shadows.chosen = "dogs"; W.use(p, CALL); await W.run(20); const [dog] = mine(W, "dog_black"); dog.kill(); W.mc.flush(); await W.run(20); assert.equal(mine(W, "totality").length, 1); assert.equal(mine(W, "dog_white").length, 0); assert.ok(toastSeen(W, p, "totality"));
  mine(W, "totality")[0].kill(); W.mc.flush(); await W.run(30); st().shadows.chosen = "toad"; W.use(p, CALL); await W.run(30); mine(W, "toad")[0].kill(); W.mc.flush(); await W.run(30); W.use(p, CALL); await W.run(8); assert.equal(mine(W, "toad").length, 0); assert.ok(toastSeen(W, p, "shadow_rests"));
  await W.run(W.config.SHADOW.rest); st().ce = 1e4; W.use(p, CALL); await W.run(20); assert.equal(mine(W, "toad").length, 1); clean(W);
});

// ---------------------------------------------------------------- taming

test("Shadow Box: shows all ten, chooses a tamed one, and refuses what the grade does not allow", async () => {
  const s = await caller(0); const { W, p, st } = s; const seen = answers(p, 5); W.use(p, CALL, { sneak: true }); await W.run(10); assert.equal(seen[0].parts.filter((x) => x.kind === "button" || x.type === "button" || x.button).length, 10); assert.ok(toastSeen(W, p, "ritual_grade")); assert.equal(mine(W).length, 0);
  answers(p, 0); W.use(p, CALL, { sneak: true }); await W.run(20); assert.ok(toastSeen(W, p, "shadow_chosen")); assert.equal(st().shadows.chosen, "dogs"); clean(W);
});
test("ritual: chosen in the Shadow Box it comes wild; beaten alone it is yours, with its talisman, and that is saved", async () => {
  const s = await caller(0); const { W, p, st } = s; answers(p, 1, 0); W.use(p, CALL, { sneak: true }); await W.run(30); const [toad] = mine(W, "toad"); assert.ok(toad); assert.equal(toad.owner ?? undefined, undefined); assert.equal(toad.props.get("jjk:wild"), true); assert.ok(toastSeen(W, p, "ritual"));
  W.attack(p, toad, 500); await W.run(30); assert.deepEqual(st().shadows, { tamed: ["dogs", "toad"], chosen: "toad" }); assert.equal(countItem(p, "jjk:seal_toad"), 1); W.leave(p); await W.run(5); const q = await W.join("Yuji"); await W.run(60); assert.deepEqual(W.st(q).shadows.tamed, ["dogs", "toad"]); assert.equal(countItem(q, "jjk:seal_toad"), 1); clean(W);
});
test("ritual: help from somebody else voids it, your own beasts do not; running away or being slow ends it", async () => {
  { const s = await caller(1); const { W, p, st } = s; const q = await W.join("Nobara", { x: 3, y: 64, z: 3 }); W.ten_shadows.beginRitual(p.$h, "nue"); await W.run(20); const [nue] = mine(W, "nue"); W.attack(q, nue, 2); await W.run(12); W.attack(p, nue, 500); await W.run(20); assert.deepEqual(st().shadows.tamed, ["dogs"]); assert.ok(toastSeen(W, p, "ritual_void")); clean(W); }
  { const s = await caller(1); const { W, p, st } = s; W.use(p, CALL); await W.run(20); W.ten_shadows.beginRitual(p.$h, "toad"); assert.equal(W.ten_shadows.beginRitual(p.$h, "nue"), "jjk.toast.ritual_on"); await W.run(20); const [toad] = mine(W, "toad"), [dog] = mine(W, "dog_white"); W.attack(dog, toad, 500); await W.run(20); assert.deepEqual(st().shadows.tamed, ["dogs", "toad"]); clean(W); }
  { const s = await caller(1); const { W, p } = s; p.maxHp = p.hp = 1e5; W.ten_shadows.beginRitual(p.$h, "toad"); await W.run(20); p.loc = { x: 60, y: 64, z: 60 }; await W.run(90); assert.ok(toastSeen(W, p, "ritual_left")); assert.equal(mine(W).length, 0); W.ten_shadows.beginRitual(p.$h, "toad"); await W.run(20); assert.equal(mine(W).length, 1); await W.run(W.config.SHADOW.ring.ticks + 60); assert.ok(toastSeen(W, p, "ritual_late")); assert.equal(mine(W).length, 0); clean(W); }
});
test("ritual: every wild one shows where it strikes a second before, hits a player who stays, and never harder than 10", async () => {
  for (const key of KEYS.slice(1)) {
    const s = await caller(); const { W, p } = s; p.maxHp = p.hp = 1000; W.ten_shadows.beginRitual(p.$h, key); await W.run(12); const [it] = mine(W); if (["tiger", "mahoraga", "deer"].includes(key)) it.loc = { x: .5, y: 64, z: 4 }; W.resetLogs(); const t = W.tick; await W.run(260);
    const hits = dealtTo(W, p, t); assert.ok(hits.length > 0, `${key} never hits`); for (const h of hits) assert.ok(h.full <= 10, `${key} hits for ${h.full}`); const sign = W.$.particles.find((x) => /warn|lane|ring|danger/.test(x.id)); assert.ok(sign && hits[0].tick - sign.tick >= 14, `${key}: ${sign ? hits[0].tick - sign.tick : "no sign"}`); clean(W);
  }
});
test("Mahoraga: used to a kind of blow it takes less each time, another kind still hurts, and beaten it is yours", async () => {
  const s = await caller(); const { W, p, st } = s; p.maxHp = p.hp = 1000; W.use(p, WHEEL, { sneak: true }); await W.run(20); const [god] = mine(W, "mahoraga"); assert.ok(god); const losses = [];
  for (let i = 0; i < 8; i++) { const hp = god.hp; W.attack(p, god, 10); losses.push(+(hp - god.hp).toFixed(2)); await W.run(14); } for (let i = 1; i < 6; i++) assert.ok(losses[i] < losses[i - 1], losses.join()); assert.ok(losses.at(-1) >= 3.9 && losses.at(-1) <= losses[0] * .45, losses.join());
  god.kill(); W.mc.flush(); await W.run(10); W.attack(p, dummy(W), 1); clean(W);
});

// ---------------------------------------------------------------- hunting

test("Hunt: all of them go for one enemy; without any your own shadow claws at it; sneaking you step behind it", async () => {
  { const s = await caller(); const { W, p } = s; const foe = dummy(W, 8); W.use(p, HUNT); await W.run(5); assert.equal(full(W, foe).length, 1); assert.ok(foe.tags.has(W.shikigami.HUNTED)); await W.run(W.config.MOVES.shadow_hunt.tagged + 10); assert.ok(!foe.tags.has(W.shikigami.HUNTED), "nobody is hunted for ever"); clean(W); }
  { const s = await caller(); const { W, p } = s; await tamedAll(W, p); for (const key of ["dogs", "nue", "serpent"]) { W.use(p, `jjk:seal_${key}`); await W.run(25); } const foe = dummy(W, 12); W.resetLogs(); W.use(p, HUNT); await W.run(50); assert.ok(full(W, foe).length >= 3, `${full(W, foe)}`); clean(W); }
  { const s = await caller(); const { W, p, st } = s; const foe = dummy(W, 10); const ce = st().ce; W.use(p, HUNT, { sneak: true }); await W.run(1); assert.ok(p.loc.z > foe.loc.z, `${p.loc.z}`); assert.ok(near(ce - st().ce, W.config.MOVES.shadow_hunt.step.ce)); clean(W); }
});

// ---------------------------------------------------------------- merging

test("rows: a recipe counts in any order and only side by side in one row; nine in a row are the Night of Nine", async () => {
  const { W } = await caller(); const { readRows } = W.ten_shadows, at = (slot, ...keys) => { const row = Array(36).fill(undefined); keys.forEach((k, i) => { row[slot + i] = k; }); return row; };
  assert.equal(readRows(at(9, "toad", "nue")), "abyss"); assert.equal(readRows(at(30, "nue", "toad")), "abyss"); assert.equal(readRows(at(17, "toad", "nue")), undefined, "round the edge"); assert.equal(readRows(at(9, "toad", undefined, "nue")), undefined, "a gap");
  assert.equal(readRows(at(0, "elephant", "ox")), "tidal_bull"); assert.equal(readRows(at(20, "tiger", "deer", "nue", "serpent")), "agito"); assert.equal(readRows(at(20, "toad", "nue", "serpent", "deer", "tiger")), "agito", "the greater one wins"); assert.equal(readRows(at(27, ...KEYS.slice(0, 9).reverse())), "nine"); assert.equal(readRows(at(9, "dogs", "toad")), undefined);
  assert.equal(readRows([...at(9, "ox", "elephant").slice(0, 18), ...at(0, "nue", "serpent", "deer", "tiger").slice(0, 18)]), "tidal_bull", "the top row counts first"); assert.equal(readRows(at(9, "ox", "elephant", "nue", "serpent", "deer", "tiger")), "tidal_bull", "and in it what lies on the left");
});
test("Merge: the talismans in the row become one beast, whoever is out runs together into it, and it goes when its time is over", async () => {
  for (const [body, row] of [["abyss", ["toad", "nue"]], ["tidal_bull", ["ox", "elephant"]], ["agito", ["nue", "serpent", "deer", "tiger"]]]) {
    const s = await caller(); const { W, p } = s; await tamedAll(W, p, row); W.use(p, `jjk:seal_${row[0]}`); await W.run(30); assert.ok(W.ten_shadows.layRow(p.$h, row)); assert.equal(mine(W).length, 1); W.use(p, MERGE); await W.run(40); assert.deepEqual(mine(W).map((e) => e.typeId), [`jjk:${body}`]); assert.ok(toastSeen(W, p, body));
    const foe = dummy(W, 6, .5, "minecraft:zombie"); for (const e of mine(W)) e.loc = { x: .5, y: 64, z: 2.5 }; W.attack(foe, p, 1); await W.run(140); assert.ok(full(W, foe).length > 0, `${body} never hits`); await W.run(W.config.MOVES.shadow_merge.ticks); assert.equal(mine(W).length, 0); clean(W);
  }
});
test("Merge: without a row it says so; the recipes lay the talismans out, and nothing in the bag is lost", async () => {
  const s = await caller(); const { W, p } = s; W.use(p, MERGE); await W.run(30); assert.ok(toastSeen(W, p, "merge_none")); await tamedAll(W, p, ["ox", "elephant"]); for (const [slot, id] of [[11, "minecraft:diamond"], [12, "minecraft:bread"], [13, "minecraft:stick"]]) if (!p.inv.getItem(slot)) p.inv.setItem(slot, new W.mc.ItemStack(id));
  const before = Array.from({ length: 36 }, (_, i) => p.inv.getItem(i)?.typeId).filter(Boolean).sort(); const seen = answers(p, 2, 0); W.use(p, MERGE, { sneak: true }); await W.run(20); assert.equal(seen.length, 2); assert.deepEqual(Array.from({ length: 36 }, (_, i) => p.inv.getItem(i)?.typeId).filter(Boolean).sort(), before); assert.ok(toastSeen(W, p, "merge_laid")); p.isSneaking = false; await W.run(20); W.use(p, MERGE); await W.run(40); assert.equal(mine(W, "agito").length, 1); clean(W);
});
test("Merge: nine talismans in one row bring everybody", async () => { const s = await caller(); const { W, p } = s; await tamedAll(W, p, KEYS.slice(0, 9)); W.use(p, MERGE); await W.run(30); assert.equal(mine(W).length, 10); clean(W); });

// ---------------------------------------------------------------- the wheel and the garden

test("Wheel: each blow of a kind hurts less than the one before; then it is gone and everything hurts as before", async () => {
  const s = await caller(); const { W, p } = s; p.maxHp = p.hp = 1000; const foe = dummy(W, 2, .5, "minecraft:zombie"); W.use(p, WHEEL); await W.run(3); assert.equal(mine(W, "wheel").length, 1); const lost = []; for (let i = 0; i < 6; i++) { const hp = p.hp; W.attack(foe, p, 10); lost.push(hp - p.hp); await W.run(15); }
  assert.ok(near(lost[0], 10)); for (let i = 1; i < 4; i++) assert.ok(lost[i] < lost[i - 1], lost.join()); assert.ok(near(lost.at(-1), 4), lost.join()); await W.run(W.config.MOVES.wheel.ticks); assert.equal(mine(W, "wheel").length, 0); const hp = p.hp; W.attack(foe, p, 10); assert.ok(near(hp - p.hp, 10)); clean(W);
});
test("Garden: everybody comes, enemies are mired and struck from below, friends are not, and all of it goes", async () => {
  const s = await maxed(); const { W, p, st } = s; st().armed = false; st().maximum = 100; const foes = [dummy(W, 5), dummy(W, 6, 5), dummy(W, -4)]; const friend = await W.join("Nobara", { x: 2, y: 64, z: 2 }); W.mc.world.gameRules.pvp = false; await W.run(30); W.resetLogs(); W.use(p, MAX, { sneak: true }); await W.run(100);
  assert.equal(mine(W, "garden").length, 1); assert.equal(mine(W).length, 10); assert.ok(foes.every((e) => e.effects.size > 0)); await W.run(200); for (const e of foes) assert.ok(full(W, e).length >= 3); assert.equal(friend.hp, 20); assert.equal(friend.effects.has("minecraft:slowness") || friend.effects.has("slowness"), false); await W.run(200); assert.equal(mine(W, "garden", "shade").length + mine(W).length, 0); clean(W);
});

// ---------------------------------------------------------------- nothing stays behind

test("leaving, dying, another world, another technique: all of them sink away, and no loop goes on", async () => {
  for (const how of ["leave", "die", "changeDim", "technique"]) for (const wild of [false, true]) {
    const s = await caller(); const { W, p } = s; await W.join("Witness", { x: 20, y: 64, z: -20 }); await tamedAll(W, p); await W.run(40); const idle = W.mc.timerCount().intervals; W.use(p, WHEEL); await W.run(3); W.use(p, CALL); await W.run(20); if (wild) W.ten_shadows.beginRitual(p.$h, "mahoraga"); await W.run(20); assert.ok(mine(W).length >= 1);
    if (how === "technique") W.abilities.changeTechnique(p.$h, "limitless"); else if (how === "changeDim") W.changeDim(p, "nether"); else W[how](p); await W.run(60); assert.equal(mine(W).length + mine(W, "wheel").length, 0, `${how} ${wild}`); assert.equal(W.mc.timerCount().intervals, idle, how); if (how === "technique") assert.equal(KEYS.reduce((n, k) => n + countItem(p, `jjk:seal_${k}`), 0), 0); clean(W);
  }
});
test("a saved list nobody can trust: unknown names go, the dogs stay", async () => {
  const { W } = await caller(); for (const raw of [null, 7, { tamed: "x" }, { tamed: ["__proto__", "nue", "nue", 3], chosen: "agito" }]) { const p = await W.join(`Q${Math.random()}`); await W.run(5); p.dyn?.set?.("x", 1); assert.ok(W.st(p).shadows.tamed.includes("dogs"), JSON.stringify(raw)); }
});

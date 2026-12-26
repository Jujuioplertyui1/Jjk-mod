/** The Latchkey: every attack lands when it said it would, every one has an answer, and nobody ever stays inside. */
import test from "node:test";
import { assert, boot, checkEffects, checkEffectsAnywhere, clean, dealtTo, inBlock, near, solo, toastSeen } from "./helpers.mjs";

const KEY = "jjk:latchkey";
const MOOD = { house: 0, waking: 1, awake: 2, left: 3, right: 4, reach: 5, inside: 6, spit: 7, curfew: 8, knock: 9, lunge: 10, doorHit: 11, cough: 12, flinch: 13, fade: 17 };
const mood = (e) => e.props.get("jjk:mood");
const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const heard = (W, id, from = 0) => W.$.sounds.filter((s) => s.id === `jjk.latchkey_${id}` && s.tick >= from);
const seen = (W, id, from = 0) => W.$.particles.filter((x) => x.id === `jjk:${id}` && x.tick >= from);
/** Runs until something is true, and says how long that took. */
async function until(W, what, most = 400, name = "it never happened") {
  for (let i = 0; i <= most; i++) { if (what()) return i; await W.run(1); }
  return assert.fail(name);
}
/** A Latchkey so many blocks in front of the player, on its feet, that only ever does what is named here. */
async function awake(z, odds = {}, o = {}) {
  const S = await solo({ grade: 4, ...o }); const { W } = S; W.$.creatureTimers = true;
  Object.assign(W.config.LATCHKEY.odds, { curfew: 0, slam: 0, reach: 0, cough: 0, tidy: 0, ...odds });
  const base = W.mc.timerCount(), e = W.spawn(KEY, { x: .5, y: 64, z: z + .5 }); e.$h.triggerEvent("jjk:calm"); W.mc.flush();
  return { ...S, e, base };
}
/** On their feet, in the open, right by the house. */
function outside(W, p, e, why = "") {
  assert.equal(p.mount, undefined, `${why}: still in the seat`); assert.ok(!inBlock(W, p), `${why}: in a block`);
  const d = flat(p.loc, e.loc); assert.ok(d > 1.2 && d < 5, `${why}: ${d.toFixed(1)} blocks from the house`); assert.ok(p.loc.y > 63.9 && p.loc.y < 65.5, `${why}: at height ${p.loc.y}`);
}

test("a house: three slow knocks, then it waits. Steps wake it, a blow, a tap, or patience", async () => {
  const make = async (z, change = () => {}) => { const S = await solo({ grade: 4 }); S.W.$.creatureTimers = true; change(S.W.config.LATCHKEY); return { ...S, e: S.W.spawn(KEY, { x: .5, y: 64, z: z + .5 }) }; };
  { const { W, e } = await make(16); await W.run(400); const k = heard(W, "knock"); assert.equal(k.length, 3); assert.ok(k[1].tick - k[0].tick >= 60 && k[2].tick - k[1].tick >= 60, "slow"); assert.equal(mood(e), 0); assert.equal(W.brain.isHidden(e.$h), true);
    e.loc.z = 8.5; await until(W, () => mood(e) === 1, 10); await until(W, () => mood(e) === 2, 60); assert.equal(heard(W, "window").length, 2, "one window after the other"); assert.equal(W.brain.isHidden(e.$h), false); clean(W); }
  { const { W, p, e } = await make(5, (c) => { c.house.wake = 9; }); p.isSneaking = true; e.loc.z = 5.5; await W.run(1); assert.equal(mood(e), 0); await W.run(150); assert.equal(mood(e), 0, "it hears a sneaking player"); e.loc.z = 3; await until(W, () => mood(e) === 1, 10); }
  { const { W, p, e } = await make(16); W.attack(p, e, 2); await W.run(1); assert.equal(mood(e), 1, "a blow"); }
  { const { W, p, e } = await make(16); W.tap(p, e); await W.run(1); assert.equal(mood(e), 1, "a tap"); await W.run(60); assert.equal(mood(e), 2); clean(W); }
  { const { W, e } = await make(16, (c) => { c.house.patience = 200; }); await W.run(190); assert.equal(mood(e), 0); await until(W, () => mood(e) === 2, 80); }
  { const { W, p, e } = await make(16); W.brain.flinch(e.$h, p.loc); await W.run(1); assert.equal(mood(e), 1, "a Black Flash"); }
});

test("slam: a ring for a second, then seven. A step aside is enough, and badly hurt it has a second hand", async () => {
  { const { W, p, e } = await awake(4, { slam: 1 }); const stood = { ...p.loc }; await until(W, () => dealtTo(W, p).length > 0, 60); const [ring] = seen(W, "warn_ring"), [hit] = dealtTo(W, p);
    assert.equal(hit.tick - ring.tick, 20); assert.equal(hit.dealt, 7); assert.ok(near(ring.vars["variable.life"], 1) && near(ring.vars["variable.s"], 1.6) && flat(ring.loc, stood) < .1, "the ring is where it lands"); assert.ok([3, 4].includes(mood(e)));
    const t = W.tick; await until(W, () => seen(W, "warn_ring", t).length > 0, 200); assert.ok(W.tick - t >= 40, "an opening"); clean(W); }
  { const { W, p } = await awake(4, { slam: 1 }); await until(W, () => seen(W, "warn_ring").length > 0, 60); await W.run(8); p.loc.x += 2.2; await W.run(30); assert.equal(dealtTo(W, p).length, 0, "stepped aside"); }
  { const { W, p, e } = await awake(4, { slam: 1 }); e.hp = 50; await until(W, () => seen(W, "warn_ring").length > 0, 60); const first = mood(e); await W.run(50); const rings = seen(W, "warn_ring"), hits = dealtTo(W, p);
    assert.equal(rings.length, 2); assert.equal(hits.length, 2); assert.ok(hits[1].tick - hits[0].tick >= 20); assert.notEqual(mood(e), first, "the other hand"); clean(W); }
  { const { W, p } = await awake(9, { slam: 1 }); await W.run(100); assert.equal(dealtTo(W, p).length, 0); }
});

test("reach: a lane for a second, two damage, and in. Five bites, five seconds, and out again", async () => {
  const { W, p, e } = await awake(6.5, { reach: 1 }); assert.equal(e.$h.getComponent("minecraft:rideable"), undefined, "no seat before that");
  await until(W, () => p.mount === e, 90); const sat = W.tick, [lane] = seen(W, "warn_lane"), [grab] = dealtTo(W, p); assert.equal(grab.tick - lane.tick, 20); assert.equal(grab.dealt, 2); assert.ok(sat - grab.tick <= 12); assert.equal(mood(e), 6);
  await W.run(10); assert.ok(toastSeen(W, p, "latchkey_inside"), "nobody told them how to get out"); await until(W, () => !p.mount, 110); assert.ok(W.tick - sat <= 102, `${W.tick - sat} ticks inside`);
  const bites = dealtTo(W, p).filter((d) => d.tick > sat); assert.equal(bites.length, 5); assert.ok(bites.every((d) => d.dealt === 1)); await W.run(4); assert.equal(mood(e), 7); outside(W, p, e, "after five seconds"); await until(W, () => mood(e) === 2, 60); clean(W);
});

test("reach: over it or beside it, nobody is caught", async () => {
  for (const [name, dodge] of Object.entries({ jump: (p) => { p.loc.y = 65.3; }, aside: (p) => { p.loc.x += 1.2; }, back: (p) => { p.loc.z -= 3; } })) {
    const { W, p, e } = await awake(6.5, { reach: 1 }); await until(W, () => seen(W, "warn_lane").length > 0, 60); await W.run(18); dodge(p); await W.run(20); assert.equal(dealtTo(W, p).length, 0, name); assert.equal(p.mount, undefined, name); await W.run(20); assert.equal(mood(e), 2); clean(W);
  }
});

/** Every way out of the house. `gone`: the player is not there any more, or somewhere else. `house`: whether it is still standing afterwards. */
const WAYS = {
  "five blows": { do: async ({ W, p }) => { for (let i = 0; i < 5; i++) { W.mc.swing(p); W.mc.flush(); await W.run(5); } }, ticks: 26 },
  "five jumps": { do: async ({ W, p }) => { for (let i = 0; i < 5; i++) { W.press(p, "Jump"); await W.run(5); } }, ticks: 26 },
  "sneaking out of the seat": { do: async ({ W, p, e }) => { for (let i = 0; i < 5; i++) { W.dismount(p); await W.run(8); if (i < 4) assert.equal(p.mount, e, "put back"); } }, ticks: 41 },
  "a friend": { do: async ({ W, other, e }) => { W.attack(other, e, 6); await W.run(12); W.attack(other, e, 6); }, ticks: 16 },
  "its death": { do: ({ W, other, e }) => { e.hp = 1; W.attack(other, e, 40); }, ticks: 3, house: false },
  "its removal": { do: ({ W, e }) => W.mc.gone(e), ticks: 3, house: false },
  "leaving the game": { do: ({ W, p }) => W.leave(p), ticks: 3, gone: true },
  "dying inside": { do: ({ W, p }) => W.die(p), ticks: 3, gone: true },
  "going creative": { do: ({ p }) => { p.gameMode = "Creative"; }, ticks: 3 },
  "another world": { do: ({ W, p }) => { W.dismount(p); W.changeDim(p, "nether"); }, ticks: 3, gone: true },
  "being teleported away": { do: ({ W, p }) => { W.dismount(p); p.loc = { x: 40.5, y: 64, z: 40.5 }; }, ticks: 6, gone: true },
  "a Black Flash": { do: ({ W, p, e }) => W.brain.flinch(e.$h, p.loc), ticks: 3 },
  "Infinity": { do: ({ st }) => { st().infinity = true; st().ce = 9e9; }, ticks: 45 },
};
for (const [name, way] of Object.entries(WAYS)) {
  test(`the way out: ${name}`, async () => {
    const S = await awake(6, { reach: 1 }); const { W, p, e, base } = S; const other = await W.join("Nobara", { x: 12, y: 64, z: 6 }); W.config.LATCHKEY.reach.every = 1e6;
    await until(W, () => p.mount === e, 90); e.hp = e.maxHp; await W.run(3); const t = W.tick; await way.do({ ...S, other });
    await until(W, () => !p.mount, 60, "still inside"); assert.ok(W.tick - t <= way.ticks, `it took ${W.tick - t} ticks`); await W.run(4);
    if (!way.gone) outside(W, p, e, name); else if (name === "being teleported away") assert.ok(p.loc.x > 30, "fetched back");
    await W.run(120); assert.equal(p.mount, undefined); if (way.house === false) assert.ok(e.gone || e.dead); else assert.equal(mood(e), 2, "back to normal"); clean(W);
    if (!e.gone) W.mc.gone(e); await W.run(300); assert.ok(W.mc.timerCount().intervals <= base.intervals + 1); clean(W);
  });
}

test("loaded again with somebody inside: they are let go, and it stands on its feet", async () => {
  const { W, p } = await solo({ grade: 4 }); W.$.creatureTimers = true; for (const k of Object.keys(W.config.LATCHKEY.odds)) W.config.LATCHKEY.odds[k] = 0; const h = W.ov.spawnEntity(KEY, { x: .5, y: 64, z: 3.5 }), e = W.mc.raw(h); h.triggerEvent("jjk:swallow"); await W.run(0); h.getComponent("minecraft:rideable")?.addRider(p.$h); W.mc.flush();
  await W.run(6); assert.equal(p.mount, undefined); assert.equal(mood(e), 2); clean(W);
  const fades = e.def.components["minecraft:environment_sensor"].triggers.filter((t) => t.event === "jjk:fade"); assert.equal(fades.length, 2);
  for (const t of fades) assert.ok(t.filters.all_of.some((f) => f.domain === "jjk:mood" && f.operator === "!=" && f.value === 6), "it never fades with somebody inside: the seat would be gone before the script can let them out");
});

test("curfew: three tolls and the dark, three raps in somebody's back, and a lunge that is announced", async () => {
  const { W, p, e } = await awake(7, { curfew: 1 }); await W.run(60); assert.equal(mood(e), 2, "only when it is hurt"); e.hp = 80; await until(W, () => mood(e) === 8, 20); const t = W.tick; await until(W, () => mood(e) === 9, 80);
  const tolls = heard(W, "bell", t - 1); assert.equal(tolls.length, 3); const dark = p.effects.get("darkness") ?? p.effects.get("minecraft:darkness"); assert.equal(dark?.duration, 80); assert.ok(![...p.effects.keys()].some((k) => k.includes("blindness")));
  assert.ok(e.loc.z < p.loc.z - 2, "behind them"); assert.ok(flat(e.loc, p.loc) > 3.5 && flat(e.loc, p.loc) < 6.5); await until(W, () => mood(e) === 10, 60); assert.equal(heard(W, "knock", t).length, 3); const from = { ...e.loc };
  const lane = seen(W, "warn_lane", t).at(-1); await until(W, () => dealtTo(W, p).length > 0, 40); const [hit] = dealtTo(W, p); assert.equal(hit.dealt, 8); assert.ok(hit.tick - lane.tick >= 20 && hit.tick - lane.tick <= 25, `${hit.tick - lane.tick}`);
  await W.run(30); assert.ok(flat(e.loc, from) > 2, "it lunged"); await until(W, () => mood(e) === 2, 60); const back = W.tick; p.hp = 20; await until(W, () => mood(e) === 8, 700); assert.ok(W.tick - t >= 600, `again after ${W.tick - t}`); assert.ok(back - t < 200); clean(W);
});

test("the lunge: a step aside, or a blow on the open door", async () => {
  const ready = async () => { const S = await awake(7, { curfew: 1 }); S.e.hp = 80; await until(S.W, () => mood(S.e) === 10, 200); await S.W.run(5); return S; };
  { const { W, p, e } = await ready(); p.loc.x += 2; await W.run(40); assert.equal(dealtTo(W, p).length, 0, "stepped aside"); assert.ok([2, 10].includes(mood(e))); clean(W); }
  { const { W, p, e } = await ready(); W.attack(p, e, 3); await W.run(1); assert.equal(mood(e), 11, "the door shuts on its tongue"); const t = W.tick; await W.run(38); assert.equal(mood(e), 11); assert.equal(dealtTo(W, p).length, 0, "and the lunge never comes"); await until(W, () => mood(e) === 2, 10); assert.ok(W.tick - t >= 40, "two seconds"); clean(W); }
  { const { W, p, e } = await ready(); const o = await W.join("Nobara", { x: .5, y: 64, z: e.loc.z - 2 }); if (mood(e) === 10) { W.attack(o, e, 3); await W.run(1); assert.equal(mood(e), 10, "from behind it is only a blow"); } assert.ok(p); }
});

test("walls, edges and strangers: no arm through a wall, nobody put into one, no house over a cliff, one guest at a time", async () => {
  const put = (W, x, y, z, type = "minecraft:stone") => W.ov.blocks.set(`${x},${y},${z}`, type);
  { const { W, p } = await awake(6.5, { reach: 1, slam: 1 }); for (let x = -9; x <= 9; x++) for (let y = 64; y < 69; y++) put(W, x, y, 3); await W.run(200); assert.equal(dealtTo(W, p).length, 0, "through a wall"); clean(W); }
  { const { W, p, e } = await awake(6, { reach: 1 }); W.config.LATCHKEY.reach.every = 1e6; await until(W, () => p.mount === e, 90); const { x, z } = e.loc;
    for (let i = -5; i <= 6; i++) for (let k = 2; k <= 12; k++) for (let y = 64; y < 68; y++) if (Math.max(Math.abs(i + .5 - x), Math.abs(k + .5 - z)) > 1.6) put(W, i, y, k);
    await until(W, () => !p.mount, 110); await W.run(5); assert.ok(!inBlock(W, p), `in a block at ${JSON.stringify(p.loc)}`); assert.ok(p.loc.y > 63.9); clean(W); }
  { const { W, p, e } = await awake(6, { curfew: 1 }); e.hp = 80; for (let x = -12; x <= 12; x++) for (let z = -14; z <= -2; z++) for (let y = 50; y < 64; y++) put(W, x, y, z, "minecraft:air"); W.config.LATCHKEY.curfew.every = 150;
    let low = 64; for (let i = 0; i < 700; i++) { p.hp = 20; p.loc = { x: .5, y: 64, z: .5 }; await W.run(1); low = Math.min(low, e.loc.y); } assert.ok(low > 63.5, `it fell to ${low}`); assert.ok(heard(W, "bell").length >= 6); clean(W); }
  { const { W, p, e } = await awake(6, { reach: 1 }); const other = await W.join("Nobara", { x: 12, y: 64, z: 12 }); await until(W, () => mood(e) === 6, 90); await W.run(1); e.$h.getComponent("minecraft:rideable").addRider(other.$h); await until(W, () => p.mount === e, 20); assert.equal(other.mount, undefined); clean(W); }
});

test("the chimney: two Flyheads while there is room, and not again for a while", async () => {
  const flies = (W) => [...W.$.entities.values()].filter((x) => x.typeId === "jjk:flyhead" && !x.gone && !x.dead);
  { const { W, e } = await awake(12, { cough: 1 }); await until(W, () => mood(e) === 12, 300); await W.run(110); assert.equal(flies(W).length, 2); assert.equal(heard(W, "cough").length, 3); await W.run(500); assert.equal(flies(W).length, 2); clean(W); }
  { const { W, e } = await awake(12, { cough: 1 }); W.config.SPAWN.capNearPlayer = 6; await W.run(600); assert.notEqual(mood(e), 12); assert.equal(flies(W).length, 0); }
});

test("it tidies up, reels, fades and leaves nothing behind", async () => {
  { const { W, e } = await awake(14, { tidy: 1 }); const chores = new Set(); for (let i = 0; i < 6000 && chores.size < 3; i++) { await W.run(1); if (mood(e) >= 14 && mood(e) <= 16) chores.add(mood(e)); } assert.equal(chores.size, 3); clean(W); }
  { const { W, p, e } = await awake(4, { slam: 1 }); await until(W, () => [3, 4].includes(mood(e)), 40); W.brain.flinch(e.$h, p.loc); await W.run(1); assert.equal(mood(e), 13); await W.run(14); assert.equal(dealtTo(W, p).length, 0, "the hand does not come down"); await W.run(5); assert.notEqual(mood(e), 13); }
  { const { W, p, e, base } = await awake(4, { slam: 1 }); e.$h.triggerEvent("jjk:fade"); await W.run(58); assert.ok(!e.gone); await W.run(10); assert.ok(e.gone, "nothing left but dust"); assert.equal(dealtTo(W, p).length, 0); await W.run(100); assert.ok(W.mc.timerCount().intervals <= base.intervals); clean(W); }
});

test("it arrives as a house, far enough off, with room round it", async () => {
  const W = await boot({ noCurses: false, config: (c) => { c.SPAWN.chance = 1; for (const k of Object.keys(c.SPAWN.kinds)) c.SPAWN.kinds[k].chance = 0; Object.assign(c.SPAWN.kinds["jjk:latchkey"], { chance: 1, grade: 0, rest: 0 }); } }); W.$.timeOfDay = 18000; W.ov.light = W.ov.sky = 4;
  const p = await W.join("Yuji"); const all = () => [...W.$.entities.values()].filter((x) => x.typeId === KEY && !x.gone); await until(W, () => all().length > 0, 6000, "none came"); const [e] = all(); assert.equal(mood(e), 0); assert.ok(flat(e.loc, p.loc) >= W.config.SPAWN.minDistance);
  await W.run(200); assert.ok(e.gone || W.$.sounds.some((s) => s.id === "jjk.latchkey_knock"), "it does not knock"); clean(W);
});

const effects = (W, p) => {
  const d = W.ov.$h, at = { x: .5, y: 65, z: 5 }, way = { x: 0, y: 0, z: -1 };
  return { knock: [d, at, way, true], light: [d, at, way, 1, true], rise: [d, at], slamTell: [d, at, { x: 1.5, y: 65, z: 3.5 }, 1.6, 20], slam: [d, at], reachTell: [d, at, way, 7, 1.4, 20], reach: [d, at, way, 7], grab: [d, at], gulp: [d, at, way], indoors: [p.$h],
    squeeze: [d, at], kick: [d, at, way], spit: [d, at, way], curtains: [d, at], toll: [d, at, 16, true], creep: [d, at], lungeTell: [d, at, way, at, 6, 2, 20], lunge: [d, at, way], snap: [d, at, way], doorHit: [d, at, way], cough: [d, at], tidy: [d, at, way, "wipe"], settle: [d, at], collapse: [d, at] };
};
test("latchkey_fx: budgets", () => checkEffects("latchkey_fx", effects));
test("latchkey_fx: anywhere", () => checkEffectsAnywhere("latchkey_fx", effects));

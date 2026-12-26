/**
 * The Lurkers hunt together: one shows itself, the others come from behind, only one strikes at a time, and every one of them wants to live.
 *   node --test dev/tests/lurker.test.mjs
 * The mock does not play goals, so the long way round and the claws are walked and dealt by `duel` below.
 */
import test from "node:test";
import { assert, boot, checkEffects, checkEffectsAnywhere, clean, dealtTo, gauge, solo } from "./helpers.mjs";
import { LURKER as L, SPAWN } from "../../JJK_BP/scripts/config.js";

const TYPE = "jjk:lurker";
const M = { hide: 0, hunt: 2, leap: 3, claw: 4, stagger: 5, creep: 6, search: 9, stalk: 10, freeze: 11, call: 12, circle: 13, feint: 14, coil: 15, retreat: 16, dig: 17, under: 18, erupt: 19, topple: 20 };
/** So many degrees off the view of somebody who stands at 0.5 64 0.5 and looks along +Z: positive = to their right. */
const around = (a, far) => ({ x: .5 - Math.sin((a * Math.PI) / 180) * far, y: 64, z: .5 + Math.cos((a * Math.PI) / 180) * far });
const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const mood = (e) => e.props.get("jjk:mood");
const mind = (W, e) => W.brain.mindOf(e.$h);
const data = (W, e) => mind(W, e).data;
const doing = (W, e) => mind(W, e)?.doing?.action.name ?? "";
const heard = (W, id, from = 0) => W.$.sounds.filter((s) => s.id === `jjk.lurker_${id}` && s.tick >= from);
const spot = (W, e, p) => W.lurker_pack.bearing(e.$h, p.$h);
const hold = (W, p) => { const hunt = W.lurker_pack.planFor(p.$h, W.tick); Object.defineProperty(hunt, "openAt", { get: () => 1e9, set() {}, configurable: true }); };
const immortal = (p) => { p.maxHp = p.hp = 1e6; };
const alive = (e) => !e.gone && !e.dead;
const facingTo = (p, e) => (Math.atan2(-(e.loc.x - p.loc.x), e.loc.z - p.loc.z) * 180) / Math.PI;

/** Night, somebody at 0.5 64 0.5 who looks along +Z, and Lurkers at [degrees off the view, blocks]. */
async function stage(spots, { awake = true, strikes = true, ...o } = {}) {
  const S = await solo({ grade: 3, ...o }), { W, p } = S; W.$.timeOfDay = 18000; W.ov.light = W.ov.sky = 4; W.$.creatureTimers = true; W.st(p).settings.ambience = false;
  const all = spots.map(([a, far]) => W.spawn(TYPE, around(a, far))); await W.run(1);
  if (awake) for (const e of all) { e.event("jjk:hunt"); data(W, e).prey = p.$h; data(W, e).seenAt = W.tick; }
  if (!strikes) hold(W, p);
  return { ...S, all };
}
async function until(W, what, most = 400) { for (let i = 0; i <= most; i++) { if (what()) return i; await W.run(1); } assert.fail(`never happened: ${what}`); }
/** The order the pack would give, as soon as it is free to take one. */
async function order(W, e, name, at) { data(W, e).feintAt = 1e9; await until(W, () => W.lurker_pack.LED.has(doing(W, e)), 90); if (at) e.loc = { ...at }; data(W, e).order = name; await until(W, () => data(W, e).order === "", 8); }

test("whoever notices you first rattles, and the heaps around it get up and come", async () => {
  const { W, all: [a, b, c] } = await stage([[0, 12], [60, 15], [0, 44]], { awake: false }); assert.deepEqual([a, b, c].map((e) => e.props.get("jjk:coat")).sort(), [0, 1, 2], "three coats");
  await until(W, () => doing(W, a) === "call", 60); const t = W.tick; assert.equal(mood(a), M.call); await W.run(L.call.ticks - 1); assert.equal(mood(b), M.hide); assert.equal(heard(W, "rattle").length, 1);
  await until(W, () => mood(b) > 0, L.answer[1] + 8); assert.ok(W.tick - t >= L.call.ticks + L.answer[0], "at once"); await W.run(60);
  assert.equal(mood(c), M.hide, "too far away to have heard it"); assert.equal(heard(W, "rattle").length, 1, "one call is enough"); assert.ok(data(W, b).prey && mood(b) > 0, "it does not come"); clean(W);
});

test("a blow silences the caller, and nobody else calls for a while", async () => {
  const { W, p, all: [a, b] } = await stage([[0, 12], [60, 15]], { awake: false }); await until(W, () => doing(W, a) === "call", 60); await W.run(8); W.attack(p, a, 2); await W.run(1);
  assert.equal(mood(a), M.stagger); await W.run(L.call.again - 40); assert.equal(mood(b), M.hide, "they came all the same"); assert.equal(heard(W, "rattle").length, 1); clean(W);
});

test("alone it lies still until you are close, and then it is out and at you", async () => {
  const { W, p, all: [e] } = await stage([[20, 11]], { awake: false }); immortal(p); await W.run(300); assert.equal(mood(e), M.hide, "it gave itself away"); assert.deepEqual([e.loc.x, e.loc.z], [around(20, 11).x, around(20, 11).z]);
  e.loc = around(20, 5); const t = W.tick; await until(W, () => mood(e) === M.leap, 60); const [hiss] = heard(W, "hiss", t); assert.ok(hiss && W.tick - hiss.tick >= L.pounce.after && W.tick - t >= 10 + L.pounce.after, "no warning"); clean(W);
});

test("one shows itself, the others take the sides; new parts when you turn, when one is hurt and when one dies", async () => {
  const { W, p, all } = await stage([[10, 7], [95, 8], [-110, 8]], { strikes: false }), roles = () => all.filter(alive).map((e) => data(W, e).role); await W.run(20);
  assert.deepEqual(roles(), ["face", "flank", "flank"]); assert.ok(data(W, all[1]).post > 0 && data(W, all[2]).post < 0, "both the same way round");
  W.look(p, spot(W, all[1], p).angle); await W.run(25); assert.deepEqual(roles(), ["flank", "face", "flank"], "you turned"); all[1].hp = 13; W.attack(p, all[1], 1); await W.run(25); assert.equal(data(W, all[1]).role, "flank", "a hurt one stays in front");
  const face = all.find((e) => data(W, e).role === "face"); W.attack(p, face, 100); await W.run(25); assert.deepEqual(roles().sort(), ["face", "flank"], "one died"); clean(W);
});

test("the face stays in front of you, sways and feints; the others end up behind you", async () => {
  const { W, p, all: [face, ...rest] } = await stage([[10, 8], [62, 9], [-70, 9]], { strikes: false }); immortal(p); await W.run(300); let front = 0, still = 0, feints = 0, was = 0, last = { ...face.loc };
  for (let i = 0; i < 600; i++) { await W.run(1); const { angle, far } = spot(W, face, p); front += Math.abs(angle) < 62 && far > 5 && far < 10.2 ? 1 : 0; still += flat(face.loc, last) < .01 ? 1 : 0; last = { ...face.loc }; feints += mood(face) === M.feint && was !== M.feint ? 1 : 0; was = mood(face); }
  assert.ok(front > 540, `in front for ${front} of 600 ticks`); assert.ok(still > 60 && still < 450, `it stood for ${still} ticks`); assert.ok(feints >= 2, `${feints} feints`); assert.ok(heard(W, "drum").length > 1); assert.equal(dealtTo(W, p).length, 0, "a feint hurt");
  for (const e of rest) { const { angle, far } = spot(W, e, p); assert.ok(Math.abs(angle) > 110 && far > 3.4 && far < 6.2, `waits at ${Math.round(angle)} degrees, ${far.toFixed(1)} blocks`); } assert.ok(spot(W, rest[0], p).angle * spot(W, rest[1], p).angle < 0, "both on one side"); clean(W);
});

test("looked at, it stands still in the middle of a step; looked at for long, it slips away", async () => {
  const { W, p, all: [, e] } = await stage([[0, 7], [62, 8]], { strikes: false }); immortal(p); await W.run(15); assert.equal(mood(e), M.stalk); W.look(p, 40); await W.run(8); assert.equal(mood(e), M.freeze); const at = { ...e.loc };
  await W.run(L.stare.ticks - 15); assert.ok(flat(e.loc, at) < .02, `it moved ${flat(e.loc, at)}`); W.look(p, -20); await W.run(12); assert.equal(mood(e), M.stalk); assert.ok(flat(at, e.loc) > .5, "it does not come on");
  e.loc = around(62, 8); W.look(p, 40); await W.run(8); const from = { ...e.loc }; let gone = 0; for (let i = 0; i < 2 * L.stare.ticks + 30; i++) { await W.run(1); gone = Math.max(gone, flat(from, e.loc)); } assert.ok(gone > 1.5, `after six seconds it is ${gone.toFixed(1)} blocks away`); clean(W);
});

test("when it slips away it goes behind something, if there is something on either side", async () => {
  for (const side of [1, -1]) {
    const { W, p, all: [e] } = await stage([[0, 8]], { strikes: false }); immortal(p); for (let x = 1; x <= 5; x++) for (let y = 64; y <= 66; y++) W.ov.blocks.set(`${side > 0 ? x : -x},${y},6`, "minecraft:stone"); await W.run(6);
    e.loc = around(0, 8); const me = data(W, e); W.lurker_pack.planFor(p.$h, W.tick).partUntil = 1e9; me.role = "flank"; me.slipUntil = W.tick + L.stare.slip; me.looked = 0; await W.run(L.stare.slip); assert.ok((e.loc.x - .5) * side > 1.5, `it went to ${e.loc.x.toFixed(1)}, the wall is at ${side * 3}`); clean(W);
  }
});

test("one strike at a time, always with its sound first; two only when you are at half health, and never at the same moment", async () => {
  for (const share of [1, .4]) {
    const { W, p, all } = await stage([[0, 7], [90, 7], [-90, 7]]), leaps = [], struck = new Set(); immortal(p); let most = 0, before = [0, 0, 0];
    for (let i = 0; i < 2400; i++) {
      p.hp = share * p.maxHp; if (i % 160 === 0) W.look(p, i); await W.run(1); const now = all.map(mood), busy = all.filter((e) => ["pounce", "claw", "under", "erupt"].includes(doing(W, e)) && !data(W, e).over); most = Math.max(most, busy.length); for (const e of busy) struck.add(e.id);
      now.forEach((m, k) => { if (m === M.leap && before[k] !== M.leap) leaps.push(W.tick); }); before = now;
    }
    const gaps = leaps.slice(1).map((t, i) => t - leaps[i]); process.stdout.write(`# at ${share * 100}% health: ${leaps.length} leaps in two minutes, closest ${Math.min(...gaps)} ticks, ${most} at once\n`);
    assert.ok(leaps.length >= 12, `${leaps.length} leaps`); assert.ok(Math.min(...gaps) >= (share === 1 ? 40 : 20), `two leaps ${Math.min(...gaps)} ticks apart`); assert.ok(most <= (share === 1 ? 1 : 2), `${most} at once`); assert.ok(struck.size > 1, "always the same one");
    for (const t of leaps) assert.ok(heard(W, "hiss").some((s) => t - s.tick >= L.pounce.after && t - s.tick <= L.pounce.tell + L.pounce.late), `a leap without a sound at ${t}`); clean(W);
  }
});

test("the leap: five from the front, six from behind, nothing beside it, and a blow in time stops it", async () => {
  for (const [a, how] of [[0, "stands"], [180, "stands"], [0, "steps"], [180, "hits"]]) {
    const { W, p, all: [e] } = await stage([[a, 4.6]], { strikes: false }); immortal(p); await W.run(6); await order(W, e, "pounce"); const t = W.tick; assert.equal(doing(W, e), "pounce"); assert.equal(mood(e), M.coil);
    if (how === "hits") { await W.run(6); W.attack(p, e, 2); await W.run(1); assert.equal(mood(e), M.stagger); } else { await until(W, () => mood(e) === M.leap, 20); assert.ok(W.tick - t >= L.pounce.tell - 1, `after ${W.tick - t}`); if (how === "steps") { await W.run(2); p.loc.x += 1.9; } }
    await W.run(40); assert.deepEqual(dealtTo(W, p, t).map((d) => d.full ?? d.dealt), how !== "stands" ? [] : [a ? L.pounce.behind : L.pounce.damage], how); clean(W);
  }
});

test("it learns: after two steps aside it feints first, after two jumps it comes later and lower, a shield sends it round to your back", async () => {
  const { W, p, all: [e] } = await stage([[0, 4.6]], { strikes: false }); immortal(p); const hunt = W.lurker_pack.planFor(p.$h, W.tick);
  for (let i = 0; i < 2; i++) { p.loc.x = .5; await order(W, e, "pounce", around(0, 4.6)); await until(W, () => mood(e) === M.leap, 30); await W.run(2); p.loc.x += 1.9; await until(W, () => doing(W, e) !== "pounce", 60); assert.equal(hunt.dodged.step, i + 1); }
  p.loc.x = .5; await order(W, e, "pounce", around(0, 4.6)); assert.equal(mood(e), M.feint); await until(W, () => mood(e) === M.coil, 40); const t = W.tick; await until(W, () => mood(e) === M.leap, 40); assert.ok(W.tick - t >= L.pounce.tell + L.pounce.late - 1); assert.equal(hunt.dodged.step, 0);
  hunt.dodged.jump = 2; assert.deepEqual(W.lurker_pack.lesson(p.$h.id), { feint: false, late: true, low: true }); hunt.dodged.shield = L.learn; await until(W, () => doing(W, e) !== "pounce", 60);
  Object.defineProperty(hunt, "openAt", { value: 0, writable: true }); data(W, e).eager = true; data(W, e).digAt = 1e9; e.loc = around(0, 4.6); for (let i = 0; i < 40; i++) { await W.run(1); data(W, e).role = "face"; assert.notEqual(doing(W, e), "pounce", "into the shield"); } clean(W);
});

test("badly hurt it backs off, digs itself in, and comes back from behind, once", async () => {
  const { W, p, all: [e] } = await stage([[0, 6]], { strikes: false }); immortal(p); await W.run(6); e.hp = 9; W.attack(p, e, 1); await W.run(2); assert.equal(mood(e), M.retreat, `hp ${e.hp}, ${doing(W, e)}`); const left = e.hp; await W.run(L.flee.back[0] - 4); assert.ok(flat(e.loc, p.loc) > 8, "it does not back off"); assert.ok(Math.abs(e.rot.y - 180) % 360 < 30 || Math.abs(e.rot.y + 180) < 30, `it faces ${e.rot.y}`);
  await until(W, () => mood(e) === M.dig, 10); await until(W, () => doing(W, e) === "lie", 120); assert.equal(mood(e), M.under); assert.ok(flat(e.loc, p.loc) > 12, "too near"); await until(W, () => mood(e) === M.erupt, L.flee.lie + L.flee.again + 10);
  assert.equal(e.hp, left + L.flee.heal); const { angle, far } = spot(W, e, p); assert.ok(Math.abs(angle) > 120 && far < 7, `comes back at ${Math.round(angle)} degrees, ${far.toFixed(1)} blocks`); assert.equal(dealtTo(W, p).length, 0);
  await W.run(40); e.hp = 6; W.attack(p, e, 1); for (let i = 0; i < 60; i++) { await W.run(1); assert.ok(![M.retreat, M.dig, M.under].includes(mood(e)) || data(W, e).role === "face" && mood(e) === M.retreat, `fled twice: ${doing(W, e)}`); } clean(W);
});

test("the last of a pack may have had enough", async () => {
  const ends = []; for (let seed = 1; seed <= 10; seed++) { const { W, p, all: [a, b] } = await stage([[0, 7], [90, 7]], { seed, strikes: false }); immortal(p); await W.run(20); b.hp = 12; W.attack(p, a, 100); await W.run(200); ends.push(b.gone); clean(W); }
  assert.ok(ends.includes(true) && ends.includes(false), `gone: ${ends}`);
});

test("from below: a ridge to be seen and heard, a ring where it comes up, and five for whoever stays in it", async () => {
  for (const how of ["stays", "leaves"]) {
    const { W, p, all: [e] } = await stage([[0, 9]], { strikes: false }); immortal(p); const g = gauge(W); await W.run(4); await order(W, e, "under"); assert.equal(mood(e), M.dig); await until(W, () => mood(e) === M.under, 30); const t = W.tick; g.reset(); await until(W, () => doing(W, e) === "erupt", 70);
    assert.ok(W.$.particles.filter((x) => x.id === "jjk:lurker_crumb" && x.tick >= t).length > 6 && heard(W, "ridge", t).length >= 2, "nobody could know"); assert.ok(g.peak("Yuji") <= 40, `${g.peak("Yuji")} live particles`); assert.ok((flat(e.loc, around(0, 9)) / (W.tick - t)) < .23, "faster than a sprint");
    const ring = W.tick; assert.ok(W.$.particles.some((x) => /warn/.test(x.id) && x.tick >= ring - 1), "no ring"); await W.run(4); if (how === "leaves") p.loc.x += 2.6; await W.run(50); const hits = dealtTo(W, p, t); assert.deepEqual(hits.map((d) => d.full ?? d.dealt), how === "stays" ? [L.burrow.damage] : []); if (hits.length) assert.ok(hits[0].tick - ring >= L.burrow.tell - 1); clean(W);
  }
});

test("hit the ridge, or let a Black Flash go off beside it, and it lies on its back", async () => {
  for (const how of ["hit", "flash", "dig"]) {
    const { W, p, all: [e] } = await stage([[0, 9]], { strikes: false }); immortal(p); await W.run(4); await order(W, e, "under"); if (how !== "dig") { await until(W, () => mood(e) === M.under, 30); await W.run(10); }
    if (how === "flash") W.curses.scatterCurses(W.ov.$h, { ...e.loc }, 6); else W.attack(p, e, 1); await W.run(1); assert.equal(mood(e), M.topple, how); assert.equal(heard(W, "topple").length, 1); await W.run(L.burrow.topple - 3); assert.equal(mood(e), M.topple, "up too soon"); await W.run(12); assert.notEqual(mood(e), M.topple); assert.equal(dealtTo(W, p).length, 0); clean(W);
  }
});

test("a lit place is a real defence: they circle outside, and after a while they give up", async () => {
  const { W, p, all } = await stage([[0, 9], [90, 9], [180, 10]]); immortal(p); W.ov.lightAt = (v) => (flat(v, { x: .5, z: .5 }) < 6 ? 13 : 4); let nearest = 99, moved = 0; const was = all.map((e) => ({ ...e.loc }));
  for (let i = 0; i < 600; i++) { await W.run(1); for (const e of all) nearest = Math.min(nearest, flat(e.loc, p.loc)); } moved = Math.min(...all.map((e, i) => flat(e.loc, was[i]))); assert.ok(nearest > 5.6, `one came to ${nearest.toFixed(1)} blocks`); assert.ok(moved > 0, "they just stand there"); assert.equal(dealtTo(W, p).length, 0);
  await until(W, () => all.every((e) => [M.search, M.creep, M.hide].includes(mood(e))), 300); await W.run(200); assert.ok(all.every((e) => data(W, e).prey === undefined), "they come back at once"); clean(W);
});

test("somebody puts a light beside it: it backs out of it", async () => {
  const { W, p, all: [e] } = await stage([[0, 8]], { strikes: false }); immortal(p); await W.run(10); const lamp = { ...e.loc }; W.ov.lightAt = (v) => Math.max(4, 14 - Math.round(flat(v, lamp))); await W.run(80); assert.ok(W.ov.lightAt(e.loc) <= L.light + 1, `it stands in light ${W.ov.lightAt(e.loc)}`); clean(W);
});

// The mock knows only the middle of a body. The real one is wider than a block, so it does not fall as long as its middle is less than 0.35 from the rim.
test("no step into a wall, over an edge, into water or into the light", async () => {
  for (let seed = 1; seed <= 6; seed++) {
    const { W, p, all } = await stage([[0, 8], [100, 8], [-100, 8]], { seed, strikes: false }); immortal(p); const r = (a) => Math.floor(Math.abs(Math.sin(a * 12.9898 + seed * 78.233) * 43758.5453) % 1 * 100) / 100, put = (x, y, z, id) => W.ov.blocks.set(`${x},${y},${z}`, `minecraft:${id}`);
    for (let i = 0; i < 70; i++) { const at = around(r(i) * 360, 3 + r(i + 200) * 9), x = Math.floor(at.x), z = Math.floor(at.z); if (all.some((e) => flat(e.loc, { x: x + .5, z: z + .5 }) < 1.8)) continue; if (i % 3 === 0) { put(x, 64, z, "stone"); put(x, 65, z, "stone"); put(x, 66, z, "stone"); } else if (i % 3 === 1) for (let y = 58; y <= 63; y++) put(x, y, z, "air"); else put(x, 63, z, "water"); }
    for (let i = 0; i < 700; i++) { if (i % 90 === 0) W.look(p, i * 2); await W.run(1); for (const e of all) { const [u, v] = [e.loc.x, e.loc.z].map((c) => c - Math.floor(c)); if (e.loc.y < 64 && Math.min(u, 1 - u, v, 1 - v) < .35) { e.loc.y = 64; e.vel.y = 0; } assert.ok(e.loc.y > 63.4, `seed ${seed}: fell to ${e.loc.y}`); assert.ok(!W.ov.solidAt({ ...e.loc, y: e.loc.y + .5 }), `seed ${seed}: in a wall`); } } clean(W);
  }
});

test("the prey dies, leaves or changes worlds: the pack lets go, looks round and lies down again", async () => {
  for (const how of ["dies", "leaves", "changes"]) for (const wait of [30, 75, 140]) {
    const { W, p, all } = await stage([[0, 6], [120, 6], [-120, 6]]); await W.run(wait); if (how === "dies") W.die(p); else if (how === "leaves") W.leave(p); else W.changeDim(p, "nether"); await W.run(60);
    for (const e of all) assert.ok([M.search, M.creep, M.hide, M.hunt].includes(mood(e)), `${how} after ${wait}: mood ${mood(e)}, ${doing(W, e)}`); await W.run(120); for (const e of all) { assert.equal(data(W, e).prey, undefined); assert.ok(!["pounce", "claw", "under", "erupt"].includes(doing(W, e))); } clean(W);
  }
});

test("they come alone, in twos and in threes, each to a place of its own", async () => {
  const sizes = {}; for (let seed = 1; seed <= 14; seed++) {
    const W = await boot({ noCurses: false, seed, config: (c) => { c.SPAWN.chance = 1; for (const k of Object.keys(c.SPAWN.kinds)) c.SPAWN.kinds[k].chance = 0; Object.assign(c.SPAWN.kinds[TYPE], { chance: 1, grade: 0 }); } }), p = await W.join("Yuji"); W.$.timeOfDay = 18000; W.ov.light = W.ov.sky = 4; const all = () => [...W.$.entities.values()].filter((e) => e.typeId === TYPE && !e.gone);
    for (let i = 0; i < 900 && !all().length; i++) await W.run(1); const came = all().map((e) => ({ ...e.loc })); sizes[came.length] = (sizes[came.length] ?? 0) + 1; assert.ok(came.length <= SPAWN.kinds[TYPE].cap, `${came.length} at once`); came.forEach((a, i) => came.slice(i + 1).forEach((b) => assert.ok(flat(a, b) >= L.beds, "side by side"))); for (const at of came) assert.ok(flat(at, p.loc) >= SPAWN.minDistance - 1, "right beside you");
  } process.stdout.write(`# arriving: ${JSON.stringify(sizes)}\n`); assert.ok(sizes[1] && sizes[2], JSON.stringify(sizes));
});

const calls = (W) => { const d = W.ov.$h, l = { x: .5, y: 65, z: 5 }; return { rise: [d, l], call: [d, l, true], coil: [d, l], leap: [d, l], bite: [d, l], landed: [d, l], feint: [d, l], drum: [d, l], dig: [d, l, true], ridge: [d, l, true], swell: [d, l, L.burrow.radius, L.burrow.tell], erupt: [d, l, true], topple: [d, l] }; };
test("lurker_fx: every effect stays small", () => checkEffects("lurker_fx", calls));
test("lurker_fx: nothing throws anywhere", () => checkEffectsAnywhere("lurker_fx", calls));

test("three of them among four players stay cheap", async () => {
  const measure = async (spots) => { const { W, p } = await stage(spots); for (const [i, name] of ["Nobara", "Megumi", "Maki"].entries()) { const q = await W.join(name); q.loc = { x: 3 + i * 2, y: 64, z: -3 + i }; immortal(q); } immortal(p); await W.run(40); let sum = 0, worst = 0; const from = W.$.counts.queries;
    for (let i = 0; i < 1200; i++) { if (i % 60 === 0) W.look(p, i * 3); W.$.spent = 0; await W.run(1); sum += W.$.spent; worst = Math.max(worst, W.$.spent); } clean(W); return { ms: sum / 1200, worst, queries: (W.$.counts.queries - from) / 1200 }; };
  await measure([[0, 7]]); const none = await measure([]), three = await measure([[0, 7], [100, 7], [-100, 7]]); process.stdout.write(`# per tick: ${(three.ms - none.ms).toFixed(3)} ms for three (${(three.ms).toFixed(3)} with everything, worst ${three.worst.toFixed(2)}), ${(three.queries - none.queries).toFixed(2)} entity queries\n`);
  assert.ok(three.ms - none.ms < .6, `${three.ms - none.ms} ms`);
});

/** Somebody with an iron sword and no armour. `skill`: how often they step aside when they hear the hiss, `aim`: how many of their blows land. They turn at 8 degrees a tick and need 9 ticks to react. */
export async function duel({ seed, foes, skill, aim, most = 2400 }) {
  const { W, p, all } = await stage([[15, 7], [130, 9], [-130, 9]].slice(0, foes), { seed, grade: 1 }); let yaw = 0, aside = null, readyAt = 0, r = seed * 7919; const rand = () => (r = (r * 1103515245 + 12345) % 2147483648) / 2147483648, claws = new Map(), seen = new Map(); let foe = null, t = 0;
  for (; t < most && p.hp > 0 && all.some(alive); t++) {
    const now = W.tick, here = all.filter(alive); if (t % 80 === 79) p.hp = Math.min(20, p.hp + 1);
    for (const e of here) { // what the goals do in the game
      const far = flat(e.loc, p.loc); if (mood(e) === M.hunt && far > 7) { const w = { x: (p.loc.x - e.loc.x) / far, z: (p.loc.z - e.loc.z) / far }; e.loc.x += w.x * .2; e.loc.z += w.z * .2; }
      if (mood(e) === M.claw) { const s = claws.get(e.id) ?? now; claws.set(e.id, s); if ((now - s) % 19 === 10 && far < 2.4) W.attack(e, p, 4); } else claws.delete(e.id);
      if (mood(e) === M.coil && !seen.has(e.id)) seen.set(e.id, now + 9); else if (mood(e) !== M.coil && mood(e) !== M.leap) seen.delete(e.id);
      if (seen.get(e.id) === now) { foe = e; aside = rand() < skill ? { until: now + 16, side: rand() < .5 ? 1 : -1, e } : null; }
    }
    if (!foe || !alive(foe) || mood(foe) === M.under && flat(foe.loc, p.loc) > 5) foe = here.sort((a, b) => flat(a.loc, p.loc) + Math.abs(spot(W, a, p).angle) / 30 - flat(b.loc, p.loc) - Math.abs(spot(W, b, p).angle) / 30)[0] ?? null;
    if (foe) {
      const want = facingTo(p, foe), off = ((want - yaw + 540) % 360) - 180, far = flat(foe.loc, p.loc); yaw += Math.max(-8, Math.min(8, off)); W.look(p, yaw); const w = { x: (foe.loc.x - p.loc.x) / (far || 1), z: (foe.loc.z - p.loc.z) / (far || 1) };
      if (aside && now < aside.until) { p.loc.x += -w.z * aside.side * .2; p.loc.z += w.x * aside.side * .2; } else if (far > 2.4 && Math.abs(off) < 40) { const go = far > 3.5 ? .26 : .2; p.loc.x += w.x * go; p.loc.z += w.z * go; }
      if (far < 3 && Math.abs(off) < 25 && now >= readyAt) { readyAt = now + 12; if (rand() < aim) W.attack(p, foe, 6); }
    }
    await W.run(1);
  }
  clean(W); return { won: p.hp > 0 && !all.some(alive), dead: p.hp <= 0, hp: p.hp, t };
}

test("fair: somebody new with an iron sword and no armour can beat two of them", async () => {
  const row = async (foes, skill, aim) => { let won = 0, dead = 0, t = 0, hp = 0; for (let seed = 1; seed <= 12; seed++) { const d = await duel({ seed, foes, skill, aim }); won += d.won ? 1 : 0; dead += d.dead ? 1 : 0; t += d.t; hp += Math.max(0, d.hp); } process.stdout.write(`# ${foes} of them, ${skill * 100}% of the leaps dodged, ${aim * 100}% of the blows land: won ${won}, died ${dead} of 12, ${Math.round(t / 240)} s and ${(hp / 12).toFixed(1)} of 20 health left on average\n`); return won; };
  assert.ok(await row(1, .2, .5) >= 11, "one is too much"); assert.ok(await row(2, .3, .5) >= 8, "two are too much"); await row(2, .6, .8); await row(3, .3, .5); await row(3, .6, .8);
});

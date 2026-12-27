// Naoya's technique: runs that get faster, whoever cannot keep up is a picture, and the palace where moving is what cuts you.
import { test } from "node:test";
import { assert, clean, dealtTo, dummy, lang, near, solo, strip, toastSeen } from "./helpers.mjs";

const RUN = "jjk:frame_run", FREEZE = "jjk:freeze_frame", WAIT = "jjk:missing_frame", TOP = "jjk:top_speed", MAX = "jjk:maximum";
const block = (W, x, y, z, id = "minecraft:stone") => W.ov.blocks.set(`${x},${y},${z}`, id);
const wall = (W, z, x0 = -12, x1 = 12, high = 10) => { for (let x = x0; x <= x1; x++) for (let y = 64; y < 64 + high; y++) block(W, x, y, z); };
const full = (W, e, from = 0) => dealtTo(W, e, from).map((d) => d.full);
const said = (W, p, key, from) => W.$.actionbars.some((a) => a.p === p.name && a.tick >= from && strip(a.text).includes(strip(lang[key])));
/** Somebody with this technique whose energy never matters. */
async function runner(grade = 4, o = {}) { const s = await solo(o); s.W.technique(s.p, "projection", grade); await s.W.run(2); s.st().ce = 1e4; s.W.resetLogs(); return s; }
/** The same, and the next move goes out at maximum. */
async function maxed(o) { const s = await runner(4, o); s.st().maximum = 100; s.W.use(s.p, MAX); await s.W.run(12); assert.ok(s.st().armed); s.W.resetLogs(); return s; }
const speed = (s) => s.W.state.speedOf(s.st(), s.W.tick);
/** One tap, and long enough for the run and its cooldown to be over. */
const run = async ({ W, p }, n = 16, how) => { W.use(p, RUN, how); await W.run(n); p.isSneaking = false; };
const still = (W, e) => W.stillness.isStill(e.id);

// ---------------------------------------------------------------- 24 Frames

test("run: through an enemy and out behind it, faced round, struck once, and nobody can hit the runner", async () => {
  const s = await runner(0); const { W, p, st } = s; const foe = dummy(W, 5), far = dummy(W, 16), ce = st().ce, t = W.tick; W.use(p, RUN); await W.run(1);
  const hp = p.hp; W.attack(foe, p, 5); assert.equal(p.hp, hp, "too fast to be hit"); await W.run(6);
  assert.ok(p.loc.z > 7 && p.loc.z < 8.6, `${p.loc.z}`); assert.ok(Math.abs(Math.abs(p.rot.y) - 180) < 12, `looks back: ${p.rot.y}`); assert.deepEqual(full(W, foe, t).length, 1); assert.equal(dealtTo(W, far).length, 0);
  assert.ok(near(full(W, foe, t)[0], W.config.MOVES.frame_run.damage)); assert.ok(near(ce - st().ce, 8)); assert.equal(speed(s), 1); assert.equal(st().casting, null); await W.run(6); W.attack(foe, p, 5); assert.ok(p.hp < hp, "and a moment later it can"); clean(W);
});
test("run: every one in a row is longer and harder, up to three steps, and all other blows as well; then it wears off", async () => {
  const s = await runner(0); const { W, p } = s; const { SPEED, MOVES } = W.config, lengths = [];
  for (let i = 0; i < 5; i++) { const z = p.loc.z; await run(s); lengths.push(p.loc.z - z); assert.equal(speed(s), Math.min(3, i + 1)); }
  assert.deepEqual(lengths.map(Math.round), [9, 11, 13, 15, 15]); assert.ok(p.effects.has("minecraft:speed")); const foe = dummy(W, p.loc.z + 1.5, p.loc.x); let t = W.tick; W.attack(p, foe, 2); await W.run(1); assert.ok(near(full(W, foe, t)[0], 2 * (1 + 3 * SPEED.harder)));
  await W.run(12); t = W.tick; await run(s); assert.ok(near(full(W, foe, t)[0], MOVES.frame_run.damage * (1 + 3 * SPEED.harder))); await W.run(SPEED.lasts); assert.equal(speed(s), 0); assert.equal(p.effects.get("minecraft:speed").duration, SPEED.lasts); clean(W);
});
test("run: up a step, down a slope, over a gap, round a tree, but through no wall and no pane", async () => {
  const go = async (build, grade = 0) => { const s = await runner(grade); build(s.W); await run(s); clean(s.W); return s.p.loc; }; const text = ({ x, y, z }) => `${x.toFixed(1)} ${y.toFixed(1)} ${z.toFixed(1)}`;
  assert.equal(text(await go((W) => { for (let z = 3; z < 14; z++) for (let x = -2; x < 4; x++) block(W, x, 64, z); })), "0.5 65.0 9.5", "a step up");
  assert.equal(text(await go((W) => { for (let z = 3; z < 14; z++) for (let x = -2; x < 4; x++) for (let y = 60; y < 64; y++) if (y >= 64 - Math.min(3, z - 2)) block(W, x, y, z, "minecraft:air"); })), "0.5 61.0 9.5", "a slope down");
  assert.equal(text(await go((W) => { for (let z = 3; z < 6; z++) for (let x = -2; x < 4; x++) for (let y = 40; y < 64; y++) block(W, x, y, z, "minecraft:air"); })), "0.5 64.0 9.5", "over a ravine");
  const tree = await go((W) => { for (let y = 64; y < 70; y++) block(W, 0, y, 4, "minecraft:oak_log"); }); assert.ok(tree.z > 9 && Math.abs(tree.x - .5) >= .79, `round a tree: ${text(tree)}`);
  for (const id of ["minecraft:stone", "minecraft:glass_pane", "minecraft:oak_fence"]) { const at = await go((W) => { for (let x = -8; x < 9; x++) for (let y = 64; y < 68; y++) block(W, x, y, 5, id); }); assert.ok(at.z < 5.2, `${id}: ${text(at)}`); }
});
test("run: not over the edge of a cliff, and not into lava", async () => {
  const go = async (build) => { const s = await runner(0); build(s.W); await run(s, 30); clean(s.W); return s.p; };
  const cliff = await go((W) => { for (let z = 4; z < 30; z++) for (let x = -6; x < 8; x++) for (let y = 40; y < 64; y++) block(W, x, y, z, "minecraft:air"); }); assert.ok(cliff.loc.z < 4.4 && cliff.loc.y === 64, JSON.stringify(cliff.loc));
  const lava = await go((W) => { for (let z = 4; z < 30; z++) for (let x = -6; x < 8; x++) block(W, x, 63, z, "minecraft:lava"); }); assert.ok(lava.loc.z < 4.4, JSON.stringify(lava.loc));
});
test("run: into a wall at speed, and the runner is the picture; from a standstill or at somebody nothing happens", async () => {
  const s = await runner(); const { W, p, st } = s; await run(s); assert.equal(speed(s), 1); wall(W, 14); let t = W.tick; await run(s, 8); assert.ok(toastSeen(W, p, "stuck", t)); assert.ok(still(W, p)); assert.equal(speed(s), 0);
  t = W.tick; W.use(p, FREEZE); await W.run(2); assert.ok(toastSeen(W, p, "frozen", t)); const z = p.loc.z; p.vel = { x: 0, y: .4, z: -.6 }; await W.run(6); assert.ok(Math.abs(p.loc.z - z) < .4, "nailed to the spot"); await W.run(20); assert.ok(!still(W, p)); assert.ok(p.effects.get("minecraft:slowness").duration <= W.config.SPEED.stuck);
  W.look(p, 0); t = W.tick; await run(s, 8); assert.ok(toastSeen(W, p, "run_blocked", t), "right at the wall there is no run at all"); clean(W);
  const slow = await runner(); wall(slow.W, 6); await run(slow, 8); assert.ok(!still(slow.W, slow.p)); assert.equal(speed(slow), 1);
  const at = await runner(); await run(at); wall(at.W, 14); dummy(at.W, 12); await run(at, 8); assert.ok(!still(at.W, at.p)); assert.equal(speed(at), 2);
});
test("run: a leap when you look up or aim at somebody in the air", async () => {
  const s = await runner(); const { W, p } = s; W.look(p, 0, -40); await run(s, 6); assert.ok(p.loc.y > 67, JSON.stringify(p.loc)); clean(W);
  const a = await runner(); const fly = dummy(a.W, 5, .5, "jjk:flyhead", 68); a.W.look(a.p, 0, -Math.atan2(fly.loc.y + fly.hgt / 2 - 65.62, 5) * 180 / Math.PI); const t = a.W.tick; await run(a, 7); assert.equal(dealtTo(a.W, fly, t).length, 1); clean(a.W);
});
test("run: it ends high up without a hard landing, once, and a run along the ground saves nobody from a cliff", async () => {
  for (const item of [RUN, TOP]) { const s = await runner(); const { W, p } = s; W.look(p, 0, -50); W.use(p, item); await W.run(item === TOP ? 36 : 8); assert.ok(p.loc.y > 68, `${item} ${p.loc.y}`); p.applyDamage(15, { cause: "fall" }); W.mc.flush(); assert.equal(p.hp, 20, item); p.applyDamage(3, { cause: "fall" }); W.mc.flush(); assert.ok(p.hp < 20, "the next fall is one"); clean(W); }
  const s = await runner(); await run(s); s.p.applyDamage(3, { cause: "fall" }); s.W.mc.flush(); assert.ok(s.p.hp < 20); clean(s.W);
});
test("run: if a step of it fails, it is over, and the next one works", async () => {
  const s = await runner(); const { W, p, st } = s; let n = 0; const real = p.tryTeleport; p.tryTeleport = (...a) => { if (++n === 3) throw new Error("no such place"); return real.apply(p, a); };
  await run(s, 10); delete p.tryTeleport; assert.equal(n, 3); assert.equal(st().casting, null); const z = p.loc.z; await W.run(10); await run(s, 8); assert.ok(p.loc.z > z + 5); assert.ok(W.problems().every((m) => /no such place/.test(m)), W.problems().join());
});
test("run, sneaking: back to where the last one began, through the same enemy again; without one it is a step back", async () => {
  const s = await runner(); const { W, p } = s; const foe = dummy(W, 5); await run(s); const t = W.tick; await run(s, 12, { sneak: true }); assert.ok(near(p.loc.z, .5, .3), `${p.loc.z}`); assert.equal(dealtTo(W, foe, t).length, 1); assert.equal(speed(s), 2);
  const a = await runner(); await run(a, 12, { sneak: true }); assert.ok(a.p.loc.z < -7, `${a.p.loc.z}`); assert.equal(a.p.rot.y, 0, "still looks ahead"); clean(W); clean(a.W);
});
test("maximum run: a star around one enemy, or one run for each of many; untouchable, and at top speed afterwards", async () => {
  const s = await maxed(); const { W, p, st } = s; const foe = dummy(W, 4), t = W.tick; W.use(p, RUN); let hurt = 0; for (let i = 0; i < 64; i++) { await W.run(1); const hp = p.hp; W.attack(foe, p, 3); hurt += hp - p.hp; }
  await W.run(6); assert.equal(dealtTo(W, foe, t).length, W.config.MOVES.frame_run.maximum.runs); assert.equal(speed(s), 3); assert.ok(!st().armed && st().maximum === 0); assert.equal(st().casting, null); assert.ok(hurt <= 3, `hit for ${hurt}`); clean(W);
  const m = await maxed(); const all = [dummy(m.W, 4), dummy(m.W, 5, 4.5), dummy(m.W, 5, -4.5), dummy(m.W, 7, 1.5)]; m.W.use(m.p, RUN); await m.W.run(70); for (const e of all) assert.ok(dealtTo(m.W, e).length >= 1); clean(m.W);
  const none = await maxed(); const b = none.W.tick; none.W.use(none.p, RUN); await none.W.run(3); assert.ok(toastSeen(none.W, none.p, "no_target", b)); assert.ok(none.st().armed, "nothing is spent on nobody");
});

// ---------------------------------------------------------------- Freeze Frame

test("freeze: whoever is touched neither moves nor strikes for a second, even in the air", async () => {
  const s = await runner(); const { W, p, st } = s; const foe = W.spawn("minecraft:zombie", { x: .5, y: 66, z: 3 }); W.look(p, 0, -10); const y = foe.loc.y; W.use(p, FREEZE); await W.run(3); assert.ok(still(W, foe)); assert.ok(Math.abs(foe.loc.y - y) < .7, `hangs: ${foe.loc.y}`);
  const hp = p.hp; W.attack(foe, p, 3); assert.equal(p.hp, hp); assert.equal(st().cooldowns[FREEZE.slice(4)] > W.tick, true); await W.run(22); assert.ok(!still(W, foe)); W.attack(foe, p, 3); assert.ok(p.hp < hp); clean(W);
});
test("freeze: the next blow breaks it and hurts much more, whether fist or move; the button rests only from then on", async () => {
  const s = await runner(0 + 1); const { W, p, st } = s; const { crack } = W.config.MOVES.freeze_frame, output = W.config.GRADES[1].output; const foe = dummy(W, 3); W.use(p, FREEZE); await W.run(6); let t = W.tick; W.attack(p, foe, 2); await W.run(1);
  assert.ok(near(full(W, foe, t)[0], (2 + crack) * output), `${full(W, foe, t)}`); assert.ok(!still(W, foe)); assert.ok(st().cooldowns.freeze_frame - W.tick > 50); await W.run(12); t = W.tick; W.attack(p, foe, 2); await W.run(1); assert.ok(near(full(W, foe, t)[0], 2 * output), "only once");
  await W.run(60); t = W.tick; W.use(p, FREEZE); await W.run(5); assert.ok(still(W, foe), "a while later it can happen again"); t = W.tick; await run(s, 8); assert.ok(near(full(W, foe, t)[0], (W.config.MOVES.frame_run.damage + crack) * output)); clean(W);
});
test("freeze: nobody in reach, or the same one too soon, costs nothing", async () => {
  const s = await runner(); const { W, p, st } = s; dummy(W, 9); let ce = st().ce, t = W.tick; W.use(p, FREEZE); await W.run(2); assert.ok(toastSeen(W, p, "no_target", t)); assert.equal(st().ce, ce);
  const foe = dummy(W, 3); await W.run(14); W.use(p, FREEZE); await W.run(36); st().cooldowns.freeze_frame = 0; ce = st().ce; t = W.tick; W.use(p, FREEZE); await W.run(2); assert.ok(toastSeen(W, p, "frozen_again", t)); assert.equal(st().ce, ce); assert.ok(!still(W, foe)); clean(W);
});
test("kick: the picture flies off and breaks on the first thing it hits; what is too heavy breaks where it stands", async () => {
  const s = await runner(); const { W, p, st } = s; const { kick, crack } = W.config.MOVES.freeze_frame, out = W.config.GRADES[4].output; const foe = dummy(W, 3, .5, "minecraft:zombie"), other = dummy(W, 11, .5, "minecraft:zombie"), aside = dummy(W, 11, 6.5, "minecraft:zombie");
  W.use(p, FREEZE); await W.run(6); const ce = st().ce, t = W.tick; W.use(p, FREEZE); await W.run(14); assert.ok(foe.loc.z > 7, `${foe.loc.z}`); assert.ok(near(full(W, foe, t)[0], (crack + kick.crash) * out), `${full(W, foe, t)}`); assert.ok(near(full(W, other, t)[0], kick.shards * out)); assert.equal(dealtTo(W, aside).length, 0);
  assert.equal(st().ce, ce, "the touch has paid for it"); assert.ok(!still(W, foe)); assert.ok(st().cooldowns.freeze_frame > W.tick); clean(W);
  const w = await runner(); wall(w.W, 8); const z = dummy(w.W, 3, .5, "minecraft:zombie"); w.W.use(w.p, FREEZE); await w.W.run(6); w.W.use(w.p, FREEZE); await w.W.run(14); assert.ok(z.loc.z < 8, `${z.loc.z}`); assert.equal(dealtTo(w.W, z).length, 1); clean(w.W);
  const h = await runner(); const big = h.W.spawn("jjk:ganesha", { x: .5, y: 64, z: 4.5 }); big.maxHp = big.hp = 1e6; await h.W.run(30); h.W.use(h.p, FREEZE); await h.W.run(6); const at = big.loc.z, k = h.W.tick; h.W.use(h.p, FREEZE); await h.W.run(4); assert.ok(near(big.loc.z, at, .3)); assert.ok(near(full(h.W, big, k)[0], crack * out)); clean(h.W);
});
test("maximum freeze: everybody around is a picture for two seconds, then all of them break", async () => {
  const s = await maxed(); const { W, p, st } = s; const { damage, radius, windup, ticks } = W.config.MOVES.freeze_frame.maximum; const all = [dummy(W, 4), dummy(W, -6), dummy(W, 0, 7.5)], out = dummy(W, radius + 4), t = W.tick; W.use(p, FREEZE); await W.run(windup + 4);
  for (const e of all) assert.ok(still(W, e)); assert.ok(!still(W, out)); const early = W.tick; W.attack(p, all[0], 2); await W.run(1); assert.ok(full(W, all[0], early)[0] > 15); assert.ok(!still(W, all[0])); await W.run(ticks + 6);
  for (const e of all.slice(1)) { assert.deepEqual(full(W, e, t).map(Math.round), [Math.round(damage * W.config.GRADES[4].output)]); assert.ok(!still(W, e)); } assert.equal(dealtTo(W, out).length, 0); assert.equal(dealtTo(W, all[0], early + 2).length, 0, "it broke before"); assert.ok(!st().armed); clean(W);
});

// ---------------------------------------------------------------- Missing Frame

test("missing frame: the blow finds nobody; the runner is behind whoever struck, and that one is a picture", async () => {
  const s = await runner(); const { W, p, st } = s; const foe = W.spawn("minecraft:zombie", { x: .5, y: 64, z: 2.5 }); foe.maxHp = foe.hp = 1e6; foe.rot = { x: 0, y: 180 }; const t = W.tick, hp = p.hp; W.use(p, WAIT); await W.run(4); W.attack(foe, p, 6); assert.equal(p.hp, hp); await W.run(2);
  assert.ok(p.loc.z > foe.loc.z + 1, `${p.loc.z}`); assert.ok(Math.abs(Math.abs(p.rot.y) - 180) < 5, `${p.rot.y}`); assert.ok(still(W, foe)); assert.ok(toastSeen(W, p, "too_slow", t)); assert.equal(speed(s), 1);
  assert.ok(st().cooldowns.missing_frame - W.tick <= W.config.MOVES.missing_frame.answered); await W.run(30); const later = p.hp; W.attack(foe, p, 6); assert.ok(p.hp < later, "one blow, not more"); clean(W);
});
test("freeze: Ganesha's charge is stopped by nothing, but at the end of it, stuck, it can be a picture", async () => {
  const s = await runner(); const { W, p } = s; const K = W.config.GANESHA; for (const k of Object.keys(K.weights)) if (k !== "procession") K.weights[k] = 0; W.$.creatureTimers = true; p.maxHp = p.hp = 1000; W.mc.world.setTimeOfDay?.(18000);
  const e = W.spawn("jjk:ganesha", { x: .5, y: 64, z: 11.5 }); e.maxHp = e.hp = 1e5; e.rot = { x: 0, y: 180 }; e.$h.triggerEvent("minecraft:entity_spawned"); const doing = () => W.brain.mindOf(e.$h)?.doing?.action.name; for (let i = 0; i < 700 && doing() !== "procession"; i++) await W.run(1); assert.equal(doing(), "procession");
  const t = W.tick, { tell } = K.procession; await W.run(tell - 4); p.loc = { ...e.loc, z: e.loc.z - 3.4 }; W.look(p, 0, -5); W.use(p, FREEZE); await W.run(2); assert.ok(toastSeen(W, p, "unstoppable", t)); assert.ok(!still(W, e)); p.loc = { x: 6.5, y: 64, z: 4.5 };
  const seen = []; for (let i = 0; i < 700 && W.brain.mindOf(e.$h).data.rushes >= W.tick; i++) { seen.push(e.loc.z); await W.run(1); } assert.ok(seen.every((z, i) => !i || z <= seen[i - 1] + .01), `it goes one way only: ${seen}`); assert.equal(doing(), "procession", "stuck"); await W.run(3);
  p.loc = { x: e.loc.x + 3.4, y: 64, z: e.loc.z }; W.look(p, 90, -5); W.use(p, FREEZE); await W.run(2); assert.ok(still(W, e)); clean(W);
});
test("missing frame: works on arrows, not on a fall, and only for a moment", async () => {
  const s = await runner(); const { W, p, st } = s; const archer = W.spawn("minecraft:skeleton", { x: .5, y: 64, z: 14.5 }); archer.rot = { x: 0, y: 180 }; W.use(p, WAIT); await W.run(3); const hp = p.hp; const arrow = W.shoot("minecraft:arrow", { x: .5, y: 65, z: 6 }, { x: 0, y: 0, z: 0 }, archer);
  p.applyDamage(3, { damagingEntity: archer.$h, damagingProjectile: arrow.$h }); W.mc.flush(); await W.run(2); assert.equal(p.hp, hp); assert.ok(p.loc.z > 14, JSON.stringify(p.loc)); clean(W);
  const a = await runner(); a.W.use(a.p, WAIT); await a.W.run(3); a.p.applyDamage(3, { cause: "fall" }); a.W.mc.flush(); assert.ok(a.p.hp < 20, "a fall is no blow"); await a.W.run(30); const foe = a.W.spawn("minecraft:zombie", { x: .5, y: 64, z: 2.5 }); const before = a.p.hp; a.W.attack(foe, a.p, 2); assert.ok(a.p.hp < before); assert.ok(a.st().cooldowns.missing_frame > a.W.tick); clean(a.W);
});
test("maximum missing frame: five seconds of blows that miss, each one answered", async () => {
  const s = await maxed(); const { W, p, st } = s; const foe = W.spawn("minecraft:zombie", { x: .5, y: 64, z: 2.5 }); foe.maxHp = foe.hp = 1e6; W.use(p, WAIT); await W.run(3); const hp = p.hp, t = W.tick; for (let i = 0; i < 90; i++) { if (!still(W, foe)) W.attack(foe, p, 6); await W.run(1); }
  assert.equal(p.hp, hp); assert.ok(dealtTo(W, foe, t).length >= 4, `${dealtTo(W, foe, t).length}`); assert.ok(!st().armed); await W.run(40); W.attack(foe, p, 6); await W.run(1); assert.ok(p.hp < hp, "and then it is over"); clean(W);
});

// ---------------------------------------------------------------- Top Speed

test("top speed: straight through everybody on the way, and the boom hurts whoever stood beside it", async () => {
  const s = await runner(); const { W, p, st } = s; const { damage, boom, charge } = W.config.MOVES.top_speed, out = W.config.GRADES[4].output; const first = dummy(W, 6), second = dummy(W, 12), aside = dummy(W, 12, 4), far = dummy(W, 8, 12); const t = W.tick; W.use(p, TOP); await W.run(charge - 4); assert.equal(dealtTo(W, first).length, 0); assert.ok(p.loc.z < 1); await W.run(16);
  assert.ok(near(full(W, first, t)[0], damage * out)); assert.ok(p.loc.z > first.loc.z, `${p.loc.z}`); const hit = full(W, aside, t); assert.ok(hit.length === 1 && hit[0] <= boom.damage * out, `${hit}`); assert.equal(dealtTo(W, far).length, 0); assert.equal(dealtTo(W, first, t).length, 1); assert.equal(speed(s), 3); assert.equal(st().casting, null); clean(W);
  const free = await runner(); free.W.use(free.p, TOP); await free.W.run(40); assert.ok(free.p.loc.z > 20, `${free.p.loc.z}`); clean(free.W);
});
test("maximum top speed: Mach 1, 2, 3, and twice as strong", async () => {
  const s = await maxed(); const { W, p, st } = s; const { maximum } = W.config.MOVES.top_speed; const foe = dummy(W, 9), aside = dummy(W, 9, 6.5), t = W.tick; W.use(p, TOP); await W.run(maximum.charge + 14); for (const n of [1, 2, 3]) assert.ok(said(W, p, `jjk.chant.mach.${n}`, t), `Mach ${n}`);
  assert.ok(near(full(W, foe, t)[0], maximum.damage * W.config.GRADES[4].output)); assert.equal(dealtTo(W, aside, t).length, 1); assert.ok(!st().armed && st().maximum === 0); clean(W);
});

// ---------------------------------------------------------------- Time Cell Moon Palace

const PALACE = "jjk:palace", models = (W, id) => [...W.$.entities.values()].filter((e) => e.typeId === id);
async function palace(o) { const s = await runner(4, o); s.st().maximum = 100; const { W, p } = s; const t = W.tick; W.use(p, MAX, { sneak: true }); await W.run(36); p.isSneaking = false; assert.ok(said(W, p, "jjk.chant.palace.2", t)); assert.ok(s.st().domainUntil > W.tick); return s; }
test("palace: whoever moves is cut, the farther the deeper; whoever stands still is not, and animals are left alone", async () => {
  const s = await palace(); const { W, p } = s; const { cut } = W.config.DOMAINS.projection, k = W.config.GRADES[4].output * 1.2; const quick = W.spawn("minecraft:zombie", { x: 5.5, y: 64, z: 5.5 }), calm = W.spawn("minecraft:zombie", { x: -4.5, y: 64, z: 5.5 }), cow = W.spawn("minecraft:cow", { x: 0.5, y: 64, z: 6.5 });
  for (const e of [quick, calm, cow]) e.maxHp = e.hp = 1e6; for (let i = 0; i < 44; i++) { quick.loc = { ...quick.loc, x: quick.loc.x + (i < 30 ? (i % 2 ? .2 : -.2) : 0) }; await W.run(1); } assert.equal(dealtTo(W, quick).length, 0, "not before the eye is open"); const t = W.tick; for (let i = 0; i < 48; i++) { quick.loc = { ...quick.loc, z: quick.loc.z - .1 }; cow.loc = { ...cow.loc, z: cow.loc.z + .1 }; await W.run(1); }
  const cuts = full(W, quick, t); assert.ok(cuts.length >= 3 && cuts.length <= 5, `${cuts}`); assert.ok(near(Math.max(...cuts), (cut.damage + cut.perBlock * 1.2) * k, .2), `${cuts}`); assert.equal(dealtTo(W, calm).length, 0); assert.equal(dealtTo(W, cow).length, 0);
  W.attack(p, calm, 1); W.combat.push(calm.$h, { x: 3, z: 0 }, .3); await W.run(16); assert.ok(dealtTo(W, calm).length >= 2, "being thrown is moving, too"); clean(W);
});
test("palace: nobody gets out, speed stays, and at its end everything is gone and the technique burnt out", async () => {
  const s = await palace(); const { W, p, st } = s; assert.equal(models(W, PALACE).length, 1); await run(s, 10); assert.equal(speed(s), 1); await W.run(100); assert.equal(speed(s), 1, "it does not wear off in there"); const z = W.spawn("minecraft:zombie", { x: .5, y: 64, z: 12.8 }); z.maxHp = z.hp = 1e6; await W.run(30); assert.ok(z.loc.z < 12.7, `${z.loc.z}`);
  await W.run(200); assert.equal(models(W, PALACE).length, 0); assert.equal(st().domainUntil, 0); assert.equal(speed(s), 0); assert.ok(!p.effects.has("minecraft:speed")); const t = W.tick; W.use(p, RUN); await W.run(2); assert.ok(toastSeen(W, p, "burnout_left", t)); clean(W);
});
test("friends: with PvP off nobody is a picture, and the palace cuts none of them; with PvP on it does", async () => {
  for (const pvp of [false, true]) for (const what of ["touch", "scene", "palace"]) {
    const s = what === "touch" ? await runner() : what === "scene" ? await maxed() : await runner(); const { W, p } = s; const friend = await W.join("Nobara", { x: .5, y: 64, z: 3.5 }); friend.maxHp = friend.hp = 1000; W.mc.world.gameRules.pvp = pvp; await W.run(30); W.resetLogs(); s.st().ce = 1e4;
    if (what === "palace") { s.st().maximum = 100; W.use(p, MAX, { sneak: true }); await W.run(90); p.isSneaking = false; for (let i = 0; i < 40; i++) { friend.loc = { ...friend.loc, x: friend.loc.x + (i % 2 ? .4 : -.4) + .05 }; await W.run(1); } assert.equal(dealtTo(W, friend).length > 0, pvp, "palace"); }
    else { W.use(p, FREEZE); await W.run(what === "touch" ? 3 : 24); assert.equal(still(W, friend), pvp, what); await W.run(60); assert.ok(!still(W, friend)); if (!pvp) assert.equal(dealtTo(W, friend).length, 0); }
    clean(W);
  }
});
test("dying, leaving or another dimension in the middle of anything leaves nothing behind", async () => {
  for (const item of [RUN, FREEZE, WAIT, TOP, "domain"]) for (const great of [false, true]) for (const end of ["die", "leave", "dimension"]) {
    if (item === "domain" && great) continue; const s = item === "domain" ? await runner() : great ? await maxed() : await runner(); const { W, p } = s; const foe = dummy(W, 3); if (item === "domain") { s.st().maximum = 100; W.use(p, MAX, { sneak: true }); } else W.use(p, item); await W.run(item === "domain" ? 40 : item === TOP ? 12 : 3);
    if (end === "die") { W.die(p); await W.run(4); W.respawn(p); } else if (end === "leave") W.leave(p); else W.changeDim(p, "nether"); await W.run(70); assert.ok(!still(W, foe), `${item} ${great} ${end}`); assert.equal(models(W, PALACE).length, 0); if (end !== "leave") assert.equal(s.st().casting, null, `${item} ${great} ${end}`); clean(W);
  }
});

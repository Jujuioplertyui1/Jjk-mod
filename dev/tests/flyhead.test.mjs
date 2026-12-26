/** The swarm of the Flyheads: ring, turns, dives, losses, light, walls and what it costs. Their acid is in acid.test.mjs. */
import test from "node:test";
import { readFileSync } from "node:fs";
import { assert, checkEffects, checkEffectsAnywhere, clean, dealtTo, solo } from "./helpers.mjs";
import { FLYHEAD as F } from "../../JJK_BP/scripts/config.js";

const TYPE = "jjk:flyhead", CIRCLING = 6, POISED = 7, DIVING = 8, DIZZY = 9, SHY = 10, FLEEING = 11;
const mood = (e) => (e.gone || e.dead ? -1 : Number(e.$h.getProperty("jjk:mood"))), flat = (a, b) => Math.hypot(a.loc.x - b.loc.x, a.loc.z - b.loc.z);
const yaw = (e, p) => Math.atan2(e.loc.x - p.loc.x, e.loc.z - p.loc.z) * 180 / Math.PI, mean = (l) => l.reduce((s, x) => s + x, 0) / l.length;
const round = (x, d = 2) => Number(x.toFixed(d));

/** `n` of them around one player at night. `watch(ticks, look)` runs on, keeps the player alive and calls look(tick) after every tick. */
async function swarm(n, { seed = 5, far = 6, light = 4, ...o } = {}) {
  const s = await solo({ seed, ...o }), { W, p } = s; W.ov.light = W.ov.sky = light; W.$.timeOfDay = 18000; W.$.creatureTimers = true;
  const put = (i, of = n) => W.spawn(TYPE, { x: p.loc.x + Math.sin(i / of * 6.283 + .4) * far, y: 66, z: p.loc.z + Math.cos(i / of * 6.283 + .4) * far }), flock = Array.from({ length: n }, (_, i) => put(i));
  const watch = async (ticks, look = () => {}) => { for (let t = 0; t < ticks; t++) { await W.run(1); if (!p.dead && !p.gone) p.hp = 20; if (look(t) === true) return t; } return -1; };
  return { ...s, flock, watch, put };
}
const kill = (W, p, e) => W.attack(p, e, 40), bites = (W, p) => dealtTo(W, p).filter((x) => x.src !== "projectile").length;
const inWall = (p, e) => p.dim.solidAt({ x: e.loc.x, y: e.loc.y + .4, z: e.loc.z });
/** The mock stops only the feet of a body. The game stops its head as well. */
const bump = (p, e) => { if (p.dim.solidAt({ x: e.loc.x, y: e.loc.y + .8, z: e.loc.z })) { e.loc.y = Math.floor(e.loc.y + .8) - .81; e.vel.y = Math.min(0, e.vel.y); } };

test("while the script moves it, its own goals are held still, and every pose outlasts what the script does in it", () => {
  const { component_groups: groups } = JSON.parse(readFileSync(new URL("../../JJK_BP/entities/flyhead.json", import.meta.url), "utf8"))["minecraft:entity"];
  for (const [name, ticks] of Object.entries({ circling: F.renew, poised: Math.max(...F.dive.windup), diving: F.dive.longest, dizzy: F.dive.dizzy })) { const g = groups[`jjk:${name}`], time = g["minecraft:timer"].time; assert.ok(time * 20 > ticks, `${name}: ${time} s for ${ticks} ticks`); assert.ok(g["minecraft:behavior.timer_flag_1"].duration_range[0] >= time, `${name}: its goals wake up too early`); }
});
test("ring: five of them hold a loose circle around you that drifts, never two in one place", async () => {
  const { W, p, flock, watch } = await swarm(5); await watch(110); const far = [], high = [], gaps = [], close = [], start = yaw(flock[0], p);
  let turned = 0, last = start; await watch(500, () => {
    const up = flock.filter((e) => mood(e) === CIRCLING); for (const e of up) { far.push(flat(e, p)); high.push(e.loc.y - 64); }
    const a = flock.map((e) => yaw(e, p)).sort((x, y) => x - y); gaps.push(Math.max(...a.map((x, i) => (i ? x - a[i - 1] : x - a.at(-1) + 360))));
    for (const [i, e] of flock.entries()) for (const f of flock.slice(i + 1)) close.push(Math.hypot(e.loc.x - f.loc.x, e.loc.y - f.loc.y, e.loc.z - f.loc.z));
    const now = yaw(flock[0], p), step = ((now - last + 540) % 360) - 180; turned += step; last = now;
  });
  const spread = Math.sqrt(mean(far.map((x) => (x - mean(far)) ** 2)));
  process.stdout.write(`# ring of five: radius ${round(mean(far))} +- ${round(spread)}, height ${round(mean(high))}, widest gap ${Math.round(mean(gaps))} degrees\n`);
  assert.ok(mean(far) > 3.4 && mean(far) < 5.6, `radius ${mean(far)}`); assert.ok(spread > .2, "a perfect circle is no swarm"); assert.ok(mean(high) > 1.7 && mean(high) < 3.3, `height ${mean(high)}`);
  assert.ok(mean(gaps) < 170, `they bunch up: ${mean(gaps)}`); assert.ok(Math.abs(turned) > 30, `it stands still: ${turned}`); assert.ok(close.filter((x) => x < .3).length < close.length * .01, "they sit in each other"); clean(W);
});
test("two hover to both sides of where you look; one alone keeps away and is never steered", async () => {
  const { W, p, flock, watch } = await swarm(2); await watch(140); const sides = [];
  await watch(200, () => { if (flock.every((e) => mood(e) === CIRCLING)) sides.push(flock.map((e) => Math.sign(e.loc.x - p.loc.x)).reduce((a, b) => a * b)); });
  assert.ok(sides.filter((x) => x < 0).length > sides.length * .8, "both on one side"); clean(W);
  const s = await swarm(1), [e] = s.flock, at = { ...e.loc }; s.W.$.creatureTimers = false; let worst = 0; // no acid: the hop before it spits would move it
  await s.watch(600, () => { worst = Math.max(worst, mood(e)); }); assert.deepEqual(e.loc, at); assert.equal(mood(e), SHY); assert.ok(worst <= SHY); assert.equal(dealtTo(s.W, s.p).length, 0); clean(s.W);
});
test("turns: one dives at a time, the more they are the sooner the next; above five two may, from different sides and never at once", async () => {
  const rate = {};
  for (const n of [2, 4, 8]) {
    const { W, p, flock, watch } = await swarm(n, { seed: 3 }); await watch(100); const starts = [], was = new Map(); let most = 0, both = 0;
    await watch(1500, (t) => {
      const turn = flock.filter((e) => [POISED, DIVING].includes(mood(e))); most = Math.max(most, turn.length); if (turn.length && flock.some((e) => mood(e) === 4)) both++;
      for (const e of flock) { if (mood(e) === POISED && was.get(e) !== POISED) starts.push([t, yaw(e, p)]); was.set(e, mood(e)); }
    });
    for (const [i, [t, a]] of starts.entries()) if (i && t - starts[i - 1][0] < 25) { assert.ok(t - starts[i - 1][0] >= F.dive.apart, `two within ${t - starts[i - 1][0]} ticks`); const off = Math.abs(((a - starts[i - 1][1] + 540) % 360) - 180); assert.ok(off > F.dive.sides - 35, `both from one side: ${off}`); }
    assert.ok(most <= (n > F.dive.crowd ? 2 : 1), `${most} at once of ${n}`); assert.equal(both, 0, "a dive and a spit together"); rate[n] = starts.length; clean(W);
  }
  process.stdout.write(`# dives in 75 seconds: ${Object.entries(rate).map(([n, c]) => `${n} Flyheads ${c}`).join(", ")}\n`); assert.ok(rate[2] >= 6 && rate[4] > rate[2] && rate[8] > rate[4], JSON.stringify(rate)); assert.ok(rate[8] <= 60);
});
test("a dive: whine and wind-up, a sign on the ground of ten ticks or more, 2 damage once to whoever stays", async () => {
  const { W, p, flock, watch } = await swarm(3); W.resetLogs(); let poised = 0, dove = 0, hits = [];
  W.mc.world.afterEvents.entityHurt.subscribe((ev) => { if (ev.hurtEntity.id === p.id && ev.damageSource.damagingProjectile === undefined) hits.push([W.tick, ev.damage]); });
  await watch(600, () => { const e = flock.find((x) => mood(x) === POISED); if (e && !poised) poised = W.tick; if (poised && !dove && flock.some((x) => mood(x) === DIVING)) dove = W.tick; return hits.length > 0; });
  assert.ok(hits.length, "nobody was bitten"); assert.equal(hits[0][1], F.dive.damage); assert.ok(dove - poised >= 10 && dove - poised <= 15, `wind-up ${dove - poised}`);
  const ring = W.$.particles.filter((x) => x.id === "jjk:warn_ring").at(-1); assert.ok(ring && hits[0][0] - ring.tick >= 10, `the sign came ${ring && hits[0][0] - ring.tick} ticks before`); assert.ok(W.$.sounds.some((x) => x.id === "jjk.flyhead_whine"));
  await watch(12); assert.equal(hits.length, 1, "bitten twice"); clean(W);
});
test("step aside at the last moment: it hits the ground, is dizzy for a second, and comes back", async () => {
  const { W, p, flock, watch } = await swarm(3, { seed: 11 }); let misses = 0, dizzy = 0, low = 99;
  for (let i = 0; i < 4; i++) {
    let diver; await watch(500, () => (diver = flock.find((e) => mood(e) === DIVING)) !== undefined); assert.ok(diver, "nobody dives"); const hp = dealtTo(W, p).length, side = yaw(diver, p) * Math.PI / 180;
    for (let k = 0; k < 6; k++) { p.loc.x += Math.cos(side) * .22; p.loc.z -= Math.sin(side) * .22; await watch(1); } await watch(6);
    if (mood(diver) !== DIZZY) continue; misses++; assert.equal(dealtTo(W, p).length, hp, "bitten all the same"); let t = 0; while (mood(diver) === DIZZY && t < 60) { await watch(1); t++; low = Math.min(low, diver.loc.y); } dizzy = Math.max(dizzy, t); await watch(20); assert.ok([CIRCLING, 4].includes(mood(diver)), `it is ${mood(diver)}`);
  }
  assert.ok(misses >= 3, `only ${misses} of 4 could be dodged by walking`); assert.ok(dizzy >= 12, `dizzy for ${dizzy}`); assert.ok(low < 64.6, `it lay at ${low}`); clean(W);
});
test("a hit while it whines knocks it out of the air, and nobody is bitten; the ones next to it jump", async () => {
  const { W, p, flock, watch } = await swarm(3); let e; await watch(500, () => (e = flock.find((x) => mood(x) === POISED)) !== undefined); await watch(4); const n = dealtTo(W, p).length; W.attack(p, e, 1); await watch(3); assert.equal(mood(e), DIZZY); await watch(20); assert.equal(dealtTo(W, p).length, n); clean(W);
});
test("one dies: the ring bursts apart, gathers again smaller, and the last one flees screaming", async () => {
  const { W, p, flock, watch } = await swarm(4); await watch(130); const before = mean(flock.map((e) => flat(e, p))); kill(W, p, flock[0]); await watch(12); const rest = flock.slice(1);
  assert.ok(rest.every((e) => [2, DIZZY].includes(mood(e))), rest.map(mood).join()); await watch(12); const burst = mean(rest.map((e) => flat(e, p))); assert.ok(burst > before + 1, `${before} -> ${burst}`);
  await watch(70); assert.ok(rest.filter((e) => mood(e) >= 4).length >= 2, `not back: ${rest.map(mood)}`); await watch(40); const small = []; await watch(80, () => { for (const e of rest) if (mood(e) === CIRCLING) small.push(flat(e, p)); }); assert.ok(mean(small) < before - .2, `not smaller: ${before} -> ${mean(small)}`);
  kill(W, p, rest[0]); await watch(90); W.resetLogs(); kill(W, p, rest[1]); await watch(3); const last = rest[2]; assert.equal(mood(last), FLEEING); assert.ok(W.$.sounds.some((x) => x.id === "jjk.flyhead_scream"));
  const hits = bites(W, p); W.look(p, -yaw(last, p), 0); await watch(150); assert.ok(flat(last, p) > 13, `only ${flat(last, p)} away`); assert.equal(bites(W, p), hits); clean(W);
});
test("the last one comes back with others, or when you turn your back for long", async () => {
  const { W, p, flock, watch, put } = await swarm(2); await watch(120); kill(W, p, flock[0]); const e = flock[1]; await watch(60); W.look(p, -yaw(e, p), 0); await watch(260); assert.equal(mood(e), FLEEING, "it is not afraid any more"); W.look(p, 180 - yaw(e, p), 0); await watch(260); assert.equal(mood(e), SHY);
  const s = await swarm(2, { seed: 9 }); await s.watch(120); kill(s.W, s.p, s.flock[0]); await s.watch(40); const f = s.put(1, 2); s.W.look(s.p, -yaw(s.flock[1], s.p), 0); await s.watch(200); for (const x of [s.flock[1], f]) assert.ok([4, 6, 7, 8, 9].includes(mood(x)), `company does not help: ${mood(x)}`); clean(W); clean(s.W); void put;
});
test("the ring holds even if the game gives them their weight back", async () => {
  const { W, p, flock, watch } = await swarm(4); const high = []; await watch(500, (t) => { for (const e of flock) { if ([CIRCLING, POISED].includes(mood(e))) { e.vel.y -= [...e.effects.keys()].some((k) => /slow_falling/.test(k)) ? .01 : .08; if (t > 140) high.push(e.loc.y - 64); } } });
  assert.ok(mean(high) > 1.6, `they sink to ${mean(high)}`); assert.ok(high.filter((y) => y < .5).length < high.length * .05, "they lie on the ground"); clean(W);
});
test("light keeps them at its edge, and running makes them follow in a line", async () => {
  const { W, p, flock, watch } = await swarm(4, { light: 13 }); await watch(160); let dives = 0; const far = []; await watch(300, () => { for (const e of flock) { if (mood(e) === CIRCLING) far.push(flat(e, p)); if ([POISED, DIVING].includes(mood(e))) dives++; } }); assert.equal(dives, 0); assert.ok(mean(far) > 7, `they come as close as ${mean(far)}`); clean(W);
  const s = await swarm(4); await s.watch(120); await s.watch(100, () => { s.p.loc.z += .27; }); const behind = s.flock.filter((e) => e.loc.z < s.p.loc.z + 1 && Math.abs(e.loc.x - s.p.loc.x) < 3); assert.ok(behind.length >= 3, s.flock.map((e) => `${round(e.loc.x)} ${round(e.loc.z - s.p.loc.z)}`).join(" | ")); assert.ok(Math.max(...s.flock.map((e) => flat(e, s.p))) < 16, "they lose you"); clean(s.W);
});
test("walls: in a small room and at a one-block hole nobody ends up in a block, and you are still found", async () => {
  const { W, p, flock, watch } = await swarm(4, { far: 1.6 }); for (let x = -4; x <= 4; x++) for (let z = -4; z <= 4; z++) { W.ov.edit(x, 68, z, "minecraft:stone"); if (Math.abs(x) === 4 || Math.abs(z) === 4) for (let y = 64; y < 68; y++) W.ov.edit(x, y, z, "minecraft:stone"); }
  let inside = 0, turns = 0, ring = 0; await watch(700, () => { for (const e of flock) { bump(p, e); if (inWall(p, e)) inside++; if (mood(e) === POISED) turns++; if (mood(e) >= CIRCLING) ring++; } }); assert.equal(inside, 0); assert.ok(turns > 24, `hardly a dive in a room: ${turns}`); assert.ok(ring > 2800 * .6, `${ring} of 2800 in the ring`); clean(W);
  // A shaft of one by one, two deep: they gather above it and look in, one after the other.
  const s = await swarm(4); await s.watch(130); for (const y of [63, 62]) s.W.ov.edit(0, y, 0, "minecraft:air"); s.p.loc = { x: .5, y: 62, z: .5 }; s.p.vel = { x: 0, y: 0, z: 0 }; const peeks = new Set(); let round = 0, all = 0; inside = 0;
  await s.watch(150, (t) => { for (const e of s.flock) { if (inWall(s.p, e)) inside++; if (flat(e, s.p) < .7) peeks.add(e.id); if (t > 60) { all++; if (flat(e, s.p) < 3.4) round++; } } });
  assert.equal(inside, 0); assert.ok(peeks.size >= 2, `${peeks.size} looked in`); assert.ok(round > all * .6, `${round} of ${all} near the hole`); clean(s.W);
});
test("the prey dies, leaves, changes worlds or cannot be hurt: they let go at once, and nothing runs on", async () => {
  for (const how of ["die", "leave", "changeDim", "creative"]) {
    const { W, p, flock, watch } = await swarm(4); await watch(130); let e; await watch(300, () => (e = flock.find((x) => mood(x) === POISED)) !== undefined); await watch(5); W.resetLogs();
    if (how === "die") W.die(p); else if (how === "leave") W.leave(p); else if (how === "changeDim") W.changeDim(p, "nether"); else p.gameMode = "Creative";
    await watch(60); assert.ok(flock.every((x) => mood(x) <= 2), `${how}: ${flock.map(mood)}`); assert.ok(!W.$.particles.some((x) => x.id === "jjk:warn_ring" && x.tick > W.tick - 50)); for (const x of flock) W.mc.gone(x); await W.run(40); assert.equal(W.mc.timerCount().intervals, (await solo()).W.mc.timerCount().intervals, how); clean(W);
  }
});
test("Infinity stops a dive in the air; one from the Latchkey joins the ring", async () => {
  const { W, p, st, flock, watch } = await swarm(3, { grade: 2 }); st().ce = 9e3; W.use(p, "jjk:infinity"); await W.run(2); assert.equal(st().infinity, true); let fell = 0; await watch(400, () => { st().ce = 100; for (const e of flock) if (mood(e) === DIZZY) fell++; }); assert.equal(dealtTo(W, p).length, 0); assert.ok(fell > 0, "none was stopped"); clean(W);
  const s = await swarm(2); await s.watch(60); s.W.curses.emerge(s.p.dim.$h, { x: 3, y: 65, z: 6 }, 0); await s.watch(120); const all = [...s.W.$.entities.values()].filter((e) => e.typeId === TYPE && !e.gone); assert.equal(all.length, 3); assert.ok(all.every((e) => mood(e) >= 4), all.map(mood).join()); clean(s.W);
});
test("cost: ten of them near four players", async () => {
  const { W, p, put, watch } = await swarm(0); const who = [p]; for (const [i, name] of ["Nobara", "Megumi", "Maki"].entries()) who.push(await W.join(name, { x: 7 + i * 7, y: 64, z: 3 * i }));
  for (let i = 0; i < 10; i++) W.spawn(TYPE, { x: i * 2.6 - 1, y: 66, z: 4 + (i % 3) }); void put; await watch(80); const c = { blocks: 0, rays: 0, light: 0 }, raw = W.ov;
  for (const [name, key] of [["getBlock", "blocks"], ["getBlockFromRay", "rays"], ["getLightLevel", "light"]]) { const old = raw[name].bind(raw); raw[name] = (...a) => { c[key]++; return old(...a); }; }
  const q = W.$.counts.queries, ms = []; for (let t = 0; t < 600; t++) { const a = performance.now(); await W.run(1); ms.push(performance.now() - a); for (const x of who) x.hp = 20; } ms.sort((a, b) => a - b);
  const per = (n) => round(n / 600), out = `${per(c.blocks)} block reads, ${per(c.rays)} rays, ${per(c.light)} light reads, ${per(W.$.counts.queries - q)} area queries per tick; ${round(mean(ms), 3)} ms on average, ${round(ms[594], 2)} ms at the 99th percentile (whole mock)`;
  process.stdout.write(`# ten Flyheads near four players: ${out}\n`); assert.ok(c.blocks / 600 < 9 && c.rays / 600 < 3 && c.light / 600 < 2 && (W.$.counts.queries - q) / 600 < 2.5, out); assert.ok(ms[594] < 10, out); clean(W);
});
test("whatever happens to them, the turns go on afterwards and the log stays clean", async () => {
  for (let seed = 1; seed <= Number(process.env.SEEDS ?? 6); seed++) {
    let r = seed * 7919; const rnd = (n) => (r = (r * 48271) % 2147483647) % n; const { W, p, watch } = await swarm(0, { seed }), flock = [], walls = [], add = () => flock.push(W.spawn(TYPE, { x: p.loc.x + rnd(9) - 4, y: 66, z: p.loc.z + rnd(9) - 4 })), up = () => flock.filter((e) => mood(e) >= 0);
    for (let i = 0; i < 5; i++) add();
    for (let k = 0; k < 60; k++) {
      const all = up(), e = all[rnd(Math.max(1, all.length))], what = rnd(10);
      if (what === 0 && all.length < 9) add(); else if (what < 3 && e) W.attack(p, e, 1 + rnd(6)); else if (what === 3 && e) W.reload(e); else if (what === 4 && e) e.$h.triggerEvent("jjk:scatter"); else if (what === 5) { p.loc.x += rnd(13) - 6; p.loc.z += rnd(13) - 6; }
      else if (what === 6) W.ov.light = W.ov.sky = rnd(2) ? 4 : 12; else if (what === 7 && e) e.$h.triggerEvent("jjk:recover"); else if (what === 8) { const at = [Math.floor(p.loc.x) + 2 + rnd(3), 64 + rnd(4), Math.floor(p.loc.z) + rnd(9) - 4]; walls.push(at); W.ov.edit(...at, "minecraft:stone"); } else if (what === 9 && e && rnd(3) === 0) W.mc.gone(e);
      await watch(4 + rnd(40));
    }
    W.ov.light = W.ov.sky = 4; for (const at of walls) W.ov.edit(...at, "minecraft:air"); while (up().length < 4) add(); let dives = 0; const was = new Map(); await watch(200); await watch(600, () => { for (const e of up()) { if (mood(e) === POISED && was.get(e) !== POISED) dives++; was.set(e, mood(e)); } });
    assert.ok(dives >= 3, `seed ${seed}: ${dives} dives in 30 seconds, moods ${up().map(mood)}, ${up().map((e) => round(flat(e, p), 1))} away`); for (const e of up()) W.mc.gone(e); await W.run(30); assert.equal(W.mc.timerCount().intervals, (await solo()).W.mc.timerCount().intervals); clean(W);
  }
});
test("a brand-new player with a wooden sword beats two to four of them, even without dodging once", async () => {
  const left = [];
  for (const n of [2, 3, 4]) for (let seed = 1; seed <= 6; seed++) {
    const { W, p, flock } = await swarm(n, { seed, grade: 4 }); let next = 0, t = 0; const up = () => flock.filter((e) => mood(e) >= 0);
    for (; t < 2400 && up().length > 1 && !p.dead; t++) { await W.run(1); const e = up().map((x) => [Math.hypot(x.loc.x - p.loc.x, x.loc.y + .4 - p.loc.y - 1.6, x.loc.z - p.loc.z), x]).sort((a, b) => a[0] - b[0])[0]; if (t >= next && e[0] < 3) { W.look(p, -yaw(e[1], p), 0); W.attack(p, e[1], 5); next = t + 12; } }
    assert.ok(!p.dead && up().length === 1, `${n} of them, seed ${seed}: ${up().length} left after ${t} ticks, player at ${p.hp}`); left.push([n, p.hp, t]); clean(W);
  }
  process.stdout.write(`# wooden sword, never dodging: ${[2, 3, 4].map((n) => { const l = left.filter((x) => x[0] === n); return `${n} Flyheads: ${round(mean(l.map((x) => x[1])), 1)} HP left (worst ${Math.min(...l.map((x) => x[1]))}) after ${Math.round(mean(l.map((x) => x[2])) / 20)} s`; }).join("; ")}\n`);
});
const CALLS = (W) => { const d = W.ov.$h, at = { x: .5, y: 65, z: 5 }, way = { x: 0, y: -.4, z: -.9 }; return { whine: [d, at], mark: [d, at, .95, 12], dive: [d, at, way], trail: [d, at, way], nip: [d, at], crash: [d, at], daze: [d, at], jeer: [d, at], burst: [d, at], scream: [d, at], hum: [d, at, 5] }; };
test("flyhead_fx: budgets", () => checkEffects("flyhead_fx", CALLS));
test("flyhead_fx: anywhere", () => checkEffectsAnywhere("flyhead_fx", CALLS));

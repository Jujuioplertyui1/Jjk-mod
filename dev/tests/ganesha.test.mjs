/**
 * Ganesha: every blow lands exactly on its mark and can be dodged, Procession goes through Infinity and nothing else does,
 * the Narrow Gate has every way out and leaves nothing behind, and it comes and goes as it should.
 */
import test from "node:test";
import { assert, boot, checkEffects, checkEffectsAnywhere, clean, dealtTo, gauge, solo } from "./helpers.mjs";

const TYPE = "jjk:ganesha", ATTACKS = ["sweep", "drop", "axe", "bell", "noose", "procession"];
const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const ours = (W) => [...W.$.entities.values()].filter((e) => !e.gone && e.typeId.startsWith("jjk:"));
const of = (W, name) => ours(W).filter((e) => e.typeId === `jjk:${name}`);
const night = (W) => { W.$.timeOfDay = 18000; W.ov.light = W.ov.sky = 4; };
const v = (x, k) => x.vars?.[k] ?? x.vars?.[`variable.${k}`];

/** One player at 0/0, and Ganesha `far` blocks south of them, risen and looking at them. Only the attacks in `only` are left to it. */
async function met({ far = 3, only = [], hp, ...o } = {}) {
  const S = await solo({ grade: 3, ...o }), { W, p } = S, K = W.config.GANESHA; night(W); W.$.creatureTimers = true; S.st().settings.ambience = false;
  for (const k of ATTACKS) if (!only.includes(k)) K.weights[k] = 0;
  const base = W.mc.timerCount(), e = W.spawn(TYPE, { x: .5, y: 64, z: .5 + far }); e.rot = { x: 0, y: 180 }; if (hp) e.hp = hp; e.$h.triggerEvent("minecraft:entity_spawned"); const mood = () => e.$h.getProperty("jjk:mood");
  const doing = () => W.brain.mindOf(e.$h)?.doing?.action.name;
  const until = async (when, most = 700, what = "it never happened") => { for (let i = 0; i < most; i++) { if (when()) return i; await W.run(1); } assert.fail(`${what} (${doing()}, mood ${e.gone ? "gone" : mood()})`); };
  const begins = async (name) => { await until(() => doing() === name, 700, `${name} never began`); return W.tick; };
  /** Nobody and nothing of it is left, and no loop runs. */
  const nothing = async () => { if (!e.gone) W.mc.gone(e); await W.run(640); /* its tusk glints for 30 seconds */ assert.deepEqual(ours(W).map((x) => x.typeId), [], "left behind"); const end = W.mc.timerCount(); assert.ok(end.intervals <= base.intervals && end.once <= base.once + 2, `timers ${JSON.stringify(base)} -> ${JSON.stringify(end)}`); clean(W); assert.equal(W.$.blockEdits.length, 0); };
  return { ...S, K, e, doing, mood, until, begins, nothing };
}
/** How far a point lies outside of everything that is marked on the ground since `from`. 0 = on a mark. */
function outside(W, from) {
  const shapes = W.$.particles.filter((x) => x.tick >= from && /warn_(ring|lane)$/.test(x.id)); assert.ok(shapes.length, "no mark");
  return (at) => Math.min(...shapes.map((m) => {
    const x = at.x - m.loc.x, z = at.z - m.loc.z; if (m.id.endsWith("ring")) return Math.max(0, Math.hypot(x, z) - v(m, "s"));
    const dx = v(m, "dx"), dz = v(m, "dz"), a = x * dx + z * dz, b = Math.abs(x * dz - z * dx); return Math.hypot(Math.max(0, -a, a - v(m, "l")), Math.max(0, b - v(m, "w")));
  }));
}
/** Bodies on every second block or so around a place: who is hit tells the shape of a blow. */
const crowd = (W, at, far, step = 1.3) => { const all = []; for (let x = -far; x <= far; x += step) for (let z = -far; z <= far; z += step) { const e = W.spawn("minecraft:zombie", { x: at.x + x, y: 64, z: at.z + z }); e.maxHp = e.hp = 1e6; all.push({ e, at: { ...e.loc } }); } return all; };
/** Everybody on the mark was hit, nobody beside it. A hand's breadth at the edge may go either way. */
function same(all, W, from, off, name) {
  const wrong = all.map(({ e, at }) => ({ hit: dealtTo(W, e, from).length, o: off(at) - .3, at })).filter(({ hit, o }) => hit > 1 || (hit ? o > .12 : o < -.12));
  assert.deepEqual(wrong.slice(0, 5).map(({ hit, o, at }) => `${name}: ${at.x.toFixed(1)}/${at.z.toFixed(1)} hit ${hit}x, ${o.toFixed(2)} outside`), []); assert.ok(all.filter(({ e }) => dealtTo(W, e, from).length).length > 2, `${name} hit nobody`);
}

test("every blow lands on its mark, on everybody there once, and nowhere else", async () => {
  for (const [name, far, tell] of [["axe", 3.5, 20], ["drop", 3, 24], ["procession", 11, 30]]) {
    const { W, e, begins, nothing } = await met({ far, only: [name] }); await W.run(60); const all = crowd(W, name === "procession" ? { x: .5, z: 4 } : e.loc, name === "procession" ? 9 : 7); const t = await begins(name);
    await W.run(tell - 1); assert.equal(W.$.damage.filter((d) => d.tick >= t && d.dealt > 0).length, 0, `${name} hurts before its time`); await W.run(name === "procession" ? 24 : 3); same(all, W, t, outside(W, t), name); await nothing();
  }
  { // the trunk: the half circle in front, and its marks are the spokes of that fan
    const { W, e, K, begins, nothing } = await met({ far: 3, only: ["sweep"] }); await W.run(60); const all = crowd(W, e.loc, 6), t = await begins("sweep"), c = { ...e.loc }; await W.run(K.sweep.tell + K.sweep.pass + 1);
    same(all, W, t, (at) => Math.hypot(Math.max(0, at.z - c.z), Math.max(0, Math.hypot(at.x - c.x, Math.min(0, at.z - c.z)) - K.sweep.radius)), "sweep");
    for (const m of W.$.particles.filter((x) => x.tick >= t && x.id.endsWith("warn_lane"))) { assert.equal(v(m, "l"), K.sweep.radius); assert.ok(v(m, "dz") < 0, "a spoke behind it"); } await nothing();
  }
  { // the bell: everybody within nine blocks, in the moment the ring gets there
    const { W, e, K, begins, nothing } = await met({ far: 3, only: ["bell"] }); await W.run(60); const all = crowd(W, e.loc, 11, 1.7), t = await begins("bell"), c = { ...e.loc }; await W.run(K.bell.tell + K.bell.reach / K.bell.speed + 2); same(all, W, t, outside(W, t), "bell");
    const ring = W.$.particles.find((x) => x.tick >= t && x.id.endsWith("ganesha_ring")); assert.equal(v(ring, "s"), K.bell.reach);
    for (const { e: z, at } of all) for (const d of dealtTo(W, z, t)) { const edge = Math.min(1, (d.tick - ring.tick + 1) / 20 / v(ring, "life")) * v(ring, "s"), gap = edge - flat(at, c); assert.ok(gap > -.35 && gap < K.bell.speed + .35, `the ring was at ${edge}, the body at ${flat(at, c)}`); } await nothing();
  }
});

test("each blow has its answer: jump over the trunk and the ring, step out of the rest", async () => {
  const seen = {};
  for (const [name, far, dodge] of [
    ["sweep", 3, async ({ W, p, K }) => { await W.run(K.sweep.tell - 3); p.vel.y = .42; }],
    ["bell", 6, async ({ W, p, K }) => { await W.run(K.bell.tell + 6 / K.bell.speed - 5); p.vel.y = .42; }],
    ["axe", 3.5, async ({ W, p }) => { for (let i = 0; i < 9; i++) { p.loc.x += .2; await W.run(1); } }],
    ["drop", 3, async ({ W, p }) => { for (let i = 0; i < 12; i++) { p.loc.z -= .2; await W.run(1); } }],
    ["noose", 10, async ({ W, p }) => { for (let i = 0; i < 8; i++) { p.loc.x += .2; await W.run(1); } }],
    ["procession", 10, async ({ W, p }) => { for (let i = 0; i < 14; i++) { p.loc.x -= .2; await W.run(1); } }],
  ]) for (const moves of [false, true]) {
    const S = await met({ far, only: [name] }), { W, p, begins, nothing } = S, t = await begins(name); if (moves) await dodge(S); await W.run(60 - (W.tick - t)); const [hit] = dealtTo(W, p, t); (seen[name] ??= []).push(hit?.full ?? 0); await nothing();
  }
  assert.deepEqual(seen, { sweep: [8, 0], bell: [6, 0], axe: [9, 0], drop: [9, 0], noose: [3, 0], procession: [10, 0] });
});

test("the noose brings the farthest one in, and the axe waits for a second and more", async () => {
  const { W, p, e, K, begins, until, nothing } = await met({ far: 6, only: ["noose"] }); const q = await W.join("Nobara", { x: .5, y: 64, z: -6.5 }); q.loc.x = 1.8; const t = await begins("noose"); await W.run(K.noose.tell + 1);
  assert.equal(dealtTo(W, p, t).length, 0, "it took the nearer one"); const [hit] = dealtTo(W, q, t); assert.equal(hit.full, 3); const began = await until(() => W.brain.mindOf(e.$h).doing?.action.name === "axe", 40) && W.tick;
  assert.ok(flat(q.loc, e.loc) < K.axe.reach, `still ${flat(q.loc, e.loc)} away`); assert.ok(began + K.axe.tell - hit.tick >= 24, "the axe comes too soon"); await W.run(K.axe.tell + 1); assert.equal(dealtTo(W, q, t).length, 2); await nothing();
});

test("Infinity stops everything but Procession", async () => {
  for (const [name, far, hurt] of [["sweep", 3, 0], ["axe", 3.5, 0], ["drop", 3, 0], ["bell", 6, 0], ["noose", 9, 0], ["procession", 10, 10]]) {
    const { W, p, st, e, begins, nothing } = await met({ far, only: [name], grade: 4 }); const at = { ...p.loc }; const t = await begins(name); W.use(p, "jjk:infinity"); await W.run(1); assert.equal(st().infinity, true); await W.run(58);
    const [hit] = dealtTo(W, p, t); assert.equal(hit?.full ?? 0, hurt, name); if (name === "noose") assert.ok(flat(p.loc, at) < .5, "pulled through Infinity"); if (hurt) { assert.ok(e.loc.z < -1, `braked at ${e.loc.z}`); assert.ok(Math.abs(p.loc.x - at.x) > 1, "not thrown aside"); }
    if (st().infinity) W.use(p, "jjk:infinity"); await nothing();
  }
});

test("Procession: up one block, never through a wall, never over an edge, and stuck at its end", async () => {
  const lay = (W, z0, z1, y0, y1, id = "minecraft:stone") => { for (let x = -4; x <= 4; x++) for (let z = z0; z <= z1; z++) for (let y = y0; y <= y1; y++) W.ov.blocks.set(`${x},${y},${z}`, id); };
  { const { W, p, e, K, mood, begins, nothing } = await met({ far: 11, only: ["procession"] }); lay(W, -9, 5, 64, 64); p.loc.y = 65; const t = await begins("procession"); await W.run(K.procession.tell + 20); assert.ok(Math.abs(e.loc.y - 65) < .1, `at ${e.loc.y}`); assert.ok(e.loc.z < .5); assert.equal(dealtTo(W, p, t)[0]?.full, 10);
    assert.equal(mood(), 4, "not stuck"); const z = e.loc.z; await W.run(30); assert.ok(Math.abs(e.loc.z - z) < .3, "it moves while it is stuck"); assert.equal(mood(), 4); await nothing(); }
  { const { W, p, e, K, begins, nothing } = await met({ far: 11, only: ["procession"] }); lay(W, 2, 2, 64, 66); const t = await begins("procession"); await W.run(K.procession.tell + 30); assert.ok(e.loc.z > 3.5, `in the wall at ${e.loc.z}`); assert.equal(dealtTo(W, p, t).length, 0, "through a wall"); await nothing(); }
  { const { W, e, K, begins, nothing } = await met({ far: 11, only: ["procession"] }); lay(W, 1, 3, 50, 63, "minecraft:air"); await begins("procession"); await W.run(K.procession.tell + 30); assert.ok(e.loc.y > 63.9 && e.loc.z > 3.5, `fell in at ${e.loc.z}`); await nothing(); }
});

test("far away and shooting is no safe place, and it never does the same twice while it has a choice", async () => {
  { const { W, p, e } = await met({ far: 13, only: ATTACKS }); let hits = 0; for (let i = 0; i < 900; i++) { if (i % 30 === 0) W.attack(p, e, 1); p.loc = { x: .5, y: 64, z: e.loc.z - 13 }; p.hp = 20; await W.run(1); } hits = dealtTo(W, p).length; assert.ok(hits >= 3, `only ${hits} blows in 45 s`); clean(W); }
  { const { W, p, e, doing } = await met({ far: 3, only: ATTACKS }); const log = []; let was; for (let i = 0; i < 3000; i++) { const now = doing(); if (now !== was && ATTACKS.includes(now)) log.push(now); was = now; p.hp = 20; p.loc = { x: e.loc.x, y: 64, z: e.loc.z - 3 - (i % 600 > 300 ? 5 : 0) }; await W.run(1); }
    assert.ok(new Set(log).size === 6, `it used ${[...new Set(log)]}`); const again = log.filter((n, i) => n === log[i - 1] && n !== "axe"); assert.deepEqual(again, []); clean(W); }
});

test("no safe place to shoot from: far beyond its sight, on a pillar, outside of the Gate", async () => {
  { const { W, p, e } = await met({ far: 45, only: ATTACKS }); let near = 45; p.maxHp = p.hp = 1e4; for (let i = 0; i < 1500 && !dealtTo(W, p).length; i++) { if (i % 40 === 0) W.attack(p, e, 1); near = Math.min(near, flat(e.loc, p.loc)); await W.run(1); } assert.ok(dealtTo(W, p).length, `it never came closer than ${near.toFixed(1)}`); clean(W); }
  for (const far of [4, 9]) { const { W, p } = await met({ far, only: ATTACKS }); for (let y = 64; y < 68; y++) W.ov.blocks.set(`0,${y},0`, "minecraft:stone"); p.loc.y = 68; let i = 0; for (; i < 500 && p.loc.y > 66; i++) await W.run(1); assert.ok(i < 500, `still on its pillar, ${far} blocks away`); clean(W); }
  { const { W, p, K, t } = await gate({ far: 19 }); p.maxHp = p.hp = 1000; await W.run(K.gate.every + K.gate.tell + 2); assert.equal(dealtTo(W, p, t)[0]?.full, 8, "safe outside of the ring"); clean(W); }
});

test("running in circles does not help, a wall against the bell does", async () => {
  { const { W, p, e } = await met({ far: 3, only: ATTACKS }); await W.run(70); let t = 0; for (; t < 400 && !dealtTo(W, p).length; t++) { const a = t * .21; p.loc = { x: e.loc.x + Math.sin(a) * 1.8, y: 64, z: e.loc.z - Math.cos(a) * 1.8 }; await W.run(1); } assert.ok(t < 300, "nothing reached somebody who ran around it"); clean(W); }
  { const { W, p, begins, nothing } = await met({ far: 6, only: ["bell"] }); for (let x = -3; x <= 3; x++) for (let y = 64; y <= 67; y++) W.ov.blocks.set(`${x},${y},3`, "minecraft:stone"); const t = await begins("bell"); await W.run(50); assert.equal(dealtTo(W, p, t).length, 0, "through a wall"); await nothing(); }
});

test("below half its health the pauses get shorter, the signs before a blow never do", async () => {
  const run = async (hp) => {
    const { W, p, e, doing } = await met({ far: 3, only: ["axe", "drop"], hp }), blows = ["axe", "drop"], gaps = [], tells = {}; await W.run(60); W.brain.mindOf(e.$h).data.gates = 2; let name, since = 0, ended = 0;
    for (let i = 0; i < 1500; i++) {
      const now = doing(); if (now !== name) { if (blows.includes(now)) { since = W.tick; if (ended) gaps.push(since - ended); } else if (blows.includes(name)) ended = W.tick; name = now; }
      p.loc = { x: e.loc.x, y: 64, z: e.loc.z - 3 }; Object.assign(p.vel, { x: 0, y: 0, z: 0 }); p.hp = 20; await W.run(1); for (const d of dealtTo(W, p, W.tick)) tells[name] = d.tick - since;
    }
    clean(W); return { gap: gaps.reduce((x, y) => x + y) / gaps.length, tells };
  };
  const whole = await run(300), half = await run(100); assert.deepEqual(whole.tells, { axe: 20, drop: 24 }); assert.deepEqual(half.tells, whole.tells); assert.ok(half.gap < whole.gap * .7 && half.gap >= 16, `${whole.gap} -> ${half.gap}`);
});

/** Into the Narrow Gate. */
async function gate({ quiet, ...o } = {}) { const S = await met({ far: 5, hp: 150, ...o }); if (quiet) S.K.gate.every = 1e6; const t = await S.begins("gate"); await S.W.run(S.K.gate.open + 1); return { ...S, t, eye: { ...S.e.loc } }; }

test("the Narrow Gate: fourteen hands, three seals; all three broken end it at once, and it kneels for four seconds", async () => {
  const { W, p, e, K, eye, doing, mood, nothing } = await gate(); const ring = of(W, "ganesha_hand"), seals = of(W, "ganesha_seal"); assert.equal(ring.length, 14); assert.equal(seals.length, 3); for (const h of ring) assert.ok(Math.abs(flat(h.loc, eye) - 12) < .1);
  for (const s of seals) { assert.ok(flat(s.loc, eye) < 12); assert.ok(Math.min(...ring.map((h) => flat(h.loc, s.loc))) > 1.5, "a hand stands on a seal"); }
  W.attack(p, seals[0], 8); await W.run(2); W.attack(p, seals[1], 8); await W.run(4); assert.equal(doing(), "gate"); W.attack(p, seals[2], 8); await W.run(2); assert.equal(doing(), "kneel"); assert.equal(mood(), 11); await W.run(40); assert.equal(of(W, "ganesha_hand").length + of(W, "ganesha_seal").length, 0, "not sunk");
  p.loc.z = -8; await W.run(36); assert.equal(doing(), "kneel", "up too soon"); await W.run(6); assert.notEqual(doing(), "kneel"); assert.equal(dealtTo(W, p).length, 0); assert.ok(K.gate.kneel === 80); await nothing();
});

test("the Narrow Gate: hands come down where a player stands, on the mark, a second later; who walks on is safe", async () => {
  { const { W, p, K, t, doing, nothing } = await gate(); p.maxHp = p.hp = 1000; const at = { ...p.loc }; await W.run(K.gate.every + K.gate.tell + 2); const mark = W.$.particles.find((x) => x.tick > t && x.id.endsWith("warn_ring")); assert.ok(flat(mark.loc, at) < .1); assert.equal(v(mark, "s"), 2); const [hit] = dealtTo(W, p, t); assert.equal(hit.full, 8); assert.equal(hit.tick - mark.tick, 20); assert.equal(doing(), "gate"); assert.equal(of(W, "ganesha_hand").length, 15);
    await W.run(K.gate.lasts); assert.notEqual(doing(), "gate"); assert.notEqual(doing(), "kneel"); assert.ok(of(W, "ganesha_hand").length === 0 && of(W, "ganesha_seal").length === 0); await nothing(); }
  { const { W, p, e, nothing } = await gate(); for (let i = 0; i < 290; i++) { const a = i * .032; p.loc.x = e.loc.x + Math.sin(a) * 6; p.loc.z = e.loc.z - Math.cos(a) * 6; await W.run(1); } assert.equal(dealtTo(W, p).length, 0, "walking was not enough"); await nothing(); }
});

test("the Narrow Gate: who leaves is led back unharmed, who died is let go", async () => {
  { const { W, p, eye, nothing } = await gate({ quiet: true }); p.loc = { x: eye.x, y: 64, z: eye.z - 13 }; let far = 0; for (let i = 0; i < 40; i++) { p.loc.z -= .2; await W.run(1); far = Math.max(far, flat(p.loc, eye)); } assert.ok(far < 15.5, `got ${far} away`); await W.run(20); assert.ok(flat(p.loc, eye) < 12.6, `still outside: ${flat(p.loc, eye)}`); assert.equal(dealtTo(W, p).length, 0); assert.equal(W.$.teleports.filter((x) => x.id === p.id).length, 0); await nothing(); }
  { const { W, p, eye, nothing } = await gate({ quiet: true }); W.die(p); await W.run(5); W.respawn(p); p.loc = { x: eye.x, y: 64, z: eye.z - 19 }; await W.run(6); p.loc = { x: eye.x, y: 64, z: eye.z - 15 }; await W.run(40); assert.ok(flat(p.loc, eye) > 14.5, "dragged back in after dying"); await nothing(); }
});

test("the Narrow Gate: killed in it, or everybody dead, gone or in another world: nothing stays", async () => {
  for (const how of ["killed", "die", "leave", "dimension", "unloaded"]) { const { W, p, e, nothing } = await gate({ seed: how.length }); await W.run(40); if (how === "killed") { e.hp = 1; e.immuneUntil = -1; W.attack(p, e, 40); await W.run(2); assert.equal(of(W, "ganesha_ruin").length, 1); } if (how === "die") W.die(p); if (how === "leave") W.leave(p); if (how === "dimension") W.changeDim(p, "nether"); if (how === "unloaded") W.reload(e); if (how === "killed") { await W.run(40); assert.equal(of(W, "ganesha_hand").length + of(W, "ganesha_seal").length, 0, "hands outlive it"); } await W.run(320); await nothing(); }
});

test("the Narrow Gate opens at half and at a fifth, once each, also after its chunk was unloaded", async () => {
  const { W, p, e, doing, nothing } = await met({ far: 5, hp: 149 }); p.maxHp = p.hp = 1e5; let n = 0, was; const count = async (k) => { for (let i = 0; i < k; i++) { const now = doing(); if (now === "gate" && was !== "gate") n++; was = now; await W.run(1); } };
  await count(900); assert.equal(n, 1); e.hp = 59; await count(900); assert.equal(n, 2); W.reload(e); await count(500); assert.equal(n, 2); await nothing();
});

test("it falls apart for four seconds, and then nothing is left", async () => {
  const { W, p, e, nothing } = await met({ far: 9, only: [] }); await W.run(90); const at = { ...e.loc }, yaw = e.rot.y; e.hp = 1; W.attack(p, e, 40); await W.run(2); const [ruin] = of(W, "ganesha_ruin"); assert.ok(ruin && flat(ruin.loc, at) < .01 && ruin.rot.y === yaw, "the ruin stands somewhere else"); const from = W.tick; await W.run(78); assert.ok(!ruin.gone, "gone too soon"); await W.run(45); assert.ok(ruin.gone); assert.equal([...W.$.entities.values()].filter((x) => x.typeId === "minecraft:item" && !x.gone).length, 1, "it left no tusk"); assert.ok(W.$.particles.filter((x) => x.tick > from).length > 12); await nothing();
});

test("it announces itself, comes only by night to level ground, and goes when nobody is there", async () => {
  const only = (c) => { c.SPAWN.chance = 1; for (const k of Object.keys(c.SPAWN.kinds)) c.SPAWN.kinds[k].chance = 0; Object.assign(c.SPAWN.kinds[TYPE], { chance: 1, grade: 0 }); };
  const W = await boot({ noCurses: false, config: only }), p = await W.join("Yuji"); await W.run(20); W.ov.light = W.ov.sky = 15; W.$.timeOfDay = 1000; await W.run(400); assert.equal(of(W, "ganesha").length, 0, "by day"); night(W); W.$.creatureTimers = true; W.resetLogs();
  for (let i = 0; i < 1500 && !of(W, "ganesha").length; i++) await W.run(1); const [e] = of(W, "ganesha"); assert.ok(e, "never came"); const tolls = W.$.sounds.filter((s) => /ganesha_toll/.test(s.id)).map((s) => s.tick), came = W.tick; assert.equal(new Set(tolls).size, 2); assert.ok(came - Math.min(...tolls) > 80, "no time to get ready"); const far = flat(e.loc, p.loc); assert.ok(far > 14 && far < 28, `${far} blocks away`);
  W.config.SPAWN.chance = 0; await W.run(100); assert.notEqual(e.$h.getProperty("jjk:mood"), 1, "still rising"); p.loc = { x: 300.5, y: 64, z: 300.5 }; await W.run(470); assert.ok(!e.gone, "it hurried"); await W.run(270); assert.ok(e.gone, "it stays for nobody"); clean(W); await W.run(200); assert.deepEqual(ours(W).map((x) => x.typeId).filter((id) => /ganesha/.test(id)), []);
  const S = await met({ far: 20 }); await S.W.run(80); S.W.$.timeOfDay = 1000; S.W.ov.light = S.W.ov.sky = 15; S.K.weights.procession = 0; await S.W.run(520); assert.ok(S.e.gone, "it stays by daylight"); await S.nothing();
});

test("effects: on the floor, inside the budget, still there on Low; and a whole fight stays light", async () => {
  const at = { x: .5, y: 65, z: 6 }, way = { x: 0, y: 0, z: 1 };
  const calls = (W, p) => { const d = p.dim.$h; return {
    omen: [d, at, 0], rise: [d, at, way], sink: [d, at, way], tread: [d, at], brace: [d, at, way, 14, 3, 30], dig: [d, at, way], setOff: [d, at, way], rush: [d, at, way], thrown: [d, at], wedged: [d, at, way], sweepTell: [d, at, way, 4, 14], sweep: [d, at, way, 4], tollTell: [d, at, 9, 20], toll: [d, at, 9, 18], tollDust: [d, at, 5],
    nooseTell: [d, at, way, 12, .9, 12], rope: [d, at, { x: .5, y: 66, z: 16 }], caught: [d, at], axeTell: [d, at, way, 5, 1.5, 20], axe: [d, at, way, 5], dropTell: [d, at, 4, 24], drop: [d, at, 4], gateShut: [d, at], gateOpen: [d, at], handRises: [d, at], sealRises: [d, at], sealShows: [d, at], sealBreaks: [d, at],
    slamTell: [d, at, 2, 20], slam: [d, at, 2], heldBack: [d, at], gateCloses: [d, at, 12], kneel: [d, at, way], fallApart: [d, at, way], gateBreathes: [d, at] }; };
  await checkEffects("ganesha_fx", calls); await checkEffectsAnywhere("ganesha_fx", calls);
  const { W, p, e } = await met({ far: 5, only: ATTACKS, seed: 5 }), g = gauge(W); for (let i = 0; i < 2400; i++) { if (i === 900) e.hp = 140; p.hp = 20; if (i % 200 === 0) p.loc = { x: e.loc.x, y: 64, z: e.loc.z - 3 - (i % 600) / 100 }; await W.run(1); } const peak = g.peak("Yuji"); process.stdout.write(`# ganesha: at most ${Math.round(peak)} live particles in a fight\n`); assert.ok(peak < 110, `${peak} live`); clean(W);
});

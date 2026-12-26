/**
 * What every curse has to survive, whatever it is: a fight at every distance, being hit out of its attacks, a Black Flash close by,
 * its chunk unloading, and its victim dying, leaving or changing worlds in the middle of everything. Afterwards nothing of it may remain.
 *   CURSE=mimic node --test dev/tests/curses.test.mjs      only one of them
 */
import test from "node:test";
import { existsSync } from "node:fs";
import { assert, clean, gauge, lang, solo } from "./helpers.mjs";
import { ROOT } from "./mock/packdata.mjs";
import { CURSES } from "../../JJK_BP/scripts/config.js";

const TYPES = Object.keys(CURSES).filter((t) => existsSync(`${ROOT}/JJK_BP/entities/${t.slice(4)}.json`) && (!process.env.CURSE || t.slice(4) === process.env.CURSE));
/** What belongs to no single curse runs once: in a whole run, and in the part CURSE=shared when tools/test_all.sh splits this file. */
const shared = !process.env.CURSE || process.env.CURSE === "shared" ? test : () => {};
const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
const ours = (W) => [...W.$.entities.values()].filter((e) => !e.gone && e.typeId.startsWith("jjk:"));

/** Its walking is the game's business, so here it simply comes closer, and now and then backs off again. */
function chase(W, e, p, t) {
  if (e.gone || e.dead || p.gone || p.dim !== e.dim) return;
  const d = dist(e.loc, p.loc), want = t % 400 < 260 ? 1.8 : 9;
  if (Math.abs(d - want) > .5) for (const a of ["x", "z"]) e.loc[a] += Math.sign(d - want) * (p.loc[a] - e.loc[a]) / (d || 1) * .15;
  e.rot = { x: 0, y: Math.atan2(-(p.loc.x - e.loc.x), p.loc.z - e.loc.z) * 180 / Math.PI };
}
/** Every body and every loop is gone once the last curse is. */
async function nothingLeft(W, base) {
  for (const e of ours(W)) if (e.fam.has("curse")) W.mc.gone(e);
  await W.run(900); assert.deepEqual(ours(W).map((e) => e.typeId), [], "left behind"); const end = W.mc.timerCount();
  assert.ok(end.intervals <= base.intervals && end.once <= base.once + 2, `timers ${JSON.stringify(base)} -> ${JSON.stringify(end)}`);
}

for (const type of TYPES) {
  const key = type.slice(4);
  test(`${key}: a long fight at every distance stays clean and ends clean`, async () => {
    for (let s = 1; s <= 5; s++) {
      const { W, p, st } = await solo({ seed: s, grade: 3 }); W.$.timeOfDay = 18000; W.ov.light = W.ov.sky = 4; W.$.creatureTimers = true; const base = W.mc.timerCount();
      const e = W.spawn(type, { x: 6.5, y: 64, z: 6.5 }); e.maxHp = 1e5; p.formResponder = (f) => { const n = f.parts.filter((x) => x.type === "button").length; return n && Math.random() < .8 ? { selection: Math.floor(Math.random() * n) } : { canceled: true, cancelationReason: "UserClosed" }; };
      for (let t = 0; t < 2400; t++) {
        chase(W, e, p, t); if (p.dead) W.respawn(p); if (p.hp < 20 && t % 10 === 0) p.hp++; if (t % 70 === 0) W.look(p, Math.random() * 360 - 180);
        if (t % 97 === 0 && !e.gone) W.attack(p, e, 1); if (t % 311 === 0 && !e.gone) W.tap(p, e); if (t % 503 === 0) W.curses.scatterCurses(W.ov.$h, p.loc, 10); if (t === 1500 && !e.gone) { e.hp = Math.ceil(e.def.components["minecraft:health"].max * .3); W.attack(p, e, 1); }
        await W.run(1);
      }
      clean(W); assert.equal(W.$.blockEdits.length, 0, "it changed blocks"); await nothingLeft(W, base); clean(W); assert.ok(Object.hasOwn(st().journal, type), "never got a page in the journal");
    }
  });
  test(`${key}: killed at any moment it pays XP once, counts in the journal and leaves nothing`, async () => {
    for (let s = 1; s <= 12; s++) {
      const { W, p, st } = await solo({ seed: s, grade: 2 }); W.$.creatureTimers = true; const base = W.mc.timerCount(), e = W.spawn(type, { x: 3.5, y: 64, z: 3.5 }), xp = st().xp;
      for (let t = 0; t < s * 23; t++) { chase(W, e, p, t); p.hp = 20; await W.run(1); }
      if (e.gone) continue; e.hp = 1; e.immuneUntil = -1; for (let i = 0; i < 80 && !e.dead && !e.gone; i++) { e.hp = Math.min(e.hp, 1); W.attack(p, e, 40); await W.run(12); }
      assert.ok(e.dead || e.gone, "cannot be killed"); await W.run(80); assert.equal(st().xp - xp, CURSES[type].xp, "XP"); assert.equal(st().journal[type], 1, "journal"); clean(W); await nothingLeft(W, base);
    }
  });
  test(`${key}: its victim dies, leaves or changes worlds, and its chunk unloads, in the middle of an attack`, async () => {
    for (const how of ["die", "leave", "dimension", "removed", "reloaded", "creative", "far away"]) for (let s = 1; s <= 4; s++) {
      const { W, p } = await solo({ seed: s * 7, grade: 3 }); W.$.creatureTimers = true; const other = await W.join("Nobara", { x: 30, y: 64, z: 30 }); const base = W.mc.timerCount(), e = W.spawn(type, { x: 3.5, y: 64, z: 3.5 }); e.maxHp = e.hp = 1e5;
      W.attack(p, e, 1); for (let t = 0; t < 40 + s * 37; t++) { chase(W, e, p, t); p.hp = 20; await W.run(1); }
      if (how === "die") W.die(p); if (how === "leave") W.leave(p); if (how === "dimension") W.changeDim(p, "nether"); if (how === "removed" && !e.gone) W.mc.gone(e); if (how === "reloaded" && !e.gone) W.reload(e); if (how === "creative") p.gameMode = "Creative"; if (how === "far away") p.loc = { x: 400.5, y: 64, z: 400.5 };
      await W.run(400); assert.ok(!p.mount || p.mount === e, "stuck on a seat"); clean(W); await nothingLeft(W, base); assert.equal(p.mount, undefined, "still held by something that is gone"); assert.ok(!other.gone); clean(W);
    }
  });
  test(`${key}: has a name, an egg and a full journal page`, () => {
    for (const k of [`entity.${type}.name`, `item.spawn_egg.entity.${type}.name`, `jjk.curse.${key}.hint`, `jjk.curse.${key}.what`, `jjk.curse.${key}.how`]) { assert.ok(lang[k]?.trim(), `${k} is missing`); assert.notEqual(lang[k].trim(), "...", `${k} is still a placeholder`); assert.ok(lang[k].length <= 330, `${k} is too long for a phone`); }
  });
}

shared("warning marks: on the floor, at most 40 live, and still there on Low", async () => {
  for (const level of ["high", "low"]) {
    const { W, st } = await solo(); st().settings.particles = level; st().settings.ambience = false; const g = gauge(W);
    W.fx_kit.warnRing(W.ov.$h, { x: .5, y: 65.4, z: 6 }, 3, 30); await W.run(2); assert.equal(g.ids.size, 3); assert.ok(W.$.particles.every((x) => Math.abs(x.loc.y - 64.06) < .03), "not on the floor"); await W.run(60); g.reset();
    W.fx_kit.warnLane(W.ov.$h, { x: .5, y: 64, z: 2 }, { x: 0, y: 0, z: 1 }, 14, 3, 30); await W.run(2); assert.ok(g.peak("Yuji") <= 40 && g.peak("Yuji") >= 16, `${level}: ${g.peak("Yuji")} live`); clean(W);
  }
});
shared("brain: attacks run their steps on time, break off, rest, and never repeat while there is a choice", async () => {
  const { W } = await solo(); const log = []; W.brain.think("minecraft:zombie", { every: 2, start: () => ({ n: 0 }), step(mind) { mind.data.n++; }, end: () => log.push("end") });
  const z = W.spawn("minecraft:zombie", { x: 5, y: 64, z: 5 }); const mind = W.brain.mindOf(z.$h); await W.run(10); const thoughts = mind.data.n; assert.ok(thoughts >= 4);
  const from = W.tick; W.brain.act(mind, { name: "slam", steps: { 0: () => log.push("tell"), "3-5": (t) => log.push(t), 8: () => log.push(`hit ${W.tick - from}`) }, length: 10, rest: 20, stop: (done) => log.push(done) });
  await W.run(12); assert.deepEqual(log, ["tell", 3, 4, 5, "hit 8", true]); assert.equal(mind.data.n, thoughts, "thought while attacking"); await W.run(10); assert.equal(mind.data.n, thoughts, "no rest"); await W.run(20); assert.ok(mind.data.n > thoughts);
  log.length = 0; W.brain.act(mind, { name: "slam", steps: { 5: () => log.push("never") }, length: 10, stop: (done) => log.push(done) }); await W.run(2); W.brain.breakOff(mind); await W.run(10); assert.deepEqual(log, [false]);
  for (let i = 0; i < 50; i++) { mind.last = "a"; assert.equal(W.brain.pick(mind, { a: 5, b: 1, c: 0 }), "b"); } assert.equal(W.brain.pick(mind, { a: 1, b: 0 }), "a"); assert.equal(W.brain.pick(mind, { a: 0 }), undefined);
  log.length = 0; W.brain.act(mind, { name: "x", steps: {}, length: 100, stop: (done) => log.push(done) }); W.mc.gone(z); await W.run(3); assert.deepEqual(log, [false, "end"]); clean(W);
});
shared("brain: seen means on the screen with nothing in between, gliding sets the speed, a wound drips and never adds up", async () => {
  const { W, p } = await solo(); const { isSeen, isWatched, glide, bleed } = W.brain; const at = { x: .5, y: 65, z: 8.5 }; W.look(p, 0, 0); await W.run(1);
  assert.ok(isSeen(p.$h, at)); assert.ok(!isSeen(p.$h, { x: .5, y: 65, z: -8 }), "behind"); for (const y of [64, 65, 66]) for (const x of [-1, 0, 1]) W.ov.blocks.set(`${x},${y},4`, "minecraft:stone"); assert.ok(!isSeen(p.$h, at), "through a wall"); assert.ok(isWatched(p.$h, at));
  const z = W.spawn("minecraft:zombie", { x: 5, y: 64, z: 5 }); z.vel = { x: .3, y: 0, z: -.2 }; glide(z.$h, { x: 0, y: 0, z: 1 }, .5); assert.ok(Math.abs(z.vel.x) < 1e-6 && Math.abs(z.vel.z - .5) < 1e-6);
  const base = W.mc.timerCount().intervals, drops = []; bleed(z.$h, { times: 3, every: 10 }, () => drops.push(W.tick)); await W.run(15); bleed(z.$h, { times: 3, every: 10 }, () => drops.push(W.tick)); await W.run(60); assert.equal(drops.length, 4, "one, then three"); assert.ok(W.mc.timerCount().intervals <= base);
  bleed(z.$h, { times: 9, every: 10 }, () => drops.push("late")); W.mc.gone(z); await W.run(30); assert.equal(drops.length, 4); assert.ok(W.mc.timerCount().intervals <= base); clean(W);
});


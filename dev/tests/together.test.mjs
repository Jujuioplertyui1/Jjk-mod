/**
 * Two kinds of curses after the same players at once, with every technique, the tools, dashes and answered questions in between.
 * Afterwards everybody is free, nothing of anybody remains, and no combination takes a healthy player down within one second.
 *   PAIR=lurker+mimic node --test dev/tests/together.test.mjs      only that pair, in any order
 */
import test from "node:test";
import { existsSync } from "node:fs";
import { assert, clean, solo, TECHNIQUE_OF } from "./helpers.mjs";
import { ROOT } from "./mock/packdata.mjs";
import { CURSES, TOOLS } from "../../JJK_BP/scripts/config.js";

const TYPES = Object.keys(CURSES).filter((t) => existsSync(`${ROOT}/JJK_BP/entities/${t.slice(4)}.json`));
const HANDS = Object.values(TOOLS).map((t) => t.item).filter((id) => id && existsSync(`${ROOT}/JJK_BP/items/${id.slice(4)}.json`));
const ITEM = (move) => (move === "purple" ? "jjk:hollow_purple" : `jjk:${move}`), KITS = ["limitless", "shrine", "boogie_woogie"].map((t) => Object.keys(TECHNIQUE_OF).filter((k) => TECHNIQUE_OF[k] === t).map(ITEM));
const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z), flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const ours = (W) => [...W.$.entities.values()].filter((e) => !e.gone && e.typeId.startsWith("jjk:"));

async function fight(a, b, seed) {
  const { W, p } = await solo({ seed, grade: 4 }), r = Math.random; const q = await W.join("Nobara", { x: 4.5, y: 64, z: 2.5 }); W.grade(q, 3); W.technique(p, Object.keys({ limitless: 0, shrine: 0, boogie_woogie: 0 })[seed % 3], 4); await W.run(5);
  W.$.timeOfDay = 18000; W.ov.light = W.ov.sky = 4; W.$.creatureTimers = true; const base = W.mc.timerCount(), hurt = [], who = [p, q];
  for (const x of who) x.formResponder = (f) => { const n = f.parts.filter((y) => y.type === "button").length; return n && r() < .8 ? { selection: Math.floor(r() * n), after: Math.floor(r() * 100) } : { canceled: true, cancelationReason: "UserClosed", after: Math.floor(r() * 200) }; };
  W.mc.world.afterEvents.entityHurt.subscribe((ev) => { if (ev.hurtEntity.typeId === "minecraft:player") hurt.push([W.tick, ev.hurtEntity.id, ev.damage]); });
  const foes = [a, b].map((t, i) => { const e = W.spawn(t, { x: i ? -6.5 : 7.5, y: 64, z: 6.5 }); e.maxHp = 600; e.hp = Math.min(e.hp, 600); return e; });
  for (let t = 0; t < 1500; t++) {
    for (const [i, e] of foes.entries()) {
      if (e.gone || e.dead) continue; const v = who[(i + Math.floor(t / 500)) % 2]; if (v.gone || v.dim !== e.dim) continue; const d = dist(e.loc, v.loc), want = (t + i * 170) % 420 < 270 ? 1.8 : 8;
      if (Math.abs(d - want) > .5) for (const k of ["x", "z"]) e.loc[k] += Math.sign(d - want) * (v.loc[k] - e.loc[k]) / (d || 1) * .15;
      if (t % 420 === 300) e.hp = Math.max(1, e.hp - Math.ceil(e.def.components["minecraft:health"].max * .22));
    }
    for (const x of who) {
      if (x.dead) { if (r() < .05) W.respawn(x); continue; } if (t % 20 === 0) x.hp = 20; if (r() < .02) W.look(x, r() * 360 - 180);
      const near = foes.filter((e) => !e.gone && !e.dead && flat(e.loc, x.loc) < 3.5)[0]; if (near && r() < .06) W.attack(x, near, 1);
      if (r() < .02) W.use(x, x === p ? KITS[seed % 3][Math.floor(r() * 4)] : HANDS[Math.floor(r() * HANDS.length)] ?? "jjk:handbook", { sneak: r() < .2 }); if (r() < .01) { x.isSneaking = true; W.press(x, "Jump"); x.isSneaking = false; } if (near && r() < .004) W.tap(x, near);
      if (t % 4 === 0) { x.loc.x += (r() - .5) * .4; x.loc.z += (r() - .5) * .4; }
    }
    await W.run(1);
  }
  await W.run(60); /* its cooldown */ p.isSneaking = false; /* sneaking, it would widen */ if (W.st(p).infinity) W.use(p, "jjk:infinity"); await W.run(2); assert.ok(!W.st(p).infinity, "Infinity stays on"); for (const e of ours(W)) if (e.fam.has("curse")) W.mc.gone(e); await W.run(900);
  clean(W); assert.equal(W.$.blockEdits.length, 0, "blocks were changed"); assert.deepEqual(ours(W).map((e) => e.typeId), [], "left behind"); const end = W.mc.timerCount();
  assert.ok(end.intervals <= base.intervals && end.once <= base.once + 2, `timers ${JSON.stringify(base)} -> ${JSON.stringify(end)}`);
  for (const x of who) { assert.equal(x.mount, undefined, `${x.name} still sits in something`); assert.ok(!x.formOpen, `${x.name} still has a question open`); }
  let burst = 0; for (const [t, id] of hurt) burst = Math.max(burst, hurt.filter((h) => h[1] === id && h[0] >= t && h[0] < t + 20).reduce((s, h) => s + h[2], 0)); return burst;
}

const out = [], WANTED = process.env.PAIR?.split("+").sort().join("+");
for (const [i, a] of TYPES.entries()) for (const b of TYPES.slice(i)) {
  const name = `${a.slice(4)}+${b.slice(4)}`; if (WANTED && WANTED !== name.split("+").sort().join("+")) continue;
  test(`${name} at once`, async () => { let worst = 0; for (let s = 1; s <= 3; s++) worst = Math.max(worst, await fight(a, b, s)); out.push(`${name} ${Math.round(worst * 10) / 10}`); assert.ok(worst < 20, `${worst} damage within one second`); });
}
test("together: the most damage within one second", () => { assert.ok(out.length, `no pair ${process.env.PAIR}`); process.stdout.write(`# together, damage within 20 ticks while standing still: ${out.join(", ")}\n`); });

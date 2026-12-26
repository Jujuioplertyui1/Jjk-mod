// The MAX gauge: how it fills, what it does to the next move, and when it says no.
import { test } from "node:test";
import { assert, clean, countItem, dealtTo, dummy, near, solo, toastSeen } from "./helpers.mjs";

const MAX = "jjk:maximum";
async function ready(technique = "shrine", grade = 1) { const { W, p, st } = await solo({ grade }); W.technique(p, technique, grade); await W.run(10); return { W, p, st, M: W.config.MAXIMUM }; }

test("maximum: a fight fills it, from both sides, and no single blow fills it all", async () => {
  const { W, p, st, M } = await ready(), foe = dummy(W, 2); W.combat.techniqueDamage(p.$h, foe.$h, 4); await W.run(2); const [hit] = dealtTo(W, foe); assert.ok(near(st().maximum, hit.dealt * M.dealt, 0.05), `${st().maximum}`);
  const before = st().maximum; W.mc.hurt(p, 5, { cause: "entityAttack", damagingEntity: foe.$h }); W.mc.flush(); await W.run(2); assert.ok(near(st().maximum - before, 5 * M.taken, 0.05), `${st().maximum - before}`); W.combat.techniqueDamage(p.$h, foe.$h, 500); await W.run(2); assert.ok(st().maximum <= before + 5 * M.taken + M.most + 0.05); clean(W);
});

test("maximum: nothing to fill it, nothing to fire it below Grade 3", async () => {
  const { W, p, st } = await ready("shrine", 0), foe = dummy(W, 2); W.combat.techniqueDamage(p.$h, foe.$h, 8); await W.run(2); assert.equal(st().maximum, 0); assert.equal(countItem(p, MAX), 0); W.grade(p, 1); W.abilities.giveKit(p.$h); await W.run(2); assert.equal(countItem(p, MAX), 1);
});

test("maximum: full is said once, and it is still full tomorrow", async () => {
  const { W, p, st } = await ready(); st().maximum = 95; dummy(W, 2); W.maximum.chargeMaximum(p.$h, 9); await W.run(2); assert.equal(st().maximum, 100); assert.ok(toastSeen(W, p, "maximum_full")); W.resetLogs(); W.maximum.chargeMaximum(p.$h, 9); await W.run(60); W.leave(p); await W.run(2); const q = await W.join("Yuji"); await W.run(5); assert.equal(W.st(q).maximum, 100); clean(W);
});

test("maximum: the armed move hits harder, once, and empties the gauge", async () => {
  const { W, p, st, M } = await ready(), foe = dummy(W, 3), hit = async () => { const t = W.tick; W.use(p, "jjk:dismantle"); await W.run(12); return dealtTo(W, foe, t).reduce((n, d) => n + d.dealt, 0); };
  const plain = await hit(); await W.run(60); st().maximum = 100; W.use(p, MAX); await W.run(3); assert.ok(st().armed && toastSeen(W, p, "maximum_armed")); const big = await hit(); assert.ok(near(big / plain, M.damage, 0.02), `${big} instead of ${plain}`); assert.ok(!st().armed && st().maximum < 100); await W.run(100); assert.ok(near(await hit(), plain, 0.02), "only the one"); clean(W);
});

test("maximum: a second press takes it back, an empty gauge refuses", async () => {
  const { W, p, st } = await ready(); st().maximum = 60; W.use(p, MAX); await W.run(3); assert.ok(!st().armed && toastSeen(W, p, "maximum_empty")); st().maximum = 100; await W.run(12); W.use(p, MAX); await W.run(12); assert.ok(st().armed); W.use(p, MAX); await W.run(3); assert.ok(!st().armed); assert.equal(st().maximum, 100, "nothing is lost"); clean(W);
});

test("maximum: it does not fill itself up again", async () => {
  const { W, p, st, M } = await ready(), foe = dummy(W, 3); st().maximum = 100; W.use(p, MAX); await W.run(3); W.use(p, "jjk:dismantle"); await W.run(30); assert.ok(dealtTo(W, foe).length); assert.equal(st().maximum, 0); await W.run(M.restTicks); W.use(p, "jjk:dismantle"); await W.run(12); assert.ok(st().maximum > 0, "the next one does"); clean(W);
});

test("maximum: a move that is refused leaves it armed", async () => {
  const { W, p, st } = await ready("shrine", 1); st().maximum = 100; W.use(p, MAX); await W.run(3); W.use(p, "jjk:cleave"); await W.run(3); assert.ok(toastSeen(W, p, "no_target")); assert.ok(st().armed); assert.equal(st().maximum, 100);
});

test("maximum: always there in Creative, gone with another technique, silent while burnt out", async () => {
  const { W, p, st } = await ready(); p.gameMode = "Creative"; await W.run(12); W.use(p, MAX); await W.run(3); assert.ok(st().armed); await W.run(120); W.abilities.changeTechnique(p.$h, "limitless"); assert.ok(!st().armed); await W.run(60); st().burnoutUntil = W.tick + 60; W.use(p, MAX); await W.run(3); assert.ok(!st().armed && toastSeen(W, p, "burnout")); W.use(p, "jjk:blue"); await W.run(3); assert.ok(toastSeen(W, p, "burnout_left")); assert.ok(!(st().cooldowns.blue > W.tick)); await W.run(60); W.use(p, "jjk:blue"); await W.run(3); assert.ok(st().cooldowns.blue > W.tick); clean(W);
});

import test from "node:test";
import { solo, dummy, assert, near, clean, dealtTo, toastSeen, jjkParticles, boot } from "./helpers.mjs";

const BASE = 2;
/** Two contacts `gap` ticks apart; returns the damage of the second. */
async function twoHits(gap, o = {}) {
  const s = await solo(o); const { W, p } = s; const a = dummy(W, 2), b = o.swap ? dummy(W, 2, 1.5) : a;
  if (o.before) await o.before(s, a);
  W.attack(p, a, BASE); await W.run(gap); const ce = s.st().ce, t = W.tick; W.attack(p, b, BASE); const d = dealtTo(W, b, t)[0]; await W.run(1);
  return { ...s, a, b, ce, full: d?.full ?? 0, t };
}
/** Puts the player in the zone through a real Black Flash. */
const enterZone = async ({ W, p }, a) => { W.attack(p, a, BASE); await W.run(11); W.attack(p, a, BASE); await W.run(20); };

for (const order of [false, true]) test(`Black Flash: only a gap of 10-12 ticks triggers (hit event ${order ? "before" : "after"} hurt event)`, async () => {
  for (let g = 1; g <= 30; g++) {
    const r = await twoHits(g, { assume: { hitEventFirst: order } }); const want = g >= 10 && g <= 12;
    assert.equal(r.st().blackFlashes, want ? 1 : 0, `gap ${g}`); if (g >= 10) assert.ok(near(r.full, want ? BASE * 2.5 : BASE), `gap ${g} dealt ${r.full}`); clean(r.W);
  }
});
test("Black Flash: 9-13 ticks inside the zone, on a target without i-frames left", async () => {
  for (let g = 7; g <= 16; g++) {
    const r = await twoHits(g, { swap: true, before: enterZone }); const want = g >= 9 && g <= 13;
    assert.equal(r.st().blackFlashes, want ? 2 : 1, `zone gap ${g}`); clean(r.W);
  }
});
for (const imm of [false, true]) test(`Black Flash: spam never triggers it, any interval 1-9, 3000 ticks each (hurt event during i-frames: ${imm})`, async () => {
  for (let g = 1; g <= 9; g++) {
    const { W, p, st } = await solo({ assume: { hurtBeforeInImmunity: imm } }); const a = dummy(W); W.$.record = false;
    for (let t = 0; t < 3000; t += g) { W.attack(p, a, BASE); await W.run(g); st().ce = 100; }
    assert.equal(st().blackFlashes, 0, `interval ${g}`); clean(W);
  }
});
test("Black Flash: spam with jittered weapons never triggers it (damage 1-9, gaps 1-9)", async () => {
  const { W, p, st } = await solo(); const a = dummy(W); W.$.record = false;
  for (let i = 0; i < 3000; i++) { W.attack(p, a, 1 + Math.floor(Math.random() * 9)); await W.run(1 + Math.floor(Math.random() * 9)); st().ce = 100; }
  assert.equal(st().blackFlashes, 0);
});
test("Black Flash: a contact swallowed by i-frames still resets the rhythm", async () => {
  const { W, p, st } = await solo(); const a = dummy(W); W.attack(p, a, 2); await W.run(6); W.attack(p, a, 2); await W.run(5); W.attack(p, a, 2); await W.run(1); assert.equal(st().blackFlashes, 0);
});
test("Black Flash: misses between two hits count as spam, a block being placed does not", async () => {
  for (const [src, want] of [["Attack", 0], ["Build", 1]]) { const { W, p, st } = await solo(); const a = dummy(W); W.attack(p, a, 2); await W.run(5); W.mc.swing(p, src); W.mc.flush(); await W.run(6); W.attack(p, a, 2); await W.run(1); assert.equal(st().blackFlashes, want, src); clean(W); }
});
test("Black Flash: costs 5 CE and needs it", async () => {
  const r = await twoHits(11); assert.ok(r.ce - r.st().ce >= 5 - 2.01 && r.ce - r.st().ce <= 5.01, `spent ${r.ce - r.st().ce}`);
  const s = await solo(); const a = dummy(s.W); s.W.attack(s.p, a, BASE); await s.W.run(11); s.st().ce = 4.9; const t = s.W.tick; s.W.attack(s.p, a, BASE); await s.W.run(1);
  assert.equal(s.st().blackFlashes, 0); assert.ok(near(dealtTo(s.W, a, t)[0].full, BASE)); assert.ok(s.st().ce >= 4.9);
});
test("Black Flash: rhythm is per attacker and the target may change", async () => {
  const r = await twoHits(11, { swap: true }); assert.equal(r.st().blackFlashes, 1);
  const { W, p, st } = await solo(); const q = await W.join("Nobara", { x: 1, y: 64, z: .5 }); const a = dummy(W); await W.run(20);
  W.attack(p, a, 2); await W.run(11); W.attack(q, a, 2); await W.run(1); assert.equal(st().blackFlashes + W.st(q).blackFlashes, 0);
});
test("Black Flash: chain counts up, resets after the pause, best is kept, feedback plays", async () => {
  const { W, p, st } = await solo(); const a = dummy(W); W.attack(p, a, 2);
  for (let i = 1; i <= 3; i++) { await W.run(11); const t = W.tick; W.attack(p, a, 2); await W.run(1); assert.equal(st().chain, i); await W.run(5); assert.ok(toastSeen(W, p, "black_flash", t), "toast"); assert.ok(jjkParticles(W, t).length, "particles"); assert.ok(W.since("sounds", t).length, "sound"); W.$.tick -= 6; }
  assert.equal(st().bestChain, 3); await W.run(130); W.attack(p, a, 2); await W.run(11); W.attack(p, a, 2); await W.run(1); assert.equal(st().chain, 1); assert.equal(st().bestChain, 3); assert.equal(st().blackFlashes, 4); clean(W);
});
test("zone: +15% while it lasts, gone after 400 ticks", async () => {
  const s = await solo(); const { W, p, st } = s; const a = dummy(W); await enterZone(s, a); let t = W.tick; W.attack(p, a, 2); assert.ok(near(dealtTo(W, a, t)[0].full, 2.3), "zone bonus");
  await W.run(350); assert.ok(W.state.inZone(st(), W.tick)); await W.run(60); assert.ok(!W.state.inZone(st(), W.tick)); t = W.tick; W.attack(p, a, 2); assert.ok(near(dealtTo(W, a, t)[0].full, 2));
  await W.run(13); W.attack(p, a, 2); await W.run(1); assert.equal(st().blackFlashes, 1, "13 ticks only counts in the zone"); clean(W);
});
test("damage: grade output on melee and techniques", async () => {
  for (const [i, out] of [1, 1.15, 1.3, 1.5, 1.75].entries()) {
    const { W, p } = await solo({ grade: i }); const a = dummy(W), b = dummy(W, 3); const t = W.tick; W.attack(p, a, 4); assert.ok(near(dealtTo(W, a, t)[0].full, 4 * out), `melee grade ${i}`);
    W.combat.techniqueDamage(p.$h, b.$h, 10); await W.run(1); const d = dealtTo(W, b, t); assert.equal(d.length, 1); assert.ok(near(d[0].full, 10 * out), `technique grade ${i}: ${d[0].full}`); clean(W);
  }
});
test("damage: PvP is halved and capped at 16, melee, Black Flash and technique alike", async () => {
  const { W, p, st } = await solo({ grade: 4 }); const v = await W.join("Megumi", { x: .5, y: 64, z: 2.5 }); v.maxHp = v.hp = 1e5; await W.run(30);
  const one = (f) => { const t = W.tick; f(); return dealtTo(W, v, t)[0]?.full; };
  assert.ok(near(one(() => W.attack(p, v, 4)), 3.5)); await W.run(20); assert.ok(near(one(() => W.attack(p, v, 100)), 16)); await W.run(20);
  assert.ok(near(one(() => W.combat.techniqueDamage(p.$h, v.$h, 10)), 8.75)); await W.run(20); assert.ok(near(one(() => W.combat.techniqueDamage(p.$h, v.$h, 90)), 16)); await W.run(20);
  one(() => W.attack(p, v, 2)); await W.run(11); assert.ok(near(one(() => W.attack(p, v, 2)), 2 * 1.75 * 2.5 * .5)); await W.run(1); assert.equal(st().blackFlashes, 1); clean(W);
});
test("damage: techniques never count as a melee contact, mobs and arrows are not scaled", async () => {
  const { W, p, st } = await solo({ grade: 4 }); const a = dummy(W), b = dummy(W, 3); W.attack(p, a, 2); await W.run(11); W.combat.techniqueDamage(p.$h, b.$h, 10); await W.run(5); assert.equal(st().blackFlashes, 0);
  const z = W.spawn("minecraft:zombie", { x: 1, y: 64, z: 1 }); await W.run(20); const t = W.tick; W.attack(z, p, 3); assert.ok(near(dealtTo(W, p, t)[0].full, 3)); W.mc.hurt(b, 6, { cause: "projectile", damagingEntity: p.$h }); assert.ok(near(dealtTo(W, b, t)[0].full, 6)); clean(W);
});
test("exorcism: melee and technique kills pay XP and count, lava does not", async () => {
  const { W, p, st } = await solo(); const spawn = (z) => W.spawn("jjk:flyhead", { x: .5, y: 65, z }); assert.equal(spawn(3).maxHp, 6);
  const f = spawn(2.5); let t = W.tick; W.attack(p, f, 50); await W.run(8); assert.equal(st().xp, 5); assert.equal(st().kills, 1); assert.ok(toastSeen(W, p, "exorcised", t)); assert.ok(jjkParticles(W, t).length);
  W.combat.techniqueDamage(p.$h, spawn(4).$h, 50); await W.run(8); assert.equal(st().xp, 10); W.mc.hurt(spawn(5), 50, { cause: "lava" }); W.mc.flush(); await W.run(8); assert.equal(st().xp, 10);
  W.attack(p, W.spawn("minecraft:zombie", { x: .5, y: 64, z: 2 }), 50); await W.run(30); assert.equal(st().xp, 10); clean(W);
});
test("exorcism: twenty flyheads make a Grade 3 with Red in the bag", async () => {
  const { W, p, st } = await solo(); for (let i = 0; i < 20; i++) { W.attack(p, W.spawn("jjk:flyhead", { x: .5, y: 65, z: 2.5 }), 50); await W.run(20); }
  await W.run(10); assert.equal(st().xp, 100); assert.equal(st().gradeIndex, 1); assert.ok(p.inv.slots.some((s) => s?.typeId === "jjk:red")); assert.ok(toastSeen(W, p, "grade_up")); clean(W);
});
test("exorcism: the killer leaving in the same tick is harmless", async () => { const { W, p } = await solo(); W.mc.hitContact(p, W.spawn("jjk:flyhead", { x: .5, y: 65, z: 2 }), 50); W.mc.leave(p); W.mc.flush(); await W.run(40); clean(W); });
test("targets: not self, not dead, not items; near query is bounded", async () => {
  const { W, p } = await solo(); const c = W.combat; const a = dummy(W, 3), far = dummy(W, 20), it = W.mc.raw(W.ov.spawnItem(new W.mc.ItemStack("minecraft:dirt"), { x: .5, y: 64, z: 2 }));
  assert.equal(!!c.isValidTarget(p.$h, p.$h), false); assert.equal(!!c.isValidTarget(p.$h, it.$h), false); assert.equal(!!c.isValidTarget(p.$h, a.$h), true); const l = c.targetsNear(p.$h, { x: .5, y: 64, z: 2 }, 5); assert.ok(l.includes(a.$h) && !l.includes(far.$h) && !l.includes(it.$h) && !l.includes(p.$h));
  c.push(a.$h, { x: 0, z: 1 }, .3); assert.ok(a.vel.z > 0); assert.doesNotThrow(() => c.push(it.$h, { x: 0, z: 1 }, .3)); W.mc.gone(a); assert.equal(!!c.isValidTarget(p.$h, a.$h), false); assert.doesNotThrow(() => c.push(a.$h, { x: 0, z: 1 }, .3));
});

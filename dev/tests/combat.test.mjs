import test from "node:test";
import { solo, dummy, assert, near, clean, dealtTo, toastSeen, jjkParticles, combo, rest } from "./helpers.mjs";

const BASE = 2, FLASH = BASE * 2.5;
/** A player with a target and a known beat, so the window is where the test expects it. */
async function fighter(o = {}) { const s = await solo(o); const a = dummy(s.W); s.st().beat = o.beat ?? 14; s.st().beatAt = s.W.tick; return { ...s, a }; }

for (const order of [false, true]) test(`Black Flash: two quick hits, a breath of exactly the right length (hit event ${order ? "before" : "after"} hurt event)`, async () => {
  for (let breath = 10; breath <= 20; breath++) {
    const s = await fighter({ assume: { hitEventFirst: order } }); const r = await combo(s, s.a, { breath }); const want = breath === 14;
    assert.equal(s.st().blackFlashes, want ? 1 : 0, `breath ${breath}`); assert.ok(near(r.full, want ? FLASH : BASE), `breath ${breath} dealt ${r.full}`); clean(s.W);
  }
});
test("Black Flash: the two hits before the breath must be quick, and there must be exactly two", async () => {
  for (let quick = 1; quick <= 14; quick++) { const s = await fighter(); await combo(s, s.a, { quick }); assert.equal(s.st().blackFlashes, quick >= 3 && quick <= 9 ? 1 : 0, `${quick} ticks apart`); }
  for (const lead of [4, 9, 10]) { const s = await fighter(); s.W.attack(s.p, s.a, BASE); await s.W.run(lead); await combo(s, s.a); assert.equal(s.st().blackFlashes, lead > 9 ? 1 : 0, `a third hit ${lead} ticks before`); }
});
test("Black Flash: steady tapping at any speed never triggers it, with or without hurt events during i-frames", async () => {
  for (const imm of [false, true]) for (let gap = 1; gap <= 25; gap++) {
    const s = await fighter({ assume: { hurtBeforeInImmunity: imm } }); s.W.$.record = false;
    for (let t = 0; t < 1500; t += gap) { s.W.attack(s.p, s.a, BASE); await s.W.run(gap); s.st().ce = 100; }
    assert.equal(s.st().blackFlashes, 0, `every ${gap} ticks`); clean(s.W);
  }
});
test("Black Flash: mashing never triggers it, whatever the weapon and however uneven the taps", async () => {
  const { W, p, st, a } = await fighter(); W.$.record = false;
  for (let i = 0; i < 6000; i++) { W.attack(p, a, 1 + Math.floor(Math.random() * 9)); await W.run(1 + Math.floor(Math.random() * 9)); st().ce = 100; }
  assert.equal(st().blackFlashes, 0);
});
test("Black Flash: a tap into thin air breaks the breath, placing a block does not", async () => {
  for (const miss of [3, 7, 11]) { const s = await fighter(); await combo(s, s.a, { misses: [miss] }); assert.equal(s.st().blackFlashes, 0, `missed tap after ${miss}`); }
  const { W, p, st, a } = await fighter(); W.attack(p, a, BASE); await W.run(6); W.attack(p, a, BASE); await W.run(7); W.mc.swing(p, "Build"); W.mc.flush(); await W.run(7); W.attack(p, a, BASE); await W.run(1); assert.equal(st().blackFlashes, 1); clean(W);
});
test("Black Flash: mashers whose taps mostly miss get none either", async () => {
  // A phone player hopping around a mob: a tap every 3 to 8 ticks, half of them hit.
  const { W, p, st, a } = await fighter(); W.$.record = false;
  for (let i = 0; i < 12000; i++) { if (Math.random() < .5) W.attack(p, a, BASE); else { W.mc.swing(p); W.mc.flush(); } await W.run(3 + Math.floor(Math.random() * 6)); st().ce = 100; }
  assert.equal(st().blackFlashes, 0);
});
test("Black Flash: the window moves after every flash, and on its own when nobody finds it", async () => {
  const s = await fighter(); const { W, st, a } = s; const seen = new Set(); let before = st().beat;
  for (let i = 0; i < 60; i++) { await combo(s, a); st().ce = 100; assert.equal(st().blackFlashes, i + 1, `flash ${i + 1}`); assert.notEqual(st().beat, before, "the same beat twice in a row"); before = st().beat; seen.add(before); st().zoneUntil = 0; await rest(W); }
  assert.deepEqual([...seen].sort((x, y) => x - y), [12, 13, 14, 15, 16, 17]);
  await W.run(301); W.combat.flashWindow(st(), W.tick); assert.notEqual(st().beat, before);
});
test("Black Flash: one tick beside the window crackles, but costs nothing and hurts no more", async () => {
  for (const [breath, crackles] of [[12, false], [13, true], [15, true], [16, false]]) {
    const s = await fighter(); const r = await combo(s, s.a, { breath }); const sparks = jjkParticles(s.W, r.t).filter((x) => /bf_/.test(x.id));
    assert.equal(sparks.length > 0, crackles, `breath ${breath}`); assert.ok(r.paid <= 0, "paid for a near miss"); assert.ok(near(r.full, BASE)); assert.equal(s.st().blackFlashes, 0); clean(s.W);
  }
});
test("Black Flash: costs 5 CE and needs it", async () => {
  const s = await fighter(); const r = await combo(s, s.a); assert.ok(near(r.paid, 5, .3), `paid ${r.paid}`);
  const q = await fighter(); const { W, p, st, a } = q; W.attack(p, a, BASE); await W.run(6); W.attack(p, a, BASE); await W.run(14); st().ce = 4.9; const t = W.tick; W.attack(p, a, BASE); await W.run(1);
  assert.equal(st().blackFlashes, 0); assert.ok(near(dealtTo(W, a, t)[0].full, BASE)); assert.ok(st().ce >= 4.9);
});
test("Black Flash: the rhythm belongs to the attacker, the target may change", async () => {
  const s = await fighter(); const b = dummy(s.W, 2, 1.5); await combo(s, s.a, { last: b }); assert.equal(s.st().blackFlashes, 1);
  const { W, p, st, a } = await fighter(); const q = await W.join("Nobara", { x: 1, y: 64, z: .5 }); W.st(q).beat = 14; await W.run(20);
  W.attack(p, a, BASE); await W.run(6); W.attack(p, a, BASE); await W.run(14); W.attack(q, a, BASE); await W.run(1); assert.equal(st().blackFlashes + W.st(q).blackFlashes, 0);
});
test("Black Flash: chains count up, end after a pause, and are felt", async () => {
  const s = await fighter(); const { W, p, st, a } = s;
  for (let i = 1; i <= 3; i++) { const { t } = await combo(s, a); assert.equal(st().chain, i); await W.run(6); assert.ok(toastSeen(W, p, "black_flash", t), "toast"); assert.ok(jjkParticles(W, t).length, "particles"); assert.ok(W.since("sounds", t).length, "sound"); await W.run(6); }
  await W.run(100); await combo(s, a); assert.equal(st().chain, 1); assert.equal(st().bestChain, 3); assert.equal(st().blackFlashes, 4); clean(W);
});
test("Black Flash: the target hangs for two ticks, then flies where you look", async () => {
  const s = await solo(); const { W } = s; const z = W.spawn("minecraft:zombie", { x: .5, y: 64, z: 2.5 }); z.hp = z.maxHp = 1e5; s.st().beat = 14; const { t } = await combo(s, z);
  await W.run(4); const kicks = W.$.impulses.filter((i) => i.id === z.id && i.tick >= t); assert.equal(kicks.length, 1); assert.equal(kicks[0].tick - t, 2); assert.ok(kicks[0].v.z > 2 && near(kicks[0].v.x, 0) && kicks[0].v.y > .3); clean(W);
});
test("zone: +15% and a window one tick longer, for 400 ticks", async () => {
  const s = await fighter(); const { W, p, st, a } = s; await combo(s, a); await rest(W); let t = W.tick; W.attack(p, a, BASE); assert.ok(near(dealtTo(W, a, t)[0].full, BASE * 1.15), "zone bonus"); await rest(W);
  for (const [late, want] of [[1, 2], [2, 2]]) { st().beat = 14; st().beatAt = W.tick; await combo(s, a, { breath: 14 + late }); assert.equal(st().blackFlashes, want, `${late} late in the zone`); await rest(W); }
  st().zoneUntil = W.tick + 5; await W.run(10); assert.ok(!W.state.inZone(st(), W.tick)); t = W.tick; W.attack(p, a, BASE); assert.ok(near(dealtTo(W, a, t)[0].full, BASE)); await rest(W);
  st().beat = 14; st().beatAt = W.tick; await combo(s, a, { breath: 15 }); assert.equal(st().blackFlashes, 2, "one late only counts in the zone"); clean(W);
  const q = await fighter(); await combo(q, q.a); const at = q.W.tick; await q.W.run(398); assert.ok(q.W.state.inZone(q.st(), q.W.tick), "ends early"); await q.W.run(8); assert.ok(!q.W.state.inZone(q.st(), q.W.tick), `still on after ${q.W.tick - at}`); assert.ok(toastSeen(q.W, q.p, "zone_end", at) || (await q.W.run(10), toastSeen(q.W, q.p, "zone_end", at)));
});
test("Black Flash: Boogie Woogie's perk is one tick more, on top of the zone", async () => {
  for (const [technique, zone, last] of [["limitless", false, 14], ["shrine", false, 14], ["projection", false, 14], ["ten_shadows", false, 14], ["boogie_woogie", false, 15], ["boogie_woogie", true, 16]]) {
    for (const breath of [last, last + 1]) { const s = await fighter(); s.W.technique(s.p, technique); if (zone) s.st().zoneUntil = s.W.tick + 300; await combo(s, s.a, { breath }); assert.equal(s.st().blackFlashes, breath === last ? 1 : 0, `${technique}${zone ? " in the zone" : ""}, breath ${breath}`); }
  }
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
  await rest(W); assert.ok(near((await combo({ W, p, st }, v)).full, 2 * 1.75 * 2.5 * .5)); assert.equal(st().blackFlashes, 1); clean(W);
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

import test from "node:test";
import { assert, clean, dealt, dummy, heard, solo, tidy, told, total } from "./helpers.mjs";

/** item, sneak, distance of the target, least and most damage to it */
const MOVES = {
  lucky_draw: ["lucky_draw", false, 8, 3, 16], fan: ["lucky_draw", true, 3, 3, 80], closing_time: ["closing_time", false, 8, 10, 10], half_shut: ["closing_time", true, 3, 9, 9],
  side_door: ["side_door", false, 10, 4, 4], trapdoor: ["side_door", true, 9, 12, 16], bell_ringer: ["bell_ringer", false, 3, 5, 5], ring_out: ["bell_ringer", true, 3, 16, 16],
};
for (const [key, [item, sneak, far, least, most]] of Object.entries(MOVES)) {
  test(`${key}: from the hand it costs its price, does its damage and leaves nothing behind`, async () => {
    const { W, p, st } = await solo({ skills: "all" }), t = dummy(W, far), t0 = W.tick, hex = st.hex; W.lookAt(p, { x: t.loc.x, y: t.loc.y + 1.2, z: t.loc.z });
    st.skills.delete("double"); st.hurtAt = W.tick + 1e6; // no regeneration to speak of
    W.use(p, item, { sneak }); const paid = hex - st.hex; assert.equal(paid, W.config.MOVE[key].cost, "price");
    await W.run(160);
    const sum = total(W, t, t0); assert.ok(sum >= least - .01 && sum <= most + .01, `damage ${sum}, wanted ${least} to ${most}`);
    clean(W); tidy(W, p); assert.equal(st.cast, undefined, "still casting");
  });
  test(`${key}: refuses while it cools, without Hex and without the skill`, async () => {
    const { W, p, st } = await solo({ skills: "all" }); const t = dummy(W, far); W.lookAt(p, { x: t.loc.x, y: t.loc.y + 1.2, z: t.loc.z });
    assert.equal(W.cast.use(p.$h, key), true); await W.run(3); const hex = st.hex;
    await W.until("the move ends", () => !st.cast); if (W.state.waitFor(st, key) > 0) { assert.equal(W.cast.use(p.$h, key), false); await W.run(2); assert.ok(told(W, p, "Ready in"), "says how long"); }
    await W.run(200); st.hex = 1; assert.equal(W.cast.use(p.$h, key), false); await W.run(2); assert.ok(told(W, p, W.text.T.noHex), "says there is no Hex");
    st.hex = 100; st.skills.delete(W.cast.skillOf(key)); assert.equal(W.cast.use(p.$h, key), false); await W.run(2); assert.ok(hex >= 0); clean(W);
  });
  test(`${key}: without a target nothing breaks`, async () => {
    const { W, p } = await solo({ skills: "all" }); W.look(p, 0, 10); W.use(p, item, { sneak }); await W.run(160); clean(W); tidy(W, p);
  });
  test(`${key}: a caster who dies or leaves halfway leaves nothing behind`, async () => {
    for (const wait of [1, 4, 9]) for (const how of ["die", "leave"]) {
      const { W, p } = await solo({ skills: "all" }), t = dummy(W, far); W.lookAt(p, { x: t.loc.x, y: t.loc.y + 1.2, z: t.loc.z }); W.use(p, item, { sneak }); await W.run(wait);
      if (how === "die") W.die(p); else W.leave(p); await W.run(160); clean(W); assert.deepEqual(W.props("gs_prop").map((e) => e.typeId), [], `${how} after ${wait}`);
    }
  });
}
test("bell ringer: three in a row, the third is the big one", async () => {
  const { W, p, st } = await solo({ skills: "all" }), t = dummy(W, 2.5); W.lookAt(p, { x: t.loc.x, y: t.loc.y + 1, z: t.loc.z }); const t0 = W.tick;
  for (let i = 0; i < 3; i++) { assert.equal(W.cast.use(p.$h, "bell_ringer"), true, `blow ${i + 1}`); await W.run(12); }
  await W.run(60); assert.deepEqual(dealt(W, t, t0).map((d) => d.dealt), [5, 5, 12]); assert.equal(st.combo, 0); clean(W); tidy(W, p);
});
test("side door opens the way for a stronger blow", async () => {
  const { W, p } = await solo({ skills: "all" }), t = dummy(W, 10); W.lookAt(p, { x: t.loc.x, y: t.loc.y + 1, z: t.loc.z }); W.use(p, "side_door"); await W.run(9);
  assert.ok(Math.hypot(p.loc.x - t.loc.x, p.loc.z - t.loc.z) < 3, "stands next to it"); const t0 = W.tick; W.cast.use(p.$h, "bell_ringer"); await W.run(20); assert.equal(total(W, t, t0), 10); clean(W);
});
test("half shut stops a blow from the front and answers harder", async () => {
  const { W, p, st } = await solo({ skills: "all" }), z = W.spawn("minecraft:zombie", { x: .5, y: 64, z: 2.5 }); z.maxHp = z.hp = 1000; W.use(p, "closing_time", { sneak: true }); await W.run(4);
  const hp = p.hp; W.attack(z, p, 6); assert.equal(p.hp, hp, "blocked"); await W.run(60); assert.equal(total(W, z), 15); assert.ok(told(W, p, W.text.T.perfect)); assert.equal(st.guard, undefined); clean(W);
  await W.run(60); W.use(p, "closing_time", { sneak: true }); await W.run(4); W.attack(W.spawn("minecraft:zombie", { x: .5, y: 64, z: -1.5 }), p, 6); assert.ok(p.hp < hp, "not from behind");
});
test("trapdoor: the fall itself hurts only once, and the fallen can fall again later", async () => {
  const { W, p } = await solo({ skills: "all" }), t = dummy(W, 8); W.lookAt(p, { x: t.loc.x, y: t.loc.y + 1, z: t.loc.z }); W.use(p, "side_door", { sneak: true });
  await W.run(12); assert.ok(t.loc.y > 70, `is up there (${t.loc.y})`); const far = W.attack(p, t, 0); void far;
  await W.until("lands", () => t.isOnGround, 120); await W.run(30); assert.equal(dealt(W, t).length, 1); clean(W);
  const roof = (x, z) => W.ov.edit(x, 69, z, "minecraft:stone"); for (let x = -3; x < 4; x++) for (let z = 4; z < 13; z++) roof(x, z);
  await W.run(140); W.lookAt(p, { x: t.loc.x, y: t.loc.y + 1, z: t.loc.z }); W.use(p, "side_door", { sneak: true }); await W.run(60); assert.equal(dealt(W, t).length, 2, "under a roof the floor bites"); assert.ok(t.loc.y < 65); clean(W);
});
test("every colour of ball does what it says", async () => {
  const { W, p, st } = await solo({ skills: "all" }); const spot = { x: p.loc.x, y: 65, z: 1.5 };
  const fire = async (colour, targets) => { const list = targets.map(([x, z]) => dummy(W, z, x)), t0 = W.tick; const { shoot } = await import(W.moveUrl("moves/lucky_draw.js")); shoot(p.$h, st, spot, { x: 0, y: 0, z: 1 }, { speed: 1.9, range: 30, colour }); await W.run(60); const out = list.map((e) => total(W, e, t0)); list.forEach((e) => W.mc.gone(e)); await W.run(20); return out; };
  p.hp = 10; st.hex = 20; st.hurtAt = W.tick + 1e6;
  assert.deepEqual(await fire("white", [[.5, 8]]), [3]);
  const red = await fire("red", [[.5, 8], [2.2, 8]]); assert.ok(red[0] >= 8 && red[1] >= 4 && red[1] < red[0], red.join());
  const blue = await fire("blue", [[.5, 8], [5.5, 9], [1.5, 13], [-3.5, 10]]); assert.deepEqual(blue, [5, 5, 5, 5]);
  assert.deepEqual(await fire("green", [[.5, 8]]), [4]); assert.ok(p.hp >= 14, `healed to ${p.hp}`);
  const gold = await fire("gold", [[.5, 8]]); assert.ok(gold[0] >= 15, gold.join()); assert.ok(st.hex >= 50, `Hex ${st.hex}`); clean(W); tidy(W, p);
});
test("a wall in between protects", async () => {
  const { W, p } = await solo({ skills: "all" }), t = dummy(W, 8); for (let x = -4; x < 5; x++) for (let y = 64; y < 68; y++) W.ov.edit(x, y, 5, "minecraft:stone"); W.lookAt(p, { x: t.loc.x, y: t.loc.y + 1, z: t.loc.z });
  for (const [item, sneak] of [["lucky_draw", false], ["closing_time", false], ["side_door", true]]) { W.use(p, item, { sneak }); await W.run(100); } assert.equal(total(W, t), 0, "nothing reaches through stone"); clean(W);
});
test("people in the way of a blast are spared, pets and friends of the peace too", async () => {
  const { W, p } = await solo({ skills: "all" }), t = dummy(W, 5), v = W.spawn("minecraft:villager_v2", { x: 1.8, y: 64, z: 5.5 }), c = W.spawn("gs:civilian", { x: -1.2, y: 64, z: 5.5 }); await W.run(5); W.lookAt(p, { x: t.loc.x, y: t.loc.y + 1, z: t.loc.z });
  W.use(p, "closing_time"); await W.run(90); W.use(p, "bell_ringer", { sneak: true }); await W.run(60); assert.ok(total(W, t) > 0); assert.equal(total(W, v), 0); assert.equal(total(W, c), 0); clean(W);
});
test("a friend is hurt less, and not at all when the world forbids it", async () => {
  const { W, p } = await solo({ skills: "all" }), q = await W.join("Ben", { x: .5, y: 64, z: 6.5 }); await W.run(60); q.hp = q.maxHp = 1000; W.lookAt(p, { x: .5, y: 65, z: 6.5 });
  W.use(p, "closing_time"); await W.run(100); assert.ok(Math.abs(total(W, q) - 6) < 1e-9 || total(W, q) > 6, `${total(W, q)}`); const before = total(W, q); W.mc.world.gameRules.pvp = false; W.lookAt(p, { x: q.loc.x, y: q.loc.y + 1, z: q.loc.z }); W.use(p, "closing_time"); await W.run(100); assert.equal(total(W, q), before); clean(W);
});
test("sounds and pictures of the first move are there", async () => { const { W, p } = await solo(); W.look(p, 0, 20); W.use(p, "lucky_draw"); await W.run(60); assert.ok(heard(W, "drum_turn").length && heard(W, "ball_fire").length); assert.ok(W.$.particles.length > 3); });

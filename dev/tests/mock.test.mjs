/** The mock has to be stricter than hope: these pin the engine rules the other tests rely on. */
import test from "node:test";
import { boot, assert } from "./helpers.mjs";

let n = 0; const plain = () => import(`./mock/server.mjs?w=${9000 + n++}`);

test("early execution refuses the world and allows subscriptions", async () => {
  const { world, system, ItemStack } = await plain();
  assert.throws(() => world.getAllPlayers(), /early execution/); assert.throws(() => new ItemStack("minecraft:dirt"), /early/);
  world.afterEvents.entityHurt.subscribe(() => {}); system.runInterval(() => {}, 5);
});
test("before-events are read-only, system.run lifts that", async () => {
  const mc = await plain(); const { world, system, $ } = mc; let ok = false;
  world.beforeEvents.entityHurt.subscribe((e) => {
    for (const f of [() => e.hurtEntity.applyKnockback({ x: 1, z: 0 }, 0), () => e.hurtEntity.addTag("a"), () => e.hurtEntity.dimension.spawnParticle("minecraft:x", e.hurtEntity.location), () => e.hurtEntity.dimension.playSound("a", e.hurtEntity.location)]) assert.throws(f, /privileges/);
    e.hurtEntity.setDynamicProperty("a", 1); // allowed by the typings
    e.damage = 3; system.run(() => { e.hurtEntity.addTag("late"); ok = true; });
  });
  mc.startup(); mc.join("A", { x: 0, y: 64, z: 0 }); const z = mc.raw(mc.dimRaw("overworld").spawnEntity("minecraft:zombie", { x: 0, y: 64, z: 1 }));
  mc.hurt(z, 1, { cause: "entityAttack" }); mc.runTimers(); assert.equal(z.hp, 17); assert.ok(ok); assert.deepEqual($.errors, []);
});
test("i-frames: equal or weaker hits do nothing for 10 ticks, contact still fires, stronger deals the rest", async () => {
  const mc = await plain(); const { world, $ } = mc; let hits = 0, before = 0; world.afterEvents.entityHitEntity.subscribe(() => hits++); world.beforeEvents.entityHurt.subscribe(() => before++);
  mc.startup(); const a = mc.join("A", { x: 0, y: 64, z: 0 }); const z = mc.raw(mc.dimRaw("overworld").spawnEntity("minecraft:zombie", { x: 0, y: 64, z: 1 }));
  const hit = (d) => { mc.hitContact(a, z, d); mc.flush(); };
  hit(2); assert.equal(z.hp, 18); $.tick += 9; hit(2); assert.equal(z.hp, 18); assert.equal(hits, 2); assert.equal(before, 1); hit(5); assert.equal(z.hp, 15); $.tick += 1; hit(2); assert.equal(z.hp, 13, "the window runs from the first hit");
});
test("invalid entities, unloaded chunks, unknown members and ids are refused", async () => {
  const mc = await plain(); const { world, $ } = mc; mc.startup(); const a = mc.join("A", { x: 0, y: 64, z: 0 }); mc.flush(); const h = a.$h, d = world.getDimension("overworld");
  assert.throws(() => d.spawnEntity("minecraft:zombie", { x: 5000, y: 64, z: 0 }), /Unloaded/i); assert.equal(d.getBlock({ x: 5000, y: 64, z: 0 }), undefined); assert.throws(() => d.getBlock({ x: 0, y: 999, z: 0 }), /Boundaries/);
  assert.throws(() => d.spawnEntity("jjk:nope", { x: 0, y: 64, z: 0 })); h.fooBar; assert.ok($.unknown.has("Player.fooBar"));
  assert.throws(() => { h.location = {}; }, /setter/); mc.leave(a); assert.equal(h.isValid, false); assert.equal(h.id, "p-A"); assert.throws(() => h.location, /invalid/); assert.throws(() => h.getComponent("health"), /invalid/);
});
test("a pack boots", async () => { const W = await boot(); await W.join("A"); await W.run(5); assert.equal(W.$.tick, 5); });

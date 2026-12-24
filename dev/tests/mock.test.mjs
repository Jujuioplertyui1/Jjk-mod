/** The mock has to be stricter than hope: these pin the engine rules the other tests rely on. */
import test from "node:test";
import { boot, assert, solo } from "./helpers.mjs";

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

// Everything below was measured on a Bedrock Dedicated Server 1.26.62. Change the mock only after measuring again.
test("a player is teleported anywhere, even into stone; a mob only where it fits", async () => {
  const { W, p } = await solo(); const dim = W.mc.dimRaw("overworld"); for (let x = 5; x < 8; x++) for (let z = 5; z < 8; z++) for (let y = 64; y < 68; y++) dim.edit(x, y, z, "minecraft:stone"); const zombie = W.spawn("minecraft:zombie", { x: 2.5, y: 64, z: 2.5 });
  const inside = { x: 6.5, y: 65, z: 6.5 }, free = { x: 9.5, y: 64, z: 9.5 };
  assert.equal(zombie.$h.tryTeleport(inside, { checkForBlocks: true }), false); assert.equal(zombie.loc.x, 2.5); assert.equal(zombie.$h.tryTeleport(free, { checkForBlocks: true }), true); assert.equal(zombie.loc.x, 9.5);
  assert.equal(p.$h.tryTeleport(inside, { checkForBlocks: true }), true, "says yes to a player, always"); assert.equal(p.loc.x, 6.5);
  for (const f of ["teleport", "tryTeleport"]) { assert.throws(() => p.$h[f](free, { keepVelocity: true }), /keepVelocity/); assert.doesNotThrow(() => zombie.$h[f](free, { keepVelocity: true })); }
});
test("a block ray: whole blocks only, zero on the far faces, blind to the block it starts in", async () => {
  const { W } = await solo(); const dim = W.mc.dimRaw("overworld"); dim.edit(4, 70, 4, "minecraft:stone"); const ray = (from, dir, maxDistance) => dim.$h.getBlockFromRay(from, dir, { maxDistance });
  const west = ray({ x: 2.5, y: 70.5, z: 4.5 }, { x: 1, y: 0, z: 0 }, 5), east = ray({ x: 7.5, y: 70.5, z: 4.5 }, { x: -1, y: 0, z: 0 }, 5), top = ray({ x: 4.5, y: 73, z: 4.5 }, { x: 0, y: -1, z: 0 }, 5);
  assert.deepEqual([west.face, west.faceLocation.x], ["West", 0]); assert.deepEqual([east.face, east.faceLocation.x], ["East", 0], "not 1, although it is the far side"); assert.deepEqual([top.face, top.faceLocation.y], ["Up", 0]);
  assert.equal(ray({ x: 2.5, y: 70.5, z: 4.5 }, { x: 1, y: 0, z: 0 }, 1.9), undefined, "1.9 counts as 1, and the block is 1.5 away"); assert.ok(ray({ x: 2.5, y: 70.5, z: 4.5 }, { x: 1, y: 0, z: 0 }, 2));
  assert.equal(ray({ x: 3.6, y: 70.5, z: 4.5 }, { x: 1, y: 0, z: 0 }, .9), undefined, "a ray under one block never hits"); assert.equal(ray({ x: 4.5, y: 70.5, z: 4.5 }, { x: 1, y: 0, z: 0 }, 5), undefined);
});
test("a shot is known the moment it appears: speed and owner set, not yet moved", async () => {
  const { W, p } = await solo(); const seen = []; W.mc.world.afterEvents.entitySpawn.subscribe(({ entity }) => { const c = entity.getComponent("minecraft:projectile"); if (c) seen.push([entity.getVelocity().z, c.owner?.id, entity.location.z]); });
  const archer = W.spawn("minecraft:skeleton", { x: .5, y: 64, z: 12.5 }); W.shoot("minecraft:arrow", { x: .5, y: 65, z: 11 }, { x: 0, y: 0, z: -1.6 }, archer);
  await W.run(1); assert.equal(seen.length, 1); assert.deepEqual(seen[0].slice(1), [archer.id, 11]); assert.ok(p.hp > 0);
});
test("a projectile falls, obeys a new gravity, and reports what it hit", async () => {
  const { W, p } = await solo(); const hits = { entity: 0, block: 0 }; W.mc.world.afterEvents.projectileHitEntity.subscribe(() => hits.entity++); W.mc.world.afterEvents.projectileHitBlock.subscribe(() => hits.block++);
  const archer = W.spawn("minecraft:skeleton", { x: 20.5, y: 64, z: 12.5 }); const falls = W.shoot("minecraft:arrow", { x: 10.5, y: 80, z: 5 }, { x: 0, y: 0, z: .1 }, archer), floats = W.shoot("minecraft:arrow", { x: 12.5, y: 80, z: 5 }, { x: 0, y: 0, z: .1 }, archer);
  floats.$h.getComponent("minecraft:projectile").gravity = 0; await W.run(8); assert.ok(falls.loc.y < 79, `fell to ${falls.loc.y}`); assert.ok(Math.abs(floats.loc.y - 80) < .01, `hangs at ${floats.loc.y}`);
  await W.run(60); assert.equal(hits.block, 1); W.shoot("minecraft:arrow", { x: .5, y: 65, z: 6 }, { x: 0, y: .05, z: -1.6 }, archer); await W.run(8); assert.equal(hits.entity, 1); assert.ok(p.hp < p.maxHp);
});

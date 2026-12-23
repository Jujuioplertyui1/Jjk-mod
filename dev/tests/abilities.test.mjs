import test from "node:test";
import { solo, dummy, assert, near, clean, dealtTo, toastSeen, jjkParticles, inBlock, countItem } from "./helpers.mjs";
const ITEM = { blue: "jjk:blue", red: "jjk:red", infinity: "jjk:infinity", purple: "jjk:hollow_purple" };
const CE = { blue: 15, red: 25, purple: 60 }, NEED = { blue: 0, red: 1, infinity: 2, purple: 3 };
const spent = (W, st, before) => before - st().ce;

test("Blue: pulls to a point 8 ahead, hurts, costs 15, leaves the caster alone", async () => {
  const { W, p, st } = await solo(); const l = dummy(W, 8, 5), r = dummy(W, 8, -4), far = dummy(W, 30); const c0 = st().ce; const d0 = Math.abs(l.loc.x - .5), at = { ...p.loc };
  W.use(p, ITEM.blue); await W.run(1); assert.ok(near(spent(W, st, c0), CE.blue, 2.1)); await W.run(60);
  assert.ok(Math.abs(l.loc.x - .5) < d0 - 1, `pulled to ${l.loc.x}`); assert.ok(Math.abs(r.loc.x - .5) < 3.5); assert.ok(dealtTo(W, l).length >= 1); assert.equal(dealtTo(W, far).length, 0); assert.equal(dealtTo(W, p).length, 0); assert.deepEqual(p.loc, at); assert.equal(W.$.blockEdits.length, 0); assert.ok(jjkParticles(W).length && W.$.sounds.length); clean(W);
});
test("Red: 10 x output to what it hits, thrown away from the caster", async () => {
  const { W, p, st } = await solo({ grade: 1 }); const a = dummy(W, 6), side = dummy(W, 6, 9), c0 = st().ce; W.use(p, ITEM.red); await W.run(1); assert.ok(near(spent(W, st, c0), CE.red, 3.1)); await W.run(40);
  const d = dealtTo(W, a); assert.equal(d.length, 1); assert.ok(near(d[0].full, 11.5)); assert.ok(a.loc.z > 7.5, `z ${a.loc.z}`); assert.equal(dealtTo(W, side).length, 0); assert.equal(dealtTo(W, p).length, 0); assert.equal(W.$.blockEdits.length, 0); clean(W);
});
test("Red: stops at a wall and never damages through it", async () => {
  const { W, p } = await solo({ grade: 1 }); for (let x = -8; x < 9; x++) for (let y = 64; y < 74; y++) W.ov.blocks.set(`${x},${y},5`, "minecraft:stone"); const a = dummy(W, 12); W.use(p, ITEM.red); await W.run(40); assert.equal(dealtTo(W, a).length, 0); clean(W);
});
test("Hollow Purple: 1.5 s charge, pierces, hits each once for 30 x output, breaks nothing", async () => {
  const { W, p, st } = await solo({ grade: 3 }); const line = [3, 6, 10, 15, 22].map((z) => dummy(W, z)), off = dummy(W, 10, 6), far = dummy(W, 32), back = dummy(W, -5), c0 = st().ce; const t = W.tick;
  W.use(p, ITEM.purple); await W.run(1); assert.ok(near(spent(W, st, c0), CE.purple, 7)); await W.run(27); assert.equal(line.flatMap((e) => dealtTo(W, e)).length, 0, "nothing during the charge"); await W.run(80);
  for (const e of line) { const d = dealtTo(W, e, t); assert.equal(d.length, 1, `target at ${e.loc.z} hit ${d.length}x`); assert.ok(near(d[0].full, 45)); } for (const e of [off, far, back, p]) assert.equal(dealtTo(W, e).length, 0); assert.equal(W.$.blockEdits.length, 0); assert.ok(!W.$.commands.some((c) => /setblock|fill|explosion/.test(c.c))); clean(W);
});
test("Hollow Purple: aim is taken in every direction without errors", async () => {
  for (const [yaw, pitch] of [[90, 0], [180, 20], [-90, -30], [0, 90], [0, -90], [45, 45]]) { const { W, p } = await solo({ grade: 3 }); W.look(p, yaw, pitch); const v = p.getViewDirection(); const e = W.spawn("minecraft:iron_golem", { x: .5 + v.x * 6, y: Math.max(64, 65 + v.y * 6), z: .5 + v.z * 6 }); e.maxHp = e.hp = 1e6; W.use(p, ITEM.purple); await W.run(60); if (pitch === 0) assert.equal(dealtTo(W, e).length, 1, `yaw ${yaw}`); clean(W); }
});
test("a player with PvP partners: Purple cannot do more than 16", async () => { const { W, p } = await solo({ grade: 4 }); const v = await W.join("B", { x: .5, y: 64, z: 6.5 }); await W.run(5); W.use(p, ITEM.purple); await W.run(60); const d = dealtTo(W, v); assert.equal(d.length, 1); assert.ok(near(d[0].full, 16)); });

test("Infinity: cancels hits and projectiles, not void, /kill, hunger, suffocation, override", async () => {
  const { W, p, st } = await solo({ grade: 2 }); const z = W.spawn("minecraft:zombie", { x: .5, y: 64, z: 12 }); W.use(p, ITEM.infinity); await W.run(2); assert.equal(st().infinity, true); assert.ok(toastSeen(W, p, "infinity_on") || (await W.run(6), toastSeen(W, p, "infinity_on")));
  for (const c of ["entityAttack", "projectile", "entityExplosion", "magic", "ramAttack"]) { W.mc.hurt(p, 5, { cause: c, damagingEntity: z.$h }); W.mc.flush(); assert.equal(p.hp, 20, c); await W.run(11); }
  for (const c of ["starve", "suffocation", "override", "void"]) { const h = p.hp; p.immuneUntil = 0; W.mc.hurt(p, 2, { cause: c }); assert.equal(p.hp, h - 2, c); } p.immuneUntil = 0; W.mc.hurt(p, 1000, { cause: "selfDestruct" }); W.mc.flush(); assert.ok(p.dead); await W.run(2); clean(W);
});
test("Infinity: drains, runs out, says so and stops protecting", async () => {
  const { W, p, st } = await solo({ grade: 2 }); W.use(p, ITEM.infinity); await W.run(2); const c = st().ce; await W.run(100); assert.ok(c - st().ce > 0, `CE went ${c} -> ${st().ce}: regeneration outruns the drain, Infinity would never end`);
  st().ce = 6; const t = W.tick; await W.run(200); assert.equal(st().infinity, false); assert.ok(toastSeen(W, p, "infinity_empty", t)); assert.ok(st().ce >= 0); const h = p.hp; W.mc.hurt(p, 3, { cause: "entityAttack" }); assert.equal(p.hp, h - 3); clean(W);
});
test("Infinity: second use turns it off", async () => { const { W, p, st } = await solo({ grade: 2 }); W.use(p, ITEM.infinity); await W.run(25); const t = W.tick; W.use(p, ITEM.infinity); await W.run(8); assert.equal(st().infinity, false); assert.ok(toastSeen(W, p, "infinity_off", t)); clean(W); });
test("Infinity: monsters are pushed back, arrows stopped, own arrows kept, armour stands and items unharmed", async () => {
  const { W, p } = await solo({ grade: 2 }); const z = W.spawn("minecraft:zombie", { x: .5, y: 64, z: 2.3 }); const foe = W.spawn("minecraft:zombie", { x: .5, y: 64, z: 20 }); W.spawn("minecraft:armor_stand", { x: 1.5, y: 64, z: 1 }); W.ov.spawnItem(new W.mc.ItemStack("minecraft:dirt"), { x: 1, y: 64, z: 1 }); W.use(p, ITEM.infinity); await W.run(12); assert.ok(z.loc.z > 2.5, `zombie at ${z.loc.z}`);
  const ar = W.spawn("minecraft:arrow", { x: .5, y: 65, z: 7 }); ar.owner = foe; ar.vel = { x: 0, y: 0, z: -.8 }; const own = W.spawn("minecraft:arrow", { x: .5, y: 65.5, z: 1.5 }); own.owner = p; own.vel = { x: 0, y: 0, z: 1 }; await W.run(12); assert.ok(ar.gone || ar.loc.z > .8, `arrow at ${ar.loc.z}`); assert.ok(!own.gone, "own arrow deleted"); assert.ok(own.vel.z > 0); clean(W);
});

for (const key of Object.keys(ITEM)) {
  test(`${key}: locked below its grade, denied without CE, cooldown starts and ends`, async () => {
    if (NEED[key] > 0) { const { W, p, st } = await solo({ grade: NEED[key] - 1 }); const c = st().ce; W.use(p, ITEM[key]); await W.run(8); assert.ok(toastSeen(W, p, "locked")); assert.ok(st().ce >= c - .01); assert.equal(st().infinity, false); assert.equal(st().casting, null); clean(W); }
    { const { W, p, st } = await solo({ grade: NEED[key] }); st().ce = key === "infinity" ? 0 : CE[key] - 5; W.use(p, ITEM[key]); assert.equal(st().infinity, false); assert.equal(st().casting ?? null, null); await W.run(8); assert.ok(toastSeen(W, p, "no_ce"), "no_ce toast"); assert.ok(!(st().cooldowns[key] > W.tick), "a refused cast must not start the cooldown"); assert.equal(st().infinity, false); clean(W); }
    if (key === "infinity") return; const cd = { blue: 120, red: 160, purple: 600 }[key];
    const { W, p, st } = await solo({ grade: NEED[key] }); W.use(p, ITEM[key]); await W.run(45); st().ce = 300; const t = W.tick; W.use(p, ITEM[key]); await W.run(8); assert.ok(toastSeen(W, p, "cooldown", t), "cooldown toast"); assert.ok(st().ce >= 100, "no CE spent"); assert.ok(p.getItemCooldown(ITEM[key]) > 0, "hotbar cooldown shown"); await W.run(cd); st().ce = 300; W.use(p, ITEM[key]); await W.run(1); assert.ok(st().ce < 300 - CE[key] + 12, "usable again"); await W.run(60); clean(W);
  });
}
test("busy: a second move during the Purple charge is refused", async () => { const { W, p, st } = await solo({ grade: 3 }); W.use(p, ITEM.purple); await W.run(5); const c = st().ce, t = W.tick; W.use(p, ITEM.red); await W.run(8); assert.ok(toastSeen(W, p, "busy", t)); assert.ok(st().ce >= c); await W.run(60); assert.equal(st().casting, null); clean(W); });

test("dash: sneak + jump, 5 CE, cooldown, nothing without sneak", async () => {
  const { W, p, st } = await solo(); W.press(p, "Jump"); await W.run(2); assert.equal(W.$.impulses.length, 0); const c = st().ce; p.isSneaking = true; W.press(p, "Sneak"); W.press(p, "Jump"); await W.run(1); assert.ok(near(c - st().ce, 5, 2.1)); assert.equal(W.$.impulses.filter((i) => i.id === p.id).length, 1); assert.ok(p.vel.z > 0 || p.loc.z > .6, "goes where you look");
  W.press(p, "Jump", "Released"); W.press(p, "Jump"); await W.run(2); assert.equal(W.$.impulses.length, 1, "cooldown"); await W.run(35); st().ce = 3; W.press(p, "Jump"); await W.run(2); assert.equal(W.$.impulses.length, 1, "no CE"); clean(W);
});

const wall = (W, z, h = 10) => { for (let x = -20; x < 21; x++) for (let y = 64; y < 64 + h; y++) W.ov.blocks.set(`${x},${y},${z}`, "minecraft:stone"); };
test("Blue warp: 8 ahead in the open, stops before a wall", async () => {
  { const { W, p } = await solo(); W.use(p, ITEM.blue, { sneak: true }); await W.run(10); assert.ok(p.loc.z > 5 && p.loc.z < 10, `z=${p.loc.z}`); assert.ok(!inBlock(W, p)); clean(W); }
  { const { W, p } = await solo(); wall(W, 4); W.use(p, ITEM.blue, { sneak: true }); await W.run(10); assert.ok(p.loc.z < 4, `went through the wall to ${p.loc.z}`); assert.ok(!inBlock(W, p)); clean(W); }
});
test("Blue warp: boxed in means refused, free of charge", async () => {
  const { W, p, st } = await solo(); for (let x = -1; x < 2; x++) for (let z = -1; z < 2; z++) for (let y = 64; y < 67; y++) if (x || z || y === 66) W.ov.blocks.set(`${x},${y},${z}`, "minecraft:bedrock"); const c = st().ce; W.use(p, ITEM.blue, { sneak: true }); await W.run(8);
  assert.ok(Math.hypot(p.loc.x - .5, p.loc.z - .5) < 1); assert.ok(!inBlock(W, p)); assert.ok(toastSeen(W, p, "warp_blocked")); assert.ok(st().ce >= c, "refused warp must be free"); assert.ok(!(st().cooldowns.blue > W.tick), "and must not start the cooldown"); clean(W);
});
test("Blue warp: never into the void", async () => {
  const { W, p } = await solo(); const f = W.ov.blockId; W.ov.blockId = function (x, y, z) { return z > 3 && y < 64 ? "minecraft:air" : f.call(this, x, y, z); }; W.use(p, ITEM.blue, { sneak: true }); await W.run(5); assert.ok(Math.floor(p.loc.z) <= 3, `over the void at z=${p.loc.z}`); clean(W);
});
test("Blue warp: 400 random caves, any aim, never inside a block", async () => {
  const { W, p, st } = await solo(); W.$.record = false; let moved = 0;
  for (let i = 0; i < 400; i++) {
    W.ov.blocks.clear(); const dens = .02 + Math.random() * .3; const fx = Math.floor(Math.random() * 20) - 10, fz = Math.floor(Math.random() * 20) - 10;
    for (let x = fx - 11; x < fx + 12; x++) for (let y = 55; y < 76; y++) for (let z = fz - 11; z < fz + 12; z++) W.ov.blocks.set(`${x},${y},${z}`, Math.random() < dens ? "minecraft:stone" : y < 60 ? "minecraft:stone" : "minecraft:air");
    for (let y = 64; y < 67; y++) for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) W.ov.blocks.set(`${fx + a},${y},${fz + b}`, "minecraft:air"); W.ov.blocks.set(`${fx},63,${fz}`, "minecraft:stone");
    p.loc = { x: fx + .5, y: 64, z: fz + .5 }; p.vel = { x: 0, y: 0, z: 0 }; W.look(p, Math.random() * 360 - 180, Math.random() * 180 - 90); st().cooldowns = {}; st().ce = 100; const from = { ...p.loc };
    W.use(p, ITEM.blue, { sneak: true }); assert.ok(!inBlock(W, p), `case ${i}: ${JSON.stringify(from)} -> ${JSON.stringify(p.loc)}`); const mid = { ...p.loc }; await W.run(1); assert.ok(!inBlock(W, p), `case ${i} (deferred): ${JSON.stringify(from)} -> ${JSON.stringify(p.loc)} rot ${JSON.stringify(p.rot)}`); if (Math.hypot(p.loc.x - from.x, p.loc.z - from.z) > .5) moved++; void mid; await W.run(3);
  }
  assert.ok(moved > 60, `only ${moved} of 400 warps moved`); clean(W);
});
test("Blue warp at the world's edge: unloaded chunks and build limits do not throw", async () => { const { W, p, st } = await solo(); W.ov.unloaded = (x, z) => z > 4; W.use(p, ITEM.blue, { sneak: true }); await W.run(5); assert.ok(p.loc.z <= 4.01); st().cooldowns = {}; st().ce = 100; W.use(p, ITEM.blue); await W.run(60); p.loc = { x: .5, y: 318, z: .5 }; W.look(p, 0, -90); st().cooldowns = {}; st().ce = 100; W.use(p, ITEM.blue, { sneak: true }); await W.run(1); st().cooldowns = {}; st().ce = 100; W.use(p, ITEM.blue); await W.run(60); clean(W); });

for (const key of Object.keys(ITEM)) for (const how of ["leave", "die", "dimension"]) test(`${key}: ${how} mid-cast leaves nothing behind`, async () => {
  for (const wait of [0, 1, 3, 12, 25]) {
    if (key === "infinity" && how === "dimension" && !wait) continue; // the tap resolves after the portal: Infinity simply starts over there
    const { W, p } = await solo({ grade: 3 }); const a = dummy(W, 8, 1), b = dummy(W, 5); const base = W.mc.timerCount(); W.use(p, ITEM[key]); if (wait) await W.run(wait); W.$.damage.length = 0;
    if (how === "leave") W.leave(p); else if (how === "die") W.die(p); else W.changeDim(p, "nether"); const t = W.tick; await W.run(200);
    assert.equal([a, b].flatMap((e) => dealtTo(W, e, t)).length, 0, `damage after ${how} at +${wait}`); assert.ok(W.mc.timerCount().once <= base.once + 1, `timers ${JSON.stringify(W.mc.timerCount())} vs ${JSON.stringify(base)}`); assert.ok(W.mc.timerCount().intervals <= base.intervals);
    if (how === "leave") { await W.join("Yuji"); } else if (how === "die") W.respawn(p); await W.run(5); const q = [...W.$.players.values()][0]; assert.equal(W.st(q).casting ?? null, null); if (how !== "dimension") assert.equal(W.st(q).infinity, false); clean(W);
  }
});
test("casting: an animal dying or unloading mid-pull is harmless", async () => { const { W, p } = await solo({ grade: 3 }); const a = dummy(W, 8, 3), b = dummy(W, 8, -2); W.use(p, ITEM.blue); await W.run(5); W.mc.gone(a); W.mc.hurt(b, 2e6, { cause: "lava" }); W.mc.flush(); await W.run(60); clean(W); });

test("kit: a new player gets the handbook and Blue once, locked and kept", async () => {
  const { W, p } = await solo(); for (let i = 0; i < 5; i++) W.abilities.giveKit(p.$h); await W.run(5); assert.equal(countItem(p, "jjk:handbook"), 1); assert.equal(countItem(p, "jjk:blue"), 1); for (const k of ["red", "infinity", "purple"]) assert.equal(countItem(p, ITEM[k]), 0);
  for (const s of p.inv.slots.filter(Boolean)) { assert.equal(s.keepOnDeath, true, s.typeId); assert.equal(s.lockMode, "inventory", s.typeId); }
  W.die(p); await W.run(5); W.respawn(p); await W.run(20); W.leave(p); const q = await W.join("Yuji"); await W.run(60); assert.equal(countItem(q, "jjk:handbook"), 1); assert.equal(countItem(q, "jjk:blue"), 1); W.grade(q, 4); W.abilities.giveKit(q.$h); await W.run(5); for (const k in ITEM) assert.equal(countItem(q, ITEM[k]), 1, k); clean(W);
});
test("kit: other items are never touched, a full bag is skipped with a toast, later room is used", async () => {
  const { W, p } = await solo(); p.inv.slots.fill(undefined); for (let i = 0; i < 36; i++) { const it = new W.mc.ItemStack("minecraft:diamond_sword"); it.nameTag = `s${i}`; p.inv.setItem(i, it); } const snap = () => p.inv.slots.map((s) => s && `${s.typeId}/${s.nameTag}/${s.lockMode}/${s.keepOnDeath}`).slice(0, 34); const before = p.inv.slots.map((s) => s.nameTag).join(); const t = W.tick, s0 = snap();
  W.abilities.giveKit(p.$h); await W.run(8); assert.equal(p.inv.slots.map((s) => s.nameTag).join(), before); assert.ok(toastSeen(W, p, "inventory_full", t)); assert.equal([...W.$.entities.values()].filter((e) => e.typeId === "minecraft:item").length, 0); p.inv.slots[34] = p.inv.slots[35] = undefined; W.abilities.giveKit(p.$h); await W.run(2); assert.equal(countItem(p, "jjk:handbook"), 1); assert.equal(countItem(p, "jjk:blue"), 1); assert.deepEqual(snap(), s0); clean(W);
});

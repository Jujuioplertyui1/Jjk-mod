/** Shrine and Boogie Woogie, choosing a technique, and the rules every move obeys. */
import test from "node:test";
import { solo, dummy, assert, near, clean, dealtTo, toastSeen, countItem, inBlock, combo, TECHNIQUE_OF, itemOf, tamedAll } from "./helpers.mjs";

const MOVES = Object.keys(TECHNIQUE_OF);
const item = itemOf;
const SPECIAL = 4; // special grade: every move, output 1.75
/** A player with this technique at special grade, looking along +Z. */
async function caster(technique, o = {}) { const s = await solo(o); s.W.technique(s.p, technique, o.grade ?? SPECIAL); await s.W.run(2); s.W.resetLogs(); return s; }
const PLENTY = 1000; // above the maximum nothing comes back by itself, so what is missing afterwards is the price
/** Taps a move and returns what it cost. It happens in the tick after the tap. */
async function cast({ W, p, st }, key, { sneak = false, run = 1, ce = PLENTY } = {}) { st().ce = ce; W.use(p, item(key), { sneak }); await W.run(1); const paid = ce - st().ce; await W.run(run - 1); return paid; }
/** Puts the player's crosshair on the middle of somebody. */
function aim(W, p, e) { const h = p.getHeadLocation(), y = e.loc.y + e.hgt * .5; W.look(p, -Math.atan2(e.loc.x - h.x, e.loc.z - h.z) * 180 / Math.PI, -Math.atan2(y - h.y, Math.hypot(e.loc.x - h.x, e.loc.z - h.z)) * 180 / Math.PI); }
const block = (W, x, y, z, id = "minecraft:stone") => W.ov.blocks.set(`${x},${y},${z}`, id);
const wall = (W, z, { from = -8, to = 8, high = 5 } = {}) => { for (let x = from; x <= to; x++) for (let y = 64; y < 64 + high; y++) block(W, x, y, z); };
const at = (e) => `${e.loc.x.toFixed(2)} ${e.loc.y.toFixed(2)} ${e.loc.z.toFixed(2)}`;
const mine = (W, type) => [...W.$.entities.values()].filter((e) => e.typeId === type && !e.gone);
const full = (W, e, from = 0) => dealtTo(W, e, from).map((d) => d.full);

// ---------------------------------------------------------------- choosing a technique

test("technique: changing it swaps the items, unlocks by grade, and touches nothing else", async () => {
  for (const technique of ["shrine", "boogie_woogie", "projection", "ten_shadows", "limitless"]) for (let grade = 0; grade <= 4; grade++) {
    const { W, p, st } = await solo({ grade }); await W.run(150); p.inv.setItem(20, new W.mc.ItemStack("minecraft:diamond_sword")); if (technique === "limitless") W.state.setTechnique(p.$h, "shrine");
    W.abilities.changeTechnique(p.$h, technique); await W.run(8); assert.equal(st().technique, technique); assert.ok(toastSeen(W, p, "technique"));
    const own = MOVES.filter((k) => TECHNIQUE_OF[k] === technique); assert.deepEqual(MOVES.filter((k) => countItem(p, item(k))), own.slice(0, grade + 1), `${technique} at grade ${grade}`);
    for (const k of MOVES) assert.ok(countItem(p, item(k)) <= 1); assert.equal(countItem(p, "jjk:handbook"), 1); assert.equal(countItem(p, "minecraft:diamond_sword"), 1); clean(W);
  }
});
test("technique: refused in the middle of a fight or a charge", async () => {
  const s = await solo({ grade: 3 }); const { W, p, st } = s; W.attack(p, dummy(W), 2); await W.run(50); W.abilities.changeTechnique(p.$h, "shrine"); await W.run(6); assert.equal(st().technique, "limitless"); assert.ok(toastSeen(W, p, "technique_busy"));
  await W.run(60); W.use(p, item("purple")); await W.run(5); W.abilities.changeTechnique(p.$h, "shrine"); assert.equal(st().technique, "limitless"); await W.run(100); W.abilities.changeTechnique(p.$h, "shrine"); assert.equal(st().technique, "shrine"); assert.equal(countItem(p, item("blue")), 0); clean(W);
});
test("technique: an item from another technique does nothing and says so", async () => {
  for (const key of MOVES) { const s = await caster(TECHNIQUE_OF[key] === "shrine" ? "limitless" : "shrine"); const { W, p, st } = s; dummy(W, 3); const paid = await cast(s, key, { run: 8 }); assert.ok(paid <= 0, `${key} cost ${paid}`); assert.ok(toastSeen(W, p, "other_technique"), key); assert.equal(W.$.damage.length + mine(W, "jjk:pebble").length, 0); assert.equal(st().infinity, false); clean(W); }
});
test("technique: survives leaving, and the chosen one decides what a new grade unlocks", async () => {
  const { W, p } = await caster("boogie_woogie", { grade: 0 }); W.leave(p); await W.run(5); const q = await W.join("Yuji"); await W.run(60); assert.equal(W.st(q).technique, "boogie_woogie"); assert.equal(countItem(q, item("clap")), 1);
  for (let i = 0; i < 20; i++) { W.attack(q, W.spawn("jjk:flyhead", { x: .5, y: 65, z: 2.5 }), 50); await W.run(20); } assert.equal(W.st(q).gradeIndex, 1); assert.equal(countItem(q, item("fake_clap")), 1); assert.equal(countItem(q, item("red")), 0); clean(W);
});

// ---------------------------------------------------------------- the rules of every move

/** Something for each move to work on, so that a refusal means what the test says. */
async function ready(key, grade) { const s = await caster(TECHNIQUE_OF[key], { grade }); dummy(s.W, 3); s.W.spawn("minecraft:cow", { x: 3, y: 64, z: 4 }); if (key === "shadow_merge" && grade === s.W.config.MOVES[key].gradeIndex) await tamedAll(s.W, s.p); await s.W.run(60); /* the greeting is over */ s.W.resetLogs(); return s; }
for (const key of MOVES) test(`${key}: locked below its grade, refused without energy, then a cooldown that ends`, async () => {
  const probe = await solo(); const { gradeIndex, ce, cooldown } = probe.W.config.MOVES[key]; const need = ce || key === "infinity";
  if (gradeIndex > 0) { const { W, p, st } = await ready(key, gradeIndex - 1); const before = st().ce; W.use(p, item(key)); await W.run(8); assert.ok(toastSeen(W, p, "locked")); assert.ok(st().ce >= before); assert.equal(st().casting, null); assert.equal(W.$.damage.length, 0); clean(W); }
  if (need) { const { W, p, st } = await ready(key, gradeIndex); st().ce = key === "infinity" ? 0 : need - 1; W.use(p, item(key)); await W.run(1); assert.equal(st().casting, null); await W.run(7); assert.ok(toastSeen(W, p, "no_ce")); assert.ok(!(st().cooldowns[key] > W.tick), "a refused cast starts no cooldown"); assert.equal(st().infinity, false); assert.equal(W.$.damage.length, 0); clean(W); }
  if (key === "infinity") return;
  const s = await ready(key, gradeIndex); const { W, p, st } = s; assert.equal(await cast(s, key), ce); let start = W.tick;
  if (key === "freeze_frame") { await W.run(24); start = st().cooldowns[key] - cooldown; } // the cooldown starts when the picture is over
  if (key === "pebble") { await W.run(12); assert.equal(await cast(s, key), 0); start = W.tick; } // the cooldown starts with the swap
  await W.run(key === "shadow_merge" ? 70 : Math.min(20, cooldown / 2)); /* the name of the beast is read first */ assert.equal(await cast(s, key, { run: Math.min(8, cooldown / 4) }), 0, "charged for nothing"); assert.equal(toastSeen(W, p, "cooldown", start), cooldown > 20, "says why, unless the rest is over before it could be read"); assert.ok(p.getItemCooldown(item(key)) > 0, "the hotbar shows it");
  while (W.tick < start + cooldown - 2) await W.run(1); const before = st().cooldowns[key]; await cast(s, key); assert.equal(st().cooldowns[key], before, "ready too early"); W.shikigami.sinkAll(p.id); assert.equal(await cast(s, key), ce, "not ready again"); await W.run(120); clean(W);
});
test("friends: with PvP off nothing here hurts, pushes or slows another player; with PvP on it does", async () => {
  for (const pvp of [false, true]) for (const [key, sneak] of [["blue"], ["red"], ["purple"], ["dismantle"], ["dismantle", true], ["cleave"], ["spiderweb"], ["fuga"], ["frame_run"], ["top_speed"], ["shadow_hunt"]]) {
    const s = await caster(TECHNIQUE_OF[key]); const { W, p, st } = s; const friend = await W.join("Nobara", { x: .5, y: 64, z: 3.5 }); friend.maxHp = friend.hp = 1000; W.mc.world.gameRules.pvp = pvp; await W.run(30); W.resetLogs();
    await cast(s, key, { sneak, run: 80 }); const label = `${key}${sneak ? " (sneaking)" : ""}, PvP ${pvp ? "on" : "off"}`; const hurt = full(W, friend).length > 0; assert.equal(hurt, pvp, label);
    if (!pvp) { assert.equal(friend.hp, 1000, label); assert.equal(W.$.impulses.filter((i) => i.id === friend.id).length, 0, label); assert.equal(friend.effects.size, 0, label); } assert.equal(p.hp, 20, `${label}: the caster hurt himself`); assert.equal(st().casting, null); clean(W);
  }
});
test("friends: no Black Flash on them with PvP off", async () => { const s = await solo(); const v = await s.W.join("Megumi", { x: .5, y: 64, z: 2.5 }); s.W.mc.world.gameRules.pvp = false; await combo(s, v); assert.equal(s.st().blackFlashes, 0); clean(s.W); });
test("your own tamed wolf is safe from every move", async () => {
  for (const key of ["blue", "red", "purple", "dismantle", "cleave", "spiderweb", "fuga", "frame_run", "freeze_frame", "top_speed", "shadow_hunt"]) { const s = await caster(TECHNIQUE_OF[key]); const w = s.W.spawn("minecraft:wolf", { x: .5, y: 64, z: 3 }); w.owner = s.p; await cast(s, key, { run: 80 }); assert.equal(full(s.W, w).length, 0, key); clean(s.W); }
});
test("a cast ends with its caster: dying, leaving or changing dimension stops it, and nothing stays behind", async () => {
  for (const [key, sneak] of [["purple"], ["fuga"], ["dismantle", true], ["spiderweb"], ["blue"], ["pebble"], ["frame_run"], ["freeze_frame"], ["missing_frame"], ["top_speed"], ["shadow_call"], ["shadow_hunt"], ["shadow_merge"], ["wheel"]]) for (const how of ["die", "leave", "changeDim"]) {
    const s = await caster(TECHNIQUE_OF[key]); const { W, p, st } = s; await W.join("Witness", { x: 20, y: 64, z: -20 }); await W.run(30); if (key === "shadow_merge") await tamedAll(W, p); const idle = W.mc.timerCount().intervals, far = dummy(W, 6); await cast(s, key, { sneak, run: 1 }); const mineNow = st(); const t = W.tick;
    how === "changeDim" ? W.changeDim(p, "nether") : W[how](p); await W.run(1); const label = `${key} and ${how}`; const later = W.tick; await W.run(260);
    assert.ok(!dealtTo(W, far, later + 1).length, `${label}: still cutting`); assert.equal(mineNow.casting, null, `${label}: still casting`); for (const type of ["jjk:pebble", "jjk:fuga_arrow", "jjk:blue_orb_max", "jjk:void", "jjk:dog_white", "jjk:dog_black", "jjk:abyss", "jjk:wheel"]) assert.equal(mine(W, type).length, 0, `${label}: ${type} is left`); assert.equal(W.mc.timerCount().intervals, idle, `${label}: a loop keeps running`); assert.ok(later >= t); clean(W);
  }
});

// ---------------------------------------------------------------- Shrine

test("Dismantle: cuts everything in its line once, out to 16 blocks, whatever stands in front", async () => {
  const s = await caster("shrine"); const { W } = s; const line = [2, 6, 11, 15].map((z) => dummy(W, z)), beside = dummy(W, 6, 3.6), beyond = dummy(W, 19), behind = dummy(W, -3); await cast(s, "dismantle", { run: 20 });
  for (const e of line) assert.deepEqual(full(W, e).map((x) => +x.toFixed(2)), [10.5]); for (const e of [beside, beyond, behind]) assert.equal(full(W, e).length, 0); clean(W);
});
test("Dismantle: stops at a wall and does not reach around it", async () => {
  const s = await caster("shrine"); const { W } = s; wall(W, 5); const before = dummy(W, 3.5), behind = dummy(W, 5.8); aim(W, s.p, behind); await cast(s, "dismantle", { run: 20 }); assert.equal(full(W, before).length, 1); assert.equal(full(W, behind).length, 0, "cut through the wall"); clean(W);
});
test("Dismantle, sneaking: three small cuts up close, half a second apart", async () => {
  const s = await caster("shrine"); const { W, st } = s; const a = dummy(W, 3), b = dummy(W, 5, 2), far = dummy(W, 9), side = dummy(W, 2, 5); await cast(s, "dismantle", { sneak: true }); const t = W.tick; assert.ok(st().casting); await W.run(30);
  assert.deepEqual(dealtTo(W, a).map((d) => [d.tick - t, +d.full.toFixed(2)]), [[0, 5.25], [10, 5.25], [20, 5.25]]); assert.equal(full(W, b).length, 3); assert.equal(full(W, far).length + full(W, side).length, 0); assert.equal(st().casting, null); clean(W);
  const c = await caster("shrine"); wall(c.W, 3); const hidden = dummy(c.W, 4); await cast(c, "dismantle", { sneak: true, run: 30 }); assert.equal(full(c.W, hidden).length, 0);
});
test("Cleave: the tougher the target the deeper the cut, up to a limit, and only the one you look at", async () => {
  for (const [hp, want] of [[10, 7.5], [100, 21], [1000, 26]]) { const s = await caster("shrine", { grade: 1 }); const e = dummy(s.W, 2.5), other = dummy(s.W, 2, 2.5); e.maxHp = hp; e.hp = hp; e.compCache.clear(); aim(s.W, s.p, e); const paid = await cast(s, "cleave"); assert.ok(near(full(s.W, e)[0], want * 1.15), `${hp} HP: ${full(s.W, e)[0]}`); assert.equal(full(s.W, other).length, 0); assert.equal(paid, 20); clean(s.W); }
});
test("Cleave: too far, behind a wall or nobody there costs nothing", async () => {
  for (const set of [(W) => dummy(W, 5.5), (W) => { wall(W, 2); return dummy(W, 3); }, () => null]) { const s = await caster("shrine"); const e = set(s.W); if (e) aim(s.W, s.p, e); assert.equal(await cast(s, "cleave"), 0); await s.W.run(8); assert.ok(toastSeen(s.W, s.p, "no_target")); assert.ok(!s.st().cooldowns.cleave); if (e) assert.equal(full(s.W, e).length, 0); clean(s.W); }
});
test("Spiderweb: everyone standing around is cut and slowed, the near ones first; not in the air", async () => {
  const s = await caster("shrine"); const { W, p } = s; const nearby = dummy(W, 1.5), edge = dummy(W, .5, 6), outside = dummy(W, .5, 8), above = dummy(W, 2, 2, "minecraft:iron_golem", 68); above.dim.blocks.set("2,67,2", "minecraft:stone"); await cast(s, "spiderweb", { run: 20 });
  for (const e of [nearby, edge]) { assert.deepEqual(full(W, e).map((x) => +x.toFixed(2)), [15.75]); assert.equal(e.effects.get("minecraft:slowness")?.amplifier, 2); } assert.ok(dealtTo(W, nearby)[0].tick < dealtTo(W, edge)[0].tick); assert.equal(full(W, outside).length + full(W, above).length, 0); assert.equal(p.hp, 20); clean(W);
  const air = await caster("shrine"); air.p.loc.y = 70; assert.equal(await cast(air, "spiderweb"), 0); await air.W.run(8); assert.ok(toastSeen(air.W, air.p, "need_ground"));
});
test("Fuga: charges, flies, bursts on what it meets; most in the middle, fire for all, no block harmed", async () => {
  const s = await caster("shrine"); const { W, p, st } = s; const hit = dummy(W, 12), beside = dummy(W, 12, 5), outside = dummy(W, 12, 9.5); await cast(s, "fuga", { run: 1 }); assert.ok(st().casting); assert.equal(mine(W, "jjk:fuga_arrow").length, 0);
  p.isSneaking = true; W.press(p, "Jump"); p.isSneaking = false; assert.equal(W.$.impulses.filter((i) => i.id === p.id).length, 0, "dashed out of the charge"); await W.run(60);
  const [a] = full(W, hit), [b] = full(W, beside); assert.ok(near(a, 56, .1), `middle ${a}`); assert.ok(b > 56 * .55 - .1 && b < 50, `edge ${b}`); assert.equal(full(W, outside).length, 0); assert.ok(hit.fire > 0 && beside.fire > 0); assert.ok(beside.vel.x > 0 || beside.loc.x > 5, "thrown inward"); assert.equal(mine(W, "jjk:fuga_arrow").length, 0); assert.equal(W.$.blockEdits.length, 0); assert.equal(st().casting, null); clean(W);
});
test("Fuga: into a wall, at your feet, straight up and into the open: bursts once and never burns you", async () => {
  for (const [name, set, pitch] of [["a wall 6 away", (W) => wall(W, 6), 0], ["a wall in your face", (W) => wall(W, 1), 0], ["your own feet", () => {}, 89], ["the sky", () => {}, -89], ["the open", () => {}, -5]]) {
    const s = await caster("shrine"); const { W, p } = s; set(W); W.look(p, 0, pitch); W.resetLogs(); await cast(s, "fuga", { run: 90 }); assert.equal(p.hp, 20, name); assert.equal(p.fire, 0, name); assert.equal(mine(W, "jjk:fuga_arrow").length, 0, `${name}: the arrow is left`); assert.ok(W.$.particles.some((x) => /fuga/.test(x.id)), `${name}: nothing to see`); clean(W);
  }
});

// ---------------------------------------------------------------- Boogie Woogie

test("Clap: you and the target trade places, you face it, an enemy is dazed, a friend is not", async () => {
  for (const [type, dazed] of [["minecraft:zombie", true], ["minecraft:villager_v2", false], ["minecraft:cow", false]]) {
    const s = await caster("boogie_woogie"); const { W, p } = s; const e = W.spawn(type, { x: 3.5, y: 64, z: 12.5 }); aim(W, p, e); await cast(s, "clap"); assert.equal(at(p), "3.50 64.00 12.50", type); assert.equal(at(e), "0.50 64.00 0.50", type); assert.ok(p.getViewDirection().z < -.9, "looking away"); assert.equal(e.effects.has("minecraft:slowness"), dazed); assert.equal(W.$.damage.length, 0); clean(W);
  }
});
test("Clap: friends too, even with PvP off, because it does no harm", async () => {
  const s = await caster("boogie_woogie"); const { W, p } = s; const q = await W.join("Aoi", { x: .5, y: 64, z: 9.5 }); W.mc.world.gameRules.pvp = false; await W.run(20); await cast(s, "clap"); assert.equal(at(p), "0.50 64.00 9.50"); assert.equal(at(q), "0.50 64.00 0.50"); assert.equal(q.hp, 20); assert.equal(q.effects.size, 0); clean(W);
});
test("Clap: nobody there, too far, behind a wall, riding, or not a living thing: free of charge", async () => {
  const zombie = (W, z = 6) => W.spawn("minecraft:zombie", { x: .5, y: 64, z: z + .5 });
  for (const [name, set] of [["nobody", () => null], ["too far", (W) => zombie(W, 22)], ["behind a wall", (W) => { wall(W, 4); return zombie(W); }], ["a rider", (W) => { const e = zombie(W); e.mount = W.spawn("minecraft:cow", { x: .5, y: 64, z: 6.5 }); W.mc.gone(e.mount); return e; }], ["an armour stand", (W) => W.spawn("minecraft:armor_stand", { x: .5, y: 64, z: 6.5 })], ["an arrow", (W) => W.spawn("minecraft:arrow", { x: .5, y: 65, z: 6.5 })]]) {
    const s = await caster("boogie_woogie"); set(s.W); const before = at(s.p); assert.equal(await cast(s, "clap"), 0, name); await s.W.run(8); assert.equal(at(s.p), before, name); assert.ok(toastSeen(s.W, s.p, "no_target"), name); clean(s.W);
  }
});
test("Clap: both or neither, when one of them does not fit", async () => {
  // The caster stands in a niche one block wide: a ravager has no room there.
  const s = await caster("boogie_woogie"); const { W, p } = s; for (const x of [-1, 1]) for (let y = 64; y < 67; y++) block(W, x, y, 0); const big = W.spawn("minecraft:ravager", { x: .5, y: 64, z: 9.5 }); assert.equal(await cast(s, "clap"), 0); await W.run(8); assert.equal(at(p), "0.50 64.00 0.50"); assert.equal(at(big), "0.50 64.00 9.50"); assert.ok(toastSeen(W, p, "swap_blocked")); assert.equal(W.$.teleports.length, 0);
  // A silverfish in a gap one block high: the caster has no room there.
  const c = await caster("boogie_woogie"); for (let x = -2; x <= 2; x++) for (let z = 7; z <= 11; z++) block(c.W, x, 65, z); const small = c.W.spawn("minecraft:silverfish", { x: .5, y: 64, z: 7.2 }); aim(c.W, c.p, small); assert.equal(await cast(c, "clap"), 0); await c.W.run(8); assert.equal(at(c.p), "0.50 64.00 0.50"); assert.equal(at(small), "0.50 64.00 7.20"); assert.ok(toastSeen(c.W, c.p, "swap_blocked")); clean(c.W);
  // Over the void: nothing to land on.
  const v = await caster("boogie_woogie"); v.W.ov.ground = -1000; for (let x = -3; x <= 3; x++) for (let z = -3; z <= 3; z++) block(v.W, x, 63, z); const ghost = v.W.spawn("jjk:flyhead", { x: .5, y: 65, z: 10.5 }); aim(v.W, v.p, ghost); assert.equal(await cast(v, "clap"), 0); assert.equal(at(v.p), "0.50 64.00 0.50"); assert.equal(at(ghost), "0.50 65.00 10.50");
});
test("Clap: a bridge of slabs, glass or a village path is ground, the open void is not", async () => {
  for (const [floor, cost] of [["stone_block_slab", 10], ["glass", 10], ["oak_stairs", 10], ["grass_path", 10], ["oak_leaves", 10], ["air", 0]]) {
    const v = await caster("boogie_woogie"); v.W.ov.ground = -1000; for (let x = -3; x <= 3; x++) for (let z = -3; z <= 3; z++) block(v.W, x, 63, z); block(v.W, 0, 63, 10, `minecraft:${floor}`); const e = v.W.spawn("jjk:flyhead", { x: .5, y: 64, z: 10.5 }); aim(v.W, v.p, e);
    assert.equal(await cast(v, "clap"), cost, floor); await v.W.run(2); assert.equal(at(v.p), cost ? "0.50 64.00 10.50" : "0.50 64.00 0.50", floor); clean(v.W);
  }
});
test("Fake Clap: enemies close by turn round and stall; nobody moves, villagers do not care", async () => {
  const s = await caster("boogie_woogie"); const { W, p } = s; const a = W.spawn("minecraft:zombie", { x: .5, y: 64, z: 5 }), v = W.spawn("minecraft:villager_v2", { x: 2, y: 64, z: 4 }), far = W.spawn("minecraft:zombie", { x: .5, y: 64, z: 14 }); for (const e of [a, v, far]) e.rot = { x: 0, y: 170 }; const places = [p, a, v, far].map(at);
  assert.equal(await cast(s, "fake_clap"), 0); assert.deepEqual([p, a, v, far].map(at), places); const turned = (e) => Math.abs(((e.rot.y - 170 + 540) % 360) - 180); assert.ok(near(turned(a), 180, .1)); assert.equal(turned(v) + turned(far), 0); assert.ok(a.effects.has("minecraft:slowness")); assert.equal(v.effects.size + far.effects.size, 0); clean(W);
});
test("Partner Swap: the one you look at and the one next to you trade places, you stay", async () => {
  const s = await caster("boogie_woogie"); const { W, p } = s; const a = W.spawn("minecraft:zombie", { x: .5, y: 64, z: 10.5 }), b = W.spawn("minecraft:cow", { x: 4.5, y: 64, z: 1.5 }), c = W.spawn("minecraft:cow", { x: -9.5, y: 64, z: 1.5 }); assert.equal(await cast(s, "partner_swap"), 20); assert.equal(at(a), "4.50 64.00 1.50"); assert.equal(at(b), "0.50 64.00 10.50"); assert.equal(at(c), "-9.50 64.00 1.50"); assert.equal(at(p), "0.50 64.00 0.50"); clean(W);
  const alone = await caster("boogie_woogie"); const only = alone.W.spawn("minecraft:zombie", { x: .5, y: 64, z: 10.5 }); assert.equal(await cast(alone, "partner_swap"), 0); await alone.W.run(8); assert.ok(toastSeen(alone.W, alone.p, "no_partner")); assert.equal(at(only), "0.50 64.00 10.50");
  const tight = await caster("boogie_woogie"); const big = tight.W.spawn("minecraft:ravager", { x: .5, y: 64, z: 10.5 }), fish = tight.W.spawn("minecraft:silverfish", { x: 3.5, y: 64, z: .5 }); for (const z of [-1, 1]) block(tight.W, 3, 64, z); assert.equal(await cast(tight, "partner_swap"), 0); assert.equal(at(big), "0.50 64.00 10.50"); assert.equal(at(fish), "3.50 64.00 0.50"); clean(tight.W);
});

// ---------------------------------------------------------------- the pebble

/** Throws a pebble, waits, and swaps with it. */
async function pebble(s, { wait = 30, pitch = 0, yaw = 0 } = {}) { const { W, p } = s; W.look(p, yaw, pitch); const paid = [await cast(s, "pebble", { run: wait })]; const [stone] = mine(W, "jjk:pebble"); const lay = stone && { ...stone.loc }; W.resetLogs(); paid.push(await cast(s, "pebble")); return { paid, lay, stone }; }
test("Pebble: thrown for 5 CE, the second tap swaps for free, even with no energy left", async () => {
  const s = await caster("boogie_woogie"); const { W, p, st } = s; W.look(p, 0, 20); assert.equal(await cast(s, "pebble", { run: 60 }), 5); const [stone] = mine(W, "jjk:pebble"); const lay = at(stone); const before = W.tick; assert.equal(await cast(s, "pebble", { ce: 0 }), 0); assert.equal(at(p), lay); await W.run(8); assert.ok(!toastSeen(W, p, "no_ce", before)); assert.equal(mine(W, "jjk:pebble").length, 0); assert.ok(st().cooldowns.pebble > W.tick + 90); clean(W);
});
test("Pebble: on the floor, at a wall, in a corner, under a ceiling: you never end up inside a block", async () => {
  const scenes = { "the floor": [() => {}, 35, 0], "a wall": [(W) => wall(W, 6), 0, 0], "a corner": [(W) => { wall(W, 6); for (let z = 0; z < 6; z++) for (let y = 64; y < 69; y++) block(W, 4, y, z); }, 0, -35], "a low ceiling": [(W) => { for (let x = -6; x < 6; x++) for (let z = 3; z < 12; z++) block(W, x, 66, z); }, 10, 0], "a ledge": [(W) => { for (let x = -4; x < 5; x++) for (let z = 4; z < 9; z++) block(W, x, 64, z); }, 8, 0] };
  for (const [name, [build, pitch, yaw]] of Object.entries(scenes)) { const s = await caster("boogie_woogie"); build(s.W); const { lay } = await pebble(s, { pitch, yaw }); assert.ok(!inBlock(s.W, s.p), `${name}: stuck at ${at(s.p)}`); assert.ok(Math.hypot(s.p.loc.x - lay.x, s.p.loc.z - lay.z) < 1, `${name}: landed at ${at(s.p)}, the pebble lay at ${lay.x} ${lay.y} ${lay.z}`); assert.ok(s.p.loc.z > 2, name); clean(s.W); }
});
test("Pebble: in a gap one block high you do not fit, so nothing happens and it stays in play", async () => {
  const s = await caster("boogie_woogie"); const { W, p } = s; for (let x = -9; x < 10; x++) for (let z = 3; z < 20; z++) for (const y of [65, 66, 67]) block(W, x, y, z); W.look(p, 0, 30);
  await cast(s, "pebble", { run: 2 }); const [mineNow] = mine(W, "jjk:pebble"); mineNow.loc = { x: .5, y: 64, z: 9.5 }; mineNow.vel = { x: 0, y: 0, z: 0 }; mineNow.stuck = true; await W.run(20); const before = at(p); assert.equal(await cast(s, "pebble"), 0); assert.equal(at(p), before); await W.run(8); assert.ok(toastSeen(W, p, "swap_blocked")); assert.equal(mine(W, "jjk:pebble").length, 1); clean(W);
});
test("Pebble: over the void you stay where you are", async () => {
  const s = await caster("boogie_woogie"); const { W, p } = s; W.ov.ground = -1000; for (let x = -3; x <= 3; x++) for (let z = -3; z <= 3; z++) block(W, x, 63, z); await pebble(s, { wait: 14 }); await W.run(1); assert.equal(at(p), "0.50 64.00 0.50"); clean(W);
});
test("Pebble: gone after ten seconds, when you leave, and when you throw from another dimension", async () => {
  const s = await caster("boogie_woogie"); const { W, p, st } = s; W.look(p, 0, 30); await cast(s, "pebble", { run: 190 }); assert.equal(mine(W, "jjk:pebble").length, 1); await W.run(12); assert.equal(mine(W, "jjk:pebble").length, 0); assert.ok(st().cooldowns.pebble > W.tick, "and only then the cooldown");
  await W.run(130); await cast(s, "pebble", { run: 10 }); W.changeDim(p, "nether"); await W.run(5); assert.equal(await cast(s, "pebble", { run: 10 }), 5, "should throw a new one"); assert.equal(mine(W, "jjk:pebble").length, 1, "the old one is still there"); W.leave(p); await W.run(3); assert.equal(mine(W, "jjk:pebble").length, 0); clean(W);
});
test("swaps: 300 random caves, never inside a block and never half a swap", async () => {
  const s = await caster("boogie_woogie"); const { W, p, st } = s; W.$.record = true; let done = 0, refused = 0;
  for (let i = 0; i < 300; i++) {
    W.ov.blocks.clear(); for (let x = -9; x <= 9; x++) for (let y = 64; y < 69; y++) for (let z = -9; z <= 9; z++) if (Math.random() < .22) block(W, x, y, z);
    for (let y = 64; y < 66; y++) block(W, 0, y, 0, "minecraft:air"); const x = Math.floor(Math.random() * 15) - 7, z = Math.floor(Math.random() * 15) - 7; if (!x && !z) continue; block(W, x, 64, z, "minecraft:air"); if (Math.random() < .7) block(W, x, 65, z, "minecraft:air");
    p.loc = { x: .5, y: 64, z: .5 }; p.vel = { x: 0, y: 0, z: 0 }; const low = W.ov.solidAt({ x, y: 65, z }); const e = W.spawn(low ? "minecraft:silverfish" : "minecraft:zombie", { x: x + .5, y: 64, z: z + .5 }); aim(W, p, e); st().cooldowns = {}; const paid = await cast(s, "clap");
    const moved = at(p) !== "0.50 64.00 0.50"; assert.ok(!inBlock(W, p), `cave ${i}: stuck at ${at(p)}`); if (moved) { done++; assert.equal(at(e), "0.50 64.00 0.50"); } else { refused++; assert.equal(at(e), `${(x + .5).toFixed(2)} 64.00 ${(z + .5).toFixed(2)}`); assert.equal(paid, 0); } W.mc.gone(e); await W.run(1);
  }
  assert.ok(done > 30 && refused > 30, `${done} swaps, ${refused} refusals: the caves prove nothing`); clean(W);
});

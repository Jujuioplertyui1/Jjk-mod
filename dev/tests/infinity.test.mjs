/** Infinity: whatever comes gets slower and slower and never arrives. */
import test from "node:test";
import { solo, assert, near, clean, toastSeen } from "./helpers.mjs";

const ITEM = { infinity: "jjk:infinity" };
const HOLD = 1.8, NEVER_CLOSER = 1.5; // where shots hang, and what nothing may pass
/** Middle of the body, like bodyCentre() in space.js. */
const middle = (e) => { const h = e.getHeadLocation(); return { x: e.loc.x, y: e.loc.y + (h.y - e.loc.y) * .55, z: e.loc.z }; };
const apart = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
const flat = (a, b) => Math.hypot(a.loc.x - b.loc.x, a.loc.z - b.loc.z);
const touched = (W, p) => W.$.touched.filter((t) => t.id === p.id);

/** A caster with Infinity up, unless told otherwise, and an archer far away who owns the shots. */
async function caster({ on = true, ...o } = {}) {
  const s = await solo({ grade: 2, ...o }); const archer = s.W.spawn("minecraft:skeleton", { x: .5, y: 64, z: 40 });
  if (on) { s.W.use(s.p, ITEM.infinity); await s.W.run(2); assert.equal(s.st().infinity, true); }
  return { ...s, archer };
}
/** A shot straight at the body from this far away. */
function shootAt(W, p, owner, type, distance, speed, angle = 0) {
  const c = middle(p), dir = { x: Math.sin(angle), z: Math.cos(angle) };
  return W.shoot(type, { x: c.x + dir.x * distance, y: c.y, z: c.z + dir.z * distance }, { x: -dir.x * speed, y: 0, z: -dir.z * speed }, owner);
}
/**
 * Lets a mob walk (or fly) at the caster the way the game moves it: a steady push against friction. Returns the closest it came.
 * Speeds are blocks per tick: a zombie does 0.12, a baby zombie or vindicator 0.27. `immune` ones shrug off slowness.
 */
async function march(W, mob, p, { speed = .12, ticks = 200, immune = false } = {}) {
  let closest = Infinity;
  for (let i = 0; i < ticks; i++) {
    const d = flat(mob, p) || 1, slow = immune ? 0 : (mob.effects.get("minecraft:slowness")?.amplifier ?? -1) + 1, v = d < .8 ? 0 : speed * Math.max(0, 1 - .15 * slow);
    for (const a of ["x", "z"]) mob.vel[a] += (p.loc[a] - mob.loc[a]) / d * v * .4; // what the mock's ground friction of 0.6 takes away again
    await W.run(1); closest = Math.min(closest, flat(mob, p));
  }
  return closest;
}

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
test("Infinity: a shot only gets slower, hangs in front of the body, then falls", async () => {
  for (const [distance, speed] of [[1.7, 1.6], [3, 3], [8, 1.6], [8, 3], [15, 3]]) {
    const { W, p, archer } = await caster(); const arrow = shootAt(W, p, archer, "minecraft:arrow", distance, speed); const label = `${distance} away at ${speed}`;
    let last = Infinity, closest = Infinity, hung = 0;
    for (let i = 0; i < 95; i++) {
      await W.run(1); const v = Math.hypot(arrow.vel.x, arrow.vel.y, arrow.vel.z), d = apart(arrow.loc, middle(p)); closest = Math.min(closest, d);
      if (d < 9) { assert.ok(v <= last + 1e-6, `${label}: faster again at ${d}`); last = v; } if (v < .03) hung++;
    }
    assert.ok(closest > NEVER_CLOSER && closest < HOLD + .6, `${label}: hangs at ${closest}`); assert.ok(hung > 30, `${label}: still for ${hung} ticks`); assert.ok(arrow.loc.y > 64.5, `${label}: fell early`);
    await W.run(60); assert.ok(arrow.loc.y < 64.4, `${label}: still in the air at ${arrow.loc.y}`); assert.equal(touched(W, p).length, 0); assert.equal(p.hp, 20); clean(W);
  }
});
test("Infinity: the same shots hit without it", async () => {
  for (const [distance, speed] of [[1.7, 1.6], [8, 3], [15, 3]]) { const { W, p, archer } = await caster({ on: false }); shootAt(W, p, archer, "minecraft:arrow", distance, speed); await W.run(20); assert.equal(touched(W, p).length, 1); assert.ok(p.hp < 20); }
});
test("Infinity: fire, homing shots, flasks and acid go out in the air instead of falling", async () => {
  for (const type of ["minecraft:small_fireball", "minecraft:wither_skull", "minecraft:shulker_bullet", "minecraft:splash_potion", "jjk:acid_spit"]) {
    const { W, p, archer } = await caster(); const shot = shootAt(W, p, archer, type, 7, .9); let lowest = shot.loc.y; const start = shot.loc.y;
    for (let i = 0; i < 100 && !shot.gone; i++) { await W.run(1); lowest = Math.min(lowest, shot.loc.y); }
    assert.ok(shot.gone, `${type} is still there`); assert.ok(near(lowest, start, .05), `${type} sank to ${lowest}`); assert.equal(touched(W, p).length, 0);
    assert.equal([...W.$.entities.values()].filter((e) => e.typeId === "jjk:acid_puddle").length, 0); clean(W);
  }
});
test("Infinity: leaves alone what is yours, what is not aimed at you and what is stuck", async () => {
  const { W, p, archer } = await caster(); const own = W.shoot("minecraft:arrow", { x: .5, y: 65.5, z: 1.5 }, { x: 0, y: 0, z: 1 }, p), back = W.shoot("minecraft:arrow", { x: .5, y: 65.5, z: 6 }, { x: 0, y: 0, z: -1 }, p);
  const past = W.shoot("minecraft:arrow", { x: 5, y: 65.5, z: 9 }, { x: 0, y: 0, z: -1.5 }, archer), stuck = W.shoot("minecraft:arrow", { x: 3, y: 64.05, z: 3 }, { x: 0, y: 0, z: 0 }, archer); stuck.stuck = true;
  await W.run(4); assert.ok(own.vel.z > .9 && back.vel.z < -.9 && past.vel.z < -1.4, "slowed"); for (const a of [own, back, past, stuck]) assert.ok(a.gravity > 0, "weightless"); clean(W);
});
test("Infinity: walking into hanging arrows pushes them ahead", async () => {
  const { W, p, archer } = await caster(); const arrows = [-.5, 0, .5].map((a) => shootAt(W, p, archer, "minecraft:arrow", 8, 1.6, a)); await W.run(40);
  let closest = Infinity; for (let i = 0; i < 50; i++) { p.loc.z += .28; await W.run(1); for (const a of arrows) if (!a.gone) closest = Math.min(closest, apart(a.loc, middle(p))); }
  assert.ok(closest > 1.2, `came within ${closest}`); assert.equal(touched(W, p).length, 0); clean(W);
});
test("Infinity: never more than 16 in the air; the oldest falls first", async () => {
  const { W, p, archer } = await caster(); const all = []; for (let i = 0; i < 24; i++) { all.push(shootAt(W, p, archer, "minecraft:arrow", 8, 1.6, i * Math.PI / 12)); await W.run(1); }
  await W.run(12); const up = all.map((a) => !a.gone && a.gravity === 0); assert.equal(up.filter(Boolean).length, 16); assert.ok(up.slice(0, 8).every((x) => !x), "the first eight should have been let go"); assert.equal(touched(W, p).length, 0); clean(W);
});
test("Infinity: however it ends, everything is let go and nothing keeps running", async () => {
  const ends = {
    "switched off": (W, p) => W.use(p, ITEM.infinity), "ran dry": (W, p) => { W.st(p).ce = .1; }, died: (W, p) => W.die(p), "left the game": (W, p) => W.leave(p), "changed dimension": (W, p) => W.changeDim(p, "nether"),
    "changed technique": (W, p) => { W.st(p).lastHitTick = -1e5; W.abilities.changeTechnique(p.$h, "shrine"); },
  };
  for (const [how, end] of Object.entries(ends)) {
    const { W, p, st, archer } = await caster({ on: false }); await W.join("Witness", { x: 6, y: 64, z: 6 }); await W.run(30); const idle = W.mc.timerCount().intervals; W.use(p, ITEM.infinity); await W.run(30);
    const arrows = [0, 1, 2].map((a) => shootAt(W, p, archer, "minecraft:arrow", 7, 1.6, a)); await W.run(25); for (const a of arrows) assert.equal(a.gravity, 0, "not caught");
    assert.ok(W.mc.timerCount().intervals > idle); const mine = st(); end(W, p); await W.run(4); assert.equal(mine.infinity, false, how); for (const a of arrows) assert.ok(a.gone || a.gravity > 0, `${how}: an arrow stays weightless`);
    await W.run(20); assert.equal(W.mc.timerCount().intervals, idle, `${how}: a loop keeps running`); clean(W);
  }
});
test("Infinity: enemies wade, and stop out of reach", async () => {
  // [type, how far its middle must stay away, how it moves]
  for (const [type, room, o] of [["minecraft:zombie", 2.1], ["minecraft:zombie", 2.1, { speed: .27 }], ["minecraft:husk", 1.95, { immune: true }], ["minecraft:creeper", 3.4], ["minecraft:ravager", 2.6, { speed: .2 }], ["jjk:flyhead", 1.8, { speed: .3, immune: true }]]) {
    const { W, p } = await caster(); const e = W.spawn(type, { x: .5, y: 64, z: 9 }); const closest = await march(W, e, p, o); assert.ok(closest >= room, `${type} came within ${closest.toFixed(2)}`); assert.ok(closest < room + 1.2, `${type} stops as early as ${closest.toFixed(2)}`);
    assert.ok(near(e.loc.y, 64, .1), `${type} was lifted to ${e.loc.y}`); clean(W);
    const q = await caster({ on: false }); const f = q.W.spawn(type, { x: .5, y: 64, z: 9 }); assert.ok(await march(q.W, f, q.p, o) < 1.2, `${type} does not even get there without Infinity: the test proves nothing`);
  }
});
test("Infinity: an enemy that already stands on your toes is pushed out", async () => {
  for (const z of [.5, 1.3]) { const { W, p } = await caster({ on: false }); const e = W.spawn("minecraft:zombie", { x: .5, y: 64, z }); W.use(p, ITEM.infinity); await W.run(40); assert.ok(flat(e, p) >= 2, `still ${flat(e, p)} away`); assert.ok(near(e.loc.y, 64, .1)); clean(W); }
});
test("Infinity: villagers, animals and pets come and go, until they bite", async () => {
  const { W, p } = await caster(); const wolf = W.spawn("minecraft:wolf", { x: .5, y: 64, z: 5 }), friend = W.spawn("minecraft:villager_v2", { x: 3, y: 64, z: .5 }); W.spawn("minecraft:armor_stand", { x: -1, y: 64, z: 1 });
  assert.ok(await march(W, wolf, p, { ticks: 60 }) < 1.2, "a wolf that means no harm is held back"); await march(W, friend, p, { ticks: 30 }); assert.ok(flat(friend, p) < 1.2); assert.equal(friend.effects.size + wolf.effects.size, 0);
  W.attack(wolf, p, 4); assert.equal(p.hp, 20); const kept = []; for (let blow = 1; blow <= 8; blow++) { await W.run(40); kept.push(flat(wolf, p)); W.attack(wolf, p, 4); }
  assert.ok(kept[0] >= 2.6, `an angry wolf is still ${kept[0]} away`); assert.ok(kept[1] >= 3.1, "a longer reach is not learned"); assert.ok(kept[7] >= 4.1 && kept[7] < 5, `pushed out to ${kept[7]}`); assert.equal(p.hp, 20); clean(W);
});
test("Infinity: costs 4 CE per second and nothing comes back meanwhile", async () => { const { W, st } = await caster(); await W.run(20); const c = st().ce; await W.run(200); assert.ok(near(c - st().ce, 40, .5), `${c - st().ce} in 10 s`); });
test("Infinity: cheap, also with ten enemies and ten arrows around", async () => {
  const { W, p, archer } = await caster(); for (let i = 0; i < 10; i++) W.spawn("minecraft:zombie", { x: 3 + (i % 5), y: 64, z: 1 + i }); for (let i = 0; i < 10; i++) shootAt(W, p, archer, "minecraft:arrow", 7, 1.6, i * .6); await W.run(20);
  const q = W.$.counts.queries; await W.run(200); const per = (W.$.counts.queries - q) / 200; assert.ok(per <= 1.6, `${per} area queries per tick`); clean(W);
});
test("Infinity: goes up in the middle of a charge, and two casters side by side do not fight over arrows", async () => {
  const s = await solo({ grade: 3 }); s.W.use(s.p, "jjk:hollow_purple"); await s.W.run(5); s.W.use(s.p, ITEM.infinity); await s.W.run(2); assert.equal(s.st().infinity, true); assert.ok(s.st().casting); clean(s.W);
  const { W, p, archer } = await caster(); const q = await W.join("Yuta", { x: 2, y: 64, z: .5 }); W.grade(q, 2); W.use(q, ITEM.infinity); await W.run(2); for (let i = 0; i < 6; i++) shootAt(W, i % 2 ? p : q, archer, "minecraft:arrow", 8, 1.6, i - 2); await W.run(160);
  assert.equal(touched(W, p).length + touched(W, q).length, 0); assert.equal(p.hp + q.hp, 40); W.leave(p); await W.run(5); for (const a of W.$.entities.values()) assert.ok(a.typeId !== "minecraft:arrow" || a.gravity > 0 || a.stuck); clean(W);
});

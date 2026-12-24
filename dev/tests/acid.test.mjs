/** The Flyheads' acid: the wind-up, the glob on its way, and what it leaves on the ground. */
import test from "node:test";
import { solo, assert, clean, dealtTo, near } from "./helpers.mjs";

const of = (W, type) => [...W.$.entities.values()].filter((e) => e.typeId === `jjk:${type}`);
/** What the timers of the entity file do, since the mock does not play them for creatures: calm down after the last spit, then ask for the next. */
const wants = (W, fly) => { if (fly.props.get("jjk:mood") > 3) fly.event("jjk:recover"); W.mc.fire("dataDrivenEntityTrigger", () => ({ entity: fly.$h, eventId: "jjk:want_spit", getModifiers: () => [] })); W.mc.flush(); };
/** A player at 0,64,0 and a Flyhead at that distance in front of them. */
async function duel(distance = 8, o = {}) {
  const s = await solo(o); const { W } = s; const fly = W.spawn("jjk:flyhead", { x: .5, y: 64.8, z: .5 + distance }); fly.rot = { x: 0, y: 180 }; await W.run(2); W.resetLogs(); return { ...s, fly };
}

test("acid: it gulps for 14 ticks where you can see it, then the glob costs 2 HP and slows you", async () => {
  const { W, p, fly } = await duel(); const t = W.tick; wants(W, fly); await W.run(12); assert.equal(of(W, "acid_spit").length, 0); assert.equal(p.hp, 20);
  let born; for (let i = 0; i < 40 && of(W, "acid_puddle").length + (born && !of(W, "acid_spit").length ? 1 : 0) === 0; i++) { await W.run(1); if (!born && of(W, "acid_spit").length) born = W.tick - t; }
  assert.ok(born >= 14 && born <= 16, `spat after ${born}`); assert.deepEqual(dealtTo(W, p).map((d) => d.dealt), [2]); assert.equal(p.effects.get("minecraft:slowness")?.amplifier, 1); assert.equal(of(W, "acid_spit").length, 0, "used up"); clean(W);
});
test("acid: a step aside is enough, and the puddle hurts only who stands in it", async () => {
  const { W, p, fly } = await duel(); wants(W, fly); await W.run(16); assert.equal(of(W, "acid_spit").length, 1); p.loc.x += 3; await W.run(25); assert.equal(p.hp, 20); assert.equal(of(W, "acid_spit").length, 0);
  const [pool] = of(W, "acid_puddle"); assert.ok(pool, "no puddle"); assert.ok(near(pool.loc.y, 64, .05)); await W.run(20); assert.equal(p.effects.has("minecraft:slowness"), false); p.loc = { ...pool.loc }; await W.run(12); assert.ok(p.effects.has("minecraft:slowness"), "standing in acid"); await W.run(60); assert.equal(of(W, "acid_puddle").length, 0, "dried up"); clean(W);
});
test("acid: it flies on through another Flyhead without hurting it", async () => {
  const { W, p, fly } = await duel(8); const mate = W.spawn("jjk:flyhead", { x: .5, y: 65.1, z: 4.5 });
  await W.run(1); W.resetLogs(); wants(W, fly); await W.run(40);
  assert.ok(W.$.touched.some((x) => x.id === mate.id), "the glob has to meet the one in between, or this proves nothing"); assert.equal(mate.hp, mate.maxHp); assert.deepEqual(dealtTo(W, p).map((d) => d.dealt), [2]); clean(W);
});
test("acid: hit it while it gulps and it chokes instead", async () => {
  const { W, p, fly } = await duel(3); wants(W, fly); await W.run(6); const hp = fly.hp; W.attack(p, fly, 1); await W.run(30); assert.equal(hp - fly.hp, 1 + W.config.ACID.chokeDamage); assert.equal(of(W, "acid_spit").length, 0); assert.equal(p.hp, 20); clean(W);
});
test("acid: one spit at a time, none at a wall, at a creative player or at arm's length", async () => {
  const { W, p, fly } = await duel(8); const second = W.spawn("jjk:flyhead", { x: 3.5, y: 64.8, z: 7 }); wants(W, fly); wants(W, second); await W.run(18); assert.equal(of(W, "acid_spit").length, 1);
  await W.run(80); p.hp = 20; W.resetLogs(); for (const before of [() => { p.gameMode = "Creative"; }, () => { p.gameMode = "Survival"; fly.loc = { x: .5, y: 64.8, z: 1.7 }; }, () => { fly.loc = { x: .5, y: 64.8, z: 8.5 }; for (let y = 64; y < 68; y++) for (let x = -3; x < 4; x++) W.mc.dimRaw("overworld").edit(x, y, 5, "minecraft:stone"); }]) { before(); wants(W, fly); let globs = 0; for (let i = 0; i < 30; i++) { await W.run(1); globs += of(W, "acid_spit").length; } assert.equal(globs, 0, before.toString().slice(0, 60)); assert.equal(p.hp, 20); }
  for (let y = 64; y < 68; y++) for (let x = -3; x < 4; x++) W.mc.dimRaw("overworld").edit(x, y, 5, "minecraft:air"); wants(W, fly); await W.run(16); assert.equal(of(W, "acid_spit").length, 1, "with the wall gone it can"); clean(W);
});
test("acid: never more than six puddles, and a glob that meets nothing goes after 12 seconds", async () => {
  const { W, p, fly } = await duel(8); p.loc.x += 30; for (let i = 0; i < 9; i++) { const g = W.shoot("jjk:acid_spit", { x: .5 + i * 3, y: 68, z: 20 }, { x: 0, y: 0, z: .1 }, fly); g.gravity = .3; } await W.run(12); assert.equal(of(W, "acid_puddle").length, W.config.ACID.maxPuddles);
  const lost = W.shoot("jjk:acid_spit", { x: .5, y: 100, z: 20 }, { x: 0, y: 0, z: 0 }, fly); lost.gravity = 0; await W.run(239); assert.equal(lost.gone, false); await W.run(4); assert.equal(lost.gone, true); assert.equal(of(W, "acid_puddle").length, 0); clean(W);
});

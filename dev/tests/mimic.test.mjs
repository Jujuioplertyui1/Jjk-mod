/**
 * The Mimic: it hides, it cheats, and it gets caught. Every attack lands, every attack can be beaten, and nothing is left when it breaks off.
 *   node --test dev/tests/mimic.test.mjs
 */
import test from "node:test";
import { readFileSync } from "node:fs";
import { assert, checkEffects, checkEffectsAnywhere, clean, dealtTo, lang, solo } from "./helpers.mjs";
import { ROOT } from "./mock/packdata.mjs";
import { MIMIC as M } from "../../JJK_BP/scripts/config.js";

const json = (path) => JSON.parse(readFileSync(`${ROOT}/${path}`, "utf8"));
const file = json("JJK_BP/entities/mimic.json")["minecraft:entity"];
const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const mood = (e) => e.props.get("jjk:mood");
const mind = (W, e) => W.brain.mindOf(e.$h);
const doing = (W, e, name) => W.brain.isDoing(mind(W, e), name);
const heard = (W, id, from = 0) => W.$.sounds.filter((s) => s.id === `jjk.mimic_${id}` && s.tick >= from);
const shells = (W) => [...W.$.entities.values()].filter((e) => e.typeId === "jjk:mimic_shell" && !e.gone);
const things = (W) => [...W.$.entities.values()].filter((e) => e.typeId === "minecraft:item" && !e.gone);
const onGrid = (e) => { for (const a of ["x", "z"]) assert.ok(Math.abs(e.loc[a] - Math.floor(e.loc[a]) - .5) < 1e-6, `${a} ${e.loc[a]} is off the grid`); assert.equal(Math.abs(e.rot.y % 90), 0, `turned ${e.rot.y}`); };
/** Night, somebody at 0.5 64 0.5 who looks along +Z, and the Mimic somewhere on the flat. */
async function stage(x, z, o = {}) {
  const S = await solo({ grade: 3, ...o }), { W, p } = S; W.$.timeOfDay = 18000; W.ov.light = W.ov.sky = 4; W.$.creatureTimers = true; W.st(p).settings.ambience = false;
  const e = W.spawn("jjk:mimic", { x, y: 64, z }); await W.run(1); return { ...S, e };
}
/** Runs until something is true, and says after how many ticks. */
async function until(W, what, most = 400) { for (let i = 0; i <= most; i++) { if (what()) return i; await W.run(1); } assert.fail(`never happened: ${what}`); }
const wake = async (W, e) => { e.event("jjk:wake"); mind(W, e).data.tongueAt = 0; await W.run(1); };

test("a chest stands where a chest would stand, and nobody is told that it is one", async () => {
  const { W, e, st } = await stage(3.2, 5.9); onGrid(e); assert.equal(mood(e), 0); W.look(W.$.players.values().next().value, -30); await W.run(100);
  assert.deepEqual([e.loc.x, e.loc.z], [3.5, 5.5]); assert.ok(!Object.hasOwn(st().journal, "jjk:mimic"), "the journal gave it away"); clean(W);
});

test("put down anywhere and turned anyhow, it stands square in the middle of a block", async () => {
  for (const [x, z, yaw] of [[3.2, 5.9, 37], [-2.01, 4.99, -140], [.99, 7.01, 200], [-6.5, -3.5, 90]]) {
    const { W, p } = await stage(20.5, 20.5), h = W.ov.$h.spawnEntity("jjk:mimic", { x, y: 64, z }, { initialRotation: yaw }), e = W.$.entities.get(h.id); await W.run(6); onGrid(e);
    assert.deepEqual([Math.floor(e.loc.x), Math.floor(e.loc.z)], [Math.floor(x), Math.floor(z)], "another block"); assert.ok(Math.abs((e.rot.y - yaw + 540) % 360 - 180) <= 45, `turned from ${yaw} to ${e.rot.y}`);
    W.look(p, 180); p.loc = { x: x + 10, y: 64, z }; e.rot.y = 21; mind(W, e).data.creepAt = 0; await until(W, () => e.rot.y % 90 === 0, 20); clean(W); // something turned it
  }
});

test("while nobody looks it looks out, and it is shut again before you have turned round", async () => {
  const { W, p, e } = await stage(.5, 5.5), peeks = () => e.props.get("jjk:peek") === 1; mind(W, e).data.creepAt = 1e9; W.look(p, 0); await W.run(M.peek.after * 3); assert.ok(!peeks(), "it stared back"); assert.equal(heard(W, "tock").length, 0);
  W.look(p, 180); const wait = await until(W, peeks, M.peek.after + 10); assert.ok(wait >= M.peek.after - 5, `after ${wait}`); await W.run(60); assert.ok(peeks()); onGrid(e); assert.equal(mood(e), 0); assert.equal(heard(W, "tock").length, 0);
  W.look(p, 0); assert.ok(await until(W, () => !peeks(), 10) <= 6, "too slow"); assert.equal(heard(W, "tock").length, 1); clean(W);
  W.look(p, 180); await until(W, peeks, 60); mind(W, e).data.creepAt = 0; p.loc = { x: .5, y: 64, z: -6.5 }; await until(W, () => doing(W, e, "creep"), 20); assert.ok(!peeks(), "it peeks as it hops"); await until(W, () => mood(e) === 0, 20); assert.ok(!peeks()); await W.run(10); assert.ok(!peeks(), "not at once again"); clean(W);
  const B = await stage(.5, 5.5); B.e.event("jjk:dress"); B.W.look(B.p, 180); await B.W.run(M.peek.after * 3); assert.equal(B.e.props.get("jjk:peek"), 0, "a man has no lid"); clean(B.W);
});

test("red light, green light: nearer while nobody looks, still as wood when somebody does", async () => {
  const { W, p, e } = await stage(1.5, 14.5); W.look(p, 180); const hops = []; let last = { ...e.loc };
  for (let i = 0; i < 1600; i++) { await W.run(1); if (mood(e) === 0 && flat(last, e.loc) > .01) { hops.push(flat(last, e.loc)); onGrid(e); last = { ...e.loc }; } }
  assert.ok(hops.length >= 7 && hops.every((h) => Math.abs(h - 1) < 1e-6), `hops ${hops}`); assert.equal(heard(W, "scrape").length, hops.length, "every hop can be heard");
  const near = flat(e.loc, p.loc); assert.ok(near <= M.creep.near + 1 && near >= M.creep.near - 1, `stopped at ${near}`);
  // watched, it does not move at all
  e.loc = { x: .5, y: 64, z: 12.5 }; W.look(p, 0); await W.run(600); assert.deepEqual(e.loc, { x: .5, y: 64, z: 12.5 });
  // caught in the middle of a hop
  W.look(p, 180); mind(W, e).data.creepAt = 0; await until(W, () => doing(W, e, "creep")); await W.run(3); W.look(p, 0); await W.run(1); onGrid(e); assert.equal(mood(e), 0); assert.ok(!doing(W, e)); clean(W);
});

test("it never hops where a chest could not stand", async () => {
  const { W, p, e } = await stage(.5, 10.5); W.look(p, 180); for (const x of [-2, -1, 0, 1, 2]) for (const y of [64, 65]) W.ov.blocks.set(`${x},${y},9`, "minecraft:stone");
  for (let i = 0; i < 900; i++) { await W.run(1); assert.ok(e.loc.z > 10.4, "through a wall"); } W.ov.blocks.set("1,63,10", "minecraft:air"); clean(W);
});

test("somebody turns their back to it: a creak, and twelve ticks to do something about it", async () => {
  for (const how of ["stays", "leaves", "looks"]) {
    const { W, p, e } = await stage(.5, 2.5); W.look(p, how === "looks" ? 0 : 180);
    if (how === "looks") { await W.run(200); assert.equal(mood(e), 0, "it only takes the careless"); continue; }
    const wait = await until(W, () => doing(W, e, "spring"), 60), t = W.tick; assert.ok(wait >= M.spring.patience - 1, `after ${wait}`); assert.equal(heard(W, "creak").length, 1); await W.run(M.spring.hit - 2);
    assert.equal(dealtTo(W, p).length, 0, "bit before its time"); if (how === "leaves") p.loc = { x: .5, y: 64, z: -1.5 }; await W.run(4);
    assert.deepEqual(dealtTo(W, p).map((d) => [d.full ?? d.dealt, d.tick - t]), how === "stays" ? [[M.spring.damage, M.spring.hit]] : []); await until(W, () => mood(e) === 3, 40); clean(W);
  }
});

test("opened: it has your hand, for a moment, and a blow makes it let go", async () => {
  for (const how of ["waits", "hits", "creative", "leaves"]) {
    const { W, p, e } = await stage(.5, 2.5); if (how === "creative") p.gameMode = "Creative"; W.tap(p, e); await W.run(1 + M.grip.hit); await W.run(1); assert.equal(mood(e), 11);
    if (how === "creative") { assert.equal(dealtTo(W, p).length, 0); assert.ok(!p.effects.has("slowness")); continue; }
    assert.deepEqual(dealtTo(W, p).map((d) => d.full ?? d.dealt), [M.grip.damage]); assert.ok(p.effects.has("slowness"), "slow");
    if (how === "hits") { W.attack(p, e, 3); assert.ok(!p.effects.has("slowness"), "still held"); assert.equal(mood(e), 3); }
    if (how === "leaves") { p.loc = { x: .5, y: 64, z: -9 }; await W.run(2); assert.ok(!p.effects.has("slowness")); }
    if (how === "waits") { await W.run(M.grip.hold - 3); assert.ok(p.effects.has("slowness")); await W.run(4); assert.ok(!p.effects.has("slowness"), "held for too long"); }
    await until(W, () => mood(e) === 3, 60); clean(W);
  }
});

test("tapped with nothing that could hurt it: that opens it, as a tap on a phone would", async () => {
  const { W, p, e } = await stage(.5, 2.5); W.attack(p, e, 1); await W.run(M.grip.hit + 2); assert.equal(mood(e), 11, "not opened"); assert.equal(heard(W, "shriek").length, 0);
  assert.deepEqual(dealtTo(W, p).map((d) => d.full ?? d.dealt), [M.grip.damage]); await until(W, () => mood(e) === 3, 60); clean(W);
});

test("found out: two seconds on its back, and every blow counts half again", async () => {
  for (const guise of ["chest", "villager"]) {
    const { W, p, e } = await stage(.5, 3.5); if (guise === "villager") { e.event("jjk:dress"); assert.equal(e.props.get("jjk:guise"), 1); assert.equal(mood(e), 0); }
    W.attack(p, e, 6); assert.equal(mood(e), 8); assert.equal(e.props.get("jjk:guise"), 0); assert.equal(heard(W, "shriek").length, 1); assert.equal(heard(W, "rip").length, guise === "villager" ? 1 : 0);
    assert.equal([e.comps()["minecraft:damage_sensor"].triggers].flat().at(-1).damage_multiplier, 1.5); await W.run(M.caught.length - 3); assert.equal(mood(e), 8); assert.equal(dealtTo(W, p).length, 0, "it bit while it was down");
    await W.run(8); assert.equal(mood(e), 3); clean(W);
  }
});

test("an emerald: it cannot leave it alone, and chokes on it", async () => {
  const { W, e } = await stage(.5, 6.5); const drop = (n = 3) => W.ov.$h.spawnItem(new W.mc.ItemStack("minecraft:emerald", n), { x: 2.5, y: 64, z: 6.5 }); const lying = () => things(W).reduce((sum, t) => sum + t.item.amount, 0);
  drop(); await until(W, () => doing(W, e, "lick"), 10); await W.run(M.treat.swallow + 1); assert.equal(e.props.get("jjk:purse"), 1); assert.equal(lying(), 2, "it takes one"); await W.run(40); assert.equal(mood(e), 10); assert.ok(heard(W, "choke").length >= 3);
  assert.equal([e.comps()["minecraft:damage_sensor"].triggers].flat().at(-1).damage_multiplier, 1.5); await until(W, () => mood(e) === 3, 60); await W.run(200); assert.equal(lying(), 2, "not again so soon"); await until(W, () => doing(W, e, "lick"), 300); clean(W);
  const B = await stage(.5, 6.5); const item = B.W.ov.$h.spawnItem(new B.W.mc.ItemStack("minecraft:emerald"), { x: 2.5, y: 64, z: 6.5 }); await until(B.W, () => doing(B.W, B.e, "lick"), 10); item.remove(); await B.W.run(M.treat.swallow + 1);
  assert.equal(mood(B.e), 3, "nothing to choke on"); assert.equal(B.e.props.get("jjk:purse"), 0); clean(B.W);
  const C = await stage(.5, 6.5); C.W.ov.$h.spawnItem(new C.W.mc.ItemStack("minecraft:diamond"), { x: 2.5, y: 64, z: 6.5 }); await C.W.run(60); assert.equal(mood(C.e), 0, "only emeralds"); clean(C.W);
});

test("the tongue: down the lane it showed, and the jaws after it", async () => {
  for (const how of ["stands", "steps aside", "gets out of the jaws", "hides behind another"]) {
    const { W, p, e } = await stage(.5, 7.5); await wake(W, e); await until(W, () => doing(W, e, "tongue"), 60); const t = W.tick; const golem = how === "hides behind another" ? W.spawn("minecraft:villager_v2", { x: .5, y: 64, z: 4.5 }) : undefined;
    await W.run(M.tongue.hit - 2); assert.equal(dealtTo(W, p).length, 0); if (how === "steps aside") p.loc.x += 1.6; W.$.impulses.length = 0; await W.run(3); const pulled = W.$.impulses.filter((i) => i.id === p.id);
    if (how === "steps aside" || golem) { assert.equal(dealtTo(W, p).length, 0); assert.equal(pulled.length, 0); await W.run(20); assert.equal(dealtTo(W, p).length, 0); if (golem) assert.ok(dealtTo(W, golem).length > 0, "the first body in the lane"); clean(W); continue; }
    assert.deepEqual(dealtTo(W, p).map((d) => [d.full ?? d.dealt, d.tick - t]), [[M.tongue.damage, M.tongue.hit]]); assert.ok(pulled.length === 1 && p.vel.z > .2, `pulled the wrong way ${JSON.stringify(p.vel)}`);
    p.vel = { x: 0, y: 0, z: 0 }; p.loc = { x: .5, y: 64, z: how === "stands" ? 6 : 3 }; await W.run(M.tongue.jaws.hit - M.tongue.hit + 2);
    assert.deepEqual(dealtTo(W, p, t + 16).map((d) => [d.full ?? d.dealt, d.tick - t]), how === "stands" ? [[M.tongue.jaws.damage, M.tongue.jaws.hit]] : []); await until(W, () => mood(e) === 3, 40); clean(W);
  }
});

test("the tongue stops at a wall, and is not used up close, from afar or from another floor", async () => {
  const { W, p, e } = await stage(.5, 7.5); for (const x of [-1, 0, 1]) for (const y of [64, 65, 66]) W.ov.blocks.set(`${x},${y},4`, "minecraft:stone"); await wake(W, e); await W.run(120); assert.equal(heard(W, "lash").length, 0, "it cannot see through a wall"); clean(W);
  for (const [x, y, z] of [[.5, 64, 2.5], [.5, 64, 13.5], [.5, 69, 7.5]]) { const B = await stage(x, z); B.e.loc.y = y; await wake(B.W, B.e); B.e.loc.y = y; for (let i = 0; i < 60; i++) { B.e.loc = { x, y, z }; await B.W.run(1); } assert.equal(heard(B.W, "lash").length, 0, `${[x, y, z]}`); }
  assert.ok(p);
});

/** Hurt enough for the shell game, and the game has begun. */
async function game(share, o) {
  const S = await stage(.5, 6.5, o), { W, e } = S; await wake(W, e); mind(W, e).data.tongueAt = 1e9; e.hp = Math.floor(e.maxHp * share) - 1; await until(W, () => doing(W, e, "game"), 20); return { ...S, t: W.tick };
}
const settle = async (W) => W.run(M.game.split + M.game.mix + 2);

test("the shell game: three chests, three places, and only one of them breathes", async () => {
  const places = new Set();
  for (let s = 1; s <= 12; s++) {
    const { W, e } = await game(M.game.below[0], { seed: s }); await W.run(M.game.split + 1); assert.equal(shells(W).length, 2); let far = 0; for (let i = 0; i < M.game.mix - 2; i++) { await W.run(1); far = Math.max(far, ...shells(W).map((x) => flat(x.loc, e.loc))); }
    assert.ok(far > 1.5, `they hardly moved: ${far}`); await W.run(3); const all = [e, ...shells(W)]; all.forEach(onGrid); assert.equal(new Set(all.map((x) => `${x.loc.x},${x.loc.z}`)).size, 3, "two in one place"); assert.equal(new Set(all.map((x) => x.rot.y)).size, 1, "one stands differently");
    places.add(`${e.loc.x},${e.loc.z}`); const from = W.tick; await W.run(M.game.sit - 5); const breaths = heard(W, "breath", from); assert.ok(breaths.length >= 3 && breaths.every((b) => flat(b.loc, e.loc) < .1), "the real one"); assert.equal(e.props.get("jjk:tricks"), 1); clean(W);
  }
  assert.ok(places.size >= 3, `always in the same place: ${[...places]}`);
});

test("the shell game: hit the real one and it is on its back; hit a copy and it bites once and falls apart", async () => {
  const A = await game(M.game.below[0]); await settle(A.W); A.p.loc = { x: A.e.loc.x, y: 64, z: A.e.loc.z - 2 }; A.W.attack(A.p, A.e, 1); assert.equal(mood(A.e), 8); await A.W.run(20); assert.equal(shells(A.W).length, 0, "the copies stayed"); assert.equal(dealtTo(A.W, A.p).length, 0); clean(A.W);
  const B = await game(M.game.below[0]); await settle(B.W); const [one] = shells(B.W), xp = B.st().xp; B.p.loc = { x: one.loc.x, y: 64, z: one.loc.z - 2 }; const t = B.W.tick; B.W.attack(B.p, one, 4); await B.W.run(M.shell.hit + 2);
  assert.deepEqual(dealtTo(B.W, B.p, t).map((d) => d.full ?? d.dealt), [M.shell.damage]); await B.W.run(M.shell.length); assert.equal(shells(B.W).length, 1); assert.ok(doing(B.W, B.e, "game"), "one wrong guess does not end it"); assert.equal(B.st().xp, xp, "a copy is worth nothing"); clean(B.W);
});

test("the shell game: nobody chooses, so it comes out behind them, and it creaks first", async () => {
  const { W, p, e, t } = await game(M.game.below[0]); W.look(p, 0); await until(W, () => doing(W, e, "spring"), 200); assert.ok(W.tick - t >= M.game.split + M.game.mix + M.game.sit - 1); assert.ok(e.loc.z < p.loc.z && flat(e.loc, p.loc) <= M.game.behind[1], `came out at ${JSON.stringify(e.loc)}`);
  const from = W.tick; assert.equal(heard(W, "creak", from - 1).length, 1); await W.run(M.spring.hit - 1); assert.equal(dealtTo(W, p, from).length, 0); await W.run(3); assert.deepEqual(dealtTo(W, p, from).map((d) => d.full ?? d.dealt), [M.spring.damage]); assert.equal(shells(W).length, 0); clean(W);
  await until(W, () => mood(e) === 3, 60); mind(W, e).data.tongueAt = 1e9; await W.run(60); assert.ok(!doing(W, e), "the same trick twice"); e.hp = Math.floor(e.maxHp * M.game.below[1]) - 1; await until(W, () => doing(W, e, "game"), 30); await W.run(20); assert.equal(e.props.get("jjk:tricks"), 2); W.mc.gone(e); await W.run(30); assert.equal(shells(W).length, 0); clean(W);
});

test("it arrives where nobody looks: a chest with its back to the wall, or a neighbour in the open", async () => {
  const kinds = new Set(), trades = new Set(); let walls = 0, chests = 0;
  for (let s = 1; s <= 24; s++) {
    const { W, p, st } = await solo({ seed: s, grade: 3 }); W.$.timeOfDay = 18000; W.ov.light = W.ov.sky = 4; W.look(p, 0); if (s % 2) for (let z = -33; z <= 33; z += 3) for (let x = -33; x <= 33; x++) for (const y of [64, 65]) W.ov.blocks.set(`${x},${y},${z}`, "minecraft:stone");
    else W.spawn("minecraft:villager_v2", { x: 3.5, y: 64, z: -12.5 }).compCache.set("minecraft:mark_variant", { value: 4 });
    const came = W.mimic.plant(p.$h); if (!came) continue; await W.run(2); const e = [...W.$.entities.values()].find((x) => x.typeId === "jjk:mimic"); onGrid(e); assert.ok(flat(e.loc, p.loc) >= 14 && !W.brain.isSeen(p.$h, { ...e.loc, y: 65 }), "in plain sight"); assert.ok(st());
    if (e.props.get("jjk:guise")) { assert.equal(e.props.get("jjk:land"), 4, "dressed for another land"); trades.add(e.props.get("jjk:trade")); }
    kinds.add(e.props.get("jjk:guise")); if (s % 2) { chests++; const a = e.rot.y * Math.PI / 180; if (W.ov.solidAt({ x: e.loc.x + Math.sin(a), y: 64, z: e.loc.z - Math.cos(a) })) walls++; assert.equal(e.props.get("jjk:guise"), 0, "no neighbours"); } clean(W);
  }
  assert.deepEqual([...kinds].sort(), [0, 1]); assert.ok(trades.size >= 3, `always the same trade: ${[...trades]}`); assert.ok(chests > 4, `only ${chests} came`); assert.equal(walls, chests, "with its back to nothing");
});

test("no room for three: no game, and the fight goes on", async () => {
  const { W, e } = await stage(.5, 6.5); for (let x = -3; x <= 3; x++) for (let z = 3; z <= 10; z++) if (x !== 0 || z !== 6) for (const y of [64, 65]) W.ov.blocks.set(`${x},${y},${z}`, "minecraft:stone");
  await wake(W, e); e.hp = 9; await W.run(40); assert.equal(shells(W).length, 0); assert.equal(mood(e), 3); assert.equal(e.props.get("jjk:tricks"), 2); clean(W);
});

test("it loses you, walks off, and is a chest again; and it is up at once if you come back", async () => {
  const { W, p, e } = await stage(.5, 6.5); await wake(W, e); mind(W, e).data.tongueAt = 1e9; p.loc = { x: .5, y: 64, z: -40 }; await W.run(M.leave.after - 20); assert.equal(mood(e), 3); await until(W, () => mood(e) === 6, 60); e.loc = { x: 2.2, y: 64, z: 9.1 }; e.rot.y = 37;
  await until(W, () => mood(e) === 0, 200); onGrid(e); clean(W); const B = await stage(.5, 6.5); await wake(B.W, B.e); B.e.event("jjk:leave"); mind(B.W, B.e).data.leftAt = B.W.tick; await B.W.run(8); assert.equal(mood(B.e), 3); clean(B.W);
});

test("daylight takes it only under open sky and only unseen", async () => {
  for (const [sky, yaw, gone] of [[15, 180, true], [15, 0, false], [0, 180, false], [4, 180, false]]) {
    const { W, p, e } = await stage(.5, 20.5); W.$.timeOfDay = 6000; W.ov.sky = sky; W.look(p, yaw); await W.run(M.day.every + 40); assert.equal(e.gone, gone, `sky ${sky}, looking ${yaw}`); clean(W);
  }
});

test("what it had swallowed comes up again, one thing after another", async () => {
  const ids = new Set(M.spoils.finds.map((f) => f.id)); const seen = new Set();
  for (let s = 1; s <= 25; s++) {
    const { W, p, e } = await stage(.5, 3.5, { seed: s }); await wake(W, e); if (s === 1) e.props.set("jjk:purse", 5); e.hp = 1; W.attack(p, e, 40); await W.run(M.spoils.first + 1); assert.ok(things(W).length <= 1, "all at once"); await W.run(80);
    const found = things(W).map((x) => x.item); const own = s === 1 ? found.filter((i) => !(i.typeId === "minecraft:emerald" && i.amount === 5)) : found; if (s === 1) assert.equal(found.length, own.length + 1, "it kept your emeralds");
    assert.ok(own.length >= M.spoils.count[0] && own.length <= M.spoils.count[1], `${own.length} things`); for (const i of own) { assert.ok(ids.has(i.typeId), i.typeId); seen.add(i.typeId); } clean(W);
  }
  assert.ok(seen.size >= 5, `always the same: ${[...seen]}`);
});

test("numbers: the entity file and the script agree", () => {
  const groups = file.component_groups, ticks = (g) => groups[`jjk:${g}`]["minecraft:timer"].time * 20; assert.equal(file.components["minecraft:health"].max, M.health);
  for (const [group, length] of Object.entries({ springing: M.spring.length, snapping: M.grip.length, caught: M.caught.length, choking: M.treat.length, tonguing: M.tongue.length, tricking: M.game.split + M.game.mix + M.game.sit, shuffling: M.creep.ticks })) assert.ok(ticks(group) > length + 2, `${group}: ${ticks(group)} ticks for ${length}`);
  for (const d of [M.spring, M.grip, M.tongue, M.tongue.jaws]) assert.ok(d.damage <= 10); assert.ok(M.tongue.hit >= 10 && M.tongue.jaws.hit - M.tongue.hit >= 10 && M.spring.creak >= 10, "too little warning");
  assert.ok(M.tongue.length - M.tongue.jaws.hit >= 20, "no opening after the tongue"); assert.equal(lang["entity.jjk:mimic_shell.name"], lang["entity.jjk:mimic.name"], "a copy has to have the same name");
});

test("the disguises: the game's own boxes, the game's own textures, and as many clothes as the entity file knows", () => {
  const box = (model, bones) => { const cubes = json(`JJK_RP/models/entity/${model}.geo.json`)["minecraft:geometry"][0].bones.filter((b) => bones.test(b.name)).flatMap((b) => b.cubes ?? []); return [0, 1, 2].map((a) => [Math.min(...cubes.map((c) => c.origin[a])), Math.max(...cubes.map((c) => c.origin[a] + c.size[a]))]); };
  assert.deepEqual([box("mimic_chest", /^b_/), box("mimic_chest", /^l_/), box("mimic_chest", /^latch$/)], [[[-7, 7], [0, 10], [-7, 7]], [[-7, 7], [9, 14], [-7, 7]], [[-1, 1], [7, 11], [-8, -7]]]);
  assert.deepEqual([box("mimic_man", /^(head|skull)$/), box("mimic_man", /^arms$/), box("mimic_man", /^leg/)], [[[-4, 4], [23, 34], [-6, 4]], [[-8, 8], [16, 24], [-2, 2]], [[-4, 4], [0, 12], [-2, 2]]]);
  const [mimic, shell] = ["mimic", "mimic_shell"].map((k) => json(`JJK_RP/entity/${k}.entity.json`)["minecraft:client_entity"].description); for (const d of [mimic, shell]) assert.deepEqual([d.textures.chest, d.geometry.chest], ["textures/entity/chest/normal", "geometry.jjk.mimic_chest"]);
  const { trades, lands } = Object.fromEntries(Object.entries(json("JJK_RP/render_controllers/mimic.render_controllers.json").render_controllers["controller.render.jjk.mimic_man_clothes"].arrays.textures).map(([k, v]) => [k.slice(6), v.map((t) => mimic.textures[t.slice(8)])]));
  for (const [name, list] of Object.entries({ trade: trades, land: lands })) { assert.equal(list.length, file.description.properties[`jjk:${name}`].range[1] + 1, name); assert.ok(list.every((t) => t?.startsWith("textures/entity/villager2/")), `${list}`); }
  const hit = (c) => c["minecraft:custom_hit_test"].hitboxes; assert.deepEqual(hit(file.component_groups["jjk:as_chest"]), hit(json("JJK_BP/entities/mimic_shell.json")["minecraft:entity"].components), "a copy is hit in another place");
});

const effects = (W) => {
  const h = W.ov.$h, l = { x: .5, y: 65, z: 5 }, way = { x: 0, y: 0, z: 1 };
  return { scrape: [h, l], creak: [h, l], tock: [h, l], jaws: [h, l, 1.2], worry: [h, l], shriek: [h, l], thump: [h, l], flail: [h, l], unmask: [h, l], aim: [h, l, way, 9, 1.1, 14], lash: [h, l, way, 8, true], trap: [h, l, 1.5, 12], slam: [h, l], shuffle: [h, l], trail: [h, l], breathe: [h, l],
    crumble: [h, l], slip: [h, l, { x: 3, y: 65, z: 5 }], gulp: [h, l, l], cough: [h, l, way], spit: [h, l], fade: [h, l] };
};
test("mimic_fx: budgets", () => checkEffects("mimic_fx", effects));
test("mimic_fx: anywhere", () => checkEffectsAnywhere("mimic_fx", effects));

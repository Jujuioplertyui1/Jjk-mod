import test from "node:test";
import { assert, clean, dealt, dummy, heard, solo, tidy, told, total } from "./helpers.mjs";

const act = (e) => e.props.get("gs:act");
/** Follows one creature and notes every act it goes through. */
const acts = (e, list = []) => () => { if (list.at(-1) !== act(e)) list.push(act(e)); };
const sturdy = (p) => { p.maxHp = p.hp = 1e5; };

test("coinmaw: a machine until somebody comes close, then a fight", async () => {
  const { W, p } = await solo({ skills: "all" }), M = W.tables.MAW, e = W.spawn("gs:coinmaw", { x: .5, y: 64, z: 12.5 }); sturdy(p); await W.run(200);
  assert.equal(act(e), M.disguise); assert.ok(heard(W, "maw_hum").length, "hums"); assert.deepEqual([e.loc.x, e.loc.z], [.5, 12.5], "has not moved");
  p.teleport({ x: .5, y: 64, z: 8.5 }); const seen = []; await W.run(60, acts(e, seen)); assert.ok(seen.includes(M.wake) && seen.includes(M.roam), JSON.stringify(seen)); assert.ok(heard(W, "maw_wake").length);
  await W.run(900, acts(e, seen)); for (const k of ["throw", "tip", "coil"]) assert.ok(seen.includes(M[k]), `never did ${k}: ${seen}`); assert.ok(total(W, p) > 30, `did ${total(W, p)} damage in 45 s`); clean(W);
});
test("coinmaw: each attack does what it says", async () => {
  for (const [z, key, least, most] of [[1.9, "tip", 9, 9], [5.5, "coil", 9, 9], [11, "throw", 4, 12]]) {
    const { W, p } = await solo({ skills: "all" }), M = W.tables.MAW, e = W.spawn("gs:coinmaw", { x: .5, y: 64, z: z + .5 }); sturdy(p); e.maxHp = e.hp = 60; await W.run(6); W.attack(p, e, 1); // wakes it
    await W.until(`starts to ${key}`, () => act(e) === M[key], 200); const t0 = W.tick; await W.until("is done", () => act(e) !== M[key], 160); await W.run(6); const did = total(W, p, t0); assert.ok(did >= least && did <= most, `${key} did ${did}`); W.hurtjs.hurt(p.$h, e.$h, 999); await W.run(60); clean(W); tidy(W, p);
  }
});
test("coinmaw: step aside and it lies there, open to half again as much", async () => {
  const { W, p } = await solo({ skills: "all" }), M = W.tables.MAW, e = W.spawn("gs:coinmaw", { x: .5, y: 64, z: 2.4 }); sturdy(p); e.maxHp = e.hp = 1e4; await W.run(6); W.attack(p, e, 1);
  await W.until("tips", () => act(e) === M.tip, 200); await W.run(10); p.teleport({ x: 3.6, y: 64, z: 2.4 }); const t0 = W.tick; await W.run(16); assert.equal(total(W, p, t0), 0, "missed"); const before = e.hp; W.attack(p, e, 10); assert.equal(before - e.hp, 15, "helpless"); await W.run(60); const b2 = e.hp; W.attack(p, e, 10); assert.equal(b2 - e.hp, 10, "up again"); clean(W);
});
test("coinmaw: pays two stamps, and dies in the middle of anything without leaving a thing", async () => {
  for (const key of ["wake", "throw", "tip", "coil"]) for (const wait of [1, 6, 18]) {
    const { W, p, st } = await solo({ skills: "all" }), M = W.tables.MAW, z = { wake: 3, throw: 9, tip: 2, coil: 5 }[key], e = W.spawn("gs:coinmaw", { x: .5, y: 64, z: z + .5 }); sturdy(p); const had = st.stamps; await W.run(6); W.attack(p, e, 1); await W.until(key, () => act(e) === M[key], 240); await W.run(wait);
    W.attack(p, e, 999); await W.run(1); assert.equal(st.stamps - had, 2, `${key}+${wait}`); assert.equal(st.met.coinmaw, 1); await W.run(90); assert.ok(told(W, p, "+2 stamps")); clean(W); tidy(W, p); assert.equal(W.brain.open.size, 0);
  }
});
test("coinmaw: gives up when everybody is gone and stands there again", async () => {
  const { W, p } = await solo({ skills: "all" }), M = W.tables.MAW, e = W.spawn("gs:coinmaw", { x: .5, y: 64, z: 3.5 }); sturdy(p); await W.until("awake", () => act(e) === M.roam, 100); p.teleport({ x: 200, y: 64, z: 0 }); await W.run(320); assert.equal(act(e), M.disguise); const at = { ...e.loc }; p.teleport({ x: 40, y: 64, z: 0 }); await W.run(60); assert.deepEqual(e.loc, at); clean(W);
});
test("haunts leave builders and spectators alone, and each other", async () => {
  const { W, p } = await solo({ skills: "all" }); p.gameMode = "Creative"; const e = W.spawn("gs:coinmaw", { x: .5, y: 64, z: 2.5 }), c = W.spawn("gs:crease", { x: 2.5, y: 64, z: 2.5 }); await W.run(200); assert.equal(act(e), W.tables.MAW.disguise); assert.equal(p.hp, 20);
  p.gameMode = "Survival"; sturdy(p); const t0 = W.tick; await W.run(900); assert.ok(total(W, p, t0) > 20); assert.equal(total(W, e), 0, "its friends do not hurt it"); assert.equal(total(W, c), 0); clean(W);
});

test("crease: a flyer on the wall, then a number, and it keeps to it", async () => {
  const { W, p } = await solo({ skills: "all" }), C = W.tables.CREASE; for (let x = -4; x <= 5; x++) for (let y = 64; y < 68; y++) W.ov.edit(x, y, 12, "minecraft:stone"); sturdy(p);
  const e = W.spawn("gs:crease", { x: .5, y: 64, z: 11.2 }); await W.run(60); assert.equal(act(e), C.flat); assert.ok(Math.abs(e.loc.z - 11.8) < .01, `hangs at ${e.loc.z}`); assert.ok(Math.abs(Math.abs(e.rot.y) - 180) < 1, `looks ${e.rot.y}`);
  p.teleport({ x: .5, y: 64, z: 6.5 }); const seen = []; await W.run(40, acts(e, seen)); assert.ok(seen.includes(C.peel)); let counted = 0;
  for (let round = 0; round < 6; round++) { await W.until("counts", () => act(e) === C.count, 500); const n = e.props.get("gs:cuts"); assert.ok(n >= 1 && n <= 4); const t0 = W.tick; await W.until("cuts", () => act(e) === C.cut_r, 60); await W.until("breathes", () => act(e) === C.roam, 80); const cuts = W.$.sounds.filter((s) => s.id === "gs.crease_cut" && s.tick >= t0).length; assert.equal(cuts, n, `said ${n}, did ${cuts}`); counted++; const rest = W.tick; await W.run(16); assert.equal(total(W, p, rest + 3), 0, "gets its breath back"); }
  assert.equal(counted, 6); clean(W);
});
test("crease: folds and dives at whoever keeps away", async () => {
  const { W, p } = await solo({ skills: "all" }), C = W.tables.CREASE, e = W.spawn("gs:crease", { x: .5, y: 64, z: 12.5 }); sturdy(p); W.look(p, 0); e.hp = e.maxHp = 1e4; await W.until("dives", () => act(e) === C.dive, 300); const t0 = W.tick; let top = 0; await W.until("lands", () => { top = Math.max(top, e.loc.y); return act(e) === C.unfold; }, 80); assert.ok(top > 65.5, `climbed to ${top}`); assert.equal(total(W, p, t0), 5); await W.run(20); assert.ok(e.loc.y < 65, "down again"); clean(W);
});
test("crease: rain makes it a wet piece of paper", async () => {
  const { W, p } = await solo({ skills: "all" }), C = W.tables.CREASE, e = W.spawn("gs:crease", { x: .5, y: 64, z: 6.5 }); sturdy(p); e.hp = e.maxHp = 1e4; await W.until("awake", () => act(e) === C.roam && e.speed === undefined || act(e) === C.count, 200);
  W.mc.fire("weatherChange", () => ({ dimension: "overworld", newWeather: "Rain", previousWeather: "Clear" })); W.mc.flush(); await W.until("soggy", () => act(e) === C.soggy, 200); const t0 = W.tick; await W.run(200); assert.ok(total(W, p, t0) <= 14, `weak: ${total(W, p, t0)}`); assert.equal(act(e), C.soggy);
  W.mc.fire("weatherChange", () => ({ dimension: "overworld", newWeather: "Clear", previousWeather: "Rain" })); W.mc.flush(); await W.until("dry", () => act(e) !== C.soggy, 40); clean(W);
});
test("crease: one stamp, and no scraps left over", async () => {
  for (const key of ["count", "cut_r", "fold", "dive"]) { const { W, p, st } = await solo({ skills: "all" }), C = W.tables.CREASE, e = W.spawn("gs:crease", { x: .5, y: 64, z: key === "fold" || key === "dive" ? 12.5 : 3.5 }); sturdy(p); const had = st.stamps; await W.until(key, () => act(e) === C[key], 400); await W.run(2); W.attack(p, e, 999); await W.run(1); assert.equal(st.stamps - had, 1, key); await W.run(60); clean(W); tidy(W, p); }
});

test("nights: they turn up out of sight, not too many, never by day or in peace", async () => {
  const { W, p } = await solo({ skills: "all", wild: true, seed: 3 }), haunts = () => [...W.ours("coinmaw"), ...W.ours("crease")]; sturdy(p); W.$.timeOfDay = 6000; W.ov.light = 15; W.ov.sky = 15; await W.run(3000); assert.equal(haunts().length, 0, "by day"); const people = W.ours("civilian"); assert.ok(people.length >= 1 && people.length <= 3, `${people.length} people by day`); assert.equal(new Set(people.map((e) => e.nameTag)).size, people.length, "everybody has a name of their own");
  // some versions of the game count moonlight as 4, some might report the full sky: both are night
  for (const light of [4, 15]) { for (const e of haunts()) W.mc.gone(e); W.ov.light = light; W.$.timeOfDay = 15000; const met = new Set(); let most = 0; await W.run(8000, () => { for (const e of haunts()) if (!met.has(e.id)) { met.add(e.id); const d = Math.hypot(e.loc.x - p.loc.x, e.loc.z - p.loc.z); assert.ok(d > 12 && d < 40, `${e.typeId} at ${d}`); } most = Math.max(most, haunts().length); W.$.timeOfDay = 15000; }); assert.ok(met.size >= 2 && most <= 4, `${met.size} came, ${most} at once`); clean(W); }
  // a lit village is left alone
  for (const e of haunts()) W.mc.gone(e); for (let x = -40; x <= 40; x += 5) for (let z = -40; z <= 40; z += 5) W.ov.edit(x, 64, z, "minecraft:torch"); W.ov.light = 14; await W.run(4000, () => { W.$.timeOfDay = 15000; }); assert.equal(haunts().length, 0, "lamps keep them away"); W.$.timeOfDay = 6000;
  p.teleport({ x: 300, y: 64, z: 0 }); await W.run(200); assert.equal(W.ours("civilian").filter((e) => e.loc.x < 200).length, 0, "passers-by have gone home"); clean(W);
  const Q = await solo({ skills: "all", wild: true }); Q.W.$.difficulty = "Peaceful"; Q.W.ov.light = 4; Q.W.$.timeOfDay = 15000; await Q.W.run(3000, () => { Q.W.$.timeOfDay = 15000; }); assert.equal(Q.W.ours("coinmaw").length + Q.W.ours("crease").length, 0, "peaceful"); clean(Q.W);
});
test("people: wave, talk, hide from haunts and do not pile up", async () => {
  const { W, p } = await solo({ skills: "all" }), C = W.tables.CIV, e = W.spawn("gs:civilian", { x: .5, y: 64, z: 4.5 }); const seen = []; await W.run(80, acts(e, seen)); assert.ok(seen.includes(C.wave), "waves"); assert.ok(e.nameTag.length > 1); await W.run(20); p.selectedSlotIndex = 8;
  assert.equal(W.tap(p, e), true); await W.run(5); assert.equal(act(e), C.talk); assert.ok(told(W, p, e.nameTag)); await W.run(60); assert.equal(act(e), C.roam); W.tap(p, e); W.tap(p, e); await W.run(50);
  p.gameMode = "Creative"; const m = W.spawn("gs:coinmaw", { x: .5, y: 64, z: 9.5 }); await W.run(30); assert.equal(act(e), C.roam, "a machine is a machine"); p.gameMode = "Survival"; sturdy(p); p.teleport({ x: .5, y: 64, z: 7 }); await W.until("hides", () => act(e) === C.cower, 200); W.attack(p, m, 999); await W.run(60); assert.equal(act(e), C.roam); clean(W); void dealt; void dummy;
});

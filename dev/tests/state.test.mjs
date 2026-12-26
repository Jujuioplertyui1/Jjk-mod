import test from "node:test";
import { solo, assert, clean, boot, countItem, toastSeen } from "./helpers.mjs";
const KEY = "jjk:save";
test("save: progress and settings survive leaving, runtime state does not", async () => {
  const { W, p, st } = await solo(); W.state.addXp(p.$h, 420); Object.assign(st(), { kills: 7, blackFlashes: 3, bestChain: 2, ce: 55, zoneUntil: 1e9, infinity: true, chain: 2 }); st().settings.particles = "low"; st().settings.hud = "off"; Object.assign(st(), { maximum: 37.4, armed: true, burnoutUntil: 1e9, domainUntil: 1e9 }); W.leave(p); const raw = JSON.parse(W.$.saved.get(p.id).dyn.get(KEY)); assert.equal(raw.v, 1); for (const k of ["infinity", "zoneUntil", "chain", "casting", "cooldowns", "armed", "boostUntil", "chargeFrom", "burnoutUntil", "domainUntil"]) assert.ok(!(k in raw), `${k} was saved`);
  const q = await W.join("Yuji"); await W.run(5); const s = W.st(q); assert.equal(s.xp, 420); assert.equal(s.gradeIndex, 2); assert.equal(s.kills, 7); assert.equal(s.bestChain, 2); assert.equal(s.settings.particles, "low"); assert.equal(s.settings.hud, "off"); assert.equal(s.maximum, 37); assert.equal(s.armed, false); assert.equal(s.infinity, false); assert.ok(!W.state.inZone(s, W.tick)); assert.equal(s.chain, 0); clean(W);
});
test("save: a player from v0.1 keeps grade, XP, records and settings, and starts out as Limitless", async () => {
  // Exactly what v0.1 wrote: no technique, and nobody knew the word.
  const old = '{"v":1,"ce":87.5,"xp":420,"gradeIndex":2,"kills":61,"blackFlashes":19,"bestChain":4,"settings":{"particles":"high","hud":false,"ambience":false}}';
  const slots = Array(36).fill(undefined), saved = new Map([["p-Yuji", { dyn: new Map([[KEY, old]]), slots, tags: new Set(), hp: 14 }]]); const W = await boot({ noCurses: true, saved });
  for (const [i, id] of ["minecraft:iron_sword", "jjk:blue", "jjk:red", "jjk:infinity", "jjk:handbook"].entries()) slots[i] = new W.mc.ItemStack(id);
  const p = await W.join("Yuji"); await W.run(60); const s = W.st(p); assert.deepEqual([s.technique, s.xp, s.gradeIndex, s.kills, s.blackFlashes, s.bestChain, s.settings], ["limitless", 420, 2, 61, 19, 4, { particles: "high", hud: "off", buttons: "right", ambience: false, plain: false }]);
  for (const id of ["blue", "red", "infinity", "handbook"]) assert.equal(countItem(p, `jjk:${id}`), 1, id); assert.equal(countItem(p, "jjk:hollow_purple"), 0); assert.equal(countItem(p, "minecraft:iron_sword"), 1); assert.ok(!toastSeen(W, p, "welcome"), "greeted like a stranger");
  W.use(p, "jjk:blue"); await W.run(40); W.leave(p); const now = JSON.parse(W.$.saved.get(p.id).dyn.get(KEY)); assert.equal(now.technique, "limitless"); assert.equal(now.xp, 420); clean(W);
});
test("save: a technique nobody knows falls back to Limitless", async () => {
  for (const technique of ["ten_shadows", "__proto__", "toString", 7, null, {}]) { const saved = new Map([["p-Yuji", { dyn: new Map([[KEY, JSON.stringify({ v: 1, xp: 5, technique })]]), slots: Array(36).fill(undefined), tags: new Set(), hp: 20 }]]); const W = await boot({ noCurses: true, saved }); const p = await W.join("Yuji"); await W.run(60); assert.equal(W.st(p).technique, "limitless"); assert.equal(countItem(p, "jjk:blue"), 1); clean(W); }
});
test("save: broken data never breaks a join", async () => {
  const bad = ["", "{", "null", "[]", "7", "\"x\"", '{"v":1}', '{"v":1,"xp":"abc","ce":null,"gradeIndex":"z","settings":5}', '{"v":1,"xp":-50,"ce":-9,"gradeIndex":-3}', '{"v":1,"xp":1e999,"ce":1e999,"gradeIndex":99,"kills":{}}', '{"v":1,"xp":10,"gradeIndex":1.5,"maximum":1e9,"settings":{"particles":"ultra","hud":"no","buttons":7,"ambience":null}}', '{"v":99,"xp":120,"future":true}', '{"v":1,"settings":{"particles":"__proto__"}}', 12345, true];
  for (const b of bad) {
    const saved = new Map([["p-Yuji", { dyn: new Map([[KEY, b]]), slots: Array(36).fill(undefined), tags: new Set(), hp: 20 }]]); const W = await boot({ noCurses: true, saved }); const p = await W.join("Yuji"); await W.run(60); const s = W.st(p), w = JSON.stringify(b);
    for (const k of ["ce", "xp", "kills", "blackFlashes", "bestChain"]) assert.ok(Number.isFinite(s[k]) && s[k] >= 0, `${w}: ${k}=${s[k]}`); assert.ok(Number.isInteger(s.gradeIndex) && s.gradeIndex >= 0 && s.gradeIndex <= 4, `${w}: gradeIndex=${s.gradeIndex}`); assert.ok(s.ce <= W.state.maxCe(s)); assert.ok(["low", "medium", "high"].includes(s.settings.particles), `${w}: ${s.settings.particles}`); assert.ok(["new", "simple", "off"].includes(s.settings.hud), `${w}: ${s.settings.hud}`); assert.ok(["right", "left", "off"].includes(s.settings.buttons)); assert.ok(s.maximum >= 0 && s.maximum <= 100); assert.equal(typeof s.settings.ambience, "boolean");
    W.use(p, "jjk:blue"); await W.run(60); W.leave(p); assert.doesNotThrow(() => JSON.parse(W.$.saved.get(p.id).dyn.get(KEY))); clean(W, [/save|corrupt|parse/i]);
  }
});
test("save: written within a minute when dirty, and not more often", async () => {
  const { W, p } = await solo(); let writes = 0; const set = p.dyn.set.bind(p.dyn); p.dyn.set = (k, v) => { if (k === KEY) writes++; return set(k, v); }; W.state.addXp(p.$h, 5); await W.run(1260); assert.ok(writes >= 1, "XP lost on a crash"); assert.equal(JSON.parse(p.dyn.get(KEY)).xp, 5); writes = 0; for (let i = 0; i < 60; i++) { W.state.addXp(p.$h, 0.5); await W.run(100); } assert.ok(writes <= 7, `${writes} writes in 5 minutes`);
});
test("save: grade-up is written at once", async () => { const { W, p } = await solo(); for (let i = 0; i < 20; i++) { W.attack(p, W.spawn("jjk:flyhead", { x: .5, y: 65, z: 2.5 }), 50); await W.run(3); } await W.run(5); assert.equal(JSON.parse(p.dyn.get(KEY)).gradeIndex, 1); });
test("XP: thresholds, several grades at once, no overflow", async () => { const { W, p, st } = await solo(); let r = W.state.addXp(p.$h, 99); assert.equal(r.gradeUp, false); r = W.state.addXp(p.$h, 1); assert.equal(r.gradeUp, true); assert.equal(st().gradeIndex, 1); assert.equal(W.state.maxCe(st()), 150); r = W.state.addXp(p.$h, 5000); assert.equal(st().gradeIndex, 4); assert.equal(W.state.addXp(p.$h, 5).gradeUp, false); assert.equal(W.state.hasMove(st(), "purple"), true); });
test("CE: 2% per second, never over the maximum", async () => { const { W, st } = await solo(); st().ce = 0; await W.run(200); assert.ok(Math.abs(st().ce - 20) <= 1.1, `${st().ce} after 10 s`); st().ce = 99.9; await W.run(60); assert.equal(st().ce, 100); assert.equal(W.state.spendCe(st(), 101), false); assert.equal(st().ce, 100); assert.equal(W.state.spendCe(st(), 100), true); });
test("one broken player does not stop the others", async () => {
  const { W, p } = await solo({ grade: 3 }); const bad = await W.join("Bad", { x: 3, y: 64, z: .5 }), late = await W.join("Late", { x: -3, y: 64, z: .5 }); W.grade(bad, 3); W.grade(late, 2); await W.run(20); const boom = () => { throw new Error("boom"); }; for (const k of ["getComponent", "getHeadLocation", "getViewDirection", "spawnParticle", "playSound", "getItemCooldown", "getEntities"]) bad[k] = boom; Object.defineProperty(bad, "location", { get: boom }); Object.defineProperty(bad, "dimension", { get: boom }); Object.defineProperty(bad, "onScreenDisplay", { get: boom });
  W.st(late).ce = 10; W.st(p).ce = 10; W.resetLogs(); await W.run(100); assert.ok(W.st(late).ce > 15 && W.st(p).ce > 15, "regen stopped"); for (const q of [p, late]) assert.ok(W.$.actionbars.some((a) => a.p === q.name), `HUD of ${q.name} stopped`); W.st(late).ce = 200; W.use(late, "jjk:infinity"); await W.run(10); assert.ok(W.st(late).infinity); W.st(late).ce = 3; await W.run(100); assert.equal(W.st(late).infinity, false, "the fast loop stopped");
});
test("leaving frees the state", async () => { const { W, p } = await solo(); W.leave(p); await W.run(3); assert.equal([...W.state.allStates()].length, 0); for (let i = 0; i < 20; i++) { const q = await W.join(`x${i}`); await W.run(2); W.leave(q); } await W.run(100); assert.equal([...W.state.allStates()].length, 0); clean(W); });
test("first join: welcome toast once", async () => { const W = await boot({ noCurses: true }); const p = await W.join("New"); await W.run(80); assert.ok(toastSeen(W, p, "welcome")); W.leave(p); const t = W.tick; const q = await W.join("New"); await W.run(80); assert.ok(!toastSeen(W, q, "welcome", t), "welcome repeated on rejoin"); clean(W); });
test("journal: meeting, first and later kills, saved and loaded, nonsense ignored", async () => {
  const { W, p, st } = await solo(); const fly = "jjk:flyhead"; assert.deepEqual(st().journal, {});
  const f = W.spawn(fly, { x: 1.5, y: 65, z: 2.5 }); W.attack(p, f, 1); await W.run(2); assert.equal(st().journal[fly], 0, "met"); assert.equal(st().kills, 0);
  f.hp = 1; f.immuneUntil = -1; W.attack(p, f, 5); await W.run(2); assert.equal(st().journal[fly], 1); assert.equal(st().kills, 1);
  W.state.saveState(p.$h); const saved = new Map([[p.id, { dyn: p.dyn, slots: p.inv.slots, tags: p.tags, hp: 20 }]]);
  const again = await boot({ noCurses: true, saved }); const q = await again.join("Yuji"); await again.run(5); assert.equal(again.st(q).journal[fly], 1, "lost on reload");
  for (const journal of [5, null, "x", [1], { "jjk:flyhead": -2 }, { "jjk:flyhead": "9" }, { "minecraft:pig": 4 }, { "jjk:flyhead": null }]) {
    const w = await boot({ noCurses: true, saved: new Map([["p-Yuji", { dyn: new Map([["jjk:save", JSON.stringify({ v: 1, journal })]]), slots: Array(36).fill(undefined), tags: new Set(), hp: 20 }]]) }); const x = await w.join("Yuji"); await w.run(5); assert.deepEqual(w.st(x).journal, {}, JSON.stringify(journal)); clean(w);
  }
});

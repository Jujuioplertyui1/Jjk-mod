/** Curses, HUD and handbook, effect budgets, ambience and the long soak. */
import test from "node:test";
import { existsSync } from "node:fs";
import { solo, dummy, assert, clean, boot, strip } from "./helpers.mjs";
import { render, ROOT } from "./mock/packdata.mjs";

const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
const say = (s) => process.stdout.write(`# ${s}\n`);
const FLY = "jjk:flyhead"; const flies = (W) => [...W.$.entities.values()].filter((e) => e.typeId === FLY && !e.gone);
const spawnWorld = async (o = {}) => { const W = await boot({ noCurses: false, config: (c) => { c.SPAWN.chance = 1; }, ...o }); const p = await W.join("Yuji"); return { W, p }; };

/**
 * Measured on Bedrock server 1.26.62: under open sky, getLightLevel and getSkyLightLevel both read 15 by day and 4 at midnight.
 * `block` is torch light, `sky` is 15 outdoors and 0 in a cave.
 */
const setLight = (W, { block = 0, sky = 0, night = true }) => { W.$.timeOfDay = night ? 18000 : 6000; const seen = Math.max(0, night ? sky - 11 : sky); W.ov.sky = seen; W.ov.light = Math.max(block, seen); };

  test(`spawn director: caves and open night fill up to the cap, at the right distance, in air`, async () => {
    for (const [where, l] of [["cave by day", { night: false }], ["cave at night", {}], ["open night", { sky: 15 }]]) {
      const { W, p } = await spawnWorld(); setLight(W, l); const born = [], seen = new Set();
      for (let i = 0; i < 2500; i++) { await W.run(1); for (const f of flies(W)) if (!seen.has(f.id)) { seen.add(f.id); born.push({ ...f.loc, solid: W.ov.solidAt(f.loc) }); } assert.ok(flies(W).length <= 10, `${where}: ${flies(W).length} curses at tick ${W.tick}`); }
      assert.ok(born.length >= 5, `${where}: only ${born.length} spawned`); for (const b of born) { const d = dist(b, p.loc); assert.ok(d >= 11 && d <= 32, `spawned ${d.toFixed(1)} away`); assert.equal(b.solid, false, "inside a block"); } clean(W);
    }
  });
  test(`spawn director: nothing in daylight or by torchlight`, async () => {
    for (const [where, l] of [["daylight", { sky: 15, night: false }], ["torch-lit cave", { block: 13 }], ["torch-lit cave by day", { block: 13, night: false }]]) { const { W } = await spawnWorld(); setLight(W, l); await W.run(1500); assert.equal(flies(W).length, 0, where); clean(W); }
  });
  test(`spawn director: four players standing together share one cap`, async () => {
    const { W } = await spawnWorld(); setLight(W, { sky: 15 }); for (const [n, x, z] of [["B", 6, 3], ["C", -5, 3], ["D", 2, -6]]) await W.join(n, { x, y: 64, z }); let max = 0;
    for (let i = 0; i < 3000; i++) { await W.run(1); max = Math.max(max, flies(W).length); } assert.ok(max <= 10, `${max} curses around one group`); assert.ok(max >= 4); clean(W);
  });
test("spawn director: a torch-lit field at night stays free of curses", async () => { const { W } = await spawnWorld(); setLight(W, { block: 13, sky: 15 }); await W.run(1500); assert.equal(flies(W).length, 0); });
test("spawn director: a swarm is 2-4", async () => { const { W } = await spawnWorld(); setLight(W, {}); let first = -1; for (let i = 0; i < 1500 && first < 0; i++) { await W.run(1); if (flies(W).length) { await W.run(60); first = flies(W).length; } } assert.ok(first >= 2 && first <= 4, `first swarm ${first}`); });
test("spawn director: curses return after being cleared (the pending counter does not leak)", async () => {
  const { W } = await spawnWorld(); setLight(W, {}); for (let round = 0; round < 12; round++) { let n = 0; for (let i = 0; i < 1500; i++) { await W.run(1); n = Math.max(n, flies(W).length); } assert.ok(n >= 6, `round ${round}: only ${n}`); for (const f of flies(W)) W.mc.gone(f); }
  W.ov.unloaded = () => false; for (let i = 0; i < 40; i++) { W.ov.unloaded = i % 2 ? () => true : null; await W.run(53); } W.ov.unloaded = null; for (const f of flies(W)) W.mc.gone(f); await W.run(2000); assert.ok(flies(W).length >= 6, `after unloading: ${flies(W).length}`); clean(W);
});
test("spawn director: nothing in Peaceful, in rock or in unloaded chunks", async () => { for (const [name, f] of [["peaceful", (W) => { W.$.difficulty = "Peaceful"; }], ["rock", (W) => { W.ov.ground = 400; }], ["unloaded", (W) => { W.ov.unloaded = (x, z) => Math.hypot(x, z) > 9; }]]) { const { W } = await spawnWorld(); f(W); await W.run(1500); assert.equal(flies(W).length, 0, name); clean(W); } });
test("spawn director: chunk edges, build limits and other dimensions do not throw", async () => { const { W, p } = await spawnWorld(); W.ov.radius = 20; await W.run(600); p.loc = { x: .5, y: 319, z: .5 }; W.ov.ground = 319; await W.run(600); p.loc = { x: .5, y: -63, z: .5 }; W.ov.ground = -63; await W.run(600); W.changeDim(p, "nether"); await W.run(600); W.changeDim(p, "the_end"); await W.run(600); clean(W); });
test("a Black Flash scatters flyheads nearby", async () => { const { W, p } = await solo(); const a = dummy(W); const f = W.spawn(FLY, { x: 3, y: 66, z: 3 }); f.events.length = 0; W.attack(p, a, 2); await W.run(11); W.attack(p, a, 2); await W.run(4); assert.ok(f.events.includes("jjk:scatter") || f.tags.has("jjk:scatter") || f.vel.x || f.vel.z, "no reaction"); await W.run(200); assert.ok(!f.tags.has("jjk:scatter"), "scatter never ends"); clean(W); });

const BAD = /jjk\.|%s|%\d|undefined|NaN|\[object|null/;
test("HUD: readable, no raw keys, sent when it changes or every 2 s, off when switched off", async () => {
  const { W, p, st } = await solo({ grade: 2 }); await W.run(200); const idle = W.$.actionbars.length; assert.ok(idle >= 3 && idle <= 12, `${idle} action bars in 10 idle seconds`);
  const full = p.bar; st().ce = 60; await W.run(6); assert.notEqual(p.bar, full, "HUD ignores CE"); W.use(p, "jjk:blue"); await W.run(60); for (const a of W.$.actionbars) assert.doesNotMatch(strip(a.text), BAD);
  st().settings.hud = false; await W.run(100); W.resetLogs(); await W.run(200); assert.equal(W.$.actionbars.filter((a) => a.text.trim()).length, 0, "HUD still drawn"); clean(W);
});
test("toast: shares the action bar, goes away after about 2 s, survives a storm and a leave", async () => { const { W, p } = await solo(); W.ui.toast(p.$h, "jjk.toast.busy"); await W.run(6); const text = p.bar; await W.run(90); assert.notEqual(p.bar, text); for (let i = 0; i < 50; i++) W.ui.toast(p.$h, "jjk.toast.cooldown", ["3"], ["info", "good", "bad", "epic"][i % 4]); await W.run(10); assert.doesNotMatch(strip(p.bar), BAD); W.leave(p); assert.doesNotThrow(() => W.ui.toast(p.$h, "jjk.toast.busy")); await W.run(60); clean(W); });
test("handbook: 400 random walks through every page keep settings valid, text localised, icons real", async () => {
  const { W, p, st } = await solo({ grade: 3 }); const pages = new Set(), icons = new Set(), texts = []; W.$.record = false;
  p.formResponder = (f) => {
    pages.add(JSON.stringify(f.title)); for (const t of [f.title, ...f.parts.flatMap((x) => [x.label, ...(x.items ?? []).map((i) => i.label ?? i)])]) if (t !== undefined) texts.push(strip(render(t))); for (const x of f.parts) if (x.icon) icons.add(x.icon);
    if (Math.random() < .12) return { canceled: true, cancelationReason: "UserClosed" };
    if (f.kind === "modal") return { formValues: f.parts.map((x) => x.type === "toggle" ? Math.random() < .5 : x.type === "dropdown" ? Math.floor(Math.random() * x.items.length) : x.type === "slider" ? x.value : undefined) };
    const b = f.parts.filter((x) => x.type === "button"); if (f.kind === "custom") { for (const x of f.parts) if (x.ob && x.type === "toggle") x.ob.setData(!x.ob.getData()); if (b.length) b[Math.floor(Math.random() * b.length)].onClick(); return {}; } return b.length ? { selection: Math.floor(Math.random() * b.length) } : { canceled: true };
  };
  for (let i = 0; i < 400; i++) { W.use(p, "jjk:handbook"); await W.run(30); const s = st().settings; assert.ok(["low", "medium", "high"].includes(s.particles)); assert.equal(typeof s.hud, "boolean"); assert.equal(typeof s.ambience, "boolean"); }
  assert.ok(pages.size >= 3, `pages: ${[...pages]}`); assert.deepEqual([...new Set(texts.filter((t) => BAD.test(t)))].slice(0, 5), []); for (const i of icons) if (/jjk/.test(i)) assert.ok(existsSync(`${ROOT}/JJK_RP/${i.replace(/\.png$/, "")}.png`), `icon ${i}`); clean(W);
});
test("handbook: leaving, dying and changing world with the form open", async () => { for (const how of ["leave", "die", "dim"]) { const { W, p } = await solo(); p.formResponder = () => { if (how === "die") W.die(p); if (how === "dim") W.changeDim(p, "nether"); return { selection: 0 }; }; W.use(p, "jjk:handbook"); await W.run(2); if (how === "leave") W.leave(p); await W.run(60); clean(W); } });

/** Live-particle estimate per viewer over time. */
function gauge(W) {
  const live = new Map(), peak = new Map(), ids = new Map();
  W.$.sinks.push((e) => { const c = W.emitterCost(e.id, e.vars); for (const v of e.viewer ? [e.viewer] : [...W.$.players.values()].map((p) => p.name)) { const l = (live.get(v) ?? []).filter((x) => x[0] > W.tick); l.push([W.tick + c.ticks, c.live]); live.set(v, l); peak.set(v, Math.max(peak.get(v) ?? 0, l.reduce((s, x) => s + x[1], 0))); } ids.set(e.id, (ids.get(e.id) ?? 0) + 1); });
  return { peak: (n) => peak.get(n) ?? 0, reset() { peak.clear(); live.clear(); ids.clear(); }, ids };
}
const FX = (W, p) => { const h = p.$h, d = W.ov.$h, l = { x: .5, y: 65, z: 5 }, dir = { x: 0, y: 0, z: 1 }; return { blueCast: [h, l], blueTick: [d, l, .5], blueCollapse: [d, l], redCharge: [h], redRelease: [h, dir], redImpact: [d, l], purpleCharge: [h, .5], purpleMerge: [h], purpleBeam: [d, l, dir, 24], infinityOn: [h], infinityOff: [h], infinityHum: [h], infinityBlock: [h, l], dash: [h, dir], warp: [d, { x: .5, y: 64, z: .5 }, l], hit: [d, l], blackFlash: [h, l, dir, 3], zoneAura: [h], zoneEnd: [h], curseSpawn: [d, l], exorcise: [d, l], gradeUp: [h], denied: [h] }; };
test("fx: every function in the contract exists, does something, stays within 40 live particles on high, fewer on low", async () => {
  const out = {}; for (const lvl of ["high", "low"]) { const { W, p, st } = await solo({ grade: 3 }); st().settings.particles = lvl; st().settings.ambience = false; const g = gauge(W); for (const [k, a] of Object.entries(FX(W, p))) { assert.equal(typeof W.fx[k], "function", `fx.${k}`); await W.run(100); g.reset(); W.resetLogs(); W.fx[k](...a); await W.run(60); (out[k] ??= {})[lvl] = g.peak("Yuji"); assert.ok(g.ids.size || W.$.sounds.length, `${k} is silent and invisible`); } clean(W); }
  say(`fx live (high/low): ${Object.entries(out).map(([k, v]) => `${k} ${Math.round(v.high)}/${Math.round(v.low)}`).join(", ")}`);
  assert.deepEqual(Object.entries(out).filter(([, v]) => v.high > 40).map(([k, v]) => `${k}:${v.high}`), [], "over 40"); assert.deepEqual(Object.entries(out).filter(([, v]) => v.low > v.high).map(([k]) => k), []);
});
test("fx: peak of whole moves (report, sanity limit 80)", async () => { for (const [k, item] of [["blue", "jjk:blue"], ["red", "jjk:red"], ["purple", "jjk:hollow_purple"], ["infinity", "jjk:infinity"]]) { const { W, p, st } = await solo({ grade: 3 }); st().settings.particles = "high"; st().settings.ambience = false; dummy(W, 6); const g = gauge(W); W.use(p, item); await W.run(100); say(`move ${k}: peak ${Math.round(g.peak("Yuji"))} live, ${[...g.ids].map((x) => x.join(" x")).join(", ")}`); assert.ok(g.peak("Yuji") <= 80, `${k} peaks at ${g.peak("Yuji")}`); } });
test("fx: never throws, whatever it is given", async () => { const { W, p } = await solo(); const calls = FX(W, p); for (const [k, a] of Object.entries(calls)) for (const sub of [{ x: 9999, y: 9999, z: 9999 }, { x: 9999, y: 64, z: 9999 }]) assert.doesNotThrow(() => W.fx[k](...a.map((x) => x && typeof x === "object" && x.y === 65 ? sub : x)), k); assert.doesNotThrow(() => W.fx.send(W.ov.$h, "jjk:x", { x: 0, y: 9999, z: 0 })); W.leave(p); for (const [k, a] of Object.entries(calls)) assert.doesNotThrow(() => W.fx[k](...a), `${k} after leaving`); await W.run(30); assert.deepEqual(W.$.errors, []); });
test("fx: distance and setting decide who receives an effect", async () => { const { W, p } = await solo(); const f = await W.join("Far", { x: 60, y: 64, z: .5 }), n = await W.join("Near", { x: 5, y: 64, z: .5 }); for (const q of [p, f, n]) { W.st(q).settings.particles = "high"; W.st(q).settings.ambience = false; } await W.run(60); W.resetLogs(); W.fx.redImpact(W.ov.$h, { x: .5, y: 65, z: 3 }); await W.run(1); const v = new Set(W.$.particles.map((x) => x.viewer)); assert.ok(v.has("Near") && !v.has("Far"), [...v].join()); });
test("ambience: at most 12 live per player, quiet when off or on low", async () => {
  for (const [lvl, amb, quiet] of [["high", true, false], ["high", false, true], ["low", true, true]]) { const { W, p, st } = await solo(); st().settings.particles = lvl; st().settings.ambience = amb; W.spawn(FLY, { x: 6, y: 66, z: 6 }); const g = gauge(W); W.resetLogs(); for (let i = 0; i < 6000; i++) { if (i % 3 === 0) p.loc.z += .1; if (i === 3000) p.loc = { x: 20, y: 64, z: 0 }; await W.run(1); } say(`ambience ${lvl}/${amb}: peak ${g.peak("Yuji").toFixed(1)} live, ${W.$.particles.length} emitters, ${W.$.sounds.length} sounds in 5 min`); if (quiet) assert.equal(W.$.particles.length, 0, `particles with ${lvl}/${amb}`); else { assert.ok(g.ids.size + W.$.sounds.length > 5); assert.ok(g.peak("Yuji") <= 12, `peak ${g.peak("Yuji")}`); assert.ok(W.$.sounds.length < 400, "too chatty"); } clean(W); }
});

test("soak: 20 minutes, 4 players, everything at once", { timeout: 600000 }, async () => {
  const W = await boot({ noCurses: false, seed: 7 }); W.$.record = false; const g = gauge(W); const start = [[0, 0], [8, 4], [90, 0], [96, 5]]; const at = (i) => ({ x: start[i][0] + .5, y: 64, z: start[i][1] + .5 });
  for (let i = 0; i < 4; i++) W.st(await W.join(`P${i}`, at(i))).settings.particles = ["high", "medium", "low", "high"][i];
  const N = 24000, ms = [], c = W.$.counts, r = Math.random; let maxE = 0, maxC = 0, over = 0, maxT = 0, bf = 0, casts = 0, leaves = 0; await W.run(60); const base = W.mc.timerCount(); for (const k in c) c[k] = 0;
  for (let t = 0; t < N; t++) {
    W.$.spent = 0; const cur = [...W.$.players.values()], all = flies(W);
    if (t % 5 === 0) for (const f of all) { const q = cur.filter((x) => x.dim === f.dim && !x.dead).sort((a, b) => dist(a.loc, f.loc) - dist(b.loc, f.loc))[0]; if (!q) continue; const d = dist(q.loc, f.loc); if (d > 60) { W.mc.gone(f); continue; } if (d > 1.5) for (const a of ["x", "z"]) f.loc[a] += (q.loc[a] - f.loc[a]) / d * .8; f.loc.y = 65; if (d < 2 && r() < .15) W.attack(f, q, 2); }
    for (const p of cur) {
      if (p.dead) { if (r() < .05) W.respawn(p, at(+p.name[1])); continue; } if (p.hp < 20 && t % 40 === 0) p.hp++; p.ph ??= Math.floor(r() * 11);
      const f = all.find((x) => !x.gone && x.dim === p.dim && dist(x.loc, p.loc) < 3.5); if (f && (t + p.ph) % 11 === 0) W.attack(p, f, 1);
      if (t % 4 === 0) { p.loc.x += (r() - .5) * .4; p.loc.z += (r() - .5) * .4; } if (r() < .01) W.look(p, r() * 360 - 180, r() * 60 - 30);
      if (r() < .02) { casts++; W.use(p, ["jjk:blue", "jjk:red", "jjk:infinity", "jjk:hollow_purple"][Math.floor(r() * 4)], { sneak: r() < .25 }); }
      if (r() < .004) { p.isSneaking = true; W.press(p, "Jump"); p.isSneaking = false; } if (r() < .0005) W.use(p, "jjk:handbook"); if (r() < .0002) W.changeDim(p, p.dim === W.ov ? "nether" : "overworld");
    }
    if (r() < .0003 && cur.length > 2) { const p = cur[Math.floor(r() * cur.length)]; leaves++; W.leave(p); } if (cur.length < 4 && r() < .01) { const i = [0, 1, 2, 3].find((n) => !W.$.players.has(`p-P${n}`)); if (i !== undefined) await W.join(`P${i}`, at(i)); }
    await W.run(1); ms.push(W.$.spent); maxE = Math.max(maxE, W.$.entities.size); maxC = Math.max(maxC, flies(W).length); for (const p of W.$.players.values()) over = Math.max(over, flies(W).filter((f) => f.dim === p.dim && dist(f.loc, p.loc) <= 48).length); const tc = W.mc.timerCount(); maxT = Math.max(maxT, tc.once + tc.intervals + tc.jobs);
  }
  for (const p of W.$.players.values()) bf += W.st(p).blackFlashes; const s = [...ms].sort((a, b) => a - b), end = W.mc.timerCount(), per = (n) => (n / N * 20).toFixed(1);
  say(`soak: ${casts} casts, ${bf} Black Flashes, ${leaves} leaves; ${per(c.particles)} emitters/s, ${per(c.sounds)} sounds/s, ${per(c.actionbars)} action bars/s, ${(c.queries / N).toFixed(2)} entity queries/tick, ${c.spawns} spawns`);
  say(`soak: peak live particles ${[0, 1, 2, 3].map((i) => `P${i} ${Math.round(g.peak(`P${i}`))}`).join(", ")}; peak entities ${maxE}, curses ${maxC} (at most ${over} within 48 of one player); timers ${JSON.stringify(base)} -> peak ${maxT}, end ${JSON.stringify(end)}`);
  say(`soak: script ms/tick mean ${(ms.reduce((a, b) => a + b) / N).toFixed(3)}, p95 ${s[Math.floor(N * .95)].toFixed(3)}, p99 ${s[Math.floor(N * .99)].toFixed(3)}, max ${s.at(-1).toFixed(2)} (desktop CPU, includes mock overhead)`);
  clean(W); assert.ok(casts > 1000 && bf > 0, `${casts} casts, ${bf} flashes`); assert.ok(over <= 14, `${over} curses near one player`); assert.ok(end.intervals <= base.intervals + 1, "intervals pile up"); assert.ok(maxT < 60, `${maxT} timers alive at once`); assert.ok(g.peak("P0") < 250, `P0 ${g.peak("P0")}`); assert.ok(s[Math.floor(N * .99)] < 10); assert.equal(W.$.blockEdits.length, 0); assert.equal([...W.state.allStates()].length, W.$.players.size);
});


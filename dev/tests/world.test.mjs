/** Curses, HUD and handbook, effect budgets, ambience and the long soak. */
import test from "node:test";
import { existsSync } from "node:fs";
import { solo, dummy, assert, clean, boot, strip, combo, jjkParticles, gauge, checkEffects, checkEffectsAnywhere, TECHNIQUE_OF, itemOf, tamedAll } from "./helpers.mjs";
import { render, ROOT } from "./mock/packdata.mjs";

const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
const say = (s) => process.stdout.write(`# ${s}\n`);
const FLY = "jjk:flyhead"; const flies = (W) => [...W.$.entities.values()].filter((e) => e.typeId === FLY && !e.gone);
const curses = (W) => [...W.$.entities.values()].filter((e) => !e.gone && e.fam.has("curse"));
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
test("a Black Flash scatters flyheads nearby", async () => { const q = await solo(); const { W } = q; const a = dummy(W); const f = W.spawn(FLY, { x: 3, y: 66, z: 3 }); f.events.length = 0; await combo(q, a); await W.run(4); assert.ok(f.events.includes("jjk:scatter") || f.tags.has("jjk:scatter") || f.vel.x || f.vel.z, "no reaction"); await W.run(200); assert.ok(!f.tags.has("jjk:scatter"), "scatter never ends"); clean(W); });

const BAD = /jjk\.|%s|%\d|undefined|NaN|\[object|null/;
test("HUD: readable, no raw keys, sent when it changes or every 2 s, off when switched off", async () => {
  const { W, p, st } = await solo({ grade: 2 }); st().settings.hud = "simple"; await W.run(200); W.resetLogs(); await W.run(200); const idle = W.$.actionbars.length; assert.ok(idle >= 3 && idle <= 12, `${idle} action bars in 10 idle seconds`);
  const full = p.bar; st().ce = 60; await W.run(6); assert.notEqual(p.bar, full, "HUD ignores CE"); W.use(p, "jjk:blue"); await W.run(60); for (const a of W.$.actionbars) assert.doesNotMatch(strip(a.text), BAD);
  st().settings.hud = "off"; await W.run(100); W.resetLogs(); await W.run(200); assert.equal(W.$.actionbars.filter((a) => a.text.trim()).length, 0, "HUD still drawn"); clean(W);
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
  for (let i = 0; i < 400; i++) { W.use(p, "jjk:handbook"); await W.run(30); const s = st().settings; assert.ok(["low", "medium", "high"].includes(s.particles)); assert.ok(["new", "simple", "off"].includes(s.hud) && ["right", "left", "off"].includes(s.buttons)); assert.equal(typeof s.ambience, "boolean"); }
  assert.ok(pages.size >= 3, `pages: ${[...pages]}`); assert.deepEqual([...new Set(texts.filter((t) => BAD.test(t)))].slice(0, 5), []); for (const i of icons) if (/jjk/.test(i)) assert.ok(existsSync(`${ROOT}/JJK_RP/${i.replace(/\.png$/, "")}.png`), `icon ${i}`); clean(W);
});
test("handbook: leaving, dying and changing world with the form open", async () => { for (const how of ["leave", "die", "dim"]) { const { W, p } = await solo(); p.formResponder = () => { if (how === "die") W.die(p); if (how === "dim") W.changeDim(p, "nether"); return { selection: 0 }; }; W.use(p, "jjk:handbook"); await W.run(2); if (how === "leave") W.leave(p); await W.run(60); clean(W); } });

/** One call of every effect. A new one in fx.js has to be added here, or the test below complains. */
const FX = (W, p) => {
  const h = p.$h, d = W.ov.$h, l = { x: .5, y: 65, z: 5 }, floor = { x: .5, y: 64, z: 5 }, dir = { x: 0, y: 0, z: 1 };
  return {
    dismantle: [h, dir, 16, 30, 4], cut: [d, l, dir, 30], barrage: [h, dir, 6], cleave: [d, l, dir, 1.6], spiderweb: [h, 6], fugaCharge: [h, .5], fugaRelease: [h, dir], fugaBlast: [d, l, 6],
    clap: [h], swap: [d, l, { x: 4, y: 64, z: 2 }], fooled: [d, l], pebbleThrow: [h], pebbleGone: [d, l],
    dash: [h, dir], hit: [d, l], blackFlash: [h, l, dir, 3], flashNear: [h, l], zoneAura: [h], zoneEnd: [h],
    curseSpawn: [d, l], exorcise: [d, l], lurkerBurst: [d, floor], acidGulp: [d, l], acidGulpSound: [d, l], acidSpit: [d, l, dir], acidChoke: [d, l], acidSplash: [d, floor], acidSimmer: [d, floor], acidBurn: [d, floor], gradeUp: [h], maximumFull: [h], maximumArmed: [h], denied: [h],
  };
};
/** The same for limitless_fx.js. */
const LIMITLESS = (W, p) => {
  const h = p.$h, d = W.ov.$h, l = { x: .5, y: 65, z: 5 }, dir = { x: 0, y: 0, z: 1 }, on = { x: .5, y: 64, z: .5 }, body = dummy(W, 4).$h;
  return {
    phrase: [h, "purple", .5], blueCast: [h, l], blueTick: [d, l, .5], blueCollapse: [d, l], blueCharge: [h, .5], greatBlue: [h, l], greatBlueTick: [d, l, { x: .1, y: 0, z: .3 }], greatBlueEnd: [d, l], warp: [d, on, l],
    redCharge: [h, .5, true], redRelease: [h, dir, true], redFlight: [h, l, { ...l, z: 9 }, 2, true], redImpact: [d, l], greatRed: [d, l], purpleCharge: [h, .5, true], purpleMerge: [h, 18, true], purpleBeam: [d, l, dir, 48, true], unlimited: [d, l, 9],
    infinityOn: [h], infinityOff: [h], infinityHum: [h], infinityBlock: [h, l], infinityCatch: [h, l], infinityHold: [h, l], infinityFizzle: [d, l], infinityPress: [h, l], widen: [h, 10, 36, true], crushed: [d, l, dir],
    voidOpen: [h, on, 300], voidTick: [d, on, 13, .48, 300], voidClose: [d, on, 13, true], overload: [body, 40],
  };
};
/** The same for projection_fx.js. */
const PROJECTION = (W, p) => {
  const foe = dummy(W, 5).$h, glass = { target: foe, state: 0 };
  const h = p.$h, d = W.ov.$h, l = { x: .5, y: 65, z: 5 }, floor = { x: .5, y: 64, z: 5 }, dir = { x: 0, y: 0, z: 1 }, on = { x: .5, y: 64, z: .5 }, way = (far) => Array.from({ length: far * 2 + 1 }, (_, i) => ({ x: .5, y: 64, z: .5 + i / 2 }));
  return {
    speedUp: [h, 2], stuck: [h], run: [h, way(15), 3], strike: [d, l, dir], star: [h, on, 3.6], touch: [h], freeze: [foe, dir, 2], pictureOver: [glass, d, floor, dir, 2], shatter: [glass, d, floor, dir, 2],
    kick: [h, dir], pictureFlight: [glass, d, l, { ...l, z: 7 }, 2], crash: [glass, d, l, 2], sceneCharge: [h, .5, 11], scene: [h, on, 11, 40], sceneBreak: [d, on, 11], stance: [h, .5, true], stanceOver: [h], slip: [d, l, { ...l, z: 8 }],
    drawFrames: [h, dir, 22, .5, true], mach: [h, 2], topSpeed: [h, way(34), true], boom: [d, l, dir, 9, true], leader: [h, "palace.1", .5], palaceOpen: [h, on, 300], palaceTick: [d, on, 13, .92, 300], palaceClose: [d, on, 13, true], palaceCatch: [d, l], palaceStrip: [h, on, l], palaceCut: [d, l, 1],
  };
};
/** The same for shadows_fx.js. */
const SHADOWS = (W, p) => {
  const foe = dummy(W, 5).$h, h = p.$h, d = W.ov.$h, l = { x: .5, y: 65, z: 5 }, dir = { x: 0, y: 0, z: 1 }, on = { x: .5, y: 64, z: .5 }, dog = W.spawn("jjk:dog_white", { x: 3, y: 64, z: 3 }).$h;
  return {
    rise: [d, on, 1.7, true], sink: [d, on, 1.7], fall: [d, on, 1.7], call: [h, 5], ring: [d, on, 3, 20], lane: [d, on, dir, 8, 2, 20], cry: [d, l, "nue"],
    leap: [dog, dir], bite: [d, l, dir, 1.7], tongue: [d, on, l, true], nibble: [d, on], lightning: [d, on, 1.5], erupt: [d, on, 1.3], mend: [d, on, 6], paw: [d, on], gallop: [d, on, dir, true], ram: [d, l, dir], wave: [d, on, 6], claw: [d, l, dir, 2], jet: [d, l, dir, 12], cleave: [d, l, dir],
    ritual: [h, on], ritualEdge: [h, l], tamed: [h], hunt: [h, foe], mark: [foe], shadowClaw: [h, foe, dir], step: [d, on, l], merge: [h, [on, l], on, 4], click: [d, l], treasure: [h],
    gardenPhrase: [h, "garden.1", .5], gardenOpen: [h, on, 300], gardenTick: [d, on, 13, .16, 300], gardenClose: [d, on, 13, true], gardenSign: [d, on, 1.8, 12], gardenRise: [d, on, 0],
  };
};
const GREAT = ["greatBlue", "greatBlueEnd", "greatRed", "purpleBeam", "purpleMerge", "unlimited"];
const FX_HELPERS = ["particleLevel", "dustTint", "groundUnder", "model"];
test("fx: every effect does something, stays within 40 live particles on high, and gets no bigger on low", () => checkEffects("fx", FX, FX_HELPERS));
test("limitless_fx: every effect does something, the great ones stay within 130 live particles, and none gets bigger on low", () => checkEffects("limitless_fx", LIMITLESS, ["sky", "clearSky"], GREAT));
test("projection_fx: every effect does something, the great ones stay within 130 live particles, and none gets bigger on low", () => checkEffects("projection_fx", PROJECTION, ["picture", "clear"], ["scene", "sceneBreak", "topSpeed", "boom", "palaceOpen"]));
test("shadows_fx: every effect does something, the great ones stay within 130 live particles, and none gets bigger on low", () => checkEffects("shadows_fx", SHADOWS, ["wheel", "GARDEN"], ["merge", "gardenOpen", "wave", "treasure", "ritual", "lightning"]));
test("fx: peak of whole moves (report, sanity limit 120)", async () => { for (const [k, technique] of Object.entries(TECHNIQUE_OF)) { const item = itemOf(k); const { W, p, st } = await solo(); W.technique(p, technique); W.spawn("minecraft:cow", { x: 3, y: 64, z: 3 }); st().settings.particles = "high"; st().settings.ambience = false; if (k === "shadow_merge") await tamedAll(W, p); dummy(W, k === "cleave" ? 2 : 6); const g = gauge(W); W.use(p, item); await W.run(100); say(`move ${k}: peak ${Math.round(g.peak("Yuji"))} live, ${[...g.ids].map((x) => x.join(" x")).join(", ")}`); assert.ok(g.peak("Yuji") <= 120, `${k} peaks at ${g.peak("Yuji")}`); } });
test("fx: never throws, whatever it is given", async () => { await checkEffectsAnywhere("fx", FX); await checkEffectsAnywhere("limitless_fx", LIMITLESS); await checkEffectsAnywhere("projection_fx", PROJECTION); await checkEffectsAnywhere("shadows_fx", SHADOWS); });
test("fx: force breaks every kind of ground, also paths, slabs and glass", async () => {
  for (const floor of ["stone", "grass_path", "farmland", "stone_block_slab", "oak_stairs", "glass", "oak_leaves", "air"]) {
    const { W } = await solo(); W.ov.ground = -1000; for (let x = -4; x <= 4; x++) for (let z = -4; z <= 4; z++) W.ov.edit(x, 63, z, `minecraft:${floor}`); W.resetLogs(); W.limitless_fx.redImpact(W.ov.$h, { x: .5, y: 64.5, z: .5 }); const chips = jjkParticles(W).filter((x) => /chips|limitless_(ripples|patch|lightning)/.test(x.id));
    if (floor === "air") assert.equal(chips.length, 0, "rubble out of thin air"); else { assert.ok(chips.length >= 2, `nothing breaks on ${floor}`); for (const c of chips) assert.ok(c.loc.y > 63.4 && c.loc.y < 64.1, `${floor}: rubble at ${c.loc.y}`); }
  }
});
test("fx: distance and setting decide who receives an effect", async () => { const { W, p } = await solo(); const f = await W.join("Far", { x: 60, y: 64, z: .5 }), n = await W.join("Near", { x: 5, y: 64, z: .5 }); for (const q of [p, f, n]) { W.st(q).settings.particles = "high"; W.st(q).settings.ambience = false; } await W.run(60); W.resetLogs(); W.limitless_fx.redImpact(W.ov.$h, { x: .5, y: 65, z: 3 }); await W.run(1); const v = new Set(W.$.particles.map((x) => x.viewer)); assert.ok(v.has("Near") && !v.has("Far"), [...v].join()); });
test("ambience: at most 12 live per player, quiet when off or on low", async () => {
  for (const [lvl, amb, quiet] of [["high", true, false], ["high", false, true], ["low", true, true]]) { const { W, p, st } = await solo(); st().settings.particles = lvl; st().settings.ambience = amb; W.spawn(FLY, { x: 6, y: 66, z: 6 }); const g = gauge(W); W.resetLogs(); for (let i = 0; i < 6000; i++) { if (i % 3 === 0) p.loc.z += .1; if (i === 3000) p.loc = { x: 20, y: 64, z: 0 }; await W.run(1); } say(`ambience ${lvl}/${amb}: peak ${g.peak("Yuji").toFixed(1)} live, ${W.$.particles.length} emitters, ${W.$.sounds.length} sounds in 5 min`); if (quiet) assert.equal(W.$.particles.length, 0, `particles with ${lvl}/${amb}`); else { assert.ok(g.ids.size + W.$.sounds.length > 5); assert.ok(g.peak("Yuji") <= 12, `peak ${g.peak("Yuji")}`); assert.ok(W.$.sounds.length < 400, "too chatty"); } clean(W); }
});

/** Every item a player can hold, by technique. */
const ITEMS = Object.fromEntries(["limitless", "shrine", "boogie_woogie", "projection", "ten_shadows"].map((t) => [t, Object.keys(TECHNIQUE_OF).filter((k) => TECHNIQUE_OF[k] === t).map(itemOf)]));
const EFFECT_ENTITIES = /jjk:(pebble|fuga_arrow|blue_orb_max|void|palace|garden|wheel|shade|acid_spit|acid_puddle)/;
test("soak: 20 minutes, 4 players on high, medium and low, everything at once", { timeout: 600000 }, async () => {
  const W = await boot({ noCurses: false, seed: Number(process.env.SEED ?? 7) }); W.$.record = false; const g = gauge(W); const start = [[0, 0], [8, 4], [90, 0], [96, 5]]; const at = (i) => ({ x: start[i][0] + .5, y: 64, z: start[i][1] + .5 });
  const LEVEL = ["high", "medium", "low", "high"], r = Math.random, enter = async (i) => { const p = await W.join(`P${i}`, at(i)); W.st(p).settings.particles = LEVEL[i]; W.technique(p, Object.keys(ITEMS)[i === 2 ? 4 : i % 4]); return p; };
  for (let i = 0; i < 4; i++) await enter(i);
  const N = 24000, ms = [], c = W.$.counts; let maxE = 0, over = 0, maxT = 0, bf = 0, casts = 0, leaves = 0, switches = 0, shots = 0, spits = 0, most = {}; await W.run(60); const base = W.mc.timerCount(); for (const k in c) c[k] = 0; const sent = {}; let globs = 0; const met = {}; W.mc.world.afterEvents.entitySpawn.subscribe(({ entity }) => { if (entity.typeId === "jjk:acid_spit") globs++; else if (W.mc.raw(entity).fam.has("curse")) met[entity.typeId] = (met[entity.typeId] ?? 0) + 1; }); W.$.sinks.push((e) => { if (e.viewer) sent[e.viewer] = (sent[e.viewer] ?? 0) + 1; });
  for (let t = 0; t < N; t++) {
    W.$.spent = 0; const cur = [...W.$.players.values()], all = curses(W);
    if (t % 5 === 0) for (const f of all) { const q = cur.filter((x) => x.dim === f.dim && !x.dead).sort((a, b) => dist(a.loc, f.loc) - dist(b.loc, f.loc))[0]; if (!q) continue; const d = dist(q.loc, f.loc); if (d > 60) { W.mc.gone(f); continue; } if (d > 1.5) for (const a of ["x", "z"]) f.loc[a] += (q.loc[a] - f.loc[a]) / d * .8; if (f.typeId === FLY) f.loc.y = 65; if (d < 2 && r() < .15) W.attack(f, q, 2); if (f.typeId === FLY && d > 4 && r() < .04) { if (f.props.get("jjk:mood") > 3) { f.spat ??= t; if (t - f.spat < 27) continue; f.spat = undefined; f.event("jjk:recover"); } spits++; W.mc.fire("dataDrivenEntityTrigger", () => ({ entity: f.$h, eventId: "jjk:want_spit", getModifiers: () => [] })); } }
    for (const p of cur) {
      if (p.dead) { if (r() < .05) W.respawn(p, at(+p.name[1])); continue; } if (p.hp < 20 && t % 40 === 0) p.hp++;
      // They fight the way the rhythm wants it: two quick taps, a breath of about the right length, the blow.
      const f = all.find((x) => !x.gone && x.dim === p.dim && dist(x.loc, p.loc) < 3.5); p.next ??= t; if (f && t >= p.next) { W.attack(p, f, 1); p.step = ((p.step ?? 0) + 1) % 3; p.next = t + [30, 6, 12 + Math.floor(r() * 6)][p.step]; }
      if (t % 4 === 0) { p.loc.x += (r() - .5) * .4; p.loc.z += (r() - .5) * .4; } if (r() < .01) W.look(p, r() * 360 - 180, r() * 60 - 30);
      if (r() < .03) { const kit = ITEMS[W.st(p).technique]; casts++; W.use(p, kit[Math.floor(r() * 4)], { sneak: r() < .25 }); }
      if (r() < .01) { shots++; const a = r() * 6.28; W.shoot("minecraft:arrow", { x: p.loc.x + Math.sin(a) * 12, y: 65, z: p.loc.z + Math.cos(a) * 12 }, { x: -Math.sin(a) * 1.6, y: .1, z: -Math.cos(a) * 1.6 }, undefined, p.dim.id.replace("minecraft:", "")); }
      if (r() < .004) { p.isSneaking = true; W.press(p, "Jump"); p.isSneaking = false; } if (r() < .0005) W.use(p, "jjk:handbook"); if (r() < .0002) W.changeDim(p, p.dim === W.ov ? "nether" : "overworld");
      if (r() < .001) { switches++; W.st(p).lastHitTick = -1e5; W.abilities.changeTechnique(p.$h, Object.keys(ITEMS)[Math.floor(r() * 5)]); }
    }
    if (r() < .0003 && cur.length > 2) { const p = cur[Math.floor(r() * cur.length)]; leaves++; W.leave(p); } if (cur.length < 4 && r() < .01) { const i = [0, 1, 2, 3].find((n) => !W.$.players.has(`p-P${n}`)); if (i !== undefined) await enter(i); }
    await W.run(1); ms.push(W.$.spent); maxE = Math.max(maxE, W.$.entities.size); for (const p of W.$.players.values()) over = Math.max(over, curses(W).filter((f) => f.dim === p.dim && dist(f.loc, p.loc) <= 48).length); const tc = W.mc.timerCount(); maxT = Math.max(maxT, tc.once + tc.intervals + tc.jobs);
    if (t % 20 === 0) { const now = {}; for (const e of W.$.entities.values()) if (EFFECT_ENTITIES.test(e.typeId)) now[e.typeId] = (now[e.typeId] ?? 0) + 1; for (const k in now) most[k] = Math.max(most[k] ?? 0, now[k]); if (t % 200 === 0) for (const e of W.$.entities.values()) if (e.typeId === "minecraft:arrow" && e.stuck) W.mc.gone(e); }
  }
  for (const p of W.$.players.values()) bf += W.st(p).blackFlashes; const s = [...ms].sort((a, b) => a - b), per = (n) => (n / N * 20).toFixed(1); for (const p of [...W.$.players.values()]) if (W.st(p).infinity) W.use(p, "jjk:infinity"); for (const p of W.$.players.values()) W.ten_shadows.endShadows(p.id); W.config.SPAWN.chance = 0; await W.run(60); for (const f of curses(W)) W.mc.gone(f); await W.run(900); const end = W.mc.timerCount();
  say(`soak: ${casts} taps, ${switches} technique changes, ${bf} Black Flashes, ${shots} arrows, ${spits} times a Flyhead wanted to spit, ${globs} globs, ${leaves} leaves; ${per(c.particles)} emitters/s, ${per(c.sounds)} sounds/s, ${per(c.actionbars)} action bars/s, ${(c.queries / N).toFixed(2)} entity queries/tick, ${c.spawns} spawns`);
  say(`soak: emitters per player and second ${[0, 1, 2, 3].map((i) => `P${i} (${LEVEL[i]}) ${per(sent[`P${i}`] ?? 0)}`).join(", ")}; peak live particles ${[0, 1, 2, 3].map((i) => Math.round(g.peak(`P${i}`))).join(", ")}`);
  say(`soak: curses met ${JSON.stringify(met)}`);
  say(`soak: peak entities ${maxE}, most at once ${JSON.stringify(most)}, at most ${over} curses near one player; timers ${JSON.stringify(base)} -> peak ${maxT}, end ${JSON.stringify(end)}`);
  say(`soak: script ms/tick mean ${(ms.reduce((a, b) => a + b) / N).toFixed(3)}, p95 ${s[Math.floor(N * .95)].toFixed(3)}, p99 ${s[Math.floor(N * .99)].toFixed(3)}, max ${s.at(-1).toFixed(2)} (desktop CPU, includes mock overhead)`);
  clean(W); assert.ok(casts > 1000 && bf > 0 && globs > 50, `${casts} casts, ${bf} flashes, ${globs} globs`); assert.ok(over <= 2 * W.config.SPAWN.capNearPlayer, `${over} curses near one player`); /* two groups of players, each with its own, can meet */ assert.ok(end.intervals <= base.intervals, `${end.intervals} intervals left of ${base.intervals}`); assert.ok(maxT < 60, `${maxT} timers alive at once`);
  assert.ok(g.peak("P0") < 400, `P0 ${g.peak("P0")}`); assert.ok(s[Math.floor(N * .99)] < 10); assert.equal(W.$.blockEdits.length, 0); assert.equal([...W.state.allStates()].length, W.$.players.size); assert.ok((most["jjk:pebble"] ?? 0) <= 4 && (most["jjk:acid_puddle"] ?? 0) <= W.config.ACID.maxPuddles, JSON.stringify(most)); for (const e of W.$.entities.values()) assert.ok(!e.typeId.startsWith("jjk:"), `${e.typeId} is left over`);
});

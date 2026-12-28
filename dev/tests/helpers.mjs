import assert from "node:assert/strict";
import { boot as rawBoot } from "./mock/world.mjs";
import { render, lang } from "./mock/packdata.mjs";
export { assert, render, lang };
/** Every move, and the technique it belongs to. */
export const TECHNIQUE_OF = {
  blue: "limitless", red: "limitless", infinity: "limitless", purple: "limitless",
  dismantle: "shrine", cleave: "shrine", spiderweb: "shrine", fuga: "shrine",
  clap: "boogie_woogie", fake_clap: "boogie_woogie", partner_swap: "boogie_woogie", pebble: "boogie_woogie",
  frame_run: "projection", freeze_frame: "projection", missing_frame: "projection", top_speed: "projection",
  shadow_call: "ten_shadows", shadow_hunt: "ten_shadows", shadow_merge: "ten_shadows", wheel: "ten_shadows",
};

/** One player at 0,64,0 facing +Z on flat ground, natural spawns off, start-up noise gone. Infinity comes up by itself only with `reflex`: other tests need the wounds. */
export async function solo(o = {}) {
  const W = await rawBoot({ noCurses: true, ...o });
  if (o.assume) Object.assign(W.$.ASSUMPTIONS, o.assume);
  if (!o.reflex) W.config.MOVES.infinity.auto.least = Infinity;
  const p = await W.join("Yuji"); await W.run(60);
  if (o.grade) { W.grade(p, o.grade); await W.run(2); }
  W.look(p, 0, o.pitch ?? 0); W.resetLogs();
  return { W, p, st: () => W.st(p) };
}
export { rawBoot as boot };
/** A target that cannot die or drift, so only the numbers under test matter. */
export function dummy(W, z = 2, x = .5, type = "minecraft:iron_golem", y = 64) { const e = W.spawn(type, { x, y, z: z + .5 }); e.maxHp = e.hp = 1e6; return e; }
export const clean = (W, allow = []) => { const p = W.problems().filter((t) => !allow.some((a) => a.test(t))); assert.deepEqual([...new Set(p)].slice(0, 6), [], "content log must be clean"); };
export const strip = (s) => s.replace(/§./g, "").replace(/[\uE000-\uF8FF]/g, "");
/** True when the localised toast text was shown on the action bar (or as title/chat) since `from`. */
export function toastSeen(W, p, key, from = 0) {
  const k = `jjk.toast.${key}`; assert.ok(lang[k], `lang key ${k} is missing`);
  const re = new RegExp(strip(lang[k]).trim().split(/%(?:\d+\$?)?[sd]?(?=[^\d]|$)/).map((s) => s.trim().replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).filter(Boolean).join("[\\s\\S]*?"));
  return [...W.$.actionbars, ...W.$.titles, ...W.$.messages].some((a) => a.tick >= from && (a.p === p.name || a.p === "*") && re.test(strip(`${a.text}\n${a.sub ?? ""}`)));
}
export const dealtTo = (W, e, from = 0) => W.$.damage.filter((d) => d.id === e.id && d.tick >= from && d.dealt > 0);
export const near = (a, b, eps = .02) => Math.abs(a - b) <= eps;
export const jjkParticles = (W, from = 0, viewer) => W.$.particles.filter((x) => x.tick >= from && (!viewer || x.viewer === viewer || x.viewer === null));
export const countItem = (p, id) => p.inv.slots.filter((s) => s?.typeId === id).reduce((n, s) => n + s.amount, 0);
/** Feet, middle and head at all four corners of the hitbox. */
export const inBlock = (W, p) => [0.05, .9, 1.7].some((h) => [-.29, .29].some((dx) => [-.29, .29].some((dz) => p.dim.solidAt({ x: p.loc.x + dx, y: p.loc.y + h, z: p.loc.z + dz }))));

/**
 * What a player does for a Black Flash: two quick hits that stand alone, a held breath, the blow.
 * `breath` is how long they wait (by default exactly right), `misses` are taps into thin air after the second hit.
 * Returns the damage of the blow before armour, what it cost, and the tick it landed.
 */
export async function combo({ W, p, st }, target, { quick = 6, breath, misses = [], last = target, damage = 2 } = {}) {
  W.attack(p, target, damage); await W.run(quick); W.attack(p, target, damage);
  const wait = breath ?? W.combat.flashWindow(st(), W.tick)[0];
  for (let i = 1; i <= wait; i++) { await W.run(1); if (misses.includes(i)) { W.mc.swing(p); W.mc.flush(); } }
  const ce = st().ce, t = W.tick; W.attack(p, last, damage);
  const full = dealtTo(W, last, t)[0]?.full ?? 0; await W.run(1);
  return { full, paid: ce - st().ce, t };
}
/** Long enough for the next pair to stand alone again. */
export const rest = (W) => W.run(30);

/** Live-particle estimate per viewer over time. */
export function gauge(W) {
  const live = new Map(), peak = new Map(), ids = new Map();
  W.$.sinks.push((e) => { const c = W.emitterCost(e.id, e.vars); for (const v of e.viewer ? [e.viewer] : [...W.$.players.values()].map((p) => p.name)) { const l = (live.get(v) ?? []).filter((x) => x[0] > W.tick); l.push([W.tick + c.ticks, c.live]); live.set(v, l); peak.set(v, Math.max(peak.get(v) ?? 0, l.reduce((s, x) => s + x[1], 0))); } ids.set(e.id, (ids.get(e.id) ?? 0) + 1); });
  return { peak: (n) => peak.get(n) ?? 0, reset() { peak.clear(); live.clear(); ids.clear(); }, ids };
}

/**
 * Every effect a module exports: it does something, stays within 40 live particles on High (`great` ones, which come once in a long while, within 130), and gets no bigger on Low.
 * `calls(W, p)` returns { effect: [arguments] } with one call for each of them; a new effect has to be added there.
 *   test("mimic_fx: budgets", () => checkEffects("mimic_fx", (W, p) => ({ snap: [W.ov.$h, { x: .5, y: 65, z: 5 }] })));
 */
export async function checkEffects(name, calls, notEffects = [], great = []) {
  const out = {};
  for (const level of ["high", "low"]) {
    const { W, p, st } = await solo({ grade: 3 }); st().settings.particles = level; st().settings.ambience = false; const g = gauge(W), list = calls(W, p);
    assert.deepEqual(Object.keys(W[name]).filter((k) => typeof W[name][k] === "function" && !notEffects.includes(k)).sort(), Object.keys(list).sort(), `${name}: effects and test calls differ`);
    for (const [k, args] of Object.entries(list)) {
      await W.run(100); g.reset(); W.resetLogs(); W[name][k](...args); await W.run(60); (out[k] ??= {})[level] = g.peak("Yuji");
      if (level === "high") assert.ok(g.ids.size || W.$.sounds.length, `${k} is silent and invisible`);
    }
    clean(W);
  }
  process.stdout.write(`# ${name} live (high/low): ${Object.entries(out).map(([k, v]) => `${k} ${Math.round(v.high)}/${Math.round(v.low)}`).join(", ")}\n`);
  assert.deepEqual(Object.entries(out).filter(([k, v]) => v.high > (great.includes(k) ? 130 : 40)).map(([k, v]) => `${k}:${v.high}`), [], "too many live particles");
  assert.deepEqual(Object.entries(out).filter(([, v]) => v.low > v.high).map(([k]) => k), [], "bigger on low than on high");
}

/** No effect throws: not far outside the loaded world, and not after the player has left. */
export async function checkEffectsAnywhere(name, calls) {
  const { W, p } = await solo(); const list = calls(W, p);
  for (const [k, args] of Object.entries(list)) for (const sub of [{ x: 9999, y: 9999, z: 9999 }, { x: 9999, y: 64, z: 9999 }]) assert.doesNotThrow(() => W[name][k](...args.map((x) => x && typeof x === "object" && x.y === 65 ? sub : x)), k);
  W.leave(p); for (const [k, args] of Object.entries(list)) assert.doesNotThrow(() => W[name][k](...args), `${k} after leaving`);
  await W.run(30); assert.deepEqual(W.$.errors, []);
}

/** The item of a move: two of them are not called what their move is called. */
export const itemOf = (key) => ({ purple: "jjk:hollow_purple", wheel: "jjk:wheel_call" })[key] ?? `jjk:${key}`;
/** Everybody but Mahoraga is tamed, and Toad and Nue lie side by side: what every move of the Ten Shadows needs to work. */
export async function tamedAll(W, p, row = ["toad", "nue"]) {
  const st = W.st(p); st.shadows.tamed = Object.keys(W.config.SHADOWS).filter((k) => k !== "mahoraga"); W.abilities.giveKit(p.$h); await W.run(2);
  assert.ok(W.ten_shadows.layRow(p.$h, row), "the talismans do not lie in a row");
}

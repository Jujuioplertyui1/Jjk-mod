import assert from "node:assert/strict";
import { boot as rawBoot } from "./mock/world.mjs";
import { render, lang } from "./mock/packdata.mjs";
export { assert, render, lang };
export const ALL = ["blue", "red", "infinity", "purple"];

/** One player at 0,64,0 facing +Z on flat ground, natural spawns off, start-up noise gone. */
export async function solo(o = {}) {
  const W = await rawBoot({ noCurses: true, ...o });
  if (o.assume) Object.assign(W.$.ASSUMPTIONS, o.assume);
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

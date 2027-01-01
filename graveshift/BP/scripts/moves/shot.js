/** Things in flight. The script flies them itself, so they hit what they seem to hit, at any speed. */
import { glide, puff, remove, sound } from "../core/fx.js";
import { alive, foe } from "../core/hurt.js";
import { middle, wall } from "../core/space.js";
import { add, mix, mul, norm, sub } from "../core/vec.js";

/** How far along the ray the body (made a little bigger) begins, if it is hit at all. */
function into(e, from, dir, slack) {
  const { center: c, extent: x } = e.getAABB();
  let lo = 0, hi = Infinity;
  for (const a of ["x", "y", "z"]) {
    const min = c[a] - x[a] - slack - from[a], max = c[a] + x[a] + slack - from[a];
    if (Math.abs(dir[a]) < 1e-6) { if (min > 0 || max < 0) return undefined; continue; }
    const p = min / dir[a], q = max / dir[a]; lo = Math.max(lo, Math.min(p, q)); hi = Math.min(hi, Math.max(p, q));
  }
  return lo <= hi ? lo : undefined;
}
/**
 * Flies until something is in the way. Gives back { entity | block, at, dir }, or nothing when the thing was knocked out of the air.
 * @param {any} by @param {any} e
 * @param {{ from: any, dir: any, speed: number, range: number, radius?: number, trail?: string, every?: number, good?: (t: any) => boolean, skip?: Set<string>, home?: any, drop?: number }} o
 * @returns {Generator<number, any, any>}
 */
export function* fly(by, e, { from, dir, speed, range, radius = .35, trail, every = 1, good = (t) => foe(by, t), skip, home, drop = 0 }) {
  const dim = by.dimension;
  let at = from, d = norm(dir), left = range, n = 0;
  while (left > 0) {
    if (!e?.isValid || !by.isValid) return undefined;
    if (home && alive(home)) d = norm(mix(d, norm(sub(middle(home), at)), .55));
    if (drop) d = norm({ x: d.x, y: d.y - drop, z: d.z });
    const s = Math.min(speed, left), w = wall(dim, at, d, s + .1);
    let hit, near = w ? w.range : s;
    for (const t of dim.getEntities({ location: add(at, mul(d, s / 2)), maxDistance: s / 2 + 2.6, excludeFamilies: ["gs_prop"] })) {
      if (t.id === by.id || skip?.has(t.id) || !good(t)) continue;
      const r = into(t, at, d, radius); if (r !== undefined && r <= near) { near = r; hit = t; }
    }
    if (hit) { at = add(at, mul(d, near)); return { entity: hit, at, dir: d }; }
    if (w) return { block: w.block, face: w.face, at: add(at, mul(d, Math.max(0, w.range - .15))), dir: d };
    at = add(at, mul(d, s)); left -= s; glide(e, at);
    if (trail && n++ % every === 0) puff(dim, trail, at);
    yield 1;
  }
  return { at, dir: d };
}

const SHOT = /arrow$|fireball|wither_skull|trident|snowball|potion|llama_spit|shulker_bullet|wind_charge|^gs:can$|^gs:key$/;
/** Knocks everything flying out of the air near a point. Returns how many. */
export function stopShots(dim, at, r, by, sounds = true) {
  let n = 0;
  try {
    for (const e of dim.getEntities({ location: at, maxDistance: r })) {
      if (!SHOT.test(e.typeId) || e.getComponent("minecraft:projectile")?.owner?.id === by?.id) continue;
      const l = e.location; puff(dim, "sparks_steel", l); if (sounds && !n) sound(dim, "shut_block", l, { volume: 1.2 }); remove(e); n++;
    }
  } catch { /* not loaded */ }
  return n;
}

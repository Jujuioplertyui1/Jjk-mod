/** Questions about the world: what is under, in front of, or in the way. Every one answers something sensible when a chunk is missing. */
import { add, dirOf, dist, flat, mul, norm, sub, up } from "./vec.js";

/** First solid block along a ray, and the exact point where it was met. */
export function wall(dim, from, dir, far) {
  const d = norm(dir);
  try {
    const hit = dim.getBlockFromRay(from, d, { maxDistance: Math.ceil(far) + 1, includePassableBlocks: false, includeLiquidBlocks: false });
    if (!hit) return undefined;
    const b = hit.block.location, f = hit.faceLocation;
    // The far faces report 0 where 1 is meant.
    const at = { x: b.x + (hit.face === "East" ? 1 : f.x), y: b.y + (hit.face === "Up" ? f.y || 1 : f.y), z: b.z + (hit.face === "South" ? 1 : f.z) };
    const range = dist(from, at);
    return range <= far ? { block: hit.block, face: hit.face, at, range } : undefined;
  } catch { return undefined; }
}
export const clear = (dim, from, to, slack = .2) => { const d = sub(to, from), l = Math.hypot(d.x, d.y, d.z); return l < .05 || !wall(dim, from, d, l - slack); };
/** The ground below a point (looks a little above it first). */
export function ground(dim, at, above = 1.6, below = 8) { const hit = wall(dim, up(at, above), { x: 0, y: -1, z: 0 }, above + below); return hit && { y: hit.at.y, block: hit.block }; }
/** Room overhead, in blocks. */
export function headroom(dim, at, far) { const hit = wall(dim, at, { x: 0, y: 1, z: 0 }, far); return hit ? hit.range : far; }

const AIRY = /air$|water$|lava$|grass$|fern$|flower|tulip|torch|rail$|vine|carpet|snow_layer|button|sign|dandelion|poppy|orchid|allium|bluet|daisy|lily|petals|sapling|mushroom$|roots|sprouts|light_block|fire$|dead_bush|wheat|beetroot|pressure_plate|lever|tripwire|wire$|repeater|comparator|sugar_cane|kelp|seagrass|web$|bush$|leaf_litter/;
function open(dim, x, y, z) { const b = dim.getBlock({ x, y, z }); return !!b && AIRY.test(b.typeId); }
/** Would a person fit with their feet here? */
export function fits(dim, at, h = 1.8) {
  try {
    for (const dx of [-.3, .3]) for (const dz of [-.3, .3]) for (let y = 0; y <= h; y += .9) if (!open(dim, Math.floor(at.x + dx), Math.floor(at.y + .05 + y), Math.floor(at.z + dz))) return false;
    return true;
  } catch { return false; }
}
/** A place to stand close to `at`, tried from near to far. */
export function footing(dim, at, tries = [[0, 0]]) {
  for (const [dx, dz] of tries) {
    const p = { x: at.x + dx, y: at.y, z: at.z + dz }, g = ground(dim, p, 2.2, 5);
    if (g && Math.abs(g.y - at.y) < 4) { const q = { x: p.x, y: g.y, z: p.z }; if (fits(dim, q) && !/lava|fire|magma|cactus/.test(g.block.typeId)) return q; }
  }
  return undefined;
}
export const AROUND = [[0, 0], [.8, 0], [-.8, 0], [0, .8], [0, -.8], [1.5, 1.5], [-1.5, 1.5], [1.5, -1.5], [-1.5, -1.5], [2.5, 0], [-2.5, 0], [0, 2.5], [0, -2.5]];

/** What the debris and dust of this ground look like. */
export function soil(block) {
  const t = block?.typeId ?? "";
  if (/arcade_tile/.test(t)) return "tile";
  if (/snow|ice|quartz|white_|calcite|diorite/.test(t)) return "snow";
  if (/red_sand|terracotta|netherrack|nether|crimson|brick|mud|copper/.test(t)) return "red";
  if (/sand|end_stone|hay|birch|bamboo/.test(t)) return "sand";
  if (/grass|moss|leaves|podzol|mycelium/.test(t)) return "grass";
  if (/planks|log|wood|door|chest|barrel|crafting|bookshelf|slab|stairs|fence/.test(t) && !/stone|cobble|slate/.test(t)) return "wood";
  if (/dirt|farmland|path|clay|gravel|soul|root/.test(t)) return "dirt";
  return "stone";
}
/** Particles exist for fewer grounds than debris does. */
export const dust = (s) => (s === "wood" || s === "grass" ? "dirt" : s);

/** Where somebody looks: a creature in the way (with a little help for thumbs), a wall, or thin air. */
export function aim(p, far, good, help = 9) {
  const dim = p.dimension, eye = p.getHeadLocation(), dir = p.getViewDirection();
  const w = wall(dim, eye, dir, far), reach = w ? w.range : far;
  let best, score = Infinity;
  const cone = Math.cos((help * Math.PI) / 180);
  for (const e of dim.getEntities({ location: add(eye, mul(dir, reach / 2)), maxDistance: reach / 2 + 3, excludeFamilies: ["gs_prop"] })) {
    if (e.id === p.id || !good(e)) continue;
    const c = middle(e), to = sub(c, eye), l = Math.hypot(to.x, to.y, to.z);
    if (l > far + 1 || l < .01) continue;
    const cos = (to.x * dir.x + to.y * dir.y + to.z * dir.z) / l, off = Math.sqrt(Math.max(0, 1 - cos * cos)) * l;
    if (cos <= 0 || (off > .75 && cos < cone)) continue;
    const s = off * 3 + l * .15;
    if (s < score && clear(dim, eye, c)) { best = e; score = s; }
  }
  if (best) return { entity: best, at: middle(best), dir, eye };
  return { entity: undefined, at: w ? w.at : add(eye, mul(dir, far)), dir, eye, wall: w };
}
export function middle(e) { const { x, y, z } = e.location; return { x, y: (y + e.getHeadLocation().y) / 2, z }; }
export const facing = (e) => flat(dirOf(e.getRotation().y));

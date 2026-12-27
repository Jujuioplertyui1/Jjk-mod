/**
 * What every effect is made of: particles sent per viewer, sounds, camera shake, the colour of the ground.
 * Used by fx.js (the moves) and by the effect file of each curse (<curse>_fx.js). Nothing here throws.
 *
 *   export function snap(dimension, at) {
 *     safe(() => {
 *       emit(dimension, "mimic_splinter", at);          // the readable layer: everybody in range gets it
 *       extra(dimension, "mimic_dust", at);             // decoration: gone on Low, and first to go when much happens at once
 *       sound(dimension, "mimic_snap", at, 1);
 *       later(3, () => emit(dimension, "mimic_crumb", at));
 *     });
 *   }
 */
import { CameraShakeType, MolangVariableMap, system } from "@minecraft/server";
import { DEFAULT_PARTICLES, LOOP, PARTICLE_LEVELS } from "./config.js";
import { hitPoint } from "./space.js";
import { getState } from "./state.js";

/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Dimension} Dimension */

/** @param {() => void} fn */
export const safe = (fn) => {
  try {
    fn();
  } catch {
    // Unloaded chunk, player gone mid-effect: an effect may be lost, the game must not be.
  }
};
/** @param {number} ticks @param {() => void} fn */
export const later = (ticks, fn) => void system.runTimeout(() => safe(fn), ticks);
/** Now, or in a while. @param {number} ticks @param {() => void} fn */
export const after = (ticks, fn) => (ticks > 0 ? later(ticks, fn) : safe(fn));

export const at = (a, d, k = 1) => ({ x: a.x + d.x * k, y: a.y + d.y * k, z: a.z + d.z * k });
export const up = (a, y) => ({ x: a.x, y: a.y + y, z: a.z });
export const between = (a, b) => ({ x: b.x - a.x, y: b.y - a.y, z: b.z - a.z });
export const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
export const unit = (d) => {
  const l = Math.hypot(d.x, d.y, d.z);
  return l > 1e-4 ? { x: d.x / l, y: d.y / l, z: d.z / l } : { x: 0, y: 1, z: 0 };
};
export const dirVars = (d) => ({ dx: d.x, dy: d.y, dz: d.z });
/** Which of the eight pictures an effect that is sent anew every step should show. */
export const frame = () => Math.floor(system.currentTick / LOOP.fast) % 8;

/** Point in front of the eyes, offset to the right hand (side 1) or left hand (side -1), under the crosshair. */
export function hand(player, forward, side = 1, drop = 0.3) {
  const v = player.getViewDirection();
  const flat = Math.hypot(v.x, v.z) || 1;
  const p = at(player.getHeadLocation(), v, forward);
  return { x: p.x + (-v.z / flat) * side, y: p.y - drop, z: p.z + (v.x / flat) * side };
}

/** @param {Player} player */
export function particleLevel(player) {
  let key = DEFAULT_PARTICLES;
  try {
    key = getState(player)?.settings?.particles ?? key;
  } catch {
    // state not ready yet
  }
  return PARTICLE_LEVELS[key] ?? PARTICLE_LEVELS[DEFAULT_PARTICLES];
}

/** @param {number} amt @param {Record<string, number>} [vars] */
function molang(amt, vars) {
  const map = new MolangVariableMap();
  map.setFloat("variable.amt", amt);
  if (vars) for (const k in vars) map.setFloat(`variable.${k}`, vars[k]);
  return map;
}

/** Players of a dimension, read once per tick however many effects fire. */
let viewersTick = -1;
/** @type {Map<string, { player: Player, loc: Vector3, level: { mult: number, view: number } }[]>} */
const viewersCache = new Map();
export function viewers(dim) {
  if (viewersTick !== system.currentTick) {
    viewersTick = system.currentTick;
    viewersCache.clear();
  }
  const known = viewersCache.get(dim.id);
  if (known) return known;
  /** @type {{ player: Player, loc: Vector3, level: { mult: number, view: number } }[]} */
  const list = [];
  for (const player of dim.getPlayers()) {
    safe(() => list.push({ player, loc: player.location, level: particleLevel(player) }));
  }
  viewersCache.set(dim.id, list);
  return list;
}

/** Secondary sends allowed in a 5 tick window. A crowd of effects at once sheds decoration, never the readable layer. */
const BUSY = { window: 5, limit: 40, start: 0, count: 0 };
function busy() {
  if (system.currentTick - BUSY.start >= BUSY.window) {
    BUSY.start = system.currentTick;
    BUSY.count = 0;
  }
  return ++BUSY.count > BUSY.limit;
}

const EYES = 1.62; // blocks above the feet

/**
 * `share` thins the particles out. `front` moves the picture that many blocks toward whoever is looking:
 * a flash in the middle of a body would be hidden by that body. Whoever is that body does not get it in the eyes.
 * @param {Dimension} dim @param {string} id without namespace @param {Vector3} loc
 * @param {Record<string, number>} [vars] @param {boolean} [secondary]
 */
export function emit(dim, id, loc, vars, secondary = false) {
  if (secondary && busy()) return;
  for (const { player, loc: feet, level } of viewers(dim)) {
    if (secondary && level.mult < 0.5) continue; // Low drops decoration first
    const far = dist(feet, loc);
    if (far > level.view) continue;
    if (vars?.front && Math.hypot(feet.x - loc.x, feet.z - loc.z) < 0.5) continue;
    const where = vars?.front ? at(loc, unit(between(loc, up(feet, EYES))), Math.min(vars.front, far * 0.4)) : loc;
    safe(() => player.spawnParticle(`jjk:${id}`, where, molang(level.mult * (vars?.share ?? 1), vars)));
  }
}
export const extra = (dim, id, loc, vars) => emit(dim, id, loc, vars, true);
/**
 * For pictures that are not the same from every side: `choose` is asked once for everybody in range and names the particle and its variables, or nothing.
 * @param {Dimension} dim @param {Vector3} loc @param {(eye: Vector3, player: Player) => [string, Record<string, number>] | undefined} choose
 */
export function emitEach(dim, loc, choose) {
  for (const { player, loc: feet, level } of viewers(dim)) {
    if (dist(feet, loc) > level.view) continue;
    const own = choose(up(feet, EYES), player);
    if (own) safe(() => player.spawnParticle(`jjk:${own[0]}`, loc, molang(level.mult, own[1])));
  }
}

const vary = (pitch, spread = 0.06) => pitch * (1 + (Math.random() * 2 - 1) * spread);
/** A sound carries 16 blocks, times its volume when that is above 1. So a far hit needs a high volume just to be heard. */
export function sound(dim, id, loc, volume = 1, pitch = 1) {
  safe(() => dim.playSound(`jjk.${id}`, loc, { volume, pitch: vary(pitch) }));
}
export function soundTo(player, id, volume = 1, pitch = 1, spread = 0.03) {
  safe(() => player.playSound(`jjk.${id}`, { volume, pitch: vary(pitch, spread) }));
}

/** Camera nudge, fading with distance. Never on Low. */
export function shake(dim, loc, radius, intensity, duration) {
  for (const { player, loc: eye, level } of viewers(dim)) {
    const near = 1 - dist(eye, loc) / radius;
    if (near <= 0 || level.mult < 0.5) continue;
    safe(() => player.camera.addShake({ type: CameraShakeType.Rotational, intensity: Math.max(0.01, intensity * near), duration }));
  }
}

/** The lights go out for a blink, on one screen only. Dark, never white. Never on Low, and never twice in a row. */
export function blink(player) {
  if (particleLevel(player).mult < 0.5 || !every(player, "blink", 40)) return;
  safe(() => player.camera.fade({ fadeColor: { red: 0.03, green: 0, blue: 0.01 }, fadeTime: { fadeInTime: 0, holdTime: 0.03, fadeOutTime: 0.14 } }));
}

/** True at most once per `ticks` for this player and effect, however often the caller loops. */
const lastRun = new Map();
export function every(player, key, ticks) {
  const id = `${player.id}/${key}`;
  const now = system.currentTick;
  if (now - (lastRun.get(id) ?? -1e9) < ticks) return false;
  if (lastRun.size > 120) for (const [k, t] of lastRun) if (now - t > 1200) lastRun.delete(k);
  lastRun.set(id, now);
  return true;
}

/** @type {[RegExp, number, number, number][]} */
const TINTS = [
  [/snow|powder|ice|quartz|calcite|bone|wool.*white/, 0.84, 0.88, 0.92],
  [/red_sand|terracotta|brick|mangrove|acacia/, 0.6, 0.38, 0.27],
  [/sand|end_stone|birch/, 0.78, 0.71, 0.53],
  [/nether|crimson|soul|magma/, 0.38, 0.24, 0.23],
  [/deepslate|blackstone|basalt|sculk|coal|obsidian/, 0.27, 0.27, 0.31],
  [/grass_block|moss|leaves|short_grass|tall_grass|fern|azalea/, 0.38, 0.48, 0.27],
  [/dirt|mud|podzol|farmland|path|mycelium|roots/, 0.44, 0.34, 0.25],
  [/log|plank|wood|oak|spruce|jungle|cherry|bamboo/, 0.5, 0.39, 0.26],
];
/** Quiet dust colour of a block type. @param {string | undefined} typeId */
export function dustTint(typeId = "") {
  for (const [re, r, g, b] of TINTS) if (re.test(typeId)) return { r, g, b };
  return { r: 0.5, g: 0.5, b: 0.51 }; // stone and everything else
}
/** One block read. Undefined when unloaded, or nothing solid is underfoot. */
export function groundUnder(player) {
  try {
    const block = player.dimension.getBlock(up(player.location, -0.3));
    return !block || block.isAir ? undefined : block.typeId;
  } catch {
    return undefined;
  }
}

const DOWN = { x: 0, y: -1, z: 0 };
/**
 * The top of the floor below a point, and its colour. Undefined in the air.
 * A ray, because `getBlockBelow` does not see slabs, stairs, glass, farmland and village paths.
 * @param {Dimension} dim @param {Vector3} loc @param {number} [reach] whole blocks
 */
export function floorUnder(dim, loc, reach = 3) {
  try {
    const hit = dim.getBlockFromRay(up(loc, 0.2), DOWN, { maxDistance: reach, includePassableBlocks: false, includeLiquidBlocks: false });
    return hit && { at: { x: loc.x, y: hitPoint(hit).y + 0.03, z: loc.z }, tint: dustTint(hit.block.typeId) };
  } catch {
    return undefined;
  }
}

/** Force that reaches the ground breaks it, in the ground's own colour. @param {Dimension} dim @param {Vector3} loc @param {number} s @param {string} [mark] a flat particle for the floor @param {number} [share] how much of the usual debris */
export function breakGround(dim, loc, s, mark, share = 0.75) {
  const floor = floorUnder(dim, loc);
  if (!floor) return;
  if (mark) emit(dim, mark, floor.at, { s });
  emit(dim, "chips", floor.at, { ...floor.tint, s, share });
  extra(dim, "ground_dust", floor.at, { ...floor.tint, s, share });
}

/**
 * The one sign all curses share for "this is where it lands": a ring on the ground, and a stroke that grows inside it.
 * When the two meet, it hits. It is never thinned out, not even on Low.
 * @param {Dimension} dim @param {Vector3} loc the middle @param {number} radius @param {number} ticks until it hits
 */
export function warnRing(dim, loc, radius, ticks) {
  const where = up(floorUnder(dim, up(loc, 1), 4)?.at ?? loc, 0.03);
  const vars = { s: radius, life: ticks / 20 };
  for (const id of ["warn_shade", "warn_ring", "warn_stroke"]) emit(dim, id, where, vars);
}

/**
 * The same sign for a path: two rows of sparks along its edges, and a wave that runs down it the way the blow will come.
 * @param {Dimension} dim @param {Vector3} from the middle of its near end @param {Vector3} dir flat, length 1
 * @param {number} length up to 16 blocks @param {number} width @param {number} ticks until it hits
 */
export function warnLane(dim, from, dir, length, width, ticks) {
  const pieces = Math.max(1, Math.min(4, Math.round(length / 3.5)));
  for (let i = 0; i < pieces; i++) {
    const start = at(from, dir, (length * i) / pieces);
    const where = up(floorUnder(dim, up(start, 1), 4)?.at ?? start, 0.03);
    emit(dim, "warn_lane", where, { dx: dir.x, dz: dir.z, l: length / pieces, w: width / 2, from: i / pieces, to: (i + 1) / pieces, life: ticks / 20 });
  }
}

/**
 * A model that is only there to be seen. Its own timer removes it if nobody else does.
 * @param {Dimension} dim @param {string} typeId @param {Vector3} loc @param {number} [yaw]
 */
export function model(dim, typeId, loc, yaw) {
  /** @type {Entity | undefined} */
  let entity;
  safe(() => {
    entity = dim.spawnEntity(typeId, loc, yaw === undefined ? undefined : { initialRotation: yaw });
  });
  return {
    remove: () => safe(() => entity?.isValid && entity.remove()),
    /** @param {Vector3} to */
    move: (to) => safe(() => entity?.isValid && entity.teleport(to)),
  };
}

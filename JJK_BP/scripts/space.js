/**
 * Small vector, aiming and room helpers shared by every technique. Nothing here keeps state.
 */
import { Direction } from "@minecraft/server";

/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */

/** @param {Vector3} a @param {Vector3} b @param {number} [scale] @returns {Vector3} */
export const add = (a, b, scale = 1) => ({ x: a.x + b.x * scale, y: a.y + b.y * scale, z: a.z + b.z * scale });
/** @param {Vector3} a @param {Vector3} b @returns {Vector3} */
export const sub = (a, b) => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z });
/** @param {Vector3} v @param {number} k @returns {Vector3} */
export const times = (v, k) => ({ x: v.x * k, y: v.y * k, z: v.z * k });
/** @param {Vector3} a @param {Vector3} b */
export const dot = (a, b) => a.x * b.x + a.y * b.y + a.z * b.z;
/** @param {Vector3} v */
export const length = (v) => Math.sqrt(dot(v, v));
/** Straight up when there is no direction to speak of. @param {Vector3} v @returns {Vector3} */
export function unit(v) {
  const size = length(v);
  return size > 1e-4 ? times(v, 1 / size) : { x: 0, y: 1, z: 0 };
}

/** Middle of the body. @param {Entity} entity @returns {Vector3} */
export function bodyCentre(entity) {
  const { x, y, z } = entity.location;
  return { x, y: y + (entity.getHeadLocation().y - y) * 0.55, z };
}

/**
 * Distance along a ray to the point nearest `p`, and how far `p` is from it.
 * @param {Vector3} from @param {Vector3} dir @param {number} len @param {Vector3} p
 */
export function nearestOnRay(from, dir, len, p) {
  const along = Math.max(0, Math.min(len, dot(sub(p, from), dir)));
  return { along, off: length(sub(p, add(from, dir, along))) };
}

/** Where a ray met a block. On a full block the game reports the top, east and south face as 0 instead of 1. @param {import("@minecraft/server").BlockRaycastHit} hit @returns {Vector3} */
export function hitPoint({ block, face, faceLocation: at }) {
  /** @param {Direction} side @param {number} value */
  const far = (side, value) => (face === side && value < 1e-3 ? 1 : value);
  return add(block.location, { x: far(Direction.East, at.x), y: far(Direction.Up, at.y), z: far(Direction.South, at.z) });
}

/**
 * Free distance along a ray before a solid block, at most `max`.
 * @param {Dimension} dim @param {Vector3} from @param {Vector3} dir @param {number} max
 */
export function clearDistance(dim, from, dir, max) {
  try {
    // The game cuts maxDistance down to whole blocks.
    const hit = dim.getBlockFromRay(from, dir, { maxDistance: Math.ceil(max), includePassableBlocks: false, includeLiquidBlocks: false });
    return hit ? Math.min(max, length(sub(hitPoint(hit), from))) : max;
  } catch {
    return max; // unloaded or outside the world: nothing there to stop on
  }
}

/** Nothing solid between two points. @param {Dimension} dim @param {Vector3} from @param {Vector3} to */
export function canSee(dim, from, to) {
  const path = sub(to, from);
  const far = length(path);
  return far < 0.5 || clearDistance(dim, from, times(path, 1 / far), far) >= far - 0.6;
}

/**
 * The visible entity closest to the crosshair. Forgiving, because thumbs on glass are not a mouse.
 * @param {Player} player @param {Entity[]} candidates @param {number} range @param {number} [degrees] how far off the crosshair may be
 * @returns {Entity | undefined}
 */
export function aimedAt(player, candidates, range, degrees = 9) {
  const eye = player.getHeadLocation();
  const dir = player.getViewDirection();
  const ranked = candidates
    .map((entity) => {
      const centre = bodyCentre(entity);
      const { along, off } = nearestOnRay(eye, dir, range, centre);
      // Close targets are big on screen, so half a block always counts as on target.
      return { entity, centre, along, angle: (Math.atan2(Math.max(0, off - 0.5), Math.max(0.5, along)) * 180) / Math.PI };
    })
    .filter(({ along, angle }) => along > 0 && along < range && angle <= degrees)
    .sort((a, b) => a.angle - b.angle || a.along - b.along);
  return ranked.find(({ centre }) => canSee(player.dimension, eye, centre))?.entity;
}

const WIDE = 0.29; // half a player, minus a hair
const TALL = 1.78;
const ACROSS = [-WIDE, -0.174, -0.058, 0.058, 0.174, WIDE]; // closer together than the thinnest post
const LEVELS = [0.1, 0.5, 0.9, 1.3, 1.7];
const LEEWAY = [0, 0.5, -1, -1.82].flatMap((y) =>
  [[0, 0], [0.32, 0], [-0.32, 0], [0, 0.32], [0, -0.32], [0.32, 0.32], [0.32, -0.32], [-0.32, 0.32], [-0.32, -0.32]].map(([x, z]) => ({ x, y, z })));

/**
 * A whole player fits with the feet here. `tryTeleport` answers that for mobs, but says yes to everything for players.
 * Rays see the true shape of slabs, stairs, fences and panes, and pass carpets, snow and plants.
 * @param {Dimension} dim @param {Vector3} feet
 */
export function fitsPlayer(dim, feet) {
  /** @param {number} x @param {number} y @param {number} z */
  const at = (x, y, z) => add(feet, { x, y, z });
  const corners = [[-WIDE, -WIDE], [WIDE, -WIDE], [-WIDE, WIDE], [WIDE, WIDE]];
  /** @type {(import("@minecraft/server").Block | undefined)[]} */
  let cells;
  try {
    cells = corners.flatMap(([x, z]) => [0.01, 0.9, 1.79].map((y) => dim.getBlock(at(x, y, z))));
  } catch {
    return false; // above or below the world
  }
  if (cells.some((block) => !block)) return false; // not loaded
  if (cells.every((block) => block?.isAir)) return true;
  /** @param {Vector3} from @param {Vector3} dir @param {number} far */
  const clear = (from, dir, far) => clearDistance(dim, from, dir, far) >= far;
  // A ray does not see the shape it starts in, so go both ways.
  return corners.every(([x, z]) => clear(at(x, 0.01, z), { x: 0, y: 1, z: 0 }, TALL) && clear(at(x, 0.01 + TALL, z), { x: 0, y: -1, z: 0 }, TALL))
    && LEVELS.every((y) => ACROSS.every((side) =>
      clear(at(-WIDE, y, side), { x: 1, y: 0, z: 0 }, WIDE * 2) && clear(at(side, y, -WIDE), { x: 0, y: 0, z: 1 }, WIDE * 2)));
}

/** The nearest spot where a player fits: away from a wall, up onto a step, down from a ceiling. @param {Dimension} dim @param {Vector3} at @returns {Vector3 | undefined} */
export function roomFor(dim, at) {
  return LEEWAY.map((step) => add(at, step)).find((feet) => fitsPlayer(dim, feet));
}

/** Something to land on, however far down. The void has none. @param {Dimension} dim @param {Vector3} feet */
export function hasGround(dim, feet) {
  try {
    // Without the passable ones the game overlooks slabs, glass and leaves as well.
    return dim.getBlockBelow(feet, { includeLiquidBlocks: true, includePassableBlocks: true }) !== undefined;
  } catch {
    return false;
  }
}

/** One bad target must not end the technique for the rest. @param {() => void} action */
export function safely(action) {
  try {
    action();
  } catch {
    // The target died or unloaded between the query and now.
  }
}

const PASSABLE = /(^minecraft:(short_grass|tall_grass|fern|large_fern|deadbush|snow_layer|vine|glow_lichen|water|flowing_water|torch|.*_torch|.*_carpet|.*_tulip|dandelion|poppy|cornflower|allium|oxeye_daisy|azure_bluet|blue_orchid|lily_of_the_valley|seagrass|kelp))$/;
const BAD_FLOOR = /lava|fire|magma|cactus|sweet_berry|wither_rose|powder_snow|portal|gateway/;
const MAX_DROP = 3;
/** Nothing to stand on: it burns, stings or takes you away. @param {string} typeId */
export const isBadFloor = (typeId) => BAD_FLOOR.test(typeId);

/** @param {Dimension} dim @param {Vector3} location */
export function isOpen(dim, location) {
  const block = dim.getBlock(location);
  return block !== undefined && (block.isAir || PASSABLE.test(block.typeId));
}

/** Two blocks of room with safe ground close below. @param {Dimension} dim @param {Vector3} feet */
export function isSafeToStand(dim, feet) {
  if (!isOpen(dim, feet) || !isOpen(dim, { x: feet.x, y: feet.y + 1, z: feet.z })) return false;
  for (let drop = 1; drop <= MAX_DROP + 1; drop++) {
    const below = dim.getBlock({ x: feet.x, y: feet.y - drop, z: feet.z });
    if (!below || BAD_FLOOR.test(below.typeId)) return false;
    if (below.typeId.endsWith("water")) return true;
    if (!below.isAir && !PASSABLE.test(below.typeId)) return true;
  }
  return false;
}

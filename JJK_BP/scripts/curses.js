/**
 * The spawn director: curses gather in the dark near players.
 * Everything here is slow and local: a few block reads per player every SPAWN.checkEvery ticks.
 *
 * Most gatherings are a swarm of Flyheads. A curse that comes alone brings its own way to arrive:
 *   addSpawner("jjk:mimic", (player, near) => { …find a place, spawn it…; return true; });
 * SPAWN.kinds in config.js says how often, from which grade on, and how many of them may be near one player.
 */
import { Difficulty, GameMode, LiquidType, system, world } from "@minecraft/server";
import { flinch, isWatched } from "./brain.js";
import { CURSES, SPAWN } from "./config.js";
import * as fx from "./fx.js";
import { length, sub } from "./space.js";
import { getState } from "./state.js";

/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("@minecraft/server").Player} Player */

/** @typedef {(player: Player, near: Entity[]) => boolean} Plant brings one curse into the world somewhere around the player; true when it has come */

const FLYHEAD = "jjk:flyhead";
/** Curses are born from human fear, so the End has none. */
const NO_CURSES = new Set(["minecraft:the_end"]);
const VERTICAL_RANGE = 8;
const SWARM_SPREAD = 2;
/** The gathering effect plays first, then the curse steps out of it. */
const EMERGE_DELAY = 12;
const EMERGE_STAGGER = 5;
/** How far below a random spot to look for ground. */
const GROUND_BELOW = 12;
/** The two ways a long body can lie along the blocks, with the direction it then faces. */
const LYING = [{ yaw: 0, x: 0, z: 1 }, { yaw: 90, x: 1, z: 0 }];
/** Curses on their way out but not in the world yet; they count toward the cap. */
let emerging = 0;
/** How each curse that comes alone arrives. @type {Map<string, Plant>} */
const planters = new Map();
/** When the next one of a kind may come to a player. Key: player id and type. @type {Map<string, number>} */
const quietUntil = new Map();

/** @param {string} type @param {Plant} plant */
export function addSpawner(type, plant) {
  planters.set(type, plant);
}

/** @param {number} min @param {number} max */
export function between(min, max) {
  return min + Math.random() * (max - min);
}

/** Air at the spot and just above it. @param {Dimension} dimension @param {Vector3} at */
export function isOpen(dimension, at) {
  if (!dimension.isChunkLoaded(at)) return false;
  const { min, max } = dimension.heightRange;
  if (at.y <= min || at.y + 1 >= max) return false;
  return [0, 1].every((up) => dimension.getBlock({ x: at.x, y: at.y + up, z: at.z })?.isAir === true);
}

/** The engine already dims the sky at night here (open sky reads 4), so one check covers caves, night and torches.
 * @param {Dimension} dimension @param {Vector3} at */
export function isDark(dimension, at) {
  return dimension.getLightLevel(at) <= SPAWN.maxLight;
}

/** Open, dark, and with room to fly on every side. @param {Dimension} dimension @param {Vector3} at */
export function isLair(dimension, at) {
  if (!isOpen(dimension, at) || !isDark(dimension, at)) return false;
  return [[1, 0], [-1, 0], [0, 1], [0, -1]].every(([x, z]) => isOpen(dimension, { x: at.x + x, y: at.y, z: at.z + z }));
}

/** Centre of the block, so a curse never starts inside a wall. @param {Vector3} at @returns {Vector3} */
export function centre(at) {
  return { x: Math.floor(at.x) + 0.5, y: Math.floor(at.y) + 0.1, z: Math.floor(at.z) + 0.5 };
}

/** A random spot around a player, not too close. @param {Vector3} location @param {number} [least] @param {number} [most] @returns {Vector3} */
export function around({ x, y, z }, least = SPAWN.minDistance + 1, most = SPAWN.maxDistance) {
  const angle = Math.random() * Math.PI * 2;
  const distance = between(least, most);
  return centre({ x: x + Math.cos(angle) * distance, y: y + between(-VERTICAL_RANGE, VERTICAL_RANGE), z: z + Math.sin(angle) * distance });
}

/** @param {Player} player @returns {Vector3 | undefined} */
export function findLair({ dimension, location }) {
  for (let i = 0; i < SPAWN.attempts; i++) {
    const at = around(location);
    if (!isLair(dimension, at)) continue;
    if (dimension.getPlayers({ location: at, maxDistance: SPAWN.minDistance, closest: 1 }).length === 0) return at;
  }
  return undefined;
}

/** Firm ground, and on it at most what a stream would wash away: grass, leaf litter, a little snow.
 * @param {Dimension} dimension @param {Vector3} at */
export function holdsBody(dimension, at) {
  const block = dimension.isChunkLoaded(at) ? dimension.getBlock(at) : undefined;
  if (!block || block.isLiquid || block.isWaterlogged || block.isLiquidBlocking(LiquidType.Water)) return false;
  return block.below()?.isLiquidBlocking(LiquidType.Water) === true;
}

/**
 * A place to lie in the dark, on the ground somewhere below a random spot. The search passes through leaves, so it is never
 * up in a tree. The body is two blocks long and needs room in front and behind; a wall at its side may stay.
 * @param {Dimension} dimension @param {Vector3} from @returns {{ at: Vector3, yaw: number } | undefined}
 */
export function findBed(dimension, from) {
  if (!isOpen(dimension, from)) return undefined;
  const ground = dimension.getBlockBelow(from, { maxDistance: GROUND_BELOW, includePassableBlocks: false });
  if (!ground) return undefined;
  const at = { x: from.x, y: ground.y + 1, z: from.z };
  /** @param {number} x @param {number} z */
  const fits = (x, z) => holdsBody(dimension, { x: at.x + x, y: at.y, z: at.z + z });
  if (!isDark(dimension, at) || !fits(0, 0)) return undefined;
  const ways = Math.random() < 0.5 ? LYING : [...LYING].reverse();
  const way = ways.find(({ x, z }) => fits(x, z) && fits(-x, -z));
  return way && { at, yaw: way.yaw + (Math.random() < 0.5 ? 180 : 0) + between(-25, 25) };
}

/** No player has the spot on their screen, and none stands close to it. @param {Dimension} dimension @param {Vector3} at @param {number} [least] */
export function isUnseen(dimension, at, least = SPAWN.minDistance) {
  return !dimension
    .getPlayers({ location: at, maxDistance: SPAWN.countRadius })
    .some((player) => isWatched(player, at) || length(sub(player.location, at)) < least);
}

/**
 * A place for a body that comes without the gathering effect, because that would give an ambush away. So it may only appear
 * where nobody is looking; if there is no such place, the swarm stays a swarm and the next check tries again.
 * @param {Player} player
 */
export function findHide({ dimension, location }) {
  for (let i = 0; i < SPAWN.attempts; i++) {
    const bed = findBed(dimension, around(location));
    if (bed && isUnseen(dimension, bed.at)) return bed;
  }
  return undefined;
}

/**
 * Level ground in the dark with room above it, for something that stands. `half` is how far the level part reaches from
 * the middle: 0 = one block, 1 = three by three. One step up or down at the edge does not matter.
 * @param {Player} player
 * @param {{ least?: number, most?: number, half?: number, height?: number, unseen?: boolean, tries?: number }} [wish]
 * @returns {Vector3 | undefined}
 */
export function findStage({ dimension, location }, { least = SPAWN.minDistance + 1, most = SPAWN.maxDistance, half = 0, height = 2, unseen = false, tries = SPAWN.attempts } = {}) {
  for (let i = 0; i < tries; i++) {
    const from = around(location, least, most);
    if (!isOpen(dimension, from)) continue;
    const ground = dimension.getBlockBelow(from, { maxDistance: GROUND_BELOW, includePassableBlocks: false });
    if (!ground) continue;
    const at = { x: from.x, y: ground.y + 1, z: from.z };
    if (!isDark(dimension, at) || !isRoomy(dimension, at, half, height)) continue;
    if (length(sub(at, location)) < least || (unseen && !isUnseen(dimension, at, least))) continue;
    return at;
  }
  return undefined;
}

/** Ground to stand on under the middle and the rim, and air above both. @param {Dimension} dimension @param {Vector3} at @param {number} half @param {number} height */
export function isRoomy(dimension, at, half, height) {
  const rim = half > 0 ? [[-half, -half], [half, -half], [-half, half], [half, half], [half, 0], [-half, 0], [0, half], [0, -half]] : [];
  if (at.y + height >= dimension.heightRange.max) return false;
  return [[0, 0], ...rim].every(([x, z]) => {
    const step = [0, 1, -1].find((y) => holdsBody(dimension, { x: at.x + x, y: at.y + y, z: at.z + z }));
    if (step === undefined || (x === 0 && z === 0 && step !== 0)) return false;
    for (let y = step + 1; y < height; y++) if (dimension.getBlock({ x: at.x + x, y: at.y + y, z: at.z + z })?.isAir !== true) return false;
    return true;
  });
}

/** The gathering effect, and then the curse steps out of it. @param {Dimension} dimension @param {Vector3} at @param {number} delay @param {string} [type] */
export function emerge(dimension, at, delay, type = FLYHEAD) {
  emerging++;
  system.runTimeout(() => {
    try {
      if (!isOpen(dimension, at)) {
        emerging--;
        return;
      }
      fx.curseSpawn(dimension, at);
      system.runTimeout(() => {
        emerging--;
        try {
          if (isOpen(dimension, at)) dimension.spawnEntity(type, at);
        } catch {
          // the chunk unloaded while it was gathering
        }
      }, EMERGE_DELAY);
    } catch {
      emerging--; // the chunk unloaded before it began
    }
  }, delay);
}

/** How much of the room near a player these take up: a strong curse leaves none for a swarm. @param {Entity[]} near */
export function crowd(near) {
  return near.reduce((sum, { typeId }) => sum + (Object.hasOwn(CURSES, typeId) ? CURSES[/** @type {keyof typeof CURSES} */ (typeId)].weight : 1), emerging);
}

/** One curse that comes alone, in place of a swarm. The rare kinds are asked first. @param {Player} player @param {Entity[]} near @param {number} room */
function plantOne(player, near, room) {
  const now = system.currentTick;
  const { gradeIndex } = getState(player);
  for (const [type, { chance, grade, cap, rest }] of Object.entries(SPAWN.kinds)) {
    const plant = planters.get(type);
    const key = `${player.id} ${type}`;
    if (!plant || Math.random() >= chance || gradeIndex < grade || now < (quietUntil.get(key) ?? 0)) continue;
    if (near.filter(({ typeId }) => typeId === type).length >= cap) continue;
    if (room * 2 < CURSES[/** @type {keyof typeof CURSES} */ (type)].weight || !plant(player, near)) continue;
    if (rest > 0) quietUntil.set(key, now + rest);
    return true;
  }
  return false;
}

/** @param {Player} player */
function direct(player) {
  if (!player.isValid || player.getGameMode() === GameMode.Spectator) return;
  const { dimension, location } = player;
  if (NO_CURSES.has(dimension.id) || Math.random() >= SPAWN.chance) return;

  const near = dimension.getEntities({ location, maxDistance: SPAWN.countRadius, families: ["curse"] });
  const room = SPAWN.capNearPlayer - crowd(near);
  if (room <= 0 || plantOne(player, near, room)) return;
  const lair = findLair(player);
  if (!lair) return;

  const [least, most] = SPAWN.swarm;
  const size = Math.min(room, Math.floor(between(least, most + 1)));
  for (let i = 0; i < size; i++) {
    const at = i === 0 ? lair : centre({
      x: lair.x + between(-SWARM_SPREAD, SWARM_SPREAD),
      y: lair.y + between(-1, 1.5),
      z: lair.z + between(-SWARM_SPREAD, SWARM_SPREAD),
    });
    if (isOpen(dimension, at)) emerge(dimension, at, 1 + i * EMERGE_STAGGER);
  }
}

/**
 * A Black Flash close by: every curse reacts in its own way, see `flinch` in brain.js.
 * @param {Dimension} dimension @param {Vector3} from @param {number} radius @param {string} [exceptId]
 */
export function scatterCurses(dimension, from, radius, exceptId) {
  /** @type {Entity[]} */
  let curses = [];
  try {
    curses = dimension.getEntities({ families: ["curse"], location: from, maxDistance: radius });
  } catch {
    return;
  }
  for (const curse of curses) {
    try {
      if (curse.isValid && curse.id !== exceptId) flinch(curse, from);
    } catch {
      // it died in the same tick
    }
  }
}

export function registerCurses() {
  world.afterEvents.playerLeave.subscribe(({ playerId }) => {
    for (const key of quietUntil.keys()) if (key.startsWith(`${playerId} `)) quietUntil.delete(key);
  });

  system.runInterval(() => {
    if (!world.gameRules.doMobSpawning || world.getDifficulty() === Difficulty.Peaceful) return;
    for (const player of world.getAllPlayers()) {
      try {
        direct(player);
      } catch (error) {
        console.warn(`[JJK] curse spawn: ${error}`);
      }
    }
  }, SPAWN.checkEvery);
}

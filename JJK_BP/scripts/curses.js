/**
 * The spawn director (curses gather in the dark near players) and curse reactions.
 * Everything here is slow and local: a few block reads per player every SPAWN.checkEvery ticks.
 */
import { Difficulty, GameMode, LiquidType, system, world } from "@minecraft/server";
import { SPAWN } from "./config.js";
import * as fx from "./fx.js";
import { dot, length, sub } from "./space.js";
import { getState } from "./state.js";

/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("@minecraft/server").Player} Player */

const FLYHEAD = "jjk:flyhead";
const LURKER = "jjk:lurker";
/** Curses are born from human fear, so the End has none. */
const NO_CURSES = new Set(["minecraft:the_end"]);
const VERTICAL_RANGE = 8;
const SWARM_SPREAD = 2;
/** The gathering effect plays first, then the curse steps out of it. */
const EMERGE_DELAY = 12;
const EMERGE_STAGGER = 5;
/** How far below a random spot a Lurker looks for ground to lie on. */
const GROUND_BELOW = 12;
/** Cosine of 60 degrees. A wide phone screen shows a little over 50 to each side, so what lies outside is out of sight. */
const VIEW_EDGE = 0.5;
/** The two ways a Lurker can lie along the blocks, with the direction it then faces. */
const LYING = [{ yaw: 0, x: 0, z: 1 }, { yaw: 90, x: 1, z: 0 }];
/** Curses on their way out but not in the world yet; they count toward the cap. */
let emerging = 0;

/** @param {number} min @param {number} max */
function between(min, max) {
  return min + Math.random() * (max - min);
}

/** Air at the spot and just above it. @param {Dimension} dimension @param {Vector3} at */
function isOpen(dimension, at) {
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
function isLair(dimension, at) {
  if (!isOpen(dimension, at) || !isDark(dimension, at)) return false;
  return [[1, 0], [-1, 0], [0, 1], [0, -1]].every(([x, z]) => isOpen(dimension, { x: at.x + x, y: at.y, z: at.z + z }));
}

/** Centre of the block, so a curse never starts inside a wall. @param {Vector3} at @returns {Vector3} */
function centre(at) {
  return { x: Math.floor(at.x) + 0.5, y: Math.floor(at.y) + 0.1, z: Math.floor(at.z) + 0.5 };
}

/** A random spot around a player, not too close. @param {Vector3} location @returns {Vector3} */
function around({ x, y, z }) {
  const angle = Math.random() * Math.PI * 2;
  const distance = between(SPAWN.minDistance + 1, SPAWN.maxDistance);
  return centre({ x: x + Math.cos(angle) * distance, y: y + between(-VERTICAL_RANGE, VERTICAL_RANGE), z: z + Math.sin(angle) * distance });
}

/** @param {Player} player @returns {Vector3 | undefined} */
function findLair({ dimension, location }) {
  for (let i = 0; i < SPAWN.attempts; i++) {
    const at = around(location);
    if (!isLair(dimension, at)) continue;
    if (dimension.getPlayers({ location: at, maxDistance: SPAWN.minDistance, closest: 1 }).length === 0) return at;
  }
  return undefined;
}

/** Firm ground, and on it at most what a stream would wash away: grass, leaf litter, a little snow.
 * @param {Dimension} dimension @param {Vector3} at */
function holdsBody(dimension, at) {
  const block = dimension.isChunkLoaded(at) ? dimension.getBlock(at) : undefined;
  if (!block || block.isLiquid || block.isWaterlogged || block.isLiquidBlocking(LiquidType.Water)) return false;
  return block.below()?.isLiquidBlocking(LiquidType.Water) === true;
}

/**
 * A place to lie in the dark, on the ground somewhere below a random spot. The search passes through leaves, so it is never
 * up in a tree. The body is two blocks long and needs room in front and behind; a wall at its side may stay.
 * @param {Dimension} dimension @param {Vector3} from @returns {{ at: Vector3, yaw: number } | undefined}
 */
function findBed(dimension, from) {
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

/** @param {Player} player @param {Vector3} at */
function isInView(player, at) {
  const path = sub(at, player.getHeadLocation());
  return dot(path, player.getViewDirection()) > length(path) * VIEW_EDGE;
}

/**
 * A Lurker comes without the gathering effect, because that would give the ambush away. So it may only appear where nobody
 * is looking; if there is no such place, the swarm stays a swarm and the next check tries again.
 * @param {Player} player
 */
function findHide({ dimension, location }) {
  for (let i = 0; i < SPAWN.attempts; i++) {
    const bed = findBed(dimension, around(location));
    if (!bed) continue;
    const { at } = bed;
    const witnesses = dimension.getPlayers({ location: at, maxDistance: SPAWN.countRadius });
    if (!witnesses.some((player) => isInView(player, at) || length(sub(player.location, at)) < SPAWN.minDistance)) return bed;
  }
  return undefined;
}

/** One Lurker in place of a swarm, already flat on the ground. @param {Player} player @param {Entity[]} near the curses around that player */
function plantLurker(player, near) {
  if (getState(player).gradeIndex < SPAWN.lurkerGrade) return false;
  if (near.filter(({ typeId }) => typeId === LURKER).length >= SPAWN.lurkerCap) return false;
  const bed = findHide(player);
  if (!bed) return false;
  player.dimension.spawnEntity(LURKER, bed.at, { initialRotation: bed.yaw });
  return true;
}

/** @param {Dimension} dimension @param {Vector3} at @param {number} delay */
function emerge(dimension, at, delay) {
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
          if (isOpen(dimension, at)) dimension.spawnEntity(FLYHEAD, at);
        } catch {
          // the chunk unloaded while it was gathering
        }
      }, EMERGE_DELAY);
    } catch {
      emerging--; // the chunk unloaded before it began
    }
  }, delay);
}

/** @param {Player} player */
function direct(player) {
  if (!player.isValid || player.getGameMode() === GameMode.Spectator) return;
  const { dimension, location } = player;
  if (NO_CURSES.has(dimension.id) || Math.random() >= SPAWN.chance) return;

  const near = dimension.getEntities({ location, maxDistance: SPAWN.countRadius, families: ["curse"] });
  const room = SPAWN.capNearPlayer - near.length - emerging;
  if (room <= 0) return;
  if (Math.random() < SPAWN.lurkerChance && plantLurker(player, near)) return;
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
 * A Black Flash close by: Flyheads break off and flee for a moment, a Lurker only staggers and then goes on.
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
      if (!curse.isValid || curse.id === exceptId) continue;
      if (curse.typeId === LURKER) curse.triggerEvent("jjk:flinch");
      if (curse.typeId !== FLYHEAD) continue;
      const x = curse.location.x - from.x;
      const z = curse.location.z - from.z;
      const away = Math.max(0.5, Math.hypot(x, z));
      curse.triggerEvent("jjk:scatter");
      curse.applyKnockback({ x: (x / away) * 0.7, z: (z / away) * 0.7 }, 0.25);
    } catch {
      // it died in the same tick
    }
  }
}

export function registerCurses() {
  // The Lurker decides on its own when to strike; the script only hears about it and lets the ground break open.
  world.afterEvents.dataDrivenEntityTrigger.subscribe(({ entity }) => {
    if (entity.isValid) fx.lurkerBurst(entity.dimension, entity.location);
  }, { entityTypes: [LURKER], eventTypes: ["jjk:burst"] });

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

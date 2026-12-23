/**
 * The spawn director (curses gather in the dark near players) and curse reactions.
 * Everything here is slow and local: a few block reads per player every SPAWN.checkEvery ticks.
 */
import { Difficulty, GameMode, system, world } from "@minecraft/server";
import { SPAWN } from "./config.js";
import * as fx from "./fx.js";

/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("@minecraft/server").Player} Player */

const FLYHEAD = "jjk:flyhead";
/** Curses are born from human fear, so the End has none. */
const NO_CURSES = new Set(["minecraft:the_end"]);
const VERTICAL_RANGE = 8;
const SWARM_SPREAD = 2;
/** The gathering effect plays first, then the curse steps out of it. */
const EMERGE_DELAY = 12;
const EMERGE_STAGGER = 5;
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

/** @param {Player} player @returns {Vector3 | undefined} */
function findLair(player) {
  const { dimension, location } = player;
  for (let i = 0; i < SPAWN.attempts; i++) {
    const angle = Math.random() * Math.PI * 2;
    const distance = between(SPAWN.minDistance + 1, SPAWN.maxDistance);
    const at = centre({
      x: location.x + Math.cos(angle) * distance,
      y: location.y + between(-VERTICAL_RANGE, VERTICAL_RANGE),
      z: location.z + Math.sin(angle) * distance,
    });
    if (!isLair(dimension, at)) continue;
    if (dimension.getPlayers({ location: at, maxDistance: SPAWN.minDistance, closest: 1 }).length === 0) return at;
  }
  return undefined;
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

  const near = dimension.getEntities({ location, maxDistance: SPAWN.countRadius, families: ["curse"] }).length;
  const room = SPAWN.capNearPlayer - near - emerging;
  if (room <= 0) return;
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
 * Nearby Flyheads break off and flee for a moment.
 * @param {Dimension} dimension @param {Vector3} from @param {number} radius @param {string} [exceptId]
 */
export function scatterCurses(dimension, from, radius, exceptId) {
  /** @type {import("@minecraft/server").Entity[]} */
  let swarm = [];
  try {
    swarm = dimension.getEntities({ type: FLYHEAD, location: from, maxDistance: radius });
  } catch {
    return;
  }
  for (const curse of swarm) {
    try {
      if (!curse.isValid || curse.id === exceptId) continue;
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

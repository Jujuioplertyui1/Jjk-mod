/**
 * Per-player progress and runtime state. Saved as one JSON string on the player.
 */
import { system } from "@minecraft/server";
import { CE, DEFAULT_PARTICLES, GRADES, MOVES, PARTICLE_LEVELS } from "./config.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {"low" | "medium" | "high"} ParticleLevel */
/** @typedef {keyof typeof MOVES} MoveKey */
/**
 * @typedef {object} PlayerState
 * @property {string} id
 * @property {number} ce
 * @property {number} xp
 * @property {number} gradeIndex
 * @property {number} kills
 * @property {number} blackFlashes
 * @property {number} bestChain
 * @property {{ particles: ParticleLevel, hud: boolean, ambience: boolean }} settings
 * @property {boolean} infinity
 * @property {number} zoneUntil
 * @property {number} chain
 * @property {number} chainAt
 * @property {number} lastHitTick
 * @property {Record<string, number>} cooldowns
 * @property {null | { key: string, startedAt: number, until: number }} casting
 * @property {boolean} freeCe runtime only: true in creative, where spendCe costs nothing
 * @property {boolean} isNew runtime only: no save existed when this player was loaded
 */

const SAVE_KEY = "jjk:save";
const SAVE_VERSION = 1;
/** A tick far enough in the past to never count as recent. */
const LONG_AGO = -100000;

/** @type {Map<string, PlayerState>} */
const states = new Map();
/** Last saved JSON per player and when it was written. @type {Map<string, { json: string, at: number }>} */
const saves = new Map();

/**
 * @param {unknown} value
 * @param {number} fallback
 */
function count(value, fallback) {
  return typeof value === "number" && Number.isFinite(value) && value >= 0 ? value : fallback;
}

/** @param {number} index */
function clampGrade(index) {
  return Math.max(0, Math.min(GRADES.length - 1, Math.floor(index)));
}

/** @param {Player} player @returns {string | undefined} */
function readSave(player) {
  try {
    const raw = player.getDynamicProperty(SAVE_KEY);
    return typeof raw === "string" ? raw : undefined;
  } catch {
    return undefined;
  }
}

/** @param {string | undefined} raw @returns {Record<string, any>} */
function parseSave(raw) {
  if (!raw) return {};
  try {
    const data = JSON.parse(raw);
    return data && typeof data === "object" ? data : {};
  } catch {
    return {};
  }
}

/** @param {PlayerState} st */
function serialize(st) {
  return JSON.stringify({
    v: SAVE_VERSION,
    ce: Math.round(st.ce * 10) / 10,
    xp: st.xp,
    gradeIndex: st.gradeIndex,
    kills: st.kills,
    blackFlashes: st.blackFlashes,
    bestChain: st.bestChain,
    settings: st.settings,
  });
}

/** @param {Player} player @returns {PlayerState} */
export function getState(player) {
  const id = player.id;
  const known = states.get(id);
  if (known) return known;

  const raw = readSave(player);
  const data = parseSave(raw);
  const settings = data.settings && typeof data.settings === "object" ? data.settings : {};
  const gradeIndex = clampGrade(count(data.gradeIndex, 0));
  const max = GRADES[gradeIndex].maxCe;
  /** @type {PlayerState} */
  const st = {
    id,
    ce: Math.min(max, count(data.ce, max)),
    xp: count(data.xp, GRADES[gradeIndex].xp),
    gradeIndex,
    kills: count(data.kills, 0),
    blackFlashes: count(data.blackFlashes, 0),
    bestChain: count(data.bestChain, 0),
    settings: {
      particles: /** @type {ParticleLevel} */ (
        Object.hasOwn(PARTICLE_LEVELS, settings.particles) ? settings.particles : DEFAULT_PARTICLES
      ),
      hud: settings.hud !== false,
      ambience: settings.ambience !== false,
    },
    infinity: false,
    zoneUntil: 0,
    chain: 0,
    chainAt: LONG_AGO,
    lastHitTick: LONG_AGO,
    cooldowns: {},
    casting: null,
    freeCe: false,
    isNew: raw === undefined,
  };
  states.set(id, st);
  saves.set(id, { json: raw ?? "", at: system.currentTick });
  return st;
}

/** @param {string} playerId */
export function dropState(playerId) {
  states.delete(playerId);
  saves.delete(playerId);
}

/** Writes now if anything changed. Safe in before-events. @param {Player} player */
export function saveState(player) {
  const st = states.get(player.id);
  if (!st) return;
  const json = serialize(st);
  const last = saves.get(st.id);
  if (last?.json === json) {
    last.at = system.currentTick;
    return;
  }
  try {
    player.setDynamicProperty(SAVE_KEY, json);
    saves.set(st.id, { json, at: system.currentTick });
  } catch (error) {
    console.warn(`[JJK] Could not save ${st.id}: ${error}`);
  }
}

/** Saves at most once per interval. @param {Player} player @param {number} now @param {number} interval */
export function autoSave(player, now, interval) {
  const last = saves.get(player.id);
  if (last && now - last.at >= interval) saveState(player);
}

/** @param {PlayerState} st */
export function maxCe(st) {
  return GRADES[st.gradeIndex].maxCe;
}

/** Grade output only; the zone bonus is added by combat.js. @param {PlayerState} st */
export function output(st) {
  return GRADES[st.gradeIndex].output;
}

/** @param {PlayerState} st @param {number} [now] */
export function inZone(st, now = system.currentTick) {
  return now < st.zoneUntil;
}

/** @param {PlayerState} st @param {string} key */
export function hasMove(st, key) {
  const move = MOVES[/** @type {MoveKey} */ (key)];
  return move !== undefined && st.gradeIndex >= move.gradeIndex;
}

/** @param {PlayerState} st @param {number} n @returns {boolean} false (and nothing spent) when there is not enough */
export function spendCe(st, n) {
  if (st.freeCe) return true;
  if (st.ce < n) return false;
  st.ce -= n;
  return true;
}

/** @param {PlayerState} st @param {number} ticks */
export function regenCe(st, ticks) {
  const max = maxCe(st);
  if (st.ce >= max) return;
  st.ce = Math.min(max, st.ce + (max * CE.regenPerSecond * ticks) / 20);
}

/** @param {Player} player @param {number} n @returns {{ gained: number, gradeUp: boolean }} */
export function addXp(player, n) {
  const st = getState(player);
  const gained = Math.max(0, n);
  st.xp += gained;
  let gradeUp = false;
  while (st.gradeIndex < GRADES.length - 1 && st.xp >= GRADES[st.gradeIndex + 1].xp) {
    st.gradeIndex++;
    gradeUp = true;
  }
  if (gradeUp) saveState(player);
  return { gained, gradeUp };
}

/** Sets the grade and moves XP to its starting value. @param {Player} player @param {number} index */
export function setGrade(player, index) {
  const st = getState(player);
  st.gradeIndex = clampGrade(index);
  st.xp = GRADES[st.gradeIndex].xp;
  st.ce = Math.min(st.ce, maxCe(st));
  saveState(player);
}

/** @returns {Iterable<PlayerState>} */
export function allStates() {
  return states.values();
}

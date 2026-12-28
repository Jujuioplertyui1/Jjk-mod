/**
 * Per-player progress and runtime state. Saved as one JSON string on the player.
 */
import { system } from "@minecraft/server";
import { BLACK_FLASH, CE, CURSES, DEFAULT_PARTICLES, DEFAULT_TECHNIQUE, GRADES, MAXIMUM, MOVES, PARTICLE_LEVELS, SHADOWS, TECHNIQUES } from "./config.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {"low" | "medium" | "high"} ParticleLevel */
/** @typedef {"new" | "simple" | "off"} HudStyle new = the panel, simple = one line above the hotbar */
/** @typedef {"right" | "left" | "off"} ButtonSide */
/** @typedef {keyof typeof MOVES} MoveKey */
/** @typedef {keyof typeof TECHNIQUES} TechniqueKey */
/** @typedef {keyof typeof SHADOWS} ShadowKey */
/**
 * @typedef {object} PlayerState
 * @property {string} id
 * @property {number} ce
 * @property {number} xp
 * @property {number} gradeIndex
 * @property {TechniqueKey} technique
 * @property {boolean} chosen false until the player picked it, so the Handbook asks first
 * @property {number} kills
 * @property {number} blackFlashes
 * @property {number} bestChain
 * @property {Record<string, number>} journal how many of each curse this player exorcised, by type id. 0 = met, but not beaten yet
 * @property {number} maximum the MAX gauge, 0 to MAXIMUM.full
 * @property {{ particles: ParticleLevel, hud: HudStyle, buttons: ButtonSide, ambience: boolean, plain: boolean }} settings plain = menus without our own look
 * @property {number} bookTries how often the Handbook was closed before a single tap ever came from our own look. -1: a tap came, the look works here
 * @property {{ tamed: ShadowKey[], chosen: ShadowKey }} shadows Ten Shadows: who follows this player, and who comes at the next call
 * @property {Record<string, number>} fallen runtime only: until when a fallen shikigami rests
 * @property {boolean} infinity
 * @property {boolean} armed runtime only: the next move goes out at maximum output
 * @property {number} boostUntil runtime only: until then every blow is a maximum one
 * @property {number} chargeFrom runtime only: until then the gauge rests
 * @property {number} burnoutUntil runtime only: after a domain the technique is gone for a while
 * @property {number} domainUntil runtime only: how long the player's own domain stands
 * @property {number} speed runtime only: runs in a row, see speedOf
 * @property {number} speedUntil runtime only: until then they still count
 * @property {number} zoneUntil
 * @property {number} chain
 * @property {number} chainAt
 * @property {number} lastHitTick
 * @property {[number, number]} hitGaps ticks between the last three contacts, newest last
 * @property {number} beat runtime only: where the Black Flash window opens right now
 * @property {number} beatAt when that beat was picked
 * @property {Record<string, number>} cooldowns
 * @property {null | { key: string, startedAt: number, until: number }} casting
 * @property {boolean} freeCe runtime only: true in creative, where spendCe costs nothing
 * @property {boolean} isNew runtime only: no save existed when this player was loaded
 */

/** @type {HudStyle[]} */
export const HUD_STYLES = ["new", "simple", "off"];
/** @type {ButtonSide[]} */
export const BUTTON_SIDES = ["right", "left", "off"];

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

/** Where a Black Flash window opens: never the same place twice in a row. @param {number} [last] */
function pickBeat(last) {
  const [from, to] = BLACK_FLASH.beat;
  const beats = [];
  for (let beat = from; beat <= to; beat++) if (beat !== last) beats.push(beat);
  return beats[Math.floor(Math.random() * beats.length)];
}

/** Moves the hidden beat somewhere else. @param {PlayerState} st @param {number} [now] */
export function moveBeat(st, now = system.currentTick) {
  st.beat = pickBeat(st.beat);
  st.beatAt = now;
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

/** Only curses that exist and numbers that make sense. @param {unknown} saved @returns {Record<string, number>} */
function readJournal(saved) {
  const pages = /** @type {Record<string, unknown>} */ (saved && typeof saved === "object" ? saved : {});
  return Object.fromEntries(Object.keys(CURSES).filter((type) => count(pages[type], -1) >= 0).map((type) => [type, Math.floor(count(pages[type], 0))]));
}

/** The dogs are always there. @param {any} saved @returns {PlayerState["shadows"]} */
function readShadows(saved) {
  const names = /** @type {ShadowKey[]} */ (Object.keys(SHADOWS));
  const tamed = names.filter((key) => key === "dogs" || (Array.isArray(saved?.tamed) && saved.tamed.includes(key)));
  return { tamed, chosen: tamed.includes(saved?.chosen) ? saved.chosen : "dogs" };
}

/** @param {PlayerState} st */
function serialize(st) {
  return JSON.stringify({
    v: SAVE_VERSION,
    ce: Math.round(st.ce * 10) / 10,
    xp: st.xp,
    gradeIndex: st.gradeIndex,
    technique: st.technique,
    chosen: st.chosen,
    kills: st.kills,
    blackFlashes: st.blackFlashes,
    bestChain: st.bestChain,
    maximum: Math.round(st.maximum),
    journal: st.journal,
    settings: st.settings,
    shadows: st.shadows,
    bookTries: st.bookTries,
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
    technique: /** @type {TechniqueKey} */ (Object.hasOwn(TECHNIQUES, data.technique) ? data.technique : DEFAULT_TECHNIQUE),
    chosen: Object.keys(data).length > 0 && data.chosen !== false, // whoever has a save from before v0.4 has long since chosen
    kills: count(data.kills, 0),
    blackFlashes: count(data.blackFlashes, 0),
    bestChain: count(data.bestChain, 0),
    maximum: Math.min(MAXIMUM.full, count(data.maximum, 0)),
    journal: readJournal(data.journal),
    settings: {
      particles: /** @type {ParticleLevel} */ (
        Object.hasOwn(PARTICLE_LEVELS, settings.particles) ? settings.particles : DEFAULT_PARTICLES
      ),
      hud: HUD_STYLES.includes(settings.hud) ? settings.hud : settings.hud === false ? "off" : "new", // before v0.4 it was only on or off
      buttons: BUTTON_SIDES.includes(settings.buttons) ? settings.buttons : "right",
      ambience: settings.ambience !== false,
      plain: settings.plain === true,
    },
    bookTries: data.bookTries === -1 ? -1 : count(data.bookTries, 0),
    shadows: readShadows(data.shadows),
    fallen: {},
    infinity: false,
    armed: false,
    boostUntil: 0,
    chargeFrom: 0,
    burnoutUntil: 0,
    domainUntil: 0,
    speed: 0,
    speedUntil: 0,
    zoneUntil: 0,
    chain: 0,
    chainAt: LONG_AGO,
    lastHitTick: LONG_AGO,
    hitGaps: [-LONG_AGO, -LONG_AGO],
    beat: pickBeat(),
    beatAt: system.currentTick,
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

/** Projection Sorcery: how fast the player is right now, 0 to SPEED.most. @param {PlayerState} st @param {number} [now] */
export function speedOf(st, now = system.currentTick) {
  return now < st.speedUntil ? st.speed : 0;
}

/** The four moves of the player's technique, in unlock order. @param {PlayerState} st @returns {MoveKey[]} */
export function movesOf(st) {
  return /** @type {MoveKey[]} */ (TECHNIQUES[st.technique]);
}

/** What Infinity takes every second. The Six Eyes get better at it with every grade. @param {PlayerState} st */
export function infinityUpkeep(st) {
  const { cePerSecond, cheaper, gradeIndex } = MOVES.infinity;
  return Math.max(1, cePerSecond - cheaper * Math.max(0, st.gradeIndex - gradeIndex));
}

/** Part of the player's technique, and unlocked at their grade. @param {PlayerState} st @param {string} key */
export function hasMove(st, key) {
  const move = /** @type {MoveKey} */ (key);
  return movesOf(st).includes(move) && st.gradeIndex >= MOVES[move].gradeIndex;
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

/** A curse this player has now seen up close. @param {Player} player @param {string} type @returns {boolean} true the first time */
export function meet(player, type) {
  const { journal } = getState(player);
  if (Object.hasOwn(journal, type) || !Object.hasOwn(CURSES, type)) return false;
  journal[type] = 0;
  return true;
}

/** One more of these exorcised. @param {Player} player @param {string} type @returns {boolean} true for the first of its kind */
export function recordKill(player, type) {
  const st = getState(player);
  const before = st.journal[type] ?? 0;
  st.kills++;
  st.journal[type] = before + 1;
  return before === 0;
}

/** Sets the grade and moves XP to its starting value. @param {Player} player @param {number} index */
export function setGrade(player, index) {
  const st = getState(player);
  st.gradeIndex = clampGrade(index);
  st.xp = GRADES[st.gradeIndex].xp;
  st.ce = Math.min(st.ce, maxCe(st));
  saveState(player);
}

/** @param {Player} player @param {TechniqueKey} technique */
export function setTechnique(player, technique) {
  const st = getState(player);
  st.technique = technique;
  st.chosen = true;
  saveState(player);
}

/** @returns {Iterable<PlayerState>} */
export function allStates() {
  return states.values();
}

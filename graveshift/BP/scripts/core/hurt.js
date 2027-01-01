/**
 * One way for everything to hurt everything. After a blow the game ignores weaker ones for half a second, so what falls into
 * that gap is added up and lands right after it: five balls do the damage of five balls.
 */
import { EntityDamageCause, GameMode, Player, system, world } from "@minecraft/server";
import { PVP } from "../config.js";
import { later } from "./seq.js";
import { middle } from "./space.js";
import { dist, flat, sub } from "./vec.js";

const GAP = 10, lastHurt = new Map(), owed = new Map(), listeners = [];
let staged = 0;
/** True while one of our own blows is landing (the bite the game itself makes for a haunt is refused). */
export const isStaged = () => staged > 0;
export const onHit = (fn) => listeners.push(fn);
export const sawHurt = (id) => { lastHurt.set(id, system.currentTick); if (lastHurt.size > 400) for (const [k, t] of lastHurt) if (system.currentTick - t > GAP) lastHurt.delete(k); };

/** A blow with an ordinary weapon. It counts like one of ours, as often as it can really hurt. */
export function plain(by, e, amount) {
  if (system.currentTick - (lastHurt.get(e.id) ?? -99) < GAP) return;
  later(1, () => { if (by.isValid && e.isValid) for (const fn of listeners) fn(by, e, amount); });
}

/** Nothing can hurt these until their time is up: people in a scene, or halfway through a door. */
const shields = new Map();
export const shield = (e, ticks) => shields.set(e.id, Math.max(shields.get(e.id) ?? 0, system.currentTick + ticks));
export const unshield = (e) => shields.delete(e.id);
export function isSafe(id) { const t = shields.get(id); if (t === undefined) return false; if (t > system.currentTick) return true; shields.delete(id); return false; }

export const health = (e) => { try { return e.getComponent("minecraft:health")?.currentValue ?? 0; } catch { return 0; } };
export const alive = (e) => !!e?.isValid && health(e) > 0;
export const isFamily = (e, f) => { try { return !!e.getComponent("minecraft:type_family")?.hasTypeFamily(f); } catch { return false; } };
export const mortal = (p) => { const m = p.getGameMode(); return m !== GameMode.Creative && m !== GameMode.Spectator; };
const NEVER = new Set(["minecraft:npc", "minecraft:armor_stand", "minecraft:item", "minecraft:xp_orb"]);
/** May `by` hurt `e` at all? */
export function foe(by, e) {
  if (!e?.isValid || e.id === by.id || NEVER.has(e.typeId)) return false;
  if (e instanceof Player) { if ((by instanceof Player && !world.gameRules.pvp) || !mortal(e)) return false; } else {
    if (isFamily(e, "inanimate") || isFamily(e, "gs_prop")) return false;
    if (e.getComponent("minecraft:tameable")?.isTamed) return false;
  }
  return health(e) > 0;
}
/** Caught in a blast: bystanders are spared. */
export const bystander = (e) => isFamily(e, "civilian") || isFamily(e, "villager") || isFamily(e, "wandering_trader");
export function around(by, at, r, { spare = true } = {}) {
  try { return by.dimension.getEntities({ location: at, maxDistance: r + 1, excludeFamilies: ["gs_prop"] }).filter((e) => foe(by, e) && !(spare && bystander(e)) && dist(middle(e), at) <= r + .6); } catch { return []; }
}

function land(by, e, amount, cause) {
  staged++;
  try { e.applyDamage(amount, by?.isValid ? { cause, damagingEntity: by } : { cause }); } catch { /* gone */ } finally { staged--; }
  sawHurt(e.id);
}
/**
 * knock: how far, lift: how high, from: where the blow comes from (default: the one who struck).
 * @param {any} by @param {any} e @param {number} amount
 * @param {{ knock?: number, lift?: number, from?: any, dir?: any, cause?: EntityDamageCause, silent?: boolean }} [o]
 */
export function hurt(by, e, amount, { knock: power = 0, lift = .2, from, dir, cause = EntityDamageCause.entityAttack, silent = false } = {}) {
  if (!alive(e)) return false;
  const full = by instanceof Player && e instanceof Player ? amount * PVP : amount, t = system.currentTick, since = t - (lastHurt.get(e.id) ?? -99);
  if (since >= GAP) land(by, e, full, cause);
  else if (owed.has(e.id)) owed.get(e.id).amount += full;
  else { const debt = { amount: full }; owed.set(e.id, debt); later(GAP - since, () => { owed.delete(e.id); if (alive(e)) land(by, e, debt.amount, cause); }); }
  if (power && e.isValid) shove(e, dir ?? flat(sub(e.location, from ?? by.location)), power, lift);
  if (!silent) for (const fn of listeners) fn(by, e, full);
  return true;
}
export function shove(e, dir, power, lift = .2) { try { e.applyKnockback({ x: dir.x * power, z: dir.z * power }, lift); } catch { /* some cannot be moved */ } }
/** Holds somebody in place. Players keep their head free. */
export function pin(e, ticks) {
  try {
    e.addEffect("slowness", ticks, { amplifier: e instanceof Player ? 4 : 9, showParticles: false });
    if (e instanceof Player) e.addEffect("weakness", ticks, { amplifier: 0, showParticles: false }); else e.clearVelocity();
  } catch { /* gone */ }
}

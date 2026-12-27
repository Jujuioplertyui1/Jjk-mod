/**
 * Whoever cannot act right now: inside Unlimited Void, or frozen into a picture by Projection Sorcery. All of it is one list, so that
 * one thing ending never sets free what another still holds. Whoever is on it does not walk, and strikes at nothing.
 */
import { Player as PlayerClass, system, world } from "@minecraft/server";
import { flinch, isDoing, mindOf, rest } from "./brain.js";
import { giveEffect } from "./infinity.js";
import { length, safely, sub } from "./space.js";

/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {{ entity: Entity, id: string, until: number, renewed: number, place?: Vector3 }} Hold place: it is nailed to this spot, even in the air */

const RENEW = 20; // the stillness is renewed this often and ends soon after, whatever happens to the script
const STILL = 9; // slowness: 15% a level, so nobody walks
const SLACK = { mob: 0.05, player: 0.3 }; // off its spot by more than this, it is put back. A player moves on their own device, so there it is more

/** @type {Map<string, Hold[]>} */
const holds = new Map();

/** @param {string} id */
export function isStill(id) {
  const now = system.currentTick;
  return holds.get(id)?.some(({ until }) => now < until) === true;
}

/**
 * Whatever it was doing is over, and from now on it stands. Call `keepStill` with the result every other tick, and `letGo` at the end.
 * @param {Entity} target @param {number} ticks @param {{ from?: Vector3, nailed?: boolean }} [how] from: where the blow came from
 * @returns {Hold}
 */
export function holdStill(target, ticks, { from, nailed } = {}) {
  /** @type {Hold} */
  const hold = { entity: target, id: target.id, until: system.currentTick + ticks, renewed: -RENEW, ...(nailed && { place: target.location }) };
  holds.set(target.id, [...(holds.get(target.id) ?? []), hold]);
  safely(() => {
    const mind = mindOf(target);
    if (!mind) return;
    if (isDoing(mind)) flinch(target, from ?? target.location);
    rest(mind, ticks);
  });
  return hold;
}

/** @param {Hold} hold @param {number} now @returns {boolean} false when it is over */
export function keepStill(hold, now) {
  const { entity, place } = hold;
  if (now >= hold.until || !entity.isValid) {
    letGo(hold);
    return false;
  }
  safely(() => {
    const isPlayer = entity instanceof PlayerClass;
    if (!isPlayer) {
      entity.clearVelocity();
      if (entity.typeId === "minecraft:creeper") entity.triggerEvent("minecraft:stop_exploding");
    }
    if (place && length(sub(entity.location, place)) > (isPlayer ? SLACK.player : SLACK.mob)) entity.teleport(place);
    if (now - hold.renewed < RENEW) return;
    hold.renewed = now;
    const span = Math.min(RENEW + 6, hold.until - now);
    giveEffect(entity, "minecraft:slowness", span, STILL);
    giveEffect(entity, "minecraft:weakness", span, STILL);
    if (isPlayer) giveEffect(entity, "minecraft:mining_fatigue", span, STILL);
  });
  return true;
}

/** Over, in time or before it. @param {Hold} hold */
export function letGo(hold) {
  const rest = (holds.get(hold.id) ?? []).filter((other) => other !== hold);
  if (rest.length > 0) {
    holds.set(hold.id, rest);
    return;
  }
  if (!holds.delete(hold.id) || system.currentTick >= hold.until) return;
  // before its time, so its effects would still be there
  safely(() => {
    for (const id of ["slowness", "weakness", "mining_fatigue"]) if (hold.entity.isValid) hold.entity.removeEffect(`minecraft:${id}`);
  });
}

export function registerStillness() {
  world.beforeEvents.entityHurt.subscribe((event) => {
    const by = event.damageSource.damagingEntity;
    if (by && isStill(by.id)) event.cancel = true;
  });
}

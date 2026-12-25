/**
 * Limitless: Blue, Red and Hollow Purple. Infinity has a file of its own.
 */
import { system } from "@minecraft/server";
import { beginCast, endCast, startEffect } from "./abilities.js";
import { gripOn, push, targetsNear, techniqueDamage } from "./combat.js";
import { LOOP, MOVES } from "./config.js";
import * as fx from "./fx.js";
import { add, bodyCentre, canSee, clearDistance, fitsPlayer, isSafeToStand, length, nearestOnRay, safely, sub } from "./space.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("./state.js").PlayerState} PlayerState */

// Feel constants that are not balance numbers.
const BLUE_SOFT_RADIUS = 2.5; // the pull weakens inside this distance
const BLUE_COLLAPSE_RADIUS = 2.5;
const BLUE_STEER = 0.5; // share of the velocity error corrected per step
const RED_SPEED = 2; // blocks per tick
const RED_BODY = 1; // how close a target must be to the orb to set it off
const RED_EDGE = 0.6; // share of damage and knockback left at the edge of the blast
const PURPLE_MERGE_LEAD = 6; // ticks between the orbs merging and the beam
const WARP_MIN = 2;

// ---------------------------------------------------------------- Blue

/** @param {Player} player @returns {string | undefined} */
export function castBlue(player) {
  if (player.isSneaking) return warp(player);
  const { distance, radius, duration, pull, damage } = MOVES.blue;
  const dim = player.dimension;
  const head = player.getHeadLocation();
  const dir = player.getViewDirection();
  const reach = clearDistance(dim, head, dir, distance);
  const point = add(head, dir, reach < distance ? Math.max(0.5, reach - 0.6) : reach);
  const startedAt = system.currentTick;
  /** @type {Entity[]} */
  let targets = [];
  let steps = 0;

  fx.blueCast(player, point);
  const orb = fx.model(dim, "jjk:blue_orb", point);
  startEffect("blue", player, (now) => {
    const ratio = Math.min(1, (now - startedAt) / duration);
    if (ratio >= 1) {
      orb.remove();
      fx.blueCollapse(dim, point);
      for (const target of targetsNear(player, point, BLUE_COLLAPSE_RADIUS)) {
        safely(() => techniqueDamage(player, target, damage));
      }
      return true;
    }
    // The area query is the costly part, so it runs every other step.
    if (steps++ % 2 === 0) targets = targetsNear(player, point, radius);
    for (const target of targets) safely(() => pullToward(target, point, pull));
    fx.blueTick(dim, point, ratio);
    return false;
  }, orb.remove);
  return undefined;
}

/**
 * Steers a target toward a point; the speed fades to nothing as it arrives, so it settles instead of orbiting.
 * @param {Entity} target @param {Vector3} point @param {number} pull
 */
function pullToward(target, point, pull) {
  if (!target.isValid) return;
  const offset = sub(point, bodyCentre(target));
  const distance = length(offset);
  if (distance < 0.2) return;
  const speed = pull * Math.min(1, distance / BLUE_SOFT_RADIUS);
  const wanted = { x: (offset.x / distance) * speed, y: (offset.y / distance) * speed, z: (offset.z / distance) * speed };
  if (target.typeId === "minecraft:player") {
    // Players move on their own device, so they take knockback rather than impulses.
    push(target, { x: wanted.x, z: wanted.z }, Math.max(0, wanted.y));
    return;
  }
  const steer = BLUE_STEER * gripOn(target);
  if (steer <= 0) return;
  const error = sub(wanted, target.getVelocity());
  target.applyImpulse({ x: error.x * steer, y: error.y * steer, z: error.z * steer });
}

// ---------------------------------------------------------------- warp

/** @param {Player} player @returns {string | undefined} why it cannot be done */
function warp(player) {
  const to = findWarpPoint(player);
  if (!to) return "jjk.toast.warp_blocked";
  const from = player.location;
  if (!player.tryTeleport(to)) return "jjk.toast.warp_blocked";
  fx.warp(player.dimension, from, to);
  return undefined;
}

/**
 * The farthest two-block-high spot with safe ground close below, along the view.
 * @param {Player} player @returns {Vector3 | null}
 */
function findWarpPoint(player) {
  if (player.getComponent("minecraft:riding")) return null;
  const dim = player.dimension;
  const head = player.getHeadLocation();
  const dir = player.getViewDirection();
  const reach = clearDistance(dim, head, dir, MOVES.blue.warpRange);
  for (let d = reach; d >= WARP_MIN; d -= 0.5) {
    const aim = add(head, dir, d);
    for (const lift of [0, 1, -1]) {
      const feet = { x: Math.floor(aim.x) + 0.5, y: Math.floor(aim.y) + lift, z: Math.floor(aim.z) + 0.5 };
      try {
        if (isVisibleSpot(dim, head, feet)) return feet;
      } catch {
        // Unloaded chunk or outside the world height: not a safe spot.
      }
    }
  }
  return null;
}

/** Never through a wall: the new head position must be visible from here. @param {Dimension} dim @param {Vector3} eye @param {Vector3} feet */
function isVisibleSpot(dim, eye, feet) {
  const head = { x: feet.x, y: feet.y + 1.5, z: feet.z };
  return length(sub(head, eye)) >= 1 && canSee(dim, eye, head) && isSafeToStand(dim, feet) && fitsPlayer(dim, feet);
}

// ---------------------------------------------------------------- Red

/** @param {Player} player @param {PlayerState} st */
export function castRed(player, st) {
  const { range, windup } = MOVES.red;
  const dim = player.dimension;
  const startedAt = system.currentTick;
  const cast = beginCast(st, "red", windup);
  const stop = () => endCast(st, cast);

  /** @type {Vector3 | undefined} */
  let position;
  /** @type {Vector3} */
  let dir = { x: 0, y: 0, z: 1 };
  let left = range;
  let lastStep = startedAt;

  fx.redCharge(player);
  startEffect("red", player, (now) => {
    if (now < cast.until) return false;
    if (!position) {
      stop();
      dir = player.getViewDirection();
      position = player.getHeadLocation();
      lastStep = now - LOOP.fast;
      fx.redRelease(player, dir);
    }

    const travel = Math.min(left, RED_SPEED * (now - lastStep));
    lastStep = now;
    const clear = clearDistance(dim, position, dir, travel);
    let hitAt = clear < travel ? Math.max(0, clear - 0.3) : Infinity;
    const middle = add(position, dir, clear / 2);
    for (const target of targetsNear(player, middle, clear / 2 + RED_BODY + 1)) {
      safely(() => {
        const { along, off } = nearestOnRay(/** @type {Vector3} */ (position), dir, clear, bodyCentre(target));
        if (off <= RED_BODY) hitAt = Math.min(hitAt, along);
      });
    }
    left -= travel;
    const next = add(position, dir, Math.min(hitAt, travel));
    fx.redFlight(player, position, next, LOOP.fast);
    if (hitAt === Infinity && left > 0) {
      position = next;
      return false;
    }
    redBlast(player, dim, next, dir);
    return true;
  }, stop);
}

/** @param {Player} player @param {Dimension} dim @param {Vector3} point @param {Vector3} dir */
function redBlast(player, dim, point, dir) {
  const { radius, damage, knockback, lift } = MOVES.red;
  fx.redImpact(dim, point);
  for (const target of targetsNear(player, point, radius)) {
    safely(() => {
      const away = sub(bodyCentre(target), point);
      const flat = Math.hypot(away.x, away.z);
      const strength = 1 - (1 - RED_EDGE) * Math.min(1, Math.max(0, length(away) - RED_BODY) / radius);
      // A direct hit has no outward side yet, so it flies the way Red was going.
      const dirFlat = Math.hypot(dir.x, dir.z) || 1;
      const out = flat > 0.6 ? { x: away.x / flat, z: away.z / flat } : { x: dir.x / dirFlat, z: dir.z / dirFlat };
      techniqueDamage(player, target, damage * strength);
      if (target.isValid) push(target, { x: out.x * knockback * strength, z: out.z * knockback * strength }, lift);
    });
  }
}

// ---------------------------------------------------------------- Hollow Purple

/** @param {Player} player @param {PlayerState} st */
export function castPurple(player, st) {
  const { charge } = MOVES.purple;
  const dim = player.dimension;
  const startedAt = system.currentTick;
  const cast = beginCast(st, "purple", charge);
  const stop = () => endCast(st, cast);
  let merged = false;

  player.addEffect("minecraft:slowness", charge + LOOP.fast, { amplifier: 3, showParticles: false });
  fx.purpleCharge(player, 0);
  startEffect("purple", player, (now) => {
    const ratio = (now - startedAt) / charge;
    if (ratio < 1) {
      fx.purpleCharge(player, ratio);
      if (!merged && now >= cast.until - PURPLE_MERGE_LEAD) {
        merged = true;
        fx.purpleMerge(player);
      }
      return false;
    }
    stop();
    purpleBeam(player, dim);
    return true;
  }, stop);
}

/**
 * A sphere that erases a tunnel. It pierces every target, stops at solid blocks and never breaks them.
 * @param {Player} player @param {Dimension} dim
 */
function purpleBeam(player, dim) {
  const { range, width, speed, damage } = MOVES.purple;
  const from = player.getHeadLocation();
  const dir = player.getViewDirection();
  const reach = clearDistance(dim, from, dir, range);
  /** @type {Set<string>} */
  const struck = new Set();
  let front = 0;
  fx.purpleBeam(dim, from, dir, reach);

  /** Everything the sphere passed since the last step. @param {number} to */
  const sweep = (to) => {
    const middle = add(from, dir, (front + to) / 2);
    for (const target of targetsNear(player, middle, (to - front) / 2 + width + 1.5)) {
      if (struck.has(target.id)) continue;
      safely(() => {
        const { along, off } = nearestOnRay(from, dir, reach, bodyCentre(target));
        if (off > width || along > to + width || along < front - width) return;
        struck.add(target.id);
        techniqueDamage(player, target, damage);
      });
    }
    front = to;
  };
  sweep(Math.min(reach, speed * LOOP.fast));
  if (front >= reach) return;
  startEffect("purple beam", player, () => {
    sweep(Math.min(reach, front + speed * LOOP.fast));
    return front >= reach;
  });
}

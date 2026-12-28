/**
 * Limitless: Blue, Red and Hollow Purple, each with its form at maximum output, and what happens when Red meets a Blue that
 * is still there. Infinity (infinity.js) and the domain (domain.js) have files of their own.
 */
import { EntityDamageCause, system } from "@minecraft/server";
import { beginCast, endCast, startCooldown, startEffect } from "./abilities.js";
import { gripOn, push, targetsNear, techniqueDamage } from "./combat.js";
import { LOOP, MOVES } from "./config.js";
import { model } from "./fx_kit.js";
import { giveEffect } from "./infinity.js";
import * as look from "./limitless_fx.js";
import { restMaximum } from "./maximum.js";
import { add, aimedAt, bodyCentre, canSee, clearDistance, fitsPlayer, isSafeToStand, length, nearestOnRay, safely, sub, times, unit } from "./space.js";
import { hasMove, spendCe } from "./state.js";
import { toast } from "./ui.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("./state.js").PlayerState} PlayerState */
/** @typedef {import("./abilities.js").CastResult} CastResult */

// Feel constants that are not balance numbers.
const BLUE_SOFT_RADIUS = 2.5; // the pull weakens inside this distance
const BLUE_COLLAPSE_RADIUS = 2.5;
const BLUE_STEER = 0.5; // share of the velocity error corrected per step
const RED_SPEED = 2; // blocks per tick
const RED_BODY = 1; // how close a target must be to the orb to set it off
const RED_EDGE = 0.6; // share of damage and knockback left at the edge of the blast
const PURPLE_MERGE_LEAD = 6; // ticks between the orbs merging and the beam
const PURPLE_GREAT_LEAD = 18; // the same at maximum output: it has to grow first
const WARP_MIN = 2;
const WALL_GAP = 0.6; // an orb keeps this far off a wall

/** Everybody's Blue that is still there, because Red can be fired into it. @type {Map<string, { dim: string, point: Vector3, taken: boolean }>} */
const standing = new Map();

/**
 * The words of a maximum form, one line after the other while it winds up. Call it every step with the time that has passed.
 * @template {"blue" | "red" | "purple" | "domain" | "palace" | "garden"} K
 * @param {Player} player @param {K} key @param {number} lines @param {number} ticks @param {(player: Player, key: any, ratio: number) => void} [show] what is seen with each line
 */
export function chant(player, key, lines, ticks, show = look.phrase) {
  let said = 0;
  return (/** @type {number} */ elapsed) => {
    const due = Math.min(lines, Math.floor((elapsed / ticks) * lines) + 1);
    if (due <= said) return;
    said = due;
    toast(player, `jjk.chant.${key}.${said}`, undefined, key);
    show(player, key, said / lines);
  };
}

/** Along the view, or as far as the way is free. @param {Player} player @param {number} distance @returns {Vector3} */
function aimPoint(player, distance) {
  const head = player.getHeadLocation();
  const dir = player.getViewDirection();
  const reach = clearDistance(player.dimension, head, dir, distance);
  return add(head, dir, reach < distance ? Math.max(0.5, reach - WALL_GAP) : reach);
}

// ---------------------------------------------------------------- Blue

/** @param {Player} player @param {PlayerState} st @param {boolean} maximum @returns {CastResult} */
export function castBlue(player, st, maximum) {
  if (player.isSneaking) return warp(player) ?? { kept: true };
  if (maximum) return greatBlue(player, st);
  const { distance, radius, duration, pull, damage } = MOVES.blue;
  const dim = player.dimension;
  const point = aimPoint(player, distance);
  const startedAt = system.currentTick;
  /** @type {Entity[]} */
  let targets = [];
  let steps = 0;

  look.blueCast(player, point);
  const blue = { dim: dim.id, point, taken: false };
  standing.set(player.id, blue);
  const stop = () => {
    if (standing.get(player.id) === blue) standing.delete(player.id);
  };
  startEffect("blue", player, (now) => {
    const ratio = Math.min(1, (now - startedAt) / duration);
    if (blue.taken || ratio >= 1) {
      stop();
      if (!blue.taken) {
        look.blueCollapse(dim, point);
        crush(player, point, BLUE_COLLAPSE_RADIUS, damage);
      }
      return true;
    }
    // The area query is the costly part, so it runs every other step.
    if (steps++ % 2 === 0) targets = targetsNear(player, point, radius);
    for (const target of targets) safely(() => pullToward(target, point, pull));
    look.blueTick(dim, point, ratio);
    return false;
  }, stop);
  return undefined;
}

/** What hangs together in the middle hits each other: the more there are, the harder. @param {Player} player @param {Vector3} point @param {number} radius @param {number} damage */
function crush(player, point, radius, damage) {
  const { crowd, crowdMost } = MOVES.blue;
  const caught = targetsNear(player, point, radius);
  const more = Math.min(crowdMost, crowd * (caught.length - 1));
  for (const target of caught) safely(() => techniqueDamage(player, target, damage + more));
}

/** Maximum output: Blue. A field as wide as a house, and its middle goes wherever the caster looks. @param {Player} player @param {PlayerState} st */
function greatBlue(player, st) {
  const { chant: windup, duration, distance, follow, radius, pull, every, grind, damage, collapse } = MOVES.blue.maximum;
  const dim = player.dimension;
  const cast = beginCast(st, "blue", windup);
  const say = chant(player, "blue", 3, windup);
  /** @type {ReturnType<typeof model> | undefined} */
  let orb;
  /** @type {{ dim: string, point: Vector3, taken: boolean } | undefined} */
  let blue;
  /** @type {Entity[]} */
  let targets = [];
  let steps = 0;
  let begun = 0;
  const stop = () => {
    endCast(st, cast);
    orb?.remove();
    if (blue && standing.get(player.id) === blue) standing.delete(player.id);
  };

  say(0);
  startEffect("blue", player, (now) => {
    if (now < cast.until) {
      say(now - cast.startedAt);
      look.blueCharge(player, (now - cast.startedAt) / windup);
      return false;
    }
    if (!blue) {
      endCast(st, cast);
      begun = now;
      blue = { dim: dim.id, point: aimPoint(player, distance), taken: false };
      standing.set(player.id, blue);
      orb = model(dim, "jjk:blue_orb_max", blue.point);
      look.greatBlue(player, blue.point);
    }
    const spent = now - begun;
    if (blue.taken || spent >= duration) {
      stop();
      if (!blue.taken) {
        look.greatBlueEnd(dim, blue.point);
        crush(player, blue.point, collapse, damage);
      }
      return true;
    }
    restMaximum(st);
    const before = blue.point;
    const way = sub(aimPoint(player, distance), before);
    const far = length(way);
    if (far > 0.05) {
      const dir = unit(way);
      const free = clearDistance(dim, blue.point, dir, Math.min(far, follow * LOOP.fast) + WALL_GAP) - WALL_GAP;
      if (free > 0) blue.point = add(before, dir, free);
      // half the way now and the rest on the tick in between, so that it glides
      const goal = blue.point;
      orb?.move(times(add(before, goal), 0.5));
      system.runTimeout(() => orb?.move(goal), 1);
    }
    const { point } = blue;
    if (steps++ % 2 === 0) targets = targetsNear(player, point, radius);
    const grinds = spent > 0 && spent % every < LOOP.fast;
    for (const target of targets) {
      safely(() => {
        pullToward(target, point, pull);
        if (grinds && length(sub(bodyCentre(target), point)) < collapse) techniqueDamage(player, target, grind);
      });
    }
    look.greatBlueTick(dim, point, sub(point, before));
    return false;
  }, stop);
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
  look.warp(player.dimension, from, to);
  // Space that closes this fast is a blow for whoever stands at the other end.
  const { radius, damage, knockback, lift } = MOVES.blue.arrival;
  const way = unit(sub(to, from));
  for (const target of targetsNear(player, add(to, { x: 0, y: 1, z: 0 }), radius)) {
    safely(() => {
      const away = sub(target.location, to);
      const flat = Math.hypot(away.x, away.z);
      const out = flat > 0.3 ? { x: away.x / flat, z: away.z / flat } : way;
      techniqueDamage(player, target, damage);
      if (target.isValid) push(target, { x: out.x * knockback, z: out.z * knockback }, lift);
    });
  }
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

/**
 * @typedef {object} Blast
 * @property {number} radius
 * @property {number} damage
 * @property {number} knockback
 * @property {number} lift
 * @property {boolean} [onward] throws everybody the way Red was going instead of outwards
 * @property {boolean} [great] at maximum output
 */

/** @param {Player} player @param {PlayerState} st @param {boolean} maximum @returns {CastResult} */
export function castRed(player, st, maximum) {
  const { windup, around } = MOVES.red;
  const great = MOVES.red.maximum;
  const range = maximum ? great.range : MOVES.red.range;
  const dim = player.dimension;
  const cast = beginCast(st, "red", maximum ? great.chant : windup);
  const stop = () => endCast(st, cast);
  const say = maximum ? chant(player, "red", 3, great.chant) : undefined;
  /** @type {Blast} */
  const blast = maximum ? { ...great, great: true } : MOVES.red;
  const sneaky = !maximum && player.isSneaking;

  /** @type {Vector3 | undefined} */
  let position;
  /** @type {Vector3} */
  let dir = { x: 0, y: 0, z: 1 };
  let left = range;
  let lastStep = system.currentTick;

  say?.(0);
  look.redCharge(player, 0, maximum);
  startEffect("red", player, (now) => {
    if (now < cast.until) {
      say?.(now - cast.startedAt);
      look.redCharge(player, (now - cast.startedAt) / (cast.until - cast.startedAt), maximum);
      return false;
    }
    if (!position) {
      stop();
      dir = player.getViewDirection();
      position = player.getHeadLocation();
      lastStep = now - LOOP.fast;
      look.redRelease(player, dir, maximum);
      const target = sneaky ? aimedAt(player, targetsNear(player, position, range), range, around.aim) : undefined;
      if (target) {
        sendAround(player, st, dim, target);
        return true;
      }
    }

    if (maximum) restMaximum(st);
    const travel = Math.min(left, RED_SPEED * (now - lastStep));
    lastStep = now;
    left -= travel;
    const { next, hit } = fly(player, dim, position, dir, travel);
    look.redFlight(player, position, next, LOOP.fast, maximum);
    if (meetsBlue(player, st, dim, position, next)) return true;
    if (!hit && left > 0) {
      position = next;
      return false;
    }
    redBlast(player, dim, next, dir, blast);
    return true;
  }, stop);
  return undefined;
}

/** One stretch of the flight: how far it gets, and whether something stopped it. @param {Player} player @param {Dimension} dim @param {Vector3} from @param {Vector3} dir @param {number} travel */
function fly(player, dim, from, dir, travel) {
  const clear = clearDistance(dim, from, dir, travel);
  let hitAt = clear < travel ? Math.max(0, clear - 0.3) : Infinity;
  for (const target of targetsNear(player, add(from, dir, clear / 2), clear / 2 + RED_BODY + 1)) {
    safely(() => {
      const { along, off } = nearestOnRay(from, dir, clear, bodyCentre(target));
      if (off <= RED_BODY) hitAt = Math.min(hitAt, along);
    });
  }
  return { next: add(from, dir, Math.min(hitAt, travel)), hit: hitAt !== Infinity };
}

/** Past the target, round behind it and into its back, so that it flies to the caster. @param {Player} player @param {PlayerState} st @param {Dimension} dim @param {Entity} target */
function sendAround(player, st, dim, target) {
  const { behind, side, ticks, pull, lift } = MOVES.red.around;
  const start = player.getHeadLocation();
  const begun = system.currentTick - LOOP.fast;
  let goal = bodyCentre(target);
  let position = start;
  /** @type {Vector3 | undefined} */
  let back;
  const ahead = unit({ x: goal.x - start.x, y: 0, z: goal.z - start.z });
  const right = { x: -ahead.z, y: 0, z: ahead.x };
  // the side with more room
  const hand = clearDistance(dim, goal, right, side) >= clearDistance(dim, goal, { x: -right.x, y: 0, z: -right.z }, side) ? side : -side;

  /** @param {number} t 0 at the hand, 1 behind the target */
  const curve = (t) => {
    const turn = add(goal, ahead, behind);
    const out = add(add(start, sub(goal, start), 0.4), right, hand);
    const round = add(turn, right, hand);
    const u = 1 - t;
    /** @param {"x" | "y" | "z"} k */
    const at = (k) => u ** 3 * start[k] + 3 * u * u * t * out[k] + 3 * u * t * t * round[k] + t ** 3 * turn[k];
    return { x: at("x"), y: at("y"), z: at("z") };
  };

  startEffect("red", player, (now) => {
    if (target.isValid) goal = bodyCentre(target);
    if (!back) {
      const t = Math.min(1, (now - begun) / ticks);
      const next = curve(t);
      const way = sub(next, position);
      const far = length(way);
      if (far > 0.01) {
        const dir = unit(way);
        const free = clearDistance(dim, position, dir, far);
        const to = free < far ? add(position, dir, Math.max(0, free - 0.3)) : next;
        look.redFlight(player, position, to, LOOP.fast, false);
        if (meetsBlue(player, st, dim, position, to)) return true;
        position = to;
        if (free < far) {
          redBlast(player, dim, to, dir, MOVES.red); // something was in the way
          return true;
        }
      }
      if (t >= 1) back = unit(sub(goal, position));
      return false;
    }
    const { next, hit } = fly(player, dim, position, back, RED_SPEED * LOOP.fast);
    look.redFlight(player, position, next, LOOP.fast, false);
    position = next;
    if (!hit && length(sub(position, goal)) < behind * 2) return false;
    redBlast(player, dim, next, back, { ...MOVES.red, knockback: pull, lift, onward: true });
    return true;
  });
}

/** @param {Player} player @param {Dimension} dim @param {Vector3} point @param {Vector3} dir @param {Blast} blast */
function redBlast(player, dim, point, dir, { radius, damage, knockback, lift, onward, great }) {
  if (great) look.greatRed(dim, point);
  else look.redImpact(dim, point);
  for (const target of targetsNear(player, point, radius)) {
    safely(() => {
      const away = sub(bodyCentre(target), point);
      const flat = Math.hypot(away.x, away.z);
      const strength = 1 - (1 - RED_EDGE) * Math.min(1, Math.max(0, length(away) - RED_BODY) / radius);
      // A direct hit has no outward side yet, so it flies the way Red was going.
      const dirFlat = Math.hypot(dir.x, dir.z) || 1;
      const out = flat > 0.6 && !onward ? { x: away.x / flat, z: away.z / flat } : { x: dir.x / dirFlat, z: dir.z / dirFlat };
      techniqueDamage(player, target, damage * strength);
      if (target.isValid) push(target, { x: out.x * knockback * strength, z: out.z * knockback * strength }, lift);
    });
  }
}

// ---------------------------------------------------------------- Red into Blue

/**
 * Whoever knows Hollow Purple can also make it out there: Red flies into the Blue that is still pulling, and they go off in every direction.
 * @param {Player} player @param {PlayerState} st @param {Dimension} dim @param {Vector3} from @param {Vector3} to
 */
function meetsBlue(player, st, dim, from, to) {
  const { unlimited, ce } = MOVES.purple;
  const blue = standing.get(player.id);
  if (!blue || blue.taken || blue.dim !== dim.id || !hasMove(st, "purple")) return false;
  const way = sub(to, from);
  if (nearestOnRay(from, unit(way), length(way), blue.point).off > unlimited.near) return false;
  if (system.currentTick < (st.cooldowns.purple ?? 0) || !spendCe(st, Math.min(unlimited.ce, ce))) return false;
  blue.taken = true;
  startCooldown(player, st, "purple");
  toast(player, "jjk.toast.unlimited", undefined, "purple");
  explode(player, dim, blue.point);
  return true;
}

/** @param {Player} player @param {Dimension} dim @param {Vector3} point */
function explode(player, dim, point) {
  const { radius, damage, edge, knockback, lift, self } = MOVES.purple.unlimited;
  look.unlimited(dim, point, radius);
  /** @param {Entity} body */
  const strengthAt = (body) => 1 - (1 - edge) * Math.min(1, length(sub(bodyCentre(body), point)) / radius);
  for (const target of targetsNear(player, point, radius)) {
    safely(() => {
      const strength = strengthAt(target);
      const away = sub(target.location, point);
      const flat = Math.hypot(away.x, away.z) || 1;
      techniqueDamage(player, target, damage * strength);
      if (target.isValid) push(target, { x: (away.x / flat) * knockback * strength, z: (away.z / flat) * knockback * strength }, lift);
    });
  }
  // It does not ask who made it. Infinity is no help against your own output, but it never kills you.
  if (length(sub(bodyCentre(player), point)) > radius) return;
  const health = player.getComponent("minecraft:health")?.currentValue ?? 0;
  const hurt = Math.min(self * strengthAt(player), health - 1);
  if (hurt > 0) player.applyDamage(hurt, { cause: EntityDamageCause.selfDestruct });
}

// ---------------------------------------------------------------- Hollow Purple

/** @param {Player} player @param {PlayerState} st @param {boolean} maximum @returns {CastResult} */
export function castPurple(player, st, maximum) {
  const beam = maximum ? MOVES.purple.maximum : MOVES.purple;
  const { charge } = beam;
  const dim = player.dimension;
  const startedAt = system.currentTick;
  const cast = beginCast(st, "purple", charge);
  const stop = () => endCast(st, cast);
  const lead = maximum ? PURPLE_GREAT_LEAD : PURPLE_MERGE_LEAD;
  const say = maximum ? chant(player, "purple", 4, charge - lead) : undefined;
  let merged = false;

  say?.(0);
  giveEffect(player, "minecraft:slowness", charge + LOOP.fast, 3);
  look.purpleCharge(player, 0, maximum);
  startEffect("purple", player, (now) => {
    const ratio = (now - startedAt) / charge;
    if (ratio < 1) {
      say?.(now - startedAt);
      if (now < cast.until - lead) look.purpleCharge(player, (now - startedAt) / (charge - lead), maximum);
      else if (!merged) {
        merged = true;
        look.purpleMerge(player, cast.until - now, maximum);
      }
      return false;
    }
    stop();
    if (maximum) restMaximum(st);
    purpleBeam(player, dim, beam, maximum);
    return true;
  }, stop);
  return undefined;
}

/**
 * A sphere that erases a tunnel. It pierces every target, stops at solid blocks and never breaks them.
 * @param {Player} player @param {Dimension} dim @param {{ range: number, width: number, speed: number, damage: number }} beam @param {boolean} maximum
 */
function purpleBeam(player, dim, { range, width, speed, damage }, maximum) {
  const from = player.getHeadLocation();
  const dir = player.getViewDirection();
  const reach = clearDistance(dim, from, dir, range);
  /** @type {Set<string>} */
  const struck = new Set();
  let front = 0;
  look.purpleBeam(dim, from, dir, reach, maximum);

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

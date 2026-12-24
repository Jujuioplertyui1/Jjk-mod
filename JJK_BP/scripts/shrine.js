/**
 * Shrine: Dismantle, Cleave, Spiderweb and Fuga. The cuts themselves are nearly invisible;
 * what sells them is the clean line they leave behind.
 */
import { system, world } from "@minecraft/server";
import { beginCast, endCast, startEffect } from "./abilities.js";
import { push, targetsNear, techniqueDamage } from "./combat.js";
import { LOOP, MOVES } from "./config.js";
import * as fx from "./fx.js";
import { onProjectileHit } from "./projectiles.js";
import { add, aimedAt, bodyCentre, canSee, clearDistance, length, nearestOnRay, safely, sub, times } from "./space.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("./state.js").PlayerState} PlayerState */

const WEB_RINGS = 3; // the ground splits outward in this many steps
const FUGA_ARROW = "jjk:fuga_arrow";
const FUGA_EDGE = 0.55; // share of the damage left at the edge of the blast
const FUGA_CORE = 1.5; // full damage inside this distance

/** A random lean, so no two cuts look alike. @returns {number} degrees */
const lean = () => (Math.random() < 0.5 ? -1 : 1) * (12 + Math.random() * 55);

// ---------------------------------------------------------------- Dismantle

/** @param {Player} player @param {PlayerState} st */
export function castDismantle(player, st) {
  if (player.isSneaking) {
    barrage(player, st);
    return;
  }
  const { range, speed, width, damage } = MOVES.dismantle;
  const dim = player.dimension;
  const from = player.getHeadLocation();
  const dir = player.getViewDirection();
  const reach = clearDistance(dim, from, dir, range);
  const tilt = lean();
  /** @type {Set<string>} */
  const cut = new Set();
  let front = 0;
  fx.dismantle(player, dir, reach, tilt, speed);

  /** Everything the blade passed since the last step, each target once. */
  const sweep = () => {
    const to = Math.min(reach, front + speed * LOOP.fast);
    const middle = add(from, dir, (front + to) / 2);
    for (const target of targetsNear(player, middle, (to - front) / 2 + width + 1)) {
      if (cut.has(target.id)) continue;
      safely(() => {
        const centre = bodyCentre(target);
        const { along, off } = nearestOnRay(from, dir, to, centre);
        // The blade is wide enough to reach behind the wall it ends at.
        if (off > width || along < front - 1 || !canSee(dim, from, centre)) return;
        cut.add(target.id);
        if (techniqueDamage(player, target, damage)) fx.cut(dim, centre, dir, tilt);
      });
    }
    front = to;
    return front >= reach;
  };
  if (!sweep()) startEffect("dismantle", player, sweep);
}

/** Close range: a storm of small cuts in front of the caster. @param {Player} player @param {PlayerState} st */
function barrage(player, st) {
  const { cuts, every, range, spread, damage } = MOVES.dismantle.barrage;
  const dim = player.dimension;
  const startedAt = system.currentTick;
  const cast = beginCast(st, "dismantle", (cuts - 1) * every);
  const stop = () => endCast(st, cast);
  let done = 0;

  const volley = () => {
    const eye = player.getHeadLocation();
    const dir = player.getViewDirection();
    fx.barrage(player, dir, range);
    for (const target of targetsNear(player, add(eye, dir, range / 2), range / 2 + 1.5)) {
      safely(() => {
        const centre = bodyCentre(target);
        const { along, off } = nearestOnRay(eye, dir, range, centre);
        if (off > 1 + along * spread || !canSee(dim, eye, centre)) return;
        if (techniqueDamage(player, target, damage)) fx.cut(dim, centre, dir, lean());
      });
    }
    done++;
  };
  volley();
  startEffect("dismantle", player, (now) => {
    if (now - startedAt >= done * every) volley();
    if (done < cuts) return false;
    stop();
    return true;
  }, stop);
}

// ---------------------------------------------------------------- Cleave

/** Adjusts itself to what it cuts: the tougher the target, the deeper it goes. @param {Player} player */
export function castCleave(player) {
  const { reach, damage, share, shareCap } = MOVES.cleave;
  const eye = player.getHeadLocation();
  const target = aimedAt(player, targetsNear(player, eye, reach + 1.5), reach, 25);
  if (!target) return "jjk.toast.no_target";
  const toughness = target.getComponent("minecraft:health")?.effectiveMax ?? 0;
  const { dimension } = target;
  const centre = bodyCentre(target);
  const size = Math.max(0.6, target.getHeadLocation().y - target.location.y);
  fx.cleave(dimension, centre, player.getViewDirection(), size);
  techniqueDamage(player, target, damage + Math.min(shareCap, toughness * share));
  return undefined;
}

// ---------------------------------------------------------------- Spiderweb

/** Cleave through the ground: it splits outward ring by ring. @param {Player} player */
export function castSpiderweb(player) {
  if (!player.isOnGround) return "jjk.toast.need_ground";
  const { radius, height, damage, slowTicks, slowness } = MOVES.spiderweb;
  const dim = player.dimension;
  const centre = player.location;
  /** @type {Set<string>} */
  const cut = new Set();
  let ring = 0;
  fx.spiderweb(player, radius);
  startEffect("spiderweb", player, () => {
    ring++;
    const edge = (radius * ring) / WEB_RINGS;
    for (const target of targetsNear(player, centre, edge + 1.5)) {
      if (cut.has(target.id)) continue;
      safely(() => {
        const away = sub(target.location, centre);
        if (Math.hypot(away.x, away.z) > edge || Math.abs(away.y) > height) return;
        cut.add(target.id);
        if (!techniqueDamage(player, target, damage)) return;
        fx.cut(dim, bodyCentre(target), { x: away.x, y: 0.6, z: away.z }, 80 + Math.random() * 20);
        if (target.isValid) target.addEffect("minecraft:slowness", slowTicks, { amplifier: slowness - 1 });
      });
    }
    return ring >= WEB_RINGS;
  });
  return undefined;
}

// ---------------------------------------------------------------- Fuga

/** @param {Player} player @param {PlayerState} st */
export function castFuga(player, st) {
  const { charge, speed, range } = MOVES.fuga;
  const dim = player.dimension;
  const startedAt = system.currentTick;
  const cast = beginCast(st, "fuga", charge);
  const stop = () => endCast(st, cast);

  player.addEffect("minecraft:slowness", charge + LOOP.fast, { amplifier: 3, showParticles: false });
  fx.fugaCharge(player, 0);
  startEffect("fuga", player, (now) => {
    const ratio = (now - startedAt) / charge;
    if (ratio < 1) {
      fx.fugaCharge(player, ratio);
      return false;
    }
    stop();
    const dir = player.getViewDirection();
    const from = add(player.getHeadLocation(), dir, 0.8);
    const arrow = dim.spawnEntity(FUGA_ARROW, from);
    const projectile = arrow.getComponent("minecraft:projectile");
    if (projectile) projectile.owner = player;
    projectile?.shoot(times(dir, speed));
    fx.fugaRelease(player, dir);
    // It burns out in the open air if it meets nothing.
    system.runTimeout(() => safely(() => {
      if (!arrow.isValid) return;
      const { dimension, location } = arrow;
      arrow.remove();
      fugaBlast(player, dimension, location);
    }), Math.ceil(range / speed));
    return true;
  }, stop);
}

/** Burns everyone near the point, never the blocks. @param {Player} player @param {Dimension} dim @param {Vector3} point */
function fugaBlast(player, dim, point) {
  const { radius, damage, knockback, lift, burnSeconds } = MOVES.fuga;
  fx.fugaBlast(dim, point, radius);
  if (!player.isValid || player.dimension.id !== dim.id) return;
  for (const target of targetsNear(player, point, radius)) {
    safely(() => {
      const away = sub(bodyCentre(target), point);
      const flat = Math.hypot(away.x, away.z) || 1;
      const strength = 1 - (1 - FUGA_EDGE) * Math.min(1, Math.max(0, length(away) - FUGA_CORE) / radius);
      if (!techniqueDamage(player, target, damage * strength) || !target.isValid) return;
      target.setOnFire(burnSeconds, true);
      push(target, { x: (away.x / flat) * knockback * strength, z: (away.z / flat) * knockback * strength }, lift);
    });
  }
}

export function registerShrine() {
  onProjectileHit(FUGA_ARROW, ({ owner, dimension, location }) => {
    const player = owner && world.getAllPlayers().find((other) => other.id === owner.id);
    if (player) fugaBlast(player, dimension, location);
    else fx.fugaBlast(dimension, location, MOVES.fuga.radius);
  });
}

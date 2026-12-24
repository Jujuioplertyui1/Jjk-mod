/**
 * Infinity. The space around the caster never runs out: the closer something gets, the slower it goes,
 * so it never arrives. Arrows end up hanging in the air, and enemies wade until they stand still.
 *
 * One area query every other tick finds what comes in from outside; a shot fired inside the radius is caught
 * the moment it appears. Projectiles that are already held are steered every tick from a list, without a query.
 * The interval for that only exists while the list is not empty.
 */
import { EntityDamageCause, system, world } from "@minecraft/server";
import { startCooldown, startEffect } from "./abilities.js";
import { push, targetsNear } from "./combat.js";
import { LOOP, MOVES } from "./config.js";
import * as fx from "./fx.js";
import { add, bodyCentre, dot, length, nearestOnRay, safely, sub, times, unit } from "./space.js";
import { getState, spendCe } from "./state.js";
import { toast } from "./ui.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("@minecraft/server").EntityDamageSource} EntityDamageSource */
/** @typedef {import("@minecraft/server").EntityProjectileComponent} Projectile */
/** @typedef {import("./state.js").PlayerState} PlayerState */
/** @typedef {{ entity: Entity, projectile: Projectile, player: Player, gravity: number, since: number, stillAt?: number, goesOut: boolean }} Held */

/** Even Infinity does not stop these. @type {ReadonlySet<string>} */
const UNBLOCKABLE = new Set([
  EntityDamageCause.void,
  EntityDamageCause.selfDestruct,
  EntityDamageCause.starve,
  EntityDamageCause.suffocation,
  EntityDamageCause.override,
]);
const HUM_TICKS = 40;
const WADE_TICKS = 4; // how often enemies get their slowness renewed; the brake runs every step
const BLOCK_FX_TICKS = 6;
const AIM_MARGIN = 2.5; // a shot that will pass farther away than this is somebody else's
const SLOW_LEVELS = 7; // slowness takes 15% per level, so seven is a full stop
const WADE_EASE = 0.06; // like ease, for enemies: this is what slows down the ones that fly or shrug off slowness
const SAME_LEVEL = 1.5; // smaller differences in height do not count, so nobody on the ground gets lifted
const CREEPER_ROOM = 1.4; // extra distance for creepers: they light the fuse 2.5 blocks from body to body
const ATTACKER_TICKS = 600; // whoever attacked is remembered this long: an angry wolf or golem counts as an enemy
const REACH_STEP = 0.5; // arms longer than expected: each blocked blow keeps its owner this much farther out
const REACH_MAX = 2;
const DROP_GRAVITY = 0.05;
const STILL_SPEED = 0.03;
const GO_OUT_TICKS = 20; // energy hangs this long once it is still; long enough to see, too short to pile up

/** These have weight, but would still do their harm on the way down: a homing shot, flasks that splash, acid that leaves a puddle. @type {ReadonlySet<string>} */
const NEVER_FALLS = new Set(["minecraft:shulker_bullet", "minecraft:splash_potion", "minecraft:lingering_potion", "jjk:acid_spit"]);

/** Everyone whose Infinity is up. @type {Map<string, Player>} */
const wearers = new Map();
/** @type {Map<string, Held>} */
const held = new Map();
/** Dropped projectiles are left alone on their way down. @type {Map<string, number>} */
const dropped = new Map();
/** Mobs that struck at a caster: when, and how much farther out they are kept since. @type {Map<string, { at: number, extra: number }>} */
const attackers = new Map();
/** @type {number | undefined} */
let heldLoop;
/** Last blocked-hit effect per player. @type {Map<string, number>} */
const blockFxAt = new Map();

// ---------------------------------------------------------------- on and off

/** @param {Player} player @param {PlayerState} st @returns {import("./abilities.js").CastResult} */
export function toggleInfinity(player, st) {
  if (st.infinity) {
    endInfinity(player, st);
    toast(player, "jjk.toast.infinity_off", undefined, "info");
    return undefined;
  }
  if (!st.freeCe && st.ce < MOVES.infinity.cePerSecond) return "jjk.toast.no_ce";
  st.infinity = true;
  wearers.set(player.id, player);
  fx.infinityOn(player);
  toast(player, "jjk.toast.infinity_on", undefined, "good");

  let last = system.currentTick;
  const startedAt = last;
  startEffect(
    "infinity",
    player,
    (now) => {
      if (!st.infinity) return true;
      const cost = (MOVES.infinity.cePerSecond * (now - last)) / 20;
      const elapsed = now - startedAt;
      last = now;
      if (!spendCe(st, cost)) {
        st.ce = 0;
        endInfinity(player, st);
        startCooldown(player, st, "infinity");
        toast(player, "jjk.toast.infinity_empty", undefined, "bad");
        return true;
      }
      catchProjectiles(player, now);
      wade(player, elapsed % WADE_TICKS < LOOP.fast);
      if (elapsed % HUM_TICKS < LOOP.fast) fx.infinityHum(player);
      return false;
    },
    () => endInfinity(player, st),
  );
  return undefined;
}

/** @param {Player} player @param {PlayerState} st */
function endInfinity(player, st) {
  if (!st.infinity) return;
  st.infinity = false;
  wearers.delete(st.id);
  if (wearers.size === 0) attackers.clear();
  for (const [id, item] of held) if (item.player.id === st.id) drop(id, item);
  if (player.isValid) fx.infinityOff(player);
}

// ---------------------------------------------------------------- projectiles

/** @param {Player} player @param {number} now */
function catchProjectiles(player, now) {
  const centre = bodyCentre(player);
  const near = player.dimension.getEntities({
    location: centre,
    maxDistance: MOVES.infinity.projectileRadius,
    excludeTypes: ["minecraft:player", "minecraft:item", "minecraft:xp_orb"],
    excludeFamilies: ["mob", "inanimate"],
  });
  for (const entity of near) safely(() => tryCatch(player, centre, entity, now));
}

/** A shot from three blocks away would arrive before the next query. Here it has not moved yet. @param {Entity} entity */
function catchAtBirth(entity) {
  for (const player of wearers.values()) {
    safely(() => {
      if (player.dimension.id !== entity.dimension.id) return;
      const centre = bodyCentre(player);
      if (length(sub(entity.location, centre)) > MOVES.infinity.projectileRadius) return;
      tryCatch(player, centre, entity, system.currentTick);
    });
  }
}

/** @param {Player} player @param {Vector3} centre @param {Entity} entity @param {number} now */
function tryCatch(player, centre, entity, now) {
  if (held.has(entity.id) || dropped.has(entity.id)) return;
  const projectile = entity.getComponent("minecraft:projectile");
  if (!projectile || projectile.owner?.id === player.id) return;
  const { projectileRadius, maxHeld } = MOVES.infinity;
  const velocity = entity.getVelocity();
  const speed = length(velocity);
  // Stuck in the ground, already leaving, or aimed at someone else: not ours to stop.
  if (speed < 0.05 || dot(velocity, sub(centre, entity.location)) <= 0) return;
  if (nearestOnRay(entity.location, times(velocity, 1 / speed), projectileRadius * 2, centre).off > AIM_MARGIN) return;
  if (held.size >= maxHeld) dropOldest();
  const { gravity } = projectile;
  const item = { entity, projectile, player, gravity, since: now, goesOut: gravity <= 0 || NEVER_FALLS.has(entity.typeId) };
  held.set(entity.id, item);
  projectile.gravity = 0;
  steer(entity.id, item, now); // at once: at three blocks per tick the next tick is too late
  heldLoop ??= system.runInterval(steerHeld, LOOP.held);
  fx.infinityCatch(player, entity.location);
}

function steerHeld() {
  const now = system.currentTick;
  for (const [id, item] of held) {
    try {
      steer(id, item, now);
    } catch {
      held.delete(id); // removed in the same tick
    }
  }
  for (const [id, at] of dropped) if (now - at > 200) dropped.delete(id);
  if (held.size === 0 && heldLoop !== undefined) {
    system.clearRun(heldLoop);
    heldLoop = undefined;
  }
}

/** Speed falls with the distance that is left, so the gap halves and halves and never closes. @param {string} id @param {Held} item @param {number} now */
function steer(id, item, now) {
  const { entity, player } = item;
  const { projectileHold, ease, holdTicks } = MOVES.infinity;
  if (!entity.isValid) {
    held.delete(id);
    return;
  }
  const tired = now - item.since > holdTicks || (item.goesOut && now - (item.stillAt ?? now) > GO_OUT_TICKS);
  if (tired || !player.isValid) {
    drop(id, item);
    return;
  }
  const offset = sub(entity.location, bodyCentre(player));
  const room = length(offset) - projectileHold;
  if (room < 0) {
    // The caster walked into it: it is carried along in front of them.
    setVelocity(entity, times(unit(offset), Math.min(1, -room)));
    return;
  }
  const velocity = entity.getVelocity();
  const speed = length(velocity);
  if (dot(velocity, offset) >= 0 && speed > STILL_SPEED) return; // drifting outward already
  const allowed = room * ease;
  if (speed > allowed) setVelocity(entity, times(velocity, allowed / speed));
  if (item.stillAt === undefined && speed < STILL_SPEED * 3) {
    item.stillAt = now;
    fx.infinityHold(player, entity.location);
  }
}

/** Clearing first keeps the way an arrow points; shoot() would turn it. @param {Entity} entity @param {Vector3} velocity */
function setVelocity(entity, velocity) {
  entity.clearVelocity();
  entity.applyImpulse(velocity);
}

/** Matter falls to the ground. Things made of energy or fire, which never had weight, go out. @param {string} id @param {Held} item */
function drop(id, { entity, projectile, gravity, goesOut }) {
  held.delete(id);
  safely(() => {
    if (!entity.isValid) return;
    dropped.set(id, system.currentTick);
    entity.clearVelocity();
    if (!goesOut) {
      projectile.gravity = Math.max(gravity, DROP_GRAVITY);
      return;
    }
    fx.infinityFizzle(entity.dimension, entity.location);
    entity.remove();
  });
}

function dropOldest() {
  const oldest = held.entries().next().value;
  if (oldest) drop(oldest[0], oldest[1]);
}

// ---------------------------------------------------------------- enemies

/** Villagers and animals can still come close, until one of them attacks. @param {Entity} target */
function isEnemy(target) {
  const family = target.getComponent("minecraft:type_family");
  return attackers.has(target.id) || family?.hasTypeFamily("monster") === true || family?.hasTypeFamily("hoglin") === true;
}

/** How near the middle of this body may come: wide ones and those with a long reach stop farther out. @param {Entity} target */
function holdDistanceOf(target) {
  const extra = target.typeId === "minecraft:creeper" ? CREEPER_ROOM : (attackers.get(target.id)?.extra ?? 0);
  return MOVES.infinity.holdDistance + Math.max(0, target.getAABB().extent.x - 0.3) + extra;
}

/** @param {string} id @param {number} now */
function rememberAttacker(id, now) {
  attackers.set(id, { at: now, extra: Math.min(REACH_MAX, (attackers.get(id)?.extra ?? 0) + REACH_STEP) });
}

/** @param {Player} player @param {boolean} renew also refresh the slowness this step */
function wade(player, renew) {
  const { slowRadius } = MOVES.infinity;
  const centre = bodyCentre(player);
  for (const [id, { at }] of attackers) if (system.currentTick - at > ATTACKER_TICKS) attackers.delete(id);
  for (const target of targetsNear(player, player.location, slowRadius)) {
    safely(() => {
      const isPlayer = target.typeId === "minecraft:player";
      if (!isPlayer && !isEnemy(target)) return;
      const offset = sub(centre, bodyCentre(target));
      if (Math.abs(offset.y) < SAME_LEVEL) offset.y = 0;
      const distance = length(offset);
      // Standing exactly inside the caster: any direction will do.
      const toward = distance > 0.01 ? times(offset, 1 / distance) : { x: 1, y: 0, z: 0 };
      const hold = holdDistanceOf(target);
      const room = distance - hold;
      if (renew) {
        const level = Math.min(SLOW_LEVELS, Math.round((1 - Math.max(0, room) / (slowRadius - hold)) * SLOW_LEVELS)) - 1;
        if (level >= 0) target.addEffect("minecraft:slowness", WADE_TICKS * 2 + 2, { amplifier: level, showParticles: false });
      }
      if (isPlayer) {
        // Players move on their own device, so they are nudged instead of braked.
        if (room < 0 && renew) push(target, { x: -toward.x * 0.5, z: -toward.z * 0.5 }, 0);
        return;
      }
      const closing = dot(target.getVelocity(), toward);
      const allowed = room > 0 ? room * WADE_EASE : Math.max(-0.5, room - 0.02);
      if (closing > allowed) target.applyImpulse(times(toward, allowed - closing));
      if (room < 0.8) fx.infinityPress(player, bodyCentre(target));
    });
  }
}

// ---------------------------------------------------------------- the safety net

/** @param {Player} player @param {Vector3} from */
function showBlock(player, from) {
  const now = system.currentTick;
  if (now - (blockFxAt.get(player.id) ?? -BLOCK_FX_TICKS) < BLOCK_FX_TICKS) return;
  blockFxAt.set(player.id, now);
  fx.infinityBlock(player, from);
}

/**
 * Called from the entityHurt before-event, so it only reads; the effect is deferred.
 * @param {Player} player @param {EntityDamageSource} damageSource @returns {boolean} true = cancel the damage
 */
export function infinityBlocks(player, damageSource) {
  if (!getState(player).infinity || UNBLOCKABLE.has(damageSource.cause)) return false;
  const { cause, damagingEntity } = damageSource;
  if (damagingEntity && cause === EntityDamageCause.entityAttack) rememberAttacker(damagingEntity.id, system.currentTick);
  const source = damageSource.damagingProjectile ?? damageSource.damagingEntity;
  if (source?.isValid) {
    const from = add(source.location, { x: 0, y: 0.4, z: 0 });
    system.run(() => {
      if (player.isValid) showBlock(player, from);
    });
  }
  return true;
}

export function registerInfinity() {
  world.afterEvents.entitySpawn.subscribe(({ entity }) => {
    if (wearers.size > 0 && entity.isValid) catchAtBirth(entity);
  });
  world.afterEvents.playerLeave.subscribe(({ playerId }) => {
    blockFxAt.delete(playerId);
    for (const [id, item] of held) if (item.player.id === playerId || !item.player.isValid) drop(id, item);
  });
}

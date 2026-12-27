/**
 * What all thinking curses share. Walking, chasing and plain bites are in the entity files. A script picks the special
 * attacks, times them, and breaks them off when the curse is thrown out of them, dies or unloads.
 *
 *   think("jjk:mimic", {
 *     every: 5,
 *     start: (entity) => ({ guise: 0 }),
 *     step(mind, now) {
 *       const [prey] = preyNear(mind.entity, 9);
 *       if (prey) act(mind, {
 *         name: "tongue",
 *         event: "jjk:tongue",               // the entity file changes jjk:mood, and that starts the animation
 *         steps: {
 *           0: () => fx.tongueTell(…),       // anticipation
 *           "4-10": (tick) => aim(…),        // every tick from 4 to 10
 *           12: () => strike(mind.entity, prey, 6),
 *         },
 *         length: 24, rest: 40,
 *       });
 *     },
 *   });
 *
 * One loop serves every curse, and it only runs while there is one. Nothing here may be called from a before-event.
 */
import { EntityDamageCause, GameMode, Player, system, world } from "@minecraft/server";
import { canSee, dot, length, safely, sub, unit } from "./space.js";

/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */

/**
 * @typedef {object} Action
 * @property {string} name
 * @property {string} [event] event of the entity file to start with
 * @property {Record<string, (tick: number) => void>} steps what happens at a tick ("12") or on every tick of a stretch ("4-10")
 * @property {number} length ticks until it is over and the curse may think again
 * @property {number} [rest] ticks of breath after it
 * @property {(finished: boolean) => void} [stop] always called once at the end, also when it was broken off (false) or the curse is gone
 */
/** @typedef {{ action: Action, since: number, plan: { from: number, to: number, run: (tick: number) => void }[] }} Doing */

/**
 * @template T
 * @typedef {object} Mind
 * @property {string} id stays readable when the curse is gone
 * @property {string} type
 * @property {Entity} entity
 * @property {T} data whatever this kind of curse remembers
 * @property {Doing | undefined} doing the attack it is in the middle of
 * @property {string} last name of the attack before this moment
 * @property {number} restUntil it does not start anything before this tick
 */

/**
 * @template T
 * @typedef {object} Nature
 * @property {number} every ticks between two thoughts
 * @property {(entity: Entity) => T} start it came into the world, or its chunk was loaded again: the memory it begins with
 * @property {(mind: Mind<T>, now: number) => void} step a thought. Only while it is in no attack and has had its rest
 * @property {(mind: Mind<T>, now: number) => void} [always] like step, but also in the middle of an attack
 * @property {(mind: Mind<T>, blow: { damage: number, attacker: Entity | undefined, projectile: Entity | undefined }) => void} [hurt] damage that really landed, and it is still alive
 * @property {(mind: Mind<T>, from: Vector3) => void} [flinch] a Black Flash went off close by. Without this it breaks off and gets jjk:flinch
 * @property {(mind: Mind<T>) => boolean} [hidden] nobody should sense it yet
 * @property {(mind: Mind<T>) => boolean} [steady] nothing holds it right now, not even a picture
 * @property {(mind: Mind<T>, killer: Player | undefined) => boolean | void} [die] true when it plays its own ending in place of the usual one
 * @property {(mind: Mind<T>, player: Player, first: boolean) => void} [spoils] what it leaves the player who exorcised it. first: never done before
 * @property {(mind: Mind<T>) => void} [end] gone for whatever reason: tidy up. The entity may already be invalid
 */

/** @type {Map<string, Nature<any>>} */
const natures = new Map();
/** @type {Map<string, Mind<any>>} */
const minds = new Map();
/** @type {number | undefined} */
let loop;

/** @param {string} what @param {() => void} action */
function attempt(what, action) {
  try {
    action();
  } catch (error) {
    console.warn(`[JJK] ${what}: ${error}`);
  }
}

// ---------------------------------------------------------------- minds

/** @template T @param {string} type @param {Nature<T>} nature */
export function think(type, nature) {
  natures.set(type, nature);
}

/** The mind of a curse, made on the spot if it has none yet. @param {Entity | undefined} entity @returns {Mind<any> | undefined} */
export function mindOf(entity) {
  if (!entity) return undefined;
  const known = minds.get(entity.id);
  if (known || !entity.isValid) return known;
  const nature = natures.get(entity.typeId);
  if (!nature) return undefined;
  /** @type {Mind<any>} */
  const mind = { id: entity.id, type: entity.typeId, entity, data: undefined, doing: undefined, last: "", restUntil: 0 };
  minds.set(mind.id, mind);
  attempt(mind.type, () => {
    mind.data = nature.start(entity);
  });
  loop ??= system.runInterval(turn, 1);
  return mind;
}

/** Every curse of a kind that is in the world right now. @param {string} type @returns {Mind<any>[]} */
export function mindsOf(type) {
  return [...minds.values()].filter((mind) => mind.type === type && mind.entity.isValid);
}

/** @param {Mind<any>} mind */
function forget(mind) {
  if (!minds.delete(mind.id)) return;
  breakOff(mind);
  attempt(mind.type, () => natures.get(mind.type)?.end?.(mind));
}

/** Spread by id, so that a crowd never thinks in the same tick. @param {string} id */
const phase = (id) => Number(id.slice(-4)) || 0;

function turn() {
  const now = system.currentTick;
  for (const mind of [...minds.values()]) {
    if (!mind.entity.isValid) {
      forget(mind);
      continue;
    }
    if (mind.doing) attempt(`${mind.type} ${mind.doing.action.name}`, () => play(mind, now));
    const nature = natures.get(mind.type);
    if (!nature || (now + phase(mind.id)) % nature.every !== 0) continue;
    attempt(mind.type, () => {
      nature.always?.(mind, now);
      if (!mind.doing && now >= mind.restUntil && isAlive(mind.entity)) nature.step(mind, now);
    });
  }
  if (minds.size === 0 && loop !== undefined) {
    system.clearRun(loop);
    loop = undefined;
  }
}

// ---------------------------------------------------------------- attacks

/** Starts an attack; whatever it was doing is broken off first. Step 0 happens right away. @param {Mind<any>} mind @param {Action} action */
export function act(mind, action) {
  breakOff(mind);
  if (!isAlive(mind.entity)) return;
  const plan = Object.entries(action.steps).map(([key, run]) => {
    const [from, to = from] = key.split("-").map(Number);
    return { from, to, run };
  });
  mind.doing = { action, since: system.currentTick, plan };
  mind.last = action.name;
  attempt(`${mind.type} ${action.name}`, () => {
    if (action.event) mind.entity.triggerEvent(action.event);
    play(mind, system.currentTick);
  });
}

/** @param {Mind<any>} mind @param {number} now */
function play(mind, now) {
  const { doing } = mind;
  if (!doing) return;
  const tick = now - doing.since;
  if (!isAlive(mind.entity)) {
    breakOff(mind);
    return;
  }
  for (const { from, to, run } of doing.plan) {
    if (tick < from || tick > to) continue;
    run(tick);
    if (mind.doing !== doing) return; // a step may end the attack or start another one
  }
  if (tick >= doing.action.length) close(mind, true);
}

/** @param {Mind<any>} mind @param {boolean} finished */
function close(mind, finished) {
  const { doing } = mind;
  if (!doing) return;
  mind.doing = undefined;
  mind.restUntil = Math.max(mind.restUntil, system.currentTick + (doing.action.rest ?? 0));
  attempt(`${mind.type} ${doing.action.name}`, () => doing.action.stop?.(finished));
}

/** Out of the attack, at once. The mood in the entity file is up to whoever calls this. @param {Mind<any>} mind */
export function breakOff(mind) {
  close(mind, false);
}

/** @param {Mind<any>} mind @param {string} [name] any attack when left out */
export function isDoing(mind, name) {
  return mind.doing !== undefined && (name === undefined || mind.doing.action.name === name);
}

/** Not before this many ticks from now. @param {Mind<any>} mind @param {number} ticks */
export function rest(mind, ticks) {
  mind.restUntil = Math.max(mind.restUntil, system.currentTick + ticks);
}

/**
 * One of several attacks by weight, and not the same one twice in a row while there is another.
 * @param {Mind<any>} mind @param {Record<string, number>} weights 0 or less: not possible right now @returns {string | undefined}
 */
export function pick(mind, weights) {
  const open = Object.entries(weights).filter(([, weight]) => weight > 0);
  const fresh = open.filter(([name]) => name !== mind.last);
  const from = fresh.length > 0 ? fresh : open;
  let roll = Math.random() * from.reduce((sum, [, weight]) => sum + weight, 0);
  for (const [name, weight] of from) {
    roll -= weight;
    if (roll < 0) return name;
  }
  return from.at(-1)?.[0];
}

/** Flinching from a Black Flash close by. @param {Entity} curse @param {Vector3} from */
export function flinch(curse, from) {
  const mind = mindOf(curse);
  const own = mind && natures.get(mind.type)?.flinch;
  if (own) {
    own(mind, from);
    return;
  }
  if (mind) breakOff(mind);
  curse.triggerEvent("jjk:flinch");
}

/** Nothing holds it right now. @param {Entity} curse */
export function isSteady(curse) {
  const mind = minds.get(curse.id);
  return mind !== undefined && natures.get(mind.type)?.steady?.(mind) === true;
}

/** Nobody should feel this one yet. @param {Entity} curse */
export function isHidden(curse) {
  const mind = minds.get(curse.id);
  return mind !== undefined && natures.get(mind.type)?.hidden?.(mind) === true;
}

/** Its own ending, if it has one. @param {Entity} curse @param {Player | undefined} killer @returns {boolean} */
export function farewell(curse, killer) {
  const mind = minds.get(curse.id);
  if (!mind) return false;
  breakOff(mind);
  return natures.get(mind.type)?.die?.(mind, killer) === true;
}

/** @param {Entity} curse @param {Player} player @param {boolean} first */
export function leaveSpoils(curse, player, first) {
  const mind = minds.get(curse.id);
  if (mind) natures.get(mind.type)?.spoils?.(mind, player, first);
}

// ---------------------------------------------------------------- prey

/** @param {Entity | undefined} entity */
export function isAlive(entity) {
  return entity?.isValid === true && (entity.getComponent("minecraft:health")?.currentValue ?? 0) > 0;
}

/** Somebody a curse can hurt. @param {Entity | undefined} entity @returns {entity is Player} */
export function isPrey(entity) {
  if (!(entity instanceof Player) || !isAlive(entity)) return false;
  const mode = entity.getGameMode();
  return mode !== GameMode.Creative && mode !== GameMode.Spectator;
}

/** Players it can hurt, nearest first. @param {Entity} curse @param {number} range @param {number} [least] @returns {Player[]} */
export function preyNear(curse, range, least = 0) {
  return curse.dimension
    .getPlayers({ location: curse.location, maxDistance: range, minDistance: least, closest: 8, excludeGameModes: [GameMode.Creative, GameMode.Spectator] })
    .filter(isPrey);
}

/**
 * Everybody an attack can reach: players and animals, no curses. Measured flat from the middle, to the edge of each body.
 * @param {Dimension} dimension @param {Vector3} at @param {number} radius @param {number} [height] how far above and below their feet may be
 * @returns {Entity[]}
 */
export function victimsNear(dimension, at, radius, height = 2) {
  return dimension
    .getEntities({
      location: at,
      maxDistance: Math.hypot(radius + 1.5, height),
      excludeFamilies: ["curse", "curse_part", "inanimate"],
      excludeTypes: ["minecraft:item", "minecraft:xp_orb", "minecraft:npc"],
    })
    .filter((entity) => {
      if (entity instanceof Player ? !isPrey(entity) : !isAlive(entity)) return false;
      const { x, y, z } = entity.location;
      return Math.abs(y - at.y) <= height && Math.hypot(x - at.x, z - at.z) <= radius + entity.getAABB().extent.x;
    });
}

/**
 * A blow of a curse. Armour, shields, hurt immunity and Infinity all have their say.
 * @param {Entity} curse @param {Entity} victim @param {number} damage
 * @param {{ push?: number, lift?: number, from?: Vector3 }} [force] knockback away from the curse, or from a point
 * @returns {boolean} it landed
 */
export function strike(curse, victim, damage, { push = 0, lift = 0, from } = {}) {
  if (!victim.isValid || !curse.isValid) return false;
  if (!victim.applyDamage(damage, { cause: EntityDamageCause.entityAttack, damagingEntity: curse })) return false;
  if (push || lift) {
    const out = heading(from ?? curse.location, victim.location);
    safely(() => victim.applyKnockback({ x: out.x * push, z: out.z * push }, lift));
  }
  return true;
}

/** Flat direction from one point to another. @param {Vector3} from @param {Vector3} to @returns {Vector3} */
export function heading(from, to) {
  const way = { x: to.x - from.x, y: 0, z: to.z - from.z };
  return length(way) > 1e-3 ? unit(way) : { x: 0, y: 0, z: 1 };
}

/** The flat direction a body faces. @param {Entity} entity @returns {Vector3} */
export function facing(entity) {
  const yaw = (entity.getRotation().y * Math.PI) / 180;
  return { x: -Math.sin(yaw), y: 0, z: Math.cos(yaw) };
}

/** The yaw that looks along a direction. @param {Vector3} way */
export function yawOf(way) {
  return (Math.atan2(-way.x, way.z) * 180) / Math.PI;
}

/** Turns the body towards a point, by at most so many degrees. @param {Entity} entity @param {Vector3} at @param {number} [most] */
export function turnTo(entity, at, most = 180) {
  const { x, y } = entity.getRotation();
  const wanted = yawOf(heading(entity.location, at));
  const off = ((wanted - y + 540) % 360) - 180;
  entity.setRotation({ x, y: ((y + Math.max(-most, Math.min(most, off)) + 540) % 360) - 180 });
}

/** Within so many degrees of where the body faces, to either side. @param {Entity} entity @param {Vector3} at @param {number} degrees */
export function isBefore(entity, at, degrees) {
  return dot(facing(entity), heading(entity.location, at)) >= Math.cos((degrees * Math.PI) / 180);
}

/** The player can see it: roughly on their screen, whether or not something stands in between. @param {Player} player @param {Vector3} at @param {number} [edge] cosine of the angle off the crosshair */
export function isWatched(player, at, edge = 0.5) {
  const path = sub(at, player.getHeadLocation());
  return dot(path, player.getViewDirection()) > length(path) * edge;
}

/** Really seen: on their screen, and nothing solid in between. Costs a ray, so ask every few ticks at most. @param {Player} player @param {Vector3} at @param {number} [edge] as in isWatched */
export function isSeen(player, at, edge) {
  return isWatched(player, at, edge) && canSee(player.dimension, player.getHeadLocation(), at);
}

/**
 * A creature moves along a flat direction at this speed, whatever it was doing before. Once is a nudge that friction eats up; for a steady
 * charge call it every tick. Up and down stay as they are.
 * @param {Entity} entity never a player @param {Vector3} way flat, length 1 @param {number} speed blocks per tick
 */
export function glide(entity, way, speed) {
  const { x, z } = entity.getVelocity();
  entity.applyImpulse({ x: way.x * speed - x, y: 0, z: way.z * speed - z });
}

/** Who is losing blood, and the run that does it. @type {Map<string, number>} */
const wounds = new Map();

/**
 * A wound that goes on hurting. `drop` does the damage and its effect, `times` times. A new wound starts the count again; they never add up.
 * @param {Entity} victim @param {{ times: number, every: number }} how @param {(victim: Entity) => void} drop
 */
export function bleed(victim, { times, every }, drop) {
  const { id } = victim;
  const old = wounds.get(id);
  if (old !== undefined) system.clearRun(old);
  let left = times;
  const run = system.runInterval(() => {
    if (left > 0 && isAlive(victim)) attempt("bleeding", () => drop(victim));
    left--;
    if (left > 0 && isAlive(victim)) return;
    system.clearRun(run);
    if (wounds.get(id) === run) wounds.delete(id);
  }, every);
  wounds.set(id, run);
}

// ---------------------------------------------------------------- events

export function registerBrain() {
  world.afterEvents.entitySpawn.subscribe(({ entity }) => safely(() => mindOf(entity)));
  world.afterEvents.entityLoad.subscribe(({ entity }) => safely(() => mindOf(entity)));
  world.afterEvents.entityRemove.subscribe(({ removedEntityId }) => {
    const mind = minds.get(removedEntityId);
    if (mind) forget(mind);
  });
  world.afterEvents.entityHurt.subscribe(({ hurtEntity, damage, damageSource }) => {
    const mind = minds.get(hurtEntity.id);
    const hurt = mind && natures.get(mind.type)?.hurt;
    if (!hurt || !isAlive(mind.entity)) return;
    attempt(`${mind.type} hurt`, () => hurt(mind, { damage, attacker: damageSource.damagingEntity, projectile: damageSource.damagingProjectile }));
  });
  // After /reload the curses are already here and never spawn.
  world.afterEvents.worldLoad.subscribe(() => {
    for (const id of ["overworld", "nether", "the_end"]) {
      safely(() => {
        for (const curse of world.getDimension(id).getEntities({ families: ["curse"] })) mindOf(curse);
      });
    }
  });
}

/**
 * The Flyhead's acid spit.
 *
 * The curse itself says when it would like to spit: a timer in entities/flyhead.json fires jjk:want_spit every few seconds
 * while it hunts alone. In a ring the swarm decides whose turn it is (flyhead.js) and calls gulp().
 * This file answers whether there is somebody to spit at and whether it is this one's turn. The pose comes from the
 * jjk:mood property, and the curse goes back to hunting on its own timer whatever happens here.
 * Nothing runs while no curse gulps and no puddle lies around.
 */
import { Direction, GameMode, system, world } from "@minecraft/server";
import { ACID } from "./config.js";
import * as fx from "./fx.js";
import { onProjectileHit } from "./projectiles.js";
import { add, bodyCentre, canSee, hitPoint, isOpen, length, safely, sub, times, unit } from "./space.js";
import { getState } from "./state.js";

/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {{ curse: Entity, target: Player, since: number, aim: Vector3, facing: import("@minecraft/server").Vector2 }} Gulp */
/** @typedef {{ entity: Entity, dimension: Dimension, at: Vector3, size: number, until: number }} Puddle */

const FLYHEAD = "jjk:flyhead";
const SPIT = "jjk:acid_spit";
const PUDDLE = "jjk:acid_puddle";
const SLOWNESS = "minecraft:slowness";
/** Values of jjk:mood, see entities/flyhead.json. */
const MOOD = { spitting: 4 };
/** Calm, angry, circling and shy: what it does then can wait. */
const IDLE = new Set([0, 1, 6, 10]);
const GLOB_GRAVITY = 0.05; // as in entities/acid_spit.json
const GLOB_MIDDLE = 0.15; // its position is its underside
const GULP_FX_TICKS = 3;
const HOP_RANGE = 5.5; // closer than this it springs back while it gulps
const PUDDLE_TICKS = 10;
const PUDDLE_REACH = 0.75; // half as wide as the model
const FEET = 0.25; // you stand in it with the edge of your foot
const UP = { x: 0, y: 1, z: 0 };

/** Curses in the middle of a gulp. @type {Map<string, Gulp>} */
const gulps = new Map();
/** When a player may be spat at again. @type {Map<string, number>} */
const quietUntil = new Map();
/** Oldest first. @type {Puddle[]} */
const puddles = [];
/** @type {number | undefined} */
let gulpLoop;
/** @type {number | undefined} */
let puddleLoop;

// ---------------------------------------------------------------- the gulp

/** Somebody it could spit at: near, in sight, and nobody else's turn. @param {Entity} curse @param {Player} [only] @returns {Player | undefined} */
function pickTarget(curse, only) {
  const now = system.currentTick;
  const from = bodyCentre(curse);
  const busy = new Set([...gulps.values()].map(({ target }) => target.id));
  return curse.dimension
    .getPlayers({
      location: curse.location,
      minDistance: ACID.minRange,
      maxDistance: ACID.range,
      closest: 4,
      excludeGameModes: [GameMode.Creative, GameMode.Spectator],
    })
    .find((player) => (!only || player.id === only.id) && !busy.has(player.id) && now >= (quietUntil.get(player.id) ?? 0) && canSee(curse.dimension, from, player.getHeadLocation()));
}

/** It swells up, if it has time and somebody to spit at. @param {Entity} curse @param {Player} [only] nobody but this one @returns {boolean} it has begun */
export function gulp(curse, only) {
  if (!curse.isValid || gulps.has(curse.id) || !IDLE.has(Number(curse.getProperty("jjk:mood")))) return false;
  const target = pickTarget(curse, only);
  if (!target) return false;
  curse.triggerEvent("jjk:spit");
  // It braces itself: a short hop backwards, longer the closer you are.
  const away = unit({ x: curse.location.x - target.location.x, y: 0, z: curse.location.z - target.location.z });
  const hop = Math.max(0.05, Math.min(0.42, (HOP_RANGE - length(sub(curse.location, target.location))) / 8));
  curse.clearVelocity();
  curse.applyImpulse({ x: away.x * hop, y: 0.05 + hop * 0.2, z: away.z * hop });
  gulps.set(curse.id, { curse, target, since: system.currentTick, aim: bodyCentre(target), facing: curse.getRotation() });
  gulpLoop ??= system.runInterval(stepGulps, 1);
  fx.acidGulpSound(curse.dimension, mouthOf(curse));
  return true;
}

/** Somebody is about to spit at them. @param {Player} player */
export function isGulpedAt(player) {
  for (const { target } of gulps.values()) if (target.id === player.id) return true;
  return false;
}

/** Nobody spits at them for a while: something else is on its way. @param {Player} player @param {number} ticks */
export function hush(player, ticks) {
  quietUntil.set(player.id, Math.max(quietUntil.get(player.id) ?? 0, system.currentTick + ticks));
}

function stepGulps() {
  for (const [id, gulp] of gulps) {
    let going = false;
    safely(() => {
      going = gulpOn(gulp, system.currentTick - gulp.since);
    });
    if (!going) gulps.delete(id);
  }
  if (gulps.size === 0 && gulpLoop !== undefined) {
    system.clearRun(gulpLoop);
    gulpLoop = undefined;
  }
}

/** One tick of the wind-up. @param {Gulp} gulp @param {number} ticks @returns {boolean} false when it is over */
function gulpOn(gulp, ticks) {
  const { curse, target } = gulp;
  if (!curse.isValid) return false;
  // Scattering, fading, choking and its own timer all change the mood. The new value only counts from the next tick on.
  if (ticks > 1 && curse.getProperty("jjk:mood") !== MOOD.spitting) return false;
  if (!isPrey(curse, target)) {
    curse.triggerEvent("jjk:recover");
    return false;
  }
  if (ticks < ACID.windup - ACID.lock) {
    gulp.aim = bodyCentre(target);
    curse.lookAt(target.getHeadLocation());
    gulp.facing = curse.getRotation();
  } else {
    curse.setRotation(gulp.facing);
  }
  if (ticks % GULP_FX_TICKS === 0) fx.acidGulp(curse.dimension, mouthOf(curse));
  if (ticks < ACID.windup) return true;
  spit(gulp);
  return false;
}

/** @param {Entity} curse @param {Player} player */
function isPrey(curse, player) {
  return (
    player.isValid &&
    isMortal(player) &&
    player.dimension.id === curse.dimension.id &&
    (player.getComponent("minecraft:health")?.currentValue ?? 0) > 0 &&
    length(sub(player.location, curse.location)) < ACID.range * 1.4
  );
}

/** In front of its face while it rears back. @param {Entity} curse */
function mouthOf(curse) {
  const { x, z } = curse.getViewDirection();
  return add(add(curse.location, UP, 0.4), unit({ x, y: 0, z }), 0.35);
}

/** @param {Gulp} gulp */
function spit({ curse, target, aim }) {
  const { dimension } = curse;
  quietUntil.set(target.id, system.currentTick + ACID.gap);
  const throat = add(curse.location, UP, 0.1);
  const front = add(throat, unit(sub(aim, throat)), 0.65);
  const mouth = isOpen(dimension, front) ? front : throat;

  // The glob moves first and falls second in every tick, so after n ticks it has dropped by g * n * (n - 1) / 2.
  const path = sub(add(aim, UP, -GLOB_MIDDLE), mouth);
  const flight = Math.max(1, Math.round(length(path) / ACID.speed));
  const velocity = add(times(path, 1 / flight), UP, (GLOB_GRAVITY * (flight - 1)) / 2);

  const glob = dimension.spawnEntity(SPIT, mouth);
  const projectile = glob.getComponent("minecraft:projectile");
  if (!projectile) return glob.remove();
  projectile.owner = curse;
  projectile.shoot(velocity);
  fx.acidSpit(dimension, mouth, velocity);
  const back = unit({ x: -path.x, y: 0, z: -path.z });
  curse.applyImpulse({ x: back.x * 0.12, y: 0.03, z: back.z * 0.12 });
}

/** @param {Entity} curse */
function choke(curse) {
  if (!gulps.delete(curse.id) || !curse.isValid) return;
  curse.triggerEvent("jjk:choke");
  fx.acidChoke(curse.dimension, mouthOf(curse));
}

// ---------------------------------------------------------------- where it lands

/** True lets it fly on: a swarm would otherwise catch its own acid. @param {import("./projectiles.js").Landing} landing */
function land({ dimension, location, face, entity }) {
  if (entity?.isValid && entity.matches({ families: ["curse"] })) return true;
  fx.acidSplash(dimension, location);
  if (face === Direction.Up) layPuddle(dimension, location);
  return false;
}

/** @param {Entity} victim @param {number} ticks @param {number} amplifier */
function slow(victim, ticks, amplifier) {
  const now = victim.getEffect(SLOWNESS);
  if (now && (now.amplifier > amplifier || now.duration >= ticks)) return;
  victim.addEffect(SLOWNESS, ticks, { amplifier, showParticles: false });
}

/** @param {Dimension} dimension @param {Vector3} location on top of the block it hit */
function layPuddle(dimension, location) {
  const spot = findFloor(dimension, location);
  if (!spot) return;
  // Two sheets at the same height would flicker, so a fresh puddle takes the place of the ones it covers.
  for (const old of [...puddles]) {
    if (length(sub(old.at, spot.at)) < (old.size + spot.size) * PUDDLE_REACH * 0.9) dryUp(old);
  }
  while (puddles.length >= ACID.maxPuddles) dryUp(puddles[0]);
  const entity = dimension.spawnEntity(PUDDLE, spot.at);
  entity.setProperty("jjk:size", spot.size);
  entity.setRotation({ x: 0, y: Math.random() * 360 - 180 });
  puddles.push({ entity, dimension, at: spot.at, size: spot.size, until: system.currentTick + ACID.puddleTicks });
  puddleLoop ??= system.runInterval(stepPuddles, PUDDLE_TICKS);
}

/** @param {Puddle} puddle */
function dryUp(puddle) {
  puddles.splice(puddles.indexOf(puddle), 1);
  safely(() => {
    if (puddle.entity.isValid) puddle.entity.remove();
  });
}

/**
 * A place where the puddle lies flat: it may shift a little, or shrink to one block, but it never hangs over an edge.
 * @param {Dimension} dimension @param {Vector3} hit @returns {{ at: Vector3, size: number } | undefined}
 */
function findFloor(dimension, { x, y, z }) {
  const block = { x: Math.floor(x), z: Math.floor(z) };
  // The block itself is checked in two corners, so that fences, stairs and other narrow tops do not count.
  if (!isFloor(dimension, block.x + 0.15, y, block.z + 0.15) || !isFloor(dimension, block.x + 0.85, y, block.z + 0.85)) return undefined;
  /** @type {Map<string, boolean>} */
  const known = new Map([[`${block.x} ${block.z}`, true]]);
  const flat = (/** @type {number} */ bx, /** @type {number} */ bz) => {
    const key = `${bx} ${bz}`;
    const answer = known.get(key) ?? isFloor(dimension, bx + 0.5, y, bz + 0.5);
    known.set(key, answer);
    return answer;
  };
  const shifts = (/** @type {number} */ at, /** @type {number} */ edge) => [at, edge + 1 - (1 - PUDDLE_REACH), edge + (1 - PUDDLE_REACH)];
  for (const px of shifts(x, block.x)) {
    for (const pz of shifts(z, block.z)) {
      let fits = true;
      for (let bx = Math.floor(px - PUDDLE_REACH + 0.01); fits && bx <= Math.floor(px + PUDDLE_REACH - 0.01); bx++) {
        for (let bz = Math.floor(pz - PUDDLE_REACH + 0.01); fits && bz <= Math.floor(pz + PUDDLE_REACH - 0.01); bz++) fits = flat(bx, bz);
      }
      if (fits) return { at: { x: px, y, z: pz }, size: 1 };
    }
  }
  return { at: { x: block.x + 0.5, y, z: block.z + 0.5 }, size: 0.5 / PUDDLE_REACH };
}

/** Is there a floor exactly this high here, dry and with room above it? @param {Dimension} dimension @param {number} x @param {number} y @param {number} z */
function isFloor(dimension, x, y, z) {
  // Rays shorter than one block never hit anything. One that starts inside a wall reports its underside.
  const hit = dimension.getBlockFromRay({ x, y: y + 0.25, z }, { x: 0, y: -1, z: 0 }, { maxDistance: 1, includePassableBlocks: false });
  if (!hit || hit.face !== Direction.Up) return false;
  // Rays pass through carpets and thin snow, so a floor two pixels lower is still this floor.
  if (Math.abs(hitPoint(hit).y - y) > 0.13) return false;
  const above = dimension.getBlock({ x, y: y + 0.2, z });
  return above !== undefined && !above.isLiquid && (above.location.y === hit.block.location.y || isOpen(dimension, above.location));
}

/** Twice a second, for as long as there are puddles. */
function stepPuddles() {
  const now = system.currentTick;
  /** @type {Set<string>} */
  const burnt = new Set();
  for (const puddle of [...puddles]) {
    if (now >= puddle.until || !puddle.entity.isValid) {
      dryUp(puddle);
      continue;
    }
    safely(() => {
      const { dimension, at, size } = puddle;
      fx.acidSimmer(dimension, at);
      const reach = size * PUDDLE_REACH + FEET;
      const near = dimension.getEntities({ location: at, maxDistance: reach + 0.3, excludeFamilies: ["curse", "inanimate"] });
      for (const victim of near) {
        const { x, y, z } = victim.location;
        if (burnt.has(victim.id) || Math.abs(y - at.y) > 0.3 || Math.hypot(x - at.x, z - at.z) > reach || !canBurn(victim)) continue;
        burnt.add(victim.id);
        slow(victim, PUDDLE_TICKS + 5, 0);
        fx.acidBurn(dimension, victim.location);
      }
    });
  }
  if (puddles.length === 0 && puddleLoop !== undefined) {
    system.clearRun(puddleLoop);
    puddleLoop = undefined;
  }
}

/** Alive, and not out of reach behind Infinity. @param {Entity} entity */
function canBurn(entity) {
  if (entity.typeId !== "minecraft:player") return entity.getComponent("minecraft:health") !== undefined;
  const player = /** @type {Player} */ (entity);
  return isMortal(player) && !getState(player).infinity;
}

/** @param {Player} player */
function isMortal(player) {
  const mode = player.getGameMode();
  return mode !== GameMode.Creative && mode !== GameMode.Spectator;
}

// ---------------------------------------------------------------- events

export function registerAcid() {
  world.afterEvents.dataDrivenEntityTrigger.subscribe(({ entity }) => safely(() => gulp(entity)), {
    entityTypes: [FLYHEAD],
    eventTypes: ["jjk:want_spit"],
  });

  world.beforeEvents.entityHurt.subscribe(
    (event) => {
      // Acid is harmless to every curse. `ignored_entities` of the projectile has no effect on custom entities.
      if (event.damageSource.damagingProjectile?.typeId === SPIT) event.cancel = true;
      // The extra damage rides on the hit itself, so hurt immunity cannot swallow it and the kill still counts for the player.
      else if (event.damage > 0 && gulps.has(event.hurtEntity.id)) event.damage += ACID.chokeDamage;
    },
    { entityFilter: { families: ["curse"] } },
  );
  world.afterEvents.entityHurt.subscribe(({ hurtEntity }) => safely(() => choke(hurtEntity)), { entityTypes: [FLYHEAD] });
  world.afterEvents.entityDie.subscribe(({ deadEntity }) => gulps.delete(deadEntity.id), { entityTypes: [FLYHEAD] });

  onProjectileHit(SPIT, land);
  // Only acid that really hurt somebody slows them: not when a shield or Infinity stopped it.
  world.afterEvents.entityHurt.subscribe(({ hurtEntity, damageSource }) => {
    if (damageSource.damagingProjectile?.typeId === SPIT) safely(() => slow(hurtEntity, ACID.slowTicks, 1));
  });
  world.afterEvents.playerLeave.subscribe(({ playerId }) => quietUntil.delete(playerId));
}

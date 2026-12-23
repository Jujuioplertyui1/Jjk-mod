/**
 * Limitless (Blue, Red, Infinity, Hollow Purple), the dash, and the item kit.
 *
 * Every running technique is an Effect in one list, driven by one interval that
 * only exists while the list is not empty.
 */
import {
  ButtonState,
  EntityDamageCause,
  EquipmentSlot,
  GameMode,
  InputButton,
  ItemLockMode,
  ItemStack,
  system,
  world,
} from "@minecraft/server";
import { push, targetsNear, techniqueDamage } from "./combat.js";
import { DASH, GRADES, HANDBOOK_ITEM, LOOP, MOVES, MOVE_ORDER } from "./config.js";
import * as fx from "./fx.js";
import { getState, hasMove, spendCe } from "./state.js";
import { toast } from "./ui.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("@minecraft/server").EntityDamageSource} EntityDamageSource */
/** @typedef {import("./state.js").PlayerState} PlayerState */
/** @typedef {import("./state.js").MoveKey} MoveKey */
/**
 * @typedef {object} Effect
 * @property {string} key
 * @property {Player} player
 * @property {string} playerId
 * @property {string} dimensionId
 * @property {(now: number) => boolean} step returns true when finished
 * @property {() => void} [cancel] runs when the caster dies, leaves or changes dimension
 */

// Feel constants that are not balance numbers.
const BLUE_SOFT_RADIUS = 2.5; // the pull weakens inside this distance
const BLUE_COLLAPSE_RADIUS = 2.5;
const BLUE_STEER = 0.5; // share of the velocity error corrected per step
const RED_SPEED = 2; // blocks per tick
const RED_BODY = 1; // how close a target must be to the orb to set it off
const RED_EDGE = 0.6; // share of damage and knockback left at the edge of the blast
const PURPLE_MERGE_LEAD = 6; // ticks between the orbs merging and the beam
const WARP_MIN = 2;
const WARP_MAX_DROP = 3;
const DENY_QUIET_TICKS = 12; // a held Use button must not spam denials
const KIT_RETRY_TICKS = 40;

// ---------------------------------------------------------------- vectors

/** @param {Vector3} a @param {Vector3} b @param {number} [scale] @returns {Vector3} */
const add = (a, b, scale = 1) => ({ x: a.x + b.x * scale, y: a.y + b.y * scale, z: a.z + b.z * scale });
/** @param {Vector3} a @param {Vector3} b @returns {Vector3} */
const sub = (a, b) => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z });
/** @param {Vector3} a @param {Vector3} b */
const dot = (a, b) => a.x * b.x + a.y * b.y + a.z * b.z;
/** @param {Vector3} v */
const length = (v) => Math.sqrt(dot(v, v));

/** Middle of the body. @param {Entity} entity @returns {Vector3} */
function bodyCentre(entity) {
  const { x, y, z } = entity.location;
  return { x, y: y + (entity.getHeadLocation().y - y) * 0.55, z };
}

/**
 * Distance along a ray to the point nearest `p`, and how far `p` is from it.
 * @param {Vector3} from @param {Vector3} dir @param {number} len @param {Vector3} p
 */
function nearestOnRay(from, dir, len, p) {
  const along = Math.max(0, Math.min(len, dot(sub(p, from), dir)));
  return { along, off: length(sub(p, add(from, dir, along))) };
}

/**
 * Free distance along a ray before a solid block, at most `max`.
 * @param {Dimension} dim @param {Vector3} from @param {Vector3} dir @param {number} max
 */
function clearDistance(dim, from, dir, max) {
  try {
    const hit = dim.getBlockFromRay(from, dir, {
      maxDistance: max,
      includePassableBlocks: false,
      includeLiquidBlocks: false,
    });
    if (!hit) return max;
    return Math.min(max, length(sub(add(hit.block.location, hit.faceLocation), from)));
  } catch {
    return max; // unloaded or outside the world: nothing there to stop on
  }
}

// ---------------------------------------------------------------- effects

/** @type {Effect[]} */
let effects = [];
/** @type {number | undefined} */
let effectLoop;

/** @param {Player} player */
function isAlive(player) {
  if (!player.isValid) return false;
  const health = player.getComponent("minecraft:health");
  return !health || health.currentValue > 0;
}

/** @param {string} key @param {Player} player @param {(now: number) => boolean} step @param {() => void} [cancel] */
function startEffect(key, player, step, cancel) {
  effects.push({ key, player, playerId: player.id, dimensionId: player.dimension.id, step, cancel });
  effectLoop ??= system.runInterval(tickEffects, LOOP.fast);
}

/** @param {Effect} effect */
function cancelEffect(effect) {
  try {
    effect.cancel?.();
  } catch (error) {
    console.warn(`[JJK] ${effect.key} cancel: ${error}`);
  }
}

function tickEffects() {
  const now = system.currentTick;
  const running = effects;
  effects = [];
  for (const effect of running) {
    let done = true;
    try {
      const { player } = effect;
      if (isAlive(player) && player.dimension.id === effect.dimensionId) done = effect.step(now);
      else cancelEffect(effect);
    } catch (error) {
      console.warn(`[JJK] ${effect.key}: ${error}`);
      cancelEffect(effect);
    }
    if (!done) effects.push(effect);
  }
  if (effects.length === 0 && effectLoop !== undefined) {
    system.clearRun(effectLoop);
    effectLoop = undefined;
  }
}

/** Stops everything a player has running (used on respawn). @param {string} playerId */
export function cancelEffects(playerId) {
  const mine = effects.filter((e) => e.playerId === playerId);
  if (mine.length === 0) return;
  effects = effects.filter((e) => e.playerId !== playerId);
  mine.forEach(cancelEffect);
}

// ---------------------------------------------------------------- casting

/** Last denial per player, so holding Use shows it once. @type {Map<string, { key: string, at: number }>} */
const denials = new Map();

/** @param {Player} player @param {string} key @param {string} langKey @param {string[]} [withArgs] */
function deny(player, key, langKey, withArgs) {
  const now = system.currentTick;
  const last = denials.get(player.id);
  denials.set(player.id, { key, at: now });
  if (last && last.key === key && now - last.at < DENY_QUIET_TICKS) return;
  toast(player, langKey, withArgs, "bad");
  fx.denied(player);
}

/** @param {Player} player @param {PlayerState} st @param {MoveKey} key */
function startCooldown(player, st, key) {
  const { item, cooldown } = MOVES[key];
  const now = system.currentTick;
  st.cooldowns[key] = now + cooldown;
  denials.set(player.id, { key, at: now }); // the same held press is not a new attempt
  system.run(() => {
    if (player.isValid) player.startItemCooldown(item, cooldown);
  });
}

/** @param {Player} player @param {string} key */
export function castMove(player, key) {
  if (!Object.hasOwn(MOVES, key) || !isAlive(player)) return;
  const move = /** @type {MoveKey} */ (key);
  const mode = player.getGameMode();
  if (mode === GameMode.Spectator) return;

  const st = getState(player);
  st.freeCe = mode === GameMode.Creative;

  if (!hasMove(st, move)) {
    deny(player, move, "jjk.toast.locked", [GRADES[MOVES[move].gradeIndex].id]);
    return;
  }
  const wait = (st.cooldowns[move] ?? 0) - system.currentTick;
  if (wait > 0) {
    deny(player, move, "jjk.toast.cooldown", [String(Math.ceil(wait / 20))]);
    return;
  }
  if (move === "infinity") {
    toggleInfinity(player, st);
    return;
  }
  if (st.casting) {
    deny(player, move, "jjk.toast.busy");
    return;
  }

  // Find the warp point before paying: a blocked warp is free.
  const warpTo = move === "blue" && player.isSneaking ? findWarpPoint(player) : undefined;
  if (warpTo === null) {
    deny(player, move, "jjk.toast.warp_blocked");
    return;
  }
  if (!st.freeCe && st.ce < MOVES[move].ce) {
    deny(player, move, "jjk.toast.no_ce");
    return;
  }
  if (warpTo) {
    const from = player.location;
    if (!player.tryTeleport(warpTo, { checkForBlocks: true, keepVelocity: false })) {
      deny(player, move, "jjk.toast.warp_blocked");
      return;
    }
    fx.warp(player.dimension, from, warpTo);
  }

  spendCe(st, MOVES[move].ce);
  startCooldown(player, st, move);
  if (warpTo) return;
  if (move === "blue") castBlue(player);
  else if (move === "red") castRed(player, st);
  else castPurple(player, st);
}

// ---------------------------------------------------------------- Blue

/** @param {Player} player */
function castBlue(player) {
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
  startEffect("blue", player, (now) => {
    const ratio = Math.min(1, (now - startedAt) / duration);
    if (ratio >= 1) {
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
  });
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
  const error = sub(wanted, target.getVelocity());
  target.applyImpulse({ x: error.x * BLUE_STEER, y: error.y * BLUE_STEER, z: error.z * BLUE_STEER });
}

/** One bad target must not end the technique for the rest. @param {() => void} action */
function safely(action) {
  try {
    action();
  } catch {
    // The target died or unloaded between the query and now.
  }
}

// ---------------------------------------------------------------- warp

const PASSABLE = /(^minecraft:(short_grass|tall_grass|fern|large_fern|deadbush|snow_layer|vine|glow_lichen|water|flowing_water|torch|.*_torch|.*_carpet|.*_tulip|dandelion|poppy|cornflower|allium|oxeye_daisy|azure_bluet|blue_orchid|lily_of_the_valley|seagrass|kelp))$/;
const BAD_FLOOR = /lava|fire|magma|cactus|sweet_berry|wither_rose|powder_snow|portal|gateway/;

/** @param {Dimension} dim @param {Vector3} location */
function isOpen(dim, location) {
  const block = dim.getBlock(location);
  return block !== undefined && (block.isAir || PASSABLE.test(block.typeId));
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
        if (isSafeSpot(dim, head, feet)) return feet;
      } catch {
        // Unloaded chunk or outside the world height: not a safe spot.
      }
    }
  }
  return null;
}

/** @param {Dimension} dim @param {Vector3} eye @param {Vector3} feet */
function isSafeSpot(dim, eye, feet) {
  const top = { x: feet.x, y: feet.y + 1, z: feet.z };
  if (!isOpen(dim, feet) || !isOpen(dim, top)) return false;

  // Never through a wall: the new head position must be visible from here.
  const path = sub({ x: feet.x, y: feet.y + 1.5, z: feet.z }, eye);
  const far = length(path);
  if (far < 1) return false;
  const way = { x: path.x / far, y: path.y / far, z: path.z / far };
  if (clearDistance(dim, eye, way, far) < far - 0.05) return false;

  for (let drop = 1; drop <= WARP_MAX_DROP + 1; drop++) {
    const below = dim.getBlock({ x: feet.x, y: feet.y - drop, z: feet.z });
    if (!below || BAD_FLOOR.test(below.typeId)) return false;
    if (below.typeId.endsWith("water")) return true;
    if (!below.isAir && !PASSABLE.test(below.typeId)) return true;
  }
  return false;
}

// ---------------------------------------------------------------- Red

/** @param {Player} player @param {PlayerState} st */
function castRed(player, st) {
  const { range, windup } = MOVES.red;
  const dim = player.dimension;
  const startedAt = system.currentTick;
  const cast = { key: "red", startedAt, until: startedAt + windup };
  const stop = () => {
    if (st.casting === cast) st.casting = null;
  };
  st.casting = cast;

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
    if (hitAt === Infinity && left > 0) {
      position = add(position, dir, travel);
      return false;
    }
    redBlast(player, dim, add(position, dir, Math.min(hitAt, travel)), dir);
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
function castPurple(player, st) {
  const { charge } = MOVES.purple;
  const dim = player.dimension;
  const startedAt = system.currentTick;
  const cast = { key: "purple", startedAt, until: startedAt + charge };
  const stop = () => {
    if (st.casting === cast) st.casting = null;
  };
  let merged = false;
  st.casting = cast;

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

/** Pierces every target, stops at solid blocks and never breaks them. @param {Player} player @param {Dimension} dim */
function purpleBeam(player, dim) {
  const { range, width, damage } = MOVES.purple;
  const from = player.getHeadLocation();
  const dir = player.getViewDirection();
  const reach = clearDistance(dim, from, dir, range);
  fx.purpleBeam(dim, from, dir, reach);
  // A single sweep over a list of distinct entities, so nobody is hit twice.
  for (const target of targetsNear(player, add(from, dir, reach / 2), reach / 2 + width + 1)) {
    safely(() => {
      if (nearestOnRay(from, dir, reach, bodyCentre(target)).off <= width) techniqueDamage(player, target, damage);
    });
  }
}

// ---------------------------------------------------------------- Infinity

/** Even Infinity does not stop these. @type {ReadonlySet<string>} */
const UNBLOCKABLE = new Set([
  EntityDamageCause.void,
  EntityDamageCause.selfDestruct,
  EntityDamageCause.starve,
  EntityDamageCause.suffocation,
  EntityDamageCause.override,
]);
const HUM_TICKS = 40;
const PUSH_TICKS = 4;
const BLOCK_FX_TICKS = 6;

/** Last blocked-hit effect per player. @type {Map<string, number>} */
const blockFxAt = new Map();

/** @param {Player} player @param {PlayerState} st */
function toggleInfinity(player, st) {
  if (st.infinity) {
    endInfinity(player, st);
    startCooldown(player, st, "infinity");
    toast(player, "jjk.toast.infinity_off", undefined, "info");
    return;
  }
  if (!st.freeCe && st.ce < MOVES.infinity.cePerSecond) {
    deny(player, "infinity", "jjk.toast.no_ce");
    return;
  }
  st.infinity = true;
  startCooldown(player, st, "infinity");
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
      stopProjectiles(player);
      if (elapsed % PUSH_TICKS < LOOP.fast) pushAway(player);
      if (elapsed % HUM_TICKS < LOOP.fast) fx.infinityHum(player);
      return false;
    },
    () => endInfinity(player, st),
  );
}

/** @param {Player} player @param {PlayerState} st */
function endInfinity(player, st) {
  if (!st.infinity) return;
  st.infinity = false;
  if (player.isValid) fx.infinityOff(player);
}

/** @param {Player} player */
function stopProjectiles(player) {
  const centre = bodyCentre(player);
  const near = player.dimension.getEntities({
    location: centre,
    maxDistance: MOVES.infinity.projectileRadius,
    excludeTypes: ["minecraft:player", "minecraft:item", "minecraft:xp_orb"],
  });
  for (const entity of near) {
    safely(() => {
      const projectile = entity.getComponent("minecraft:projectile");
      if (!projectile || projectile.owner?.id === player.id) return;
      const velocity = entity.getVelocity();
      const from = entity.location;
      // Leave arrows stuck in the ground, and shots already flying away, alone.
      if (length(velocity) < 0.05 || dot(velocity, sub(centre, from)) <= 0) return;
      // A thrown trident is somebody's item: drop it instead of deleting it.
      if (entity.typeId === "minecraft:thrown_trident") entity.clearVelocity();
      else entity.remove();
      showBlock(player, from);
    });
  }
}

/** @param {Player} player */
function pushAway(player) {
  const { pushRadius, push: force } = MOVES.infinity;
  const centre = player.location;
  for (const target of targetsNear(player, centre, pushRadius)) {
    safely(() => {
      // Enemies only: villagers and animals can still come close.
      const hostile = target.getComponent("minecraft:type_family")?.hasTypeFamily("monster");
      if (!hostile && target.typeId !== "minecraft:player") return;
      const x = target.location.x - centre.x;
      const z = target.location.z - centre.z;
      const flat = Math.hypot(x, z);
      const strength = force * Math.max(0.35, 1 - flat / pushRadius);
      // Standing exactly inside the player: any direction will do.
      const out = flat > 0.01 ? { x: x / flat, z: z / flat } : { x: 1, z: 0 };
      push(target, { x: out.x * strength, z: out.z * strength }, 0);
    });
  }
}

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
  const source = damageSource.damagingProjectile ?? damageSource.damagingEntity;
  if (source?.isValid) {
    const from = source.location;
    system.run(() => {
      if (player.isValid) showBlock(player, from);
    });
  }
  return true;
}

// ---------------------------------------------------------------- dash

/** Flat direction the player is steering, or facing when standing still. @param {Player} player */
function dashDirection(player) {
  const yaw = (player.getRotation().y * Math.PI) / 180;
  const move = player.inputInfo.getMovementVector();
  const still = Math.hypot(move.x, move.y) < 0.1;
  const side = still ? 0 : move.x;
  const ahead = still ? 1 : move.y;
  // Yaw 0 faces +z, and +x is then to the left.
  const x = side * Math.cos(yaw) - ahead * Math.sin(yaw);
  const z = side * Math.sin(yaw) + ahead * Math.cos(yaw);
  const size = Math.hypot(x, z);
  return { x: x / size, y: 0, z: z / size };
}

/** @param {Player} player */
function dash(player) {
  if (!player.isSneaking || !isAlive(player)) return;
  if (player.isFlying || player.isGliding || player.isClimbing || player.isInWater) return;
  const mode = player.getGameMode();
  if (mode === GameMode.Spectator || player.getComponent("minecraft:riding")) return;
  const st = getState(player);
  const now = system.currentTick;
  // Jumping while sneaking is ordinary play, so waiting on the cooldown stays silent.
  if (st.casting?.key === "purple" || now < (st.cooldowns.dash ?? 0)) return;
  st.freeCe = mode === GameMode.Creative;
  if (!spendCe(st, DASH.ce)) {
    deny(player, "dash", "jjk.toast.no_ce");
    return;
  }
  st.cooldowns.dash = now + DASH.cooldown;
  const dir = dashDirection(player);
  player.applyKnockback({ x: dir.x * DASH.force, z: dir.z * DASH.force }, DASH.lift);
  fx.dash(player, dir);
}

// ---------------------------------------------------------------- kit

/** Players whose inventory was full; retried until there is room. @type {Map<string, Player>} */
const waitingForKit = new Map();

/** Makes sure each unlocked item exists exactly once. @param {Player} player */
export function giveKit(player) {
  const container = player.getComponent("minecraft:inventory")?.container;
  if (!container) return;
  const st = getState(player);
  const missing = new Set(MOVE_ORDER.filter((key) => hasMove(st, key)).map((key) => MOVES[/** @type {MoveKey} */ (key)].item));
  missing.add(HANDBOOK_ITEM);
  const ours = new Set([HANDBOOK_ITEM, ...Object.values(MOVES).map((move) => move.item)]);

  // Items can also be mid-drag or in the off hand.
  const held = [
    player.getComponent("minecraft:cursor_inventory")?.item?.typeId,
    player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Offhand)?.typeId,
  ];
  const seen = new Set(held.filter((id) => id !== undefined && ours.has(id)));

  for (let i = 0; i < container.size; i++) {
    const item = container.getItem(i);
    if (!item || !ours.has(item.typeId)) continue;
    if (seen.has(item.typeId)) {
      container.setItem(i, undefined);
      continue;
    }
    seen.add(item.typeId);
    if (!item.keepOnDeath || item.lockMode !== ItemLockMode.inventory) container.setItem(i, kitItem(item.typeId));
  }

  for (const typeId of missing) {
    if (seen.has(typeId)) continue;
    const slot = container.firstEmptySlot();
    if (slot === undefined) {
      if (!waitingForKit.has(player.id)) toast(player, "jjk.toast.inventory_full", undefined, "bad");
      waitingForKit.set(player.id, player);
      return;
    }
    container.setItem(slot, kitItem(typeId));
  }
  waitingForKit.delete(player.id);
}

/** @param {string} typeId */
function kitItem(typeId) {
  const item = new ItemStack(typeId, 1);
  item.keepOnDeath = true;
  item.lockMode = ItemLockMode.inventory;
  return item;
}

function retryKits() {
  for (const [id, player] of waitingForKit) {
    try {
      if (!player.isValid) waitingForKit.delete(id);
      else if (isAlive(player) && player.getComponent("minecraft:inventory")?.container.emptySlotsCount) giveKit(player);
    } catch (error) {
      waitingForKit.delete(id);
      console.warn(`[JJK] kit: ${error}`);
    }
  }
}

// ---------------------------------------------------------------- setup

export function registerAbilities() {
  world.afterEvents.playerButtonInput.subscribe(
    ({ player }) => {
      try {
        dash(player);
      } catch (error) {
        console.warn(`[JJK] dash: ${error}`);
      }
    },
    { buttons: [InputButton.Jump], state: ButtonState.Pressed },
  );
  world.afterEvents.playerLeave.subscribe(({ playerId }) => {
    cancelEffects(playerId);
    denials.delete(playerId);
    blockFxAt.delete(playerId);
    waitingForKit.delete(playerId);
  });
  system.runInterval(retryKits, KIT_RETRY_TICKS);
}

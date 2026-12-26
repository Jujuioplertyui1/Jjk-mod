/**
 * Cursed tools: what the stronger curses leave behind. No technique needed, and they never break.
 * A blow is the game's own, with the damage from items/tool_*.json, so it keeps the rhythm of the Black Flash. Everything else, wounds as well, goes
 * through `techniqueDamage`: grade, PvP and XP count, and it is never a blow. The looks are in tools_fx.js, the numbers in config.js.
 */
import { EntityDamageCause, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { beginCast, endCast, startEffect } from "./abilities.js";
import { bleed, facing, flinch, isAlive, isDoing, isHidden, mindOf, rest } from "./brain.js";
import { gripOn, isValidTarget, push, targetsNear, techniqueDamage } from "./combat.js";
import { CURSES, TOOL_LEFT, TOOLS } from "./config.js";
import { denied } from "./fx.js";
import { floorUnder } from "./fx_kit.js";
import { add, aimedAt, canSee, clearDistance, dot, hasGround, length, sub, unit } from "./space.js";
import { getState } from "./state.js";
import * as fx from "./tools_fx.js";
import { toast } from "./ui.js";

/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").EntityHurtAfterEvent} EntityHurtAfterEvent */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("./state.js").PlayerState} PlayerState */
/** @typedef {keyof typeof TOOLS} ToolKey */

/** @type {Map<string, ToolKey>} */
const KEY_BY_ITEM = new Map(Object.entries(TOOLS).map(([key, { item }]) => [item, /** @type {ToolKey} */ (key)]));

const ROOM = 3; // the widest body is half as wide as this: entities are found by their middle, but hit at their skin
const HELD = 12; // ticks: a button held down tries again sooner than this
const EVERY = 2; // ticks between two looks at the locks
const CARRY = 1.9; // blocks that a push of one block per tick carries until the next one. On the ground it is less
const SKIN = 0.35; // from the middle of a player to whatever he runs against
const LEAST = 0.15; // blocks: not worth another step

/** The last try of every player, by id. @type {Map<string, number>} */
const tries = new Map();
/** What is locked, by id. @type {Map<string, { entity: Entity, until: number, shown: number }>} */
const locks = new Map();
/** @type {number | undefined} */
let lockLoop;

/** The body in half sizes. @param {Entity} entity */
function bodyOf(entity) {
  const { center, extent } = entity.getAABB();
  return { center, wide: Math.max(extent.x, extent.z), tall: extent.y };
}

// ---------------------------------------------------------------- Rusted Shears

/** The nearest bit of a body counts, not its middle. @param {Player} player @param {Entity} target */
function betweenBlades(player, target) {
  const { range, angle } = TOOLS.shears;
  const eye = player.getHeadLocation();
  const way = player.getViewDirection();
  const { center, wide, tall } = bodyOf(target);
  /** @param {number} v @param {number} middle @param {number} half */
  const within = (v, middle, half) => Math.min(middle + half, Math.max(middle - half, v));
  const near = { x: within(eye.x, center.x, wide), y: within(eye.y, center.y, tall), z: within(eye.z, center.z, wide) };
  const far = length(sub(near, eye));
  if (far > range) return false;
  const least = Math.cos((angle * Math.PI) / 180);
  if (far > LEAST && ![near, center].some((spot) => dot(unit(sub(spot, eye)), way) >= least)) return false;
  return canSee(player.dimension, eye, center) || canSee(player.dimension, eye, near);
}

/** It closes for good when either of the two is gone. @param {Player} player @param {Entity} victim */
function wound(player, victim) {
  const { damage, times, every } = TOOLS.shears.wound;
  let open = true;
  bleed(victim, { times, every }, () => {
    open &&= isAlive(player) && player.dimension.id === victim.dimension.id;
    if (!open) return;
    const { center, wide } = bodyOf(victim);
    if (techniqueDamage(player, victim, damage)) fx.drip(victim.dimension, center, wide);
  });
}

/** Everything in front. With nobody there they snip all the same. @param {Player} player */
function snip(player) {
  const { delay, range, damage } = TOOLS.shears;
  const meet = system.currentTick + delay;
  fx.snip(player);
  startEffect("tool_shears", player, (now) => {
    if (now < meet) return false;
    for (const target of targetsNear(player, player.location, range + ROOM)) {
      if (!betweenBlades(player, target)) continue;
      const { center, wide } = bodyOf(target);
      if (!techniqueDamage(player, target, damage)) continue;
      fx.nick(player.dimension, center, wide);
      if (isAlive(target)) wound(player, target);
    }
    return true;
  });
  return undefined;
}

// ---------------------------------------------------------------- Spare Key

/** @param {Entity} entity */
function isBoss(entity) {
  if (Object.hasOwn(CURSES, entity.typeId) && CURSES[/** @type {keyof typeof CURSES} */ (entity.typeId)].gradeId === "special") return true;
  return (entity.getComponent("minecraft:health")?.effectiveMax ?? 0) >= TOOLS.spare_key.bossHealth;
}

/** Takes away the speed a body gives itself. What a blow gives it stays, and so does the way down. @param {Entity} entity @param {boolean} [all] */
function stop(entity, all = false) {
  const v = entity.getVelocity();
  if (!all && length(v) >= TOOLS.spare_key.stir) return;
  entity.clearVelocity();
  if (!all && v.y < -0.08) entity.applyImpulse({ x: 0, y: v.y, z: 0 });
}

function tickLocks() {
  const now = system.currentTick;
  const { show } = TOOLS.spare_key;
  for (const [id, lock] of locks) {
    const { entity, until, shown } = lock;
    try {
      if (!isAlive(entity)) {
        locks.delete(id);
        continue;
      }
      const { center, wide, tall } = bodyOf(entity);
      if (now >= until) {
        locks.delete(id);
        fx.unlock(entity.dimension, center, wide, tall);
        continue;
      }
      stop(entity);
      if (now < shown) continue;
      lock.shown = now + show;
      fx.held(entity.dimension, center, wide, tall, Math.min(show, until - now));
    } catch {
      locks.delete(id); // gone in the middle of it
    }
  }
  if (locks.size > 0 || lockLoop === undefined) return;
  system.clearRun(lockLoop);
  lockLoop = undefined;
}

/** One curse or monster near the crosshair stops whatever it does, and stays where it is. Never a player. @param {Player} player */
function lock(player) {
  const { range, aim, ticks, bossTicks, slowness, show } = TOOLS.spare_key;
  const near = player.dimension
    .getEntities({ location: player.location, maxDistance: range + ROOM, families: ["monster"], excludeFamilies: ["inanimate", "curse_part"] })
    .filter((entity) => !(entity instanceof Player) && isValidTarget(player, entity) && !isHidden(entity));
  const target = aimedAt(player, near, range, aim);
  if (!target) return "jjk.toast.no_target";

  const now = system.currentTick;
  const span = isBoss(target) ? bossTicks : ticks;
  const mind = mindOf(target);
  if (mind) {
    if (isDoing(mind)) flinch(target, player.location);
    rest(mind, span);
  }
  target.addEffect("slowness", span, { amplifier: slowness, showParticles: false });
  stop(target, true);
  const { center, wide, tall } = bodyOf(target);
  fx.shut(player, center, wide, tall, Math.min(span, show));
  locks.set(target.id, { entity: target, until: Math.max(now + span, locks.get(target.id)?.until ?? 0), shown: now + show });
  lockLoop ??= system.runInterval(tickLocks, EVERY);
  return undefined;
}

// ---------------------------------------------------------------- Broken Tusk

/** How far the way is free: up to a wall, and up to where the floor ends. @param {Dimension} dim @param {Vector3} feet @param {Vector3} way */
function roomAhead(dim, feet, way) {
  const { speed, drop } = TOOLS.tusk;
  const far = speed * CARRY + SKIN;
  const wall = Math.min(...[0.6, 1.4].map((y) => clearDistance(dim, { x: feet.x, y: feet.y + y, z: feet.z }, way, far))) - SKIN;
  let floor = far;
  for (let d = 0.5; d <= far; d += 0.5) {
    // from the height of the chest, so that a slab or a stair on the way up is floor as well
    if (floorUnder(dim, add({ x: feet.x, y: feet.y + 1, z: feet.z }, way, d), drop + 1)) continue;
    floor = d - 0.5;
    break;
  }
  return { wall, floor };
}

/** Throws aside what stands in the way, everybody once. True when one of them would not move. @param {Player} player @param {Vector3} here @param {Vector3} way @param {Set<string>} struck */
function throwAside(player, here, way, struck) {
  const { reach, width, damage, push: force, onward, lift, heavy } = TOOLS.tusk;
  const side = { x: -way.z, y: 0, z: way.x };
  const chest = { x: here.x, y: here.y + 1, z: here.z };
  let stuck = false;
  for (const target of targetsNear(player, here, reach + ROOM)) {
    if (struck.has(target.id)) continue;
    const { center, wide, tall } = bodyOf(target);
    const to = sub(center, here);
    const along = dot(to, way);
    const off = dot(to, side);
    if (along < 0 || along - wide > reach || Math.abs(off) - wide > width || to.y + tall < 0 || to.y - tall > 1.8) continue;
    if (!canSee(player.dimension, chest, center)) continue;
    struck.add(target.id);
    if (!techniqueDamage(player, target, damage)) continue;
    fx.crash(player.dimension, { x: center.x, y: Math.min(center.y, here.y + 1.4), z: center.z }, way, wide + 0.3);
    const away = off === 0 ? (struck.size % 2) * 2 - 1 : Math.sign(off);
    push(target, { x: (side.x * away + way.x * onward) * force, z: (side.z * away + way.z * onward) * force }, lift);
    stuck ||= gripOn(target) <= heavy;
  }
  return stuck;
}

/** Shoulder down and forward, along the ground. Only speed is given: looking and walking stay with the player. @param {Player} player @param {PlayerState} st */
function charge(player, st) {
  if (!player.isOnGround || player.isInWater || player.getComponent("minecraft:riding")) return "jjk.toast.need_ground";
  const { range, speed, maxTicks } = TOOLS.tusk;
  const dim = player.dimension;
  const way = facing(player);
  const until = system.currentTick + maxTicks;
  const cast = beginCast(st, "tool_tusk", maxTicks);
  /** @type {Set<string>} */
  const struck = new Set();
  let here = player.location;
  let gone = 0;

  /** @param {number} now */
  const step = (now) => {
    const from = here;
    here = player.location;
    gone += Math.hypot(here.x - from.x, here.z - from.z);
    const stuck = throwAside(player, here, way, struck);
    const { wall, floor } = roomAhead(dim, here, way);
    const left = Math.min(range - gone, wall, floor);
    if (stuck || left < LEAST || now >= until || player.isInWater) {
      if (!stuck && wall < LEAST) fx.crash(dim, { x: here.x + way.x * 0.5, y: here.y + 1.1, z: here.z + way.z * 0.5 }, way);
      player.applyKnockback({ x: 0, z: 0 }, 0);
      endCast(st, cast);
      return true;
    }
    const pace = Math.min(speed, left / CARRY);
    player.applyKnockback({ x: way.x * pace, z: way.z * pace }, 0);
    fx.run(dim, here, way);
    return false;
  };

  fx.ram(dim, here, way);
  if (!step(system.currentTick)) startEffect("tool_tusk", player, step, () => endCast(st, cast));
  return undefined;
}

// ---------------------------------------------------------------- in the hand

/** What Use does. A text comes back when it cannot be done now. @type {Record<ToolKey, (player: Player, st: PlayerState) => string | undefined>} */
const USES = { shears: snip, spare_key: lock, tusk: charge };

/** A refusal. Quiet while the button is held down. @param {Player} player @param {string} text @param {string[]} [args] */
function deny(player, text, args) {
  const now = system.currentTick;
  const again = now - (tries.get(player.id) ?? -Infinity) <= HELD;
  tries.set(player.id, now);
  if (again) return;
  toast(player, text, args, "bad");
  denied(player);
}

/** @param {Player} player @param {ToolKey} key */
function use(player, key) {
  if (!isAlive(player) || player.getGameMode() === GameMode.Spectator) return;
  const { item, cooldown } = TOOLS[key];
  const st = getState(player);
  const now = system.currentTick;
  const wait = (st.cooldowns[item] ?? 0) - now;
  if (wait > 0) {
    deny(player, "jjk.toast.cooldown", [String(Math.ceil(wait / 20))]);
    return;
  }
  if (st.casting) {
    deny(player, "jjk.toast.busy");
    return;
  }
  const refusal = USES[key](player, st);
  if (refusal) {
    deny(player, refusal);
    return;
  }
  tries.set(player.id, now);
  st.cooldowns[item] = now + cooldown;
  player.startItemCooldown(item, cooldown); // the grey sweep over the slot, and the clock of the held model
  giveLore(player);
}

/** A tool out of a menu or a command has no line under its name yet. @param {Player} player */
function giveLore(player) {
  const hands = player.getComponent("minecraft:equippable");
  const stack = hands?.getEquipment(EquipmentSlot.Mainhand);
  const key = stack && KEY_BY_ITEM.get(stack.typeId);
  if (!hands || !stack || !key || stack.getRawLore().length > 0) return;
  stack.setLore([{ translate: TOOLS[key].lore }]);
  hands.setEquipment(EquipmentSlot.Mainhand, stack);
}

/** A blow with a tool in the hand has landed. @param {EntityHurtAfterEvent} event */
function onBlow({ hurtEntity: victim, damage, damageSource: { cause, damagingEntity: player, damagingProjectile } }) {
  if (cause !== EntityDamageCause.entityAttack || damagingProjectile || damage <= 0 || !(player instanceof Player) || !player.isValid || !victim.isValid) return;
  const held = player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
  const key = held && KEY_BY_ITEM.get(held.typeId);
  if (key !== "shears" && key !== "tusk") return;
  const { center, wide } = bodyOf(victim);
  if (key === "tusk") {
    fx.thud(victim.dimension, center, wide);
    return;
  }
  fx.nick(victim.dimension, center, wide);
  if (isAlive(victim)) wound(player, victim);
}

// ---------------------------------------------------------------- what a curse leaves

/** Where somebody is, if that place is there at all. @param {Entity} body */
function placeOf(body) {
  try {
    const { x, y, z } = body.location;
    const place = { dim: body.dimension, loc: { x, y: y + 1.2, z } };
    return hasGround(place.dim, place.loc) ? place : undefined;
  } catch {
    return undefined;
  }
}

/** As long as it lies there it catches the light now and then. @param {Entity} lying @param {Player} player */
function remind(lying, player) {
  let seen = 0;
  const run = system.runInterval(() => {
    if (!lying.isValid || seen >= TOOL_LEFT.glints) {
      system.clearRun(run);
      return;
    }
    seen++;
    fx.glint(lying.dimension, lying.location);
    if (seen === TOOL_LEFT.tell && player.isValid) toast(player, "jjk.toast.tool_left", undefined, "info");
  }, TOOL_LEFT.every);
}

/**
 * A curse leaves its tool to whoever exorcised it: always the first time, after that now and then. For `spoils` in brain.js.
 * It falls where the curse was. Where nothing can lie, over the void or in a place that is not loaded, the player gets it.
 * @param {Entity} curse @param {Player} player @param {ToolKey} key @param {boolean} first
 */
export function leaveTool(curse, player, key, first) {
  const { item, again, lore } = TOOLS[key];
  if (!first && Math.random() >= again) return;
  const stack = new ItemStack(item);
  stack.setLore([{ translate: lore }]);
  for (const body of [curse, player]) {
    const place = placeOf(body);
    if (!place) continue;
    try {
      const lying = place.dim.spawnItem(stack, place.loc);
      lying.clearVelocity();
      fx.left(place.dim, place.loc);
      remind(lying, player);
      return;
    } catch {
      // unloaded after all: try the next place
    }
  }
  if (player.isValid) player.getComponent("minecraft:inventory")?.container?.addItem(stack);
}

export function registerTools() {
  system.beforeEvents.startup.subscribe(({ itemComponentRegistry }) => {
    itemComponentRegistry.registerCustomComponent("jjk:tool", {
      onUse({ itemStack, source }) {
        const key = itemStack && KEY_BY_ITEM.get(itemStack.typeId);
        if (key) system.run(() => source.isValid && use(source, key));
      },
    });
  });
  world.afterEvents.entityHurt.subscribe(onBlow);
  // Whatever a locked one still had under way does nothing.
  world.beforeEvents.entityHurt.subscribe((event) => {
    const by = event.damageSource.damagingEntity;
    if (by && locks.has(by.id)) event.cancel = true;
  });
  world.afterEvents.playerLeave.subscribe(({ playerId }) => tries.delete(playerId));
}

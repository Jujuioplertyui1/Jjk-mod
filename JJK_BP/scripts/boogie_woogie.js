/**
 * Boogie Woogie: a clap, and two things have changed places. No damage of its own;
 * it wins by putting everybody where they did not expect to be.
 */
import { GameMode, Player, system, world } from "@minecraft/server";
import { MOVES } from "./config.js";
import * as fx from "./fx.js";
import { add, aimedAt, bodyCentre, hasGround, length, roomFor, safely, sub, times } from "./space.js";
import { startCooldown } from "./abilities.js";
import { getState } from "./state.js";

/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */

const PEBBLE = "jjk:pebble";
const STAGGER_TICKS = 24; // a swapped enemy needs a moment to find you again
const NO_ROOM = "jjk.toast.swap_blocked";

/** The pebble each player has in play. @type {Map<string, { entity: Entity }>} */
const pebbles = new Map();

/** The next tap swaps instead of throwing. @param {string} playerId */
export function pebbleOut(playerId) {
  return pebbles.get(playerId)?.entity.isValid === true;
}

/** Anything alive can be swapped, friend or foe, except what cannot be moved. @param {Player} player @param {number} range @returns {Entity[]} */
function swappable(player, range) {
  return player.dimension
    .getEntities({
      location: player.getHeadLocation(),
      maxDistance: range + 2,
      excludeFamilies: ["inanimate", "curse_part"],
      excludeTypes: ["minecraft:item", "minecraft:xp_orb", "minecraft:npc", "minecraft:ender_dragon"],
    })
    .filter((entity) => {
      if (entity.id === player.id || entity.getComponent("minecraft:riding")) return false;
      if (entity instanceof Player && entity.getGameMode() === GameMode.Spectator) return false;
      return (entity.getComponent("minecraft:health")?.currentValue ?? 0) > 0;
    });
}

/** @param {Entity} entity */
const isHostile = (entity) => entity.getComponent("minecraft:type_family")?.hasTypeFamily("monster") === true;

/** @param {Entity} entity @param {number} ticks */
function stagger(entity, ticks) {
  if (isHostile(entity)) entity.addEffect("minecraft:slowness", ticks, { amplifier: 5, showParticles: false });
}

/**
 * Where this one would end up. The game refuses to put a mob into a wall, but not a player, so players are checked here.
 * @param {Entity} entity @param {Vector3} to @returns {Vector3 | undefined}
 */
function landing(entity, to) {
  if (!(entity instanceof Player)) return to;
  const spot = roomFor(entity.dimension, to);
  return spot && hasGround(entity.dimension, spot) ? spot : undefined;
}

/** Both or neither. @param {Entity} a @param {Entity} b @param {{ a?: Vector3, b?: Vector3 }} [facing] */
function trade(a, b, facing = {}) {
  const from = a.location;
  const to = b.location;
  const forA = landing(a, to);
  const forB = landing(b, from);
  if (!forA || !forB) return false;
  /** @param {Vector3} [facingLocation] */
  const options = (facingLocation) => ({ checkForBlocks: true, ...(facingLocation && { facingLocation }) });
  const goA = () => a.tryTeleport(forA, options(facing.a));
  const goB = () => b.tryTeleport(forB, options(facing.b));
  // Only mobs can still be refused, so a mob goes first: then there is nothing to undo.
  const [first, second] = a instanceof Player ? [goB, goA] : [goA, goB];
  if (!first()) return false;
  if (!second()) {
    a.teleport(from);
    b.teleport(to);
    return false;
  }
  fx.swap(a.dimension, from, to);
  return true;
}

/** @param {Player} player */
export function castClap(player) {
  const { range } = MOVES.clap;
  const target = aimedAt(player, swappable(player, range), range);
  if (!target) return "jjk.toast.no_target";
  // You land where it stood, already facing it. It is still looking at where you were.
  const eyes = bodyCentre(player);
  if (!trade(player, target, { a: eyes })) return NO_ROOM;
  fx.clap(player);
  safely(() => stagger(target, STAGGER_TICKS));
  return undefined;
}

/** The same clap, but nothing happens. Curses fall for it every time. @param {Player} player */
export function castFakeClap(player) {
  const { radius, flinchTicks } = MOVES.fake_clap;
  fx.clap(player);
  for (const entity of swappable(player, radius)) {
    if (!isHostile(entity)) continue;
    safely(() => {
      stagger(entity, flinchTicks);
      const { x, y } = entity.getRotation();
      entity.setRotation({ x, y: ((y + 360) % 360) - 180 });
      fx.fooled(entity.dimension, entity.getHeadLocation());
    });
  }
  return undefined;
}

/** Whoever you look at trades places with whoever is closest to you. @param {Player} player */
export function castPartnerSwap(player) {
  const { range } = MOVES.partner_swap;
  const all = swappable(player, range);
  const first = aimedAt(player, all, range);
  if (!first) return "jjk.toast.no_target";
  const here = player.location;
  /** @param {Entity} entity */
  const away = (entity) => length(sub(entity.location, here));
  const [second] = all.filter((entity) => entity.id !== first.id && away(entity) <= range).sort((a, b) => away(a) - away(b));
  if (!second) return "jjk.toast.no_partner";
  if (!trade(first, second)) return NO_ROOM;
  fx.clap(player);
  for (const entity of [first, second]) safely(() => stagger(entity, STAGGER_TICKS));
  return undefined;
}

/** First tap throws it, second tap swaps with it, wherever it is by then. @param {Player} player */
export function castPebble(player) {
  const { power, lastsTicks } = MOVES.pebble;
  const known = pebbles.get(player.id);
  if (known?.entity.isValid && known.entity.dimension.id === player.dimension.id) {
    const from = player.location;
    const spot = landing(player, known.entity.location);
    if (!spot || !player.tryTeleport(spot)) return NO_ROOM;
    pebbles.delete(player.id);
    known.entity.remove();
    fx.clap(player);
    fx.swap(player.dimension, from, player.location);
    return { ce: 0 };
  }

  safely(() => known?.entity.isValid && known.entity.remove()); // left behind in another dimension
  const dir = player.getViewDirection();
  const entity = player.dimension.spawnEntity(PEBBLE, add(player.getHeadLocation(), dir, 0.6));
  const projectile = entity.getComponent("minecraft:projectile");
  if (projectile) projectile.owner = player;
  projectile?.shoot(times(dir, power));
  fx.pebbleThrow(player);
  pebbles.set(player.id, { entity });
  system.runTimeout(() => safely(() => {
    if (pebbles.get(player.id)?.entity !== entity) return; // swapped with, or replaced
    pebbles.delete(player.id);
    if (entity.isValid) {
      fx.pebbleGone(entity.dimension, entity.location);
      entity.remove();
    }
    if (player.isValid) startCooldown(player, getState(player), "pebble");
  }), lastsTicks);
  return { cooldown: 6 }; // the next tap is the swap
}

export function registerBoogieWoogie() {
  world.afterEvents.playerLeave.subscribe(({ playerId }) => {
    const known = pebbles.get(playerId);
    pebbles.delete(playerId);
    if (known) safely(() => known.entity.isValid && known.entity.remove());
  });
}

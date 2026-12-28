/**
 * What every technique shares: the list of running effects, the cast button, the dash and the item kit.
 * The moves themselves live in limitless.js, infinity.js, shrine.js, boogie_woogie.js, projection.js and ten_shadows.js.
 *
 * Every running technique is an Effect in one list, driven by one interval that
 * only exists while the list is not empty.
 */
import {
  ButtonState,
  EquipmentSlot,
  GameMode,
  InputButton,
  ItemLockMode,
  ItemStack,
  system,
  world,
} from "@minecraft/server";
import { castClap, castFakeClap, castPartnerSwap, castPebble, pebbleOut } from "./boogie_woogie.js";
import { DASH, GRADES, HANDBOOK_ITEM, LOOP, MAXIMUM, MOVES } from "./config.js";
import { domainOf, expandDomain } from "./domain.js";
import * as fx from "./fx.js";
import { castBlue, castPurple, castRed } from "./limitless.js";
import { castInfinity } from "./infinity.js";
import { closeMaximum, openMaximum, pressMaximum } from "./maximum.js";
import { pictureBy } from "./pictures.js";
import { castFrameRun, castFreezeFrame, castMissingFrame, castTopSpeed } from "./projection.js";
import { castCleave, castDismantle, castFuga, castSpiderweb } from "./shrine.js";
import { getState, hasMove, movesOf, setTechnique, spendCe } from "./state.js";
import { isStill } from "./stillness.js";
import { castShadowCall, castShadowHunt, castShadowMerge, castWheel, endShadows, SEALS, sealsOf } from "./ten_shadows.js";
import { toast } from "./ui.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("./state.js").PlayerState} PlayerState */
/** @typedef {import("./state.js").MoveKey} MoveKey */
/** @typedef {NonNullable<PlayerState["casting"]>} Casting */
/**
 * @typedef {object} Effect
 * @property {string} key
 * @property {Player} player
 * @property {string} playerId
 * @property {string} dimensionId
 * @property {(now: number) => boolean} step returns true when finished
 * @property {() => void} [cancel] runs when the caster dies, leaves or changes dimension
 */
/**
 * What a move hands back: a lang key when it refused (nothing is paid), or how this use differs from the numbers in config.
 * kept: this use has no maximum form, so the gauge stays full.
 * @typedef {string | [string, ...string[]] | { ce?: number, cooldown?: number, kept?: boolean } | undefined} CastResult
 */

const DENY_QUIET_TICKS = 12; // a held Use button must not spam denials
const KIT_RETRY_TICKS = 40;
const KIT_REMIND_TICKS = 200; // while there is no room, say so every ten seconds
const SWITCH_QUIET_TICKS = 100; // no changing technique this soon after a hit
const ROOTED = new Set(["purple", "fuga", "top_speed", "domain"]); // the big charges hold you in place, so no dashing out of them

/** The last argument says whether the player armed MAX for this one. @type {Record<MoveKey, (player: Player, st: PlayerState, maximum: boolean) => CastResult | void>} */
const CASTS = {
  blue: castBlue,
  red: castRed,
  infinity: castInfinity,
  purple: castPurple,
  dismantle: castDismantle,
  cleave: castCleave,
  spiderweb: castSpiderweb,
  fuga: castFuga,
  clap: castClap,
  fake_clap: castFakeClap,
  partner_swap: castPartnerSwap,
  pebble: castPebble,
  frame_run: castFrameRun,
  freeze_frame: castFreezeFrame,
  missing_frame: castMissingFrame,
  top_speed: castTopSpeed,
  shadow_call: castShadowCall,
  shadow_hunt: castShadowHunt,
  shadow_merge: castShadowMerge,
  wheel: castWheel,
};

// ---------------------------------------------------------------- effects

/** @type {Effect[]} */
let effects = [];
/** @type {number | undefined} */
let effectLoop;

/** @param {Player} player */
export function isAlive(player) {
  if (!player.isValid) return false;
  const health = player.getComponent("minecraft:health");
  return !health || health.currentValue > 0;
}

/**
 * Runs `step` every other tick until it returns true.
 * @param {string} key for error messages @param {Player} player @param {(now: number) => boolean} step @param {() => void} [cancel]
 */
export function startEffect(key, player, step, cancel) {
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

/** @param {Player} player @param {string} key @param {string | [string, ...string[]]} reason a lang key, or one with its values */
function refuse(player, key, reason) {
  if (typeof reason === "string") deny(player, key, reason);
  else deny(player, key, reason[0], reason.slice(1));
}

/** Blocks other moves for a while: a wind-up or a channel. @param {PlayerState} st @param {string} key @param {number} ticks @returns {Casting} */
export function beginCast(st, key, ticks) {
  const startedAt = system.currentTick;
  st.casting = { key, startedAt, until: startedAt + ticks };
  return st.casting;
}

/** @param {PlayerState} st @param {Casting} cast */
export function endCast(st, cast) {
  if (st.casting === cast) st.casting = null;
}

/** @param {Player} player @param {PlayerState} st @param {MoveKey} key @param {number} [ticks] */
export function startCooldown(player, st, key, ticks = MOVES[key].cooldown) {
  const now = system.currentTick;
  st.cooldowns[key] = now + ticks;
  denials.set(player.id, { key, at: now }); // the same held press is not a new attempt
  system.run(() => {
    if (player.isValid) player.startItemCooldown(MOVES[key].item, ticks);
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
    if (movesOf(st).includes(move)) deny(player, move, "jjk.toast.locked", [GRADES[MOVES[move].gradeIndex].id]);
    else deny(player, move, "jjk.toast.other_technique");
    return;
  }
  if (isStill(player.id)) {
    deny(player, move, "jjk.toast.frozen");
    return;
  }
  if (system.currentTick < st.burnoutUntil) {
    deny(player, move, "jjk.toast.burnout_left", [String(Math.ceil((st.burnoutUntil - system.currentTick) / 20))]);
    return;
  }
  const wait = (st.cooldowns[move] ?? 0) - system.currentTick;
  if (wait > 0) {
    deny(player, move, "jjk.toast.cooldown", [String(Math.ceil(wait / 20))]);
    return;
  }
  // Infinity can go up in the middle of anything: it is a reflex, not a pose.
  if (st.casting && move !== "infinity") {
    deny(player, move, "jjk.toast.busy");
    return;
  }
  const kick = move === "freeze_frame" && pictureBy(player.id) !== undefined;
  const price = kick || (move === "pebble" && pebbleOut(player.id)) ? 0 : MOVES[move].ce; // the touch has paid for the kick, the throw for the swap
  if (!st.freeCe && st.ce < price) {
    deny(player, move, "jjk.toast.no_ce");
    return;
  }

  const maximum = !kick && openMaximum(st, move);
  const result = CASTS[move](player, st, maximum);
  if (typeof result === "string" || Array.isArray(result)) {
    if (maximum) closeMaximum(st, false);
    refuse(player, move, result);
    return;
  }
  if (maximum) closeMaximum(st, !result?.kept);
  spendCe(st, result?.ce ?? MOVES[move].ce);
  startCooldown(player, st, move, result?.cooldown);
}

/** The MAX item, from the hand or from its button. @param {Player} player */
export function useMaximum(player) {
  if (!isAlive(player) || player.getGameMode() === GameMode.Spectator) return;
  const st = getState(player);
  st.freeCe = player.getGameMode() === GameMode.Creative;
  const now = system.currentTick;
  if (now < (st.cooldowns.maximum ?? 0)) return; // a held press is one press
  st.cooldowns.maximum = now + MAXIMUM.cooldown;
  const refused = player.isSneaking && domainOf(st) ? expandDomain(player, st) : pressMaximum(player);
  if (refused) refuse(player, "maximum", refused);
}

/**
 * Changes the technique and swaps the items. Refused in the middle of a fight.
 * @param {Player} player @param {import("./state.js").TechniqueKey} technique
 */
export function changeTechnique(player, technique) {
  const st = getState(player);
  if (st.technique === technique) return;
  if (st.casting || system.currentTick - st.lastHitTick < SWITCH_QUIET_TICKS) {
    toast(player, "jjk.toast.technique_busy", undefined, "bad");
    return;
  }
  cancelEffects(player.id);
  endShadows(player.id);
  st.armed = false;
  st.speed = 0;
  setTechnique(player, technique);
  giveKit(player);
  toast(player, "jjk.toast.technique", [technique], "epic");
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
  if (player.isFlying || player.isGliding || player.isClimbing || player.isInWater || isStill(player.id)) return;
  const mode = player.getGameMode();
  if (mode === GameMode.Spectator || player.getComponent("minecraft:riding")) return;
  const st = getState(player);
  const now = system.currentTick;
  // Jumping while sneaking is ordinary play, so waiting on the cooldown stays silent.
  if (ROOTED.has(st.casting?.key ?? "") || now < (st.cooldowns.dash ?? 0)) return;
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

/** Makes sure each unlocked item exists exactly once, and no item of another technique. @param {Player} player */
export function giveKit(player) {
  const container = player.getComponent("minecraft:inventory")?.container;
  if (!container) return;
  const st = getState(player);
  const wanted = new Set(movesOf(st).filter((key) => hasMove(st, key)).map((key) => MOVES[key].item));
  wanted.add(HANDBOOK_ITEM);
  if (st.gradeIndex >= MAXIMUM.gradeIndex) wanted.add(MAXIMUM.item);
  for (const seal of sealsOf(st)) wanted.add(seal);
  const ours = new Set([HANDBOOK_ITEM, MAXIMUM.item, ...SEALS, ...Object.values(MOVES).map((move) => move.item)]);

  // Items can also be mid-drag or in the off hand.
  const held = [
    player.getComponent("minecraft:cursor_inventory")?.item?.typeId,
    player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Offhand)?.typeId,
  ];
  const seen = new Set(held.filter((id) => id !== undefined && ours.has(id)));
  const offhand = player.getComponent("minecraft:equippable");
  if (held[1] !== undefined && ours.has(held[1]) && !wanted.has(held[1])) offhand?.setEquipment(EquipmentSlot.Offhand, undefined);

  for (let i = 0; i < container.size; i++) {
    const item = container.getItem(i);
    if (!item || !ours.has(item.typeId)) continue;
    if (seen.has(item.typeId) || !wanted.has(item.typeId)) {
      container.setItem(i, undefined);
      continue;
    }
    seen.add(item.typeId);
    if (!item.keepOnDeath || item.lockMode !== ItemLockMode.inventory) container.setItem(i, kitItem(item.typeId));
  }

  for (const typeId of wanted) {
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
  if (typeId === HANDBOOK_ITEM) item.setLore([{ translate: "jjk.book.lore" }]); // the way to plain menus can be read without opening it
  return item;
}

function retryKits() {
  for (const [id, player] of waitingForKit) {
    try {
      if (!player.isValid) waitingForKit.delete(id);
      else if (!isAlive(player)) continue;
      else if (player.getComponent("minecraft:inventory")?.container.emptySlotsCount) giveKit(player);
      else if (system.currentTick % KIT_REMIND_TICKS < KIT_RETRY_TICKS) toast(player, "jjk.toast.inventory_full", undefined, "bad");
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
    waitingForKit.delete(playerId);
  });
  system.runInterval(retryKits, KIT_RETRY_TICKS);
}

/**
 * Damage rules, the Black Flash rhythm, and what happens when a curse is exorcised.
 *
 * Event order for one melee hit: entityHurt (before, read-only) -> entityHurt / entityHitEntity (after).
 * The before-event judges a hit against the LAST contact, then the after-event records the new one.
 */
import { EntityDamageCause, EntitySwingSource, GameMode, Player, system, world } from "@minecraft/server";
import { giveKit } from "./abilities.js";
import { farewell, isHidden, leaveSpoils } from "./brain.js";
import { BLACK_FLASH, CURSES, DOMAINS, GRADES, LOOP, MAXIMUM, PVP, SPEED } from "./config.js";
import { scatterCurses } from "./curses.js";
import * as fx from "./fx.js";
import { infinityBlocks } from "./infinity.js";
import { chargeMaximum } from "./maximum.js";
import { breakPicture, crackOf } from "./pictures.js";
import { slipsAway } from "./projection.js";
import { shadeOf } from "./shikigami.js";
import { addXp, getState, inZone, meet, moveBeat, output, recordKill, speedOf, spendCe } from "./state.js";
import { toast } from "./ui.js";

/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {{ target: string, tick: number, dimension: string, loc: Vector3, dir: Vector3 }} PendingFlash */

/** A contact's own arm swing can be reported a tick to either side of it. */
const SWING_SLOP = 1;
const SWINGS_KEPT = 8;
/** A curse that dies this soon after a technique hit still counts for the caster (falls, lava). */
const CREDIT_TICKS = 100;
const CREDITS_KEPT = 64;
const SCATTER_RADIUS = 10;
/** Technique damage: skips the melee path, credits the caster, and Infinity can still stop it. */
const TECHNIQUE_CAUSE = EntityDamageCause.magic;

/** Swings that can only mean "tapping", as opposed to placing blocks or using a move. */
const TAPPING = new Set([EntitySwingSource.Attack, EntitySwingSource.Mine, EntitySwingSource.None]);

/** Recent swing ticks per player. @type {Map<string, number[]>} */
const swings = new Map();
/** Black Flashes judged in the before-event, waiting for proof that the damage landed. @type {Map<string, PendingFlash>} */
const pending = new Map();
/** Last technique hit per curse. @type {Map<string, { playerId: string, tick: number }>} */
const credits = new Map();
/** Players whose zone is running. @type {Map<string, Player>} */
const zone = new Map();

/** @param {string} what @param {() => void} action */
function attempt(what, action) {
  try {
    action();
  } catch (error) {
    console.warn(`[JJK] ${what}: ${error}`);
  }
}

// ---------------------------------------------------------------- damage

/** @param {number} damage */
function pvpCap(damage) {
  return Math.min(damage * PVP.scale, PVP.cap);
}

/** @param {Player} attacker @param {number} now */
function multiplier(attacker, now) {
  const st = getState(attacker);
  const zone = inZone(st, now) ? 1 + BLACK_FLASH.zoneBonus : 1;
  const maximum = now < st.boostUntil ? MAXIMUM.damage : 1;
  const domain = now < st.domainUntil && Object.hasOwn(DOMAINS, st.technique) ? DOMAINS[/** @type {keyof typeof DOMAINS} */ (st.technique)].boost : 1;
  return output(st) * zone * maximum * domain * (1 + SPEED.harder * speedOf(st, now));
}

/**
 * @param {Player} attacker @param {Entity} target @param {number} base damage before grade and zone
 * @returns {boolean} true when the target was really hurt
 */
export function techniqueDamage(attacker, target, base) {
  if (!attacker?.isValid || !isValidTarget(attacker, target)) return false;
  const now = system.currentTick;
  let damage = (base + crackOf(target.id)) * multiplier(attacker, now);
  if (target instanceof Player) damage = pvpCap(damage);
  if (!(damage > 0)) return false;
  // Credited first: the death event may arrive before applyDamage returns.
  if (Object.hasOwn(CURSES, target.typeId)) credit(target.id, attacker.id, now);
  const { dimension } = target;
  const at = middleOf(target);
  const landed = target.applyDamage(damage, { cause: TECHNIQUE_CAUSE, damagingEntity: attacker });
  if (landed) fx.hit(dimension, at);
  return landed;
}

/** @param {Entity} entity @returns {Vector3} */
function middleOf(entity) {
  const { x, y, z } = entity.location;
  return { x, y: (y + entity.getHeadLocation().y) / 2, z };
}

/** @param {string} curseId @param {string} playerId @param {number} tick */
function credit(curseId, playerId, tick) {
  credits.set(curseId, { playerId, tick });
  if (credits.size <= CREDITS_KEPT) return;
  for (const [id, entry] of credits) if (tick - entry.tick > CREDIT_TICKS) credits.delete(id);
}

/** @param {Entity} attacker @param {Entity | undefined} entity */
export function isValidTarget(attacker, entity) {
  if (!entity?.isValid || entity.id === attacker.id) return false;
  if (entity instanceof Player) {
    if (!world.gameRules.pvp) return false;
    const mode = entity.getGameMode();
    if (mode === GameMode.Creative || mode === GameMode.Spectator) return false;
  } else {
    if (entity.typeId === "minecraft:npc") return false;
    if (entity.getComponent("minecraft:type_family")?.hasTypeFamily("inanimate")) return false;
    if (entity.getComponent("minecraft:tameable")?.tamedToPlayerId === attacker.id) return false;
  }
  return (entity.getComponent("minecraft:health")?.currentValue ?? 0) > 0;
}

/** How much of a pull or a push gets through: a mountain hardly moves, and what stands in the ground not at all. @param {Entity} entity */
export function gripOn(entity) {
  if (Object.hasOwn(CURSES, entity.typeId)) return CURSES[/** @type {keyof typeof CURSES} */ (entity.typeId)].grip;
  return entity.getComponent("minecraft:type_family")?.hasTypeFamily("curse_part") ? 0 : 1;
}

/** @param {Entity} attacker @param {Vector3} location @param {number} radius @returns {Entity[]} */
export function targetsNear(attacker, location, radius) {
  try {
    return attacker.dimension
      .getEntities({
        location,
        maxDistance: radius,
        excludeFamilies: ["inanimate"],
        excludeTypes: ["minecraft:item", "minecraft:xp_orb"],
      })
      .filter((entity) => isValidTarget(attacker, entity));
  } catch {
    return []; // the area unloaded, or the attacker left
  }
}

/** @param {Entity} entity @param {{ x: number, z: number }} force @param {number} vertical */
export function push(entity, force, vertical) {
  if (!entity?.isValid || ![force.x, force.z, vertical].every(Number.isFinite)) return;
  try {
    const grip = gripOn(entity);
    if (grip > 0) entity.applyKnockback({ x: force.x * grip, z: force.z * grip }, vertical * grip);
  } catch {
    // some entities cannot be knocked back
  }
}

// ---------------------------------------------------------------- Black Flash

/** First and last tick of the breath that counts, for this player right now. @param {import("./state.js").PlayerState} st @param {number} now @returns {[number, number]} */
export function flashWindow(st, now) {
  const { width, zoneWidth, boogieWidth, pingLeniency, beatTicks } = BLACK_FLASH;
  if (now - st.beatAt > beatTicks) moveBeat(st, now);
  const open = (inZone(st, now) ? zoneWidth : width) + (st.technique === "boogie_woogie" ? boogieWidth : 0);
  return [st.beat - pingLeniency, st.beat + open - 1 + pingLeniency];
}

/**
 * The rhythm test: two quick hits, a held breath, then the blow. Exported so it can be tested without a world.
 * Contacts alone are not enough: a spammer whose taps miss in between would look patient, so any other tap in the breath fails it.
 * @param {readonly [number, number]} gaps ticks between the three contacts before this one, newest last
 * @param {number} lastContact @param {number} now @param {readonly number[]} window @param {readonly number[]} swingTicks
 * @returns {"flash" | "near" | "no"}
 */
export function rhythm([before, quickGap], lastContact, now, window, swingTicks) {
  const { quick, near } = BLACK_FLASH;
  const breath = now - lastContact;
  if (quickGap < quick[0] || quickGap > quick[1] || before <= quick[1]) return "no";
  if (breath < window[0] - near || breath > window[1] + near) return "no";
  if (swingTicks.some((tick) => tick > lastContact + SWING_SLOP && tick < now - SWING_SLOP)) return "no";
  return breath >= window[0] && breath <= window[1] ? "flash" : "near";
}

/** Judges a melee hit; read-only. @param {Player} attacker @param {Entity} target @param {number} now */
function judgeFlash(attacker, target, now) {
  const st = getState(attacker);
  const verdict = rhythm(st.hitGaps, st.lastHitTick, now, flashWindow(st, now), swings.get(attacker.id) ?? []);
  if (verdict === "no") return false;
  if (!st.freeCe && st.ce < BLACK_FLASH.ce) return false;
  if (pending.get(attacker.id)?.tick === now) return false; // one per swing, even if it hits several
  if (!isValidTarget(attacker, target)) return false;
  if (verdict === "near") {
    fx.flashNear(attacker, middleOf(target));
    return false;
  }
  pending.set(attacker.id, {
    target: target.id,
    tick: now,
    dimension: target.dimension.id,
    loc: middleOf(target),
    dir: attacker.getViewDirection(),
  });
  return true;
}

/** The blow lands, the world holds its breath, then the target flies. @param {Entity} target @param {Vector3} dir */
function launch(target, dir) {
  if (!target.isValid) return;
  if (!(target instanceof Player)) target.clearVelocity();
  const flat = Math.hypot(dir.x, dir.z) || 1;
  system.runTimeout(() => {
    push(target, { x: (dir.x / flat) * BLACK_FLASH.knockback, z: (dir.z / flat) * BLACK_FLASH.knockback }, BLACK_FLASH.lift);
  }, BLACK_FLASH.holdTicks);
}

/** The damage landed, so the Black Flash is real. @param {Player} attacker @param {string} targetId @param {Entity} [survivor] */
function commitFlash(attacker, targetId, survivor) {
  const flash = pending.get(attacker.id);
  if (!flash || flash.target !== targetId) return;
  pending.delete(attacker.id);
  const now = system.currentTick;
  if (now - flash.tick > 2) return;

  const st = getState(attacker);
  if (!spendCe(st, BLACK_FLASH.ce)) return;
  st.chain = now - st.chainAt > BLACK_FLASH.chainResetTicks ? 1 : st.chain + 1;
  st.chainAt = now;
  st.bestChain = Math.max(st.bestChain, st.chain);
  st.blackFlashes++;
  st.zoneUntil = now + BLACK_FLASH.zoneTicks;
  moveBeat(st, now);
  zone.set(attacker.id, attacker);

  fx.blackFlash(attacker, flash.loc, flash.dir, st.chain, survivor);
  if (survivor) launch(survivor, flash.dir);
  toast(attacker, "jjk.toast.black_flash", [String(st.chain)], "epic");
  chargeMaximum(attacker, MAXIMUM.blackFlash);
  scatterCurses(world.getDimension(flash.dimension), flash.loc, SCATTER_RADIUS, targetId);
}

function zoneLoop() {
  const now = system.currentTick;
  for (const [id, player] of zone) {
    attempt("zone", () => {
      if (!player.isValid) {
        zone.delete(id);
        return;
      }
      if (inZone(getState(player), now)) {
        fx.zoneAura(player);
        return;
      }
      zone.delete(id);
      fx.zoneEnd(player);
      toast(player, "jjk.toast.zone_end");
    });
  }
}

// ---------------------------------------------------------------- exorcism

/** @param {import("@minecraft/server").EntityDieAfterEvent} event */
function onDeath({ deadEntity, damageSource }) {
  if (deadEntity instanceof Player) {
    if (!deadEntity.isValid) return;
    const st = getState(deadEntity);
    st.zoneUntil = 0;
    st.chain = 0;
    zone.delete(deadEntity.id);
    return;
  }

  const slayer = damageSource.damagingEntity;
  const pet = slayer && shadeOf(slayer.id); // what a shikigami does, its sorcerer has done
  const killer = pet && !pet.wild && pet.master.isValid ? pet.master : slayer;
  if (killer instanceof Player) attempt("black flash", () => commitFlash(killer, deadEntity.id));

  const typeId = deadEntity.typeId;
  if (!Object.hasOwn(CURSES, typeId)) return;
  const curse = CURSES[/** @type {keyof typeof CURSES} */ (typeId)];
  const last = credits.get(deadEntity.id);
  credits.delete(deadEntity.id);
  const recent = last && system.currentTick - last.tick <= CREDIT_TICKS ? world.getEntity(last.playerId) : undefined;
  const player = killer instanceof Player ? killer : recent instanceof Player ? recent : undefined;
  attempt("exorcise", () => {
    if (!farewell(deadEntity, player)) fx.exorcise(deadEntity.dimension, deadEntity.location, curse.size);
  });
  if (!player?.isValid) return;

  const first = recordKill(player, typeId);
  attempt("spoils", () => leaveSpoils(deadEntity, player, first));
  const { gained, gradeUp } = addXp(player, curse.xp);
  if (!gradeUp) {
    toast(player, "jjk.toast.exorcised", [String(gained)], "good");
    return;
  }
  fx.gradeUp(player);
  giveKit(player);
  toast(player, "jjk.toast.grade_up", [GRADES[getState(player).gradeIndex].id], "epic");
}

/** Blood drawn on either side: from now on this curse has a page in the journal. @param {Player} player @param {Entity} curse */
function introduce(player, curse) {
  if (!Object.hasOwn(CURSES, curse.typeId) || isHidden(curse) || !meet(player, curse.typeId)) return;
  toast(player, "jjk.toast.met", [curse.typeId], "good");
}

// ---------------------------------------------------------------- events

/** Runs read-only: it may change this event and our own state, never the world. @param {import("@minecraft/server").EntityHurtBeforeEvent} event */
function onHurt(event) {
  const { damageSource, hurtEntity } = event;
  if (hurtEntity instanceof Player && (slipsAway(hurtEntity, damageSource) || infinityBlocks(hurtEntity, damageSource, event.damage))) {
    event.cancel = true;
    return;
  }
  const attacker = damageSource.damagingEntity;
  if (damageSource.cause !== EntityDamageCause.entityAttack || damageSource.damagingProjectile) return;
  if (!(attacker instanceof Player) || !(event.damage > 0)) return;

  const now = system.currentTick;
  let damage = (event.damage + crackOf(hurtEntity.id)) * multiplier(attacker, now);
  if (judgeFlash(attacker, hurtEntity, now)) damage *= BLACK_FLASH.multiplier;
  event.damage = hurtEntity instanceof Player ? pvpCap(damage) : damage;
}

export function registerCombat() {
  world.beforeEvents.entityHurt.subscribe((event) => attempt("hurt", () => onHurt(event)));

  // Only hits that got past hurt immunity and shields reach this, so a flash never fires for no damage.
  world.afterEvents.entityHurt.subscribe(({ damage, damageSource, hurtEntity }) => {
    const attacker = damageSource.damagingEntity;
    if (attacker?.isValid && attacker.id !== hurtEntity.id) {
      attempt("picture", () => breakPicture(hurtEntity.id));
      if (attacker instanceof Player) attempt("maximum", () => chargeMaximum(attacker, damage * MAXIMUM.dealt));
      if (hurtEntity instanceof Player) attempt("maximum", () => chargeMaximum(hurtEntity, damage * MAXIMUM.taken));
    }
    if (attacker instanceof Player && damageSource.cause === EntityDamageCause.entityAttack) {
      attempt("black flash", () => commitFlash(attacker, hurtEntity.id, hurtEntity));
    }
    if (attacker instanceof Player) attempt("journal", () => introduce(attacker, hurtEntity));
    else if (attacker?.isValid && hurtEntity instanceof Player) attempt("journal", () => introduce(hurtEntity, attacker));
  });

  // Every contact counts, including ones hurt immunity swallowed: that is what makes spam reset the rhythm.
  world.afterEvents.entityHitEntity.subscribe(({ damagingEntity }) => {
    if (!(damagingEntity instanceof Player)) return;
    const st = getState(damagingEntity);
    const now = system.currentTick;
    if (now === st.lastHitTick) return; // one swing, two targets
    st.hitGaps = [st.hitGaps[1], now - st.lastHitTick];
    st.lastHitTick = now;
  });

  world.afterEvents.playerSwingStart.subscribe(({ player, swingSource }) => {
    if (!TAPPING.has(swingSource)) return;
    const recent = swings.get(player.id) ?? [];
    recent.push(system.currentTick);
    if (recent.length > SWINGS_KEPT) recent.shift();
    swings.set(player.id, recent);
  });

  world.afterEvents.entityDie.subscribe((event) => attempt("death", () => onDeath(event)));

  world.afterEvents.playerLeave.subscribe(({ playerId }) => {
    swings.delete(playerId);
    pending.delete(playerId);
    zone.delete(playerId);
  });

  system.runInterval(zoneLoop, LOOP.fast);
}

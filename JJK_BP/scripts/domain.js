/**
 * Unlimited Void, the domain of Limitless: sneak and use MAX when it is full. A dark shell closes over the place, and whoever is
 * inside learns everything at once, so for a while they neither move nor strike. The caster keeps their hands free, hits harder,
 * and pays for it: when the shell is gone, the technique is burnt out.
 *
 * The world itself is never touched. What is seen is one model and a fog for everybody inside, and both go when the domain ends,
 * however it ends: over, caster dead, gone, or too far away. A fog can outlive a crash, so it is also cleared whenever somebody joins.
 */
import { Player as PlayerClass, system, world } from "@minecraft/server";
import { beginCast, endCast, startEffect } from "./abilities.js";
import { flinch, isDoing, mindOf, rest } from "./brain.js";
import { targetsNear } from "./combat.js";
import { DOMAINS } from "./config.js";
import { endInfinity, giveEffect } from "./infinity.js";
import { chant } from "./limitless.js";
import * as look from "./limitless_fx.js";
import { closeMaximum, maximumReady } from "./maximum.js";
import { length, safely, sub } from "./space.js";
import { maxCe, spendCe } from "./state.js";
import { toast } from "./ui.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("./state.js").PlayerState} PlayerState */

const LOOK = 4; // ticks between two looks at who is inside
const RENEW = 20; // the stillness is renewed this often and ends soon after, whatever happens to the script
const EDGE = 1.5; // the caster may step this far through the shell before it falls
const STILL = 9; // slowness: 15% a level, so nobody walks

/** Whoever cannot act right now, over all domains: until when. @type {Map<string, number>} */
const stunned = new Map();

/** The domain this player could open, if their technique has one and their grade allows it. @param {PlayerState} st */
export function domainOf(st) {
  const domain = Object.hasOwn(DOMAINS, st.technique) ? DOMAINS[/** @type {keyof typeof DOMAINS} */ (st.technique)] : undefined;
  return domain && st.gradeIndex >= domain.gradeIndex ? domain : undefined;
}

/** @param {number} ticks */
const seconds = (ticks) => String(Math.ceil(ticks / 20));

/** @param {Player} player @param {PlayerState} st @returns {string | [string, ...string[]] | undefined} why not, if not */
export function expandDomain(player, st) {
  const domain = domainOf(st);
  if (!domain) return undefined;
  const now = system.currentTick;
  if (now < st.burnoutUntil) return ["jjk.toast.burnout_left", seconds(st.burnoutUntil - now)];
  if (st.casting) return "jjk.toast.busy";
  const wait = (st.cooldowns.domain ?? 0) - now;
  if (wait > 0) return ["jjk.toast.domain_wait", seconds(wait)];
  if (!maximumReady(st)) return "jjk.toast.maximum_empty";
  const price = Math.round(maxCe(st) * domain.share);
  if (!st.freeCe && st.ce < price) return ["jjk.toast.domain_ce", String(price)];

  closeMaximum(st, true);
  spendCe(st, price);
  if (!st.freeCe) st.cooldowns.domain = now + domain.cooldown; // in Creative it can be opened again and again
  const cast = beginCast(st, "domain", domain.chant);
  const say = chant(player, "domain", 2, domain.chant);
  /** @type {ReturnType<typeof open> | undefined} */
  let inside;
  say(0);
  startEffect("domain", player, (step) => {
    if (step < cast.until) {
      say(step - cast.startedAt);
      return false;
    }
    if (!inside) {
      endCast(st, cast);
      inside = open(player, st, domain, step);
    }
    return inside.step(step);
  }, () => {
    endCast(st, cast);
    inside?.close();
  });
  return undefined;
}

/** @param {Player} player @param {PlayerState} st @param {(typeof DOMAINS)["limitless"]} domain @param {number} begun */
function open(player, st, domain, begun) {
  const { radius, ticks, mobTicks, playerTicks, burnout } = domain;
  const dim = player.dimension;
  const centre = { ...player.location };
  const until = begun + ticks;
  /** Everybody it has taken in so far. Nobody is taken in twice. @type {Map<string, { entity: Entity, until: number, renewed: number }>} */
  const taken = new Map();
  /** Whose sky is gone. @type {Map<string, Player>} */
  const dark = new Map();
  st.domainUntil = until;
  const shell = look.voidOpen(player, centre, ticks);

  const lookAround = (/** @type {number} */ now) => {
    for (const target of targetsNear(player, centre, radius)) {
      if (taken.has(target.id)) continue;
      const end = Math.min(until, now + (target instanceof PlayerClass ? playerTicks : mobTicks));
      taken.set(target.id, { entity: target, until: end, renewed: -RENEW });
      stunned.set(target.id, Math.max(end, stunned.get(target.id) ?? 0));
      safely(() => stun(target, player, end - now));
    }
    // the world stays visible while the paint runs down over it, and shows again where it runs off
    const closed = now - begun >= look.PAINT.closes - LOOK && until - now > look.PAINT.opens;
    const here = new Set(closed ? dim.getPlayers({ location: centre, maxDistance: radius }).map(({ id }) => id) : []);
    for (const somebody of dim.getPlayers()) {
      if (here.has(somebody.id) === dark.has(somebody.id)) continue;
      if (dark.delete(somebody.id)) look.sky(somebody, "void", false);
      else {
        dark.set(somebody.id, somebody);
        look.sky(somebody, "void", true);
      }
    }
  };

  return {
    step(/** @type {number} */ now) {
      if (now >= until || length(sub(player.location, centre)) > radius + EDGE) {
        this.close();
        return true;
      }
      if ((now - begun) % LOOK < 2) safely(() => lookAround(now));
      for (const [id, held] of taken) {
        if (now >= held.until || !held.entity.isValid) {
          if (stunned.get(id) === held.until) stunned.delete(id);
          continue;
        }
        safely(() => hold(held, now));
      }
      look.voidTick(dim, centre, radius, (now - begun) / ticks, ticks);
      return false;
    },
    close() {
      shell.remove();
      for (const somebody of dark.values()) if (somebody.isValid) look.sky(somebody, "void", false);
      dark.clear();
      for (const id of taken.keys()) stunned.delete(id);
      safely(() => look.voidClose(dim, centre, radius, system.currentTick < until));
      st.domainUntil = 0;
      st.armed = false;
      if (st.freeCe) return;
      st.burnoutUntil = system.currentTick + burnout;
      endInfinity(player, st);
      if (player.isValid) toast(player, "jjk.toast.burnout", undefined, "info");
    },
  };
}

/** The first moment: whatever they were doing is over. @param {Entity} target @param {Player} by @param {number} span */
function stun(target, by, span) {
  look.overload(target, span);
  const mind = mindOf(target);
  if (!mind) return;
  if (isDoing(mind)) flinch(target, by.location);
  rest(mind, span);
}

/** @param {{ entity: Entity, until: number, renewed: number }} held @param {number} now */
function hold(held, now) {
  const { entity } = held;
  if (!(entity instanceof PlayerClass)) {
    entity.clearVelocity();
    if (entity.typeId === "minecraft:creeper") entity.triggerEvent("minecraft:stop_exploding");
  }
  if (now - held.renewed < RENEW) return;
  held.renewed = now;
  const span = Math.min(RENEW + 6, held.until - now);
  giveEffect(entity, "minecraft:slowness", span, STILL);
  giveEffect(entity, "minecraft:weakness", span, STILL);
  if (entity instanceof PlayerClass) giveEffect(entity, "minecraft:mining_fatigue", span, STILL);
}

export function registerDomain() {
  // Whoever is in there strikes at nothing, whatever they had under way.
  world.beforeEvents.entityHurt.subscribe((event) => {
    const by = event.damageSource.damagingEntity;
    if (by && system.currentTick < (stunned.get(by.id) ?? 0)) event.cancel = true;
  });
  world.afterEvents.playerSpawn.subscribe(({ player }) => look.clearSky(player));
}

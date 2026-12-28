/**
 * Domains: sneak and use MAX when it is full. A shell closes over the place, and inside it one law holds for everybody but the caster
 * (domain_laws.js). The caster hits harder in there, and pays for it: when the shell is gone, the technique is burnt out.
 *
 * The world itself is never touched. What is seen is one model and a fog for everybody inside, and both go when the domain ends,
 * however it ends: over, caster dead, gone, or too far away. A fog can outlive a crash, so it is also cleared whenever somebody joins.
 */
import { system, world } from "@minecraft/server";
import { beginCast, endCast, startEffect } from "./abilities.js";
import { targetsNear } from "./combat.js";
import { DOMAINS } from "./config.js";
import { palaceLaw, voidLaw } from "./domain_laws.js";
import { endInfinity } from "./infinity.js";
import { chant } from "./limitless.js";
import * as limitless from "./limitless_fx.js";
import { closeMaximum, maximumReady } from "./maximum.js";
import * as projection from "./projection_fx.js";
import { GARDEN, gardenClose, gardenOpen, gardenPhrase, gardenTick } from "./shadows_fx.js";
import { length, safely, sub } from "./space.js";
import { maxCe, spendCe } from "./state.js";
import { gardenLaw } from "./ten_shadows.js";
import { toast } from "./ui.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("./state.js").PlayerState} PlayerState */
/** @typedef {keyof typeof DOMAINS} DomainKey */

const LOOK = 4; // ticks between two looks at who is inside
const EDGE = 1.5; // the caster may step this far through the shell before it falls

/** What each domain looks like, says and does. closes and opens: ticks its shell needs, and for as long the world can still be seen. */
const KINDS = {
  limitless: {
    words: /** @type {const} */ ("domain"), sky: /** @type {const} */ ("void"), closes: limitless.PAINT.closes, opens: limitless.PAINT.opens,
    say: limitless.phrase, open: limitless.voidOpen, tick: limitless.voidTick, close: limitless.voidClose, law: voidLaw,
  },
  projection: {
    words: /** @type {const} */ ("palace"), sky: /** @type {const} */ ("palace"), closes: projection.REEL.closes, opens: projection.REEL.opens,
    say: projection.leader, open: projection.palaceOpen, tick: projection.palaceTick, close: projection.palaceClose, law: palaceLaw,
  },
  ten_shadows: {
    words: /** @type {const} */ ("garden"), sky: /** @type {const} */ ("garden"), closes: GARDEN.closes, opens: GARDEN.opens,
    say: gardenPhrase, open: gardenOpen, tick: gardenTick, close: gardenClose, law: gardenLaw,
  },
};

/** The domain this player could open, if their technique has one and their grade allows it. @param {PlayerState} st */
export function domainOf(st) {
  const domain = Object.hasOwn(DOMAINS, st.technique) ? DOMAINS[/** @type {DomainKey} */ (st.technique)] : undefined;
  return domain && st.gradeIndex >= domain.gradeIndex ? domain : undefined;
}

/** @param {number} ticks */
const seconds = (ticks) => String(Math.ceil(ticks / 20));

/** @param {Player} player @param {PlayerState} st @returns {string | [string, ...string[]] | undefined} why not, if not */
export function expandDomain(player, st) {
  const domain = domainOf(st);
  if (!domain) return undefined;
  const kind = KINDS[/** @type {DomainKey} */ (st.technique)];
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
  const say = chant(player, kind.words, 2, domain.chant, kind.say);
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
      inside = open(player, st, domain, kind, step);
    }
    return inside.step(step);
  }, () => {
    endCast(st, cast);
    inside?.close();
  });
  return undefined;
}

/** @param {Player} player @param {PlayerState} st @param {{ radius: number, ticks: number, burnout: number }} domain @param {(typeof KINDS)[DomainKey]} kind @param {number} begun */
function open(player, st, { radius, ticks, burnout }, kind, begun) {
  const dim = player.dimension;
  const centre = { ...player.location };
  const until = begun + ticks;
  /** Whose sky is gone. @type {Map<string, Player>} */
  const dark = new Map();
  st.domainUntil = until;
  const shell = kind.open(player, centre, ticks);
  const law = kind.law(player, centre);

  const lookAround = (/** @type {number} */ now) => {
    for (const target of targetsNear(player, centre, radius)) safely(() => law.take(target, now, until));
    // the world stays visible while the shell closes over it, and shows again where it opens
    const closed = now - begun >= kind.closes - LOOK && until - now > kind.opens;
    const here = new Set(closed ? dim.getPlayers({ location: centre, maxDistance: radius }).map(({ id }) => id) : []);
    for (const somebody of dim.getPlayers()) {
      if (here.has(somebody.id) === dark.has(somebody.id)) continue;
      if (dark.delete(somebody.id)) limitless.sky(somebody, kind.sky, false);
      else {
        dark.set(somebody.id, somebody);
        limitless.sky(somebody, kind.sky, true);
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
      safely(() => law.step(now));
      kind.tick(dim, centre, radius, (now - begun) / ticks, ticks);
      return false;
    },
    close() {
      shell.remove();
      for (const somebody of dark.values()) if (somebody.isValid) limitless.sky(somebody, kind.sky, false);
      dark.clear();
      law.close();
      safely(() => kind.close(dim, centre, radius, system.currentTick < until));
      st.domainUntil = 0;
      st.armed = false;
      if (st.speed > 0) { // only the palace kept it up for this long
        st.speed = 0;
        safely(() => player.removeEffect("minecraft:speed"));
      }
      if (st.freeCe) return;
      st.burnoutUntil = system.currentTick + burnout;
      endInfinity(player, st);
      if (player.isValid) toast(player, "jjk.toast.burnout", undefined, "info");
    },
  };
}

export function registerDomain() {
  world.afterEvents.playerSpawn.subscribe(({ player }) => limitless.clearSky(player));
}

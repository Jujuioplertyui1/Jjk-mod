/**
 * What each domain does to whoever is inside. domain.js opens and closes them; here is only the law that holds in between.
 *  - Unlimited Void: everything there is to know, all at once. For a while they neither move nor strike.
 *  - Time Cell Moon Palace: a strip of film in every neck. Each cell has to keep to the 24 frames, so whoever moves is cut by it, whether
 *    they wanted to move or not. Standing still is safe. It finds only what has cursed energy: animals and villagers are left alone.
 *    Nobody gets out from the first moment on, but the strips come out of the eye: nobody is cut before it opens or after it has closed.
 */
import { Player as PlayerClass, system } from "@minecraft/server";
import { push, techniqueDamage } from "./combat.js";
import { DOMAINS } from "./config.js";
import { overload } from "./limitless_fx.js";
import * as look from "./projection_fx.js";
import { bodyCentre, length, safely, sub } from "./space.js";
import { holdStill, keepStill, letGo } from "./stillness.js";
import { toast } from "./ui.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/**
 * take: somebody is inside, told again every few ticks as long as they are. step: every other tick. close: over, however it ends
 * @typedef {{ take: (target: Entity, now: number, until: number) => void, step: (now: number) => void, close: () => void }} Law
 */

/** @param {Player} player @returns {Law} */
export function voidLaw(player) {
  const { mobTicks, playerTicks } = DOMAINS.limitless;
  /** Everybody it has taken in so far. Nobody is taken in twice. @type {Map<string, import("./stillness.js").Hold>} */
  const held = new Map();
  return {
    take(target, now, until) {
      if (held.has(target.id)) return;
      const span = Math.min(until - now, target instanceof PlayerClass ? playerTicks : mobTicks);
      held.set(target.id, holdStill(target, span, { from: player.location }));
      overload(target, span);
    },
    step(now) {
      for (const hold of held.values()) keepStill(hold, now);
    },
    close() {
      for (const hold of held.values()) letGo(hold);
    },
  };
}

/** @param {Entity} entity */
function hasCursedEnergy(entity) {
  const family = entity.getComponent("minecraft:type_family");
  return entity instanceof PlayerClass || ["monster", "curse", "curse_part"].some((name) => family?.hasTypeFamily(name));
}

/** @param {Player} player @param {Vector3} centre @returns {Law} */
export function palaceLaw(player, centre) {
  const { radius, ticks, cut } = DOMAINS.projection;
  /** Everybody the film has closed around, and where they were at the last look. caught: there is a strip in their neck. @type {Map<string, { entity: Entity, was: Vector3, caught: boolean }>} */
  const strips = new Map();
  const opens = system.currentTick + look.REEL.eye;
  const shuts = system.currentTick + ticks - look.REEL.opens;
  let next = 0;

  /** @param {{ entity: Entity, was: Vector3, caught: boolean }} strip */
  const measure = (strip) => {
    const { entity } = strip;
    const { location } = entity;
    const way = sub(location, strip.was);
    const moved = length(way);
    strip.was = location;
    // the strip does not tear: whoever wants out is pulled back in, and that is a movement too
    const out = { x: location.x - centre.x, z: location.z - centre.z };
    const far = Math.hypot(out.x, out.z);
    if (far > radius - 1) push(entity, { x: (-out.x / far) * cut.leash, z: (-out.z / far) * cut.leash }, 0.1);
    if (!strip.caught || moved < cut.still) return;
    look.palaceCut(entity.dimension, bodyCentre(entity), Math.min(1, moved / 3));
    techniqueDamage(player, entity, Math.min(cut.most, cut.damage + cut.perBlock * moved));
  };

  return {
    take(target) {
      if (strips.has(target.id) || !hasCursedEnergy(target)) return;
      strips.set(target.id, { entity: target, was: target.location, caught: false });
      if (target instanceof PlayerClass) toast(target, "jjk.toast.palace", undefined, "frames");
    },
    step(now) {
      if (now >= shuts) return;
      const due = now >= next;
      if (due) next = now + cut.every;
      for (const [id, strip] of strips) {
        if (!strip.entity.isValid) {
          strips.delete(id);
          continue;
        }
        safely(() => {
          const { entity } = strip;
          if (now >= opens && !strip.caught) {
            strip.caught = true;
            strip.was = entity.location; // what they did before does not count
            look.palaceCatch(entity.dimension, entity.getHeadLocation());
          }
          if (due) measure(strip);
          if (strip.caught) look.palaceStrip(player, centre, entity.getHeadLocation());
        });
      }
    },
    close() {
      strips.clear();
    },
  };
}

/**
 * Frozen into a frame: whoever cannot keep to the 24 frames is a flat picture for a second. They hang where they were, even in the air,
 * and the next blow breaks the picture. combat.js asks here what that blow is worth, so nothing here looks into combat.js.
 */
import { system, world } from "@minecraft/server";
import { LOOP } from "./config.js";
import * as look from "./projection_fx.js";
import { safely, unit } from "./space.js";
import { holdStill, keepStill, letGo } from "./stillness.js";

/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** How a picture came to its end. @typedef {"broken" | "kicked" | "over"} Ending */
/**
 * @typedef {object} Picture
 * @property {Entity} target
 * @property {string} id
 * @property {string} by who made it: a player's id, also their own when they froze themselves
 * @property {number} begun
 * @property {number} until
 * @property {import("./stillness.js").Hold} hold
 * @property {Vector3} facing the way the pane looks, flat
 * @property {number} size how tall it is
 * @property {import("./projection_fx.js").Glass} glass the pane that is seen
 * @property {number} crack what the blow that breaks it adds to its own damage
 * @property {number} again ticks from its end until the same one can be frozen once more
 * @property {boolean} byHand made by a touch, so its maker can kick it
 * @property {(how: Ending) => void} [ended]
 */

const KEPT = 64;

/** @type {Map<string, Picture>} */
const pictures = new Map();
/** From when on the same one can be frozen again. @type {Map<string, number>} */
const freeAgain = new Map();
/** @type {number | undefined} */
let loop;

/** @param {string} id */
export const isPicture = (id) => pictures.has(id);
/** What the next blow adds. @param {string} id */
export const crackOf = (id) => pictures.get(id)?.crack ?? 0;
/** Not the same one again so soon. @param {string} id */
export const canFreeze = (id) => !pictures.has(id) && system.currentTick >= (freeAgain.get(id) ?? 0);

/** The one this player has just touched and can kick away. @param {string} playerId */
export function pictureBy(playerId) {
  for (const picture of pictures.values()) if (picture.by === playerId && picture.byHand && picture.target.isValid) return picture;
  return undefined;
}

/**
 * @param {Entity} target @param {Player} by @param {number} ticks
 * @param {{ crack?: number, again?: number, byHand?: boolean, facing?: Vector3, ended?: (how: Ending) => void }} [how]
 */
export function freeze(target, by, ticks, { crack = 0, again = 0, byHand = false, facing, ended } = {}) {
  const now = system.currentTick;
  const { x, y, z } = target.location;
  const from = by.location;
  /** @type {Picture} */
  const picture = {
    target, id: target.id, by: by.id, begun: now, until: now + ticks,
    hold: holdStill(target, ticks, { from, nailed: true }),
    facing: unit(facing ?? { x: from.x - x, y: 0, z: from.z - z }),
    size: Math.max(1.3, Math.min(4.6, target.getHeadLocation().y - y + 0.55)),
    glass: { target, state: 0 },
    crack, again, byHand, ended,
  };
  if (picture.facing.y > 0.5) picture.facing = { x: 0, y: 0, z: 1 }; // right on top of each other
  pictures.set(target.id, picture);
  picture.glass = look.freeze(target, picture.facing, picture.size);
  loop ??= system.runInterval(step, LOOP.fast);
  return picture;
}

/** @param {Picture} picture @param {Ending} how */
export function endPicture(picture, how) {
  if (pictures.get(picture.id) !== picture) return;
  pictures.delete(picture.id);
  const now = system.currentTick;
  freeAgain.set(picture.id, now + picture.again);
  if (freeAgain.size > KEPT) for (const [id, tick] of freeAgain) if (now >= tick) freeAgain.delete(id);
  letGo(picture.hold);
  safely(() => {
    const { target, facing, size, glass } = picture;
    if (!target.isValid) look.clear(glass);
    else if (how === "broken") look.shatter(glass, target.dimension, target.location, facing, size);
    else if (how === "over") look.pictureOver(glass, target.dimension, target.location, facing, size);
  });
  picture.ended?.(how);
}

/** A blow has landed on it. @param {string} id */
export function breakPicture(id) {
  const picture = pictures.get(id);
  if (picture) endPicture(picture, "broken");
}

function step() {
  const now = system.currentTick;
  for (const picture of [...pictures.values()]) {
    if (!keepStill(picture.hold, now)) {
      endPicture(picture, "over");
      continue;
    }
    look.picture(picture.glass, (now - picture.begun) / (picture.until - picture.begun));
  }
  if (pictures.size > 0 || loop === undefined) return;
  system.clearRun(loop);
  loop = undefined;
}

export function registerPictures() {
  world.afterEvents.entityDie.subscribe(({ deadEntity }) => breakPicture(deadEntity.id));
}

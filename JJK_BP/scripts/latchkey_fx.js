/** What the Latchkey looks and sounds like: loose boards, a dull bell, the cold out of an open door. When and where is decided in latchkey.js. */
import { at, blink, breakGround, dirVars, emit, extra, floorUnder, later, shake, sound, soundTo, up, warnLane, warnRing } from "./fx_kit.js";
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("@minecraft/server").Player} Player */

// Where things are on the model, in blocks. `way` is always the flat direction it faces.
const DOOR = { out: 0.75, up: 1.4 };
const WINDOW = { out: 0.65, side: 0.32, sitting: 0.8, standing: 2.15 };
const EAVES = { sitting: 1.3, standing: 2.6 };
const CHIMNEY = 3.9;

/** @param {Vector3} loc @param {Vector3} way */
const door = (loc, way) => up(at(loc, way, DOOR.out), DOOR.up);

/** Knuckles on its own door. `far`: still a house, and meant to be heard. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way @param {boolean} [far] */
export function knock(dim, loc, way, far = false) {
  const where = far ? up(at(loc, way, DOOR.out), 0.6) : door(loc, way);
  sound(dim, "latchkey_knock", where, far ? 2.4 : 1.3, far ? 0.86 : 1);
  extra(dim, "latchkey_dust", up(where, 0.5), { s: 0.4, share: 0.5 });
}

/** A window lights up. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way @param {number} side 1: its left, -1: its right @param {boolean} [standing] */
export function light(dim, loc, way, side, standing = false) {
  const where = {
    x: loc.x + way.x * WINDOW.out + way.z * WINDOW.side * side,
    y: loc.y + (standing ? WINDOW.standing : WINDOW.sitting),
    z: loc.z + way.z * WINDOW.out - way.x * WINDOW.side * side,
  };
  sound(dim, "latchkey_window", where, 1, side > 0 ? 1 : 1.12);
  emit(dim, "latchkey_light", where, dirVars(way));
}

/** It gets up, and years of dust come off it. @param {Dimension} dim @param {Vector3} loc */
export function rise(dim, loc) {
  sound(dim, "latchkey_wake", up(loc, 1), 1.4);
  emit(dim, "latchkey_dust", up(loc, EAVES.sitting), { s: 1 });
  breakGround(dim, loc, 1.1, undefined, 0.5);
  later(14, () => emit(dim, "latchkey_dust", up(loc, EAVES.standing), { s: 1, share: 0.7 }));
}

/** A hand goes up, and its shadow lies where it will come down. @param {Dimension} dim @param {Vector3} loc @param {Vector3} spot @param {number} radius @param {number} ticks */
export function slamTell(dim, loc, spot, radius, ticks) {
  sound(dim, "latchkey_arm", up(loc, 2.5), 1.2);
  warnRing(dim, spot, radius, ticks);
  const floor = floorUnder(dim, up(spot, 1), 4)?.at ?? spot;
  emit(dim, "latchkey_shade", up(floor, 0.05), { s: radius, life: ticks / 20 });
}

/** @param {Dimension} dim @param {Vector3} spot */
export function slam(dim, spot) {
  sound(dim, "latchkey_slam", spot, 1.3);
  breakGround(dim, spot, 1.5);
  emit(dim, "latchkey_splinter", up(spot, 0.2), { s: 1, share: 0.5 });
  shake(dim, spot, 9, 0.35, 0.25);
}

/** @param {Dimension} dim @param {Vector3} from @param {Vector3} way @param {number} length @param {number} width @param {number} ticks */
export function reachTell(dim, from, way, length, width, ticks) {
  sound(dim, "latchkey_arm", up(from, 1), 1.2, 0.82);
  warnLane(dim, from, way, length, width, ticks);
}

/** The arm runs out along the ground. @param {Dimension} dim @param {Vector3} from @param {Vector3} way @param {number} length */
export function reach(dim, from, way, length) {
  sound(dim, "latchkey_drag", at(from, way, length / 2), 1.2);
  for (const [share, delay] of [[0.35, 0], [0.7, 1], [1, 2]]) {
    later(delay, () => {
      const floor = floorUnder(dim, up(at(from, way, length * share), 1), 4);
      if (floor) emit(dim, "ground_dust", floor.at, { ...floor.tint, s: 0.7, share: 0.4 });
    });
  }
}

/** The hand closes round somebody. @param {Dimension} dim @param {Vector3} loc */
export function grab(dim, loc) {
  sound(dim, "latchkey_drag", loc, 1, 1.35);
  breakGround(dim, loc, 0.7, undefined, 0.5);
}

/** The door shuts behind them. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way */
export function gulp(dim, loc, way) {
  const where = door(loc, way);
  sound(dim, "latchkey_gulp", where, 1.3);
  emit(dim, "latchkey_breath", at(where, way, 0.9), { ...dirVars({ x: -way.x, y: 0, z: -way.z }), v: 2 });
  extra(dim, "latchkey_dust", up(loc, EAVES.standing), { s: 0.8, share: 0.6 });
}

/** What it is like in there, for the one who sits in it. @param {Player} player */
export function indoors(player) {
  blink(player);
  soundTo(player, "latchkey_ambient", 0.9, 0.8);
}

/** The boards close in: a bite. @param {Dimension} dim @param {Vector3} loc */
export function squeeze(dim, loc) {
  sound(dim, "latchkey_arm", up(loc, 1.5), 0.8, 1.35);
  extra(dim, "latchkey_dust", up(loc, EAVES.standing), { s: 0.7, share: 0.5 });
}

/** Somebody kicks at the door from the inside. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way */
export function kick(dim, loc, way) {
  const where = door(loc, way);
  sound(dim, "latchkey_thump", where, 1.2);
  emit(dim, "latchkey_splinter", where, { s: 0.6, share: 0.4 });
}

/** @param {Dimension} dim @param {Vector3} loc @param {Vector3} way */
export function spit(dim, loc, way) {
  const where = door(loc, way);
  sound(dim, "latchkey_spit", where, 1.3);
  emit(dim, "latchkey_breath", where, { ...dirVars(way), v: 5 });
  emit(dim, "latchkey_splinter", where, { s: 0.8, share: 0.6 });
  shake(dim, where, 7, 0.2, 0.2);
}

/** @param {Dimension} dim @param {Vector3} loc */
export function curtains(dim, loc) {
  sound(dim, "latchkey_curtain", up(loc, 2), 1.3);
}

/** A bell somewhere in the house, and a wave that runs over the ground as far as it counts. @param {Dimension} dim @param {Vector3} loc @param {number} range @param {boolean} last */
export function toll(dim, loc, range, last) {
  sound(dim, "latchkey_bell", up(loc, 2.5), 2, last ? 0.84 : 1);
  emit(dim, "latchkey_ring", up(loc, 2.4), { s: last ? 3.6 : 2.6 });
  emit(dim, "latchkey_toll", up(floorUnder(dim, loc)?.at ?? loc, 0.2), { s: last ? range : range / 2 });
}

/** Something heavy walks round you in the dark. @param {Dimension} dim @param {Vector3} loc */
export function creep(dim, loc) {
  sound(dim, "latchkey_step", loc, 1.6, 0.72);
  const floor = floorUnder(dim, up(loc, 1), 4);
  if (floor) extra(dim, "ground_dust", floor.at, { ...floor.tint, s: 0.5, share: 0.4 });
}

/** The door swings open and draws a breath. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way @param {Vector3} from @param {number} length @param {number} width @param {number} ticks */
export function lungeTell(dim, loc, way, from, length, width, ticks) {
  sound(dim, "latchkey_door", door(loc, way), 1.5);
  warnLane(dim, from, way, length, width, ticks);
  const mouth = at(door(loc, way), way, 1.6);
  for (const delay of [4, 12]) later(delay, () => emit(dim, "latchkey_breath", mouth, { ...dirVars({ x: -way.x, y: 0, z: -way.z }), v: 3 }));
}

/** @param {Dimension} dim @param {Vector3} loc @param {Vector3} way */
export function lunge(dim, loc, way) {
  sound(dim, "latchkey_drag", loc, 1.4, 0.8);
  breakGround(dim, at(loc, way, -0.6), 1.2, undefined, 0.6);
}

/** The door snaps shut. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way */
export function snap(dim, loc, way) {
  const where = door(loc, way);
  sound(dim, "latchkey_snap", where, 1.3);
  emit(dim, "latchkey_splinter", where, { s: 0.7, share: 0.5 });
  shake(dim, where, 6, 0.25, 0.2);
}

/** The door comes down on its own tongue. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way */
export function doorHit(dim, loc, way) {
  const where = door(loc, way);
  sound(dim, "latchkey_snap", where, 1.4, 0.88);
  sound(dim, "latchkey_yelp", up(where, 0.6), 1.5);
  emit(dim, "latchkey_splinter", where, { s: 1.2 });
  emit(dim, "latchkey_dust", up(loc, EAVES.standing + 0.6), { s: 1.2 });
  shake(dim, where, 8, 0.4, 0.3);
}

/** @param {Dimension} dim @param {Vector3} loc */
export function cough(dim, loc) {
  sound(dim, "latchkey_cough", up(loc, CHIMNEY), 1.3);
  emit(dim, "latchkey_puff", up(loc, CHIMNEY), {});
}

/** It puts itself in order. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way @param {string} chore */
export function tidy(dim, loc, way, chore) {
  if (chore === "wipe") sound(dim, "latchkey_curtain", up(loc, 0.5), 0.6, 1.4);
  else sound(dim, "latchkey_tidy", door(loc, way), 0.9, chore === "polite" ? 0.85 : 1);
  if (chore === "wipe") extra(dim, "latchkey_dust", up(at(loc, way, DOOR.out), 0.6), { s: 0.4, share: 0.6 });
}

/** Morning: it sits down, the lights go out, and there is only a pile of old boards. @param {Dimension} dim @param {Vector3} loc */
export function settle(dim, loc) {
  sound(dim, "latchkey_fade", up(loc, 1), 1.2);
  later(12, () => breakGround(dim, loc, 0.9, undefined, 0.5));
  later(44, () => {
    emit(dim, "latchkey_dust", up(loc, EAVES.sitting), { s: 1.1 });
    emit(dim, "latchkey_splinter", up(loc, 0.8), { s: 0.9, share: 0.8 });
  });
}

/** Exorcised: it folds into a heap of boards. The game plays the sound. @param {Dimension} dim @param {Vector3} loc */
export function collapse(dim, loc) {
  emit(dim, "latchkey_splinter", up(loc, 1.8), { s: 1.4 });
  breakGround(dim, loc, 1.6, undefined, 0.6);
  later(8, () => emit(dim, "latchkey_dust", up(loc, EAVES.sitting), { s: 1.2 }));
}

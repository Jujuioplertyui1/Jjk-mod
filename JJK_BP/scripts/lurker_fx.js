/**
 * What one hears and sees of a hunting Lurker. The burst out of its hiding place is `lurkerBurst` in fx.js.
 * Everything that announces a strike has a sound of its own, because it mostly comes from behind.
 */
import { breakGround, emit, extra, floorUnder, later, safe, shake, sound, up, warnRing } from "./fx_kit.js";

/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("@minecraft/server").Dimension} Dimension */

/** Small stones that hop, in the colour of the ground. @param {Dimension} dim @param {Vector3} loc @param {number} s how high @param {number} share */
function crumbs(dim, loc, s, share) {
  const floor = floorUnder(dim, loc);
  if (floor) emit(dim, "lurker_crumb", floor.at, { ...floor.tint, s, share });
}

/** It gets up quietly, because another one has called. @param {Dimension} dim @param {Vector3} loc */
export function rise(dim, loc) {
  safe(() => {
    crumbs(dim, loc, 1, 1);
    extra(dim, "lurker_moss", up(loc, 0.5), { s: 1 });
    sound(dim, "lurker_drum", loc, 1);
  });
}

/** One beat of the call. @param {Dimension} dim @param {Vector3} loc @param {boolean} first */
export function call(dim, loc, first) {
  safe(() => {
    emit(dim, "lurker_call", up(loc, 0.7));
    crumbs(dim, loc, 0.6, 0.5);
    if (first) sound(dim, "lurker_rattle", loc, 1.6);
  });
}

/** It draws back for the leap. The hiss is what somebody hears who does not see it. @param {Dimension} dim @param {Vector3} loc */
export function coil(dim, loc) {
  safe(() => {
    sound(dim, "lurker_hiss", loc, 1.2);
    crumbs(dim, loc, 0.6, 0.6);
  });
}

/** @param {Dimension} dim @param {Vector3} loc */
export function leap(dim, loc) {
  safe(() => {
    breakGround(dim, up(loc, 0.3), 0.7, undefined, 0.5);
    extra(dim, "lurker_moss", up(loc, 0.6), { s: 1.3 });
    sound(dim, "lurker_reach", loc, 1);
  });
}

/** Stone jaws shut on somebody. @param {Dimension} dim @param {Vector3} at */
export function bite(dim, at) {
  safe(() => {
    emit(dim, "lurker_moss", at, { s: 1.4 });
    sound(dim, "lurker_attack", at, 1);
  });
}

/** @param {Dimension} dim @param {Vector3} loc */
export function landed(dim, loc) {
  safe(() => breakGround(dim, up(loc, 0.3), 0.8, undefined, 0.5));
}

/** Stops short, and the jaws snap shut on nothing. @param {Dimension} dim @param {Vector3} loc */
export function feint(dim, loc) {
  safe(() => {
    crumbs(dim, loc, 0.8, 0.6);
    sound(dim, "lurker_snap", loc, 1);
  });
}

/** Fingers on stone: it is waiting for you. @param {Dimension} dim @param {Vector3} loc */
export function drum(dim, loc) {
  sound(dim, "lurker_drum", loc, 0.7);
}

/** Two handfuls of earth, one after the other; the sound is as long as both. @param {Dimension} dim @param {Vector3} loc @param {boolean} first */
export function dig(dim, loc, first) {
  safe(() => {
    breakGround(dim, up(loc, 0.3), 1, undefined, 0.6);
    if (first) sound(dim, "lurker_dig", loc, 1);
  });
}

/** The ridge on its way: always to be seen, always to be heard. @param {Dimension} dim @param {Vector3} loc @param {boolean} loud */
export function ridge(dim, loc, loud) {
  safe(() => {
    crumbs(dim, loc, 1, 0.7);
    const floor = floorUnder(dim, loc);
    if (floor) extra(dim, "ground_dust", floor.at, { ...floor.tint, s: 0.6, share: 0.35 });
    if (loud) sound(dim, "lurker_ridge", loc, 1.2);
  });
}

/** Under your feet the ground comes up. @param {Dimension} dim @param {Vector3} loc @param {number} radius @param {number} ticks */
export function swell(dim, loc, radius, ticks) {
  safe(() => {
    warnRing(dim, loc, radius, ticks);
    sound(dim, "lurker_dig", loc, 1.4, 0.85);
    for (const at of [0, 5, 10]) later(at, () => crumbs(dim, loc, 1.1, 0.5));
  });
}

/** @param {Dimension} dim @param {Vector3} loc @param {boolean} strikes */
export function erupt(dim, loc, strikes) {
  safe(() => {
    breakGround(dim, up(loc, 0.3), strikes ? 1.6 : 1);
    if (strikes) shake(dim, loc, 6, 0.16, 0.2);
    sound(dim, "lurker_burst", loc, strikes ? 1.4 : 0.8, strikes ? 0.92 : 1.1);
  });
}

/** Thrown out onto its back. @param {Dimension} dim @param {Vector3} loc */
export function topple(dim, loc) {
  safe(() => {
    breakGround(dim, up(loc, 0.3), 1.2);
    emit(dim, "lurker_moss", up(loc, 0.6), { s: 1.6 });
    sound(dim, "lurker_topple", loc, 1.2);
  });
}

/**
 * What there is to see and hear of Ganesha. Heavy and slow: the ground breaks in its own colour, and light is rare.
 * The one big peak is the moment the eye opens. The camera shakes for the fall, for the end of the charge and for a broken seal, for nothing else.
 */
import { GANESHA as K } from "./config.js";
import { at, between, breakGround, dirVars, dist, emit, extra, floorUnder, later, shake, sound, unit, up, viewers, warnLane, warnRing } from "./fx_kit.js";

/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */

/** A direction on the ground, turned from another one. @param {Vector3} way @param {number} degrees @returns {Vector3} */
function turned(way, degrees) {
  const a = (degrees * Math.PI) / 180;
  return { x: way.x * Math.cos(a) - way.z * Math.sin(a), y: 0, z: way.x * Math.sin(a) + way.z * Math.cos(a) };
}

const NORTH = { x: 0, y: 0, z: -1 };
/** Steps of this angle never meet again: things strewn around a middle. @param {number} i */
const strewn = (i) => turned(NORTH, i * 137.5);

/** Dust of the ground at a place. @param {Dimension} dim @param {Vector3} loc @param {number} s @param {number} share */
function dust(dim, loc, s, share) {
  const floor = floorUnder(dim, up(loc, 0.6), 3);
  if (floor) extra(dim, "ground_dust", floor.at, { ...floor.tint, s, share });
}

/** The ground breaks again and again, all around. @param {Dimension} dim @param {Vector3} loc @param {number} far @param {number} times @param {number} every */
function churn(dim, loc, far, times, every) {
  for (let i = 0; i < times; i++) later(1 + i * every, () => breakGround(dim, at(loc, strewn(i), far), 1.1, undefined, 0.5));
}

/** Two tolls far away, and with each the ground trembles under everybody near. @param {Dimension} dim @param {Vector3} loc @param {number} i which toll */
export function omen(dim, loc, i) {
  sound(dim, "ganesha_toll", up(loc, 1), 1, 0.86 - 0.05 * i);
  breakGround(dim, loc, 2.2, "ganesha_crack");
  for (const { loc: feet } of viewers(dim)) {
    if (dist(feet, loc) > K.coming.within) continue;
    const floor = floorUnder(dim, feet);
    if (floor) emit(dim, "chips", floor.at, { ...floor.tint, s: 3, share: 0.6 });
  }
}

/** It climbs out of the ground. @param {Dimension} dim @param {Vector3} loc */
export function rise(dim, loc) {
  sound(dim, "ganesha_rise", loc);
  breakGround(dim, loc, 2.2, "ganesha_crack");
  churn(dim, loc, 1.5, 6, 9);
}

/** And back into it. @param {Dimension} dim @param {Vector3} loc */
export function sink(dim, loc) {
  sound(dim, "ganesha_rise", loc, 1, 1.15);
  churn(dim, loc, 1.4, 5, 9);
}

// ---------------------------------------------------------------- Procession

/** The arms dig in, and the path lies open. @param {Dimension} dim @param {Vector3} from @param {Vector3} way @param {number} long @param {number} width @param {number} ticks */
export function brace(dim, from, way, long, width, ticks) {
  warnLane(dim, from, way, long, width, ticks);
  sound(dim, "ganesha_brace", up(from, 1));
}

/** Its hands claw the ground. @param {Dimension} dim @param {Vector3} from @param {Vector3} way */
export function dig(dim, from, way) {
  for (const side of [-115, 115]) dust(dim, at(from, turned(way, side), 1.4), 0.7, 0.4);
}

/** @param {Dimension} dim @param {Vector3} from @param {Vector3} way */
export function setOff(dim, from, way) {
  sound(dim, "ganesha_charge", up(from, 1));
  breakGround(dim, at(from, way, -1), 1.5, undefined, 0.6);
}

/** What it leaves behind on its way. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way */
export function rush(dim, loc, way) {
  for (const side of [-60, 60]) dust(dim, at(loc, turned(way, side), 1.5), 0.6, 0.2);
}

/** Somebody stood there. @param {Dimension} dim @param {Vector3} loc */
export function thrown(dim, loc) {
  sound(dim, "ganesha_slam", loc, 1, 1.25);
  breakGround(dim, loc, 0.9, undefined, 0.5);
}

/** It runs into the ground at the end of its path. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way */
export function wedged(dim, loc, way) {
  sound(dim, "ganesha_crash", loc);
  shake(dim, loc, 18, 0.36, 0.4);
  breakGround(dim, loc, 2, "ganesha_crack");
  emit(dim, "ganesha_slab", up(loc, 0.4), dirVars(way));
}

// ---------------------------------------------------------------- near it

/** The fan its trunk is going to cross. @param {Dimension} dim @param {Vector3} from @param {Vector3} way @param {number} radius @param {number} ticks */
export function sweepTell(dim, from, way, radius, ticks) {
  for (const side of [-84, -28, 28, 84]) warnLane(dim, from, turned(way, side), radius, 0.3, ticks);
  sound(dim, "ganesha_sweep", up(from, 1));
}

/** The trunk over the ground, once a tick while it passes. @param {Dimension} dim @param {Vector3} from @param {Vector3} way where it points @param {number} radius */
export function sweep(dim, from, way, radius) {
  dust(dim, at(from, way, radius * 0.55), 0.7, 0.35);
  dust(dim, at(from, way, radius * 0.92), 0.7, 0.5);
}

/** How far the ring is going to run. @param {Dimension} dim @param {Vector3} from @param {number} reach @param {number} ticks */
export function tollTell(dim, from, reach, ticks) {
  warnRing(dim, from, reach, ticks);
  sound(dim, "ganesha_brace", up(from, 1), 0.7, 1.4);
}

/** The bell. Its ring is drawn exactly where it hurts. @param {Dimension} dim @param {Vector3} from @param {number} reach @param {number} ticks */
export function toll(dim, from, reach, ticks) {
  sound(dim, "ganesha_toll", up(from, 2));
  emit(dim, "ganesha_ring", up(floorUnder(dim, up(from, 1), 4)?.at ?? from, 0.05), { s: reach, life: ticks / 20 });
}

/** The ground answers where the ring is just now. @param {Dimension} dim @param {Vector3} from @param {number} edge */
export function tollDust(dim, from, edge) {
  for (let i = 0; i < 5; i++) dust(dim, at(from, turned(strewn(edge), i * 72), edge), 0.4, 0.15);
}

/** The noose is swung, and a thin line shows where it will fly. @param {Dimension} dim @param {Vector3} from @param {Vector3} way @param {number} long @param {number} width @param {number} ticks */
export function nooseTell(dim, from, way, long, width, ticks) {
  warnLane(dim, from, way, Math.min(16, long), width, ticks);
  sound(dim, "ganesha_rope", up(from, 2));
}

/** The rope for a moment; sent again while it is taut. @param {Dimension} dim @param {Vector3} from @param {Vector3} to */
export function rope(dim, from, to) {
  const way = unit(between(from, to));
  const long = dist(from, to);
  for (let i = 0; i < 4; i++) emit(dim, "ganesha_rope", at(from, way, (long * (i + 0.5)) / 4), { ...dirVars(way), s: long / 8 });
}

/** Heels dragged over the ground. @param {Dimension} dim @param {Vector3} loc */
export function caught(dim, loc) {
  breakGround(dim, loc, 0.6, undefined, 0.4);
}

/** @param {Dimension} dim @param {Vector3} from @param {Vector3} way @param {number} reach @param {number} width @param {number} ticks */
export function axeTell(dim, from, way, reach, width, ticks) {
  warnLane(dim, from, way, reach, width, ticks);
  sound(dim, "ganesha_brace", up(from, 1), 0.8, 1.4);
}

/** The blade goes into the ground. @param {Dimension} dim @param {Vector3} from @param {Vector3} way @param {number} reach */
export function axe(dim, from, way, reach) {
  const blade = at(from, way, reach * 0.72);
  sound(dim, "ganesha_axe", blade);
  breakGround(dim, blade, 1.2, "ganesha_crack");
  emit(dim, "ganesha_slab", up(blade, 0.3), dirVars(way));
}

/** @param {Dimension} dim @param {Vector3} from @param {number} radius @param {number} ticks */
export function dropTell(dim, from, radius, ticks) {
  warnRing(dim, from, radius, ticks);
  sound(dim, "ganesha_brace", up(from, 1), 0.9, 1.2);
}

/** The idol falls. @param {Dimension} dim @param {Vector3} loc @param {number} radius */
export function drop(dim, loc, radius) {
  sound(dim, "ganesha_crash", loc, 1, 0.88);
  shake(dim, loc, 20, 0.42, 0.5);
  breakGround(dim, loc, radius * 0.8, "ganesha_crack", 1);
  for (let i = 0; i < 5; i++) dust(dim, at(loc, strewn(i), radius * 0.7), 1.3, 0.5);
}

// ---------------------------------------------------------------- the Narrow Gate

/** The ground opens in a circle. @param {Dimension} dim @param {Vector3} middle */
export function gateShut(dim, middle) {
  sound(dim, "ganesha_rise", middle, 1, 1.05);
}

/** The eye. @param {Dimension} dim @param {Vector3} eye @param {Vector3} way */
export function gateOpen(dim, eye, way) {
  sound(dim, "ganesha_eye", eye);
  emit(dim, "ganesha_eye", eye);
  emit(dim, "ganesha_halo", eye, dirVars(way));
  extra(dim, "ganesha_shred", eye);
}

/** While the eye is open, the place itself seems to breathe. @param {Dimension} dim @param {Vector3} middle */
export function gateBreathes(dim, middle) {
  sound(dim, "ganesha_ambient", up(middle, 3), 1.4, 0.7);
}

/** @param {Dimension} dim @param {Vector3} loc */
export function handRises(dim, loc) {
  breakGround(dim, up(loc, 1), 0.8, undefined, 0.3);
}

/** A seal comes out of the ground. @param {Dimension} dim @param {Vector3} loc */
export function sealRises(dim, loc) {
  breakGround(dim, loc, 0.7, undefined, 0.5);
  sealShows(dim, loc);
}

/** A thin light over a seal, so that it is found from anywhere inside. @param {Dimension} dim @param {Vector3} loc */
export function sealShows(dim, loc) {
  emit(dim, "ganesha_beacon", up(loc, 1.1));
}

/** @param {Dimension} dim @param {Vector3} loc */
export function sealBreaks(dim, loc) {
  sound(dim, "ganesha_seal", loc);
  shake(dim, loc, 16, 0.22, 0.3);
  emit(dim, "ganesha_break", up(loc, 0.8));
  emit(dim, "ganesha_slab", up(loc, 0.6), dirVars({ x: 0, y: 1, z: 0 }));
  extra(dim, "ganesha_shred", up(loc, 0.8));
}

/** A hand is going to come down there. @param {Dimension} dim @param {Vector3} loc @param {number} radius @param {number} ticks */
export function slamTell(dim, loc, radius, ticks) {
  warnRing(dim, loc, radius, ticks);
  sound(dim, "ganesha_sweep", up(loc, 3), 0.7, 0.75);
}

/** @param {Dimension} dim @param {Vector3} loc @param {number} radius */
export function slam(dim, loc, radius) {
  sound(dim, "ganesha_slam", loc);
  breakGround(dim, loc, radius * 0.8, "ganesha_crack", 0.8);
}

/** Someone who is led back leaves a trace. @param {Dimension} dim @param {Vector3} loc */
export function heldBack(dim, loc) {
  dust(dim, loc, 0.4, 0.2);
}

/** Everything it raised goes down again. @param {Dimension} dim @param {Vector3} middle @param {number} radius */
export function gateCloses(dim, middle, radius) {
  sound(dim, "ganesha_rise", middle, 0.8, 1.25);
  for (let i = 0; i < 7; i++) later(1 + i * 2, () => dust(dim, up(at(middle, strewn(i), radius), 1), 0.8, 0.5));
}

/** It goes down on its arms. @param {Dimension} dim @param {Vector3} loc */
export function kneel(dim, loc) {
  sound(dim, "ganesha_crash", loc, 0.9, 1.12);
  sound(dim, "ganesha_hurt", up(loc, 2), 1, 0.75);
  breakGround(dim, loc, 1.8, undefined, 0.8);
}

// ---------------------------------------------------------------- its end

/** The arms let go one by one, the plinth drops, the idol splits, and what is left goes up as ash. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way */
export function fallApart(dim, loc, way) {
  const { arms, each, plinth, split, gone } = K.ruin;
  sound(dim, "ganesha_crumble", up(loc, 1));
  for (let i = 0; i < 8; i++) later(arms + i * each, () => dust(dim, at(loc, turned(way, (i % 2 ? 1 : -1) * (30 + i * 17)), 1.5), 0.5, 0.35));
  later(plinth, () => breakGround(dim, loc, 2, "ganesha_crack", 0.8));
  later(split, () => {
    emit(dim, "ganesha_slab", up(loc, 1), dirVars(turned(way, 90)));
    emit(dim, "ganesha_slab", up(loc, 1), dirVars(turned(way, -90)));
    dust(dim, loc, 1.4, 1);
  });
  later(gone, () => {
    const middle = up(loc, 1);
    sound(dim, "exorcise", middle, 1.25, 0.8);
    emit(dim, "exorcise_ash", middle, { s: 3 });
    extra(dim, "exorcise_wisp", middle, { s: 2.4 });
    emit(dim, "exorcise_spark", up(loc, 1.6), { s: 3 });
  });
}

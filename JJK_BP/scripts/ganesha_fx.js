/**
 * What there is to see and hear of Ganesha. Heavy and slow: the ground breaks in its own colour, gold flakes off it, and where its
 * weight comes down a black star stays for a moment. The one big peak is the moment it tears the air open. The camera shakes for the
 * stamp, for the end of the charge and for a broken seal, for nothing else.
 */
import { GANESHA as K } from "./config.js";
import { at, between, breakGround, dirVars, dist, emit, extra, floorUnder, later, shake, sound, unit, up, viewers, warnLane, warnRing } from "./fx_kit.js";

/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */

/** A direction on the ground, turned from another one: 90 is to its right. @param {Vector3} way @param {number} degrees @returns {Vector3} */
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

/** Its mark, for a moment, where something heavy came down. @param {Dimension} dim @param {Vector3} loc @param {number} s half of its width */
function mark(dim, loc, s) {
  const floor = floorUnder(dim, up(loc, 0.6), 3);
  if (floor) emit(dim, "ganesha_ink", up(floor.at, 0.01), { s });
}

/** Gold leaf comes off. @param {Dimension} dim @param {Vector3} loc @param {number} s @param {number} [share] */
const leaf = (dim, loc, s, share = 1) => extra(dim, "ganesha_leaf", loc, { s, share });

/** The air tears open along an upright line. @param {Dimension} dim @param {Vector3} middle @param {number} s half of its height, nearly */
function tear(dim, middle, s) {
  emit(dim, "ganesha_eye", middle, { s });
  extra(dim, "ganesha_shred", middle);
  extra(dim, "ganesha_shred", up(middle, 1.2 * s));
}

/** The gap snaps shut, and one line of light is left for a blink. @param {Dimension} dim @param {Vector3} middle @param {number} s */
function shut(dim, middle, s) {
  emit(dim, "ganesha_halo", middle, { s });
  extra(dim, "ganesha_shred", middle, { share: 0.7 });
}

/** One of its feet. @param {Dimension} dim @param {Vector3} loc @param {number} s */
function footfall(dim, loc, s) {
  sound(dim, "ganesha_step", loc, 1.3, 0.82);
  breakGround(dim, loc, s, undefined, 0.5);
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

/** A white line behind it, then its hands, then it steps through. @param {Dimension} dim @param {Vector3} loc @param {Vector3} [way] what it looks at */
export function rise(dim, loc, way = NORTH) {
  const door = up(at(loc, way, -0.5), 2.7);
  sound(dim, "ganesha_rise", door);
  for (const tick of [3, 9]) later(tick, () => extra(dim, "ganesha_shred", door, { share: 0.4 }));
  later(15, () => tear(dim, door, 1.4));
  later(39, () => footfall(dim, at(at(loc, way, 0.4), turned(way, -90), 0.5), 1.4));
  later(42, () => leaf(dim, up(loc, 4.4), 1.4));
  later(49, () => footfall(dim, at(at(loc, way, 0.4), turned(way, 90), 0.5), 1.2));
}

/** And back through the same door. @param {Dimension} dim @param {Vector3} loc @param {Vector3} [way] */
export function sink(dim, loc, way = NORTH) {
  const door = up(at(loc, way, -0.5), 2.7);
  later(5, () => {
    sound(dim, "ganesha_eye", door, 0.8, 1.1);
    tear(dim, door, 1.4);
  });
  later(19, () => footfall(dim, at(loc, turned(way, -90), 0.5), 0.9));
  later(26, () => footfall(dim, at(loc, turned(way, 90), 0.5), 0.9));
  later(43, () => {
    sound(dim, "ganesha_slam", door, 0.5, 1.4);
    shut(dim, door, 1.4);
  });
}

/** It puts a foot down on its way. @param {Dimension} dim @param {Vector3} loc */
export function tread(dim, loc) {
  sound(dim, "ganesha_step", loc, 0.7);
  dust(dim, loc, 0.5, 0.35);
}

// ---------------------------------------------------------------- Procession

/** It lowers its head, and the path lies open. @param {Dimension} dim @param {Vector3} from @param {Vector3} way @param {number} long @param {number} width @param {number} ticks */
export function brace(dim, from, way, long, width, ticks) {
  warnLane(dim, from, way, long, width, ticks);
  sound(dim, "ganesha_brace", up(from, 1));
}

/** One foot rakes the ground. @param {Dimension} dim @param {Vector3} from @param {Vector3} way */
export function dig(dim, from, way) {
  dust(dim, at(at(from, turned(way, 90), 0.6), way, -0.7), 0.7, 0.6);
}

/** @param {Dimension} dim @param {Vector3} from @param {Vector3} way */
export function setOff(dim, from, way) {
  sound(dim, "ganesha_charge", up(from, 1));
  breakGround(dim, at(from, way, -1), 1.5, undefined, 0.6);
}

/** What it leaves behind on its way. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way */
export function rush(dim, loc, way) {
  for (const side of [-120, 120]) dust(dim, at(loc, turned(way, side), 1), 0.7, 0.2);
}

/** Somebody stood there. @param {Dimension} dim @param {Vector3} loc */
export function thrown(dim, loc) {
  sound(dim, "ganesha_slam", loc, 1, 1.25);
  breakGround(dim, loc, 0.9, undefined, 0.5);
}

/** The weight goes on without it: at the end of its path it falls on its hands. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way */
export function wedged(dim, loc, way) {
  sound(dim, "ganesha_crash", loc);
  shake(dim, loc, 18, 0.36, 0.4);
  breakGround(dim, loc, 2, "ganesha_crack");
  leaf(dim, up(at(loc, way, -1), 2.6), 1.6);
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
  sound(dim, "ganesha_toll", up(from, 1));
  emit(dim, "ganesha_ring", up(floorUnder(dim, up(from, 1), 4)?.at ?? from, 0.05), { s: reach, life: ticks / 20 });
  mark(dim, from, 2.2);
}

/** The ground answers where the ring is just now. @param {Dimension} dim @param {Vector3} from @param {number} edge */
export function tollDust(dim, from, edge) {
  for (let i = 0; i < 5; i++) dust(dim, at(from, turned(strewn(edge), i * 72), edge), 0.4, 0.15);
}

/** The noose is swung, and a thin line shows where it will fly. @param {Dimension} dim @param {Vector3} from @param {Vector3} way @param {number} long @param {number} width @param {number} ticks */
export function nooseTell(dim, from, way, long, width, ticks) {
  warnLane(dim, from, way, Math.min(16, long), width, ticks);
  sound(dim, "ganesha_rope", up(from, 3));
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
  const blade = at(from, way, reach * 0.62);
  sound(dim, "ganesha_axe", blade);
  breakGround(dim, blade, 1.3, "ganesha_crack", 1);
}

/** @param {Dimension} dim @param {Vector3} from @param {number} radius @param {number} ticks */
export function dropTell(dim, from, radius, ticks) {
  warnRing(dim, from, radius, ticks);
  sound(dim, "ganesha_brace", up(from, 1), 0.9, 1.2);
}

/** Its foot comes down with everything that hangs on it. @param {Dimension} dim @param {Vector3} loc @param {number} radius */
export function drop(dim, loc, radius) {
  sound(dim, "ganesha_crash", loc, 1, 0.88);
  shake(dim, loc, 20, 0.42, 0.5);
  mark(dim, loc, radius);
  breakGround(dim, loc, radius * 0.8, "ganesha_crack", 1);
  for (let i = 0; i < 5; i++) dust(dim, at(loc, strewn(i), radius * 0.7), 1.3, 0.5);
  leaf(dim, up(loc, 3), 1.6, 0.7);
}

// ---------------------------------------------------------------- the Narrow Gate

/** Its hands let everything go, and the ground opens in a circle. @param {Dimension} dim @param {Vector3} middle */
export function gateShut(dim, middle) {
  sound(dim, "ganesha_slam", up(middle, 1), 0.8, 0.7);
  leaf(dim, up(middle, 3), 2);
}

/** It has found the edge, and pulls. @param {Dimension} dim @param {Vector3} gap the middle of the tear */
export function gateOpen(dim, gap) {
  sound(dim, "ganesha_eye", gap);
  tear(dim, gap, 1);
  extra(dim, "ganesha_shred", up(gap, -1));
}

/** While the gap is open, the place itself seems to breathe. @param {Dimension} dim @param {Vector3} middle */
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
  emit(dim, "ganesha_beacon", up(loc, 1.6));
}

/** @param {Dimension} dim @param {Vector3} loc */
export function sealBreaks(dim, loc) {
  sound(dim, "ganesha_seal", loc);
  shake(dim, loc, 16, 0.22, 0.3);
  emit(dim, "ganesha_break", up(loc, 1.1));
  emit(dim, "ganesha_slab", up(loc, 1), dirVars({ x: 0, y: 1, z: 0 }));
  leaf(dim, up(loc, 1.1), 0.8);
}

/** A hand is going to come down there. @param {Dimension} dim @param {Vector3} loc @param {number} radius @param {number} ticks */
export function slamTell(dim, loc, radius, ticks) {
  warnRing(dim, loc, radius, ticks);
  sound(dim, "ganesha_sweep", up(loc, 3), 0.7, 0.75);
}

/** @param {Dimension} dim @param {Vector3} loc @param {number} radius */
export function slam(dim, loc, radius) {
  sound(dim, "ganesha_slam", loc);
  mark(dim, loc, radius);
  breakGround(dim, loc, radius * 0.8, "ganesha_crack", 0.8);
}

/** Someone who is led back leaves a trace. @param {Dimension} dim @param {Vector3} loc */
export function heldBack(dim, loc) {
  dust(dim, loc, 0.4, 0.2);
}

/** Everything it raised goes down again. @param {Dimension} dim @param {Vector3} middle @param {number} radius */
export function gateCloses(dim, middle, radius) {
  sound(dim, "ganesha_slam", middle, 0.8, 0.75);
  for (let i = 0; i < 7; i++) later(1 + i * 2, () => dust(dim, up(at(middle, strewn(i), radius), 1), 0.8, 0.5));
}

/** The tear snaps shut between its hands, and it goes down on them. @param {Dimension} dim @param {Vector3} loc @param {Vector3} [way] */
export function kneel(dim, loc, way = NORTH) {
  sound(dim, "ganesha_hurt", up(loc, 2), 1, 0.75);
  shut(dim, up(at(loc, way, K.gate.eyeAt.ahead), K.gate.eyeAt.up), 1);
  later(8, () => {
    sound(dim, "ganesha_crash", loc, 0.9, 1.12);
    breakGround(dim, loc, 1.8, "ganesha_crack", 0.8);
    leaf(dim, up(loc, 2.6), 1.6);
  });
}

// ---------------------------------------------------------------- its end

/** One thing after the other slips from its hands, it sits down, and then it goes in flakes of gold, from the crown down. Its black stars stay in the air a moment longer. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way */
export function fallApart(dim, loc, way) {
  const { noose, bell, seat, axe: cane, flakes, gone } = K.ruin;
  const spot = (ahead, right) => at(at(loc, way, ahead), turned(way, 90), right);
  later(noose, () => {
    sound(dim, "ganesha_crumble", up(loc, 1)); // from here on it follows the clip by itself
    dust(dim, spot(0.9, -2.1), 0.5, 0.3);
  });
  later(bell, () => dust(dim, spot(1.9, 1.75), 0.6, 0.5));
  later(seat, () => breakGround(dim, loc, 2, "ganesha_crack", 0.8));
  later(cane, () => dust(dim, spot(1, 2.6), 0.6, 0.4));
  for (let i = 0; flakes + i * 5 < gone; i++) {
    later(flakes + i * 5, () => emit(dim, "ganesha_leaf", up(at(loc, strewn(i), 0.4), Math.max(0.5, 2.9 - i * 0.4)), { s: 2.4, lift: 1.6, share: 0.9 }));
  }
  later(flakes + 2, () => emit(dim, "ganesha_mark", up(spot(1.4, 0), 2.3), { s: 0.8 }));
  later(gone - 14, () => {
    emit(dim, "ganesha_mark", up(spot(1, 0), 0.85), { s: 1 });
    sound(dim, "exorcise", up(loc, 1), 1.25, 0.8);
  });
}

/** Effects of the Mimic: splinters of oak, spit, teeth. The one bright thing is an amber glint. Every attack is heard before it lands. */
import { at, breakGround, emit, extra, floorUnder, later, safe, shake, sound, up, warnLane, warnRing } from "./fx_kit.js";

/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("@minecraft/server").Dimension} Dimension */

/** Height of the open mouth, where the tongue comes out, and of the slit under the shut lid, in blocks. */
const MOUTH = 0.8;
const LID = 0.6;

/** Dust in the colour of the floor. @param {Dimension} dim @param {Vector3} loc @param {number} s @param {number} [share] */
function dust(dim, loc, s, share = 1) {
  const floor = floorUnder(dim, loc);
  if (floor) emit(dim, "mimic_puff", floor.at, { ...floor.tint, s, share });
}

/** One block nearer while nobody looks: short, dry, and all you get. @param {Dimension} dim @param {Vector3} loc */
export function scrape(dim, loc) {
  safe(() => {
    sound(dim, "mimic_scrape", loc, 1.1);
    const floor = floorUnder(dim, loc);
    if (floor) extra(dim, "ground_dust", floor.at, { ...floor.tint, s: 0.35, share: 0.35 });
  });
}

/** The lid opens behind somebody's back. @param {Dimension} dim @param {Vector3} loc */
export function creak(dim, loc) {
  safe(() => {
    sound(dim, "mimic_creak", loc, 1.2);
    for (const wait of [3, 8]) later(wait, () => extra(dim, "mimic_breath", up(loc, LID), { s: 1 }));
  });
}

/** It was looking out, and the lid is down again just before somebody has turned round. @param {Dimension} dim @param {Vector3} loc */
export function tock(dim, loc) {
  safe(() => sound(dim, "mimic_tock", loc, 0.8));
}

/** Jaws shut. @param {Dimension} dim @param {Vector3} loc where they meet @param {number} [s] */
export function jaws(dim, loc, s = 1) {
  safe(() => {
    emit(dim, "mimic_chomp", loc, { s, front: 0.6 });
    emit(dim, "mimic_splinter", loc, { s, share: s });
    extra(dim, "mimic_spit", loc, { s });
    sound(dim, "mimic_jaws", loc, 1.2 * s, 1.1 - 0.1 * s);
    shake(dim, loc, 5, 0.12 * s, 0.12);
  });
}

/** It has a hand, and it does not let go. @param {Dimension} dim @param {Vector3} loc */
export function worry(dim, loc) {
  safe(() => {
    sound(dim, "mimic_worry", loc, 0.9);
    emit(dim, "mimic_spit", up(loc, LID), { s: 0.8, share: 0.6 });
    extra(dim, "mimic_splinter", up(loc, LID), { s: 0.6, share: 0.4 });
  });
}

/** Found out. @param {Dimension} dim @param {Vector3} loc */
export function shriek(dim, loc) {
  safe(() => {
    sound(dim, "mimic_shriek", loc, 1.4);
    emit(dim, "mimic_cry", up(loc, 0.8), { s: 1.5, front: 0.7 });
    emit(dim, "mimic_splinter", up(loc, LID), { s: 1 });
    extra(dim, "mimic_spit", up(loc, LID), { s: 1.2 });
  });
}

/** It comes down on its lid. @param {Dimension} dim @param {Vector3} loc */
export function thump(dim, loc) {
  safe(() => {
    sound(dim, "mimic_slam", loc, 1, 0.9);
    dust(dim, loc, 0.9);
    breakGround(dim, loc, 0.7, undefined, 0.35);
  });
}

/** It rocks on its lid like a beetle on its back, and the tongue slaps the floor. @param {Dimension} dim @param {Vector3} loc */
export function flail(dim, loc) {
  safe(() => {
    sound(dim, "mimic_flail", loc, 0.9);
    extra(dim, "mimic_spit", up(loc, 0.4), { s: 0.8, share: 0.6 });
  });
}

/** The villager bursts at the seams. @param {Dimension} dim @param {Vector3} loc */
export function unmask(dim, loc) {
  safe(() => {
    sound(dim, "mimic_rip", loc, 1);
    emit(dim, "mimic_rag", up(loc, 1.1), { s: 1 });
  });
}

/** It swells and takes aim: the lane shows where, and for how long. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way @param {number} length @param {number} width @param {number} ticks */
export function aim(dim, loc, way, length, width, ticks) {
  safe(() => {
    warnLane(dim, loc, way, length, width, ticks);
    sound(dim, "mimic_load", loc, 1.2);
    const mouth = at(up(loc, MOUTH), way, 0.55);
    for (const wait of [1, 6, 11]) later(wait, () => emit(dim, "mimic_glint", mouth, { s: 0.5 + wait * 0.04, front: 0.3 }));
  });
}

/** The tongue is out. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way @param {number} far how far it went @param {boolean} hit */
export function lash(dim, loc, way, far, hit) {
  safe(() => {
    sound(dim, "mimic_lash", at(loc, way, far * 0.4), 1.3);
    const tip = at(up(loc, MOUTH), way, far);
    emit(dim, "mimic_glint", tip, { s: hit ? 1.3 : 0.8, front: 0.4 });
    if (hit) emit(dim, "mimic_spit", tip, { s: 1 });
    for (const share of [0.35, 0.65]) extra(dim, "mimic_spit", at(up(loc, MOUTH), way, far * share), { s: 0.5, share: 0.5 });
  });
}

/** Where the jaws will shut, and when. @param {Dimension} dim @param {Vector3} loc @param {number} radius @param {number} ticks */
export function trap(dim, loc, radius, ticks) {
  safe(() => {
    warnRing(dim, loc, radius, ticks);
    sound(dim, "mimic_creak", loc, 1, 1.5);
  });
}

/** Shut, in a cloud of dust. @param {Dimension} dim @param {Vector3} loc */
export function slam(dim, loc) {
  safe(() => {
    sound(dim, "mimic_slam", loc, 1.3);
    dust(dim, loc, 1.3);
    breakGround(dim, loc, 0.8, undefined, 0.4);
  });
}

/** Three chests on the move. @param {Dimension} dim @param {Vector3} loc */
export function shuffle(dim, loc) {
  safe(() => sound(dim, "mimic_slide", loc, 1.2));
}

/** Behind each of them while they slide. @param {Dimension} dim @param {Vector3} loc */
export function trail(dim, loc) {
  safe(() => {
    const floor = floorUnder(dim, loc);
    if (floor) extra(dim, "mimic_puff", floor.at, { ...floor.tint, s: 0.45, share: 0.3 });
  });
}

/** The real one cannot hold its breath. @param {Dimension} dim @param {Vector3} loc */
export function breathe(dim, loc) {
  safe(() => {
    sound(dim, "mimic_breath", loc, 0.8);
    emit(dim, "mimic_breath", up(loc, LID), { s: 0.9 });
  });
}

/** A copy falls to pieces; there was nothing in it. @param {Dimension} dim @param {Vector3} loc */
export function crumble(dim, loc) {
  safe(() => {
    sound(dim, "mimic_crumble", loc, 1);
    emit(dim, "mimic_splinter", up(loc, 0.4), { s: 1.2 });
    dust(dim, loc, 0.8, 0.7);
  });
}

/** Gone from here, and there again. @param {Dimension} dim @param {Vector3} from @param {Vector3} to */
export function slip(dim, from, to) {
  safe(() => {
    dust(dim, from, 1);
    dust(dim, to, 0.8, 0.7);
  });
}

/** Down goes the emerald. @param {Dimension} dim @param {Vector3} item @param {Vector3} loc */
export function gulp(dim, item, loc) {
  safe(() => {
    sound(dim, "mimic_gulp", loc, 1);
    emit(dim, "mimic_glint", up(item, 0.2), { s: 1.2 });
    emit(dim, "mimic_spit", up(item, 0.2), { s: 0.7, share: 0.6 });
  });
}

/** And up it will not come. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way */
export function cough(dim, loc, way) {
  safe(() => {
    sound(dim, "mimic_choke", loc, 1);
    const mouth = at(up(loc, MOUTH), way, 0.6);
    emit(dim, "mimic_spit", mouth, { s: 1 });
    extra(dim, "mimic_glint", mouth, { s: 0.6, front: 0.3 });
  });
}

/** One more thing it had swallowed. @param {Dimension} dim @param {Vector3} loc */
export function spit(dim, loc) {
  safe(() => {
    sound(dim, "mimic_spit", loc, 0.9);
    emit(dim, "mimic_spit", loc, { s: 0.7, share: 0.6 });
  });
}

/** Daylight: the ground takes it, with one more look round from under the lid. @param {Dimension} dim @param {Vector3} loc */
export function fade(dim, loc) {
  safe(() => {
    sound(dim, "mimic_breath", loc, 0.7, 0.8);
    dust(dim, loc, 0.8, 0.6);
    later(15, () => sound(dim, "mimic_tock", loc, 0.8, 0.85));
    later(17, () => dust(dim, loc, 0.7, 0.5));
  });
}

// @ts-check
/**
 * What Limitless looks and sounds like. One family of shapes for everything: a smooth ball with currents under its skin, rings like ink
 * in water around it, square pixels that hang in the air, light that bends in ribbons. Blue pulls them in, Red throws them out, Purple
 * leaves a dark road behind. Nothing here throws, and nothing here decides anything: limitless.js, infinity.js and domain.js do that.
 */
import { system } from "@minecraft/server";
import { LOOP, MOVES } from "./config.js";
import { after, at, between, breakGround, dirVars, dist, emit, every, extra, floorUnder, frame, hand, later, model, particleLevel, safe, shake, sound, soundTo, unit, up, viewers } from "./fx_kit.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {{ r: number, g: number, b: number }} Colour */

/** @param {number} r @param {number} g @param {number} b @returns {Colour} */
const rgb = (r, g, b) => ({ r, g, b });
const WHITE = rgb(1, 1, 1);
const PALE = rgb(0.76, 0.95, 1);
const WARM = rgb(1, 0.9, 0.62);
const NIGHT = rgb(0.09, 0.03, 0.16);
const ASH = rgb(0.5, 0.55, 0.64);

/** The ball is drawn; everything around it takes its colour from here. */
const BLUE = { ball: "limitless_held_blue", light: rgb(0.42, 0.86, 1), ink: rgb(0.1, 0.56, 0.86), pixel: rgb(0.2, 0.55, 1) };
const RED = { ball: "limitless_held_red", light: rgb(1, 0.52, 0.24), ink: rgb(0.66, 0.05, 0.05), pixel: rgb(1, 0.25, 0.18) };
const PURPLE = { ball: "limitless_held_purple", light: rgb(1, 0.62, 1), ink: rgb(0.68, 0.26, 1), pixel: rgb(0.74, 0.28, 1) };
/** @typedef {typeof BLUE} Tone */

/** Around a spot, anywhere up to `reach` away on the flat. @param {Vector3} p @param {number} reach */
const near = (p, reach) => ({ x: p.x + (Math.random() * 2 - 1) * reach, y: p.y, z: p.z + (Math.random() * 2 - 1) * reach });

/**
 * A ball in somebody's hands or on its way, sent anew every step.
 * @param {Dimension} dim @param {Tone} tone @param {Vector3} place @param {number} s @param {Record<string, number>} [more] a way, a speed, a life
 */
function ball(dim, tone, place, s, more) {
  const f = frame();
  emit(dim, tone.ball, place, { s, f, ...more });
  emit(dim, "limitless_held_halo", place, { s: s * 1.75, f, a: 0.5, ...tone.light, ...more });
  extra(dim, "limitless_held_ink", place, { s: s * 1.9, f, turn: (system.currentTick * 9) % 360, ...tone.ink, ...more });
}

/** Lightning that runs over the ground. @param {Dimension} dim @param {Vector3} place @param {number} s @param {Colour} colour */
function groundLightning(dim, place, s, colour) {
  const floor = floorUnder(dim, up(place, 0.5), 4);
  if (floor) extra(dim, "limitless_lightning", floor.at, { s, ...colour });
}

/** What a blast leaves on the ground. @param {Dimension} dim @param {Vector3} place @param {number} s @param {Colour} colour @param {number} life @param {number} [dark] how large the burnt patch is */
function groundRipples(dim, place, s, colour, life, dark) {
  const floor = floorUnder(dim, up(place, 0.5), 5);
  if (!floor) return;
  if (dark) emit(dim, "limitless_patch", floor.at, { s: dark, life: life * 2.2, ...colour });
  emit(dim, "limitless_ripples", up(floor.at, 0.02), { s, life, ...colour });
}

// ---------------------------------------------------------------- the words of a maximum form

const WORDS = { blue: BLUE, red: RED, purple: PURPLE, domain: { ...PURPLE, light: PALE, ink: rgb(0.5, 0.55, 0.9), pixel: PALE } };
/** @param {Player} player @param {keyof typeof WORDS} key @param {number} ratio how much of it has been said */
export function phrase(player, key, ratio) {
  safe(() => {
    const tone = WORDS[key];
    const dim = player.dimension;
    const feet = up(player.location, 0.08);
    emit(dim, "limitless_word", feet, { s: ratio * 1.6, ...tone.ink });
    extra(dim, "limitless_shine", feet, { s: 1.4 + ratio * 1.6, life: 0.5, a: 0.4, ...tone.light });
    extra(dim, "limitless_rise", feet, { s: ratio * 1.6, ...tone.light });
    sound(dim, "limitless_word", player.location, 0.8, 0.8 + ratio * 0.35);
  });
}

// ---------------------------------------------------------------- Blue

/** @param {Player} player @param {Vector3} point */
export function blueCast(player, point) {
  safe(() => {
    const dim = player.dimension;
    emit(dim, "limitless_star", point, { s: 1.9, ...PALE });
    emit(dim, "limitless_gather", point, { s: 1.5, ...BLUE.light });
    sound(dim, "blue_cast", point, 1);
  });
}

/** Sent anew every step, so that it is gone at once when Red flies into it. @param {Dimension} dim @param {Vector3} point @param {number} ratio 0 at the start of the pull, 1 at its end */
export function blueTick(dim, point, ratio) {
  safe(() => {
    const step = frame();
    const open = Math.min(1, 0.3 + ratio * 6);
    // a little toward whoever looks: what it pulls in would hide it
    ball(dim, BLUE, point, 0.5 * open, { front: 0.9 });
    extra(dim, "limitless_held_ink", point, { s: 1.4 * open, f: (step + 3) % 8, turn: (system.currentTick * -7) % 360, front: 0.9, ...BLUE.ink });
    extra(dim, "limitless_glow", point, { s: 2.3 * open, a: 0.4, front: -0.8, ...BLUE.light });
    const floor = floorUnder(dim, point);
    if (floor) extra(dim, "limitless_shine", floor.at, { s: 3, a: 0.4, ...BLUE.light });
    if (step % 4 === 0) emit(dim, "limitless_ribbon", point, { s: 2.1, life: 0.45, ...BLUE.light });
    extra(dim, "limitless_draw", point, { s: 1.35, ...(step % 2 && floor ? floor.tint : BLUE.pixel) });
    // sent ahead of time, so the last light reaches the middle exactly when the pull ends
    if (ratio >= 0.75 && ratio - LOOP.fast / MOVES.blue.duration < 0.75) emit(dim, "limitless_gather", point, { s: 1.6, ...BLUE.light });
  });
}

/** @param {Dimension} dim @param {Vector3} point */
export function blueCollapse(dim, point) {
  safe(() => {
    emit(dim, "limitless_star", point, { s: 2.7, front: 1, ...PALE });
    emit(dim, "limitless_bubble", point, { s: 2.6, life: 0.5, a: 0.7, ...BLUE.light });
    emit(dim, "limitless_splat", point, { s: 1.1, speed: 6, ...BLUE.pixel });
    groundRipples(dim, point, 2.8, BLUE.light, 0.8);
    breakGround(dim, point, 1.2);
    sound(dim, "blue_collapse", point, 1);
    shake(dim, point, 9, 0.14, 0.2);
  });
}

/** It grows in the raised hand while the words are said. @param {Player} player @param {number} ratio */
export function blueCharge(player, ratio) {
  safe(() => {
    const p = hand(player, 1.2, 0.42, 0.2);
    ball(player.dimension, BLUE, p, 0.08 + 0.16 * ratio);
    extra(player.dimension, "limitless_draw", p, { s: 0.5 + ratio * 0.5, ...BLUE.light });
  });
}

/** The model brings the light and the rings along; this is the moment it opens. @param {Player} player @param {Vector3} point */
export function greatBlue(player, point) {
  safe(() => {
    const dim = player.dimension;
    emit(dim, "limitless_star", point, { s: 5.5, life: 0.4, ...PALE });
    emit(dim, "limitless_dome", point, { s: 6, life: 0.6, a: 0.6, ...BLUE.light });
    emit(dim, "limitless_ray", point, { s: 1.6, ...PALE });
    emit(dim, "limitless_gather", point, { s: 3.4, ...BLUE.light });
    groundRipples(dim, point, 5.5, BLUE.light, 1);
    sound(dim, "limitless_great_blue", point, 2.5);
    shake(dim, point, 24, 0.3, 0.4);
  });
}

/** @param {Dimension} dim @param {Vector3} point @param {Vector3} moved how far it has come since the last step */
export function greatBlueTick(dim, point, moved) {
  safe(() => {
    // the heart is sent from here: it has to stand in front of whoever hangs in it. It goes on the way the whole thing is going
    const pace = Math.hypot(moved.x, moved.y, moved.z);
    emit(dim, "limitless_core", point, { s: 1.5, front: 1.5, life: 0.15, ...dirVars(unit(moved)), speed: (pace * 20) / LOOP.fast, ...rgb(0.9, 0.99, 1) });
    const floor = floorUnder(dim, point, 6);
    const step = frame();
    // the ground comes up in pieces, whatever it is made of
    emit(dim, "limitless_draw", point, { s: 2.4, ...(step % 2 && floor ? floor.tint : BLUE.light) });
    if (step % 4 === 0) extra(dim, "limitless_ribbon", point, { s: 6, life: 0.5, a: 0.5, ...PALE });
    if (step % 4 === 2) extra(dim, "limitless_gather", point, { s: 3, ...PALE });
    if (!floor) return;
    if (step % 2 === 0) emit(dim, "limitless_shine", floor.at, { s: 5.5, life: 0.35, a: 0.4, ...BLUE.light });
    if (step % 4 === 1) breakGround(dim, near(floor.at, 2.5), 1, undefined, 0.35);
    if (step % 8 === 3) extra(dim, "limitless_lightning", near(floor.at, 1.5), { s: 3.4, ...PALE });
  });
}

/** @param {Dimension} dim @param {Vector3} point */
export function greatBlueEnd(dim, point) {
  safe(() => {
    emit(dim, "limitless_star", point, { s: 7, life: 0.45, ...PALE });
    emit(dim, "limitless_dome", point, { s: 5.6, life: 0.7, a: 0.9, ...BLUE.light });
    emit(dim, "limitless_ray", point, { s: 2.2, ...PALE });
    emit(dim, "limitless_splat", point, { s: 2.2, speed: 11, ...BLUE.pixel });
    extra(dim, "limitless_splat", point, { s: 2.6, speed: 7, ...PALE });
    groundRipples(dim, point, 6, BLUE.light, 1.3, 4);
    breakGround(dim, point, 2.4);
    sound(dim, "limitless_great_blue_end", point, 3);
    shake(dim, point, 26, 0.45, 0.45);
  });
}

/** Two places that were far apart are one for a moment. @param {Dimension} dim @param {Vector3} from @param {Vector3} to */
export function warp(dim, from, to) {
  safe(() => {
    const a = up(from, 1);
    const b = up(to, 1);
    emit(dim, "limitless_ink", a, { s: 1.1, life: 0.3, front: 0.5, ...BLUE.ink });
    emit(dim, "limitless_gather", a, { s: 0.9, ...BLUE.light });
    extra(dim, "limitless_splat", a, { s: 0.8, speed: 1.5, ...BLUE.pixel });
    sound(dim, "warp", b, 0.9);
    later(2, () => {
      emit(dim, "limitless_star", b, { s: 1.7, front: 0.5, ...PALE });
      emit(dim, "limitless_ink", b, { s: 1.3, life: 0.3, front: 0.5, ...BLUE.ink });
      groundRipples(dim, b, 1.9, BLUE.light, 0.6);
      extra(dim, "limitless_splat", b, { s: 0.9, speed: 3, ...BLUE.pixel });
    });
  });
}

// ---------------------------------------------------------------- Red

/** @param {Player} player */
const redHand = (player) => hand(player, 1.3, 0.48);

/** Compressed, held back. @param {Player} player @param {number} ratio @param {boolean} great */
export function redCharge(player, ratio, great) {
  safe(() => {
    const dim = player.dimension;
    const p = redHand(player);
    const s = great ? 0.08 + 0.12 * ratio : 0.08 + 0.06 * ratio;
    ball(dim, RED, p, s);
    // at the very end it is too bright to have a colour
    if (ratio > 0.75) emit(dim, "limitless_glow", p, { s: s * 2.6, a: (ratio - 0.75) * 3.6, ...WARM });
    if (every(player, "redGather", 6)) {
      emit(dim, "limitless_gather", p, { s: 0.55 + s, ...RED.light });
      sound(dim, "red_charge", p, 0.8);
    }
    extra(dim, "limitless_splat", p, { s: great ? 1 : 0.6, speed: great ? 2.4 : 1.3, share: 0.5, ...(frame() % 2 ? RED.light : RED.pixel) });
    if (!great) return;
    const ahead = at(player.location, player.getViewDirection(), 1.5 + Math.random() * 5);
    groundLightning(dim, near({ ...ahead, y: player.location.y }, 1.5), 1.2 + ratio * 1.6, RED.light);
    if (frame() % 3 === 0) extra(dim, "limitless_splat", up(near(player.location, 4), 1.6), { s: 1.8, speed: 0.8, share: 0.5, ...ASH });
  });
}

/** @param {Player} player @param {Vector3} dir @param {boolean} great */
export function redRelease(player, dir, great) {
  safe(() => {
    const dim = player.dimension;
    const p = redHand(player);
    emit(dim, "limitless_star", p, { s: great ? 1.5 : 0.32, life: 0.22, ...WARM });
    emit(dim, "limitless_splat", at(p, unit(dir), 1.2), { s: great ? 1.2 : 0.45, speed: great ? 5 : 2.4, share: great ? 1 : 0.6, ...RED.pixel });
    sound(dim, great ? "limitless_great_red_release" : "red_release", p, great ? 1.6 : 1);
    shake(dim, p, great ? 8 : 3, great ? 0.3 : 0.1, great ? 0.25 : 0.12);
    // the world goes dark for a moment, for the caster only, and never on Low
    if (great && particleLevel(player).mult >= 0.5) player.camera.fade({ fadeColor: { red: 0.14, green: 0.01, blue: 0.02 }, fadeTime: { fadeInTime: 0, holdTime: 0.06, fadeOutTime: 0.22 } });
  });
}

/**
 * One stretch of the flight. Sent every step, so the ball is always where Red really is.
 * @param {Player} player @param {Vector3} from @param {Vector3} to @param {number} ticks @param {boolean} great
 */
export function redFlight(player, from, to, ticks, great) {
  safe(() => {
    const dim = player.dimension;
    // the first stretch leaves the hand, not the eyes
    const start = dist(from, player.getHeadLocation()) < 0.5 ? redHand(player) : from;
    const far = dist(start, to);
    if (far < 0.4) return;
    const d = unit(between(start, to));
    // one tick longer than the step: the next stretch takes over in flight, without a gap
    const way = { ...dirVars(d), life: (ticks + 1) / 20, speed: (far * 20) / ticks };
    const s = great ? 0.75 : 0.32;
    ball(dim, RED, start, s, way);
    extra(dim, "limitless_glow", start, { s: s * 3.4, a: 0.55, front: -0.6, ...way, ...RED.light });
    const middle = at(start, d, far / 2);
    extra(dim, "limitless_splat", middle, { s: great ? 1.5 : 0.7, speed: great ? 2.6 : 1.2, share: great ? 1 : 0.6, ...(frame() % 2 ? RED.light : RED.pixel) });
    if (great) groundLightning(dim, middle, 2.6, RED.light);
  });
}

/** @param {Dimension} dim @param {Vector3} point */
export function redImpact(dim, point) {
  safe(() => {
    emit(dim, "limitless_glow", point, { s: 2.6, a: 1, life: 0.14, ...WARM });
    emit(dim, "limitless_star", point, { s: 3.6, front: 0.8, ...WARM });
    emit(dim, "limitless_bubble", point, { s: 3, life: 0.5, a: 0.8, ...WARM });
    emit(dim, "limitless_ray", point, { s: 1.1, ...WARM });
    emit(dim, "limitless_splat", point, { share: 0.5, s: 1.4, speed: 8, ...RED.pixel });
    extra(dim, "limitless_splat", point, { s: 1.6, speed: 5, share: 0.4, ...RED.light });
    groundRipples(dim, point, 3.4, RED.light, 0.9, 2.3);
    groundLightning(dim, point, 3, WARM);
    breakGround(dim, point, 1.6);
    sound(dim, "red_impact", point, 1.4);
    shake(dim, point, 12, 0.24, 0.28);
  });
}

/** @param {Dimension} dim @param {Vector3} point */
export function greatRed(dim, point) {
  safe(() => {
    const { radius } = MOVES.red.maximum;
    emit(dim, "limitless_glow", point, { s: 6.5, a: 1, life: 0.18, ...WHITE });
    emit(dim, "limitless_star", point, { s: 9, life: 0.5, ...WHITE });
    emit(dim, "limitless_fan", point, { s: 12, life: 0.7, a: 0.8, ...RED.light });
    emit(dim, "limitless_ray", point, { s: 3, ...WHITE });
    emit(dim, "limitless_dome", point, { s: radius, life: 0.8, a: 0.95, ...WARM });
    emit(dim, "limitless_wash", point, { s: radius * 1.3, life: 1.2, a: 0.5, ...RED.light });
    groundRipples(dim, point, radius * 1.15, RED.light, 1.9, radius * 0.7);
    for (const [ticks, colour, speed] of /** @type {const} */ ([[0, RED.pixel, 13], [2, RED.light, 9], [4, ASH, 6]])) {
      after(ticks, () => emit(dim, "limitless_splat", point, { s: 2.6, speed, ...colour }));
    }
    later(3, () => {
      emit(dim, "limitless_dome", point, { s: radius * 1.25, life: 1, a: 0.6, ...RED.light });
      extra(dim, "limitless_ribbon", point, { s: 5.5, life: 0.9, a: 0.8, ...rgb(1, 0.8, 0.86) });
    });
    for (let i = 0; i < 9; i++) later(2 + i * 4, () => groundLightning(dim, near(point, radius * 0.6), 3.4 - i * 0.22, i % 2 ? WARM : RED.light));
    breakGround(dim, point, 3.4);
    sound(dim, "limitless_great_red", point, 5);
    shake(dim, point, 40, 0.6, 0.6);
    tint(dim, point, "red", 26, 26);
  });
}

// ---------------------------------------------------------------- Hollow Purple

/** How far ahead of the eyes and how far to each side the two balls stand, and how large they are. */
const PAIR = { ahead: 1.8, apart: 1.15, drop: 0.32, small: 0.17, big: 0.27 };
const GREAT_PAIR = { ahead: 5, apart: 3.7, drop: -0.3, small: 0.5, big: 0.95 };

/** Blue on the left, Red on the right, slowly toward each other. @param {Player} player @param {number} ratio @param {boolean} great */
export function purpleCharge(player, ratio, great) {
  safe(() => {
    const dim = player.dimension;
    const { ahead, apart, drop, small, big } = great ? GREAT_PAIR : PAIR;
    if (every(player, "purpleSound", 70)) sound(dim, great ? "limitless_great_purple_charge" : "purple_charge", player.getHeadLocation(), great ? 1.6 : 1);
    const r = Math.min(1, Math.max(0, ratio));
    if (r >= 1) return;
    const gap = apart * (1 - r ** 2.2) + 0.12;
    const s = small + (big - small) * Math.min(1, r * 1.6);
    const left = hand(player, ahead, -gap, drop - 0.12 * gap * Math.sin(r * 9));
    const right = hand(player, ahead, gap, drop + 0.12 * gap * Math.sin(r * 9));
    if (r === 0) {
      for (const [place, tone] of /** @type {const} */ ([[left, BLUE], [right, RED]])) {
        emit(dim, "limitless_star", place, { s: great ? 3 : 0.7, life: 0.4, ...WHITE });
        if (!great) continue;
        emit(dim, "limitless_fan", place, { s: 5, life: 0.8, ...tone.light });
        groundRipples(dim, place, 4, tone.light, 1.1);
      }
    }
    ball(dim, BLUE, left, s);
    ball(dim, RED, right, s);
    const step = frame();
    const way = unit(between(left, right));
    if (r > 0.12) emit(dim, "limitless_bolt", at(left, way, gap), { ...dirVars(way), s: gap, ...(step % 2 ? WHITE : PURPLE.light) });
    // they live for a second, so one side at a time is enough
    const share = great ? 0.8 : 0.25;
    if (step % 2) extra(dim, "limitless_splat", left, { s: s * 3, speed: s * 5, share, ...(step % 4 === 1 ? BLUE.pixel : PALE) });
    else extra(dim, "limitless_splat", right, { s: s * 3, speed: s * 5, share, ...(step % 4 ? RED.pixel : RED.light) });
    if (great && step % 2 === 0) {
      groundLightning(dim, left, 2, BLUE.light);
      groundLightning(dim, right, 2, RED.light);
    }
  });
}

/** They are one, and it is dark for a moment; then it grows. @param {Player} player @param {number} ticks until it is let go @param {boolean} great */
export function purpleMerge(player, ticks, great) {
  safe(() => {
    if (!every(player, "purpleMerge", 10)) return;
    const { ahead, drop } = great ? GREAT_PAIR : PAIR;
    const dim = player.dimension;
    const place = () => hand(player, ahead, 0, drop);
    const p = place();
    const most = great ? 2 : 0.55;
    emit(dim, "limitless_dark", p, { s: most * 2.6, life: 0.4, a: 0.9, ...NIGHT });
    emit(dim, "limitless_gather", p, { s: most * 1.6, ...PURPLE.light });
    sound(dim, "purple_merge", p, great ? 1.4 : 0.9);
    if (great) tint(dim, p, "purple", 30, ticks + 34);
    for (let t = 2; t < ticks; t += LOOP.fast) {
      later(t, () => {
        if (!player.isValid) return;
        const grown = (t / ticks) ** 1.5;
        const here = place();
        ball(dim, PURPLE, here, 0.06 + most * grown);
        emit(dim, "limitless_glow", here, { s: most * 2.8 * grown, a: 0.45, ...PURPLE.light });
        if (great) {
          groundLightning(dim, near(here, 2), 2.6, WHITE);
          extra(dim, "limitless_splat", here, { s: 2.4, speed: 5, share: 0.4, ...(t % 4 ? BLUE.pixel : RED.pixel) });
        }
      });
    }
    later(Math.min(3, ticks - 1), () => {
      emit(dim, "limitless_star", place(), { s: most * 2.4, life: 0.4, ...WHITE });
      if (great) emit(dim, "limitless_fan", place(), { s: 9, life: 0.8, ...PURPLE.light });
    });
  });
}

/**
 * The ball races off and leaves a dark road with burning edges.
 * @param {Dimension} dim @param {Vector3} from @param {Vector3} dir @param {number} length @param {boolean} great
 */
export function purpleBeam(dim, from, dir, length, great) {
  safe(() => {
    const d = unit(dir);
    const { speed } = great ? MOVES.purple.maximum : MOVES.purple;
    const s = great ? 2.9 : 1.5;
    const start = Math.min(great ? GREAT_PAIR.ahead : 2.2, length * 0.5); // past the eyes, so the caster still sees the crosshair
    const way = dirVars(d);
    const mouth = at(from, d, start);
    const flight = (length - start) / speed; // ticks
    const fly = { ...way, speed: speed * 20, life: Math.max(0.05, flight / 20) };
    emit(dim, "limitless_star", mouth, { s: s * 1.5, ...WHITE });
    emit(dim, "limitless_glow", mouth, { s: s * 2.7, a: 0.7, ...fly, ...PURPLE.light });
    emit(dim, "limitless_ball_purple", mouth, { s, ...fly });
    emit(dim, "limitless_halo", mouth, { s: s * 1.6, a: 0.7, ...fly, ...PURPLE.light });
    extra(dim, "limitless_ink", mouth, { s: s * 1.75, ...fly, ...PURPLE.ink });
    sound(dim, great ? "limitless_great_purple" : "purple_beam", from, great ? 4 : 2);
    shake(dim, from, great ? 40 : 16, great ? 0.6 : 0.32, great ? 0.7 : 0.45);

    const piece = s * 2.2; // blocks of the road at once
    const count = Math.max(1, Math.min(12, Math.ceil((length - start) / piece)));
    const flat = unit({ x: d.x, y: 0, z: d.z });
    for (let i = 0; i < count; i++) {
      const c = at(mouth, d, piece * (i + 0.5));
      after(Math.floor((i * piece) / speed), () => {
        const white = i % 2 ? WHITE : PURPLE.light;
        extra(dim, "limitless_bolt", near(c, s * 0.5), { ...way, s: piece * 0.6, ...white });
        if (great || i % 2) extra(dim, "limitless_splat", c, { s: s * 0.9, speed: s * 2.4, share: 0.4, ...[PURPLE.pixel, BLUE.pixel, RED.pixel][i % 3] });
        const floor = floorUnder(dim, c, Math.ceil(s) + 1);
        if (!floor) return;
        const road = { dx: flat.x, dz: flat.z, l: piece, w: s * 0.95 };
        emit(dim, "limitless_patch", floor.at, { s: s * 1.5, life: great ? 4 : 2.2, ...PURPLE.pixel });
        emit(dim, "limitless_shine", up(floor.at, 0.02), { s: s * 1.7, life: 0.5, a: 0.5, ...PURPLE.light });
        emit(dim, "limitless_spike", floor.at, { ...road, s: s * 0.5, ...PURPLE.light });
        if (great) extra(dim, "limitless_ripples", up(floor.at, 0.03), { s: s * 1.5, life: 1.4, a: 0.6, ...PURPLE.pixel });
        if (i % 2) groundLightning(dim, c, s, WHITE);
        if (i % (great ? 2 : 3) === 1) breakGround(dim, c, s * 0.8, undefined, 0.3);
      });
    }
    after(Math.ceil(flight), () => purpleEnd(dim, at(from, d, length - 0.4), s, great));
  });
}

/** @param {Dimension} dim @param {Vector3} end @param {number} s @param {boolean} great */
function purpleEnd(dim, end, s, great) {
  emit(dim, "limitless_star", end, { s: s * 2.6, life: 0.45, ...WHITE });
  if (great) emit(dim, "limitless_fan", end, { s: s * 4, life: 0.7, ...PURPLE.light });
  emit(dim, "limitless_dome", end, { s: s * 2, life: 0.7, a: 0.9, ...PURPLE.light });
  emit(dim, "limitless_ray", end, { s: s * 0.9, ...PURPLE.light });
  emit(dim, "limitless_splat", end, { s, speed: s * 4.5, share: great ? 1 : 0.6, ...PURPLE.pixel });
  if (great) extra(dim, "limitless_splat", end, { s, speed: s * 3, ...WHITE });
  groundRipples(dim, end, s * 2.2, PURPLE.light, 1.4, s * 1.5);
  breakGround(dim, end, s * 1.3, undefined, 0.5);
  sound(dim, "purple_end", end, great ? 4 : 2, great ? 0.8 : 1);
  shake(dim, end, s * 9, 0.3, 0.3);
}

/** Red has flown into a Blue that was still there: it goes off in every direction. @param {Dimension} dim @param {Vector3} point @param {number} radius */
export function unlimited(dim, point, radius) {
  safe(() => {
    emit(dim, "limitless_dark", point, { s: radius * 0.8, life: 0.35, a: 0.95, ...NIGHT });
    emit(dim, "limitless_gather", point, { s: 3.4, ...PURPLE.light });
    emit(dim, "limitless_bolt", point, { dx: 1, dy: 0.2, dz: 0.3, s: 4, ...WHITE });
    tint(dim, point, "purple", 34, 34);
    sound(dim, "limitless_unlimited", point, 5);
    later(2, () => {
      emit(dim, "limitless_star", point, { s: radius * 1.35, life: 0.55, ...WHITE });
      emit(dim, "limitless_fan", point, { s: radius * 1.7, life: 0.9, ...PURPLE.light });
      emit(dim, "limitless_ball_purple", point, { s: radius * 0.42, life: 0.5 });
      emit(dim, "limitless_glow", point, { s: radius * 1.1, a: 0.8, life: 0.5, ...PURPLE.light });
      emit(dim, "limitless_dome", point, { s: radius, life: 0.9, a: 0.9, ...PURPLE.light });
      emit(dim, "limitless_ray", point, { s: 3.2, ...WHITE });
      groundRipples(dim, point, radius * 1.15, PURPLE.light, 2, radius * 0.75);
      for (const { pixel } of [PURPLE, BLUE, RED]) emit(dim, "limitless_splat", point, { s: 2.8, speed: 12, ...pixel });
      breakGround(dim, point, 3.4);
      shake(dim, point, 44, 0.7, 0.7);
    });
    later(6, () => {
      emit(dim, "limitless_dome", point, { s: radius * 1.3, life: 1, a: 0.6, ...PURPLE.pixel });
      extra(dim, "limitless_ribbon", point, { s: radius * 0.7, life: 0.9, a: 0.8, ...PURPLE.light });
    });
    for (let i = 0; i < 9; i++) later(3 + i * 4, () => groundLightning(dim, near(point, radius * 0.6), 3.6 - i * 0.22, i % 2 ? WHITE : PURPLE.light));
  });
}

// ---------------------------------------------------------------- Infinity. Only seen when something touches it

/** @param {Player} player */
export function infinityOn(player) {
  safe(() => {
    emit(player.dimension, "infinity_on", up(player.location, 0.1));
    emit(player.dimension, "infinity_shell", up(player.location, 0.95));
    sound(player.dimension, "infinity_on", player.location, 0.7);
  });
}

/** @param {Player} player */
export function infinityOff(player) {
  safe(() => {
    emit(player.dimension, "infinity_off", up(player.location, 0.1));
    sound(player.dimension, "infinity_off", player.location, 0.6);
  });
}

/** @param {Player} player */
export function infinityHum(player) {
  safe(() => {
    if (every(player, "infMote", 30)) extra(player.dimension, "infinity_mote", up(player.location, 0.4 + Math.random() * 1.2));
    if (every(player, "infHum", 84)) soundTo(player, "infinity_hum", 0.22);
  });
}

/** Still-water rings where the attack stopped, turned to face where it came from. @param {Player} player @param {Vector3} fromLoc */
export function infinityBlock(player, fromLoc) {
  // system.run: may be reached from a before-event, where the world is read-only
  system.run(() =>
    safe(() => {
      if (!player.isValid || !every(player, "infBlock", 3)) return;
      const dim = player.dimension;
      const chest = up(player.location, 1.25);
      const d = unit({ x: fromLoc.x - chest.x, y: (fromLoc.y + 0.9 - chest.y) * 0.6, z: fromLoc.z - chest.z });
      const p = at(chest, d, 1.25);
      emit(dim, "infinity_glint", p, { s: 1.3 });
      emit(dim, "infinity_ripple", p, { ...dirVars(d), s: 1 });
      sound(dim, "infinity_block", p, 0.9);
    }),
  );
}

/** Something in flight begins to run out of road. @param {Player} player @param {Vector3} loc */
export function infinityCatch(player, loc) {
  safe(() => {
    emit(player.dimension, "infinity_ripple", loc, { ...dirVars(unit(between(up(player.location, 1.2), loc))), s: 0.45 });
    if (every(player, "infCatch", 4)) sound(player.dimension, "infinity_catch", loc, 0.6);
  });
}

/** It hangs in the air, close enough to touch. @param {Player} player @param {Vector3} loc */
export function infinityHold(player, loc) {
  safe(() => {
    emit(player.dimension, "infinity_lens", loc, { s: 1, life: 1.6 });
    extra(player.dimension, "infinity_glint", loc, { s: 0.7 });
    if (every(player, "infHold", 4)) sound(player.dimension, "infinity_catch", loc, 0.45, 1.3);
  });
}

/** A held thing that never had any weight goes out. @param {Dimension} dim @param {Vector3} loc */
export function infinityFizzle(dim, loc) {
  safe(() => {
    emit(dim, "infinity_dust", loc);
    extra(dim, "infinity_glint", loc, { s: 1 });
    sound(dim, "infinity_fizzle", loc, 0.6);
  });
}

/** An enemy leans on the space around the caster and gets no closer. @param {Player} player @param {Vector3} loc */
export function infinityPress(player, loc) {
  safe(() => {
    if (!every(player, "infPress", 9)) return;
    const chest = up(player.location, 1.1);
    const d = unit({ x: loc.x - chest.x, y: (loc.y - chest.y) * 0.5, z: loc.z - chest.z });
    const p = at(chest, d, Math.min(1.6, Math.max(1, dist(chest, loc) - 0.6)));
    emit(player.dimension, "infinity_ripple", p, { ...dirVars(d), s: 0.75 });
  });
}

/** It is pushed outwards: a shell of clear air that grows and takes everybody along. @param {Player} player @param {number} radius @param {number} ticks @param {boolean} great */
export function widen(player, radius, ticks, great) {
  safe(() => {
    const dim = player.dimension;
    const life = ticks / 20;
    const chest = up(player.location, 1);
    emit(dim, "limitless_dome", chest, { s: radius, life, a: 0.75, ...PALE });
    later(3, () => emit(dim, "limitless_dome", up(player.location, 1), { s: radius * 0.8, life, a: 0.45, ...WHITE }));
    emit(dim, "limitless_ribbon", chest, { s: radius * 0.75, life: life * 0.8, a: 0.7, ...PALE });
    groundRipples(dim, player.location, radius, PALE, life);
    if (great) {
      emit(dim, "limitless_star", chest, { s: 4, front: 0.8, ...PALE });
      emit(dim, "limitless_ray", chest, { s: 2, ...PALE });
      breakGround(dim, player.location, 2);
    }
    sound(dim, "limitless_wide", player.location, great ? 2 : 1.2, great ? 0.85 : 1);
    shake(dim, player.location, radius * 1.6, great ? 0.35 : 0.16, 0.3);
  });
}

/** Pressed against something solid, with nowhere left to go. @param {Dimension} dim @param {Vector3} point @param {Vector3} dir the way it is pushed */
export function crushed(dim, point, dir) {
  safe(() => {
    const d = unit(dir);
    emit(dim, "limitless_crack", at(point, d, 0.55), { ...dirVars(d), s: 1.5, ...PALE });
    emit(dim, "infinity_ripple", at(point, d, -0.6), { ...dirVars(d), s: 1.1 });
    extra(dim, "limitless_splat", point, { s: 0.7, speed: 2, share: 0.6, ...ASH });
    sound(dim, "infinity_block", point, 1.1, 0.75);
  });
}

// ---------------------------------------------------------------- the domain

/** The shell closes. @param {Player} player @param {Vector3} centre @param {number} ticks */
export function voidOpen(player, centre, ticks) {
  if (!player.isValid) return { remove() {}, move() {} };
  const dim = player.dimension;
  const ground = floorUnder(dim, up(centre, 0.3), 5)?.at ?? centre;
  safe(() => {
    emit(dim, "limitless_star", up(centre, 1), { s: 5, life: 0.5, front: 0.8, ...PALE });
    emit(dim, "limitless_word", up(centre, 0.08), { s: 6, ...WORDS.domain.ink });
    sound(dim, "limitless_void_open", centre, 3);
    shake(dim, centre, 20, 0.35, 0.6);
    // while the paint runs down, drops let go of its rim, wherever that is by now
    for (let tick = 5; tick < 20; tick += 2) {
      const run = tick / PAINT.closes;
      const angle = run * run * (3 - 2 * run) * PAINT.steep;
      later(tick, () => safe(() => drip(dim, { ...centre, y: ground.y }, PAINT.radius * Math.sin(angle) - 0.4, PAINT.radius * Math.cos(angle) - 0.5)));
    }
  });
  // the black hole hangs where the caster was looking
  return model(dim, "jjk:void", { x: centre.x, y: ground.y - 0.03, z: centre.z }, player.getRotation().y);
}

/** Black, thick and wet: ticks until it is closed, ticks it needs to run off, how far round it has come by then, the size of the dome, and how fast a drop falls. */
export const PAINT = { closes: 34, opens: 26, steep: 2.9, radius: 13, fall: 14 };
const WET = rgb(0.62, 0.66, 0.8);
/** A drop lets go of the dark and leaves a ring where it lands. @param {Dimension} dim @param {Vector3} floor @param {number} out @param {number} high */
function drip(dim, floor, out, high) {
  if (high < 1) return;
  const turn = Math.random() * Math.PI * 2;
  const place = { x: floor.x + Math.cos(turn) * out, y: floor.y, z: floor.z + Math.sin(turn) * out };
  const life = Math.sqrt((2 * high) / PAINT.fall);
  emit(dim, "limitless_drop", up(place, high), { s: 1 + Math.random(), life });
  later(Math.round(life * 20), () => safe(() => emit(dim, "limitless_ripples", up(place, 0.14), { s: 1.2, life: 0.9, a: 0.75, ...WET })));
}

/** @param {Dimension} dim @param {Vector3} centre @param {number} radius @param {number} ratio @param {number} ticks how long it lasts */
export function voidTick(dim, centre, radius, ratio, ticks) {
  safe(() => {
    const now = ratio * ticks;
    if (now > PAINT.closes && now < ticks - PAINT.opens && now % 12 < LOOP.fast) {
      // it stays liquid: rings run out from the caster's feet, and now and then something drops from the dark
      const floor = { ...centre, y: floorUnder(dim, up(centre, 0.3), 5)?.at.y ?? centre.y };
      if (now % 48 < LOOP.fast) emit(dim, "limitless_ripples", up(floor, 0.14), { s: 6.5, life: 2.4, a: 0.3, ...WET });
      const out = radius * Math.sqrt(0.03 + 0.8 * Math.random());
      drip(dim, floor, out, Math.min(8, Math.sqrt(radius * radius - out * out) - 0.5));
    }
    if (now >= ticks - PAINT.opens && now < ticks - PAINT.opens + LOOP.fast) sound(dim, "limitless_void_close", centre, 2.5);
    if (system.currentTick % 80 < LOOP.fast && ratio < 0.85) for (const { player, loc } of viewers(dim)) if (dist(loc, centre) < radius) soundTo(player, "limitless_void_hum", 0.5);
  });
}

/** All of it has run off between the caster's feet, or it was broken before its time. @param {Dimension} dim @param {Vector3} centre @param {number} radius @param {boolean} broken */
export function voidClose(dim, centre, radius, broken) {
  safe(() => {
    if (broken) {
      for (const lift of [0, 4]) emit(dim, "limitless_shard", up(centre, lift), { s: radius * (lift ? 0.75 : 0.95) });
      sound(dim, "limitless_void_close", centre, 2.5);
    } else {
      emit(dim, "limitless_ripples", up(centre, 0.12), { s: 3, life: 0.9, a: 0.9, ...WET });
      emit(dim, "limitless_shard", up(centre, 0.2), { s: 1.2 });
    }
  });
}

/** Everything there is to know, all at once. @param {Entity} target @param {number} ticks */
export function overload(target, ticks) {
  const until = system.currentTick + ticks;
  safe(() => {
    emit(target.dimension, "limitless_star", target.getHeadLocation(), { s: 1.5, front: 0.6, ...PALE });
    sound(target.dimension, "limitless_void_mind", target.location, 0.8);
  });
  const pour = () =>
    safe(() => {
      if (!target.isValid || system.currentTick >= until) return;
      const head = target.getHeadLocation();
      emit(target.dimension, "limitless_mind", head, { share: 0.7 });
      extra(target.dimension, "limitless_thought", head);
      later(9, pour);
    });
  pour();
}

// ---------------------------------------------------------------- the sky of whoever is close

const SKIES = ["void", "red", "purple", "palace", "garden"];
/** The fog around one player. @param {Player} player @param {string} name @param {boolean} on */
export function sky(player, name, on) {
  safe(() => player.runCommand(on ? `fog @s push jjk:${name} jjk_${name}` : `fog @s remove jjk_${name}`));
}
/** Leftovers of a session that ended in the middle of it. @param {Player} player */
export function clearSky(player) {
  for (const name of SKIES) sky(player, name, false);
}

/** Until when each player's sky is coloured. Two blasts in a row share one. @type {Map<string, number>} */
const coloured = new Map();
/** A blast this large colours the air for everybody close to it, for a moment. Not on Low. @param {Dimension} dim @param {Vector3} point @param {"red" | "purple"} name @param {number} reach @param {number} ticks */
function tint(dim, point, name, reach, ticks) {
  for (const { player, loc, level } of viewers(dim)) {
    if (level.mult < 0.5 || dist(loc, point) > reach) continue;
    const key = `${player.id} ${name}`;
    const until = system.currentTick + ticks;
    if (!coloured.has(key)) sky(player, name, true);
    coloured.set(key, Math.max(until, coloured.get(key) ?? 0));
    const clear = () =>
      safe(() => {
        const left = (coloured.get(key) ?? 0) - system.currentTick;
        if (left > 0) return later(left, clear);
        if (coloured.delete(key) && player.isValid) sky(player, name, false);
      });
    later(ticks, clear);
  }
}

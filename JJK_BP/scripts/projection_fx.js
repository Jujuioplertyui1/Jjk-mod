/**
 * What Projection Sorcery looks and sounds like: a run drawn by an animator. Pencil figures stand along the way, blue where they are only planned
 * or already past and cream paper where they are now. Whoever is frozen stands in a glass pane with the edges of a film, and a dial counts 3, 2, 1.
 * The pictures are drawn in dev/tools/particles_projection.py. Nothing here changes the game.
 */
import { system } from "@minecraft/server";
import { DOMAINS, LOOP, MOVES } from "./config.js";
import { at, between, blink, breakGround, dirVars, dist, emit, emitEach, every, extra, floorUnder, frame, hand, later, model, safe, shake, sound, soundTo, unit, up, viewers } from "./fx_kit.js";

/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {{ r: number, g: number, b: number }} Tone */

const PAPER = { r: 0.97, g: 0.92, b: 0.8 };
const BLUE = { r: 0.42, g: 0.6, b: 1 };
const GLASS = { r: 0.84, g: 0.93, b: 1 };
const MIST = { r: 0.95, g: 0.97, b: 1 };

const FRAMES = 24;
const TALL = 1.06; // half a drawing, in blocks: a figure is as tall as a player
const SKY = { x: 0, y: 1, z: 0 };
/** Which picture of the sheet is which key drawing. */
const POSE = { waits: 0, palm: 1, kick: 2, slides: 3, leaps: 4, leans: 5, strikes: 6, kneels: 7 };
const BLOWS = [POSE.palm, POSE.kick, POSE.strikes];
/** Pictures of the pane: the flash, a light that slides over the glass, cracks. */
const PANE = { flash: 0, light: 1, clear: 4, cracks: 5, broken: 7 };

const mix = (/** @type {Tone} */ a, /** @type {Tone} */ b, /** @type {number} */ k) => ({ r: a.r + (b.r - a.r) * k, g: a.g + (b.g - a.g) * k, b: a.b + (b.b - a.b) * k });
const flat = (/** @type {Vector3} */ d) => unit({ x: d.x, y: 0, z: d.z });
const round = (/** @type {number} */ turn) => ({ x: Math.cos(turn), y: 0, z: Math.sin(turn) });
const middle = (/** @type {Vector3} */ feet, /** @type {number} */ size) => up(feet, size / 2);

// ---------------------------------------------------------------- the two kinds of pictures

/**
 * A drawing of somebody on the move. Everybody sees the side that is turned to them, and whoever looks along the way sees the back.
 * @param {Dimension} dim @param {Vector3} feet @param {Vector3} dir where the figure is going @param {number} picture
 * @param {{ tone?: Tone, a?: number, life?: number, pose?: boolean, big?: number }} [how]
 */
function draw(dim, feet, dir, picture, { tone = PAPER, a = 1, life = 0.4, pose = false, big = 1 } = {}) {
  const s = TALL * big;
  const place = up(feet, s * 0.94);
  emitEach(dim, place, (eye) => {
    const look = between(eye, place);
    const far = Math.hypot(look.x, look.z);
    if (far < 1.1) return undefined; // it would be right in their eyes
    const right = (dir.z * look.x - dir.x * look.z) / far; // how much of the way runs to the right for them
    const vars = { s, a, life, f: picture % 8, m: right < 0 ? 1 : 0, ...tone };
    if (pose) return ["projection_pose", vars];
    return [Math.abs(right) < 0.42 ? "projection_behind" : "projection_ghost", vars];
  });
}

/** Something flat that stands across a way. Its front is always the side somebody looks at. @param {Dimension} dim @param {string} id @param {Vector3} place @param {Vector3} facing @param {Record<string, number>} vars */
function stand(dim, id, place, facing, vars) {
  emitEach(dim, place, (eye) => {
    const look = between(place, eye);
    const side = look.x * facing.x + look.y * facing.y + look.z * facing.z < 0 ? -1 : 1;
    return [id, { ...vars, dx: facing.x * side, dy: facing.y * side, dz: facing.z * side }];
  });
}

/** The figures along a way, each a little later and a little clearer than the one before. They stand where the runner was a moment ago, never in their eyes. @param {Dimension} dim @param {Vector3[]} places @param {number} count @param {number} ticks @param {number} first which drawing */
function trail(dim, places, count, ticks, first) {
  const last = places.length - 1;
  for (let i = 0; i < count; i++) {
    const k = (i + 0.35) / count;
    const here = Math.round(k * last);
    const dir = flat(between(places[here], places[Math.min(last, here + 1)] === places[here] ? places[last] : places[Math.min(last, here + 1)]));
    const tone = mix(BLUE, PAPER, k * k);
    later(Math.round(k * ticks) + 2, () => draw(dim, places[here], here === last ? flat(between(places[0], places[last])) : dir, first + i, { tone, a: 0.75 + 0.25 * k, life: 0.3 + 0.28 * k }));
  }
}

// ---------------------------------------------------------------- runs

/** Which drawing each player's next run begins with, so that no two look the same. */
let begins = 0;

/** @param {Player} player @param {number} level */
export function speedUp(player, level) {
  safe(() => {
    const feet = up(player.location, 0.1);
    emit(player.dimension, "projection_reel", feet, { s: 0.9 + 0.35 * level, f: 3, life: 0.4, a: 0.8, speed: 420, ...mix(BLUE, PAPER, level / 3) });
    soundTo(player, "projection_step", 0.6, 0.85 + 0.17 * level, 0);
  });
}

/** Their own plan has frozen them. @param {Player} player */
export function stuck(player) {
  safe(() => {
    const chest = up(player.location, 1.2);
    emit(player.dimension, "projection_hit", chest, { s: 1.5, front: 0.7, ...PAPER });
    sound(player.dimension, "projection_stuck", chest, 1.2);
    shake(player.dimension, chest, 4, 0.35, 0.3);
  });
}

/** @param {Player} player @param {Vector3[]} places @param {number} level */
export function run(player, places, level) {
  safe(() => {
    const dim = player.dimension;
    const from = places[0];
    const to = places[places.length - 1];
    const far = dist(from, to);
    const dir = unit(between(from, to));
    begins += 3;
    draw(dim, from, dir, begins, { tone: BLUE, a: 0.75, life: 0.32 });
    trail(dim, places, Math.max(2, Math.min(7, Math.round(far / 1.9))), MOVES.frame_run.ticks, begins + 1);
    emit(dim, "projection_line", up(from, 1), { ...dirVars(dir), s: 1.1, speed: 9 + 3 * level, ...PAPER });
    const floor = floorUnder(dim, up(from, 0.3), 1);
    if (floor) extra(dim, "chips", floor.at, { ...floor.tint, s: 0.45 + 0.1 * level, share: 0.4 });
    if (level > 1) stand(dim, "projection_vapour", up(at(from, dir, 1.2), 1), dir, { s: 0.75 + 0.2 * level, life: 0.35, a: 0.6, ...MIST });
    sound(dim, "projection_run", from, 0.9, 0.94 + 0.09 * level);
  });
}

/** Somebody was on the way. @param {Dimension} dim @param {Vector3} point @param {Vector3} dir */
export function strike(dim, point, dir) {
  safe(() => {
    emit(dim, "projection_hit", point, { s: 1.25, front: 0.7, ...PAPER });
    draw(dim, up(at(point, dir, -0.95), -1), dir, BLOWS[system.currentTick % 3], { pose: true, life: 0.42 });
    extra(dim, "projection_cell", point, { s: 0.9, speed: 2.6, share: 0.7, ...PAPER });
    sound(dim, "projection_hit", point, 1);
  });
}

/** Maximum: a circle of film around whoever stands in the middle. @param {Player} player @param {Vector3} centre @param {number} radius */
export function star(player, centre, radius) {
  safe(() => {
    const { runs, every: pause } = MOVES.frame_run.maximum;
    const floor = floorUnder(player.dimension, up(centre, 0.3), 3)?.at ?? centre;
    emit(player.dimension, "projection_reel", up(floor, 0.05), { s: radius + 1, f: 3, life: (runs * pause) / 20, a: 0.95, speed: 70, ...PAPER });
    sound(player.dimension, "projection_charge", player.location, 0.9, 1.5);
  });
}

// ---------------------------------------------------------------- pictures

/** @param {Player} player */
export function touch(player) {
  safe(() => emit(player.dimension, "projection_line", hand(player, 0.9, 0.25), { ...dirVars(player.getViewDirection()), s: 0.35, speed: 5, share: 0.5, ...PAPER }));
}

/** The shutter closes on them. @param {Dimension} dim @param {Vector3} feet @param {Vector3} facing @param {number} size */
export function freeze(dim, feet, facing, size) {
  safe(() => {
    const body = middle(feet, size);
    emit(dim, "projection_shutter", body, { s: size * 0.6, front: 0.8, ...PAPER });
    glass(dim, feet, facing, size, PANE.flash, 1, 0.12);
    sound(dim, "projection_shutter", body, 1);
  });
}

/** @param {Dimension} dim @param {Vector3} feet @param {Vector3} facing @param {number} size @param {number} f which picture @param {number} [a] @param {number} [life] */
function glass(dim, feet, facing, size, f, a = 1, life = 0.16) {
  // a little before the body, so that the light on the glass lies over it, and as near again behind it: they stand in the film
  stand(dim, "projection_pane", up(at(feet, facing, 0.34), size / 2), facing, { s: size / 2 + 0.08, f, a, life, ...GLASS });
}

/** Every other tick. @param {Dimension} dim @param {Vector3} feet @param {Vector3} facing @param {number} size @param {number} ratio */
export function picture(dim, feet, facing, size, ratio) {
  const light = Math.floor(ratio * 12) % 6;
  glass(dim, feet, facing, size, ratio > 0.86 ? PANE.cracks : light < 3 ? PANE.light + light : PANE.clear);
}

/** It has lasted as long as it can. @param {Dimension} dim @param {Vector3} feet @param {Vector3} facing @param {number} size */
export function pictureOver(dim, feet, facing, size) {
  safe(() => {
    glass(dim, feet, facing, size, PANE.cracks + 1, 0.7, 0.2);
    extra(dim, "projection_cell", middle(feet, size), { s: 0.8, speed: 1.2, ...PAPER });
    sound(dim, "projection_step", feet, 0.7, 0.7);
  });
}

/** A blow, and it is in pieces. @param {Dimension} dim @param {Vector3} feet @param {Vector3} facing @param {number} size */
export function shatter(dim, feet, facing, size) {
  safe(() => {
    const body = middle(feet, size);
    glass(dim, feet, facing, size, PANE.broken, 1, 0.1);
    emit(dim, "projection_shard", body, { ...dirVars(facing), s: size * 0.52, speed: 2.8, ...GLASS });
    emit(dim, "projection_hit", body, { s: size * 0.62, front: 0.8, ...PAPER });
    extra(dim, "projection_cell", body, { s: 1.1, speed: 3, ...PAPER });
    sound(dim, "projection_break", body, 1.2);
    shake(dim, body, 9, 0.22, 0.2);
  });
}

/** @param {Player} player @param {Vector3} dir */
export function kick(player, dir) {
  safe(() => {
    const dim = player.dimension;
    draw(dim, at(player.location, flat(dir), 0.6), dir, POSE.kick, { pose: true, life: 0.35 });
    emit(dim, "projection_line", up(player.location, 1), { ...dirVars(dir), s: 0.8, speed: 13, ...PAPER });
    sound(dim, "projection_run", player.location, 1, 0.72);
  });
}

/** Every other tick while it flies. @param {Dimension} dim @param {Vector3} from @param {Vector3} to @param {Vector3} facing @param {number} size */
export function pictureFlight(dim, from, to, facing, size) {
  safe(() => {
    const way = between(from, to);
    glass(dim, at(from, way, 0.33), facing, size, PANE.clear, 0.3, 0.14);
    glass(dim, at(from, way, 0.67), facing, size, PANE.clear, 0.55, 0.14);
    glass(dim, to, facing, size, PANE.cracks, 1, 0.12);
    extra(dim, "projection_line", middle(to, size), { ...dirVars(unit(way)), s: 0.9, speed: 6, share: 0.5, ...PAPER });
  });
}

/** It has hit something. @param {Dimension} dim @param {Vector3} point @param {number} size */
export function crash(dim, point, size) {
  safe(() => {
    emit(dim, "projection_shard", point, { s: size * 0.4, speed: 5, ...GLASS });
    emit(dim, "projection_hit", point, { s: size * 0.85, front: 0.6, ...PAPER });
    extra(dim, "projection_cell", point, { s: 1.4, speed: 4.5, ...PAPER });
    breakGround(dim, point, 1, undefined, 0.5);
    sound(dim, "projection_break", point, 1.6, 0.8);
    shake(dim, point, 10, 0.35, 0.3);
  });
}

// ---------------------------------------------------------------- the whole scene

/** Where a number stands: before them, over the crosshair. @param {Player} player */
const sign = (player) => at(up(player.location, 2.35), flat(player.getViewDirection()), 2.7);

/** The dial that counts down before a film begins: 3, 2, 1. Every other tick. @param {Player} player @param {number} ratio @param {number} s how large the dial is @param {string} key whose countdown */
function countdown(player, ratio, s, key) {
  const dim = player.dimension;
  const feet = up(player.location, 0.07);
  emit(dim, "projection_dial", feet, { s, f: Math.min(7, Math.floor(((ratio * 3) % 1) * 8)), life: 0.14, turn: 0, ...PAPER });
  const n = Math.min(2, Math.floor(ratio * 3));
  if (!every(player, `${key} ${n}`, 14)) return;
  emit(dim, "projection_digit", sign(player), { s: 0.42, f: n, life: 0.36, ...PAPER });
  sound(dim, "projection_tick", player.location, 0.9, n === 2 ? 1.25 : 1);
}

/** The corners of the picture close in on the place. Every other tick. @param {Player} player @param {number} ratio @param {number} radius */
export function sceneCharge(player, ratio, radius) {
  safe(() => {
    const dim = player.dimension;
    countdown(player, ratio, 1.7, "scene");
    const wide = radius * (1.25 - 0.5 * Math.min(1, ratio * 1.3));
    for (const [x, z, turn] of [[1, -1, 0], [1, 1, 90], [-1, 1, 180], [-1, -1, 270]]) {
      const spot = { x: player.location.x + x * wide, y: player.location.y, z: player.location.z + z * wide };
      emit(dim, "projection_corner", up(floorUnder(dim, up(spot, 1.5), 5)?.at ?? spot, 0.06), { s: 2.2, turn, life: 0.14, ...PAPER });
    }
  });
}

/** One click, and the place is a drum of pictures that has stopped turning. @param {Player} player @param {Vector3} centre @param {number} radius @param {number} ticks */
export function scene(player, centre, radius, ticks) {
  safe(() => {
    const dim = player.dimension;
    const life = ticks / 20;
    sound(dim, "projection_scene", centre, 3);
    emit(dim, "projection_shutter", up(centre, 1.2), { s: 3.2, front: 1.2, ...PAPER });
    draw(dim, centre, flat(player.getViewDirection()), POSE.kneels, { pose: true, life: 0.6 });
    for (const { player: somebody, loc } of viewers(dim)) if (dist(loc, centre) < radius) blink(somebody);
    const half = (Math.PI * radius) / FRAMES;
    for (let i = 0; i < FRAMES; i++) {
      const out = round((i / FRAMES) * Math.PI * 2);
      const spot = at(centre, out, radius);
      const floor = floorUnder(dim, up(spot, 2), 6)?.at ?? spot;
      stand(dim, "projection_film", up(floor, half * 1.25), out, { s: half, h: 1.22, f: i % 8, a: 0.95, life, ...PAPER });
      if (i % 3 === 0) draw(dim, at(floor, out, -0.15), { x: -out.z, y: 0, z: out.x }, i / 3, { tone: BLUE, a: 0.95, life, big: 1.2 });
    }
  });
}

/** Everything in it breaks at once. @param {Dimension} dim @param {Vector3} centre @param {number} radius */
export function sceneBreak(dim, centre, radius) {
  safe(() => {
    sound(dim, "projection_break", centre, 3, 0.7);
    sound(dim, "projection_boom", centre, 1.5, 1.4);
    shake(dim, centre, radius * 1.6, 0.6, 0.5);
    emit(dim, "projection_reel", up(centre, 0.08), { s: radius, f: 3, life: 0.55, a: 0.9, speed: 160, ...PAPER });
    for (let i = 0; i < 8; i++) {
      const out = round((i / 8) * Math.PI * 2);
      emit(dim, "projection_shard", up(at(centre, out, radius * 0.96), 1.8), { dx: -out.x, dy: 0, dz: -out.z, s: 1.7, speed: 3.4, share: 0.45, ...GLASS });
    }
  });
}

// ---------------------------------------------------------------- the missing frame

/** Where the drawings of a great wait stand, in turns from where the player looks: at the edges of the picture and behind, for they need to see who comes. */
const AROUND = [0.165, -0.34, 0.5, -0.165, 0.34];

/** Drawings of what they could do next flicker around them. Every other tick. @param {Player} player @param {number} ratio @param {boolean} great */
export function stance(player, ratio, great) {
  safe(() => {
    const dim = player.dimension;
    const step = Math.round(system.currentTick / LOOP.fast);
    const ahead = flat(player.getViewDirection());
    const side = { x: -ahead.z, y: 0, z: ahead.x };
    if (step % 2 === 0) {
      const count = great ? 3 : 1;
      for (let i = 0; i < count; i++) {
        const turn = great ? AROUND[(step / 2 + i * 2) % AROUND.length] : step % 4 === 0 ? 0.25 : -0.25;
        const out = at(at({ x: 0, y: 0, z: 0 }, ahead, Math.cos(turn * Math.PI * 2)), side, Math.sin(turn * Math.PI * 2));
        draw(dim, at(player.location, out, great ? 1.35 : 0.62), ahead, [POSE.waits, POSE.leans, POSE.slides, POSE.leaps][(step / 2 + i) % 4], { tone: BLUE, a: 0.9, life: 0.22, pose: true });
      }
    }
    emit(dim, "projection_reel", up(player.location, 0.07), { s: great ? 1.9 : 1.3, f: 3, life: 0.16, a: 0.75 - 0.35 * ratio, speed: 0, ...PAPER });
    if (ratio === 0) sound(dim, "projection_charge", player.location, 0.7, great ? 1.1 : 1.7);
  });
}

/** Nobody struck. @param {Player} player */
export function stanceOver(player) {
  safe(() => soundTo(player, "projection_step", 0.6, 0.7));
}

/** The blow goes through an empty frame, and they stand behind whoever struck. @param {Dimension} dim @param {Vector3} from @param {Vector3} to */
export function slip(dim, from, to) {
  safe(() => {
    const way = between(from, to);
    const dir = dist(from, to) > 0.5 ? flat(way) : { x: 0, y: 0, z: 1 };
    stand(dim, "projection_film", up(from, 1.15), dir, { s: 0.95, h: 1.25, f: frame(), a: 1, life: 0.7, ...PAPER });
    draw(dim, from, dir, POSE.leans, { pose: true, life: 0.5, a: 0.8 });
    for (const k of [0.35, 0.68]) draw(dim, at(from, way, k), dir, Math.round(k * 9), { tone: BLUE, a: 0.85, life: 0.3 });
    extra(dim, "projection_cell", up(from, 1), { s: 1.1, speed: 2, ...PAPER });
    emit(dim, "projection_line", up(to, 1), { ...dirVars(dir), s: 0.8, speed: 7, ...PAPER });
    sound(dim, "projection_slip", to, 1.1);
  });
}

// ---------------------------------------------------------------- top speed

/**
 * Twenty-four frames, one behind the other as far as the run will go, and in them the run as it is planned. Every other tick.
 * @param {Player} player @param {Vector3} dir @param {number} far @param {number} ratio @param {boolean} great
 */
export function drawFrames(player, dir, far, ratio, great) {
  safe(() => {
    const dim = player.dimension;
    const step = Math.round(system.currentTick / LOOP.fast);
    const start = up(player.location, 1.2);
    const drawn = Math.min(FRAMES, Math.ceil(ratio * FRAMES * 1.25) + 2);
    const s = great ? 1.2 : 0.95;
    if (ratio === 0) sound(dim, "projection_charge", player.location, great ? 1.6 : 1.2, great ? 0.62 : 1);
    if (!great) countdown(player, ratio, 1.35, "top speed");
    // every other frame each time: with twice the life none of them is ever missing
    for (let i = step % 2; i < drawn; i += 2) {
      const k = i / (FRAMES - 1);
      const place = at(start, dir, 1.7 + (Math.max(4, far) - 1.7) * k);
      stand(dim, "projection_film", place, dir, { s, h: 1.25, f: (step + i) % 8, a: 0.45 + 0.5 * k, life: 0.24, ...mix(PAPER, BLUE, k * 0.6) });
      if (i % 5 === 2) draw(dim, up(place, -1.1), dir, i, { tone: BLUE, a: 0.85, life: 0.22 });
    }
    if (great) laps(player, ratio);
  });
}

const LAPS = 3.4;
/** Building up speed: round and round, until nothing but lines is left of them. @param {Player} player @param {number} ratio */
function laps(player, ratio) {
  const dim = player.dimension;
  for (const back of ratio > 0.55 ? [0, 0.028] : [0]) {
    const k = Math.max(0, ratio - back);
    const turn = k ** 1.7 * LAPS * Math.PI * 2;
    const out = round(turn);
    const wide = 3.1 + 0.6 * k;
    const way = { x: -out.z, y: 0, z: out.x };
    const place = at(player.location, out, wide);
    draw(dim, place, way, Math.round(system.currentTick / LOOP.fast), { tone: mix(PAPER, BLUE, back ? 1 : k * 0.5), a: 1 - 0.25 * k, life: 0.3 });
    if (k > 0.3) emit(dim, "projection_line", up(place, 1), { ...dirVars(way), s: 0.7 + 0.5 * k, speed: 4 + 8 * k, share: 0.6, ...PAPER });
  }
}

/** One more step of a maximum run-up. @param {Player} player @param {number} n 1 to 3 */
export function mach(player, n) {
  safe(() => {
    const dim = player.dimension;
    const { location } = player;
    stand(dim, "projection_vapour", up(location, 0.35 + 0.35 * n), SKY, { s: 2.6 + 0.9 * n, life: 0.55, a: 0.85, ...MIST });
    extra(dim, "projection_mist", up(location, 0.3), { s: 1.4 + 0.4 * n, ...MIST });
    emit(dim, "projection_digit", sign(player), { s: 0.5, f: 3 - n, life: 0.5, ...PAPER });
    sound(dim, "projection_boom", location, 1 + 0.4 * n, 1.75 - 0.2 * n);
    shake(dim, location, 14, 0.12 + 0.12 * n, 0.3);
  });
}

/** @param {Player} player @param {Vector3[]} places @param {boolean} great */
export function topSpeed(player, places, great) {
  safe(() => {
    const dim = player.dimension;
    const from = places[0];
    const last = places.length - 1;
    const dir = unit(between(from, places[last]));
    const { ticks } = MOVES.top_speed;
    begins += 3;
    draw(dim, from, dir, POSE.palm, { pose: true, life: 0.5, a: 0.9 });
    trail(dim, places, Math.max(3, Math.min(great ? 14 : 9, Math.round(last / 4))), ticks, begins);
    for (const [k, wide] of great ? [[0.12, 2.2], [0.4, 2.7], [0.7, 3.3]] : [[0.18, 1.6], [0.6, 2.1]]) {
      const place = places[Math.round(k * last)];
      later(Math.max(1, Math.round(k * ticks)), () => stand(dim, "projection_vapour", up(place, 1.1), dir, { s: wide, life: 0.65, a: 0.95, ...MIST }));
    }
    for (const k of [0, 0.35, 0.7]) later(Math.max(1, Math.round(k * ticks)), () => emit(dim, "projection_line", up(places[Math.round(k * last)], 1), { ...dirVars(dir), s: great ? 1.7 : 1.3, speed: 20, ...PAPER }));
    breakGround(dim, from, great ? 2.2 : 1.4, undefined, 0.6);
    sound(dim, "projection_rush", from, great ? 3 : 2, great ? 0.82 : 1);
    shake(dim, from, 12, great ? 0.6 : 0.35, 0.35);
  });
}

/** The noise arrives after them. @param {Dimension} dim @param {Vector3} point @param {Vector3} dir @param {number} radius @param {boolean} great */
export function boom(dim, point, dir, radius, great) {
  safe(() => {
    stand(dim, "projection_vapour", point, dir, { s: radius * 0.8, life: 0.75, a: 1, ...MIST });
    emit(dim, "projection_hit", point, { s: great ? 3.6 : 2.2, life: 0.36, front: 1, ...PAPER });
    emit(dim, "projection_line", point, { ...dirVars(dir), s: great ? 2.4 : 1.6, speed: 24, ...PAPER });
    extra(dim, "projection_mist", point, { s: great ? 3 : 1.9, ...MIST });
    extra(dim, "projection_cell", point, { s: 1.5, speed: 6, ...PAPER });
    later(2, () => stand(dim, "projection_vapour", at(point, dir, -radius * 0.25), dir, { s: radius * 0.55, life: 0.6, a: 0.8, ...MIST }));
    const floor = floorUnder(dim, point, 4)?.at;
    if (floor) stand(dim, "projection_vapour", up(floor, 0.35), SKY, { s: radius * 1.05, life: 0.7, a: 0.8, ...MIST });
    if (floor && great) emit(dim, "projection_reel", up(floor, 0.1), { s: radius * 0.9, f: 3, life: 1.1, a: 0.95, speed: 340, ...PAPER });
    breakGround(dim, point, great ? 3 : 1.8, undefined, 0.7);
    sound(dim, "projection_boom", point, great ? 5 : 3, great ? 0.78 : 1);
    shake(dim, point, radius * 3, great ? 1.1 : 0.6, great ? 0.8 : 0.45);
  });
}

// ---------------------------------------------------------------- Time Cell Moon Palace

/** Ticks the bands of film need to wind the place shut, until its eye is open, and to run off again at the end. The model in dev/tools/make_projection.py keeps to them. */
export const REEL = { closes: 36, eye: 44, opens: 24 };
/** Where the eye hangs: blocks behind the caster and above the ground. The model keeps to that, too. */
const EYE = { behind: 9.4, high: 4.6 };
const STRIPS = 6; // so many necks are drawn a strip of film each; the cuts are for everybody

/** Where each caster's palace has its eye. @type {Map<string, Vector3>} */
const eyes = new Map();
let stripTick = 0;
let stripCount = 0;

/** With every line of the words the dial goes round once. @param {Player} player @param {string} key @param {number} ratio */
export function leader(player, key, ratio) {
  safe(() => {
    const n = Math.round(ratio * 2) - 1;
    const { chant } = DOMAINS.projection;
    for (let tick = 0; tick < chant / 2; tick += LOOP.fast) {
      later(Math.max(1, tick), () => player.isValid && emit(player.dimension, "projection_dial", up(player.location, 0.07), { s: 1.6 + 1.1 * n, f: Math.floor((tick / (chant / 2)) * 8), life: 0.14, turn: 0, ...PAPER }));
    }
    emit(player.dimension, "projection_digit", sign(player), { s: 0.48, f: n + 1, life: 0.6, ...PAPER });
    sound(player.dimension, "projection_tick", player.location, 1, key ? 0.8 + 0.25 * n : 1);
  });
}

/** @param {Player} player @param {Vector3} centre @param {number} ticks @returns {ReturnType<typeof model>} */
export function palaceOpen(player, centre, ticks) {
  if (!player.isValid) return { remove() {}, move() {} };
  const dim = player.dimension;
  const ground = floorUnder(dim, up(centre, 0.3), 5)?.at ?? centre;
  const back = at({ x: 0, y: 0, z: 0 }, flat(player.getViewDirection()), -1);
  eyes.set(player.id, up(at({ ...centre, y: ground.y }, back, EYE.behind), EYE.high));
  if (eyes.size > 16) for (const id of eyes.keys()) if (id !== player.id && eyes.size > 16) eyes.delete(id);
  safe(() => {
    emit(dim, "projection_shutter", up(centre, 1.2), { s: 4, front: 1, ...PAPER });
    emit(dim, "projection_reel", up(ground, 0.08), { s: 7, f: 3, life: REEL.closes / 20, a: 0.9, speed: 200, ...PAPER });
    sound(dim, "projection_palace_open", centre, 3);
    shake(dim, centre, 20, 0.35, 0.6);
    // the bands come down all around: loose frames fly off them
    for (let tick = 6; tick < REEL.closes; tick += 6) {
      const out = round(tick * 1.9);
      later(tick, () => extra(dim, "projection_cell", up(at(ground, out, 7), 5 - tick / 9), { s: 2.2, speed: 3, ...PAPER }));
    }
    if (ticks > REEL.closes) later(REEL.closes, () => sound(dim, "projection_shutter", centre, 2, 0.6));
  });
  return model(dim, "jjk:palace", { x: centre.x, y: ground.y - 0.03, z: centre.z }, player.getRotation().y);
}

/** @param {Dimension} dim @param {Vector3} centre @param {number} radius @param {number} ratio @param {number} ticks how long it lasts */
export function palaceTick(dim, centre, radius, ratio, ticks) {
  safe(() => {
    const now = ratio * ticks;
    if (now >= ticks - REEL.opens && now < ticks - REEL.opens + LOOP.fast) sound(dim, "projection_palace_close", centre, 2.5);
    if (system.currentTick % 80 < LOOP.fast && ratio < 0.85) for (const { player, loc } of viewers(dim)) if (dist(loc, centre) < radius) soundTo(player, "projection_palace_hum", 0.7);
  });
}

/** @param {Dimension} dim @param {Vector3} centre @param {number} radius @param {boolean} broken before its time */
export function palaceClose(dim, centre, radius, broken) {
  safe(() => {
    if (!broken) return;
    sound(dim, "projection_break", centre, 3, 0.65);
    for (let i = 0; i < 6; i++) emit(dim, "projection_shard", up(at(centre, round((i / 6) * Math.PI * 2), radius * 0.7), 3.5), { s: 2.4, speed: 4, share: 0.6, ...GLASS });
  });
}

/** A strip finds a neck. @param {Dimension} dim @param {Vector3} neck */
export function palaceCatch(dim, neck) {
  safe(() => {
    emit(dim, "projection_hit", neck, { s: 0.8, front: 0.5, ...PAPER });
    extra(dim, "projection_cell", neck, { s: 0.8, speed: 1.6, share: 0.6, ...PAPER });
    sound(dim, "projection_step", neck, 1.2, 0.55);
  });
}

/** From the eye into that neck, every other tick. @param {Player} player @param {Vector3} centre @param {Vector3} neck */
export function palaceStrip(player, centre, neck) {
  safe(() => {
    if (stripTick !== system.currentTick) {
      stripTick = system.currentTick;
      stripCount = 0;
    }
    if (++stripCount > STRIPS) return;
    const eye = eyes.get(player.id) ?? up(centre, EYE.high);
    const end = up(neck, -0.15);
    const way = between(eye, end);
    const pieces = Math.max(2, Math.min(4, Math.ceil(dist(eye, end) / 4)));
    const sway = 0.25 * Math.sin(system.currentTick / 9 + neck.x);
    /** It rears up over the head of the caster, who can see and aim beneath it, and is never quite still. */
    const point = (/** @type {number} */ k) => up(at(eye, way, k), 1.6 * Math.sin(Math.PI * k) + sway * Math.sin(2 * Math.PI * k));
    for (let i = 0; i < pieces; i++) {
      const [a, b] = [point(i / pieces), point((i + 1) / pieces)];
      emit(player.dimension, "projection_strip", at(a, between(a, b), 0.5), { ...dirVars(unit(between(a, b))), l: dist(a, b) / 2 + 0.03, f: frame(), life: 0.15, s: 1, ...PAPER });
    }
  });
}

/** Whoever moved is cut. @param {Dimension} dim @param {Vector3} body @param {number} strength 0 to 1 */
export function palaceCut(dim, body, strength) {
  safe(() => {
    emit(dim, "projection_slash", body, { s: 0.75 + 0.6 * strength, front: 0.5, ...PAPER });
    extra(dim, "projection_cell", body, { s: 0.9 + 0.5 * strength, speed: 2.4 + 2 * strength, ...PAPER });
    sound(dim, "projection_cut", body, 0.8 + 0.5 * strength, 1.1 - 0.25 * strength);
  });
}

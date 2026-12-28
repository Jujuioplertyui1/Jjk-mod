/**
 * What the Ten Shadows look and sound like. A shadow is nearly black inside and has a pale rim; lightning is white and yellow, water is pale blue,
 * the light of the Round Deer is warm. Models: dev/tools/make_shadows.py. Particles: dev/tools/particles_shadow.py. Nothing here changes the game.
 */
import { DOMAINS, MOVES } from "./config.js";
import { at, between, breakGround, dirVars, dist, emit, extra, floorUnder, hand, later, model, safe, shake, sound, soundTo, unit, up, viewers, warnLane, warnRing } from "./fx_kit.js";

/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Dimension} Dimension */

const RIM = { r: 0.72, g: 0.8, b: 1 };
const DANGER = { r: 1, g: 0.42, b: 0.22 };
const FLASH = { r: 1, g: 0.97, b: 0.74 };
const WATER = { r: 0.66, g: 0.88, b: 1 };
const WARM = { r: 1, g: 0.93, b: 0.72 };
const BONE = { r: 0.95, g: 0.96, b: 1 };
const FLESH = { r: 0.93, g: 0.5, b: 0.55 };

const floorAt = (/** @type {Dimension} */ dim, /** @type {Vector3} */ place) => up(floorUnder(dim, up(place, 0.5), 4)?.at ?? place, 0.04);
const round = (/** @type {number} */ turn) => ({ x: Math.cos(turn), y: 0, z: Math.sin(turn) });

// ---------------------------------------------------------------- out of the ground and back

/** @param {Dimension} dim @param {Vector3} place @param {number} size @param {boolean} wild */
export function rise(dim, place, size, wild) {
  safe(() => {
    const floor = floorAt(dim, place);
    emit(dim, "shadow_pool", floor, { s: 1.5 * size, life: 1.1, ...(wild ? DANGER : RIM) });
    emit(dim, "shadow_lick", floor, { s: 1.2 * size, ...RIM });
    extra(dim, "shadow_drop", floor, { s: 1.2 * size, ...RIM });
    sound(dim, "shadow_rise", place, 1, 1.12 - 0.2 * size);
  });
}
/** @param {Dimension} dim @param {Vector3} place @param {number} size */
export function sink(dim, place, size) {
  safe(() => {
    const floor = floorAt(dim, place);
    emit(dim, "shadow_pool", floor, { s: 1.4 * size, life: 0.8, ...RIM });
    extra(dim, "shadow_drop", floor, { s: size, speed: 2.6, share: 0.6, ...RIM });
    sound(dim, "shadow_sink", place, 0.8, 1.1 - 0.2 * size);
  });
}
/** Beaten: it comes apart into what it was made of. @param {Dimension} dim @param {Vector3} place @param {number} size */
export function fall(dim, place, size) {
  safe(() => {
    const floor = floorAt(dim, place);
    emit(dim, "shadow_pool", floor, { s: 1.8 * size, life: 1.2, ...RIM });
    emit(dim, "shadow_drop", up(floor, 0.6 * size), { s: 1.7 * size, speed: 5.5, ...RIM });
    emit(dim, "shadow_ripple", floor, { s: 2.4 * size, ...RIM });
    sound(dim, "shadow_fall", place, 1.2);
  });
}
/** The sign of the hands, and the shadow at the caster's feet grows. @param {Player} player @param {number} size */
export function call(player, size) {
  safe(() => {
    const floor = floorAt(player.dimension, player.location);
    emit(player.dimension, "shadow_pool", floor, { s: size, life: 0.8, ...RIM });
    extra(player.dimension, "shadow_lick", floor, { s: size, share: 0.5, ...RIM });
    sound(player.dimension, "shadow_call", player.location, 0.9, size > 3 ? 0.8 : 1);
  });
}

// ---------------------------------------------------------------- signs of danger, the same for all enemies

/** @param {Dimension} dim @param {Vector3} place @param {number} radius @param {number} ticks */
export const ring = (dim, place, radius, ticks) => safe(() => warnRing(dim, place, radius, ticks));
/** @param {Dimension} dim @param {Vector3} from @param {Vector3} way @param {number} long @param {number} wide @param {number} ticks */
export const lane = (dim, from, way, long, wide, ticks) => safe(() => warnLane(dim, from, way, long, wide, ticks));

/** Whose voice is which sound, and how high. @type {Record<string, [string, number]>} */
const VOICE = {
  dog_white: ["shadow_howl", 1.1], dog_black: ["shadow_howl", 0.95], totality: ["shadow_howl", 0.68], toad: ["shadow_croak", 1], abyss: ["shadow_croak", 0.75],
  nue: ["shadow_screech", 1], agito: ["shadow_roar", 1], serpent: ["shadow_hiss", 1], rabbits: ["shadow_patter", 1], deer: ["shadow_bell", 1],
  tiger: ["shadow_roar", 1.3], ox: ["shadow_low", 1.1], tidal_bull: ["shadow_low", 0.8], elephant: ["shadow_trumpet", 1], mahoraga: ["shadow_roar", 0.72],
};
/** @param {Dimension} dim @param {Vector3} place @param {string} who */
export function cry(dim, place, who) {
  const [id, pitch] = VOICE[who] ?? VOICE.dog_white;
  sound(dim, id, place, 1, pitch);
}

// ---------------------------------------------------------------- what they do

/** @param {Entity} entity @param {Vector3} way */
export function leap(entity, way) {
  safe(() => {
    const floor = floorAt(entity.dimension, entity.location);
    extra(entity.dimension, "shadow_drop", floor, { s: 0.9, speed: 3, share: 0.6, ...RIM });
    extra(entity.dimension, "shadow_line", up(at(entity.location, way, -0.5), 0.7), { ...dirVars(way), l: 2.4, s: 0.8, life: 0.25, ...RIM });
  });
}
/** @param {Dimension} dim @param {Vector3} place @param {Vector3} way @param {number} size */
export function bite(dim, place, way, size) {
  safe(() => {
    emit(dim, "shadow_claw", place, { ...dirVars(way), s: 0.8 * size, ...BONE });
    extra(dim, "shadow_spark", place, { s: 0.8 * size, share: 0.5, ...RIM });
    sound(dim, "shadow_bite", place, 1, 1.25 - 0.25 * size);
  });
}
/** @param {Dimension} dim @param {Vector3} mouth @param {Vector3} to @param {boolean} drawn the toad's own tongue is part of its model, the seven of the abyss are not */
export function tongue(dim, mouth, to, drawn) {
  safe(() => {
    const way = between(mouth, to);
    const middle = at(mouth, way, 0.5);
    if (drawn) emit(dim, "shadow_line", middle, { ...dirVars(unit(way)), l: dist(mouth, to), s: 1.4, life: 0.35, ...FLESH });
    emit(dim, "shadow_drop", to, { s: 0.7, speed: 2.4, share: 0.5, ...FLESH });
    sound(dim, "shadow_tongue", to, 0.9);
  });
}
/** @param {Dimension} dim @param {Vector3} place */
export function nibble(dim, place) {
  safe(() => {
    extra(dim, "shadow_spark", up(place, 0.5), { s: 0.6, share: 0.5, ...BONE });
    extra(dim, "shadow_drop", floorAt(dim, place), { s: 1, speed: 2.4, share: 0.4, ...RIM });
    sound(dim, "shadow_patter", place, 0.7, 1.2);
  });
}
/** @param {Dimension} dim @param {Vector3} place @param {number} size */
export function lightning(dim, place, size) {
  safe(() => {
    const floor = floorAt(dim, place);
    for (const [wait, big] of [[0, 1], [3, 0.8], [6, 0.55]]) later(wait + 1, () => emit(dim, "shadow_bolt", floor, { s: 1.6 * size * big, ...FLASH }));
    emit(dim, "shadow_ripple", floor, { s: 2.7 * size, life: 0.4, ...FLASH });
    extra(dim, "shadow_spark", up(floor, 0.4), { s: 1.5 * size, ...FLASH });
    breakGround(dim, place, 0.7 * size, undefined, 0.5);
    sound(dim, "shadow_thunder", place, 1.4);
    shake(dim, place, 9, 0.3 * size, 0.25);
  });
}
/** @param {Dimension} dim @param {Vector3} place @param {number} size */
export function erupt(dim, place, size) {
  safe(() => {
    const floor = floorAt(dim, place);
    emit(dim, "shadow_pool", floor, { s: 1.9 * size, life: 1.2, ...RIM });
    emit(dim, "shadow_drop", floor, { s: 1.6 * size, speed: 8, ...RIM });
    breakGround(dim, place, 1.1 * size, undefined, 0.7);
    sound(dim, "shadow_erupt", place, 1.3);
    shake(dim, place, 8, 0.35, 0.3);
  });
}
/** @param {Dimension} dim @param {Vector3} place @param {number} radius */
export function mend(dim, place, radius) {
  safe(() => {
    const floor = floorAt(dim, place);
    emit(dim, "shadow_ripple", floor, { s: radius, life: 0.7, a: 0.75, ...WARM });
    extra(dim, "shadow_mote", floor, { s: radius * 0.6, ...WARM });
    sound(dim, "shadow_mend", place, 0.7);
  });
}
/** @param {Dimension} dim @param {Vector3} place */
export function paw(dim, place) {
  safe(() => {
    breakGround(dim, place, 0.5, undefined, 0.35);
    sound(dim, "shadow_hoof", place, 0.6);
  });
}
/** @param {Dimension} dim @param {Vector3} place @param {Vector3} way @param {boolean} wet */
export function gallop(dim, place, way, wet) {
  safe(() => {
    const floor = floorUnder(dim, up(place, 0.5), 3);
    if (floor) extra(dim, "ground_dust", floor.at, { ...floor.tint, s: 0.7, share: 0.4 });
    if (wet) emit(dim, "shadow_spray", up(at(place, way, -1), 0.6), { dx: -way.x, dy: 0.35, dz: -way.z, s: 1, speed: 6, share: 0.5, ...WATER });
    sound(dim, "shadow_hoof", place, 0.9);
  });
}
/** @param {Dimension} dim @param {Vector3} place @param {Vector3} way */
export function ram(dim, place, way) {
  safe(() => {
    emit(dim, "shadow_spark", place, { s: 1.6, ...BONE });
    emit(dim, "projection_vapour", place, { ...dirVars(way), s: 1.6, life: 0.4, ...BONE });
    sound(dim, "shadow_ram", place, 1.3);
    shake(dim, place, 8, 0.4, 0.25);
  });
}
/** @param {Dimension} dim @param {Vector3} place @param {number} radius */
export function wave(dim, place, radius) {
  safe(() => {
    const floor = floorAt(dim, place);
    for (let i = 0; i < 3; i++) later(1 + 3 * i, () => emit(dim, "shadow_ripple", up(floor, 0.02 * i), { s: radius * (0.7 + 0.2 * i), life: 0.55, ...WATER }));
    for (let i = 0; i < 4; i++) {
      const way = round((i / 4) * Math.PI * 2 + 0.4);
      emit(dim, "shadow_spray", up(floor, 0.4), { ...dirVars(unit({ ...way, y: 0.5 })), s: 1.2, speed: 11, share: 0.6, ...WATER });
    }
    sound(dim, "shadow_wave", place, 1.4);
    shake(dim, place, 10, 0.35, 0.4);
  });
}
/** @param {Dimension} dim @param {Vector3} place @param {Vector3} way @param {number} i which paw */
export function claw(dim, place, way, i) {
  safe(() => {
    emit(dim, "shadow_claw", place, { ...dirVars(i % 2 === 0 ? way : { x: -way.x, y: 0, z: -way.z }), s: 1.35 + 0.15 * i, ...BONE });
    extra(dim, "shadow_spark", place, { s: 1, share: 0.6, ...RIM });
    sound(dim, "shadow_claw", place, 1, 0.95 + 0.08 * i);
  });
}
/** Every other tick while it lasts. @param {Dimension} dim @param {Vector3} mouth @param {Vector3} way @param {number} range */
export function jet(dim, mouth, way, range) {
  safe(() => {
    // one solid stream with a white heart, and what flies off it
    const middle = up(at(mouth, way, range / 2 - 0.5), -0.2);
    const along = dirVars(unit({ x: way.x, y: -0.05, z: way.z }));
    emit(dim, "shadow_line", middle, { ...along, l: range + 1, s: 7 + Math.random() * 2, life: 0.16, a: 0.55, ...WATER });
    emit(dim, "shadow_line", middle, { ...along, l: range + 1, s: 3, life: 0.14, ...BONE });
    emit(dim, "shadow_spray", mouth, { ...along, s: 1.2, speed: range * 2.6, share: 0.6, ...WATER });
    extra(dim, "shadow_drop", floorAt(dim, at(mouth, way, range * 0.6 * Math.random() + 3)), { s: 1.1, speed: 3, share: 0.4, ...WATER });
    sound(dim, "shadow_jet", mouth, 0.8);
  });
}
/** @param {Dimension} dim @param {Vector3} place @param {Vector3} way */
export function cleave(dim, place, way) {
  safe(() => {
    emit(dim, "shadow_claw", place, { ...dirVars(way), s: 2.6, life: 0.35, ...WARM });
    emit(dim, "shadow_spark", place, { s: 2, ...WARM });
    breakGround(dim, at(place, way, 1.4), 1.3, undefined, 0.7);
    sound(dim, "shadow_sword", place, 1.5);
    shake(dim, place, 9, 0.45, 0.3);
  });
}

// ---------------------------------------------------------------- the ritual

/** @param {Player} player @param {Vector3} place */
export function ritual(player, place) {
  safe(() => {
    const dim = player.dimension;
    const floor = floorAt(dim, place);
    emit(dim, "shadow_pool", floor, { s: 3.6, life: 1.6, ...DANGER });
    emit(dim, "shadow_ripple", up(floor, 0.02), { s: 5, life: 1.1, ...RIM });
    sound(dim, "shadow_ritual", place, 1.5);
    shake(dim, place, 12, 0.25, 0.6);
  });
}
/** Once a second: a thread from you to it, so nobody loses sight of the other. @param {Player} player @param {Vector3} to */
export function ritualEdge(player, to) {
  safe(() => extra(player.dimension, "shadow_ripple", floorAt(player.dimension, to), { s: 1.6, life: 0.8, a: 0.5, ...DANGER }));
}
/** @param {Player} player */
export function tamed(player) {
  safe(() => {
    const floor = floorAt(player.dimension, player.location);
    emit(player.dimension, "shadow_pool", floor, { s: 2.6, life: 1.4, ...WARM });
    emit(player.dimension, "shadow_ripple", up(floor, 0.02), { s: 3.4, life: 0.9, ...WARM });
    extra(player.dimension, "shadow_mote", floor, { s: 1.6, ...WARM });
    soundTo(player, "shadow_tamed", 1);
  });
}

// ---------------------------------------------------------------- Hunt, Merge

/** @param {Player} player @param {Entity} foe */
export function hunt(player, foe) {
  safe(() => {
    const from = floorAt(player.dimension, player.location);
    const to = floorAt(player.dimension, foe.location);
    const way = between(from, to);
    // the shadow runs along the ground to them
    for (let i = 1; i <= 4; i++) later(i * 2, () => extra(player.dimension, "shadow_pool", floorAt(player.dimension, at(from, way, i / 4)), { s: 0.5 + 0.2 * i, life: 0.5, ...RIM }));
    sound(player.dimension, "shadow_hunt", player.location, 0.9);
  });
}
/** @param {Entity} foe */
export function mark(foe) {
  safe(() => emit(foe.dimension, "shadow_ripple", floorAt(foe.dimension, foe.location), { s: 1.1, life: 0.55, a: 0.7, ...RIM }));
}
/** @param {Player} player @param {Entity} foe @param {Vector3} way */
export function shadowClaw(player, foe, way) {
  safe(() => {
    const floor = floorAt(player.dimension, foe.location);
    emit(player.dimension, "shadow_pool", floor, { s: 1.3, life: 0.7, ...RIM });
    emit(player.dimension, "shadow_claw", up(floor, 1), { ...dirVars(way), s: 1.2, ...RIM });
    sound(player.dimension, "shadow_claw", foe.location, 1, 0.8);
  });
}
/** @param {Dimension} dim @param {Vector3} from @param {Vector3} to */
export function step(dim, from, to) {
  safe(() => {
    for (const place of [from, to]) emit(dim, "shadow_pool", floorAt(dim, place), { s: 1.2, life: 0.7, ...RIM });
    emit(dim, "shadow_lick", floorAt(dim, from), { s: 0.9, share: 0.7, ...RIM });
    sound(dim, "shadow_step", to, 1);
  });
}
/** Every part runs together at one place. @param {Player} player @param {Vector3[]} parts @param {Vector3} place @param {number} count */
export function merge(player, parts, place, count) {
  safe(() => {
    const dim = player.dimension;
    const floor = floorAt(dim, place);
    const from = parts.length > 0 ? parts : Array.from({ length: count }, (_, i) => at(floor, round((i / count) * Math.PI * 2), 3.2));
    from.forEach((spot) => {
      const start = floorAt(dim, spot);
      const way = between(start, floor);
      for (let i = 0; i < 4; i++) later(1 + 3 * i, () => emit(dim, "shadow_pool", at(start, way, i / 4), { s: 0.9, life: 0.4, ...RIM }));
    });
    later(13, () => {
      emit(dim, "shadow_pool", floor, { s: 3.4, life: 1.4, ...RIM });
      emit(dim, "shadow_ripple", up(floor, 0.02), { s: 4.4, life: 0.8, ...BONE });
      emit(dim, "shadow_lick", floor, { s: 2.4, ...RIM });
      shake(dim, place, 12, 0.35, 0.4);
    });
    emit(dim, "shadow_claw", hand(player, 1.4, 0, 0.5), { ...dirVars(player.getViewDirection()), s: 0.35, ...RIM });
    sound(dim, "shadow_merge", place, 1.3);
  });
}

// ---------------------------------------------------------------- the wheel

const OVERHEAD = 2.55;
/** It hangs over the head for as long as the script says so. @param {Player} player */
export function wheel(player) {
  const { ticks } = MOVES.wheel;
  /** @type {Entity | undefined} */
  let entity;
  safe(() => {
    entity = player.dimension.spawnEntity("jjk:wheel", up(player.location, OVERHEAD), { initialRotation: player.getRotation().y });
    emit(player.dimension, "shadow_ripple", floorAt(player.dimension, player.location), { s: 2, life: 0.7, ...WARM });
    sound(player.dimension, "shadow_wheel", player.location, 1.1);
    later(ticks + 40, () => entity?.isValid && entity.remove());
  });
  return {
    /** @param {Player} who */
    follow: (who) => safe(() => entity?.isValid && dist(entity.location, up(who.location, OVERHEAD)) > 0.02 && entity.teleport(up(who.location, OVERHEAD))),
    /** @param {number} count */
    turn: (count) => safe(() => {
      if (!entity?.isValid) return;
      entity.setProperty("jjk:turn", Math.min(64, count));
      click(entity.dimension, up(entity.location, -0.2));
    }),
    remove: () => safe(() => {
      if (!entity?.isValid) return;
      extra(entity.dimension, "shadow_mote", entity.location, { s: 0.6, ...WARM });
      entity.remove();
    }),
  };
}
/** One turn of the wheel. @param {Dimension} dim @param {Vector3} place */
export function click(dim, place) {
  safe(() => {
    emit(dim, "shadow_ripple", up(place, 0.3), { s: 1.3, life: 0.4, ...WARM });
    extra(dim, "shadow_spark", up(place, 0.3), { s: 0.8, share: 0.5, ...WARM });
    sound(dim, "shadow_click", place, 1.2);
  });
}
/** "With this treasure, I summon." @param {Player} player */
export function treasure(player) {
  safe(() => {
    const floor = floorAt(player.dimension, player.location);
    emit(player.dimension, "shadow_pool", floor, { s: 3.8, life: 1.6, ...WARM });
    emit(player.dimension, "shadow_lick", floor, { s: 2.8, ...WARM });
    sound(player.dimension, "shadow_ritual", player.location, 1.6, 0.8);
    shake(player.dimension, floor, 14, 0.4, 0.8);
  });
}

// ---------------------------------------------------------------- Chimera Shadow Garden

/** Ticks the shell needs to close and to open; make_shadows.py runs its picture in the same time. */
export const GARDEN = { closes: 34, opens: 24 };

/** @param {Player} player @param {string} key @param {number} ratio */
export function gardenPhrase(player, key, ratio) {
  safe(() => {
    const floor = floorAt(player.dimension, player.location);
    emit(player.dimension, "shadow_pool", floor, { s: 1.4 + 2.4 * ratio, life: 1, ...RIM });
    emit(player.dimension, "shadow_lick", floor, { s: 1 + ratio, share: 0.7, ...RIM });
    sound(player.dimension, "shadow_call", player.location, 1, key ? 0.85 - 0.15 * ratio : 1);
  });
}
/** @param {Player} player @param {Vector3} centre @param {number} ticks */
export function gardenOpen(player, centre, ticks) {
  if (!player.isValid) return { remove() {}, move() {} };
  const dim = player.dimension;
  const floor = floorUnder(dim, up(centre, 0.3), 5)?.at ?? centre;
  safe(() => {
    // the ground floods from the middle outward
    for (let i = 0; i < 4 && ticks > GARDEN.closes; i++) later(1 + 5 * i, () => emit(dim, "shadow_ripple", up(floor, 0.06), { s: 4 + 3 * i, life: 0.9, ...RIM }));
    emit(dim, "shadow_drop", floor, { s: 3.4, speed: 7, ...RIM });
    sound(dim, "shadow_garden_open", centre, 3);
    shake(dim, centre, 20, 0.35, 0.7);
  });
  return model(dim, "jjk:garden", { x: centre.x, y: floor.y - 0.02, z: centre.z }, player.getRotation().y);
}
/** @param {Dimension} dim @param {Vector3} centre @param {number} radius @param {number} ratio @param {number} ticks */
export function gardenTick(dim, centre, radius, ratio, ticks) {
  safe(() => {
    const now = Math.round(ratio * ticks);
    if (now % 16 < 2 && ratio < 0.92 && now > GARDEN.closes) {
      const way = round(now * 1.7);
      extra(dim, "shadow_ripple", up(at(floorAt(dim, centre), way, radius * (0.2 + 0.6 * ((now * 0.37) % 1))), 0.03), { s: 1.4, life: 0.9, a: 0.55, ...RIM });
    }
    if (now % 80 < 2 && ratio < 0.85) for (const { player, loc } of viewers(dim)) if (dist(loc, centre) < radius) soundTo(player, "shadow_garden_hum", 0.7);
  });
}
/** @param {Dimension} dim @param {Vector3} centre @param {number} radius @param {boolean} broken */
export function gardenClose(dim, centre, radius, broken) {
  safe(() => {
    sound(dim, "shadow_garden_close", centre, 2.5, broken ? 0.8 : 1);
    if (broken) for (let i = 0; i < 6; i++) emit(dim, "shadow_drop", up(at(centre, round((i / 6) * Math.PI * 2), radius * 0.7), 1), { s: 2.2, speed: 5, share: 0.6, ...RIM });
  });
}
/** Something moves under the surface. For enemies of the caster, so in the colour of danger. @param {Dimension} dim @param {Vector3} place @param {number} radius @param {number} ticks */
export function gardenSign(dim, place, radius, ticks) {
  safe(() => {
    emit(dim, "shadow_ripple", up(floorAt(dim, place), 0.05), { s: radius, life: ticks / 20 + 0.1, ...DANGER });
    sound(dim, "shadow_sink", place, 0.6, 1.3);
  });
}
/** And there it is: a serpent, a tiger or a toad, nothing but shadow. @param {Dimension} dim @param {Vector3} place @param {number} n */
export function gardenRise(dim, place, n) {
  safe(() => {
    const floor = floorAt(dim, place);
    emit(dim, "shadow_pool", up(floor, 0.03), { s: 1.8, life: 1, ...RIM });
    emit(dim, "shadow_drop", floor, { s: 1.4, speed: 6, share: 0.7, ...RIM });
    sound(dim, "shadow_erupt", place, 0.8, 1.2);
    const { every } = DOMAINS.ten_shadows.rise;
    const shape = dim.spawnEntity("jjk:shade", floor, { initialRotation: (n * 137) % 360 - 180 });
    shape.setProperty("jjk:shape", n % 3);
    later(every, () => shape.isValid && shape.remove());
  });
}

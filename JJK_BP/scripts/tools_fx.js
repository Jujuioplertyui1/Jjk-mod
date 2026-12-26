/** What the cursed tools look and sound like: blades that shut, a lock, bone on bone, ash. When and where is decided in tools.js. */
import { at, between, dirVars, dist, emit, extra, floorUnder, hand, later, safe, shake, sound, unit, up } from "./fx_kit.js";
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("@minecraft/server").Player} Player */

const FLIGHT = 3; // ticks from the key to the lock
const UP = { x: 0, y: 1, z: 0 };
/** The lock stands in front of the body, whoever looks. @param {number} wide @param {number} tall half of the body, both */
const padlock = (wide, tall) => ({ s: Math.min(0.75, 0.28 + tall * 0.2), front: wide + 0.45 });

/** Two blades shut in front of whoever holds them. @param {Player} player */
export function snip(player) {
  safe(() => {
    const dim = player.dimension;
    const where = hand(player, 1.7, 0.1, 0.2);
    const way = dirVars(player.getViewDirection());
    sound(dim, "tools_snip", where);
    emit(dim, "tools_snip", where, { s: 0.62 });
    later(3, () => extra(dim, "tools_rust", where, { ...way, s: 1 }));
  });
}

/** A wound opens. @param {Dimension} dim @param {Vector3} loc the middle of the body @param {number} wide half of it */
export function nick(dim, loc, wide) {
  sound(dim, "tools_nick", loc);
  emit(dim, "tools_nick", loc, { s: 1, front: wide + 0.35 });
  extra(dim, "tools_drip", loc, { ...dirVars(UP), s: wide * 3 });
}

/** It goes on. @param {Dimension} dim @param {Vector3} loc @param {number} wide */
export function drip(dim, loc, wide) {
  emit(dim, "tools_drip", loc, { ...dirVars(UP), s: wide * 3 });
}

/** The key turns, something jumps across, and a lock falls shut around the body. @param {Player} player @param {Vector3} loc @param {number} wide @param {number} tall @param {number} ticks until it is drawn again */
export function shut(player, loc, wide, tall, ticks) {
  safe(() => {
    const dim = player.dimension;
    const from = hand(player, 0.8, 0.3, 0.25);
    sound(dim, "tools_lock", at(from, between(from, loc), 0.6), 1.2);
    emit(dim, "tools_turn", from, { ...dirVars(unit(between(from, loc))), v: (dist(from, loc) * 20) / FLIGHT, life: FLIGHT / 20 });
    later(FLIGHT, () => {
      emit(dim, "tools_lock", loc, { ...padlock(wide, tall), mode: 0, life: (ticks - FLIGHT) / 20 + 0.1 });
      emit(dim, "tools_links", up(loc, -tall * 0.2), { s: wide + 0.3 });
    });
  });
}

/** Still locked. @param {Dimension} dim @param {Vector3} loc @param {number} wide @param {number} tall @param {number} ticks */
export function held(dim, loc, wide, tall, ticks) {
  emit(dim, "tools_lock", loc, { ...padlock(wide, tall), mode: 1, life: ticks / 20 + 0.1 });
}

/** The lock springs open and falls to bits. @param {Dimension} dim @param {Vector3} loc @param {number} wide @param {number} tall */
export function unlock(dim, loc, wide, tall) {
  sound(dim, "tools_unlock", loc);
  emit(dim, "tools_lock", loc, { ...padlock(wide, tall), mode: 2, life: 0.3 });
  extra(dim, "tools_bits", up(loc, -tall * 0.2), { s: wide + 0.2 });
}

/** The ground under the feet, in its own colour. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way @param {number} share */
function grit(dim, loc, way, share) {
  const floor = floorUnder(dim, loc, 1);
  if (floor) emit(dim, "tools_grit", floor.at, { ...floor.tint, dx: -way.x, dy: 0.4, dz: -way.z, s: 1, share });
}

/** The shoulder goes down. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way */
export function ram(dim, loc, way) {
  sound(dim, "tools_ram", up(loc, 1));
  grit(dim, loc, way, 2);
}

/** On the run. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way */
export function run(dim, loc, way) {
  extra(dim, "tools_ram", up(at(loc, way, 0.9), 1.1), { dx: -way.x, dy: 0, dz: -way.z, s: 1 });
  grit(dim, loc, way, 0.7);
}

/** Something was in the way: a body, or a wall. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way @param {number} [front] */
export function crash(dim, loc, way, front = 0) {
  sound(dim, "tools_crash", loc);
  emit(dim, "tools_crash", loc, { s: 1, front });
  extra(dim, "tools_chip", loc, { dx: -way.x * 0.6, dy: 0.7, dz: -way.z * 0.6, s: 1 });
  shake(dim, loc, 5, 0.3, 0.2);
}

/** A plain blow with the tusk: heavier than a sword sounds. @param {Dimension} dim @param {Vector3} loc @param {number} wide */
export function thud(dim, loc, wide) {
  sound(dim, "tools_crash", loc, 0.55, 0.86);
  extra(dim, "tools_chip", loc, { ...dirVars(UP), s: wide * 2, share: 0.6 });
}

/** A curse is gone, and something stays. The tool falls while the ash is drawn together; ring and glint meet where it lands. @param {Dimension} dim @param {Vector3} loc */
export function left(dim, loc) {
  const floor = floorUnder(dim, loc, 4)?.at ?? loc;
  sound(dim, "tools_left", loc, 1.4);
  emit(dim, "tools_ash", up(floor, 0.7), { s: 1 });
  emit(dim, "tools_left", up(floor, 0.03), { s: 1 });
  later(12, () => glint(dim, floor));
}

/** Here it is. @param {Dimension} dim @param {Vector3} loc */
export function glint(dim, loc) {
  emit(dim, "tools_glint", up(loc, 0.35), { s: 1 });
}

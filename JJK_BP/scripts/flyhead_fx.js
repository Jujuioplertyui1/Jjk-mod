/**
 * What the Flyheads look and sound like as a swarm. The effects of their acid are in fx.js, the particles in dev/tools/particles_flyhead.py.
 */
import { breakGround, emit, extra, safe, sound, up, warnRing } from "./fx_kit.js";

/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */

/** It hangs still, its eyes flash, and its wings wind up. @param {Dimension} dim @param {Vector3} eyes */
export function whine(dim, eyes) {
  safe(() => {
    emit(dim, "flyhead_glint", eyes, { front: 0.5 });
    sound(dim, "flyhead_whine", eyes, 1);
  });
}

/** Where it will come down. @param {Dimension} dim @param {Vector3} loc @param {number} radius @param {number} ticks */
export function mark(dim, loc, radius, ticks) {
  safe(() => warnRing(dim, loc, radius, ticks));
}

/** It lets itself drop. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way */
export function dive(dim, loc, way) {
  safe(() => {
    emit(dim, "flyhead_streak", loc, { dx: way.x, dy: way.y, dz: way.z });
    sound(dim, "flyhead_dive", loc, 1);
  });
}

/** What it leaves in the air on its way down. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way */
export function trail(dim, loc, way) {
  safe(() => extra(dim, "flyhead_streak", loc, { dx: way.x, dy: way.y, dz: way.z, share: 0.6 }));
}

/** Teeth. @param {Dimension} dim @param {Vector3} loc */
export function nip(dim, loc) {
  safe(() => {
    emit(dim, "flyhead_nip", loc, { front: 0.4 });
    sound(dim, "flyhead_bite", loc, 1);
  });
}

/** Face first into the ground. @param {Dimension} dim @param {Vector3} loc */
export function crash(dim, loc) {
  safe(() => {
    breakGround(dim, loc, 0.5, undefined, 0.4);
    emit(dim, "flyhead_flake", up(loc, 0.3));
    sound(dim, "flyhead_crash", loc, 1);
  });
}

/** Everything turns. @param {Dimension} dim @param {Vector3} head */
export function daze(dim, head) {
  safe(() => emit(dim, "flyhead_daze", head));
}

/** One of them laughs at another. @param {Dimension} dim @param {Vector3} loc */
export function jeer(dim, loc) {
  sound(dim, "flyhead_laugh", loc, 0.8);
}

/** One has died, and the ring bursts apart. @param {Dimension} dim @param {Vector3} loc the middle of the ring */
export function burst(dim, loc) {
  safe(() => {
    extra(dim, "flyhead_flake", loc);
    sound(dim, "flyhead_burst", loc, 1);
  });
}

/** The last one left. @param {Dimension} dim @param {Vector3} loc */
export function scream(dim, loc) {
  safe(() => {
    extra(dim, "flyhead_flake", loc);
    sound(dim, "flyhead_scream", loc, 1.2);
  });
}

/** The voice of the whole swarm, from the middle of it: one sound that grows denser with their number. @param {Dimension} dim @param {Vector3} loc @param {number} count */
export function hum(dim, loc, count) {
  sound(dim, count > 3 ? "flyhead_hum_many" : "flyhead_hum_few", loc, Math.min(1, 0.55 + count * 0.07), 0.96 + Math.random() * 0.08);
}

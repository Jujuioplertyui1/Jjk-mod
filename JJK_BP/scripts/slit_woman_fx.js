/** What the Slit-Mouthed Woman looks and sounds like: black hairs, scraps of bandage, cuts as thin as steel with a red thread behind them, and heels on an empty road. */
import { heading, yawOf } from "./brain.js";
import { at, between, breakGround, dirVars, dist, emit, extra, floorUnder, later, safe, shake, sound, unit, up, warnLane } from "./fx_kit.js";

/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */

const MOUTH = 2.2; // blocks above her feet
const NECK = 1.45; // of whoever stands before her: there the shears shut
const HAND = 1.5; // held out, before and after she throws
const DOMAIN = 30; // a new ring lies there before the last one has faded
const across = (/** @type {Vector3} */ way) => ({ x: -way.z, y: 0, z: way.x });

/** Somebody is standing there. @param {Dimension} dim @param {Vector3} loc */
export function arrive(dim, loc) {
  sound(dim, "slit_woman_hush", loc, 1.7);
  emit(dim, "slit_woman_gather", up(loc, 1.2));
  extra(dim, "slit_woman_strand", up(loc, 1.2));
}

/** One step of a narrow heel. @param {Dimension} dim @param {Vector3} loc @param {number} [volume] */
export function heel(dim, loc, volume = 1.5) {
  sound(dim, "slit_woman_heel", loc, volume);
}

/** The question. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way */
export function asks(dim, loc, way) {
  sound(dim, "slit_woman_ask", loc, 1);
  later(8, () => extra(dim, "slit_woman_breath", at(up(loc, MOUTH), way, 0.4), dirVars(way)));
}

/**
 * Her Simple Domain: a pale seam on the ground around her and the one she asks. As long as it lies there, nobody can hurt the other.
 * @param {Dimension} dim @param {Vector3} loc @param {Vector3} guest @param {number} age ticks since the question. Call it all the time: it draws a ring only now and then
 */
export function domain(dim, loc, guest, age) {
  if (age % DOMAIN >= 2) return;
  const middle = at(loc, between(loc, guest), 0.5);
  const where = floorUnder(dim, { ...middle, y: loc.y + 1 }, 4)?.at ?? { ...middle, y: loc.y };
  emit(dim, "slit_woman_seam", up(where, 0.02), { s: Math.hypot(guest.x - loc.x, guest.z - loc.z) / 2 + 1.3 });
}

/** One strip after the other tears; the mouth is open after most of a second. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way */
export function unmask(dim, loc, way) {
  sound(dim, "slit_woman_unmask", loc, 1.2);
  const mouth = at(up(loc, MOUTH), way, 0.4);
  later(10, () => emit(dim, "slit_woman_scrap", mouth, { share: 0.5 }));
  later(17, () => emit(dim, "slit_woman_scrap", mouth));
}

/** Neither yes nor no. @param {Dimension} dim @param {Vector3} loc */
export function puzzled(dim, loc) {
  sound(dim, "slit_woman_hum", up(loc, MOUTH), 1);
}

/** Something sweet changes hands. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way */
export function takes(dim, loc, way) {
  sound(dim, "slit_woman_sweet", loc, 1);
  emit(dim, "slit_woman_crumb", at(up(loc, 1.5), way, 1));
}

/** The head falls to one side. @param {Dimension} dim @param {Vector3} loc */
export function crack(dim, loc) {
  sound(dim, "slit_woman_crack", up(loc, MOUTH), 1.6);
}

/** The jaw drops much too far, and no bandage holds that. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way */
export function scream(dim, loc, way) {
  const mouth = at(up(loc, MOUTH), way, 0.4);
  sound(dim, "slit_woman_scream", mouth, 2.4);
  emit(dim, "slit_woman_scrap", mouth, { s: 1.2 });
  for (const wait of [0, 6, 12]) later(wait, () => emit(dim, "slit_woman_cry", mouth, dirVars(way)));
  extra(dim, "slit_woman_strand", up(loc, 1.6));
  shake(dim, loc, 12, 0.12, 0.7);
}

/** The shears open: the sound that means "now". @param {Dimension} dim @param {Vector3} loc @param {number} [pitch] */
export function open(dim, loc, pitch = 1) {
  sound(dim, "slit_woman_open", up(loc, NECK), 1.3, pitch);
}

/** A line of steel in the air, and the thread it leaves behind. @param {Dimension} dim @param {Vector3} middle @param {Vector3} way @param {number} long */
function slash(dim, middle, way, long) {
  emit(dim, "slit_woman_cut", middle, { ...dirVars(way), s: long });
  extra(dim, "slit_woman_thread", middle, { ...dirVars(way), s: long });
}

/** They shut at the height of a neck. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way */
export function snip(dim, loc, way) {
  const bite = at(up(loc, NECK), way, 1.7);
  sound(dim, "slit_woman_snip", bite, 1.6);
  slash(dim, bite, across(way), 2.6);
  emit(dim, "slit_woman_spark", bite);
  extra(dim, "slit_woman_scrap", bite, { share: 0.4, s: 0.7 });
}

/** It got somebody. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way the way the blade went */
export function wound(dim, loc, way) {
  slash(dim, up(loc, 1.2), unit({ x: way.x, y: 0.5, z: way.z }), 1);
  extra(dim, "slit_woman_spark", up(loc, 1.2), { share: 0.6 });
}

/** She folds up like paper, into her own hair. @param {Dimension} dim @param {Vector3} loc */
export function apart(dim, loc) {
  sound(dim, "slit_woman_apart", up(loc, 1), 1.3);
  later(5, () => {
    emit(dim, "slit_woman_apart", up(loc, 1.3));
    extra(dim, "slit_woman_strand", up(loc, 1.3));
    extra(dim, "slit_woman_scrap", up(loc, 1.3), { share: 0.6 });
  });
}

/** And is behind you: one click of a heel tells it, and a path that runs on under your feet. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way @param {number} long @param {number} wide @param {number} ticks */
export function behind(dim, loc, way, long, wide, ticks) {
  heel(dim, loc, 2.2);
  warnLane(dim, loc, way, long, wide, ticks);
  emit(dim, "slit_woman_gather", up(loc, 1.3));
  later(3, () => open(dim, loc, 1.12));
}

/** @param {Dimension} dim @param {Vector3} loc @param {Vector3} way @param {number} long @param {number} wide @param {number} ticks */
export function aims(dim, loc, way, long, wide, ticks) {
  open(dim, loc, 0.86);
  warnLane(dim, loc, way, long, wide, ticks);
}

/** The shears on their way. The model only shows them; the script decides whom they hit. @param {Dimension} dim @param {Vector3} loc @param {Vector3} way @returns {Entity | undefined} */
export function shears(dim, loc, way) {
  sound(dim, "slit_woman_throw", loc, 1.6);
  try {
    return dim.spawnEntity("jjk:slit_woman_shears", loc, { initialRotation: yawOf(way) });
  } catch {
    return undefined; // the chunk is not there any more; the throw goes on without a picture
  }
}

/** Pushed from tick to tick, so that they glide in between; only put in place when they have strayed. @param {Entity | undefined} model @param {Vector3} to @param {number} tick */
export function carry(model, to, tick) {
  if (!model?.isValid) return;
  safe(() => {
    const here = model.location;
    const gone = dist(here, to);
    if (tick % 2 === 0 && gone > 0.2) {
      const way = unit(between(here, to));
      extra(model.dimension, "slit_woman_thread", up(at(to, way, -0.9), 0.3), { ...dirVars(way), s: 1.8 });
    }
    if (gone > 1.8) return model.teleport(to);
    model.clearVelocity();
    model.applyImpulse(between(here, to));
  });
  if (tick % 5 === 0) sound(model.dimension, "slit_woman_whirl", to, 1.4);
}

/** Tips in the ground, for a moment. @param {Dimension} dim @param {Entity | undefined} model @param {Vector3} loc @returns {Vector3} where they stand */
export function sticks(dim, model, loc) {
  const place = floorUnder(dim, loc, 4)?.at ?? loc;
  safe(() => {
    if (!model?.isValid) return;
    model.clearVelocity();
    model.teleport(place);
    model.triggerEvent("jjk:stick");
  });
  sound(dim, "slit_woman_stick", place, 1.6);
  breakGround(dim, place, 0.45, undefined, 0.4);
  emit(dim, "slit_woman_spark", up(place, 0.2));
  return place;
}

/** They remember whose they are. @param {Dimension} dim @param {Entity | undefined} model @param {Vector3} loc in the air above it */
export function returns(dim, model, loc) {
  sound(dim, "slit_woman_throw", loc, 1.6, 1.12);
  safe(() => {
    if (!model?.isValid) return;
    model.triggerEvent("jjk:loose");
    model.teleport(loc);
  });
}

/** @param {Dimension} dim @param {Vector3} loc @param {Vector3} way */
export function caught(dim, loc, way) {
  const palm = at(up(loc, HAND), way, 1.1);
  sound(dim, "slit_woman_catch", palm, 1.3);
  emit(dim, "slit_woman_spark", palm);
}

/** They never came back: broken off, or she is gone. @param {Entity | undefined} model */
export function lost(model) {
  if (!model?.isValid) return;
  emit(model.dimension, "slit_woman_spark", model.location);
  extra(model.dimension, "slit_woman_strand", model.location, { share: 0.7 });
  safe(() => model.remove());
}

/** One of three cuts is about to run down this path. @param {Dimension} dim @param {Vector3} from @param {Vector3} way @param {number} long @param {number} wide @param {number} ticks @param {number} turn 0, 1, 2 */
export function draws(dim, from, way, long, wide, ticks, turn) {
  open(dim, from, 1 + 0.09 * turn);
  warnLane(dim, from, way, long, wide, ticks);
}

/** The cut itself: a line of steel, knee-high and neck-high. @param {Dimension} dim @param {Vector3} from @param {Vector3} way @param {number} long */
export function cut(dim, from, way, long) {
  const middle = at(from, way, long / 2);
  sound(dim, "slit_woman_cut", middle, 2);
  for (const high of [0.45, 1.3]) slash(dim, up(middle, high), way, long);
  for (let far = 2; far < long; far += 4) emit(dim, "slit_woman_spark", up(at(from, way, far), 0.2), { share: 0.7 });
}

/** The flash knocks them out of her hand. @param {Dimension} dim @param {Vector3} loc */
export function drops(dim, loc) {
  sound(dim, "slit_woman_drop", loc, 1.5);
  emit(dim, "slit_woman_spark", up(loc, 0.2));
}

/** There is nobody there. @param {Dimension} dim @param {Vector3} loc */
export function fades(dim, loc) {
  sound(dim, "slit_woman_fade", up(loc, 1), 1.2);
  later(9, () => emit(dim, "slit_woman_strand", up(loc, 1.2)));
  later(14, () => extra(dim, "slit_woman_apart", up(loc, 1.1), { share: 0.6, s: 0.8 }));
}

/** Loose hair, loose bandage, and an empty coat. @param {Dimension} dim @param {Vector3} loc @param {Vector3} from who it was */
export function falls(dim, loc, from) {
  emit(dim, "slit_woman_cry", up(loc, MOUTH), { ...dirVars(heading(from, loc)), share: 0.4, s: 0.7 });
  later(5, () => emit(dim, "slit_woman_apart", up(loc, 1.4)));
  later(9, () => emit(dim, "slit_woman_strand", up(loc, 1.1)));
  later(12, () => extra(dim, "slit_woman_scrap", up(loc, 0.8), { s: 1.2 }));
}

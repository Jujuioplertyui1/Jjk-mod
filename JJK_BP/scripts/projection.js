/**
 * Projection Sorcery. A second has 24 frames: whoever has this technique draws a run in advance and then simply makes it, and whatever
 * their palm touches has to keep up, or is a flat picture for a second (pictures.js). Runs in a row get faster and faster.
 * The price: a run cannot be changed once it has begun, and whoever runs into a wall at speed is the picture themselves.
 */
import { EntityDamageCause, Player as PlayerClass, system, world } from "@minecraft/server";
import { beginCast, endCast, isAlive, startCooldown, startEffect } from "./abilities.js";
import { isSteady } from "./brain.js";
import { gripOn, push, targetsNear, techniqueDamage } from "./combat.js";
import { LOOP, MOVES, SPEED } from "./config.js";
import { course } from "./course.js";
import { giveEffect } from "./infinity.js";
import { restMaximum } from "./maximum.js";
import { canFreeze, endPicture, freeze, isPicture, pictureBy } from "./pictures.js";
import * as look from "./projection_fx.js";
import { add, aimedAt, bodyCentre, canSee, clearDistance, fitsPlayer, isSafeToStand, length, nearestOnRay, safely, sub, times, unit } from "./space.js";
import { getState, speedOf } from "./state.js";
import { isStill } from "./stillness.js";
import { toast } from "./ui.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("./state.js").PlayerState} PlayerState */
/** @typedef {import("./abilities.js").CastResult} CastResult */

// Feel constants that are not balance numbers.
const LEAP = 24; // degrees: looking up more than this, the run is a leap through the air
const STEEP = 0.45; // a target higher or lower than this share of its distance is reached through the air
const LEAST = 1; // a run shorter than this is none
const WAIST = 1; // blocks above the feet: what is on the way is looked for at this height
const BLUR = 2; // ticks a runner stays untouchable after a run
const AGAIN_TICKS = 5; // after a touch the button is free this soon, for the kick
const RUN_TICKS = 4; // each run of the star
const HIGH = 2.5; // blocks of air under the end of a run: from here on it is a fall
const SOFT_TICKS = 120; // time enough to come down from the highest leap
const DOWN = { x: 0, y: -1, z: 0 };
const STAR = (144 * Math.PI) / 180; // from one point of a five-pointed star to the next

/** Until when nobody can hit this player, because nobody can follow them. @type {Map<string, number>} */
const blurred = new Map();
/** Until when their next fall does no harm: a run may end high up in the air, and it was drawn down to the landing. @type {Map<string, number>} */
const landings = new Map();
/** Where each player's last run began. @type {Map<string, { from: Vector3, dim: string, at: number }>} */
const lastRuns = new Map();
/** Who is waiting for a blow. @type {Map<string, { until: number, great: boolean, restUntil: number }>} */
const waiting = new Map();

/** @param {Vector3} v @returns {Vector3} */
const flat = (v) => unit({ x: v.x, y: 0, z: v.z });
/** @param {string} playerId */
export const isWaiting = (playerId) => system.currentTick < (waiting.get(playerId)?.until ?? 0);

// ---------------------------------------------------------------- speed

/** One more run behind them. In the palace it never wears off. @param {Player} player @param {PlayerState} st @param {number} [steps] */
function speedUp(player, st, steps = 1) {
  const now = system.currentTick;
  const before = speedOf(st, now);
  st.speed = Math.min(SPEED.most, before + steps);
  st.speedUntil = Math.max(now + SPEED.lasts, st.domainUntil);
  giveEffect(player, "minecraft:speed", st.speedUntil - now, st.speed - 1);
  if (st.speed > before) look.speedUp(player, st.speed);
}

/** Into a wall: the plan cannot be kept, so the runner is the one who freezes. @param {Player} player @param {PlayerState} st */
function getStuck(player, st) {
  st.speed = 0;
  st.speedUntil = 0;
  player.removeEffect("minecraft:speed");
  blurred.delete(player.id);
  freeze(player, player, SPEED.stuck, { facing: player.getViewDirection() });
  look.stuck(player);
  toast(player, "jjk.toast.stuck", undefined, "bad");
}

// ---------------------------------------------------------------- a run

/**
 * Through all the places in so many ticks. `pass` is told of every stretch, `done` comes once at the end: false when the runner died or left.
 * @param {Player} player @param {Vector3[]} places @param {number} ticks @param {(from: Vector3, to: Vector3) => void} pass @param {(arrived: boolean) => void} done
 */
function rush(player, places, ticks, pass, done) {
  const last = places.length - 1;
  const dim = player.dimension.id;
  let here = 0;
  let step = 0;
  let ended = false;
  blurred.set(player.id, Math.max(blurred.get(player.id) ?? 0, system.currentTick + ticks + BLUR));
  if (clearDistance(player.dimension, places[last], DOWN, HIGH) >= HIGH) landings.set(player.id, system.currentTick + ticks + SOFT_TICKS);
  /** @param {boolean} arrived */
  const end = (arrived) => {
    if (ended) return;
    ended = true;
    done(arrived);
  };
  const go = () => {
    step++;
    const next = Math.round((step / ticks) * last);
    if (next > here) {
      const from = places[here];
      here = next;
      player.tryTeleport(places[next], { keepVelocity: false });
      pass(from, places[next]);
    }
    if (step < ticks) return false;
    end(true);
    return true;
  };
  /** Whatever happens on the way, a run comes to its end: nobody may stay in the middle of one for good. */
  const tick = () => {
    try {
      if (isAlive(player) && player.dimension.id === dim) return go();
    } catch (error) {
      console.warn(`[JJK] run: ${error}`);
    }
    end(false);
    return true;
  };
  if (tick()) return;
  const timer = system.runInterval(() => {
    if (tick()) system.clearRun(timer);
  }, 1);
}

/** Everybody on this stretch who has not been struck yet. @param {Player} player @param {Vector3} from feet @param {Vector3} to feet @param {number} width @param {Set<string>} struck @returns {Entity[]} */
function onTheWay(player, from, to, width, struck) {
  const start = { ...from, y: from.y + WAIST };
  const way = sub(to, from);
  const far = length(way);
  const dir = unit(way);
  return targetsNear(player, add(start, dir, far / 2), far / 2 + width + 1.5).filter((target) => {
    if (struck.has(target.id)) return false;
    try {
      if (nearestOnRay(start, dir, far, bodyCentre(target)).off > width) return false;
    } catch {
      return false; // gone in this very tick
    }
    struck.add(target.id);
    return true;
  });
}

/** Turns to whoever was struck last, so that the next tap goes right back through them. @param {Player} player @param {Entity | undefined} target */
function turnTo(player, target) {
  safely(() => {
    if (target?.isValid && isAlive(player)) player.tryTeleport(player.location, { keepVelocity: false, facingLocation: bodyCentre(target) });
  });
}

/**
 * Toward whoever is aimed at and past them, or along the view.
 * @param {Player} player @param {number} range @param {{ aim: number, past: number }} how
 */
function plan(player, range, { aim, past }) {
  const from = player.location;
  const grounded = player.isOnGround || player.isInWater;
  const target = aimedAt(player, targetsNear(player, from, range + 2), range, aim);
  if (target) {
    const way = sub(target.location, from);
    const across = Math.hypot(way.x, way.z);
    const steep = !grounded || Math.abs(way.y) > Math.max(1.2, across * STEEP);
    return { ...course(player.dimension, from, steep ? unit(way) : flat(way), (steep ? length(way) : across) + past, !steep), target };
  }
  const view = player.getViewDirection();
  const leap = !grounded || view.y > Math.sin((LEAP * Math.PI) / 180);
  return { ...course(player.dimension, from, leap ? view : flat(view), range, !leap), target };
}

/** @param {Player} player @param {PlayerState} st @param {boolean} maximum @returns {CastResult} */
export function castFrameRun(player, st, maximum) {
  if (player.getComponent("minecraft:riding")) return "jjk.toast.run_blocked";
  if (maximum) return starOfRuns(player, st);
  const { range, ticks, width, damage, push: force, lift } = MOVES.frame_run;
  const now = system.currentTick;
  const level = speedOf(st, now);
  const from = player.location;
  const back = player.isSneaking;
  const way = back ? wayBack(player, now) : plan(player, range + level * SPEED.farther, MOVES.frame_run);
  if (way.far < LEAST) return "jjk.toast.run_blocked";

  const cast = beginCast(st, "frame_run", ticks);
  /** @type {Set<string>} */
  const struck = new Set();
  /** @type {Entity | undefined} */
  let last;
  lastRuns.set(player.id, { from, dim: player.dimension.id, at: now });
  look.run(player, way.places, level);
  rush(player, way.places, ticks, (a, b) => {
    const dir = flat(sub(b, a));
    for (const target of onTheWay(player, a, b, width, struck)) {
      safely(() => {
        look.strike(target.dimension, bodyCentre(target), dir);
        if (!techniqueDamage(player, target, damage)) return;
        last = target;
        if (target.isValid) push(target, times(dir, -force), lift); // back to where the run began: the runner stands on the other side
      });
    }
  }, (arrived) => {
    endCast(st, cast);
    if (!arrived) return;
    // Only a free run at speed goes wrong: whoever runs at somebody has seen what is behind them.
    if (way.stopped === "wall" && level > 0 && !back && !way.target && struck.size === 0) return getStuck(player, st);
    speedUp(player, st);
    turnTo(player, last);
  });
  return undefined;
}

/** To where the last run began. Without one: backwards, away from what is in front. @param {Player} player @param {number} now @returns {import("./course.js").Course & { target?: Entity }} */
function wayBack(player, now) {
  const { range, back } = MOVES.frame_run;
  const from = player.location;
  const last = lastRuns.get(player.id);
  if (last && last.dim === player.dimension.id && now - last.at <= back.within) {
    const way = sub(last.from, from);
    const far = length(way);
    if (far >= LEAST && far <= back.far) {
      const across = Math.hypot(way.x, way.z);
      const steep = Math.abs(way.y) > Math.max(1.2, across * STEEP);
      return course(player.dimension, from, steep ? unit(way) : flat(way), steep ? far : across, !steep);
    }
  }
  return course(player.dimension, from, times(flat(player.getViewDirection()), -1), range, true);
}

/**
 * Maximum output: one run after the other without a pause, a star around whoever is there. With more enemies each run takes another one.
 * @param {Player} player @param {PlayerState} st @returns {CastResult}
 */
function starOfRuns(player, st) {
  const { runs, every, reach, round, damage } = MOVES.frame_run.maximum;
  const first = aimedAt(player, targetsNear(player, player.location, reach), reach, 30) ?? nearest(player, reach);
  if (!first) return "jjk.toast.no_target";
  const cast = beginCast(st, "frame_run", runs * every + RUN_TICKS);
  const stop = () => endCast(st, cast);
  /** When each of them was struck last. @type {Map<string, number>} */
  const struckAt = new Map();
  let target = first;
  let made = 0;
  let next = 0;
  const start = sub(player.location, first.location);
  let angle = Math.atan2(start.z, start.x);

  toast(player, "jjk.toast.keep_up", undefined, "frames");
  look.star(player, first.location, round);
  startEffect("star of runs", player, (now) => {
    restMaximum(st);
    if (now < next) return false;
    if (made >= runs || !isAlive(player)) {
      stop();
      speedUp(player, st, SPEED.most);
      turnTo(player, target);
      return true;
    }
    const around = targetsNear(player, player.location, reach).sort((a, b) => (struckAt.get(a.id) ?? 0) - (struckAt.get(b.id) ?? 0) || length(sub(a.location, player.location)) - length(sub(b.location, player.location)));
    if (around.length === 0) {
      made = runs;
      return false;
    }
    if (made > 0 || !target.isValid) target = around[0];
    made++;
    next = now + every;
    angle += STAR;
    const { location } = target;
    const goal = { x: location.x + Math.cos(angle) * round, y: location.y, z: location.z + Math.sin(angle) * round };
    const from = player.location;
    const way = sub(goal, from);
    const steep = Math.abs(way.y) > Math.max(1.2, Math.hypot(way.x, way.z) * STEEP);
    const { places } = course(player.dimension, from, steep ? unit(way) : flat(way), steep ? length(way) : Math.hypot(way.x, way.z), !steep);
    const dir = flat(way);
    const chosen = target;
    /** @type {Set<string>} */
    const struck = new Set([chosen.id]);
    /** @param {Entity} body */
    const hurt = (body) => safely(() => {
      struckAt.set(body.id, now);
      look.strike(body.dimension, bodyCentre(body), dir);
      techniqueDamage(player, body, damage);
    });
    look.run(player, places, SPEED.most);
    blurred.set(player.id, next + BLUR); // between two of them, too
    rush(player, places, RUN_TICKS, (a, b) => onTheWay(player, a, b, MOVES.frame_run.width, struck).forEach(hurt), (arrived) => {
      if (!arrived) return;
      if (chosen.isValid) hurt(chosen);
      turnTo(player, chosen);
    });
    return false;
  }, stop);
  return undefined;
}

/** @param {Player} player @param {number} reach @returns {Entity | undefined} */
function nearest(player, reach) {
  const here = bodyCentre(player);
  const far = (/** @type {Entity} */ body) => length(sub(bodyCentre(body), here));
  return targetsNear(player, here, reach).filter((body) => canSee(player.dimension, here, bodyCentre(body))).sort((a, b) => far(a) - far(b))[0];
}

// ---------------------------------------------------------------- a picture

/** Touch it, and it is a picture. Tap again while it is one, and it flies. @param {Player} player @param {PlayerState} st @param {boolean} maximum @returns {CastResult} */
export function castFreezeFrame(player, st, maximum) {
  if (maximum) return wholeScene(player, st);
  const mine = pictureBy(player.id);
  if (mine) return kick(player, mine);
  const { reach, aim, ticks, again, crack } = MOVES.freeze_frame;
  const target = aimedAt(player, targetsNear(player, player.getHeadLocation(), reach + 2), reach, aim);
  if (!target) return "jjk.toast.no_target";
  if (!canFreeze(target.id)) return "jjk.toast.frozen_again";
  if (isSteady(target)) return "jjk.toast.unstoppable";
  look.touch(player);
  freeze(target, player, ticks, {
    crack, again, byHand: true,
    ended: () => {
      if (player.isValid) startCooldown(player, getState(player), "freeze_frame");
    },
  });
  return { cooldown: AGAIN_TICKS };
}

/** The picture flies off and breaks on whatever it hits. @param {Player} player @param {import("./pictures.js").Picture} picture @returns {CastResult} */
function kick(player, picture) {
  const { reach, speed, far, near, crash, radius, shards, grip } = MOVES.freeze_frame.kick;
  const { target, size, crack, glass } = picture;
  const dim = player.dimension;
  if (target.dimension.id !== dim.id || length(sub(bodyCentre(target), bodyCentre(player))) > reach) return "jjk.toast.picture_far";
  const view = player.getViewDirection();
  const dir = unit({ x: view.x, y: Math.max(-0.1, Math.min(0.5, view.y)) + 0.06, z: view.z });

  /** @param {Vector3} at the middle of the picture @param {boolean} flew */
  const smash = (at, flew) => {
    endPicture(picture, "broken");
    look.crash(glass, dim, at, size);
    safely(() => techniqueDamage(player, target, crack + (flew ? crash : 0)));
    for (const other of targetsNear(player, at, radius)) {
      if (other.id !== target.id) safely(() => techniqueDamage(player, other, shards));
    }
  };
  look.kick(player, dir);
  if (target instanceof PlayerClass || gripOn(target) < grip) {
    smash(bodyCentre(target), false); // too heavy to fly: it breaks where it stands
    return { ce: 0 };
  }
  endPicture(picture, "kicked");
  const half = size / 2;
  let left = far;
  let place = target.location;
  startEffect("kick", player, () => {
    if (!target.isValid) {
      look.clear(glass);
      return true;
    }
    const from = place;
    for (let i = 0; i < LOOP.fast; i++) {
      const travel = Math.min(left, speed);
      const middle = add(place, { x: 0, y: half, z: 0 });
      const clear = clearDistance(dim, middle, dir, travel + 0.5) - 0.5;
      const others = targetsNear(player, add(middle, dir, travel / 2), travel / 2 + near + 1).filter((other) => other.id !== target.id && nearestOnRay(middle, dir, travel, bodyCentre(other)).off <= near + 0.4);
      const to = add(place, dir, Math.max(0, Math.min(travel, clear)));
      const moved = target.tryTeleport(to, { checkForBlocks: true });
      if (moved) place = to;
      left -= travel;
      if (!moved || clear < travel || others.length > 0 || left <= 0) {
        look.pictureFlight(glass, dim, from, place, size);
        smash(add(place, { x: 0, y: half, z: 0 }), true);
        return true;
      }
    }
    look.pictureFlight(glass, dim, from, place, size);
    return false;
  }, () => look.clear(glass));
  return { ce: 0 };
}

/** Maximum output: one hand on the ground, and everybody around is in the same frame. Then it breaks. @param {Player} player @param {PlayerState} st @returns {CastResult} */
function wholeScene(player, st) {
  const { windup, radius, ticks, playerTicks, damage } = MOVES.freeze_frame.maximum;
  const { crack, again } = MOVES.freeze_frame;
  const dim = player.dimension;
  const cast = beginCast(st, "freeze_frame", windup);
  const stop = () => endCast(st, cast);
  /** @type {import("./pictures.js").Picture[]} */
  let taken = [];
  let until = 0;
  let centre = player.location;
  toast(player, "jjk.toast.hold_still", undefined, "frames");
  startEffect("whole scene", player, (now) => {
    if (now < cast.until) {
      look.sceneCharge(player, (now - cast.startedAt) / windup, radius);
      return false;
    }
    restMaximum(st);
    if (until === 0) {
      stop();
      until = now + ticks;
      centre = player.location;
      look.scene(player, centre, radius, ticks);
      for (const target of targetsNear(player, centre, radius)) {
        if (!isPicture(target.id) && !isSteady(target)) safely(() => void taken.push(freeze(target, player, target instanceof PlayerClass ? playerTicks : ticks + LOOP.fast, { crack, again })));
      }
      return false;
    }
    if (now < until) return false;
    look.sceneBreak(dim, centre, radius);
    // whoever still is a picture breaks with it
    taken = taken.filter((picture) => isPicture(picture.id) && picture.target.isValid);
    for (const picture of taken) {
      endPicture(picture, "broken");
      safely(() => techniqueDamage(player, picture.target, damage));
    }
    return true;
  }, () => {
    stop();
    look.sceneBreak(dim, centre, radius);
  });
  return undefined;
}

// ---------------------------------------------------------------- the missing frame

/** For a second the next blow finds nobody: they are behind it already. @param {Player} player @param {PlayerState} st @param {boolean} maximum @returns {CastResult} */
export function castMissingFrame(player, st, maximum) {
  const ticks = maximum ? MOVES.missing_frame.maximum.ticks : MOVES.missing_frame.ticks;
  const begun = system.currentTick;
  const stance = { until: begun + ticks, great: maximum, restUntil: 0 };
  waiting.set(player.id, stance);
  look.stance(player, 0, maximum);
  if (maximum) toast(player, "jjk.toast.keep_up", undefined, "frames");
  startEffect("missing frame", player, (now) => {
    if (waiting.get(player.id) !== stance) return true;
    if (now >= stance.until) {
      waiting.delete(player.id);
      look.stanceOver(player);
      return true;
    }
    if (maximum) restMaximum(st);
    look.stance(player, (now - begun) / ticks, maximum);
    return false;
  }, () => waiting.delete(player.id));
  return undefined;
}

/**
 * Asked by the entityHurt before-event, so it only reads the world; everything else is deferred. The landing after a leap counts, too.
 * @param {Player} player @param {import("@minecraft/server").EntityDamageSource} source @returns {boolean} true = it finds nobody
 */
export function slipsAway(player, { cause, damagingEntity, damagingProjectile }) {
  const now = system.currentTick;
  if (cause === EntityDamageCause.fall) {
    const soft = now < (landings.get(player.id) ?? 0);
    landings.delete(player.id);
    return soft;
  }
  if (!damagingEntity && !damagingProjectile) return false;
  if (now < (blurred.get(player.id) ?? 0)) return true;
  const stance = waiting.get(player.id);
  if (!stance || now >= stance.until || !damagingEntity || damagingEntity.id === player.id || isStill(player.id)) return false;
  if (now < stance.restUntil) return true;
  const { grace, maximum } = MOVES.missing_frame;
  blurred.set(player.id, now + grace);
  stance.restUntil = now + maximum.rest;
  if (!stance.great) waiting.delete(player.id);
  system.run(() => safely(() => answer(player, damagingEntity, stance.great)));
  return true;
}

/** Behind whoever struck, who is a picture before they have turned round. @param {Player} player @param {Entity} foe @param {boolean} great */
function answer(player, foe, great) {
  if (!isAlive(player)) return;
  const { range, answered, maximum } = MOVES.missing_frame;
  const { ticks, again, crack } = MOVES.freeze_frame;
  const st = getState(player);
  const from = player.location;
  toast(player, "jjk.toast.too_slow", undefined, "good");
  if (!great) startCooldown(player, st, "missing_frame", answered);
  speedUp(player, st);
  const near = foe.isValid && foe.dimension.id === player.dimension.id && length(sub(foe.location, from)) <= range;
  const spot = near ? spotBehind(player.dimension, foe) : undefined;
  if (spot) player.tryTeleport(spot, { keepVelocity: false, facingLocation: bodyCentre(foe) });
  look.slip(player.dimension, from, spot ?? from);
  if (!near) return;
  if (great) techniqueDamage(player, foe, maximum.damage);
  if (foe.isValid && canFreeze(foe.id) && !isSteady(foe)) freeze(foe, player, great ? maximum.rest : ticks, { crack, again: great ? 0 : again });
}

/** Right behind them, or as near to that as there is room. @param {Dimension} dim @param {Entity} foe @returns {Vector3 | undefined} */
function spotBehind(dim, foe) {
  const ahead = flat(foe.getViewDirection());
  const away = MOVES.missing_frame.behind;
  for (const degrees of [180, 140, 220, 100, 260, 0]) {
    const turn = (degrees * Math.PI) / 180;
    const way = { x: ahead.x * Math.cos(turn) - ahead.z * Math.sin(turn), y: 0, z: ahead.x * Math.sin(turn) + ahead.z * Math.cos(turn) };
    for (const lift of [0, 1, -1]) {
      const feet = add({ ...foe.location, y: Math.floor(foe.location.y + 0.01) + lift }, way, away);
      try {
        if (isSafeToStand(dim, feet) && fitsPlayer(dim, feet)) return feet;
      } catch {
        // not loaded: not a place to stand
      }
    }
  }
  return undefined;
}

// ---------------------------------------------------------------- top speed

/** Twenty-four frames, one behind the other along the way, and then straight through all of them. @param {Player} player @param {PlayerState} st @param {boolean} maximum @returns {CastResult} */
export function castTopSpeed(player, st, maximum) {
  if (player.getComponent("minecraft:riding")) return "jjk.toast.run_blocked";
  const great = MOVES.top_speed.maximum;
  const { aim, past, ticks, width } = MOVES.top_speed;
  const { charge, range, damage, boom } = maximum ? { ...MOVES.top_speed, ...great } : MOVES.top_speed;
  const dim = player.dimension;
  const cast = beginCast(st, "top_speed", charge);
  const stop = () => endCast(st, cast);
  const reach = () => range + speedOf(st) * SPEED.farther;
  let said = 0;

  giveEffect(player, "minecraft:slowness", charge + LOOP.fast, 3);
  startEffect("top speed", player, (now) => {
    const ratio = Math.min(1, (now - cast.startedAt) / charge);
    if (now < cast.until) {
      const eye = player.getHeadLocation();
      const target = aimedAt(player, targetsNear(player, eye, reach() + 2), reach(), aim);
      const dir = target ? unit(sub(bodyCentre(target), eye)) : player.getViewDirection();
      const far = target ? length(sub(bodyCentre(target), eye)) : clearDistance(dim, eye, dir, reach());
      if (maximum && said < 3 && ratio >= said / 3) {
        said++;
        toast(player, `jjk.chant.mach.${said}`, undefined, "frames");
        look.mach(player, said);
      }
      look.drawFrames(player, dir, far, ratio, maximum);
      return false;
    }
    stop();
    if (maximum) restMaximum(st);
    const way = plan(player, reach(), { aim, past });
    const from = player.location;
    /** @type {Set<string>} */
    const struck = new Set();
    /** @type {Entity | undefined} */
    let last;
    look.topSpeed(player, way.places, maximum);
    rush(player, way.far < LEAST ? [from, from] : way.places, ticks, (a, b) => {
      const dir = flat(sub(b, a));
      for (const target of onTheWay(player, a, b, width, struck)) {
        safely(() => {
          look.strike(target.dimension, bodyCentre(target), dir);
          techniqueDamage(player, target, damage);
          last = target;
        });
      }
    }, (arrived) => {
      if (!arrived) return;
      speedUp(player, st, SPEED.most);
      turnTo(player, last);
      sonicBoom(player, last?.isValid ? bodyCentre(last) : bodyCentre(player), flat(sub(player.location, from)), boom, struck, maximum);
    });
    return true;
  }, stop);
  return undefined;
}

/**
 * It arrives after the runner: whoever was on the way is thrown, whoever stood beside it is hurt as well.
 * @param {Player} player @param {Vector3} at @param {Vector3} dir @param {{ radius: number, damage: number, edge: number, push: number, lift: number }} boom @param {Set<string>} struck @param {boolean} great
 */
function sonicBoom(player, at, dir, { radius, damage, edge, push: force, lift }, struck, great) {
  look.boom(player.dimension, at, dir, radius, great);
  for (const target of targetsNear(player, at, radius)) {
    safely(() => {
      const away = sub(bodyCentre(target), at);
      const wide = Math.hypot(away.x, away.z);
      const out = wide > 0.6 ? { x: away.x / wide, z: away.z / wide } : dir;
      const strength = 1 - (1 - edge) * Math.min(1, length(away) / radius);
      if (!struck.has(target.id)) techniqueDamage(player, target, damage * strength);
      if (target.isValid) push(target, { x: out.x * force * strength, z: out.z * force * strength }, lift);
    });
  }
}

export function registerProjection() {
  world.afterEvents.playerLeave.subscribe(({ playerId }) => {
    for (const memory of [blurred, landings, lastRuns, waiting]) memory.delete(playerId);
  });
}

/**
 * The Lurker: a heap of stone that hunts in a pack. This file is one body: what it senses, where it puts its feet, what it does.
 * Who plays which part and whose turn it is to strike is in lurker_pack.js, sounds and dust are in lurker_fx.js.
 *
 * A script cannot give a path-finding order. So everything close and quiet (stalking, circling, backing off, the ridge) is steered
 * here, one step ahead at a time, and the long way and every dead end are left to the goals of the entity file (jjk:hunt).
 */
import { LiquidType, system, world } from "@minecraft/server";
import {
  act, breakOff, facing, glide, heading, isAlive, isDoing, isPrey, isWatched, mindOf, mindsOf, preyNear, strike, think, turnTo, victimsNear, yawOf,
} from "./brain.js";
import { LURKER, SPAWN } from "./config.js";
import { addSpawner, between, crowd, findHide, holdsBody } from "./curses.js";
import { lurkerBurst } from "./fx.js";
import * as fx from "./lurker_fx.js";
import {
  bearing, BEHIND, isOpenFor, LED, lesson, mourn, planFor, remember, shareOf, strikeBegins, strikeOver, sweep, TYPE, upset, wrap,
} from "./lurker_pack.js";
import { add, canSee, dot, unit } from "./space.js";

/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("./brain.js").Mind<Memory>} Lurker */

/**
 * @typedef {object} Memory
 * @property {number} mood jjk:mood at the last thought
 * @property {Player | undefined} prey whom it hunts
 * @property {"face" | "flank"} role
 * @property {number} post where a flanker wants to wait, in degrees off the prey's view
 * @property {number} side the way it goes round: 1 or -1
 * @property {import("./lurker_pack.js").Order} order what the pack wants from it next
 * @property {boolean} eager it has been stared at for long enough
 * @property {Vector3 | undefined} way where its feet go; undefined = it stands
 * @property {number} speed
 * @property {number} stuck thoughts in a row without a free way
 * @property {number} goalsUntil until then the goals of the entity file walk it
 * @property {number} reel until then it goes where it is pushed
 * @property {boolean} coiled in the tell of a leap: a hit breaks it off
 * @property {boolean} over its strike has landed or missed: the next one may begin while it gets up
 * @property {boolean} below under the ground
 * @property {number} seenAt when it last knew where the prey is
 * @property {number} stared ticks somebody has been looking at it
 * @property {number} slipUntil until then it gets out of reach and out of sight
 * @property {number} looked to how many sides it has looked for cover meanwhile
 * @property {number} swayAt
 * @property {boolean} still it stands and drums until it sways on
 * @property {number} drumAt
 * @property {number} feintAt
 * @property {number} wakeAt it has heard a call and gets up then
 * @property {number} digAt not before this tick
 * @property {number} sulkUntil it has had enough of a prey in the light
 */

/** Values of jjk:mood that matter here, see entities/lurker.json. */
const MOOD = { hiding: 0, creeping: 6, fading: 7, startled: 8, searching: 9 };
/** The ways of moving: the event that starts them, and where the body turns meanwhile. */
const WAYS = {
  stalk: { event: "jjk:stalk", look: "way" }, freeze: { event: "jjk:freeze", look: "" }, circle: { event: "jjk:circle", look: "prey" },
  retreat: { event: "jjk:retreat", look: "prey" }, hunt: { event: "jjk:hunt", look: "" },
};
const LONG = 1199; // ticks of one way of moving before it is begun anew
const THINK = 5; // ticks between two thoughts; the entity's own legs do not wait for them
const EYE = 0.6; // blocks above the ground
const AHEAD = 1.1; // blocks it looks ahead at least
const BEND = 40; // degrees it tries to one side when the straight way is shut, and once more
const DEAD_END = 4; // thoughts in a row
const DETOUR = 60; // ticks it then leaves to the goals
const TURN = 15; // degrees per tick
const REEL = 8; // ticks a blow moves it
const SHOVED = 0.25; // faster than its own feet by this much: something else has hold of it
const NEAR = 8; // blocks within which it hears its prey anyway
const FRONT = 45; // degrees off the middle of the view the face stays within
const IN_PLACE = 14; // degrees
const CLOSING = 40; // degrees from its post it comes nearer
const STILL = 0.45; // how often the face stands and drums instead of swaying on
const DRUM = 30; // ticks between two runs of the fingers, as in the clip
const EDGED = 0.7; // cosine: what counts as looking at the face
const LOCK = 4; // ticks before the leap from which on it does not turn any more
const AIR = 18; // the longest leap, in ticks
const HOP = { up: 0.42, ticks: 9.5, most: 0.62 }; // lift, ticks until it comes down on somebody, top speed; further away it leaps higher
const FLAT_HOP = { up: 0.26, ticks: 6.5, most: 0.9 };
const COVER = 3; // blocks to the side where it looks for something to hide behind
const LEAD = 0.6; // it leaps this far of the way ahead of somebody who runs: straight on does not help, a turn does
const BITE = { wide: 0.9, high: 1.1 };
const ASIDE = 0.6; // blocks: that was a step aside
const ARRIVED = 1.1;
const RIDGE_FX = 3;
const RIDGE_SOUND = 12;

/** @param {Vector3} at @param {number} y @returns {Vector3} */
const raised = (at, y) => ({ x: at.x, y: at.y + y, z: at.z });
/** @param {Vector3} a @param {Vector3} b */
const apart = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
/** A flat direction turned by so many degrees, clockwise seen from above. @param {Vector3} way @param {number} degrees @returns {Vector3} */
function turned(way, degrees) {
  const a = (degrees * Math.PI) / 180;
  return { x: way.x * Math.cos(a) - way.z * Math.sin(a), y: 0, z: way.x * Math.sin(a) + way.z * Math.cos(a) };
}
/** Round the prey and to or from it at once. @param {Vector3} out @param {number} round 1 = with the clock @param {number} away 1 = straight away from it */
const blend = (out, round, away) => unit({ x: -out.z * round + out.x * away, y: 0, z: out.x * round + out.z * away });
/** @param {number} v */
const clamp = (v) => Math.max(-1, Math.min(1, v));

// ---------------------------------------------------------------- the ground ahead

/**
 * How much higher or lower one can stand there; undefined for a wall, an edge or water. One step up, two down.
 * @param {Dimension} dimension @param {Vector3} at @returns {number | undefined}
 */
function footing(dimension, at) {
  try {
    let level = [0, 1].find((y) => holdsBody(dimension, raised(at, y)));
    if (level === undefined && dimension.getBlock(at)?.isLiquidBlocking(LiquidType.Water) === false) level = [-1, -2].find((y) => holdsBody(dimension, raised(at, y)));
    return level !== undefined && dimension.getBlock(raised(at, level))?.isLiquid === false ? level : undefined;
  } catch {
    return undefined; // the edge of the world, or of what is loaded
  }
}

/** Firm ground for as far as it gets until the next thought, and not into the light. @param {Entity} entity @param {Vector3} way @param {number} [speed] */
function leadsOn({ dimension, location }, way, speed = 0) {
  const far = Math.max(AHEAD, speed * THINK + 0.3);
  const steps = Math.ceil(far / 0.6); // close enough together not to miss the corner of a wall or of a pool
  let step = 0;
  for (let i = 1; i <= steps; i++) {
    const level = footing(dimension, add(location, way, (far * i) / steps));
    if (level === undefined) return false;
    step = level;
  }
  const light = dimension.getLightLevel(raised(add(location, way, far), step));
  return light <= LURKER.light || light < dimension.getLightLevel(location);
}

/** Takes the free way nearest to where it wants to go. False when there is none. @param {Lurker} mind @param {Vector3} want flat, length 1 @param {number} speed */
function steer({ entity, data: me }, want, speed) {
  const side = me.stuck % 2 === 0 ? me.side : -me.side;
  me.speed = speed;
  me.way = [0, BEND * side, 2 * BEND * side].map((degrees) => turned(want, degrees)).find((way) => leadsOn(entity, way, speed));
  me.stuck = me.way ? 0 : me.stuck + 1;
  return me.way !== undefined;
}

/** One tick of its own feet. @param {Lurker} mind @param {string} look where the body turns: "way", "prey" or not at all */
function carry({ entity, data: me }, look) {
  const now = system.currentTick;
  if (now < me.reel) return;
  const { x, z } = entity.getVelocity();
  if (Math.hypot(x, z) > me.speed + SHOVED) {
    me.reel = now + REEL;
    return;
  }
  if (me.way) glide(entity, me.way, me.speed);
  if (look === "way" && me.way) turnTo(entity, add(entity.location, me.way), TURN);
  else if (look === "prey" && me.prey?.isValid) turnTo(entity, me.prey.location, TURN);
}

/** Goes on moving this way, or changes over to it. @param {Lurker} mind @param {keyof typeof WAYS} name */
function go(mind, name) {
  if (isDoing(mind, name)) return;
  const { event, look } = WAYS[name];
  act(mind, { name, event, steps: { [`0-${LONG}`]: () => carry(mind, look) }, length: LONG });
}

/** Leaves the way to the goals of the entity file. @param {Lurker} mind @param {number} now @param {number} ticks */
function walk(mind, now, ticks) {
  mind.data.way = undefined;
  mind.data.goalsUntil = now + ticks;
  mind.data.stuck = 0;
  go(mind, "hunt");
}

// ---------------------------------------------------------------- senses

/** Somebody has it on their screen, with nothing in between. One ray at most. @param {Entity} entity @param {number} [edge] */
function isStaredAt(entity, edge = LURKER.stare.edge) {
  const at = raised(entity.location, EYE);
  const one = entity.dimension.getPlayers({ location: at, maxDistance: LURKER.call.reach, closest: 4 }).find((player) => isWatched(player, at, edge));
  return one !== undefined && canSee(entity.dimension, one.getHeadLocation(), at);
}

/** @param {Entity} entity @param {Player} prey */
const sees = (entity, prey) => canSee(entity.dimension, raised(entity.location, EYE), prey.getHeadLocation());

/** Heaps that would come if it called. @param {Lurker} mind @returns {Lurker[]} */
function sleepersNear({ id, entity }) {
  const { location, dimension } = entity;
  return mindsOf(TYPE).filter((other) =>
    other.id !== id && other.data?.mood === MOOD.hiding && !other.data.prey && other.entity.dimension.id === dimension.id && apart(other.entity.location, location) <= LURKER.call.reach);
}

/** The head stays on the prey while the body goes elsewhere. Sent to the players only when it changes by enough to see. @param {Lurker} mind */
function lookAtPrey({ entity, data: me }) {
  if (!me.prey) return;
  const off = wrap(yawOf(heading(entity.location, me.prey.location)) - entity.getRotation().y);
  const gaze = Math.max(-75, Math.min(75, Math.round(off / 15) * 15)); // the neck does not turn further
  if (gaze !== entity.getProperty("jjk:gaze")) entity.setProperty("jjk:gaze", gaze);
}

// ---------------------------------------------------------------- lying in wait

/** @param {Lurker} mind @param {number} now */
function lieInWait(mind, now) {
  const { entity, data: me } = mind;
  if (me.prey) {
    if (!isPrey(me.prey)) me.prey = undefined;
    else if (now >= me.wakeAt) getUp(mind, me.prey, { quiet: true });
    return;
  }
  if (me.mood !== MOOD.hiding || now < me.sulkUntil || Math.floor(now / THINK) % 2 === 1) return;
  const [prey] = preyNear(entity, LURKER.notice);
  if (!prey) return;
  const near = apart(entity.location, prey.location) <= LURKER.wake;
  if (!near && (sleepersNear(mind).length === 0 || now < planFor(prey, now).callAt)) return;
  if (!sees(entity, prey)) return;
  if (near) getUp(mind, prey, { then: () => ambush(mind, prey) });
  else getUp(mind, prey, { quiet: true, then: () => call(mind, prey) });
}

/**
 * Out of its hiding place. `told`: the game has fired jjk:burst already, because it was hit or somebody came too close.
 * @param {Lurker} mind @param {Player} prey @param {{ quiet?: boolean, told?: boolean, then?: () => void }} [how]
 */
function getUp(mind, prey, { quiet = false, told = false, then } = {}) {
  if (isDoing(mind, "burst")) return;
  const { entity, data: me } = mind;
  me.prey = prey;
  me.seenAt = system.currentTick;
  me.mood = 1;
  act(mind, {
    name: "burst",
    event: told ? undefined : "jjk:burst",
    steps: {
      0: () => (quiet ? fx.rise : lurkerBurst)(entity.dimension, entity.location),
      "0-9": () => prey.isValid && turnTo(entity, prey.location, TURN),
    },
    length: 10, // as long as the clip
    stop: (done) => {
      if (done && isPrey(prey)) then?.();
    },
  });
}

/** Somebody has come too close: out, and straight at them. @param {Lurker} mind @param {Player} prey */
function ambush(mind, prey) {
  const { far } = bearing(mind.entity, prey);
  if (far <= LURKER.pounce.most && isOpenFor(prey, system.currentTick) && canLeapAt(mind.entity, prey)) pounce(mind, prey, { tell: LURKER.pounce.after });
}

/** Rattles its plates until the others hear it. @param {Lurker} mind @param {Player} prey */
function call(mind, prey) {
  const { entity } = mind;
  const { ticks, again } = LURKER.call;
  const now = system.currentTick;
  planFor(prey, now).callAt = now + again;
  act(mind, {
    name: "call",
    event: "jjk:call",
    steps: {
      [`0-${ticks}`]: (tick) => {
        if (prey.isValid) turnTo(entity, prey.location, TURN);
        if (tick % 5 === 0) fx.call(entity.dimension, entity.location, tick === 0); // five beats of the throat, as in the clip
      },
      [ticks]: () => {
        for (const { data } of sleepersNear(mind)) {
          const [least, most] = LURKER.answer;
          data.prey = prey;
          data.wakeAt = now + ticks + between(least, most);
        }
      },
    },
    length: ticks,
  });
}

// ---------------------------------------------------------------- the hunt

/** @param {Lurker} mind @param {number} now */
function hunt(mind, now) {
  const { entity, data: me } = mind;
  if (!isPrey(me.prey) || me.prey.dimension.id !== entity.dimension.id) me.prey = preyNear(entity, LURKER.notice)[0];
  const { prey } = me;
  if (!prey) return lose(mind);
  const spot = bearing(entity, prey);
  if (spot.far > LURKER.chase) return lose(mind);
  if (entity.isInWater) return wade(mind);

  const { lit } = planFor(prey, now);
  if (lit > LURKER.sulk.after) {
    me.sulkUntil = now + LURKER.sulk.ticks;
    return lose(mind);
  }
  lookAtPrey(mind);
  if (me.order && obey(mind, prey, now)) return;

  const seen = now >= me.slipUntil && isStaredAt(entity); // one ray per thought: while it slips away it looks for cover instead
  // It hears you when you are near, it knows when you look at it, and now and then it looks for itself.
  if (seen || spot.far < NEAR || (Math.floor(now / THINK) % 4 === 0 && sees(entity, prey))) me.seenAt = now;
  if (now - me.seenAt > LURKER.patience) return lose(mind);
  if (now < me.goalsUntil) return;
  if (spot.far > LURKER.far) return walk(mind, now, 4 * THINK);
  if (entity.dimension.getLightLevel(entity.location) > LURKER.light) shun(mind, spot, now);
  else if (now < me.slipUntil) slip(mind, spot);
  else if (me.role === "face") showItself(mind, spot, now);
  else workRound(mind, spot, seen, lit > 0, now);
}

/** @typedef {ReturnType<typeof bearing>} Spot */

/** In front of you, just out of reach: it sways, drums, feints, and wants to be looked at. @param {Lurker} mind @param {Spot} spot @param {number} now */
function showItself(mind, { angle, far, out }, now) {
  const { entity, data: me } = mind;
  const { near, far: most, sway, feint: gap } = LURKER.face;
  const prey = /** @type {Player} */ (me.prey);
  me.stared = 0;
  if (planFor(prey, now).callAt <= now && sleepersNear(mind).length > 0) return call(mind, prey);
  if (now >= me.swayAt) {
    me.swayAt = now + between(sway[0], sway[1]);
    me.side = -me.side;
    me.still = Math.random() < STILL;
    me.drumAt = now;
  }
  if (me.still && !me.way && now >= me.drumAt) {
    me.drumAt = now + DRUM;
    fx.drum(entity.dimension, entity.location);
  }
  if (Math.abs(angle) > FRONT) me.side = angle > 0 ? -1 : 1; // back into their view
  if (me.feintAt === 0) me.feintAt = now + between(sway[0], gap[0]);
  if (now >= me.feintAt && far < most && far > LURKER.pounce.least) {
    me.feintAt = now + between(gap[0], gap[1]);
    if (isWatched(prey, raised(entity.location, EYE), EDGED)) return feint(mind, prey);
  }
  const away = far < near ? 1 : far > most ? -1 : 0;
  if (away === 0 && me.still && Math.abs(angle) <= FRONT) me.way = undefined;
  else if (!steer(mind, blend(out, away === 1 ? me.side * 0.4 : me.side, away), away === 1 ? LURKER.speed.back : LURKER.speed.circle) && me.stuck >= DEAD_END) return walk(mind, now, DETOUR);
  const sidles = me.way ? me.side : 0;
  if (sidles !== entity.getProperty("jjk:side")) entity.setProperty("jjk:side", sidles);
  go(mind, away === 1 ? "retreat" : "circle");
}

/** @param {Memory} me @param {number} ticks */
function slipAway(me, ticks) {
  me.slipUntil = system.currentTick + ticks;
  me.looked = 0;
}

/** Aside and away, faster than one can walk after it, and behind something if there is something to either side. @param {Lurker} mind @param {Spot} spot */
function slip(mind, { angle, out }) {
  const { entity, data: me } = mind;
  if (me.looked === 0) me.side = angle >= 0 ? 1 : -1; // towards their back
  if (me.looked < 2 && me.prey) {
    const there = raised(add(entity.location, blend(out, me.side, 0.3), COVER), EYE);
    if (canSee(entity.dimension, me.prey.getHeadLocation(), there)) {
      me.side = -me.side; // the other side at the next thought, and after that back to the first one
      me.looked++;
    } else me.looked = 2;
  }
  if (!steer(mind, blend(out, me.side, 1), LURKER.speed.slip)) me.slipUntil = 0;
  go(mind, "stalk");
}

/** Round to your back, in a wide curve and then closer. Whoever looks at it sees it stand still in the middle of a step. @param {Lurker} mind @param {Spot} spot @param {boolean} seen @param {boolean} lit @param {number} now */
function workRound(mind, { angle, far, out }, seen, lit, now) {
  const { data: me } = mind;
  const { speed, stare, flank } = LURKER;
  if (seen) {
    me.way = undefined;
    if (!isDoing(mind, "freeze") && now >= me.reel) mind.entity.clearVelocity(); // in the middle of the step
    me.stared += THINK;
    if (me.stared >= stare.ticks) {
      me.stared = 0;
      if (me.eager || Math.random() < 0.5) slipAway(me, stare.slip);
      else me.eager = true;
    }
    return go(mind, "freeze");
  }
  me.stared = Math.max(0, me.stared - THINK);
  const rest = wrap(me.post - angle);
  const closing = Math.abs(rest) < CLOSING && !lit;
  const radius = closing ? flank.near : flank.round;
  if (Math.abs(rest) < IN_PLACE && Math.abs(radius - far) < 1) me.way = undefined;
  else if (!steer(mind, blend(out, clamp(rest / CLOSING), clamp((radius - far) / 2)), closing && far <= LURKER.pounce.most ? speed.stalk : speed.unseen) && me.stuck >= DEAD_END) return walk(mind, now, DETOUR);
  go(mind, "stalk");
}

/** Somebody has put a light beside it. @param {Lurker} mind @param {Spot} spot @param {number} now */
function shun(mind, { out }, now) {
  if (!steer(mind, out, LURKER.speed.slip) && mind.data.stuck >= DEAD_END) return walk(mind, now, DETOUR);
  go(mind, "retreat");
}

/** It cannot fight in water: out of it first. @param {Lurker} mind */
function wade(mind) {
  act(mind, { name: "wade", event: "jjk:creep", steps: {}, length: DETOUR });
}

/** The prey is gone: it looks round for a moment, then creeps away and hides again. @param {Lurker} mind */
function lose(mind) {
  mind.data.prey = undefined;
  mind.data.order = "";
  breakOff(mind);
  mind.entity.triggerEvent("jjk:search");
  sweep();
}

/** Searching or creeping away: whoever comes into sight is hunted again. @param {Lurker} mind @param {number} now */
function lookBack(mind, now) {
  const { entity, data: me } = mind;
  if (now < me.sulkUntil || Math.floor(now / THINK) % 2 === 1 || entity.isInWater) return;
  const [prey] = preyNear(entity, LURKER.notice);
  if (!prey || !sees(entity, prey)) return;
  me.prey = prey;
  me.seenAt = now;
  go(mind, "hunt");
}

// ---------------------------------------------------------------- strikes

/** From here on everybody else waits. @param {Memory} me @param {string} id of the prey */
function begin(me, id) {
  me.over = false;
  strikeBegins(id, system.currentTick);
}

/** It has landed, missed or been stopped: whoever is next may begin while this one gets up. @param {Memory} me @param {string} id */
function end(me, id) {
  if (!me.over) strikeOver(id, system.currentTick);
  me.over = true;
}

/** Does what the pack wants from it, if that works from here. One ray at most. @param {Lurker} mind @param {Player} prey @param {number} now @returns {boolean} */
function obey(mind, prey, now) {
  const { entity, data: me } = mind;
  const { order } = me;
  me.order = "";
  if (order === "leave") return flee(mind, true);
  if (order === "feint") return feint(mind, prey);
  me.eager = false;
  if (order === "claw") return claw(mind, prey);
  if (order === "under") return burrow(mind, prey, now);
  if (!canLeapAt(entity, prey)) return false;
  const { feint: first, late, low } = lesson(prey.id);
  const leap = () => pounce(mind, prey, { late: late ? LURKER.pounce.late : 0, lead: first, low });
  return first ? feint(mind, prey, leap) : leap();
}

/** A free line, and ground under whoever it lands on. @param {Entity} entity @param {Player} prey */
const canLeapAt = (entity, prey) => footing(entity.dimension, prey.location) !== undefined && sees(entity, prey);

/**
 * The leap: it draws back and hisses, lets go, and lies there for a moment. Harder from behind.
 * @param {Lurker} mind @param {Player} prey
 * @param {{ tell?: number, late?: number, lead?: boolean, low?: boolean }} how `lead`: to where a step aside ends; `low`: flat and fast, for somebody who jumps
 */
function pounce(mind, prey, { tell = LURKER.pounce.tell, late = 0, lead = false, low = false }) {
  const { entity, data: me } = mind;
  const { damage, behind, opening, push, lift } = LURKER.pounce;
  const { id } = prey;
  const up = tell + late;
  let way = facing(entity);
  let speed = 0;
  let hard = false;
  let from = prey.location;
  /** @type {"air" | "hit" | "down"} */
  let state = "air";
  me.way = undefined;
  me.coiled = true;
  act(mind, {
    name: "pounce",
    event: "jjk:coil",
    steps: {
      0: () => {
        begin(me, id);
        fx.coil(entity.dimension, entity.location);
      },
      [`0-${up - LOCK}`]: () => prey.isValid && turnTo(entity, prey.location, 2 * TURN),
      [up]: () => {
        me.coiled = false;
        if (!isPrey(prey)) return breakOff(mind);
        const { angle, far } = bearing(entity, prey);
        const hop = low ? FLAT_HOP : HOP;
        const step = prey.getVelocity();
        hard = Math.abs(angle) >= BEHIND;
        from = prey.location;
        const aim = add(from, { x: step.x, y: 0, z: step.z }, hop.ticks * (lead ? 1 : LEAD));
        way = heading(entity.location, aim);
        const long = Math.max(far, apart(entity.location, aim));
        const high = Math.max(1, long / hop.ticks / hop.most);
        speed = long / hop.ticks / high;
        entity.triggerEvent("jjk:leap");
        fx.leap(entity.dimension, entity.location);
        const rise = Math.max(0, from.y - entity.location.y) * 0.1; // a tenth of a block per tick more for every block up
        entity.clearVelocity();
        entity.applyImpulse({ x: way.x * speed, y: hop.up * high + rise, z: way.z * speed });
      },
      [`${up + 1}-${up + AIR}`]: (tick) => {
        if (state === "down") return;
        if (tick > up + 3 && entity.isOnGround) {
          if (state === "air") learnFrom(id, prey, from, way);
          state = "down";
          end(me, id);
          fx.landed(entity.dimension, entity.location);
          return;
        }
        glide(entity, way, state === "hit" ? speed * 0.4 : speed);
        if (state === "hit") return;
        const caught = victimsNear(entity.dimension, entity.location, BITE.wide, BITE.high).find(isPrey);
        if (!caught) return;
        state = "hit";
        fx.bite(entity.dimension, raised(entity.location, EYE));
        if (!strike(entity, caught, hard ? behind : damage, { push, lift })) remember(id, "shield");
      },
    },
    length: up + AIR + opening,
    stop: () => {
      me.coiled = false;
      end(me, id);
      if (mind.entity.isValid) upset(me.prey);
    },
  });
  return true;
}

/** It has missed: how did they do that? @param {string} id @param {Player} prey @param {Vector3} from where they stood when it leapt @param {Vector3} way */
function learnFrom(id, prey, from, way) {
  if (!isPrey(prey)) return;
  const { x, y, z } = prey.location;
  const moved = { x: x - from.x, y: 0, z: z - from.z };
  if (y - from.y > BITE.high / 2 || !prey.isOnGround) remember(id, "jump");
  else if (Math.hypot(moved.x, moved.z) > ASIDE && Math.abs(dot(moved, way)) < Math.hypot(moved.x, moved.z) * 0.9) remember(id, "step"); // not just straight back
}

/** At arm's length: the goals of the entity file do the clawing, and here it ends. @param {Lurker} mind @param {Player} prey */
function claw(mind, prey) {
  const { entity, data: me } = mind;
  const { id } = prey;
  me.way = undefined;
  act(mind, {
    name: "claw",
    event: "jjk:close",
    steps: {
      0: () => begin(me, id),
      [`5-${LURKER.claw.ticks}`]: (tick) => {
        if (tick % 5 === 0 && (!isPrey(prey) || bearing(entity, prey).far > LURKER.claw.leave)) breakOff(mind);
      },
    },
    length: LURKER.claw.ticks,
    rest: LURKER.apart,
    stop: () => {
      slipAway(me, LURKER.stare.slip); // out again, so that the next one can come in
      end(me, id);
    },
  });
  return true;
}

/** A lunge that stops short. It hurts nobody: it is there to be looked at, or to draw a step aside before the real one. @param {Lurker} mind @param {Player} prey @param {() => void} [then] */
function feint(mind, prey, then) {
  const { entity, data: me } = mind;
  const { tell, hop, ticks } = LURKER.feint;
  me.way = undefined;
  act(mind, {
    name: "feint",
    event: "jjk:feint",
    steps: {
      [`0-${tell}`]: () => prey.isValid && turnTo(entity, prey.location, TURN),
      [tell]: () => {
        fx.feint(entity.dimension, entity.location);
        const way = facing(entity);
        if (leadsOn(entity, way, hop)) entity.applyImpulse({ x: way.x * hop, y: hop / 2, z: way.z * hop });
      },
    },
    length: ticks,
    stop: (done) => {
      if (done && isPrey(prey)) then?.();
    },
  });
  return true;
}

// ---------------------------------------------------------------- under the ground

/** Down it goes; no block is touched. @param {Lurker} mind @param {() => void} then @returns {boolean} false where there is no ground to sink into */
function dig(mind, then) {
  const { entity, data: me } = mind;
  if (entity.isInWater || footing(entity.dimension, entity.location) !== 0) return false;
  me.way = undefined;
  act(mind, {
    name: "dig",
    event: "jjk:dig",
    steps: { 0: () => fx.dig(entity.dimension, entity.location, true), 8: () => fx.dig(entity.dimension, entity.location, false) },
    length: LURKER.burrow.dig,
    stop: (done) => {
      if (!done) return;
      me.below = true;
      then();
    },
  });
  return true;
}

/**
 * On its way under the ground, seen and heard as a ridge of rolling stones. It ends where it wanted to go, at a dead end, or when time is up.
 * @param {Lurker} mind @param {string} name @param {number} ticks @param {() => Vector3 | undefined} goal asked again every few ticks @param {(there: boolean) => void} then
 */
function tunnel(mind, name, ticks, goal, then) {
  const { entity, data: me } = mind;
  me.stuck = 0;
  act(mind, {
    name,
    event: "jjk:under",
    steps: {
      [`0-${ticks - 1}`]: (tick) => {
        if (tick % THINK === 0) {
          const to = goal();
          if (to && apart(entity.location, to) < ARRIVED) return then(true);
          if (!to || (!steer(mind, heading(entity.location, to), LURKER.burrow.speed) && me.stuck > 2)) return then(false);
        }
        carry(mind, "way");
        if (tick % RIDGE_FX === 0) fx.ridge(entity.dimension, entity.location, tick % RIDGE_SOUND === 0);
      },
    },
    length: ticks,
    stop: (done) => {
      if (done) then(false);
    },
  });
}

/** The strike from below. @param {Lurker} mind @param {Player} prey @param {number} now */
function burrow(mind, prey, now) {
  const { far, speed, again } = LURKER.burrow;
  const { id } = prey;
  mind.data.digAt = now + again;
  return dig(mind, () => {
    begin(mind.data, id);
    tunnel(mind, "under", Math.round(far / speed), () => (isPrey(prey) && prey.dimension.id === mind.entity.dimension.id ? prey.location : undefined), (there) => surface(mind, there));
  });
}

/** Out of the ground. When it strikes, the ground says exactly where, first. @param {Lurker} mind @param {boolean} strikes */
function surface(mind, strikes) {
  const { entity, data: me } = mind;
  const { radius, tell, damage, push, lift, opening } = LURKER.burrow;
  const at = entity.location;
  const wait = strikes ? tell : 2;
  me.way = undefined;
  act(mind, {
    name: strikes ? "erupt" : "emerge",
    steps: {
      0: () => {
        entity.clearVelocity();
        if (strikes) fx.swell(entity.dimension, at, radius, tell);
      },
      [wait]: () => {
        me.below = false;
        entity.triggerEvent("jjk:erupt");
        fx.erupt(entity.dimension, at, strikes);
        if (!strikes) return;
        for (const victim of victimsNear(entity.dimension, at, radius)) strike(entity, victim, damage, { push, lift });
        if (me.prey) end(me, me.prey.id);
      },
    },
    length: wait + opening,
    stop: () => {
      if (strikes && me.prey) end(me, me.prey.id);
    },
  });
}

/** Thrown out onto its back. @param {Lurker} mind */
function topple(mind) {
  const { entity, data: me } = mind;
  me.below = false;
  me.way = undefined;
  me.digAt = system.currentTick + LURKER.burrow.again;
  act(mind, {
    name: "topple",
    event: "jjk:topple",
    steps: {
      0: () => {
        entity.applyImpulse({ x: 0, y: 0.3, z: 0 });
        fx.topple(entity.dimension, entity.location);
      },
    },
    length: LURKER.burrow.topple,
  });
}

// ---------------------------------------------------------------- it wants to live

/** Backs off facing you, sinks into the ground and is gone; once it comes back from another side. @param {Lurker} mind @param {boolean} forGood */
function flee(mind, forGood) {
  const { entity, data: me } = mind;
  const { prey } = me;
  const { back: [least, most], far } = LURKER.flee;
  const down = () => {
    if (!dig(mind, () => escape(mind, forGood))) wade(mind);
  };
  me.coiled = false;
  entity.setProperty("jjk:spent", true);
  act(mind, {
    name: "flee",
    event: "jjk:retreat",
    steps: {
      [`0-${most}`]: (tick) => {
        if (tick % THINK === 0 && prey?.isValid) {
          if (tick >= least && bearing(entity, prey).far >= far) return down();
          steer(mind, heading(prey.location, entity.location), LURKER.speed.slip);
        }
        carry(mind, "prey");
      },
    },
    length: most,
    stop: (done) => done && down(),
  });
  return true;
}

/** @param {Lurker} mind @param {boolean} forGood */
function escape(mind, forGood) {
  const { entity, data: me } = mind;
  const { far, speed } = LURKER.burrow;
  const { lie, heal, again } = LURKER.flee;
  const away = () => add(entity.location, me.prey?.isValid ? heading(me.prey.location, entity.location) : facing(entity), 2 * ARRIVED);
  tunnel(mind, "escape", Math.round(far / speed), away, () => {
    if (forGood && (!me.prey?.isValid || bearing(entity, me.prey).far > LURKER.wake)) {
      entity.triggerEvent("jjk:vanish");
      return;
    }
    me.way = undefined;
    act(mind, {
      name: "lie",
      steps: {},
      length: lie,
      stop: (done) => {
        if (!done) return;
        const health = entity.getComponent("minecraft:health");
        health?.setCurrentValue(Math.min(health.effectiveMax, health.currentValue + heal));
        me.role = "flank";
        tunnel(mind, "return", again, () => behind(me.prey), () => surface(mind, false));
      },
    });
  });
}

/** Where a flanker would wait. @param {Player | undefined} prey @returns {Vector3 | undefined} */
const behind = (prey) => (isPrey(prey) ? add(prey.location, facing(prey), -LURKER.flank.near) : undefined);

/** Out of what it was doing, for a moment. @param {Lurker} mind */
function stagger(mind) {
  mind.data.way = undefined;
  act(mind, { name: "stagger", event: "jjk:flinch", steps: {}, length: LURKER.stagger });
}

// ---------------------------------------------------------------- arriving

/** Sometimes a second or third one with the first, somewhere else around the same player. @param {Player} player @param {Entity[]} near @returns {boolean} */
function arrive(player, near) {
  const known = near.filter(({ typeId }) => typeId === TYPE).length;
  const room = Math.min(SPAWN.kinds[TYPE].cap - known, SPAWN.capNearPlayer - crowd(near));
  /** @type {Vector3[]} */
  const beds = [];
  for (const chance of [1, ...LURKER.company]) {
    if (beds.length >= room || Math.random() >= chance) break;
    const bed = findHide(player);
    // A heap beside a heap would give both away.
    if (!bed || beds.some((at) => apart(at, bed.at) < LURKER.beds)) break;
    player.dimension.spawnEntity(TYPE, bed.at, { initialRotation: bed.yaw });
    beds.push(bed.at);
  }
  return beds.length > 0;
}

/** Three coats, so that a pack is not three copies: a new one gets the coat the others wear least. @param {Entity} entity */
function dress(entity) {
  if (Number(entity.getProperty("jjk:coat")) >= 0) return;
  const worn = [0, 0, 0];
  for (const other of mindsOf(TYPE)) {
    const coat = Number(other.entity.getProperty("jjk:coat"));
    if (coat >= 0) worn[coat]++;
  }
  const least = Math.min(...worn);
  const free = [0, 1, 2].filter((coat) => worn[coat] === least);
  entity.setProperty("jjk:coat", free[Math.floor(Math.random() * free.length)]);
}

// ---------------------------------------------------------------- events

export function registerLurker() {
  think(TYPE, {
    every: THINK,

    /** @returns {Memory} */
    start(entity) {
      dress(entity);
      return {
        mood: 0, prey: undefined, role: "flank", post: 180, side: Math.random() < 0.5 ? 1 : -1, order: "", eager: false, way: undefined, speed: 0, stuck: 0, goalsUntil: 0, reel: 0, coiled: false, over: false, below: false,
        seenAt: system.currentTick, stared: 0, slipUntil: 0, looked: 0, swayAt: 0, still: false, drumAt: 0, feintAt: 0, wakeAt: 0, digAt: 0, sulkUntil: 0,
      };
    },

    step() {}, // everything is decided in `always`: a way of moving may be left at any thought

    always(mind, now) {
      const { entity, data: me } = mind;
      if (!isAlive(entity)) return;
      const mood = Number(entity.getProperty("jjk:mood"));
      if (mood === MOOD.fading) return breakOff(mind); // the daylight has it
      if (entity.getProperty("jjk:led") !== true) entity.setProperty("jjk:led", true); // see jjk:adrift in the entity file
      if (mind.doing && !LED.has(mind.doing.action.name)) return;
      me.mood = mood;
      if (mood === MOOD.hiding || mood === MOOD.startled) lieInWait(mind, now);
      else if (mood === MOOD.searching || mood === MOOD.creeping) lookBack(mind, now);
      else hunt(mind, now);
    },

    hurt(mind, { attacker }) {
      const { entity, data: me } = mind;
      if (entity.getProperty("jjk:mood") === MOOD.fading) return; // it is on its way out
      const now = system.currentTick;
      me.reel = now + REEL;
      me.seenAt = now;
      if (isPrey(attacker) && !(isPrey(me.prey) && apart(entity.location, me.prey.location) <= apart(entity.location, attacker.location))) me.prey = attacker;
      if (!mind.doing && (me.mood === MOOD.hiding || me.mood === MOOD.startled)) {
        if (isPrey(me.prey)) getUp(mind, me.prey);
        return;
      }
      if (me.below || isDoing(mind, "dig")) return topple(mind);
      upset(me.prey, now);
      slipAway(me, REEL + LURKER.stare.slip); // out of reach, while another one has its chance
      if (isDoing(mind, "burst") || isDoing(mind, "topple") || isDoing(mind, "flee")) return;
      if (entity.getProperty("jjk:spent") !== true && shareOf(entity) < LURKER.flee.below) flee(mind, false);
      else if (me.coiled || isDoing(mind, "call") || isDoing(mind, "feint")) stagger(mind);
    },

    /** A Black Flash close by. */
    flinch(mind) {
      const { entity, data: me } = mind;
      if (entity.getProperty("jjk:mood") === MOOD.fading) return;
      if (!mind.doing && me.mood === MOOD.hiding) entity.triggerEvent("jjk:startle");
      else if (me.below || isDoing(mind, "dig")) topple(mind);
      else if (me.mood !== MOOD.startled && !isDoing(mind, "topple")) stagger(mind);
      upset(me.prey);
    },

    hidden: ({ data }) => data.mood === MOOD.hiding,
    die: ({ data }) => mourn(data.prey),
    end: () => sweep(),
  });

  addSpawner(TYPE, arrive);

  // The game opens the heap by itself when it is hit or somebody comes too close.
  world.afterEvents.dataDrivenEntityTrigger.subscribe(
    ({ entity }) => {
      const mind = /** @type {Lurker | undefined} */ (mindOf(entity));
      if (!mind || mind.doing) return; // it was this script that fired it
      const [prey] = preyNear(entity, LURKER.notice);
      if (prey) getUp(mind, prey, { told: true, then: () => ambush(mind, prey) });
      else lurkerBurst(entity.dimension, entity.location);
    },
    { entityTypes: [TYPE], eventTypes: ["jjk:burst"] },
  );
}

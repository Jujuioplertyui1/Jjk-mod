/**
 * Ganesha. Not the god: a curse that grew out of everybody's dread of what stands in their way, and put on the god's shape.
 * A boss. Slow, huge, and nothing stands in its way. The entity file walks it to its prey; everything else is decided here.
 */
import { EntityDamageCause, Player, system, world } from "@minecraft/server";
import { GANESHA as K } from "./config.js";
import {
  act, breakOff, facing, glide, heading, isAlive, isBefore, isDoing, isPrey, pick, preyNear, rest, strike, think, turnTo, victimsNear, yawOf,
} from "./brain.js";
import { addSpawner, between, findStage } from "./curses.js";
import { floorUnder, later } from "./fx_kit.js";
import { add, canSee, dot, isOpen, length, safely, sub, times } from "./space.js";
import { getState } from "./state.js";
import { leaveTool } from "./tools.js";
import * as fx from "./ganesha_fx.js";

/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/**
 * @typedef {object} Memory
 * @property {number} gates how often the Narrow Gate has opened
 * @property {number} seen when a player was near for the last time
 * @property {number} fought when it last gave or took a blow
 * @property {boolean} risen the air has already torn for it
 * @property {boolean} walking what the entity file does while nothing else is going on
 * @property {Vector3} spot where it stood when it last got on
 * @property {number} since and when that was
 * @property {string | undefined} archer who hurt it from far away
 * @property {number} turns how often in a row it had to turn after its prey
 * @property {Vector3} trod where it was a tick ago
 * @property {number} went how far it has walked since it put its last foot down
 * @property {number} foot which one that was: 1 the right one, -1 the left one
 * @property {number} rushes until when it is on its charge, from the first sign of it to the end of the way
 */
/** @typedef {import("./brain.js").Mind<Memory>} Mind */
/** @typedef {{ from: Vector3, way: Vector3, long: number, floor: number[] }} Path a straight way, with the height of the ground at every block of it */

const TYPE = "jjk:ganesha";
/** Moods of the entity file the script has to know. */
const CALM = 0, RISING = 1;
/** Nothing throws it off here: the charge goes on, its hands do not let go of the gap, and while it kneels it is open anyway. */
const STEADY = ["procession", "gate", "kneel"];

// ---------------------------------------------------------------- small things

/** Measured on the ground. @param {Vector3} a @param {Vector3} b */
const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);

/** To its right, looking along a direction. @param {Vector3} way @returns {Vector3} */
const rightOf = (way) => ({ x: -way.z, y: 0, z: way.x });

/** @param {Entity} entity */
function healthShare(entity) {
  const health = entity.getComponent("minecraft:health");
  return health ? health.currentValue / health.effectiveMax : 1;
}

/** A path across the marked ground: how far along it a body stands, and how far beside its middle. @param {Vector3} from @param {Vector3} way @param {Vector3} at */
function onPath(from, way, at) {
  const off = sub(at, from);
  return { along: dot(off, way), beside: dot(off, rightOf(way)) };
}

/** The feet are off the ground by more than this: whatever runs along the ground passes below. @param {Entity} victim @param {number} high */
function isOver(victim, high) {
  const floor = floorUnder(victim.dimension, victim.location, 2);
  return !floor || victim.location.y - floor.at.y > high;
}

/** Whom it is after: everybody near, and whoever hurts it from further away. Nearest first. @param {Mind} mind @returns {Player[]} */
function preyOf({ entity, data }) {
  const prey = preyNear(entity, K.sight);
  const archer = data.archer === undefined || prey.some(({ id }) => id === data.archer) ? undefined : world.getEntity(data.archer);
  if (archer instanceof Player && isPrey(archer) && archer.dimension.id === entity.dimension.id && flat(archer.location, entity.location) <= K.archers) prey.push(archer);
  return prey;
}

/** @param {Entity} entity */
function isDay(entity) {
  const { dimension, location } = entity;
  return dimension.id.endsWith("overworld") && world.getTimeOfDay() < K.day.until && dimension.getLightLevel(add(location, { x: 0, y: 4, z: 0 })) >= K.day.light;
}

/** Rest between two attacks. Below half of its health the pauses get shorter, never the signs before a blow. @param {Mind} mind */
function breath({ entity }) {
  const [least, most] = K.breath[healthShare(entity) > K.gate.at[0] ? 0 : 1];
  return Math.round(between(least, most));
}

/** @param {Mind} mind */
function calm({ entity, data }) {
  if (!isAlive(entity)) return;
  entity.triggerEvent("jjk:calm");
  data.walking = true;
  data.spot = entity.location;
  data.since = system.currentTick;
}

/** Every attack ends the same way: the body comes to rest, and it takes a breath. @param {Mind} mind @param {import("./brain.js").Action} action */
function perform(mind, action) {
  act(mind, {
    rest: breath(mind),
    ...action,
    stop(finished) {
      mind.data.fought = system.currentTick;
      try {
        action.stop?.(finished);
      } finally {
        if (finished) calm(mind);
      }
    },
  });
}

// ---------------------------------------------------------------- walking

/**
 * The ground ahead, block by block: one step up or down is no obstacle, a wall is, and so is an edge.
 * @param {Dimension} dimension @param {Vector3} from @param {Vector3} way @param {number} most @returns {Path}
 */
function pathAhead(dimension, from, way, most) {
  const floor = [from.y];
  const side = rightOf(way);
  for (let i = 1; i <= Math.ceil(most) + 1; i++) {
    const at = add({ ...from, y: floor[i - 1] }, way, i);
    const under = floorUnder(dimension, add(at, { x: 0, y: 1.1, z: 0 }), 3);
    if (!under) break;
    const y = Math.round(under.at.y * 16) / 16;
    if (Math.abs(y - floor[i - 1]) > 1.05) break;
    if ([-1, 0, 1].some((k) => [1.2, 2.4, 3.4].some((up) => !isOpen(dimension, add({ ...at, y: y + up }, side, k))))) break;
    floor.push(y);
  }
  return { from, way, long: Math.min(most, floor.length - 1), floor };
}

/** A point of the path, on the ground. @param {Path} path @param {number} gone @returns {Vector3} */
function pointOn({ from, way, floor }, gone) {
  const i = Math.min(floor.length - 1, Math.max(0, Math.floor(gone)));
  return { ...add(from, way, gone), y: Math.max(floor[i], floor[Math.min(floor.length - 1, i + 1)]) };
}

/**
 * Between two attacks: the entity file brings it closer, and it stops before it stands inside its prey. Where that walk does not get on,
 * it is moved straight ahead for a moment.
 * @param {Mind} mind @param {Player} prey @param {number} now
 */
function goOn(mind, prey, now) {
  const { entity, data } = mind;
  const { stop, go, stuck, turn, speed, slice } = K.walk;
  const far = flat(entity.location, prey.location);
  if (far < stop && data.walking) {
    entity.triggerEvent("jjk:wait");
    data.walking = false;
  } else if (far > go && !data.walking) calm(mind);
  if (!data.walking || flat(entity.location, data.spot) > 0.5) {
    data.spot = entity.location;
    data.since = now;
    return;
  }
  if (now - data.since < stuck || far < go) return;
  const { last } = mind;
  act(mind, {
    name: "carried",
    steps: {
      [`0-${slice}`]: () => {
        turnTo(entity, prey.location, turn);
        const way = heading(entity.location, prey.location);
        const path = pathAhead(entity.dimension, entity.location, way, 1);
        if (path.long < 1 || flat(entity.location, prey.location) < stop) return;
        glide(entity, way, speed);
      },
    },
    length: slice,
  });
  mind.last = last; // walking is no attack
}

/** Every foot it puts down is heard. The clip `walk` counts its way in the same measure, two steps a round, so the two stay together. @param {Mind} mind */
function tread(mind) {
  const { entity, data } = mind;
  if (!isAlive(entity)) return;
  const at = entity.location;
  const way = flat(at, data.trod);
  data.trod = at;
  if (way > 1) return; // no step: it was set there
  data.went += way;
  if (data.went < K.walk.step) return;
  data.went -= K.walk.step;
  data.foot = -data.foot;
  if (!isDoing(mind, "procession")) fx.tread(entity.dimension, add(at, rightOf(facing(entity)), 0.55 * data.foot));
}

/** It turns like a door. @param {Mind} mind @param {Vector3} at */
function face(mind, at) {
  const { entity } = mind;
  const { last } = mind;
  act(mind, { name: "turning", steps: { [`0-${K.walk.slice}`]: () => turnTo(entity, at, K.walk.turn) }, length: K.walk.slice });
  mind.last = last;
}

// ---------------------------------------------------------------- the attacks

/**
 * Whatever stands in the way is removed. Infinity stops a blow, and this is none: there is simply no room left.
 * @param {Entity} entity @param {Entity} victim @param {Path} path
 */
function remove(entity, victim, { from, way }) {
  const { damage, push, ahead, lift } = K.procession;
  const cause = victim instanceof Player && getState(victim).infinity ? EntityDamageCause.override : EntityDamageCause.entityAttack;
  victim.applyDamage(damage, { cause, damagingEntity: entity });
  const side = rightOf(way);
  const out = onPath(from, way, victim.location).beside < 0 ? -push : push;
  safely(() => victim.applyKnockback({ x: side.x * out + way.x * ahead, z: side.z * out + way.z * ahead }, lift));
  fx.thrown(victim.dimension, victim.location);
}

/** Procession: down the marked path to its end, whatever stands on it. @param {Mind} mind @param {Path} path */
function procession(mind, path) {
  const { entity } = mind;
  const { dimension } = entity;
  const { width, tell, speed, front, high, lag, stuck } = K.procession;
  const { from, way, long } = path;
  const travel = long - front;
  const run = Math.ceil(travel / speed);
  const struck = new Set();
  let gone = 0;
  let before = 0;
  mind.data.rushes = system.currentTick + tell + run + 1;
  perform(mind, {
    name: "procession",
    event: "jjk:brace",
    steps: {
      0: () => {
        turnTo(entity, add(from, way));
        fx.brace(dimension, from, way, long, width, tell);
      },
      14: () => fx.dig(dimension, from, way),
      20: () => fx.dig(dimension, from, way),
      [tell]: () => {
        entity.triggerEvent("jjk:charge");
        fx.setOff(dimension, from, way);
      },
      [`${tell}-${tell + run}`]: (tick) => {
        const here = onPath(from, way, entity.location);
        if (gone - here.along > lag || Math.abs(here.beside) > 0.7) {
          entity.teleport(pointOn(path, gone), { rotation: { x: 0, y: yawOf(way) }, keepVelocity: true });
          here.along = gone;
        }
        for (const victim of victimsNear(dimension, entity.location, front + 2, high)) {
          if (struck.has(victim.id)) continue;
          const { along, beside } = onPath(from, way, victim.location);
          const half = victim.getAABB().extent.x;
          if (along < Math.max(0, before - front) - half || along > here.along + front + half || Math.abs(beside) > width / 2 + half) continue;
          struck.add(victim.id);
          remove(entity, victim, path);
        }
        before = here.along;
        gone = Math.min(travel, gone + speed);
        if (gone < travel) glide(entity, way, speed);
        if (tick % 2 === 0) fx.rush(dimension, entity.location, way);
      },
      [tell + run + 1]: () => {
        glide(entity, way, 0);
        entity.triggerEvent("jjk:stick");
        fx.wedged(dimension, add(entity.location, way, front), way);
      },
    },
    length: tell + run + 1 + stuck,
  });
}

/** Trunk sweep: a half circle in front, low above the ground, from its left to its right. @param {Mind} mind */
function sweep(mind) {
  const { entity } = mind;
  const { dimension } = entity;
  const { radius, tell, pass, damage, high, push, lift, length: long } = K.sweep;
  const from = entity.location;
  const way = facing(entity);
  const side = rightOf(way);
  const passed = new Set();
  perform(mind, {
    name: "sweep",
    event: "jjk:sweep",
    steps: {
      0: () => fx.sweepTell(dimension, from, way, radius, tell),
      [`${tell}-${tell + pass - 1}`]: (tick) => {
        const edge = -90 + (180 * (tick - tell + 1)) / pass;
        for (const victim of victimsNear(dimension, from, radius)) {
          if (passed.has(victim.id)) continue;
          const off = sub(victim.location, from);
          const ahead = dot(off, way);
          if (ahead < -victim.getAABB().extent.x) continue; // behind it
          if ((Math.atan2(dot(off, side), Math.max(0, ahead)) * 180) / Math.PI > edge + 1) continue; // the trunk is not there yet
          passed.add(victim.id);
          if (!isOver(victim, high)) strike(entity, victim, damage, { push, lift, from });
        }
        const angle = ((edge - 90 / pass) * Math.PI) / 180;
        fx.sweep(dimension, from, add(times(way, Math.cos(angle)), side, Math.sin(angle)), radius);
      },
    },
    length: long,
  });
}

/** Where a body hears. */
const ear = { x: 0, y: 1, z: 0 };

/** Bell: a ring runs out along the ground. Where it is, it hurts, and only there. @param {Mind} mind */
function bell(mind) {
  const { entity } = mind;
  const { dimension } = entity;
  const { reach, tell, speed, damage, high, push, lift, length: long } = K.bell;
  const from = entity.location;
  const run = Math.ceil(reach / speed);
  const passed = new Set();
  perform(mind, {
    name: "bell",
    event: "jjk:toll",
    steps: {
      0: () => fx.tollTell(dimension, from, reach, tell),
      [tell]: () => fx.toll(dimension, from, reach, run),
      [`${tell}-${tell + run - 1}`]: (tick) => {
        const edge = Math.min(reach, (tick - tell + 1) * speed);
        for (const victim of victimsNear(dimension, from, edge)) {
          if (passed.has(victim.id)) continue;
          passed.add(victim.id); // it has one chance to jump: the moment the ring gets there
          if (flat(from, victim.location) + victim.getAABB().extent.x < edge - speed) continue; // the ring was past already
          if (!isOver(victim, high) && canSee(dimension, add(from, ear), add(victim.location, ear))) strike(entity, victim, damage, { push, lift, from }); // a wall holds it off
        }
        if (tick % 3 === 0) fx.tollDust(dimension, from, edge);
      },
    },
    length: long,
  });
}

/** Noose: it brings the farthest one in, and then the axe has its turn. @param {Mind} mind @param {Player} prey */
function noose(mind, prey) {
  const { entity } = mind;
  const { dimension } = entity;
  const { tell, width, damage, pull, every, to, force, least, most, lift, length: long, hand } = K.noose;
  const from = entity.location;
  const aim = add(prey.location, { x: 0, y: 1, z: 0 });
  const way = heading(from, aim);
  const start = add(add({ ...from, y: from.y + hand.up }, rightOf(way), -hand.left), way, hand.ahead);
  let caught = false;
  perform(mind, {
    name: "noose",
    event: "jjk:rope",
    steps: {
      0: () => {
        turnTo(entity, aim);
        fx.nooseTell(dimension, from, way, flat(from, aim), width, tell);
      },
      [tell]: () => {
        fx.rope(dimension, start, aim);
        if (!isPrey(prey) || prey.dimension.id !== dimension.id) return;
        const { along, beside } = onPath(from, way, prey.location);
        const half = prey.getAABB().extent.x;
        if (along < 0 || along > flat(from, aim) + half || Math.abs(beside) > width / 2 + half) return; // stepped out of the line
        caught = canSee(dimension, start, add(prey.location, { x: 0, y: 1, z: 0 })) && strike(entity, prey, damage);
        if (caught) fx.caught(dimension, prey.location);
      },
      [`${tell + 1}-${tell + pull}`]: (tick) => {
        if (!caught) return;
        if (!isPrey(prey) || prey.dimension.id !== dimension.id) {
          caught = false;
          return;
        }
        const gap = flat(prey.location, from) - to;
        const high = isHigh(entity, prey);
        if (tick % 2 === 0) fx.rope(dimension, start, add(prey.location, { x: 0, y: 1, z: 0 }));
        if ((gap <= 0 && !high) || (tick - tell - 1) % every !== 0) return;
        const home = heading(prey.location, from);
        const pace = Math.min(most, Math.max(high ? least * 2 : least, gap * force));
        safely(() => prey.applyKnockback({ x: home.x * pace, z: home.z * pace }, high ? 0 : tick === tell + 1 ? lift : lift / 3)); // from up there it is dragged down
      },
      [tell + pull + 1]: () => {
        if (caught && isPrey(prey) && flat(prey.location, from) <= K.axe.reach) axe(mind, prey.location);
      },
    },
    length: long,
  });
}

/** Axe: straight down on a narrow line in front of it. @param {Mind} mind @param {Vector3} at */
function axe(mind, at) {
  const { entity } = mind;
  const { dimension } = entity;
  const { reach, width, tell, damage, push, lift, length: long } = K.axe;
  const from = entity.location;
  const way = heading(from, at);
  perform(mind, {
    name: "axe",
    event: "jjk:chop",
    steps: {
      0: () => {
        turnTo(entity, at);
        fx.axeTell(dimension, from, way, reach, width, tell);
      },
      [tell]: () => {
        for (const victim of victimsNear(dimension, from, reach)) {
          const { along, beside } = onPath(from, way, victim.location);
          const half = victim.getAABB().extent.x;
          if (along > -half && along < reach + half && Math.abs(beside) < width / 2 + half) strike(entity, victim, damage, { push, lift, from });
        }
        fx.axe(dimension, from, way, reach);
      },
    },
    length: long,
  });
}

/** Drop: one foot goes up, and comes down with the whole weight on it. @param {Mind} mind */
function drop(mind) {
  const { entity } = mind;
  const { dimension } = entity;
  const { radius, tell, damage, push, lift, length: long } = K.drop;
  const from = entity.location;
  perform(mind, {
    name: "drop",
    event: "jjk:drop",
    steps: {
      0: () => fx.dropTell(dimension, from, radius, tell),
      [tell]: () => {
        for (const victim of victimsNear(dimension, from, radius)) strike(entity, victim, damage, { push, lift, from });
        fx.drop(dimension, from, radius);
      },
    },
    length: long,
  });
}

// ---------------------------------------------------------------- the Narrow Gate

/** Something it raised goes back into the ground; if its own timer does not take it away, this does. @param {Entity | undefined} thing */
function sinkAway(thing) {
  if (!thing?.isValid) return;
  safely(() => thing.triggerEvent("jjk:sink"));
  later(K.gate.sink, () => {
    if (thing.isValid) thing.remove();
  });
}

/** Something comes out of the ground: only where there is ground, and room above it. @param {Dimension} dimension @param {string} type @param {Vector3} at @param {number} yaw @param {string} [event] @returns {Entity | undefined} */
function raise(dimension, type, at, yaw, event) {
  const floor = floorUnder(dimension, add(at, { x: 0, y: event ? 0.5 : 3, z: 0 }), 8);
  if (!floor || !isOpen(dimension, add(floor.at, ear))) return undefined;
  return dimension.spawnEntity(type, floor.at, event ? { initialRotation: yaw, spawnEvent: event } : { initialRotation: yaw });
}

/**
 * It tears the air open with its bare hands. Great hands stand round the arena and come down where players stand; three seals on the ring end it.
 * @param {Mind} mind
 */
function gate(mind) {
  const { entity, data } = mind;
  const { dimension } = entity;
  const { radius, hands, open, eye, eyeAt, lasts, every, tell, fall, hit, damage, push, lift, high, keep, seals: count, inset, shows, breathes, back, solid } = K.gate;
  const middle = entity.location;
  const spin = Math.random() * 360;
  /** @type {(Entity | undefined)[]} */
  const ring = [];
  /** @type {{ thing: Entity, at: Vector3 }[]} */
  const seals = [];
  /** @type {{ thing: Entity | undefined, at: Vector3 }[]} hands that came down and stand there now */
  const fallen = [];
  /** @type {{ at: Vector3, due: number, thing: Entity | undefined }[]} hands on their way */
  const coming = [];
  /** Whoever has been inside. @type {Set<string>} */
  const inside = new Set();
  /** Who was meant last. @type {Map<string, number>} */
  const meant = new Map();
  let broken = 0;

  /** @param {number} degrees @param {number} far */
  const onRing = (degrees, far) => {
    const a = ((spin + degrees) * Math.PI) / 180;
    return add(middle, { x: Math.cos(a) * far, y: 0, z: Math.sin(a) * far });
  };

  const raiseHand = () => {
    const at = onRing((360 * ring.length) / hands, radius);
    ring.push(raise(dimension, "jjk:ganesha_hand", at, yawOf(heading(at, middle))));
    fx.handRises(dimension, at);
  };

  const raiseSeals = () => {
    for (let i = 0; i < count; i++) {
      const degrees = (360 * (Math.round((i * hands) / count) + 0.5)) / hands; // in a gap between two hands
      for (const far of inset) {
        const at = onRing(degrees, far);
        const thing = raise(dimension, "jjk:ganesha_seal", at, yawOf(heading(at, middle)));
        if (!thing) continue;
        seals.push({ thing, at: thing.location });
        fx.sealRises(dimension, thing.location);
        break;
      }
    }
  };

  const countSeals = () => {
    for (let i = seals.length - 1; i >= 0; i--) {
      if (isAlive(seals[i].thing)) continue;
      broken++;
      fx.sealBreaks(dimension, seals[i].at);
      seals.splice(i, 1);
    }
    return broken > 0 && seals.length === 0;
  };

  /** @param {number} tick */
  const aim = (tick) => {
    const [prey] = preyOf(mind).sort((a, b) => (meant.get(a.id) ?? 0) - (meant.get(b.id) ?? 0));
    if (!prey) return;
    meant.set(prey.id, tick);
    const at = floorUnder(dimension, prey.location, 4)?.at ?? prey.location;
    coming.push({ at, due: tick + tell, thing: undefined });
    fx.slamTell(dimension, at, hit, tell);
  };

  /** @param {number} tick */
  const land = (tick) => {
    for (const hand of coming) {
      if (tick === hand.due - fall) hand.thing = raise(dimension, "jjk:ganesha_hand", hand.at, Math.random() * 360 - 180, "jjk:slam");
      if (tick !== hand.due) continue;
      for (const victim of victimsNear(dimension, hand.at, hit, high)) strike(entity, victim, damage, { push, lift, from: hand.at });
      fx.slam(dimension, hand.at, hit);
      if (hand.thing) fallen.push(hand);
    }
    while (coming[0]?.due <= tick) coming.shift();
    while (fallen.length > keep) sinkAway(fallen.shift()?.thing);
  };

  /** Nobody leaves, and nobody is hurt for trying. Hands that stand there are in the way, no more. */
  const hold = () => {
    for (const player of preyNear(entity, radius * 2)) {
      const far = flat(player.location, middle);
      if (far <= radius) inside.add(player.id);
      else if (far > radius + back.lost) inside.delete(player.id); // dead and back again, or carried off: let them be
      else if (inside.has(player.id) && far > radius + back.slack) {
        const home = heading(player.location, middle);
        const pace = back.force + back.more * (far - radius);
        safely(() => player.applyKnockback({ x: home.x * pace, z: home.z * pace }, back.lift));
        fx.heldBack(dimension, player.location);
        continue;
      }
      const palm = fallen.find(({ at }) => flat(at, player.location) < solid.radius && Math.abs(at.y - player.location.y) < 2);
      if (!palm) continue;
      const out = heading(palm.at, player.location);
      safely(() => player.applyKnockback({ x: out.x * solid.force, z: out.z * solid.force }, 0));
    }
  };

  data.gates++;
  perform(mind, {
    name: "gate",
    event: "jjk:open",
    steps: {
      0: () => fx.gateShut(dimension, middle),
      [eye]: () => fx.gateOpen(dimension, add({ ...middle, y: middle.y + eyeAt.up }, facing(entity), eyeAt.ahead)),
      [`2-${open}`]: (tick) => {
        if (tick % 2 === 0 && ring.length < hands) raiseHand();
      },
      [open]: () => {
        raiseSeals();
        hold(); // whoever is here now is inside
      },
      [`${open + 1}-${open + lasts}`]: (tick) => {
        if (countSeals()) {
          kneel(mind);
          return;
        }
        if ((tick - open) % every === 0 && tick + tell <= open + lasts) aim(tick);
        land(tick);
        if (tick % back.every === 0) hold();
        if (tick % shows === 0) for (const { at } of seals) fx.sealShows(dimension, at);
        if (tick % breathes === 0) fx.gateBreathes(dimension, middle);
      },
    },
    length: open + lasts + 1,
    stop() {
      for (const thing of [...ring, ...seals.map((s) => s.thing), ...coming.map((c) => c.thing), ...fallen.map((f) => f.thing)]) sinkAway(thing);
      fx.gateCloses(dimension, middle, radius);
    },
  });
}

/** All seals are broken: this is the moment to strike. @param {Mind} mind */
function kneel(mind) {
  const { entity } = mind;
  perform(mind, { name: "kneel", event: "jjk:kneel", steps: { 0: () => fx.kneel(entity.dimension, entity.location, facing(entity)) }, length: K.gate.kneel });
}

// ---------------------------------------------------------------- what it does next

/** Blows along the ground do not reach whoever stands that far above it. @param {Entity} entity @param {Player} player */
const isHigh = (entity, player) => player.location.y - entity.location.y > K.level;

/** Somebody the rope can reach: the farthest, and nothing solid in between. @param {Entity} entity @param {Player[]} prey */
function roped(entity, prey) {
  const { from, reach, hand } = K.noose;
  const start = add(entity.location, { x: 0, y: hand.up, z: 0 });
  return prey.findLast((player) => {
    const far = length(sub(player.location, entity.location));
    return (far >= from || isHigh(entity, player)) && far <= reach && canSee(entity.dimension, start, add(player.location, { x: 0, y: 1, z: 0 }));
  });
}

/** @param {Mind} mind @param {Player[]} prey nearest first @param {boolean} ahead they are in front of it. If not, only what reaches all around is any use */
function attack(mind, prey, ahead) {
  const { entity, data } = mind;
  const [near] = prey;
  const far = flat(entity.location, near.location);
  const { weights } = K;
  const low = !isHigh(entity, near);
  const caught = roped(entity, prey);
  const goal = prey.find((player) => player.id === data.archer) ?? near;
  const path = ahead && flat(entity.location, goal.location) >= K.procession.from
    ? pathAhead(entity.dimension, entity.location, heading(entity.location, goal.location), K.procession.length)
    : undefined;
  const name = pick(mind, {
    sweep: low && ahead && far <= K.sweep.radius ? weights.sweep : 0,
    drop: low && far <= K.drop.from ? weights.drop : 0,
    axe: low && ahead && far <= K.axe.reach ? weights.axe : 0,
    bell: low && far <= K.bell.from ? weights.bell : 0,
    noose: ahead && caught ? weights.noose * (far > K.noose.from ? 2 : 1) : 0,
    procession: path && path.long >= K.procession.least ? weights.procession * (far > K.noose.from ? 2 : 1) : 0,
  });
  if (name === "sweep") sweep(mind);
  else if (name === "drop") drop(mind);
  else if (name === "axe") axe(mind, near.location);
  else if (name === "bell") bell(mind);
  else if (name === "noose" && caught) noose(mind, caught);
  else if (name === "procession" && path) {
    data.archer = undefined;
    procession(mind, path);
  } else if (system.currentTick - data.fought > K.again) mind.last = ""; // nothing else reaches that far: then the same once more
  return name !== undefined;
}

/** Nobody is left to stand in its way: it goes a little aside, and back through a tear in the air. @param {Mind} mind */
function leave(mind) {
  const { entity } = mind;
  const { dimension } = entity;
  const { walk, sink } = K.leaving;
  const [player] = dimension.getPlayers({ location: entity.location, closest: 1 });
  const way = player ? heading(player.location, entity.location) : facing(entity);
  act(mind, {
    name: "leave",
    steps: {
      [`0-${walk}`]: () => {
        turnTo(entity, add(entity.location, way), K.walk.turn);
        if (pathAhead(dimension, entity.location, way, 1).long >= 1) glide(entity, way, K.walk.speed);
      },
      [walk]: () => {
        entity.triggerEvent("jjk:sink");
        fx.sink(dimension, entity.location, facing(entity));
      },
    },
    length: walk + sink,
    stop(finished) {
      if (finished && entity.isValid) entity.remove();
      else calm(mind);
    },
  });
}

/** It comes to a player: the ground trembles and a bell sounds far away, twice, and then it steps out of the air. @param {Player} player */
function come(player) {
  const { least, most, half, height, tries, tolls, rise, within } = K.coming;
  const { dimension } = player;
  const at = findStage(player, { least, most, half, height, tries });
  if (!at) return false;
  tolls.forEach((tick, i) => later(tick, () => fx.omen(dimension, at, i)));
  later(rise, () => {
    if (!dimension.isChunkLoaded(at)) return;
    const [near] = dimension.getPlayers({ location: at, maxDistance: within, closest: 1 });
    if (near) dimension.spawnEntity(TYPE, at, { initialRotation: yawOf(heading(at, near.location)) });
  });
  return true;
}

export function registerGanesha() {
  addSpawner(TYPE, come);
  think(TYPE, {
    every: K.every,
    start(entity) {
      const now = system.currentTick;
      const share = healthShare(entity);
      /** @type {Memory} */
      const memory = { gates: K.gate.at.filter((at) => share <= at).length, seen: now, fought: now, risen: false, walking: false, spot: entity.location, since: now, archer: undefined, turns: 0, trod: entity.location, went: 0, foot: -1, rushes: 0 };
      return memory;
    },
    always(mind, now) {
      tread(mind);
      if (mind.doing || now >= mind.restUntil || mind.entity.getProperty("jjk:mood") !== CALM) return;
      const [near] = preyOf(mind);
      if (near) goOn(mind, near, now);
    },
    step(mind, now) {
      const { entity, data } = mind;
      const mood = entity.getProperty("jjk:mood");
      if (mood === RISING && !data.risen) {
        data.risen = true;
        fx.rise(entity.dimension, entity.location, facing(entity));
      }
      if (mood !== CALM) return; // the entity file brings it back by itself
      const prey = preyOf(mind);
      if (prey.length > 0) data.seen = now;
      if (now - data.seen > K.leaving.lonely || (now - data.fought > K.leaving.quiet && isDay(entity))) {
        leave(mind);
        return;
      }
      if (prey.length === 0) return;
      if (data.gates < K.gate.at.length && healthShare(entity) <= K.gate.at[data.gates]) {
        gate(mind);
        return;
      }
      const ahead = isBefore(entity, prey[0].location, K.walk.aim);
      data.turns = ahead ? 0 : data.turns + 1; // running in circles around it helps only for a moment
      if ((ahead || data.turns > K.walk.turns) && attack(mind, prey, ahead)) return;
      if (ahead) goOn(mind, prey[0], now);
      else face(mind, prey[0].location);
    },
    hurt(mind, { attacker }) {
      const now = system.currentTick;
      mind.data.fought = now;
      if (attacker instanceof Player) {
        mind.data.seen = now;
        if (flat(attacker.location, mind.entity.location) > K.noose.from) mind.data.archer = attacker.id; // hurting it from afar is no safe place
      }
      if (isDoing(mind, "leave") && mind.entity.getProperty("jjk:mood") === CALM) breakOff(mind);
    },
    flinch(mind) {
      if (STEADY.some((name) => isDoing(mind, name))) return;
      breakOff(mind);
      mind.entity.triggerEvent("jjk:flinch");
      mind.data.walking = true;
      rest(mind, K.flinch);
    },
    steady: ({ data }) => system.currentTick <= data.rushes,
    die({ entity }) {
      const { dimension, location } = entity;
      dimension.spawnEntity("jjk:ganesha_ruin", location, { initialRotation: entity.getRotation().y });
      fx.fallApart(dimension, location, facing(entity));
      return true;
    },
    spoils({ entity }, player, first) {
      leaveTool(entity, player, "tusk", first);
    },
  });
}

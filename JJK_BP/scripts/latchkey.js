/**
 * The Latchkey. Every child who was ever left home alone, listening to the house: this is the house, and it has come to fetch you.
 *
 * It stands somewhere in the dark with its lights out, a pretty little house, knocks three times and waits. Whoever comes near wakes it. Its
 * corner posts are arms: a fist of beams falls out of the air. The carpet of its hall is a tongue: it shoots along the ground, and whoever it
 * catches sits inside until they have kicked the door open. When it is hurt it calls curfew, goes round behind somebody, knocks, and lunges
 * with the door open: that door is its weak spot. In between it tidies up.
 *
 * Walking is in the entity file. jjk:mood picks the clip there, and every mood but house and awake has a timer that leads back, should this
 * script ever stop. jjk:far is how far out a fist comes down, and any change of jjk:beat makes the whole house jolt once.
 */
import { ButtonState, InputButton, Player, system, world } from "@minecraft/server";
import {
  act, breakOff, facing, glide, heading, isAlive, isBefore, isDoing, isPrey, mindOf, mindsOf, pick, preyNear, strike, think, turnTo, victimsNear, yawOf,
} from "./brain.js";
import { CURSES, LATCHKEY, SPAWN } from "./config.js";
import { addSpawner, crowd, emerge, findStage, isRoomy } from "./curses.js";
import { at, floorUnder, up } from "./fx_kit.js";
import * as fx from "./latchkey_fx.js";
import { bodyCentre, canSee, clearDistance, fitsPlayer, isOpen, isSafeToStand, length, safely, sub } from "./space.js";
import { leaveTool } from "./tools.js";
import { toast } from "./ui.js";

/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/**
 * Somebody the runner has caught.
 * @typedef {object} Guest
 * @property {Player} player
 * @property {Vector3} from where they stood: a place that is good to stand on
 * @property {number} since tick they sat down inside, 0 while they are still being carried
 * @property {number} seen last tick they were in their seat
 * @property {number} loose tick they were found out of it, 0 while they sit
 * @property {number} kicks
 * @property {number} lastKick
 * @property {number} blows damage the house took meanwhile
 * @property {number} missed bites that did not hurt them
 */
/**
 * @typedef {object} Memory
 * @property {number} knocks it still has to knock before it waits
 * @property {number} knockAt
 * @property {number} wakeAt it gets up by itself
 * @property {"l" | "r"} hand the one that came down last
 * @property {number} reachAt not before this tick
 * @property {number} curfewAt
 * @property {number} coughAt
 * @property {number} tidyAt
 * @property {Guest | undefined} guest
 * @property {boolean} open the door stands open and the tongue hangs out
 * @property {boolean} fading
 * @property {{ from: Vector3, since: number, stuck: boolean }} track whether it gets anywhere
 * @property {Vector3} place last known, for when it is gone and somebody has to be put down
 * @property {Vector3} way
 * @property {Dimension} dimension
 */
/** @typedef {import("./brain.js").Mind<Memory>} Mind */

const LATCH = "jjk:latchkey";
const MOOD = { house: 0, waking: 1, awake: 2, fading: 17 }; // jjk:mood in the entity file; the others are only ever set by an attack
const { stage: STAGE, house: HOUSE, wake: WAKE, walk: WALK, odds: ODDS, slam: SLAM, reach: REACH, swallow: SWALLOW, inside: INSIDE } = LATCHKEY;
const { spit: SPIT, curfew: CURFEW, knock: KNOCK, lunge: LUNGE, cough: COUGH, tidy: TIDY } = LATCHKEY;
const EYES = 2.2; // the windows

/** @param {Entity} entity */
const moodOf = (entity) => Number(entity.getProperty("jjk:mood"));
/** @param {Vector3} a @param {Vector3} b */
const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
/** A flat direction, turned by so many degrees. @param {Vector3} way @param {number} degrees */
function turned(way, degrees) {
  const angle = (degrees * Math.PI) / 180;
  return { x: way.x * Math.cos(angle) - way.z * Math.sin(angle), y: 0, z: way.x * Math.sin(angle) + way.z * Math.cos(angle) };
}
/** The floor at a place, looked for from a block above it. @param {Dimension} dimension @param {Vector3} spot */
const floorAt = (dimension, spot) => floorUnder(dimension, up(spot, 1), 4)?.at;

/** Back on its feet, after whatever it did. @param {Mind} mind */
function calm({ entity }) {
  if (isAlive(entity) && moodOf(entity) !== MOOD.fading) entity.triggerEvent("jjk:calm");
}
/** One jolt through the whole house. @param {Entity} entity */
function beat(entity) {
  entity.setProperty("jjk:beat", (Number(entity.getProperty("jjk:beat")) + 1) % 8);
}

// ---------------------------------------------------------------- a house

/** Lights out. It knocks, and listens for steps. @param {Mind} mind @param {number} now */
function wait(mind, now) {
  const { entity, data } = mind;
  const { dimension, location } = entity;
  const steps = preyNear(entity, HOUSE.wake).some((player) => !player.isSneaking || flat(player.location, location) <= HOUSE.sneaking);
  if (steps || now >= data.wakeAt) {
    wake(mind);
  } else if (data.knocks > 0 && now >= data.knockAt) {
    data.knocks--;
    data.knockAt = now + HOUSE.gap;
    beat(entity);
    fx.knock(dimension, location, facing(entity), true);
  }
}

/** One window lights up, then the other, and it gets up. @param {Mind} mind */
function wake(mind) {
  if (isDoing(mind, "wake")) return;
  const { entity } = mind;
  const { dimension } = entity;
  const [left, right] = WAKE.windows;
  act(mind, {
    name: "wake",
    event: moodOf(entity) === MOOD.house ? "jjk:wake" : undefined,
    steps: {
      [left]: () => fx.light(dimension, entity.location, facing(entity), 1),
      [right]: () => fx.light(dimension, entity.location, facing(entity), -1),
      [WAKE.rise]: () => fx.rise(dimension, entity.location),
      [`${WAKE.rise}-${WAKE.length}`]: () => {
        const [prey] = preyNear(entity, LATCHKEY.sight);
        if (prey) turnTo(entity, prey.location, WAKE.turn);
      },
    },
    length: WAKE.length,
    rest: WAKE.rest,
    stop: (finished) => finished && calm(mind),
  });
}

// ---------------------------------------------------------------- fists

/** A fist comes down where somebody stands; when it is badly hurt, the other one follows. @param {Mind} mind @param {Player} prey @param {boolean} twice */
function slam(mind, prey, twice) {
  const { entity, data } = mind;
  const { dimension } = entity;
  let spot = prey.location;
  const raise = () => {
    const { location } = entity;
    if (isPrey(prey) && prey.dimension.id === dimension.id) spot = prey.location;
    const far = Math.min(SLAM.far, Math.max(SLAM.near, flat(location, spot)));
    const aim = { ...at(location, heading(location, spot), far), y: spot.y };
    turnTo(entity, spot);
    spot = floorAt(dimension, aim) ?? aim;
    data.hand = data.hand === "l" ? "r" : "l";
    entity.setProperty("jjk:far", (far - SLAM.near) / (SLAM.far - SLAM.near));
    entity.triggerEvent(data.hand === "l" ? "jjk:slam_l" : "jjk:slam_r");
    fx.slamTell(dimension, location, spot, SLAM.radius, SLAM.tell);
  };
  const land = () => {
    fx.slam(dimension, spot);
    for (const victim of victimsNear(dimension, spot, SLAM.radius, SLAM.height)) strike(entity, victim, SLAM.damage, { push: SLAM.push, lift: SLAM.lift, from: spot });
  };
  act(mind, {
    name: "slam",
    steps: { 0: raise, [SLAM.tell]: land, ...(twice && { [SLAM.again]: raise, [SLAM.again + SLAM.tell]: land }) },
    length: SLAM.length + (twice ? SLAM.again : 0),
    rest: SLAM.rest,
    stop: (finished) => finished && calm(mind),
  });
}

/** Somebody stands in the way of the runner, and not above it. @param {Player} player @param {Vector3} from @param {Vector3} way @param {number} far */
function isInLane(player, from, way, far) {
  const { x, y, z } = player.location;
  const along = (x - from.x) * way.x + (z - from.z) * way.z;
  const aside = Math.abs((x - from.x) * way.z - (z - from.z) * way.x);
  const half = player.getAABB().extent.x;
  if (along < -REACH.start || along > far + half || aside > REACH.width / 2 + half) return false;
  const floor = floorUnder(player.dimension, player.location, 3);
  return floor !== undefined && y - floor.at.y <= REACH.jump && Math.abs(floor.at.y - from.y) <= REACH.step;
}

/** The carpet of a hall that is far too long shoots out along the ground. @param {Mind} mind @param {Player} prey @param {number} now */
function reach(mind, prey, now) {
  const { entity, data } = mind;
  const { dimension, location } = entity;
  const way = heading(location, prey.location);
  const from = at(location, way, REACH.start);
  const far = clearDistance(dimension, up(from, REACH.knee), way, REACH.far - REACH.start);
  data.reachAt = now + REACH.every;
  turnTo(entity, prey.location);
  act(mind, {
    name: "reach",
    event: "jjk:reach",
    steps: {
      0: () => fx.reachTell(dimension, from, way, far, REACH.width, REACH.tell),
      [REACH.tell]: () => {
        fx.reach(dimension, from, way, far);
        const caught = preyNear(entity, REACH.far + 1).find((player) => isInLane(player, from, way, far));
        if (caught && strike(entity, caught, REACH.damage)) swallow(mind, caught);
      },
    },
    length: REACH.length,
    rest: REACH.rest,
    stop: (finished) => finished && calm(mind),
  });
}

// ---------------------------------------------------------------- inside

/** @param {Entity} entity */
const seat = (entity) => entity.getComponent("minecraft:rideable");
/** @param {Entity} entity @param {Player} player */
function sitDown(entity, player) {
  try {
    const chair = seat(entity);
    for (const other of chair?.getRiders() ?? []) if (other.id !== player.id) chair?.ejectRider(other); // somebody climbed in to have a look
    return chair?.addRider(player) === true;
  } catch {
    return false;
  }
}
/** @param {Entity} entity @param {Player} player */
function isSeated(entity, player) {
  try {
    return player.getComponent("minecraft:riding")?.entityRidingOn.id === entity.id;
  } catch {
    return false;
  }
}

/** The runner carries them to the door, and it shuts behind them. @param {Mind} mind @param {Player} player */
function swallow(mind, player) {
  const { entity } = mind;
  /** @type {Guest} */
  const guest = { player, from: player.location, since: 0, seen: 0, loose: 0, kicks: 0, lastKick: 0, blows: 0, missed: 0 };
  const length = SWALLOW.door + SWALLOW.tries + INSIDE.every * INSIDE.bites + 1;
  fx.grab(entity.dimension, player.location);
  act(mind, {
    name: "swallow",
    event: "jjk:swallow",
    steps: { [`0-${length}`]: (tick) => hold(mind, guest, tick) },
    length,
    stop: () => release(mind, guest),
  });
}

/** Every tick while it has somebody. @param {Mind} mind @param {Guest} guest @param {number} tick */
function hold(mind, guest, tick) {
  const { entity, data } = mind;
  const { player } = guest;
  const { dimension, location } = entity;
  const now = system.currentTick;
  Object.assign(data, { guest, place: location, way: facing(entity), dimension });
  const here = isPrey(player) && player.dimension.id === dimension.id;
  const gap = here ? length(sub(player.location, location)) : Infinity;
  if (guest.since === 0) {
    carry(mind, guest, tick, gap);
    return;
  }
  if (gap > SWALLOW.near) {
    letOut(mind); // dead, gone, or somewhere else altogether
    return;
  }
  if (isSeated(entity, player)) {
    guest.seen = now;
    guest.loose = 0;
  } else if (now - guest.seen > SWALLOW.settle) {
    if (guest.loose === 0) kick(mind, guest); // slipped out of the seat: that was one good kick, but the door is still shut
    if (data.guest !== guest) return;
    guest.loose ||= now;
    if (!sitDown(entity, player) && now - guest.loose > SWALLOW.tries) {
      letOut(mind);
      return;
    }
  }
  const inside = now - guest.since;
  if (inside > 0 && inside % INSIDE.every === 0) bite(mind, guest);
  if (data.guest === guest && inside >= INSIDE.every * INSIDE.bites) letOut(mind);
}

/** From where the runner got them to the door. @param {Mind} mind @param {Guest} guest @param {number} tick @param {number} gap */
function carry(mind, guest, tick, gap) {
  const { entity, data } = mind;
  const { player } = guest;
  const lost = gap > REACH.far + SWALLOW.slack;
  if (!lost && SWALLOW.haul.includes(tick)) {
    const way = heading(player.location, entity.location);
    safely(() => player.applyKnockback({ x: way.x * gap * SWALLOW.pull, z: way.z * gap * SWALLOW.pull }, SWALLOW.lift));
  }
  if (!lost && tick >= SWALLOW.door && sitDown(entity, player)) {
    guest.since = guest.seen = system.currentTick;
    fx.gulp(entity.dimension, entity.location, data.way);
    fx.indoors(player);
    toast(player, "jjk.toast.latchkey_inside", [String(INSIDE.kicks)]);
  } else if (lost || tick >= SWALLOW.door + SWALLOW.tries) {
    breakOff(mind); // they got away
    calm(mind);
  }
}

/** @param {Mind} mind @param {Guest} guest */
function bite({ entity }, guest) {
  fx.squeeze(entity.dimension, entity.location);
  if (strike(entity, guest.player, INSIDE.damage)) guest.missed = 0;
  else if (++guest.missed >= INSIDE.misses) guest.since = -Infinity; // nothing in there for it: Infinity, or a wall of armour
}

/** @param {Mind} mind @param {Guest} guest */
function kick(mind, guest) {
  const { entity, data } = mind;
  const now = system.currentTick;
  if (guest.since === 0 || now - guest.lastKick < INSIDE.gap) return;
  guest.lastKick = now;
  guest.kicks++;
  beat(entity);
  fx.kick(entity.dimension, entity.location, data.way);
  if (guest.kicks >= INSIDE.kicks) letOut(mind);
  else toast(guest.player, "jjk.toast.latchkey_inside", [String(INSIDE.kicks - guest.kicks)]);
}

/** Free ground before its door, or beside it. @param {Dimension} dimension @param {Vector3} place @param {Vector3} way */
function doorstep(dimension, place, way) {
  for (const far of SPIT.out) {
    for (const turn of SPIT.turns) {
      const feet = floorAt(dimension, at(place, turned(way, turn), far));
      if (feet && fitsPlayer(dimension, feet) && isSafeToStand(dimension, feet) && canSee(dimension, up(place, 1), up(feet, 1))) return feet;
    }
  }
  return undefined;
}

/** Out of the seat and onto their feet, however it came to an end. The house may be gone already. @param {Mind} mind @param {Guest} guest */
function release({ entity, data }, guest) {
  if (data.guest !== guest) return;
  data.guest = undefined;
  const { player, since, from } = guest;
  safely(() => seat(entity)?.ejectRiders());
  if (since === 0 || !isAlive(player)) return;
  if (player.dimension.id !== data.dimension.id || length(sub(player.location, data.place)) > SWALLOW.near) return; // they are somewhere else already
  safely(() => player.teleport(doorstep(data.dimension, data.place, data.way) ?? from, { facingLocation: up(data.place, EYES) }));
}

/** It gives them back, and has to catch its breath. @param {Mind} mind */
function letOut(mind) {
  const { entity, data } = mind;
  const { dimension } = entity;
  const player = data.guest?.player;
  act(mind, {
    name: "spit",
    event: "jjk:spit",
    steps: {
      0: () => fx.spit(dimension, entity.location, facing(entity)),
      1: () => {
        // A little shove, unless there is an edge behind them.
        if (!isPrey(player) || player.dimension.id !== dimension.id || flat(player.location, entity.location) > SWALLOW.near) return;
        const way = heading(entity.location, player.location);
        if (!isSafeToStand(dimension, at(player.location, way, SPIT.clear))) return;
        safely(() => player.applyKnockback({ x: way.x * SPIT.push, z: way.z * SPIT.push }, SPIT.lift));
      },
    },
    length: SPIT.length,
    rest: SPIT.rest,
    stop: (finished) => finished && calm(mind),
  });
}

/** Somebody inside hits out or jumps. @param {Player} player */
function struggle(player) {
  const mind = /** @type {Mind | undefined} */ (mindsOf(LATCH).find(({ data }) => data?.guest?.player.id === player.id));
  if (mind?.data.guest) kick(mind, mind.data.guest);
}

// ---------------------------------------------------------------- curfew

/** Curtains, three strokes of a bell, dark. Then it goes round. @param {Mind} mind @param {number} now */
function curfew(mind, now) {
  const { entity, data } = mind;
  const { dimension } = entity;
  const [first, second, last] = CURFEW.tolls;
  data.curfewAt = now + CURFEW.every;
  /** @type {{ player: Player, spot: Vector3 } | undefined} */
  let plan;
  /** @param {boolean} dark */
  const toll = (dark) => {
    beat(entity);
    fx.toll(dimension, entity.location, CURFEW.range, dark);
    if (dark) for (const player of preyNear(entity, CURFEW.range)) safely(() => player.addEffect("darkness", CURFEW.dark, { showParticles: false }));
  };
  act(mind, {
    name: "curfew",
    event: "jjk:curfew",
    steps: {
      0: () => fx.curtains(dimension, entity.location),
      [first]: () => toll(false),
      [second]: () => toll(false),
      [last]: () => {
        toll(true);
        const near = preyNear(entity, CURFEW.range);
        const player = near[Math.floor(Math.random() * near.length)];
        const spot = player && behind(player);
        if (spot) plan = { player, spot };
      },
      ...Object.fromEntries(CURFEW.steps.map((tick, i) => [tick, () => plan && fx.creep(dimension, onTheWay(entity.location, plan.spot, plan.player.isValid ? plan.player.location : plan.spot, (i + 1) / (CURFEW.steps.length + 1)))])),
      [CURFEW.go]: () => {
        if (!plan || !isPrey(plan.player) || plan.player.dimension.id !== dimension.id) return;
        const { player } = plan;
        const spot = behind(player) ?? plan.spot;
        const moved = entity.tryTeleport(spot, { rotation: { x: 0, y: yawOf(heading(spot, player.location)) }, checkForBlocks: true });
        if (moved || flat(entity.location, player.location) <= LUNGE.range) knock(mind, player);
      },
    },
    length: CURFEW.go,
    stop: (finished) => finished && calm(mind),
  });
}

/** A place behind somebody with room for a house, and nothing between it and them. @param {Player} player @returns {Vector3 | undefined} */
function behind(player) {
  const { dimension, location } = player;
  const back = turned(facing(player), 180);
  for (const far of CURFEW.behind) {
    for (const turn of CURFEW.turns) {
      const spot = floorAt(dimension, at(location, turned(back, turn), far));
      if (!spot || Math.abs(spot.y - location.y) > CURFEW.level || !isRoomy(dimension, spot, STAGE.half, STAGE.height)) continue;
      if (canSee(dimension, up(spot, EYES), bodyCentre(player))) return spot;
    }
  }
  return undefined;
}

/** Part of the way from one place to another, in a bow round the player. @param {Vector3} from @param {Vector3} to @param {Vector3} round @param {number} share */
function onTheWay(from, to, round, share) {
  const start = Math.atan2(from.z - round.z, from.x - round.x);
  const sweep = ((Math.atan2(to.z - round.z, to.x - round.x) - start + 3 * Math.PI) % (2 * Math.PI)) - Math.PI;
  const angle = start + sweep * share;
  const far = flat(from, round) * (1 - share) + flat(to, round) * share;
  return { x: round.x + Math.cos(angle) * far, y: from.y + (to.y - from.y) * share, z: round.z + Math.sin(angle) * far };
}

/** Three raps in somebody's back, and the lights go on again. @param {Mind} mind @param {Player} prey */
function knock(mind, prey) {
  const { entity } = mind;
  const { dimension } = entity;
  const rap = () => {
    if (isPrey(prey)) turnTo(entity, prey.location, KNOCK.turn);
    beat(entity);
    fx.knock(dimension, entity.location, facing(entity));
  };
  act(mind, {
    name: "knock",
    event: "jjk:knock",
    steps: {
      ...Object.fromEntries(KNOCK.raps.map((tick) => [tick, rap])),
      [KNOCK.light]: () => {
        for (const side of [1, -1]) fx.light(dimension, entity.location, facing(entity), side, true);
      },
      [KNOCK.length]: () => {
        if (isPrey(prey) && prey.dimension.id === dimension.id && flat(prey.location, entity.location) <= LUNGE.range) lunge(mind, prey);
      },
    },
    length: KNOCK.length,
    stop: (finished) => finished && calm(mind),
  });
}

/** How far it can run: up to a wall, or to where the ground ends. @param {Dimension} dimension @param {Vector3} from @param {Vector3} way @param {number} most */
function openRoad(dimension, from, way, most) {
  const far = clearDistance(dimension, up(from, 1), way, most);
  for (let i = 1; i < far; i++) if (!floorAt(dimension, at(from, way, i))) return i;
  return far;
}

/** The door swings open, and the whole house comes along behind it. @param {Mind} mind @param {Player} prey */
function lunge(mind, prey) {
  const { entity, data } = mind;
  const { dimension, location: start } = entity;
  const way = heading(start, prey.location);
  const from = at(start, way, LUNGE.start);
  const far = openRoad(dimension, from, way, LUNGE.length);
  const run = Math.max(0, LUNGE.start + far - LUNGE.mouth - LUNGE.width / 2); // then the mouth stands exactly at the end of the lane
  const hit = new Set();
  turnTo(entity, prey.location);
  act(mind, {
    name: "lunge",
    event: "jjk:lunge",
    steps: {
      0: () => fx.lungeTell(dimension, start, way, from, far, LUNGE.width, LUNGE.tell),
      [LUNGE.open]: () => {
        data.open = true;
      },
      [LUNGE.tell]: () => fx.lunge(dimension, entity.location, way),
      [`${LUNGE.tell}-${LUNGE.tell + LUNGE.run}`]: () => {
        for (const victim of victimsNear(dimension, at(entity.location, way, LUNGE.mouth), LUNGE.width / 2, LUNGE.height)) {
          if (hit.has(victim.id)) continue;
          hit.add(victim.id);
          strike(entity, victim, LUNGE.damage, { push: LUNGE.push, lift: LUNGE.lift });
        }
        glide(entity, way, Math.min(LUNGE.speed, Math.max(0, run - flat(entity.location, start))));
      },
      [LUNGE.snap]: () => fx.snap(dimension, entity.location, way),
      [LUNGE.snap + 1]: () => glide(entity, way, 0),
      [LUNGE.shut]: () => {
        data.open = false;
      },
    },
    length: LUNGE.done,
    rest: LUNGE.rest,
    stop: (finished) => {
      data.open = false;
      if (finished) calm(mind);
    },
  });
}

/** Somebody hit the open door, and it came down on its own tongue. @param {Mind} mind */
function stub(mind) {
  const { entity } = mind;
  glide(entity, facing(entity), 0);
  act(mind, {
    name: "door_hit",
    event: "jjk:door_hit",
    steps: { 0: () => fx.doorHit(entity.dimension, entity.location, facing(entity)) },
    length: LATCHKEY.doorHit,
    stop: (finished) => finished && calm(mind),
  });
}

// ---------------------------------------------------------------- the rest of the household

/** Whether there is room for two more curses round this player. @param {Player} player */
function hasRoom({ dimension, location }) {
  const near = dimension.getEntities({ location, maxDistance: SPAWN.countRadius, families: ["curse"] });
  return crowd(near) + COUGH.flyheads * CURSES["jjk:flyhead"].weight <= SPAWN.capNearPlayer;
}

/** The flue needs sweeping: what comes out of it has eyes. @param {Mind} mind @param {number} now */
function cough(mind, now) {
  const { entity, data } = mind;
  const { dimension } = entity;
  const last = COUGH.coughs.at(-1);
  data.coughAt = now + COUGH.every;
  act(mind, {
    name: "cough",
    event: "jjk:cough",
    steps: Object.fromEntries(COUGH.coughs.map((tick) => [tick, () => {
      fx.cough(dimension, entity.location);
      if (tick !== last) return;
      const beside = turned(facing(entity), 90);
      for (let i = 0; i < COUGH.flyheads; i++) {
        const spot = COUGH.height.map((height) => up(at(entity.location, beside, COUGH.side * (i % 2 === 0 ? 1 : -1)), height)).find((place) => isOpen(dimension, place));
        if (spot) emerge(dimension, spot, i * 5);
      }
    }])),
    length: COUGH.length,
    rest: COUGH.rest,
    stop: (finished) => finished && calm(mind),
  });
}

/** A shutter hangs crooked, a door stands ajar, there is dirt on the mat. That will not do. @param {Mind} mind @param {number} now */
function tidy(mind, now) {
  const { entity, data } = mind;
  const chores = Object.entries(TIDY.chores);
  const [chore, times] = chores[Math.floor(Math.random() * chores.length)];
  data.tidyAt = now + TIDY.every + Math.floor(Math.random() * TIDY.spread);
  act(mind, {
    name: "tidy",
    event: `jjk:${chore}`,
    steps: { [times.at]: () => fx.tidy(entity.dimension, entity.location, facing(entity), chore) },
    length: times.length,
    stop: (finished) => finished && calm(mind),
  });
}

/** The walking of the game does this. Where it gets nowhere, the house pulls itself along on its fists. @param {Mind} mind @param {number} now */
function follow({ entity, data }, now) {
  const { track } = data;
  const { location } = entity;
  if (now - track.since >= WALK.every) data.track = { from: location, since: now, stuck: flat(location, track.from) < WALK.step || (track.stuck && flat(location, track.from) < WALK.close) };
  const [prey] = preyNear(entity, WALK.far, WALK.close);
  if (!prey || (!data.track.stuck && flat(location, prey.location) <= LATCHKEY.sight)) return;
  const way = heading(location, prey.location);
  if (isSafeToStand(entity.dimension, at(location, way, 1.5))) glide(entity, way, WALK.pull);
}

/** What to do next. @param {Mind} mind @param {number} now */
function choose(mind, now) {
  const { entity, data } = mind;
  const [prey] = preyNear(entity, LATCHKEY.sight);
  const away = prey ? flat(entity.location, prey.location) : Infinity;
  const near = away <= REACH.far && Math.abs(prey.location.y - entity.location.y) <= SLAM.height + 1 && canSee(entity.dimension, up(entity.location, EYES), bodyCentre(prey));
  const health = entity.getComponent("minecraft:health");
  const left = health ? health.currentValue / health.effectiveMax : 1;
  let soot = prey !== undefined && now >= data.coughAt;
  if (soot && !hasRoom(prey)) {
    soot = false;
    data.coughAt = now + COUGH.retry;
  }
  const next = pick(mind, {
    curfew: away <= CURFEW.range && left < CURFEW.below && now >= data.curfewAt ? ODDS.curfew : 0,
    slam: near && away <= SLAM.range ? ODDS.slam : 0,
    reach: near && away >= REACH.least && now >= data.reachAt ? ODDS.reach : 0,
    cough: soot ? ODDS.cough : 0,
    tidy: now >= data.tidyAt ? ODDS.tidy : 0,
  });
  if (next === "curfew") curfew(mind, now);
  else if (next === "slam") slam(mind, prey, left < SLAM.twiceBelow);
  else if (next === "reach") reach(mind, prey, now);
  else if (next === "cough") cough(mind, now);
  else if (next === "tidy") tidy(mind, now);
}

// ----------------------------------------------------------------

/** @param {Entity} entity @returns {Memory} */
function start(entity) {
  const now = system.currentTick;
  const mood = moodOf(entity);
  if (mood !== MOOD.house && mood !== MOOD.awake && mood !== MOOD.fading) {
    // Its chunk was gone in the middle of something. Whoever sat in there is let go, and it starts over on its feet.
    safely(() => seat(entity)?.ejectRiders());
    entity.triggerEvent("jjk:calm");
  }
  return {
    knocks: HOUSE.knocks, knockAt: now + HOUSE.first, wakeAt: now + HOUSE.patience, hand: "r", reachAt: now, curfewAt: now, coughAt: now + COUGH.retry, tidyAt: now + TIDY.every, guest: undefined, open: false, fading: false,
    track: { from: entity.location, since: now, stuck: false }, place: entity.location, way: facing(entity), dimension: entity.dimension,
  };
}

export function registerLatchkey() {
  think(LATCH, {
    every: LATCHKEY.think,
    start,
    step(mind, now) {
      const mood = moodOf(mind.entity);
      if (mood === MOOD.house) wait(mind, now);
      else if (mood === MOOD.waking) wake(mind); // somebody used the knocker: the entity file answers that by itself
      else if (mood === MOOD.awake) choose(mind, now);
    },
    always(mind, now) {
      const { entity, data } = mind;
      if (moodOf(entity) === MOOD.fading) {
        if (data.fading) return;
        data.fading = true;
        breakOff(mind);
        fx.settle(entity.dimension, entity.location);
      } else if (!mind.doing && moodOf(entity) === MOOD.awake) follow(mind, now);
    },
    hurt(mind, { damage, attacker }) {
      const { entity, data } = mind;
      const { guest } = data;
      if (moodOf(entity) === MOOD.house) wake(mind);
      else if (guest && guest.since !== 0) {
        guest.blows += damage;
        if (guest.blows >= INSIDE.rescue) letOut(mind);
      } else if (data.open && attacker instanceof Player && attacker.isValid && isBefore(entity, attacker.location, LUNGE.front)) stub(mind);
    },
    flinch(mind) {
      const { entity } = mind;
      const mood = moodOf(entity);
      if (mood === MOOD.house) wake(mind);
      else if (mood !== MOOD.fading) act(mind, { name: "flinch", event: "jjk:flinch", steps: {}, length: LATCHKEY.flinch, stop: (finished) => finished && calm(mind) });
    },
    hidden: ({ entity }) => moodOf(entity) === MOOD.house,
    die({ entity }) {
      fx.collapse(entity.dimension, entity.location);
    },
    spoils: ({ entity }, player, first) => leaveTool(entity, player, "spare_key", first),
  });

  addSpawner(LATCH, (player) => {
    const spot = findStage(player, { ...STAGE, unseen: true }) ?? findStage(player, STAGE);
    if (!spot) return false;
    player.dimension.spawnEntity(LATCH, spot, { initialRotation: yawOf(heading(spot, player.location)) });
    return true;
  });

  world.afterEvents.playerSwingStart.subscribe(({ player }) => struggle(player));
  world.afterEvents.playerButtonInput.subscribe(({ player, button, newButtonState }) => {
    if (button === InputButton.Jump && newButtonState === ButtonState.Pressed) struggle(player);
  });
  world.afterEvents.playerInteractWithEntity.subscribe(({ target }) => {
    if (target.typeId !== LATCH || !isAlive(target) || moodOf(target) !== MOOD.house) return;
    const mind = mindOf(target);
    if (mind) wake(mind);
  });
}

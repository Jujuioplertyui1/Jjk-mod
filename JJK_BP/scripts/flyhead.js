/**
 * The Flyheads as a swarm. One alone is a coward. Two hover to both sides of you. Three or more draw a ring around you, take turns to dive,
 * spit out of the ring, laugh at each other, burst apart when one dies, and the last one left runs away screaming.
 *
 * All that hunt the same player share one Swarm. It is looked after once per thought, by whichever of them thinks first, so turns need no
 * bookkeeping between them, and ten cost little more than one. The script steers with small nudges while the entity file holds the goals still
 * (jjk:circling and the groups after it, each with a timer that leads back to hunting). A nudge never beats a throw: knockback, Blue and a
 * Black Flash win. Where the script sees no way, it lets the goals of the entity file look for one.
 * Their acid is in acid.js, what they look and sound like together in flyhead_fx.js.
 */
import { system } from "@minecraft/server";
import { gulp, hush, isGulpedAt } from "./acid.js";
import { act, breakOff, heading, isAlive, isDoing, isPrey, isWatched, mindsOf, strike, think, victimsNear, yawOf } from "./brain.js";
import { ACID, FLYHEAD as F } from "./config.js";
import { isDark } from "./curses.js";
import * as fx from "./flyhead_fx.js";
import { floorUnder } from "./fx_kit.js";
import { add, bodyCentre, canSee, dot, isOpen, length, safely, sub, times, unit } from "./space.js";
import { getState } from "./state.js";

/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("./brain.js").Mind<Own>} Fly */

/**
 * What one of them remembers. All times are ticks of the world.
 * @typedef {object} Own
 * @property {number} born
 * @property {Swarm | undefined} swarm
 * @property {Vector3} at where it was at its last thought
 * @property {number} beat its own rhythm, 0 to 1: no two of them bob or drift alike
 * @property {number} shift degrees by which it has slipped out of its place
 * @property {number} wide blocks by which it keeps further away, because of light
 * @property {number} tight 1 is the whole ring, less where there are walls
 * @property {number} hop until then it flies over the one it changes places with
 * @property {number} loose nobody steers it before this
 * @property {number} free it follows the goals of the entity file until then
 * @property {number} stuck how often it has run into a wall lately
 * @property {number} blind since when it has not seen its prey, 0 when it does
 * @property {number} look next look for prey
 * @property {number} sight next look at it while circling
 * @property {number} lamp next look at the light
 * @property {number} renew when to ask for the pose of the ring again
 * @property {number} ringed the last thought in the ring
 * @property {number} rise how fast it should be going up, by its last nudge
 * @property {boolean} heavy the game pulls it down although it hovers
 * @property {number} slip not dodging before
 * @property {number} quarrel not bumping into anybody before
 * @property {number} regroup when it has scattered for long enough, 0 when it is not up to us
 * @property {number} company the last time there were others
 * @property {boolean} scared it is the last one left
 * @property {number} watched when its prey last looked its way
 * @property {boolean} fell this dive ended in the ground
 * @property {boolean} mute whoever breaks it off sends the next event
 * @property {boolean} dead
 */

/**
 * @typedef {object} Swarm
 * @property {string} id of the prey
 * @property {Player} prey
 * @property {Fly[]} flock in the order of their places in the ring
 * @property {Vector3} at the feet of the prey; up and down it follows slowly
 * @property {Vector3} head
 * @property {Vector3} view
 * @property {number} speed of the prey, smoothed
 * @property {Vector3} way it moves
 * @property {number} turn degrees the ring has turned
 * @property {number} spin 1 or -1
 * @property {number} read
 * @property {number} next
 * @property {number} swap
 * @property {number} dive when the next one may dive
 * @property {number} spit
 * @property {number} hum
 * @property {number} jeer
 * @property {number} nerve 1 is a full ring, less after losses
 * @property {Map<string, number>} divers who has a turn, and since when
 * @property {Vector3 | undefined} gap the last place from where the prey could be seen, close to it
 * @property {number} siege until then they wait around that place, because most of them cannot see it
 * @property {number} roof how high the ceiling is above the feet of the prey
 * @property {number} probe next look at the ceiling
 */

const FLYHEAD = "jjk:flyhead";
/** Values of jjk:mood, see entities/flyhead.json. */
const MOOD = { angry: 1, scattering: 2, fading: 3, choking: 5, circling: 6, shy: 10, fleeing: 11 };
const EYES = 0.65; // above its feet
const BODY = 0.3; // from the middle of a player to the side
const BODY_HIGH = 0.95; // its own height, and a little air above
const UP = { x: 0, y: 1, z: 0 };
const RADIANS = Math.PI / 180;

/** By the id of the player they hunt. @type {Map<string, Swarm>} */
const swarms = new Map();
/** The players of a dimension, read once for all of them. @type {Map<string, { until: number, list: { player: Player, at: Vector3 }[] }>} */
const crowds = new Map();

/** @param {number[]} range */
const between = ([from, to]) => from + Math.random() * (to - from);
/** The flat direction of a yaw. @param {number} yaw @returns {Vector3} */
const along = (yaw) => ({ x: -Math.sin(yaw * RADIANS), y: 0, z: Math.cos(yaw * RADIANS) });
/** @param {Vector3} a @param {Vector3} b */
const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
/** Into -180 to 180. @param {number} degrees */
const wrap = (degrees) => ((((degrees % 360) + 540) % 360) - 180);
/** @param {Fly} fly */
const moodOf = (fly) => Number(fly.entity.getProperty("jjk:mood"));

/** @param {Dimension} dimension @param {Vector3} at */
function isFree(dimension, at) {
  try {
    return isOpen(dimension, at);
  } catch {
    return false; // not loaded, or outside of the world
  }
}

/** @param {Dimension} dimension @param {Vector3} at */
function isGloomy(dimension, at) {
  try {
    return isDark(dimension, at);
  } catch {
    return true;
  }
}

/** @param {Fly} fly @param {string} clip */
function play({ entity }, clip) {
  safely(() => entity.playAnimation(`animation.jjk.flyhead.${clip}`, { blendOutTime: 0.1 }));
}

// ---------------------------------------------------------------- who hunts whom

/** @param {Dimension} dimension @param {number} now */
function preyIn(dimension, now) {
  const known = crowds.get(dimension.id);
  if (known && now < known.until) return known.list;
  const list = dimension.getPlayers().filter(isPrey).map((player) => ({ player, at: player.location }));
  crowds.set(dimension.id, { until: now + F.think, list });
  return list;
}

/** Looks for somebody to hunt: it has to see them, or another one tells it. @param {Fly} fly @param {number} mood @param {number} now @returns {Swarm | undefined} */
function join(fly, mood, now) {
  const { entity, data: own } = fly;
  if (now < own.look) return undefined;
  own.look = now + F.look;
  const { dimension } = entity;
  /** @type {Player | undefined} */
  let prey;
  let best = F.notice;
  for (const { player, at } of preyIn(dimension, now)) {
    const far = length(sub(at, own.at));
    if (far >= best || !player.isValid) continue;
    best = far;
    prey = player;
  }
  if (!prey) return undefined;
  const known = swarms.get(prey.id);
  const told = known?.flock.some((mate) => length(sub(mate.data.at, own.at)) < F.mates);
  if (!told && mood !== MOOD.angry && !canSee(dimension, bodyCentre(entity), prey.getHeadLocation())) return undefined;
  const swarm = known ?? gatherAround(prey, now);
  if (swarm.flock.length === 1) swarm.dive = swarm.spit = now + F.first;
  swarm.flock.push(fly);
  own.swarm = swarm;
  // Everybody takes the place that is closest to where they are.
  const angle = (/** @type {Fly} */ mate) => yawOf(heading(swarm.at, mate.data.at));
  swarm.flock.sort((a, b) => angle(a) - angle(b));
  swarm.turn = angle(swarm.flock[0]);
  return swarm;
}

/** @param {Player} prey @param {number} now @returns {Swarm} */
function gatherAround(prey, now) {
  /** @type {Swarm} */
  const swarm = {
    id: prey.id, prey, flock: [], at: prey.location, head: prey.getHeadLocation(), view: prey.getViewDirection(), speed: 0, way: along(prey.getRotation().y),
    turn: 0, spin: Math.random() < 0.5 ? 1 : -1, read: now, next: now, swap: now + between(F.swap.every), dive: now + F.first, spit: now + F.first, hum: now, jeer: now,
    nerve: 1, divers: new Map(), gap: undefined, siege: 0, roof: F.roof.high, probe: now,
  };
  swarms.set(prey.id, swarm);
  return swarm;
}

/** @param {Fly} fly */
function leave(fly) {
  const { swarm } = fly.data;
  if (!swarm) return;
  fly.data.swarm = undefined;
  swarm.flock.splice(swarm.flock.indexOf(fly), 1);
  swarm.divers.delete(fly.id);
  if (swarm.flock.length === 0 && swarms.get(swarm.id) === swarm) swarms.delete(swarm.id);
}

/** Out of whatever it is doing; whoever calls this decides how it goes on. @param {Fly} fly */
function stopShort(fly) {
  fly.data.mute = true;
  breakOff(fly);
  fly.data.mute = false;
}

/** Back to the goals of the entity file. @param {Fly} fly */
function letGo(fly) {
  stopShort(fly);
  fly.data.scared = false;
  if (isAlive(fly.entity) && moodOf(fly) > MOOD.choking) fly.entity.triggerEvent("jjk:recover");
}

/** The prey is dead, gone, or not to be hurt any more. @param {Swarm} swarm */
function disband(swarm) {
  for (const fly of [...swarm.flock]) {
    leave(fly);
    safely(() => letGo(fly));
  }
}

// ---------------------------------------------------------------- the swarm as a whole

/** Once per thought for all of them: where the prey is, who changes places, whose turn it is. @param {Swarm} swarm @param {number} now */
function tend(swarm, now) {
  if (now < swarm.next) return;
  swarm.next = now + F.think;
  const { prey, flock } = swarm;
  if (!isPrey(prey)) {
    disband(swarm);
    return;
  }
  const at = prey.location;
  const pace = flat(at, swarm.at) / Math.max(1, now - swarm.read);
  swarm.read = now;
  if (pace > 0.06) swarm.way = heading(swarm.at, at);
  swarm.speed += (Math.min(pace, 0.6) - swarm.speed) * 0.35;
  // A jump does not shake the ring, a fall takes it along.
  const rise = at.y - swarm.at.y;
  swarm.at = { x: at.x, y: Math.abs(rise) > 2.5 ? at.y : swarm.at.y + rise * 0.3, z: at.z };
  swarm.head = prey.getHeadLocation();
  swarm.view = prey.getViewDirection();
  if (flock.length < 2) return;
  swarm.turn += swarm.spin * F.ring.drift * F.think;
  swarm.nerve = Math.min(1, swarm.nerve + F.burst.heal * F.think);
  if (now >= swarm.probe) {
    swarm.probe = now + F.roof.every;
    swarm.roof = roofOver(prey.dimension, at);
    const blind = flock.filter(({ data }) => data.blind > 0).length;
    if (swarm.gap && blind * 2 > flock.length) swarm.siege = now + F.hole.keep;
    // A hole in the ground: they look in from above.
    if (blind > 0 && swarm.roof === F.roof.high) swarm.gap = add(at, UP, F.hole.over);
  }
  if (now >= swarm.hum) {
    swarm.hum = now + F.hum;
    const near = flock.filter(({ data }) => flat(data.at, swarm.at) < F.notice).length;
    if (near > 1) fx.hum(prey.dimension, add(swarm.at, UP, F.ring.height[0]), near);
  }
  if (flock.length > 2 && now >= swarm.swap) changePlaces(swarm, now);
  takeTurns(swarm, now);
}

/** How far it is from somebody's feet to the ceiling. @param {Dimension} dimension @param {Vector3} at */
function roofOver(dimension, at) {
  for (let high = 2; high < F.roof.high; high++) if (!isFree(dimension, add(at, UP, high))) return Math.floor(at.y + high) - at.y;
  return F.roof.high;
}

/** @param {Swarm} swarm @param {number} now */
function changePlaces(swarm, now) {
  const { flock } = swarm;
  const i = Math.floor(Math.random() * flock.length);
  const j = (i + 1) % flock.length;
  [flock[i], flock[j]] = [flock[j], flock[i]];
  flock[i].data.hop = now + F.swap.hop;
  if (Math.random() < F.swap.back) swarm.spin *= -1;
  swarm.swap = now + between(F.swap.every);
}

/** In the ring, awake, and with its eyes on the prey. @param {Swarm} swarm @param {number} now */
function ready(swarm, now) {
  return swarm.flock.filter((fly) => fly.entity.isValid && !fly.doing && now >= fly.restUntil && now >= fly.data.loose && fly.data.blind === 0 && moodOf(fly) === MOOD.circling);
}

/** Never a dive and a spit at the same moment. @param {Swarm} swarm @param {number} now */
function takeTurns(swarm, now) {
  if (isGulpedAt(swarm.prey)) return;
  if (now >= swarm.dive && swarm.divers.size < (swarm.flock.length > F.dive.crowd ? 2 : 1)) {
    swarm.dive = now + F.retry;
    const fly = pickDiver(swarm, now);
    if (fly) dive(fly, swarm, now);
  } else if (now >= swarm.spit && swarm.divers.size === 0) {
    const far = ready(swarm, now).filter(({ data }) => flat(data.at, swarm.at) > ACID.minRange + 1);
    const fly = far[Math.floor(Math.random() * far.length)];
    const went = fly !== undefined && gulp(fly.entity, swarm.prey);
    swarm.spit = now + (went ? between(F.spit) : F.retry);
    if (went) swarm.dive = Math.max(swarm.dive, now + ACID.windup + F.dive.apart);
  }
}

/** One that is close enough and not on the side where another one is coming from; rather one that the player can see. @param {Swarm} swarm @param {number} now */
function pickDiver(swarm, now) {
  const D = F.dive;
  const { prey, at } = swarm;
  const other = swarm.flock.find(({ id }) => swarm.divers.has(id));
  const angle = (/** @type {Fly} */ fly) => yawOf(heading(at, fly.data.at));
  const open = ready(swarm, now).filter((fly) => {
    const far = flat(fly.data.at, at);
    if (fly.data.wide > 1 || far < D.from[0] || far > D.from[1] || fly.data.at.y < at.y + 1) return false;
    return !other || Math.abs(wrap(angle(fly) - angle(other))) >= D.sides;
  });
  const seen = open.filter(({ data }) => isWatched(prey, data.at));
  const from = seen.length > 0 && Math.random() < D.fair ? seen : open;
  const fly = from[Math.floor(Math.random() * from.length)];
  return fly && canSee(prey.dimension, add(fly.data.at, UP, EYES), bodyCentre(prey)) ? fly : undefined;
}

/** One of them laughs, but they do not all laugh all the time. @param {Swarm} swarm @param {Fly | undefined} fly */
function jeer(swarm, fly) {
  const now = system.currentTick;
  if (!fly || now < swarm.jeer || !fly.entity.isValid) return;
  swarm.jeer = now + F.jeer;
  play(fly, "laugh");
  fx.jeer(fly.entity.dimension, add(fly.data.at, UP, EYES));
}

/** Somebody else of the swarm who has nothing to do. @param {Swarm} swarm @param {Fly} fly */
const bystander = (swarm, fly) => swarm.flock.filter((mate) => mate !== fly && !mate.doing)[0];

// ---------------------------------------------------------------- flying

/** A nudge towards a point, never a big one. @param {Fly} fly @param {Vector3} goal @param {number} speed @param {number} most @param {number} now */
function steer(fly, goal, speed, most, now) {
  const { entity, data: own } = fly;
  const { at } = own;
  const velocity = entity.getVelocity();
  // Something that flies without a goal may get its weight back from the game. Then it is made light as a feather.
  if (!own.heavy && (velocity.y < own.rise - F.sink || entity.isOnGround)) lighten(own, entity);
  if (Math.hypot(velocity.x, Math.max(0, velocity.y), velocity.z) > F.thrown) {
    own.loose = now + F.loose;
    return;
  }
  const path = sub(goal, at);
  const far = length(path);
  let wish = times(path, Math.min(speed, far * 0.16) / Math.max(far, 0.01));
  if (far > 0.7 && !isFree(entity.dimension, add(add(at, UP, 0.3), path, 0.9 / far))) {
    own.stuck++;
    // Over it, if there is room; otherwise back.
    const over = isFree(entity.dimension, add(at, UP, 1.3));
    wish = { x: -wish.x * (over ? 0.3 : 0.8), y: over ? 0.18 : 0, z: -wish.z * (over ? 0.3 : 0.8) };
  } else if (own.stuck > 0) {
    own.stuck--;
  }
  const change = sub(wish, velocity);
  const nudge = times(change, Math.min(1, most / Math.max(length(change), 0.001)));
  entity.applyImpulse(nudge);
  own.rise = velocity.y + nudge.y;
}

/** @param {Own} own @param {Entity} entity */
function lighten(own, entity) {
  own.heavy = true;
  entity.addEffect("slow_falling", F.renew * 2, { showParticles: false });
}

/** @param {Entity} entity @param {Vector3} from @param {Vector3} to @param {number} most degrees */
function face(entity, from, to, most) {
  const { x, y } = entity.getRotation();
  const step = (/** @type {number} */ off) => Math.max(-most, Math.min(most, off));
  const pitch = Math.atan2(from.y + EYES - to.y, Math.max(0.3, flat(from, to))) / RADIANS;
  entity.setRotation({ x: x + step(pitch - x), y: wrap(y + step(wrap(yawOf(heading(from, to)) - y))) });
}

/** Where it wants to be right now. @param {Swarm} swarm @param {Fly} fly @param {number} now @returns {Vector3} */
function place(swarm, fly, now) {
  const { ring, stream, hole } = F;
  const { flock, at, way } = swarm;
  const own = fly.data;
  const i = flock.indexOf(fly);
  const bob = Math.sin(now / (8 + own.beat * 7) + own.beat * 40) * ring.bob;
  if (swarm.gap && now < swarm.siege) {
    // You are out of their sight: they wait around the last opening, and one at a time looks in.
    if (Math.floor(now / hole.peek) % flock.length === i) return swarm.gap;
    return add(add(swarm.gap, UP, 0.6 + bob), along((360 / flock.length) * i + now * ring.drift), hole.round);
  }
  if (swarm.speed > stream.pace) {
    const behind = stream.first + i * stream.gap;
    const sway = Math.sin(now / 7 + i * 2.1) * stream.sway;
    return { x: at.x - way.x * behind - way.z * sway, y: at.y + stream.height + (i % 2) * 0.5 + bob, z: at.z - way.z * behind + way.x * sway };
  }
  const yaw = flock.length === 2 ? yawOf(swarm.view) + (i === 0 ? -F.pair : F.pair) : swarm.turn + (360 / flock.length) * i;
  const side = along(yaw + Math.sin(now / (31 + own.beat * 23) + own.beat * 9) * ring.uneven + own.shift);
  const far = (ring.radius + (own.beat * 2 - 1) * ring.loose) * swarm.nerve * own.tight + own.wide;
  const high = (ring.height[0] + ((own.beat * 7.3) % 1) * (ring.height[1] - ring.height[0])) * swarm.nerve + bob + (now < own.hop ? F.swap.over : 0);
  return add(add(at, UP, Math.min(high, swarm.roof - BODY_HIGH)), side, far);
}

/** @param {Fly} fly @param {Swarm} swarm @param {number} now */
function circle(fly, swarm, now) {
  const { entity, data: own } = fly;
  const { dimension } = entity;
  own.ringed = now;
  if (now >= own.renew) {
    own.renew = now + F.renew;
    entity.triggerEvent("jjk:circle");
    if (own.heavy) lighten(own, entity);
  }
  if (now >= own.sight) {
    own.sight = now + F.sight;
    if (canSee(dimension, add(own.at, UP, EYES), swarm.head)) {
      own.blind = 0;
      const path = sub(own.at, swarm.head);
      if (now >= swarm.siege) swarm.gap = add(swarm.head, path, Math.min(1, F.hole.near / Math.max(length(path), 0.1)));
    } else {
      own.blind ||= now;
    }
  }
  if (own.stuck > F.stuck || (own.blind && now - own.blind > F.patience)) {
    own.stuck = own.blind = 0;
    own.ringed = -99;
    own.free = now + F.free;
    entity.triggerEvent("jjk:recover");
    return;
  }
  if (now < own.loose) {
    own.rise = -1;
    return;
  }
  dodge(fly, swarm, now);
  jostle(fly, swarm, now);
  const goal = place(swarm, fly, now);
  if (now >= own.lamp) {
    own.lamp = now + F.look;
    own.wide = isGloomy(dimension, goal) ? Math.max(0, own.wide - F.light.back) : Math.min(F.light.most, own.wide + F.light.step);
  }
  own.tight = isFree(dimension, add(goal, UP, BODY_HIGH - 0.2)) ? Math.min(1, own.tight + 0.03) : Math.max(F.ring.least, own.tight - 0.12);
  const { speed, nudge } = swarm.speed > F.stream.pace ? F.stream : F.ring;
  steer(fly, goal, speed, nudge, now);
  face(entity, own.at, swarm.head, F.ring.turn);
}

/** You look straight at it, and it slips aside. Not always. @param {Fly} fly @param {Swarm} swarm @param {number} now */
function dodge(fly, swarm, now) {
  const own = fly.data;
  own.shift *= 0.94;
  if (now < own.slip) return;
  const path = sub(add(own.at, UP, 0.4), swarm.head);
  if (dot(path, swarm.view) < length(path) * F.slip.edge) return;
  own.slip = now + between(F.slip.again);
  if (Math.random() > F.slip.chance) return;
  const side = Math.random() < 0.5 ? 1 : -1;
  const { x, z } = heading(swarm.head, own.at);
  own.shift += side * F.slip.shift;
  fly.entity.applyImpulse({ x: -z * side * F.slip.push, y: 0, z: x * side * F.slip.push });
}

/** Two that come too close shove each other. @param {Fly} fly @param {Swarm} swarm @param {number} now */
function jostle(fly, swarm, now) {
  const own = fly.data;
  const next = swarm.flock[(swarm.flock.indexOf(fly) + 1) % swarm.flock.length];
  if (next === fly || next.doing || now < own.quarrel || length(sub(next.data.at, own.at)) > F.bump.near) return;
  own.quarrel = next.data.quarrel = now + F.bump.again;
  const { x, z } = heading(next.data.at, own.at);
  safely(() => next.entity.applyImpulse({ x: -x * F.bump.push, y: 0, z: -z * F.bump.push }));
  fly.entity.applyImpulse({ x: x * F.bump.push, y: 0.04, z: z * F.bump.push });
  jeer(swarm, fly);
}

/** There are others: into the ring, as soon as it sees the prey. Until then its goals bring it closer. @param {Fly} fly @param {Swarm} swarm @param {number} now */
function takePlace(fly, swarm, now) {
  const { entity, data: own } = fly;
  if (now < own.free) return;
  // Only its pose has timed out: it never left the ring.
  if (now - own.ringed > F.think * 2) {
    if (now < own.look) return;
    own.look = now + F.look;
    if (!canSee(entity.dimension, add(own.at, UP, EYES), swarm.head)) return;
    own.blind = own.stuck = 0;
    own.tight = 1;
  }
  own.rise = entity.getVelocity().y;
  own.scared = false;
  own.renew = now + F.renew;
  entity.triggerEvent("jjk:circle");
}

// ---------------------------------------------------------------- the dive

/** @param {Fly} fly @param {Swarm} swarm @param {number} now */
function dive(fly, swarm, now) {
  const D = F.dive;
  const { entity, data: own } = fly;
  const { dimension } = entity;
  const { prey } = swarm;
  const windup = D.windup[isWatched(prey, own.at) ? 0 : 1];
  /** @type {Set<string>} */
  const bitten = new Set();
  let goal = prey.location;
  let way = UP;
  own.fell = false;
  swarm.divers.set(fly.id, now);
  swarm.dive = now + D.apart;
  // The clip `poise` is built around the wind-up: it rises a little, hangs there, and tips over at its end.
  hush(prey, windup + D.apart);

  act(fly, {
    name: "dive",
    event: "jjk:poise",
    steps: {
      0: () => {
        entity.clearVelocity();
        entity.applyImpulse({ x: 0, y: 0.09, z: 0 });
        fx.whine(dimension, add(own.at, UP, EYES));
      },
      [`1-${windup - 1}`]: (tick) => {
        const at = entity.location;
        if (!isPrey(prey) || prey.dimension.id !== dimension.id || flat(prey.location, at) > D.from[1] + 3) {
          breakOff(fly);
          return;
        }
        entity.applyImpulse(times(entity.getVelocity(), -0.5));
        if (tick > windup - D.lock) return;
        goal = prey.location;
        face(entity, at, add(goal, UP, 1), 30);
        if (tick < windup - D.lock) return;
        goal = { ...goal, y: floorUnder(dimension, goal, 4)?.at.y ?? goal.y };
        fx.mark(dimension, goal, D.reach + BODY, D.lock + Math.ceil(length(sub(goal, at)) / D.speed));
      },
      [windup]: () => {
        way = unit(sub(goal, entity.location));
        entity.triggerEvent("jjk:dive");
        entity.applyImpulse(sub(times(way, D.speed), entity.getVelocity()));
        fx.dive(dimension, bodyCentre(entity), way);
      },
      [`${windup + 1}-${windup + D.longest}`]: (tick) => {
        const at = entity.location;
        const velocity = entity.getVelocity();
        const left = dot(sub(goal, at), way);
        own.at = at;
        if (left < D.halt && prey.isValid && getState(prey).infinity) {
          fall(fly, swarm);
          return;
        }
        let bit = false;
        for (const victim of left < 2.4 ? victimsNear(dimension, at, D.reach, 1.8) : []) {
          if (bitten.has(victim.id)) continue;
          bitten.add(victim.id);
          if (!strike(entity, victim, D.damage, { push: D.push, lift: D.lift })) continue;
          bit = true;
          fx.nip(dimension, bodyCentre(victim));
        }
        if (bit) {
          // Teeth, and up again on the other side.
          own.loose = system.currentTick + F.loose / 2;
          breakOff(fly);
          play(fly, "snap");
          entity.clearVelocity();
          entity.applyImpulse({ x: way.x * D.on, y: D.up, z: way.z * D.on });
          jeer(swarm, bystander(swarm, fly));
        } else if (left < 0.3 || (tick > windup + 2 && length(velocity) < D.speed * 0.3)) {
          fall(fly, swarm);
        } else {
          entity.applyImpulse(sub(times(way, D.speed), velocity));
          if (tick % 2 === 0) fx.trail(dimension, bodyCentre(entity), way);
        }
      },
    },
    length: windup + D.longest,
    rest: D.rest,
    stop: () => {
      swarm.divers.delete(fly.id);
      const pause = D.pause[Math.min(swarm.flock.length, D.pause.length - 1)];
      swarm.dive = Math.max(swarm.dive, system.currentTick + pause * between([0.8, 1.2]));
      if (!own.mute && !own.fell && isAlive(entity)) entity.triggerEvent("jjk:circle");
    },
  });
}

/** It missed, or somebody hit it on the way: down it goes, and lies there for a second. @param {Fly} fly @param {Swarm} swarm */
function fall(fly, swarm) {
  const { entity, data: own } = fly;
  const { dimension } = entity;
  const ground = floorUnder(dimension, entity.location, 6)?.at.y ?? entity.location.y;
  let down = false;
  own.fell = true;
  // The clip `dizzy` is built around these moments: on the ground by tick 12 at the latest, stars from tick 6, up again 3 before the end.
  act(fly, {
    name: "dizzy",
    event: "jjk:dizzy",
    steps: {
      0: () => entity.clearVelocity(),
      "0-12": (tick) => {
        if (down) return;
        const at = entity.location;
        down = at.y < ground + 0.35 || tick === 12;
        if (down) fx.crash(dimension, at);
        else entity.applyImpulse({ x: 0, y: -0.09, z: 0 });
      },
      6: () => fx.daze(dimension, add(entity.location, UP, 0.95)),
      [F.dive.dizzy - 3]: () => entity.applyImpulse({ x: 0, y: 0.14, z: 0 }),
    },
    length: F.dive.dizzy,
    rest: F.dive.rest,
    stop: () => {
      if (!own.mute && isAlive(entity)) entity.triggerEvent("jjk:circle");
    },
  });
  jeer(swarm, bystander(swarm, fly));
}

// ---------------------------------------------------------------- losses

/** One is hit, and the ones next to it jump. @param {Swarm} swarm @param {Fly} fly @param {number} now */
function startle(swarm, fly, now) {
  for (const mate of swarm.flock) {
    if (mate === fly || mate.doing || !mate.entity.isValid || length(sub(mate.data.at, fly.data.at)) > F.startle.reach || moodOf(mate) !== MOOD.circling) continue;
    const { x, z } = heading(fly.data.at, mate.data.at);
    mate.data.loose = now + F.loose / 2;
    mate.entity.applyImpulse({ x: x * F.startle.push, y: 0.06, z: z * F.startle.push });
  }
}

/** One has died: the ring bursts apart, and gathers again smaller and lower. @param {Swarm} swarm @param {Vector3} from @param {number} now */
function shatter(swarm, from, now) {
  const B = F.burst;
  const { flock } = swarm;
  const calm = now + between(B.calm);
  swarm.dive = Math.max(swarm.dive, calm);
  swarm.spit = Math.max(swarm.spit, calm);
  swarm.nerve = Math.max(B.least, swarm.nerve - B.nerve);
  if (flock.length === 1) {
    flee(flock[0], swarm, now);
    return;
  }
  if (flock.length > 1) fx.burst(swarm.prey.dimension, add(swarm.at, UP, F.ring.height[0]));
  for (const mate of flock) {
    if (!mate.entity.isValid || isDoing(mate, "dizzy")) continue;
    stopShort(mate);
    const own = mate.data;
    const away = unit(add(heading(from, own.at), heading(swarm.at, own.at)));
    own.regroup = now + between(B.back);
    own.loose = now + F.loose;
    mate.entity.triggerEvent("jjk:scatter");
    mate.entity.applyImpulse({ x: away.x * B.push, y: B.lift * (0.5 + Math.random()), z: away.z * B.push });
  }
}

/** The last one left. @param {Fly} fly @param {Swarm} swarm @param {number} now */
function flee(fly, swarm, now) {
  const { entity, data: own } = fly;
  if (!entity.isValid) return;
  stopShort(fly);
  own.scared = true;
  own.watched = now;
  own.loose = now + F.loose;
  const { x, z } = heading(swarm.at, own.at);
  entity.triggerEvent("jjk:flee");
  entity.applyImpulse({ x: x * F.burst.push, y: F.burst.lift, z: z * F.burst.push });
  fx.scream(entity.dimension, add(own.at, UP, EYES));
}

/** Away from the prey, as far as `far`. @param {Fly} fly @param {Swarm} swarm @param {number} far @param {number} now */
function run(fly, swarm, far, now) {
  const { entity, data: own } = fly;
  if (now < own.loose || flat(own.at, swarm.at) > far) return;
  const way = heading(swarm.at, own.at);
  const goal = add(add(own.at, way, 4), UP, 0.5);
  steer(fly, goal, F.flee.speed, F.stream.nudge, now);
  face(entity, own.at, goal, 90);
}

/** As far away as it gets, until there are others, or until you have had your back to it for long. @param {Fly} fly @param {Swarm} swarm @param {number} mood @param {number} now */
function cower(fly, swarm, mood, now) {
  const { entity, data: own } = fly;
  if (isWatched(swarm.prey, own.at, 0.3)) own.watched = now;
  if (now - own.watched > F.flee.back) {
    own.scared = false;
    if (mood === MOOD.fleeing) entity.triggerEvent("jjk:shy");
  } else if (mood <= MOOD.angry) {
    entity.triggerEvent("jjk:flee");
  } else if (mood === MOOD.fleeing) {
    run(fly, swarm, F.flee.far, now);
  }
}

// ---------------------------------------------------------------- a thought

/** @param {Fly} fly @param {number} now */
function ponder(fly, now) {
  const { entity, data: own } = fly;
  if (own.dead || now < own.born + F.settle) return;
  const mood = moodOf(fly);
  own.at = entity.location;
  if (mood === MOOD.fading) {
    leave(fly);
    return;
  }
  if (own.swarm && !own.swarm.prey.isValid) {
    disband(own.swarm);
    return;
  }
  const swarm = own.swarm ?? join(fly, mood, now);
  if (!swarm) {
    if (mood > MOOD.choking && mood !== MOOD.shy && !fly.doing) letGo(fly); // nobody left to circle
    return;
  }
  tend(swarm, now);
  if (own.swarm !== swarm) return;
  if (swarm.prey.dimension.id !== entity.dimension.id || length(sub(swarm.at, own.at)) > F.leash) {
    leave(fly);
    letGo(fly);
    return;
  }
  if (fly.doing) return;
  const alone = swarm.flock.length < 2;
  if (!alone) own.company = now;
  if (mood === MOOD.scattering) {
    if (own.regroup && now >= own.regroup) {
      own.regroup = 0;
      entity.triggerEvent("jjk:regroup");
    } else if (own.regroup) {
      run(fly, swarm, F.flee.far, now);
    }
  } else if (alone && own.scared) {
    cower(fly, swarm, mood, now);
  } else if (alone) {
    // Without company it only keeps its distance and spits; the goals of the entity file see to that.
    if (mood === MOOD.circling || (mood <= MOOD.angry && now - own.company > F.alone)) entity.triggerEvent("jjk:shy");
  } else if (mood === MOOD.circling) {
    circle(fly, swarm, now);
  } else if (mood <= MOOD.angry || mood === MOOD.shy || mood === MOOD.fleeing) {
    takePlace(fly, swarm, now);
  }
}

export function registerFlyhead() {
  think(FLYHEAD, {
    every: F.think,
    /** @returns {Own} */
    start(entity) {
      const now = system.currentTick;
      return {
        born: now, swarm: undefined, at: entity.location, beat: Math.random(), shift: 0, wide: 0, tight: 1, hop: 0, loose: 0, free: 0, stuck: 0, blind: 0, look: 0, sight: 0, lamp: 0,
        renew: 0, ringed: -99, rise: 0, heavy: false, slip: 0, quarrel: 0, regroup: 0, company: now, scared: false, watched: 0, fell: false, mute: false, dead: false,
      };
    },
    step() {},
    always: ponder,
    /** A blow on the way down, or while it hangs there and whines, knocks it out of the air. */
    hurt(fly) {
      const now = system.currentTick;
      const { swarm } = fly.data;
      fly.data.loose = now + F.loose;
      if (!swarm) return;
      if (isDoing(fly, "dive")) fall(fly, swarm);
      startle(swarm, fly, now);
    },
    /** A Black Flash close by: it breaks off and flees for a moment. */
    flinch(fly, from) {
      const { entity } = fly;
      const x = entity.location.x - from.x;
      const z = entity.location.z - from.z;
      const away = Math.max(0.5, Math.hypot(x, z));
      stopShort(fly);
      fly.data.loose = system.currentTick + F.loose;
      fly.data.regroup = 0;
      entity.triggerEvent("jjk:scatter");
      entity.applyKnockback({ x: (x / away) * F.flinch.push, z: (z / away) * F.flinch.push }, F.flinch.lift);
    },
    die(fly) {
      const { swarm, at } = fly.data;
      fly.data.dead = true;
      if (!swarm) return;
      leave(fly);
      safely(() => shatter(swarm, at, system.currentTick));
    },
    end(fly) {
      leave(fly);
      if (mindsOf(FLYHEAD).length > 0) return;
      swarms.clear();
      crowds.clear();
    },
  });
}

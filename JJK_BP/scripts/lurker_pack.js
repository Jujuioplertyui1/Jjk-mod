/**
 * How Lurkers hunt together: who shows itself, who works round to your back, and whose turn it is to strike.
 * All of it follows from the minds that are awake right now. Nothing is saved, and a hunt without hunters is forgotten.
 */
import { facing, heading, mindsOf } from "./brain.js";
import { LURKER } from "./config.js";
import { between } from "./curses.js";

/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("./brain.js").Mind<import("./lurker.js").Memory>} Lurker */
/** @typedef {"step" | "jump" | "shield"} Dodge how the prey got out of a strike */
/** @typedef {"" | "pounce" | "claw" | "under" | "feint" | "leave"} Order what the pack wants from one of them */

/**
 * @typedef {object} Hunt
 * @property {Player} prey
 * @property {string} face the one that shows itself
 * @property {number} size how many take part
 * @property {number} fallen how many of them have died
 * @property {number} yaw where the prey looked when the parts were dealt
 * @property {boolean} stale the parts have to be dealt again
 * @property {number} planAt
 * @property {number} partUntil a Lurker on its own changes over to the other part then
 * @property {number} partSince
 * @property {number} lit ticks the prey has been standing in the light
 * @property {number} openAt no strike before this tick
 * @property {number} struckAt when the last one began
 * @property {number} callAt nobody calls before this tick
 * @property {Record<Dodge, number>} dodged
 */

export const TYPE = "jjk:lurker";
/** Ticks between two looks at the whole hunt, by whoever of the pack thinks first. */
const PLAN_EVERY = 10;
/** Actions that keep everybody else waiting. */
const STRIKES = new Set(["pounce", "claw", "under", "erupt"]);
/** Ways of moving: they may be left at any moment for something better. */
export const LED = new Set(["stalk", "freeze", "circle", "retreat", "hunt"]);
export const BEHIND = 100; // degrees off the middle of its view: from here on the prey does not see it coming
const KEPT = 40; // degrees by which another one has to be better placed to take over as the face
const WEARY = 200; // degrees a badly hurt one counts as worse placed
const LEVEL = 1.6; // blocks up or down that still count as the same floor
const ABOVE = 4.5; // from up there it can still drop onto somebody
/** Where the others wait, in degrees off the prey's view, by how many they are. */
const POSTS = [[], [165], [130, -130], [130, -130, 180]];

/** @type {Map<string, Hunt>} */
const hunts = new Map();

/** @param {Entity} entity share of its health that is left */
export function shareOf(entity) {
  const health = entity.getComponent("minecraft:health");
  return health ? health.currentValue / health.effectiveMax : 0;
}

/** @param {number} degrees the same turn between -180 and 180 */
export const wrap = (degrees) => ((((degrees + 180) % 360) + 360) % 360) - 180;

/**
 * Where somebody stands as the prey sees them: `angle` is how many degrees off the middle of its view (positive = to its right,
 * 180 = right behind it), `out` points from the prey to them, `far` is measured flat, `up` is how much higher they stand.
 * @param {Entity} entity @param {Entity} prey
 */
export function bearing(entity, prey) {
  const a = entity.location;
  const b = prey.location;
  const out = heading(b, a);
  const view = facing(prey);
  const angle = (Math.atan2(view.x * out.z - view.z * out.x, view.x * out.x + view.z * out.z) * 180) / Math.PI;
  return { out, angle, far: Math.hypot(a.x - b.x, a.z - b.z), up: a.y - b.y };
}

/** Everybody who hunts this player and is close enough to take part. @param {Player} prey @returns {Lurker[]} */
export function packOf(prey) {
  return mindsOf(TYPE).filter(({ entity, data }) => data?.prey?.id === prey.id && data.mood > 0 && entity.dimension.id === prey.dimension.id && bearing(entity, prey).far <= LURKER.pack);
}

/** @param {Lurker} mind */
const isStriking = (mind) => mind.data.order !== "" || (STRIKES.has(mind.doing?.action.name ?? "") && !mind.data.over);

/** @param {Lurker} mind @param {number} now */
const isFree = (mind, now) => now >= mind.restUntil && now >= mind.data.reel && LED.has(mind.doing?.action.name ?? "");

/**
 * The hunt for this player, looked at again every few ticks: the parts are dealt when something has changed, and somebody may get the order to strike.
 * @param {Player} prey @param {number} now @returns {Hunt}
 */
export function planFor(prey, now) {
  let hunt = hunts.get(prey.id);
  if (!hunt) {
    hunt = {
      prey, face: "", size: 0, fallen: 0, yaw: 0, stale: true, planAt: 0, partUntil: 0, partSince: now, lit: 0,
      openAt: 0, struckAt: now, callAt: 0, dodged: { step: 0, jump: 0, shield: 0 },
    };
    hunts.set(prey.id, hunt);
  }
  hunt.prey = prey; // a player who died and came back is a new object
  if (now < hunt.planAt) return hunt;
  hunt.planAt = now + PLAN_EVERY;
  const pack = packOf(prey);
  const { y: yaw } = prey.getRotation();
  hunt.lit = prey.dimension.getLightLevel(prey.location) > LURKER.light ? hunt.lit + PLAN_EVERY : 0;
  const lost = pack.length < hunt.size && hunt.fallen > 0;
  if (hunt.stale || pack.length !== hunt.size || Math.abs(wrap(yaw - hunt.yaw)) > LURKER.turned || !pack.some(({ id }) => id === hunt.face)) deal(hunt, pack, yaw);
  if (pack.length === 1) playBoth(hunt, pack[0], now, lost);
  strikeNext(hunt, pack, now);
  return hunt;
}

/** The one most in the middle of the prey's view is the face, but nobody who is badly hurt. The others share the sides. @param {Hunt} hunt @param {Lurker[]} pack @param {number} yaw */
function deal(hunt, pack, yaw) {
  hunt.stale = false;
  hunt.size = pack.length;
  hunt.yaw = yaw;
  const placed = pack
    .map((mind) => {
      const { angle } = bearing(mind.entity, hunt.prey);
      const hurt = shareOf(mind.entity) < LURKER.flee.weary ? WEARY : 0;
      return { mind, angle, off: Math.abs(angle) + hurt - (mind.id === hunt.face ? KEPT : 0) };
    })
    .sort((a, b) => a.off - b.off);
  const [first, ...others] = placed;
  hunt.face = first?.mind.id ?? "";
  if (first && pack.length > 1) first.mind.data.role = "face";
  // Each goes on round the side it is on already, and never two of them the same way.
  others.sort((a, b) => b.angle - a.angle);
  const posts = [...(POSTS[Math.min(others.length, POSTS.length - 1)] ?? [])].sort((a, b) => b - a);
  others.forEach(({ mind, angle }, i) => {
    const post = posts[i % posts.length];
    mind.data.role = "flank";
    mind.data.post = others.length === 1 && angle < 0 ? -post : post;
    mind.data.side = mind.data.post < 0 ? -1 : 1;
  });
}

/** On its own it plays both parts, one after the other. The last of a pack may have had enough. @param {Hunt} hunt @param {Lurker} mind @param {number} now @param {boolean} lost */
function playBoth(hunt, mind, now, lost) {
  if (lost) {
    hunt.fallen = 0;
    if (shareOf(mind.entity) < LURKER.flee.weary && Math.random() < LURKER.flee.forGood && LED.has(mind.doing?.action.name ?? "")) mind.data.order = "leave";
  }
  if (now < hunt.partUntil) return;
  const shows = mind.data.role !== "face";
  mind.data.role = shows ? "face" : "flank";
  mind.data.post = mind.data.side * POSTS[1][0];
  const [least, most] = shows ? LURKER.alone.shows : LURKER.alone.hides;
  hunt.partSince = now;
  hunt.partUntil = now + between(least, most);
}

/** One strike at a time; two only when the prey is down to half of its health, and even then never two at the same moment. @param {Hunt} hunt @param {Lurker[]} pack @param {number} now */
function strikeNext(hunt, pack, now) {
  if (!mayStrike(hunt, pack, now)) return;
  /** @type {{ mind: Lurker, order: Order, worth: number } | undefined} */
  let best;
  for (const mind of pack) {
    const offer = isFree(mind, now) ? offerOf(hunt, mind, now, pack.length === 1) : undefined;
    if (offer && offer.worth > (best?.worth ?? 0)) best = { mind, ...offer };
  }
  if (!best) return;
  best.mind.data.order = best.order;
  hunt.openAt = now + LURKER.apart;
  // While they look at the face, nobody looks behind them.
  const face = pack.find(({ id }) => id === hunt.face);
  if (face && face !== best.mind && best.order !== "claw" && isFree(face, now) && Math.random() < LURKER.face.cover) face.data.order = "feint";
}

/** @param {Hunt} hunt @param {Lurker[]} pack @param {number} now */
function mayStrike(hunt, pack, now) {
  const atOnce = shareOf(hunt.prey) <= 0.5 ? 2 : 1; // half of the health, as in LURKER.gap
  return now >= hunt.openAt && hunt.lit === 0 && pack.filter(isStriking).length < atOnce;
}

/** What one of them could do from where it stands, and what that is worth: from behind, near, unseen. @param {Hunt} hunt @param {Lurker} mind @param {number} now @param {boolean} alone @returns {{ order: Order, worth: number } | undefined} */
function offerOf(hunt, mind, now, alone) {
  const me = mind.data;
  const { angle, far, up } = bearing(mind.entity, hunt.prey);
  const behind = Math.abs(angle) >= BEHIND;
  if (far <= LURKER.claw.reach && Math.abs(up) < LEVEL) return { order: "claw", worth: 4 };
  if (hunt.dodged.shield >= LURKER.learn && !behind) return undefined; // it has learned that the front is shut
  const tried = alone && me.role === "flank" && now - hunt.partSince > LURKER.alone.tries;
  const dares = me.eager || tried || (me.role === "face" && !alone && now - hunt.struckAt > LURKER.face.dare);
  const deep = now >= me.digAt && far >= LURKER.burrow.least && far <= LURKER.burrow.far && Math.abs(up) < LEVEL;
  if (!behind && !dares) return undefined;
  if (far >= LURKER.pounce.least && far <= LURKER.pounce.most && up > -LEVEL && up < ABOVE && (behind || !deep)) {
    return { order: "pounce", worth: 1 + Math.abs(angle) / 90 - far / LURKER.pounce.most + (me.stared > 0 ? 0 : 0.5) };
  }
  // It cannot get to your back above the ground, so it tries below.
  return dares && deep ? { order: "under", worth: 1 } : undefined;
}

// ---------------------------------------------------------------- what the body reports back

/** May this one strike right now, without having been told to? For the leap straight out of hiding. @param {Player} prey @param {number} now */
export function isOpenFor(prey, now) {
  return mayStrike(planFor(prey, now), packOf(prey), now);
}

/** @param {string} preyId @param {number} now */
export function strikeBegins(preyId, now) {
  const hunt = hunts.get(preyId);
  if (!hunt) return;
  hunt.struckAt = now;
  hunt.openAt = Math.max(hunt.openAt, now + LURKER.apart);
}

/** @param {string} preyId @param {number} now */
export function strikeOver(preyId, now) {
  const hunt = hunts.get(preyId);
  if (!hunt) return;
  const [rule, weak] = LURKER.gap;
  hunt.openAt = Math.max(hunt.openAt, now + (hunt.prey.isValid && shareOf(hunt.prey) <= 0.5 ? weak : rule));
}

/** The parts are dealt again. While somebody beats one of them (`now`), the next one does not wait for long. @param {Player | undefined} prey @param {number} [now] */
export function upset(prey, now) {
  const hunt = prey && hunts.get(prey.id);
  if (!hunt) return;
  hunt.stale = true;
  if (now !== undefined && hunt.size > 1) hunt.openAt = Math.min(hunt.openAt, Math.max(now + LURKER.avenge, hunt.struckAt + LURKER.apart));
}

/** @param {Player | undefined} prey */
export function mourn(prey) {
  const hunt = prey && hunts.get(prey.id);
  if (!hunt) return;
  hunt.fallen++;
  hunt.stale = true;
}

/** @param {string} preyId @param {Dodge} how */
export function remember(preyId, how) {
  const hunt = hunts.get(preyId);
  if (hunt) hunt.dodged[how]++;
}

/**
 * The same answer twice, and the next strike is another one: after two steps aside it feints first and leaps later, to where the step ends;
 * after two jumps it leaps later and lower. What it has used up it has to learn again.
 * @param {string} preyId @returns {{ feint: boolean, late: boolean, low: boolean }}
 */
export function lesson(preyId) {
  const dodged = hunts.get(preyId)?.dodged;
  if (!dodged) return { feint: false, late: false, low: false };
  const step = dodged.step >= LURKER.learn;
  const jump = !step && dodged.jump >= LURKER.learn;
  if (step) dodged.step = 0;
  if (jump) dodged.jump = 0;
  return { feint: step, late: step || jump, low: jump };
}

/** Forgets every hunt nobody takes part in any more. */
export function sweep() {
  const wanted = new Set(mindsOf(TYPE).map(({ data }) => data?.prey?.id));
  for (const id of [...hunts.keys()]) if (!wanted.has(id)) hunts.delete(id);
}

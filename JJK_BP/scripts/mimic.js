/**
 * The Mimic: a curse that grew out of small lies. It sits there as a chest, in a village now and then as a villager, comes nearer while
 * nobody looks, and lives on people who reach for things. Caught early it is helpless; in a fight it cheats.
 * Walking and the plain bite are in the entity file (jjk:mood says what it is doing); this file decides everything else.
 */
import { ItemStack, Player, system, world } from "@minecraft/server";
import { act, breakOff, facing, glide, heading, isAlive, isBefore, isDoing, isPrey, isSeen, isWatched, mindOf, preyNear, strike, think, turnTo, victimsNear, yawOf } from "./brain.js";
import { MIMIC } from "./config.js";
import { addSpawner, between, findStage, isOpen, isRoomy } from "./curses.js";
import * as fx from "./mimic_fx.js";
import { add, bodyCentre, canSee, clearDistance, dot, length, safely, sub, times } from "./space.js";

/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("@minecraft/server").Dimension} Dimension */

/**
 * @typedef {object} Memory
 * @property {number} creepAt the next hop, if nobody looks
 * @property {number} seenAt the last time somebody looked at it, or it moved
 * @property {number} lightAt when it looks at the sky again
 * @property {Map<string, number>} backs who has their back to it, and since when
 * @property {number} sawPrey the last tick it saw somebody worth chasing
 * @property {number} leftAt when it gave up and walked off
 * @property {number} tongueAt not before this tick
 * @property {number} fullUntil no more emeralds before this tick
 * @property {Player | undefined} held whose hand it has
 * @property {Entity[]} copies the shells of the game that is running
 */
/** @typedef {import("./brain.js").Mind<Memory>} Mimic */

const TYPE = "jjk:mimic";
const SHELL = "jjk:mimic_shell";
/** The values of jjk:mood that this file asks for. The others belong to an attack, and an attack knows itself. */
const MOOD = { chest: 0, creeping: 1, awake: 3, leaving: 6 };
/** The four ways a chest can stand. */
const WAYS = [{ x: 0, y: 0, z: 1 }, { x: -1, y: 0, z: 0 }, { x: 0, y: 0, z: -1 }, { x: 1, y: 0, z: 0 }];
/** Where a copy may end up, seen from the real one. */
const ROUND = [[2, 0], [2, 2], [0, 2], [-2, 2], [-2, 0], [-2, -2], [0, -2], [2, -2]];
const UP = { x: 0, y: 0.5, z: 0 };
/** Its open body, in blocks above the ground: where the jaws meet, where the tongue flies, where the eyes sit in the lid. A villager bites from higher up. */
const HEIGHT = { jaws: 0.65, tongue: 0.8, eyes: 1, man: 0.95 };
/** What a villager can wear, as the client entity lists it: trades (0 is none) and lands, these in the order of the game's own mark_variant. */
const TRADES = 5;
const LANDS = 7;

/** @param {Entity} mimic */
const moodOf = (mimic) => Number(mimic.getProperty("jjk:mood") ?? 0);
/** @param {Entity} mimic */
const isMan = (mimic) => mimic.getProperty("jjk:guise") === 1;
/** It still passes for something else. @param {Entity} mimic */
const isDisguised = (mimic) => moodOf(mimic) <= MOOD.creeping;
/** The middle of a block's floor. @param {Vector3} at @returns {Vector3} */
const cell = ({ x, y, z }) => ({ x: Math.floor(x) + 0.5, y, z: Math.floor(z) + 0.5 });
/** @param {Vector3} a @param {Vector3} b */
const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
/** @param {readonly number[]} range */
const roll = ([least, most]) => Math.floor(between(least, most + 1));

// ---------------------------------------------------------------- sitting still

/** Exactly on the grid, square to the walls, as a chest stands. @param {Entity} mimic @param {Vector3} at @param {number} [yaw] */
function sit(mimic, at, yaw = Math.round(mimic.getRotation().y / 90) * 90) {
  mimic.teleport(at, { rotation: { x: 0, y: yaw }, keepVelocity: false });
}

/** In the middle of its block, and a chest also square to the walls. A villager may turn as he likes. @param {Entity} mimic */
function isInPlace(mimic) {
  const turns = mimic.getRotation().y / 90;
  return flat(cell(mimic.location), mimic.location) < 0.02 && (isMan(mimic) || Math.abs(turns - Math.round(turns)) < 0.01);
}

/** A body that stands square from its first tick on, whatever its own start made of it. @param {Dimension} dimension @param {string} type @param {Vector3} at @param {number} yaw */
function place(dimension, type, at, yaw) {
  const body = dimension.spawnEntity(type, at, { initialRotation: yaw });
  sit(body, at, yaw);
  return body;
}

/** Somebody has it on their screen. @param {Entity} mimic */
function isLookedAt(mimic) {
  const { eyes, edge } = MIMIC.creep;
  const middle = bodyCentre(mimic);
  return mimic.dimension.getPlayers({ location: mimic.location, maxDistance: eyes }).some((player) => isSeen(player, middle, edge));
}

/** Who has stood next to it with their back turned for long enough. @param {Mimic} mind @param {Player[]} near @param {number} now */
function careless({ entity, data }, near, now) {
  const { range, back, patience } = MIMIC.spring;
  const middle = bodyCentre(entity);
  /** @type {Map<string, number>} */
  const backs = new Map();
  for (const player of near) {
    if (flat(player.location, entity.location) <= range && !isWatched(player, middle, back)) backs.set(player.id, data.backs.get(player.id) ?? now);
  }
  data.backs = backs;
  return near.find(({ id }) => now - (backs.get(id) ?? now) >= patience);
}

/** The next block towards somebody, along the grid, if a chest could stand there. @param {Entity} mimic @param {Vector3} goal @returns {Vector3 | undefined} */
function nextCell({ dimension, location }, goal) {
  const x = goal.x - location.x;
  const z = goal.z - location.z;
  const steps = Math.abs(x) > Math.abs(z) ? [[Math.sign(x), 0], [0, Math.sign(z)]] : [[0, Math.sign(z)], [Math.sign(x), 0]];
  return steps
    .map(([dx, dz]) => cell({ x: location.x + dx, y: location.y, z: location.z + dz }))
    .find((at) => flat(at, location) > 0.5 && isRoomy(dimension, at, 0, 2) && victimsNear(dimension, at, 0.4).length === 0);
}

/** One block nearer. The moment somebody looks it is a chest again, on the nearer of the two blocks. @param {Mimic} mind @param {Vector3} to */
function creep(mind, to) {
  const { entity, data } = mind;
  const { dimension, location: from } = entity;
  const { ticks } = MIMIC.creep;
  act(mind, {
    name: "creep",
    event: "jjk:shuffle",
    steps: {
      0: () => fx.scrape(dimension, from),
      [`1-${ticks}`]: (tick) => {
        if (isLookedAt(entity)) breakOff(mind);
        else sit(entity, add(from, times(sub(to, from), tick / ticks)));
      },
    },
    length: ticks,
    stop() {
      if (!isAlive(entity)) return;
      sit(entity, flat(entity.location, from) < flat(entity.location, to) ? from : to);
      data.seenAt = system.currentTick;
      entity.triggerEvent("jjk:settle");
    },
  });
}

/** Under open sky by day. In a cave it waits. @param {Entity} mimic */
function isInDaylight({ dimension, location }) {
  return dimension.id === "minecraft:overworld" && dimension.getSkyLightLevel(add(location, UP)) > MIMIC.day.sky;
}

/**
 * A chest that is sure nobody looks lifts its lid by two fingers and looks out. Whoever turns round just sees it shut, or only hears it.
 * @param {Mimic} mind @param {boolean} isCompany somebody is near @param {number} now
 */
function peer({ entity, data }, isCompany, now) {
  if (isMan(entity)) return;
  const isSafe = isCompany && !isLookedAt(entity);
  if (!isSafe) data.seenAt = now;
  const dares = isSafe && now - data.seenAt >= MIMIC.peek.after;
  if (dares === (entity.getProperty("jjk:peek") === 1)) return;
  entity.setProperty("jjk:peek", dares ? 1 : 0);
  if (!dares) fx.tock(entity.dimension, entity.location);
}

/** @param {Mimic} mind @param {number} now */
function lurk(mind, now) {
  const { entity, data } = mind;
  const treat = findTreat(mind, now);
  if (treat) {
    lick(mind, treat);
    return;
  }
  const near = preyNear(entity, MIMIC.creep.far);
  const prey = careless(mind, near, now);
  if (prey) {
    spring(mind, prey);
    return;
  }
  if (now >= data.lightAt) {
    data.lightAt = now + MIMIC.day.every;
    if (isInDaylight(entity) && !isLookedAt(entity)) {
      fx.fade(entity.dimension, entity.location);
      entity.triggerEvent("jjk:fade");
      return;
    }
  }
  peer(mind, near.length > 0, now);
  if (now < data.creepAt || near.length === 0) return;
  if (isLookedAt(entity)) {
    data.creepAt = now + MIMIC.creep.shy;
    return;
  }
  data.creepAt = now + between(MIMIC.creep.every[0], MIMIC.creep.every[1]);
  const home = cell(entity.location);
  if (!isInPlace(entity)) sit(entity, home); // something moved it
  else if (flat(near[0].location, home) > MIMIC.creep.near) {
    const to = nextCell(entity, near[0].location);
    if (to) creep(mind, to);
  }
}

// ---------------------------------------------------------------- caught, or catching

/** Wide open, and after somebody. @param {Mimic} mind */
function wake(mind) {
  if (!isAlive(mind.entity)) return;
  const now = system.currentTick;
  mind.data.sawPrey = now;
  mind.data.tongueAt = Math.max(mind.data.tongueAt, now + MIMIC.tongue.rest);
  mind.entity.triggerEvent("jjk:wake");
}

/** The mask comes off. @param {Entity} mimic */
function unmask(mimic) {
  if (isMan(mimic)) fx.unmask(mimic.dimension, mimic.location);
}

/** Whoever stands before the open jaws when they shut. @param {Entity} mimic @param {{ damage: number, reach: number, arc: number, push: number, lift: number }} bite */
function chomp(mimic, { damage, reach, arc, push, lift }) {
  const { dimension, location } = mimic;
  fx.jaws(dimension, add(location, { ...times(facing(mimic), 1.1), y: isMan(mimic) ? HEIGHT.man : HEIGHT.jaws }));
  for (const victim of victimsNear(dimension, location, reach)) {
    if (isBefore(mimic, victim.location, arc)) strike(mimic, victim, damage, { push, lift });
  }
}

/** The lid creaks open behind somebody's back, and then it bites. The creak is the warning. @param {Mimic} mind @param {Player} prey */
function spring(mind, prey) {
  const { entity } = mind;
  const { creak, turn, hit, rest, length: ticks } = MIMIC.spring;
  act(mind, {
    name: "spring",
    event: "jjk:spring",
    steps: {
      0: () => fx.creak(entity.dimension, entity.location),
      [`1-${creak}`]: () => prey.isValid && turnTo(entity, prey.location, turn),
      [creak]: () => unmask(entity),
      [hit]: () => chomp(entity, MIMIC.spring),
    },
    length: ticks,
    rest,
    stop: (finished) => finished && wake(mind),
  });
}

/** @param {Mimic} mind */
function letGo({ data }) {
  const { held } = data;
  data.held = undefined;
  if (held?.isValid) safely(() => held.removeEffect("slowness"));
}

/** Somebody opened it. The lid falls shut on their hand and holds it for a moment: they are slow, never bound. @param {Mimic} mind @param {Player} player */
function grip(mind, player) {
  const { entity, data } = mind;
  const { dimension } = entity;
  const { hit, damage, reach, hold, slow, growl, rest, length: ticks } = MIMIC.grip;
  const isNear = () => player.isValid && player.dimension.id === dimension.id && flat(player.location, entity.location) <= reach;
  unmask(entity);
  act(mind, {
    name: "grip",
    event: "jjk:snap",
    steps: {
      0: () => turnTo(entity, player.location),
      [hit]: () => {
        fx.jaws(dimension, add(entity.location, UP), 0.8);
        if (!isPrey(player) || !isNear() || !strike(entity, player, damage)) return;
        data.held = player;
        player.addEffect("slowness", hold, { amplifier: slow, showParticles: false });
      },
      [`${hit + 1}-${hit + hold}`]: (tick) => {
        if (!data.held) return;
        if (!isNear()) letGo(mind);
        else if (tick % growl === 0) fx.worry(dimension, entity.location);
      },
      [hit + hold + 1]: () => letGo(mind),
    },
    length: ticks,
    rest,
    stop(finished) {
      letGo(mind);
      if (finished) wake(mind);
    },
  });
}

/** The act is over: it shrieks, lands on its lid and rocks there like a beetle. Every blow counts half again meanwhile. @param {Mimic} mind */
function found(mind) {
  const { entity } = mind;
  const { dimension } = entity;
  const { land, flail, rest, length: ticks } = MIMIC.caught;
  unmask(entity);
  act(mind, {
    name: "found",
    event: "jjk:found",
    steps: {
      0: () => fx.shriek(dimension, entity.location),
      [land]: () => fx.thump(dimension, entity.location),
      [`${flail[0]}-${flail[1]}`]: (tick) => tick % 8 === 0 && fx.flail(dimension, entity.location),
    },
    length: ticks,
    rest,
    stop: (finished) => finished && wake(mind),
  });
}

/** An emerald on the ground, close enough to smell. @param {Mimic} mind @param {number} now @returns {Entity | undefined} */
function findTreat({ entity, data }, now) {
  if (now < data.fullUntil) return undefined;
  return entity.dimension
    .getEntities({ type: "minecraft:item", location: entity.location, maxDistance: MIMIC.treat.range })
    .find((item) => item.getComponent("minecraft:item")?.itemStack.typeId === "minecraft:emerald");
}

/** One of them goes down, the rest stays where it lies. @param {Entity} mimic @param {Entity} item */
function swallow(mimic, item) {
  if (!item.isValid || length(sub(item.location, mimic.location)) > MIMIC.treat.range + 1.5) return false;
  const { location, dimension } = item;
  const amount = item.getComponent("minecraft:item")?.itemStack.amount ?? 1;
  item.remove();
  if (amount > 1) dimension.spawnItem(new ItemStack("minecraft:emerald", amount - 1), location);
  mimic.setProperty("jjk:purse", Math.min(MIMIC.treat.purse, Number(mimic.getProperty("jjk:purse") ?? 0) + 1));
  fx.gulp(dimension, location, mimic.location);
  return true;
}

/** It cannot leave it alone, and it goes down the wrong way. @param {Mimic} mind @param {Entity} item */
function lick(mind, item) {
  const { entity, data } = mind;
  const { dimension } = entity;
  const { swallow: at, cough, rest, again, length: ticks } = MIMIC.treat;
  unmask(entity);
  act(mind, {
    name: "lick",
    event: "jjk:choke",
    steps: {
      0: () => {
        turnTo(entity, item.location);
        fx.creak(dimension, entity.location);
      },
      [at]: () => {
        if (swallow(entity, item)) {
          data.fullUntil = system.currentTick + again;
          return;
        }
        breakOff(mind); // somebody was faster
        wake(mind);
      },
      [`${cough[0]}-${cough[1]}`]: (tick) => tick % 9 === 0 && fx.cough(dimension, entity.location, facing(entity)),
    },
    length: ticks,
    rest,
    stop: (finished) => finished && wake(mind),
  });
}

// ---------------------------------------------------------------- the fight

/** The first body in the lane, and how far away it is. @param {Entity} mimic @param {Vector3} way @param {number} far */
function firstInLane({ dimension, location }, way, far) {
  const { width, height } = MIMIC.tongue;
  /** @type {{ victim: Entity, along: number } | undefined} */
  let first;
  for (const victim of victimsNear(dimension, add(location, times(way, far / 2)), far / 2 + 1, height)) {
    const path = sub(victim.location, location);
    const along = dot(path, way);
    const half = victim.getAABB().extent.x;
    if (along < 0.3 || along - half > far || Math.abs(path.x * way.z - path.z * way.x) > width / 2 + half) continue;
    if (!first || along < first.along) first = { victim, along };
  }
  return first;
}

/** It swells and takes aim, the tongue shoots down the lane and pulls the first body in it to the jaws, and the jaws shut. @param {Mimic} mind @param {Player} prey */
function lash(mind, prey) {
  const { entity, data } = mind;
  const { dimension, location } = entity;
  const T = MIMIC.tongue;
  const way = heading(location, prey.location);
  const far = clearDistance(dimension, add(location, { x: 0, y: HEIGHT.tongue, z: 0 }), way, T.far);
  const mouth = add(location, times(way, T.jaws.ahead));
  const hold = () => entity.setRotation({ x: 0, y: yawOf(way) }); // the lane was promised, so it keeps to it
  data.tongueAt = system.currentTick + T.length + between(T.every[0], T.every[1]);
  act(mind, {
    name: "tongue",
    event: "jjk:tongue",
    steps: {
      0: () => {
        entity.setProperty("jjk:reach", far);
        fx.aim(dimension, location, way, far, T.width, T.hit);
      },
      [`0-${T.jaws.hit}`]: hold,
      [T.hit]: () => {
        const caught = firstInLane(entity, way, far);
        const reach = caught ? Math.min(far, caught.along) : far;
        entity.setProperty("jjk:reach", reach);
        fx.lash(dimension, location, way, reach, caught !== undefined);
        fx.trap(dimension, mouth, T.jaws.radius, T.jaws.hit - T.hit);
        if (!caught || !strike(entity, caught.victim, T.damage)) return;
        const pull = Math.max(0, caught.along - T.gap) * T.pull;
        safely(() => caught.victim.applyKnockback({ x: -way.x * pull, z: -way.z * pull }, T.lift));
      },
      [T.jaws.hit]: () => {
        const { radius, damage, push, lift } = T.jaws;
        fx.jaws(dimension, add(mouth, { x: 0, y: HEIGHT.jaws, z: 0 }), 1.2);
        for (const victim of victimsNear(dimension, mouth, radius)) strike(entity, victim, damage, { push, lift });
      },
    },
    length: T.length,
    stop: (finished) => finished && wake(mind),
  });
}

/** @param {Mimic} mind @param {number} now */
function fight(mind, now) {
  const { entity, data } = mind;
  const share = (entity.getComponent("minecraft:health")?.currentValue ?? 0) / MIMIC.health;
  const due = MIMIC.game.below.filter((line) => share < line).length;
  if (due > Number(entity.getProperty("jjk:tricks") ?? 0)) {
    entity.setProperty("jjk:tricks", due);
    if (hideAmongCopies(mind)) return;
  }
  const treat = findTreat(mind, now);
  if (treat) {
    lick(mind, treat);
    return;
  }
  const eyes = add(entity.location, { x: 0, y: HEIGHT.eyes, z: 0 });
  const prey = preyNear(entity, MIMIC.sight).find((player) => canSee(entity.dimension, eyes, bodyCentre(player)));
  if (prey) {
    data.sawPrey = now;
    const away = flat(prey.location, entity.location);
    const { near, far, height } = MIMIC.tongue;
    if (now >= data.tongueAt && away >= near && away <= far && Math.abs(prey.location.y - entity.location.y) <= height) lash(mind, prey);
  } else if (now - data.sawPrey > MIMIC.leave.after) {
    data.leftAt = now;
    entity.triggerEvent("jjk:leave");
  }
}

/** It walks off a few blocks, looks round, and there is a chest again. @param {Mimic} mind @param {number} now */
function sneakOff(mind, now) {
  const { entity, data } = mind;
  const { dimension, location } = entity;
  const { notice, walk, patience } = MIMIC.leave;
  if (preyNear(entity, notice).some((player) => canSee(dimension, add(location, UP), bodyCentre(player)))) {
    wake(mind);
    return;
  }
  const gone = now - data.leftAt;
  const home = cell(location);
  if (gone < walk || !isRoomy(dimension, home, 0, 2) || (gone < patience && isLookedAt(entity))) return;
  entity.triggerEvent("jjk:hide");
  sit(entity, home);
  data.seenAt = now;
  fx.slam(dimension, home);
  data.creepAt = now + between(MIMIC.creep.every[0], MIMIC.creep.every[1]);
}

// ---------------------------------------------------------------- the shell game

/** A copy goes to pieces, and bites once before it does if somebody hit it. @param {Entity} shell @param {Entity} [attacker] */
function crack(shell, attacker) {
  const mind = mindOf(shell);
  if (!mind) shell.remove(); // not one tick old yet
  if (!mind || isDoing(mind)) return;
  const { hit, damage, reach, fall, length: ticks } = MIMIC.shell;
  act(mind, {
    name: "crack",
    event: "jjk:crumble",
    steps: {
      [hit]: () => {
        if (!attacker?.isValid || !isPrey(attacker) || length(sub(attacker.location, shell.location)) > reach) return;
        fx.jaws(shell.dimension, add(shell.location, UP), 0.7);
        strike(shell, attacker, damage);
      },
      [fall]: () => fx.crumble(shell.dimension, shell.location),
      [ticks]: () => shell.remove(),
    },
    length: ticks,
  });
}

/** Two free places next to it, as far from each other as there are. @param {Entity} mimic @param {Vector3} home @returns {Vector3[]} */
function findPlaces({ dimension }, home) {
  const free = ROUND.map(([x, z]) => ({ x: home.x + x, y: home.y, z: home.z + z }))
    .filter((at) => isRoomy(dimension, at, 0, 2) && canSee(dimension, add(home, UP), add(at, UP)));
  /** @type {Vector3[]} */
  let best = [];
  for (const a of free) for (const b of free) if (a !== b && (best.length === 0 || flat(a, b) + Math.random() * 0.1 > flat(best[0], best[1]))) best = [a, b];
  return best;
}

/** On a bow from one place to another. @param {Vector3} from @param {Vector3} to @param {number} u 0 to 1 @returns {Vector3} */
function onBow(from, to, u) {
  const eased = u * u * (3 - 2 * u);
  const path = sub(to, from);
  const side = Math.sin(Math.PI * eased) * MIMIC.game.bow / Math.max(1, length(path));
  return { x: from.x + path.x * eased - path.z * side, y: from.y, z: from.z + path.z * eased + path.x * side };
}

/**
 * It slams shut, two copies slide out of it, and the three swap places. The real one breathes, and the lid lifts with it.
 * Whoever hits it now has it on its back; whoever hits a copy is bitten; if nobody dares, it comes out behind them.
 * @param {Mimic} mind @returns {boolean} there was room for it
 */
function hideAmongCopies(mind) {
  const { entity, data } = mind;
  const { dimension } = entity;
  const G = MIMIC.game;
  const home = cell(entity.location);
  const places = [home, ...findPlaces(entity, home)];
  if (places.length < 3 || !isRoomy(dimension, home, 0, 2)) return false;
  const yaw = Math.round(yawOf(facing(entity)) / 90) * 90;
  const start = Math.floor(Math.random() * 3);
  const still = G.split + G.mix;
  const round = G.mix / G.rounds;
  /** Which place body `i` is at after so many rounds; before the first all three are in the middle. @param {number} i @param {number} rounds */
  const placeOf = (i, rounds) => (rounds === 0 ? home : places[(start + i + rounds) % 3]);
  /** @param {(body: Entity, i: number) => void} what */
  const each = (what) => [entity, ...data.copies].forEach((body, i) => body.isValid && what(body, i));
  act(mind, {
    name: "game",
    event: "jjk:shut",
    steps: {
      0: () => sit(entity, home, yaw),
      [G.split]: () => {
        fx.slam(dimension, home);
        fx.shuffle(dimension, home);
        data.copies = [1, 2].map(() => place(dimension, SHELL, home, yaw));
      },
      [`${G.split + 1}-${still - 1}`]: (tick) => {
        const at = (tick - G.split) / round;
        const rounds = Math.floor(at);
        each((body, i) => {
          const next = onBow(placeOf(i, rounds), placeOf(i, rounds + 1), at - rounds);
          glide(body, heading(body.location, next), Math.min(G.speed, flat(body.location, next)));
          if (tick % 4 === i) fx.trail(dimension, body.location);
        });
      },
      [still]: () => each((body, i) => sit(body, placeOf(i, G.rounds), yaw)),
      [`${still + 1}-${still + G.sit - 1}`]: (tick) => (tick - G.breath.first) % G.breath.every === 0 && fx.breathe(dimension, entity.location),
      [still + G.sit]: () => ambush(mind),
    },
    length: still + G.sit + 1,
    stop(finished) {
      const { copies } = data;
      data.copies = [];
      for (const copy of copies) if (copy.isValid) crack(copy);
      if (finished) wake(mind);
    },
  });
  return true;
}

/** A place to come out of behind somebody. @param {Player} player @returns {Vector3 | undefined} */
function findBack(player) {
  const { dimension, location } = player;
  const [least, most] = MIMIC.game.behind;
  const view = player.getViewDirection();
  const back = heading(view, { x: 0, y: 0, z: 0 });
  for (const turn of [0, 0.6, -0.6, 1.2, -1.2]) {
    const way = { x: back.x * Math.cos(turn) - back.z * Math.sin(turn), y: 0, z: back.z * Math.cos(turn) + back.x * Math.sin(turn) };
    const at = cell(add({ ...location, y: Math.floor(location.y + 0.1) }, times(way, 2)));
    const away = flat(at, location);
    if (away >= least && away <= most && isRoomy(dimension, at, 0, 2) && canSee(dimension, bodyCentre(player), add(at, UP))) return at;
  }
  return undefined;
}

/** Nobody chose. @param {Mimic} mind */
function ambush(mind) {
  const { entity } = mind;
  const [prey] = preyNear(entity, MIMIC.game.hunt);
  if (!prey) return;
  const at = findBack(prey);
  if (at) {
    fx.slip(entity.dimension, entity.location, at);
    sit(entity, at, yawOf(heading(at, prey.location)));
  }
  spring(mind, prey);
}

// ---------------------------------------------------------------- what it is made of

/** One find by weight. @returns {ItemStack} */
function draw() {
  const { finds } = MIMIC.spoils;
  let left = Math.random() * finds.reduce((sum, { weight }) => sum + weight, 0);
  const find = finds.find(({ weight }) => (left -= weight) < 0) ?? finds[0];
  return new ItemStack(find.id, roll(find.amount));
}

/** What it had swallowed comes up again, piece by piece. The body is gone by then. @param {Mimic} mind */
function spitOut({ entity }) {
  const { dimension, location } = entity;
  const { count, first, every, toss } = MIMIC.spoils;
  const purse = Number(entity.getProperty("jjk:purse") ?? 0);
  const things = Array.from({ length: roll(count) }, draw);
  if (purse > 0) things.push(new ItemStack("minecraft:emerald", purse));
  things.forEach((thing, i) => {
    system.runTimeout(() => safely(() => {
      const from = add(location, UP);
      const way = Math.random() * Math.PI * 2;
      fx.spit(dimension, from);
      dimension.spawnItem(thing, from).applyImpulse({ x: Math.cos(way) * toss[0], y: toss[1], z: Math.sin(way) * toss[0] });
    }), first + i * every);
  });
}

/** Which way it faces: never into a wall, and a chest has its back to one if there is one. @param {Dimension} dimension @param {Vector3} at @param {boolean} asMan @returns {Vector3 | undefined} */
function findFront(dimension, at, asMan) {
  const open = WAYS.filter((way) => isRoomy(dimension, add(at, way), 0, 2));
  const walled = asMan ? [] : open.filter((way) => !isOpen(dimension, sub(at, way)));
  const from = walled.length > 0 ? walled : open;
  return from[Math.floor(Math.random() * from.length)];
}

/** He wears what people wear here, and has some trade or none. @param {Entity} mimic @param {Entity} neighbour */
function dress(mimic, neighbour) {
  mimic.setProperty("jjk:land", Math.min(LANDS - 1, neighbour.getComponent("minecraft:mark_variant")?.value ?? 0));
  mimic.setProperty("jjk:trade", roll([0, TRADES - 1]));
  mimic.triggerEvent("jjk:dress");
}

/** It arrives where nobody looks: as a chest, or where people live as one of them. @param {Player} player */
export function plant(player) {
  const { dimension } = player;
  const { near, chance } = MIMIC.village;
  const at = findStage(player, { height: 2, unseen: true });
  if (!at) return false;
  const neighbour = Math.random() < chance ? dimension.getEntities({ families: ["villager"], location: at, maxDistance: near, closest: 1 })[0] : undefined;
  const front = findFront(dimension, at, neighbour !== undefined);
  if (!front) return false;
  const mimic = place(dimension, TYPE, at, yawOf(front));
  if (neighbour) dress(mimic, neighbour);
  return true;
}

export function registerMimic() {
  think(TYPE, {
    every: 5,
    start(entity) {
      const now = system.currentTick;
      if (isDisguised(entity)) sit(entity, cell(entity.location));
      return {
        creepAt: now + between(MIMIC.creep.first[0], MIMIC.creep.first[1]), seenAt: now, lightAt: now + MIMIC.day.every, backs: new Map(),
        sawPrey: now, leftAt: now, tongueAt: now, fullUntil: 0, held: undefined, copies: [],
      };
    },
    step(mind, now) {
      const mood = moodOf(mind.entity);
      if (mood === MOOD.chest) lurk(mind, now);
      else if (mood === MOOD.awake) fight(mind, now);
      else if (mood === MOOD.leaving) sneakOff(mind, now);
    },
    hurt(mind, { attacker, damage, projectile }) {
      // On a phone a tap is a blow. With nothing in the hand that was made to hurt, they were reaching for the lid.
      const isTap = !projectile && damage <= MIMIC.grip.tap && attacker instanceof Player;
      if (isTap && isDisguised(mind.entity)) grip(mind, attacker);
      else if (isDisguised(mind.entity) || isDoing(mind, "game")) found(mind);
      else if (isDoing(mind, "grip")) {
        breakOff(mind); // that hurt more than the hand is worth
        wake(mind);
      }
    },
    flinch(mind) {
      if (isDisguised(mind.entity)) {
        found(mind);
        return;
      }
      breakOff(mind);
      mind.entity.triggerEvent("jjk:flinch");
    },
    hidden: ({ entity }) => entity.isValid && isDisguised(entity),
    spoils: spitOut,
  });

  think(SHELL, {
    every: 20,
    start: () => undefined,
    step() {},
    hurt: ({ entity }, { attacker }) => crack(entity, attacker),
  });

  addSpawner(TYPE, plant);

  world.beforeEvents.playerInteractWithEntity.subscribe(({ player, target }) => {
    if (target.typeId !== TYPE) return;
    system.run(() => safely(() => {
      const mind = mindOf(target);
      if (mind && player.isValid && isAlive(target) && isDisguised(target)) grip(mind, player);
    }));
  });
}

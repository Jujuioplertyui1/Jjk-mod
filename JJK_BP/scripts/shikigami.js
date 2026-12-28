/**
 * The creatures of the Ten Shadows while they are in the world: whose they are, what each of them does, and when they sink away again.
 * The same acts serve both sides. Called by a sorcerer, a creature hits what that sorcerer may hit, and the damage is theirs. In the ritual it
 * is wild: every act shows the sign all enemies share first (a ring or a lane), and only then comes the animation.
 * How they walk, bite and follow is in their entity files (dev/tools/make_shadows.py). What they look like is in shadows_fx.js.
 * One loop serves them all, and it only runs while there is one.
 */
import { system, world } from "@minecraft/server";
import { glide, heading, strike, victimsNear } from "./brain.js";
import { push, targetsNear, techniqueDamage } from "./combat.js";
import { LOOP, SHADOW, SHADOWS } from "./config.js";
import { giveEffect } from "./infinity.js";
import * as fx from "./shadows_fx.js";
import { floorUnder } from "./fx_kit.js";
import { add, bodyCentre, canSee, length, safely, sub, unit } from "./space.js";
import { isStill } from "./stillness.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("./state.js").ShadowKey} ShadowKey */
/** @typedef {keyof typeof SHADOW.acts} Body */
/** @typedef {{ since: number, steps: [number, () => void][], length: number, hit: Set<string> }} Doing */
/**
 * @typedef {object} Shade
 * @property {string} id
 * @property {string} key what was called: one of SHADOWS, of MERGED, or totality
 * @property {Body} type
 * @property {Entity} entity
 * @property {Player} master who called it, or who has to beat it
 * @property {boolean} wild
 * @property {number} born
 * @property {number} until
 * @property {number} next when it may act of its own accord again
 * @property {Doing | null} doing
 * @property {Map<string, number>} used Mahoraga: how used it is to each kind of blow
 * @property {number} turned when its wheel moved last
 * @property {boolean} gone it is sinking: nothing it does counts any more
 */

/** @type {Map<string, Shade>} */
const shades = new Map();
/** @type {number | undefined} */
let loop;

const RISE = 11; // ticks until it stands
const SINK = 14;
const HIGH = 3; // blocks up and down that a blow of theirs reaches

// ---------------------------------------------------------------- who is there

/** Everybody this player has called, oldest first. @param {string} playerId @returns {Shade[]} */
export function shadesOf(playerId) {
  return [...shades.values()].filter(({ master, wild, gone, entity }) => !wild && !gone && entity.isValid && master.id === playerId);
}
/** The one this player has to beat right now. @param {string} playerId */
export const wildOf = (playerId) => [...shades.values()].find(({ master, wild, gone }) => wild && !gone && master.id === playerId);
/** @param {string} entityId */
export const shadeOf = (entityId) => shades.get(entityId);

/** Free ground beside a point. @param {Dimension} dim @param {Vector3} place @returns {Vector3} */
function footing(dim, place) {
  return floorUnder(dim, add(place, { x: 0, y: 1, z: 0 }), 5)?.at ?? place;
}

/**
 * One of them comes out of the ground.
 * @param {Player} master @param {string} key @param {Body} type @param {Vector3} place @param {{ ticks: number, wild?: boolean }} how
 * @returns {Shade | undefined} nothing where there is no room in the world for it
 */
export function rise(master, key, type, place, { ticks, wild = false }) {
  const dim = master.dimension;
  const at = footing(dim, place);
  const look = heading(at, wild ? master.location : add(master.location, master.getViewDirection(), 20));
  /** @type {Entity} */
  let entity;
  try {
    entity = dim.spawnEntity(type, at, { initialRotation: (Math.atan2(-look.x, look.z) * 180) / Math.PI });
  } catch {
    return undefined; // not loaded
  }
  const now = system.currentTick;
  /** @type {Shade} */
  const shade = { id: entity.id, key, type, entity, master, wild, born: now, until: now + ticks, next: now + RISE + (wild ? 30 : 20), doing: null, used: new Map(), turned: 0, gone: false };
  shades.set(entity.id, shade);
  if (wild) entity.triggerEvent("jjk:feral");
  else {
    entity.getComponent("minecraft:tameable")?.tame(master);
    entity.triggerEvent("jjk:ally");
  }
  fx.rise(dim, at, sizeOf(type), wild);
  loop ??= system.runInterval(tick, LOOP.fast);
  return shade;
}

const BIG = new Set(["jjk:elephant", "jjk:tidal_bull", "jjk:mahoraga", "jjk:agito", "jjk:totality", "jjk:ox", "jjk:deer"]);
/** @param {Body} type */
const sizeOf = (type) => (BIG.has(type) ? 1.7 : 1);

/** Back into the shadow. Safe to call twice. @param {Shade} shade */
export function sink(shade) {
  if (shade.gone) return;
  shade.gone = true;
  shade.doing = null;
  const { entity } = shade;
  if (!entity.isValid) return void shades.delete(shade.id);
  safely(() => {
    entity.triggerEvent("jjk:sink");
    fx.sink(entity.dimension, entity.location, sizeOf(shade.type));
  });
  system.runTimeout(() => {
    shades.delete(shade.id);
    if (entity.isValid) entity.remove();
  }, SINK);
}

/** @param {string} playerId */
export function sinkAll(playerId) {
  for (const shade of [...shades.values()]) if (shade.master.id === playerId) sink(shade);
}

// ---------------------------------------------------------------- blows

/** Whom it may hit around a point. @param {Shade} shade @param {Vector3} at @param {number} radius @returns {Entity[]} */
function foesNear({ entity, master, wild }, at, radius) {
  if (!entity.isValid || !master.isValid) return [];
  if (!wild) return targetsNear(master, at, radius + 0.6);
  return victimsNear(entity.dimension, at, radius, HIGH).filter((other) => other.id !== entity.id);
}

/** @param {Shade} shade @param {Entity} foe @param {number} share @param {{ push?: number, lift?: number, from?: Vector3 }} [force] */
function hurt(shade, foe, share, { push: far = 0, lift = 0, from = shade.entity.location } = {}) {
  const act = SHADOW.acts[shade.type];
  if (shade.wild) return strike(shade.entity, foe, Math.min(10, act.wild * share), { push: far, lift, from });
  if (!techniqueDamage(shade.master, foe, act.hurt * share)) return false;
  const way = heading(from, foe.location);
  if (far || lift) push(foe, { x: way.x * far, z: way.z * far }, lift);
  return true;
}

/** Everybody there, but nobody twice in one act. @param {Shade} shade @param {Vector3} at @param {number} radius @param {number} share @param {{ push?: number, lift?: number, from?: Vector3 }} [force] */
function sweep(shade, at, radius, share, force) {
  const hit = shade.doing?.hit;
  let count = 0;
  for (const foe of foesNear(shade, at, radius)) {
    if (hit?.has(foe.id)) continue;
    hit?.add(foe.id);
    safely(() => {
      if (hurt(shade, foe, share, force)) count++;
    });
  }
  return count;
}

/** The nearest it would go for by itself: what its master hunts first, then whatever is out for blood. @param {Shade} shade */
function preyOf(shade) {
  const { entity, wild, master } = shade;
  if (wild) return length(sub(master.location, entity.location)) <= SHADOW.acts[shade.type].range + 2 ? master : undefined;
  const far = (/** @type {Entity} */ foe) => length(sub(foe.location, entity.location)) - (foe.hasTag(HUNTED) ? 50 : 0);
  return targetsNear(master, entity.location, Math.min(SHADOW.sight, SHADOW.acts[shade.type].range))
    .filter((foe) => foe.hasTag(HUNTED) || ["monster", "curse", "curse_part"].some((name) => foe.getComponent("minecraft:type_family")?.hasTypeFamily(name)) || shadeOf(foe.id)?.wild)
    .filter((foe) => canSee(entity.dimension, entity.getHeadLocation(), bodyCentre(foe)))
    .sort((a, b) => far(a) - far(b))[0];
}

/** Allies go for whoever carries this tag; see the entity files. */
export const HUNTED = "jjk.hunted";

// ---------------------------------------------------------------- what they do

/** @param {Shade} shade @param {Entity} foe */
const towards = (shade, foe) => heading(shade.entity.location, foe.isValid ? foe.location : add(shade.entity.location, shade.entity.getViewDirection()));
/** @param {Shade} shade @param {Entity} foe */
function turn({ entity }, foe) {
  if (!foe.isValid) return;
  const { x, z } = heading(entity.location, foe.location);
  entity.setRotation({ x: 0, y: (Math.atan2(-x, z) * 180) / Math.PI });
}
/** @param {number} from @param {number} to @param {number} every @param {(tick: number) => void} run @returns {[number, () => void][]} */
const during = (from, to, every, run) => Array.from({ length: Math.floor((to - from) / every) + 1 }, (_, i) => [from + i * every, () => run(from + i * every)]);

/**
 * Each act: `sign` draws where a wild one is going to strike, and says how many ticks after the first tick of the animation it does.
 * `steps` are its ticks.
 * @type {Record<string, { at: number, sign: (shade: Shade, foe: Entity, ticks: number) => void, steps: (shade: Shade, foe: Entity) => [number, () => void][] }>}
 */
const ACTS = {
  /** A leap: whoever is on the way is bitten. */
  pounce: {
    at: 12,
    sign: (shade, foe, ticks) => fx.lane(shade.entity.dimension, shade.entity.location, towards(shade, foe), 7, 2.4, ticks),
    steps(shade, foe) {
      const { radius = 1.7, speed = 1 } = /** @type {any} */ (SHADOW.acts[shade.type]);
      let way = towards(shade, foe);
      return [
        [8, () => { if (!shade.wild) way = towards(shade, foe); fx.leap(shade.entity, way); }],
        ...during(10, 16, 2, () => {
          glide(shade.entity, way, speed);
          if (sweep(shade, shade.entity.location, radius, 1, { push: 0.5, lift: 0.25 })) fx.bite(shade.entity.dimension, add(bodyCentre(shade.entity), way, 1), way, sizeOf(shade.type));
        }),
        [18, () => glide(shade.entity, way, 0.05)],
      ];
    },
  },
  /** A tongue, or seven, that brings back whoever it finds. */
  tongue: {
    at: 11,
    sign: (shade, foe, ticks) => fx.lane(shade.entity.dimension, shade.entity.location, towards(shade, foe), Math.min(12, length(sub(foe.location, shade.entity.location)) + 1), 1.4, ticks),
    steps(shade, foe) {
      const { range, pull, many } = /** @type {any} */ (SHADOW.acts[shade.type]);
      const { entity } = shade;
      const spot = { ...foe.location };
      return [
        [10, () => {
          const mouth = entity.getHeadLocation();
          const caught = many > 1
            ? foesNear(shade, entity.location, range).slice(0, many)
            : foesNear(shade, shade.wild ? spot : foe.isValid ? foe.location : spot, 1.2).slice(0, 1);
          if (many === 1) entity.setProperty("jjk:reach", Math.max(1, Math.min(14, length(sub(caught[0]?.location ?? spot, entity.location)) - 0.5)));
          for (const one of caught) {
            fx.tongue(entity.dimension, mouth, bodyCentre(one), many > 1);
            safely(() => {
              if (!hurt(shade, one, 1)) return;
              const far = length(sub(one.location, entity.location));
              const back = heading(one.location, entity.location);
              const force = pull * Math.min(1, far / 6);
              push(one, { x: back.x * force, z: back.z * force }, 0.32);
            });
          }
        }],
        ...(many === 1 ? /** @type {[number, () => void][]} */ ([[20, () => entity.setProperty("jjk:reach", 1)]]) : []),
      ];
    },
  },
  /** They run over it, all of them. */
  swarm: {
    at: 8,
    sign: (shade, foe, ticks) => fx.ring(foe.dimension, foe.location, 2.2, ticks),
    steps(shade, foe) {
      const { radius, speed } = /** @type {any} */ (SHADOW.acts[shade.type]);
      return during(4, 36, 2, (now) => {
        const way = towards(shade, foe);
        const near = foe.isValid && length(sub(foe.location, shade.entity.location)) < 1;
        glide(shade.entity, way, near ? 0.05 : speed);
        if (now % 6 !== 0) return;
        shade.doing?.hit.clear();
        if (sweep(shade, shade.entity.location, radius, 1, { push: 0.15 })) fx.nibble(shade.entity.dimension, shade.entity.location);
      });
    },
  },
  /** Down from above, and the lightning with it. */
  dive: {
    at: 16,
    sign: (shade, foe, ticks) => fx.ring(foe.dimension, foe.location, 2.6, ticks),
    steps(shade, foe) {
      const { radius, numb } = /** @type {any} */ (SHADOW.acts[shade.type]);
      const { entity } = shade;
      let spot = { ...foe.location };
      return [
        [2, () => { entity.clearVelocity(); entity.applyImpulse({ x: 0, y: 0.45, z: 0 }); }],
        [10, () => { if (!shade.wild && foe.isValid) spot = { ...foe.location }; }],
        ...during(12, 14, 2, () => {
          const way = sub(add(spot, { x: 0, y: 0.6, z: 0 }), entity.location);
          const far = length(way);
          entity.clearVelocity();
          entity.applyImpulse(add({ x: 0, y: 0, z: 0 }, unit(way), Math.min(3, far / 3)));
        }),
        [16, () => {
          entity.clearVelocity();
          fx.lightning(entity.dimension, spot, 1);
          for (const one of foesNear(shade, spot, radius)) safely(() => { if (hurt(shade, one, 1, { from: spot })) giveEffect(one, "slowness", numb, 3); });
        }],
        [20, () => entity.applyImpulse({ x: 0, y: 0.4, z: 0 })],
      ];
    },
  },
  /** It is gone, and then it is under your feet. */
  erupt: {
    at: 2,
    sign: (shade, foe, ticks) => fx.ring(foe.dimension, foe.location, 2.2, ticks),
    steps(shade) {
      const { radius, lift } = /** @type {any} */ (SHADOW.acts[shade.type]);
      return [[2, () => {
        const at = shade.entity.location;
        fx.erupt(shade.entity.dimension, at, 1.3);
        sweep(shade, at, radius, 1, { push: 0.3, lift });
      }]];
    },
  },
  /** Light that closes wounds, and that nothing cursed can stand. */
  mend: {
    at: 12,
    sign: (shade, foe, ticks) => fx.ring(shade.entity.dimension, shade.entity.location, 6, ticks),
    steps(shade) {
      const { radius, heal } = /** @type {any} */ (SHADOW.acts[shade.type]);
      const { entity, master, wild } = shade;
      return during(12, 30, 6, () => {
        fx.mend(entity.dimension, entity.location, radius);
        shade.doing?.hit.clear();
        sweep(shade, entity.location, radius, 0.5, { push: 0.45, lift: 0.1 });
        const mine = wild ? [entity] : [master, ...shadesOf(master.id).map((other) => other.entity)];
        for (const one of mine) safely(() => { if (length(sub(one.location, entity.location)) <= radius + 2) healUp(one, heal / (wild ? 8 : 4)); });
      });
    },
  },
  /** Straight ahead. The longer the way, the harder the end of it. */
  charge: {
    at: 16,
    sign: (shade, foe, ticks) => fx.lane(shade.entity.dimension, shade.entity.location, towards(shade, foe), 14, 3, ticks),
    steps(shade, foe) {
      const { radius, speed, per, most, wave } = /** @type {any} */ (SHADOW.acts[shade.type]);
      const { entity } = shade;
      const from = { ...entity.location };
      let way = towards(shade, foe);
      return [
        ...during(4, 12, 4, () => fx.paw(entity.dimension, entity.location)),
        [14, () => { if (!shade.wild) { way = towards(shade, foe); turn(shade, foe); } }],
        ...during(16, 32, 2, () => {
          glide(entity, way, speed);
          fx.gallop(entity.dimension, entity.location, way, wave !== undefined);
          const run = Math.min(most, per * length(sub(entity.location, from)));
          const share = 1 + run / SHADOW.acts[shade.type][shade.wild ? "wild" : "hurt"] * (shade.wild ? 0.3 : 1);
          if (sweep(shade, add(entity.location, way, 0.8), radius, share, { push: 1.3, lift: 0.4 })) fx.ram(entity.dimension, add(bodyCentre(entity), way, 1.4), way);
        }),
        [34, () => {
          glide(entity, way, 0.05);
          if (wave === undefined) return;
          fx.wave(entity.dimension, entity.location, wave);
          shade.doing?.hit.clear();
          sweep(shade, entity.location, wave, 0.8, { push: 1.6, lift: 0.5 });
        }],
      ];
    },
  },
  /** Three claws, one after the other. */
  claws: {
    at: 7,
    sign: (shade, foe, ticks) => fx.lane(shade.entity.dimension, shade.entity.location, towards(shade, foe), 4.4, 3.4, ticks),
    steps(shade, foe) {
      const { reach } = /** @type {any} */ (SHADOW.acts[shade.type]);
      let way = towards(shade, foe);
      return [6, 12, 20].map((tick, i) => [tick, () => {
        if (!shade.wild) { way = towards(shade, foe); turn(shade, foe); }
        glide(shade.entity, way, 0.4);
        shade.doing?.hit.clear();
        const at = add(shade.entity.location, way, reach / 2);
        fx.claw(shade.entity.dimension, add(at, { x: 0, y: 1, z: 0 }), way, i);
        sweep(shade, at, reach / 2 + 0.4, 1, { push: i === 2 ? 0.9 : 0.1, lift: i === 2 ? 0.35 : 0 });
      }]);
    },
  },
  /** A river out of the trunk. */
  jet: {
    at: 12,
    sign: (shade, foe, ticks) => fx.lane(shade.entity.dimension, shade.entity.location, towards(shade, foe), 11, 3, ticks),
    steps(shade, foe) {
      const { range, width, push: force } = /** @type {any} */ (SHADOW.acts[shade.type]);
      const { entity } = shade;
      const way = towards(shade, foe);
      return during(12, 30, 2, (now) => {
        const mouth = add(add(entity.location, way, 1.8), { x: 0, y: 1.5, z: 0 });
        fx.jet(entity.dimension, mouth, way, range);
        if (now % 6 !== 0) return;
        for (const one of foesNear(shade, add(entity.location, way, range / 2), range / 2 + 1)) {
          const to = sub(one.location, entity.location);
          const along = to.x * way.x + to.z * way.z;
          if (along < 0 || Math.abs(to.x * way.z - to.z * way.x) > width) continue;
          safely(() => {
            if (hurt(shade, one, 1, { push: force, lift: 0.12 })) one.extinguishFire();
          });
        }
      });
    },
  },
  /** Everything four beasts can do in one stroke. */
  bolt: {
    at: 14,
    sign: (shade, foe, ticks) => fx.ring(shade.entity.dimension, shade.entity.location, 4, ticks),
    steps(shade, foe) {
      const { radius, heal } = /** @type {any} */ (SHADOW.acts[shade.type]);
      const { entity } = shade;
      return [
        [6, () => { if (!shade.wild) turn(shade, foe); glide(entity, towards(shade, foe), shade.wild ? 0.1 : 0.55); }],
        [14, () => {
          const way = towards(shade, foe);
          const at = add(entity.location, way, shade.wild ? 0 : 1.6);
          fx.claw(entity.dimension, add(at, { x: 0, y: 1.3, z: 0 }), way, 1);
          fx.lightning(entity.dimension, at, 1.5);
          sweep(shade, at, radius, 1, { push: 1, lift: 0.4 });
        }],
        [20, () => { healUp(entity, heal); fx.mend(entity.dimension, entity.location, 2); }],
      ];
    },
  },
  /** The sword that was made against curses. */
  sword: {
    at: 16,
    sign: (shade, foe, ticks) => fx.lane(shade.entity.dimension, shade.entity.location, towards(shade, foe), 5.6, 5, ticks),
    steps(shade, foe) {
      const { reach } = /** @type {any} */ (SHADOW.acts[shade.type]);
      let way = towards(shade, foe);
      return [
        [10, () => { if (!shade.wild) { way = towards(shade, foe); turn(shade, foe); } glide(shade.entity, way, 0.45); }],
        [16, () => {
          const at = add(shade.entity.location, way, reach / 2);
          fx.cleave(shade.entity.dimension, add(at, { x: 0, y: 1.2, z: 0 }), way);
          sweep(shade, at, reach / 2 + 0.6, 1, { push: 1.2, lift: 0.4 });
        }],
      ];
    },
  },
};

/** From its first tick to its blow. @param {Shade} shade */
export const blowAfter = ({ type }) => ACTS[SHADOW.acts[type].act].at;

/** @param {Entity} entity @param {number} amount */
function healUp(entity, amount) {
  const health = entity.isValid ? entity.getComponent("minecraft:health") : undefined;
  if (health && health.currentValue > 0) health.setCurrentValue(Math.min(health.effectiveMax, health.currentValue + amount));
}

/**
 * It does its own thing to somebody. A wild one shows where first.
 * @param {Shade} shade @param {Entity} foe @returns {boolean}
 */
export function act(shade, foe) {
  const now = system.currentTick;
  const { entity, type, wild } = shade;
  if (shade.gone || shade.doing || now < shade.born + RISE || !entity.isValid || isStill(shade.id)) return false;
  const { act: name, length: long } = SHADOW.acts[type];
  const { at, sign, steps } = ACTS[name];
  const lead = wild ? Math.max(4, 20 - at) : 0; // a second from the sign to the blow
  turn(shade, foe);
  /** @type {[number, () => void][]} */
  const plan = [];
  if (wild) sign(shade, foe, lead + at);
  const spot = { ...foe.location };
  plan.push([lead, () => {
    if (name === "erupt") {
      const to = wild || !foe.isValid ? spot : foe.location;
      fx.sink(entity.dimension, entity.location, 1);
      entity.teleport(footing(entity.dimension, to), { rotation: entity.getRotation() });
    }
    entity.triggerEvent("jjk:strike");
    fx.cry(entity.dimension, entity.getHeadLocation(), type.slice(4));
  }]);
  plan.push(...steps(shade, foe).map(([tick, run]) => /** @type {[number, () => void]} */ ([tick + lead, run])));
  shade.doing = { since: now, steps: plan.sort((a, b) => a[0] - b[0]), length: lead + long, hit: new Set() };
  return true;
}

// ---------------------------------------------------------------- the loop

/** @param {Shade} shade @param {number} now */
function live(shade, now) {
  const { entity, master, wild } = shade;
  if (shade.gone) return;
  if (!entity.isValid) return void shades.delete(shade.id);
  if ((entity.getComponent("minecraft:health")?.currentValue ?? 0) <= 0) return;
  if (now >= shade.until || !master.isValid || master.dimension.id !== entity.dimension.id || (master.getComponent("minecraft:health")?.currentValue ?? 1) <= 0) return sink(shade);
  const { doing } = shade;
  if (doing) {
    const at = now - doing.since;
    if (isStill(shade.id)) { // frozen in the middle of it: that is the end of it
      shade.doing = null;
      entity.triggerEvent("jjk:ready");
      return;
    }
    while (doing.steps.length > 0 && doing.steps[0][0] <= at) safely(/** @type {[number, () => void]} */ (doing.steps.shift())[1]);
    if (at >= doing.length) {
      shade.doing = null;
      shade.next = now + (wild ? SHADOW.wildBreath : SHADOW.breath);
      if (entity.isValid) entity.triggerEvent("jjk:ready");
    }
    return;
  }
  if (!wild && now % 40 < LOOP.fast && length(sub(entity.location, master.location)) > 28) { // lost: it walks through the shadows
    const place = footing(master.dimension, add(master.location, master.getViewDirection(), -2));
    entity.teleport(place);
    fx.rise(entity.dimension, place, 1, false);
  }
  if (now < shade.next || isStill(shade.id)) return;
  shade.next = now + 10;
  const prey = shade.type === "jjk:deer" && !wild ? woundedNear(shade) : preyOf(shade);
  if (prey) act(shade, prey);
}

/** The Round Deer comes for whoever is hurt. @param {Shade} shade */
function woundedNear({ entity, master }) {
  return [master, ...shadesOf(master.id).map((other) => other.entity)].find((one) => {
    const health = one.getComponent("minecraft:health");
    return health && health.currentValue < health.effectiveMax * 0.7 && length(sub(one.location, entity.location)) < 6;
  });
}

function tick() {
  const now = system.currentTick;
  for (const shade of [...shades.values()]) {
    try {
      live(shade, now);
    } catch (error) {
      console.warn(`[JJK] ${shade.type}: ${error}`);
      sink(shade);
    }
  }
  if (shades.size > 0 || loop === undefined) return;
  system.clearRun(loop);
  loop = undefined;
}

// ---------------------------------------------------------------- the wheel

/**
 * How much of a blow still gets through, and the wheel turns once more. Read-only towards the world: this runs before the blow lands.
 * @param {Map<string, number>} used @param {string} cause @param {{ step: number, most: number }} how @param {boolean} turns
 */
export function adapted(used, cause, { step, most }, turns) {
  const before = used.get(cause) ?? 0;
  if (turns) used.set(cause, Math.min(most, before + step));
  return 1 - before;
}

/** @param {import("@minecraft/server").EntityHurtBeforeEvent} event */
function onHurt(event) {
  const shade = shades.get(event.hurtEntity.id);
  if (!shade) return;
  if (shade.gone) {
    event.cancel = true;
    return;
  }
  const { cause, damagingEntity: by } = event.damageSource;
  if (!shade.wild && by && (by.id === shade.master.id || shades.get(by.id)?.master.id === shade.master.id)) {
    event.cancel = true;
    return;
  }
  if (shade.type !== "jjk:mahoraga" || !(event.damage > 0)) return;
  const now = system.currentTick;
  const turns = now - shade.turned >= SHADOW.adapt.gap && (shade.used.get(cause) ?? 0) < SHADOW.adapt.most;
  event.damage *= adapted(shade.used, cause, SHADOW.adapt, turns);
  if (!turns) return;
  shade.turned = now;
  system.run(() => safely(() => {
    if (!shade.entity.isValid) return;
    shade.entity.setProperty("jjk:turn", (Number(shade.entity.getProperty("jjk:turn")) + 1) % 65);
    fx.click(shade.entity.dimension, shade.entity.getHeadLocation());
  }));
}

/** @type {((shade: Shade, killer: Entity | undefined) => void)[]} */
const mourners = [];
/** Told when one of them is beaten, whoever it belongs to. @param {(shade: Shade, killer: Entity | undefined) => void} tell */
export const onFall = (tell) => void mourners.push(tell);

/** @param {Shade} shade */
export const isShadow = (shade) => Object.hasOwn(SHADOWS, shade.key);

export function registerShikigami() {
  world.beforeEvents.entityHurt.subscribe(onHurt);
  world.afterEvents.entityDie.subscribe(({ deadEntity, damageSource }) => {
    const shade = shades.get(deadEntity.id);
    if (!shade) return;
    shades.delete(shade.id);
    if (shade.gone) return;
    safely(() => fx.fall(deadEntity.dimension, deadEntity.location, sizeOf(shade.type)));
    for (const tell of mourners) {
      try {
        tell(shade, damageSource.damagingEntity);
      } catch (error) {
        console.warn(`[JJK] ${shade.type} fell: ${error}`);
      }
    }
  });
  // a script that starts anew knows nobody: whatever is still out there goes home
  world.afterEvents.entityLoad.subscribe(({ entity }) => {
    if (entity.isValid && Object.hasOwn(SHADOW.acts, entity.typeId) && !shades.has(entity.id)) entity.triggerEvent("jjk:sink");
  });
}

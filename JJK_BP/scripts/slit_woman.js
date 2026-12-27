/**
 * The Slit-Mouthed Woman: an old rumour that keeps walking because everybody keeps telling it.
 * First she is polite. She stands in the dark, walks up to one player and asks a question. What happens then depends on the
 * answer: she goes, she puzzles over it, or she stops being polite. In a fight she is quicker than a walk and slower than a sprint.
 */
import { EntityDamageCause, Player, system, world } from "@minecraft/server";
import { ActionFormData, FormCancelationReason } from "@minecraft/server-ui";
import { giveKit } from "./abilities.js";
import { act, bleed, facing, glide, heading, isBefore, isDoing, isPrey, isWatched, mindOf, mindsOf, pick, preyNear, strike, think, turnTo, victimsNear } from "./brain.js";
import { GRADES, SLIT_WOMAN as S } from "./config.js";
import { addSpawner, between, findStage, isDark, isRoomy } from "./curses.js";
import { closeForms, SKIN, titled } from "./forms.js";
import { gradeUp as celebrate } from "./fx.js";
import { at, floorUnder, later, up } from "./fx_kit.js";
import * as fx from "./slit_woman_fx.js";
import { bodyCentre, canSee, clearDistance, nearestOnRay } from "./space.js";
import { addXp, getState, meet } from "./state.js";
import { leaveTool } from "./tools.js";
import { toast } from "./ui.js";

/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {"stand" | "walk" | "ask" | "confused" | "leave" | "fight" | "end"} Stage */
/** @typedef {"yes" | "no" | "soso" | "sweet"} Answer */

/**
 * @typedef {object} Rumour
 * @property {Stage} stage
 * @property {number} since when this stage began
 * @property {string | undefined} who the one player she cares about
 * @property {number} seen when that player was last there
 * @property {boolean} looked she has had her long look at them
 * @property {boolean} again she has already stood in their way a second time
 * @property {number} doubts answers that were neither yes nor no
 * @property {boolean} rage
 * @property {boolean} bare the bandage is off
 * @property {symbol | undefined} question the one that is being asked
 * @property {boolean} shown it is on their screen right now
 * @property {number} hold she does not ask before this tick
 * @property {boolean} open she stands behind somebody and has not cut yet: a blow breaks it off
 * @property {boolean} first the first attack of a fight comes at once
 * @property {Record<"step" | "throw" | "cuts", number>} ready the tick from which she may do it again
 * @property {Vector3 | undefined} print where her heel last clicked
 * @property {boolean} night she has seen the night
 * @property {number} day ticks of daylight since
 * @property {number} sun when she looks at the sky again
 */
/** @typedef {import("./brain.js").Mind<Rumour>} Mind */

const TYPE = "jjk:slit_woman";
const MEMORY = "slit_woman"; // what she still knows when her chunk is loaded again
const EVERY = 2;
const HEIGHT = 3; // whole blocks she needs above the ground

/** When somebody was last hurt, by player id. She waits until they have calmed down. @type {Map<string, number>} */
const hurtAt = new Map();

const flat = (/** @type {Vector3} */ a, /** @type {Vector3} */ b) => Math.hypot(a.x - b.x, a.z - b.z);
const roll = (/** @type {number} */ count) => 1 + Math.floor(Math.random() * count);

// ---------------------------------------------------------------- whom she cares about

/** She keeps to one player: only who carries this tag is followed by the goals in her entity file. @param {Mind} mind @param {Player} player */
function choose(mind, player) {
  const { data } = mind;
  if (data.who === player.id) return;
  release(mind);
  data.who = player.id;
  data.seen = system.currentTick;
  player.addTag("jjk:asked");
  remember(mind);
}

/** @param {Mind} mind */
function release(mind) {
  const { who } = mind.data;
  mind.data.who = undefined;
  if (who === undefined || mindsOf(TYPE).some(({ id, data }) => id !== mind.id && data?.who === who)) return;
  world.getEntity(who)?.removeTag("jjk:asked");
}

/** The one she chose, as long as they are there and alive. @param {Mind} mind @returns {Player | undefined} */
function chosen({ entity, data }) {
  const player = data.who === undefined ? undefined : world.getEntity(data.who);
  return isPrey(player) && player.dimension.id === entity.dimension.id ? player : undefined;
}

/** @param {Mind} mind */
function remember({ entity, data }) {
  const { stage, who, looked, again, doubts, rage, night } = data;
  entity.setDynamicProperty(MEMORY, JSON.stringify({ stage, who, looked, again, doubts, rage, night }));
}

/** @param {Mind} mind @param {Stage} stage @param {string} [event] */
function enter(mind, stage, event) {
  mind.data.stage = stage;
  mind.data.since = system.currentTick;
  if (event) mind.entity.triggerEvent(event);
  remember(mind);
}

/** After an attack, or whatever broke it off: on with the hunt. @param {Mind} mind */
function hunt({ entity, data }) {
  data.open = false;
  if (entity.isValid && data.stage === "fight") entity.triggerEvent(data.rage ? "jjk:fury" : "jjk:fight");
}

// ---------------------------------------------------------------- polite

/** She comes closer, and stops in front of them. @param {Mind} mind @param {Player | undefined} player @param {number} now */
function approach(mind, player, now) {
  const { entity, data } = mind;
  if (!player) {
    if (data.stage === "walk") enter(mind, "stand", "jjk:stand");
    if (data.who !== undefined) return; // she waits for them, for a while
    const [near] = preyNear(entity, S.notice);
    if (near) choose(mind, near);
    return;
  }
  const far = flat(player.location, entity.location);
  if (far > S.follow) return comeAgain(mind, player);
  const close = far <= S.askAt && Math.abs(player.location.y - entity.location.y) < 3 && canSee(entity.dimension, player.getHeadLocation(), up(entity.location, 1.6));
  if (data.stage === "walk") {
    if (close) enter(mind, "stand", "jjk:stand");
    return;
  }
  const waited = now - data.since;
  if (close && waited >= 10 && now >= data.hold) {
    if (mayAsk(entity, player, now)) pose(mind, player);
    else data.hold = now + S.wait;
  } else if (!close && waited >= (data.looked ? S.breath : S.look)) {
    data.looked = true;
    enter(mind, "walk", "jjk:walk");
  }
}

/** Manners. She does not ask somebody who is hurt, asleep or busy with other monsters. @param {Entity} entity @param {Player} player @param {number} now */
function mayAsk(entity, player, now) {
  if (now - (hurtAt.get(player.id) ?? -Infinity) < S.calmFor || player.isSleeping) return false;
  const { dimension, location } = player;
  return ![["curse", S.curses], ["monster", S.monsters]].some(([family, maxDistance]) =>
    dimension.getEntities({ location, maxDistance: Number(maxDistance), families: [String(family)] }).some(({ id }) => id !== entity.id));
}

/** They walked off, further than she follows. Once, somebody stands in front of them again. @param {Mind} mind @param {Player} player */
function comeAgain(mind, player) {
  const { entity, data } = mind;
  const place = data.again ? undefined : stageFor(player, S.stage.again);
  if (!place || !entity.tryTeleport(place, { checkForBlocks: true })) return goodbye(mind);
  data.again = true;
  turnTo(entity, player.location);
  enter(mind, "stand", "jjk:stand");
  fx.arrive(entity.dimension, place);
}

/** Level ground, best where they would see her standing, but not right before their eyes. @param {Player} player @param {{ least: number, most: number }} range */
function stageFor(player, { least, most }) {
  /** @type {{ place: Vector3, worth: number } | undefined} */
  let best;
  for (let i = 0; i < 5 && (best?.worth ?? 0) < 2; i++) {
    const place = findStage(player, { least, most, height: HEIGHT, tries: 3 });
    if (!place) continue;
    const eyes = up(place, 1.6);
    const worth = !canSee(player.dimension, player.getHeadLocation(), eyes) ? 0 : isWatched(player, eyes) ? 1 : 2;
    if (!best || worth > best.worth) best = { place, worth };
  }
  return best?.place;
}

/** The first sweet thing they carry. @param {Player} player */
function sweetOf(player) {
  const container = player.getComponent("minecraft:inventory")?.container;
  for (let slot = 0; container && slot < container.size; slot++) {
    const item = container.getItem(slot);
    if (item && S.sweets.includes(item.typeId.replace("minecraft:", ""))) return { container, slot, item };
  }
  return undefined;
}

/** Never the same order, and other words every time, so that people read before they tap. @param {Player} player @param {boolean} bare */
function question(player, bare) {
  /** @type {Answer[]} */
  const answers = bare ? ["yes", "no"] : ["yes", "no", "soso"];
  if (!bare && sweetOf(player)) answers.push("sweet");
  for (let i = answers.length - 1; i > 0; i--) {
    const other = roll(i + 1) - 1;
    [answers[i], answers[other]] = [answers[other], answers[i]];
  }
  const form = new ActionFormData()
    .title(titled(player, bare ? SKIN.talk_bare : SKIN.talk_masked, { translate: bare ? "jjk.slit_woman.bare" : "jjk.slit_woman.masked" }))
    .body({ translate: bare ? `jjk.slit_woman.even.${roll(2)}` : `jjk.slit_woman.ask.${roll(4)}` });
  for (const answer of answers) form.button({ translate: answer === "sweet" ? `jjk.slit_woman.sweet.${roll(3)}` : `jjk.slit_woman.${answer}.${roll(4)}` });
  return { form, answers };
}

/** Shows it and waits. "busy" when another screen is open, "" when they closed it or let it stand. @param {Mind} mind @param {Player} player @param {boolean} bare */
async function answerOf({ data }, player, bare) {
  const { form, answers } = question(player, bare);
  const silence = system.runTimeout(() => closeForms(player), S.silence);
  data.shown = true;
  try {
    const { selection, cancelationReason } = await form.show(player);
    if (cancelationReason === FormCancelationReason.UserBusy) return "busy";
    return selection === undefined ? "" : answers[selection];
  } catch {
    return ""; // they left the game with the question open
  } finally {
    system.clearRun(silence); // or it would close the next screen they open
    data.shown = false;
  }
}

/** @param {Mind} mind @param {Player} player */
function pose(mind, player) {
  ask(mind, player).catch((error) => {
    console.warn(`[JJK] slit_woman question: ${error}`);
    if (mind.entity.isValid && mind.data.stage === "ask") stepBack(mind);
  });
}

/**
 * The question. Nobody can hurt the other while it stands: her entity file sees to it, and the guard at the end of this file.
 * She or the player can be gone after every wait, and then `question` is not hers any more.
 * @param {Mind} mind @param {Player} player @param {boolean} [bare] the second one, without the bandage
 */
async function ask(mind, player, bare = false) {
  const { entity, data } = mind;
  const mine = Symbol("question");
  const stands = () => data.question === mine && entity.isValid && player.isValid;
  const troubled = () => (hurtAt.get(player.id) ?? -Infinity) >= shown; // they closed it because something else bit them: no answer at all
  data.question = mine;
  enter(mind, "ask", bare ? "jjk:bare" : "jjk:ask");
  fx.asks(entity.dimension, entity.location, facing(entity));
  await system.waitTicks(S.tilt);
  if (!stands()) return;
  if (!bare && !mayAsk(entity, player, system.currentTick)) return stepBack(mind);

  const shown = system.currentTick;
  let answer = await answerOf(mind, player, bare);
  // with a bare mouth she will not be put off: she waits until the other screen is closed, but not for ever
  for (let left = S.silence; bare && answer === "busy" && left > 0 && stands(); left -= 10) {
    await system.waitTicks(10);
    if (stands()) answer = await answerOf(mind, player, bare);
  }
  if (!stands()) return;
  if ((answer === "busy" && !bare) || (answer === "" && troubled())) return stepBack(mind);

  data.question = undefined;
  if (answer === "yes" && !bare) {
    data.question = mine;
    entity.triggerEvent("jjk:unmask");
    fx.unmask(entity.dimension, entity.location, facing(entity));
    await system.waitTicks(S.unmask);
    if (stands()) return ask(mind, player, true);
  } else if (answer === "yes") {
    toast(player, "jjk.slit_woman.same", undefined, "bad");
    begin(mind, player);
  } else if (answer === "soso") {
    puzzle(mind);
  } else if (answer === "sweet") {
    accept(mind, player);
  } else {
    if (answer !== "no") toast(player, "jjk.slit_woman.silent", undefined, "bad");
    enrage(mind, player);
  }
}

/** Not now, then. @param {Mind} mind */
function stepBack(mind) {
  mind.data.question = undefined;
  mind.data.hold = system.currentTick + S.wait;
  enter(mind, "stand", "jjk:stand");
}

/** Nobody is left to answer. Only her own question is closed. @param {Mind} mind */
function hush({ data }) {
  data.question = undefined;
  const player = data.shown && data.who !== undefined ? world.getEntity(data.who) : undefined;
  if (player instanceof Player) closeForms(player);
}

/** Average? She has to think about that. @param {Mind} mind */
function puzzle(mind) {
  mind.data.doubts++;
  enter(mind, "confused", "jjk:confused");
  fx.puzzled(mind.entity.dimension, mind.entity.location);
}

/** @param {Mind} mind @param {Player | undefined} player */
function endPuzzle(mind, player) {
  const { entity, data } = mind;
  if (player && data.doubts < S.doubts && flat(player.location, entity.location) <= S.letGo) return stepBack(mind);
  if (player && flat(player.location, entity.location) <= S.notice) toast(player, "jjk.slit_woman.shrug", undefined, "good");
  enter(mind, "leave", "jjk:leave");
}

/** She takes one, hides it in her coat, bows, and walks off into the dark. @param {Mind} mind @param {Player} player */
function accept(mind, player) {
  const { entity } = mind;
  const sweet = sweetOf(player);
  if (!sweet) return puzzle(mind); // eaten or dropped while she waited
  const { container, slot, item } = sweet;
  if (item.amount > 1) item.amount--;
  container.setItem(slot, item.amount > 1 || sweet.item !== item ? item : undefined);
  enter(mind, "leave");
  act(mind, {
    name: "sweet",
    event: "jjk:sweet",
    steps: {
      [S.takes]: () => {
        fx.takes(entity.dimension, entity.location, facing(entity));
        if (player.isValid) thank(player);
      },
    },
    length: S.taking,
    stop: () => {
      if (entity.isValid && mind.data.stage === "leave") enter(mind, "leave", "jjk:leave");
    },
  });
}

/** Nobody was exorcised, but they have met her, and it was worth something. @param {Player} player */
function thank(player) {
  const first = meet(player, TYPE);
  const { gained, gradeUp } = addXp(player, S.sweetXp);
  toast(player, "jjk.slit_woman.thanks", [String(gained)], "good");
  if (first) later(50, () => toast(player, "jjk.toast.met", [TYPE], "good")); // a new line replaces the one before
  if (!gradeUp) return;
  celebrate(player);
  giveKit(player);
  toast(player, "jjk.toast.grade_up", [GRADES[getState(player).gradeIndex].id], "epic");
}

/** Dawn, or nobody left to ask. If her mouth is bare, she wraps it up first. @param {Mind} mind */
function goodbye(mind) {
  const { entity, data } = mind;
  hush(mind);
  enter(mind, "end");
  const fade = () => {
    entity.triggerEvent("jjk:fade");
    fx.fades(entity.dimension, entity.location);
  };
  act(mind, { name: "goodbye", event: data.bare ? "jjk:fix" : undefined, steps: { [data.bare ? S.mend : 0]: fade }, length: 400 });
}

// ---------------------------------------------------------------- not polite

/** @param {Mind} mind @param {Player} player */
function begin(mind, player) {
  const { data } = mind;
  hush(mind);
  choose(mind, player);
  data.bare = true;
  data.first = true;
  enter(mind, "fight");
  hunt(mind);
}

/** The head cracks to one side, the jaw drops, and she does not wait after that. @param {Mind} mind @param {Player} player */
function enrage(mind, player) {
  const { entity, data } = mind;
  data.rage = true;
  begin(mind, player);
  act(mind, {
    name: "reveal",
    event: "jjk:reveal",
    steps: {
      [`0-${S.reveal.length - 4}`]: () => player.isValid && turnTo(entity, player.location, 9),
      [S.reveal.crack]: () => fx.crack(entity.dimension, entity.location),
      [S.reveal.scream]: () => fx.scream(entity.dimension, entity.location, facing(entity)),
    },
    length: S.reveal.length,
    stop: () => hunt(mind),
  });
}

/** What next? @param {Mind} mind @param {Player | undefined} player @param {number} now */
function fight(mind, player, now) {
  const { entity, data } = mind;
  if (!player) return;
  const far = flat(player.location, entity.location);
  const rise = Math.abs(player.location.y - entity.location.y);
  if (far > S.follow) return goodbye(mind);
  if (rise > S.step.rise || !canSee(entity.dimension, up(entity.location, 1.6), player.getHeadLocation())) return;
  if (far <= (data.first ? S.askAt : S.snip.start) && rise < 2) return snip(mind, player);
  const level = rise < 1.5; // what flies or cuts straight ahead would only miss
  const health = entity.getComponent("minecraft:health");
  const weak = health !== undefined && health.currentValue < health.effectiveMax * S.cuts.below;
  const may = (/** @type {"step" | "throw" | "cuts"} */ what) => now >= data.ready[what] && far >= S[what].least && far <= S[what].most;
  const next = pick(mind, { cuts: weak && level && may("cuts") ? 5 : 0, throw: level && may("throw") ? 3 : 0, step: may("step") ? (data.first ? 20 : 3) : 0 });
  if (next === "cuts") cuts(mind, player);
  else if (next === "throw") fling(mind, player);
  else if (next === "step") slip(mind, player);
}

/** @param {Mind} mind @param {"step" | "throw" | "cuts"} [what] */
function pause(mind, what) {
  const { data } = mind;
  data.first = false;
  if (what) data.ready[what] = system.currentTick + S[what].again;
  const [least, most] = data.rage ? S.hurry : S.rest;
  return Math.round(between(least, most));
}

/** The shears shut at the height of a neck. Whoever sneaks is under them. @param {Mind} mind @param {Vector3} [lane] only down this path; else in a wide arc before her */
function bite(mind, lane) {
  const { entity, data } = mind;
  const { dimension, location } = entity;
  const way = lane ?? facing(entity);
  data.open = false;
  fx.snip(dimension, location, way);
  const near = lane ? inPath(mind, up(location, 1), lane, S.snip.reach, S.step.width, 1) : victimsNear(dimension, location, S.snip.reach).filter((victim) => isBefore(entity, victim.location, S.snip.arc));
  for (const victim of near) {
    if (victim.isSneaking || !canSee(dimension, up(location, 1.4), bodyCentre(victim))) continue;
    if (!strike(entity, victim, S.snip.damage, { push: S.snip.push })) continue;
    fx.wound(dimension, victim.location, way);
    bleed(victim, S.snip.wound, (wounded) => wounded.applyDamage(S.snip.bleeds, { cause: EntityDamageCause.magic }));
  }
}

/** One long stride, the shears wide open, and shut. @param {Mind} mind @param {Player} player */
function snip(mind, player) {
  const { entity } = mind;
  const { tell, hold, length } = S.snip;
  const pace = Math.min(0.5, Math.max(0, flat(player.location, entity.location) - 1.9) / hold);
  act(mind, {
    name: "snip",
    event: "jjk:snip",
    steps: {
      0: () => fx.open(entity.dimension, entity.location),
      [`0-${tell - hold - 1}`]: () => player.isValid && turnTo(entity, player.location, 25),
      [`${tell - hold}-${tell - 1}`]: () => glide(entity, facing(entity), pace),
      [tell]: () => {
        glide(entity, facing(entity), 0);
        bite(mind);
      },
    },
    length,
    rest: pause(mind),
    stop: () => hunt(mind),
  });
}

/** A checked place behind somebody's back, with nothing in between. @param {Player} player @returns {Vector3 | undefined} */
function behind(player) {
  const { dimension, location } = player;
  const { x, z } = facing(player);
  for (const turn of [180, 150, 210, 115, 245]) {
    const a = (turn * Math.PI) / 180;
    const way = { x: x * Math.cos(a) - z * Math.sin(a), y: 0, z: x * Math.sin(a) + z * Math.cos(a) };
    const floor = floorUnder(dimension, up(at(location, way, S.step.behind), 1), 3)?.at;
    if (!floor || Math.abs(floor.y - location.y) > 1.3) continue;
    const place = { x: floor.x, y: Math.round(floor.y * 16) / 16, z: floor.z };
    if (isRoomy(dimension, { ...place, y: Math.ceil(place.y - 0.05) }, 0, HEIGHT) && canSee(dimension, player.getHeadLocation(), up(place, 1.4))) return place;
  }
  return undefined;
}

/** She comes apart into hair and stands behind them. One heel clicks, a path under their feet shows where she will cut; then they have a moment. @param {Mind} mind @param {Player} player */
function slip(mind, player) {
  const { entity, data } = mind;
  const { apart, tell, width, spent, after } = S.step;
  let way = facing(entity);
  const there = () => player.isValid && player.dimension.id === entity.dimension.id;
  act(mind, {
    name: "step",
    event: "jjk:apart",
    steps: {
      0: () => fx.apart(entity.dimension, entity.location),
      [apart]: () => {
        const place = there() && isPrey(player) ? behind(player) : undefined;
        if (place) entity.tryTeleport(place, { checkForBlocks: true }); // without room she comes back where she was
        const here = place ?? entity.location;
        if (there()) way = heading(here, player.location);
        turnTo(entity, at(here, way, 4));
        data.open = true;
        entity.triggerEvent("jjk:behind");
        fx.behind(entity.dimension, here, way, S.snip.reach, width, tell);
      },
      [apart + tell]: () => bite(mind, way),
      [apart + tell + spent]: () => entity.triggerEvent("jjk:spent"),
    },
    length: apart + tell + spent + after,
    rest: pause(mind, "step"),
    stop: () => hunt(mind),
  });
}

/** Whom a blade that moves from one point to the next meets. @param {Mind} mind @param {Vector3} from @param {Vector3} way @param {number} long @param {number} width @param {number} height how far above the feet it flies */
function inPath({ entity }, from, way, long, width, height) {
  const middle = up(at(from, way, long / 2), -height);
  return victimsNear(entity.dimension, middle, long / 2 + width, 1.8).filter((victim) => {
    const { off } = nearestOnRay(from, way, long, { ...bodyCentre(victim), y: from.y });
    return off <= width / 2 + victim.getAABB().extent.x;
  });
}

/** The shears fly down a path, stand in the ground for a moment and come back to her hand. @param {Mind} mind @param {Player} player */
function fling(mind, player) {
  const { entity } = mind;
  const { tell, width, speed, stuck, damage, push, after } = S.throw;
  const { dimension, location: feet } = entity;
  const way = heading(feet, player.location);
  const high = 1.2;
  const hand = up(at(feet, way, 0.6), high);
  const long = Math.max(2, clearDistance(dimension, hand, way, S.throw.most + 1) - 0.4);
  const flight = Math.ceil(long / speed);
  const [lands, leaves, home] = [tell + flight, tell + flight + stuck, tell + 2 * flight + stuck];
  const back = { x: -way.x, y: 0, z: -way.z };
  let reach = long; // less, if somebody has built a wall by then
  /** @type {Entity | undefined} */
  let model;
  /** @type {Set<string>} */
  const met = new Set();
  /** One tick of flight, between two distances from her hand. @param {number} from @param {number} to @param {Vector3} dir @param {number} tick */
  const fly = (from, to, dir, tick) => {
    const start = at(hand, way, from);
    fx.carry(model, at(hand, way, to), tick);
    for (const victim of from === to ? [] : inPath(mind, start, dir, Math.abs(to - from), width, high)) {
      if (met.has(victim.id)) continue;
      met.add(victim.id);
      if (strike(entity, victim, damage, { push, from: start })) fx.wound(dimension, victim.location, dir);
    }
  };
  act(mind, {
    name: "throw",
    event: "jjk:throw",
    steps: {
      0: () => {
        turnTo(entity, player.location);
        fx.aims(dimension, feet, way, long + 0.6, width, tell);
      },
      [tell]: () => {
        reach = Math.min(long, Math.max(0.5, clearDistance(dimension, hand, way, long + 0.4) - 0.4));
        model = fx.shears(dimension, hand, way);
      },
      [tell + 5]: () => entity.triggerEvent("jjk:empty"),
      [`${tell}-${lands - 1}`]: (tick) => fly(Math.min(reach, (tick - tell) * speed), Math.min(reach, (tick - tell + 1) * speed), way, tick - tell),
      [lands]: () => {
        met.clear();
        const end = at(hand, way, reach);
        const place = fx.sticks(dimension, model, end);
        fx.aims(dimension, { ...end, y: place.y }, back, reach + 0.6, width, stuck);
      },
      [leaves]: () => fx.returns(dimension, model, at(hand, way, reach)),
      [`${leaves}-${home - 1}`]: (tick) => fly(Math.max(0, reach - (tick - leaves) * speed), Math.max(0, reach - (tick - leaves + 1) * speed), back, tick - leaves),
      [home]: () => {
        if (model?.isValid) model.remove();
        entity.triggerEvent("jjk:catch");
        fx.caught(dimension, entity.location, way);
      },
    },
    length: home + after,
    rest: pause(mind, "throw"),
    stop: () => {
      fx.lost(model);
      hunt(mind);
    },
  });
}

/** Three cuts, one after the other, each down a path of its own towards where they stand by then. @param {Mind} mind @param {Player} player */
function cuts(mind, player) {
  const { entity } = mind;
  const { tell, count, length, width, damage, push, after } = S.cuts;
  /** @type {{ from: Vector3, way: Vector3, long: number } | undefined} */
  let lane;
  const aim = (/** @type {number} */ turn) => {
    const way = player.isValid && player.dimension.id === entity.dimension.id ? heading(entity.location, player.location) : facing(entity);
    turnTo(entity, at(entity.location, way, 4));
    const from = at(entity.location, way, 0.5);
    lane = { from, way, long: Math.max(2, clearDistance(entity.dimension, up(from, 1), way, length)) };
    fx.draws(entity.dimension, from, way, lane.long, width, tell, turn);
  };
  const cut = () => {
    if (!lane) return;
    const { from, way } = lane;
    const long = Math.min(lane.long, Math.max(1, clearDistance(entity.dimension, up(from, 1), way, length))); // a wall built by now is safe
    fx.cut(entity.dimension, from, way, long);
    for (const victim of inPath(mind, up(from, 1), way, long, width, 1)) {
      if (strike(entity, victim, damage, { push })) fx.wound(entity.dimension, victim.location, way);
    }
  };
  /** @type {Record<string, () => void>} */
  const steps = {};
  for (let turn = 0; turn <= count; turn++) {
    steps[turn * tell] = () => {
      if (turn > 0) cut();
      if (turn < count) aim(turn);
    };
  }
  steps[count * tell + 8] = () => entity.triggerEvent("jjk:spent");
  act(mind, { name: "cuts", event: "jjk:cuts", steps, length: count * tell + 8 + after, rest: pause(mind, "cuts"), stop: () => hunt(mind) });
}

/** The shears fall, and she has to pick them up. @param {Mind} mind */
function stagger(mind) {
  const { entity } = mind;
  act(mind, {
    name: "stagger",
    event: "jjk:flinch",
    steps: { 7: () => fx.drops(entity.dimension, at(entity.location, facing(entity), 0.6)), 23: () => fx.open(entity.dimension, entity.location, 1.2) },
    length: S.stagger,
    rest: 6,
    stop: () => hunt(mind),
  });
}

// ---------------------------------------------------------------- always

/** Heels, by the way she covers: that is how people know she is coming. @param {Mind} mind */
function click({ entity, data }) {
  const here = entity.location;
  const gone = data.print ? flat(here, data.print) : Infinity;
  const fast = data.stage === "fight";
  if (gone < (fast ? S.stride.run : S.stride.walk)) return;
  if (gone < 4 && entity.isOnGround) fx.heel(entity.dimension, here, fast ? 1.2 : 1.6);
  data.print = here;
}

/** Has she stood in daylight for too long? @param {Mind} mind @param {number} now */
function isMorning({ entity, data }, now) {
  if (now < data.sun) return false;
  data.sun = now + 20;
  const bright = entity.dimension.id === "minecraft:overworld" && world.getTimeOfDay() < 12500 && !isDark(entity.dimension, entity.location);
  data.night ||= !bright;
  data.day = bright ? data.day + 20 : 0;
  return data.day >= (data.night ? S.dawn : S.byDay);
}

export function registerSlitWoman() {
  think(TYPE, {
    every: EVERY,

    start(entity) {
      const now = system.currentTick;
      /** @type {Rumour} */
      const data = {
        stage: "stand", since: now, who: undefined, seen: now, looked: false, again: false, doubts: 0, rage: false, bare: false, question: undefined, shown: false, hold: 0,
        open: false, first: false, ready: { step: now, throw: now + 60, cuts: now }, print: undefined, night: false, day: 0, sun: now,
      };
      const known = entity.getDynamicProperty(MEMORY);
      if (typeof known !== "string") return data;
      // Her chunk was gone for a while. What she was in the middle of is over: a fight goes on, a question starts again.
      Object.assign(data, JSON.parse(known));
      const fights = data.stage === "fight";
      const goes = data.stage === "leave" || data.stage === "end";
      data.stage = fights ? "fight" : goes ? "leave" : "stand";
      data.bare = fights;
      system.run(() => {
        if (entity.isValid) entity.triggerEvent(!fights ? (goes ? "jjk:leave" : "jjk:stand") : data.rage ? "jjk:fury" : "jjk:fight");
      });
      return data;
    },

    step(mind, now) {
      const { stage, since } = mind.data;
      if (stage === "stand" || stage === "walk") approach(mind, chosen(mind), now);
      else if (stage === "confused" && now - since >= S.confused) endPuzzle(mind, chosen(mind));
      else if (stage === "fight") fight(mind, chosen(mind), now);
    },

    always(mind, now) {
      const { entity, data } = mind;
      if (data.stage === "end") return;
      click(mind);
      const player = chosen(mind);
      if (player) {
        data.seen = now;
        if (!player.hasTag("jjk:asked")) player.addTag("jjk:asked"); // her chunk was gone for a while
      }
      if (data.stage === "ask") {
        if (player && flat(player.location, entity.location) <= S.letGo) {
          fx.domain(entity.dimension, entity.location, player.location, now - data.since);
          return turnTo(entity, player.location, 14);
        }
        hush(mind);
        return stepBack(mind);
      }
      const alone = data.who !== undefined && now - data.seen >= S.lostFor;
      if (alone || (data.stage === "leave" && !isDoing(mind) && now - data.since >= S.leaving) || (isMorning(mind, now) && !isDoing(mind))) goodbye(mind);
    },

    hurt(mind, { attacker }) {
      const { data } = mind;
      if (data.stage === "end" || !isPrey(attacker)) return;
      if (data.stage !== "fight") return begin(mind, attacker);
      if (!chosen(mind)) choose(mind, attacker);
      if (data.open) stagger(mind); // caught before she could cut
    },

    flinch(mind) {
      const { data } = mind;
      if (data.stage === "ask" || data.stage === "end" || isDoing(mind, "sweet")) return;
      const player = chosen(mind);
      if (data.stage !== "fight" && player) begin(mind, player);
      stagger(mind);
    },

    die: ({ entity }, killer) => {
      fx.falls(entity.dimension, entity.location, killer?.location ?? entity.location);
    },

    spoils: ({ entity }, player, first) => leaveTool(entity, player, "shears", first),

    end(mind) {
      if (!mind.data) return;
      hush(mind);
      release(mind);
    },
  });

  // Somebody is standing there. Only at night, only on level ground, and best where one would see her.
  addSpawner(TYPE, (player) => {
    if (player.dimension.id !== "minecraft:overworld" || world.getTimeOfDay() < 12500) return false;
    const place = stageFor(player, S.stage);
    if (!place) return false;
    const { x, z } = heading(place, player.location);
    const woman = player.dimension.spawnEntity(TYPE, place, { initialRotation: (Math.atan2(-x, z) * 180) / Math.PI });
    fx.arrive(player.dimension, place);
    const mind = mindOf(woman);
    if (mind?.data) choose(mind, player);
    return true;
  });

  // While she asks or takes a sweet, neither can hurt the other. The entity file says the same for her side; this also covers techniques.
  world.beforeEvents.entityHurt.subscribe((event) => {
    const { hurtEntity, damageSource } = event;
    for (const mind of mindsOf(TYPE)) {
      const { id, data } = mind;
      if (data?.stage !== "ask" && !isDoing(mind, "sweet")) continue;
      if (hurtEntity.id === id || (hurtEntity.id === data.who && damageSource.damagingEntity?.id === id)) event.cancel = true;
    }
  });

  world.afterEvents.entityHurt.subscribe(({ hurtEntity }) => hurtAt.set(hurtEntity.id, system.currentTick), { entityTypes: ["minecraft:player"] });
  world.afterEvents.playerLeave.subscribe(({ playerId }) => hurtAt.delete(playerId));
  // The tag is saved with the player; she may be long gone.
  world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
    if (initialSpawn && !mindsOf(TYPE).some(({ data }) => data?.who === player.id)) player.removeTag("jjk:asked");
  });
}

/**
 * Ten Shadows: Shadow Call, Hunt, Merge and the Eight-Handled Wheel, the ritual in which a shikigami is won, and the Shadow Garden's law.
 *  - Only the dogs are there from the start. Every other one has to be beaten first, by you alone: when somebody else hits it, the ritual is void.
 *  - Whoever is won leaves a talisman in the inventory. It calls its creature, and it is what Merge reads: talismans side by side in one row,
 *    in any order, become one creature. Without such a row Merge takes the ones that are out.
 *  - Who falls rests for a while. When one dog falls, its strength goes to the other: Divine Dog: Totality.
 * What the creatures do is in shikigami.js.
 */
import { EntityDamageCause, Player as PlayerClass, system, world } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { castMove, giveKit, startEffect } from "./abilities.js";
import { heading } from "./brain.js";
import { isValidTarget, push, targetsNear, techniqueDamage } from "./combat.js";
import { DOMAINS, GRADES, MERGED, MOVES, SHADOW, SHADOWS } from "./config.js";
import { show } from "./forms.js";
import { giveEffect } from "./infinity.js";
import * as fx from "./shadows_fx.js";
import { act, adapted, blowAfter, HUNTED, isShadow, onFall, rise, shadeOf, shadesOf, sink, sinkAll, wildOf } from "./shikigami.js";
import { add, aimedAt, bodyCentre, length, roomFor, safely, sub } from "./space.js";
import { addXp, getState, saveState } from "./state.js";
import { join, toast, tr, txt } from "./ui.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("./state.js").PlayerState} PlayerState */
/** @typedef {import("./state.js").ShadowKey} ShadowKey */
/** @typedef {import("./shikigami.js").Shade} Shade */
/** @typedef {import("./shikigami.js").Body} Body */
/** @typedef {import("./abilities.js").CastResult} CastResult */
/** @typedef {keyof typeof MERGED} MergedKey */

const ALL = /** @type {ShadowKey[]} */ (Object.keys(SHADOWS));
/** The picture of an item, for a form. @param {string} item */
const picture = (item) => ["textures", "items", item.replace(":", "_")].join("/");
/** Everybody but the one nobody has ever tamed: nine talismans, one row. */
const NINE = ALL.filter((key) => key !== "mahoraga");
const RECIPES = /** @type {MergedKey[]} */ (Object.keys(MERGED)).sort((a, b) => MERGED[b].from.length - MERGED[a].from.length);
/** @type {Map<string, ShadowKey>} */
const BY_SEAL = new Map(ALL.map((key) => [SHADOWS[key].item, key]));
const ROW = 9;

/** The talismans this player should carry. @param {PlayerState} st @returns {string[]} */
export const sealsOf = (st) => (st.technique === "ten_shadows" ? st.shadows.tamed.map((key) => SHADOWS[key].item) : []);
export const SEALS = ALL.map((key) => SHADOWS[key].item);

/** @param {string} key */
const nameOf = (key) => tr(`jjk.shadow.${key}.name`);
/** @param {number} ticks */
const seconds = (ticks) => String(Math.ceil(ticks / 20));
/** @param {PlayerState} st @param {string} key */
const restOf = (st, key) => Math.max(0, (st.fallen[key] ?? 0) - system.currentTick);

// ---------------------------------------------------------------- Shadow Call

/** A place in the sorcerer's own shadow, a step ahead and to the side. @param {Player} player @param {number} i @param {number} of */
function placeFor(player, i, of) {
  const way = heading({ x: 0, y: 0, z: 0 }, player.getViewDirection());
  const turn = of === 1 ? 0 : (i / (of - 1) - 0.5) * Math.min(5.2, 1.1 * of);
  const far = MOVES.shadow_call.ahead;
  return add(player.location, { x: way.x * Math.cos(turn) - way.z * Math.sin(turn), y: 0, z: way.x * Math.sin(turn) + way.z * Math.cos(turn) }, far);
}

/** @param {Player} player @param {ShadowKey} key @param {number} ticks @param {number} [i] @param {number} [of] @returns {Shade[]} */
function call(player, key, ticks, i = 0, of = 1) {
  const { bodies } = SHADOWS[key];
  const st = getState(player);
  // of two dogs only one is left: it carries the strength of both
  if (key === "dogs" && restOf(st, "dog") > 0) {
    const one = rise(player, "totality", "jjk:totality", placeFor(player, i, of), { ticks });
    return one ? [one] : [];
  }
  return bodies.flatMap((type, n) => rise(player, key, /** @type {Body} */ (type), placeFor(player, i + n, of + bodies.length - 1), { ticks }) ?? []);
}

/** How many different ones are out. @param {string} playerId @returns {string[]} */
const calledBy = (playerId) => [...new Set(shadesOf(playerId).map(({ key }) => key))];
/** @param {string} playerId @param {string} key */
const sendAway = (playerId, key) => shadesOf(playerId).filter((shade) => shade.key === key).forEach(sink);
/** What a creature is made of. @param {string} key @returns {string[]} */
const partsOf = (key) => (Object.hasOwn(MERGED, key) ? MERGED[/** @type {MergedKey} */ (key)].from : key === "totality" ? ["dogs"] : [key]);

/** All that are fit, at once. @param {Player} player @param {number} ticks @returns {number} */
export function swarm(player, ticks) {
  const st = getState(player);
  const out = calledBy(player.id).flatMap(partsOf);
  const ready = st.shadows.tamed.filter((key) => !out.includes(key) && restOf(st, key) === 0);
  ready.forEach((key, i) => call(player, key, ticks, i, ready.length));
  return ready.length;
}

/** @param {Player} player @param {PlayerState} st @param {boolean} maximum @returns {CastResult} */
export function castShadowCall(player, st, maximum) {
  const { most, ticks, maximum: all } = MOVES.shadow_call;
  if (player.isSneaking) {
    void openBox(player);
    return { ce: 0, cooldown: 10, kept: true };
  }
  if (maximum) {
    if (swarm(player, all.ticks) === 0) return "jjk.toast.shadows_none";
    fx.call(player, 5);
    toast(player, "jjk.toast.shadows_all", undefined, "shadows");
    return undefined;
  }
  const key = st.shadows.chosen;
  const out = calledBy(player.id);
  if (out.some((other) => partsOf(other).includes(key))) {
    sendAway(player.id, /** @type {string} */ (out.find((other) => partsOf(other).includes(key))));
    return { ce: 0, cooldown: 10 };
  }
  const rest = restOf(st, key);
  if (rest > 0) return ["jjk.toast.shadow_rests", seconds(rest)];
  while (out.length >= most) sendAway(player.id, /** @type {string} */ (out.shift()));
  if (call(player, key, ticks).length === 0) return "jjk.toast.shadows_none";
  fx.call(player, 1.6);
  return undefined;
}

/** A talisman in the hand: that one, now. @param {Player} player @param {string} item */
export function useSeal(player, item) {
  const key = BY_SEAL.get(item);
  if (!key) return;
  const st = getState(player);
  if (st.technique === "ten_shadows" && st.shadows.tamed.includes(key)) st.shadows.chosen = key;
  castMove(player, "shadow_call");
}
/** @param {string | undefined} item */
export const isSeal = (item) => item !== undefined && BY_SEAL.has(item);

// ---------------------------------------------------------------- the Shadow Box

/** @param {Player} player */
async function openBox(player) {
  const st = getState(player);
  const form = new ActionFormData().title(tr("jjk.box.title")).body(tr("jjk.box.body", [String(st.shadows.tamed.length), String(ALL.length)]));
  for (const key of ALL) {
    const { gradeIndex, item } = SHADOWS[key];
    const tamed = st.shadows.tamed.includes(key);
    const rest = restOf(st, key);
    const line = tamed ? (rest > 0 ? tr("jjk.box.rests", [seconds(rest)]) : tr(st.shadows.chosen === key ? "jjk.box.chosen" : "jjk.box.yours"))
      : st.gradeIndex < gradeIndex ? tr("jjk.box.grade", { rawtext: [tr(`jjk.grade.${GRADES[gradeIndex].id}`)] }) : tr("jjk.box.ritual");
    form.button(join(nameOf(key), txt("\n"), line), picture(item));
  }
  const picked = (await show(player, form))?.selection;
  const key = picked === undefined ? undefined : ALL[picked];
  if (!key || !player.isValid) return;
  const now = getState(player);
  if (now.technique !== "ten_shadows") return;
  if (now.shadows.tamed.includes(key)) {
    now.shadows.chosen = key;
    saveState(player);
    toast(player, "jjk.toast.shadow_chosen", undefined, "good");
    fx.call(player, 1);
    return;
  }
  const refused = await askRitual(player, key);
  if (refused) toast(player, refused, undefined, "bad");
}

/** What it is, what it can do, and the question. @param {Player} player @param {ShadowKey} key @returns {Promise<string | undefined>} why not */
async function askRitual(player, key) {
  const st = getState(player);
  if (st.gradeIndex < SHADOWS[key].gradeIndex) return "jjk.toast.ritual_grade";
  const form = new ActionFormData().title(nameOf(key))
    .body(join(tr(`jjk.shadow.${key}.what`), txt("\n\n"), tr(`jjk.shadow.${key}.how`), txt("\n\n"), tr("jjk.ritual.rules", [seconds(SHADOW.ring.ticks)])))
    .button(tr("jjk.ritual.begin")).button(tr("jjk.ritual.later"));
  if ((await show(player, form))?.selection !== 0) return undefined;
  return beginRitual(player, key);
}

// ---------------------------------------------------------------- the ritual

/** Whose ritual somebody else has a hand in. @type {Set<string>} */
const helped = new Set();

/** @param {Player} player @param {ShadowKey} key @returns {string | undefined} why not */
export function beginRitual(player, key) {
  const st = getState(player);
  if (st.technique !== "ten_shadows" || st.shadows.tamed.includes(key)) return undefined;
  if (st.gradeIndex < SHADOWS[key].gradeIndex) return "jjk.toast.ritual_grade";
  if (wildOf(player.id)) return "jjk.toast.ritual_on";
  const { ticks, reach, ahead } = SHADOW.ring;
  const way = heading({ x: 0, y: 0, z: 0 }, player.getViewDirection());
  const place = add(player.location, way, ahead);
  const shade = rise(player, key, /** @type {Body} */ (SHADOWS[key].bodies[0]), place, { ticks: ticks + 40, wild: true });
  if (!shade) return "jjk.toast.shadows_none";
  helped.delete(player.id);
  const centre = { ...player.location };
  const until = system.currentTick + ticks;
  fx.ritual(player, place);
  toast(player, "jjk.toast.ritual", undefined, "shadows");
  const over = () => {
    helped.delete(player.id);
    sink(shade);
  };
  startEffect("ritual", player, (now) => {
    if (shade.gone || shadeOf(shade.id) !== shade) return true;
    if (now < until && length(sub(player.location, centre)) <= reach) {
      if (now % 20 < 2) fx.ritualEdge(player, shade.entity.location);
      return false;
    }
    toast(player, now < until ? "jjk.toast.ritual_left" : "jjk.toast.ritual_late", undefined, "bad");
    over();
    return true;
  }, over);
  return undefined;
}

/** It is beaten, and from now on it is yours. @param {Player} player @param {ShadowKey} key */
export function tame(player, key) {
  const st = getState(player);
  if (st.shadows.tamed.includes(key)) return;
  st.shadows.tamed = ALL.filter((other) => other === key || st.shadows.tamed.includes(other));
  st.shadows.chosen = key;
  saveState(player);
  giveKit(player);
  const { gradeUp } = addXp(player, SHADOWS[key].xp);
  fx.tamed(player);
  toast(player, "jjk.toast.tamed", undefined, "shadows");
  if (!gradeUp) return;
  giveKit(player);
  toast(player, "jjk.toast.grade_up", [GRADES[getState(player).gradeIndex].id], "epic");
}

/** @param {Shade} shade */
function fell(shade) {
  const { master, key, wild } = shade;
  if (!master.isValid) return;
  const st = getState(master);
  if (wild) {
    if (helped.delete(master.id)) toast(master, "jjk.toast.ritual_void", undefined, "bad");
    else if (isShadow(shade)) tame(master, /** @type {ShadowKey} */ (key));
    return;
  }
  const until = system.currentTick + SHADOW.rest;
  if (key === "dogs") {
    // one falls, and the other takes over what it was
    const other = shadesOf(master.id).find((one) => one.key === "dogs");
    st.fallen.dog = until;
    if (!other) st.fallen.dogs = until;
    else if (other.entity.isValid) {
      const place = { ...other.entity.location };
      sink(other);
      rise(master, "totality", "jjk:totality", place, { ticks: Math.max(200, other.until - system.currentTick) });
      toast(master, "jjk.toast.totality", undefined, "shadows");
      return;
    }
  } else for (const part of partsOf(key)) st.fallen[part] = until;
  toast(master, "jjk.toast.shadow_fell", [seconds(SHADOW.rest)], "bad");
}

// ---------------------------------------------------------------- Hunt

/** Whoever throws the prey away comes last, so that the others still find it where it was. */
const LATE = ["charge", "erupt"];
/** Whom each player hunts. @type {Map<string, { foe: Entity, until: number }>} */
const hunts = new Map();
/** @param {string} playerId */
function endHunt(playerId) {
  const hunt = hunts.get(playerId);
  hunts.delete(playerId);
  if (hunt?.foe.isValid && ![...hunts.values()].some(({ foe }) => foe.id === hunt.foe.id)) hunt.foe.removeTag(HUNTED);
}

/** @param {Player} player @param {PlayerState} st @returns {CastResult} */
export function castShadowHunt(player, st) {
  const { aim, tagged, claw, step } = MOVES.shadow_hunt;
  const foe = aimedAt(player, targetsNear(player, player.location, aim), aim, 12);
  if (!foe) return "jjk.toast.no_target";
  if (player.isSneaking) {
    if (length(sub(foe.location, player.location)) > step.range) return "jjk.toast.no_target";
    return stepTo(player, foe) ? { ce: step.ce, cooldown: step.cooldown } : "jjk.toast.no_room";
  }
  endHunt(player.id);
  const until = system.currentTick + tagged;
  hunts.set(player.id, { foe, until });
  foe.addTag(HUNTED);
  startEffect("hunt", player, (now) => {
    const hunt = hunts.get(player.id);
    if (!hunt || hunt.until !== until) return true; // a newer one
    if (now < until && isValidTarget(player, foe)) {
      if (now % 10 < 2) fx.mark(foe);
      return false;
    }
    endHunt(player.id);
    return true;
  }, () => endHunt(player.id));
  fx.hunt(player, foe);
  const pack = shadesOf(player.id);
  if (pack.length === 0) {
    const way = heading(player.location, foe.location);
    fx.shadowClaw(player, foe, way);
    if (techniqueDamage(player, foe, claw)) push(foe, { x: way.x * 0.3, z: way.z * 0.3 }, 0.3);
    return undefined;
  }
  for (const shade of pack) shade.next = Math.max(shade.next, system.currentTick + SHADOW.breath); // now they wait for the word
  // one blow after the other: two at once, and the game lets only the harder one through
  const apart = Math.min(10, 50 / pack.length);
  const first = Math.max(...pack.map(blowAfter));
  const turnOf = (/** @type {Shade} */ { type }) => LATE.indexOf(SHADOW.acts[type].act);
  pack.sort((a, b) => turnOf(a) - turnOf(b)).forEach((shade, i) => system.runTimeout(() => safely(() => {
    if (!shade.gone && shade.entity.isValid && foe.isValid && !reachable(shade, foe)) closer(shade, foe);
    if (foe.isValid) act(shade, foe);
  }), Math.max(1, Math.round(1 + first * 0.5 + apart * i - blowAfter(shade)))));
  return undefined;
}

/** @param {Shade} shade @param {Entity} foe */
const reachable = (shade, foe) => length(sub(shade.entity.location, foe.location)) <= SHADOW.acts[shade.type].range;
/** Too far away: it goes down here and comes up beside the prey. @param {Shade} shade @param {Entity} foe */
function closer(shade, foe) {
  const back = heading(foe.location, shade.entity.location);
  const spot = add(foe.location, back, Math.min(4, SHADOW.acts[shade.type].range * 0.6));
  fx.sink(shade.entity.dimension, shade.entity.location, 1);
  if (shade.entity.tryTeleport(spot, { checkForBlocks: true })) fx.rise(shade.entity.dimension, spot, 1, false);
}

/** Into your own shadow, and out of theirs. @param {Player} player @param {Entity} foe */
function stepTo(player, foe) {
  const { behind } = MOVES.shadow_hunt.step;
  const way = heading(player.location, foe.location);
  const from = { ...player.location };
  for (const far of [behind, -behind]) {
    const spot = roomFor(player.dimension, add(foe.location, way, far));
    if (!spot) continue;
    player.teleport(spot, { facingLocation: bodyCentre(foe) });
    fx.step(player.dimension, from, spot);
    return true;
  }
  return false;
}

// ---------------------------------------------------------------- Merge

/** Which talisman lies in which slot. @param {Player} player @returns {(ShadowKey | undefined)[]} */
function sealsIn(player) {
  const container = player.getComponent("minecraft:inventory")?.container;
  return Array.from({ length: container?.size ?? 0 }, (_, slot) => BY_SEAL.get(container?.getItem(slot)?.typeId ?? ""));
}

/**
 * The recipe that lies side by side in one row, in any order. The rows of the bag come first, from the top, then the hotbar; in a row the
 * leftmost counts, unless a greater one shares a talisman with it. Exported so it can be tested without a world.
 * @param {(string | undefined)[]} slots @returns {MergedKey | "nine" | undefined}
 */
export function readRows(slots) {
  /** @type {[MergedKey | "nine", readonly string[]][]} */
  const wanted = [["nine", NINE], ...RECIPES.map((key) => /** @type {[MergedKey, readonly string[]]} */ ([key, MERGED[key].from]))];
  for (const start of [ROW, 2 * ROW, 3 * ROW, 0]) {
    const row = slots.slice(start, start + ROW);
    const found = wanted.flatMap(([key, from]) => Array.from({ length: ROW - from.length + 1 }, (_, first) => ({ key, first, end: first + from.length, all: from.every((part) => row.slice(first, first + from.length).includes(part)) })))
      .filter(({ all }) => all);
    if (found.length === 0) continue;
    const left = found.reduce((a, b) => (b.first < a.first ? b : a));
    return found.filter(({ first }) => first < left.end).reduce((a, b) => (b.end - b.first > a.end - a.first ? b : a)).key;
  }
  return undefined;
}

/** @param {Player} player @param {PlayerState} st @param {boolean} maximum @returns {CastResult} */
export function castShadowMerge(player, st, maximum) {
  if (player.isSneaking) {
    void openRecipes(player);
    return { ce: 0, cooldown: 10, kept: true };
  }
  const out = calledBy(player.id);
  const key = readRows(sealsIn(player)) ?? RECIPES.find((recipe) => MERGED[recipe].from.every((part) => out.includes(part)));
  if (!key) return "jjk.toast.merge_none";
  if (key === "nine") {
    if (swarm(player, MOVES.shadow_call.maximum.ticks) === 0) return "jjk.toast.shadows_none";
    fx.call(player, 5);
    toast(player, "jjk.toast.shadows_all", undefined, "shadows");
    return { kept: true };
  }
  const { from, body } = MERGED[key];
  const rest = Math.max(...from.map((part) => restOf(st, part)));
  if (rest > 0) return ["jjk.toast.shadow_rests", seconds(rest)];
  if (out.includes(key)) return "jjk.toast.merge_out";
  // whoever is out already runs together into one
  const places = shadesOf(player.id).filter((shade) => partsOf(shade.key).some((part) => /** @type {readonly string[]} */ (from).includes(part)));
  const at = placeFor(player, 0, 1);
  fx.merge(player, places.map(({ entity }) => ({ ...entity.location })), at, from.length);
  places.forEach(sink);
  const left = calledBy(player.id);
  while (left.length >= MOVES.shadow_call.most) sendAway(player.id, /** @type {string} */ (left.shift()));
  startEffect("merge", player, mergeSoon(player, key, /** @type {Body} */ (body), at, maximum ? MOVES.shadow_merge.maximum.ticks : MOVES.shadow_merge.ticks));
  return undefined;
}

const MERGE_TICKS = 16;
/** @param {Player} player @param {MergedKey} key @param {Body} body @param {Vector3} at @param {number} ticks */
function mergeSoon(player, key, body, at, ticks) {
  const due = system.currentTick + MERGE_TICKS;
  return (/** @type {number} */ now) => {
    if (now < due) return false;
    if (rise(player, key, body, at, { ticks })) toast(player, `jjk.toast.${key}`, undefined, "shadows");
    return true;
  };
}

/** @param {Player} player */
async function openRecipes(player) {
  const st = getState(player);
  const form = new ActionFormData().title(tr("jjk.recipes.title")).body(tr("jjk.recipes.body"));
  /** @type {(MergedKey | "nine")[]} */
  const keys = [.../** @type {MergedKey[]} */ (Object.keys(MERGED)), "nine"];
  const from = (/** @type {MergedKey | "nine"} */ key) => /** @type {readonly ShadowKey[]} */ (key === "nine" ? NINE : MERGED[key].from);
  for (const key of keys) {
    const missing = from(key).filter((part) => !st.shadows.tamed.includes(part));
    form.button(join(tr(`jjk.shadow.${key}.name`), txt("\n"), missing.length > 0 ? tr("jjk.recipes.missing", [String(missing.length)]) : tr("jjk.recipes.lay")));
  }
  const picked = (await show(player, form))?.selection;
  if (picked === undefined || !player.isValid) return;
  const key = keys[picked];
  const missing = from(key).filter((part) => !getState(player).shadows.tamed.includes(part));
  const parts = join(...from(key).flatMap((part, i) => [txt(`${i > 0 ? "\n" : ""}${missing.includes(part) ? "§7" : "§h"}`), nameOf(part), txt("§r")]));
  const page = new ActionFormData().title(tr(`jjk.shadow.${key}.name`)).body(join(tr(`jjk.shadow.${key}.what`), txt("\n\n"), parts));
  page.button(tr(missing.length > 0 ? "jjk.recipes.back" : "jjk.recipes.do"));
  if ((await show(player, page))?.selection !== 0 || missing.length > 0 || !player.isValid) return;
  toast(player, layRow(player, from(key)) ? "jjk.toast.merge_laid" : "jjk.toast.merge_no_room", undefined, "good");
}

/** Puts these talismans side by side at the start of the first row of the bag, and what lay there where they were. @param {Player} player @param {readonly ShadowKey[]} parts */
export function layRow(player, parts) {
  const container = player.getComponent("minecraft:inventory")?.container;
  if (!container || container.size < 2 * ROW) return false;
  if (parts.some((part) => !sealsIn(player).includes(part))) return false;
  parts.forEach((part, i) => {
    const slot = sealsIn(player).indexOf(part);
    if (slot !== ROW + i) container.swapItems(slot, ROW + i, container);
  });
  const row = sealsIn(player).slice(ROW, 2 * ROW);
  return parts.every((part, i) => row[i] === part);
}

// ---------------------------------------------------------------- the Eight-Handled Wheel

/** @typedef {{ player: Player, used: Map<string, number>, until: number, turned: number, turns: number, look: ReturnType<typeof fx.wheel> }} Wheel */
/** @type {Map<string, Wheel>} */
const wheels = new Map();
/** @param {string} playerId */
export const hasWheel = (playerId) => wheels.has(playerId);

/** @param {Player} player @param {PlayerState} st @param {boolean} maximum @returns {CastResult} */
export function castWheel(player, st, maximum) {
  const { ticks, most, maximum: full } = MOVES.wheel;
  if (player.isSneaking) {
    if (!st.shadows.tamed.includes("mahoraga")) {
      const refused = beginRitual(player, "mahoraga");
      if (!refused) fx.treasure(player);
      return refused ?? { kept: true };
    }
    if (calledBy(player.id).includes("mahoraga")) {
      sendAway(player.id, "mahoraga");
      return { ce: 0, cooldown: 10, kept: true };
    }
    const rest = restOf(st, "mahoraga");
    if (rest > 0) return ["jjk.toast.shadow_rests", seconds(rest)];
    const out = calledBy(player.id);
    while (out.length >= MOVES.shadow_call.most) sendAway(player.id, /** @type {string} */ (out.shift()));
    if (call(player, "mahoraga", MOVES.shadow_call.ticks).length === 0) return "jjk.toast.shadows_none";
    fx.treasure(player);
    toast(player, "jjk.toast.mahoraga", undefined, "shadows");
    return { kept: true };
  }
  dropWheel(player.id);
  const until = system.currentTick + ticks;
  /** @type {Wheel} */
  const wheel = { player, used: new Map(), until, turned: 0, turns: 0, look: fx.wheel(player) };
  if (maximum) {
    for (const cause of Object.values(EntityDamageCause)) wheel.used.set(cause, most);
    const health = player.getComponent("minecraft:health");
    if (health) health.setCurrentValue(Math.min(health.effectiveMax, health.currentValue + full.heal));
    for (const bad of ["poison", "wither", "slowness", "weakness", "blindness"]) safely(() => player.removeEffect(bad));
    wheel.look.turn(8);
  }
  wheels.set(player.id, wheel);
  startEffect("wheel", player, (now) => {
    if (wheels.get(player.id) !== wheel) return true;
    wheel.look.follow(player);
    if (now < until) return false;
    dropWheel(player.id);
    return true;
  }, () => dropWheel(player.id));
  return undefined;
}

/** @param {string} playerId */
function dropWheel(playerId) {
  wheels.get(playerId)?.look.remove();
  wheels.delete(playerId);
}

/** @param {import("@minecraft/server").EntityHurtBeforeEvent} event */
function onHurt(event) {
  const wheel = wheels.get(event.hurtEntity.id);
  if (!wheel || !(event.damage > 0) || event.cancel) return;
  const { cause } = event.damageSource;
  if (cause === EntityDamageCause.void || cause === EntityDamageCause.selfDestruct) return;
  const now = system.currentTick;
  const { step, most, gap } = MOVES.wheel;
  const turns = now - wheel.turned >= gap && (wheel.used.get(cause) ?? 0) < most;
  event.damage *= adapted(wheel.used, cause, { step, most }, turns);
  if (!turns) return;
  wheel.turned = now;
  wheel.turns++;
  const { turns: count, player } = wheel;
  const used = Math.round((wheel.used.get(cause) ?? 0) * 100);
  system.run(() => safely(() => {
    wheel.look.turn(count);
    if (player.isValid) toast(player, "jjk.toast.adapted", [String(used)], "good");
  }));
}

// ---------------------------------------------------------------- Chimera Shadow Garden

/** The ground is one shadow: they sink into it, and things come out of it under them. All your own come at once. @param {Player} player @param {Vector3} centre @returns {import("./domain_laws.js").Law} */
export function gardenLaw(player, centre) {
  const { radius, ticks, rise: from } = DOMAINS.ten_shadows;
  const st = getState(player);
  st.fallen = {}; // in the garden nobody stays down
  const before = new Set(shadesOf(player.id).map(({ id }) => id));
  swarm(player, ticks);
  const opens = system.currentTick + fx.GARDEN.closes;
  const shuts = system.currentTick + ticks - fx.GARDEN.opens;
  /** @type {Map<string, Entity>} */
  const inside = new Map();
  let next = opens;
  /** @param {Vector3} at @param {number} n */
  const under = (at, n) => {
    fx.gardenSign(player.dimension, at, from.radius, from.warn);
    system.runTimeout(() => safely(() => {
      if (!player.isValid || system.currentTick > shuts + from.warn) return;
      fx.gardenRise(player.dimension, at, n);
      for (const foe of targetsNear(player, at, from.radius + 0.6)) if (techniqueDamage(player, foe, from.damage)) push(foe, { x: 0, z: 0 }, from.lift);
    }), from.warn);
  };
  return {
    take(target) {
      inside.set(target.id, target);
      giveEffect(target, "slowness", 12, from.mired);
    },
    step(now) {
      if (now < next || now >= shuts) return;
      next = now + from.every;
      for (const [id, foe] of inside) if (!isValidTarget(player, foe) || length(sub(foe.location, centre)) > radius) inside.delete(id);
      const all = [...inside.values()];
      const first = Math.floor(now / from.every);
      for (let i = 0; i < Math.min(from.many, all.length); i++) under({ ...all[(first + i) % all.length].location }, first + i);
    },
    close() {
      inside.clear();
      for (const shade of shadesOf(player.id)) if (!before.has(shade.id)) sink(shade);
    },
  };
}

// ---------------------------------------------------------------- setup

/** Everything of theirs goes: another technique, death, another dimension. @param {string} playerId */
export function endShadows(playerId) {
  sinkAll(playerId);
  dropWheel(playerId);
  endHunt(playerId);
}

export function registerTenShadows() {
  onFall(fell);
  world.beforeEvents.entityHurt.subscribe(onHurt);
  world.afterEvents.entityHurt.subscribe(({ hurtEntity, damageSource }) => {
    const shade = shadeOf(hurtEntity.id);
    const by = damageSource.damagingEntity;
    if (!shade?.wild || !by || helped.has(shade.master.id)) return;
    const owner = by instanceof PlayerClass ? by.id : shadeOf(by.id)?.master.id;
    if (owner === undefined || owner === shade.master.id) return;
    helped.add(shade.master.id);
    if (shade.master.isValid) toast(shade.master, "jjk.toast.ritual_helped", undefined, "bad");
  });
  world.afterEvents.playerLeave.subscribe(({ playerId }) => endShadows(playerId));
  world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
    if (!initialSpawn) endShadows(player.id);
  });
}

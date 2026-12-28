/**
 * What the player reads above the hotbar: toasts, what the move in the hand is up to, and with the simple HUD the energy bar as well.
 * The panel at the top left is in hud.js, the Handbook in handbook.js and journal.js.
 * Glyph cells are drawn by dev/tools/make_ui_art.py (glyph_E2.png); keep the two maps in step.
 */
import { EquipmentSlot, system, world } from "@minecraft/server";
import { pebbleOut } from "./boogie_woogie.js";
import { CE, GRADES, HANDBOOK_ITEM, MOVES } from "./config.js";
import { drawPanel } from "./hud.js";
import { pictureBy } from "./pictures.js";
import { getState, hasMove, inZone, maxCe, movesOf } from "./state.js";

export { openHandbook } from "./handbook.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").RawMessage} RawMessage */
/** @typedef {import("./state.js").PlayerState} PlayerState */
/** @typedef {import("./state.js").MoveKey} MoveKey */
/** @typedef {import("./state.js").TechniqueKey} TechniqueKey */
/** The last eight are the words of a maximum form. @typedef {"info" | "good" | "bad" | "epic" | "blue" | "red" | "purple" | "domain" | "palace" | "frames" | "garden" | "shadows"} Tone */

// ---------------------------------------------------------------- glyphs

/** @param {number} cell */
const glyph = (cell) => String.fromCharCode(0xe200 + cell);

/** First cell of each bar style. Cells 0-8: fill with a bright tip, 9: full and continued, 10: emblem, 11: end cap. */
const BAR = { calm: 0x00, low: 0x10, zone: 0x20 };
const BAR_CELLS = 5;
const STEPS_PER_CELL = 8;
const GRADE_BADGE = GRADES.map((_, i) => glyph(0x30 + i));
/** @type {Record<MoveKey, string>} */
const MOVE_GLYPH = {
  blue: glyph(0x40), red: glyph(0x41), infinity: glyph(0x42), purple: glyph(0x43),
  dismantle: glyph(0x47), cleave: glyph(0x48), spiderweb: glyph(0x49), fuga: glyph(0x4a),
  clap: glyph(0x4b), fake_clap: glyph(0x4c), partner_swap: glyph(0x4d), pebble: glyph(0x4e),
  frame_run: glyph(0x50), freeze_frame: glyph(0x51), missing_frame: glyph(0x52), top_speed: glyph(0x53),
  shadow_call: glyph(0x54), shadow_hunt: glyph(0x55), shadow_merge: glyph(0x56), wheel: glyph(0x57),
};
const LOCK = glyph(0x44);
const CLOCK = glyph(0x45);
const BOOK = glyph(0x46);

/** @param {number} share 0..1 @param {keyof typeof BAR} style */
function bar(share, style) {
  const first = BAR[style];
  const total = BAR_CELLS * STEPS_PER_CELL;
  const steps = share <= 0 ? 0 : Math.max(1, Math.min(total, Math.round(share * total)));
  let out = glyph(first + 10);
  for (let i = 0; i < BAR_CELLS; i++) {
    const left = steps - i * STEPS_PER_CELL;
    out += glyph(first + (left > STEPS_PER_CELL ? 9 : Math.max(0, left)));
  }
  return out + glyph(first + 11);
}

// ---------------------------------------------------------------- HUD and toasts

const RESEND_TICKS = 40;
const LINGER_TICKS = 60; // how long the HUD stays after the last reason to show it
const HIT_RECENT_TICKS = 100;
const TOAST_TICKS = 44;
const TOAST_LONG_TICKS = 120;
const EPIC_HOLD_TICKS = 30; // a big moment is not overwritten straight away
const NEWS_TICKS = 24; // news shorter on the screen than this was not read: it comes back
const WAITING_TOASTS = 2; // more than this is old news by the time it shows
const LONG_TOASTS = new Set(["jjk.toast.welcome", "jjk.toast.grade_up", "jjk.toast.technique", "jjk.toast.met"]);
const GRADE_TOASTS = new Set(["jjk.toast.locked", "jjk.toast.grade_up"]);
/** News, unlike an answer to a tap: when something else takes its place too early, it shows again after that. */
const NEWS = new Set([...LONG_TOASTS, "jjk.toast.exorcised", ...["tamed", "totality", "shadow_fell", "ritual_left", "ritual_late", "ritual_void", "ritual_helped"].map((key) => `jjk.toast.${key}`)]);
/** @type {Record<Tone, string>} */
const TONE = { info: "§f", good: "§6", bad: "§7", epic: "§l§f", blue: "§l§b", red: "§l§c", purple: "§l§d", domain: "§l§f", palace: "§l§h", frames: "§l§h", garden: "§l§9", shadows: "§l§9" };

/** @typedef {{ key: string, message: RawMessage, epic: boolean, lasts: number, from: number, until: number }} Toast */
/**
 * @typedef {object} Screen
 * @property {Toast | null} toast
 * @property {Toast[]} waiting
 * @property {string} sent
 * @property {number} sentAt
 * @property {number} activeAt
 */
/** @type {Map<string, Screen>} */
const screens = new Map();
world.afterEvents.playerLeave.subscribe(({ playerId }) => void screens.delete(playerId));

/** @param {string} id */
function screenOf(id) {
  let screen = screens.get(id);
  if (!screen) {
    screen = { toast: null, waiting: [], sent: "", sentAt: -RESEND_TICKS, activeAt: -LINGER_TICKS };
    screens.set(id, screen);
  }
  return screen;
}

/** @type {Map<string, MoveKey>} */
const MOVE_BY_ITEM = new Map(Object.entries(MOVES).map(([key, move]) => [move.item, /** @type {MoveKey} */ (key)]));

/** @param {Player} player */
function heldItem(player) {
  return player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId;
}

// Function declarations on purpose: handbook.js and this file import each other, and only these exist before either has run.

/** @param {number} ticks */
export function seconds(ticks) {
  return String(Math.ceil(ticks / 20));
}
/** @param {string} key @param {string[] | RawMessage} [args] @returns {RawMessage} */
export function tr(key, args) {
  return args ? { translate: key, with: args } : { translate: key };
}
/** @param {string} text @returns {RawMessage} */
export function txt(text) {
  return { text };
}
/** @param {RawMessage[]} parts @returns {RawMessage} */
export function join(...parts) {
  return { rawtext: parts };
}
/** @param {number} index */
export function gradeName(index) {
  return tr(`jjk.grade.${GRADES[index].id}`);
}
/** The grade's little badge, for a line of text. @param {number} index */
export function gradeBadge(index) {
  return txt(GRADE_BADGE[index]);
}
/** @param {MoveKey} key */
export function moveName(key) {
  return tr(`jjk.move.${key}.name`);
}
/** @param {TechniqueKey} key */
export function techniqueName(key) {
  return tr(`jjk.technique.${key}`);
}

/** The held move: its own icon when usable, a clock or a lock when not. @param {PlayerState} st @param {MoveKey} key @param {number} now @returns {RawMessage[]} */
function moveParts(st, key, now) {
  const move = MOVES[key];
  if (!movesOf(st).includes(key)) return [txt(`${LOCK} §7`), moveName(key)];
  if (!hasMove(st, key)) return [txt(`${LOCK} §7`), moveName(key), txt(" §6"), gradeName(move.gradeIndex)];
  if (key === "infinity") {
    return st.infinity
      ? [txt(`${MOVE_GLYPH[key]} §f`), moveName(key), txt(" "), tr("jjk.hud.on")]
      : [txt(`${MOVE_GLYPH[key]} §7`), moveName(key), txt(" "), tr("jjk.hud.off")];
  }
  if (key === "pebble" && pebbleOut(st.id)) return [txt(`${MOVE_GLYPH[key]} §f`), tr("jjk.hud.swap")];
  if (key === "freeze_frame" && pictureBy(st.id)) return [txt(`${MOVE_GLYPH[key]} §f`), tr("jjk.hud.kick")];
  if (key === "shadow_call") return [txt(`${MOVE_GLYPH[key]} §f`), tr(`jjk.shadow.${st.shadows.chosen}.name`)];
  const wait = (st.cooldowns[key] ?? 0) - now;
  if (wait > 0) return [txt(`${MOVE_GLYPH[key]} §7`), moveName(key), txt(` §r${CLOCK} §f${seconds(wait)}`)];
  const cost = MOVES[key].ce;
  if (!st.freeCe && st.ce < cost) {
    return [txt(`${MOVE_GLYPH[key]} §7`), moveName(key), txt(" §f"), tr("jjk.hud.needs", [String(cost)])];
  }
  return [txt(`${MOVE_GLYPH[key]} §f`), moveName(key)];
}

/** @param {PlayerState} st @param {string | undefined} held @param {number} now @returns {RawMessage[]} */
function detailParts(st, held, now) {
  const key = held === undefined ? undefined : MOVE_BY_ITEM.get(held);
  if (key) return moveParts(st, key, now);
  if (inZone(st, now)) return [tr("jjk.hud.zone", [seconds(st.zoneUntil - now)])];
  if (held === HANDBOOK_ITEM) {
    const next = GRADES[st.gradeIndex + 1];
    return [txt(`${BOOK} §7`), next ? tr("jjk.hud.xp", [String(st.xp), String(next.xp)]) : tr("jjk.hud.xp_max", [String(st.xp)])];
  }
  return [];
}

/** How long this one has to itself. @param {Toast} toast */
const holds = (toast) => (toast.epic ? EPIC_HOLD_TICKS : NEWS_TICKS);

/** @param {Screen} screen @param {Toast} toast */
function showLater(screen, toast) {
  if (NEWS.has(toast.key)) screen.waiting = [...screen.waiting.filter(({ key }) => key !== toast.key), toast].slice(-WAITING_TOASTS);
}

/** @param {Player} player @param {PlayerState} st @param {number} now */
export function hud(player, st, now) {
  const screen = screenOf(player.id);
  const shown = screen.toast;
  if (shown && (now >= shown.until || (screen.waiting.length > 0 && now - shown.from >= holds(shown)))) {
    const next = screen.waiting.shift();
    screen.toast = next ? { ...next, from: now, until: now + next.lasts } : null;
  }
  const toastPart = screen.toast?.message;
  drawPanel(player, st, now);

  /** @type {RawMessage[]} */
  const parts = [];
  if (st.settings.hud === "simple") {
    const held = heldItem(player);
    const max = maxCe(st);
    const zone = inZone(st, now);
    const busy =
      st.ce < max || zone || st.infinity || toastPart !== undefined || now - st.lastHitTick < HIT_RECENT_TICKS ||
      held === HANDBOOK_ITEM || (held !== undefined && MOVE_BY_ITEM.has(held));
    if (busy) screen.activeAt = now;
    if (now - screen.activeAt < LINGER_TICKS) {
      const share = st.ce / max;
      const style = zone ? "zone" : share < CE.lowWarning ? "low" : "calm";
      parts.push(txt(`§r${GRADE_BADGE[st.gradeIndex]} ${bar(share, style)} §f${Math.floor(st.ce)}`));
      const detail = toastPart ? [toastPart] : detailParts(st, held, now);
      if (detail.length > 0) parts.push(txt("  §r"), ...detail);
    }
  } else if (toastPart) {
    parts.push(toastPart);
  } else if (st.settings.hud === "new") {
    parts.push(...detailParts(st, heldItem(player), now));
  }

  if (parts.length === 0) {
    screen.sent = ""; // stop sending; the game fades the old line out
    return;
  }
  const message = join(...parts);
  const key = JSON.stringify(message);
  if (key === screen.sent && now - screen.sentAt < RESEND_TICKS) return;
  player.onScreenDisplay.setActionBar(message);
  screen.sent = key;
  screen.sentAt = now;
}

/**
 * A short line in the HUD. Safe to call from anywhere, including before-events (it then shows on the next HUD tick).
 * @param {Player} player @param {string} langKey @param {string[]} [withArgs] @param {Tone} [tone]
 */
export function toast(player, langKey, withArgs, tone = "info") {
  try {
    const now = system.currentTick;
    const screen = screenOf(player.id);
    /** @type {string[] | RawMessage | undefined} */
    let args = withArgs;
    if (withArgs && GRADE_TOASTS.has(langKey)) {
      const index = GRADES.findIndex((grade) => grade.id === withArgs[0]);
      if (index >= 0) args = join(gradeName(index));
    } else if (withArgs && langKey === "jjk.toast.technique") {
      args = join(techniqueName(/** @type {TechniqueKey} */ (withArgs[0])));
    } else if (withArgs && langKey === "jjk.toast.met") {
      args = join(tr(`entity.${withArgs[0]}.name`));
    }
    const colour = langKey === "jjk.toast.grade_up" ? "§l§6" : TONE[tone] ?? TONE.info;
    const lasts = LONG_TOASTS.has(langKey) ? TOAST_LONG_TICKS : TOAST_TICKS;
    const epic = !["info", "good", "bad"].includes(tone);
    /** @type {Toast} */
    const fresh = { key: langKey, message: join(txt(colour), tr(langKey, args)), epic, lasts, from: now, until: now + lasts };
    screen.waiting = screen.waiting.filter(({ key }) => key !== langKey);
    const shown = screen.toast;
    if (shown && shown.key !== langKey && now < shown.until && now - shown.from < holds(shown)) {
      if (shown.epic && !epic) return showLater(screen, fresh);
      showLater(screen, shown);
    }
    screen.toast = fresh;
    hud(player, getState(player), now);
  } catch {
    // Read-only moment or a player who just left: the HUD loop shows it if they are still here.
  }
}

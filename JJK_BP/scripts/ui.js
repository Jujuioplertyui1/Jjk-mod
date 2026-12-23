/**
 * Everything the player reads: the action-bar HUD, toasts and the Handbook forms.
 * Glyph cells are drawn by dev/tools/make_ui_art.py (glyph_E2.png); keep the two maps in step.
 */
import { EquipmentSlot, GameMode, system, world } from "@minecraft/server";
import { ActionFormData, FormCancelationReason, ModalFormData } from "@minecraft/server-ui";
import { giveKit } from "./abilities.js";
import { BLACK_FLASH, CE, DASH, GRADES, HANDBOOK_ITEM, MOVES, MOVE_ORDER, PARTICLE_LEVELS } from "./config.js";
import { getState, hasMove, inZone, maxCe, output, saveState, setGrade } from "./state.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").RawMessage} RawMessage */
/** @typedef {import("./state.js").PlayerState} PlayerState */
/** @typedef {keyof typeof MOVES} MoveKey */
/** @typedef {"info" | "good" | "bad" | "epic"} Tone */

// ---------------------------------------------------------------- glyphs

/** @param {number} cell */
const glyph = (cell) => String.fromCharCode(0xe200 + cell);

/** First cell of each bar style. Cells 0-8: fill with a bright tip, 9: full and continued, 10: emblem, 11: end cap. */
const BAR = { calm: 0x00, low: 0x10, zone: 0x20 };
const BAR_CELLS = 5;
const STEPS_PER_CELL = 8;
const GRADE_BADGE = GRADES.map((_, i) => glyph(0x30 + i));
/** @type {Record<MoveKey, string>} */
const MOVE_GLYPH = { blue: glyph(0x40), red: glyph(0x41), infinity: glyph(0x42), purple: glyph(0x43) };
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
const LONG_TOASTS = new Set(["jjk.toast.welcome", "jjk.toast.grade_up"]);
const GRADE_TOASTS = new Set(["jjk.toast.locked", "jjk.toast.grade_up"]);
/** @type {Record<Tone, string>} */
const TONE = { info: "§f", good: "§6", bad: "§7", epic: "§l§f" };

/**
 * @typedef {object} Screen
 * @property {{ message: RawMessage, epic: boolean, from: number, until: number } | null} toast
 * @property {string} sent
 * @property {number} sentAt
 * @property {number} activeAt
 */
/** @type {Map<string, Screen>} */
const screens = new Map();
world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  screens.delete(playerId);
  reading.delete(playerId);
});

/** @param {string} id */
function screenOf(id) {
  let screen = screens.get(id);
  if (!screen) {
    screen = { toast: null, sent: "", sentAt: -RESEND_TICKS, activeAt: -LINGER_TICKS };
    screens.set(id, screen);
  }
  return screen;
}

/** @type {Map<string, MoveKey>} */
const MOVE_BY_ITEM = new Map(MOVE_ORDER.map((key) => [MOVES[/** @type {MoveKey} */ (key)].item, /** @type {MoveKey} */ (key)]));

/** @param {Player} player */
function heldItem(player) {
  return player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId;
}

/** @param {number} ticks */
const seconds = (ticks) => String(Math.ceil(ticks / 20));

/** @param {string} key @param {string[] | RawMessage} [args] @returns {RawMessage} */
const tr = (key, args) => (args ? { translate: key, with: args } : { translate: key });
/** @param {string} text @returns {RawMessage} */
const txt = (text) => ({ text });
/** @param {RawMessage[]} parts @returns {RawMessage} */
const join = (...parts) => ({ rawtext: parts });
/** @param {number} index */
const gradeName = (index) => tr(`jjk.grade.${GRADES[index].id}`);
/** @param {MoveKey} key */
const moveName = (key) => tr(`jjk.move.${key}.name`);

/** The held move: its own icon when usable, a clock or a lock when not. @param {PlayerState} st @param {MoveKey} key @param {number} now @returns {RawMessage[]} */
function moveParts(st, key, now) {
  const move = MOVES[key];
  if (!hasMove(st, key)) return [txt(`${LOCK} §7`), moveName(key), txt(" §6"), gradeName(move.gradeIndex)];
  if (key === "infinity") {
    return st.infinity
      ? [txt(`${MOVE_GLYPH[key]} §f`), moveName(key), txt(" "), tr("jjk.hud.on")]
      : [txt(`${MOVE_GLYPH[key]} §7`), moveName(key), txt(" "), tr("jjk.hud.off")];
  }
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

/** @param {Player} player @param {PlayerState} st @param {number} now */
export function hud(player, st, now) {
  const screen = screenOf(player.id);
  if (screen.toast && now >= screen.toast.until) screen.toast = null;
  const toastPart = screen.toast?.message;

  /** @type {RawMessage[]} */
  const parts = [];
  if (st.settings.hud) {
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
    const epic = tone === "epic";
    if (screen.toast?.epic && !epic && now - screen.toast.from < EPIC_HOLD_TICKS) return;

    /** @type {string[] | RawMessage | undefined} */
    let args = withArgs;
    if (withArgs && GRADE_TOASTS.has(langKey)) {
      const index = GRADES.findIndex((grade) => grade.id === withArgs[0]);
      if (index >= 0) args = join(gradeName(index));
    }
    const colour = langKey === "jjk.toast.grade_up" ? "§l§6" : TONE[tone] ?? TONE.info;
    const lasts = LONG_TOASTS.has(langKey) ? TOAST_LONG_TICKS : TOAST_TICKS;
    screen.toast = { message: join(txt(colour), tr(langKey, args)), epic, from: now, until: now + lasts };
    hud(player, getState(player), now);
  } catch {
    // Read-only moment or a player who just left: the HUD loop shows it if they are still here.
  }
}

// ---------------------------------------------------------------- Handbook

const BUSY_RETRY_TICKS = 10;
const BUSY_RETRIES = 12;
const ICON = "textures/items/";
/** @type {Record<MoveKey, string>} */
const MOVE_ICON = {
  blue: `${ICON}jjk_blue.png`,
  red: `${ICON}jjk_red.png`,
  infinity: `${ICON}jjk_infinity.png`,
  purple: `${ICON}jjk_hollow_purple.png`,
};
const LEVELS = /** @type {(keyof typeof PARTICLE_LEVELS)[]} */ (Object.keys(PARTICLE_LEVELS));

/** Players with the Handbook open, so a held Use never stacks two copies. @type {Set<string>} */
const reading = new Set();

/**
 * Shows a form, waiting while another screen is in the way. Undefined means closed, gave up, or the player left.
 * @template {ActionFormData | ModalFormData} T
 * @param {Player} player @param {T} form @returns {Promise<Awaited<ReturnType<T["show"]>> | undefined>}
 */
async function show(player, form) {
  for (let i = 0; i < BUSY_RETRIES && player.isValid; i++) {
    const response = await form.show(player);
    if (!response.canceled) return player.isValid ? /** @type {any} */ (response) : undefined;
    if (response.cancelationReason !== FormCancelationReason.UserBusy) return undefined;
    await system.waitTicks(BUSY_RETRY_TICKS);
  }
  return undefined;
}

/** @typedef {() => Promise<Page | undefined>} Page */

/** A list of big buttons; each leads to a page. Closing the form closes the book.
 * @param {Player} player @param {ActionFormData} form @param {{ label: RawMessage, icon?: string, to: Page }[]} buttons
 * @returns {Promise<Page | undefined>}
 */
async function menu(player, form, buttons) {
  for (const { label, icon } of buttons) form.button(label, icon);
  const picked = (await show(player, form))?.selection;
  return picked === undefined ? undefined : buttons[picked]?.to;
}

/** @param {Page} to */
const back = (to) => ({ label: tr("jjk.book.back"), to });

/** @param {Player} player @returns {Page} */
const homePage = (player) => async () => {
  const buttons = [
    { label: tr("jjk.book.stats"), icon: `${ICON}jjk_ui_stats.png`, to: statsPage(player) },
    { label: tr("jjk.book.moves"), icon: `${ICON}jjk_blue.png`, to: movesPage(player) },
    { label: tr("jjk.book.guide"), icon: `${ICON}jjk_ui_guide.png`, to: guidePage(player) },
    { label: tr("jjk.book.settings"), icon: `${ICON}jjk_ui_settings.png`, to: settingsPage(player) },
  ];
  if (player.getGameMode() === GameMode.Creative) {
    buttons.push({ label: tr("jjk.book.test"), icon: `${ICON}jjk_ui_test.png`, to: testPage(player) });
  }
  return menu(player, new ActionFormData().title(tr("jjk.book.title")), buttons);
};

/** @param {Player} player @returns {Page} */
const statsPage = (player) => async () => {
  const st = getState(player);
  const next = GRADES[st.gradeIndex + 1];
  const rows = [
    next
      ? tr("jjk.stats.xp", join(txt(String(st.xp)), txt(String(next.xp)), gradeName(st.gradeIndex + 1)))
      : tr("jjk.stats.xp_max", [String(st.xp)]),
    tr("jjk.stats.ce", [String(Math.floor(st.ce)), String(maxCe(st))]),
    tr("jjk.stats.output", [String(output(st))]),
    tr("jjk.stats.kills", [String(st.kills)]),
    tr("jjk.stats.black_flashes", [String(st.blackFlashes)]),
    tr("jjk.stats.best_chain", [String(st.bestChain)]),
  ];
  const form = new ActionFormData()
    .title(tr("jjk.book.stats"))
    .header(gradeName(st.gradeIndex))
    .label(join(...rows.flatMap((row, i) => (i === 0 ? [row] : [txt("\n"), row]))));
  return menu(player, form, [back(homePage(player))]);
};

/** @param {Player} player @returns {Page} */
const movesPage = (player) => async () => {
  const st = getState(player);
  const buttons = MOVE_ORDER.map((name) => {
    const key = /** @type {MoveKey} */ (name);
    const open = hasMove(st, key);
    const status = open ? tr("jjk.moves.ready") : tr("jjk.moves.locked", join(gradeName(MOVES[key].gradeIndex)));
    return {
      label: join(moveName(key), txt("\n"), status),
      icon: open ? MOVE_ICON[key] : `${ICON}jjk_ui_locked.png`,
      to: movePage(player, key),
    };
  });
  return menu(player, new ActionFormData().title(tr("jjk.book.moves")), [...buttons, back(homePage(player))]);
};

/** @param {Player} player @param {MoveKey} key @returns {Page} */
const movePage = (player, key) => async () => {
  const move = MOVES[key];
  const status = hasMove(getState(player), key)
    ? tr("jjk.moves.ready")
    : tr("jjk.moves.locked", join(gradeName(move.gradeIndex)));
  const cost =
    key === "infinity" ? tr("jjk.moves.cost_per_second", [String(MOVES.infinity.cePerSecond)]) : tr("jjk.moves.cost", [String(MOVES[key].ce)]);
  const form = new ActionFormData()
    .title(moveName(key))
    .body(
      join(
        status, txt("\n\n"), tr(`jjk.move.${key}.what`), txt("\n\n"), tr(`jjk.move.${key}.how`), txt("\n\n"),
        cost, txt("\n"), tr("jjk.moves.cooldown", [seconds(move.cooldown)]),
      ),
    );
  return menu(player, form, [back(movesPage(player))]);
};

/** @param {Player} player @returns {Page} */
const guidePage = (player) => async () => {
  const form = new ActionFormData().title(tr("jjk.book.guide"));
  /** @type {[string, string[]?][]} */
  const topics = [
    ["black_flash", [String(BLACK_FLASH.ce)]],
    ["zone", [seconds(BLACK_FLASH.zoneTicks)]],
    ["dash", [String(DASH.ce)]],
    ["sneak"],
    ["flyheads"],
    ["energy"],
  ];
  for (const [topic, args] of topics) form.header(tr(`jjk.guide.${topic}`)).label(tr(`jjk.guide.${topic}.text`, args));
  return menu(player, form, [back(homePage(player))]);
};

/** @param {Player} player @returns {Page} */
const settingsPage = (player) => async () => {
  const { settings } = getState(player);
  const form = new ModalFormData()
    .title(tr("jjk.book.settings"))
    .dropdown(tr("jjk.settings.particles"), LEVELS.map((level) => tr(`jjk.settings.particles.${level}`)), {
      defaultValueIndex: Math.max(0, LEVELS.indexOf(settings.particles)),
    })
    .toggle(tr("jjk.settings.hud"), { defaultValue: settings.hud })
    .toggle(tr("jjk.settings.ambience"), { defaultValue: settings.ambience })
    .submitButton(tr("jjk.settings.save"));
  const values = (await show(player, form))?.formValues;
  if (!values) return undefined;
  const st = getState(player);
  st.settings = {
    particles: LEVELS[Number(values[0])] ?? st.settings.particles,
    hud: values[1] === true,
    ambience: values[2] === true,
  };
  saveState(player);
  toast(player, "jjk.toast.saved", undefined, "good");
  return undefined;
};

/** Creative only: jump to any grade with its moves, full energy and no cooldowns. @param {Player} player @returns {Page} */
const testPage = (player) => async () => {
  const form = new ActionFormData().title(tr("jjk.book.test")).body(tr("jjk.test.body"));
  GRADES.forEach((_, i) => form.button(gradeName(i)));
  form.button(tr("jjk.book.back"));
  const picked = (await show(player, form))?.selection;
  if (picked === undefined) return undefined;
  if (picked >= GRADES.length) return homePage(player);
  if (player.getGameMode() !== GameMode.Creative) return undefined;
  setGrade(player, picked);
  const st = getState(player);
  st.ce = maxCe(st);
  st.cooldowns = {};
  for (const key of MOVE_ORDER) player.startItemCooldown(MOVES[/** @type {MoveKey} */ (key)].item, 0);
  giveKit(player);
  toast(player, "jjk.toast.grade_up", [GRADES[picked].id], "epic");
  return undefined;
};

/** @param {Player} player */
export async function openHandbook(player) {
  const { id } = player;
  if (reading.has(id)) return;
  reading.add(id);
  try {
    /** @type {Page | undefined} */
    let page = homePage(player);
    while (page && player.isValid) page = await page();
  } catch (error) {
    if (player.isValid) console.warn(`[JJK] handbook: ${error}`);
  } finally {
    reading.delete(id);
  }
}

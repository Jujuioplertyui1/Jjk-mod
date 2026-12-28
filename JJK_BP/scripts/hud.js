/**
 * The panel at the top left and the look of the buttons for the thumb.
 *
 * A script cannot draw on the screen, but the game's menu files can read the title line. So the panel travels as a title nobody sees:
 * one line in which every field has a fixed width. JJK_RP/ui/jjk_hud.json (made by dev/tools/make_hud.py, which reads FIELDS) cuts it
 * up by counting and picks a picture for each field; JJK_RP/ui/hud_screen.json hides the game's own title for such a line.
 */
import { HudElement, HudVisibility, InputMode, world } from "@minecraft/server";
import { pebbleOut } from "./boogie_woogie.js";
import { MAXIMUM, MOVES, TECHNIQUES } from "./config.js";
import { pictureBy } from "./pictures.js";
import { isWaiting } from "./projection.js";
import { hasWheel } from "./ten_shadows.js";
import { shadesOf } from "./shikigami.js";
import { hasMove, inZone, maxCe, movesOf, speedOf } from "./state.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("./state.js").PlayerState} PlayerState */
/** @typedef {import("./state.js").MoveKey} MoveKey */
/** @typedef {keyof typeof FIELDS} Field */

/** The fields in their order, each with its width. The technique's name follows at the end, as long as it likes. */
export const FIELDS = {
  on: 5, health: 3, lost: 3, energy: 3, maximum: 3, housing: 2, crest: 2, emblem: 2, state: 2,
  healthText: 7, energyText: 7, maximumText: 3,
  face0: 4, wait0: 2, face1: 4, wait1: 2, face2: 4, wait2: 2, face3: 4, wait3: 2, face4: 4, wait4: 2,
  slots: 15, side: 2,
};
export const SHOWN = "jjk:+";
export const HIDDEN = "jjk:-";
const STEPS = 40; // pictures of a bar between empty and full
const MAXIMUM_STEPS = 20;
const HOTBAR = 9;
const NOWHERE = "-";
const RESEND_TICKS = 40;
const LOST_TICKS = 14; // the health just lost stays in sight this long
const TITLE = { fadeInDuration: 0, stayDuration: 20, fadeOutDuration: 0 };
/** What our panel shows in its own way. The little figure of the player would lie on top of it. */
const REPLACED = [HudElement.Health, HudElement.PaperDoll];
const EMBLEMS = Object.keys(TECHNIQUES);

/** @typedef {{ sent: string, sentAt: number, on: boolean | null, lost: number, lostAt: number, health: number }} Panel */
/** @type {Map<string, Panel>} */
const panels = new Map();
world.afterEvents.playerLeave.subscribe(({ playerId }) => void panels.delete(playerId));

/** @param {string} id @returns {Panel} */
function panelOf(id) {
  let panel = panels.get(id);
  if (!panel) {
    panel = { sent: "", sentAt: -RESEND_TICKS, on: null, lost: 0, lostAt: 0, health: 0 };
    panels.set(id, panel);
  }
  return panel;
}

/** A share of a bar as the number of its picture: never empty while something is left, never full before it is. @param {number} share @param {number} steps */
function step(share, steps) {
  if (!(share > 0)) return 0;
  return share >= 1 ? steps : Math.max(1, Math.min(steps - 1, Math.round(share * steps)));
}
/** @param {string} letter @param {number} number */
const picture = (letter, number) => letter + String(number).padStart(2, "0");

/** What the crest shows: 3 burnt out, 4 domain, 2 zone, 1 Infinity, 5 to 7 how fast somebody with Projection Sorcery is, 0 nothing. @param {PlayerState} st @param {number} now */
function stateOf(st, now) {
  if (now < st.domainUntil) return 4;
  if (now < st.burnoutUntil) return 3;
  if (inZone(st, now)) return 2;
  if (st.infinity) return 1;
  const speed = speedOf(st, now);
  return speed > 0 ? 4 + speed : 0;
}

/** Moves that are on, or that do something else at the next tap. @param {PlayerState} st @param {MoveKey} key */
function isRunning(st, key) {
  if (key === "infinity") return st.infinity;
  if (key === "pebble") return pebbleOut(st.id);
  if (key === "freeze_frame") return pictureBy(st.id) !== undefined;
  if (key === "wheel") return hasWheel(st.id);
  if (key === "shadow_call") return shadesOf(st.id).some((shade) => shade.key === st.shadows.chosen);
  return key === "missing_frame" && isWaiting(st.id);
}

/**
 * One button: its picture (technique, move, state) and the seconds on it. States: 0 ready, 1 waiting, 2 too little energy, 3 running, 4 ready at maximum.
 * @param {PlayerState} st @param {MoveKey} key @param {number} index @param {number} now @returns {[string, string]}
 */
function faceOf(st, key, index, now) {
  /** @param {number} state @param {number} [ticks] @returns {[string, string]} */
  const face = (state, ticks = 0) => [`b${EMBLEMS.indexOf(st.technique)}${index}${state}`, ticks > 0 ? String(Math.min(99, Math.ceil(ticks / 20))) : ""];
  if (now < st.burnoutUntil) return face(1, st.burnoutUntil - now);
  if (isRunning(st, key)) return face(3);
  const wait = (st.cooldowns[key] ?? 0) - now;
  if (wait > 0) return face(1, wait);
  if (!st.freeCe && st.ce < MOVES[key].ce) return face(2);
  return face(st.armed ? 4 : 0);
}

/** @param {PlayerState} st @param {number} now */
function maximumFace(st, now) {
  if (now < st.burnoutUntil) return "bmx3";
  if (st.armed) return "bmx2";
  return st.freeCe || st.maximum >= MAXIMUM.full ? "bmx1" : "bmx0";
}

/** Where in the hotbar each button's item lies: a to i, or nowhere. @param {Player} player @param {string[]} items */
function placesOf(player, items) {
  const container = player.getComponent("minecraft:inventory")?.container;
  const held = Array.from({ length: HOTBAR }, (_, slot) => container?.getItem(slot)?.typeId);
  return items.map((item) => {
    const slot = held.indexOf(item);
    return slot < 0 ? NOWHERE : String.fromCharCode(97 + slot);
  });
}

/** @param {Player} player */
export function onTouch(player) {
  return player.inputInfo.lastInputModeUsed === InputMode.Touch;
}

/** @param {Player} player @param {PlayerState} st @param {Panel} panel @param {number} now @returns {Record<Field, string>} */
function fieldsOf(player, st, panel, now) {
  const health = player.getComponent("minecraft:health");
  const most = health?.effectiveMax || 20;
  const left = Math.max(0, health?.currentValue ?? 0);
  if (left < panel.health) panel.lostAt = now;
  if (left >= panel.lost || now - panel.lostAt > LOST_TICKS) panel.lost = left;
  panel.health = left;

  const max = maxCe(st);
  const full = st.freeCe ? MAXIMUM.full : st.maximum;
  const buttons = onTouch(player) ? st.settings.buttons : "off";
  const keys = movesOf(st);
  const places = buttons === "off" ? Array(5).fill(NOWHERE) : placesOf(player, [...keys.map((key) => MOVES[key].item), MAXIMUM.item]);
  const faces = keys.map((key, i) => (hasMove(st, key) ? faceOf(st, key, i, now) : ["b000", ""]));
  return {
    on: SHOWN,
    health: picture("h", step(left / most, STEPS)),
    lost: picture("g", step(panel.lost / most, STEPS)),
    energy: picture("c", step(st.ce / max, STEPS)),
    maximum: picture("m", step(full / MAXIMUM.full, MAXIMUM_STEPS)),
    housing: `f${st.gradeIndex}`, crest: `k${st.gradeIndex}`, emblem: `t${EMBLEMS.indexOf(st.technique)}`, state: `s${stateOf(st, now)}`,
    healthText: `${Math.ceil(left)}/${Math.round(most)}`, energyText: `${Math.floor(st.ce)}/${max}`,
    maximumText: st.gradeIndex < MAXIMUM.gradeIndex ? "" : full >= MAXIMUM.full ? "MAX" : String(Math.floor(full)),
    face0: faces[0][0], wait0: faces[0][1], face1: faces[1][0], wait1: faces[1][1], face2: faces[2][0], wait2: faces[2][1],
    face3: faces[3][0], wait3: faces[3][1], face4: maximumFace(st, now), wait4: "",
    slots: places.map((place, i) => `~${i}${place}`).join(""),
    side: `~${buttons === "off" ? "n" : buttons[0]}`,
  };
}

/** The whole line but the name. @param {Record<Field, string>} fields */
export function pack(fields) {
  let line = "";
  for (const [key, width] of Object.entries(FIELDS)) line += fields[/** @type {Field} */ (key)].slice(0, width).padStart(width);
  return line;
}

/** Shows, renews or clears the panel. The game's own hearts step aside only while it is there. @param {Player} player @param {PlayerState} st @param {number} now */
export function drawPanel(player, st, now) {
  const panel = panelOf(player.id);
  const on = st.settings.hud === "new";
  if (!on && panel.on === false) return;
  const line = on ? pack(fieldsOf(player, st, panel, now)) : HIDDEN;
  const key = line + st.technique;
  if (on && key === panel.sent && now - panel.sentAt < RESEND_TICKS) return;
  player.onScreenDisplay.setTitle(on ? { rawtext: [{ text: line }, { translate: `jjk.technique.${st.technique}` }] } : line, TITLE);
  if (panel.on !== on) player.onScreenDisplay.setHudVisibility(on ? HudVisibility.Hide : HudVisibility.Reset, REPLACED);
  panel.on = on;
  panel.sent = key;
  panel.sentAt = now;
}

/** After a respawn or in a new dimension the game has forgotten both, so everything is said again. @param {string} playerId */
export function forgetPanel(playerId) {
  panels.delete(playerId);
}

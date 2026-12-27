/**
 * The MAX gauge. It fills in a fight; when it is full, the MAX item turns the next move into its maximum form.
 * A move with a form of its own has a `maximum` block in config; every other one simply hits harder for a moment.
 */
import { system } from "@minecraft/server";
import { MAXIMUM, MOVES } from "./config.js";
import * as fx from "./fx.js";
import { getState } from "./state.js";
import { toast } from "./ui.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("./state.js").PlayerState} PlayerState */

/** @param {PlayerState} st */
export function maximumReady(st) {
  return st.gradeIndex >= MAXIMUM.gradeIndex && (st.freeCe || st.maximum >= MAXIMUM.full);
}

/** Something happened in a fight. @param {Player} player @param {number} amount */
export function chargeMaximum(player, amount) {
  const st = getState(player);
  if (st.gradeIndex < MAXIMUM.gradeIndex || !(amount > 0) || st.maximum >= MAXIMUM.full || system.currentTick < st.chargeFrom) return;
  st.maximum = Math.min(MAXIMUM.full, st.maximum + Math.min(amount, MAXIMUM.most));
  if (st.maximum < MAXIMUM.full || st.freeCe) return;
  fx.maximumFull(player);
  toast(player, "jjk.toast.maximum_full", undefined, "good");
}

/** What a maximum form does by itself does not fill the gauge again, however long it lasts. @param {PlayerState} st */
export function restMaximum(st) {
  st.chargeFrom = Math.max(st.chargeFrom, system.currentTick + MAXIMUM.restTicks);
}

/** The MAX item or button: arms the next move, or takes it back. @param {Player} player @returns {string | undefined} a lang key when it refused */
export function pressMaximum(player) {
  const st = getState(player);
  if (system.currentTick < st.burnoutUntil) return "jjk.toast.burnout";
  if (!maximumReady(st)) return "jjk.toast.maximum_empty";
  st.armed = !st.armed;
  if (st.armed) fx.maximumArmed(player);
  toast(player, st.armed ? "jjk.toast.maximum_armed" : "jjk.toast.maximum_off", undefined, st.armed ? "good" : "info"); // not "epic": the next refusal must be read at once
  return undefined;
}

/**
 * Asked before the cast, because some moves land in the very same tick.
 * @param {PlayerState} st @param {import("./state.js").MoveKey} key @returns {boolean} whether this cast goes out at maximum
 */
export function openMaximum(st, key) {
  if (!st.armed || !maximumReady(st)) return false;
  if (!("maximum" in MOVES[key])) st.boostUntil = system.currentTick + MAXIMUM.boostTicks;
  return true;
}

/** And after it. @param {PlayerState} st @param {boolean} used false: the move was refused, or this use of it had no maximum form */
export function closeMaximum(st, used) {
  if (!used) {
    st.boostUntil = 0;
    return;
  }
  st.armed = false;
  st.maximum = 0;
  restMaximum(st);
}

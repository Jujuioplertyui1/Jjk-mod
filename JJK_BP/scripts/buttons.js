/**
 * Tap to cast. A button on the HUD can do one thing only: choose a slot of the hotbar. On a touch screen that is enough:
 * a slot with one of our moves casts at once, and the hand goes back to what it held. The same goes for a tap on the hotbar itself.
 * With a mouse or a controller nothing changes, because there people scroll through their slots.
 * The buttons themselves are in JJK_RP/ui/jjk_hud.json, what they show in hud.js.
 */
import { world } from "@minecraft/server";
import { castMove, useMaximum } from "./abilities.js";
import { MAXIMUM, MOVES } from "./config.js";
import { onTouch } from "./hud.js";
import { getState } from "./state.js";
import { isSeal, useSeal } from "./ten_shadows.js";

/** @typedef {import("@minecraft/server").Player} Player */

const HOTBAR = 9;
/** @type {Map<string, string>} */
const MOVE_BY_ITEM = new Map(Object.entries(MOVES).map(([key, move]) => [move.item, key]));
/** @param {string | undefined} typeId */
const isMove = (typeId) => typeId !== undefined && (typeId === MAXIMUM.item || MOVE_BY_ITEM.has(typeId) || isSeal(typeId));

/** The slot to go back to: the last one, unless that would leave a move in the hand. @param {Player} player @param {number} last */
function restingSlot(player, last) {
  const container = player.getComponent("minecraft:inventory")?.container;
  if (!container) return last;
  const free = [last, ...Array(HOTBAR).keys()].find((slot) => !isMove(container.getItem(slot)?.typeId));
  return free ?? last;
}

/** @param {Player} player */
const tapsToCast = (player) => getState(player).settings.buttons !== "off" && onTouch(player);

/** A chosen slot cannot be chosen again, so no tap would reach a move that is already in the hand. @param {Player} player */
export function restHand(player) {
  if (!tapsToCast(player)) return;
  const now = player.selectedSlotIndex;
  if (!isMove(player.getComponent("minecraft:inventory")?.container?.getItem(now)?.typeId)) return;
  const back = restingSlot(player, now);
  if (back !== now) player.selectedSlotIndex = back;
}

/** @param {import("@minecraft/server").PlayerHotbarSelectedSlotChangeAfterEvent} event */
function onSlot({ player, itemStack, newSlotSelected, previousSlotSelected }) {
  if (!player.isValid || !tapsToCast(player)) return;
  const typeId = itemStack?.typeId ?? player.getComponent("minecraft:inventory")?.container?.getItem(newSlotSelected)?.typeId;
  if (typeId === undefined || !isMove(typeId)) return; // our own way back ends here too: it never leads to a move
  const back = restingSlot(player, previousSlotSelected);
  if (back !== newSlotSelected) player.selectedSlotIndex = back;
  if (typeId === MAXIMUM.item) useMaximum(player);
  else if (isSeal(typeId)) useSeal(player, typeId);
  else castMove(player, MOVE_BY_ITEM.get(typeId) ?? "");
}

export function registerButtons() {
  world.afterEvents.playerHotbarSelectedSlotChange.subscribe((event) => {
    try {
      onSlot(event);
    } catch (error) {
      console.warn(`[JJK] buttons: ${error}`);
    }
  });
}

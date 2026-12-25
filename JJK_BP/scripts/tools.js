/**
 * Cursed tools: what the stronger curses leave behind. No technique needed, and they never break.
 */
import { ItemStack } from "@minecraft/server";
import { TOOLS } from "./config.js";

/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Player} Player */

/**
 * A curse leaves its tool to whoever exorcised it: always the first time, after that now and then. For `spoils` in brain.js.
 * @param {Entity} curse @param {Player} player @param {keyof typeof TOOLS} key @param {boolean} first
 */
export function leaveTool(curse, player, key, first) {
  const { item, again } = TOOLS[key];
  if (!first && Math.random() >= again) return;
  const { x, y, z } = curse.location;
  curse.dimension.spawnItem(new ItemStack(item), { x, y: y + 0.6, z });
}

export function registerTools() {}

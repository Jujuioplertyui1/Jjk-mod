/** Every item is a button: it starts a move, or opens the book. */
import { ITEMS } from "./data/tables.js";
import { ItemStack } from "@minecraft/server";
import { report } from "./core/seq.js";
import { use } from "./moves/cast.js";
import { has, state } from "./state.js";

const TWO = { lucky_draw: ["lucky_draw", "fan"], closing_time: ["closing_time", "half_shut"], side_door: ["side_door", "trapdoor"], bell_ringer: ["bell_ringer", "ring_out"], open_arcade: ["open_arcade"], hex_sense: ["hex_sense"] };
const SKILL = { lucky_draw: "draw", closing_time: "close", side_door: "door", bell_ringer: "bell", open_arcade: "open", hex_sense: "sense" };
/** open: shows the book. */
export function register(registry, open) {
  registry.registerCustomComponent("gs:use", { onUse: ({ source: p, itemStack }) => {
    const item = itemStack?.typeId.slice(3);
    if (item === "shift_book") { open(p); return; }
    const moves = TWO[item]; if (moves) use(p, p.isSneaking && moves[1] ? moves[1] : moves[0]);
  } });
}
export const itemOf = (skill) => Object.keys(SKILL).find((i) => SKILL[i] === skill);
/** Puts an item into the bag, unless it is there already. */
export function give(p, item) {
  try {
    const bag = p.getComponent("minecraft:inventory")?.container; if (!bag || !ITEMS.includes(item)) return false;
    for (let i = 0; i < bag.size; i++) if (bag.getItem(i)?.typeId === `gs:${item}`) return false;
    const left = bag.addItem(new ItemStack(`gs:${item}`)); if (left) p.dimension.spawnItem(left, p.location); return true;
  } catch (e) { report("give", e); return false; }
}
/** What somebody starts with, and what they get for every skill they open. */
export function kit(p) { const st = state(p); let n = give(p, "shift_book") ? 1 : 0; for (const item in SKILL) if (has(st, SKILL[item]) && give(p, item)) n++; return n > 0; }

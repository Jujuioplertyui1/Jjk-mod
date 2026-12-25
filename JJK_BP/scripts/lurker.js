/**
 * The Lurker's script side: how it arrives, and what a Black Flash close by does to it.
 * It decides on its own when to strike; the script only hears about it and lets the ground break open.
 */
import { world } from "@minecraft/server";
import { think } from "./brain.js";
import { addSpawner, findHide } from "./curses.js";
import * as fx from "./fx.js";

/** @typedef {import("@minecraft/server").Entity} Entity */

const LURKER = "jjk:lurker";

export function registerLurker() {
  think(LURKER, {
    every: 10,
    start: () => ({}),
    step() {},
  });

  // Already flat on the ground, where nobody was looking.
  addSpawner(LURKER, (player) => {
    const bed = findHide(player);
    if (!bed) return false;
    player.dimension.spawnEntity(LURKER, bed.at, { initialRotation: bed.yaw });
    return true;
  });

  world.afterEvents.dataDrivenEntityTrigger.subscribe(({ entity }) => {
    if (entity.isValid) fx.lurkerBurst(entity.dimension, entity.location);
  }, { entityTypes: [LURKER], eventTypes: ["jjk:burst"] });
}

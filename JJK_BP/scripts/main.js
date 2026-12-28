/**
 * Entry point: item component, join/leave, and the two slow per-player loops.
 */
import { GameMode, system, world } from "@minecraft/server";
import { cancelEffects, castMove, giveKit, registerAbilities, useMaximum } from "./abilities.js";
import { registerAcid } from "./acid.js";
import { registerAmbience } from "./ambience.js";
import { registerBoogieWoogie } from "./boogie_woogie.js";
import { registerBrain } from "./brain.js";
import { registerButtons, restHand } from "./buttons.js";
import { registerCombat } from "./combat.js";
import { HANDBOOK_ITEM, LOOP, MAXIMUM, MOVES } from "./config.js";
import { registerCurses } from "./curses.js";
import { registerDomain } from "./domain.js";
import { registerFlyhead } from "./flyhead.js";
import { registerGanesha } from "./ganesha.js";
import { forgetPanel } from "./hud.js";
import { registerInfinity } from "./infinity.js";
import { registerLatchkey } from "./latchkey.js";
import { registerLurker } from "./lurker.js";
import { registerMimic } from "./mimic.js";
import { registerPictures } from "./pictures.js";
import { registerProjectiles } from "./projectiles.js";
import { registerProjection } from "./projection.js";
import { registerShrine } from "./shrine.js";
import { registerShikigami } from "./shikigami.js";
import { registerSlitWoman } from "./slit_woman.js";
import { autoSave, dropState, getState, regenCe, saveState } from "./state.js";
import { registerStillness } from "./stillness.js";
import { isSeal, registerTenShadows, useSeal } from "./ten_shadows.js";
import { registerTools } from "./tools.js";
import { hud, openHandbook, toast } from "./ui.js";

/** @typedef {import("@minecraft/server").Player} Player */

const AUTOSAVE_TICKS = 1200;
const WELCOME_DELAY = 60; // long enough for the loading screen to clear

/** @type {Map<string, string>} */
const MOVE_BY_ITEM = new Map(Object.entries(MOVES).map(([key, move]) => [move.item, key]));

/** @param {string} what @param {() => void} action */
function attempt(what, action) {
  try {
    action();
  } catch (error) {
    console.warn(`[JJK] ${what}: ${error}`);
  }
}

/** Runs once per player; one failure never stops the others. @param {string} what @param {(player: Player) => void} action */
function forEachPlayer(what, action) {
  for (const player of world.getAllPlayers()) attempt(what, () => action(player));
}

/** @param {Player} player */
function join(player) {
  const st = getState(player);
  st.freeCe = player.getGameMode() === GameMode.Creative;
  giveKit(player);
  if (!st.isNew) return;
  st.isNew = false;
  saveState(player);
  system.runTimeout(() => {
    if (player.isValid) attempt("welcome", () => toast(player, "jjk.toast.welcome", undefined, "good"));
  }, WELCOME_DELAY);
}

system.beforeEvents.startup.subscribe(({ itemComponentRegistry }) => {
  itemComponentRegistry.registerCustomComponent("jjk:cast", {
    onUse({ itemStack, source }) {
      const typeId = itemStack?.typeId;
      if (!typeId) return;
      system.run(() =>
        attempt("use", () => {
          if (!source.isValid) return;
          if (typeId === HANDBOOK_ITEM) openHandbook(source);
          else if (typeId === MAXIMUM.item) useMaximum(source);
          else if (isSeal(typeId)) useSeal(source, typeId);
          else castMove(source, MOVE_BY_ITEM.get(typeId) ?? "");
        }),
      );
    },
  });
});

world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
  attempt("spawn", () => {
    if (!initialSpawn) cancelEffects(player.id);
    forgetPanel(player.id);
    join(player);
  });
});

// The player object is gone by the after-event, so save on the way out and forget by id.
world.beforeEvents.playerLeave.subscribe(({ player }) => attempt("save on leave", () => saveState(player)));
world.afterEvents.playerLeave.subscribe(({ playerId }) => dropState(playerId));

// After /reload the players are already here and never spawn.
world.afterEvents.worldLoad.subscribe(() => forEachPlayer("load", join));

system.runInterval(() => {
  const now = system.currentTick;
  forEachPlayer("hud", (player) => {
    restHand(player);
    hud(player, getState(player), now);
  });
}, LOOP.hud);

system.runInterval(() => {
  const now = system.currentTick;
  forEachPlayer("regen", (player) => {
    const st = getState(player);
    st.freeCe = player.getGameMode() === GameMode.Creative;
    // Infinity must run dry in the end, so nothing refills while it is up.
    if (!st.infinity) regenCe(st, LOOP.regen);
    autoSave(player, now, AUTOSAVE_TICKS);
  });
}, LOOP.regen);

attempt("abilities", registerAbilities);
attempt("buttons", registerButtons);
attempt("infinity", registerInfinity);
attempt("domain", registerDomain);
attempt("stillness", registerStillness);
attempt("shrine", registerShrine);
attempt("boogie woogie", registerBoogieWoogie);
attempt("projection sorcery", registerProjection);
attempt("pictures", registerPictures);
attempt("ten shadows", registerTenShadows);
attempt("shikigami", registerShikigami);
attempt("combat", registerCombat);
attempt("projectiles", registerProjectiles);
attempt("brain", registerBrain);
attempt("curses", registerCurses);
attempt("flyhead", registerFlyhead);
attempt("acid", registerAcid);
attempt("lurker", registerLurker);
attempt("mimic", registerMimic);
attempt("slit-mouthed woman", registerSlitWoman);
attempt("latchkey", registerLatchkey);
attempt("ganesha", registerGanesha);
attempt("tools", registerTools);
attempt("ambience", registerAmbience);

/**
 * Showing forms to a player. A title that begins with one of the SKIN marks gets a look of our own from JJK_RP/ui/server_form.json.
 * Without the mark, or with "plain menus" switched on, the very same form is the game's ordinary list of buttons, so everything
 * works even where our look does not.
 *
 *   const form = new ActionFormData().title(titled(player, SKIN.talk_masked, { translate: "jjk.x.title" })).body(…).button(…);
 *   const picked = (await show(player, form))?.selection;     // undefined: closed, gave up, or the player left
 */
import { system } from "@minecraft/server";
import { FormCancelationReason, uiManager } from "@minecraft/server-ui";
import { getState } from "./state.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").RawMessage} RawMessage */

/** Colour codes that show as nothing. ui/server_form.json looks for exactly these. */
export const SKIN = {
  book: "§0§1§r", // the Handbook
  // Somebody speaks to you: a few words and up to four answers, beside a picture of who is speaking.
  talk_masked: "§0§2§1§r", // the Slit-Mouthed Woman with her mask on
  talk_bare: "§0§2§2§r", // and without it
};

const BUSY_RETRY_TICKS = 10;
const BUSY_RETRIES = 12;

/**
 * A title that brings our own look with it, for a form somebody has to answer. Only once a tap has come out of our look (the Handbook
 * counts them): where it does not work, a question without buttons would be a trap.
 * @param {Player} player @param {string} skin one of SKIN @param {RawMessage} title @returns {RawMessage}
 */
export function titled(player, skin, title) {
  const { settings, bookTries } = getState(player);
  return settings.plain || bookTries !== -1 ? title : { rawtext: [{ text: skin }, title] };
}

/**
 * Shows a form, waiting while another screen is in the way. Undefined means closed, gave up, or the player left.
 * @template {import("@minecraft/server-ui").ActionFormData | import("@minecraft/server-ui").ModalFormData} T
 * @param {Player} player @param {T} form @returns {Promise<Awaited<ReturnType<T["show"]>> | undefined>}
 */
export async function show(player, form) {
  for (let i = 0; i < BUSY_RETRIES && player.isValid; i++) {
    const response = await form.show(player);
    if (!response.canceled) return player.isValid ? /** @type {any} */ (response) : undefined;
    if (response.cancelationReason !== FormCancelationReason.UserBusy) return undefined;
    await system.waitTicks(BUSY_RETRY_TICKS);
  }
  return undefined;
}

/** Shuts whatever form this player has open; `show` then ends with undefined. @param {Player} player */
export function closeForms(player) {
  if (player.isValid) uiManager.closeAllForms(player);
}

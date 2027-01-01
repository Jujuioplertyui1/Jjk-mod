/** Forms: every one is a list of buttons. The resource pack lays them out as pages of a book; without it they are plain lists. */
import { system } from "@minecraft/server";
import { ActionFormData, FormCancelationReason } from "@minecraft/server-ui";
import { MARK, PAGE, SLOTS } from "../data/pages.js";

const pause = (ticks) => new Promise((done) => system.runTimeout(() => done(undefined), ticks));
/** buttons: [{ text, pic }]. Gives the number of the one that was pressed, or nothing when the form was closed. */
export async function show(p, page, { title, body, buttons }) {
  const want = SLOTS[page]; if (want && buttons.length !== want) throw new Error(`page ${page} has ${buttons.length} buttons, its layout ${want}`);
  const form = new ActionFormData().title(`${MARK}§${PAGE[page]}§r${title}`).body(body);
  for (const b of buttons) form.button(b.text, b.pic && `textures/ui/gs/${b.pic}`);
  for (let i = 0; i < 12 && p.isValid; i++) {
    let r; try { r = await form.show(p); } catch (e) { if (p.isValid) throw e; return undefined; } // left with the book open
    if (!r.canceled) return r.selection;
    if (r.cancelationReason !== FormCancelationReason.UserBusy) return undefined;
    await pause(8); // the chat is still closing
  }
  return undefined;
}
/** One question. True only for a clear yes. */
export const ask = async (p, { title, body, yes, no, face = "none" }) => (await show(p, "ask", { title, body, buttons: [{ text: yes, pic: `face_${face}` }, { text: no }] })) === 0;

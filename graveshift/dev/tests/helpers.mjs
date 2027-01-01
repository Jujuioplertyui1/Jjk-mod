import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { join } from "node:path";
import { boot as rawBoot } from "./mock/world.mjs";
import { ROOT, lang } from "./mock/packdata.mjs";
export { assert, lang, rawBoot as boot };

/** One player at 0,64,0 looking along +Z on flat ground with their kit, start-up noise gone. skills: what they own, or "all". */
export async function solo(o = {}) {
  const W = await rawBoot(o), p = await W.join("Ada"); await W.run(50);
  const st = W.st(p);
  if (o.skills) { for (const k of o.skills === "all" ? Object.keys(W.text.SKILLS) : o.skills) st.skills.add(k); W.items.kit(p.$h); st.hex = W.state.maxHex(st); }
  W.look(p, 0, 0); await W.run(1); W.resetLogs();
  return { W, p, st };
}
/** A target that cannot die or drift, so only the numbers under test matter. */
export function dummy(W, z = 3, x = .5, type = "minecraft:iron_golem", y = 64) { const e = W.spawn(type, { x, y, z: z + .5 }); e.maxHp = e.hp = 1e6; return e; }
export const clean = (W, allow = []) => { const p = W.problems().filter((t) => !allow.some((a) => a.test(t))); assert.deepEqual([...new Set(p)].slice(0, 6), [], "content log must be clean"); };
export const strip = (s) => s.replace(/§./g, "");
export const dealt = (W, e, from = 0) => W.$.damage.filter((d) => d.id === e.id && d.tick >= from && d.dealt > 0);
export const total = (W, e, from = 0) => dealt(W, e, from).reduce((n, d) => n + d.dealt, 0);
/** Was this shown to them, on the action bar, as a title or in the chat? */
export const told = (W, p, text, from = 0) => [...W.$.actionbars, ...W.$.titles, ...W.$.messages].some((a) => a.tick >= from && (a.p === p.name || a.p === "*") && strip(`${a.text}\n${a.sub ?? ""}`).includes(strip(text)));
export const heard = (W, id, from = 0, who) => W.$.sounds.filter((s) => s.id === `gs.${id}` && s.tick >= from && (!who || !s.viewer || s.viewer === who.name));
/** Nothing of ours is left: no props, no locks, no fog, no camera, no blocks. */
export function tidy(W, p) {
  assert.deepEqual(W.props("gs_prop").map((e) => `${e.typeId} ${JSON.stringify(Object.fromEntries(e.props))}`), [], "props left behind");
  const st = W.st(p); assert.equal(st.locked, 0, "still locked"); assert.equal(st.cine, undefined, "still in a scene"); assert.equal(p.cam, undefined, "camera not given back"); assert.equal(p.fov, undefined, "lens not given back");
  assert.equal(p.perms.get(W.mc.InputPermissionCategory.Movement) ?? true, true, "cannot walk"); assert.equal(p.hudHidden, undefined, "HUD still hidden"); assert.deepEqual(p.fogStack, [], "fog left over");
  assert.equal(W.ov.blocks.size, 0, "blocks left behind");
}
/** Every picture a form asks for is in the pack. */
export const pictureExists = (icon) => existsSync(join(ROOT, "RP", `${icon}.png`));
/** Answers the next forms with these buttons: a number, a piece of the text, or a function of the form. */
export function answer(p, ...picks) {
  const seen = [];
  p.formResponder = (form) => {
    seen.push(form); const pick = picks.shift(); if (pick === undefined) return { canceled: true, cancelationReason: "UserClosed" };
    const buttons = form.parts.filter((x) => x.type === "button"), i = typeof pick === "number" ? pick : typeof pick === "function" ? pick(form, buttons) : buttons.findIndex((b) => strip(b.label).includes(pick));
    if (i < 0) throw new Error(`no button "${pick}" among: ${buttons.map((b) => strip(b.label).replace("\n", "/")).join(" | ")}`);
    return { selection: i };
  };
  return seen;
}

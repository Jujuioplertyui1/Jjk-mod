/** Scenes. Whoever is in one stands still and sees no hotbar, and gets everything back when it ends, however it ends. */
import { EasingType, HudElement, InputPermissionCategory as Input } from "@minecraft/server";
import { state } from "../state.js";
import { wall } from "./space.js";
import { add, dist, mul, norm, sub } from "./vec.js";

/** Scenes may overlap (a shop show ends while the next one starts), so they are counted. */
export function enter(p, { cinema = true } = {}) {
  const st = state(p); st.locked++;
  try { p.inputPermissions.setPermissionCategory(Input.Movement, false); } catch { /* left */ }
  if (cinema && !st.cine) { st.cine = { who: "", text: "" }; try { p.onScreenDisplay.hideAllExcept([HudElement.ItemText]); } catch { /* left */ } }
}
export function leave(p) {
  const st = state(p); st.locked = Math.max(0, st.locked - 1);
  if (!st.locked) release(p);
}
/** Puts everything back, no matter how many scenes were running. Also used when somebody joins. */
export function release(p) {
  const st = state(p); st.locked = 0; st.cine = undefined;
  for (const undo of [() => p.inputPermissions.setPermissionCategory(Input.Movement, true), () => p.onScreenDisplay.resetHudElementsVisibility(), () => p.camera.clear(), () => p.camera.setFov()]) try { undo(); } catch { /* left */ }
}
export function caption(p, text = "", who = "") { const st = state(p); if (st.cine) st.cine = { who, text }; }

export const EASE = EasingType;
/** Camera: a cut, or a move over some seconds. Waits for nothing. */
export function shot(p, from, look, seconds = 0, ease = EasingType.InOutSine) {
  try { p.camera.setCamera("minecraft:free", { location: from, facingLocation: look, ...(seconds ? { easeOptions: { easeTime: seconds, easeType: ease } } : {}) }); } catch { /* left */ }
}
export function lens(p, fov, seconds = 0, ease = EasingType.InOutSine) { try { p.camera.setFov({ fov, ...(seconds ? { easeOptions: { easeTime: seconds, easeType: ease } } : {}) }); } catch { /* left */ } }
/** To a colour, hold, and back. Seconds. */
export function fade(p, into, hold, out, [red, green, blue] = [0, 0, 0]) { try { p.camera.fade({ fadeColor: { red, green, blue }, fadeTime: { fadeInTime: into, holdTime: hold, fadeOutTime: out } }); } catch { /* left */ } }
/** A camera place that is not inside a wall: pulled in towards what it looks at if it has to be. */
export function perch(dim, focus, want) {
  const d = sub(want, focus), far = dist(want, focus), w = wall(dim, focus, d, far + .4);
  return w ? add(focus, mul(norm(d), Math.max(.6, w.range - .4))) : want;
}

/**
 * What is on the screen besides the game's own: lanterns for Hex, the board of the street, the clock of a winning night, and
 * the bars and lines of a scene. It all travels in the action bar: invisible marks say what to draw, the text follows them.
 */
import { world } from "@minecraft/server";
import { DOMAIN } from "../config.js";
import { BALLS, FLAG, MARK, TAG } from "../data/pages.js";
import { now } from "../core/fx.js";
import { maxHex, state } from "../state.js";
import { T } from "../text.js";

const flag = (k) => `§g§${FLAG[k]}`, two = (n) => `§${Math.floor(n / 10)}§${n % 10}`, clock = (ticks) => { const s = Math.min(99, Math.max(0, Math.ceil(ticks / 20))); return `§${TAG.tens}§${Math.floor(s / 10)}§${TAG.ones}§${s % 10}`; };
function board(D) {
  let m = `${flag("street")}§${TAG.tickets}${two(Math.min(DOMAIN.hold, D.tickets))}${clock(D.till === Infinity ? DOMAIN.lasts : D.till - now())}`;
  for (let i = 0; i < 3; i++) { const c = D.balls[i] ?? (i === 2 && D.showing ? "q" : undefined); if (c) m += `§${TAG[`b${i}`]}§${BALLS[c]}`; }
  return D.showing ? `${m}${flag("show")}§${TAG.stars}§${D.showing.stars}` : m;
}
const ours = (p) => { try { return !!p.getComponent("minecraft:inventory")?.container?.getItem(p.selectedSlotIndex)?.typeId.startsWith("gs:"); } catch { return false; } };

/** The whole line for one player, or nothing when there is nothing to show. */
export function compose(p, st) {
  let marks = "", text = "";
  if (st.cine) { marks = flag("cine"); text = st.cine.text && st.cine.who ? `§6${st.cine.who}§r\n${st.cine.text}` : st.cine.text; } else {
    const D = st.street?.live ? st.street : undefined, full = maxHex(st);
    if (st.set.hud && (D || st.night || st.sense || st.hex < full - 1 || st.held)) marks += `${flag("hex")}§${TAG.hex}${two(st.night ? 21 : Math.round((st.hex / full) * 20))}`;
    if (st.sense) marks += flag("sense");
    if (D) marks += board(D); else if (st.night) marks += `${flag("night")}${clock(st.night.till - now())}`;
    text = st.shout && st.shout.till > now() ? st.shout.text : D?.showing ? `§l§6${T.reach}§r ${D.showing.ask}` : D?.sign ?? "";
  }
  if (text) marks += flag("text");
  return marks && `${MARK}${marks}§r${text}`;
}
export function hud(n) {
  if (n % 2) return;
  for (const p of world.getAllPlayers()) {
    const st = state(p); if (n % 6 === 0 || st.held === undefined) st.held = ours(p);
    const line = compose(p, st);
    // the game lets the line fade after three seconds, so it is sent again every second
    if (!line) { if (st.line) send(p, MARK); st.line = undefined; } else if (line !== st.line || n - st.lineAt >= 20) { st.line = line; st.lineAt = n; send(p, line); }
  }
}
function send(p, line) { try { p.onScreenDisplay.setActionBar(line); } catch { /* left */ } }

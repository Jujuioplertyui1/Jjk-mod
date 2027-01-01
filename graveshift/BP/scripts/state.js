/** What a player has: Hex, stamps, skills, settings. The lasting part is one string on the player. */
import { system, world } from "@minecraft/server";
import { HEX, MOVE, RANKS, STAMPS } from "./config.js";
import { calm } from "./core/fx.js";
import { SKILLS, T } from "./text.js";

const live = new Map(), KEY = "gs:save";
const FREE = Object.keys(SKILLS).filter((k) => SKILLS[k].cost === 0);
export const SETTINGS = { shake: true, music: true, hud: true, cinema: true };

function load(p) {
  let d = {};
  try { d = JSON.parse(p.getDynamicProperty(KEY) ?? "{}"); } catch { /* start fresh */ }
  const st = {
    id: p.id, hex: d.hex ?? HEX.max, stamps: d.stamps ?? STAMPS.start, earned: d.earned ?? 0, skills: new Set([...FREE, ...(d.skills ?? [])].filter((k) => SKILLS[k])), set: { ...SETTINGS, ...d.set }, met: d.met ?? {}, wins: d.wins ?? 0, draws: d.draws ?? 0, calls: d.calls ?? 0, kit: d.kit ?? false,
    cool: {}, shout: undefined, cast: undefined, locks: new Set(), locked: 0, hurtAt: -999, night: undefined, sense: undefined, guard: undefined, combo: 0, comboAt: -999, opener: 0, hot: 0, cine: undefined, street: undefined, home: undefined, saved: true, pick: "draw",
  };
  if (!st.set.shake) calm.add(p.id);
  return st;
}
export function state(p) { let st = live.get(p.id); if (!st) live.set(p.id, (st = load(p))); return st; }
export const peek = (id) => live.get(id);
export function save(p, st = state(p)) {
  st.saved = true;
  try { p.setDynamicProperty(KEY, JSON.stringify({ hex: Math.round(st.hex), stamps: st.stamps, earned: st.earned, skills: [...st.skills], set: st.set, met: st.met, wins: st.wins, draws: st.draws, calls: st.calls, kit: st.kit })); } catch { /* left */ }
}
export const touch = (st) => { st.saved = false; };
export const forget = (id) => { live.delete(id); calm.delete(id); };

export const has = (st, skill) => st.skills.has(skill);
export const maxHex = (st) => HEX.max + (has(st, "breath") ? HEX.deep : 0);
export function gain(st, n) { st.hex = Math.min(maxHex(st), st.hex + n); }
export const rank = (st) => RANKS.filter(([n]) => st.earned >= n).pop()?.[1] ?? "";
export const rankNo = (st) => RANKS.filter(([n]) => st.earned >= n).length;
/** A line over the hotbar for a moment. */
export function shout(st, text, ticks = 30) { if (text) st.shout = { text, till: system.currentTick + ticks }; }
export function award(p, n) {
  const st = state(p), was = rank(st); st.stamps += n; st.earned += n; touch(st);
  shout(st, T.stamp(n, st.stamps), 50);
  if (rank(st) !== was) { shout(st, T.rank(rank(st)), 80); return true; }
  return false;
}
/** Why a skill cannot be bought, or nothing when it can. */
export function obstacle(st, k) { const s = SKILLS[k]; if (has(st, k)) return "owned"; if (s.need && !has(st, s.need)) return T.needs(SKILLS[s.need].name); return st.stamps < s.cost ? T.poor(s.cost - st.stamps) : undefined; }
/** Every shop shut again, every stamp back. */
export function refundAll(p) { const st = state(p); for (const k of [...st.skills]) if (SKILLS[k].cost) { st.skills.delete(k); st.stamps += SKILLS[k].cost; } save(p, st); }
export function startOver(p, stamps) { const st = state(p); Object.assign(st, { stamps, earned: 0, skills: new Set(FREE), met: {}, wins: 0, draws: 0, calls: 0, cool: {}, hot: 0, pick: "draw", haunt: undefined }); save(p, st); }
export function buy(p, k) { const st = state(p); if (obstacle(st, k)) return false; st.stamps -= SKILLS[k].cost; st.skills.add(k); save(p, st); return true; }

/** Once a tick: Hex comes back, unless the night is young and it never runs out. */
export function breathe(now) {
  for (const p of world.getAllPlayers()) {
    const st = state(p);
    if (st.night) st.hex = maxHex(st);
    else if (!st.sense) gain(st, ((now - st.hurtAt > HEX.calm ? HEX.regen : HEX.hurtRegen) * (has(st, "wind") ? HEX.wind : 1)) / 20);
    if (now % 100 === 0 || !st.saved) { if (now % 20 === 0) save(p, st); }
  }
}
/** Seconds until a move is ready. */
export const waitFor = (st, key) => Math.max(0, (st.cool[key] ?? 0) - system.currentTick) / 20;
export const coolOf = (key) => MOVE[key].cool;

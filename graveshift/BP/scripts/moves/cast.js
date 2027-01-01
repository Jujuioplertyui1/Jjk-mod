/** The way into every move, from the hand, from the menu or from a test: may they, can they pay, go. */
import { DOMAIN, JACKPOT, MOVE } from "../config.js";
import { COOL } from "../data/tables.js";
import { hear, now, remove } from "../core/fx.js";
import { run, stop } from "../core/seq.js";
import { gain, has, shout, state, touch, waitFor } from "../state.js";
import { MOVES, SKILLS, T } from "../text.js";

const book = new Map();
/** def: { skill, item, ready(p, st) -> context or a reason why not, play*(p, st, context) } */
export const move = (key, def) => book.set(key, def);
export const moveKeys = () => [...book.keys()];
export const skillOf = (key) => book.get(key).skill;

export const price = (st, key) => (st.night ? 0 : Math.ceil(MOVE[key].cost * (st.home ? DOMAIN.costShare : 1)));
export function refuse(p, why) { const st = state(p); if (now() - (st.toldAt ?? -99) > 6) { st.toldAt = now(); hear(p, "ui_deny", { volume: .7 }); } shout(st, `§7${why}`, 30); return false; }
const ALT = new Set(["fan", "half_shut", "trapdoor", "ring_out"]);
function cooldown(p, st, key, ticks) {
  const t = Math.round(ticks * (st.night ? JACKPOT.coolShare : 1)); st.cool[key] = now() + t;
  const item = book.get(key).item;
  // The swing of the item in the hand follows the game's own cooldown. The second use of an item only blocks itself.
  if (item) try { p.startItemCooldown(`gs:${item}`, ALT.has(key) ? Math.min(t, Math.round(COOL[item] * 20)) : t); } catch { /* left */ }
}
export function ready(st) { st.cool = {}; }

/** Starts a move. Says why when it cannot. */
export function use(p, key) {
  const def = book.get(key), st = state(p);
  if (!def || !p.isValid || st.locked || st.cast) return false;
  if (!has(st, def.skill)) return refuse(p, T.locked(SKILLS[def.skill].name));
  const left = waitFor(st, key);
  if (left > 0) return refuse(p, T.wait(left < 1 ? left.toFixed(1) : Math.ceil(left)));
  const cost = price(st, key);
  if (st.hex < cost) return refuse(p, T.noHex);
  const ctx = def.ready ? def.ready(p, st) : {};
  if (typeof ctx === "string") return refuse(p, ctx);
  st.hex -= cost; touch(st);
  cooldown(p, st, key, def.cool?.(st) ?? MOVE[key].cool);
  if (def.shout !== false) shout(st, `§l${MOVES[key].name}`, 26);
  const job = run(key, function* () {
    try { yield* def.play(p, st, ctx); } finally { if (st.cast?.key === key) st.cast = undefined; }
  });
  if (!job.over) st.cast = { key, job };
  return true;
}
export const refund = (st, key) => gain(st, price(st, key));
/** Ends whatever somebody is in the middle of. */
export function interrupt(st) { const job = st.cast?.job; st.cast = undefined; stop(job); }

const STOP = "query.any_animation_finished || variable.is_first_person";
export function act(p, clip) { try { p.playAnimation(`animation.gs.player.${clip}`, { blendOutTime: .12, stopExpression: STOP }); } catch { /* left */ } }
/** Props that belong to a scene and must be gone when it ends, however it ends. */
export function* stage(make) { const kept = []; try { yield* make((e) => { if (e) kept.push(e); return e; }); } finally { kept.forEach(remove); } }

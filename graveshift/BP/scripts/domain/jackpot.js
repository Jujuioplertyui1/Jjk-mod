/** Open All Night: Hex never runs out, wounds close as fast as they open, and the street's tune plays to its end. */
import { JACKPOT, STAMPS } from "../config.js";
import { FX } from "../data/tables.js";
import { expire, fx, glide, hear, now, peopleNear, prop, puff, remove, set, shake, sound } from "../core/fx.js";
import { alive, health, onHit } from "../core/hurt.js";
import { run, stop } from "../core/seq.js";
import { middle } from "../core/space.js";
import { up, yawOf } from "../core/vec.js";
import { award, has, maxHex, shout, state, touch } from "../state.js";
import { T } from "../text.js";
import { act, ready } from "../moves/cast.js";

export function begin(p, prize) {
  let dim = p.dimension;
  const st = state(p), lasts = JACKPOT[prize] + (has(st, "encore") ? JACKPOT.encore : 0);
  if (st.night) stop(st.night.job);
  const night = (st.night = { prize, lasts, till: now() + lasts, job: /** @type {any} */ (undefined) });
  st.hex = maxHex(st); ready(st); st.wins++; touch(st); award(p, STAMPS.jackpot);
  night.job = run("night", function* () {
    const wrap = () => prop(dim, "fx", up(p.location, .1), 0, { kind: FX.ribbons, size: 1 });
    let ribbons = wrap();
    const tunes = peopleNear(dim, p.location, 40).filter((q) => state(q).set.music).map((q) => hear(q, "tune", { volume: q.id === p.id ? .85 : .6 }));
    try { p.fogSettings.push("gs:jackpot", "gs_night"); } catch { /* left */ }
    fx(dim, "pillar", p.location, { size: 1 }); fx(dim, "ring", up(p.location, .1), { tint: "brass", size: 2 }); puff(dim, "coins", up(p.location, 1)); shake(dim, p.location, .6, .4); act(p, "cheer");
    let was = p.location, step = 0;
    try {
      while (now() < night.till && alive(p)) {
        const n = now(), l = p.location, moved = Math.hypot(l.x - was.x, l.z - was.z);
        if (p.dimension.id !== dim.id) { remove(ribbons); dim = p.dimension; ribbons = wrap(); } // through a portal
        glide(ribbons, up(l, .1));
        if (n % JACKPOT.healEvery === 0) { const h = p.getComponent("minecraft:health"); if (h.currentValue < h.effectiveMax) { h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + 1)); if (n % 10 === 0) puff(dim, "heal", up(l, .9)); } }
        if (n % 40 === 0) { p.addEffect("speed", 60, { amplifier: JACKPOT.speed, showParticles: false }); p.addEffect("jump_boost", 60, { amplifier: 0, showParticles: false }); }
        if (n % 8 === 0) puff(dim, "aura_gold", l);
        // pictures of you that stay behind for a moment
        if (moved > .2 && ++step % 3 === 0) fx(dim, p.isOnGround ? "ghost_run" : "ghost_air", was, { yaw: yawOf({ x: l.x - was.x, z: l.z - was.z }) });
        was = l;
        if (night.till - n === 100) shout(st, "§e5", 20);
        yield 1;
      }
    } finally {
      tunes.forEach((t) => { try { t?.fade(1.2, 0); } catch { /* left */ } });
      if (st.night === night) st.night = undefined;
      set(ribbons, "kind", FX.ribbons_out); expire(ribbons, 22);
      if (p.isValid) {
        try { p.fogSettings.remove("gs_night"); } catch { /* left */ }
        sound(dim, "jackpot_end", p.location); hear(p, "jackpot_end"); ready(st);
        if (prize === "gold" || has(st, "encore")) { st.hot = now() + 600; shout(st, `§6${T.hot}`, 100); } else shout(st, T.nightOver, 60);
      }
    }
  });
}
/** A blow that would kill somebody who is open all night leaves them standing. Called before the blow lands. */
export function refuseDeath(ev, st) {
  const left = health(ev.hurtEntity); if (!st.night || ev.damage < left) return false;
  ev.damage = Math.max(0, left - 1); shout(st, `§6${T.lastBreath}`, 30); return true;
}
onHit((by, e) => { const st = by.typeId === "minecraft:player" && state(by); if (st?.night) { puff(e.dimension, "coins", middle(e)); if (Math.random() < .5) sound(e.dimension, "ticket", e.location, { volume: 1.2 }); } });

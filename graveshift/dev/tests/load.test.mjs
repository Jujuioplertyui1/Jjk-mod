import test from "node:test";
import { assert, clean, dummy, solo } from "./helpers.mjs";

/** The heaviest tick of a stretch of play, so that a phone keeps up. */
async function watch(W, ticks, each) {
  const c = W.$.counts, most = { props: 0, particles: 0, queries: 0, sounds: 0 }; let ms = 0;
  for (let i = 0; i < ticks; i++) { const a = { ...c }, s = W.$.spent; each?.(i); await W.run(1); most.props = Math.max(most.props, W.props("gs_prop").length); for (const k of ["particles", "queries", "sounds"]) most[k] = Math.max(most[k], c[k] - a[k]); ms += W.$.spent - s; }
  return { ...most, ms: ms / ticks };
}
const light = (m, o) => { for (const k in o) assert.ok(m[k] <= o[k], `${k}: ${m[k].toFixed?.(2) ?? m[k]} is over ${o[k]}`); };

test("doing nothing costs next to nothing", async () => { const { W } = await solo({ skills: "all" }); light(await watch(W, 400), { props: 0, particles: 0, queries: 4, sounds: 0, ms: .5 }); clean(W); });
test("the street stays light from opening to closing", async () => {
  const { W, p } = await solo({ skills: "all" }); const t = dummy(W, 4); W.cast.use(p.$h, "open_arcade"); light(await watch(W, 160), { props: 45, particles: 10, queries: 12, sounds: 6, ms: 1 });
  light(await watch(W, 700, (i) => { if (i % 10 === 0 && t.$h.isValid) W.hurtjs.hurt(p.$h, t.$h, 1); }), { props: 45, particles: 20, queries: 12, sounds: 8, ms: 1 }); clean(W);
});
test("a winning night with every move at once", async () => {
  const { W, p } = await solo({ skills: "all" }); dummy(W, 4); W.jackpot.begin(p.$h, "gold"); const keys = ["lucky_draw", "fan", "closing_time", "bell_ringer", "ring_out", "half_shut"];
  light(await watch(W, 500, (i) => { W.cast.use(p.$h, keys[i % keys.length]); }), { props: 50, particles: 30, queries: 20, sounds: 10, ms: 1.5 }); clean(W);
});

import test from "node:test";
import assert from "node:assert/strict";
import * as D from "../../BP/scripts/domain/draw.js";
import { DOMAIN as C, ODDS } from "../../BP/scripts/config.js";

let s = 7; const rnd = () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
/** One whole street by the clock, with so many hits a second. */
function street({ hits = 0, hot = false, pity = false }) {
  const n = D.night({ hot, pity }); let tickets = C.free, t = 0, busy = 0, r, cheers = 0, owed = 0, show = false;
  for (; t < C.lasts; t++) {
    if (t % 20 === 19) tickets = Math.min(C.hold, tickets + 1);
    for (owed += hits / 20; owed >= 1; owed--) { tickets = Math.min(C.hold, tickets + 1); D.stoke(n, .1); if (show) cheers++; }
    if (busy-- > 0) continue;
    if (show) { show = false; const e = D.settle(n, r, cheers, rnd); if (e.wins) return { t, prize: e.prize }; busy = 30; continue; }
    if (tickets >= C.perDraw) { const beats = tickets >= C.fastAt ? C.fastBeats : C.beats; tickets -= C.perDraw; r = D.turn(n, rnd); busy = beats.reduce((a, b) => a + b); if (r.reach) { show = true; cheers = 0; busy += C.showTicks; } }
  }
  return undefined;
}
const many = (o, n = 6000) => { let wins = 0, gold = 0, time = 0; for (let i = 0; i < n; i++) { const r = street(o); if (r) { wins++; time += r.t; if (r.prize === "gold") gold++; } } return { wins: wins / n, gold: gold / wins, time: time / wins / 20 }; };
const within = (x, a, b, what) => assert.ok(x >= a && x <= b, `${what}: ${x.toFixed(3)} is not between ${a} and ${b}`);

test("somebody who stands around wins sometimes, somebody who fights wins mostly", () => {
  const idle = many({}), fight = many({ hits: 1 }), storm = many({ hits: 2 }), jar = many({ hits: 1, pity: true }), warm = many({ hits: 1, hot: true });
  within(idle.wins, .36, .46, "idle"); within(fight.wins, .76, .85, "one hit a second"); within(storm.wins, .84, .92, "two"); within(jar.wins, .84, .93, "with the Pity Jar"); within(warm.wins, .87, .95, "a warm drum"); within(fight.gold, .66, .74, "gold among the wins"); within(fight.time, 18, 32, "seconds until it comes");
});
test("a show tells the truth about its chances", () => {
  for (const show of D.SHOWS) { let w = 0, n = 0; const night = D.night(); for (let i = 0; i < 150000 && n < 4000; i++) { night.points = (i % 6) * 4; const r = D.turn(night, rnd); if (r.reach && r.show === show) { n++; if (D.settle(night, r, 0, rnd).wins) w++; } } within(w / n, D.TRUTH[show] - .035, D.TRUTH[show] + .035, show); }
});
test("cheering saves some, never more than fifteen in a hundred", () => {
  for (const [hits, a, b] of [[0, 0, 0], [5, .05, .1], [60, .12, .18]]) { let saved = 0; const n = 8000; for (let i = 0; i < n; i++) { const r = { reach: true, show: "umbrella", wins: false, balls: ["blue", "blue", undefined] }, e = D.settle(D.night(), r, hits, rnd); assert.equal(r.balls[0] === r.balls[2], e.wins); if (e.saved) saved++; } within(saved / n, a, b, `${hits} hits`); }
});
test("a dry draw never shows three alike, a Reach always two", () => {
  const n = D.night(); for (let i = 0; i < 40000; i++) { n.points = i % 30; const r = D.turn(n, rnd); assert.equal(r.balls[0] === r.balls[1], r.reach); if (r.reach) { const e = D.settle(n, r, 0, rnd); assert.equal(r.balls[2] === r.balls[0], e.wins); if (e.wins) assert.ok(["gold", "red"].includes(e.prize)); } }
});
test("the mixes of balls add up to a hundred", () => { for (const k in ODDS) assert.equal(Object.values(ODDS[k]).reduce((a, b) => a + b), 100, k); });

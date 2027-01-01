/** Lucky Draw: the raffle drum as a gun. Nobody knows the colour until it lands, except that gold glitters on the way. */
import { BALLS, MOVE, ODDS } from "../config.js";
import { BALL, BALL_ACT } from "../data/tables.js";
import { crater, expire, fx, glide, prop, puff, set, shake, smack, sound } from "../core/fx.js";
import { alive, around, foe, hurt } from "../core/hurt.js";
import { run } from "../core/seq.js";
import { aim, clear, ground, middle } from "../core/space.js";
import { add, dirOf, dist, norm, place, sub, up } from "../core/vec.js";
import { gain, has, shout } from "../state.js";
import { BALL_LINE } from "../text.js";
import { act, move, ready } from "./cast.js";
import { fly } from "./shot.js";

export function roll(st, random = Math.random) {
  const mix = st.night ? ODDS.night : has(st, "loaded") ? ODDS.loaded : ODDS.plain;
  let n = random() * 100;
  for (const c in mix) if ((n -= mix[c]) < 0) return c;
  return "white";
}
export function heal(e, n) { const h = e.getComponent("minecraft:health"); if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + n)); }

/** Hurts less further out, and nobody behind a wall. */
function blast(p, dim, at, r, damage, tint, silent) {
  for (const e of around(p, at, r)) { if (!clear(dim, at, middle(e), 0)) continue; const near = 1 - Math.min(1, dist(middle(e), at) / (r + 1)) * .5; hurt(p, e, damage * near, { from: at, knock: .9 * near + .3, lift: .35, silent }); }
  puff(dim, `flash_${tint}`, at);
}
/** What a ball does where it lands. */
function* land(p, st, ball, colour, hit, quiet, silent) {
  const dim = p.dimension, b = BALLS[colour], at = hit.at, e = hit.entity;
  set(ball, "color", BALL[colour]); set(ball, "act", BALL_ACT.pop); expire(ball, 11); glide(ball, at);
  puff(dim, `ball_${colour}`, at);
  if (!quiet || colour === "gold") shout(st, BALL_LINE[colour], colour === "gold" ? 50 : 24);
  const direct = e && alive(e);
  if (colour === "white") { sound(dim, "hit_white", at); if (direct) hurt(p, e, b.damage, { knock: .3, silent }); } else if (colour === "red") {
    sound(dim, "hit_red", at, { volume: 1.6 }); smack(dim, at, { tint: "verm", size: 1.3, power: .35 }); blast(p, dim, at, b.radius, b.damage, "verm", silent);
    if (ground(dim, at, .5, 1.6)) crater(dim, at, { size: .8, tint: "verm", power: .3, crown: false });
  } else if (colour === "green") {
    sound(dim, "hit_green", at); if (direct) { hurt(p, e, b.damage, { knock: .3, silent }); smack(dim, at, { tint: "brass", size: .8, power: .1 }); }
    if (alive(p)) { heal(p, b.heal); puff(dim, "heal", up(p.location, .9)); }
  } else if (colour === "gold") {
    sound(dim, "hit_gold", at, { volume: 2 }); smack(dim, at, { tint: "brass", size: 2, power: .7 });
    const g = crater(dim, at, { size: 1.3, tint: "brass", power: .7 }); fx(dim, "pillar", g, { size: .6 });
    puff(dim, "coins", up(at, .3)); blast(p, dim, at, b.radius, b.damage, "brass", silent);
    gain(st, b.refund); if (has(st, "golden")) ready(st);
  } else if (colour === "blue") {
    // on it goes: the same ball, body to body, a note higher each time
    const met = new Set(); let now = e, from = at;
    for (let i = 0; i <= b.bounces; i++) {
      sound(dim, "hit_blue", from, { pitch: 1 + i * .12 }); smack(dim, from, { tint: "steel", size: .8, power: .15 });
      if (now && alive(now)) { met.add(now.id); hurt(p, now, b.damage, { knock: .3, silent }); }
      if (i === b.bounces) break;
      const next = around(p, from, b.leap).filter((t) => !met.has(t.id) && clear(dim, from, middle(t))).sort((x, y) => dist(x.location, from) - dist(y.location, from))[0];
      if (!next) break;
      const hop = prop(dim, "ball", from, 0, { act: BALL_ACT.fly, color: BALL.blue });
      const h = yield* fly(p, hop, { from, dir: norm(add(sub(middle(next), from), { x: 0, y: 1.2, z: 0 })), speed: 1.3, range: b.leap * 2, trail: "trail_steel", skip: met, home: next });
      set(hop, "act", BALL_ACT.pop); expire(hop, 8);
      if (!h?.entity) break;
      now = h.entity; from = h.at;
    }
  }
}
/** house: a ball the street throws by itself. It hurts, but it buys no tickets. */
export function shoot(p, st, from, dir, { speed, range, fan = false, house = false, colour = roll(st) }) {
  const dim = p.dimension, ball = prop(dim, "ball", from, 0, { act: BALL_ACT.fly, color: BALL.mystery, size: 1.15 });
  run("ball", function* () {
    try {
      const hit = yield* fly(p, ball, { from, dir, speed, range, trail: colour === "gold" ? "trail_brass" : "trail_verm" });
      if (hit) yield* land(p, st, ball, colour, hit, fan || house, house);
    } finally { expire(ball, 12); }
  });
}
export const hand = (p, ahead = .7) => place(p.getHeadLocation(), p.getRotation().y, .36, -.32, ahead);

move("lucky_draw", { skill: "draw", item: "lucky_draw", *play(p, st) {
  const m = MOVE.lucky_draw, dim = p.dimension;
  act(p, "draw"); sound(dim, "drum_turn", p.getHeadLocation(), { volume: .9 });
  for (let i = 0; i < 4; i++) { puff(dim, "motes_in_verm", hand(p, .5)); yield 2; }
  if (!alive(p)) return;
  const from = hand(p), a = aim(p, m.range, (e) => foe(p, e), 6);
  fx(dim, "star", from, { tint: "brass", size: .45 }); sound(dim, "ball_fire", from);
  shoot(p, st, from, sub(a.at, from), m);
  yield 3;
} });

move("fan", { skill: "extra", item: "lucky_draw", *play(p, st) {
  const m = MOVE.fan, dim = p.dimension;
  act(p, "fan"); sound(dim, "fan_shake", p.getHeadLocation());
  for (let i = 0; i < 4; i++) { puff(dim, "motes_in_brass", hand(p, .5)); yield 2; }
  if (!alive(p)) return;
  const from = hand(p), r = p.getRotation();
  fx(dim, "star", from, { tint: "verm", size: .9 }); shake(dim, from, .3, .2, 8); sound(dim, "ball_fire", from, { volume: 1.3, pitch: .85 });
  for (let i = 0; i < m.balls; i++) shoot(p, st, from, dirOf(r.y + (i - (m.balls - 1) / 2) * m.spread, r.x), { ...m, fan: true });
  yield 5;
} });

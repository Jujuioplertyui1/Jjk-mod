/** Bell Ringer: two quick blows, and the big bell answers the third. Ring Out: three waves of sound. */
import { MOVE } from "../config.js";
import { BELL_ACT } from "../data/tables.js";
import { crater, expire, fx, now, prop, puff, shake, smack, sound } from "../core/fx.js";
import { alive, around, foe, hurt, pin, shove } from "../core/hurt.js";
import { aim, clear, facing, middle } from "../core/space.js";
import { add, dist, dot, flat, mul, place, sub, turn, up, yawOf } from "../core/vec.js";
import { act, move } from "./cast.js";
import { stopShots } from "./shot.js";

/** Who stands right in front of the fist. */
function inReach(p, reach) {
  const eye = p.getHeadLocation(), d = p.getViewDirection(), f = flat(d);
  return around(p, p.location, reach + .6, { spare: false }).filter((e) => dist(eye, middle(e)) < reach + e.getAABB().extent.x && dot(flat(sub(e.location, p.location)), f) > .45 && clear(p.dimension, eye, middle(e)))
    .sort((a, b) => dist(a.location, p.location) - dist(b.location, p.location));
}
const last = (st) => st.combo >= 2 && now() - st.comboAt <= MOVE.bell_ringer.window;
move("bell_ringer", { skill: "bell", item: "bell_ringer", shout: false, cool: (st) => (last(st) ? MOVE.bell_ringer.rest : MOVE.bell_ringer.cool), *play(p, st) {
  const m = MOVE.bell_ringer, dim = p.dimension;
  if (now() - st.comboAt > m.window) st.combo = 0;
  const n = st.combo; st.combo = (n + 1) % 3; st.comboAt = now();
  const t = aim(p, m.lunge, (e) => foe(p, e), 24).entity, gap = t ? dist(t.location, p.location) : 0;
  act(p, `bell${n + 1}`); sound(dim, "swing", p.getHeadLocation());
  // a step that ends an arm's length away, and not behind them
  if (t && gap > 2.2) shove(p, flat(sub(t.location, p.location)), (gap - 1.5) * .27, .08); else if (!t) shove(p, facing(p), .35, .02);
  if (n < 2) {
    yield 3; if (!alive(p)) return;
    const [e] = inReach(p, m.reach), yaw = p.getRotation().y, side = n ? -1 : 1;
    fx(dim, "slash", place(p.location, yaw, 0, 1.15, .9), { yaw: yaw + 180, tint: "brass", size: .75, roll: 28 * side, pitch: -6 });
    if (!e) return;
    const bonus = st.opener > now() ? MOVE.side_door.opener : 0; st.opener = 0;
    hurt(p, e, m.damage[n] + bonus, { dir: facing(p), knock: .2, lift: .06 }); pin(e, 8);
    smack(dim, middle(e), { tint: bonus ? "verm" : "brass", size: bonus ? 1.3 : .8, power: bonus ? .4 : .22 }); sound(dim, "bell_hit", e.location, { pitch: 1 + n * .12 });
    yield 2; return;
  }
  // third: the bell comes in from the side, so the one who rings it still sees what happens
  const f = facing(p), mark = t ? t.location : add(p.location, mul(f, 2.2)), from = turn(f, 105), post = add(mark, mul(from, 1.45)), face = yawOf(mul(from, -1));
  const big = prop(dim, "bell", post, face, { act: BELL_ACT.strike, size: 1.15 }); puff(dim, "motes_in_brass", up(post, 1.5));
  try {
    yield 6; if (!alive(p)) return;
    const hitAt = t && alive(t) ? t.location : mark, c = up(hitAt, 1);
    sound(dim, "bell_big", c, { volume: 3 }); crater(dim, hitAt, { size: 1.05, tint: "brass", power: .75 }); smack(dim, c, { tint: "brass", size: 1.7, power: 0 }); fx(dim, "wave", hitAt, { size: .55 });
    const hit = around(p, c, 2.5, { spare: false }).filter((e) => e.id === t?.id || dot(flat(sub(e.location, p.location)), f) > 0);
    for (const e of hit) { hurt(p, e, m.damage[2]); pin(e, 4); }
    yield 3; // held for a breath, then it all goes at once
    for (const e of hit) if (alive(e)) shove(e, f, 2.1, .5);
    yield 4;
  } finally { expire(big, 9); }
} });

move("ring_out", { skill: "ringout", item: "bell_ringer", *play(p) {
  const m = MOVE.ring_out, dim = p.dimension;
  act(p, "ring"); sound(dim, "bell_ring", p.location, { volume: 1.8 }); yield 3;
  for (let i = 0; i < 3; i++) {
    if (!alive(p)) return;
    const at = p.location, r = m.radius[i];
    fx(dim, "wave", up(at, .1), { size: r / 4.6, yaw: i * 40 }); shake(dim, at, .18 + i * .12, .2, 12); stopShots(dim, up(at, 1), r, p); yield 3;
    for (const e of around(p, up(at, 1), r)) { if (!clear(dim, up(at, 1), middle(e), 0)) continue; hurt(p, e, m.damage[i], { from: at, knock: .55 + i * .35, lift: .15 + i * .1 }); puff(dim, "sparks_brass", middle(e)); pin(e, 12); }
    yield 2;
  }
} });

/** Side Door and Trapdoor: doors where there were none. */
import { MOVE } from "../config.js";
import { SHUTTER, SHUTTER_ACT as A } from "../data/tables.js";
import { crater, expire, fx, now, prop, puff, set, shake, smack, sound } from "../core/fx.js";
import { alive, around, foe, hurt, pin, shield } from "../core/hurt.js";
import { run } from "../core/seq.js";
import { AROUND, aim, clear, dust, facing, footing, ground, headroom, middle, soil } from "../core/space.js";
import { add, dist, flat, mul, place, sub, turn, up, yawOf } from "../core/vec.js";
import { shout } from "../state.js";
import { T } from "../text.js";
import { act, move } from "./cast.js";

function door(dim, at, yaw) { const s = prop(dim, "shutter", at, yaw, { kind: SHUTTER.s_key, act: A.fling, size: .82 }); fx(dim, "gap", place(at, yaw, 0, .05, -.06), { yaw, size: .95, life: 12 }); return s; }
function* close(dim, s, at) { set(s, "act", A.slam); yield 5; sound(dim, "door_shut", at, { volume: .8 }); yield 5; set(s, "act", A.fold); yield 8; }

move("side_door", { skill: "door", item: "side_door", ready(p) {
  const m = MOVE.side_door, dim = p.dimension, a = aim(p, m.range, (e) => foe(p, e), 12);
  if (a.entity) {
    const t = a.entity, f = facing(t), r = .9 + t.getAABB().extent.x;
    for (const deg of [180, 140, -140, 100, -100, 60, -60]) { const to = footing(dim, add(t.location, mul(turn(f, deg), r)), AROUND.slice(0, 1)); if (to && clear(dim, up(to, 1.2), middle(t), 0)) return { to, t }; }
  }
  const far = Math.min(m.blind, a.wall ? dist(a.at, a.eye) - .7 : m.blind), d = flat(a.dir);
  for (let n = far; n > 2; n -= 1.5) { const to = footing(dim, add(p.location, mul(d, n)), AROUND.slice(0, 5)); if (to && clear(dim, up(p.location, 1.5), up(to, 1.5), 0)) return { to }; }
  return T.noRoom;
}, *play(p, st, { to, t }) {
  const dim = p.dimension, yaw = p.getRotation().y, here = place(p.location, yaw, 0, 0, .95), out = t ? yawOf(flat(sub(t.location, to))) : yaw;
  act(p, "step"); sound(dim, "door_open", here);
  const first = door(dim, here, yaw + 180), second = door(dim, place(to, out, 0, 0, -.5), out);
  shield(p, 12);
  try {
    yield 4; if (!alive(p)) return;
    const was = p.location; fx(dim, "ghost_run", was, { yaw }); puff(dim, "trail_verm", up(was, 1)); sound(dim, "whoosh", was);
    try { p.teleport(to, t && alive(t) ? { facingLocation: middle(t) } : { rotation: p.getRotation() }); } catch { return; }
    fx(dim, "dash", up(to, .2), { yaw: out, tint: "verm", size: .8 }); puff(dim, `puff_${dust(soil(ground(dim, to)?.block))}`, to); sound(dim, "whoosh", to, { pitch: 1.2 });
    st.opener = now() + 30; yield 2;
    if (t && alive(t) && dist(t.location, p.location) < 4) { hurt(p, t, MOVE.side_door.bump, { knock: .25, lift: .1 }); pin(t, 10); smack(dim, middle(t), { tint: "verm", size: .7, power: .2 }); }
  } finally { for (const [s, at] of [[first, here], [second, to]]) run("door", function* () { try { yield* close(dim, s, at); } finally { expire(s, 1); } }); }
} });

const TOO_BIG = /ender_dragon|wither$|warden|elder_guardian|ravager/;
/** People who are falling because of us: the game's own fall damage is left out, ours counts. */
export const falling = new Set();
move("trapdoor", { skill: "trap", item: "side_door", ready(p) {
  const t = aim(p, MOVE.trapdoor.range, (e) => foe(p, e), 12).entity;
  return t ? { t } : T.noTarget;
}, *play(p, st, { t }) {
  shout(st, `§l${T.trapped}`, 26);
  const m = MOVE.trapdoor, dim = p.dimension, yaw = p.getRotation().y;
  act(p, "stamp"); yield 5;
  const g0 = ground(dim, p.location), foot = place(p.location, yaw, .2, .05, .5); puff(dim, `puff_${dust(soil(g0?.block))}`, foot); shake(dim, foot, .25, .15, 8); sound(dim, "door_shut", foot, { pitch: .8 });
  if (!alive(t)) return;
  run("trapdoor", function* () {
    const at = t.location, g = ground(dim, at, 1.5, 10) ?? { y: at.y }, hole = { x: at.x, y: g.y + .03, z: at.z }, lie = (q) => place(q, yaw, 0, 0, 1.5);
    const low = prop(dim, "shutter", lie(hole), yaw, { kind: SHUTTER.s_plain, act: A.trap, size: .95 }); let high;
    try {
      pin(t, 12); yield 3; sound(dim, "trap_open", hole, { volume: 1.5 }); yield 3;
      if (!alive(t)) return;
      const tall = t.getAABB().extent.y * 2, room = TOO_BIG.test(t.typeId) ? 0 : Math.min(m.height, headroom(dim, up(hole, tall + .2), m.height + 3) - 2.2);
      puff(dim, "smoke", hole); fx(dim, "gap", hole, { yaw, size: .5, life: 8 });
      if (room < 4) { hurt(p, t, m.damage + 3, { lift: .5, knock: .1 }); sound(dim, "shut_slam", hole); pin(t, 30); yield 8; return; } // no sky: the floor bites instead
      const sky = up(hole, room);
      high = prop(dim, "shutter", up(lie(sky), tall + .6), yaw, { kind: SHUTTER.s_plain, act: A.trap, size: .95 });
      falling.add(t.id); t.teleport(sky, { checkForBlocks: false }); sound(dim, "trap_open", sky, { volume: 2, pitch: 1.2 }); puff(dim, "motes_up_verm", sky);
      let n = 0;
      for (yield 3; n < 70 && alive(t) && !t.isOnGround && t.location.y > hole.y + .4; n++) { if (n % 2 === 0) puff(dim, "trail_verm", up(t.location, tall / 2)); yield 1; }
      if (!alive(t)) return;
      const end = crater(dim, t.location, { size: 1.15, tint: "verm", power: .65 }); sound(dim, "hit_red", end, { volume: 1.8, pitch: .85 });
      hurt(p, t, m.damage + room * .5, {}); pin(t, 20);
      for (const e of around(p, end, 2.6)) if (e.id !== t.id) hurt(p, e, m.splash, { from: end, knock: .7, lift: .3 });
    } finally { expire(low, 14); expire(high, 10); const id = t.id; run("landed", function* () { yield 15; falling.delete(id); }); }
  });
  yield 4;
} });

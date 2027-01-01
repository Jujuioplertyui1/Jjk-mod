/** Closing Time and Half Shut: steel shutters, where the eye can follow them: fall, bite, hold, roll up. */
import { MOVE } from "../config.js";
import { SHUTTER, SHUTTER_ACT as A } from "../data/tables.js";
import { crater, expire, fx, glide, prop, puff, set, shake, smack, sound } from "../core/fx.js";
import { alive, around, foe, hurt, pin } from "../core/hurt.js";
import { run } from "../core/seq.js";
import { aim, dust, facing, ground, middle, soil } from "../core/space.js";
import { add, dist2, dot, flat, mul, pick, place, sub, up, yawOf } from "../core/vec.js";
import { has, shout } from "../state.js";
import { T } from "../text.js";
import { act, move } from "./cast.js";
import { stopShots } from "./shot.js";

const SMALL = [SHUTTER.s_plain, SHUTTER.s_star, SHUTTER.s_bell, SHUTTER.s_key];
/** Opens again and folds away to a line of light. */
function* leave(dim, s, at) { set(s, "act", A.roll_up); sound(dim, "shut_up", at, { volume: .9 }); yield 14; set(s, "act", A.fold); yield 8; }

/**
 * A shutter falls. `hit` is called when it bites the ground, which is when everything happens at once.
 * @param {any} dim @param {any} at @param {number} yaw
 * @param {{ kind?: number, size?: number, hold?: number, hit?: (ground: any, shutter: any) => void, then?: (shutter: any, ground: any) => Generator<number, any, any> }} [o]
 */
export function drop(dim, at, yaw, { kind = pick(SMALL), size = 1, hold = 30, hit, then } = {}) {
  return run("shutter", function* () {
    const s = prop(dim, "shutter", at, yaw, { kind, act: A.slam, size });
    try {
      sound(dim, "shut_fall", up(at, 2 * size), { volume: 1.2 }); puff(dim, "motes_in_steel", up(at, 1));
      yield 6;
      const g = crater(dim, at, { size: .55 + size * .4, tint: "steel", power: .35 + size * .2 });
      sound(dim, "shut_slam", at, { volume: 1.4 + size * .6 }); for (const x of [-1, 0, 1]) puff(dim, "sparks_steel", place(g, yaw, x * size, .1, 0));
      hit?.(g, s); yield hold;
      if (then) yield* then(s, g);
      yield* leave(dim, s, at);
    } finally { expire(s, 1); }
  });
}

move("closing_time", { skill: "close", item: "closing_time", *play(p, st) {
  const m = MOVE.closing_time, dim = p.dimension, a = aim(p, m.range, (e) => foe(p, e), 12), t = a.entity;
  act(p, "close"); puff(dim, "motes_up_steel", up(p.location, .2)); yield 3;
  const spot = t && alive(t) ? add(t.location, mul(t.getVelocity(), 5)) : a.at, g = ground(dim, spot, 1.8, 12), at = { x: spot.x, y: g?.y ?? spot.y, z: spot.z };
  const yaw = yawOf(flat(sub(p.location, at))), size = t && t.getAABB().extent.x > .8 ? 1.35 : 1, twice = has(st, "double");
  if (t) pin(t, 8);
  drop(dim, at, yaw, { size, hold: twice ? 12 : m.pin, hit: () => {
    for (const e of around(p, up(at, 1), m.radius * size)) {
      const main = e.id === t?.id || dist2(e.location, at) < .9;
      hurt(p, e, main ? m.damage : m.edge, main ? {} : { from: at, knock: .8, lift: .3 });
      if (main) { pin(e, m.pin); smack(dim, middle(e), { tint: "steel", size: .9, power: 0 }); }
    }
  }, then: twice ? function* () {
    const s2 = prop(dim, "shutter", at, yaw + 90, { kind: pick(SMALL), act: A.slide_left, size });
    try {
      yield 6; sound(dim, "shut_slam", at, { volume: 1.8, pitch: 1.15 }); shake(dim, at, .5, .25, 16); puff(dim, "sparks_steel", up(at, 1.2)); fx(dim, "ring", up(at, .06), { tint: "steel", size: 1.2 });
      for (const e of around(p, up(at, 1), m.radius * size)) { hurt(p, e, m.second); pin(e, 24); }
      yield 20; set(s2, "act", A.fold); yield 6;
    } finally { expire(s2, 1); }
  } : undefined });
  yield 8;
} });

move("half_shut", { skill: "half", item: "closing_time", *play(p, st) {
  const m = MOVE.half_shut, dim = p.dimension, front = () => place(p.location, p.getRotation().y, 0, 0, 1.35);
  act(p, "half");
  const s = prop(dim, "shutter", front(), p.getRotation().y, { kind: SHUTTER.s_star, act: A.half, size: .92 });
  const guard = (st.guard = { blocked: 0 });
  try {
    sound(dim, "shut_small", front()); puff(dim, `puff_${dust(soil(ground(dim, p.location)?.block))}`, front()); pin(p, m.hold);
    for (let i = 0; i < m.hold; i++) {
      if (!alive(p)) return;
      const at = front(); glide(s, at); s?.isValid && s.setRotation({ x: 0, y: p.getRotation().y });
      guard.blocked += stopShots(dim, up(at, 1.2), 2.4, p); yield 1;
    }
    st.guard = undefined; act(p, "kick"); yield 2;
    const f = facing(p), good = guard.blocked > 0, at = front();
    if (good) shout(st, `§l${T.perfect}`, 24);
    set(s, "act", A.kick); sound(dim, "kick_out", at, { volume: 1.6 }); yield 3;
    for (const e of around(p, p.location, m.reach)) if (dot(flat(sub(e.location, p.location)), f) > .35) { hurt(p, e, good ? m.perfect : m.damage, { dir: f, knock: good ? 2 : 1.4, lift: .42 }); smack(dim, middle(e), { tint: "steel", size: good ? 1.3 : .9, power: .1 }); }
    const end = add(at, mul(f, 1.4)), g = ground(dim, end); puff(dim, `slam_${dust(soil(g?.block))}`, { ...end, y: (g?.y ?? end.y) + .1 }); shake(dim, end, good ? .6 : .35, .2, 12);
    yield 5; set(s, "act", A.fold); yield 2;
  } finally { st.guard = undefined; expire(s, 8); }
} });

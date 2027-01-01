/** Coinmaw: a vending machine that waits. Cans from afar, the coil up close, and when it tips over it is your turn. */
import { CLIP, MAW } from "../data/tables.js";
import { crater, expire, fx, now, prop, puff, set, shake, smack, sound } from "../core/fx.js";
import { alive, around, health, hurt, pin, shove } from "../core/hurt.js";
import { run } from "../core/seq.js";
import { clear, middle } from "../core/space.js";
import { dirOf, dist, dist2, dot, flat, place, rand, sub, up } from "../core/vec.js";
import { fly } from "../moves/shot.js";
import { ahead, brain, face, freeze, hold, open, prey, signal, thaw, victim } from "./brain.js";

brain("gs:coinmaw", function* (e) { for (;;) { yield* wait(e); yield* hunt(e); } });
const T = (clip) => Math.round(CLIP[`coinmaw.${clip}`] * 20);

/** Stands there and hums. */
function* wait(e) {
  set(e, "act", MAW.disguise); signal(e, "gs:sleep"); freeze(e); open.delete(e.id);
  const hp = health(e), dim = e.dimension; let hum = rand(20, 80);
  for (;;) {
    yield 6;
    if (health(e) < hp || prey(e, 5.2)) break;
    if ((hum -= 6) < 0) { sound(dim, "maw_hum", e.location, { volume: .9 }); hum = rand(90, 160); }
  }
  const t = prey(e, 12, false); if (t) face(e, t.location);
  set(e, "act", MAW.wake); sound(dim, "maw_wake", e.location, { volume: 1.8 }); shake(dim, e.location, .45, .6, 12); yield 11;
  puff(dim, "scraps", up(e.location, 1.2)); puff(dim, "flash_violet", up(e.location, 1.2)); yield T("wake") - 11;
  signal(e, "gs:wake"); set(e, "act", MAW.roam); thaw(e);
}
function* hunt(e) {
  let next = now() + 14, lost = 0, last = "";
  for (;;) {
    yield 3;
    const t = prey(e, 22);
    if (!t) { if ((lost += 3) > 240) return; continue; }
    lost = 0; if (now() < next) continue;
    const d = dist2(e.location, t.location), high = Math.abs(t.location.y - e.location.y), angry = health(e) < 26;
    const can = [];
    if (d < 3.1 && high < 2) can.push("tip", "tip"); if (d > 2.4 && d < 7 && high < 2) can.push("coil"); if (d > 4) can.push("throw");
    const pick = can.filter((k) => k !== last || can.length === 1)[0] ?? can[0];
    if (!pick) continue;
    last = pick; freeze(e);
    try { yield* { tip, coil, throw: cans }[pick](e, t, angry); } finally { open.delete(e.id); if (e.isValid) { thaw(e); set(e, "act", MAW.roam); } }
    next = now() + rand(angry ? 10 : 20, angry ? 22 : 40);
  }
}
/** A volley of cans, falling in an arc. */
function* cans(e, t, angry) {
  const dim = e.dimension; face(e, t.location); set(e, "act", MAW.throw); sound(dim, "maw_throw", e.location, { volume: 1.4 });
  for (let i = 0; i < 16; i++) { if (alive(t)) face(e, t.location, 9); yield 1; }
  const yaw = e.getRotation().y, from = place(e.location, yaw, -.55, 1.7, .5), goal = alive(t) ? up(ahead(t, 6), 1) : place(e.location, yaw, 0, 1, 8), far = dist(from, goal);
  puff(dim, "sparks_violet", from);
  const n = angry ? 5 : 3;
  for (let i = 0; i < n; i++) {
    const a = (i - (n - 1) / 2) * 9, d = flat(sub(goal, from)), r = dirOf((Math.atan2(-d.x, d.z) * 180) / Math.PI + a), can = prop(dim, "can", from, yaw);
    const dir = { x: r.x, y: (goal.y - from.y) / Math.max(2, far) + far * .0115, z: r.z };
    run("can", function* () {
      try {
        const hit = yield* fly(e, can, { from, dir, speed: 1.05, range: 30, drop: .022, radius: .25, trail: "trail_steel", every: 3, good: victim(e) });
        if (!hit || !e.isValid) return;
        puff(dim, "fizz", hit.at); sound(dim, "can_burst", hit.at, { volume: 1.1 }); shake(dim, hit.at, .15, .15, 6);
        for (const v of around(e, hit.at, 1.5, { spare: false }).filter(victim(e))) hurt(e, v, v.id === hit.entity?.id ? 4 : 2, { from: hit.at, knock: .4, lift: .15 });
      } finally { expire(can, 1); }
    });
  }
  yield T("throw") - 16;
}
/** Leans back, and comes down. Whoever steps aside gets a machine on its face, and time. */
function* tip(e, t) {
  const dim = e.dimension; set(e, "act", MAW.tip); sound(dim, "maw_tip", e.location, { volume: 1.6 });
  for (let i = 0; i < 9; i++) { if (alive(t)) face(e, t.location, 14); yield 1; }
  const yaw = e.getRotation().y, f = dirOf(yaw); fx(dim, "ring", place(e.location, yaw, 0, .06, 1.5), { tint: "violet", size: .7, life: 9 });
  for (let i = 0; i < 7; i++) { hold(e, yaw); yield 1; }
  const at = place(e.location, yaw, 0, 0, 1.7);
  crater(dim, at, { size: 1.15, tint: "violet", power: .8 }); sound(dim, "shut_slam", at, { volume: 1.6, pitch: .7 }); puff(dim, "coins", up(at, .4));
  for (const v of around(e, up(at, .6), 2, { spare: false }).filter(victim(e))) { hurt(e, v, 9, { dir: f, knock: 1.1, lift: .32 }); smack(dim, middle(v), { tint: "violet", size: 1.2, power: 0 }); }
  open.add(e.id); // flat on its face
  for (let i = 16; i < 44; i++) { hold(e, yaw); if (i % 12 === 0) puff(dim, "twinkles", up(at, .8)); yield 1; }
  open.delete(e.id);
  for (let i = 44; i < T("tip"); i++) { hold(e, yaw); yield 1; }
}
/** The spring that pushes the snacks out. It works the other way, too. */
function* coil(e, t) {
  const dim = e.dimension; face(e, t.location); set(e, "act", MAW.coil); sound(dim, "maw_coil", e.location, { volume: 1.5 });
  for (let i = 0; i < 6; i++) { if (alive(t)) face(e, t.location, 12); yield 1; }
  const yaw = e.getRotation().y, f = dirOf(yaw); for (let i = 0; i < 3; i++) { hold(e, yaw); yield 1; }
  const mouth = place(e.location, yaw, 0, .7, .6);
  const caught = alive(t) && dist2(t.location, e.location) < 7.4 && Math.abs(t.location.y - e.location.y) < 2 && dot(flat(sub(t.location, e.location)), f) > .93 && clear(dim, mouth, middle(t)) ? t : undefined;
  if (caught) { hurt(e, caught, 2); smack(dim, middle(caught), { tint: "violet", size: .7, power: .25 }); sound(dim, "can_burst", caught.location, { pitch: 1.3 }); pin(caught, 14); }
  for (let i = 9; i < 21; i++) { hold(e, yaw); if (caught && alive(caught) && i % 3 === 0 && dist2(caught.location, e.location) > 1.6) shove(caught, flat(sub(e.location, caught.location)), .95, .1); yield 1; }
  yield 2;
  for (const v of around(e, place(e.location, yaw, 0, .8, 1.3), 1.5, { spare: false }).filter(victim(e))) { hurt(e, v, 7, { dir: f, knock: .9, lift: .25 }); smack(dim, middle(v), { tint: "violet", size: 1.3, power: .5 }); sound(dim, "shut_block", v.location, { pitch: .8 }); }
  yield T("coil") - 23;
}

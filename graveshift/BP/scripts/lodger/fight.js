/**
 * The Lodger without his coat. A long arm, other people's keys, and a door he slams in your face. At half his health he looks
 * for a better address: keep people away, or take him somewhere where there is nobody else.
 */
import { Player } from "@minecraft/server";
import { CIV, CORE, LODGER, LOOK } from "../data/tables.js";
import { crater, expire, fx, hear, now, peopleNear, prop, puff, remove, set, shake, smack, sound } from "../core/fx.js";
import { alive, around, health, hurt, pin, shield } from "../core/hurt.js";
import { later, run } from "../core/seq.js";
import { AROUND, clear, footing, middle } from "../core/space.js";
import { add, dirOf, dist, dist2, flat, mul, pick, place, rand, sub, toLine, up, yawOf } from "../core/vec.js";
import { shout, state } from "../state.js";
import { LODGER as LINES, NAME, T } from "../text.js";
import { fly } from "../moves/shot.js";
import { ahead, brain, busy, daze, face, freeze, hold, occupy, prey, signal, thaw, victim } from "../haunts/brain.js";
import { nameOf, person } from "./people.js";

const LOOK_NAMES = Object.keys(LOOK), HALF = 90;
/** Somebody he has just left. He wants something new (the creature's own eyes skip them as well, see its behaviour file). */
const SPENT = "gs_spent";
const settled = (e) => e.getDynamicProperty("gs:moved") === true;
/** He talks while he fights. */
function speak(e, kind, chance = .5) {
  if (Math.random() > chance) return;
  const line = pick(LINES[kind]); sound(e.dimension, "talk", up(e.location, 1.7), { volume: 1.3, pitch: .72 });
  for (const p of peopleNear(e.dimension, e.location, 20)) shout(state(p), `§6${NAME.thief}§r\n${line}`, 46);
}

brain("gs:lodger", function* (e) {
  while (busy(e)) yield 5;
  // one that was caught mid-scene by a closing world
  if (e.getProperty("gs:look") > 5) set(e, "look", 0);
  set(e, "act", LODGER.roam); signal(e, "gs:wake"); thaw(e);
  let next = now() + 24, last = "", lost = 0;
  for (;;) {
    yield 3;
    if (e.getDynamicProperty("gs:ending")) { yield* fall(e); return; }
    if (!settled(e) && health(e) <= HALF) { yield* moveOut(e); return; }
    const t = prey(e, 30, false);
    if (!t) { if ((lost += 3) > 900) { yield* hide(e); return; } continue; }
    lost = 0; if (now() < next) continue;
    const d = dist2(e.location, t.location), see = clear(e.dimension, up(e.location, 1.5), middle(t)), high = Math.abs(t.location.y - e.location.y), can = [];
    if (see && d < 6.4 && high < 2.5) can.push("reach"); if (d < 4.4 && high < 3) can.push("slam"); if (see && d > 3.4 && d < 20) can.push("keys"); if (d > 9 || (!see && d > 4)) can.push("step");
    const choice = pick(can.filter((k) => k !== last).length ? can.filter((k) => k !== last) : can); if (!choice) continue;
    last = choice; freeze(e);
    try { yield* { reach, slam, keys, step }[choice](e, t); } finally { if (e.isValid) { set(e, "act", LODGER.roam); thaw(e, settled(e) ? 1.15 : 1); } }
    next = now() + (settled(e) ? rand(8, 20) : rand(16, 34));
  }
});

/** The arm out of the room: six blocks in a straight line. */
function* reach(e, t) {
  const dim = e.dimension; face(e, t.location); set(e, "act", LODGER.l_reach); speak(e, "reach"); sound(dim, "whoosh", e.location, { volume: 1.4, pitch: .6 });
  for (let i = 0; i < 7; i++) { if (alive(t)) face(e, t.location, 12); yield 1; }
  const yaw = e.getRotation().y, f = dirOf(yaw); for (let i = 0; i < 3; i++) { hold(e, yaw); yield 1; }
  const a = place(e.location, yaw, 0, 1.3, .4), b = place(e.location, yaw, 0, 1, 6.4);
  sound(dim, "arm_out", a, { volume: 1.6 }); fx(dim, "dash", place(e.location, yaw, 0, 1.1, 1), { yaw, tint: "amber", size: 1.2 }); shake(dim, e.location, .35, .2, 12);
  for (const v of around(e, mid(a, b), 4, { spare: false }).filter(victim(e))) {
    const c = middle(v); if (toLine(c, a, b) > .95 + v.getAABB().extent.x || !clear(dim, a, c)) continue;
    hurt(e, v, 8, { dir: f, knock: 1.5, lift: .35 }); smack(dim, c, { tint: "amber", size: 1.3, power: .4 }); sound(dim, "bell_hit", c, { pitch: .6 });
  }
  for (let i = 0; i < 9; i++) { hold(e, yaw); yield 1; }
  yield 6;
}
const mid = (a, b) => ({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, z: (a.z + b.z) / 2 });
/** Shakes his head, and everybody's keys fly out. */
function* keys(e, t) {
  const dim = e.dimension; face(e, t.location); set(e, "act", LODGER.l_keys); speak(e, "throw"); sound(dim, "keys", up(e.location, 1.7), { volume: 1.5 });
  for (let i = 0; i < 9; i++) { if (alive(t)) face(e, t.location, 16); yield 1; }
  const yaw = e.getRotation().y, from = place(e.location, yaw, 0, 1.75, .7), goal = alive(t) ? up(ahead(t, 5), 1) : place(e.location, yaw, 0, 1, 9), d = sub(goal, from), base = yawOf(d), slope = d.y / Math.max(1, Math.hypot(d.x, d.z));
  const n = settled(e) ? 7 : 5;
  for (let i = 0; i < n; i++) {
    const r = dirOf(base + (i - (n - 1) / 2) * 8), k = prop(dim, "key", from, base);
    run("key", function* () {
      let stuck = false;
      try {
        const hit = yield* fly(e, k, { from, dir: { x: r.x, y: slope, z: r.z }, speed: 1.35, range: 26, radius: .22, trail: "trail_amber", every: 2, good: victim(e) });
        if (!hit) return;
        if (hit.entity) { hurt(e, hit.entity, 3, { dir: flat(hit.dir), knock: .3, lift: .08 }); smack(dim, hit.at, { tint: "amber", size: .6, power: .15 }); sound(dim, "key_hit", hit.at); return; }
        if (!hit.block) return;
        stuck = true; set(k, "act", 1); sound(dim, "key_hit", hit.at, { volume: 1.2, pitch: 1.2 });
      } finally { expire(k, stuck ? 50 : 1); }
    });
    if (i % 2) yield 1;
  }
  yield 9;
}
/** Both doors back, and shut. Everybody close by feels it. */
function* slam(e) {
  const dim = e.dimension; set(e, "act", LODGER.l_slam); speak(e, "slam"); sound(dim, "lodger_slam", e.location, { volume: 2 });
  const yaw = e.getRotation().y; fx(dim, "ring", up(e.location, .06), { tint: "amber", size: 2.4, life: 10 });
  for (let i = 0; i < 11; i++) { hold(e, yaw); yield 1; }
  const at = e.location; crater(dim, at, { size: 1.5, tint: "amber", power: .9 }); fx(dim, "wave", up(at, .1), { size: 1.15 }); puff(dim, "flash_amber", up(at, 1.7));
  for (const v of around(e, up(at, .8), 5.2, { spare: false }).filter(victim(e))) hurt(e, v, 7, { from: at, knock: 1.7, lift: .45 });
  for (let i = 0; i < 14; i++) { hold(e, yaw); yield 1; }
}
/** He knows every door there is. */
function* step(e, t) {
  const dim = e.dimension, was = e.location, goal = alive(t) ? add(t.location, mul(flat(sub(t.location, was)), 2.4)) : was, to = footing(dim, goal, AROUND);
  if (!to || !clear(dim, up(to, 1.4), middle(t))) { yield 6; return; }
  const yaw = e.getRotation().y, out = yawOf(flat(sub(t.location, to))), doors = [prop(dim, "shutter", place(was, yaw, 0, 0, -.6), yaw, { kind: 15, act: 5, size: .8 }), prop(dim, "shutter", place(to, out, 0, 0, -.6), out, { kind: 15, act: 5, size: .8 })];
  try {
    sound(dim, "far_door", was, { volume: 1.3 }); sound(dim, "door_open", to, { volume: 1.4 }); yield 9;
    if (!e.isValid) return;
    fx(dim, "ghost_run", was, { yaw }); e.teleport(to, { rotation: { x: 0, y: out } }); puff(dim, "motes_up_amber", up(to, .5)); yield 6;
  } finally { for (const s of doors) { set(s, "act", 8); expire(s, 9); } }
}

/** Change of address: he climbs out, and the house he leaves behind is somebody again. */
function* moveOut(e) {
  const dim = e.dimension, yaw = e.getRotation().y, name = e.getDynamicProperty("gs:who"), look = LOOK_NAMES[e.getProperty("gs:look")] ?? "clerk";
  occupy(e, true); freeze(e); signal(e, "gs:sleep"); shield(e, 60); set(e, "act", LODGER.l_leave); speak(e, "leave", 1); sound(dim, "leave", e.location, { volume: 2 }); yield 10;
  const at = e.location, core = prop(dim, "lodger_core", place(at, yaw, 0, 1.5, .5), yaw, { act: CORE.leap });
  puff(dim, "flash_amber", up(at, 1.7)); puff(dim, "sparks_amber", up(at, 1.7)); shake(dim, at, .6, .3, 16);
  if (core) { core.nameTag = NAME.thief; try { core.applyImpulse({ ...mul(dirOf(yaw), .45), y: .35 }); } catch { /* lands anyway */ } }
  yield 22; remove(e); wake(dim, at, yaw, look, name);
}
/** Somebody is home again: sits up, and does not know what day it is. */
function wake(dim, at, yaw, look, name) {
  if (!name || name === "") return;
  const who = person(dim, at, { look, name, yaw }); if (!who) return;
  set(who, "act", CIV.dazed); who.addTag(SPENT); sound(dim, "dazed", up(at, .8)); shield(who, 90);
}

brain("gs:lodger_core", function* (e) {
  const dim = e.dimension, limit = now() + 420; yield 10; set(e, "act", CORE.run); sound(dim, "core_run", e.location, { volume: 1.3 });
  for (let n = 0; ; n++) {
    yield 2;
    if (n % 12 === 11) sound(dim, "core_run", e.location, { volume: 1.2 });
    if (n % 2) puff(dim, "trail_amber", up(e.location, .4));
    if (now() > limit) { puff(dim, "motes_up_amber", e.location); sound(dim, "far_door", e.location, { volume: 1.6 }); for (const p of peopleNear(dim, e.location, 48)) shout(state(p), `§7${T.farDoor}`, 80); remove(e); return; }
    const near = { location: e.location, maxDistance: 32, families: ["civilian"] }, home = dim.getEntities({ ...near, excludeTags: [SPENT] }).filter((c) => !busy(c)).sort((a, b) => dist(a.location, e.location) - dist(b.location, e.location))[0] ?? prey(e, 32, false);
    if (!home) { if (n === 60) for (const c of dim.getEntities({ ...near, tags: [SPENT] })) c.removeTag(SPENT); continue; } // nobody else: then the old address will have to do
    const d = dist(home.location, e.location); if (d > 1.9) { if (n % 20 === 19 && d > 3) nudge(e, home); continue; }
    yield* moveIn(e, home); return;
  }
});
/** Over a fence, or out of a hole. */
function nudge(e, to) { if (e.isOnGround) try { e.applyImpulse({ ...mul(flat(sub(to.location, e.location)), .3), y: .42 }); } catch { /* next time */ } }
function* moveIn(e, home) {
  const dim = e.dimension, hp = health(e), mine = home instanceof Player;
  set(e, "act", CORE.leap); shield(e, 20); hold(e, yawOf(sub(home.location, e.location)));
  if (!mine) { daze(home); occupy(home, true); freeze(home); set(home, "act", CIV.cower); }
  try { e.applyImpulse({ ...mul(flat(sub(home.location, e.location)), .25), y: .32 }); } catch { /* close enough */ }
  yield 9;
  if (!home.isValid || !alive(home)) { set(e, "act", CORE.run); return; }
  const at = home.location, yaw = home.getRotation().y, name = mine ? home.name : nameOf(home), look = mine ? Math.floor(Math.random() * LOOK_NAMES.length) : home.getProperty("gs:look");
  let door = at;
  if (mine) { // nobody can take your hands from you, but he can take your name
    hurt(e, home, 8, { knock: 1.2, lift: .4 }); pin(home, 40); hear(home, "room", { volume: .8 }); try { home.fogSettings.push("gs:room", "gs_room"); } catch { /* left */ }
    later(60, () => { if (home.isValid) try { home.fogSettings.remove("gs_room"); } catch { /* left */ } });
    door = footing(dim, add(at, mul(flat(sub(e.location, at)), 2.5)), AROUND) ?? e.location;
  }
  puff(dim, "flash_amber", up(door, 1.6)); sound(dim, "moved_in", door, { volume: 1.8 }); shake(dim, door, .5, .3, 14);
  const him = prop(dim, "lodger", door, yaw, { look, act: LODGER.roam }); remove(e); if (!mine) remove(home);
  if (!him) return;
  him.nameTag = NAME.thief; him.setDynamicProperty("gs:who", mine ? undefined : name); him.setDynamicProperty("gs:moved", true);
  him.getComponent("minecraft:health")?.setCurrentValue(HALF + 20 + Math.round(hp)); // what was left of him, and a night's rest
  shield(him, 24); speak(him, "moved", 1);
  for (const p of peopleNear(dim, door, 40)) { shout(state(p), `§6${T.moved(name)}`, 70); }
}

/** The light in there goes out. */
function* fall(e) {
  const dim = e.dimension, at = e.location, yaw = e.getRotation().y, name = e.getDynamicProperty("gs:who"), look = LOOK_NAMES[e.getProperty("gs:look")] ?? "clerk";
  occupy(e, true); freeze(e); signal(e, "gs:sleep"); shield(e, 80); set(e, "act", LODGER.l_death); speak(e, "last", 1); sound(dim, "core_death", at, { volume: 1.8 });
  for (let i = 0; i < 40; i++) { if (i % 6 === 0) puff(dim, "motes_up_amber", up(at, 1.5)); if (i === 24) puff(dim, "flash_amber", up(at, 1.7)); yield 1; }
  e.triggerEvent("gs:expire"); wake(dim, at, yaw, look, name);
  for (const p of peopleNear(dim, at, 48)) shout(state(p), `§6${T.lodgerDead}`, 90);
}
/** Nobody left to fight: he finds himself a coat and is gone. */
function* hide(e) {
  const dim = e.dimension, at = e.location, name = e.getDynamicProperty("gs:who"), look = LOOK_NAMES[e.getProperty("gs:look")] ?? "clerk";
  puff(dim, "motes_up_amber", up(at, 1)); sound(dim, "far_door", at, { volume: 1.5 }); yield 2;
  if (person(dim, at, { look, name: name || undefined, worn: true })) remove(e);
}
/** He took somebody's life, so he takes the name as well, and walks off with it. */
export function inherit(e, name) {
  daze(e);
  run("inherit", function* () {
    yield 30; if (!e.isValid) return;
    const dim = e.dimension, at = e.location, look = LOOK_NAMES[e.getProperty("gs:look")] ?? "clerk";
    if (peopleNear(dim, at, 24).some((p) => alive(p) && p.getGameMode() !== "Spectator")) { return; } // others still fight him
    if (!person(dim, at, { look, name, worn: true })) return;
    sound(dim, "moved_in", at, { volume: 1.5 }); remove(e);
    for (const p of peopleNear(dim, at, 64)) shout(state(p), `§6${T.moved(name)}`, 90);
  });
}

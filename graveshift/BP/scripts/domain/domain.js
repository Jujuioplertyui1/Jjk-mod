/**
 * Grand Opening. The caster grips a shutter and throws it up; shutters fall all around; everybody near wakes up in a shopping
 * street at night. House rules for all: every hit buys tickets, three tickets turn the drum, three balls alike win the night.
 */
import { Player, world } from "@minecraft/server";
import { DOMAIN, MOVE } from "../config.js";
import { BALL_ACT, BELL_ACT, DRUM_ACT, SHOW, SHOW_ACT, SHUTTER_ACT as A } from "../data/tables.js";
import { fx, hear, now, prop, puff, remove, set, shake, shakeOne, sound } from "../core/fx.js";
import { alive, around, onHit, pin, shield, unshield } from "../core/hurt.js";
import { EASE, caption, enter, fade, leave, perch, shot } from "../core/scene.js";
import { later, run, stop } from "../core/seq.js";
import { dust, ground, middle, soil } from "../core/space.js";
import { clamp, dirOf, dist, pick, place, rand, sub, up, wrap } from "../core/vec.js";
import { act, move } from "../moves/cast.js";
import { shoot } from "../moves/lucky_draw.js";
import { has, shout, state, touch } from "../state.js";
import { SHOWS as SHOW_TEXT, T } from "../text.js";
import * as arena from "./arena.js";
import { night, rigged, settle, stoke, turn, warmth } from "./draw.js";
import { begin } from "./jackpot.js";

/** Only one street at a time: it is a busy sky. */
let open;
export const street = () => open;
/** Is this creature in the street, with the street fully open? */
export const inStreet = (e) => !!open?.live && open.guests.some((g) => g.e.id === e.id) && arena.inside(open.A, e.location);
const crowd = (D) => D.guests.filter((g) => g.e instanceof Player && g.e.isValid && g.e.dimension.id === D.A.dim.id && arena.inside(D.A, g.e.location)).map((g) => g.e);
const spot = (D, x, y, z) => arena.at(D.A, x, y, z);
const HUGE = /ender_dragon|wither$|elder_guardian|ghast$|minecraft:npc|armor_stand|boat|minecart|^minecraft:item$|xp_orb/;

move("open_arcade", { skill: "open", item: "open_arcade", ready(p, st) {
  if (open) return T.streetBusy;
  const A = arena.plan(p);
  return typeof A === "string" ? T[A] : { A };
}, *play(p, st, { A }) {
  const D = (open = { p, st, A, home: { ...p.location }, guests: [], seen: new Set(), tickets: DOMAIN.free, balls: [], odds: night({ hot: st.hot > now(), pity: has(st, "pity") }), brief: st.hot > now(), live: false, showing: undefined, cheers: 0, won: undefined, sign: undefined, till: Infinity, jobs: /** @type {any[]} */ ([]), force: st.rigged });
  st.hot = 0; st.rigged = undefined;
  run("street", function* () {
    try {
      if (!(yield* whileAlive(p, opening(D)))) return;
      if (!(yield* whileAlive(p, arrive(D)))) return;
      const drumJob = run("drum", () => drum(D)); D.jobs.push(drumJob);
      while (!D.won && (now() < D.till || D.showing) && !drumJob.over && alive(p) && p.dimension.id === A.dim.id) { keep(D); yield 1; }
      if (alive(p)) yield* whileAlive(p, D.won ? triumph(D) : closing(D));
    } finally { shut(D); }
    if (D.won && alive(p)) begin(p, D.won);
  });
} });

/** Runs a scene as long as its caster is alive. */
function* whileAlive(p, it) { for (;;) { if (!alive(p)) { it.return(); return false; } const r = it.next(); if (r.done) return true; yield r.value; } }

// ------------------------------------------------------------------ 1. the shutter
function* opening(D) {
  const { p, A: S } = D, dim = p.dimension, o = p.location, yaw = p.getRotation().y, film = state(p).set.cinema;
  enter(p, { cinema: film }); D.seen.add(p.id); shield(p, 70);
  const build = run("build", function* () { yield* arena.build(S); arena.furnish(S); }); D.jobs.push(build);
  const g = ground(dim, place(o, yaw, 0, 0, 1.3), 1.5, 3), front = { ...place(o, yaw, 0, 0, 1.3), y: g?.y ?? o.y }, s = soil(g?.block);
  const gate = prop(dim, "shutter", front, yaw + 180, { kind: 5, act: A.slam }); D.gate = gate;
  act(p, "open"); sound(dim, "shut_small", front, { volume: 1.5 }); sound(dim, "open_strain", o, { volume: 2 });
  const eye = up(o, 1.4);
  if (film) { shot(p, perch(dim, eye, place(o, yaw, 2.9, .55, -2.9)), place(o, yaw, -.3, 1.7, 1.2)); shot(p, perch(dim, eye, place(o, yaw, 2.1, .4, -2.1)), place(o, yaw, -.2, 1.5, 1.2), 1.1, EASE.InSine); }
  yield 6;
  puff(dim, `slam_${dust(s)}`, up(front, .1)); fx(dim, "crack", up(front, .03), { tint: "verm", size: .9, yaw });
  for (let i = 0; i < 4; i++) { // the strain: it does not want to open
    try { gate?.playAnimation("animation.gs.shutter_bay.rattle"); } catch { /* gone */ }
    puff(dim, `puff_${dust(s)}`, place(o, yaw, rand(-.5, .5), .05, .2)); puff(dim, "motes_in_brass", up(front, .5)); shake(dim, o, .1 + i * .08, .25, 14);
    if (i === 2) sound(dim, "open_up", front, { volume: 3, spread: 0 });
    yield i < 3 ? 4 : 5;
  }
  // and up it goes
  set(gate, "act", A.fling); fx(dim, "gap", place(front, yaw, 0, .05, .1), { yaw: yaw + 180, size: 2, life: 26 }); fx(dim, "star", up(front, 1.6), { tint: "brass", size: 3 });
  fx(dim, "ring", up(front, .06), { tint: "brass", size: 3 }); fx(dim, "debris", front, { tint: s, size: 1.5 }); puff(dim, "flash_brass", up(front, 1.5)); puff(dim, "tickets", up(front, 2)); shake(dim, front, 1, .5, 24);
  if (film) { const q = perch(dim, eye, place(o, yaw, -1.1, .7, 5.2)); shot(p, q, place(o, yaw, 0, 1.9, 0)); shot(p, perch(dim, eye, place(o, yaw, -.7, .6, 4.1)), place(o, yaw, 0, 2.1, 0), 1, EASE.OutSine); }
  yield 2;
  // everybody close by is a customer now
  const guests = around(p, o, MOVE.open_arcade.radius).filter((e) => !(e instanceof Player) && !HUGE.test(e.typeId)).sort((a, b) => dist(a.location, o) - dist(b.location, o)).slice(0, DOMAIN.taken);
  for (const q of dim.getPlayers({ location: o, maxDistance: MOVE.open_arcade.radius })) if (q.id !== p.id && alive(q) && q.getGameMode() !== "Spectator") guests.push(q);
  D.guests = [p, ...guests].map((e) => ({ e, from: { ...e.location }, yaw: e.getRotation().y }));
  for (const { e } of D.guests) { shield(e, 60); if (e instanceof Player) { if (e.id !== p.id) { enter(e, { cinema: false }); D.seen.add(e.id); } fogs(e, "gs_shut", "gs:shut"); } else pin(e, 60); }
  const order = [0, 4, 1, 5, 2, 6, 3, 7], ring = [];
  for (let i = 0; i < 8; i++) {
    const a = yaw + 22.5 + order[i] * 45, q = place(o, a, 0, 0, 9), h = ground(dim, q, 5, 12), at = { ...q, y: h?.y ?? o.y };
    ring.push(prop(dim, "shutter", at, a + 180, { kind: pick([1, 2, 3, 4, 6, 7, 8, 9, 10, 11]), act: A.slam, size: 1.12 })); D.ring = ring;
    later(5, () => { sound(dim, "shut_slam", at, { volume: 2.4 }); puff(dim, `slam_${dust(soil(h?.block))}`, at); shake(dim, at, .5, .2, 16); });
    if (i % 2) yield 3;
  }
  for (const { e } of D.guests) if (e instanceof Player) fade(e, .35, .55, .6);
  yield 9;
  while (!build.over) yield 1;
}
function fogs(p, tag, id) { try { p.fogSettings.remove(tag); if (id) p.fogSettings.push(id, tag); } catch { /* left */ } }

// ------------------------------------------------------------------ 2. the street
function* arrive(D) {
  const { p, A: S } = D, o = p.location, yaw = p.getRotation().y, brief = D.brief, f = dirOf(yaw);
  remove(D.gate); D.ring?.forEach(remove);
  for (const g of D.guests) {
    if (!alive(g.e)) continue;
    // the way people stood around the caster stays the same; the caster looks at the stage
    const d = sub(g.e.location, o), ahead = d.x * f.x + d.z * f.z, right = -d.x * f.z + d.z * f.x, wide = 7.1 - Math.min(2, g.e.getAABB().extent.x);
    try { g.e.setDynamicProperty("gs:back", JSON.stringify({ dim: p.dimension.id, at: g.from })); g.e.teleport(spot(D, clamp(-right, -wide, wide), .02, clamp(ahead - 5, -16, 11)), { rotation: { x: 0, y: wrap(g.yaw - yaw) } }); } catch { /* gone */ }
  }
  D.live = true; yield 1;
  const folk = crowd(D);
  for (const q of folk) {
    const st = state(q); st.street = D; st.home = q.id === p.id; fogs(q, "gs_shut"); fogs(q, "gs_street", "gs:arcade"); shield(q, 140);
    if (st.set.cinema) { if (q.id !== p.id) { leave(q); enter(q); } shot(q, spot(D, .7, 1.1, -17.2), spot(D, 0, 3.4, 10)); }
    if (st.set.music) D.radio = [...(D.radio ?? []), hear(q, "radio", { volume: .32, loop: 2 })];
  }
  for (const { e } of D.guests) if (!(e instanceof Player)) pin(e, brief ? 60 : 130);
  yield brief ? 4 : 10;
  for (const q of folk) if (state(q).set.cinema) shot(q, spot(D, .2, 2.7, -12.5), spot(D, 0, 5.6, 17), brief ? 1.2 : 3, EASE.InOutSine);
  for (let row = 0; row < 5; row++) { lamps(D, row, true); yield brief ? 2 : 6; }
  arena.raise(S); shake(S.dim, spot(D, 0, 0, 12), .35, .9, 60); yield 4;
  for (const q of folk) { hear(q, "rules", { volume: .9 }); if (!brief) { caption(q, T.rules, T.rulesTitle); if (!state(q).set.cinema) shout(state(q), T.rules, 90); } }
  for (const x of [-4, 4]) puff(S.dim, "tickets", spot(D, x, 9, 9));
  yield brief ? 12 : 52;
  set(S.parts.drum, "act", DRUM_ACT.idle);
  for (const q of folk) leave(q);
  for (const { e } of D.guests) unshield(e);
  D.seen.clear(); D.till = now() + DOMAIN.lasts;
}
/** One row of the street lights up, or goes dark. */
function lamps(D, row, on) {
  const S = D.A, q = S.parts, z = -14 + row * 7;
  arena.lights(S, row, on ? 15 : 3);
  for (const i of [row, row + 5]) set(q.shops?.[i], "lit", on);
  set(q.arches?.[row], "lit", on); sound(S.dim, on ? "lamp_on" : "door_shut", spot(D, 0, 6, z), { volume: 2.2, pitch: on ? 1 + row * .04 : .7 });
  if (on) for (const x of [-6, 6]) puff(S.dim, "twinkles", spot(D, x, 5.5, z));
}

// ------------------------------------------------------------------ 3. the drum
function* drum(D) {
  const { A: S, p } = D, q = S.parts, dim = S.dim, mouth = spot(D, 0, 4, 14);
  for (;;) {
    if (!D.force && D.tickets < DOMAIN.perDraw) { yield 1; continue; }
    const fast = D.tickets >= DOMAIN.fastAt, [t1, t2, t3, end] = fast ? DOMAIN.fastBeats : DOMAIN.beats;
    D.tickets = Math.max(0, D.tickets - DOMAIN.perDraw); D.st.draws++; touch(D.st);
    const r = D.force ? rigged(D.force) : turn(D.odds); D.force = undefined;
    for (let i = 0; i < 3; i++) arena.showBall(S, i); D.balls = [];
    set(q.drum, "act", DRUM_ACT.draw); set(q.board, "fast", fast); set(q.board, "heat", warmth(D.odds));
    sound(dim, fast ? "drum_turn" : "drum_big", mouth, { volume: 2.4 }); yield t1;
    drop(D, 0, r.balls[0]); yield t2;
    drop(D, 1, r.balls[1]);
    if (!r.reach) {
      yield t3; drop(D, 2, r.balls[2]); yield 4; set(q.drum, "act", D.odds.points > 9 ? DRUM_ACT.fever : DRUM_ACT.idle);
      // a dry draw is not for nothing: the odd ball leaves the board and goes to work
      const foe = around(p, spot(D, 0, 1, 0), 22).sort((a, b) => dist(a.location, mouth) - dist(b.location, mouth))[0];
      if (foe) { const from = spot(D, 2.75, 7.6, 15); arena.showBall(S, 2); D.balls[2] = undefined; sound(dim, "ball_fire", from, { volume: 2 }); shoot(p, D.st, from, sub(middle(foe), from), { speed: 1.5, range: 40, colour: r.balls[2], house: true }); }
      yield end - 4; continue;
    }
    yield* reach(D, r);
    if (D.won) return;
  }
}
function drop(D, i, colour, act = BALL_ACT.sit) {
  arena.showBall(D.A, i, colour, act); D.balls[i] = colour; const at = spot(D, [-2.75, 0, 2.75][i], 7.8, 16);
  sound(D.A.dim, "settle", at, { volume: 2.4, pitch: .94 + i * .08 }); puff(D.A.dim, "sparks_brass", at);
  try { D.A.parts.board?.playAnimation("animation.gs.board.hit"); } catch { /* gone */ }
}
/** Two alike. A shop opens, and what happens in it decides the third ball. */
function* reach(D, r) {
  const { A: S } = D, q = S.parts, dim = S.dim, shop = arena.SHOPS.indexOf(r.show), text = SHOW_TEXT[r.show], bay = q.bays[shop], at = spot(D, arena.sideOf(shop) * 8, 0, arena.rowOf(shop));
  D.showing = { show: r.show, stars: text.stars, ask: text.ask }; D.cheers = 0;
  arena.showBall(S, 2, "mystery", BALL_ACT.tease); set(q.drum, "act", DRUM_ACT.reach); set(q.shops[shop], "flick", true);
  for (const x of crowd(D)) { hear(x, "reach", { volume: .8 }); shakeOne(x, .2, .3); }
  yield 10;
  set(bay, "act", A.roll_up); sound(dim, "shut_up", at, { volume: 2.6 }); puff(dim, "twinkles", up(at, 2)); yield 6;
  q.stage = prop(dim, "stage", at, arena.sideOf(shop) * 90, { kind: SHOW[r.show], act: SHOW_ACT.play });
  for (const x of crowd(D)) hear(x, "suspense", { volume: .75 });
  for (let i = 0; i < DOMAIN.showTicks; i++) { if (i % 20 === 19) for (const x of crowd(D)) shakeOne(x, .05 + i * .002, .15); yield 1; }
  const e = settle(D.odds, r, D.cheers), stage = q.stage;
  set(stage, "act", e.wins ? SHOW_ACT.win : SHOW_ACT.lose); set(q.shops[shop], "flick", false);
  for (const x of crowd(D)) hear(x, e.wins ? "show_win" : "show_lose", { volume: .9 });
  if (e.wins) { D.saved = e.saved; yield 22; D.showing = undefined; D.won = e.prize; return; }
  yield 8; drop(D, 2, r.balls[2]); set(q.drum, "act", DRUM_ACT.idle); yield 16;
  D.showing = undefined; set(bay, "act", A.slam); yield 5; sound(dim, "shut_slam", at, { volume: 2.2 }); puff(dim, "slam_tile", at); yield 4; remove(stage);
}

// ------------------------------------------------------------------ 4. while it is open
function keep(D) {
  const n = now(), S = D.A;
  if (n % 20 === 0) D.tickets = Math.min(DOMAIN.hold, D.tickets + 1);
  if (n % 10 === 0) for (const g of D.guests) {
    if (!alive(g.e) || g.e.dimension.id !== S.dim.id) continue;
    if (!arena.inside(S, g.e.location) && dist(g.e.location, S.o) < 90) try { g.e.teleport(spot(D, rand(-3, 3), .1, rand(-8, 4))); sound(S.dim, "door_shut", g.e.location); } catch { /* gone */ }
  }
  if (n % 25 === 0) puff(S.dim, pick(["lamp_dust", "twinkles", "steam", "drip"]), spot(D, pick([-6, 6]), rand(3, 7), rand(-15, 11)));
  if (D.till - n === 200) { D.sign = T.last; sound(S.dim, "bell_ring", spot(D, 0, 8, 12), { volume: 3 }); }
}
/** Every hit of the one who opened buys tickets; heavy ones buy two. During a show they cheer it on. */
onHit((by, e, amount) => {
  const D = open;
  if (!D?.live || D.won || by.id !== D.p.id || D.till === Infinity || !arena.inside(D.A, e.location)) return;
  D.tickets = Math.min(DOMAIN.hold, D.tickets + (amount >= 9 ? 2 : 1)); stoke(D.odds, .1); if (D.showing) D.cheers++;
  puff(D.A.dim, "ticket_pop", middle(e)); hear(D.p, "ticket", { volume: .55, pitch: 1 + D.tickets * .03 });
});

// ------------------------------------------------------------------ 5. three alike
function* triumph(D) {
  const { A: S } = D, q = S.parts, dim = S.dim, folk = crowd(D), prize = D.won;
  fadeRadio(D);
  for (const { e } of D.guests) if (e.isValid) { shield(e, 130); if (!(e instanceof Player)) pin(e, 120); }
  for (const x of folk) { enter(x, { cinema: state(x).set.cinema }); D.seen.add(x.id); if (state(x).set.cinema) { shot(x, spot(D, 1.5, 7.1, 12.4), spot(D, 2.7, 7.8, 16.5)); shot(x, spot(D, 2.2, 7.4, 13.2), spot(D, 2.75, 7.8, 16.5), .7, EASE.InSine); } }
  yield 14;
  for (let i = 0; i < 2; i++) arena.showBall(S, i, prize, BALL_ACT.cheer);
  drop(D, 2, prize, BALL_ACT.cheer); set(q.drum, "act", DRUM_ACT.fever); set(q.bell, "act", BELL_ACT.fever); set(q.board, "fast", true); set(q.board, "heat", 5);
  fx(dim, "star", spot(D, 2.75, 7.8, 15.6), { tint: "brass", size: 4 }); puff(dim, "flash_brass", spot(D, 2.75, 7.8, 15.4)); shake(dim, spot(D, 0, 4, 8), 1, .5, 60);
  for (const x of folk) { hear(x, "three"); caption(x, "", T.win[prize]); }
  yield 11;
  for (const x of folk) if (state(x).set.cinema) { shot(x, spot(D, 0, 3, 3), spot(D, 0, 6.9, 17)); shot(x, spot(D, 0, 5, -14.5), spot(D, 0, 5.4, 17), 2.5, EASE.OutSine); }
  for (let row = 4; row >= 0; row--) {
    for (const i of [row, row + 5]) { set(q.bays[i], "act", A.fling); set(q.shops[i], "flick", true); try { q.shops[i]?.playAnimation("animation.gs.shopfront.shake"); } catch { /* gone */ } sound(dim, "shut_fling", spot(D, arena.sideOf(i) * 7, 2, arena.rowOf(i)), { volume: 2.4, pitch: 1.1 - row * .04 }); }
    for (const x of [-4, 4]) { puff(dim, `confetti_${row}`, spot(D, x, 9.5, -14 + row * 7)); puff(dim, "tickets", spot(D, x * .5, 8.5, -14 + row * 7)); }
    if (row === 3) for (const x of folk) title(x, `§l§6${T.prize[prize]}`, D.saved ? T.saved : "");
    yield 6;
  }
  yield 14;
  for (const x of folk) fade(x, .3, .25, .7, [1, .86, .5]);
  yield 8;
}
function title(p, text, subtitle) { try { p.onScreenDisplay.setTitle(text, { fadeInDuration: 2, stayDuration: 34, fadeOutDuration: 12, subtitle }); } catch { /* left */ } }
function fadeRadio(D) { D.radio?.forEach((r) => { try { r?.fade(.8, 0); } catch { /* left */ } }); D.radio = undefined; }

// ------------------------------------------------------------------ 6. closing time
function* closing(D) {
  const folk = crowd(D);
  fadeRadio(D); D.sign = T.closing;
  for (const { e } of D.guests) if (e.isValid) shield(e, 50);
  for (const x of folk) { hear(x, "arcade_end"); shout(state(x), T.closing, 60); }
  for (let row = 4; row >= 0; row--) { lamps(D, row, false); yield 3; }
  for (const x of folk) fade(x, .3, .35, .6);
  yield 9;
}
/** Everybody goes back to where they came from, and the sky is empty again. Runs however it ended. */
function shut(D) {
  const S = D.A;
  // a night that was lost costs a while; one that was won is paid for when it is over
  if (!D.won) D.st.cool.open_arcade = Math.max(D.st.cool.open_arcade ?? 0, now() + DOMAIN.again);
  D.jobs.forEach(stop); D.live = false; fadeRadio(D);
  remove(D.gate); D.ring?.forEach(remove);
  for (const g of D.guests) {
    const e = g.e; if (!e.isValid) continue;
    try { if (e.dimension.id === S.dim.id && dist(e.location, S.o) < 90) e.teleport(g.from, { rotation: { x: 0, y: g.yaw } }); e.setDynamicProperty("gs:back", undefined); } catch { /* gone */ }
    unshield(e); shield(e, 20);
    if (e instanceof Player) { fogs(e, "gs_shut"); fogs(e, "gs_street"); const st = state(e); st.street = undefined; st.home = false; }
  }
  for (const q of world.getAllPlayers()) if (D.seen.has(q.id)) leave(q);
  // what fell in the street is not lost
  try { for (const e of S.dim.getEntities({ location: S.o, maxDistance: 34 })) if (/^minecraft:(item|xp_orb)$/.test(e.typeId) && e.location.y > S.c.y - 2) e.teleport(D.home); } catch { /* not loaded */ }
  arena.strike(S);
  try { arena.clear(S); } catch { /* the sweep gets it later */ }
  open = undefined;
}
/** Somebody left the game in the middle of it. They are no guest any more, and wake up where they were taken from. */
export function left(id) { if (open && open.p.id !== id) open.guests = open.guests.filter((g) => g.e.id !== id); }
export function bringBack(p) {
  const raw = p.getDynamicProperty("gs:back"); if (typeof raw !== "string" || open?.guests.some((g) => g.e.id === p.id)) return;
  p.setDynamicProperty("gs:back", undefined);
  try { const { dim, at } = JSON.parse(raw); if (p.location.y > at.y + 12) p.teleport(at, { dimension: world.getDimension(dim) }); } catch { /* an old note */ }
}
/** Admin: the next draw wins. */
export function force(p, prize = "gold") { if (!open?.live) { state(p).rigged = prize; return false; } open.force = prize; return true; }

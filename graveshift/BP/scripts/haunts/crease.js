/** Crease: a flyer with a number in it. The number is a promise: that many cuts, and then it has to breathe. */
import { WeatherType, world } from "@minecraft/server";
import { CLIP, CREASE } from "../data/tables.js";
import { fx, glide, now, puff, set, smack, sound } from "../core/fx.js";
import { alive, around, health, hurt } from "../core/hurt.js";
import { middle, wall } from "../core/space.js";
import { add, dirOf, dist, dist2, dot, flat, mix, place, rand, sub, up, yawOf } from "../core/vec.js";
import { brain, face, freeze, hold, prey, signal, thaw, victim } from "./brain.js";

brain("gs:crease", function* (e) { for (;;) { yield* lie(e); yield* hunt(e); } });
const T = (clip) => Math.round(CLIP[`crease.${clip}`] * 20);

/** Weather changes are announced, not asked for, so it is remembered here. */
const sky = new Map(), short = (id) => id.replace("minecraft:", "");
world.afterEvents.weatherChange.subscribe((ev) => { sky.set(short(ev.dimension), ev.newWeather !== WeatherType.Clear); });
function wet(e) {
  if (e.isInWater) return true;
  if (!sky.get(short(e.dimension.id))) return false;
  const top = e.dimension.getTopmostBlock({ x: e.location.x, z: e.location.z }); return !top || top.location.y < e.location.y + 1.5;
}
/** A wall to hang on, close to a place: feet on the ground, back to the bricks. */
export function poster(dim, at, far = 2.5) {
  let best;
  for (const yaw of [0, 90, 180, 270]) {
    const d = dirOf(yaw), low = wall(dim, up(at, .5), d, far), high = wall(dim, up(at, 1.7), d, far);
    if (!low || !high || Math.abs(low.range - high.range) > .1 || (best && best.range <= low.range)) continue;
    best = { range: low.range, yaw: yaw + 180, at: { x: low.at.x - d.x * .2, y: at.y, z: low.at.z - d.z * .2 } };
  }
  return best;
}
/** One more flyer on the wall. Where there is no wall it just stands around and pretends to be litter. */
function* lie(e) {
  const spot = poster(e.dimension, e.location, 1.8), hp = health(e);
  signal(e, "gs:sleep"); freeze(e);
  if (spot) { e.teleport(spot.at, { rotation: { x: 0, y: spot.yaw } }); set(e, "act", CREASE.flat); } else set(e, "act", CREASE.roam);
  do { yield 6; if (spot) hold(e, spot.yaw); } while (health(e) >= hp && !prey(e, spot ? 6.5 : 14));
  const t = prey(e, 16, false); if (t) face(e, t.location);
  if (spot) { set(e, "act", CREASE.peel); sound(e.dimension, "crease_peel", e.location, { volume: 1.5 }); yield 8; puff(e.dimension, "scraps", up(e.location, 1)); yield T("peel") - 8; }
  signal(e, "gs:wake"); set(e, "act", CREASE.roam); thaw(e);
}
function* hunt(e) {
  let next = now() + 10, lost = 0, limp = false, dives = 0;
  for (;;) {
    yield 3;
    const w = wet(e);
    if (w !== limp) { limp = w; set(e, "act", w ? CREASE.soggy : CREASE.roam); thaw(e, w ? .45 : 1); if (w) puff(e.dimension, "drip", up(e.location, 1.4)); }
    const t = prey(e, 20);
    if (!t) { if ((lost += 3) > 200) return; continue; }
    lost = 0; if (now() < next) continue;
    const d = dist2(e.location, t.location);
    if (limp) { if (d < 2 && dist(e.location, t.location) < 2.6) { hurt(e, t, 2, { knock: .2 }); sound(e.dimension, "crease_idle", e.location); next = now() + 30; } continue; }
    const jump = d > 5.5 && (dives < 2 || d > 8), cut = d < 7;
    if (!jump && !cut) continue;
    freeze(e);
    try { if (jump) { dives++; yield* dive(e, t); } else { dives = 0; yield* cuts(e, t); } } finally { if (e.isValid) { set(e, "cuts", 0); set(e, "act", CREASE.roam); thaw(e); } }
    next = now() + rand(16, 34);
  }
}
/** Shows its number, and keeps its word. */
function* cuts(e, t) {
  const dim = e.dimension, n = 1 + Math.floor(Math.random() * 4);
  face(e, t.location); set(e, "cuts", n); set(e, "act", CREASE.count); sound(dim, "crease_count", e.location, { volume: 1.5 });
  for (let i = 0; i < T("count"); i++) { if (alive(t)) face(e, t.location, 20); yield 1; }
  for (let i = 0; i < n; i++) {
    const right = i % 2 === 0, yaw = alive(t) ? face(e, t.location) : e.getRotation().y, f = dirOf(yaw);
    set(e, "act", right ? CREASE.cut_r : CREASE.cut_l); set(e, "cuts", n - i - 1);
    const go = Math.max(0, Math.min(1.9, (alive(t) ? dist2(e.location, t.location) : 1) - 1.1)); if (go > .2) e.applyImpulse({ x: f.x * go * .42, y: .04, z: f.z * go * .42 });
    yield 2;
    sound(dim, "crease_cut", e.location, { volume: 1.2, pitch: 1 + i * .09 });
    fx(dim, "slash", place(e.location, yaw, 0, 1.05, .8), { yaw: yaw + 180, tint: "violet", size: .7, roll: right ? 34 : -34 });
    for (const v of around(e, place(e.location, yaw, 0, 1, 1.2), 1.7, { spare: false }).filter(victim(e))) if (dot(flat(sub(v.location, e.location)), f) > .2) { hurt(e, v, 2, { dir: f, knock: .18, lift: .05 }); smack(dim, middle(v), { tint: "violet", size: .55, power: .15 }); }
    for (let k = 0; k < 6; k++) { hold(e, yaw); yield 1; }
  }
  e.clearVelocity(); set(e, "act", CREASE.roam); puff(dim, "scraps", up(e.location, 1)); yield 20; // out of breath
}
/** Folds itself into a plane, climbs, and comes down where you were. */
function* dive(e, t) {
  const dim = e.dimension; face(e, t.location); set(e, "act", CREASE.fold); sound(dim, "crease_fold", e.location, { volume: 1.4 }); yield T("fold");
  if (!alive(t)) return;
  set(e, "act", CREASE.dive); sound(dim, "crease_dive", e.location, { volume: 1.7 });
  const a = e.location, b = up(t.location, .3), f = flat(sub(b, a)), end = add(b, { x: f.x * 1.6, y: -.1, z: f.z * 1.6 }), top = { ...mix(a, b, .45), y: Math.max(a.y, b.y) + 3.4 }, n = Math.max(12, Math.round(dist(a, b) * 1.15)), met = new Set();
  let at = a;
  for (let i = 1; i <= n; i++) {
    const k = i / n, q = mix(mix(a, top, k), mix(top, end, k), k), d = sub(q, at), w = wall(dim, up(at, .5), d, dist(at, q) + .4);
    if (w) { puff(dim, "scraps", w.at); break; }
    hold(e, yawOf(d)); glide(e, q); at = q; if (i % 2) puff(dim, "trail_violet", up(at, .6));
    for (const v of around(e, up(at, .6), 1, { spare: false }).filter(victim(e))) if (!met.has(v.id)) { met.add(v.id); hurt(e, v, 5, { dir: f, knock: .8, lift: .3 }); smack(dim, middle(v), { tint: "violet", size: 1, power: .35 }); sound(dim, "crease_cut", v.location, { volume: 1.4, pitch: .8 }); }
    yield 1;
  }
  if (!e.isValid) return;
  e.clearVelocity(); set(e, "act", CREASE.unfold); yield T("unfold"); set(e, "act", CREASE.roam); yield 10;
}

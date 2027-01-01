/** Everything seen and heard. Nothing in here ever throws: an effect that cannot be shown is simply not shown. */
import { CameraShakeType, system, world } from "@minecraft/server";
import { FX, GROUND, TINT } from "../data/tables.js";
import { later } from "./seq.js";
import { dust, ground, soil } from "./space.js";
import { dist, up } from "./vec.js";

/** Puts one of our props into the world. Properties reach the phone a tick later, so props draw nothing until then. */
export function prop(dim, id, at, yaw = 0, props = {}) {
  try {
    const e = dim.spawnEntity(`gs:${id}`, at, { initialRotation: yaw });
    e.setRotation({ x: 0, y: yaw });
    for (const k in props) e.setProperty(`gs:${k}`, props[k]);
    return e;
  } catch { return undefined; }
}
export const set = (e, k, v) => { try { if (e?.isValid) e.setProperty(`gs:${k}`, v); } catch { /* gone */ } };
export const remove = (e) => { try { if (e?.isValid) { last.delete(e.id); e.remove(); } } catch { /* gone */ } };
export const expire = (e, ticks) => { if (e) later(ticks, () => remove(e)); return e; };
/** Moves a prop so that the phone draws the way smoothly: one push a tick that ends where we want it. */
let pushed = true, doubts = 0;
const last = new Map();
export function glide(e, to) {
  if (!e?.isValid) return;
  const l = e.location, d = { x: to.x - l.x, y: to.y - l.y, z: to.z - l.z }, far = Math.hypot(d.x, d.y, d.z), was = last.get(e.id);
  try {
    if (pushed && far < 8) {
      // Should pushes turn out not to move anything, use plain teleports from then on.
      if (was && was.far > .2) doubts = dist(was.l, l) < .01 ? doubts + 1 : 0;
      if (doubts > 12) pushed = false;
      last.set(e.id, { l, far });
      e.clearVelocity(); e.applyImpulse(d);
    } else e.teleport(to);
  } catch { /* gone */ }
}

const LIFE = { ring: 12, star: 8, crack: 60, slash: 7, dash: 7, crown: 14, wave: 16, pillar: 34, debris: 64, gap: 10, ghost_run: 12, ghost_punch: 12, ghost_hook: 12, ghost_air: 12, ribbons_out: 24 };
/**
 * One of the sculpted effects. `tint` is a colour, or the ground for debris.
 * @param {any} dim @param {string} kind @param {any} at
 * @param {{ yaw?: number, tint?: string, size?: number, pitch?: number, roll?: number, life?: number }} [o]
 */
export function fx(dim, kind, at, { yaw = 0, tint = "verm", size = 1, pitch = 0, roll = 0, life } = {}) {
  const e = prop(dim, "fx", at, yaw, { kind: FX[kind], tint: (kind === "debris" ? GROUND : TINT)[tint] ?? 0, size, pitch, roll });
  return expire(e, life ?? LIFE[kind] ?? 20);
}
export function puff(dim, name, at, vars) { try { dim.spawnParticle(`gs:${name}`, at, vars); } catch { /* not loaded */ } }
export function puffTo(p, name, at, vars) { try { p.spawnParticle(`gs:${name}`, at, vars); } catch { /* not loaded */ } }

/** A sound in the world. Loud ones carry further: the game plays a sound for 16 blocks times its volume. */
export function sound(dim, name, at, { volume = 1, pitch = 1, spread = .05 } = {}) { try { dim.playSound(`gs.${name}`, at, { volume, pitch: pitch * (1 + (Math.random() * 2 - 1) * spread) }); } catch { /* not loaded */ } }
/**
 * A sound in one head only. Returns a handle that can fade it.
 * @param {any} p @param {string} name @param {{ volume?: number, pitch?: number, loop?: number }} [o]
 */
export function hear(p, name, { volume = 1, pitch = 1, loop } = {}) { try { return p.playSound(`gs.${name}`, { volume, pitch, ...(loop ? { loopCount: loop } : {}) }); } catch { return undefined; } }

export const peopleNear = (dim, at, far) => { try { return dim.getPlayers({ location: at, maxDistance: far }); } catch { return []; } };
/** Shakes every screen nearby, less with distance. */
export function shake(dim, at, power, seconds = .25, far = 20) {
  for (const p of peopleNear(dim, at, far)) shakeOne(p, power * (1 - dist(p.location, at) / (far * 1.15)), seconds);
}
export function shakeOne(p, power, seconds = .25, type = CameraShakeType.Rotational) { if (power > .02 && !calm.has(p.id)) try { p.camera.addShake({ duration: seconds, intensity: Math.min(1.5, power), type }); } catch { /* left */ } }
/** Players who switched shaking off. */
export const calm = new Set();

/** A heavy thing meets the ground: crack, flying blocks, dust in the colour of the place. */
export function crater(dim, at, { size = 1, tint = "verm", power = .5, crown = true } = {}) {
  const g = ground(dim, at, 1.5, 4), s = soil(g?.block), p = { x: at.x, y: (g?.y ?? at.y) + .02, z: at.z }, yaw = Math.random() * 360;
  fx(dim, "ring", up(p, .05), { tint, size: size * 1.1, yaw });
  if (g) { fx(dim, "crack", up(p, .03), { tint, size: size * .9, yaw }); fx(dim, "debris", p, { tint: s, size: Math.min(1.6, size), yaw }); puff(dim, `slam_${dust(s)}`, up(p, .1)); }
  if (crown) fx(dim, "crown", p, { size: size * .9, yaw });
  shake(dim, at, power, .3, 14 + size * 8);
  return p;
}
/** The moment of contact: a small star with long rays, sparks, a nudge of the screen. */
export function smack(dim, at, { tint = "verm", size = 1, power = .2, yaw = Math.random() * 360 } = {}) {
  fx(dim, "star", at, { tint, size, yaw, roll: Math.random() * 90 - 45 });
  puff(dim, `sparks_${tint}`, at);
  shake(dim, at, power, .15, 14);
}
export function say(p, text) { try { p.sendMessage(text); } catch { /* left */ } }
export const now = () => system.currentTick;
export const everyone = () => world.getAllPlayers();

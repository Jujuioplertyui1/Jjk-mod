/** What all our mobs share: one train of thought each, feet that stop while they strike, and a proper look before they do. */
import { GameMode, Player, world } from "@minecraft/server";
import { foe, health, isFamily, isSafe } from "../core/hurt.js";
import { report, run, stop } from "../core/seq.js";
import { clear, middle } from "../core/space.js";
import { add, dist, flat, mul, sub, wrap, yawOf } from "../core/vec.js";

const makers = new Map(), minds = new Map();
/** make(entity) is a generator that goes on for as long as the mob lives. */
export const brain = (typeId, make) => makers.set(typeId, make);
export function think(e) {
  if (!e?.isValid || minds.has(e.id) || !makers.has(e.typeId)) return;
  const id = e.id, make = makers.get(e.typeId);
  minds.set(id, undefined);
  const job = run(e.typeId, function* () { try { yield 1; yield* make(e); } finally { minds.delete(id); } });
  if (!job.over) minds.set(id, job);
}
/** Ends a train of thought, so that somebody else (a scene) can move the body. */
export function daze(e) { stop(minds.get(e.id)); minds.delete(e.id); }
/** Somebody else is moving this body at the moment. Not saved: a world that closes in the middle of a scene wakes up without it. */
const taken = new Set();
export const busy = (e) => taken.has(e.id);
export const occupy = (e, yes) => { if (yes) taken.add(e.id); else taken.delete(e.id); };
/** Mobs that came back with their chunk, or whose thoughts broke off, start again. */
export function scan() {
  const dims = new Set(world.getAllPlayers().map((p) => p.dimension));
  if (taken.size > 40) for (const id of taken) if (!world.getEntity(id)) taken.delete(id);
  for (const dim of dims) for (const family of ["haunt", "civilian"]) try { for (const e of dim.getEntities({ families: [family] })) think(e); } catch (e) { report("scan", e); }
}

/** An attack of ours never hurts other haunts. */
export const victim = (e) => (t) => foe(e, t) && !isFamily(t, "haunt");
const COUNTS = { excludeGameModes: [GameMode.Creative, GameMode.Spectator] };
/** The nearest player worth hunting. */
export function prey(e, far, see = true) {
  const eye = middle(e);
  return e.dimension.getPlayers({ ...COUNTS, location: e.location, maxDistance: far }).filter((p) => health(p) > 0 && !isSafe(p.id)).sort((a, b) => dist(a.location, e.location) - dist(b.location, e.location)).find((p) => !see || clear(e.dimension, eye, middle(p)) || clear(e.dimension, eye, p.getHeadLocation()));
}
export const signal = (e, event) => { try { e.triggerEvent(event); } catch { /* gone */ } };
export function freeze(e) { e.getComponent("minecraft:movement")?.setCurrentValue(0); }
export function thaw(e, pace = 1) { const m = e.getComponent("minecraft:movement"); if (!m) return; m.resetToDefaultValue(); if (pace !== 1) m.setCurrentValue(m.defaultValue * pace); }
/** Turns the body towards a place, at most so many degrees. */
export function face(e, at, most = 180) {
  const now = e.getRotation().y, want = yawOf(flat(sub(at, e.location))), d = wrap(want - now);
  const yaw = now + Math.max(-most, Math.min(most, d)); e.setRotation({ x: 0, y: yaw }); return yaw;
}
export const hold = (e, yaw) => e.setRotation({ x: 0, y: yaw });
/** Where somebody will be in a moment. */
export const ahead = (t, ticks) => { const v = t instanceof Player ? t.getVelocity() : { x: 0, y: 0, z: 0 }; return add(t.location, mul({ x: v.x, y: 0, z: v.z }, ticks)); };

/** Creatures that take half again as much at the moment. */
export const open = new Set();

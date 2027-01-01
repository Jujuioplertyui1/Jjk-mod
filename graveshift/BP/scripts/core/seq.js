/**
 * Choreography. A move, a show or a fight is a generator: `yield 5` means "five ticks later".
 * One loop runs them all. A scene that is stopped still runs its `finally`, so nothing is left behind.
 */
import { system } from "@minecraft/server";

const jobs = new Set(), timers = [];
/** What happens when a creature dies or a chunk unloads in the middle of a scene. Not worth a line in the log. */
const EXPECTED = /InvalidEntity|InvalidActor|LocationInUnloadedChunk|LocationOutOfWorld|entity is invalid|unloaded|not loaded/i;
export function report(where, e) { if (!EXPECTED.test(`${e?.name} ${e?.message}`)) console.warn(`[Graveshift] ${where}: ${e?.name ?? ""} ${e?.message ?? e}\n${e?.stack ?? ""}`); }

function finish(job) { job.over = true; jobs.delete(job); }
function step(job) {
  job.running = true;
  try { const r = job.it.next(); if (r.done) finish(job); else job.wait = Math.max(1, Math.round(r.value ?? 1)); } catch (e) { finish(job); report(job.name, e); }
  job.running = false;
  if (job.halt && !job.over) stop(job);
}
/** Starts a scene right away and returns a handle for `stop`. */
export function run(name, make) { const job = { name, it: make(), wait: 0, over: false, running: false, halt: false }; jobs.add(job); step(job); return job; }
export function stop(job) {
  if (!job || job.over) return;
  if (job.running) { job.halt = true; return; }
  finish(job);
  try { job.it.return(); } catch (e) { report(job.name, e); }
}
/** One thing, later. */
export function later(ticks, fn) { timers.push({ at: system.currentTick + Math.max(1, ticks), fn }); }
export function tick() {
  const now = system.currentTick;
  for (let i = timers.length - 1; i >= 0; i--) if (timers[i].at <= now) { const [t] = timers.splice(i, 1); try { t.fn(); } catch (e) { report("later", e); } }
  for (const job of [...jobs]) if (!job.over && --job.wait <= 0) step(job);
}
export const running = () => jobs.size;

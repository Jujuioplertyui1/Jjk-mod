/** Hex Sense: who is near, and what they are. It shows what an aura says. It cannot show who is saying it. */
import { Player, TextPrimitive, world } from "@minecraft/server";
import { MOVE } from "../config.js";
import { hear, puffTo } from "../core/fx.js";
import { alive, isFamily } from "../core/hurt.js";
import { run, stop } from "../core/seq.js";
import { aim } from "../core/space.js";
import { dist, up } from "../core/vec.js";
import { has, peek, shout, touch } from "../state.js";
import { BOOK, T } from "../text.js";
import { act, move } from "../moves/cast.js";
import { callOut } from "./callout.js";
import { isPerson, isWorn, nameOf } from "./people.js";

const LABEL = { blue: { red: .55, green: .85, blue: 1, alpha: 1 }, violet: { red: .78, green: .5, blue: 1, alpha: 1 }, gold: { red: 1, green: .8, blue: .35, alpha: 1 }, amber: { red: 1, green: .62, blue: .3, alpha: 1 } };
/** Colour and name, the way an aura gives them. Somebody who is worn looks like somebody. */
export function aura(e) {
  if (e instanceof Player) return { colour: peek(e.id)?.night ? "gold" : "blue", name: e.name };
  if (isPerson(e)) return { colour: "blue", name: nameOf(e) };
  if (isFamily(e, "lodger")) return { colour: "amber", name: BOOK.lodger.name };
  return { colour: "violet", name: BOOK[e.typeId.slice(3)]?.name ?? "?" };
}
export const rangeOf = (st) => (has(st, "long") ? MOVE.hex_sense.long : MOVE.hex_sense.range);
/** Everybody with an aura near somebody, nearest first. */
export function around(p, far) {
  const found = new Map(), at = p.location, dim = p.dimension;
  for (const families of [["haunt"], ["person"]]) for (const e of dim.getEntities({ location: at, maxDistance: far, families })) found.set(e.id, e);
  for (const q of dim.getPlayers({ location: at, maxDistance: far })) if (q.id !== p.id && q.getGameMode() !== "Spectator") found.set(q.id, q);
  return [...found.values()].sort((a, b) => dist(a.location, at) - dist(b.location, at));
}
export const lookedAt = (p, far = 8) => aim(p, far, isPerson, 12).entity;

move("hex_sense", { skill: "sense", item: "hex_sense", shout: false, *play(p, st) {
  const who = lookedAt(p);
  if (st.sense && who) { callOut(p, who); return; }
  if (st.sense) { const job = st.sense.job; st.sense = undefined; stop(job); return; }
  act(p, "sense");
  const sense = (st.sense = { seen: /** @type {any[]} */ ([]), job: /** @type {any} */ (undefined) }); sense.job = run("sense", () => look(p, st, sense));
  if (sense.job.over) st.sense = undefined;
} });

function* look(p, st, sense) {
  const labels = new Map(), far = rangeOf(st), drain = MOVE.hex_sense.drain / 20, pulse = has(st, "second");
  hear(p, "sense_on", { volume: .8 }); puffTo(p, "pulse_blue", up(p.location, .1));
  try { p.fogSettings.push("gs:sense", "gs_sense"); } catch { /* left */ }
  try {
    for (let t = 0; t < MOVE.hex_sense.lasts && alive(p); t++) {
      if (!st.night && !st.locked) { st.hex -= drain; touch(st); if (st.hex <= 0) { st.hex = 0; break; } }
      if (t % 10 === 0) {
        sense.seen = around(p, far).slice(0, 24);
        for (const e of sense.seen) if (isFamily(e, "haunt")) { const k = isFamily(e, "lodger") ? "lodger" : e.typeId.slice(3); if (st.met[k] === undefined) { st.met[k] = 0; touch(st); shout(st, T.newPage(BOOK[k].name), 60); } }
        for (const [id, l] of labels) if (!sense.seen.some((e) => e.id === id)) { drop(l.shape); labels.delete(id); }
        for (const e of sense.seen) { const a = aura(e), l = labels.get(e.id); if (l?.name === a.name && l.colour === a.colour) continue; if (l) drop(l.shape); labels.set(e.id, { ...a, shape: tag(p, e, a) }); }
      }
      if (t % 8 === 0) for (const e of sense.seen) if (e.isValid) puffTo(p, `aura_${aura(e).colour}`, e.location);
      // one heart each. Some have two.
      const beat = t % 32;
      if (pulse && (beat === 0 || beat === 7)) {
        let heard = false;
        for (const e of sense.seen) if (e.isValid && (beat === 0 || (isPerson(e) && isWorn(e)))) { puffTo(p, `pulse_${aura(e).colour}`, up(e.location, .1)); if (!heard && dist(e.location, p.location) < 14) { heard = true; hear(p, "sense_beat", { volume: .6, pitch: beat ? .86 : 1 }); } }
      }
      yield 1;
    }
  } finally {
    for (const l of labels.values()) drop(l.shape);
    if (st.sense === sense) st.sense = undefined;
    if (p.isValid) { try { p.fogSettings.remove("gs_sense"); } catch { /* left */ } hear(p, "sense_off", { volume: .7 }); }
  }
}
/** A name over a head, through walls, for one pair of eyes. */
function tag(p, e, a) {
  try {
    const t = new TextPrimitive({ x: 0, y: e.getAABB().extent.y * 2 + .45, z: 0 }, a.name);
    t.attachedTo = e; t.visibleTo = [p]; t.color = LABEL[a.colour]; t.depthTest = false; t.scale = .9; t.maximumRenderDistance = 64; t.timeLeft = MOVE.hex_sense.lasts / 20 + 2;
    world.primitiveShapesManager.addText(t, e.dimension); return t;
  } catch { return undefined; }
}
function drop(shape) { try { shape?.remove(); } catch { /* gone */ } }

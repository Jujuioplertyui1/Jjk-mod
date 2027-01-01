/** Ordinary people, mostly. Who wears one is known only to the server: a phone is never told. */
import { CIV, LOOK } from "../data/tables.js";
import { now, prop, remove, set, sound } from "../core/fx.js";
import { isFamily } from "../core/hurt.js";
import { later } from "../core/seq.js";
import { dist, pick, rand, up } from "../core/vec.js";
import { LOOKS, PEOPLE, TALK, TALK_WORN } from "../text.js";
import { shout, state } from "../state.js";
import { brain, busy, face, freeze, occupy, signal, thaw } from "../haunts/brain.js";

const KINDS = Object.keys(LOOK);
export const kindOf = (e) => KINDS[e.getProperty("gs:look")] ?? "clerk";
export const nameOf = (e) => e.getDynamicProperty("gs:who") ?? e.nameTag ?? "";
/** Is he in there? */
export const isWorn = (e) => { try { return e.getDynamicProperty("gs:worn") === true; } catch { return false; } };
export const wear = (e, yes = true) => { e.setDynamicProperty("gs:worn", yes ? true : undefined); e.removeTag("gs_spent"); };

/** @param {any} dim @param {any} at @param {{ look?: string, name?: string, yaw?: number, worn?: boolean }} [o] */
export function person(dim, at, { look = pick(KINDS), name, yaw = rand(-180, 180), worn = false } = {}) {
  const e = prop(dim, "civilian", at, yaw, { look: LOOK[look] }); if (!e) return undefined;
  settle(e, name); if (worn) wear(e);
  return e;
}
/** Somebody from a spawn egg gets a name and a face, too. */
export function settle(e, name) {
  if (e.getDynamicProperty("gs:who")) return;
  const taken = new Set(e.dimension.getEntities({ location: e.location, maxDistance: 64, families: ["civilian"] }).map((x) => x.getDynamicProperty("gs:who"))), free = PEOPLE.filter((n) => !taken.has(n));
  e.setDynamicProperty("gs:who", name ?? pick(free.length ? free : PEOPLE)); e.nameTag = nameOf(e);
}

brain("gs:civilian", function* (e) {
  if (!e.getDynamicProperty("gs:who")) { set(e, "look", LOOK[pick(KINDS)]); settle(e); }
  const met = new Map(); let odd = now() + rand(300, 900), down = e.getProperty("gs:act") === CIV.dazed;
  if (!busy(e)) thaw(e);
  signal(e, "gs:wake");
  for (;;) {
    if (down) { down = false; freeze(e); yield 84; set(e, "act", CIV.roam); thaw(e); }
    yield 8 + Math.floor(Math.random() * 5);
    if (busy(e)) continue;
    // on their way somewhere, and now they are there. He stays: he lives here
    if (e.getDynamicProperty("gs:passing") && !isWorn(e) && !e.dimension.getPlayers({ location: e.location, maxDistance: 44, closest: 1 }).length) { remove(e); return; }
    // something is out there
    const bad = e.dimension.getEntities({ location: e.location, maxDistance: 9, families: ["haunt"] }).find((h) => (h.getProperty("gs:act") ?? 1) > 0);
    if (bad && !isWorn(e)) { set(e, "act", CIV.cower); freeze(e); if (Math.random() < .2) sound(e.dimension, "gasp", e.location); yield 30; if (!still(e)) { set(e, "act", CIV.roam); thaw(e); } continue; }
    const [p] = e.dimension.getPlayers({ location: e.location, maxDistance: 5, closest: 1 });
    if (p && now() - (met.get(p.id) ?? -9999) > 1200) { met.set(p.id, now()); face(e, p.location); set(e, "act", CIV.wave); freeze(e); yield 36; set(e, "act", CIV.roam); thaw(e); }
    // once in a while, a door somewhere. There is no door here.
    if (isWorn(e) && now() > odd) { odd = now() + rand(400, 1000); sound(e.dimension, Math.random() < .5 ? "latch" : "knock", up(e.location, 1.6), { volume: .35, pitch: .9 }); }
  }
});
const still = (e) => e.dimension.getEntities({ location: e.location, maxDistance: 9, families: ["haunt"] }).some((h) => (h.getProperty("gs:act") ?? 1) > 0);

/** A tap on somebody. */
export function chat(p, e) {
  const st = state(p); if (now() < (st.chatAt ?? 0) || e.getProperty("gs:act") === CIV.dazed) return;
  st.chatAt = now() + 30;
  const worn = isWorn(e), line = pick(worn && Math.random() < .45 ? TALK_WORN : TALK[kindOf(e)]);
  face(e, p.location); set(e, "act", CIV.talk); sound(e.dimension, "talk", up(e.location, 1.6), { pitch: worn ? .93 : 1, spread: .08 });
  occupy(e, true); freeze(e);
  shout(st, `§7${nameOf(e)}, ${LOOKS[kindOf(e)]}§r\n${line}`, 90);
  later(44, () => { if (!e.isValid) return; occupy(e, false); if (e.getProperty("gs:act") === CIV.talk) { set(e, "act", CIV.roam); thaw(e); } });
}
export const isPerson = (e) => isFamily(e, "person");
export const nearPeople = (dim, at, far) => dim.getEntities({ location: at, maxDistance: far, families: ["civilian"] }).sort((a, b) => dist(a.location, at) - dist(b.location, at));

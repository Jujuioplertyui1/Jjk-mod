/** Who turns up, and when. Slow and local: a few block reads for every player now and then. */
import { BlockVolume, Difficulty, GameMode, world } from "@minecraft/server";
import { WORLD } from "../config.js";
import { prop, sound, say } from "../core/fx.js";
import { report } from "../core/seq.js";
import { clear, fits, ground } from "../core/space.js";
import { dist, dot, norm, pick, place, rand, sub, up } from "../core/vec.js";
import { rankNo, state } from "../state.js";
import { T } from "../text.js";
import { isWorn, person, wear } from "../lodger/people.js";
import { poster } from "./crease.js";
import { think } from "./brain.js";

const night = () => { const t = world.getTimeOfDay(); return t > 13000 && t < 23000; };
const LAMPS = ["torch", "soul_torch", "copper_torch", "lantern", "soul_lantern", "copper_lantern", "lit_pumpkin", "campfire", "soul_campfire", "glowstone", "sea_lantern", "shroomlight", "end_rod", "redstone_torch", "lit_redstone_lamp", "froglight"].map((n) => `minecraft:${n}`);
const lit = (dim, at) => { const [x, y, z] = [at.x, at.y, at.z].map(Math.floor); return dim.containsBlock(new BlockVolume({ x: x - 6, y: y - 3, z: z - 6 }, { x: x + 6, y: y + 5, z: z + 6 }), { includeTypes: LAMPS }, true); };
/** Dark enough for a haunt. At night the light of the sky does not count, but a lamp does: a lit street stays quiet. */
const dark = (dim, at) => { try { const all = dim.getLightLevel(at); return all <= 7 || (night() && all <= dim.getSkyLightLevel(at) && !lit(dim, at)); } catch { return false; } };
/** Would somebody see it appear? */
const seen = (dim, at) => dim.getPlayers({ location: at, maxDistance: 48 }).some((p) => { const d = sub(up(at, 1), p.getHeadLocation()); return dot(norm(d), p.getViewDirection()) > .45 && clear(dim, p.getHeadLocation(), up(at, 1)); });
/** Solid ground with room to stand, some way off. */
function spot(p, near, far, test) {
  const dim = p.dimension;
  for (let i = 0; i < 8; i++) {
    const at = place(p.location, rand(0, 360), 0, 0, rand(near, far)); if (!dim.isChunkLoaded(at)) continue;
    const g = ground(dim, at, 7, 14); if (!g || /leaves|lava|magma|cactus|water/.test(g.block.typeId)) continue;
    const q = { x: Math.floor(at.x) + .5, y: g.y, z: Math.floor(at.z) + .5 };
    if (fits(dim, q, 2) && test(q)) return q;
  }
  return undefined;
}
const near = (dim, at, family) => dim.getEntities({ location: at, maxDistance: WORLD.near, families: [family] });
const plays = (p) => p.getGameMode() !== GameMode.Spectator && p.dimension.id !== "minecraft:the_end";

/** Night, or a place without light: something is standing there that was not there before. */
export function haunt(p) {
  const dim = p.dimension; if (world.getDifficulty() === Difficulty.Peaceful || near(dim, p.location, "haunt").length >= WORLD.maxHaunts) return undefined;
  const at = spot(p, 16, 32, (q) => dark(dim, up(q, 1)) && !seen(dim, q)); if (!at) return undefined;
  if (Math.random() < .45) return begin(prop(dim, "coinmaw", at, rand(-180, 180)));
  const wall = poster(dim, at, 4); return begin(prop(dim, "crease", wall?.at ?? at, wall?.yaw ?? rand(-180, 180)));
}
const begin = (e) => { if (e) think(e); return e; };
/** By day, people on their way somewhere. */
function passerBy(p) {
  const dim = p.dimension; if (dim.id !== "minecraft:overworld" || near(dim, p.location, "civilian").length >= WORLD.maxPeople) return;
  const at = spot(p, 18, 36, (q) => !dark(dim, up(q, 1)) && !seen(dim, q)); if (at) person(dim, at)?.setDynamicProperty("gs:passing", true);
}
let lastNight = -1;
/** Some nights somebody does not come home alone. */
function moveIn(p) {
  const day = world.getDay(); if (day === lastNight || rankNo(state(p)) < 2) return;
  lastNight = day; if (Math.random() > WORLD.lodgerChance) return;
  const all = near(p.dimension, p.location, "civilian"); if (!all.length || all.some(isWorn) || near(p.dimension, p.location, "lodger").length) return;
  const e = pick(all.filter((c) => dist(c.location, p.location) > 8 && !seen(p.dimension, c.location))); if (!e) return;
  wear(e); sound(p.dimension, "far_door", e.location, { volume: 2.5 }); for (const q of p.dimension.getPlayers({ location: e.location, maxDistance: 48 })) say(q, `§8${T.farDoor}`);
}
export function direct(now) {
  const due = (every) => now % every === 0; if (!due(WORLD.hauntEvery) && !due(WORLD.peopleEvery)) return;
  for (const p of world.getAllPlayers()) try {
    if (!plays(p) || state(p).street) continue;
    const late = night();
    if (due(WORLD.hauntEvery)) { if (late || dark(p.dimension, up(p.location, 1))) haunt(p); if (late) moveIn(p); }
    if (due(WORLD.peopleEvery) && !late) passerBy(p);
  } catch (e) { report("director", e); }
}

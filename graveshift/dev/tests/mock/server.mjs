/**
 * Mock of @minecraft/server 2.11.0. Strictness comes from the typings (see typings.mjs), content ids from the packs.
 * Known guesses about the engine are listed in ASSUMPTIONS and can be switched per world.
 */
import { fileURLToPath } from "node:url";
import { dirname, join as pathJoin } from "node:path";
import * as pack from "./packdata.mjs";
import { parseTypings, memberTable } from "./typings.mjs";
import { MinecraftBlockTypes, MinecraftEffectTypes } from "@minecraft/vanilla-data";

const here = dirname(fileURLToPath(import.meta.url));
const T = parseTypings(pathJoin(here, "../../node_modules/@minecraft/server/index.d.ts"));
const BLOCKS = new Set(Object.values(MinecraftBlockTypes)), EFFECTS = new Set(Object.values(MinecraftEffectTypes).map((t) => t.replace("minecraft:", "")));

// ---------------------------------------------------------------- engine state (test side)
/** @type {any} */
export const $ = {
  mode: "early", inEvent: false, tick: 0, errors: [], unknown: new Set(), missing: new Set(), warnings: [],
  particles: [], sounds: [], commands: [], actionbars: [], titles: [], messages: [], shakes: [], damage: [], blockEdits: [], impulses: [], teleports: [], touched: [],
  shapes: new Set(), fades: [], anims: [], lateProps: [], handles: [], customCommands: new Map(), entities: new Map(), players: new Map(), saved: new Map(), worldProps: new Map(), difficulty: "Normal", timeOfDay: 18000,
  record: true, counts: { particles: 0, sounds: 0, actionbars: 0, spawns: 0, queries: 0 },
  ASSUMPTIONS: {
    hurtBeforeInImmunity: false, // does beforeEvents.entityHurt fire for a hit that i-frames will swallow?
    hitEventFirst: false,        // is entityHitEntity delivered before entityHurt (after)?
    immunityTicks: 10,
  },
};
const queue = []; // pending after-events
const vlog = (k, x) => { if ($.record) $[k].push({ tick: $.tick, ...x }); };

// ---------------------------------------------------------------- error classes
const mkErr = (n) => ({ [n]: class extends Error { constructor(m) { super(m ?? n); this.name = n; } } })[n];
export const E = Object.fromEntries([...T.errors, "EngineError", "InvalidArgumentError", "ArgumentOutOfBoundsError", "UnsupportedFunctionalityError", "PropertyOutOfBoundsError"].map((n) => [n, mkErr(n)]));
const chkVec = (v, what = "Vector3") => {
  if (!v || typeof v !== "object" || ![v.x, v.y, v.z].every((n) => typeof n === "number")) throw new TypeError(`Native type conversion failed: ${what} ${JSON.stringify(v)}`);
  if (![v.x, v.y, v.z].every(Number.isFinite)) throw new E.InvalidArgumentError(`${what} is not finite: ${JSON.stringify(v)}`);
};
const chkNum = (n, what) => { if (typeof n !== "number") throw new TypeError(`Native type conversion failed: ${what}=${n}`); if (!Number.isFinite(n)) throw new E.InvalidArgumentError(`${what}=${n}`); };
const chkStr = (s, what) => { if (typeof s !== "string") throw new TypeError(`Native type conversion failed: ${what}=${s}`); };
const RAW_KEYS = new Set(["rawtext", "text", "translate", "with", "score", "selector"]);
export const chkRaw = (m) => {
  if (typeof m === "string") return;
  if (Array.isArray(m)) return m.forEach(chkRaw);
  if (!m || typeof m !== "object") throw new E.RawMessageError(`bad RawMessage ${m}`);
  for (const [k, v] of Object.entries(m)) {
    if (!RAW_KEYS.has(k)) throw new E.RawMessageError(`unknown RawMessage key ${k}`);
    if (k === "rawtext") { if (!Array.isArray(v)) throw new E.RawMessageError("rawtext must be an array"); v.forEach(chkRaw); }
    if ((k === "text" || k === "translate") && typeof v !== "string") throw new E.RawMessageError(`${k} must be a string, got ${typeof v}`);
    if (k === "with" && Array.isArray(v) && v.some((x) => typeof x !== "string")) throw new E.RawMessageError("with[] must hold strings");
    if (k === "with" && !Array.isArray(v)) chkRaw(v);
  }
};

// ---------------------------------------------------------------- strict API objects
const tables = new Map();
const tableOf = (name) => { let t = tables.get(name); if (!t) tables.set(name, t = memberTable(T.classes, name)); return t; };
/** Wraps an implementation object so only typed members are reachable and every privilege rule is enforced. */
function api(name, impl, validOf) {
  const table = tableOf(name);
  const cache = new Map();
  const guard = (key, d, write) => {
    if ($.mode === "restricted" && d.restricted && (write || d.method)) throw new E.EngineError(`Native ${d.method ? "function" : "property setter"} [${name}::${key}] does not have required privileges.`);
    if ($.mode === "early" && !d.early) throw new E.EngineError(`Native [${name}::${key}] cannot be used in early execution.`);
    if (validOf && d.needsValid && !validOf()) throw new E.InvalidEntityError(`Failed to use '${key}': entity is invalid`);
  };
  const h = new Proxy(impl, {
    get(t, key) {
      if (typeof key === "symbol") return Reflect.get(t, key, t);
      if (key === "constructor") return t.constructor;
      const d = table.get(key);
      if (!d) { if (key !== "then" && key !== "toJSON" && key !== "inspect") $.unknown.add(`${name}.${key}`); return undefined; }
      if (!d.method) { guard(key, d, false); if (!(key in t) && !d.optional) { $.missing.add(`${name}.${key}`); throw new Error(`MOCK-MISSING ${name}.${key}`); } return Reflect.get(t, key, t); }
      let f = cache.get(key);
      if (!f) cache.set(key, f = (...a) => {
        guard(key, d, false);
        if (typeof t[key] !== "function") { $.missing.add(`${name}.${key}()`); throw new Error(`MOCK-MISSING ${name}.${key}()`); }
        return t[key](...a);
      });
      return f;
    },
    set(t, key, v) {
      const d = table.get(key);
      if (!d) { $.unknown.add(`${name}.${String(key)}=`); throw new TypeError(`Cannot add ${String(key)} to ${name}`); }
      if (d.readonly || d.method) throw new TypeError(`no setter for property ${name}.${key}`);
      guard(key, d, true); t[key] = v; return true;
    },
    has: (t, k) => table.has(k) || k in t,
  });
  return h;
}

// ---------------------------------------------------------------- blocks and dimensions
const bkey = (x, y, z) => `${x},${y},${z}`;
const NONSOLID = /air$|water|lava|light_block|grass_block_plant|short_grass|tall_grass|torch|flower|rail|vine|web|sign|carpet|snow_layer|fire$/;
const solid = (id) => !NONSOLID.test(id);
const known = (id) => { if (!(id.startsWith("minecraft:") ? BLOCKS.has(id) : pack.blocks.has(id))) throw new E.InvalidArgumentError(`unknown block ${id}`); return id; };
const idOf = (b) => { const id = typeof b === "string" ? b : b?.$id ?? b?.id; chkStr(id, "block"); return known(id.includes(":") ? id : `minecraft:${id}`); };
/** You stand on these, but getBlockBelow and getBlockAbove look past them unless passable blocks are asked for (measured on 1.26.62). */
const OVERLOOKED = /(?<!double_\w*)slab|stairs|glass|leaves|farmland|grass_path|fence/;

export class BlockType { constructor(id) { this.id = id; } }
export class BlockPermutation {
  static resolve(id, states) {
    const p = new BlockPermutation(); p.$id = idOf(id); p.type = new BlockType(p.$id); p.states = { ...states };
    const own = pack.blocks.get(p.$id)?.description?.states ?? {};
    if (!p.$id.startsWith("minecraft:")) for (const [k, v] of Object.entries(p.states)) { const allowed = Array.isArray(own[k]) ? own[k] : own[k]?.values ? Array.from({ length: own[k].values.max - own[k].values.min + 1 }, (_, i) => own[k].values.min + i) : []; if (!allowed.includes(v)) throw new E.InvalidArgumentError(`block state ${k}=${v}`); }
    return p;
  }
  matches(n) { return this.$id === n || this.$id === `minecraft:${n}`; } getState(k) { return this.states?.[k]; } hasTag() { return false; } getTags() { return []; }
}
export class Block {
  constructor(dim, x, y, z) { this.$d = dim; this.x = x; this.y = y; this.z = z; this.$h = api("Block", this); return this.$h; }
  get #load() { if (!this.$d.loaded(this.x, this.z)) throw new E.LocationInUnloadedChunkError(); return true; }
  get dimension() { return this.$d.$h; } get location() { return { x: this.x, y: this.y, z: this.z }; }
  get isValid() { return this.$d.loaded(this.x, this.z); }
  get typeId() { this.#load; return this.$d.blockId(this.x, this.y, this.z); }
  get type() { return new BlockType(this.typeId); }
  get permutation() { return BlockPermutation.resolve(this.typeId); }
  get isAir() { return this.typeId === "minecraft:air"; }
  get isLiquid() { return /water|lava/.test(this.typeId); }
  get isWaterlogged() { this.#load; return false; }
  isLiquidBlocking(type) { chkStr(type, "liquidType"); return solid(this.typeId); }
  getLightLevel() { return this.$d.lightAt(this); } getSkyLightLevel() { return this.$d.skyAt(this); }
  above(n = 1) { return this.offset({ x: 0, y: n, z: 0 }); } below(n = 1) { return this.above(-n); }
  north(n = 1) { return this.offset({ x: 0, y: 0, z: -n }); } south(n = 1) { return this.north(-n); }
  east(n = 1) { return this.offset({ x: n, y: 0, z: 0 }); } west(n = 1) { return this.east(-n); }
  offset(o) { const y = this.y + o.y; if (y < this.$d.min || y >= this.$d.max) return undefined; if (!this.$d.loaded(this.x + o.x, this.z + o.z)) return undefined; return new Block(this.$d, this.x + o.x, y, this.z + o.z); }
  center() { return { x: this.x + .5, y: this.y + .5, z: this.z + .5 }; } bottomCenter() { return { x: this.x + .5, y: this.y, z: this.z + .5 }; }
  matches(n) { return this.typeId === n; } hasTag() { return false; } getTags() { return []; } getComponent() { return undefined; } hasComponent() { return false; }
  setType(t) { this.$d.edit(this.x, this.y, this.z, idOf(t)); } setPermutation(p) { this.setType(p.$id); }
}
export class Dimension {
  constructor(id, min, max) {
    this.id = id; this.min = min; this.max = max; this.blocks = new Map(); this.unloaded = null; this.light = 0; this.sky = 0; this.radius = 80;
    this.ground = 64; this.biome = "minecraft:plains"; this.$h = api("Dimension", this);
    this.heightRange = { min, max }; this.localizationKey = id;
  }
  loaded(x, z) {
    if (this.unloaded?.(x, z)) return false;
    const cx = Math.floor(x / 16), cz = Math.floor(z / 16), r = Math.ceil(this.radius / 16); // whole chunks, like the game
    for (const p of $.players.values()) if (p.dim === this && Math.abs(Math.floor(p.loc.x / 16) - cx) <= r && Math.abs(Math.floor(p.loc.z / 16) - cz) <= r) return true;
    return false;
  }
  #chk(v) { chkVec(v, "location"); if (v.y < this.min || v.y >= this.max) throw new E.LocationOutOfWorldBoundariesError(); if (!this.loaded(v.x, v.z)) throw new E.LocationInUnloadedChunkError(); }
  blockId(x, y, z) { return this.blocks.get(bkey(x, y, z)) ?? (y < this.ground ? "minecraft:stone" : "minecraft:air"); }
  solidAt(v) { return solid(this.blockId(Math.floor(v.x), Math.floor(v.y), Math.floor(v.z))); }
  edit(x, y, z, id) { this.blocks.set(bkey(x, y, z), id); vlog("blockEdits", { x, y, z, id }); }
  lightAt(v) { return typeof this.light === "function" ? this.light(v) : this.light; }
  skyAt(v) { return typeof this.sky === "function" ? this.sky(v) : this.sky; }
  getBlock(v) { chkVec(v, "location"); if (v.y < this.min || v.y >= this.max) throw new E.LocationOutOfWorldBoundariesError(); if (!this.loaded(v.x, v.z)) return undefined; return new Block(this, Math.floor(v.x), Math.floor(v.y), Math.floor(v.z)); }
  getLightLevel(v) { this.#chk(v); return this.lightAt(v); } getSkyLightLevel(v) { this.#chk(v); return this.skyAt(v); }
  getBiome(v) { this.#chk(v); const id = this.biome; return { id, getTags: () => ["overworld"], hasTags: (t) => t.every((x) => x === "overworld") }; }
  isChunkLoaded(v) { return this.loaded(v.x, v.z); }
  #scan(v, dir, max, found = solid) { for (let y = Math.min(Math.floor(v.y), this.max - 1); y >= this.min && y < this.max && max-- > 0; y += dir) if (found(this.blockId(Math.floor(v.x), y, Math.floor(v.z)))) return new Block(this, Math.floor(v.x), y, Math.floor(v.z)); }
  #seek(v, dir, o = {}) { this.#chk(v); return this.#scan(v, dir, o.maxDistance ?? 999, (id) => id !== "minecraft:air" && (o.includePassableBlocks || (/water|lava/.test(id) ? !!o.includeLiquidBlocks : solid(id) && !OVERLOOKED.test(id)))); }
  getTopmostBlock(v, minH) { if (!this.loaded(v.x, v.z)) throw new E.LocationInUnloadedChunkError(); return this.#scan({ x: v.x, y: Math.min(minH ?? this.max - 1, this.max - 1), z: v.z }, -1, 999); }
  getBlockBelow(v, o) { return this.#seek(v, -1, o); } getBlockAbove(v, o) { return this.#seek(v, 1, o); }
  /**
   * Walks from cell to cell. Three things measured on the real server are kept: maxDistance is cut down to whole blocks,
   * the top, east and south face report 0 instead of 1, and a ray does not see the block it starts in.
   */
  getBlockFromRay(v, d, o = {}) {
    chkVec(v); chkVec(d, "direction"); const L = Math.hypot(d.x, d.y, d.z); if (!L) throw new E.InvalidArgumentError("zero direction");
    const max = Math.min(Math.floor(o.maxDistance ?? 256), 256); const dir = { x: d.x / L, y: d.y / L, z: d.z / L };
    const cell = { x: Math.floor(v.x), y: Math.floor(v.y), z: Math.floor(v.z) }; const next = {}, step = {};
    for (const k of ["x", "y", "z"]) { step[k] = Math.abs(1 / dir[k]); next[k] = dir[k] > 0 ? (cell[k] + 1 - v[k]) * step[k] : dir[k] < 0 ? (v[k] - cell[k]) * step[k] : Infinity; }
    for (;;) {
      const k = next.x <= next.y && next.x <= next.z ? "x" : next.y <= next.z ? "y" : "z"; const t = next[k]; if (!(t <= max)) return undefined;
      cell[k] += Math.sign(dir[k]); next[k] += step[k];
      if (cell.y < this.min || cell.y >= this.max || !this.loaded(cell.x, cell.z)) return undefined;
      const id = this.blockId(cell.x, cell.y, cell.z), liquid = /water|lava/.test(id);
      if (id === "minecraft:air" || !(solid(id) || (liquid ? o.includeLiquidBlocks : o.includePassableBlocks !== false))) continue;
      const face = { x: dir.x > 0 ? "West" : "East", y: dir.y > 0 ? "Down" : "Up", z: dir.z > 0 ? "North" : "South" }[k];
      const at = (a) => (a === k ? 0 : v[a] + dir[a] * t - cell[a]);
      return { block: new Block(this, cell.x, cell.y, cell.z), face, faceLocation: { x: at("x"), y: at("y"), z: at("z") } };
    }
  }
  /** No solid block touches a body of this size with its feet at `l`. */
  fits(l, w, h) {
    const lo = (c) => Math.floor(c - w / 2 + .01), hi = (c) => Math.floor(c + w / 2 - .01);
    for (let x = lo(l.x); x <= hi(l.x); x++) for (let z = lo(l.z); z <= hi(l.z); z++) for (let y = Math.floor(l.y + .01); y <= Math.floor(l.y + h - .01); y++) if (solid(this.blockId(x, y, z))) return false;
    return true;
  }
  getEntities(o = {}) { $.counts.queries++; return query([...$.entities.values()].filter((e) => e.dim === this && !e.gone), o).map((e) => e.$h); }
  getPlayers(o = {}) { $.counts.queries++; return query([...$.players.values()].filter((e) => e.dim === this && !e.gone), o).map((e) => e.$h); }
  getEntitiesAtBlockLocation(v) { return this.getEntities().filter((e) => Math.floor(e.location.x) === Math.floor(v.x) && Math.floor(e.location.y) === Math.floor(v.y) && Math.floor(e.location.z) === Math.floor(v.z)); }
  getEntitiesFromRay(v, d, o = {}) {
    chkVec(v); chkVec(d, "direction"); const L = Math.hypot(d.x, d.y, d.z); const out = []; const max = o.maxDistance ?? 256;
    for (const e of query([...$.entities.values()].filter((e) => e.dim === this && !e.gone), { ...o, maxDistance: undefined })) {
      let lo = 0, hi = max; const b = e.box();
      for (const a of ["x", "y", "z"]) { const n = d[a] / L; if (Math.abs(n) < 1e-9) { if (v[a] < b.min[a] || v[a] > b.max[a]) { hi = -1; } continue; } const t1 = (b.min[a] - v[a]) / n, t2 = (b.max[a] - v[a]) / n; lo = Math.max(lo, Math.min(t1, t2)); hi = Math.min(hi, Math.max(t1, t2)); }
      if (lo <= hi) out.push({ entity: e.$h, distance: lo });
    }
    const wall = o.ignoreBlockCollision ? Infinity : this.wallDist(v, d, max);
    return out.filter((h) => h.distance <= wall).sort((a, b) => a.distance - b.distance);
  }
  wallDist(v, d, max) { const L = Math.hypot(d.x, d.y, d.z); for (let t = 0; t <= max; t += .1) if (this.solidAt({ x: v.x + d.x / L * t, y: v.y + d.y / L * t, z: v.z + d.z / L * t })) return t; return Infinity; }
  playSound(id, loc, o) { chkStr(id, "soundId"); chkVec(loc); return snd(id, o, null, loc); }
  spawnParticle(id, loc, m) { this.#chk(loc); part(id, loc, m, null); }
  spawnEntity(id, loc, o = {}) {
    chkStr(id, "identifier"); this.#chk(loc); let ev = o.spawnEvent; const m = /^([\w:]+)(?:<([\w:]+)>)?$/.exec(id); if (m?.[2]) ev = m[2];
    const typeId = m[1].includes(":") ? m[1] : `minecraft:${m[1]}`;
    if (!typeId.startsWith("minecraft:") && !pack.entities.has(typeId)) throw new E.InvalidArgumentError(`Unknown entity ${typeId}`);
    for (const k in o) if (!["initialPersistence", "initialRotation", "spawnEvent"].includes(k)) $.unknown.add(`SpawnEntityOptions.${k}`);
    const e = new Ent(typeId, this, loc); if (o.initialRotation !== undefined) { chkNum(o.initialRotation, "initialRotation"); e.rot.y = o.initialRotation; } $.entities.set(e.id, e); $.counts.spawns++; if (ev) e.event(ev);
    fire("entitySpawn", () => ({ entity: e.$h, cause: "Spawned" })); return e.$h;
  }
  spawnItem(it, loc) { const h = this.spawnEntity("minecraft:item", loc); raw(h).item = it; return h; }
  runCommand(c) { vlog("commands", { c, dim: this.id }); return { successCount: 1 }; }
  createExplosion(l, r, o) { vlog("commands", { c: `explosion breaksBlocks=${o?.breaksBlocks}` }); if (o?.breaksBlocks !== false) vlog("blockEdits", { explosion: true, ...l }); return true; }
  setBlockType(l, t) { this.#chk(l); this.edit(Math.floor(l.x), Math.floor(l.y), Math.floor(l.z), idOf(t)); } setBlockPermutation(l, p) { this.setBlockType(l, p.$id); }
  #each(v, o, fn) {
    const a = v.getMin(), b = v.getMax(), f = o.blockFilter ?? {}, n = (b.x - a.x + 1) * (b.y - a.y + 1) * (b.z - a.z + 1);
    if (n > 32768) throw new E.EngineError(`${n} blocks are too many for one call`);
    if (a.y < this.min || b.y >= this.max) throw new E.LocationOutOfWorldBoundariesError();
    for (const k in f) if (!/^(include|exclude)(Types|Tags|Permutations)$/.test(k)) $.unknown.add(`BlockFilter.${k}`);
    for (let x = a.x; x <= b.x; x++) for (let z = a.z; z <= b.z; z++) {
      if (!this.loaded(x, z)) { if (o.ignoreChunkBoundErrors) continue; throw new E.UnloadedChunksError(); }
      for (let y = a.y; y <= b.y; y++) { const id = this.blockId(x, y, z); if (f.includeTypes && !f.includeTypes.includes(id)) continue; if (f.excludeTypes?.includes(id)) continue; if (fn(x, y, z, id) === false) return; }
    }
  }
  fillBlocks(v, b, o = {}) {
    const id = idOf(b); let n = 0; for (const t of [...(o.blockFilter?.includeTypes ?? []), ...(o.blockFilter?.excludeTypes ?? [])]) known(t);
    this.#each(v, o, (x, y, z) => { n++; const k = bkey(x, y, z), plain = y < this.ground ? "minecraft:stone" : "minecraft:air"; if (id === plain) this.blocks.delete(k); else this.blocks.set(k, id); });
    vlog("blockEdits", { fill: true, id, n }); return v;
  }
  containsBlock(v, f, allowUnloaded = false) { let found = false; this.#each(v, { blockFilter: f, ignoreChunkBoundErrors: allowUnloaded }, () => { found = true; return false; }); return found; }
  spawnXp() {}
}
const dims = new Map([["overworld", new Dimension("minecraft:overworld", -64, 320)], ["nether", new Dimension("minecraft:nether", 0, 128)], ["the_end", new Dimension("minecraft:the_end", 0, 256)]]);
export const dimRaw = (id) => dims.get(id);

const part = (id, loc, molang, viewer) => {
  chkStr(id, "effectName"); $.counts.particles++;
  if (!id.startsWith("minecraft:") && !pack.particles.has(id)) $.warnings.push(`particle not in pack: ${id}`);
  const vars = molang ? { ...molang.$v } : {}; for (const s of $.sinks) s({ tick: $.tick, id, loc, vars, viewer });
  vlog("particles", { id, loc: { ...loc }, vars, viewer });
};
$.sinks = [];
const snd = (id, o = {}, viewer, loc) => {
  $.counts.sounds++; if (o?.volume !== undefined) { chkNum(o.volume, "volume"); if (o.volume < 0) throw new E.PropertyOutOfBoundsError("volume"); } if (o?.pitch !== undefined) { chkNum(o.pitch, "pitch"); if (o.pitch < 0.01) throw new E.PropertyOutOfBoundsError("pitch"); }
  if (/^gs\./.test(id) ? !pack.sounds.has(id) : !/^[a-z_]+\.[a-z_.]+$/.test(id)) $.warnings.push(`sound not in pack: ${id}`);
  for (const k in o) if (!["location", "loopCount", "pitch", "volume", "sourceEntity"].includes(k)) $.unknown.add(`sound option ${k}`);
  vlog("sounds", { id, viewer, loc, o });
  const h = { id: `s${$.counts.sounds}`, soundEventId: id, recipient: undefined, playing: true, volume: o?.volume ?? 1, fade(d, v) { chkNum(d, "duration"); chkNum(v, "volume"); h.faded = v; if (!v) h.playing = false; }, stop() { h.playing = false; }, pause() {}, resume() {}, seekTo(t) { chkNum(t, "t"); }, setPitch(v) { chkNum(v, "pitch"); }, setVolume(v) { chkNum(v, "volume"); } };
  $.handles.push({ id, viewer, loops: o?.loopCount ?? 0, h }); return api("SoundInstance", h);
};
const QK = new Set("closest farthest location maxDistance minDistance volume excludeFamilies excludeGameModes excludeNames excludeTags excludeTypes families gameMode maxHorizontalRotation maxLevel maxVerticalRotation minHorizontalRotation minLevel minVerticalRotation name propertyOptions scoreOptions tags type ignoreBlockCollision includeLiquidBlocks includePassableBlocks".split(" "));
function query(list, o) {
  for (const k in o) if (!QK.has(k)) $.unknown.add(`EntityQueryOptions.${k}`);
  if (o.location) chkVec(o.location, "location");
  if ((o.maxDistance !== undefined || o.minDistance !== undefined) && !o.location && !("ignoreBlockCollision" in o) && o.maxDistance !== undefined) throw new E.InvalidArgumentError("distance filter without location");
  const nid = (s) => s.includes(":") ? s : `minecraft:${s}`;
  let r = list.filter((e) => {
    if (o.type && e.typeId !== nid(o.type)) return false;
    if (o.excludeTypes?.some((t) => e.typeId === nid(t))) return false;
    if (o.families && !o.families.every((f) => e.fam.has(f))) return false;
    if (o.excludeFamilies?.some((f) => e.fam.has(f))) return false;
    if (o.tags && !o.tags.every((t) => e.tags.has(t))) return false;
    if (o.excludeTags?.some((t) => e.tags.has(t))) return false;
    if (o.name && e.name !== o.name) return false;
    if (o.gameMode && e.gameMode !== o.gameMode) return false;
    if (o.excludeGameModes?.includes(e.gameMode)) return false;
    if (o.location) { const d = dist(e.loc, o.location); if (o.maxDistance !== undefined && d > o.maxDistance) return false; if (o.minDistance !== undefined && d < o.minDistance) return false; }
    return true;
  });
  if (o.location && (o.closest || o.farthest)) { r.sort((a, b) => dist(a.loc, o.location) - dist(b.loc, o.location)); if (o.farthest) r.reverse(); r = r.slice(0, o.closest ?? o.farthest); }
  return r;
}
export const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);

// ---------------------------------------------------------------- items
export const ItemLockMode = T.enums.ItemLockMode;
export class ItemType { constructor(id) { this.id = id; } }
export class ItemStack {
  constructor(t, amount = 1) {
    if ($.mode === "early") throw new E.EngineError("ItemStack cannot be created in early execution");
    const id = typeof t === "string" ? (t.includes(":") ? t : `minecraft:${t}`) : t.id;
    if (!id.startsWith("minecraft:") && !pack.items.has(id)) throw new E.InvalidArgumentError(`Invalid item identifier '${id}'.`);
    this.$c = pack.items.get(id)?.components ?? {};
    const m = this.$c["minecraft:max_stack_size"]; this.maxAmount = m?.value ?? m ?? 64; if (/sword|pickaxe|bow$|_axe/.test(id)) this.maxAmount = 1;
    if (!Number.isInteger(amount) || amount < 1 || amount > 255) throw new E.ArgumentOutOfBoundsError("amount");
    this.typeId = id; this.type = new ItemType(id); this.amount = Math.min(amount, this.maxAmount); this.keepOnDeath = false; this.lockMode = "none"; this.nameTag = undefined; this.$lore = []; this.$p = new Map();
    this.isStackable = this.maxAmount > 1; this.weight = 1; this.localizationKey = `item.${id}`; this.$h = api("ItemStack", this); return this.$h;
  }
  clone() { return cloneItem(this.$h); }
  setLore(l = []) { l.forEach(chkRaw); this.$lore = [...l]; } getLore() { return this.$lore.map(pack.render); } getRawLore() { return this.$lore; }
  getComponent(n) { return this.hasComponent(n) ? { typeId: n } : undefined; } hasComponent(n) { return (n.includes(":") ? n : `minecraft:${n}`) in this.$c; } getComponents() { return []; } getTags() { return []; } hasTag() { return false; }
  matches(n) { return this.typeId === n; } isStackableWith(o) { return this.isStackable && o.typeId === this.typeId; }
  getDynamicProperty(k) { return this.$p.get(k); } setDynamicProperty(k, v) { if (this.maxAmount > 1) throw new Error("dynamic properties need a non-stackable item"); v === undefined ? this.$p.delete(k) : this.$p.set(k, v); }
  getDynamicPropertyIds() { return [...this.$p.keys()]; }
}
const RAW = Symbol("raw");
for (const C of [ItemStack, Block, Dimension]) Object.defineProperty(C.prototype, RAW, { get() { return this; } });
export const raw = (h) => h?.[RAW];
const cloneItem = (h) => { const s = raw(h), c = raw(new ItemStack(s.typeId, s.amount)); c.amount = s.amount; c.keepOnDeath = s.keepOnDeath; c.lockMode = s.lockMode; c.nameTag = s.nameTag; c.$lore = [...s.$lore]; c.$p = new Map(s.$p); return c.$h; };
export class Container {
  constructor(size, owner) { this.size = size; this.slots = Array(size).fill(undefined); this.owner = owner; this.$h = api("Container", this); this.weight = 0; }
  get isValid() { return !this.owner.gone; }
  #v(i) { if (!this.isValid) throw new E.InvalidContainerError(); if (i !== undefined && (!Number.isInteger(i) || i < 0 || i >= this.size)) throw new E.ArgumentOutOfBoundsError(`slot ${i}`); }
  get emptySlotsCount() { this.#v(); return this.slots.filter((s) => !s).length; }
  getItem(i) { this.#v(i); const s = this.slots[i]; return s && cloneItem(s); }
  setItem(i, it) { this.#v(i); if (it !== undefined && !(it instanceof ItemStack)) throw new TypeError("setItem needs an ItemStack"); this.slots[i] = it && cloneItem(it); }
  addItem(it) {
    this.#v(); let left = it.amount;
    for (const s of this.slots) if (s && left > 0 && s.isStackableWith(it)) { const n = Math.min(left, s.maxAmount - s.amount); s.amount += n; left -= n; }
    for (let i = 0; i < this.size && left > 0; i++) if (!this.slots[i]) { const c = cloneItem(it); c.amount = Math.min(left, it.maxAmount); left -= c.amount; this.slots[i] = c; }
    if (left > 0) { const c = cloneItem(it); c.amount = left; return c; }
  }
  firstEmptySlot() { this.#v(); const i = this.slots.findIndex((s) => !s); return i < 0 ? undefined : i; } firstItem() { const i = this.slots.findIndex(Boolean); return i < 0 ? undefined : i; }
  find(it) { this.#v(); const i = this.slots.findIndex((s) => s && s.typeId === it.typeId && s.lockMode === it.lockMode && s.keepOnDeath === it.keepOnDeath && s.nameTag === it.nameTag); return i < 0 ? undefined : i; } contains(it) { return this.find(it) !== undefined; }
  clearAll() { this.slots.fill(undefined); }
  swapItems(a, b, o) { const x = raw(o) ?? o; const t = this.slots[a]; this.slots[a] = x.slots[b]; x.slots[b] = t; } moveItem(a, b, o) { const x = raw(o) ?? o; x.slots[b] = this.slots[a]; this.slots[a] = undefined; }
  getSlot(i) { this.#v(i); const c = this; const s = { get isValid() { return c.isValid; }, hasItem: () => !!c.slots[i], getItem: () => c.getItem(i), setItem: (it) => c.setItem(i, it) }; const need = () => { if (!c.slots[i]) throw new E.InvalidContainerSlotError("empty slot"); return c.slots[i]; };
    for (const k of ["typeId", "amount", "keepOnDeath", "lockMode", "nameTag", "maxAmount", "isStackable", "type"]) Object.defineProperty(s, k, { enumerable: true, get: () => need()[k], set: (v) => { need()[k] = v; } });
    for (const k of ["getDynamicProperty", "setDynamicProperty", "getLore", "setLore"]) s[k] = (...a) => need()[k](...a); return api("ContainerSlot", s); }
}
Object.defineProperty(Container.prototype, RAW, { get() { return this; } });

// ---------------------------------------------------------------- entities
let nextId = 1;
const VAN = { "minecraft:zombie": [20, ["zombie", "undead", "monster", "mob"]], "minecraft:husk": [20, ["monster", "mob"]], "minecraft:cow": [10, ["cow", "mob"]], "minecraft:villager_v2": [20, ["villager", "mob"]], "minecraft:iron_golem": [100, ["irongolem", "mob"]], "minecraft:wolf": [40, ["wolf", "mob"]], "minecraft:player": [20, ["player"]], "minecraft:armor_stand": [6, ["armor_stand", "inanimate", "mob"]],
  // [health, families, width, height]
  "minecraft:creeper": [20, ["creeper", "monster", "mob"], .6, 1.8], "minecraft:skeleton": [20, ["skeleton", "monster", "mob"], .6, 1.9], "minecraft:ravager": [100, ["ravager", "monster", "mob"], 1.95, 2.2], "minecraft:silverfish": [8, ["monster", "mob"], .4, .3], "minecraft:blaze": [20, ["blaze", "monster", "mob"], .5, 1.8] };
/** Gravity of the vanilla projectiles; the add-on's own come from the pack. */
const SHOTS = { "minecraft:arrow": .05, "minecraft:thrown_trident": .1, "minecraft:snowball": .03, "minecraft:splash_potion": .05, "minecraft:shulker_bullet": .05, "minecraft:small_fireball": 0, "minecraft:fireball": 0, "minecraft:wither_skull": 0 };
const PROJ = /arrow|snowball|fireball|trident|egg|potion|wither_skull|shulker_bullet|llama_spit|dragon_fireball|breeze_wind/;
const INERT = /minecraft:(item|xp_orb|lightning_bolt|painting|falling_block|tnt|boat|minecart)/;
export class Entity {
  static [Symbol.hasInstance](x) { return this === Entity ? !!raw(x)?.isEnt : this === Player ? raw(x)?.typeId === "minecraft:player" : Function.prototype[Symbol.hasInstance].call(this, x); }
}
export class Player extends Entity {}

class Ent {
  constructor(typeId, dim, loc, id) {
    this.isEnt = true; this.typeId = typeId; this.id = id ?? String(-4294967296 + nextId++); this.dim = dim; this.loc = { ...loc }; this.vel = { x: 0, y: 0, z: 0 }; this.rot = { x: 0, y: 0 };
    this.speed = undefined; this.tags = new Set(); this.dyn = new Map(); this.props = new Map(); this.effects = new Map(); this.gone = false; this.dead = false; this.born = $.tick; this.immuneUntil = -1; this.lastDmg = 0; this.nameTag = ""; this.name = ""; this.gameMode = "Survival"; this.groups = [];
    this.isSneaking = false; this.nameplateDepthTested = false; this.nameplateRenderDistance = 64; this.sprint = false; this.fly = false; this.jump = false; this.events = [];
    this.def = pack.entities.get(typeId); const own = this.def?.components["minecraft:projectile"]; this.isProj = !!own || PROJ.test(typeId); this.gravity = own?.gravity ?? SHOTS[typeId] ?? .05; this.fire = 0;
    for (const [k, p] of Object.entries(this.def?.description?.properties ?? {})) this.props.set(k, typeof p.default === "string" ? (p.type === "enum" ? p.default : 0) : p.default ?? (p.type === "bool" ? false : p.type === "enum" ? p.values[0] : p.range?.[0] ?? 0));
    const c = this.comps(); const v = VAN[typeId] ?? [10, ["mob"], .6, 1.8];
    const hc = c["minecraft:health"]; const mh = this.isProj || INERT.test(typeId) ? null : this.def ? (hc?.max ?? (typeof hc?.value === "number" ? hc.value : 20)) : v[0];
    this.maxHp = mh; this.hp = this.def ? (typeof hc?.value === "number" ? hc.value : mh) : mh;
    const col = c["minecraft:collision_box"]; this.w = col?.width ?? (this.isProj ? .25 : v[2] ?? .6); this.hgt = col?.height ?? (this.isProj ? .25 : v[3] ?? 1.8);
    this.$h = api(typeId === "minecraft:player" ? "Player" : "Entity", this, () => !this.gone); this[RAW] = this; this.compCache = new Map();
  }
  comps() { const o = { ...this.def?.components }; for (const g of this.groups) Object.assign(o, this.def.component_groups?.[g]); return o; }
  get fam() { const f = this.comps()["minecraft:type_family"]?.family; return new Set(f ?? VAN[this.typeId]?.[1] ?? [this.isProj ? "projectile" : "mob"]); }
  box() { return { min: { x: this.loc.x - this.w / 2, y: this.loc.y, z: this.loc.z - this.w / 2 }, max: { x: this.loc.x + this.w / 2, y: this.loc.y + this.hgt, z: this.loc.z + this.w / 2 } }; }
  // --- API
  get isValid() { return !this.gone; } get dimension() { return this.dim.$h; } get location() { return { ...this.loc }; }
  get isOnGround() { return this.dim.solidAt({ x: this.loc.x, y: this.loc.y - .05, z: this.loc.z }); } get isFalling() { return this.vel.y < -.1; } get isInWater() { return /water/.test(this.dim.blockId(Math.floor(this.loc.x), Math.floor(this.loc.y), Math.floor(this.loc.z))); }
  get isSprinting() { return this.sprint; } get isSwimming() { return false; } get isClimbing() { return false; } get isSleeping() { return false; } get localizationKey() { return `entity.${this.typeId}.name`; }
  getHeadLocation() { return { x: this.loc.x, y: this.loc.y + (this.typeId === "minecraft:player" ? 1.62 : this.hgt * .85), z: this.loc.z }; }
  getVelocity() { return { ...this.vel }; } getRotation() { return { ...this.rot }; } setRotation(r) { this.rot = { ...r }; }
  getViewDirection() { const p = this.rot.x * Math.PI / 180, y = this.rot.y * Math.PI / 180; return { x: -Math.sin(y) * Math.cos(p), y: -Math.sin(p), z: Math.cos(y) * Math.cos(p) }; }
  getAABB() { return { center: { x: this.loc.x, y: this.loc.y + this.hgt / 2, z: this.loc.z }, extent: { x: this.w / 2, y: this.hgt / 2, z: this.w / 2 } }; }
  getBlockFromViewDirection(o) { return this.dim.getBlockFromRay(this.getHeadLocation(), this.getViewDirection(), o); }
  getEntitiesFromViewDirection(o) { return this.dim.getEntitiesFromRay(this.getHeadLocation(), this.getViewDirection(), o).filter((h) => h.entity !== this.$h); }
  getBlockStandingOn() { const l = this.loc; return this.isOnGround ? new Block(this.dim, Math.floor(l.x), Math.floor(l.y - .05), Math.floor(l.z)) : undefined; } getAllBlocksStandingOn() { return [this.getBlockStandingOn()].filter(Boolean); }
  getTags() { return [...this.tags]; } hasTag(t) { return this.tags.has(t); } addTag(t) { chkStr(t, "tag"); const h = this.tags.has(t); this.tags.add(t); return !h; } removeTag(t) { return this.tags.delete(t); }
  getDynamicProperty(k) { return this.dyn.get(k); } getDynamicPropertyIds() { return [...this.dyn.keys()]; }
  setDynamicProperty(k, v) { setDyn(this.dyn, k, v); } setDynamicProperties(o) { for (const k in o) setDyn(this.dyn, k, o[k]); } clearDynamicProperties() { this.dyn.clear(); } getDynamicPropertyTotalByteCount() { return [...this.dyn].reduce((n, [k, v]) => n + k.length + String(v).length, 0); }
  getProperty(k) { return this.props.get(k); }
  setProperty(k, v) { const d = this.def?.description?.properties?.[k]; if (!d) throw new E.InvalidArgumentError(`Unknown property ${k}`); const ty = { bool: "boolean", int: "number", float: "number", enum: "string" }[d.type]; if (typeof v !== ty) throw new E.InvalidArgumentError(`${k} wants ${ty}, got ${typeof v}`); if (d.range && (v < d.range[0] || v > d.range[1])) throw new E.ArgumentOutOfBoundsError(`${k}=${v} outside ${d.range}`); if (d.values && !d.values.includes(v)) throw new E.InvalidArgumentError(`${k}=${v}`); if (d.type === "int" && !Number.isInteger(v)) throw new E.InvalidArgumentError(`${k}=${v} is not whole`); this.next ??= new Map(); this.next.set(k, v); this.wrote = (this.wrote ?? 0) + 1; }
  resetProperty(k) { return this.props.get(k); }
  event(n, depth = 0) {
    const ev = this.def?.events?.[n]; if (this.def && !ev) throw new E.InvalidArgumentError(`Entity ${this.typeId} has no event ${n}`); this.events.push(n);
    const run = (s) => { if (!s) return; const as = (x) => Array.isArray(x) ? x : x ? [x] : [];
      for (const g of as(s.remove?.component_groups)) this.groups = this.groups.filter((x) => x !== g);
      for (const g of as(s.add?.component_groups)) if (!this.groups.includes(g)) this.groups.push(g);
      for (const [k, v] of Object.entries(s.set_property ?? {})) if (typeof v !== "string") this.props.set(k, v);
      for (const x of s.sequence ?? []) run(x); if (s.randomize) run(s.randomize[0]); if (s.trigger && depth < 5) this.event(s.trigger.event ?? s.trigger, depth + 1); };
    run(ev);
  }
  triggerEvent(n) { chkStr(n, "event"); this.event(n); }
  getComponent(n) {
    const id = n.includes(":") ? n : `minecraft:${n}`; if (id === "minecraft:riding") return this.mount ? api("EntityRidingComponent", { typeId: id, entity: this.$h, isValid: true, entityRidingOn: this.mount.$h }) : undefined; if (this.compCache.has(id)) return this.compCache.get(id);
    const self = this; const mk = (cls, o) => { const h = api(cls, Object.assign(o, { typeId: id, entity: self.$h }), () => !self.gone); return h; }; let c;
    if (id === "minecraft:health" && this.maxHp !== null) c = mk("EntityHealthComponent", { get isValid() { return !self.gone; }, get currentValue() { return self.hp; }, defaultValue: this.maxHp, effectiveMax: this.maxHp, effectiveMin: 0, setCurrentValue(v) { chkNum(v, "health"); self.hp = Math.max(0, Math.min(v, self.maxHp)); if (self.hp <= 0) die(self, { cause: "none" }); return true; }, resetToMaxValue() { self.hp = self.maxHp; }, resetToDefaultValue() { self.hp = self.maxHp; }, resetToMinValue() { this.setCurrentValue(0); } });
    else if (id === "minecraft:inventory" && this.inv) c = mk("EntityInventoryComponent", { container: this.inv.$h, inventorySize: 36, isValid: true, containerType: "inventory" });
    else if (id === "minecraft:equippable" && this.inv) c = mk("EntityEquippableComponent", { isValid: true, totalArmor: 0, totalToughness: 0, getEquipment: (s) => s === "Mainhand" ? self.inv.getItem(self.selectedSlotIndex) : self.equip?.[s], setEquipment: (s, i) => { if (s === "Mainhand") self.inv.setItem(self.selectedSlotIndex, i); else (self.equip ??= {})[s] = i; return true; } });
    else if (id === "minecraft:projectile" && this.isProj) c = mk("EntityProjectileComponent", { isValid: true, get owner() { return self.owner?.$h; }, set owner(h) { self.owner = raw(h); }, get gravity() { return self.gravity; }, set gravity(v) { chkNum(v, "gravity"); self.gravity = v; }, shoot(v) { chkVec(v, "velocity"); self.vel = { ...v }; } });
    else if (id === "minecraft:item" && this.item) c = mk("EntityItemComponent", { itemStack: this.item, isValid: true });
    else if (id === "minecraft:type_family") c = mk("EntityTypeFamilyComponent", { isValid: true, hasTypeFamily: (f) => self.fam.has(f), getTypeFamilies: () => [...self.fam] });
    else if (id === "minecraft:movement" && (!this.def || this.comps()[id])) { const base = this.comps()[id]?.value ?? .1; this.speed ??= base; c = mk("EntityMovementComponent", { get isValid() { return !self.gone; }, get currentValue() { return self.speed; }, defaultValue: base, effectiveMax: 3e38, effectiveMin: 0, setCurrentValue(v) { chkNum(v, "movement"); self.speed = v; return true; }, resetToDefaultValue() { self.speed = base; }, resetToMaxValue() {}, resetToMinValue() { self.speed = 0; } }); }
    else if (id === "minecraft:tameable" && this.typeId === "minecraft:wolf") c = mk("EntityTameableComponent", { isValid: true, isTamed: !!this.owner, tamedToPlayer: this.owner?.$h, tamedToPlayerId: this.owner?.id });
    if (c) this.compCache.set(id, c); return c;
  }
  hasComponent(n) { return !!this.getComponent(n) || (n.includes(":") ? n : `minecraft:${n}`) in this.comps(); } getComponents() { return []; }
  addEffect(t, d, o) { if (!EFFECTS.has(String(t).replace("minecraft:", ""))) throw new E.InvalidArgumentError(`effect ${t}`); if (this.dead) throw new E.EngineError("effect on a dead body"); chkNum(d, "duration"); if (!Number.isInteger(d)) throw new E.InvalidArgumentError(`duration ${d}`); if (d < 1 || d > 2e7) throw new E.ArgumentOutOfBoundsError("duration"); this.effects.set(t, { typeId: t, duration: d, amplifier: o?.amplifier ?? 0 }); return this.effects.get(t); } getEffect(t) { return this.effects.get(t); } getEffects() { return [...this.effects.values()]; } removeEffect(t) { return this.effects.delete(t); }
  setOnFire(seconds) { chkNum(seconds, "seconds"); this.fire = seconds; return true; } extinguishFire() { return true; } lookAt() {} playAnimation(n, o = {}) { chkStr(n, "animation"); if (/\.gs\./.test(n) && !pack.animations.has(n)) $.warnings.push(`animation not in pack: ${n}`); for (const k in o) if (!["blendOutTime", "controller", "nextState", "players", "stopExpression"].includes(k)) $.unknown.add(`PlayAnimationOptions.${k}`); vlog("anims", { id: this.id, type: this.typeId, n }); }
  matches(o) { return query([this], o).length === 1; }
  applyImpulse(v) { chkVec(v); for (const a of ["x", "y", "z"]) this.vel[a] += v[a]; vlog("impulses", { id: this.id, kind: "impulse", v }); }
  applyKnockback(h, v) { if (typeof h !== "object" || typeof h.x !== "number" || typeof h.z !== "number") throw new TypeError("applyKnockback wants (VectorXZ, number)"); chkNum(h.x, "x"); chkNum(h.z, "z"); chkNum(v, "vertical"); if (this.isProj || INERT.test(this.typeId)) throw new E.UnsupportedFunctionalityError("knockback on a non-mob"); this.vel = { x: h.x, y: v, z: h.z }; vlog("impulses", { id: this.id, kind: "knockback", v: { x: h.x, y: v, z: h.z } }); }
  clearVelocity() { this.vel = { x: 0, y: 0, z: 0 }; }
  teleport(l, o = {}) { chkVec(l); if (this.isPlayer && o.keepVelocity) throw new E.UnsupportedFunctionalityError("keepVelocity is not supported for player teleportation"); const d = o.dimension ? raw(o.dimension) : this.dim; if (l.y < d.min - 64 || l.y > d.max + 512) throw new Error("teleport out of world"); vlog("teleports", { id: this.id, from: { ...this.loc }, to: { ...l } }); moveTo(this, d, l); if (o.rotation) this.rot = { ...o.rotation }; if (o.facingLocation) { chkVec(o.facingLocation, "facingLocation"); const h = this.getHeadLocation(), f = o.facingLocation; this.rot = { x: -Math.atan2(f.y - h.y, Math.hypot(f.x - h.x, f.z - h.z)) * 180 / Math.PI, y: -Math.atan2(f.x - h.x, f.z - h.z) * 180 / Math.PI }; } if (!o.keepVelocity) this.vel = { x: 0, y: 0, z: 0 }; }
  /** Measured: a mob is refused when it does not fit, a player never is, and players cannot keep their velocity. */
  tryTeleport(l, o = {}) {
    chkVec(l); const d = o.dimension ? raw(o.dimension) : this.dim; if (!d.loaded(l.x, l.z) && d === this.dim) return false;
    if (!this.isPlayer && o.checkForBlocks && !d.fits(l, this.w, this.hgt)) return false;
    this.teleport(l, o); return true;
  }
  applyDamage(n, o) { chkNum(n, "amount"); if (o && !o.damagingProjectile && !Object.values(EntityDamageCause).includes(o.cause)) throw new TypeError(`bad cause ${o.cause}`); return hurt(this, n, { cause: o?.cause ?? (o?.damagingProjectile ? "projectile" : "none"), damagingEntity: o?.damagingEntity, damagingProjectile: o?.damagingProjectile }); }
  kill() { if (this.dead) return true; die(this, { cause: "selfDestruct" }); return true; }
  remove() { if (this.typeId === "minecraft:player") throw new E.UnsupportedFunctionalityError("cannot remove players"); gone(this); }
  runCommand(c) { vlog("commands", { c, by: this.id }); return { successCount: 1 }; } addItem(i) { return this.inv.addItem(i); }
}

const setDyn = (m, k, v) => {
  chkStr(k, "identifier"); if (v === undefined || v === null) { m.delete(k); return; }
  if (!["string", "number", "boolean", "object"].includes(typeof v)) throw new TypeError("bad dynamic property"); if (typeof v === "string" && Buffer.byteLength(v) > 32767) throw new E.ArgumentOutOfBoundsError("dynamic property string too long"); m.set(k, v);
};
function moveTo(e, d, l) {
  const from = e.dim, fl = { ...e.loc }; e.dim = d; e.loc = { x: l.x, y: l.y, z: l.z };
  if (from !== d && e.isPlayer) fire("playerDimensionChange", () => ({ player: e.$h, fromDimension: from.$h, toDimension: d.$h, fromLocation: fl, toLocation: { ...l } }));
}
/** The single damage path: applyDamage and vanilla attacks both come through here. */
export function hurt(e, amount, src) {
  if (e.gone || e.dead || e.maxHp === null || amount <= 0) return false;
  if (e.isPlayer && (e.gameMode === "Creative" || e.gameMode === "Spectator") && !["void", "selfDestruct"].includes(src.cause)) return false;
  if (e.isPlayer && $.difficulty === "Peaceful" && raw(src.damagingEntity)?.fam?.has("monster")) return false;
  const immune = $.tick < e.immuneUntil && !["void", "selfDestruct", "override", "starve"].includes(src.cause);
  if (immune && amount <= e.lastDmg && !$.ASSUMPTIONS.hurtBeforeInImmunity) return false;
  const ev = api("EntityHurtBeforeEvent", { cancel: false, damage: amount, damageSource: src, hurtEntity: e.$h });
  emitBefore("entityHurt", ev);
  if (ev.cancel) { $.damage.push({ tick: $.tick, id: e.id, src: src.cause, asked: amount, dealt: 0, cancelled: true }); return false; }
  let d = ev.damage; if (!Number.isFinite(d)) throw new Error("NaN damage");
  if (immune) { if (d <= e.lastDmg) return false; const full = d; d -= e.lastDmg; e.lastDmg = full; } else { e.immuneUntil = $.tick + $.ASSUMPTIONS.immunityTicks; e.lastDmg = d; }
  if (d <= 0) return false;
  const before = e.hp; e.hp = Math.max(0, e.hp - d);
  $.damage.push({ tick: $.tick, id: e.id, src: src.cause, by: src.damagingEntity?.id, asked: amount, dealt: d, full: ev.damage });
  fire("entityHurt", () => ({ hurtEntity: e.$h, damage: d, damageSource: src })); fire("entityHealthChanged", () => ({ entity: e.$h, oldValue: before, newValue: e.hp }));
  if (e.hp <= 0) die(e, src);
  return true;
}
function die(e, src) {
  if (e.dead || e.gone) return; e.dead = true; e.hp = 0; e.deadAt = $.tick;
  fire("entityDie", () => ({ deadEntity: e.$h, damageSource: src }));
  if (e.isPlayer) for (let i = 0; i < e.inv.size; i++) { const s = e.inv.slots[i]; if (s && !s.keepOnDeath) e.inv.slots[i] = undefined; }
}
export function gone(e) { if (e.gone) return; emitBefore("entityRemove", { removedEntity: e.$h }); const { id, typeId } = e; e.gone = true; $.entities.delete(id); fire("entityRemove", () => ({ removedEntityId: id, typeId })); }

class Ply extends Ent {
  constructor(name, dim, loc, id) {
    super("minecraft:player", dim, loc, id); this.isPlayer = true; this.name = name; this.nameTag = name; this.selectedSlotIndex = 0; this.inv = new Container(36, this); this.cool = new Map(); this.buttons = {}; this.move = { x: 0, y: 0 }; const self = this;
    this.commandPermissionLevel = 0; this.level = 0; this.forms = []; this.formResponder = null;
    this.onScreenDisplay = api("ScreenDisplay", {
      isValid: true, setActionBar(t) { chkRaw(t); $.counts.actionbars++; self.bar = pack.render(t); self.barAt = $.tick; vlog("actionbars", { p: self.name, text: self.bar, raw: t }); },
      setTitle(t, o) { chkRaw(t); if (o?.subtitle) chkRaw(o.subtitle); vlog("titles", { p: self.name, text: pack.render(t), sub: pack.render(o?.subtitle) }); }, updateSubtitle(t) { chkRaw(t); }, setHudVisibility() {}, getHiddenHudElements: () => [], isForcedHidden: () => false, hideAllExcept(l) { self.hudHidden = l ?? []; }, resetHudElementsVisibility() { self.hudHidden = undefined; },
    }, () => !this.gone);
    this.camera = api("Camera", { isValid: true, addShake(o) { vlog("shakes", { p: self.name, o }); }, stopShaking() {}, fade(o) { const f = o?.fadeTime; if (f) { const s = f.fadeInTime + f.holdTime + f.fadeOutTime; if (!(f.fadeInTime >= 0 && f.holdTime >= 0 && f.fadeOutTime >= 0) || s > 10) throw new E.ArgumentOutOfBoundsError("fadeTime"); } vlog("fades", { p: self.name, fade: o }); }, clear() { self.cam = undefined; }, setFov(o) { self.fov = o?.fov; if (o?.fov !== undefined && (o.fov < 30 || o.fov > 110)) throw new E.ArgumentOutOfBoundsError(`fov ${o.fov}`); },
      setCamera(preset, o) { chkStr(preset, "preset"); if (o?.location) chkVec(o.location, "camera"); if (o?.facingLocation) chkVec(o.facingLocation, "camera target"); for (const k in o) if (!["location", "facingLocation", "facingEntity", "rotation", "easeOptions"].includes(k)) $.unknown.add(`camera option ${k}`); self.cam = { preset, ...o, tick: $.tick }; self.cams ??= []; self.cams.push(self.cam); } }, () => !this.gone);
    this.inputInfo = api("InputInfo", { lastInputModeUsed: "Touch", touchOnlyAffectsHotbar: true, getButtonState: (b) => self.buttons[b] ?? "Released", getMovementVector: () => ({ ...self.move }) }, () => !this.gone);
    this.clientSystemInfo = { locale: "en_US", platformType: "Mobile", memoryTier: 2, maxRenderDistance: 16 }; this.graphicsMode = "Simple"; this.perms = new Map(); this.inputPermissions = api("PlayerInputPermissions", { setPermissionCategory(c, on) { chkNum(c, "category"); self.perms.set(c, on); }, isPermissionCategoryEnabled: (c) => self.perms.get(c) ?? true }, () => !this.gone); this.playerPermissionLevel = 1;
    this.fogStack = []; this.fogSettings = api("FogSettings", { push(id, tag) { chkStr(id, "fogId"); if (!id.startsWith("minecraft:") && !pack.fogs.has(id)) throw new Error(`fog not in pack: ${id}`); self.fogStack.push({ id, tag }); return self.fogStack.length; }, remove(tag) { const n = self.fogStack.length; self.fogStack = self.fogStack.filter((f) => f.tag !== tag); return n !== self.fogStack.length; }, pop() { return self.fogStack.pop()?.id; }, getStack: () => self.fogStack.map((f) => f.id), getTags: () => self.fogStack.map((f) => f.tag), setStack() {} }, () => !this.gone);
  }
  get isJumping() { return this.jump; } get isFlying() { return this.fly; } get isGliding() { return false; } get isEmoting() { return false; }
  getGameMode() { return this.gameMode; } setGameMode(g) { this.gameMode = g; }
  sendMessage(m) { chkRaw(m); vlog("messages", { p: this.name, text: pack.render(m) }); }
  playSound(id, o) { chkStr(id, "soundId"); if (o?.location) chkVec(o.location); return snd(id, o, this.name, o?.location ?? this.loc); }
  spawnParticle(id, l, m) { chkVec(l); if (l.y < this.dim.min || l.y >= this.dim.max) throw new E.LocationOutOfWorldBoundariesError(); if (!this.dim.loaded(l.x, l.z)) throw new E.LocationInUnloadedChunkError(); if (m !== undefined && !(m instanceof MolangVariableMap)) throw new TypeError("molangVariables must be a MolangVariableMap"); part(id, l, m, this.name); }
  startItemCooldown(c, t) { chkStr(c, "category"); chkNum(t, "ticks"); if (t < 0 || t > 32767) throw new E.ArgumentOutOfBoundsError("tickDuration"); this.cool.set(c, $.tick + t); } getItemCooldown(c) { return Math.max(0, (this.cool.get(c) ?? 0) - $.tick); }
  getSpawnPoint() { return undefined; } getTotalXp() { return 0; } addExperience() { return 0; } addLevels() { return 0; } playMusic() {} queueMusic() {} stopMusic() {}
  setPropertyOverrideForEntity() {} removePropertyOverrideForEntity() {} getControlScheme() { return "PlayerRelativeStrafe"; }
}

export class MolangVariableMap {
  constructor() { this.$v = {}; }
  setFloat(k, v) { chkStr(k, "name"); chkNum(v, k); if (!/^variable\./.test(k)) $.warnings.push(`molang variable without "variable." prefix: ${k}`); this.$v[k] = v; }
  setVector3(k, v) { chkVec(v, k); if (!/^variable\./.test(k)) $.warnings.push(`molang variable without prefix: ${k}`); this.$v[k] = v; for (const a of "xyz") this.$v[`${k}.${a}`] = v[a]; }
  setColorRGB(k, c) { for (const a of ["red", "green", "blue"]) { chkNum(c[a], k); if (c[a] < 0 || c[a] > 1) throw new E.ArgumentOutOfBoundsError(`${k}.${a}=${c[a]}`); } this.$v[k] = c; this.$v[`${k}.r`] = c.red; this.$v[`${k}.g`] = c.green; this.$v[`${k}.b`] = c.blue; }
  setColorRGBA(k, c) { this.setColorRGB(k, c); chkNum(c.alpha, k); this.$v[`${k}.a`] = c.alpha; }
  setSpeedAndDirection(k, s, d) { chkNum(s, k); chkVec(d, k); this.$v[`${k}.speed`] = s; for (const a of "xyz") this.$v[`${k}.direction_${a}`] = d[a]; }
}

// ---------------------------------------------------------------- events
const subs = { before: new Map(), after: new Map(), sbefore: new Map(), safter: new Map() };
export const subscriberCount = (kind, name) => subs[kind].get(name)?.length ?? 0;
const report = (where, err) => $.errors.push({ tick: $.tick, where, err, text: `${where}: ${err?.stack ?? err}` });
function call(cb, arg, where, mode) {
  const m = $.mode, ie = $.inEvent; $.mode = mode; $.inEvent = true; const t0 = performance.now();
  try { const r = cb(arg); if (r?.catch) r.catch((e) => report(`${where} (async)`, e)); } catch (e) { report(where, e); } finally { $.mode = m; $.inEvent = ie; $.spent += performance.now() - t0; }
}
$.spent = 0;
function signals(cls, kind) {
  const o = {};
  for (const [name] of tableOf(cls)) {
    subs[kind].set(name, []);
    o[name] = api(`${name[0].toUpperCase()}${name.slice(1)}${kind.endsWith("before") ? "Before" : "After"}EventSignal`, {
      subscribe(cb, opt) { if (typeof cb !== "function") throw new TypeError("callback"); subs[kind].get(name).push({ cb, opt }); return cb; },
      unsubscribe(cb) { const l = subs[kind].get(name), i = l.findIndex((s) => s.cb === cb); if (i >= 0) l.splice(i, 1); },
    });
  }
  return api(cls, o);
}
const passes = (o, ev) => {
  if (!o) return true;
  const ent = ev.hurtEntity ?? ev.deadEntity ?? ev.damagingEntity ?? ev.entity, tid = (h) => raw(h)?.typeId;
  if (o.entityTypes && !o.entityTypes.includes(tid(ent))) return false; if (o.eventTypes && !o.eventTypes.includes(ev.eventId)) return false; if (o.entities && !o.entities.includes(ent)) return false;
  if (o.buttons && !o.buttons.includes(ev.button)) return false; if (o.state && ev.newButtonState !== o.state) return false;
  if (o.entityFilter && !query([raw(ent)], o.entityFilter).length) return false;
  if (o.allowedDamageCauses && !o.allowedDamageCauses.includes(ev.damageSource?.cause)) return false;
  return true;
};
export function emitBefore(name, ev) { for (const s of [...subs.before.get(name)]) if (passes(s.opt, ev)) call(s.cb, ev, `before.${name}`, "restricted"); }
export function fire(name, mk) { if (!subs.after.has(name)) throw new Error(`no event ${name}`); queue.push([name, mk]); }
export function flush() {
  for (let guard = 0; queue.length && guard < 1e4; guard++) { const [n, mk] = queue.shift(); const ls = subs.after.get(n); if (ls.length) { const ev = mk(); for (const s of [...ls]) if (passes(s.opt, ev)) call(s.cb, ev, `after.${n}`, "normal"); } }
}
/** An arm swing, with or without a contact. */
export function swing(p, source = "Attack") { const held = p.inv.getItem(p.selectedSlotIndex); fire("playerSwingStart", () => ({ player: p.$h, swingSource: source, heldItemStack: held })); }
export function hitContact(attacker, target, dmg) {
  const src = { cause: "entityAttack", damagingEntity: attacker.$h }; if (attacker.isPlayer) swing(attacker);
  const hit = () => fire("entityHitEntity", () => ({ damagingEntity: attacker.$h, hitEntity: target.$h }));
  if ($.ASSUMPTIONS.hitEventFirst) hit(); const r = hurt(target, dmg, src); if (!$.ASSUMPTIONS.hitEventFirst) hit(); return r;
}

// ---------------------------------------------------------------- scheduler
const timers = new Map(); const jobs = new Map(); const waits = []; let tid = 1;
const add = (cb, at, every) => { if (typeof cb !== "function") throw new TypeError("callback"); timers.set(tid, { cb, at, every }); return tid++; };
export const timerCount = () => ({ once: [...timers.values()].filter((t) => !t.every).length, intervals: [...timers.values()].filter((t) => t.every).length, jobs: jobs.size });
const sys = {
  get currentTick() { return $.tick; }, isEditorWorld: false, serverSystemInfo: { memoryTier: 2 },
  run: (cb) => add(cb, $.inEvent ? $.tick : $.tick + 1), runTimeout: (cb, d = 1) => add(cb, $.tick + Math.max(1, Math.floor(d))), runInterval: (cb, d = 1) => add(cb, $.tick + Math.max(1, Math.floor(d)), Math.max(1, Math.floor(d))),
  clearRun: (id) => { timers.delete(id); }, runJob: (g) => { jobs.set(tid, g); return tid++; }, clearJob: (id) => { jobs.delete(id); }, waitTicks: (n) => new Promise((r) => waits.push([$.tick + Math.max(1, n), r])), sendScriptEvent() {},
};
sys.beforeEvents = signals("SystemBeforeEvents", "sbefore"); sys.afterEvents = signals("SystemAfterEvents", "safter");
export const system = api("System", sys);
/** For the form mock: a person needs at least a tick to answer. */
export const pause = (n) => sys.waitTicks(n);
export function runTimers() {
  // Same-tick `run` calls made by event handlers are picked up too, but run() inside a timer waits a tick.
  for (const [id, t] of [...timers]) if (t.at <= $.tick && timers.has(id)) {
    if (t.every) t.at = $.tick + t.every; else timers.delete(id);
    const m = $.mode; $.mode = "normal"; const t0 = performance.now();
    try { const r = t.cb(); if (r?.catch) r.catch((e) => report("timer (async)", e)); } catch (e) { report(t.every ? "interval" : "timer", e); } finally { $.mode = m; $.spent += performance.now() - t0; }
  }
  for (const [id, g] of [...jobs]) { const t0 = performance.now(); try { for (let i = 0; i < 20; i++) if (g.next().done) { jobs.delete(id); break; } } catch (e) { jobs.delete(id); report("job", e); } $.spent += performance.now() - t0; }
  for (let i = waits.length - 1; i >= 0; i--) if (waits[i][0] <= $.tick) waits.splice(i, 1)[0][1]();
}

// ---------------------------------------------------------------- world
const wld = {
  getAllPlayers: () => [...$.players.values()].map((p) => p.$h), getPlayers: (o = {}) => query([...$.players.values()], o).map((p) => p.$h),
  getDimension(id) { const d = dims.get(id.replace("minecraft:", "")); if (!d) throw new E.InvalidArgumentError(`dimension ${id}`); return d.$h; },
  getEntity: (id) => { const e = $.entities.get(id); return e && e.dim.loaded(e.loc.x, e.loc.z) ? e.$h : undefined; },
  getDifficulty: () => $.difficulty, setDifficulty: (d) => { $.difficulty = d; }, getTimeOfDay: () => $.timeOfDay, setTimeOfDay: (t) => { $.timeOfDay = t; }, getAbsoluteTime: () => $.tick, getDay: () => Math.floor($.tick / 24000), getMoonPhase: () => 0, getDefaultSpawnLocation: () => ({ x: 0, y: 64, z: 0 }),
  getDynamicProperty: (k) => $.worldProps.get(k), setDynamicProperty: (k, v) => setDyn($.worldProps, k, v), getDynamicPropertyIds: () => [...$.worldProps.keys()], sendMessage: (m) => { chkRaw(m); vlog("messages", { p: "*", text: pack.render(m) }); },
  isHardcore: false, seed: "1", playMusic() {}, queueMusic() {}, stopMusic() {},
  primitiveShapesManager: api("PrimitiveShapesManager", { maxShapes: 2048, addText(t, d) { if (!(t instanceof TextPrimitive)) throw new TypeError("TextPrimitive"); const s = raw(t); s.dim = d; s.at = $.tick; $.shapes.add(s); }, removeText(t) { $.shapes.delete(raw(t)); }, removeAll() { $.shapes.clear(); }, getShapes: () => [...$.shapes].map((s) => s.$h) }),
  gameRules: { pvp: true, doMobSpawning: true, keepInventory: false, mobGriefing: true, showDeathMessages: true, doDayLightCycle: true, naturalRegeneration: true },
};
wld.beforeEvents = signals("WorldBeforeEvents", "before"); wld.afterEvents = signals("WorldAfterEvents", "after");
export const world = api("World", wld);

export const itemComponents = new Map();
export function startup() {
  const reg = (m) => ({ registerCustomComponent(n, c) { if (!/^[a-z0-9_]+:[\w.]+$/.test(n)) throw new E.CustomComponentNameError(n); if (m.has(n)) throw new E.ItemCustomComponentAlreadyRegisteredError(n); m.set(n, c); } });
  const ev = { itemComponentRegistry: reg(itemComponents), blockComponentRegistry: reg(new Map()), customCommandRegistry: { registerCommand(c, f) { if (!/^[a-z0-9_]+:[a-z0-9_]+$/.test(c.name)) throw new Error(`command name ${c.name}`); $.customCommands.set(c.name, { c, f }); }, registerEnum() {} }, dimensionRegistry: { registerCustomDimension() {} } };
  for (const s of subs.sbefore.get("startup")) call(s.cb, ev, "startup", "early");
  $.mode = "normal"; fire("worldLoad", () => ({})); flush();
}

// ---------------------------------------------------------------- driver helpers used by world.mjs
export function join(name, loc, dim = "overworld", id = `p-${name}`) {
  const sv = $.saved.get(id); const p = new Ply(name, dims.get(dim), loc, id);
  if (sv) { p.dyn = sv.dyn; p.inv.slots = sv.slots; p.tags = sv.tags; p.hp = sv.hp; } $.players.set(id, p); $.entities.set(id, p);
  fire("playerJoin", () => ({ playerId: id, playerName: name })); fire("playerSpawn", () => ({ player: p.$h, initialSpawn: true })); return p;
}
export function leave(p) { emitBefore("playerLeave", { player: p.$h }); $.saved.set(p.id, { dyn: p.dyn, slots: p.inv.slots, tags: p.tags, hp: p.hp || 20 }); $.players.delete(p.id); $.entities.delete(p.id); p.gone = true; const { id, name } = p; fire("playerLeave", () => ({ playerId: id, playerName: name })); }
export function respawn(p, loc) { p.dead = false; p.hp = p.maxHp; p.loc = { ...loc }; p.vel = { x: 0, y: 0, z: 0 }; fire("playerSpawn", () => ({ player: p.$h, initialSpawn: false })); }
export function useItem(p, h) {
  const cancelEv = { cancel: false, itemStack: h, source: p.$h }; emitBefore("itemUse", cancelEv); if (cancelEv.cancel) return;
  const comps = raw(h).$c; const names = [...(comps["minecraft:custom_components"] ?? []), ...Object.keys(comps)];
  for (const n of names) { const c = itemComponents.get(n); if (c?.onUse) call((e) => c.onUse(e, { params: comps[n] ?? {} }), { itemStack: h, source: p.$h }, `component ${n}`, "normal"); }
  fire("itemUse", () => ({ itemStack: h, source: p.$h }));
}
/**
 * One tick of flight, however fast it is. A block stops it. A vanilla shot ends in the first body it meets.
 * One of ours flies on through bodies unless its entity file or a script ends it, and on the real server
 * (1.26.62, measured) it reports the body again on every tick it is inside.
 */
function fly(e) {
  const v = e.vel, far = Math.hypot(v.x, v.y, v.z); if (e.stuck || (!far && !e.gravity)) return;
  if (far) {
    const bodies = [...$.entities.values()].filter((o) => o !== e && !o.isProj && !o.gone && !o.dead && o !== e.owner && !INERT.test(o.typeId));
    const hit = e.dim.getEntitiesFromRay(e.loc, v, { maxDistance: far + .1 }).map((h) => ({ body: raw(h.entity), distance: h.distance })).find((h) => bodies.includes(h.body));
    const wall = e.dim.wallDist(e.loc, v, far); const landed = (t) => ({ x: e.loc.x + v.x / far * t, y: e.loc.y + v.y / far * t, z: e.loc.z + v.z / far * t });
    const base = (at) => ({ dimension: e.dim.$h, hitVector: { ...v }, location: at, projectile: e.$h, source: e.owner?.$h });
    if (hit && hit.distance <= wall) {
      const at = landed(hit.distance); $.touched.push({ tick: $.tick, id: hit.body.id, by: e.typeId });
      fire("projectileHitEntity", () => ({ ...base(at), getEntityHit: () => ({ entity: hit.body.gone ? undefined : hit.body.$h }) }));
      const onHit = e.def?.components["minecraft:projectile"]?.on_hit ?? {}, power = e.def ? onHit.impact_damage?.damage ?? 0 : 4;
      if (power) hurt(hit.body, power, { cause: "projectile", damagingProjectile: e.$h, damagingEntity: e.owner?.$h });
      if (!e.def || onHit.remove_on_hit) { gone(e); return; } if (onHit.stick_in_ground) { e.stuck = true; return; }
    }
    if (wall <= far) {
      const inside = landed(wall), at = landed(Math.max(0, wall - .11)); const block = new Block(e.dim, Math.floor(inside.x), Math.floor(inside.y), Math.floor(inside.z)); e.loc = at; e.vel = { x: 0, y: 0, z: 0 }; e.stuck = true;
      const face = Math.floor(at.y) > block.y ? "Up" : Math.floor(at.y) < block.y ? "Down" : Math.floor(at.x) > block.x ? "East" : Math.floor(at.x) < block.x ? "West" : Math.floor(at.z) > block.z ? "South" : "North";
      fire("projectileHitBlock", () => ({ ...base(at), getBlockHit: () => ({ block, face, faceLocation: { x: 0, y: 0, z: 0 } }) })); return;
    }
    e.loc = landed(far);
  }
  v.y -= e.gravity; if (e.loc.y < e.dim.min - 10) gone(e);
}
/** Told to go, or an effect whose own timer ran out (12 s took 241 ticks on the real server). The timers of creatures are not played. */
function expired(e) {
  if (e.comps()["minecraft:instant_despawn"]) return true; const t = e.def.components["minecraft:timer"]; if (!t || $.tick - e.born <= t.time * 20) return false;
  return [e.def.events?.[t.time_down_event?.event]?.add?.component_groups ?? []].flat().some((g) => e.def.component_groups?.[g]?.["minecraft:instant_despawn"]);
}
export function physics() {
  for (const e of $.entities.values()) if (e.next) { for (const [k, v] of e.next) e.props.set(k, v); e.next = undefined; }
  for (const s of [...$.shapes]) if (s.timeLeft !== undefined && $.tick - s.at > s.timeLeft * 20) $.shapes.delete(s);
  for (const e of [...$.entities.values()]) {
    if (e.dead && !e.isPlayer && $.tick - e.deadAt >= 20) { gone(e); continue; }
    if (e.def && expired(e)) { gone(e); continue; }
    if (e.dead) continue; if (e.isProj) { fly(e); continue; }
    const body = e.def ? e.comps()["minecraft:physics"] : {}, falls = body && body.has_gravity !== false, solidBody = body && body.has_collision !== false;
    if (e.def) walk(e);
    const v = e.vel; if (!v.x && !v.y && !v.z && (!falls || e.isOnGround)) continue;
    if (falls && !e.isOnGround) v.y -= .08;
    if (!solidBody) { for (const a of ["x", "y", "z"]) { e.loc[a] += v[a]; v[a] *= .91; if (Math.abs(v[a]) < .003) v[a] = 0; } continue; }
    const n = { x: e.loc.x + v.x, y: e.loc.y + v.y, z: e.loc.z + v.z };
    if (!e.dim.solidAt({ x: n.x, y: e.loc.y + .1, z: e.loc.z })) e.loc.x = n.x; else v.x = 0; if (!e.dim.solidAt({ x: e.loc.x, y: e.loc.y + .1, z: n.z })) e.loc.z = n.z; else v.z = 0;
    if (!e.dim.solidAt({ x: e.loc.x, y: n.y, z: e.loc.z })) e.loc.y = n.y; else { if (v.y < 0) e.loc.y = Math.floor(e.loc.y + 1e-6); v.y = 0; }
    const f = e.isOnGround ? .546 : .91; v.x *= f; v.z *= f; v.y *= .98; for (const a of ["x", "y", "z"]) if (Math.abs(v[a]) < .003) v[a] = 0;
    if (e.loc.y < e.dim.min - 10 && !e.isPlayer) gone(e);
  }
}
export const { InvalidEntityError, LocationInUnloadedChunkError, LocationOutOfWorldBoundariesError, EntitySpawnError, CommandError, RawMessageError, InvalidContainerError, InvalidContainerSlotError, InvalidEntityComponentError, UnloadedChunksError } = E;

/** Our creatures walk: towards the nearest player (or person, for the small one), at the speed a script gives them. */
function walk(e) {
  const c = e.comps(), base = c["minecraft:movement"]?.value; if (!base || e.dead) return; const pace = e.speed ?? base; if (pace <= 0) return;
  const hunts = Object.keys(c).some((k) => /nearest_(prioritized_)?attackable_target/.test(k)) && Object.keys(c).some((k) => /melee|stalk|move_towards_target|ranged|leap/.test(k));
  if (!hunts) return;
  let best, far = 24; for (const o of $.entities.values()) if (o !== e && !o.gone && !o.dead && o.dim === e.dim && (o.isPlayer ? o.gameMode === "Survival" : e.typeId === "gs:lodger_core" && o.typeId === "gs:civilian" && !o.tags.has("gs_spent"))) { const d = dist(o.loc, e.loc); if (d < far) { far = d; best = o; } }
  if (!best || far < 1.2) return;
  const dx = best.loc.x - e.loc.x, dz = best.loc.z - e.loc.z, l = Math.hypot(dx, dz) || 1, s = pace * .5; e.rot.y = -Math.atan2(dx, dz) * 180 / Math.PI;
  const n = { x: e.loc.x + dx / l * s, z: e.loc.z + dz / l * s }; if (e.dim.fits({ x: n.x, y: e.loc.y + .05, z: n.z }, e.w, e.hgt)) { e.loc.x = n.x; e.loc.z = n.z; }
}
export class BlockVolume {
  constructor(from, to) { chkVec(from, "from"); chkVec(to, "to"); this.from = { ...from }; this.to = { ...to }; }
  getMin() { const { from: a, to: b } = this; return { x: Math.min(a.x, b.x), y: Math.min(a.y, b.y), z: Math.min(a.z, b.z) }; } getMax() { const { from: a, to: b } = this; return { x: Math.max(a.x, b.x), y: Math.max(a.y, b.y), z: Math.max(a.z, b.z) }; }
  getCapacity() { const a = this.getMin(), b = this.getMax(); return (b.x - a.x + 1) * (b.y - a.y + 1) * (b.z - a.z + 1); }
}
export class TextPrimitive {
  constructor(location, text) { chkVec(location); chkRaw(text); this.location = location; this.text = text; this.scale = 1; this.color = { red: 1, green: 1, blue: 1, alpha: 1 }; this.visibleTo = []; this.depthTest = true; this.rotation = { x: 0, y: 0, z: 0 }; this.timeLeft = undefined; this.attachedTo = undefined; this.maximumRenderDistance = undefined; this.hasDuration = false; this.lineGapHeight = 0; this.backfaceVisible = true; this.textBackfaceVisible = true; this.useRotation = false; this.$h = api("TextPrimitive", this); return this.$h; }
  get [RAW]() { return this; }
  remove() { $.shapes.delete(this); } setText(t) { chkRaw(t); this.text = t; } setLocation(l) { chkVec(l); this.location = l; }
}

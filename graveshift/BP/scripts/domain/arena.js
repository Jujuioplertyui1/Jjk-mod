/**
 * The street. It hangs in the sky right above the one who opened it, built from unbreakable blocks, and is put away afterwards.
 * Local places: x -7.5 to 7.5 across, z -17.5 (gate) to 13.5 (stage), y 0 is the floor.
 */
import { BlockPermutation, BlockVolume, world } from "@minecraft/server";
import { ARENA_PARTS as P, BALL, BALL_ACT, BELL_ACT, DRUM_ACT, SHOP, SHUTTER, SHUTTER_ACT } from "../data/tables.js";
import { prop, remove, set } from "../core/fx.js";

export const SHOPS = ["umbrella", "bell", "ramen", "key", "bath", "fish", "clock", "lamp", "glasses", "star"];
export const sideOf = (i) => (i < 5 ? -1 : 1);
export const rowOf = (i) => ((i % 5) - 2) * 7;
const TILE = "gs:arcade_tile", DARK = "gs:backdrop", KEY = "gs:arena", ROWS = [-14, -7, 0, 7, 14];

/** Is every chunk of the box there? Filling skips what is not, without a word. */
const whole = (dim, c) => { for (const x of [-13, 0, 13]) for (const z of [-20, -7, 7, 20]) if (!dim.isChunkLoaded({ x: c.x + x, y: c.y, z: c.z + z })) return false; return true; };
/** Streets that are not put away yet are written down in the world, so none is ever forgotten, not even by a crash. */
const notes = () => { try { const n = JSON.parse(String(world.getDynamicProperty(KEY) ?? "[]")); return Array.isArray(n) ? n : []; } catch { return []; } };
const write = (list) => world.setDynamicProperty(KEY, list.length ? JSON.stringify(list) : undefined);
const same = (n, A) => n.dim === A.dim.id && n.c.x === A.c.x && n.c.y === A.c.y && n.c.z === A.c.z;

/** Where the street would go, or a reason why it cannot. */
export function plan(p) {
  const dim = p.dimension, { max } = dim.heightRange;
  if (dim.id === "minecraft:nether" || max < 200) return "noSky";
  const l = p.location, c = { x: Math.floor(l.x), y: max - 30, z: Math.floor(l.z) };
  if (l.y > c.y - 20) return "noSky";
  const A = { dim, c, o: { x: c.x + .5, y: c.y, z: c.z + .5 }, parts: {} };
  try {
    if (!whole(dim, c)) return "noSky";
    if (dim.containsBlock(box(A, -13, -1, -20, 13, 13, 20), { excludeTypes: ["minecraft:air"] })) return "blocked";
  } catch { return "noSky"; }
  return A;
}
export const at = (A, x, y, z) => ({ x: A.o.x + x, y: A.o.y + y, z: A.o.z + z });
export const local = (A, l) => ({ x: l.x - A.o.x, y: l.y - A.o.y, z: l.z - A.o.z });
export const inside = (A, l) => { const q = local(A, l); return Math.abs(q.x) < 8.6 && q.z > -18.6 && q.z < 15 && q.y > -1.2 && q.y < 13; };
const box = (A, x0, y0, z0, x1, y1, z1) => new BlockVolume({ x: A.c.x + x0, y: A.c.y + y0, z: A.c.z + z0 }, { x: A.c.x + x1, y: A.c.y + y1, z: A.c.z + z1 });
const fill = (A, ...a) => { const block = a.pop(); A.dim.fillBlocks(box(A, ...a), block, { ignoreChunkBoundErrors: true }); };

/** A few thousand blocks at a time, so nobody feels it. */
export function* build(A) {
  const tile = (n) => BlockPermutation.resolve(TILE, { "gs:pattern": n });
  write([...notes().filter((n) => !same(n, A)), { dim: A.dim.id, c: A.c }]);
  fill(A, -13, -1, -20, 13, -1, 20, DARK); yield 1;
  fill(A, -8, -1, -18, 8, -1, 14, tile(0)); fill(A, -7, -1, -18, -7, -1, 14, tile(4)); fill(A, 7, -1, -18, 7, -1, 14, tile(4)); yield 1;
  fill(A, -6, -1, -18, -6, -1, 14, tile(3)); fill(A, 6, -1, -18, 6, -1, 14, tile(3)); for (const z of ROWS.slice(0, 4)) fill(A, 0, -1, z, 0, -1, z, tile(2)); yield 1;
  fill(A, -13, 0, -20, -13, 12, 20, DARK); fill(A, 13, 0, -20, 13, 12, 20, DARK); yield 1;
  fill(A, -12, 0, -20, 12, 12, -20, DARK); fill(A, -12, 0, 20, 12, 12, 20, DARK); yield 1;
  fill(A, -13, 13, -20, 13, 13, 20, DARK); yield 1;
  fill(A, -8, 0, -18, -8, 12, 14, "minecraft:barrier"); fill(A, 8, 0, -18, 8, 12, 14, "minecraft:barrier"); yield 1;
  fill(A, -7, 0, -18, 7, 12, -18, "minecraft:barrier"); fill(A, -7, 0, 14, 7, 12, 14, "minecraft:barrier"); yield 1;
  lights(A, undefined, 4);
}
/** Lamps nobody sees. row: one of the five rows, or all of them. */
export function lights(A, row, level) {
  const block = `minecraft:light_block_${level}`;
  ROWS.forEach((z, i) => { if (row === undefined || row === i) for (const x of [-7, 0, 7]) if (z < 14) A.dim.setBlockType({ x: A.c.x + x, y: A.c.y + 1, z: A.c.z + z }, block); });
  if (row === undefined || row === 4) for (const [x, y, z] of [[-5, 1, 13], [5, 1, 13], [0, 2, 13], [0, 6, 12]]) A.dim.setBlockType({ x: A.c.x + x, y: A.c.y + y, z: A.c.z + z }, block);
  if (row === undefined || row === 0) A.dim.setBlockType({ x: A.c.x, y: A.c.y + 3, z: A.c.z - 17 }, block);
}
export function furnish(A) {
  const q = A.parts;
  q.shops = SHOPS.map((k, i) => prop(A.dim, "arcade", at(A, sideOf(i) * 8, 0, rowOf(i)), sideOf(i) * 90, { kind: SHOP[k] }));
  q.bays = SHOPS.map((k, i) => prop(A.dim, "shutter", at(A, sideOf(i) * 8, 0, rowOf(i)), sideOf(i) * 90, { kind: SHUTTER[k], act: SHUTTER_ACT.closed }));
  q.arches = ROWS.map((_, i) => prop(A.dim, "arcade", at(A, 0, 0, -17.5 + i * 7), 180, { kind: SHOP.arch }));
  q.gate = prop(A.dim, "shutter", at(A, 0, 0, -17.6), 0, { kind: SHUTTER.raffle, act: SHUTTER_ACT.closed, size: 2.2 });
}
/** The stage rises when the lamps reach it. */
export function raise(A) {
  const q = A.parts;
  q.board = prop(A.dim, "board", at(A, 0, 0, 17.5), 180, { lit: true });
  q.drum = prop(A.dim, "drum", at(A, 0, P.drumY, P.drumZ), 180, { act: DRUM_ACT.enter, size: P.drumSize });
  q.balls = P.sockets.map((x) => prop(A.dim, "ball", at(A, x, P.socketY, P.socketZ), 180, { act: BALL_ACT.hidden, size: P.ballSize }));
  q.bell = prop(A.dim, "bell", at(A, 0, 9.4, 11.5), 180, { act: BELL_ACT.hang, size: 1.1 });
}
export function showBall(A, i, colour, act = BALL_ACT.tease) { const b = A.parts.balls?.[i]; if (colour) set(b, "color", BALL[colour]); set(b, "act", colour ? act : BALL_ACT.hidden); }
export function strike(A) { const q = A.parts; remove(q.drum); remove(q.board); remove(q.gate); remove(q.bell); remove(q.stage); for (const l of [q.shops, q.bays, q.arches, q.balls]) l?.forEach(remove); A.parts = {}; }

/** Puts the sky back. Only our own blocks are touched. False when nobody is near enough to do it: then it stays on the list. */
export function clear(A) {
  if (!whole(A.dim, A.c)) return false;
  const ours = [TILE, DARK, "minecraft:barrier", ...Array.from({ length: 16 }, (_, i) => `minecraft:light_block_${i}`)];
  A.dim.fillBlocks(box(A, -13, -1, -20, 13, 13, 20), "minecraft:air", { blockFilter: { includeTypes: ours }, ignoreChunkBoundErrors: true });
  write(notes().filter((n) => !same(n, A))); return true;
}
/** Streets nobody put away: the world closed in the middle of one, or everybody was gone when it ended. `but` is open right now. */
export function sweep(but) {
  for (const { dim, c } of notes()) {
    const A = { dim: world.getDimension(dim), c, o: { x: c.x + .5, y: c.y, z: c.z + .5 }, parts: {} }; if ((but && same({ dim, c }, but)) || !whole(A.dim, c)) continue;
    for (const e of A.dim.getEntities({ location: A.o, maxDistance: 34, families: ["gs_prop"] })) if (e.location.y > c.y - 2) remove(e);
    clear(A);
  }
}

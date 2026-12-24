/**
 * Every particle and sound of the moves. Each move reads anticipation -> action -> residue.
 * Particles are sent per viewer, so each player's own particle setting and distance decide what they get.
 * Every export is safe to call at any time: nothing here throws.
 */
import { CameraShakeType, MolangVariableMap, system } from "@minecraft/server";
import { DEFAULT_PARTICLES, LOOP, MOVES, PARTICLE_LEVELS } from "./config.js";
import { hitPoint } from "./space.js";
import { getState } from "./state.js";

/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Dimension} Dimension */

// ---------------------------------------------------------------- helpers

/** @param {() => void} fn */
const safe = (fn) => {
  try {
    fn();
  } catch {
    // Unloaded chunk, player gone mid-effect: an effect may be lost, the game must not be.
  }
};
/** @param {number} ticks @param {() => void} fn */
const later = (ticks, fn) => void system.runTimeout(() => safe(fn), ticks);
/** Now, or in a while. @param {number} ticks @param {() => void} fn */
const after = (ticks, fn) => (ticks > 0 ? later(ticks, fn) : safe(fn));

const at = (a, d, k = 1) => ({ x: a.x + d.x * k, y: a.y + d.y * k, z: a.z + d.z * k });
const up = (a, y) => ({ x: a.x, y: a.y + y, z: a.z });
const between = (a, b) => ({ x: b.x - a.x, y: b.y - a.y, z: b.z - a.z });
const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
const unit = (d) => {
  const l = Math.hypot(d.x, d.y, d.z);
  return l > 1e-4 ? { x: d.x / l, y: d.y / l, z: d.z / l } : { x: 0, y: 1, z: 0 };
};
const dirVars = (d) => ({ dx: d.x, dy: d.y, dz: d.z });
/** Which of the eight pictures an effect that is sent anew every step should show. */
const frame = () => Math.floor(system.currentTick / LOOP.fast) % 8;

/** Point in front of the eyes, offset to the right hand (side 1) or left hand (side -1), under the crosshair. */
function hand(player, forward, side = 1, drop = 0.3) {
  const v = player.getViewDirection();
  const flat = Math.hypot(v.x, v.z) || 1;
  const p = at(player.getHeadLocation(), v, forward);
  return { x: p.x + (-v.z / flat) * side, y: p.y - drop, z: p.z + (v.x / flat) * side };
}

/** @param {Player} player */
export function particleLevel(player) {
  let key = DEFAULT_PARTICLES;
  try {
    key = getState(player)?.settings?.particles ?? key;
  } catch {
    // state not ready yet
  }
  return PARTICLE_LEVELS[key] ?? PARTICLE_LEVELS[DEFAULT_PARTICLES];
}

/** @param {number} amt @param {Record<string, number>} [vars] */
function molang(amt, vars) {
  const map = new MolangVariableMap();
  map.setFloat("variable.amt", amt);
  if (vars) for (const k in vars) map.setFloat(`variable.${k}`, vars[k]);
  return map;
}

/** Players of a dimension, read once per tick however many effects fire. */
let viewersTick = -1;
/** @type {Map<string, { player: Player, loc: Vector3, level: { mult: number, view: number } }[]>} */
const viewersCache = new Map();
function viewers(dim) {
  if (viewersTick !== system.currentTick) {
    viewersTick = system.currentTick;
    viewersCache.clear();
  }
  const known = viewersCache.get(dim.id);
  if (known) return known;
  /** @type {{ player: Player, loc: Vector3, level: { mult: number, view: number } }[]} */
  const list = [];
  for (const player of dim.getPlayers()) {
    safe(() => list.push({ player, loc: player.location, level: particleLevel(player) }));
  }
  viewersCache.set(dim.id, list);
  return list;
}

/** Secondary sends allowed in a 5 tick window. A crowd of effects at once sheds decoration, never the readable layer. */
const BUSY = { window: 5, limit: 40, start: 0, count: 0 };
function busy() {
  if (system.currentTick - BUSY.start >= BUSY.window) {
    BUSY.start = system.currentTick;
    BUSY.count = 0;
  }
  return ++BUSY.count > BUSY.limit;
}

const EYES = 1.62; // blocks above the feet

/**
 * `share` thins the particles out. `front` moves the picture that many blocks toward whoever is looking:
 * a flash in the middle of a body would be hidden by that body. Whoever is that body does not get it in the eyes.
 * @param {Dimension} dim @param {string} id without namespace @param {Vector3} loc
 * @param {Record<string, number>} [vars] @param {boolean} [secondary]
 */
function emit(dim, id, loc, vars, secondary = false) {
  if (secondary && busy()) return;
  for (const { player, loc: feet, level } of viewers(dim)) {
    if (secondary && level.mult < 0.5) continue; // Low drops decoration first
    const far = dist(feet, loc);
    if (far > level.view) continue;
    if (vars?.front && Math.hypot(feet.x - loc.x, feet.z - loc.z) < 0.5) continue;
    const where = vars?.front ? at(loc, unit(between(loc, up(feet, EYES))), Math.min(vars.front, far * 0.4)) : loc;
    safe(() => player.spawnParticle(`jjk:${id}`, where, molang(level.mult * (vars?.share ?? 1), vars)));
  }
}
const extra = (dim, id, loc, vars) => emit(dim, id, loc, vars, true);

const vary = (pitch, spread = 0.06) => pitch * (1 + (Math.random() * 2 - 1) * spread);
/** A sound carries 16 blocks, times its volume when that is above 1. So a far hit needs a high volume just to be heard. */
function sound(dim, id, loc, volume = 1, pitch = 1) {
  safe(() => dim.playSound(`jjk.${id}`, loc, { volume, pitch: vary(pitch) }));
}
function soundTo(player, id, volume = 1, pitch = 1, spread = 0.03) {
  safe(() => player.playSound(`jjk.${id}`, { volume, pitch: vary(pitch, spread) }));
}

/** Camera nudge, fading with distance. Never on Low. */
function shake(dim, loc, radius, intensity, duration) {
  for (const { player, loc: eye, level } of viewers(dim)) {
    const near = 1 - dist(eye, loc) / radius;
    if (near <= 0 || level.mult < 0.5) continue;
    safe(() => player.camera.addShake({ type: CameraShakeType.Rotational, intensity: Math.max(0.01, intensity * near), duration }));
  }
}

/** The lights go out for a blink, on one screen only. Dark, never white. Never on Low, and never twice in a row. */
function blink(player) {
  if (particleLevel(player).mult < 0.5 || !every(player, "blink", 40)) return;
  safe(() => player.camera.fade({ fadeColor: { red: 0.03, green: 0, blue: 0.01 }, fadeTime: { fadeInTime: 0, holdTime: 0.03, fadeOutTime: 0.14 } }));
}

/** True at most once per `ticks` for this player and effect, however often the caller loops. */
const lastRun = new Map();
function every(player, key, ticks) {
  const id = `${player.id}/${key}`;
  const now = system.currentTick;
  if (now - (lastRun.get(id) ?? -1e9) < ticks) return false;
  if (lastRun.size > 120) for (const [k, t] of lastRun) if (now - t > 1200) lastRun.delete(k);
  lastRun.set(id, now);
  return true;
}

/** @type {[RegExp, number, number, number][]} */
const TINTS = [
  [/snow|powder|ice|quartz|calcite|bone|wool.*white/, 0.84, 0.88, 0.92],
  [/red_sand|terracotta|brick|mangrove|acacia/, 0.6, 0.38, 0.27],
  [/sand|end_stone|birch/, 0.78, 0.71, 0.53],
  [/nether|crimson|soul|magma/, 0.38, 0.24, 0.23],
  [/deepslate|blackstone|basalt|sculk|coal|obsidian/, 0.27, 0.27, 0.31],
  [/grass_block|moss|leaves|short_grass|tall_grass|fern|azalea/, 0.38, 0.48, 0.27],
  [/dirt|mud|podzol|farmland|path|mycelium|roots/, 0.44, 0.34, 0.25],
  [/log|plank|wood|oak|spruce|jungle|cherry|bamboo/, 0.5, 0.39, 0.26],
];
/** Quiet dust colour of a block type. @param {string | undefined} typeId */
export function dustTint(typeId = "") {
  for (const [re, r, g, b] of TINTS) if (re.test(typeId)) return { r, g, b };
  return { r: 0.5, g: 0.5, b: 0.51 }; // stone and everything else
}
/** One block read. Undefined when unloaded, or nothing solid is underfoot. */
export function groundUnder(player) {
  try {
    const block = player.dimension.getBlock(up(player.location, -0.3));
    return !block || block.isAir ? undefined : block.typeId;
  } catch {
    return undefined;
  }
}

const DOWN = { x: 0, y: -1, z: 0 };
/**
 * The top of the floor below a point, and its colour. Undefined in the air.
 * A ray, because `getBlockBelow` does not see slabs, stairs, glass, farmland and village paths.
 * @param {Dimension} dim @param {Vector3} loc @param {number} [reach] whole blocks
 */
function floorUnder(dim, loc, reach = 3) {
  try {
    const hit = dim.getBlockFromRay(up(loc, 0.2), DOWN, { maxDistance: reach, includePassableBlocks: false, includeLiquidBlocks: false });
    return hit && { at: { x: loc.x, y: hitPoint(hit).y + 0.03, z: loc.z }, tint: dustTint(hit.block.typeId) };
  } catch {
    return undefined;
  }
}

/** Force that reaches the ground breaks it, in the ground's own colour. @param {Dimension} dim @param {Vector3} loc @param {number} s @param {string} [mark] a flat particle for the floor @param {number} [share] how much of the usual debris */
function breakGround(dim, loc, s, mark, share = 0.75) {
  const floor = floorUnder(dim, loc);
  if (!floor) return;
  if (mark) emit(dim, mark, floor.at, { s });
  emit(dim, "chips", floor.at, { ...floor.tint, s, share });
  extra(dim, "ground_dust", floor.at, { ...floor.tint, s, share });
}

/**
 * A model that is only there to be seen. Its own timer removes it if nobody else does.
 * @param {Dimension} dim @param {string} typeId @param {Vector3} loc
 */
export function model(dim, typeId, loc) {
  /** @type {Entity | undefined} */
  let entity;
  safe(() => {
    entity = dim.spawnEntity(typeId, loc);
  });
  return { remove: () => safe(() => entity?.isValid && entity.remove()) };
}

// ---------------------------------------------------------------- Limitless

export function blueCast(player, point) {
  safe(() => {
    const dim = player.dimension;
    const life = MOVES.blue.duration / 20;
    emit(dim, "blue_gather", point);
    emit(dim, "blue_swirl", point, { life });
    emit(dim, "blue_disc", point, { life });
    extra(dim, "blue_glow", point, { life });
    sound(dim, "blue_cast", point, 1);
  });
}

/** @param {number} ratio 0 at the start of the pull, 1 at its end */
export function blueTick(dim, point, ratio) {
  safe(() => {
    const s = 0.7 + 0.5 * Math.min(1, Math.max(0, ratio) * 1.6);
    emit(dim, "blue_spiral", point, { s, a: (system.currentTick * 5) % 360 });
    if (frame() % 2 === 0) extra(dim, "blue_wisp", point);
    // sent ahead of time, so the last light reaches the middle exactly when the pull ends
    if (ratio >= 0.75 && ratio - LOOP.fast / MOVES.blue.duration < 0.75) emit(dim, "blue_implode", point);
  });
}

export function blueCollapse(dim, point) {
  safe(() => {
    emit(dim, "blue_burst", point);
    emit(dim, "blue_ring", point);
    later(2, () => extra(dim, "blue_glint", point));
    breakGround(dim, point, 1.2);
    sound(dim, "blue_collapse", point, 1);
    shake(dim, point, 9, 0.14, 0.2);
  });
}

export function redCharge(player) {
  safe(() => {
    if (!every(player, "redCharge", 6)) return;
    const p = hand(player, 1.1, 0.4);
    emit(player.dimension, "red_point", p);
    emit(player.dimension, "red_gather", p);
    sound(player.dimension, "red_charge", p, 0.8);
  });
}

export function redRelease(player, dir) {
  safe(() => {
    const d = unit(dir);
    const p = hand(player, 1.1, 0.4);
    emit(player.dimension, "red_flash", p, { s: 0.7 });
    emit(player.dimension, "red_muzzle", p, dirVars(d));
    sound(player.dimension, "red_release", p, 1);
    shake(player.dimension, p, 3, 0.1, 0.12);
  });
}

/** One stretch of the flight. Sent every step, so the comet is always where Red really is. */
export function redFlight(player, from, to, ticks) {
  safe(() => {
    const dim = player.dimension;
    // the first stretch leaves the hand, not the eyes
    const start = dist(from, player.getHeadLocation()) < 0.5 ? hand(player, 1.1, 0.4) : from;
    const far = dist(start, to);
    if (far < 0.4) return;
    const d = unit(between(start, to));
    // one tick longer than the step: the next stretch takes over in flight, without a gap
    const vars = { ...dirVars(d), life: (ticks + 1) / 20, speed: (far * 20) / ticks };
    emit(dim, "red_comet", start, vars);
    extra(dim, "red_wake", at(start, d, far / 2), vars);
  });
}

export function redImpact(dim, point) {
  safe(() => {
    emit(dim, "red_flash", point, { s: 2 });
    emit(dim, "red_star", point);
    emit(dim, "red_burst", point);
    emit(dim, "red_ring", point);
    emit(dim, "red_spark", point);
    breakGround(dim, point, 1.6, "red_ground");
    later(2, () => extra(dim, "red_smoke", point));
    sound(dim, "red_impact", point, 1.4);
    shake(dim, point, 12, 0.24, 0.28);
  });
}

/** Two orbs close in and whip round each other. The last stretch is silent: the beat before the beam. */
export function purpleCharge(player, ratio) {
  safe(() => {
    const dim = player.dimension;
    if (every(player, "purpleSound", 60)) sound(dim, "purple_charge", player.getHeadLocation(), 1);
    const r = Math.max(0, ratio);
    if (r >= 0.86) return;
    const gap = 0.12 + 0.95 * Math.pow(1 - r, 1.4);
    const turn = Math.PI * 2.5 * r * r;
    const side = gap * Math.cos(turn);
    const rise = gap * 0.75 * Math.sin(turn);
    const vars = { s: 0.5 + r, f: frame() };
    const blue = hand(player, 1.7, -side, 0.32 - rise);
    const red = hand(player, 1.7, side, 0.32 + rise);
    emit(dim, "purple_blue", blue, vars);
    emit(dim, "purple_red", red, vars);
    extra(dim, "purple_blue_trail", blue);
    extra(dim, "purple_red_trail", red);
    if (r > 0.3) extra(dim, "purple_arc", at(blue, between(blue, red), 0.5), { ...dirVars(unit(between(blue, red))), s: dist(blue, red) });
  });
}

/** Best called about 6 ticks before purpleBeam: the light goes in, then nothing, then everything. */
export function purpleMerge(player) {
  safe(() => {
    if (!every(player, "purpleMerge", 10)) return;
    const p = hand(player, 1.7, 0, 0.32);
    emit(player.dimension, "purple_dim", p);
    emit(player.dimension, "purple_merge", p);
    sound(player.dimension, "purple_merge", p, 0.9);
  });
}

const BEAM_SEGMENT = 4; // blocks covered by one piece of the tunnel
export function purpleBeam(dim, from, dir, length) {
  safe(() => {
    const d = unit(dir);
    const { speed } = MOVES.purple;
    const start = Math.min(2.2, length * 0.5); // past the eyes, so the caster still sees the crosshair
    const way = dirVars(d);
    const mouth = at(from, d, start);
    const flight = (length - start) / speed; // ticks
    const fly = { ...way, speed: speed * 20, life: Math.max(0.05, flight / 20) };
    emit(dim, "purple_flash", mouth, { s: 0.9 });
    emit(dim, "purple_glow", mouth, fly);
    emit(dim, "purple_front", mouth, fly);
    extra(dim, "purple_halo", mouth, fly);
    sound(dim, "purple_beam", from, 2);
    shake(dim, from, 16, 0.32, 0.45);

    const count = Math.min(10, Math.max(1, Math.ceil((length - start) / BEAM_SEGMENT)));
    for (let i = 0; i < count; i++) {
      const c = at(mouth, d, BEAM_SEGMENT * (i + 0.5));
      after(Math.floor((i * BEAM_SEGMENT) / speed), () => {
        emit(dim, "purple_beam", c, way);
        if (i % 3 === 1) extra(dim, "purple_tunnel", c, way);
        else if (i) emit(dim, "purple_bolt", c, way);
        if (i % 4 === 2) breakGround(dim, c, 1.3, undefined, 0.3);
        later(4, () => extra(dim, "purple_wisp", c));
      });
    }
    after(Math.ceil(flight), () => {
      const end = at(from, d, length - 0.4);
      emit(dim, "purple_flash", end, { s: 1.6 });
      emit(dim, "purple_star", end);
      emit(dim, "purple_burst", end);
      emit(dim, "purple_end_ring", end);
      emit(dim, "purple_end", end);
      breakGround(dim, end, 2, undefined, 0.5);
      sound(dim, "purple_end", end, 2);
      shake(dim, end, 14, 0.3, 0.3);
    });
  });
}

export function infinityOn(player) {
  safe(() => {
    emit(player.dimension, "infinity_on", up(player.location, 0.1));
    emit(player.dimension, "infinity_shell", up(player.location, 0.95));
    sound(player.dimension, "infinity_on", player.location, 0.7);
  });
}

export function infinityOff(player) {
  safe(() => {
    emit(player.dimension, "infinity_off", up(player.location, 0.1));
    sound(player.dimension, "infinity_off", player.location, 0.6);
  });
}

/** Almost nothing on purpose: Infinity is only seen when something touches it. */
export function infinityHum(player) {
  safe(() => {
    if (every(player, "infMote", 30)) extra(player.dimension, "infinity_mote", up(player.location, 0.4 + Math.random() * 1.2));
    if (every(player, "infHum", 84)) soundTo(player, "infinity_hum", 0.22);
  });
}

/** Still-water rings where the attack stopped, turned to face where it came from. */
export function infinityBlock(player, fromLoc) {
  // system.run: may be reached from a before-event, where the world is read-only
  system.run(() =>
    safe(() => {
      if (!player.isValid || !every(player, "infBlock", 3)) return;
      const dim = player.dimension;
      const chest = up(player.location, 1.25);
      const d = unit({ x: fromLoc.x - chest.x, y: (fromLoc.y + 0.9 - chest.y) * 0.6, z: fromLoc.z - chest.z });
      const p = at(chest, d, 1.25);
      const vars = dirVars(d);
      emit(dim, "infinity_glint", p, { s: 1.3 });
      emit(dim, "infinity_ripple", p, { ...vars, s: 1 });
      sound(dim, "infinity_block", p, 0.9);
    }),
  );
}

/** Something in flight begins to run out of road. */
export function infinityCatch(player, loc) {
  safe(() => {
    emit(player.dimension, "infinity_ripple", loc, { ...dirVars(unit(between(up(player.location, 1.2), loc))), s: 0.45 });
    if (every(player, "infCatch", 4)) sound(player.dimension, "infinity_catch", loc, 0.6);
  });
}

/** It hangs in the air, close enough to touch. */
export function infinityHold(player, loc) {
  safe(() => {
    emit(player.dimension, "infinity_lens", loc, { s: 1, life: 1.6 });
    extra(player.dimension, "infinity_glint", loc, { s: 0.7 });
    if (every(player, "infHold", 4)) sound(player.dimension, "infinity_catch", loc, 0.45, 1.3);
  });
}

/** A held thing that never had any weight goes out. */
export function infinityFizzle(dim, loc) {
  safe(() => {
    emit(dim, "infinity_dust", loc);
    extra(dim, "infinity_glint", loc, { s: 1 });
    sound(dim, "infinity_fizzle", loc, 0.6);
  });
}

/** An enemy leans on the space around the caster and gets no closer. */
export function infinityPress(player, loc) {
  safe(() => {
    if (!every(player, "infPress", 9)) return;
    const chest = up(player.location, 1.1);
    const d = unit({ x: loc.x - chest.x, y: (loc.y - chest.y) * 0.5, z: loc.z - chest.z });
    const p = at(chest, d, Math.min(1.6, Math.max(1, dist(chest, loc) - 0.6)));
    emit(player.dimension, "infinity_ripple", p, { ...dirVars(d), s: 0.75 });
  });
}

// ---------------------------------------------------------------- Shrine

/** @type {Record<string, Vector3>} */
const NORMALS = {
  Up: { x: 0, y: 1, z: 0 },
  Down: { x: 0, y: -1, z: 0 },
  North: { x: 0, y: 0, z: -1 },
  South: { x: 0, y: 0, z: 1 },
  East: { x: 1, y: 0, z: 0 },
  West: { x: -1, y: 0, z: 0 },
};

/** The cut stays in the wall or floor the blade ran into. */
function scar(dim, from, d, reach, vars) {
  const hit = dim.getBlockFromRay(from, d, { maxDistance: reach + 1, includePassableBlocks: false, includeLiquidBlocks: false });
  if (!hit) return;
  const { block, face, faceLocation } = hit;
  const n = NORMALS[face];
  const p = at({ x: block.location.x + faceLocation.x, y: block.location.y + faceLocation.y, z: block.location.z + faceLocation.z }, n, 0.03);
  emit(dim, n.y ? "cut_floor" : "cut_wall", p, { ...vars, ...dirVars(n), s: 1 });
  emit(dim, "chips", p, { ...dustTint(block.typeId), s: 0.5 });
}

/** @param {number} tilt lean of the blade in degrees @param {number} speed blocks per tick */
export function dismantle(player, dir, reach, tilt, speed) {
  safe(() => {
    const dim = player.dimension;
    const d = unit(dir);
    const start = Math.min(1.4, reach * 0.5);
    const from = up(at(player.getHeadLocation(), d, start), -0.15);
    const vars = { ...dirVars(d), tilt, speed: speed * 20, life: (reach - start) / (speed * 20) };
    emit(dim, "dis_blade", from, vars);
    extra(dim, "dis_wind", from, vars);
    for (let along = 4; along < reach; along += 4) {
      later(Math.ceil(along / speed), () => extra(dim, "dis_echo", at(from, d, along - start), { tilt, s: 1 }));
    }
    sound(dim, "slash", from, 1);
    if (reach < MOVES.dismantle.range) later(Math.ceil(reach / speed), () => scar(dim, from, d, reach, vars));
  });
}

/** What a blade leaves in whoever it passed. */
export function cut(dim, centre, dir, tilt) {
  safe(() => {
    const vars = { ...dirVars(unit(dir)), tilt, s: 1, front: 0.45 };
    emit(dim, "cut_mark", centre, vars);
    emit(dim, "cut_shard", centre, vars);
    extra(dim, "cut_glint", centre, vars);
    sound(dim, "cut", centre, 1.1);
  });
}

/** One wave of the storm of small cuts. */
export function barrage(player, dir, range) {
  safe(() => {
    const d = unit(dir);
    const p = at(player.getHeadLocation(), d, Math.min(2.6, range * 0.5));
    emit(player.dimension, "bar_cut", p, dirVars(d));
    extra(player.dimension, "dis_wind", p, dirVars(d));
    sound(player.dimension, "slash", p, 0.8, 1.25);
  });
}

/** Many cuts through one body, faster than they can be counted. */
export function cleave(dim, centre, viewDir, size) {
  safe(() => {
    const s = Math.min(1.8, 0.6 + size * 0.4);
    const vars = { ...dirVars(unit(viewDir)), s, front: size * 0.3 };
    const lean = Math.random() * 180;
    for (let wave = 0; wave < 3; wave++) after(wave, () => emit(dim, "cleave_cut", centre, { ...vars, a: lean + wave * 60 }));
    later(3, () => {
      emit(dim, "cut_mark", centre, { ...vars, tilt: lean, s: s * 1.4 });
      emit(dim, "cut_shard", centre, vars);
      emit(dim, "cut_glint", centre, { ...vars, s: s * 1.8 });
    });
    sound(dim, "cleave", centre, 1.1);
    shake(dim, centre, 7, 0.16, 0.2);
  });
}

const WEB_WAVES = 3;
export function spiderweb(player, radius) {
  safe(() => {
    const dim = player.dimension;
    const floor = floorUnder(dim, player.location) ?? { at: up(player.location, 0.05), tint: dustTint() };
    emit(dim, "web_ground", floor.at, { s: radius });
    for (let wave = 1; wave <= WEB_WAVES; wave++) {
      const edge = (radius * wave) / WEB_WAVES;
      later(wave * LOOP.fast, () => {
        emit(dim, "web_cut", floor.at, { s: edge });
        extra(dim, "chips", floor.at, { ...floor.tint, s: edge * 1.7, share: 0.5 });
      });
    }
    later(WEB_WAVES * LOOP.fast, () => extra(dim, "ground_dust", floor.at, { ...floor.tint, s: radius }));
    sound(dim, "spiderweb", floor.at, 1.2);
    shake(dim, floor.at, 12, 0.22, 0.3);
  });
}

/** Fire gathers and is drawn out into an arrow. @param {number} ratio 0 to 1 */
export function fugaCharge(player, ratio) {
  safe(() => {
    const dim = player.dimension;
    const s = Math.min(1, Math.max(0, ratio));
    const d = unit(player.getViewDirection());
    const p = hand(player, 1.1, 0.38, 0.3);
    if (every(player, "fugaSound", 60)) sound(dim, "fuga_charge", p, 1);
    emit(dim, "fuga_core", p, { s, f: frame() });
    emit(dim, "fuga_line", at(p, d, 0.1 + 0.5 * s), { ...dirVars(d), s, f: frame() });
    if (every(player, "fugaGather", 4)) emit(dim, "fuga_gather", p);
    if (frame() % 2) extra(dim, "fuga_flame", up(p, 0.06), { s: 0.8 + s });
  });
}

export function fugaRelease(player, dir) {
  safe(() => {
    const d = unit(dir);
    const p = hand(player, 1.3, 0.2, 0.2);
    emit(player.dimension, "fuga_flash", p, { s: 0.9 });
    emit(player.dimension, "fuga_muzzle", p, dirVars(d));
    sound(player.dimension, "fuga_release", p, 1.4);
    shake(player.dimension, p, 5, 0.24, 0.25);
  });
}

export function fugaBlast(dim, point, radius) {
  safe(() => {
    const s = radius / 6;
    emit(dim, "fuga_flash", point, { s: 2.6 * s });
    emit(dim, "fuga_burst", point);
    emit(dim, "fuga_ring", point);
    emit(dim, "fuga_spark", point);
    const floor = floorUnder(dim, point, 4);
    if (floor) {
      emit(dim, "fuga_wave", floor.at);
      emit(dim, "fuga_crack", floor.at);
      emit(dim, "chips", floor.at, { ...floor.tint, s: 2.4, share: 0.5 });
      later(2, () => emit(dim, "fuga_pillar", floor.at));
    }
    later(3, () => extra(dim, "fuga_smoke", point));
    later(6, () => extra(dim, "fuga_ember", point));
    sound(dim, "fuga_blast", point, 2.8);
    shake(dim, point, 24, 0.5, 0.5);
  });
}

// ---------------------------------------------------------------- Boogie Woogie

export function clap(player) {
  safe(() => {
    const p = hand(player, 0.9, 0, 0.34);
    emit(player.dimension, "clap_burst", p);
    emit(player.dimension, "clap_ring", p, dirVars(unit(player.getViewDirection())));
    sound(player.dimension, "clap", p, 1.2);
    shake(player.dimension, p, 3, 0.08, 0.1);
  });
}

/** Both places flash at once, with streaks crossing between them. @param {Dimension} dim @param {Vector3} from @param {Vector3} to feet */
export function swap(dim, from, to) {
  safe(() => {
    const far = dist(from, to);
    const flight = 0.16; // seconds
    for (const [a, b] of [[from, to], [to, from]]) {
      const middle = up(a, 1);
      emit(dim, "swap_column", middle, { front: 0.5 });
      emit(dim, "swap_ring", up(a, 0.1));
      extra(dim, "swap_glint", middle);
      if (far > 1.5) emit(dim, "swap_streak", middle, { ...dirVars(unit(between(a, b))), speed: far / flight, life: flight });
    }
    sound(dim, "swap", from, 0.8);
    sound(dim, "swap", to, 0.8, 1.12);
  });
}

/** It looked behind itself. There was nothing there. */
export function fooled(dim, headLoc) {
  safe(() => emit(dim, "fooled", up(headLoc, 0.45)));
}

export function pebbleThrow(player) {
  safe(() => sound(player.dimension, "pebble", hand(player, 0.8, 0.4), 0.7));
}

export function pebbleGone(dim, loc) {
  safe(() => {
    emit(dim, "pebble_pop", up(loc, 0.1));
    sound(dim, "pebble", loc, 0.4, 0.8);
  });
}

// ---------------------------------------------------------------- movement and hits

export function dash(player, dir) {
  safe(() => {
    const dim = player.dimension;
    const d = unit({ x: dir.x, y: 0, z: dir.z });
    const feet = up(player.location, 0.1);
    const ground = groundUnder(player);
    if (ground) {
      const vars = { ...dirVars(d), ...dustTint(ground) };
      emit(dim, "dash_dust", feet, vars);
      extra(dim, "dash_grit", feet, vars);
    }
    extra(dim, "dash_ring", up(feet, 0.85), dirVars(d));
    later(1, () => player.isValid && emit(dim, "dash_streak", up(player.location, 0.95), dirVars({ x: -d.x, y: 0.02, z: -d.z })));
    sound(dim, "dash", feet, 0.8);
  });
}

export function warp(dim, from, to) {
  safe(() => {
    const a = up(from, 1);
    const b = up(to, 1);
    emit(dim, "blue_column", a, { front: 0.5 });
    extra(dim, "blue_glint", a);
    sound(dim, "warp", b, 0.9);
    later(2, () => {
      emit(dim, "blue_column", b, { front: 0.5 });
      emit(dim, "blue_step", up(to, 0.1));
      extra(dim, "blue_glint", b);
    });
  });
}

export function hit(dim, loc) {
  safe(() => {
    extra(dim, "hit_flash", loc, { front: 0.4 });
    emit(dim, "hit_spark", loc, { front: 0.4 });
    sound(dim, "hit", loc, 0.7);
  });
}

// ---------------------------------------------------------------- Black Flash and the zone (the only black and crimson)

const TRAIL_TICKS = 14; // sparks cling to the target this long while it flies

/**
 * The light goes out around one white point, then space tears, then the blow goes through.
 * @param {Player} attacker @param {Vector3} loc @param {Vector3} dir @param {number} [chain] @param {Entity} [target] whoever is still standing
 */
export function blackFlash(attacker, loc, dir, chain = 1, target) {
  system.run(() =>
    safe(() => {
      if (!attacker.isValid) return;
      const dim = attacker.dimension;
      const d = unit(dir);
      const s = Math.min(1.45, 0.94 + 0.08 * Math.max(1, chain));
      const vars = { ...dirVars(d), s };
      const near = { ...vars, front: 0.45 };
      emit(dim, "bf_dark", at(loc, d, 0.5), vars);
      emit(dim, "bf_flare", loc, near);
      blink(attacker);
      sound(dim, "black_flash", loc, 1.8, Math.min(1.12, 0.98 + 0.02 * chain));
      later(1, () => {
        emit(dim, "bf_storm", loc, near);
        emit(dim, "bf_bolt", loc, vars);
        emit(dim, "bf_ring", loc, vars);
        shake(dim, loc, 9, 0.45, 0.24);
      });
      later(2, () => {
        emit(dim, "bf_storm", at(loc, d, 0.9), { ...vars, s: s * 1.25 });
        emit(dim, "bf_flare", at(loc, d, 0.9), { ...vars, s: s * 0.7 });
        emit(dim, "bf_lance", loc, vars);
        emit(dim, "bf_shard", loc, vars);
        breakGround(dim, loc, s, "bf_crack", 0.55);
      });
      later(4, () => {
        emit(dim, "bf_ember", loc, vars);
        extra(dim, "bf_smoke", at(loc, d, 0.5), vars);
      });
      later(7, () => attacker.isValid && emit(dim, "zone_ring", up(attacker.location, 0.1)));
      for (let tick = 3; tick <= TRAIL_TICKS; tick += 2) {
        later(tick, () => target?.isValid && emit(dim, "bf_trail", up(target.location, 0.7)));
      }
    }),
  );
}

/** Almost: a few sparks jump, nothing more. May be reached from a before-event. */
export function flashNear(attacker, loc) {
  system.run(() =>
    safe(() => {
      if (!attacker.isValid) return;
      emit(attacker.dimension, "bf_near", loc, { front: 0.4 });
      sound(attacker.dimension, "flash_near", loc, 0.5);
    }),
  );
}

/** Black fire at the feet for everyone to see; lightning at the fist, which is what the player sees of it. */
export function zoneAura(player) {
  safe(() => {
    const dim = player.dimension;
    if (every(player, "zoneFlame", 6)) emit(dim, "zone_flame", up(player.location, 0.05));
    if (every(player, "zoneFist", 7)) emit(dim, "zone_arc", hand(player, 0.85, Math.random() < 0.7 ? 0.42 : -0.42, 0.42), { s: 0.45 });
    if (every(player, "zoneArc", 9)) extra(dim, "zone_arc", up(player.location, 0.5 + Math.random() * 0.8), { s: 1 });
    if (every(player, "zoneEmber", 10)) extra(dim, "zone_ember", up(player.location, 0.1));
    if (every(player, "zoneBeat", 22)) soundTo(player, "zone_beat", 0.4);
  });
}

export function zoneEnd(player) {
  safe(() => {
    emit(player.dimension, "zone_end", up(player.location, 0.95));
    soundTo(player, "zone_end", 0.6);
  });
}

// ---------------------------------------------------------------- curses

/** @param {number} [size] 1 = a Flyhead */
export function curseSpawn(dim, loc, size = 1) {
  safe(() => {
    const c = up(loc, 0.4 * size);
    emit(dim, "curse_gather", c, { s: size });
    extra(dim, "curse_wisp", c, { s: size });
    later(7, () => emit(dim, "curse_eyes", c));
    later(11, () => emit(dim, "curse_burst", c, { s: size * 0.8 }));
    sound(dim, "curse_spawn", c, 0.7, 1.15 - 0.15 * size);
  });
}

/** @param {number} [size] 1 = a Flyhead */
export function exorcise(dim, loc, size = 1) {
  safe(() => {
    const c = up(loc, 0.35 * size);
    emit(dim, "curse_burst", c, { s: size });
    emit(dim, "exorcise_ash", c, { s: size });
    extra(dim, "exorcise_wisp", c, { s: size });
    later(5, () => emit(dim, "exorcise_spark", up(c, 0.3), { s: size }));
    sound(dim, "exorcise", c, 1.25, 1.1 - 0.1 * size);
  });
}

/** A Lurker breaks out of its hiding place. */
export function lurkerBurst(dim, loc) {
  safe(() => {
    breakGround(dim, up(loc, 0.3), 1.3);
    emit(dim, "curse_burst", up(loc, 0.5), { s: 1.3 });
    sound(dim, "lurker_burst", loc, 1.4);
    shake(dim, loc, 6, 0.14, 0.2);
  });
}

/** Bubbles in the throat; called every few ticks while it winds up. @param {Vector3} mouth */
export function acidGulp(dim, mouth) {
  safe(() => emit(dim, "acid_bubble", mouth, { s: 0.4 }));
}

export function acidGulpSound(dim, mouth) {
  sound(dim, "acid_gulp", mouth, 1);
}

export function acidSpit(dim, mouth, dir) {
  safe(() => {
    const vars = dirVars(unit(dir));
    emit(dim, "acid_muzzle", mouth);
    emit(dim, "acid_spray", mouth, vars);
    sound(dim, "acid_spit", mouth, 1);
  });
}

/** Hit in the middle of a gulp, it swallows its own acid. */
export function acidChoke(dim, mouth) {
  safe(() => {
    emit(dim, "acid_splash", mouth);
    emit(dim, "acid_drop", mouth);
    sound(dim, "acid_splash", mouth, 0.8, 1.2);
  });
}

export function acidSplash(dim, loc) {
  safe(() => {
    emit(dim, "acid_splash", up(loc, 0.35));
    emit(dim, "acid_drop", up(loc, 0.15));
    const floor = floorUnder(dim, loc, 2);
    if (floor) emit(dim, "acid_ring", floor.at);
    extra(dim, "acid_steam", up(loc, 0.3), { s: 1 });
    sound(dim, "acid_splash", loc, 0.9);
  });
}

/** A puddle at work; called about twice a second. */
export function acidSimmer(dim, loc) {
  safe(() => {
    extra(dim, "acid_bubble", up(loc, 0.08), { s: 1.3 });
    if (Math.random() < 0.4) extra(dim, "acid_steam", up(loc, 0.1), { s: 1.2 });
  });
}

/** Somebody is standing in it. */
export function acidBurn(dim, loc) {
  safe(() => {
    emit(dim, "acid_steam", up(loc, 0.15), { s: 0.8 });
    sound(dim, "acid_sizzle", loc, 0.5);
  });
}

// ---------------------------------------------------------------- rewards

export function gradeUp(player) {
  safe(() => {
    const dim = player.dimension;
    emit(dim, "grade_ring", up(player.location, 0.15));
    emit(dim, "grade_fleck", up(player.location, 0.1));
    extra(dim, "grade_wisp", up(player.location, 0.2));
    later(10, () => {
      if (!player.isValid) return;
      emit(dim, "grade_star", up(player.location, 2.5));
      extra(dim, "grade_ring", up(player.location, 0.9));
    });
    sound(dim, "grade_up", player.location, 0.9);
  });
}

export function denied(player) {
  safe(() => {
    if (!every(player, "denied", 6)) return;
    emit(player.dimension, "denied", hand(player, 1, 0.4));
    soundTo(player, "denied", 0.5);
  });
}

/**
 * Every particle and sound of the moves. Each move reads anticipation -> action -> residue.
 * Particles are sent per viewer, so each player's own particle setting and distance decide what they get.
 * Every export is safe to call at any time: nothing here throws.
 */
import { CameraShakeType, MolangVariableMap, system } from "@minecraft/server";
import { DEFAULT_PARTICLES, PARTICLE_LEVELS } from "./config.js";
import { getState } from "./state.js";

/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("@minecraft/server").Player} Player */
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

const at = (a, d, k = 1) => ({ x: a.x + d.x * k, y: a.y + d.y * k, z: a.z + d.z * k });
const up = (a, y) => ({ x: a.x, y: a.y + y, z: a.z });
const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
const unit = (d) => {
  const l = Math.hypot(d.x, d.y, d.z);
  return l > 1e-4 ? { x: d.x / l, y: d.y / l, z: d.z / l } : { x: 0, y: 1, z: 0 };
};
const dirVars = (d) => ({ dx: d.x, dy: d.y, dz: d.z });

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

/** @param {Dimension} dim @param {string} id without namespace @param {Vector3} loc @param {Record<string, number>} [vars] @param {boolean} [secondary] */
function emit(dim, id, loc, vars, secondary = false) {
  if (secondary && busy()) return;
  for (const { player, loc: eye, level } of viewers(dim)) {
    if (secondary && level.mult < 0.5) continue; // Low drops decoration first
    if (dist(eye, loc) > level.view) continue;
    safe(() => player.spawnParticle(`jjk:${id}`, loc, molang(level.mult, vars)));
  }
}
const extra = (dim, id, loc, vars) => emit(dim, id, loc, vars, true);

/**
 * Send one particle effect to everyone near enough, scaled by their own setting.
 * @param {Dimension} dim @param {string} particleId full id @param {Vector3} loc @param {Record<string, number>} [vars]
 */
export function send(dim, particleId, loc, vars) {
  safe(() => emit(dim, particleId.replace(/^jjk:/, ""), loc, vars));
}

const vary = (pitch, spread = 0.06) => pitch * (1 + (Math.random() * 2 - 1) * spread);
function sound(dim, id, loc, volume = 1, pitch = 1) {
  safe(() => dim.playSound(`jjk.${id}`, loc, { volume, pitch: vary(pitch) }));
}
function soundTo(player, id, volume = 1, pitch = 1, spread = 0.03) {
  safe(() => player.playSound(`jjk.${id}`, { volume, pitch: vary(pitch, spread) }));
}

/** Tiny camera nudge, fading with distance. Never on Low. */
function shake(dim, loc, radius, intensity, duration) {
  for (const { player, loc: eye, level } of viewers(dim)) {
    const near = 1 - dist(eye, loc) / radius;
    if (near <= 0 || level.mult < 0.5) continue;
    safe(() => player.camera.addShake({ type: CameraShakeType.Rotational, intensity: Math.max(0.01, intensity * near), duration }));
  }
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

// ---------------------------------------------------------------- Limitless

export function blueCast(player, point) {
  safe(() => {
    const dim = player.dimension;
    emit(dim, "blue_gather", point);
    extra(dim, "blue_ring", point);
    sound(dim, "blue_cast", point, 1);
  });
}

/** @param {number} ratio 0 at the start of the pull, 1 at its end */
export function blueTick(dim, point, ratio) {
  safe(() => {
    const s = 0.55 + 0.6 * Math.min(1, Math.max(0, ratio) * 1.6);
    emit(dim, "blue_spiral", point, { s, a: (system.currentTick * 5) % 360 });
    emit(dim, "blue_core", point, { s });
    extra(dim, "blue_streak", point);
    if (Math.random() < 0.2) extra(dim, "blue_ring", point);
  });
}

export function blueCollapse(dim, point) {
  safe(() => {
    emit(dim, "blue_collapse", point);
    emit(dim, "blue_implode", point);
    later(4, () => extra(dim, "blue_residue", point));
    sound(dim, "blue_collapse", point, 1);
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
    emit(player.dimension, "red_muzzle", p, dirVars(d));
    emit(player.dimension, "red_streak", at(p, d, 0.6), dirVars(d));
    sound(player.dimension, "red_release", p, 1);
  });
}

export function redImpact(dim, point) {
  safe(() => {
    emit(dim, "red_core", point);
    emit(dim, "red_ring", point);
    emit(dim, "red_spark", point);
    extra(dim, "red_ground", point);
    later(2, () => extra(dim, "red_smoke", point));
    sound(dim, "red_impact", point, 1.4);
    shake(dim, point, 10, 0.12, 0.2);
  });
}

/** Two orbs close in from the sides. The last stretch is silent: the beat before the beam. */
export function purpleCharge(player, ratio) {
  safe(() => {
    if (every(player, "purpleSound", 60)) sound(player.dimension, "purple_charge", player.getHeadLocation(), 1);
    if (ratio >= 0.86) return;
    const dim = player.dimension;
    const gap = 0.14 + 0.95 * Math.pow(1 - Math.max(0, ratio), 1.4);
    const vars = { s: 0.5 + Math.max(0, ratio) };
    const blue = hand(player, 1.7, -gap, 0.32);
    const red = hand(player, 1.7, gap, 0.32);
    emit(dim, "purple_blue", blue, vars);
    emit(dim, "purple_red", red, vars);
    extra(dim, "purple_blue_trail", blue);
    extra(dim, "purple_red_trail", red);
  });
}

/** Best called about 6 ticks before purpleBeam: the light goes in, then nothing, then everything. */
export function purpleMerge(player) {
  safe(() => {
    if (!every(player, "purpleMerge", 10)) return;
    const p = hand(player, 1.7, 0, 0.32);
    emit(player.dimension, "purple_dim", p);
    emit(player.dimension, "purple_merge", p);
    emit(player.dimension, "purple_implode", p);
    sound(player.dimension, "purple_merge", p, 0.9);
  });
}

const BEAM_SEGMENT = 3;
export function purpleBeam(dim, from, dir, length) {
  safe(() => {
    const d = unit(dir);
    const count = Math.min(10, Math.max(1, Math.ceil((length - 1.2) / BEAM_SEGMENT)));
    sound(dim, "purple_beam", from, 2);
    shake(dim, from, 14, 0.2, 0.35);
    for (let i = 0; i < count; i++) {
      // starts past the eyes so the caster can still see the crosshair
      const c = at(from, d, 1.2 + BEAM_SEGMENT * (i + 0.5));
      const go = () => {
        emit(dim, "purple_beam", c, dirVars(d));
        emit(dim, "purple_orb", at(c, d, BEAM_SEGMENT / 2));
        later(4, () => extra(dim, "purple_wisp", c));
        if (i === count - 1) {
          emit(dim, "purple_end", at(c, d, BEAM_SEGMENT / 2));
          sound(dim, "purple_end", c, 1.2);
        }
      };
      const wait = Math.floor(i / 2);
      if (wait) later(wait, go);
      else safe(go);
    }
  });
}

export function infinityOn(player) {
  safe(() => {
    emit(player.dimension, "infinity_on", up(player.location, 0.9));
    sound(player.dimension, "infinity_on", player.location, 0.7);
  });
}

export function infinityOff(player) {
  safe(() => {
    emit(player.dimension, "infinity_off", up(player.location, 0.9));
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
      emit(dim, "infinity_touch", p);
      emit(dim, "infinity_ripple", p, { ...vars, s: 0.6 });
      later(3, () => emit(dim, "infinity_ripple", p, { ...vars, s: 0.85 }));
      later(6, () => extra(dim, "infinity_ripple", p, { ...vars, s: 1.1 }));
      sound(dim, "infinity_block", p, 0.9);
    }),
  );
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
    later(1, () => player.isValid && emit(dim, "dash_streak", up(player.location, 0.95), dirVars({ x: -d.x, y: 0.02, z: -d.z })));
    sound(dim, "dash", feet, 0.8);
  });
}

export function warp(dim, from, to) {
  safe(() => {
    const a = up(from, 1);
    const b = up(to, 1);
    emit(dim, "blue_implode", a);
    extra(dim, "blue_residue", a);
    sound(dim, "warp", b, 0.9);
    later(2, () => {
      emit(dim, "blue_pop", b);
      extra(dim, "blue_residue", b);
    });
  });
}

export function hit(dim, loc) {
  safe(() => {
    emit(dim, "hit_spark", loc);
    sound(dim, "hit", loc, 0.7);
  });
}

// ---------------------------------------------------------------- Black Flash and the zone (the only black and crimson)

export function blackFlash(attacker, loc, dir, chain = 1) {
  system.run(() =>
    safe(() => {
      if (!attacker.isValid) return;
      const dim = attacker.dimension;
      const d = unit(dir);
      const vars = { ...dirVars(d), s: Math.min(1.5, 0.92 + 0.08 * Math.max(1, chain)) };
      // one hairline, a skipped breath (the sound has the same gap), then the crack
      emit(dim, "bf_line", loc, vars);
      sound(dim, "black_flash", loc, 1.6, Math.min(1.12, 0.98 + 0.02 * chain));
      later(2, () => {
        emit(dim, "bf_core", loc, vars);
        emit(dim, "bf_bolt", loc, vars);
        emit(dim, "bf_lance", loc, vars);
        shake(dim, loc, 7, 0.28, 0.18);
      });
      later(4, () => emit(dim, "bf_ember", loc, vars));
    }),
  );
}

export function zoneAura(player) {
  safe(() => {
    if (every(player, "zoneArc", 6)) emit(player.dimension, "zone_arc", up(player.location, 0.75));
    if (every(player, "zoneEmber", 10)) extra(player.dimension, "zone_ember", up(player.location, 0.1));
    if (every(player, "zoneBeat", 22)) soundTo(player, "zone_beat", 0.4);
  });
}

export function zoneEnd(player) {
  safe(() => {
    emit(player.dimension, "zone_end", up(player.location, 0.95));
    soundTo(player, "zone_end", 0.6);
  });
}

// ---------------------------------------------------------------- curses and rewards

export function curseSpawn(dim, loc) {
  safe(() => {
    const c = up(loc, 0.4);
    emit(dim, "curse_gather", c);
    later(7, () => emit(dim, "curse_eyes", c));
    sound(dim, "curse_spawn", c, 0.7);
  });
}

export function exorcise(dim, loc) {
  safe(() => {
    const c = up(loc, 0.35);
    emit(dim, "exorcise_ash", c);
    extra(dim, "exorcise_puff", c);
    later(5, () => emit(dim, "exorcise_spark", up(c, 0.3)));
    sound(dim, "exorcise", c, 0.9);
  });
}

export function gradeUp(player) {
  safe(() => {
    const dim = player.dimension;
    emit(dim, "grade_ring", up(player.location, 0.15));
    emit(dim, "grade_fleck", up(player.location, 0.1));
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

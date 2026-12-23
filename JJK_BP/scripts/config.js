/**
 * Every tunable number in the add-on lives here (design doc, section 10).
 * Times are in ticks unless the name says otherwise: 20 ticks = 1 second.
 * Damage is in HP: 2 HP = 1 heart.
 */
export const VERSION = "0.1.0";

/** Highest first is NOT assumed anywhere: index 0 is the starting grade. */
export const GRADES = [
  { id: "4", xp: 0, maxCe: 100, output: 1.0 },
  { id: "3", xp: 100, maxCe: 150, output: 1.15 },
  { id: "2", xp: 350, maxCe: 225, output: 1.3 },
  { id: "1", xp: 900, maxCe: 325, output: 1.5 },
  { id: "special", xp: 2000, maxCe: 450, output: 1.75 },
];

export const CE = {
  regenPerSecond: 0.02, // share of max CE
  lowWarning: 0.2, // HUD turns to its "low" colour under this share
};

/** gradeIndex = first grade that may use the move. */
export const MOVES = {
  blue: {
    item: "jjk:blue", gradeIndex: 0, ce: 15, cooldown: 120,
    distance: 8, radius: 7, duration: 24, pull: 0.55, damage: 4,
    warpRange: 8, // sneak variant: warp to the point
  },
  red: {
    item: "jjk:red", gradeIndex: 1, ce: 25, cooldown: 160,
    range: 16, windup: 6, radius: 3.5, damage: 10, knockback: 3.2, lift: 0.55,
  },
  infinity: {
    item: "jjk:infinity", gradeIndex: 2, cePerSecond: 4, cooldown: 20,
    pushRadius: 2.6, push: 0.45, projectileRadius: 4,
  },
  purple: {
    item: "jjk:hollow_purple", gradeIndex: 3, ce: 60, cooldown: 600,
    charge: 30, range: 24, width: 1.6, damage: 30,
  },
};
export const MOVE_ORDER = ["blue", "red", "infinity", "purple"];
export const HANDBOOK_ITEM = "jjk:handbook";

export const DASH = { ce: 5, cooldown: 30, force: 2.1, lift: 0.18 };

export const BLACK_FLASH = {
  window: [10, 12],
  zoneWindow: [9, 13],
  multiplier: 2.5,
  ce: 5,
  zoneTicks: 400,
  zoneBonus: 0.15,
  chainResetTicks: 100,
  pingLeniency: 0, // add 1 for high-ping multiplayer
};

export const PVP = { scale: 0.5, cap: 16 };

export const CURSES = {
  "jjk:flyhead": { gradeId: "4", xp: 5 },
};

/** Spawn director: keeps the dark reliably dangerous without flooding a phone. */
export const SPAWN = {
  checkEvery: 100,
  capNearPlayer: 10,
  countRadius: 48,
  minDistance: 14,
  maxDistance: 28,
  maxLight: 7,
  swarm: [2, 4],
  chance: 0.35,
  attempts: 6,
  spawnRules: "director", // script only; no spawn_rules JSON, so one cap covers everything
};

/** Particle multiplier per player setting; `view` = how far effects are sent to that player. */
export const PARTICLE_LEVELS = {
  low: { mult: 0.35, view: 24, ambience: false },
  medium: { mult: 0.7, view: 36, ambience: true },
  high: { mult: 1, view: 48, ambience: true },
};
export const DEFAULT_PARTICLES = "medium";

export const LOOP = {
  fast: 2, // active technique effects only, idle when nothing is active
  hud: 5,
  regen: 10,
  ambience: 40,
};

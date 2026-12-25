/**
 * Every tunable number in the add-on lives here (design doc, section 10).
 * Times are in ticks unless the name says otherwise: 20 ticks = 1 second.
 * Damage is in HP: 2 HP = 1 heart.
 */
export const VERSION = "0.2.0";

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

/**
 * gradeIndex = first grade that may use the move.
 * Every technique has four moves and unlocks one per grade.
 */
export const MOVES = {
  // Limitless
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
    item: "jjk:infinity", gradeIndex: 2, ce: 0, cePerSecond: 4, cooldown: 20,
    slowRadius: 6, // enemies start to slow down here
    holdDistance: 2.2, // and never get closer than this
    projectileRadius: 10, projectileHold: 1.8,
    ease: 0.3, // share of the remaining distance covered per tick: smaller = heavier air
    holdTicks: 100, // a stopped projectile hangs this long, then drops
    maxHeld: 16,
  },
  purple: {
    item: "jjk:hollow_purple", gradeIndex: 3, ce: 60, cooldown: 600,
    charge: 30, range: 24, width: 1.6, speed: 3, damage: 30,
  },
  // Shrine
  dismantle: {
    item: "jjk:dismantle", gradeIndex: 0, ce: 8, cooldown: 30,
    range: 16, speed: 4, width: 1.5, damage: 6,
    barrage: { cuts: 3, every: 10, range: 6, spread: 0.5, damage: 3 }, // sneak variant
  },
  cleave: {
    item: "jjk:cleave", gradeIndex: 1, ce: 20, cooldown: 120,
    reach: 4, damage: 6, share: 0.15, shareCap: 20,
  },
  spiderweb: {
    item: "jjk:spiderweb", gradeIndex: 2, ce: 30, cooldown: 240,
    radius: 6, height: 2.5, damage: 9, slowTicks: 70, slowness: 3,
  },
  fuga: {
    item: "jjk:fuga", gradeIndex: 3, ce: 50, cooldown: 500,
    charge: 30, range: 40, speed: 2.4, radius: 6, damage: 32, knockback: 1.8, lift: 0.5, burnSeconds: 5,
  },
  // Boogie Woogie
  clap: { item: "jjk:clap", gradeIndex: 0, ce: 10, cooldown: 60, range: 20 },
  fake_clap: { item: "jjk:fake_clap", gradeIndex: 1, ce: 0, cooldown: 80, radius: 8, flinchTicks: 24 },
  partner_swap: { item: "jjk:partner_swap", gradeIndex: 2, ce: 20, cooldown: 160, range: 20 },
  pebble: { item: "jjk:pebble", gradeIndex: 3, ce: 5, cooldown: 120, power: 1.5, lastsTicks: 200 },
};
/** Moves in unlock order. The first technique is the default, also for saves from before there was a choice. */
export const TECHNIQUES = {
  limitless: ["blue", "red", "infinity", "purple"],
  shrine: ["dismantle", "cleave", "spiderweb", "fuga"],
  boogie_woogie: ["clap", "fake_clap", "partner_swap", "pebble"],
};
export const DEFAULT_TECHNIQUE = "limitless";
export const HANDBOOK_ITEM = "jjk:handbook";

export const DASH = { ce: 5, cooldown: 30, force: 2.1, lift: 0.18 };

/**
 * A Black Flash is two quick hits, a held breath, then the blow. The right length of the breath hides somewhere in
 * `beat`, and moves after every Black Flash and every `beatTicks`, so nobody can do it on command. Even tapping, at any speed, never lands one.
 */
export const BLACK_FLASH = {
  quick: [3, 9], // ticks between the two quick hits; the pair must stand alone, so mashing does not count
  beat: [12, 17], // the window opens at one of these
  beatTicks: 300, // a beat nobody finds moves on its own after this long
  width: 1, // ticks the window stays open
  zoneWidth: 2,
  boogieWidth: 1, // Boogie Woogie's perk: this much wider
  near: 1, // off by this much: a crackle to feel your way by, no extra damage
  multiplier: 2.5,
  ce: 5,
  zoneTicks: 400,
  zoneBonus: 0.15,
  chainResetTicks: 70,
  pingLeniency: 0, // add 1 for high-ping multiplayer
  holdTicks: 2, // the target hangs for a moment before it flies
  knockback: 2.4,
  lift: 0.42,
};

export const PVP = { scale: 0.5, cap: 16 };

/**
 * size scales the effects around it: 1 = a Flyhead. weight = how much of SPAWN.capNearPlayer one takes up.
 * grip = how much of a pull or a push gets through to it: 1 all of it, 0 nothing.
 */
export const CURSES = {
  "jjk:flyhead": { gradeId: "4", xp: 5, size: 1, weight: 1, grip: 1 },
  "jjk:lurker": { gradeId: "3", xp: 12, size: 1.7, weight: 1, grip: 1 },
  "jjk:mimic": { gradeId: "2", xp: 30, size: 1.6, weight: 2, grip: 0.8 },
  "jjk:slit_woman": { gradeId: "1", xp: 80, size: 2, weight: 5, grip: 0.7 },
  "jjk:latchkey": { gradeId: "1", xp: 80, size: 2.8, weight: 5, grip: 0.35 },
  "jjk:ganesha": { gradeId: "special", xp: 250, size: 4, weight: 10, grip: 0.1 },
};

/**
 * Parts of a curse that stand on their own and can be hit: decoys, seals, hands. Their family is curse_part instead of curse:
 * moves hit them, but they count for no cap, no journal and no XP, and nothing can push them around.
 */
export const CURSE_PARTS = ["jjk:mimic_shell", "jjk:ganesha_seal"];

/** Flyhead spit. How often it spits is in entities/flyhead.json. */
export const ACID = {
  windup: 14, // ticks from the first gulp to the spit; the animation in flyhead.animation.json is built around it
  lock: 4, // for the last ticks of those it no longer turns with its target
  minRange: 2, // closer than this it bites
  range: 14,
  gap: 40, // rest between two spits at the same player, however many Flyheads there are
  speed: 0.85, // blocks per tick: slow enough to step aside
  slowTicks: 40, // the damage of a hit is in entities/acid_spit.json
  maxPuddles: 6, // per world; the oldest dries up first
  puddleTicks: 60, // same as the timer in entities/acid_puddle.json
  chokeDamage: 2, // hit it while it gulps and it swallows its own acid
};

// <flyhead>
/** The swarm: how Flyheads take turns. */
export const FLYHEAD = {};
// </flyhead>

// <lurker>
/** The pack: how Lurkers share the work. */
export const LURKER = {};
// </lurker>

// <mimic>
export const MIMIC = {};
// </mimic>

// <slit_woman>
export const SLIT_WOMAN = {};
// </slit_woman>

// <latchkey>
export const LATCHKEY = {};
// </latchkey>

// <ganesha>
export const GANESHA = {};
// </ganesha>

// <tools>
/**
 * Cursed tools: what the stronger curses leave behind. They need no technique and never break.
 * again = the chance to get another one after the first, which is certain.
 */
export const TOOLS = {
  shears: { item: "jjk:tool_shears", again: 0.25 }, // the Slit-Mouthed Woman
  spare_key: { item: "jjk:tool_spare_key", again: 0.25 }, // the Latchkey
  tusk: { item: "jjk:tool_tusk", again: 0.5 }, // Ganesha
};
// </tools>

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
  /**
   * Curses that come alone in place of a swarm, tried in this order. chance = share of the gatherings, grade = only near
   * players of this gradeIndex or higher, cap = how many near one player, rest = ticks before the next one comes to that player.
   * A gathering happens about every 15 seconds in the dark, while there is room.
   */
  kinds: {
    "jjk:ganesha": { chance: 0.02, grade: 3, cap: 1, rest: 24000 },
    "jjk:slit_woman": { chance: 0.06, grade: 2, cap: 1, rest: 8000 },
    "jjk:latchkey": { chance: 0.06, grade: 2, cap: 1, rest: 8000 },
    "jjk:mimic": { chance: 0.12, grade: 1, cap: 1, rest: 3000 },
    "jjk:lurker": { chance: 0.3, grade: 1, cap: 3, rest: 0 },
  },
};

/** Particle multiplier per player setting; `view` = how far effects are sent to that player. */
export const PARTICLE_LEVELS = {
  low: { mult: 0.35, view: 24, ambience: false },
  medium: { mult: 0.7, view: 36, ambience: true },
  high: { mult: 1, view: 48, ambience: true },
};
export const DEFAULT_PARTICLES = "medium";

export const LOOP = {
  held: 1, // only while Infinity is holding something in the air
  fast: 2, // active technique effects only, idle when nothing is active
  hud: 5,
  regen: 10,
  ambience: 40,
};

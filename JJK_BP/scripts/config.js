/**
 * Every tunable number in the add-on lives here (design doc, section 10).
 * Times are in ticks unless the name says otherwise: 20 ticks = 1 second.
 * Damage is in HP: 2 HP = 1 heart.
 */
export const VERSION = "0.6.0";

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
    crowd: 1.5, crowdMost: 6, // what is pulled together hits each other: this much more for every other one, up to a limit
    warpRange: 8, // sneak variant: warp to the point
    arrival: { radius: 2.5, damage: 5, knockback: 1.1, lift: 0.3 }, // for whoever stands where you come out
    maximum: { chant: 24, duration: 80, distance: 10, follow: 0.9, radius: 11, pull: 0.8, every: 10, grind: 2, damage: 12, collapse: 4.5 }, // follow = blocks per tick
  },
  red: {
    item: "jjk:red", gradeIndex: 1, ce: 25, cooldown: 160,
    range: 16, windup: 6, radius: 3.5, damage: 10, knockback: 3.2, lift: 0.55,
    around: { aim: 14, behind: 3.5, side: 4.5, ticks: 14, pull: 2.2, lift: 0.4 }, // sneak variant: round the target and into its back
    maximum: { chant: 24, range: 30, radius: 7, damage: 22, knockback: 5.5, lift: 0.9 },
  },
  infinity: {
    item: "jjk:infinity", gradeIndex: 2, ce: 0, cooldown: 20,
    cePerSecond: 4, cheaper: 1, // and this much less for every grade above the first that has it
    blow: 1, // energy for each point of damage it stops
    auto: { gradeIndex: 3, least: 20, blow: 2, lasts: 100, rest: 300 }, // from this grade on it comes up by itself under a blow: that costs more, does not last and needs a rest
    push: { ce: 20, cooldown: 160, radius: 6, ticks: 16, force: 0.9, crush: 5, every: 10 }, // sneak variant: it widens, and whoever has a wall behind them is crushed
    maximum: { radius: 10, ticks: 36, force: 1.4, crush: 8, every: 10 }, // a body feels no second hit within 10 ticks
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
    maximum: { charge: 56, range: 48, width: 3, speed: 4, damage: 60 },
    unlimited: { ce: 20, near: 2.5, radius: 9, damage: 30, edge: 0.5, knockback: 3, lift: 0.7, self: 6 }, // Red fired into your own Blue goes off in all directions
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
  // Projection Sorcery. How speed builds up is in SPEED.
  frame_run: {
    item: "jjk:frame_run", gradeIndex: 0, ce: 8, cooldown: 14,
    range: 9, aim: 14, past: 2.4, ticks: 5, // past = how far behind the target it ends
    width: 1.5, damage: 4, push: 0.35, lift: 0.15,
    back: { within: 100, far: 34 }, // sneak variant: back to where the last run began, for this long afterwards
    maximum: { runs: 6, every: 10, reach: 12, round: 3.6, damage: 7 }, // a star of runs. round = how far from the target each one ends
  },
  freeze_frame: {
    item: "jjk:freeze_frame", gradeIndex: 1, ce: 18, cooldown: 60,
    reach: 4.5, aim: 24, ticks: 20, again: 40, // again = ticks from its end until the same one can be frozen once more
    crack: 9, // what the blow that breaks the picture adds to its own damage
    kick: { reach: 6, speed: 1.5, far: 15, near: 1.3, crash: 5, radius: 2.6, shards: 6, grip: 0.5 }, // second tap: the picture flies
    maximum: { windup: 20, radius: 11, ticks: 40, playerTicks: 20, damage: 16 },
  },
  missing_frame: {
    item: "jjk:missing_frame", gradeIndex: 2, ce: 16, cooldown: 110,
    ticks: 24, range: 24, behind: 1.9, grace: 10, answered: 50, // answered = cooldown after it worked
    maximum: { ticks: 110, damage: 9, rest: 12 }, // rest = ticks between two answers
  },
  top_speed: {
    item: "jjk:top_speed", gradeIndex: 3, ce: 50, cooldown: 500,
    charge: 24, range: 22, aim: 10, past: 4, ticks: 6, width: 2, damage: 27,
    boom: { radius: 5, damage: 10, edge: 0.5, push: 2.4, lift: 0.5 }, // whoever stood beside its way
    maximum: { charge: 48, range: 34, damage: 56, boom: { radius: 9, damage: 30, edge: 0.5, push: 4, lift: 0.8 } },
  },
  // Ten Shadows. The creatures themselves are in SHADOWS
  shadow_call: {
    item: "jjk:shadow_call", gradeIndex: 0, ce: 14, cooldown: 20,
    most: 3, ticks: 1200, ahead: 3, // most = how many are out at once. The oldest goes when one more comes
    maximum: { ticks: 400 }, // all of them at once
  },
  shadow_hunt: {
    item: "jjk:shadow_hunt", gradeIndex: 1, ce: 16, cooldown: 70,
    aim: 24, tagged: 160, claw: 5, // claw = when nobody is out, the shadow itself strikes
    step: { range: 18, behind: 1.7, ce: 8, cooldown: 60 }, // sneak variant: through the shadows
  },
  shadow_merge: {
    item: "jjk:shadow_merge", gradeIndex: 2, ce: 35, cooldown: 200, ticks: 900,
    maximum: { ticks: 1600 },
  },
  wheel: {
    item: "jjk:wheel_call", gradeIndex: 3, ce: 40, cooldown: 600,
    ticks: 240, step: 0.2, most: 0.6, gap: 10, // each kind of blow is this much weaker after every turn of the wheel
    maximum: { heal: 10 }, // used to everything at once
  },
};

/**
 * The ten, in the order of the list in the Shadow Box. The first two dogs are there from the start, every other one has to be beaten first.
 * bodies = entities, item = the talisman, gradeIndex = from which grade on it accepts the ritual, act = what it does (shikigami.js),
 * hurt = damage to others, wild = damage to you while it is not yours. Ticks count from the first tick of the animation.
 */
export const SHADOWS = {
  dogs: { bodies: ["jjk:dog_white", "jjk:dog_black"], item: "jjk:seal_dogs", gradeIndex: 0, xp: 0 },
  toad: { bodies: ["jjk:toad"], item: "jjk:seal_toad", gradeIndex: 0, xp: 20 },
  rabbits: { bodies: ["jjk:rabbits"], item: "jjk:seal_rabbits", gradeIndex: 0, xp: 20 },
  nue: { bodies: ["jjk:nue"], item: "jjk:seal_nue", gradeIndex: 0, xp: 30 },
  serpent: { bodies: ["jjk:serpent"], item: "jjk:seal_serpent", gradeIndex: 1, xp: 50 },
  deer: { bodies: ["jjk:deer"], item: "jjk:seal_deer", gradeIndex: 1, xp: 50 },
  tiger: { bodies: ["jjk:tiger"], item: "jjk:seal_tiger", gradeIndex: 2, xp: 90 },
  ox: { bodies: ["jjk:ox"], item: "jjk:seal_ox", gradeIndex: 2, xp: 90 },
  elephant: { bodies: ["jjk:elephant"], item: "jjk:seal_elephant", gradeIndex: 2, xp: 120 },
  mahoraga: { bodies: ["jjk:mahoraga"], item: "jjk:seal_mahoraga", gradeIndex: 3, xp: 400 },
};
/** Talismans side by side in one row of the inventory, in any order, make one of these. Nine in a row: everybody comes. */
export const MERGED = {
  abyss: { body: "jjk:abyss", from: ["toad", "nue"] },
  tidal_bull: { body: "jjk:tidal_bull", from: ["ox", "elephant"] },
  agito: { body: "jjk:agito", from: ["nue", "serpent", "deer", "tiger"] },
};
export const SHADOW = {
  rest: 1200, // ticks until a fallen one can be called again
  breath: 90, wildBreath: 70, // between two acts of its own accord
  sight: 14, ring: { ticks: 3000, reach: 36, ahead: 7 }, // the ritual: time to win, and how far you may go
  adapt: { step: 0.12, most: 0.6, gap: 10 }, // Mahoraga gets used to every kind of blow
  acts: {
    "jjk:dog_white": { act: "pounce", length: 26, range: 7, hurt: 5, wild: 4, radius: 1.7, speed: 0.95 },
    "jjk:dog_black": { act: "pounce", length: 26, range: 7, hurt: 5, wild: 4, radius: 1.7, speed: 0.95 },
    "jjk:totality": { act: "pounce", length: 26, range: 8, hurt: 13, wild: 7, radius: 2.4, speed: 1.1 },
    "jjk:toad": { act: "tongue", length: 26, range: 12, hurt: 4, wild: 3, pull: 1.1, many: 1 },
    "jjk:abyss": { act: "tongue", length: 28, range: 13, hurt: 8, wild: 5, pull: 1.3, many: 7 },
    "jjk:rabbits": { act: "swarm", length: 40, range: 12, hurt: 2, wild: 1.5, radius: 2.2, speed: 0.42 },
    "jjk:nue": { act: "dive", length: 28, range: 16, hurt: 8, wild: 5, radius: 2.6, numb: 30 },
    "jjk:serpent": { act: "erupt", length: 28, range: 16, hurt: 10, wild: 6, radius: 2.2, lift: 0.85 },
    "jjk:deer": { act: "mend", length: 38, range: 10, hurt: 3, wild: 3, radius: 6, heal: 6 },
    "jjk:tiger": { act: "claws", length: 27, range: 5, hurt: 5, wild: 3, reach: 3.6 },
    "jjk:ox": { act: "charge", length: 40, range: 14, hurt: 7, wild: 5, per: 0.9, most: 10, radius: 2, speed: 0.95 },
    "jjk:tidal_bull": { act: "charge", length: 40, range: 15, hurt: 10, wild: 7, per: 1, most: 10, radius: 2.5, speed: 1, wave: 6 },
    "jjk:elephant": { act: "jet", length: 38, range: 12, hurt: 2.5, wild: 1.5, width: 1.7, push: 0.9 },
    "jjk:agito": { act: "bolt", length: 28, range: 6, hurt: 18, wild: 8, radius: 4, heal: 12 },
    "jjk:mahoraga": { act: "sword", length: 34, range: 5.5, hurt: 22, wild: 9, reach: 5.2 },
  },
};
/**
 * Projection Sorcery: every run in a row is faster than the one before. Each step makes runs longer and every blow harder.
 * The price: whoever runs into a wall at speed is frozen themselves.
 */
export const SPEED = { most: 3, lasts: 80, farther: 2, harder: 0.15, stuck: 20 };
/** Moves in unlock order. The first technique is the default, also for saves from before there was a choice. */
export const TECHNIQUES = {
  limitless: ["blue", "red", "infinity", "purple"],
  shrine: ["dismantle", "cleave", "spiderweb", "fuga"],
  boogie_woogie: ["clap", "fake_clap", "partner_swap", "pebble"],
  projection: ["frame_run", "freeze_frame", "missing_frame", "top_speed"],
  ten_shadows: ["shadow_call", "shadow_hunt", "shadow_merge", "wheel"],
};
/**
 * The MAX gauge: it fills in a fight, and once it is full the next move goes out at maximum output.
 */
export const MAXIMUM = {
  item: "jjk:maximum", gradeIndex: 1, full: 100, cooldown: 10,
  dealt: 1.1, // for each point of damage you do
  taken: 2.2, // for each point done to you
  blackFlash: 18,
  most: 20, // no single blow fills more than this
  damage: 1.6, boostTicks: 60, restTicks: 80, // moves without a maximum form of their own simply hit this much harder for this long
};
/**
 * Sneak + MAX at the highest grade. A technique without an entry has no domain.
 * share = how much of all the energy you can hold it needs and takes; burnout = ticks without your technique afterwards.
 */
export const DOMAINS = {
  limitless: {
    gradeIndex: 4, share: 0.6, cooldown: 3600, chant: 30,
    radius: 13, ticks: 300, mobTicks: 200, playerTicks: 100, boost: 1.2, burnout: 600,
  },
  projection: {
    gradeIndex: 4, share: 0.6, cooldown: 3600, chant: 30,
    radius: 13, ticks: 300, boost: 1.2, burnout: 600,
    // every so many ticks: whoever has moved farther than `still` is cut, and the farther, the deeper. Whoever wants out is pulled back
    cut: { every: 12, still: 0.25, damage: 1.5, perBlock: 0.5, most: 4, leash: 0.8 },
  },
  ten_shadows: {
    gradeIndex: 4, share: 0.6, cooldown: 3600, chant: 30,
    radius: 13, ticks: 300, boost: 1.2, burnout: 600,
    // every so many ticks something rises under this many of them. mired = levels of slowness for whoever stands in it
    rise: { every: 24, many: 5, warn: 12, damage: 6, radius: 1.8, lift: 0.5, mired: 2 },
  },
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
/**
 * The swarm: how Flyheads hunt together. Blocks, ticks, degrees and half hearts; speeds in blocks per tick.
 * The clips are built around `dive.windup` and `dive.dizzy`: change those together with dev/tools/make_flyhead.py.
 */
export const FLYHEAD = {
  think: 5, // between two thoughts; what the whole swarm needs is done once for all of them
  settle: 30, // after it came into the world, before it joins in
  notice: 15, // it sees you from here, or
  mates: 12, // one that is this close tells it
  leash: 26, // further away than this you are gone
  look: 10, // between two looks for you while it hunts by itself
  sight: 20, // and while it circles
  // ---- the ring
  ring: { radius: 4.4, loose: 0.7, least: 0.5, height: [2, 2.9], bob: 0.35, drift: 0.8, uneven: 17, speed: 0.24, nudge: 0.13, turn: 34 },
  pair: 70, // two of them hover this far to the left and right of where you look
  swap: { every: [60, 140], hop: 30, over: 0.8, back: 0.25 }, // two neighbours change places, one over the other; now and then the ring turns `back`
  bump: { near: 0.95, push: 0.16, again: 60 },
  slip: { edge: 0.985, chance: 0.5, shift: 30, push: 0.2, again: [50, 120] }, // look straight at one, and it dodges now and then
  startle: { reach: 4, push: 0.2 }, // one is hit, and its neighbours jump
  loose: 8, // nobody steers it for this long after a blow
  flinch: { push: 0.7, lift: 0.25 }, // a Black Flash close by
  thrown: 0.5, // faster than this it was thrown: a technique, not its own wings
  light: { step: 0.8, back: 0.35, most: 5 }, // where it is too bright for them they give way, by this much per look, up to this far
  stream: { pace: 0.235, first: 2.6, gap: 1.3, sway: 0.7, height: 1.7, speed: 0.4, nudge: 0.25 }, // you run faster than `pace`: they come after you in a line
  hole: { peek: 36, round: 1.7, near: 1.7, over: 2.7, keep: 40 }, // most of them have lost sight of you: they wait around the last opening, and take turns to look in
  roof: { high: 5, every: 20 }, // they stay under a ceiling that is lower than this
  patience: 110, // that long without sight of you, and each one looks for its own way in
  stuck: 8, // so do those that ran into a wall in this many thoughts
  free: 60, // and for this long the script leaves them to it
  renew: 60, // the pose of the ring times out after 10 seconds, so it is asked for again
  sink: 0.2, // it lost this much speed upwards between two thoughts: the game pulls at it
  hum: 24, // from one sound of the ring to the next; each one lasts 34 and they overlap
  // ---- dives: one at a time
  dive: {
    windup: [12, 14], // it hangs still and whines; longer when you do not have it on your screen
    lock: 4, // for the last ticks of those it no longer follows you, and the ring on the ground shows where it lands
    speed: 0.62,
    longest: 18,
    from: [2.2, 8.5],
    reach: 0.65, // to the edge of your body
    damage: 2, // the same as its bite in entities/flyhead.json
    push: 0.25,
    lift: 0.12,
    on: 0.3, // after the bite it flies on, and up
    up: 0.24,
    halt: 2.7, // Infinity stops it here
    dizzy: 22,
    rest: 50,
    pause: [0, 0, 84, 66, 54, 46, 38], // between two dives, by the number of Flyheads; the last one counts for more
    crowd: 5, // above this number two may dive,
    apart: 14, // this long after each other,
    sides: 80, // and from sides that lie this far apart
    fair: 0.75, // how often it is one that you can see
  },
  first: 50, // after the ring has formed, before the first dive
  retry: 12,
  jeer: 50, // at most one laugh in this time
  spit: [90, 150], // between two spits out of the ring; the rest is in ACID
  // ---- losses
  burst: { push: 0.42, lift: 0.14, back: [24, 44], calm: [50, 80], nerve: 0.17, least: 0.6, heal: 0.0006 }, // the ring gathers again smaller and lower, by `nerve` per loss
  flee: { speed: 0.3, far: 17, back: 200 }, // the last one left: it comes back when you have had your back to it for `back`
  alone: 40, // so long without company, and it keeps its distance
};
// </flyhead>

// <lurker>
/** The pack: how Lurkers share the work. Blocks, ticks, degrees and half hearts; speeds in blocks per tick. */
export const LURKER = {
  // ---- noticing you
  wake: 5.4, // a heap bursts open when somebody comes this close; also in entities/lurker.json
  notice: 13, // with others lying near, it calls them when it sees you from here
  call: { ticks: 20, reach: 24, again: 200 }, // a hit breaks it off, and then nobody calls for `again` ticks
  answer: [6, 30], // how long the ones that heard it take to get up
  chase: 28, // further away than this you are gone
  patience: 200, // without a sign of you
  // ---- the pack
  pack: 20, // Lurkers within this of their prey hunt it together
  turned: 70, // the prey has turned this far: the parts are dealt again
  far: 12, // from here on it finds its own way with the goals of the entity file
  face: { near: 6, far: 9, sway: [35, 75], feint: [100, 170], cover: 0.5, dare: 90 }, // cover: how often it feints while another one strikes; dare: nobody has struck for this long, so it does
  flank: { near: 4.8, round: 7.2 }, // where a flanker waits behind you, and how wide it goes round
  stare: { edge: 0.55, ticks: 60, slip: 26 }, // edge: cosine off the crosshair that still counts as looking at it
  alone: { shows: [80, 130], hides: [110, 160], tries: 50 }, // one Lurker plays both parts in turn
  speed: { stalk: 0.13, unseen: 0.24, circle: 0.12, back: 0.2, slip: 0.26 },
  light: 9, // it goes nowhere brighter, and leaves you alone in there
  sulk: { after: 700, ticks: 500 }, // you stay in the light for this long, and it gives up for that long
  // ---- strikes: one at a time, and two at once only below half of your health
  gap: [30, 18], // from where one strike has ended until the next may begin: as a rule, and below half
  avenge: 12, // you hit one of them: the next strike comes this soon, from another one
  apart: 24, // never two leaps closer together than this
  pounce: { damage: 5, behind: 6, least: 2.4, most: 7.2, tell: 14, after: 9, late: 7, opening: 22, push: 0.45, lift: 0.28 }, // after: the rest of the tell when the burst was the first part
  claw: { reach: 2.7, leave: 4.2, ticks: 24 }, // damage and swing are in the entity file
  feint: { tell: 8, hop: 0.34, ticks: 22 },
  burrow: { dig: 16, speed: 0.21, far: 12, least: 3, again: 320, radius: 1.5, tell: 16, damage: 5, push: 0.25, lift: 0.5, opening: 26, topple: 30 },
  flee: { below: 0.35, back: [22, 50], far: 7, heal: 6, lie: 70, again: 110, weary: 0.6, forGood: 0.5 }, // back: it backs off until it is `far` away, at least and at most this long; forGood: how often the last of a pack, below `weary` of its health, does not come back
  stagger: 16,
  learn: 2, // the same answer this often, and it has learned
  // ---- arriving
  company: [0.45, 0.35], // a second one with the first, and a third with the second
  beds: 9, // that far apart
};
// </lurker>

// <mimic>
/**
 * The Mimic. Blocks, ticks, half hearts. Moments called `hit` are where the clip has the jaws shut (dev/tools/make_mimic.py), so they move together
 * with it and with the timers in JJK_BP/entities/mimic.json.
 */
export const MIMIC = {
  health: 50, // as in the entity file
  /** The plain bite of the fight (6, tell 11 ticks) is in the entity file. */
  sight: 20,
  /** Comes nearer while nobody looks. `edge`: cosine of the angle off the crosshair that still counts as looking; `shy`: how long it waits after a look. */
  creep: { near: 5, far: 16, every: [100, 180], first: [40, 90], shy: 25, ticks: 6, eyes: 40, edge: 0.35 },
  /** Nobody has looked for so long: the lid comes up by two fingers and it looks out itself. It is shut again the moment somebody turns round. */
  peek: { after: 30 },
  /** Somebody stands close with their back to it: a creak, then the bite. */
  spring: { range: 2.5, back: 0, patience: 20, creak: 12, turn: 24, hit: 14, length: 28, damage: 5, reach: 2.1, arc: 65, push: 0.45, lift: 0.2, rest: 20 },
  /** Somebody opens the chest, or touches it with something that does no more than `tap`: on a phone, touching a creature is hitting it. */
  grip: { tap: 1.5, hit: 2, damage: 5, reach: 4.5, hold: 25, slow: 4, growl: 7, length: 35, rest: 20 },
  /** Found out, or picked out among its copies: upside down on its lid, rocking. The entity file adds half to every blow meanwhile. */
  caught: { land: 6, flail: [10, 34], length: 42, rest: 10 },
  /** It cannot leave an emerald alone. */
  treat: { range: 3, swallow: 10, cough: [18, 74], length: 78, rest: 10, again: 400, purse: 16 },
  tongue: { near: 4, far: 9, width: 1.1, hit: 14, damage: 2, pull: 0.15, lift: 0.28, gap: 1.7, height: 2, rest: 14, every: [90, 150], length: 46, jaws: { hit: 26, ahead: 1.2, radius: 1.5, damage: 5, push: 0.5, lift: 0.25 } },
  /** The shell game: below these shares of its health, once each. `breath`: when the clip has the real one breathe, and how often. */
  game: { below: [0.5, 0.2], split: 6, mix: 32, rounds: 3, bow: 0.8, speed: 0.95, sit: 80, breath: { first: 10, every: 25 }, hunt: 16, behind: [1.5, 2.6] },
  shell: { hit: 3, damage: 2, reach: 3, fall: 5, length: 12 },
  /** Nobody in sight for so long: it walks off, looks round, and is a chest again. */
  leave: { after: 300, walk: 90, notice: 10, patience: 240 },
  /** As bright as this under open sky: it goes. At night the game itself dims the sky to 4. */
  day: { sky: 11, every: 60 },
  /** Real villagers within `near`: it may come as one of them, in the clothes they wear there. */
  village: { near: 24, chance: 0.6 },
  /** What it swallowed, spat out one after another. */
  spoils: {
    count: [2, 4], first: 8, every: 6, toss: [0.12, 0.26],
    finds: [
      { id: "minecraft:bread", weight: 20, amount: [1, 3] },
      { id: "minecraft:arrow", weight: 20, amount: [3, 8] },
      { id: "minecraft:bone", weight: 18, amount: [1, 3] },
      { id: "minecraft:leather", weight: 12, amount: [1, 2] },
      { id: "minecraft:iron_nugget", weight: 12, amount: [3, 7] },
      { id: "minecraft:gold_nugget", weight: 10, amount: [2, 6] },
      { id: "minecraft:emerald", weight: 7, amount: [1, 2] },
      { id: "minecraft:diamond", weight: 1, amount: [1, 1] },
    ],
  },
};
// </mimic>

// <slit_woman>
/** The Slit-Mouthed Woman. Times in ticks (20 = one second), distances in blocks. Times marked (clip) belong to a clip in make_slit_woman.py. */
export const SLIT_WOMAN = {
  // she arrives and walks up to one player
  stage: { least: 18, most: 24, again: { least: 11, most: 17 } }, // where she stands the first time, and when she stands in their way once more
  notice: 28, // without a player of her own (spawn egg) she picks one this close
  look: 80, // how long she only looks before she comes closer
  breath: 30, // the same, every time after that
  askAt: 5,
  stride: { walk: 0.56, run: 1.12 }, // (clip) from one click of her heels to the next
  follow: 40, // further away than this she gives up
  lostFor: 400, // so long without the one she chose, and she goes
  // manners: she does not ask anybody who
  calmFor: 60, // was hurt this short a time ago
  curses: 10, // has another curse this near
  monsters: 5, // or any other monster this near
  wait: 40, // then she looks again after so long
  // the question
  tilt: 20, // (clip) from the tilted head to the pop-up
  silence: 160, // no answer for so long is a no
  unmask: 30, // (clip)
  confused: 120, // how long "so-so" keeps her busy
  doubts: 2, // after so many she shrugs and goes
  letGo: 12, // or when they are this far away by then
  sweets: ["sugar", "cookie", "honey_bottle", "cake", "pumpkin_pie", "sweet_berries", "glow_berries", "honeycomb", "melon_slice", "apple"], // nothing anybody would miss
  sweetXp: 12,
  takes: 17, // (clip) it is in her hand
  taking: 48, // (clip)
  leaving: 90, // walks off for so long, then she fades
  mend: 24, // (clip) her mouth is wrapped up again
  dawn: 60, // so long in daylight after a night
  byDay: 2400, // the same for one who never saw a night (spawn egg)
  // the fight
  reveal: { crack: 6, scream: 11, length: 34 }, // (clip)
  rest: [14, 26], // between two attacks
  hurry: [5, 12], // the same when she is furious
  snip: { start: 3.4, reach: 3, arc: 55, tell: 12, hold: 5, damage: 6, push: 0.35, length: 26, wound: { times: 2, every: 30 }, bleeds: 1 }, // (clip) tell. In the last `hold` ticks she does not turn any more
  step: { least: 3.4, most: 14, rise: 8, apart: 8, behind: 2, tell: 16, width: 1.7, spent: 10, after: 34, again: 170 }, // (clip) apart, tell. rise = also up onto a roof. A blow while she stands behind you breaks it off
  throw: { least: 6, most: 14, tell: 16, width: 1.3, damage: 5, push: 0.4, speed: 0.9, stuck: 18, after: 10, again: 220 }, // (clip) tell
  cuts: { below: 0.4, least: 3, most: 11, tell: 16, count: 3, length: 12, width: 1.7, damage: 5, push: 0.3, after: 44, again: 260 }, // (clip) tell
  stagger: 30, // (clip) a Black Flash: the shears lie on the ground from 7 to 22
};
// </slit_woman>

// <latchkey>
/** The Latchkey, a house that comes to fetch children. Ticks and blocks. The times that a clip is built around say so: change them only together with make_latchkey.py. */
export const LATCHKEY = {
  think: 4,
  /** Within this many blocks it takes an interest in somebody. */
  sight: 24,
  /** The room it needs, wherever it puts itself down. */
  stage: { half: 1, height: 4 },
  /** Still a house. It hears footsteps from `wake` blocks, somebody who sneaks only from `sneaking`; after `patience` it gets up by itself. */
  house: { wake: 9, sneaking: 3, knocks: 3, first: 50, gap: 70, patience: 1400 },
  /** Clip: the windows, when it starts to rise, and when it stands. */
  wake: { windows: [2, 12], rise: 15, length: 48, turn: 4, rest: 14 },
  /** Should the walking of the game get nowhere for `every` ticks, it pulls itself along until the next look. So it does after somebody it cannot see yet, up to `far`. */
  walk: { every: 60, step: 0.8, close: 6, far: 40, pull: 0.17 },
  /** How likely it picks what, of the things that are possible right now. */
  odds: { curfew: 9, slam: 5, reach: 4, cough: 3, tidy: 1 },
  /** Clip: lands after `tell`, the next hand may rise at `again`, home at `length`; the hand can come down from `near` to `far` ahead. */
  slam: { range: 5.6, near: 1.69, far: 5, radius: 1.6, height: 2, tell: 20, again: 24, length: 44, damage: 7, push: 0.45, lift: 0.3, rest: 22, twiceBelow: 0.5 },
  /** Clip: the arm is out at `tell` and home at `length`. It runs along the ground, so whoever is `jump` above it is safe. */
  reach: { least: 2.5, far: 8, start: 0.9, knee: 0.6, width: 1.4, jump: 0.6, step: 2, tell: 20, length: 48, damage: 2, rest: 26, every: 140 },
  /** On the way to the door. Clip: it shuts at `door`, counted from the catch. */
  swallow: { haul: [1, 4], pull: 0.17, lift: 0.2, door: 8, tries: 8, slack: 2.5, near: 4, settle: 2 },
  /** Sitting inside: a bite every second, five at most. `kicks` get you out, and so does this much damage to the house from anybody. */
  inside: { every: 20, bites: 5, damage: 1, kicks: 5, gap: 4, rescue: 12, misses: 2 },
  /** Clip: out they go at once, and it is dazed until `length`. */
  spit: { out: [2.6, 1.9, 3.3], turns: [0, 35, -35, 70, -70, 110, -110, 180], push: 0.25, lift: 0.15, clear: 1.5, length: 44, rest: 8 },
  /** Clip: the three tolls. With the last one it gets dark within `range`; then it goes round behind somebody. */
  curfew: { below: 0.7, every: 600, range: 16, tolls: [18, 34, 50], dark: 80, steps: [53, 56, 59], go: 62, behind: [5, 4.4, 5.6], turns: [0, 20, -20, 40, -40, 65, -65], level: 2 },
  /** Clip: three raps on its own door, and the lights go on again. */
  knock: { raps: [10, 18, 26], light: 31, length: 38, turn: 30 },
  /** Clip: the door is open from `open` to `shut`, it springs at `tell` and snaps at `snap`. Who hits the open door from the front stops it. */
  lunge: { range: 9, tell: 20, run: 5, start: 0.3, length: 6, mouth: 1, width: 2, height: 2, speed: 0.95, damage: 8, push: 0.8, lift: 0.35, open: 3, snap: 25, shut: 41, front: 75, done: 45, rest: 18 },
  /** Ticks it is helpless after it shut the door on its own tongue. */
  doorHit: 42,
  /** Clip: three coughs. With the last one the soot over the chimney turns into Flyheads. */
  cough: { every: 800, retry: 100, coughs: [11, 16, 21], flyheads: 2, height: [3.5, 2.6], side: 1.3, length: 30, rest: 16 },
  /** Clips: how long each chore takes, and when it can be heard. */
  tidy: { every: 220, spread: 160, chores: { shutter: { at: 22, length: 48 }, polite: { at: 26, length: 44 }, wipe: { at: 12, length: 48 } } },
  /** Ticks it reels when a Black Flash goes off close by. */
  flinch: 16,
};
// </latchkey>

// <ganesha>
/**
 * Ganesha. Not the god: a curse that put on the god's shape. Lengths in blocks, times in ticks, damage in half hearts, forces in blocks per tick.
 * Its animations are built around `tell`, `pass`, `eye`, `fall`, `sink`, `kneel`, `stuck` and `ruin`: change those together with dev/tools/make_ganesha.py.
 */
export const GANESHA = {
  every: 4, // ticks between two thoughts
  sight: 32, archers: 64, // it knows of players this near, and of one who hurt it this near
  level: 2, // blows along the ground do not reach further up than this: then only the rope helps
  /** Rest between two attacks: above half of its health, and below. */
  breath: [[36, 54], [18, 30]],
  again: 50, // so long after its last attack it may repeat it, if nothing else reaches its prey
  weights: { sweep: 3, drop: 2, axe: 2.5, bell: 2, noose: 2, procession: 2.5 },
  /** How it comes: a bell far away, twice, then it steps out of the air if somebody is still `within` reach. */
  coming: { least: 17, most: 26, half: 2, height: 5, tries: 40, tolls: [6, 60], rise: 120, within: 48 },
  /** It leaves when nobody was near for so long, or by daylight after so long without a blow. First a short walk, then back through the air. */
  leaving: { lonely: 600, quiet: 300, walk: 60, sink: 52 },
  day: { until: 12500, light: 12 },
  /** It stops this near and goes on when they are this far. `stuck`: it did not get on for so long, so the script carries it for a `slice`. After so many `turns` without getting them in front of it, it strikes all around. `step`: from one foot to the other. */
  walk: { stop: 3.6, go: 5, stuck: 32, slice: 8, speed: 0.08, turn: 7, aim: 25, turns: 3, step: 1.5 },
  /** A path of 14 by 3. `front`: how far the body reaches ahead of its middle; `least`: a shorter path is not worth it; `lag`: further behind and it is set where it should be. */
  procession: { from: 4.5, length: 14, width: 3, least: 6, tell: 30, speed: 0.7, front: 1.6, high: 2.6, lag: 1, damage: 10, push: 0.9, ahead: 0.25, lift: 0.5, stuck: 40 },
  /** `high`: feet this far above the ground are over it. */
  sweep: { radius: 4, tell: 14, pass: 4, high: 0.45, damage: 8, push: 0.6, lift: 0.35, length: 44 },
  /** The ring runs `speed` blocks in a tick. It is chosen for prey nearer than `from`. */
  bell: { from: 8.5, reach: 9, tell: 20, speed: 0.5, high: 0.3, damage: 6, push: 0.15, lift: 0.7, length: 46 },
  /** For players between `from` and `reach`. The pull lasts `pull` ticks, a tug at every `every`, `force` for every block that is left, between `least` and `most`. */
  noose: { from: 6, reach: 14, tell: 12, width: 0.9, damage: 3, pull: 17, every: 4, to: 2.8, force: 0.13, least: 0.25, most: 1.1, lift: 0.3, length: 48, hand: { up: 3.5, left: 1.05, ahead: 1.05 } },
  axe: { reach: 5, width: 1.5, tell: 20, damage: 9, push: 0.5, lift: 0.3, length: 48 },
  drop: { from: 3.4, radius: 4, tell: 24, damage: 9, push: 0.5, lift: 0.45, length: 56 },
  /** The Narrow Gate, once at each of these shares of its health. `eye`: the tick at which the air tears, at `eyeAt`. */
  gate: {
    at: [0.5, 0.2],
    radius: 12, hands: 14, eye: 13, eyeAt: { up: 2.25, ahead: 1.8 }, open: 30, lasts: 300,
    every: 25, tell: 20, fall: 8, hit: 2, high: 2.2, damage: 8, push: 0.5, lift: 0.4, keep: 5, sink: 25,
    seals: 3, inset: [11, 9, 7], kneel: 80,
    shows: 40, breathes: 75, // a light over every seal, and a breath over the whole arena, this often
    /** Whoever was inside and is no more than `lost` beyond the ring is led back; a hand that stands there cannot be walked through. */
    back: { every: 4, slack: 0.4, lost: 6, force: 0.45, more: 0.06, lift: 0.12 }, solid: { radius: 0.8, force: 0.18 },
  },
  flinch: 18,
  /** Its end, in ticks after its death: the noose falls, the bell, it sits down, the axe; then it goes in flakes, until nothing is left. */
  ruin: { noose: 20, bell: 27, seat: 46, axe: 61, flakes: 66, gone: 100 },
};
// </ganesha>

// <tools>
/**
 * Cursed tools: what the stronger curses leave behind. They need no technique and never break.
 * again = the chance to get another one after the first, which is certain. What a plain blow does is in items/tool_*.json.
 */
export const TOOLS = {
  // the Slit-Mouthed Woman: every blow opens a wound, and the snip does it to everything in front
  shears: {
    item: "jjk:tool_shears", again: 0.25, lore: "jjk.lore.shears", cooldown: 60,
    delay: 2, range: 3, angle: 60, damage: 5, // the blades meet after `delay`; angle to either side of the crosshair
    wound: { damage: 1, times: 3, every: 20 }, // a new wound starts the count again
  },
  // the Latchkey: locks one curse or monster where it stands
  spare_key: {
    item: "jjk:tool_spare_key", again: 0.25, lore: "jjk.lore.key", cooldown: 280,
    range: 8, aim: 14, // degrees off the crosshair
    ticks: 50, bossTicks: 10, bossHealth: 200, // a boss: special grade, or anything else with this much health
    slowness: 7, stir: 0.3, // slower than this, in blocks per tick, it does not move at all; a blow still throws it
    show: 10, // the lock is drawn again this often, where the body is by then
  },
  // Ganesha: a short charge along the ground
  tusk: {
    item: "jjk:tool_tusk", again: 0.5, lore: "jjk.lore.tusk", cooldown: 120,
    range: 5, speed: 0.8, maxTicks: 20, // blocks, blocks per tick, and the end of it if something holds you up
    reach: 1.4, width: 0.9, damage: 7,
    push: 1.3, onward: 0.5, lift: 0.38, // to the side, how much of that forward as well, and up
    heavy: 0.1, // whatever has no more grip than this stops the charge instead of flying
    drop: 2, // blocks of a step down that do not count as an edge
  },
};
/** A tool that a curse has left: it glints this often, every so many ticks, and with the `tell`th glint a line of text says so. */
export const TOOL_LEFT = { glints: 15, every: 40, tell: 3 };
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

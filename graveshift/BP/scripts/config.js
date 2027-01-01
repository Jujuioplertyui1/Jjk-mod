/** Every number worth tuning. Times are in ticks (20 a second), distances in blocks, damage in half hearts. */
export const HEX = { max: 100, regen: 5, hurtRegen: 2.5, calm: 60, deep: 30, wind: 1.5 };

export const MOVE = {
  lucky_draw: { cost: 8, cool: 20, range: 30, speed: 1.9 },
  fan: { cost: 18, cool: 60, balls: 5, spread: 11, range: 20, speed: 1.7 },
  closing_time: { cost: 18, cool: 80, range: 18, damage: 10, edge: 5, radius: 2.1, pin: 30, second: 7 },
  half_shut: { cost: 16, cool: 90, hold: 20, reach: 4.2, damage: 9, perfect: 15 },
  side_door: { cost: 14, cool: 100, range: 20, blind: 10, bump: 4, opener: 5 },
  trapdoor: { cost: 20, cool: 140, range: 16, height: 14, damage: 9, splash: 5 },
  bell_ringer: { cost: 6, cool: 10, rest: 24, reach: 3.6, lunge: 6, damage: [5, 5, 12], window: 26 },
  ring_out: { cost: 22, cool: 120, damage: [4, 4, 8], radius: [3.4, 4.8, 6.4] },
  hex_sense: { cost: 0, cool: 20, drain: 2.5, range: 24, long: 40, lasts: 400 },
  open_arcade: { cost: 80, cool: 1200, radius: 12 },
};

/** Chance of each ball. Loaded Drum and Open All Night change the mix. */
export const ODDS = {
  plain: { white: 50, red: 20, blue: 15, green: 10, gold: 5 },
  loaded: { white: 38, red: 25, blue: 17, green: 12, gold: 8 },
  night: { white: 15, red: 32, blue: 22, green: 13, gold: 18 },
};
export const BALLS = {
  white: { damage: 3, tint: "steel" }, red: { damage: 9, radius: 3.2, tint: "verm" }, blue: { damage: 5, bounces: 3, leap: 9, tint: "steel" },
  green: { damage: 4, heal: 4, tint: "brass" }, gold: { damage: 16, radius: 5, refund: 30, tint: "brass" },
};

export const DOMAIN = {
  lasts: 900, free: 5, hold: 12, perDraw: 3, // tickets: at the start, at most, for one draw
  fastAt: 6, beats: [12, 10, 10, 12], fastBeats: [7, 6, 6, 7], showTicks: 60, // from this many tickets on the drum turns faster
  costShare: .5, again: 600, taken: 10, // what moves cost in there, the wait after a lost night, how many creatures come along at most
};
export const JACKPOT = { gold: 1200, red: 800, encore: 200, healEvery: 5, speed: 1, coolShare: .5 };

export const PVP = .6; // share of damage one player does to another
export const WORLD = { maxHaunts: 4, maxPeople: 3, near: 64, hauntEvery: 500, peopleEvery: 700, lodgerChance: .35 };
export const STAMPS = { "gs:coinmaw": 2, "gs:crease": 1, "gs:lodger": 6, "gs:lodger_core": 6, callout: 2, jackpot: 2, start: 3 };
export const RANKS = [[0, "Trainee"], [6, "Clerk"], [16, "Keyholder"], [32, "Foreman"], [55, "Night Manager"]];

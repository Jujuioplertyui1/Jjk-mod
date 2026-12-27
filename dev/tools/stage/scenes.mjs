const B = "jjk:blue",
  R = "jjk:red",
  I = "jjk:infinity",
  P = "jjk:hollow_purple",
  M = "jjk:maximum";
/** Where somebody stands who only watches. */
const ASIDE = { x: -7.5, y: 64, z: 6.5 };
/** The moves of Projection Sorcery. */
const F = { run: "jjk:frame_run", freeze: "jjk:freeze_frame", wait: "jjk:missing_frame", top: "jjk:top_speed" };
const crowd = [
  [8, -1],
  [9, 1.5],
  [10, 3, "minecraft:zombie"],
  [7, 2.5, "minecraft:zombie"],
  [12, -3],
  [11, 0, "minecraft:zombie"],
];
const arm = (W, p, st) => {
  st().armed = true;
  st().maximum = 100;
};
/** Who stands where (blocks ahead, blocks to the left, type), how long it runs, and what is done at which tick. */
export const SCENES = {
  blue: { mobs: crowd, ticks: 40, play: ({ W, p }) => [[0, () => W.use(p, B)]] },
  blue_max: {
    mobs: crowd,
    ticks: 124,
    play: ({ W, p, st }) => [
      [
        0,
        () => {
          arm(W, p, st);
          W.use(p, B);
        },
      ],
      ...Array.from({ length: 40 }, (_, i) => [50 + i, () => W.look(p, -i * 1.2, 0)]),
    ],
  },
  red: { mobs: crowd, ticks: 50, play: ({ W, p }) => [[0, () => W.use(p, R)]] },
  red_max: {
    mobs: crowd.map(([z, x, t]) => [z + 5, x, t]),
    ticks: 90,
    play: ({ W, p, st }) => [
      [
        0,
        () => {
          arm(W, p, st);
          W.use(p, R);
        },
      ],
    ],
  },
  red_around: { mobs: [[9, 0]], ticks: 50, play: ({ W, p }) => [[0, () => W.use(p, R, { sneak: true })]] },
  unlimited: {
    mobs: crowd,
    ticks: 60,
    play: ({ W, p }) => [
      [0, () => W.use(p, B)],
      [4, () => W.use(p, R)],
    ],
  },
  purple: { mobs: crowd, ticks: 90, play: ({ W, p }) => [[0, () => W.use(p, P)]] },
  purple_max: {
    mobs: crowd,
    ticks: 130,
    play: ({ W, p, st }) => [
      [
        0,
        () => {
          arm(W, p, st);
          W.use(p, P);
        },
      ],
    ],
  },
  widen: {
    mobs: [
      [3, 0],
      [2, -2, "minecraft:zombie"],
    ],
    ticks: 40,
    play: ({ W, p }) => [[0, () => W.use(p, I, { sneak: true })]],
  },
  domain: {
    mobs: [
      [5, 2, "minecraft:zombie"],
      [7, -3],
    ],
    ticks: 360,
    play: ({ W, p }) => [[0, () => W.use(p, M, { sneak: true })]],
  },
  warp: { mobs: [[9, 0, "minecraft:zombie"]], ticks: 30, play: ({ W, p }) => [[0, () => W.use(p, B, { sneak: true })]] },

  // Projection Sorcery
  run: { technique: "projection", watcher: ASIDE, mobs: [[6, 0, "minecraft:zombie"]], ticks: 40, play: ({ W, p }) => [[0, () => W.use(p, F.run)]] },
  runs: { technique: "projection", watcher: ASIDE, mobs: [], ticks: 60, play: ({ W, p }) => [0, 16, 32].map((t) => [t, () => W.use(p, F.run)]) },
  star: { technique: "projection", watcher: ASIDE, mobs: [[5, 0, "minecraft:zombie"], [7, 2, "minecraft:zombie"]], ticks: 80, play: ({ W, p, st }) => [[0, () => (arm(W, p, st), W.use(p, F.run))]] },
  freeze: { technique: "projection", watcher: ASIDE, mobs: [[3, 0, "minecraft:zombie"]], ticks: 50, play: ({ W, p }) => [[0, () => W.use(p, F.freeze)]] },
  freeze_hit: { technique: "projection", watcher: ASIDE, mobs: [[3, 0, "minecraft:zombie"]], ticks: 50, play: ({ W, p }) => [[0, () => W.use(p, F.freeze)], [12, () => W.attack(p, [...W.$.entities.values()].find((e) => e.typeId === "minecraft:zombie"), 2)]] },
  freeze_kick: { technique: "projection", watcher: ASIDE, mobs: [[3, 0, "minecraft:zombie"], [13, 0, "minecraft:zombie"]], ticks: 50, play: ({ W, p }) => [[0, () => W.use(p, F.freeze)], [10, () => W.use(p, F.freeze)]] },
  scene: { technique: "projection", watcher: ASIDE, mobs: [[4, -1, "minecraft:zombie"], [6, 2, "minecraft:zombie"], [8, -4], [-5, 3, "minecraft:zombie"]], ticks: 90, play: ({ W, p, st }) => [[0, () => (arm(W, p, st), W.use(p, F.freeze))]] },
  missing: { technique: "projection", watcher: ASIDE, mobs: [[2.5, 0, "minecraft:zombie"]], ticks: 50, play: ({ W, p }) => [[0, () => W.use(p, F.wait)], [10, () => W.attack([...W.$.entities.values()].find((e) => e.typeId === "minecraft:zombie"), p, 4)]] },
  missing_max: { technique: "projection", watcher: ASIDE, mobs: [], ticks: 70, play: ({ W, p, st }) => [[0, () => (arm(W, p, st), W.use(p, F.wait))]] },
  top: { technique: "projection", watcher: ASIDE, mobs: [[14, 0, "minecraft:zombie"], [13, 3, "minecraft:zombie"]], ticks: 60, play: ({ W, p }) => [[0, () => W.use(p, F.top)]] },
  top_max: { technique: "projection", watcher: ASIDE, mobs: [[16, 0], [15, 5, "minecraft:zombie"]], ticks: 90, play: ({ W, p, st }) => [[0, () => (arm(W, p, st), W.use(p, F.top))]] },
  palace: {
    technique: "projection", watcher: ASIDE, mobs: [[5, 2, "minecraft:zombie"], [7, -3]], ticks: 350,
    play: ({ W, p }) => [[0, () => W.use(p, M, { sneak: true })], ...Array.from({ length: 200 }, (_, i) => [70 + i, () => { const z = [...W.$.entities.values()].find((e) => e.typeId === "minecraft:zombie"); if (z) z.loc = { ...z.loc, x: z.loc.x - 0.05 }; }])],
  },
};

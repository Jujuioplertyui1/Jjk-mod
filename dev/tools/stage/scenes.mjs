const B = "jjk:blue",
  R = "jjk:red",
  I = "jjk:infinity",
  P = "jjk:hollow_purple",
  M = "jjk:maximum";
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
};

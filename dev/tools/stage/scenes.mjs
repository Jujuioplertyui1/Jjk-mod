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
/** Ten Shadows: everything is tamed, and `row` lies side by side. */
const S = { call: "jjk:shadow_call", hunt: "jjk:shadow_hunt", merge: "jjk:shadow_merge", wheel: "jjk:wheel_call" };
const Z = "minecraft:zombie";
const tamed = (row = ["toad", "nue"]) => ({ W, p, st }) => {
  st().shadows.tamed = Object.keys(W.config.SHADOWS);
  W.abilities.giveKit(p.$h);
  W.ten_shadows.layRow(p.$h, row);
};
const seal = (W, p, key) => () => ((W.st(p).cooldowns = {}), W.use(p, `jjk:seal_${key}`));
/** Nobody walks by themselves in the simulation: whoever has nothing to do goes to `foe`, or to the player if it is wild. */
const walk = (W, p, ticks, { near = 2.6, speed = 0.12 } = {}) => Array.from({ length: ticks }, (_, i) => [i, () => {
  for (const e of W.$.entities.values()) {
    const shade = W.shikigami.shadeOf(e.id);
    if (!shade || shade.gone || W.tick < shade.born + 14) continue;
    if (e.typeId === "jjk:nue" && shade.doing === null && e.loc.y > 65.6) (e.vel = { x: 0, y: 0, z: 0 }), (e.loc = { ...e.loc, y: e.loc.y - 0.12 }); // nothing pulls it down here
    if (shade.doing) continue;
    const goal = shade.wild ? p : [...W.$.entities.values()].filter((o) => o.maxHp === 1e6 && !o.gone).sort((a, b) => Math.hypot(a.loc.x - e.loc.x, a.loc.z - e.loc.z) - Math.hypot(b.loc.x - e.loc.x, b.loc.z - e.loc.z))[0];
    if (!goal) continue;
    const dx = goal.loc.x - e.loc.x, dz = goal.loc.z - e.loc.z, far = Math.hypot(dx, dz);
    e.rot = { x: 0, y: (Math.atan2(-dx, dz) * 180) / Math.PI };
    if (far > near) e.loc = { x: e.loc.x + (dx / far) * speed, y: e.loc.y, z: e.loc.z + (dz / far) * speed };
  }
}]);
/** No rest between two calls: the camera has no time for it. */
const st0 = (W, p) => (W.st(p).cooldowns = {});
/** One of them comes, and on a word it does what it can. */
const alone = (key, { at = 9, more = [], ticks = 84, cine, hurt = 0, start = 26 } = {}) => ({
  technique: "ten_shadows", watcher: ASIDE, mobs: [[at, 0, Z], ...more], ticks, setup: tamed(), cine,
  play: ({ W, p, st }) => [[0, () => { if (hurt) p.hp = hurt; }], [1, seal(W, p, key)], ...walk(W, p, ticks, { speed: 0.03 }), [start, () => (key === "deer" ? undefined : W.use(p, S.hunt))]],
});
const SIDE = [[0, 3, 7.5, 2.4, 3.2, 0, 1.1, 50], [1.3, 4.5, 8, 2.6, 4.6, 0, 1, 52], [4.2, 6.5, 8.6, 2.8, 6.4, 0, 1.1, 52]];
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
  run: { technique: "projection", watcher: ASIDE, cine: [[0, 1.5, 6.4, 1.5, 2.6, 0, 1, 56], [0.35, 5, 7, 1.7, 5, 0, 1, 58], [2, 5.6, 6.2, 1.8, 5.4, 0, 1, 54]], mobs: [[6, 0, "minecraft:zombie"]], ticks: 40, play: ({ W, p }) => [[0, () => W.use(p, F.run)]] },
  runs: { technique: "projection", watcher: ASIDE, mobs: [], ticks: 60, play: ({ W, p }) => [0, 16, 32].map((t) => [t, () => W.use(p, F.run)]) },
  star: { technique: "projection", watcher: ASIDE, cine: [[0, 2.5, 8.6, 2.6, 4, 0, 0.9, 58], [1.5, 5.6, 9.6, 4.6, 4.6, 0, 0.4, 60], [4, 9.4, 8.6, 4.4, 5, 0, 0.4, 60]], mobs: [[5, 0, "minecraft:zombie"], [7, 2, "minecraft:zombie"]], ticks: 80, play: ({ W, p, st }) => [[0, () => (arm(W, p, st), W.use(p, F.run))]] },
  freeze: { technique: "projection", watcher: ASIDE, cine: [[0, 1.4, 4.2, 1.4, 1.9, 0, 1, 54], [0.45, 5.2, 3.4, 1.6, 2.2, 0, 1, 52], [2.4, 6, 2.6, 1.7, 2, 0, 1, 52]], mobs: [[3, 0, "minecraft:zombie"]], ticks: 50, play: ({ W, p }) => [[0, () => W.use(p, F.freeze)]] },
  freeze_hit: { technique: "projection", watcher: ASIDE, cine: [[0, 1.4, 4.2, 1.4, 1.9, 0, 1, 54], [0.45, 5, 3.6, 1.6, 2.2, 0, 1, 52], [2.4, 5.6, 3.2, 1.7, 2.4, 0, 1, 54]], mobs: [[3, 0, "minecraft:zombie"]], ticks: 50, play: ({ W, p }) => [[0, () => W.use(p, F.freeze)], [12, () => W.attack(p, [...W.$.entities.values()].find((e) => e.typeId === "minecraft:zombie"), 2)]] },
  freeze_kick: { technique: "projection", watcher: ASIDE, cine: [[0, 2, 5, 1.5, 2, 0, 1, 54], [0.55, 3.4, 5.6, 1.6, 4, 0, 1, 56], [0.95, 9, 7, 2, 11.5, 0, 1.2, 56], [2.4, 11, 6.4, 2, 12.6, 0, 1.2, 54]], mobs: [[3, 0, "minecraft:zombie"], [13, 0, "minecraft:zombie"]], ticks: 50, play: ({ W, p }) => [[0, () => W.use(p, F.freeze)], [10, () => W.use(p, F.freeze)]] },
  scene: { technique: "projection", watcher: ASIDE, cine: [[0, 2, 7, 2.4, 2, 0, 0.9, 58], [0.8, 3, 7.6, 3, 2.4, 0, 0.9, 62], [3, 0.5, 9.4, 4.6, 2.6, -0.4, 0.6, 66]], mobs: [[4, -1, "minecraft:zombie"], [6, 2, "minecraft:zombie"], [8, -3], [-4, 3, "minecraft:zombie"]], ticks: 90, play: ({ W, p, st }) => [[0, () => (arm(W, p, st), W.use(p, F.freeze))]] },
  missing: { technique: "projection", watcher: ASIDE, cine: [[0, 1, 4.4, 1.5, 1.2, 0, 1, 56], [0.7, 2.8, 4.2, 1.6, 1.6, 0, 1, 54], [2.4, 4.4, 3.4, 1.6, 1.8, 0, 1, 54]], mobs: [[2.5, 0, "minecraft:zombie"]], ticks: 50, play: ({ W, p }) => [[0, () => W.use(p, F.wait)], [10, () => W.attack([...W.$.entities.values()].find((e) => e.typeId === "minecraft:zombie"), p, 4)]] },
  missing_max: { technique: "projection", watcher: ASIDE, cine: [[0, 1.5, 5.4, 2, 0, 0, 0.9, 56], [3.4, 5, 2.4, 2.4, 0, 0, 0.9, 56]], mobs: [], ticks: 70, play: ({ W, p, st }) => [[0, () => (arm(W, p, st), W.use(p, F.wait))]] },
  top: { technique: "projection", watcher: ASIDE, cine: [[0, 3, 7.6, 2, 3.4, 0, 1.1, 58], [1.1, 6, 9, 2.6, 7, 0, 1, 64], [1.8, 10, 8.6, 2.6, 13, 0, 1.2, 62], [2.8, 14, 7.6, 2.6, 18, 0, 1.2, 60]], mobs: [[14, 0, "minecraft:zombie"], [13, 3, "minecraft:zombie"]], ticks: 60, play: ({ W, p }) => [[0, () => W.use(p, F.top)]] },
  top_max: { technique: "projection", watcher: ASIDE, cine: [[0, 3, 8.6, 2.4, 3.4, 0, 1.1, 60], [2.2, 6, 10, 3, 7, 0, 1.1, 64], [3, 11, 12, 3.6, 14, 0, 1.2, 68], [4.2, 13, 12.4, 4.2, 16, 0, 1.4, 68]], mobs: [[16, 0], [15, 5, "minecraft:zombie"]], ticks: 90, play: ({ W, p, st }) => [[0, () => (arm(W, p, st), W.use(p, F.top))]] },
  palace: {
    technique: "projection", watcher: ASIDE, cine: [[0, 3.6, 5.4, 1.8, 1, 0, 1.4, 60], [2.2, 3, 6.6, 2, 2.4, 0, 1.8, 66], [5, 1, 8, 2.6, 3.4, 0.4, 1.6, 68], [9, -3.4, 5.4, 2.6, 3.4, 0.4, 1.4, 64]], mobs: [[5, 2, "minecraft:zombie"], [7, -3, Z]], ticks: 350,
    play: ({ W, p }) => [[0, () => W.use(p, M, { sneak: true })], ...Array.from({ length: 200 }, (_, i) => [70 + i, () => { const z = [...W.$.entities.values()].find((e) => e.typeId === "minecraft:zombie"); if (z) z.loc = { ...z.loc, x: z.loc.x - 0.05 }; }])],
  },

  // Ten Shadows
  dogs: alone("dogs", { at: 7.5, more: [[7, 2.4, Z]], cine: [[0, 6, 4.4, 1.2, 1.8, 0, 0.9, 54], [1.1, 7.6, 6.6, 1.8, 4.4, 0, 0.9, 58], [4.2, 9, 8, 2.4, 6.6, 0, 0.8, 62]] }),
  toad: alone("toad", { at: 10, cine: SIDE }),
  rabbits: alone("rabbits", { at: 8, cine: [[0, 6.6, 3.6, 1.3, 2.6, 0, 0.6, 52], [1.4, 7.6, 5.4, 1.8, 5, 0, 0.7, 54], [4.2, 10, 6, 2.2, 7.6, 0, 0.7, 52]] }),
  nue: alone("nue", { at: 9, cine: [[0, 6.5, 5, 1.2, 2.5, 0, 2, 56], [1.3, 5, 8, 1.8, 5.5, 0, 2, 58], [4.2, 5.5, 9, 2.4, 8, 0, 1.6, 56]] }),
  serpent: alone("serpent", { at: 9, cine: [[0, 5, 6.5, 2, 3.4, 0, 1.2, 54], [1.3, 6, 8, 1.6, 7.6, 0, 1.6, 56], [4.2, 7.2, 8.6, 2.2, 9.6, 0, 2.2, 58]] }),
  deer: alone("deer", { at: 6, hurt: 6, ticks: 90, cine: [[0, 6, 4.5, 1.8, 2, 0, 1.4, 54], [4.5, 5.4, 7.5, 3, 2.4, 0, 1, 54]] }),
  tiger: alone("tiger", { at: 6.5, cine: [[0, 7, 4.4, 1.4, 2.6, 0, 0.9, 52], [1.3, 7.8, 5.6, 1.8, 5, 0, 1, 52], [4.2, 9.5, 5.8, 2.2, 7.4, 0, 1, 52]] }),
  ox: alone("ox", { at: 13, ticks: 90, cine: [[0, 7, 5, 1.6, 2.6, 0, 1, 54], [1.8, 9, 7.6, 1.8, 6, 0, 1, 56], [3, 13.5, 8.4, 2.2, 12.5, 0, 1, 56], [4.5, 15, 8.4, 2.4, 14, 0, 1, 56]] }),
  elephant: alone("elephant", { at: 9.5, more: [[8.5, 1.4, Z]], ticks: 90, cine: [[0, 8.5, 6.5, 2.2, 2.8, 0, 1.6, 56], [1.6, 7.5, 9, 2.8, 6, 0, 1.3, 56], [4.5, 9, 9.5, 3, 8.6, 0, 1.2, 56]] }),
  mahoraga: {
    technique: "ten_shadows", watcher: ASIDE, mobs: [[8, 0, Z], [8.6, 1.8, Z]], ticks: 120, setup: tamed(), cine: [[0, 9, 4.5, 1.2, 1.5, 0, 1.8, 58], [1.4, 9.6, 6.6, 1.4, 4, 0, 2, 58], [3, 9.6, 8, 1.8, 6.4, 0, 1.8, 58], [6, 11, 8, 2.4, 8, 0, 1.6, 58]],
    play: ({ W, p }) => [[1, () => W.use(p, S.wheel, { sneak: true })], [3, () => (p.isSneaking = false)], ...walk(W, p, 120, { speed: 0.1, near: 3.6 })],
  },
  totality: {
    technique: "ten_shadows", watcher: ASIDE, mobs: [[9, 0, Z]], ticks: 100, setup: tamed(), cine: [[0, 6.6, 4, 1.2, 2, 0, 0.9, 54], [2, 6.6, 5, 1.4, 3, 0, 1.1, 54], [5, 9.5, 7.4, 2, 7.6, 0, 1.1, 56]],
    play: ({ W, p }) => [[1, seal(W, p, "dogs")], [26, () => [...W.$.entities.values()].find((e) => e.typeId === "jjk:dog_black")?.kill()], ...walk(W, p, 100, { speed: 0.02 }), [60, () => W.use(p, S.hunt)]],
  },
  everybody: {
    technique: "ten_shadows", watcher: ASIDE, mobs: [[13, 0, Z], [14, 3, Z], [13.4, -3, Z]], ticks: 130, setup: tamed(), cine: [[0, 12, 3, 1.6, 2, 0, 1.6, 66], [1.6, 13, 7, 3, 5, 0, 1.3, 66], [6.5, 12, 14, 5.4, 9, 0, 1, 60]],
    play: ({ W, p, st }) => [[0, () => (arm(W, p, st), W.use(p, S.call))], ...walk(W, p, 130, { speed: 0.05, near: 3 }), [40, () => W.use(p, S.hunt)]],
  },
  ritual: {
    technique: "ten_shadows", watcher: ASIDE, mobs: [], ticks: 130, setup: ({ W, p, st }) => { st().shadows.tamed = ["dogs"]; p.maxHp = p.hp = 100; }, cine: [[0, -4.5, 3.4, 2.2, 6, 0, 1.2, 58], [2, -5, 5, 2.4, 5, 0, 1.6, 58], [6.5, -4, 8, 3, 4, 0, 1.4, 56]],
    play: ({ W, p }) => [[1, () => W.ten_shadows.beginRitual(p.$h, "nue")], ...walk(W, p, 130, { speed: 0.06, near: 4 }), [112, () => { const e = [...W.$.entities.values()].find((o) => o.typeId === "jjk:nue"); if (e) W.attack(p, e, 500); }]],
  },
  hunt: {
    technique: "ten_shadows", watcher: ASIDE, mobs: [[11, 0, "minecraft:iron_golem"]], ticks: 110, setup: tamed(), cine: [[0, 7, 6, 2, 2.4, 0, 1.4, 60], [1.8, 8, 9, 2.8, 6, 0, 1.3, 60], [5.5, 10, 9.4, 3, 11, 0, 1.6, 58]],
    play: ({ W, p }) => [[1, seal(W, p, "tiger")], [24, seal(W, p, "nue")], [47, seal(W, p, "serpent")], ...walk(W, p, 110, { speed: 0.02 }), [64, () => W.use(p, S.hunt)]],
  },
  step: { technique: "ten_shadows", watcher: ASIDE, mobs: [[9, 0, Z]], ticks: 50, setup: tamed(), cine: [[0, 4.6, 8.6, 2.2, 4.6, 0, 1, 56], [2.5, 6.4, 7.6, 2, 7.6, 0, 1, 54]], play: ({ W, p }) => [[12, () => W.use(p, S.hunt, { sneak: true })], [14, () => (p.isSneaking = false)]] },
  abyss: {
    technique: "ten_shadows", watcher: ASIDE, mobs: [[9, 0, Z], [7, 4, Z], [10, -2, Z]], ticks: 100, setup: tamed(["toad", "nue"]), cine: [[0, 8, 5, 1.8, 2.4, 0, 1.4, 58], [1.4, 8.6, 6.6, 2.4, 3, 0, 1.2, 58], [5, 9, 9, 4, 5, 0, 0.8, 58]],
    play: ({ W, p }) => [[1, () => W.use(p, S.merge)], ...walk(W, p, 100, { speed: 0.03 }), [48, () => W.use(p, S.hunt)]],
  },
  tidal_bull: {
    technique: "ten_shadows", watcher: ASIDE, mobs: [[13, 0, Z], [14.5, 2, Z], [14, -2, Z]], ticks: 104, setup: tamed(["ox", "elephant"]), cine: [[0, 7.6, 5, 1.8, 2.4, 0, 1.4, 58], [2.2, 9, 8, 2, 6, 0, 1.2, 58], [3.6, 13.5, 9.6, 2.8, 13.6, 0, 1, 60], [5.2, 14, 10, 3, 14, 0, 1, 60]],
    play: ({ W, p }) => [[1, () => W.use(p, S.merge)], ...walk(W, p, 104, { speed: 0.02 }), [42, () => W.use(p, S.hunt)]],
  },
  agito: {
    technique: "ten_shadows", watcher: ASIDE, mobs: [[9, 0, Z], [9.6, 2, Z]], ticks: 150, setup: tamed(["nue", "serpent", "deer", "tiger"]), cine: [[0, 9, 6, 2.4, 2, 0, 1.4, 62], [2.4, 7.4, 4.6, 1.6, 2, 0, 1.4, 60], [4, 7.6, 6, 1.4, 4, 0, 1.8, 58], [7.5, 10.4, 8, 2.4, 8, 0, 1.4, 58]],
    play: ({ W, p }) => [[1, seal(W, p, "nue")], [6, seal(W, p, "deer")], [12, seal(W, p, "tiger")], [32, () => { W.ten_shadows.layRow(p.$h, ["nue", "serpent", "deer", "tiger"]); st0(W, p); W.use(p, S.merge); }], ...walk(W, p, 150, { speed: 0.05, near: 4 }), [92, () => W.use(p, S.hunt)]],
  },
  wheel: {
    technique: "ten_shadows", watcher: ASIDE, mobs: [[2, 0, Z]], ticks: 100, setup: ({ W, p, st }) => { tamed()({ W, p, st }); p.maxHp = p.hp = 400; }, cine: [[0, 4.4, 4, 1.6, 0.6, 0, 1.7, 52], [5, 1.4, 5.4, 1.8, 0.9, 0, 1.7, 52]],
    play: ({ W, p }) => [[1, () => W.use(p, S.wheel)], ...[24, 40, 56, 72, 88].map((t) => [t, () => W.attack([...W.$.entities.values()].find((e) => e.typeId === Z), p, 6)])],
  },
  garden: {
    technique: "ten_shadows", watcher: ASIDE, mobs: [[6, 1.5, Z], [7, -3, Z], [4, 5, Z], [9, -0.5, Z]], ticks: 300, setup: ({ W, p, st }) => { tamed()({ W, p, st }); st().shadows.tamed = ["dogs", "toad", "rabbits", "nue", "serpent", "tiger"]; }, cine: [[0, 6, 4, 1.8, 0.5, 0, 1.2, 60], [2.6, 9.6, 5, 3, 2, 0, 1.4, 72], [8, 10, -4.4, 3.4, 3, 0, 1, 72], [15, 4, -9.6, 3.8, 5, 0, 1, 72]],
    play: ({ W, p }) => [[0, () => W.use(p, M, { sneak: true })], ...walk(W, p, 300, { speed: 0.05, near: 3 }), [120, () => W.use(p, S.hunt)]],
  },
};

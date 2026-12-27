// Everything Gojo's technique can do beyond the plain moves: maximum output, Red from behind, Red into Blue, the wide Infinity, the domain.
import { test } from "node:test";
import { assert, clean, dealtTo, dummy, lang, near, solo, strip, toastSeen } from "./helpers.mjs";

const BLUE = "jjk:blue", RED = "jjk:red", INFINITY = "jjk:infinity", PURPLE = "jjk:hollow_purple", MAX = "jjk:maximum";
const models = (W, id) => [...W.$.entities.values()].filter((e) => e.typeId === id);
const sum = (list) => list.reduce((n, d) => n + d.full, 0);
const wall = (W, z, x0 = -12, x1 = 12) => { for (let x = x0; x <= x1; x++) for (let y = 64; y < 74; y++) W.ov.blocks.set(`${x},${y},${z}`, "minecraft:stone"); };
/** Which line of a chant has been on the screen since then. */
const said = (W, p, line, from) => W.$.actionbars.some((a) => a.p === p.name && a.tick >= from && strip(a.text).includes(lang[`jjk.chant.${line}`]));
/** A caster of this grade whose next move goes out at maximum. */
async function maxed(grade = 4) {
  const s = await solo({ grade }); s.st().maximum = 100; s.W.use(s.p, MAX); await s.W.run(20); assert.ok(s.st().armed); return s;
}
/** Somebody whose energy never matters. */
const rich = (s) => { s.st().ce = 1e4; return s; };

test("Blue: what is dragged together hits each other", async () => {
  const hit = async (n) => { const { W, p, st } = await solo(); const all = Array.from({ length: n }, (_, i) => dummy(W, 8, .5 + (i % 3) * .3)); W.use(p, BLUE); await W.run(40); clean(W); return sum(dealtTo(W, all[0])); };
  const [one, three, many] = [await hit(1), await hit(3), await hit(9)]; assert.ok(near(three, one * 7 / 4), `${one} ${three}`); assert.ok(near(many, one * 10 / 4), `${many}`);
});
test("Blue, sneaking: whoever stands where you come out is hit and thrown aside; MAX stays armed", async () => {
  const { W, p, st } = await maxed(); const foe = dummy(W, 9), far = dummy(W, 20); W.use(p, BLUE, { sneak: true }); await W.run(4);
  assert.ok(p.loc.z > 5); assert.equal(dealtTo(W, foe).length, 1); assert.ok(foe.loc.z > 9.6, `${foe.loc.z}`); assert.equal(dealtTo(W, far).length, 0); assert.ok(st().armed && st().maximum === 100); clean(W);
});
test("Maximum Blue: said in three phrases, then it goes wherever you look, grinds, and falls in on them", async () => {
  const { W, p, st } = await maxed(); W.look(p, 0, 0); const front = dummy(W, 10), left = dummy(W, 0, 10.5), t = W.tick; W.use(p, BLUE); await W.run(1); assert.ok(said(W, p, "blue.1", t)); await W.run(21);
  assert.ok(said(W, p, "blue.3", t)); assert.equal(models(W, "jjk:blue_orb_max").length, 0, "not before the last word"); await W.run(20); const [orb] = models(W, "jjk:blue_orb_max"); assert.ok(orb && Math.abs(orb.loc.z - 10.5) < 1.2, JSON.stringify(orb?.loc));
  const ground = dealtTo(W, front).length; assert.ok(ground >= 1, "it grinds"); W.look(p, -90, 0); await W.run(30); assert.ok(orb.loc.x > 7, `it followed the view: ${JSON.stringify(orb.loc)}`); assert.ok(dealtTo(W, left).length > 0);
  await W.run(60); assert.equal(models(W, "jjk:blue_orb_max").length, 0); assert.ok(!st().armed && st().maximum < 60); assert.equal(st().casting, null); clean(W);
});
test("Maximum Blue: other moves wait for the chant, and dying ends it", async () => {
  const { W, p, st } = await maxed(); W.use(p, BLUE); await W.run(10); W.use(p, RED); await W.run(30); assert.ok(!(st().cooldowns.red > 0)); assert.equal(models(W, "jjk:blue_orb_max").length, 1); W.die(p); await W.run(6); assert.equal(models(W, "jjk:blue_orb_max").length, 0); clean(W);
});

test("Red, sneaking: goes round, hits from behind and throws them at you", async () => {
  const { W, p } = await solo({ grade: 2 }); const foe = dummy(W, 9), z = foe.loc.z; W.use(p, RED, { sneak: true }); await W.run(12); assert.equal(dealtTo(W, foe).length, 0, "it takes the long way"); await W.run(20); assert.equal(dealtTo(W, foe).length, 1); await W.run(10); assert.ok(foe.loc.z < z - 1, `${z} -> ${foe.loc.z}`); clean(W);
});
test("Red, sneaking: nobody there means straight ahead, a wall behind them stops it early", async () => {
  { const { W, p } = await solo({ grade: 2 }); const side = dummy(W, 9, 8); W.use(p, RED, { sneak: true }); await W.run(40); assert.equal(dealtTo(W, side).length, 0); clean(W); }
  { const { W, p } = await solo({ grade: 2 }); const foe = dummy(W, 9); wall(W, 11); W.use(p, RED, { sneak: true }); await W.run(60); assert.ok(dealtTo(W, foe).length <= 1); assert.equal(W.st(p).casting, null); clean(W); }
});
test("Maximum Red: twice the reach and the blast", async () => {
  const { W, p, st } = await maxed(2); const foe = dummy(W, 26), beside = dummy(W, 26, 5.5), wide = dummy(W, 26, 12); W.use(p, RED); await W.run(20); assert.equal(dealtTo(W, foe).length, 0, "the chant first"); await W.run(40); const { damage } = W.config.MOVES.red;
  assert.ok(sum(dealtTo(W, foe)) > damage * 2, `${sum(dealtTo(W, foe))}`); assert.equal(dealtTo(W, beside).length, 1); assert.equal(dealtTo(W, wide).length, 0); assert.ok(!st().armed); clean(W);
});

test("Red into your own Blue: Hollow Purple in every direction, and you feel it too", async () => {
  const s = rich(await solo({ grade: 3 })); const { W, p, st } = s; const front = dummy(W, 8), behind = dummy(W, 14); p.hp = 3; W.use(p, BLUE); await W.run(4); const t = W.tick; W.use(p, RED); await W.run(16);
  assert.ok(toastSeen(W, p, "unlimited", t)); assert.ok(sum(dealtTo(W, front, t)) > W.config.MOVES.purple.unlimited.damage); assert.equal(dealtTo(W, behind, t).length, 1); assert.ok(p.hp >= 1 && p.hp < 3, `${p.hp}`); assert.ok(st().cooldowns.purple > W.tick); assert.equal(models(W, "jjk:blue_orb").length, 0, "Blue is used up"); await W.run(40); clean(W);
});
test("Red into Blue: nothing special before Hollow Purple is yours, or while it rests", async () => {
  { const { W, p } = rich(await solo({ grade: 2 })); W.use(p, BLUE); await W.run(4); const t = W.tick; W.use(p, RED); await W.run(30); assert.ok(!toastSeen(W, p, "unlimited", t)); clean(W); }
  { const { W, p, st } = rich(await solo({ grade: 3 })); st().cooldowns.purple = W.tick + 400; W.use(p, BLUE); await W.run(4); const t = W.tick; W.use(p, RED); await W.run(30); assert.ok(!toastSeen(W, p, "unlimited", t)); clean(W); }
});
test("Maximum Hollow Purple: four phrases, twice the length, twice the harm", async () => {
  const plain = await (async () => { const { W, p } = rich(await solo({ grade: 3 })); const foe = dummy(W, 10); W.use(p, PURPLE); await W.run(60); return sum(dealtTo(W, foe)); })();
  const { W, p } = await maxed(3); rich({ st: () => W.st(p) }); const foe = dummy(W, 10), far = dummy(W, 44), beside = dummy(W, 20, 3), t = W.tick; W.use(p, PURPLE); for (const [ticks, line] of [[2, 1], [14, 2], [12, 3], [14, 4]]) { await W.run(ticks); assert.ok(said(W, p, `purple.${line}`, t), `phrase ${line}`); }
  assert.equal(dealtTo(W, foe).length, 0); await W.run(50); assert.ok(near(sum(dealtTo(W, foe)), plain * 2, .1), `${plain} ${sum(dealtTo(W, foe))}`); assert.equal(dealtTo(W, far).length, 1); assert.equal(dealtTo(W, beside).length, 1); clean(W);
});

test("Infinity, sneaking: everybody is pushed out, whoever has a wall behind them is crushed", async () => {
  const { W, p, st } = await solo({ grade: 2 }); const free = dummy(W, 3), pinned = dummy(W, -4); wall(W, -5); const c = st().ce; W.use(p, INFINITY, { sneak: true }); await W.run(20);
  assert.ok(free.loc.z > 6, `${free.loc.z}`); assert.equal(dealtTo(W, free).length, 0); assert.equal(dealtTo(W, pinned).length, 2); assert.equal(st().infinity, false, "on and off is another matter"); assert.ok(c - st().ce > 15);
  const t = W.tick; W.use(p, INFINITY, { sneak: true }); await W.run(2); assert.ok(toastSeen(W, p, "cooldown", t)); p.isSneaking = false; /* the thumb is off the button */ W.use(p, INFINITY); await W.run(2); assert.equal(st().infinity, true, "the switch does not wait for the push"); clean(W);
});
test("Infinity at maximum: wider and longer, with a plain tap too", async () => {
  const { W, p, st } = await maxed(2); const free = dummy(W, 8), pinned = dummy(W, -8); wall(W, -9); W.use(p, INFINITY); await W.run(50); assert.ok(free.loc.z > 10, `${free.loc.z}`); assert.equal(dealtTo(W, pinned).length, 4); assert.ok(!st().armed); clean(W);
});
test("Infinity: every blow it stops costs energy, but never twice for the same wound", async () => {
  const { W, p, st } = await solo({ grade: 2 }); const foe = dummy(W, 2); W.use(p, INFINITY); await W.run(10); const c = st().ce; for (let i = 0; i < 4; i++) W.mc.hurt(p, 8, { cause: "entityAttack", damagingEntity: foe.$h }); W.mc.flush(); assert.ok(near(c - st().ce, 8, .01), `${c - st().ce}`); await W.run(12); const d = st().ce; W.mc.hurt(p, 8, { cause: "fall" }); W.mc.flush(); assert.ok(near(d - st().ce, 8, .01)); assert.equal(p.hp, 20); clean(W);
});
test("Infinity: from Grade 1 on it comes up by itself, for a while, and then needs a rest", async () => {
  const bite = (W, p, foe) => { W.mc.hurt(p, 4, { cause: "entityAttack", damagingEntity: foe.$h }); W.mc.flush(); };
  { const { W, p, st } = await solo({ grade: 2, reflex: true }); bite(W, p, dummy(W)); await W.run(2); assert.equal(st().infinity, false); assert.ok(p.hp < 20); }
  const { W, p, st } = await solo({ grade: 3, reflex: true }); const foe = dummy(W, 2), t = W.tick; const c = st().ce; bite(W, p, foe); assert.equal(p.hp, 20, "the very blow that wakes it is stopped"); assert.ok(near(c - st().ce, 8, .01)); await W.run(3); assert.ok(st().infinity && toastSeen(W, p, "infinity_auto", t));
  await W.run(110); assert.equal(st().infinity, false); bite(W, p, foe); await W.run(2); assert.ok(p.hp < 20, "it rests"); await W.run(300); p.hp = 20; bite(W, p, foe); await W.run(4); assert.equal(p.hp, 20); assert.ok(st().infinity);
  W.use(p, INFINITY); await W.run(130); assert.equal(st().infinity, true, "a tap makes it stay"); W.use(p, INFINITY); await W.run(2); assert.equal(st().infinity, false); clean(W);
});
test("Infinity: poison and the like find no way in, our own slowness does; sneaking in the air is a slow fall", async () => {
  const { W, p, st } = rich(await solo({ grade: 3 })); p.$h.addEffect("poison", 100); assert.ok(p.effects.has("poison")); p.effects.clear(); W.use(p, INFINITY); await W.run(2); for (const bad of ["poison", "minecraft:wither", "slowness", "levitation"]) p.$h.addEffect(bad, 100); p.$h.addEffect("speed", 100); assert.deepEqual([...p.effects.keys()], ["speed"]);
  W.use(p, PURPLE); await W.run(2); assert.ok(p.effects.has("minecraft:slowness")); await W.run(60); p.isSneaking = true; p.loc.y = 80; p.vel.y = -.3; await W.run(3); assert.ok(p.effects.has("minecraft:slow_falling")); clean(W);
});

const VOID = "jjk:void";
const fogs = (W, p) => W.$.commands.filter((c) => c.by === p.id && /^fog/.test(c.c)).map((c) => c.c);
async function domain(o = {}) { const s = await solo({ grade: 4, ...o }); s.st().maximum = 100; s.st().ce = 1e4; return s; }
const cast = async ({ W, p }) => { W.use(p, MAX, { sneak: true }); await W.run(34); };

test("domain: closes over the place; whoever is inside stands still and strikes at nothing", async () => {
  const s = await domain(); const { W, p, st } = s; const foe = W.spawn("minecraft:zombie", { x: .5, y: 64, z: 5 }), out = W.spawn("minecraft:zombie", { x: .5, y: 64, z: 30 }), t = W.tick; W.use(p, MAX, { sneak: true }); await W.run(2); assert.ok(said(W, p, "domain.1", t)); assert.equal(models(W, VOID).length, 0); await W.run(32);
  assert.ok(said(W, p, "domain.2", t)); assert.equal(models(W, VOID).length, 1); assert.ok(st().domainUntil > W.tick); assert.equal(st().maximum, 0); assert.ok(!fogs(W, p).some((c) => /push/.test(c)), "the world is still there while the paint runs down");
  foe.vel.x = .4; await W.run(4); assert.ok(Math.abs(foe.vel.x) < .1); assert.ok(foe.effects.has("minecraft:slowness")); assert.ok(!out.effects.has("minecraft:slowness")); const hp = p.hp; W.mc.hurt(p, 5, { cause: "override", damagingEntity: foe.$h }); assert.equal(p.hp, hp);
  const plain = W.config.MOVES.red.damage; foe.maxHp = foe.hp = 1e5; const d = W.tick; W.combat.techniqueDamage(p.$h, foe.$h, plain); assert.ok(near(dealtTo(W, foe, d)[0].full, plain * 1.75 * 1.2, .05), `${dealtTo(W, foe, d)[0].full}`);
  await W.run(40); assert.match(fogs(W, p).at(-1), /push/, "closed, so it is dark"); await W.run(160); st().infinity = false; st().cooldowns.infinity = 1e9; const u = p.hp; W.mc.hurt(p, 5, { cause: "override", damagingEntity: foe.$h }); assert.ok(p.hp < u, "after ten seconds they come to"); clean(W);
});
test("domain: it ends by itself, and then the technique is burnt out", async () => {
  const s = await domain(); const { W, p, st } = s; W.use(p, INFINITY); await W.run(3); await cast(s); assert.ok(st().infinity); await W.run(250); assert.match(fogs(W, p).at(-1), /push/); await W.run(34); assert.match(fogs(W, p).at(-1), /remove/, "the world shows again while the paint runs off"); assert.equal(models(W, VOID).length, 1); await W.run(22); assert.equal(models(W, VOID).length, 0); assert.match(fogs(W, p).at(-1), /remove/); assert.equal(st().domainUntil, 0); assert.equal(st().infinity, false);
  const t = W.tick; W.use(p, BLUE); await W.run(2); assert.ok(toastSeen(W, p, "burnout_left", t)); st().maximum = 100; W.use(p, MAX, { sneak: true }); await W.run(2); assert.equal(models(W, VOID).length, 0); await W.run(600); const u = W.tick; W.use(p, BLUE); await W.run(2); assert.ok(!toastSeen(W, p, "burnout_left", u)); st().maximum = 100; W.use(p, MAX, { sneak: true }); await W.run(2); assert.ok(toastSeen(W, p, "domain_wait", u)); clean(W);
});
test("domain: in Creative it has no price, so it can be opened again at once", async () => {
  const s = await domain(); const { W, p, st } = s; p.gameMode = "Creative"; await W.run(12); st().ce = 0; st().maximum = 0; W.use(p, INFINITY); await W.run(3);
  for (const again of [1, 2]) { await cast(s); assert.equal(models(W, VOID).length, 1, `time ${again}`); await W.run(306); assert.equal(models(W, VOID).length, 0); assert.match(fogs(W, p).at(-1), /remove/); assert.ok(st().infinity, "nothing is burnt out"); p.isSneaking = false; await W.run(2); }
  const t = W.tick; W.use(p, BLUE); await W.run(2); assert.ok(!toastSeen(W, p, "burnout_left", t)); await W.run(60); clean(W);
});
test("domain: dying, leaving, another dimension or walking off, and nothing stays behind", async () => {
  for (const dark of [false, true]) for (const end of ["die", "leave", "nether", "walk"]) {
    const s = await domain(); const { W, p, st } = s; await cast(s); assert.equal(models(W, VOID).length, 1); const id = p.id, sky = () => W.$.commands.filter((c) => c.by === id && /^fog/.test(c.c)).map((c) => c.c);
    if (dark) await W.run(40); assert.equal(sky().some((c) => /push/.test(c)), dark, `${end}, dark ${dark}`);
    if (end === "die") W.die(p); else if (end === "leave") W.leave(p); else if (end === "nether") W.changeDim(p, "nether"); else p.$h.teleport({ x: 20, y: 64, z: .5 });
    await W.run(6); assert.equal(models(W, VOID).length, 0, end); if (end !== "leave") { assert.equal(st().domainUntil, 0, end); assert.ok(!/push/.test(sky().at(-1) ?? ""), `${end}, dark ${dark}`); if (dark) assert.match(sky().at(-1), /remove/, end); } clean(W);
  }
});
test("domain: says what is missing, and below Special Grade a sneaking tap is only MAX", async () => {
  { const { W, p, st } = await maxed(3); W.use(p, MAX, { sneak: true }); await W.run(10); assert.ok(!st().armed, "taken back"); await W.run(40); assert.equal(models(W, VOID).length, 0); clean(W); }
  const { W, p, st } = await domain(); st().maximum = 50; let t = W.tick; W.use(p, MAX, { sneak: true }); await W.run(12); assert.ok(toastSeen(W, p, "maximum_empty", t)); st().maximum = 100; st().ce = 20; t = W.tick; W.use(p, MAX, { sneak: true }); await W.run(12); assert.ok(toastSeen(W, p, "domain_ce", t)); assert.equal(st().maximum, 100); clean(W);
});
test("domain: a fog left over from a crash goes when somebody joins", async () => {
  const { W } = await solo(); const q = await W.join("Megumi"); await W.run(5); assert.ok(fogs(W, q).some((c) => /remove/.test(c)));
});

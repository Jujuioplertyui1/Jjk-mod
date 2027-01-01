import test from "node:test";
import { answer, assert, boot, clean, heard, pictureExists, solo, strip, tidy, told, total } from "./helpers.mjs";

const act = (e) => e.props.get("gs:act"), worn = (e) => e.dyn.get("gs:worn") === true, who = (e) => e.dyn.get("gs:who");
const sturdy = (p) => { p.maxHp = p.hp = 1e5; };
const people = (W, n, o = {}) => Array.from({ length: n }, (_, i) => W.mc.raw(W.people.person(W.ov.$h, { x: 2.5 + i * 2, y: 64, z: 5.5 }, { look: "baker", ...o })));
/** Somebody he wears, looked at, with Hex Sense running. */
async function caught(W, p, st, { name = "Aoi", look = "baker", z = 4.5 } = {}) {
  const e = W.mc.raw(W.people.person(W.ov.$h, { x: .5, y: 64, z }, { look, name, worn: true })); await W.run(4); st.sense ?? W.cast.use(p.$h, "hex_sense"); await W.run(30); W.lookAt(p, { x: e.loc.x, y: 65.4, z: e.loc.z }); return e;
}
/** The whole way: call him out, let the scene run. */
async function exposed(W, p, st, o) { const e = await caught(W, p, st, o); answer(p, 0); assert.equal(W.cast.use(p.$h, "hex_sense"), true); await W.until("the scene begins", () => st.locked, 30); await W.until("the scene ends", () => !st.locked, 400); await W.run(31); void e; return W.ours("lodger")[0]; }

test("an aura tells nobody who is in there", async () => {
  const { W, p, st } = await solo({ skills: ["sense"] }), [a] = people(W, 1, { name: "Aoi" }), b = W.mc.raw(W.people.person(W.ov.$h, { x: -2.5, y: 64, z: 5.5 }, { look: "baker", name: "Ben", worn: true })); await W.run(4); W.cast.use(p.$h, "hex_sense"); await W.run(60);
  const shapes = [...W.$.shapes], tag = (n) => shapes.find((s) => s.text === n), strip2 = (s) => JSON.stringify([s.color, s.scale, s.depthTest, s.maximumRenderDistance, s.timeLeft, s.visibleTo.length]);
  assert.ok(tag("Aoi") && tag("Ben")); assert.equal(strip2(tag("Aoi")), strip2(tag("Ben"))); const auras = (e) => W.$.particles.filter((q) => /aura_/.test(q.id) && Math.hypot(q.loc.x - e.loc.x, q.loc.z - e.loc.z) < .5).map((q) => q.id); assert.deepEqual([...new Set(auras(a))], ["gs:aura_blue"]); assert.deepEqual([...new Set(auras(b))], ["gs:aura_blue"]);
  // nothing a phone is told may differ: properties, name, families, tags, effects
  for (const e of [a, b]) e.view = JSON.stringify([e.typeId, [...e.props], [...e.fam], [...(e.tags ?? [])], e.hp]); assert.equal(a.view, b.view); assert.ok(worn(b) && !worn(a)); assert.ok(!W.$.particles.some((q) => q.id === "gs:pulse_blue" && Math.hypot(q.loc.x - b.loc.x, q.loc.z - b.loc.z) < .5), "no second pulse without the skill"); clean(W);
});
test("second pulse: two beats for him, one for everybody else", async () => {
  const { W, p } = await solo({ skills: ["sense", "long", "second"] }), [a] = people(W, 1, { name: "Aoi" }), b = W.mc.raw(W.people.person(W.ov.$h, { x: -2.5, y: 64, z: 5.5 }, { look: "baker", name: "Ben", worn: true })); await W.run(4); W.cast.use(p.$h, "hex_sense"); await W.run(160);
  const beats = (e) => W.$.particles.filter((q) => q.id === "gs:pulse_blue" && Math.hypot(q.loc.x - e.loc.x, q.loc.z - e.loc.z) < .6).length; assert.ok(beats(a) >= 4); assert.ok(beats(b) - beats(a) * 2 <= 0 && beats(b) - beats(a) * 2 >= -1, `${beats(a)} and ${beats(b)}`); clean(W);
});
test("sense: runs out, costs Hex, closes again, gives everything back", async () => {
  const { W, p, st } = await solo({ skills: ["sense"] }); people(W, 2); await W.run(4); const hex = st.hex; W.cast.use(p.$h, "hex_sense"); await W.run(40); assert.ok(st.sense && p.fogStack.some((f) => f.id === "gs:sense")); assert.ok(st.hex < hex); await W.until("runs out", () => !st.sense, 500); await W.run(4); assert.equal(W.$.shapes.size, 0); clean(W); tidy(W, p);
  await W.run(30); W.cast.use(p.$h, "hex_sense"); await W.run(25); W.cast.use(p.$h, "hex_sense"); await W.run(4); assert.equal(st.sense, undefined, "second use shuts the eyes"); assert.equal(W.$.shapes.size, 0); await W.run(30); st.hex = 1; W.cast.use(p.$h, "hex_sense"); await W.run(30); assert.equal(st.sense, undefined, "no Hex, no sight"); clean(W); tidy(W, p);
});
test("other players have auras as well; a winning night is gold", async () => {
  const { W, p, st } = await solo({ skills: "all" }), q = await W.join("Ben", { x: 4.5, y: 64, z: 4.5 }), h = W.spawn("gs:coinmaw", { x: -4.5, y: 64, z: 9.5 }); await W.run(10); W.cast.use(p.$h, "hex_sense"); await W.run(20); const texts = [...W.$.shapes].map((s) => [s.text, s.color.red > .9 ? "gold" : s.color.green < .6 ? "violet" : "blue"]); assert.deepEqual(texts.sort(), [["Ben", "blue"], ["Coinmaw", "violet"]]); assert.ok([...W.$.shapes].every((s) => s.visibleTo.length === 1 && s.visibleTo[0].name === "Ada"), "nobody else sees it"); assert.equal(st.met.coinmaw, 0, "written down"); void h;
  W.st(q).night = { till: 1e9, lasts: 100, prize: "gold" }; await W.run(12); assert.ok([...W.$.shapes].some((s) => s.text === "Ben" && s.color.red > .9)); W.st(q).night = undefined; W.leave(q); await W.run(12); assert.equal(W.$.shapes.size, 1); clean(W);
});
test("wrong: it was only Ben", async () => {
  const { W, p, st } = await solo({ skills: ["sense"] }), e = W.mc.raw(W.people.person(W.ov.$h, { x: .5, y: 64, z: 3.5 }, { look: "nurse", name: "Ben" })); await W.run(4); W.cast.use(p.$h, "hex_sense"); await W.run(25); W.lookAt(p, { x: .5, y: 65.4, z: e.loc.z });
  let seen = answer(p, 1); W.cast.use(p.$h, "hex_sense"); await W.run(20); assert.equal(seen.length, 1); assert.ok(strip(seen[0].title).endsWith("Ben")); assert.equal(e.hp, 20, "say nothing, nothing happens"); assert.ok(seen[0].parts.filter((x) => x.icon).every((x) => pictureExists(x.icon)));
  const hex = st.hex; seen = answer(p, 0); W.cast.use(p.$h, "hex_sense"); await W.run(30); assert.equal(e.hp, 16); assert.ok(hex - st.hex >= 25, "and it costs you"); assert.ok(told(W, p, "Ben is just Ben")); assert.equal(act(e), W.tables.CIV.cower); await W.run(90); assert.equal(act(e), W.tables.CIV.roam); assert.equal(W.ours("lodger").length, 0); assert.equal(st.calls, 0); W.look(p, 180); W.cast.use(p.$h, "hex_sense"); await W.run(2); assert.equal(st.sense, undefined); clean(W); tidy(W, p);
});
test("right: the scene, shot by shot, and then him", async () => {
  const { W, p, st } = await solo({ skills: ["sense"] }), had = st.stamps, e = await caught(W, p, st); const seen = answer(p, 0); W.cast.use(p.$h, "hex_sense"); await W.until("the scene begins", () => st.locked, 30); const t0 = W.tick; assert.equal(seen.length, 1); W.attack(e, p, 50); const hp = p.hp;
  assert.equal(p.perms.get(W.mc.InputPermissionCategory.Movement), false); assert.equal(st.sense, undefined); assert.equal(W.$.shapes.size, 0, "no names over heads in a scene"); const said = []; await W.until("the scene ends", () => { const c = st.cine?.text; if (c && said.at(-1) !== c) said.push(c); return !st.locked; }, 400); const long = W.tick - t0; assert.ok(long > 250 && long < 275, `${long} ticks`); assert.equal(p.hp, hp, "nobody is hurt in a scene");
  assert.deepEqual(said, W.text.REVEAL.map((r) => r[3]("Aoi"))); assert.ok((p.cams ?? []).length >= 20, `${p.cams?.length} camera moves`); for (const s of ["knock", "latch", "face_open", "room", "arm_out"]) assert.ok(heard(W, s, t0).length, s); assert.equal(heard(W, "knock", t0).length, 2); assert.ok(W.$.titles.some((t) => strip(t.text) === "The Lodger"));
  const [him] = W.ours("lodger"); assert.ok(him, "he stands there"); assert.equal(W.ours("civilian").length, 0, "one body, not two"); assert.equal(him.hp, 180); assert.equal(him.nameTag, "The Lodger"); assert.equal(him.props.get("gs:look"), W.tables.LOOK.baker, "in the same clothes"); assert.equal(who(him), "Aoi"); assert.ok(Math.hypot(him.loc.x - .5, him.loc.z - 4.5) < .6); assert.equal(st.stamps - had, 2); assert.equal(st.calls, 1); assert.ok(st.met.reveal === true && st.met.lodger !== undefined); await W.run(10); clean(W); tidy(W, p);
});
test("the scene stays out of walls and under roofs", async () => {
  const { W, p, st } = await solo({ skills: ["sense"] }); for (let x = -2; x <= 2; x++) for (let z = -2; z <= 7; z++) { W.ov.edit(x, 67, z, "minecraft:stone"); if (Math.abs(x) === 2 || z === -2 || z === 7) for (let y = 64; y < 67; y++) W.ov.edit(x, y, z, "minecraft:stone"); }
  const e = await caught(W, p, st, { z: 4.5 }); void e; answer(p, 0); W.cast.use(p.$h, "hex_sense"); await W.until("begins", () => st.locked, 30); await W.until("ends", () => !st.locked, 400); const inside = (p.cams ?? []).filter((c) => c.options?.location && W.ov.solidAt(c.options.location)); assert.equal(inside.length, 0, `${inside.length} of ${p.cams.length} cameras in a wall: ${JSON.stringify(inside[0]?.options.location)}`); await W.run(5); W.ov.blocks.clear(); clean(W); tidy(W, p);
});
test("the scene can be skipped, but not the first time", async () => {
  const { W, p, st } = await solo({ skills: ["sense"] }); await caught(W, p, st); answer(p, 0); W.cast.use(p.$h, "hex_sense"); await W.until("begins", () => st.locked, 30); let t0 = W.tick; await W.run(60); W.press(p, "Jump"); await W.until("ends", () => !st.locked, 400); assert.ok(W.tick - t0 > 240, "the first one runs"); for (const e of W.ours("lodger")) W.mc.gone(e); await W.run(20); st.hex = 100; st.cool = {};
  await caught(W, p, st); answer(p, 0); W.cast.use(p.$h, "hex_sense"); await W.until("begins", () => st.locked, 30); t0 = W.tick; await W.run(60); W.press(p, "Jump"); await W.until("ends", () => !st.locked, 400); assert.ok(W.tick - t0 < 80, `skipped after ${W.tick - t0}`); assert.equal(W.ours("lodger").length, 1); await W.run(5); clean(W); tidy(W, p);
});
for (const how of ["die", "leave"]) test(`whoever called him out ${how === "die" ? "dies" : "leaves"} in the middle of the scene`, async () => {
  for (const when of [2, 20, 130, 220]) { const { W, p, st } = await solo({ skills: ["sense"] }), q = await W.join("Ben", { x: 4.5, y: 64, z: 2.5 }); await W.run(60); await caught(W, p, st); answer(p, 0); W.cast.use(p.$h, "hex_sense"); await W.until("begins", () => st.locked, 30); assert.equal(W.st(q).locked, 1, "a friend close by watches"); await W.run(when); if (how === "die") { p.hp = 0; W.die(p); } else W.leave(p); await W.until("ends for the friend", () => !W.st(q).locked, 400); await W.run(10); assert.ok(W.ours("lodger").length + W.ours("civilian").length === 1); clean(W); tidy(W, q); }
});
test("rehearsal for the admin: the scene, and everybody is as before", async () => {
  const { W, p, st } = await solo({ skills: ["sense"] }), e = W.mc.raw(W.people.person(W.ov.$h, { x: .5, y: 64, z: 4.5 }, { look: "courier", name: "Cora" })); await W.run(4); W.reveal.reveal(p.$h, e.$h, { rehearsal: true }); await W.run(4); assert.ok(st.locked); await W.until("ends", () => !st.locked, 400); await W.run(10); assert.equal(W.ours("lodger").length, 0); const [c] = W.ours("civilian"); assert.equal(who(c), "Cora"); assert.equal(c.nameTag, "Cora"); assert.ok(!worn(c)); assert.equal(c.props.get("gs:look"), W.tables.LOOK.courier); clean(W); tidy(W, p);
});

test("the fight: arm, keys, slam, and the doors he knows", async () => {
  const { W, p, st } = await solo({ skills: "all" }); sturdy(p); const him = await exposed(W, p, st), L = W.tables.LODGER, seen = new Set(), t0 = W.tick; await W.run(1200, (i) => { seen.add(act(him)); if (i === 600) p.teleport({ x: .5, y: 64, z: -14.5 }); }); for (const k of ["l_reach", "l_keys", "l_slam"]) assert.ok(seen.has(L[k]), `never did ${k}`); assert.ok(heard(W, "door_open", t0).length, "steps through a door"); const did = total(W, p, t0); assert.ok(did > 60 && did < 700, `${did} damage in a minute`); assert.equal(him.hp, 180, "and never hurts himself"); W.leave(p); await W.run(60); assert.equal(W.props("gs_prop").length, 0); clean(W);
});
test("half way he moves out; the baker sits up; he moves into the next one", async () => {
  const { W, p, st } = await solo({ skills: "all" }); sturdy(p); const him = await exposed(W, p, st), [next] = people(W, 1, { name: "Ben", look: "nurse" }); next.loc = { x: 6.5, y: 64, z: 8.5 }; await W.run(30); W.attack(p, him, 150); assert.equal(him.hp, 90, "never below half in one go"); assert.ok(him.dead !== true);
  await W.until("climbs out", () => W.ours("lodger_core").length, 200); await W.until("the baker is back", () => W.ours("civilian").some((c) => who(c) === "Aoi"), 60); const baker = W.ours("civilian").find((c) => who(c) === "Aoi"); await W.run(3); assert.equal(act(baker), W.tables.CIV.dazed); assert.equal(baker.props.get("gs:look"), W.tables.LOOK.baker); assert.ok(!worn(baker));
  await W.until("moves in", () => W.ours("lodger").length, 420); const now = W.ours("lodger")[0], name = who(now); assert.equal(name, "Ben", "somebody new, not the one he just left"); assert.equal(now.nameTag, "The Lodger"); assert.ok(now.hp > 100 && now.hp <= 180, `${now.hp}`); assert.equal(W.ours("lodger_core").length, 0); assert.equal(W.ours("civilian").filter((c) => who(c) === name).length, 0, "that one is taken"); assert.ok(told(W, p, `He lives in ${name} now`));
  const stamps = st.stamps; await W.run(40); W.attack(p, now, 999); await W.until("his last line", () => act(now) === W.tables.LODGER.l_death, 60); await W.until("he is gone", () => !W.ours("lodger").length, 120); assert.equal(st.stamps - stamps, 6); assert.ok(W.ours("civilian").some((c) => who(c) === name), "and whoever it was is back"); assert.equal(W.ours("civilian").length, 2, "nobody is lost"); assert.equal(st.met.lodger, 1); await W.run(140); clean(W); tidy(W, p); assert.ok(told(W, p, W.text.T.lodgerDead));
});
test("caught between two houses he is done for", async () => {
  const { W, p, st } = await solo({ skills: "all" }); sturdy(p); const him = await exposed(W, p, st), stamps = st.stamps; W.attack(p, him, 150); await W.until("climbs out", () => W.ours("lodger_core").length, 200); await W.run(14); const [core] = W.ours("lodger_core"); W.attack(p, core, 999); await W.run(60); assert.equal(st.stamps - stamps, 6); assert.equal(W.ours("lodger").length + W.ours("lodger_core").length, 0); assert.equal(W.ours("civilian").length, 1); clean(W); tidy(W, p);
});
test("nobody else around: he takes the name of a player, not the hands", async () => {
  const { W, p, st } = await solo({ skills: "all" }); sturdy(p); const him = await exposed(W, p, st); W.attack(p, him, 150); await W.until("climbs out", () => W.ours("lodger_core").length, 200); await W.until("baker", () => W.ours("civilian").length, 60); W.mc.gone(W.ours("civilian")[0]); const t0 = W.tick; await W.until("moves in", () => W.ours("lodger").length, 420); assert.ok(total(W, p, t0) >= 8); await W.run(4); assert.ok(told(W, p, "He lives in Ada now")); assert.ok(!p.gone && !p.dead); await W.run(80); assert.equal(p.fogStack.filter((f) => f.id === "gs:room").length, 0); W.attack(p, W.ours("lodger")[0], 999); await W.run(160); assert.equal(W.ours("civilian").length, 0, "no copy of a player is left standing"); clean(W); tidy(W, p);
});
test("nobody but the one he left: back to the old address", async () => {
  const { W, p, st } = await solo({ skills: "all" }); sturdy(p); const him = await exposed(W, p, st); W.attack(p, him, 150); await W.until("climbs out", () => W.ours("lodger_core").length, 200); p.gameMode = "Creative"; await W.until("moves in", () => W.ours("lodger").length && !W.ours("lodger_core").length, 420); assert.equal(who(W.ours("lodger")[0]), "Aoi"); assert.equal(W.ours("civilian").length, 0); clean(W);
});
test("he gives up when there is nobody to move into", async () => {
  const { W, p, st } = await solo({ skills: "all" }); sturdy(p); const him = await exposed(W, p, st); W.attack(p, him, 150); await W.until("climbs out", () => W.ours("lodger_core").length, 200); p.gameMode = "Creative"; await W.until("baker", () => W.ours("civilian").length, 60); W.mc.gone(W.ours("civilian")[0]); await W.until("gone", () => !W.ours("lodger_core").length, 500); assert.ok(told(W, p, W.text.T.farDoor)); clean(W); tidy(W, p);
});
test("he kills somebody: he has the name, the aura and a coat", async () => {
  const { W, p, st } = await solo({ skills: "all" }), him = await exposed(W, p, st); p.hp = 1; W.hurtjs.hurt(him.$h, p.$h, 50); await W.run(40); assert.equal(W.ours("lodger").length, 0); const [c] = W.ours("civilian"); assert.ok(c && worn(c)); assert.equal(who(c), "Ada"); assert.equal(c.nameTag, "Ada"); W.respawn(p, { x: .5, y: 64, z: .5 }); await W.run(10); st.cool = {}; W.cast.use(p.$h, "hex_sense"); await W.run(20); const mine = [...W.$.shapes].find((s) => s.text === "Ada"); assert.ok(mine && mine.color.blue === 1, "your name over somebody else, in your colour"); clean(W);
  W.lookAt(p, { x: c.loc.x, y: 65.4, z: c.loc.z }); answer(p, 0); W.cast.use(p.$h, "hex_sense"); await W.run(20); assert.ok(st.locked, "and you can call it"); await W.until("ends", () => !st.locked, 400); assert.equal(W.ours("lodger").length, 1); clean(W);
});
test("two fighters: one dies, the other still has him", async () => {
  const { W, p, st } = await solo({ skills: "all" }), q = await W.join("Ben", { x: 3.5, y: 64, z: 1.5 }); sturdy(q); await W.run(50); const him = await exposed(W, p, st); p.hp = 1; W.hurtjs.hurt(him.$h, p.$h, 50); await W.run(60); assert.equal(W.ours("lodger").length, 1); const t0 = W.tick; await W.run(300); assert.ok(total(W, q, t0) > 0, "goes on fighting"); clean(W);
});
test("nobody comes back: he puts on a coat and waits", async () => {
  const { W, p, st } = await solo({ skills: "all" }); sturdy(p); await exposed(W, p, st); p.teleport({ x: 50, y: 64, z: 40 }); await W.run(960); assert.equal(W.ours("lodger").length, 0); const [c] = W.ours("civilian"); assert.ok(c && worn(c)); assert.equal(who(c), "Aoi"); await W.run(20); clean(W); tidy(W, p);
});
test("a world that closes mid-scene: he is awake when it opens", async () => {
  const { W, p, st } = await solo({ skills: "all" }); await caught(W, p, st); answer(p, 0); W.cast.use(p.$h, "hex_sense"); await W.until("begins", () => st.locked, 30); await W.run(120); const [him] = W.ours("lodger"); assert.ok(him); const V = await boot({}), q = await V.join("Ada"); sturdy(q); const again = V.spawn("gs:lodger", { x: .5, y: 64, z: 5.5 }); for (const [k, v] of him.props) again.props.set(k, v); for (const [k, v] of him.dyn) again.dyn.set(k, v); await V.run(200); assert.notEqual(act(again), V.tables.LODGER.reveal); assert.ok(total(V, q) > 0, "he fights"); assert.equal(V.st(q).locked, 0); clean(V);
});

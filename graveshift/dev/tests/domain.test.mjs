import test from "node:test";
import { assert, boot, clean, dealt, dummy, heard, solo, tidy, told, total } from "./helpers.mjs";

const open = async (W, p) => { assert.equal(W.cast.use(p.$h, "open_arcade"), true, "opens"); await W.until("the street is live", () => W.domain.street()?.live, 200); return W.domain.street(); };
const freed = async (W, p, D) => { await W.until("the street is open for business", () => D.till !== Infinity && !W.st(p).locked, 260); return W.tick; };
const near = (a, b, eps = .6) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z) < eps;

test("a whole night without a win: in, out, home again, sky empty", async () => {
  const { W, p, st } = await solo({ skills: "all", seed: 5 }); st.skills.delete("pity"); const home = { ...p.loc }, t0 = W.tick, t = dummy(W, 4); st.hex = 130;
  const D = await open(W, p); const inAt = W.tick - t0; await freed(W, p, D); const freeAt = W.tick - t0;
  assert.ok(p.loc.y > 250 && t.loc.y > 250, "both are up there"); assert.ok(W.arena.inside(D.A, p.loc) && W.arena.inside(D.A, t.loc));
  const real = Math.random; Math.random = () => .999; // never two alike
  await W.until("closing time", () => !W.domain.street(), 1200); Math.random = real; const outAt = W.tick - t0;
  assert.ok(st.draws > 8, `${st.draws} draws`); assert.ok(near(p.loc, home), JSON.stringify(p.loc)); assert.ok(near(t.loc, { x: .5, y: 64, z: 4.5 }, 2), JSON.stringify(t.loc)); assert.ok(told(W, p, W.text.T.closing));
  await W.run(60); clean(W); tidy(W, p); assert.ok(inAt < 90, `in after ${inAt}`); assert.ok(freeAt < 220, `free after ${freeAt}`); assert.ok(outAt < 1200, `over after ${outAt}`);
  assert.equal(W.cast.use(p.$h, "open_arcade"), false, "cools"); assert.ok(W.$.worldProps.get("gs:arena") === undefined);
});
test("three gold balls: the night is free, heals, and ends", async () => {
  const { W, p, st } = await solo({ skills: "all" }); st.skills.delete("encore"); const t = dummy(W, 4); void t; const stamps = st.stamps, D = await open(W, p); await freed(W, p, D); assert.equal(W.domain.force(p.$h), true);
  await W.until("the night begins", () => st.night, 400); assert.equal(W.domain.street(), undefined); assert.equal(st.wins, 1); assert.equal(st.stamps - stamps, 2); assert.ok(p.loc.y < 66, "back on the ground"); assert.ok(heard(W, "three").length && heard(W, "tune").length, "sounds");
  await W.run(30); const free = st.hex; for (const key of ["closing_time", "lucky_draw"]) { W.lookAt(p, { x: .5, y: 65, z: 4.5 }); await W.until("ready", () => !st.cast && !st.locked); assert.equal(W.cast.price(st, key), 0); assert.equal(W.cast.use(p.$h, key), true, key); await W.run(30); } assert.equal(st.hex, free);
  p.hp = 4; await W.run(50); assert.ok(p.hp >= 13, `healed to ${p.hp}`); W.attack(W.spawn("minecraft:zombie", { x: .5, y: 64, z: 1.5 }), p, 500); await W.run(1); assert.ok(p.hp >= 1 && !p.dead, "cannot die tonight");
  const line = W.hudjs.compose(p.$h, st); assert.ok(line.includes("§h§2§1") && line.includes("§g§1"), "gold lanterns and a clock"); assert.ok(p.fogStack.some((f) => f.id === "gs:jackpot"));
  await W.until("the night ends", () => !st.night, 1400); assert.ok(st.hot > W.tick, "the drum is warm"); await W.run(60); clean(W); tidy(W, p); const radio = W.$.handles.filter((h) => h.h.playing && /tune|radio/.test(h.h.soundEventId)); assert.equal(radio.length, 0, "music fades");
  // the next one is quick, and cheaper in time
  st.cool = {}; st.hex = 130; const t1 = W.tick, E = await open(W, p); assert.equal(E.brief, true); await freed(W, p, E); assert.ok(W.tick - t1 < 160, `free after ${W.tick - t1}`); W.domain.force(p.$h, "red"); await W.until("the night begins", () => st.night, 400); assert.equal(st.night.prize, "red"); assert.equal(st.night.lasts, 800); await W.run(20); clean(W);
});
test("hits buy tickets and cheers, heavy ones two; the street throws the odd ball", async () => {
  const { W, p, st } = await solo({ skills: "all" }), t = dummy(W, 4), D = await open(W, p); await freed(W, p, D); await W.until("nothing is running", () => !D.showing);
  D.tickets = 0; const before = D.tickets; W.hurtjs.hurt(p.$h, t.$h, 3); assert.equal(D.tickets, before + 1); W.hurtjs.hurt(p.$h, t.$h, 12); assert.equal(D.tickets, before + 3); D.tickets = 12; W.hurtjs.hurt(p.$h, t.$h, 12); assert.equal(D.tickets, 12, "no more than twelve");
  W.attack(p, t, 7); const t0 = W.tick; const real = Math.random; Math.random = () => .999; await W.run(300); Math.random = real; assert.ok(total(W, t, t0) > 0, "dry balls fly"); void st; clean(W);
});
test("plain sword hits count as well", async () => {
  const { W, p } = await solo({ skills: "all" }), t = dummy(W, 4), D = await open(W, p); await freed(W, p, D); D.tickets = 0; W.attack(p, t, 7); await W.run(1); assert.ok(D.tickets >= 1, `${D.tickets} tickets for a sword`);
});
test("two players and a crowd: everybody comes along and gets home", async () => {
  const { W, p } = await solo({ skills: "all" }), q = await W.join("Ben", { x: 4.5, y: 64, z: 3.5 }); await W.run(60); const mobs = [dummy(W, 3), dummy(W, -4, 2), W.spawn("minecraft:cow", { x: -5, y: 64, z: 1 })], spared = W.spawn("gs:civilian", { x: 3, y: 64, z: -3 }), far = dummy(W, 30), from = [p, q, ...mobs].map((e) => ({ ...e.loc }));
  const D = await open(W, p); await freed(W, p, D); assert.ok([p, q, ...mobs].every((e) => e.loc.y > 250), "all in"); assert.ok(far.loc.y < 70 && spared.loc.y < 70, "not the far one, and no bystanders"); assert.equal(D.guests.length, 5); assert.equal(W.st(q).locked, 0); assert.equal(W.st(q).street, D);
  const ev = { cancel: false, player: q.$h, block: undefined, itemStack: undefined, dimension: q.dimension }; W.mc.emitBefore("playerBreakBlock", ev); assert.equal(ev.cancel, true, "no digging in the street");
  const line = W.hudjs.compose(q.$h, W.st(q)); assert.ok(line.includes("§g§5"), "the board is on both screens"); W.domain.force(p.$h); await W.until("over", () => !W.domain.street(), 500); await W.run(2);
  [p, q, ...mobs].forEach((e, i) => assert.ok(Math.hypot(e.loc.x - from[i].x, e.loc.z - from[i].z) < 3.5 && e.loc.y < 66, `${e.typeId} back at ${JSON.stringify(e.loc)}`)); assert.equal(W.st(q).night, undefined); assert.ok(W.st(p).night); await W.run(40); clean(W); assert.equal(W.ov.blocks.size, 0); assert.equal(W.st(q).locked, 0); assert.equal(q.hudHidden, undefined); assert.deepEqual(q.fogStack, []);
});
for (const when of [3, 25, 50, 75, 110, 170, 400]) test(`the caster dies or leaves ${when} ticks in: the street goes away`, async () => {
  for (const how of ["die", "leave"]) {
    const { W, p } = await solo({ skills: "all" }), q = await W.join("Ben", { x: 3.5, y: 64, z: 2.5 }); await W.run(60); const home = { ...q.loc }; W.cast.use(p.$h, "open_arcade"); await W.run(when);
    if (how === "die") W.die(p); else W.leave(p); await W.run(40); assert.equal(W.domain.street(), undefined, `${how}: still open`); assert.ok(near(q.loc, home, 2.5), `${how}: Ben is at ${JSON.stringify(q.loc)}`); await W.run(40); clean(W); tidy(W, q);
    if (how === "leave") { const back = await W.join("Ada", p.loc); await W.run(30); assert.ok(back.loc.y < 70, `came back at ${back.loc.y}`); assert.equal(W.st(back).locked, 0); clean(W); } else { W.respawn(p); await W.run(30); tidy(W, p); }
  }
});
test("a guest who leaves or dies does not stop the show", async () => {
  const { W, p } = await solo({ skills: "all" }), q = await W.join("Ben", { x: 3.5, y: 64, z: 2.5 }); await W.run(60); const D = await open(W, p); await freed(W, p, D); W.leave(q); await W.run(20); assert.ok(W.domain.street()); const back = await W.join("Ben", q.loc); await W.run(30); assert.ok(back.loc.y < 70, "woke up at home"); W.domain.force(p.$h); await W.until("won", () => W.st(p).night, 400); await W.run(40); clean(W);
});
test("no street under a low roof, in the Nether, or where somebody has built", async () => {
  const { W, p, st } = await solo({ skills: "all" }); W.ov.edit(3, 292, 5, "minecraft:stone"); assert.equal(W.cast.use(p.$h, "open_arcade"), false); await W.run(2); assert.ok(told(W, p, W.text.T.blocked)); assert.ok(st.hex > 79, "costs nothing"); W.ov.edit(3, 292, 5, "minecraft:air");
  p.teleport({ x: .5, y: 64, z: .5 }, { dimension: W.mc.dimRaw("nether").$h }); await W.run(10); assert.equal(W.cast.use(p.$h, "open_arcade"), false); await W.run(2); assert.ok(told(W, p, W.text.T.noSky)); clean(W);
});
test("a world that closed in the middle of it cleans up when it opens again", async () => {
  const { W, p } = await solo({ skills: "all" }); const D = await open(W, p); await W.run(40); const blocks = new Map(W.ov.blocks), note = W.$.worldProps.get("gs:arena"), at = { ...p.loc }, dyn = new Map(p.dyn); assert.ok(blocks.size > 1000 && note); void D;
  const V = await boot({ world: new Map([["gs:arena", note]]) }); V.ov.blocks = new Map(blocks); V.$.saved.set("p-Ada", { dyn, slots: p.inv.slots.map(() => undefined), tags: new Set(), hp: 20 }); const again = await V.join("Ada", at); for (const k of ["arcade", "shutter", "drum"]) V.spawn(`gs:${k}`, { x: at.x, y: at.y + 1, z: at.z });
  await V.run(120); assert.equal(V.ov.blocks.size, 0, "sky is empty"); assert.deepEqual(V.props("gs_prop").map((e) => e.typeId), []); assert.ok(again.loc.y < 70, `stands at ${again.loc.y}`); clean(V);
});
test("without camera scenes nobody loses their view", async () => {
  const { W, p, st } = await solo({ skills: "all" }); st.set.cinema = false; const D = await open(W, p); assert.equal(p.cams, undefined); await freed(W, p, D); W.domain.force(p.$h); await W.until("won", () => st.night, 400); assert.equal(p.cams, undefined); assert.equal(st.cine, undefined); await W.run(30); clean(W);
});
test("the real street wins about as often as the odds say", { timeout: 120000 }, async () => {
  const { W, p, st } = await solo({ skills: ["sense", "long", "second", "open"], seed: 77 }); st.set.cinema = false; let wins = 0; const games = 60; W.$.record = false;
  for (let i = 0; i < games; i++) {
    st.cool = {}; st.hex = 130; st.hot = 0; const t = dummy(W, 4); const D = await open(W, p); await freed(W, p, D);
    await W.until("over", () => { if (W.tick % 20 === 0 && !D.won && t.maxHp) W.hurtjs.hurt(p.$h, t.$h, 2); return !W.domain.street(); }, 1300);
    if (st.night) { wins++; W.seq.stop(st.night.job); } W.mc.gone(t); await W.run(25);
  }
  assert.ok(wins / games > .62 && wins / games < .95, `${wins} of ${games}`); clean(W);
});
test("everybody is far away when it ends: the sky is swept when somebody comes back, even if another street opened meanwhile", async () => {
  const { W, p, st } = await solo({ skills: "all" }); await open(W, p); await W.run(30); const size = W.ov.blocks.size; assert.ok(size > 4000); p.teleport({ x: 900, y: 64, z: 900 }); W.die(p); W.respawn(p, { x: 900.5, y: 64, z: 900.5 }); await W.run(100); assert.equal(W.domain.street(), undefined); assert.equal(W.ov.blocks.size, size, "nobody there to take it down"); st.hex = 130; st.cool = {}; await open(W, p); await W.run(60); W.domain.force(p.$h); await W.until("won", () => st.night, 700); await W.run(60); assert.equal(W.ov.blocks.size, size, "the second one is gone, the first one waits"); p.teleport({ x: .5, y: 64, z: .5 }); await W.run(60); assert.equal(W.ov.blocks.size, 0, "swept"); assert.equal(W.$.worldProps.get("gs:arena"), undefined); W.seq.stop(st.night.job); await W.run(40); clean(W);
});
test("through a portal on a winning night", async () => {
  const { W, p, st } = await solo({ skills: "all" }); W.jackpot.begin(p.$h, "gold"); await W.run(40); p.teleport({ x: 8.5, y: 64, z: 8.5 }, { dimension: W.mc.dimRaw("nether").$h }); await W.run(40); const r = W.ours("fx").filter((e) => e.props.get("gs:kind") === W.tables.FX.ribbons); assert.equal(r.length, 1); assert.equal(r[0].dim, W.mc.dimRaw("nether")); assert.ok(Math.hypot(r[0].loc.x - 8.5, r[0].loc.z - 8.5) < 1); st.night.till = W.tick + 2; await W.run(60); clean(W); tidy(W, p);
});
void dealt;

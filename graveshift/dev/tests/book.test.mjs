import test from "node:test";
import { answer, assert, clean, heard, pictureExists, solo, strip, tidy, told } from "./helpers.mjs";

const buttons = (f) => f.parts.filter((x) => x.type === "button"), body = (f) => f.parts.find((x) => x.type === "body").label;
/** Nothing odd on a page: every picture there, no holes in the text. */
function proper(W, f) {
  const all = [f.title, body(f), ...buttons(f).map((b) => b.label)].join("\n"); assert.doesNotMatch(all, /undefined|NaN|\[object|null|Infinity/, all); for (const b of buttons(f)) if (b.icon) assert.ok(pictureExists(b.icon), `no picture ${b.icon}`);
  const code = f.title.match(/^§g§s§(.)/)?.[1], page = Object.keys(W.pages.PAGE).find((k) => W.pages.PAGE[k] === code); assert.ok(page, `unknown page in ${f.title}`); if (W.pages.SLOTS[page]) assert.equal(buttons(f).length, W.pages.SLOTS[page], page); return page;
}
const open = (W, p) => { W.command(p, "gs:book"); return W.run(2); };
const TAB = { moves: 0, street: 1, sense: 2, haunts: 3, settings: 4, admin: 5 };

test("every page turns, in every state", async () => {
  for (const skills of [[], "all"]) for (const mode of ["Survival", "Creative"]) {
    const { W, p, st } = await solo({ skills }); p.gameMode = mode; for (const more of [() => {}, () => { st.hex = 3; }, () => { st.cool.fan = W.tick + 90; st.cool.open_arcade = W.tick + 900; st.met = { coinmaw: 3, crease: 0, lodger: true }; }, () => { st.night = { till: W.tick + 900, lasts: 1200, prize: "gold" }; st.earned = 99; }]) {
      more(); const seen = answer(p, TAB.street, TAB.sense, TAB.haunts, TAB.settings, mode === "Creative" ? TAB.admin : TAB.moves, TAB.moves); await open(W, p); await W.run(20); assert.deepEqual(seen.map((f) => proper(W, f)), ["moves", "street", "sense", "haunts", "settings", mode === "Creative" ? "admin" : "moves", "moves"]); assert.equal(st.book, false, "closed");
      for (const f of seen) assert.equal(strip(buttons(f)[5].label), mode === "Creative" ? "Admin" : "", "the admin tab");
    }
    st.night = undefined; clean(W); tidy(W, p);
  }
});
test("the closed tab does nothing, the book opens once and not in a scene", async () => {
  const { W, p, st } = await solo({ skills: "all" }); const seen = answer(p, TAB.admin, TAB.admin); await open(W, p); await W.run(10); assert.deepEqual(seen.map((f) => proper(W, f)), ["moves", "moves", "moves"]);
  p.formResponder = undefined; p.forms = []; await open(W, p); await open(W, p); await W.run(10); assert.equal(W.$.formLog.filter((f) => f.tick >= W.tick - 14).length, 1, "one book at a time"); clean(W); void st;
  const Q = await solo({ skills: "all" }); Q.st.locked = 1; const none = answer(Q.p); await open(Q.W, Q.p); assert.equal(none.length, 0); Q.st.locked = 0; clean(Q.W);
});
test("from a shuttered card to an open shop, and the item in the bag", async () => {
  const { W, p, st } = await solo({}); assert.equal(st.stamps, 3); const seen = answer(p, "Closing Time", "Open it for 1 stamp", "Half Shut, 2 stamps", "Open it for 2 stamps", "Double Shutter", 25); await open(W, p); await W.run(30); assert.deepEqual(seen.map((f) => proper(W, f)), ["moves", "street", "street", "street", "street", "street", "street"]);
  assert.ok(strip(body(seen[1])).startsWith("Closing Time")); assert.ok(strip(buttons(seen[1])[10].label).startsWith("» Closing Time"), strip(buttons(seen[1])[10].label)); assert.ok(st.skills.has("close") && st.skills.has("half") && !st.skills.has("double")); assert.equal(st.stamps, 0); assert.ok(p.inv.slots.some((s) => s?.typeId === "gs:closing_time")); assert.ok(heard(W, "ui_buy").length === 2 && heard(W, "ui_deny").length === 1); assert.match(strip(buttons(seen[6])[25].label), /5 more stamps needed/); assert.match(strip(buttons(seen[2])[25].label), /Open for business/); clean(W);
});
test("the whole street can be opened, one shop after the other, in the order the map shows", async () => {
  const { W, p, st } = await solo({}); st.stamps = 60; const S = W.text.SKILLS, cost = Object.values(S).reduce((n, s) => n + s.cost, 0); let guard = 0;
  while (Object.keys(S).some((k) => !st.skills.has(k)) && guard++ < 40) { const k = Object.keys(S).find((x) => !st.skills.has(x) && (!S[x].need || st.skills.has(S[x].need))); answer(p, TAB.street, 6 + W.pages.SHOPS.indexOf(k), 25); await open(W, p); await W.run(8); assert.ok(st.skills.has(k), k); } assert.equal(st.stamps, 60 - cost); assert.equal(cost, 53);
  for (const k in S) if (S[k].need) { const Q = S[S[k].need]; assert.ok(Math.abs(Q.col - S[k].col) + Math.abs(Q.row - S[k].row) >= 1); } clean(W);
  // and survives coming back
  W.leave(p); const q = await W.join("Ada"); await W.run(4); assert.equal(W.st(q).skills.size, Object.keys(S).length); assert.equal(W.st(q).stamps, 60 - cost); clean(W);
});
test("every move can be started from its card", async () => {
  const { W, p, st } = await solo({ skills: "all" }); const g = W.spawn("minecraft:iron_golem", { x: .5, y: 64, z: 4 }); g.maxHp = g.hp = 1e6;
  for (let i = 0; i < 8; i++) { st.hex = 130; st.cool = {}; g.loc = { x: .5, y: 64, z: 4 }; W.lookAt(p, { x: .5, y: 65, z: 4 }); const key = W.pages.CARDS[i]; answer(p, 6 + i); await open(W, p); await W.until(key, () => st.cast, 6); assert.equal(st.cast.key, key); assert.equal(st.book, false); await W.until("done", () => !st.cast, 200); await W.run(20); } W.mc.gone(g); await W.run(60); clean(W); tidy(W, p);
  st.hex = 130; answer(p, 14); await open(W, p); await W.run(4); assert.equal(st.cast?.key ?? (W.domain.street() && "open_arcade"), "open_arcade"); clean(W);
});
test("sense page: open your eyes, read the list, call somebody out from it", async () => {
  const { W, p, st } = await solo({ skills: "all" }), e = W.mc.raw(W.people.person(W.ov.$h, { x: .5, y: 64, z: 4.5 }, { look: "nurse", name: "Ben" })), far = W.mc.raw(W.people.person(W.ov.$h, { x: .5, y: 64, z: 20.5 }, { look: "baker", name: "Cora" })), m = W.spawn("gs:coinmaw", { x: -12.5, y: 64, z: 9.5 }), q = await W.join("Dai", { x: 9.5, y: 64, z: 9.5 }); await W.run(4); void e; void far; void m; void q;
  const seen = answer(p, TAB.sense, "Look around", "Cora", "Dai", "Coinmaw", TAB.sense, "Ben", 1); await open(W, p); await W.run(60); assert.deepEqual(seen.map((f) => proper(W, f)), ["moves", "sense", "sense", "sense", "sense", "haunts", "sense", "ask"]); assert.ok(st.sense); const rows = buttons(seen[2]).slice(6, 12); assert.deepEqual(rows.map((r) => [strip(r.label), r.icon.split("row_")[1]]), [["Ben, 4 m", "blue"], ["Dai, 13 m", "blue"], ["Coinmaw, 16 m", "violet"], ["Cora, 20 m", "blue"], ["-", "none"], ["-", "none"]]);
  assert.match(strip(body(seen[3])), /Too far away/); assert.match(strip(body(seen[4])), /That one is a player/); assert.match(strip(body(seen[5])), /vending machine/); const again = answer(p, TAB.sense, "Stop looking"); await open(W, p); await W.run(20); assert.equal(st.sense, undefined); assert.ok(again.length >= 2); clean(W);
});
test("settings: switches stick, music and shake obey, stamps come back", async () => {
  const { W, p, st } = await solo({ skills: ["close", "half"] }), had = st.stamps; const seen = answer(p, TAB.settings, "Screen shake", "Music", "Lanterns", "Camera", "Give me my items", "Take my stamps back", "Shut them"); await open(W, p); await W.run(40); assert.deepEqual(st.set, { shake: false, music: false, hud: false, cinema: false }); assert.equal(st.stamps, had + 3); assert.deepEqual([...st.skills].sort(), ["draw", "sense"]); assert.match(strip(body(seen.at(-1))), /3 stamps back/); assert.ok(seen.some((f) => /Nothing missing/.test(body(f)))); W.$.shakes.length = 0; W.fxjs.shakeOne(p.$h, 1, .3); assert.equal(W.$.shakes.length, 0, "no shake");
  W.leave(p); const q = await W.join("Ada"); await W.run(4); assert.deepEqual(W.st(q).set, { shake: false, music: false, hud: false, cinema: false }); W.fxjs.shakeOne(q.$h, 1, .3); assert.equal(W.$.shakes.length, 0, "still none after coming back"); const t = answer(q, TAB.settings, "Screen shake"); await open(W, q); await W.run(20); assert.ok(t.length); W.fxjs.shakeOne(q.$h, 1, .3); assert.equal(W.$.shakes.length, 1); clean(W);
  q.inv.slots.fill(undefined); answer(q, TAB.settings, "Give me my items"); await open(W, q); await W.run(20); assert.ok(q.inv.slots.filter((s) => s?.typeId.startsWith("gs:")).length >= 3); clean(W);
});
test("admin page: all twelve plates", async () => {
  const { W, p, st } = await solo({}); p.gameMode = "Creative"; const go = async (...picks) => { const seen = answer(p, TAB.admin, ...picks); await open(W, p); await W.run(20); seen.forEach((f) => proper(W, f)); return seen; };
  await go("Add a person"); assert.equal(W.ours("civilian").length, 1); W.look(p, 90); await go("Add a person he wears"); assert.equal(W.ours("civilian").length, 2); assert.equal(W.ours("civilian").filter((e) => e.dyn.get("gs:worn")).length, 1); W.look(p, 180); await go("Add a Coinmaw"); W.look(p, 270); await go("Add a Crease"); assert.equal(W.ours("coinmaw").length + W.ours("crease").length, 2);
  let seen = await go("Put him into the nearest person"); assert.match(strip(body(seen.at(-1))), /He is in .+ now/); assert.match(strip(body(seen.at(-1))), /He is in:/); st.hex = 5; st.cool.fan = W.tick + 999; await go("Fill Hex"); assert.equal(st.hex, 100); assert.deepEqual(st.cool, {}); await go("20 stamps"); assert.equal(st.stamps, 23); await go("Open every shop"); assert.equal(st.skills.size, Object.keys(W.text.SKILLS).length); assert.equal(new Set(p.inv.slots.filter(Boolean).map((s) => s.typeId)).size, 7, "all seven items");
  seen = await go("Next draw wins"); assert.match(strip(body(seen.at(-1))), /next street wins/); assert.ok(st.rigged); seen = await go("Clear all creatures"); assert.match(strip(body(seen.at(-1))), /4 creatures gone/); assert.equal(W.ours("civilian").length + W.ours("coinmaw").length + W.ours("crease").length, 0); seen = await go("Put him into"); assert.match(strip(body(seen.at(-1))), /Nobody near/);
  p.gameMode = "Survival"; p.commandPermissionLevel = 1; const t0 = W.tick; assert.equal(W.cast.use(p.$h, "open_arcade"), true); await W.until("the rigged night", () => st.night, 700); assert.ok(W.tick - t0 < 400, "on the first draw"); W.seq.stop(st.night.job); await W.run(10); await go("Start over", "Start over"); assert.equal(st.stamps, 3); assert.equal(st.skills.size, 2); await W.run(80); clean(W);
  answer(p, TAB.admin, "Play the reveal"); await open(W, p); await W.run(20); assert.ok(st.locked, "scene runs"); await W.until("over", () => !st.locked, 400); await W.run(20); assert.equal(W.ours("lodger").length, 0); assert.equal(W.ours("civilian").length, 1); clean(W); tidy(W, p);
});
test("who is an admin", async () => {
  const { W, p } = await solo({}); assert.equal(W.admin.isAdmin(p.$h), false); p.gameMode = "Creative"; assert.equal(W.admin.isAdmin(p.$h), true, "alone in a creative world"); const q = await W.join("Ben"); assert.equal(W.admin.isAdmin(p.$h), false, "not with others around"); p.playerPermissionLevel = 2; assert.equal(W.admin.isAdmin(p.$h), true); q.commandPermissionLevel = 1; assert.equal(W.admin.isAdmin(q.$h), true); assert.equal(W.$.customCommands.get("gs:admin").c.permissionLevel, 1); clean(W);
});
test("leaving with the book open, or a chat that is still closing", async () => {
  const { W, p, st } = await solo({}); let n = 0; p.formResponder = () => (++n < 4 ? { canceled: true, cancelationReason: "UserBusy" } : { canceled: true, cancelationReason: "UserClosed" }); await open(W, p); await W.run(60); assert.equal(n, 4, "tries again"); assert.equal(st.book, false); p.formResponder = undefined; await open(W, p); W.leave(p); await W.run(20); clean(W);
});

test("the line on the screen says what is going on", async () => {
  const { W, p, st } = await solo({ skills: "all" }), line = () => W.hudjs.compose(p.$h, st); p.selectedSlotIndex = 8; await W.run(8); st.hex = 130; await W.run(2); st.shout = undefined; assert.equal(line(), "", "nothing to say"); p.selectedSlotIndex = 0; await W.run(8); assert.equal(line(), "§g§s§g§7§h§2§0§r"); st.hex = 65; assert.ok(line().startsWith("§g§s§g§7§h§1§0"), line().replaceAll("§", "&")); st.hex = 0; assert.ok(line().includes("§h§0§0"));
  st.set.hud = false; assert.equal(line(), ""); st.set.hud = true; W.state.shout(st, "Hello", 40); assert.ok(line().endsWith("§g§4§rHello")); st.cine = { who: "the lodger", text: "Oh." }; assert.equal(strip(line()), "the lodger\nOh."); assert.ok(line().includes("§g§3") && !line().includes("§g§7"), "no lanterns in a scene"); st.cine = undefined;
  st.night = { till: W.tick + 20 * 45, lasts: 1200, prize: "gold" }; assert.ok(line().includes("§g§1§p§4§q§5"), line().replaceAll("§", "&")); st.night = undefined; const sent = W.$.actionbars.length; await W.run(100); assert.ok(W.$.actionbars.length - sent >= 4, "sent again every second"); clean(W); void told;
});

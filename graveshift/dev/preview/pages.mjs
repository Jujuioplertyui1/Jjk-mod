/** Plays the book and the HUD in the simulator and writes down what a phone would be sent, for jsonui.py to draw. */
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";
import { answer, dummy, solo } from "../tests/helpers.mjs";

const out = {}, TAB = { moves: 0, street: 1, sense: 2, haunts: 3, settings: 4, admin: 5 };
const note = (name, f, hover) => { const b = f.parts.filter((x) => x.type === "button"); out[name] = { form: { title: f.title, body: f.parts.find((x) => x.type === "body").label, buttons: b.map((x) => ({ text: x.label, icon: x.icon ?? null })) }, ...(hover === undefined ? {} : { hover }) }; };
const book = async (W, p, ...picks) => { const seen = answer(p, ...picks); W.command(p, "gs:book"); await W.run(30); return seen; };
const bar = (name, W, p) => { out[name] = { bar: W.hudjs.compose(p.$h, W.st(p)) }; };

{ // somebody new
  const { W, p, st } = await solo({}); let s = await book(W, p, TAB.street, TAB.sense, TAB.haunts, TAB.settings); note("moves_new", s[0], 6); note("street_new", s[1]); note("sense_new", s[2]); note("haunts_new", s[3], 7); note("settings", s[4], 6); st.pick = "open"; s = await book(W, p, TAB.street); note("street_poor", s[1]);
}
{ // halfway through the night
  const { W, p, st } = await solo({ skills: ["close", "half", "bell", "door", "extra", "long"] }); st.hex = 17; st.cool.closing_time = W.tick + 75; st.stamps = 4; st.earned = 17; st.pick = "trap"; st.met = { coinmaw: 3, crease: 0 }; let s = await book(W, p, TAB.street, TAB.haunts); note("moves_half", s[0]); note("street_half", s[1], 14); note("haunts_half", s[2]);
}
{ // everything open, in the middle of it
  const { W, p, st } = await solo({ skills: "all" }); p.gameMode = "Creative"; st.stamps = 12; st.earned = 60; st.met = { coinmaw: 12, crease: 7, lodger: 1 }; st.haunt = "lodger";
  const q = await W.join("Steve_the_Second", { x: 9.5, y: 64, z: 9.5 }); W.people.person(W.ov.$h, { x: .5, y: 64, z: 4.5 }, { look: "nurse", name: "Hana" }); W.people.person(W.ov.$h, { x: -4.5, y: 64, z: 7.5 }, { look: "baker", name: "Otto", worn: true }); W.spawn("gs:coinmaw", { x: -12.5, y: 64, z: 12.5 }); W.spawn("gs:crease", { x: 6.5, y: 64, z: 21.5 }); W.spawn("gs:lodger", { x: 3.5, y: 64, z: 30.5 }); W.st(q).night = { till: 1e9, lasts: 1, prize: "gold" }; await W.run(4); W.brain.daze(W.ours("lodger")[0].$h); p.commandPermissionLevel = 2;
  let s = await book(W, p, TAB.street, TAB.sense, "Look around", TAB.haunts, TAB.admin, "20 stamps"); note("moves_all", s[0], 14); st.pick = "encore"; note("street_all", s[1]); note("sense_open", s[3]); note("haunts_all", s[4]); note("admin", s[5], 8); note("admin_said", s[6]);
  await W.run(40); W.lookAt(p, { x: .5, y: 65.4, z: 4.5 }); const a = answer(p, 1); W.cast.use(p.$h, "hex_sense"); await W.run(10); note("ask", a[0], 0); const r = await book(W, p, TAB.settings, "Take my stamps back", 1); note("ask_respec", r[2]);
  W.st(q).night = undefined; st.night = { till: W.tick + 20 * 45, lasts: 1200, prize: "gold" }; const n = await book(W, p); note("moves_night", n[0]);
}
{ // the lines on the screen
  const { W, p, st } = await solo({ skills: "all" }); st.hex = 71; bar("hud_hex", W, p); W.state.shout(st, W.text.T.noHex, 40); st.hex = 4; bar("hud_empty", W, p); st.hex = 130; W.state.shout(st, "§lClosing Time", 40); W.cast.use(p.$h, "hex_sense"); await W.run(10); W.state.shout(st, "§7Hana, nurse§r\nTwelve hours on, and then the walk home.", 40); bar("hud_sense", W, p); W.cast.use(p.$h, "hex_sense"); await W.run(30);
  const t = dummy(W, 4); st.hex = 130; W.cast.use(p.$h, "open_arcade"); await W.until("live", () => W.domain.street()?.live, 200); const D = W.domain.street(); await W.until("rules", () => st.cine?.text, 200); bar("hud_rules", W, p); await W.until("free", () => D.till !== Infinity, 200); st.hex = 50; W.hurtjs.hurt(p.$h, t.$h, 9); await W.run(20); bar("hud_street", W, p); W.domain.force(p.$h); await W.until("reach", () => D.showing, 300); await W.run(8); bar("hud_reach", W, p); await W.until("night", () => st.night, 300); await W.run(60); bar("hud_night", W, p); W.state.shout(st, `§6${W.text.T.hot}`, 40); bar("hud_night_text", W, p);
  st.night = undefined; st.cine = { who: "the lodger", text: "I did wonder who would notice." }; bar("hud_scene", W, p); st.cine = undefined; out.hud_other = { bar: "Another pack's text" };
}
mkdirSync(dirname(process.argv[2]), { recursive: true }); writeFileSync(process.argv[2], JSON.stringify(out, null, 1)); process.stdout.write(`${Object.keys(out).length} screens\n`);

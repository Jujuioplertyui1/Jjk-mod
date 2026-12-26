/** Test driver: boots a fresh copy of the pack against a fresh mock and offers player-level actions. */
import "./hooks.mjs";
import { pathToFileURL } from "node:url";
import { join as pjoin } from "node:path";
import { readdirSync } from "node:fs";
import { ROOT, emitterCost, lang } from "./packdata.mjs";

let n = 0;
/** Deterministic Math.random, so a failing run can be repeated. */
export function seed(s) { Math.random = () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

/** @param {{seed?:number, noCurses?:boolean, boot?:boolean}} o */
export async function boot(o = {}) {
  seed(o.seed ?? 1); const w = ++n, q = `?w=${w}`;
  const url = (f) => `${pathToFileURL(pjoin(ROOT, "JJK_BP/scripts", f)).href}${q}`;
  const mc = await import(`${pathToFileURL(pjoin(import.meta.dirname, "server.mjs")).href}${q}`);
  const sui = await import(`${pathToFileURL(pjoin(import.meta.dirname, "server-ui.mjs")).href}${q}`);
  const { $ } = mc;
  const con = {}; for (const k of ["warn", "error", "log"]) { con[k] = console[k]; }
  $.console = [];
  console.warn = (...a) => $.console.push(["warn", a.map(String).join(" ")]); console.error = (...a) => $.console.push(["error", a.map(String).join(" ")]);
  if (o.saved) for (const [k, v] of o.saved) $.saved.set(k, v);
  if (o.noCurses !== false) $.difficulty = o.difficulty ?? "Normal";
  const mod = {}; mod.config = await import(url("config.js"));
  if (o.noCurses) mod.config.SPAWN.chance = 0; // the director is tested on its own
  o.config?.(mod.config);
  await import(url("main.js"));
  for (const f of readdirSync(pjoin(ROOT, "JJK_BP/scripts")).filter((x) => x.endsWith(".js") && x !== "main.js")) mod[f.slice(0, -3)] = await import(url(f));
  mc.startup();
  const W = {
    $, mc, sui, ...mod, lang, con,
    get tick() { return $.tick; },
    async run(k = 1) { for (let i = 0; i < k; i++) { $.tick++; mc.physics(); mc.flush(); mc.runTimers(); mc.flush(); for (let j = 0; j < 4; j++) await 0; } return W; },
    async join(name, loc = { x: .5, y: 64, z: .5 }, dim) { const p = mc.join(name, loc, dim); mc.flush(); for (let j = 0; j < 4; j++) await 0; return p; },
    leave(p) { mc.leave(p); mc.flush(); },
    /** A real swing: before-event, damage, after-events, all in the current tick. */
    attack(a, t, dmg = 1) { const r = mc.hitContact(a, t, dmg); mc.flush(); return r; },
    spawn(type, loc, dim = "overworld") { const h = mc.dimRaw(dim).spawnEntity(type, loc); mc.flush(); return mc.raw(h); },
    /** Taps a creature: the button on the screen, or an empty hand. */
    tap(p, e) { const itemStack = p.inv.getItem(p.selectedSlotIndex), ev = { cancel: false, player: p.$h, target: e.$h, itemStack }; mc.emitBefore("playerInteractWithEntity", ev); if (!ev.cancel) mc.fire("playerInteractWithEntity", () => ({ player: p.$h, target: e.$h, beforeItemStack: itemStack, itemStack })); mc.flush(); },
    /** An event of the entity file that the game itself would have fired, e.g. by a sensor. */
    hear(e, eventId) { e.event(eventId); mc.fire("dataDrivenEntityTrigger", () => ({ entity: e.$h, eventId, getModifiers: () => [] })); mc.flush(); },
    /** The chunk of a creature was unloaded and comes back: the script has to start over with it. */
    reload(e) { mc.fire("entityLoad", () => ({ entity: e.$h })); mc.flush(); },
    /** Sneaks out of a seat. */
    dismount(p) { mc.dismount(p); },
    /** Moves the item into the hand and taps Use. `sneak` holds sneak for the tap. */
    use(p, item, { sneak = false } = {}) {
      let i = p.inv.slots.findIndex((s) => s?.typeId === item);
      if (i < 0) { p.inv.setItem(8, new mc.ItemStack(item)); i = 8; }
      if (i > 8) { p.inv.swapItems(i, 8, p.inv.$h); i = 8; } p.slot = i; const was = p.isSneaking; p.isSneaking = sneak; p.buttons.Sneak = sneak ? "Pressed" : "Released"; mc.useItem(p, p.inv.getItem(i)); mc.flush(); if (!sneak) p.isSneaking = was; return W;
    },
    /** A finger on a slot of the hotbar, or on a HUD button, which is the same thing to the game. */
    touch(p, slot) { p.selectedSlotIndex = slot; mc.flush(); },
    press(p, b, st = "Pressed") { p.buttons[b] = st; mc.fire("playerButtonInput", () => ({ player: p.$h, button: b, newButtonState: st })); mc.flush(); },
    die(p) { p.kill(); mc.flush(); }, respawn(p, l = { x: .5, y: 64, z: .5 }) { mc.respawn(p, l); mc.flush(); },
    changeDim(p, d, l = { x: .5, y: 64, z: .5 }) { p.teleport(l, { dimension: mc.dimRaw(d).$h }); mc.flush(); },
    st: (p) => mod.state.getState(p.$h),
    grade(p, i) { mod.state.setGrade(p.$h, i); W.st(p).ce = mod.config.GRADES[i].maxCe; },
    /** Another technique with its items, at a grade that has every move unless told otherwise. */
    technique(p, key, grade = 4) { mod.state.setTechnique(p.$h, key); W.grade(p, grade); mod.abilities.giveKit(p.$h); },
    /** A projectile in flight. Like the real ones it has its speed and owner before any script hears of it. */
    shoot(type, from, vel, owner, dim = "overworld") { const e = mc.raw(mc.dimRaw(dim).spawnEntity(type, from)); e.vel = { ...vel }; e.owner = owner; mc.flush(); return e; },
    look(p, yaw, pitch = 0) { p.rot = { x: pitch, y: yaw }; }, // yaw 0 = +Z
    ov: mc.dimRaw("overworld"), emitterCost,
    /** Everything that must be clean at the end of any test. */
    problems() { return [...$.errors.map((e) => e.text), ...$.console.filter(([k]) => k === "error" || k === "warn").map((c) => c.join(": ")), ...[...$.missing].map((m) => `mock lacks ${m}`), ...[...$.unknown].map((m) => `not in typings: ${m}`), ...new Set($.warnings)]; },
    resetLogs() { for (const k of ["particles", "sounds", "commands", "actionbars", "titles", "hudParts", "messages", "damage", "blockEdits", "impulses", "teleports", "touched"]) $[k].length = 0; },
    since(k, t) { return $[k].filter((x) => x.tick >= t); },
  };
  return W;
}

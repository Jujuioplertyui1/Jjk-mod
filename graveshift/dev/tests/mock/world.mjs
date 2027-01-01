/** Test driver: boots a fresh copy of the pack against a fresh mock and offers player-level actions. */
import "./hooks.mjs";
import { pathToFileURL } from "node:url";
import { join as pjoin } from "node:path";
import { ROOT, emitterCost, lang } from "./packdata.mjs";

let n = 0;
/** Deterministic Math.random, so a failing run can be repeated. */
export function seed(s) { Math.random = () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const MODULES = { state: "state", cast: "moves/cast", domain: "domain/domain", arena: "domain/arena", draw: "domain/draw", jackpot: "domain/jackpot", brain: "haunts/brain", director: "haunts/director", crease: "haunts/crease", people: "lodger/people", sense: "lodger/sense", callout: "lodger/callout", reveal: "lodger/reveal", fight: "lodger/fight", items: "items", menu: "ui/menu", admin: "ui/admin", hudjs: "ui/hud", forms: "ui/forms", seq: "core/seq", hurtjs: "core/hurt", fxjs: "core/fx", text: "text", tables: "data/tables", pages: "data/pages" };

/** @param {{seed?:number, wild?:boolean, saved?:Map<string, any>, world?:Map<string, any>, config?:(c:any)=>void}} o  wild: haunts and people turn up by themselves */
export async function boot(o = {}) {
  seed(o.seed ?? 1); const w = ++n, q = `?w=${w}`;
  const url = (f) => `${pathToFileURL(pjoin(ROOT, "BP/scripts", f)).href}${q}`;
  const mc = await import(`${pathToFileURL(pjoin(import.meta.dirname, "server.mjs")).href}${q}`);
  const { $ } = mc;
  $.console = []; for (const k of ["warn", "error"]) console[k] = (...a) => $.console.push([k, a.map(String).join(" ")]);
  for (const [k, v] of o.saved ?? []) $.saved.set(k, v); for (const [k, v] of o.world ?? []) $.worldProps.set(k, v);
  const mod = { config: await import(url("config.js")) };
  if (!o.wild) { mod.config.WORLD.hauntEvery = 1e9; mod.config.WORLD.peopleEvery = 1e9; }
  o.config?.(mod.config);
  await import(url("main.js"));
  for (const m in MODULES) mod[m] = await import(url(`${MODULES[m]}.js`));
  mc.startup();
  const settle = async () => { for (let j = 0; j < 6; j++) await 0; };
  const W = {
    $, mc, ...mod, lang, ov: mc.dimRaw("overworld"), emitterCost,
    get tick() { return $.tick; }, moveUrl: url,
    async run(k = 1, each) { for (let i = 0; i < k; i++) { $.tick++; mc.physics(); mc.flush(); mc.runTimers(); mc.flush(); await settle(); if (each && await each(i) === false) break; } return W; },
    /** Runs until something is true; says so when it never happens. */
    async until(what, test, most = 600) { for (let i = 0; i < most; i++) { if (test()) return i; await W.run(1); } throw new Error(`never happened within ${most} ticks: ${what}`); },
    async join(name, loc = { x: .5, y: 64, z: .5 }, dim) { const p = mc.join(name, loc, dim); mc.flush(); await settle(); return p; },
    leave(p) { mc.leave(p); mc.flush(); },
    /** A real swing: before-event, damage, after-events, all in the current tick. */
    attack(a, t, dmg = 1) { const r = mc.hitContact(a, t, dmg); mc.flush(); return r; },
    spawn(type, loc, dim = "overworld") { const h = mc.dimRaw(dim).spawnEntity(type, loc); mc.flush(); return mc.raw(h); },
    /** Moves the item into the hand and taps Use. `sneak` holds sneak for the tap. */
    use(p, item, { sneak = false } = {}) {
      const id = item.includes(":") ? item : `gs:${item}`; let i = p.inv.slots.findIndex((s) => s?.typeId === id);
      if (i < 0) { p.inv.setItem(8, new mc.ItemStack(id)); i = 8; }
      if (i > 8) { p.inv.swapItems(i, 8, p.inv.$h); i = 8; } p.selectedSlotIndex = i; p.isSneaking = sneak; mc.useItem(p, p.inv.getItem(i)); mc.flush(); p.isSneaking = false; return W;
    },
    /** A tap on somebody with whatever is in the hand. */
    tap(p, e) { const ev = { cancel: false, player: p.$h, target: e.$h, itemStack: p.inv.getItem(p.selectedSlotIndex) }; mc.emitBefore("playerInteractWithEntity", ev); mc.flush(); return ev.cancel; },
    press(p, b, s = "Pressed") { mc.fire("playerButtonInput", () => ({ player: p.$h, button: b, newButtonState: s })); mc.flush(); },
    die(p) { p.kill(); mc.flush(); }, respawn(p, l = { x: .5, y: 64, z: .5 }) { mc.respawn(p, l); mc.flush(); },
    command(p, name) { const r = $.customCommands.get(name).f({ sourceEntity: p.$h, sourceType: "Entity" }); return r; },
    st: (p) => mod.state.state(p.$h),
    look(p, yaw, pitch = 0) { p.rot = { x: pitch, y: yaw }; }, // yaw 0 = +Z
    /** Turns somebody's eyes to a point. */
    lookAt(p, t) { const h = p.getHeadLocation(), dx = t.x - h.x, dy = t.y - h.y, dz = t.z - h.z; p.rot = { x: -Math.atan2(dy, Math.hypot(dx, dz)) * 180 / Math.PI, y: -Math.atan2(dx, dz) * 180 / Math.PI }; },
    /** What of ours stands in the world. */
    props: (family) => [...$.entities.values()].filter((e) => e.typeId.startsWith("gs:") && (!family || e.fam.has(family))),
    ours: (id) => [...$.entities.values()].filter((e) => e.typeId === `gs:${id}`),
    /** Everything that must be clean at the end of any test. */
    problems() { return [...$.errors.map((e) => e.text), ...$.console.map((c) => c.join(": ")), ...[...$.missing].map((m) => `mock lacks ${m}`), ...[...$.unknown].map((m) => `not in typings: ${m}`), ...new Set($.warnings)]; },
    resetLogs() { for (const k of ["particles", "sounds", "commands", "actionbars", "titles", "messages", "damage", "blockEdits", "impulses", "teleports", "touched", "fades", "shakes", "anims"]) $[k].length = 0; },
    since(k, t) { return $[k].filter((x) => x.tick >= t); },
  };
  return W;
}

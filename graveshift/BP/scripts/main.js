/** Graveshift: Last Light Arcade. Everything starts here. */
import { CommandPermissionLevel, CustomCommandStatus, Player, system, world } from "@minecraft/server";
import { STAMPS } from "./config.js";
import { hear, now, say } from "./core/fx.js";
import { health, isFamily, isSafe, isStaged, plain, sawHurt } from "./core/hurt.js";
import { release } from "./core/scene.js";
import { later, report, tick } from "./core/seq.js";
import { dot, flat, sub } from "./core/vec.js";
import { facing } from "./core/space.js";
import { sweep } from "./domain/arena.js";
import { bringBack, inStreet, left } from "./domain/domain.js";
import { refuseDeath } from "./domain/jackpot.js";
import { open as helpless, scan, think } from "./haunts/brain.js";
import "./haunts/coinmaw.js";
import "./haunts/crease.js";
import { direct } from "./haunts/director.js";
import { kit, register } from "./items.js";
import { inherit } from "./lodger/fight.js";
import { chat, settle } from "./lodger/people.js";
import "./lodger/sense.js";
import "./moves/bell_ringer.js";
import "./moves/closing_time.js";
import "./moves/lucky_draw.js";
import { falling } from "./moves/side_door.js";
import { award, breathe, forget, save, shout, state, touch } from "./state.js";
import { NAME, T } from "./text.js";
import { hud } from "./ui/hud.js";
import { openBook } from "./ui/menu.js";

system.beforeEvents.startup.subscribe(({ itemComponentRegistry, customCommandRegistry }) => {
  register(itemComponentRegistry, (p) => openBook(p));
  customCommandRegistry.registerCommand({ name: "gs:book", description: `Opens the ${NAME.book}`, permissionLevel: CommandPermissionLevel.Any, cheatsRequired: false }, ({ sourceEntity }) => {
    if (!(sourceEntity instanceof Player)) return { status: CustomCommandStatus.Failure };
    system.run(() => openBook(sourceEntity)); return { status: CustomCommandStatus.Success };
  });
  customCommandRegistry.registerCommand({ name: "gs:admin", description: `Opens the ${NAME.book} on the admin page`, permissionLevel: CommandPermissionLevel.GameDirectors, cheatsRequired: false }, ({ sourceEntity }) => {
    if (!(sourceEntity instanceof Player)) return { status: CustomCommandStatus.Failure };
    system.run(() => openBook(sourceEntity, "admin")); return { status: CustomCommandStatus.Success };
  });
});

// ------------------------------------------------------------------ blows, before they land
world.beforeEvents.entityHurt.subscribe((ev) => {
  const e = ev.hurtEntity, by = ev.damageSource.damagingEntity, cause = ev.damageSource.cause;
  if (isSafe(e.id)) { ev.cancel = true; return; }
  // the small bite the game makes for our mobs: only the blows we staged count
  if (by && !isStaged() && /^gs:(coinmaw|crease|lodger|lodger_core)$/.test(by.typeId)) { ev.cancel = true; return; }
  if (cause === "fall" && falling.has(e.id)) { ev.cancel = true; return; }
  if (helpless.has(e.id)) ev.damage *= 1.5;
  const mine = by instanceof Player && by.id !== e.id && !isStaged();
  if (mine && !(e instanceof Player)) plain(by, e, ev.damage);
  if (e.typeId === "gs:lodger") {
    // he leaves when he wants to: never below half before he has moved, never dead before his last line
    const hp = health(e), moved = e.getDynamicProperty("gs:moved") === true, floor = moved ? 1 : 90;
    if (hp - ev.damage <= (moved ? 0 : floor)) { ev.damage = Math.max(0, hp - floor); if (moved && !e.getDynamicProperty("gs:ending")) { const id = e.id; system.run(() => { const him = world.getEntity(id); if (him) { him.setDynamicProperty("gs:ending", true); reward(him); } }); } }
    return;
  }
  if (!(e instanceof Player)) return;
  const st = state(e); st.hurtAt = now();
  const from = by?.location ?? ev.damageSource.damagingProjectile?.location;
  if (st.guard && from && dot(flat(sub(from, e.location)), facing(e)) > .2) { ev.cancel = true; st.guard.blocked++; return; }
  if (mine) plain(by, e, ev.damage);
  refuseDeath(ev, st);
});
const credit = new Map();
world.afterEvents.entityHurt.subscribe(({ hurtEntity: e, damageSource: { damagingEntity: by } }) => {
  sawHurt(e.id);
  if (by instanceof Player && e.isValid && isFamily(e, "haunt")) { let c = credit.get(e.id); if (!c) credit.set(e.id, (c = new Map())); c.set(by.id, now()); }
});

/** Stamps for everybody who had a hand in it. */
function reward(e) {
  const n = STAMPS[e.typeId], c = credit.get(e.id), key = e.typeId === "gs:lodger_core" ? "lodger" : e.typeId.slice(3); credit.delete(e.id); if (!n || !c) return;
  for (const [id, at] of c) { const p = world.getEntity(id); if (!(p instanceof Player) || now() - at > 600) continue; const st = state(p); st.met[key] = (st.met[key] === true ? 0 : st.met[key] ?? 0) + 1; touch(st); hear(p, award(p, n) ? "right" : "ui_buy", { volume: .7 }); }
}
world.afterEvents.entityDie.subscribe(({ deadEntity: e, damageSource: { damagingEntity: by } }) => {
  try {
    if (e instanceof Player) { const st = state(e); st.hex = Math.max(st.hex, 40); touch(st); if (by?.isValid && by.typeId === "gs:lodger") inherit(by, e.name); return; }
    if (e.typeId.startsWith("gs:")) reward(e);
  } catch (x) { report("die", x); }
});

// ------------------------------------------------------------------ the street is not for building
world.beforeEvents.playerBreakBlock.subscribe((ev) => { if (inStreet(ev.player)) ev.cancel = true; });
world.beforeEvents.playerInteractWithBlock.subscribe((ev) => { if (inStreet(ev.player)) ev.cancel = true; });
world.beforeEvents.playerInteractWithEntity.subscribe((ev) => { if (ev.target.typeId === "gs:civilian" && !ev.itemStack?.typeId.startsWith("gs:") && ev.itemStack?.typeId !== "minecraft:name_tag") { ev.cancel = true; const { player, target } = ev; system.run(() => { if (target.isValid && player.isValid) chat(player, target); }); } });

// ------------------------------------------------------------------ coming and going
world.afterEvents.playerSpawn.subscribe(({ player: p, initialSpawn }) => {
  if (!initialSpawn) return;
  release(p); for (const tag of ["gs_shut", "gs_street", "gs_night", "gs_sense", "gs_room"]) try { p.fogSettings.remove(tag); } catch { /* none */ }
  const st = state(p); if (!st.kit) { st.kit = true; save(p, st); later(40, () => { if (!p.isValid) return; kit(p); say(p, `§6${T.welcome}`); shout(st, T.welcome, 120); }); }
  later(5, () => { if (p.isValid) bringBack(p); });
});
world.beforeEvents.playerLeave.subscribe(({ player: p }) => { const st = state(p); save(p, st); });
world.afterEvents.playerLeave.subscribe(({ playerId }) => { left(playerId); forget(playerId); });
world.afterEvents.entitySpawn.subscribe(({ entity: e }) => { try { if (e.isValid && e.typeId.startsWith("gs:")) { if (e.typeId === "gs:civilian") later(2, () => { if (e.isValid) settle(e); }); think(e); } } catch { /* gone again */ } });
/** Skipping a scene one has seen before. */
world.afterEvents.playerButtonInput.subscribe(({ player: p }) => { state(p).skip = now(); });
world.afterEvents.playerSwingStart.subscribe(({ player: p }) => { state(p).skip = now(); });

// ------------------------------------------------------------------ one clock for everything
let swept = false;
world.afterEvents.worldLoad.subscribe(() => system.runInterval(() => {
  const n = now();
  for (const step of [tick, () => breathe(n), () => hud(n), () => direct(n)]) try { step(); } catch (e) { report("clock", e); }
  if (n % 40 === 0) { scan(); if (!swept) try { swept = sweep(); } catch (e) { swept = true; report("sweep", e); } }
}, 1));

/**
 * Quiet life around each player. It answers the place (light, depth), the player (sprinting)
 * and curses nearby, at random intervals with long gaps. Everything is client-side for that one player.
 * Cost per check and player: at most two light reads, one block read, one short entity query.
 */
import { MolangVariableMap, system, world } from "@minecraft/server";
import { isHidden } from "./brain.js";
import { CURSES, LOOP } from "./config.js";
import { isDark } from "./curses.js";
import { dustTint, groundUnder, particleLevel } from "./fx.js";
import { getState } from "./state.js";

/** @typedef {import("@minecraft/server").Player} Player */

const AMB = {
  curseRadius: 18,
  deepSky: 3, // sky light at or under this = under a roof of rock
  nearDanger: 9, // blocks: heartbeat quickens inside this
  nearDisguise: 5, // blocks: a curse in disguise is only felt this close
  hushAfter: 160, // ticks without a hit before a fight counts as over
  hushFor: [500, 900], // silence that follows
  droneGap: [700, 1800],
};

/** @type {Map<string, { drone: number, beat: number, quietUntil: number, fought: number }>} */
const memory = new Map();
/** @param {number[]} range */
const between = ([a, b]) => a + Math.random() * (b - a);

/** @param {Player} player @param {string} id @param {{x:number,y:number,z:number}} loc @param {Record<string, number>} vars */
function puff(player, id, loc, vars) {
  try {
    const map = new MolangVariableMap();
    for (const k in vars) map.setFloat(`variable.${k}`, vars[k]);
    player.spawnParticle(`jjk:${id}`, loc, map);
  } catch {
    // unloaded chunk
  }
}

/** @param {Player} player @param {number} amt
 * Flecks thrown up behind running feet, a few per check at uneven moments. */
function disturb(player, amt) {
  const ground = groundUnder(player);
  if (!ground) return;
  const green = /grass|moss|leaves|podzol|azalea/.test(ground);
  const tint = dustTint(ground);
  for (let i = 0; i < 3; i++) {
    system.runTimeout(() => {
      try {
        if (!player.isValid || !player.isSprinting || !player.isOnGround) return;
        const v = player.getVelocity();
        const l = Math.hypot(v.x, v.z) || 1;
        const p = player.location;
        const shade = 0.85 + Math.random() * 0.3;
        puff(player, green && i < 2 ? "amb_fleck" : "amb_dust", { x: p.x - (v.x / l) * 0.35, y: p.y + 0.1, z: p.z - (v.z / l) * 0.35 }, {
          amt, dx: -v.x / l, dz: -v.z / l, r: tint.r * shade, g: tint.g * shade, b: tint.b * shade,
        });
      } catch {
        // left mid-step
      }
    }, 1 + i * 12 + Math.floor(Math.random() * 10));
  }
}

/** @param {Player} player */
function senseCurses(player) {
  const head = player.getHeadLocation();
  const view = player.getViewDirection();
  /** @type {{ near: number, unseen?: { x: number, y: number, z: number } }} */
  const found = { near: Infinity };
  for (const type in CURSES) {
    for (const e of player.dimension.getEntities({ type, location: head, maxDistance: AMB.curseRadius, closest: 3 })) {
      const p = e.location;
      const d = Math.hypot(p.x - head.x, p.y - head.y, p.z - head.z) || 1;
      if (d > AMB.nearDisguise && isHidden(e)) continue;
      const facing = ((p.x - head.x) * view.x + (p.y - head.y) * view.y + (p.z - head.z) * view.z) / d;
      if (d < found.near) {
        found.near = d;
        found.unseen = facing < 0.45 ? { ...p } : undefined;
      }
    }
  }
  return found;
}

/** @param {Player} player @param {number} now */
function breathe(player, now) {
  const st = getState(player);
  const level = particleLevel(player);
  if (!st?.settings?.ambience) return;
  let m = memory.get(player.id);
  if (!m) memory.set(player.id, (m = { drone: now + between(AMB.droneGap) / 3, beat: 0, quietUntil: 0, fought: 0 }));

  // The hush after a fight: one exhale, then the world holds still for a while.
  const lastHit = st.lastHitTick;
  if (lastHit > 0 && now - lastHit < AMB.hushAfter) m.fought = now;
  else if (m.fought) {
    m.fought = 0;
    m.quietUntil = now + between(AMB.hushFor);
    m.drone = m.quietUntil + between(AMB.droneGap) / 2;
    player.playSound("jjk.amb_hush", { volume: 0.35, pitch: 0.95 + Math.random() * 0.1 });
  }

  if (level.ambience && player.isSprinting && player.isOnGround && !player.isInWater) disturb(player, level.mult);

  const dim = player.dimension;
  const head = player.getHeadLocation();
  if (!dim.isChunkLoaded(head)) return;
  const dark = isDark(dim, head);
  const { near, unseen } = senseCurses(player);
  const deep = dark && (dim.id !== "minecraft:overworld" || dim.getSkyLightLevel(head) <= AMB.deepSky);

  // Motes: a few in deep dark, more when a curse is near. Lifetimes keep them at 12 or fewer.
  if (level.ambience && dark && (near < Infinity || (deep && Math.random() < 0.6))) {
    const v = player.getViewDirection();
    puff(player, "amb_mote", { x: head.x + v.x * 3, y: head.y + 0.2, z: head.z + v.z * 3 }, { amt: level.mult * (near < Infinity ? 1 : 0.6) * (player.isSprinting ? 0.5 : 1) });
  }

  // A curse behind you is felt before it is seen. Closer beats sooner. This is a warning, so the hush does not mute it.
  if (unseen && now >= m.beat) {
    const close = near < AMB.nearDanger;
    player.playSound("jjk.amb_heartbeat", { volume: close ? 0.55 : 0.3, pitch: close ? 1.1 : 0.96 });
    m.beat = now + (close ? 40 : 100) + Math.random() * 60;
  }
  if (deep && now >= m.drone && now >= m.quietUntil) {
    // from the curse when there is one, otherwise from somewhere out of view
    const a = Math.random() * Math.PI * 2;
    player.playSound("jjk.amb_drone", {
      location: unseen ?? { x: head.x + Math.cos(a) * 7, y: head.y - 1, z: head.z + Math.sin(a) * 7 },
      volume: 0.4 + Math.random() * 0.2,
      pitch: 0.85 + Math.random() * 0.25,
    });
    m.drone = now + between(AMB.droneGap);
  }
}

export function registerAmbience() {
  system.runInterval(() => {
    const now = system.currentTick;
    for (const player of world.getPlayers()) {
      // spread the players over the interval so their checks never share a tick
      system.runTimeout(() => {
        try {
          if (player.isValid) breathe(player, now);
        } catch {
          // one player's trouble stays theirs
        }
      }, 1 + Math.floor(Math.random() * Math.min(20, LOOP.ambience - 1)));
    }
  }, LOOP.ambience);
  world.afterEvents.playerLeave.subscribe(({ playerId }) => memory.delete(playerId));
}

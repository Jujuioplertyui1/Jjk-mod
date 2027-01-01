/** The page for whoever runs the world: everything needed to try things out without waiting for them. */
import { CommandPermissionLevel, GameMode, PlayerPermissionLevel, world } from "@minecraft/server";
import { STAMPS } from "../config.js";
import { prop, remove, sound } from "../core/fx.js";
import { AROUND, footing } from "../core/space.js";
import { dist, place } from "../core/vec.js";
import { force, street } from "../domain/domain.js";
import { think } from "../haunts/brain.js";
import { give, itemOf, kit } from "../items.js";
import { isWorn, nameOf, nearPeople, person, wear } from "../lodger/people.js";
import { reveal } from "../lodger/reveal.js";
import { ready } from "../moves/cast.js";
import { maxHex, save, shout, startOver, touch } from "../state.js";
import { SKILLS, UI } from "../text.js";
import { ask } from "./forms.js";

/** Operators, and anybody alone in a creative world of their own. */
export const isAdmin = (p) => p.playerPermissionLevel === PlayerPermissionLevel.Operator || p.commandPermissionLevel >= CommandPermissionLevel.GameDirectors || (p.getGameMode() === GameMode.Creative && world.getAllPlayers().length === 1);

/** Room to stand a few steps in front of somebody. */
const inFront = (p) => { for (const n of [4, 3, 6, 2]) { const at = footing(p.dimension, place(p.location, p.getRotation().y, 0, 0, n), AROUND); if (at) return at; } return undefined; };

export function admin(p, st) {
  const A = UI.admin, D = A.done, dim = p.dimension, toward = p.getRotation().y + 180;
  const said = st.note; st.note = undefined;
  const tell = (text) => { st.note = text; return undefined; };
  const put = (make) => () => { const at = inFront(p); if (!at) return tell(D.noRoom); make(at); return false; };
  const closest = () => nearPeople(dim, p.location, 24)[0];
  const worn = nearPeople(dim, p.location, 48).filter(isWorn).slice(0, 3).map((e) => `${nameOf(e)}, ${Math.round(dist(e.location, p.location))} m`).join("\n");
  const list = {
    person: put((at) => { const e = person(dim, at, { yaw: toward }); if (e) shout(st, A.added(nameOf(e)), 60); }),
    worn: put((at) => { const e = person(dim, at, { yaw: toward, worn: true }); if (e) shout(st, A.addedWorn(nameOf(e)), 60); }),
    enter: () => { const e = closest(); if (!e) return tell(D.nobody); wear(e); sound(dim, "far_door", e.location, { volume: 1.5 }); return tell(`§l${A.entered(nameOf(e))}§r`); },
    reveal: () => { const e = closest() ?? person(dim, inFront(p) ?? p.location, { yaw: toward }); if (!e) return tell(D.noRoom); reveal(p, e, { rehearsal: true }); return false; },
    coinmaw: put((at) => think(prop(dim, "coinmaw", at, toward))), crease: put((at) => think(prop(dim, "crease", at, toward))),
    hex: () => { st.hex = maxHex(st); ready(st); touch(st); return tell(D.hex); },
    stamps: () => { st.stamps += 20; st.earned += 20; save(p, st); return tell(D.stamps); },
    all: () => { for (const k in SKILLS) { st.skills.add(k); const item = itemOf(k); if (item) give(p, item); } save(p, st); return tell(D.all); },
    win: () => tell(force(p) ? D.winNow : D.winLater),
    reset: async () => { if (await ask(p, A.sure)) { startOver(p, STAMPS.start); kit(p); tell(D.reset); } },
    clear: () => {
      let n = 0;
      for (const family of ["haunt", "civilian", ...(street() ? [] : ["gs_prop"])]) for (const e of dim.getEntities({ families: [family] })) { if (family !== "gs_prop") n++; remove(e); }
      return tell(D.clear(n));
    },
  };
  return { body: `${said ? `${said}\n\n` : ""}${A.body}${worn ? A.now(worn) : A.nowhere}`, buttons: Object.keys(list).map((k) => ({ text: A[k], pic: `plate_${k === "reset" || k === "clear" ? "red" : "steel"}`, go: list[k] })) };
}

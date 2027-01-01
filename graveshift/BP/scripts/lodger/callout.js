/** You think it is him. You had better be right. */
import { STAMPS } from "../config.js";
import { hear, puff, set, shakeOne, smack } from "../core/fx.js";
import { alive, hurt } from "../core/hurt.js";
import { run } from "../core/seq.js";
import { middle } from "../core/space.js";
import { dist, up } from "../core/vec.js";
import { CIV } from "../data/tables.js";
import { face, freeze, occupy, thaw } from "../haunts/brain.js";
import { act } from "../moves/cast.js";
import { award, shout, state, touch } from "../state.js";
import { CALL, T } from "../text.js";
import { ask } from "../ui/forms.js";
import { isWorn, kindOf, nameOf } from "./people.js";
import { reveal } from "./reveal.js";

/** Asks first. Then there is no taking it back. */
export async function callOut(p, e) {
  const st = state(p), name = nameOf(e); if (st.asking || st.locked) return;
  st.asking = true;
  let yes = false;
  try { yes = await ask(p, { title: CALL.title(name), body: CALL.body(name), yes: CALL.yes(name), no: CALL.no, face: kindOf(e) }); } finally { st.asking = false; }
  if (yes && alive(p) && alive(e) && !st.locked && e.dimension.id === p.dimension.id && dist(p.location, e.location) < 14) accuse(p, e);
}
export function accuse(p, e) {
  const st = state(p), name = nameOf(e);
  if (isWorn(e)) { st.calls++; award(p, STAMPS.callout); touch(st); reveal(p, e); return; }
  run("wrong", function* () {
    const dim = p.dimension; occupy(e, true); freeze(e); face(e, p.location);
    try {
      act(p, "point"); hear(p, "wrong"); yield 6;
      smack(dim, middle(e), { tint: "verm", size: .9, power: .2 }); puff(dim, "sparks_verm", up(e.location, 1.4)); shakeOne(p, .3, .3);
      hurt(p, e, 4, { silent: true }); st.hex = Math.max(0, st.hex - 30); touch(st); set(e, "act", CIV.cower);
      shout(st, `§c${T.wrong(name)}§r\n§7${T.wrongHurt}`, 80); yield 70;
    } finally { if (e.isValid) { occupy(e, false); set(e, "act", CIV.roam); thaw(e); } }
  });
}

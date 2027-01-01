/** The scene. Thirteen seconds, one body, one camera: the head turns first, he knocks, somebody says come in, and the door opens. */
import { LODGER, LOOK } from "../data/tables.js";
import { hear, now, peopleNear, prop, puff, remove, set, shakeOne } from "../core/fx.js";
import { alive, pin, shield, unshield } from "../core/hurt.js";
import { EASE, caption, enter, fade, leave, lens, perch, shot } from "../core/scene.js";
import { run } from "../core/seq.js";
import { footing } from "../core/space.js";
import { flat, place, sub, up, yawOf } from "../core/vec.js";
import { state, touch } from "../state.js";
import { REVEAL, REVEAL_TITLE } from "../text.js";
import { act } from "../moves/cast.js";
import { daze, freeze, occupy } from "../haunts/brain.js";
import { kindOf, nameOf, person } from "./people.js";

/** His body starts with its back to you and the clip turns it, so for the scene it stands this much further round. */
const TURNED = 140;
/**
 * When, from where, at what (right, up, ahead of the body), how wide, and the slow move that follows with its length.
 * @type {any[][]}
 */
const SHOTS = [
  [0, [-1.1, 1.95, 5.4], [.1, 1.4, 0], 52, [-.7, 1.85, 4.6], [.1, 1.45, 0], 1],
  [1.02, [.9, 1.8, 3.2], [0, 1.45, 0], 42, [.7, 1.8, 2.8], [0, 1.5, 0], 1.6],
  [2.62, [.5, 1.8, 2.4], [0, 1.6, 0], 38, [.3, 1.8, 2.1], [0, 1.65, 0], .8],
  [3.45, [0, 1.76, 1.5], [0, 1.75, 0], 32, [0, 1.76, 1.3], [0, 1.75, 0], 2],
  [5.66, [.9, 1.8, 1.8], [-.1, 1.6, 0], 42, [.8, 1.8, 1.6], [-.1, 1.62, 0], 1.4],
  [7.2, [0, 1.76, 1.4], [0, 1.75, 0], 34, [.12, 1.78, 1.25], [0, 1.75, 0], 1.5],
  [8.9, [.06, 1.77, .98], [0, 1.73, -.2], 30, [.04, 1.77, .86], [0, 1.73, -.2], 1],
  [9.98, [.02, 1.75, .64], [0, 1.72, -.2], 30, [.02, 1.75, .6], [0, 1.72, -.2], .5],
  [10.52, [1.9, 1.3, 3.6], [0, 1.4, .6], 46, [2, 1.2, 3.9], [0, 1.45, .5], .7],
  [11.3, [-2.2, .7, 3.8], [0, 1.5, 0], 48, [-1.5, .6, 4.1], [0, 1.6, 0], 1.7],
];
/** When, which, how loud, how high. @type {any[][]} */
const SOUNDS = [[.1, "right", 1], ...Array.from({ length: 7 }, (_, i) => [1.24 + i * .24, "latch", .5, 1.5 - i * .06]), [3, "whoosh", .5, .7], [5.84, "knock", 1], [6.18, "knock", 1, .96], [7.28, "latch", 1], [7.45, "face_open", 1], [7.7, "room", .9], [10.48, "arm_out", 1]];

/** Everybody who stands close watches. The one who called him out is asked nothing more until it is over. */
export function reveal(p, e, { rehearsal = false } = {}) {
  return run("reveal", function* () {
    const dim = e.dimension, o = { ...e.location }, name = nameOf(e), kind = kindOf(e), look = LOOK[kind], toward = yawOf(flat(sub(p.location, o))), at = ([r, h, a]) => place(o, toward, r, h, a), eye = up(o, 1.6);
    const crowd = [p, ...peopleNear(dim, o, 14).filter((q) => q.id !== p.id && !state(q).locked && alive(q))], seen = state(p).met.reveal;
    const scene = {}; let him;
    daze(e); occupy(e, true); freeze(e);
    try {
      for (const q of crowd) { enter(q, scene); shield(q, 300); fade(q, .1, .2, .35); }
      act(p, "point"); yield 3;
      // a step back, out of the picture
      const spot = footing(dim, at([0, 0, 4.7]), [[0, 0]]); if (spot) try { p.teleport(spot, { facingLocation: eye }); } catch { /* stays */ }
      him = prop(dim, "lodger", o, toward + TURNED, { look, act: LODGER.reveal }); if (!him) return;
      occupy(him, true); freeze(him); him.setDynamicProperty("gs:who", name); shield(him, 320); yield 2;
      remove(e); act(p, "point");
      /** @type {any[][]} */
      const steps = [
        ...SHOTS.map(([t, a, b, fov, a2, b2, s]) => [t, () => { for (const q of crowd) { lens(q, fov); shot(q, perch(dim, eye, at(a)), at(b)); shot(q, perch(dim, eye, at(a2)), at(b2), s, EASE.InOutSine); } }]),
        ...SOUNDS.map(([t, s, volume, pitch = 1]) => [t, () => { for (const q of crowd) hear(q, s, { volume, pitch }); }]),
        ...REVEAL.flatMap(([t, long, who, text]) => [[t, () => { for (const q of crowd) caption(q, text(name), who); }], [t + long, () => { for (const q of crowd) caption(q); }]]),
        [5.86, () => bump(crowd, .25)], [6.2, () => bump(crowd, .3)], [7.5, () => puff(dim, "motes_up_amber", up(o, 1.7))], [8.85, () => room(crowd, true)], [10.5, () => { room(crowd, false); bump(crowd, .9); puff(dim, "flash_amber", at([0, 1.7, .5])); puff(dim, "sparks_brass", eye); }],
        [11.35, () => { for (const q of crowd) title(q, REVEAL_TITLE); }], [12.75, () => { for (const q of crowd) fade(q, .2, .15, .4); }],
      ];
      const t0 = now(), end = 13 * 20, todo = steps.sort((a, b) => a[0] - b[0]);
      for (let t = now() - t0; t < end; t = now() - t0) {
        while (todo.length && todo[0][0] * 20 <= t) todo.shift()?.[1]();
        if (!him.isValid || !crowd.some((q) => q.isValid)) break;
        if (seen && t > 20 && crowd.some((q) => state(q).skip > t0 + 20)) { for (const q of crowd) fade(q, .15, .15, .4); yield 4; break; }
        yield 1;
      }
    } finally {
      for (const q of crowd) if (q.isValid) { room([q], false); leave(q, scene); unshield(q); shield(q, 30); const st = state(q); st.met.reveal = true; st.met.lodger = true; touch(st); }
      if (him?.isValid) {
        him.nameTag = REVEAL_TITLE[0];
        if (rehearsal) { remove(him); person(dim, o, { look: kind, name, yaw: toward }); } else {
          him.setRotation({ x: 0, y: toward }); set(him, "act", LODGER.roam); occupy(him, false); unshield(him); shield(him, 20);
          if (alive(p)) pin(him, 10);
        }
      } else if (e.isValid) occupy(e, false);
    }
  });
}
function bump(crowd, power) { for (const q of crowd) shakeOne(q, power, .25); }
function room(crowd, on) { for (const q of crowd) try { if (on) q.fogSettings.push("gs:room", "gs_room"); else q.fogSettings.remove("gs_room"); } catch { /* left */ } }
/** @param {any} q @param {string[]} words */
function title(q, [text, subtitle]) { try { q.onScreenDisplay.setTitle(`§l${text}`, { fadeInDuration: 4, stayDuration: 26, fadeOutDuration: 8, subtitle: `§7${subtitle}` }); } catch { /* left */ } }

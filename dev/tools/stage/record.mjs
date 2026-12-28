// node record.mjs <scenario> <out.json>: plays a scene in the test simulation and writes down everything that can be seen.
import { writeFileSync } from "node:fs";
import { solo, dummy } from "../../tests/helpers.mjs";
import { SCENES } from "./scenes.mjs";
const scene = SCENES[process.argv[2]];
const { W, p, st } = await solo({ grade: scene.grade ?? 4 });
if (scene.technique) W.technique(p, scene.technique, 4);
st().maximum = 100;
st().ce = 1e5;
W.look(p, scene.yaw ?? 0, scene.pitch ?? 0);
for (const [z, x, type] of scene.mobs ?? []) {
  const e = dummy(W, z, x, type);
}
// somebody who only watches, where the cameras `watch`, `close`, `wide` and `high` are: pictures that turn to whoever looks are sent to them their own way
const watcher = scene.watcher && (await W.join("Nobara", scene.watcher));
if (watcher) watcher.gm = "Spectator";
scene.setup?.({ W, p, st });
await W.run(2);
W.resetLogs?.();
W.$.record = true;
const t0 = W.tick,
  frames = [];
const snap = () =>
  frames.push({
    t: W.tick - t0,
    list: [...W.$.entities.values()].filter((e) => e.loc && e !== watcher).map((e) => ({ id: e.id, type: e.typeId, x: e.loc.x, y: e.loc.y, z: e.loc.z, yaw: e.rot?.y ?? 0, ...(e.props?.size && { props: Object.fromEntries(e.props) }), ...(e.sneaking || e.isSneaking ? { sneak: true } : {}), ...(e.dead ? { dead: true } : {}) })),
  });
const script = scene.play({ W, p, st });
snap();
for (let t = 0; t < scene.ticks; t++) {
  for (const [at, act] of script) if (at === t) act();
  await W.run(1);
  snap();
}
const parts = W.$.particles.map((x) => ({ t: x.tick - t0, id: x.id, loc: x.loc, vars: x.vars, own: !watcher || x.viewer !== watcher.name }));
const cmds = W.$.commands.filter((c) => /^fog/.test(c.c)).map((c) => ({ t: c.tick - t0, c: c.c }));
writeFileSync(process.argv[3], JSON.stringify({ frames, parts, cmds, player: p.id, sounds: W.$.sounds.map((s) => [s.tick - t0, s.id]) }));
console.log(process.argv[2], parts.length, "effects;", [...new Set(W.problems())].slice(0, 5).join(" | "));
process.exit(0);

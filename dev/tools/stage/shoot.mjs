/**
 * Pictures of a move, drawn from the pack's own particle, model and fog files. Not the game: figures and ground are stand-ins.
 *
 *   npm ci --prefix dev/tools/stage          once
 *   node dev/tools/stage/shoot.mjs <scene> <folder> third:0.4,0.8 first:0.5 out:2-3/0.1
 *
 * Scenes: scenes.mjs. Cameras: third, near, first, side, far, front, eye (back over the caster), out (from outside, without the fog); watch, close, wide, along and high stay where the move began. Times in seconds, 2-3/0.1 is a row of them.
 * Writes <folder>/<scene>_0.png and so on, in the order they were asked for. make_effects.py makes the sheets of docs/preview out of them.
 */
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import { buildSync } from "esbuild";

const HERE = fileURLToPath(new URL(".", import.meta.url));
const ROOT = fileURLToPath(new URL("../../../", import.meta.url));
const RP = ROOT + "JJK_RP/";
const OUT = ROOT + "dev/out/stage/";
const [, , scene, folder, ...cameras] = process.argv;
const [width, height] = (process.env.SIZE ?? "480x300").split("x").map(Number);
if (!folder || !cameras.length) throw new Error("usage: shoot.mjs <scene> <folder> <camera>:<seconds>,<seconds> ...");
const json = (file) => JSON.parse(readFileSync(file, "utf8"));
const playwright = (() => {
  // a global installation, or the one next to this file
  for (const from of ["/usr/lib/node_modules/", "/opt/node22/lib/node_modules/", import.meta.url]) {
    try {
      return createRequire(from)("playwright");
    } catch {
      continue;
    }
  }
  throw new Error("playwright is missing");
})();

/** "2-3/0.5" is 2, 2.5, 3. @param {string} text */
const times = (text) => {
  const row = /^([\d.]+)-([\d.]+)\/([\d.]+)$/.exec(text);
  if (!row) return [Number(text)];
  const [from, to, step] = row.slice(1).map(Number);
  return Array.from({ length: Math.round((to - from) / step) + 1 }, (_, k) => Number((from + k * step).toFixed(3)));
};

/** @type {Record<string, string>} */
const textures = {};
const texture = (path) => {
  textures[path] ??= "data:image/png;base64," + readFileSync(RP + path + ".png").toString("base64");
  return path;
};

const particles = {};
for (const file of readdirSync(RP + "particles")) {
  const { particle_effect: effect } = json(RP + "particles/" + file);
  particles[effect.description.identifier] = { particle_effect: effect };
  texture(effect.description.basic_render_parameters.texture);
}

/** The models that belong to moves, with the clips and particles they start by themselves. */
const models = {};
for (const id of ["blue_orb_max", "void", "purple_ball", "palace"]) {
  const file = `${RP}entity/${id}.entity.json`;
  if (!existsSync(file)) continue;
  const { description } = json(file)["minecraft:client_entity"];
  const shape = `${RP}models/entity/${id}.geo.json`;
  const clips = `${RP}animations/${id}.animation.json`;
  const geo = existsSync(shape) ? json(shape) : null;
  const all = existsSync(clips) ? json(clips).animations : {};
  const always = description.scripts?.animate ?? [];
  const anims = Object.entries(description.animations ?? {})
    .filter(([name]) => always.some((one) => one === name || one?.[name]))
    .map(([, clip]) => all[clip])
    .filter(Boolean);
  const locators = {};
  for (const bone of geo?.["minecraft:geometry"][0].bones ?? []) {
    for (const [name, at] of Object.entries(bone.locators ?? {})) locators[name] = (Array.isArray(at) ? at : at.offset).map((v) => v / 16);
  }
  const effects = anims
    .flatMap((clip) => Object.values(clip.particle_effects ?? {}).flat())
    .map((e) => ({ id: description.particle_effects[e.effect], at: locators[e.locator] ?? [0, 0, 0], script: e.pre_effect_script }));
  const parts = Object.values(json(`${RP}render_controllers/${id}.render_controllers.json`).render_controllers).map((controller) => ({
    texture: texture(description.textures[controller.textures[0].split(".")[1]]),
    uv: controller.uv_anim ?? null,
  }));
  models["jjk:" + id] = { geo, parts, anims, effects };
}

const fogs = {};
for (const file of existsSync(RP + "fogs") ? readdirSync(RP + "fogs") : []) {
  const { description, distance } = json(RP + "fogs/" + file)["minecraft:fog_settings"];
  const { fog_color: color, fog_start: start, fog_end: end, render_distance_type: kind } = distance.air;
  const scale = kind === "render" ? 128 : 1;
  fogs[description.identifier] = { color, start: start * scale, end: end * scale };
}

mkdirSync(OUT, { recursive: true });
mkdirSync(folder, { recursive: true });
const page = OUT + "page.js";
if (!existsSync(page) || statSync(page).mtimeMs < statSync(HERE + "page.js").mtimeMs)
  buildSync({ entryPoints: [HERE + "page.js"], bundle: true, outfile: page, logLevel: "error" });
const recording = `${OUT}${scene}_${process.pid}.json`;
execFileSync("node", [HERE + "record.mjs", scene, recording], { stdio: "inherit" });

const views = cameras.flatMap((text) => {
  const [camera, when] = text.split(":");
  return when
    .split(",")
    .flatMap(times)
    .map((t) => ({ cam: camera, t }));
});
const browser = await playwright.chromium.launch({ args: ["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"] });
const played = json(recording);
const watched = played.parts.some((part) => !part.own);
/** The cameras of one viewer: whoever does the move, or whoever stands there and watches. @param {{ cam: string, t: number, k: number }[]} wanted @param {boolean} own */
async function shoot(wanted, own) {
  const tab = await browser.newPage();
  tab.on("console", (message) => /no particle|rror/.test(message.text()) && console.log("page:", message.text().slice(0, 300)));
  tab.on("pageerror", (error) => console.log("page:", String(error).slice(0, 400)));
  await tab.setContent("<body></body>");
  await tab.evaluate(
    (pack) => {
      window.PACK = pack;
    },
    { particles, textures, models, fogs, size: [width, height] },
  );
  await tab.addScriptTag({ path: page });
  const shots = await tab.evaluate(([what, from]) => window.play(what, from), [{ ...played, parts: played.parts.filter((part) => part.own === own) }, wanted]);
  // they come back in the order of time
  const order = [...wanted].sort((a, b) => a.t - b.t || a.k - b.k);
  shots.forEach((shot, n) => writeFileSync(`${folder}/${scene}_${order[n].k}.png`, Buffer.from(shot.split(",")[1], "base64")));
  return shots.length;
}
const all = views.map((view, k) => ({ ...view, k }));
const aside = all.filter(({ cam }) => watched && ["watch", "high", "close", "wide"].includes(cam));
const counts = await Promise.all([aside, all.filter((view) => !aside.includes(view))].map((group, i) => (group.length ? shoot(group, i === 1) : 0)));
await browser.close();
console.log(`${scene}: ${counts[0] + counts[1]} pictures`);

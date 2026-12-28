/**
 * Pictures of a move, drawn from the pack's own particle, model and fog files. Not the game: figures and ground are stand-ins.
 *
 *   npm ci --prefix dev/tools/stage          once
 *   node dev/tools/stage/shoot.mjs <scene> <folder> third:0.4,0.8 first:0.5 out:2-3/0.1
 *
 * Scenes: scenes.mjs. Cameras: cine (the scene's own, with a path), third, near, first, side, far, front, eye (back over the caster), out (from outside, without the fog); watch, close, wide, along and high stay where the move began. Times in seconds, 2-3/0.1 is a row of them.
 * Writes <folder>/<scene>_0.png and so on, in the order they were asked for. make_effects.py makes the sheets of docs/preview out of them.
 */
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import { buildSync } from "esbuild";
import { SCENES } from "./scenes.mjs";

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

/** Every model of the pack: geometry, clips, states and render controllers by the names the entity file uses. */
const gather = (sub, key) => Object.assign({}, ...(existsSync(RP + sub) ? readdirSync(RP + sub) : []).map((file) => json(`${RP}${sub}/${file}`)[key] ?? {}));
const [clips, states, looks] = [gather("animations", "animations"), gather("animation_controllers", "animation_controllers"), gather("render_controllers", "render_controllers")];
const shapes = Object.fromEntries(readdirSync(RP + "models/entity").flatMap((file) => json(`${RP}models/entity/${file}`)["minecraft:geometry"].map((g) => [g.description.identifier, g])));
const recording = `${OUT}${scene}_${process.pid}.json`;
mkdirSync(OUT, { recursive: true });
execFileSync("node", [HERE + "record.mjs", scene, recording], { stdio: "inherit" });
const played = json(recording);
const present = new Set(played.frames.flatMap((frame) => frame.list.map((e) => e.type)));
const models = {};
for (const file of readdirSync(RP + "entity")) {
  const { description } = json(`${RP}entity/${file}`)["minecraft:client_entity"];
  if (!present.has(description.identifier)) continue;
  for (const path of Object.values(description.textures)) if (existsSync(`${RP}${path}.png`)) texture(path);
  const own = (table, ids) => Object.fromEntries(ids.filter((id) => table[id]).map((id) => [id, table[id]]));
  const ids = Object.values(description.animations ?? {});
  const geos = own(shapes, Object.values(description.geometry));
  const locators = {};
  for (const geo of Object.values(geos)) for (const bone of geo.bones) for (const [name, at] of Object.entries(bone.locators ?? {})) locators[name] = (Array.isArray(at) ? at : at.offset).map((v, i) => (i === 1 ? v : -v) / 16);
  const always = (description.scripts?.animate ?? []).filter((one) => typeof one === "string").map((name) => description.animations[name]);
  const effects = always
    .flatMap((id) => Object.values(clips[id]?.particle_effects ?? {}).flat())
    .map((e) => ({ id: description.particle_effects[e.effect], at: locators[e.locator] ?? [0, 0, 0], script: e.pre_effect_script }));
  models[description.identifier] = { description, geos, clips: own(clips, ids), states: own(states, ids), looks: own(looks, (description.render_controllers ?? []).map((r) => (typeof r === "string" ? r : Object.keys(r)[0]))), effects };
}

const fogs = {};
for (const file of existsSync(RP + "fogs") ? readdirSync(RP + "fogs") : []) {
  const { description, distance } = json(RP + "fogs/" + file)["minecraft:fog_settings"];
  const { fog_color: color, fog_start: start, fog_end: end, render_distance_type: kind } = distance.air;
  const scale = kind === "render" ? 128 : 1;
  fogs[description.identifier] = { color, start: start * scale, end: end * scale };
}

mkdirSync(folder, { recursive: true });
const page = OUT + "page.js";
if (!existsSync(page) || statSync(page).mtimeMs < statSync(HERE + "page.js").mtimeMs)
  buildSync({ entryPoints: [HERE + "page.js"], bundle: true, outfile: page, logLevel: "error" });
const views = cameras.flatMap((text) => {
  const [camera, when] = text.split(":");
  return when
    .split(",")
    .flatMap(times)
    .map((t) => ({ cam: camera, t }));
});
const browser = await playwright.chromium.launch({ args: ["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"] });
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
  const shots = await tab.evaluate(([what, from, cine]) => window.play(what, from, cine), [{ ...played, parts: played.parts.filter((part) => part.own === own) }, wanted, (SCENES[scene].cine ?? [[0, 7.5, 10, 2.8, 6.8, 0, 1.2, 52]]).map((key) => [...key.slice(0, 7), key[7] * zoom])]);
  // they come back in the order of time
  const order = [...wanted].sort((a, b) => a.t - b.t || a.k - b.k);
  shots.forEach((shot, n) => writeFileSync(`${folder}/${scene}_${order[n].k}.png`, Buffer.from(shot.split(",")[1], "base64")));
  return shots.length;
}
/** ZOOM=0.8: the same way of the camera with a longer lens. */
const zoom = Number(process.env.ZOOM ?? 1);
const all = views.map((view, k) => ({ ...view, k }));
const aside = all.filter(({ cam }) => watched && ["watch", "high", "close", "wide", "cine"].includes(cam));
const counts = await Promise.all([aside, all.filter((view) => !aside.includes(view))].map((group, i) => (group.length ? shoot(group, i === 1) : 0)));
await browser.close();
console.log(`${scene}: ${counts[0] + counts[1]} pictures`);

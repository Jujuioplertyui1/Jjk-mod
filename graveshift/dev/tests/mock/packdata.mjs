/** What the packs declare, read straight from JSON. The mock uses it to reject ids and events that do not exist. */
import { readFileSync, readdirSync, existsSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

export const ROOT = join(dirname(fileURLToPath(import.meta.url)), "../../..");
export const stripComments = (s) => s.replace(/^\uFEFF/, "").replace(/("(?:\\.|[^"\\])*")|\/\/[^\n]*|\/\*[\s\S]*?\*\//g, (m, str) => str ?? "");
const walk = (d) => !existsSync(d) ? [] : readdirSync(d, { withFileTypes: true, recursive: true })
  .filter((e) => e.isFile() && e.name.endsWith(".json")).map((e) => join(e.parentPath, e.name));
const readAll = (d) => walk(join(ROOT, d)).flatMap((f) => { try { return [JSON.parse(stripComments(readFileSync(f, "utf8")))]; } catch { return []; } });

export const particles = new Map(readAll("RP/particles").map((j) => [j.particle_effect?.description?.identifier, j.particle_effect]));
export const items = new Map(readAll("BP/items").map((j) => [j["minecraft:item"]?.description?.identifier, j["minecraft:item"]]));
export const entities = new Map(readAll("BP/entities").map((j) => [j["minecraft:entity"]?.description?.identifier, j["minecraft:entity"]]));
export const sounds = (() => { try { const j = JSON.parse(stripComments(readFileSync(join(ROOT, "RP/sounds/sound_definitions.json"), "utf8"))); return new Set(Object.keys(j.sound_definitions ?? j)); } catch { return new Set(); } })();
export const blocks = new Map(readAll("BP/blocks").map((j) => [j["minecraft:block"]?.description?.identifier, j["minecraft:block"]]));
export const fogs = new Set(readAll("RP/fogs").map((j) => j["minecraft:fog_settings"]?.description?.identifier));
export const animations = new Set(readAll("RP/animations").flatMap((j) => Object.keys(j.animations ?? {})));
export const lang = (() => {
  const out = {};
  for (const p of ["BP", "RP"]) {
    const f = join(ROOT, p, "texts/en_US.lang");
    if (existsSync(f)) for (const l of readFileSync(f, "utf8").split(/\r?\n/)) { const i = l.indexOf("="); if (i > 0 && !l.startsWith("#")) out[l.slice(0, i).trim()] = l.slice(i + 1).replace(/\t#.*$/, ""); }
  }
  return out;
})();

/** Renders a RawMessage the way the client would, so tests can look at real text. */
export function render(msg) {
  if (msg === undefined || msg === null) return "";
  if (Array.isArray(msg)) return msg.map(render).join("");
  if (typeof msg !== "object") return String(msg);
  if (msg.rawtext) return msg.rawtext.map(render).join("");
  if (msg.text !== undefined) return msg.text;
  if (msg.translate !== undefined) {
    const w = Array.isArray(msg.with) ? msg.with.map(String) : (msg.with?.rawtext ?? []).map(render);
    let i = 0;
    return (lang[msg.translate] ?? msg.translate).replace(/%(?:(\d+)\$?)?[sd]?(?=[^\d]|$)|%%/g, (m, n) => m === "%%" ? "%" : m === "%" ? "%" : (w[n ? n - 1 : i++] ?? m));
  }
  return "";
}

/** Rough upper bound of live particles for one emitter, evaluated from its JSON with the variables it was sent. */
export function emitterCost(id, vars = {}) {
  const p = particles.get(id);
  if (!p) return { live: 1, ticks: 20 };
  const c = p.components ?? {};
  const num = (v, dflt) => {
    if (v === undefined) return dflt;
    if (typeof v === "number") return v;
    const js = String(v).toLowerCase().replace(/\b(?:v|variable)\.([\w.]+)/g, (m, n) => {
      const x = vars[`variable.${n}`] ?? vars[n]; return typeof x === "number" ? `(${x})` : n.includes("random") ? "1" : "(0)";
    }).replace(/math\.random(?:_integer)?\(\s*([^,()]+),\s*([^()]+)\)/g, "Math.max($1,$2)").replace(/math\./g, "Math.").replace(/q(?:uery)?\.\w+/g, "0").replace(/\?\?/g, "||");
    try { const r = Function(`return (${js})`)(); return Number.isFinite(r) ? r : dflt; } catch { return dflt; }
  };
  const life = num(c["minecraft:particle_lifetime_expression"]?.max_lifetime, 1);
  const once = c["minecraft:emitter_lifetime_once"], loop = c["minecraft:emitter_lifetime_looping"];
  const active = num(once?.active_time ?? loop?.active_time, 1);
  let live = 0;
  if (c["minecraft:emitter_rate_instant"]) live = num(c["minecraft:emitter_rate_instant"].num_particles, 10);
  const st = c["minecraft:emitter_rate_steady"];
  if (st) live = Math.min(num(st.max_particles, 50), num(st.spawn_rate, 1) * Math.min(life, active));
  return { live: Math.max(0, live), ticks: Math.ceil(((c["minecraft:emitter_rate_instant"] ? 0 : active) + life) * 20), endless: !!loop };
}

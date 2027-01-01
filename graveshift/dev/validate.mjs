#!/usr/bin/env node
/**
 * Static checks for both packs: strict JSON, every cross-reference, budgets and Mojang's published schemas.
 *   node validate.mjs        exits 1 on any error
 */
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { basename, dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import Ajv from "ajv";
import { PNG } from "pngjs";

const DEV = dirname(fileURLToPath(import.meta.url)), ROOT = resolve(DEV, ".."), BP = join(ROOT, "BP"), RP = join(ROOT, "RP");
const errors = new Set(), warnings = new Set();
const err = (f, m) => errors.add(`${f ? relative(ROOT, f) + ": " : ""}${m}`), warn = (f, m) => warnings.add(`${f ? relative(ROOT, f) + ": " : ""}${m}`);
const walk = (d) => (!existsSync(d) ? [] : readdirSync(d, { recursive: true, withFileTypes: true }).filter((e) => e.isFile()).map((e) => join(e.parentPath, e.name)).sort());
const files = [...walk(BP), ...walk(RP)];

// ---------------------------------------------------------------- JSON: no duplicate keys, no trailing commas
function parse(file) {
  const s = readFileSync(file, "utf8"); let i = 0;
  const fail = (m) => { throw new Error(`${m} at line ${s.slice(0, i).split("\n").length}`); };
  const ws = () => { while (/\s/.test(s[i] ?? "")) i++; };
  const str = () => { const m = /^"(?:[^"\\\u0000-\u001f]|\\.)*"/.exec(s.slice(i, i + 30000)); if (!m) fail("bad string"); i += m[0].length; return JSON.parse(m[0]); };
  const val = (path) => {
    ws(); const c = s[i];
    if (c === "{") { i++; const o = {}; ws(); if (s[i] === "}") { i++; return o; } for (;;) { ws(); const k = str(); if (Object.hasOwn(o, k)) err(file, `duplicate key "${k}" in ${path || "root"}`); ws(); if (s[i++] !== ":") fail("expected :"); o[k] = val(`${path}/${k}`); ws(); if (s[i] === ",") { i++; continue; } if (s[i] === "}") { i++; return o; } fail("expected , or }"); } }
    if (c === "[") { i++; const a = []; ws(); if (s[i] === "]") { i++; return a; } for (;;) { a.push(val(`${path}[${a.length}]`)); ws(); if (s[i] === ",") { i++; continue; } if (s[i] === "]") { i++; return a; } fail("expected , or ]"); } }
    if (c === '"') return str();
    const m = /^(?:true|false|null|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)/.exec(s.slice(i, i + 40)); if (!m) fail(`unexpected ${c}`); i += m[0].length; return JSON.parse(m[0]);
  };
  try { const v = val(""); ws(); if (i < s.length) fail("extra text"); return v; } catch (e) { err(file, `invalid JSON: ${e.message}`); return undefined; }
}
const json = new Map(files.filter((f) => f.endsWith(".json")).map((f) => [f, parse(f)]));
const load = (f) => json.get(f);
const docs = (base, sub) => files.filter((f) => f.startsWith(join(base, sub) + "/") && f.endsWith(".json")).map((f) => [f, load(f)]).filter(([, j]) => j);

// ---------------------------------------------------------------- scripts: code without comments, and the strings in it
function scan(s) {
  const out = [], lits = [], stack = []; let i = 0, last = "";
  const template = () => { let t = ""; for (;;) { if (i >= s.length) return; if (s[i] === "\\") { t += s.slice(i, i + 2); i += 2; } else if (s[i] === "`") { out.push(t, "`"); if (t) lits.push(t); i++; last = "`"; return; } else if (s.startsWith("${", i)) { out.push(t, "${"); if (t) lits.push(t); i += 2; stack.push("t"); last = "{"; return; } else t += s[i++]; } };
  while (i < s.length) {
    const c = s[i];
    if (s.startsWith("//", i)) { while (i < s.length && s[i] !== "\n") i++; } else if (s.startsWith("/*", i)) i = s.indexOf("*/", i) + 2;
    else if (c === '"' || c === "'") { let j = i + 1; while (s[j] !== c) j += s[j] === "\\" ? 2 : 1; const t = s.slice(i + 1, j); lits.push(t); out.push(c, t, c); i = j + 1; last = c; }
    else if (c === "`") { out.push(c); i++; template(); }
    else if (c === "/" && /[(,=:[!&|?{};\n]|^$/.test(last)) { let j = i + 1, cls = false; while (s[j] !== "/" || cls) { if (s[j] === "\\") j++; else if (s[j] === "[") cls = true; else if (s[j] === "]") cls = false; j++; } out.push(s.slice(i, j + 1)); i = j + 1; last = "/r"; }
    else { if (c === "{") stack.push("b"); if (c === "}" && stack.pop() === "t") { out.push(c); i++; template(); continue; } out.push(c); if (!/\s/.test(c)) last = c; i++; }
  }
  return { code: out.join(""), lits };
}
const scripts = new Map(files.filter((f) => f.endsWith(".js")).map((f) => [f, scan(readFileSync(f, "utf8"))]));
const strings = [...scripts].flatMap(([f, x]) => x.lits.map((t) => [f, t])), code = [...scripts.values()].map((x) => x.code).join("\n");
const exportsOf = new Map([...scripts].map(([f, { code: s }]) => [f, new Set([...[...s.matchAll(/export\s+(?:async\s+)?(?:function\*?|const|let|class)\s+(\w+)/g)].map((m) => m[1]), ...[...s.matchAll(/export\s*\{([^}]*)\}/g)].flatMap((m) => m[1].split(",").map((x) => x.trim().split(/\s+as\s+/).pop()))])]));
const typings = Object.fromEntries(["server", "server-ui"].map((m) => [`@minecraft/${m}`, new Set([...readFileSync(join(DEV, `node_modules/@minecraft/${m}/index.d.ts`), "utf8").matchAll(/^export (?:declare )?(?:class|enum|const|function|interface|type) (\w+)/gm)].map((x) => x[1]))]));
for (const [f, { code: s }] of scripts) {
  for (const m of s.matchAll(/(?:import|export)\s*(?:([\w*{}\s,$]+?)\s*from\s*)?["']([^"']+)["']/g)) {
    const [, what = "", spec] = m, names = [...what.matchAll(/\{([^}]*)\}/g)].flatMap((x) => x[1].split(",").map((y) => y.trim().split(/\s+as\s+/)[0]).filter(Boolean));
    if (spec.startsWith(".")) { const t = resolve(dirname(f), spec); if (!exportsOf.has(t)) err(f, `import "${spec}" does not resolve`); else for (const n of names) if (!exportsOf.get(t).has(n)) err(f, `"${n}" is not exported by ${spec}`); }
    else if (!typings[spec]) err(f, `import of "${spec}" is not available in game`);
    else for (const n of names) if (!typings[spec].has(n)) err(f, `"${n}" is not exported by ${spec}`);
  }
  for (const m of s.matchAll(/import \* as (\w+) from ["'](\.[^"']+)["']/g)) { const ex = exportsOf.get(resolve(dirname(f), m[2])); if (ex) for (const u of s.matchAll(new RegExp(`(?<![\\w.])${m[1]}\\.(\\w+)`, "g"))) if (u[1] !== "js" && !ex.has(u[1])) err(f, `${m[1]}.${u[1]} is not exported by ${m[2]}`); }
}

// ---------------------------------------------------------------- manifests
{
  const [b, r] = [load(join(BP, "manifest.json")), load(join(RP, "manifest.json"))], ids = new Set();
  for (const m of [b, r]) for (const u of [m.header.uuid, ...m.modules.map((x) => x.uuid)]) { if (!/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(u)) err(null, `bad UUID ${u}`); if (ids.has(u)) err(null, `UUID used twice ${u}`); ids.add(u); }
  const old = ["JJK_BP", "JJK_RP"].map((d) => join(ROOT, "..", d, "manifest.json")).filter(existsSync).map((f) => readFileSync(f, "utf8")).join(""); for (const u of ids) if (old.includes(u)) err(null, `UUID ${u} belongs to the old add-on`);
  const pj = JSON.parse(readFileSync(join(DEV, "package.json"), "utf8")).devDependencies; for (const d of b.dependencies.filter((x) => x.module_name)) if (pj[d.module_name] !== d.version) err(null, `${d.module_name} ${d.version}, typings are ${pj[d.module_name]}`);
  const entry = b.modules.find((m) => m.type === "script").entry; if (!existsSync(join(BP, entry))) err(null, `script entry ${entry} is missing`);
}

// ---------------------------------------------------------------- pictures
const pngs = new Map(), usedTex = new Set(["pack_icon.png", "font/glyph_E4.png"]);
for (const f of files.filter((x) => x.endsWith(".png"))) {
  const p = PNG.sync.read(readFileSync(f)); pngs.set(f, p); const rel = relative(RP, f), pow = (n) => (n & (n - 1)) === 0;
  const most = /textures\/ui/.test(rel) ? 768 : /entity\/street|entity\/fx|glyph/.test(rel) ? 512 : /entity/.test(rel) ? 256 : /items|blocks/.test(rel) ? 32 : 256;
  if (p.width > most || p.height > most) err(f, `${p.width}x${p.height} is over the ${most} px budget`); if (!/textures\/ui/.test(rel) && (!pow(p.width) || !(pow(p.height) || /entity\/fx/.test(rel)))) err(f, `${p.width}x${p.height} is not a power of two`);
}
const tex = (p, from) => { const f = join(RP, `${p}.png`); if (!existsSync(f)) err(from, `texture ${p} does not exist`); else usedTex.add(`${p}.png`); };
for (const f of files) { const r = relative(ROOT, f); if (r.length > 80) err(f, "path longer than 80 characters (breaks on consoles)"); if (/[A-Z ]/.test(r.replace(/^(BP|RP)\//, "").replace(/glyph_E4|en_US/, ""))) err(f, "upper case or space in the path"); if (/\.(py|md|psd|zip|wav|bak)$|~$/.test(f)) err(f, "does not belong in a pack"); if (/player(\.entity)?\.json$/.test(f) && /entit/.test(f)) err(f, "must not replace the player"); }

// ---------------------------------------------------------------- lang
const lang = new Map(); { const f = join(RP, "texts/en_US.lang"); if (existsSync(f)) readFileSync(f, "utf8").split("\n").forEach((l, i) => { if (!l.trim() || l.startsWith("##")) return; const e = l.indexOf("="); if (e < 1) return err(f, `line ${i + 1} is not key=value`); if (lang.has(l.slice(0, e))) err(f, `key ${l.slice(0, e)} twice`); lang.set(l.slice(0, e), l.slice(e + 1)); }); else err(f, "missing"); }
{ // the same names in the menus and in the game
  const { MOVES, NAME, BOOK } = await import("../BP/scripts/text.js"), same = (k, v) => { if (lang.has(k) && lang.get(k) !== v) err(join(RP, "texts/en_US.lang"), `${k} is "${lang.get(k)}", text.js says "${v}"`); };
  for (const [k, v] of Object.entries(MOVES)) same(`item.gs:${k}`, v.name); same("item.gs:shift_book", NAME.book); for (const [k, v] of Object.entries(BOOK)) same(`entity.gs:${k}.name`, v.name); if (!lang.get("pack.name")?.startsWith(NAME.mod)) err(null, "the pack has another name than text.js");
  const b = readFileSync(join(BP, "texts/en_US.lang"), "utf8"); for (const k of ["pack.name", "pack.description"]) if (!new RegExp(`^${k}=.+`, "m").test(b)) err(join(BP, "texts/en_US.lang"), `text "${k}" is missing`);
  for (const d of [BP, RP]) if (load(join(d, "texts/languages.json"))?.[0] !== "en_US") err(join(d, "texts/languages.json"), "does not name en_US");
}
const need = (k, from) => { if (!lang.has(k)) err(from, `text "${k}" is missing`); };
for (const k of ["pack.name", "pack.description"]) need(k);

// ---------------------------------------------------------------- items, blocks
const itemTex = load(join(RP, "textures/item_texture.json"))?.texture_data ?? {}, blockTex = load(join(RP, "textures/terrain_texture.json"))?.texture_data ?? {};
for (const t of [itemTex, blockTex]) for (const v of Object.values(t)) tex(v.textures);
const components = new Set([...code.matchAll(/registerCustomComponent\(\s*["'`]([^"'`]+)/g)].map((m) => m[1])), itemIds = new Set(), blockIds = new Set();
for (const [f, j] of docs(BP, "items")) { const { description: d, components: c } = j["minecraft:item"]; itemIds.add(d.identifier); if (!itemTex[c["minecraft:icon"]]) err(f, "icon is not in item_texture.json"); need(c["minecraft:display_name"].value, f); need(c["minecraft:interact_button"], f); for (const k of Object.keys(c)) if (!k.startsWith("minecraft:") && !components.has(k)) err(f, `component ${k} is never registered`); }
for (const [f, j] of docs(BP, "blocks")) { const b = j["minecraft:block"]; blockIds.add(b.description.identifier); need(`tile.${b.description.identifier}.name`, f); for (const m of JSON.stringify(b).matchAll(/"texture":"([^"]+)"/g)) if (!blockTex[m[1]]) err(f, `texture ${m[1]} is not in terrain_texture.json`); }

// ---------------------------------------------------------------- entities
const table = (sub, key) => new Map(docs(RP, sub).flatMap(([f, j]) => Object.entries(j[key] ?? {}).map(([n, v]) => [n, [f, v]])));
const anims = table("animations", "animations"), ctrls = table("animation_controllers", "animation_controllers"), rcs = table("render_controllers", "render_controllers");
const geos = new Map(docs(RP, "models").flatMap(([f, j]) => j["minecraft:geometry"].map((g) => [g.description.identifier, [f, g]])));
const MATERIALS = new Set(["entity_emissive_alpha", "entity_alphatest_glint", "entity_alphatest", "entity_alphablend"]);
const bpEnt = new Map(), rpEnt = new Map(), held = new Map(), events = new Set(), props = new Map(), usedGeo = new Set(), usedAnim = new Set();
for (const [f, j] of docs(BP, "entities")) {
  const e = j["minecraft:entity"], d = e.description, groups = e.component_groups ?? {}; bpEnt.set(d.identifier, f); props.set(d.identifier, d.properties ?? {});
  const visit = (o, p) => { if (Array.isArray(o)) return o.forEach((x, i) => visit(x, `${p}[${i}]`)); if (!o || typeof o !== "object") return; if (typeof o.event === "string" && !(o.event in (e.events ?? {}))) err(f, `${p}: event ${o.event} does not exist`); for (const w of ["add", "remove"]) for (const g of o[w]?.component_groups ?? []) if (!(g in groups)) err(f, `${p}: group ${g} does not exist`); for (const [k, v] of Object.entries(o)) visit(v, `${p}.${k}`); };
  visit(e, ""); for (const n of Object.keys(e.events ?? {})) events.add(n); need(`entity.${d.identifier}.name`, f); if (d.is_spawnable) need(`item.spawn_egg.entity.${d.identifier}.name`, f);
}
for (const [f, d, t] of [...docs(RP, "entity").map(([f, j]) => [f, j["minecraft:client_entity"].description, rpEnt]), ...docs(RP, "attachables").map(([f, j]) => [f, j["minecraft:attachable"].description, held])]) {
  t.set(d.identifier, f); const an = d.animations ?? {};
  for (const m of Object.values(d.materials)) if (!MATERIALS.has(m)) err(f, `material ${m}`); for (const x of Object.values(d.textures)) if (x !== "textures/misc/enchanted_item_glint") tex(x, f);
  for (const g of Object.values(d.geometry)) { if (!geos.has(g)) err(f, `geometry ${g} does not exist`); usedGeo.add(g); }
  for (const [k, a] of Object.entries(an)) { usedAnim.add(a); if (!(a.startsWith("controller.") ? ctrls : anims).has(a)) err(f, `animation ${k} -> ${a} does not exist`); }
  const short = (n, w) => { if (!(n in an)) err(f, `${w} uses undefined animation "${n}"`); }; for (const a of d.scripts?.animate ?? []) for (const n of typeof a === "string" ? [a] : Object.keys(a)) short(n, "animate");
  for (const a of Object.values(an)) { const c = ctrls.get(a)?.[1]; if (!c) continue; if (!(c.initial_state in c.states)) err(f, `${a}: no state ${c.initial_state}`); for (const [sn, s] of Object.entries(c.states)) { for (const x of s.animations ?? []) for (const n of typeof x === "string" ? [x] : Object.keys(x)) short(n, `${a}/${sn}`); for (const x of s.transitions ?? []) for (const n of Object.keys(x)) if (!(n in c.states)) err(f, `${a}/${sn}: no state ${n}`); } }
  const bones = new Set(Object.values(d.geometry).flatMap((g) => geos.get(g)?.[1].bones.map((b) => b.name.toLowerCase()) ?? [])), wild = (p) => new RegExp(`^${p.toLowerCase().replace(/\*/g, ".*")}$`);
  for (const r of d.render_controllers) for (const n of typeof r === "string" ? [r] : Object.keys(r)) { const c = rcs.get(n)?.[1]; if (!c) { if (n !== "controller.render.item_default") err(f, `render controller ${n} does not exist`); continue; } const x = JSON.stringify(c); for (const [re, tab] of [[/Geometry\.(\w+)/g, d.geometry], [/Texture\.(\w+)/g, d.textures], [/Material\.(\w+)/g, d.materials]]) for (const m of x.matchAll(re)) if (!(m[1] in tab)) err(f, `${n} uses undefined ${m[0]}`); for (const v of c.part_visibility ?? []) for (const p of Object.keys(v)) if (![...bones].some((b) => wild(p).test(b))) err(f, `${n}: no bone matches ${p}`); }
  for (const a of Object.values(an)) for (const b of Object.keys(anims.get(a)?.[1].bones ?? {})) if (!bones.has(b.toLowerCase())) err(f, `${a} moves bone "${b}", which the model lacks`);
  for (const g of Object.values(d.geometry)) for (const b of geos.get(g)?.[1].bones ?? []) if (b.parent && !geos.get(g)[1].bones.some((x) => x.name === b.parent)) err(f, `${g}: bone ${b.name} has no parent ${b.parent}`);
  const P = props.get(d.identifier) ?? {}, text = JSON.stringify([d, ...Object.values(an).map((a) => (ctrls.get(a) ?? anims.get(a))?.[1]), ...d.render_controllers.flatMap((r) => (typeof r === "string" ? [r] : Object.keys(r))).map((n) => rcs.get(n)?.[1])]);
  if (t === rpEnt) for (const m of text.matchAll(/(has_)?property\('([^']+)'\)/g)) if (!P[m[2]] && !text.includes(`has_property('${m[2]}')`)) err(f, `property ${m[2]} is not declared`);
  const set = new Set([...text.matchAll(/variable\.(\w+)\s*=(?!=)/g)].map((m) => m[1])); for (const m of text.matchAll(/variable\.(\w+)/g)) if (!set.has(m[1])) err(f, `variable.${m[1]} is never set`);
}
for (const id of bpEnt.keys()) if (!rpEnt.has(id)) err(null, `${id} has no client entity`); for (const id of rpEnt.keys()) if (!bpEnt.has(id)) err(null, `${id} has no behaviour file`); for (const id of itemIds) if (!held.has(id)) err(null, `${id} has no model for the hand`);
// flipbook or not, the picture must have the width the model says
for (const [f, j] of docs(RP, "entity")) { const d = j["minecraft:client_entity"].description, gs = Object.entries(d.geometry), ts = Object.entries(d.textures); if (gs.length === 1) for (const [, t] of ts) { const p = pngs.get(join(RP, `${t}.png`)), g = geos.get(gs[0][1])[1].description; if (p && (p.width !== g.texture_width || p.height !== g.texture_height)) err(f, `${t} is ${p.width}x${p.height}, the model says ${g.texture_width}x${g.texture_height}`); } }

// ---------------------------------------------------------------- particles
const parts = new Map(docs(RP, "particles").map(([f, j]) => [j.particle_effect.description.identifier, [f, j.particle_effect]]));
for (const [id, [f, p]] of parts) { tex(p.description.basic_render_parameters.texture, f); const c = p.components; if (!Object.keys(c).some((k) => k.startsWith("minecraft:emitter_rate_"))) err(f, "no rate"); const n = c["minecraft:emitter_rate_instant"]?.num_particles ?? c["minecraft:emitter_rate_steady"].max_particles; if (n > 40) err(f, `${n} particles at once, the budget is 40`); if (id !== `gs:${basename(f, ".json")}`) err(f, `is called ${id}`); }

// ---------------------------------------------------------------- sounds
const sdf = join(RP, "sounds/sound_definitions.json"), sd = load(sdf)?.sound_definitions ?? {}, ogg = new Set(); let soundBytes = 0;
for (const [id, d] of Object.entries(sd)) for (const s of d.sounds) { const f = join(RP, `${s.name}.ogg`); ogg.add(f); if (!existsSync(f)) err(sdf, `${id}: ${s.name}.ogg does not exist`); }
for (const f of files.filter((x) => x.endsWith(".ogg"))) { const b = readFileSync(f); soundBytes += b.length; if (!ogg.has(f)) err(f, "is not in sound_definitions.json"); const v = b.indexOf("\x01vorbis"); if (v < 0) err(f, "is not Ogg Vorbis"); else if (b[v + 11] !== 1 && !/music/.test(f)) err(f, "must be mono"); }
for (const m of JSON.stringify(load(join(RP, "sounds.json")) ?? {}).matchAll(/"sound":"([^"]+)"/g)) if (m[1].startsWith("gs.") && !sd[m[1]]) err(join(RP, "sounds.json"), `sound ${m[1]} is not defined`);

// ---------------------------------------------------------------- ids in scripts
const fogs = new Set(docs(RP, "fogs").map(([, j]) => j["minecraft:fog_settings"].description.identifier));
const known = (s) => itemIds.has(s) || blockIds.has(s) || bpEnt.has(s) || events.has(s) || components.has(s) || fogs.has(s) || parts.has(s) || [...props.values()].some((p) => s in p);
const ALLOW = /^gs:(save|arena|who|worn|book|back|busy|moved|ending|pattern|passing|admin)$/; // names of saved values and commands
for (const [f, s] of strings) {
  if (/^gs:[a-z_0-9]+$/.test(s) && !known(s) && !ALLOW.test(s)) err(f, `id "${s}" does not exist`);
  if (/^gs\.[a-z_0-9.]+$/.test(s) && !sd[s]) err(f, `sound "${s}" does not exist`);
  if (/^animation\.gs\.[\w.]+[^.]$/.test(s) && !anims.has(s)) err(f, `animation "${s}" does not exist`);
  if (/^textures\/.*[^/]$/.test(s) && /gs|ui\/gs/.test(s)) tex(s, f);
  for (const c of s) { const n = c.codePointAt(0); if (n >= 0xe400 && n < 0xe500) { const g = pngs.get(join(RP, "font/glyph_E4.png")), q = g.width / 16, x0 = (n & 15) * q, y0 = ((n >> 4) & 15) * q; let ink = 0; for (let y = y0; y < y0 + q; y++) for (let x = x0; x < x0 + q; x++) if (g.data[(y * g.width + x) * 4 + 3]) ink++; if (!ink) err(f, `glyph U+${n.toString(16)} is empty`); } }
}

// ---------------------------------------------------------------- JSON UI: pictures, templates, variables and the buttons the pages expect
const UIKEYS = new Set(("type size max_size anchor_from anchor_to offset layer controls bindings texture keep_ratio uv uv_size nineslice_size alpha propagate_alpha visible variables text localize color shadow font_type font_scale_factor text_alignment enable_profanity_filter " +
  "collection_name collection_index control_ids focus_enabled focus_magnet_enabled hover_enabled sound_name sound_volume sound_pitch default_control hover_control pressed_control tts_name button_mappings disable_anim_fast_forward").split(" "));
const ui = docs(RP, "ui").filter(([f]) => !f.endsWith("_ui_defs.json")), defs = new Map(), GAME = /^(server_form\.(long_form|custom_form)|hud\.anim_actionbar_text_alpha_out)$/;
for (const [f, j] of ui) for (const k of Object.keys(j)) if (k !== "namespace") defs.set(`${j.namespace}.${k.split("@")[0]}`, f);
{ const listed = new Set(load(join(RP, "ui/_ui_defs.json")).ui_defs); for (const [f] of ui) if (!listed.has(relative(RP, f)) && !/\/(hud_screen|server_form)\.json$/.test(f)) err(f, "is not in _ui_defs.json"); for (const x of listed) if (!existsSync(join(RP, x))) err(null, `_ui_defs.json names ${x}, which does not exist`); }
for (const [f, j] of ui) {
  const text = JSON.stringify(j); for (const m of text.matchAll(/"(textures\/ui\/gs[^"]*)"/g)) tex(m[1], f);
  for (const m of text.matchAll(/"[\w$]*@([a-z_]+\.[a-z_0-9]+)"/g)) if (!defs.has(m[1]) && !GAME.test(m[1])) err(f, `template ${m[1]} does not exist`);
  for (const m of text.matchAll(/"\$face":"([^"]+)"/g)) if (!defs.has(m[1])) err(f, `template ${m[1]} does not exist`);
  for (const m of text.matchAll(/"sound_name":"([^"]+)"/g)) if (!sd[m[1]]) err(f, `sound ${m[1]} does not exist`);
  const given = new Set([...JSON.stringify(ui).matchAll(/"(\$\w+)(?:\|default)?":/g)].map((m) => m[1])); for (const m of text.matchAll(/\$\w+/g)) if (!given.has(m[0])) err(f, `variable ${m[0]} is never set`);
  (function look(o, path) { if (Array.isArray(o)) return o.forEach((x, i) => look(x, `${path}[${i}]`)); if (!o || typeof o !== "object") return; const names = new Set((o.controls ?? []).map((c) => Object.keys(c)[0].split("@")[0])); if (o.controls && names.size !== o.controls.length) err(f, `${path}: two children with one name`);
    for (const k of ["default_control", "hover_control", "pressed_control"]) if (o[k] && !names.has(o[k])) err(f, `${path}: ${k} ${o[k]} is not a child`);
    if (o.type) for (const k of Object.keys(o)) if (!k.startsWith("$") && !UIKEYS.has(k) && !["anim_type"].includes(k) && !o.anim_type) err(f, `${path}: unknown property ${k}`); if (/^(image)$/.test(o.type) && !o.texture && !o.bindings) err(f, `${path}: a picture without a picture`); for (const [k, v] of Object.entries(o)) look(v, `${path}/${k}`); })(j, "");
}
// pictures the scripts put together from parts, like card_${key}_on
const made = strings.filter(([f]) => /\/ui\//.test(f)).length ? [...new Set([...scripts].flatMap(([, { code: c }]) => [...c.matchAll(/`((?:[a-z]+_)+(?:\$\{[^`]*?\}[a-z_0-9]*)+)`/g)].map((m) => `^textures/ui/gs/${m[1].replace(/\$\{[^}]*\}/g, "[a-z_0-9]+")}[a-z_0-9]*\\.png$`)))].map((x) => new RegExp(x)) : [];
for (const [, s] of strings) if (/^(btn|row|face|tab|card|strip|switch|plate|haunt|shop)_[a-z_0-9]+$/.test(s) && existsSync(join(RP, `textures/ui/gs/${s}.png`))) usedTex.add(`textures/ui/gs/${s}.png`);
for (const f of pngs.keys()) if (f.startsWith(RP) && !usedTex.has(relative(RP, f)) && !made.some((r) => r.test(relative(RP, f)))) warn(f, "is not used");
for (const g of geos.keys()) if (!usedGeo.has(g)) warn(null, `${g} is not used`);

// ---------------------------------------------------------------- Mojang's schemas
{
  const S = join(DEV, "node_modules/@minecraft/bedrock-schemas/schemas"), ajv = new Ajv({ strict: false, allErrors: true, validateFormats: false, logger: false }), have = new Set(), refs = new Set();
  for (const f of walk(S).filter((x) => x.endsWith(".schema.json"))) { const j = JSON.parse(readFileSync(f, "utf8")); delete j.$schema; j.$id = `file://${f}`; have.add(j.$id); (function v(o) { if (o && typeof o === "object") { if (typeof o.$ref === "string" && !o.$ref.startsWith("#")) refs.add(new URL(o.$ref, j.$id).href.split("#")[0]); Object.values(o).forEach(v); } })(j); ajv.addSchema(j); }
  for (const r of refs) if (!have.has(r)) ajv.addSchema({ $id: r });
  const IGNORE = [/^\/minecraft:geometry\/.* must be (string|object|array)$/, /fog_settings\/description\/identifier must be boolean/, /part_visibility must be object/, /minecraft:loot must be object/]; // slips in the published schemas: the game's own files break them too
  let n = 0;
  for (const [dir, base, sub] of [["bp/entities", BP, "entities"], ["bp/items", BP, "items"], ["bp/blocks", BP, "blocks"], ["rp/entity", RP, "entity"], ["rp/models", RP, "models"], ["rp/particles", RP, "particles"], ["rp/fogs", RP, "fogs"], ["rp/render_controllers", RP, "render_controllers"], ["bp/animations", RP, "animations"], ["bp/animation_controllers", RP, "animation_controllers"]]) {
    let v; try { v = ajv.getSchema(`file://${join(S, dir, "index.schema.json")}`); } catch (e) { warn(null, `schema ${dir} does not compile: ${e.message}`); continue; } if (!v) { warn(null, `no schema ${dir}`); continue; }
    for (const [f, j] of docs(base, sub)) { n++; if (v(j)) continue; for (const e of v.errors) { if (["anyOf", "oneOf", "if"].includes(e.keyword)) continue; const m = `${e.instancePath} ${e.message}${e.params.additionalProperty ? ` (${e.params.additionalProperty})` : ""}${e.params.allowedValues ? ` (${e.params.allowedValues.slice(0, 6)})` : ""}`; if (!IGNORE.some((r) => r.test(m))) warn(f, `schema: ${m}`); } }
  }
  console.log(`schemas: ${n} files checked`);
}
const total = files.reduce((n, f) => n + statSync(f).size, 0);
for (const w of warnings) console.log(`warning  ${w}`); for (const e of errors) console.log(`ERROR    ${e}`);
console.log(`${files.length} files, ${(total / 1024).toFixed(0)} KB (sounds ${(soundBytes / 1024).toFixed(0)} KB), ${bpEnt.size} entities, ${parts.size} particles, ${Object.keys(sd).length} sounds, ${lang.size} texts: ${errors.size} errors, ${warnings.size} warnings`);
process.exitCode = errors.size ? 1 : 0;

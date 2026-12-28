#!/usr/bin/env node
/**
 * Static checks for both packs: JSON, cross-references, budgets, Mojang's schemas and Mojang's `mct validate`.
 *   node tools/validate.mjs [packs root] [--no-mct]     (default: the repository; mct is the slow part)
 * Exits 1 on any error. Every ignored third-party message has its reason next to it.
 */
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { cpSync, existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, dirname, join, relative, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { PNG } from "pngjs";

const DEV = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const ROOT = resolve(process.argv.slice(2).find((a) => !a.startsWith("--")) ?? join(DEV, ".."));
const BP = join(ROOT, "JJK_BP"), RP = join(ROOT, "JJK_RP");
const errors = [], warnings = [];
const err = (file, msg) => errors.push(`${file ? relative(ROOT, file) + ": " : ""}${msg}`);
const warn = (file, msg) => warnings.push(`${file ? relative(ROOT, file) + ": " : ""}${msg}`);
const walk = (d) => !existsSync(d) ? [] : readdirSync(d, { recursive: true, withFileTypes: true }).filter((e) => e.isFile()).map((e) => join(e.parentPath, e.name)).sort();
const files = [...walk(BP), ...walk(RP)];
const inDir = (base, sub, ext = ".json") => files.filter((f) => f.startsWith(join(base, sub) + "/") && f.endsWith(ext));

// ---------------------------------------------------------------- JSON
/** Small strict parser: comments allowed (the game accepts them), duplicate keys and trailing commas are not. */
function parseJson(file) {
  const s = readFileSync(file, "utf8"); let i = 0;
  if (s.charCodeAt(0) === 0xfeff) err(file, "has a byte order mark");
  const fail = (m) => { throw new Error(`${m} at line ${s.slice(0, i).split("\n").length}`); };
  const ws = () => { for (;;) { while (/[\s\uFEFF]/.test(s[i] ?? "")) i++; if (s.startsWith("//", i)) while (i < s.length && s[i] !== "\n") i++; else if (s.startsWith("/*", i)) { i = s.indexOf("*/", i) + 2; if (i < 2) fail("open comment"); } else return; } };
  const str = () => { const m = /^"(?:[^"\\\u0000-\u001f]|\\.)*"/.exec(s.slice(i, i + 20000)); if (!m) fail("bad string"); i += m[0].length; return JSON.parse(m[0]); };
  const val = (path) => {
    ws(); const c = s[i];
    if (c === "{") { i++; const o = {}; ws(); if (s[i] === "}") { i++; return o; } for (;;) { ws(); const k = str(); if (Object.hasOwn(o, k)) err(file, `duplicate key "${k}" in ${path || "root"}`); ws(); if (s[i++] !== ":") fail("expected :"); o[k] = val(`${path}/${k}`); ws(); if (s[i] === ",") { i++; continue; } if (s[i] === "}") { i++; return o; } fail("expected , or }"); } }
    if (c === "[") { i++; const a = []; ws(); if (s[i] === "]") { i++; return a; } for (;;) { a.push(val(`${path}[${a.length}]`)); ws(); if (s[i] === ",") { i++; continue; } if (s[i] === "]") { i++; return a; } fail("expected , or ]"); } }
    if (c === '"') return str();
    const m = /^(?:true|false|null|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)/.exec(s.slice(i, i + 40)); if (!m) fail(`unexpected ${c}`); i += m[0].length; return JSON.parse(m[0]);
  };
  try { const v = val(""); ws(); if (i < s.length) fail("extra text"); return v; } catch (e) { err(file, `invalid JSON: ${e.message}`); return undefined; }
}
const json = new Map(files.filter((f) => f.endsWith(".json")).map((f) => [f, parseJson(f)]));
const load = (f) => json.get(f);
const docs = (base, sub) => inDir(base, sub).map((f) => [f, load(f)]).filter(([, j]) => j);

// ---------------------------------------------------------------- scripts
const scripts = files.filter((f) => f.startsWith(join(BP, "scripts")) && f.endsWith(".js"));
/** Splits a script into plain code without comments, and its string literals (inside template holes too). */
function scan(s) {
  const out = [], lits = []; let i = 0, last = ""; const stack = [];
  const template = () => { let t = ""; for (;;) { if (i >= s.length) return; if (s[i] === "\\") { t += s.slice(i, i + 2); i += 2; } else if (s[i] === "`") { out.push(t, "`"); if (t) lits.push(t); i++; last = "`"; return; } else if (s.startsWith("${", i)) { out.push(t, "${"); if (t) lits.push(t); i += 2; stack.push("t"); last = "{"; return; } else t += s[i++]; } };
  while (i < s.length) {
    const c = s[i];
    if (s.startsWith("//", i)) { while (i < s.length && s[i] !== "\n") i++; } else if (s.startsWith("/*", i)) { i = s.indexOf("*/", i) + 2; }
    else if (c === '"' || c === "'") { let j = i + 1; while (s[j] !== c) j += s[j] === "\\" ? 2 : 1; const t = s.slice(i + 1, j); lits.push(t); out.push(c, t, c); i = j + 1; last = c; }
    else if (c === "`") { out.push(c); i++; template(); }
    else if (c === "/" && /[(,=:[!&|?{};\n]|^$/.test(last)) { let j = i + 1, cls = false; while (s[j] !== "/" || cls) { if (s[j] === "\\") j++; else if (s[j] === "[") cls = true; else if (s[j] === "]") cls = false; j++; } out.push(s.slice(i, j + 1)); i = j + 1; last = "/r"; }
    else { if (c === "{") stack.push("b"); if (c === "}" && stack.pop() === "t") { out.push(c); i++; template(); continue; } out.push(c); if (!/\s/.test(c)) last = c; i++; }
  }
  return { code: out.join(""), lits };
}
const scanned = new Map(scripts.map((f) => [f, scan(readFileSync(f, "utf8"))]));
const code = new Map([...scanned].map(([f, x]) => [f, x.code]));
const allStrings = [...scanned].flatMap(([f, x]) => x.lits.map((t) => [f, t]));
const allCode = [...code.values()].join("\n");
const exportsOf = new Map([...code].map(([f, s]) => [f, new Set([...s.matchAll(/export\s+(?:async\s+)?(?:function\*?|const|let|class)\s+(\w+)/g), ...s.matchAll(/export\s*\{([^}]*)\}/g)].flatMap((m) => m[1].split(",").map((x) => x.trim().split(/\s+as\s+/).pop())))]));
const typings = {};
for (const m of ["server", "server-ui"]) typings[`@minecraft/${m}`] = new Set([...readFileSync(join(DEV, `node_modules/@minecraft/${m}/index.d.ts`), "utf8").matchAll(/^export (?:declare )?(?:class|enum|const|function|interface|type) (\w+)/gm)].map((x) => x[1]));
for (const [f, s] of code) {
  for (const m of s.matchAll(/(?:import|export)\s*(?:([\w*{}\s,$]+?)\s*from\s*)?["']([^"']+)["']/g)) {
    const [, what = "", spec] = m; const names = [...what.matchAll(/\{([^}]*)\}/g)].flatMap((x) => x[1].split(",").map((y) => y.trim().split(/\s+as\s+/)[0]).filter(Boolean));
    if (spec.startsWith(".")) { const t = resolve(dirname(f), spec); if (!exportsOf.has(t)) err(f, `import "${spec}" does not resolve (extension is required in game)`); else for (const n of names) if (!exportsOf.get(t).has(n)) err(f, `"${n}" is not exported by ${spec}`); }
    else if (!typings[spec]) err(f, `import of "${spec}" is not available in game`);
    else for (const n of names) if (!typings[spec].has(n)) err(f, `"${n}" is not exported by ${spec}`);
  }
  for (const m of s.matchAll(/import \* as (\w+) from ["'](\.[^"']+)["']/g)) { const ex = exportsOf.get(resolve(dirname(f), m[2])); if (ex) for (const u of s.matchAll(new RegExp(`(?<![\\w.])${m[1]}\\.(\\w+)`, "g"))) if (u[1] !== "js" && !ex.has(u[1])) err(f, `${m[1]}.${u[1]} is not exported by ${m[2]}`); }
}

/** config.js imports nothing from the game, so the real numbers can be read here instead of being listed twice. */
const CONFIG = await import(pathToFileURL(join(BP, "scripts/config.js")).href).catch((e) => (err(join(BP, "scripts/config.js"), `cannot be read: ${e.message}`), { MOVES: {}, TECHNIQUES: {}, GRADES: [], CURSES: {} }));
/** Values handed over with a call, e.g. 2 for [a, f(b, c)]. Undefined when there is no array. */
function countArgs(text) {
  if (!text.startsWith("[")) return text.startsWith("undefined") || !text ? 0 : undefined;
  let depth = 0, n = 1; for (const c of text) { if ("[({".includes(c)) depth++; else if ("])}".includes(c) && --depth === 0) break; else if (c === "," && depth === 1) n++; } return /^\[\s*\]/.test(text) ? 0 : n;
}

// ---------------------------------------------------------------- manifests
const mans = [BP, RP].map((d) => [join(d, "manifest.json"), load(join(d, "manifest.json"))]);
if (mans.every(([, m]) => m)) {
  const [[bf, b], [rf, r]] = mans; const ids = new Set();
  for (const [f, m] of mans) for (const u of [m.header.uuid, ...m.modules.map((x) => x.uuid)]) { if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(u)) err(f, `bad UUID ${u}`); if (ids.has(u)) err(f, `UUID used twice: ${u}`); ids.add(u); }
  const v = JSON.stringify(b.header.version);
  for (const [f, m] of mans) for (const x of [m.header, ...m.modules, ...m.dependencies.filter((d) => d.uuid)]) if (JSON.stringify(x.version) !== v) err(f, `version ${JSON.stringify(x.version)} differs from ${v}`);
  if (JSON.stringify(b.header.min_engine_version) !== JSON.stringify(r.header.min_engine_version)) err(rf, "min_engine_version differs between packs");
  if (!b.dependencies.some((d) => d.uuid === r.header.uuid)) err(bf, "does not depend on the resource pack"); if (!r.dependencies.some((d) => d.uuid === b.header.uuid)) err(rf, "does not depend on the behaviour pack");
  const pj = JSON.parse(readFileSync(join(DEV, "package.json"), "utf8")).devDependencies;
  for (const d of b.dependencies.filter((x) => x.module_name)) { if (/beta|alpha|rc|internal/i.test(d.version)) err(bf, `${d.module_name} ${d.version} is not a stable version`); if (pj[d.module_name] !== d.version) err(bf, `${d.module_name} ${d.version} but dev typings are ${pj[d.module_name]}`); if (!["@minecraft/server", "@minecraft/server-ui"].includes(d.module_name)) err(bf, `unexpected module ${d.module_name}`); }
  const entry = b.modules.find((m) => m.type === "script")?.entry; if (!entry || !existsSync(join(BP, entry))) err(bf, `script entry ${entry} is missing`);
  if (b.capabilities?.length || b.metadata?.product_type === "beta") warn(bf, "declares capabilities");
  const ver = /VERSION\s*=\s*"([^"]+)"/.exec(allCode)?.[1]; if (ver && ver !== b.header.version.join(".")) err(bf, `config VERSION ${ver} differs from the manifest`);
}

// ---------------------------------------------------------------- forbidden things
for (const f of files) {
  const n = basename(f);
  if (n === "player.json" || n === "player.entity.json") err(f, "player.json must never be shipped");
  if (/^glyph_E[01]\.png$/i.test(n)) err(f, "would blank vanilla glyphs; use glyph_E2.png");
  if (/spawn_rules/.test(f)) err(f, "spawning is script only");
  if (/^\.|~$|\.(psd|py|md|zip|wav|bak)$|Thumbs/i.test(n)) err(f, "does not belong in a pack");
  if (relative(ROOT, f).length > 80) err(f, "path is longer than 80 characters (breaks on consoles)");
  if (/[A-Z ]/.test(relative(dirname(BP), f).split("/").slice(1).join("/").replace(/glyph_E2|en_US/, ""))) err(f, "upper case or space in the path");
}
for (const [f, j] of json) if (JSON.stringify(j ?? "").includes('"minecraft:player"') && /entities|entity\//.test(f) && j?.["minecraft:entity"]?.description?.identifier === "minecraft:player") err(f, "overrides the player");

// ---------------------------------------------------------------- lang
/** Words for things that are not in the game yet and must not leak into its text. Hashed, because this file is public. */
const NOT_YET = new Set(["0638852a0b17772a", "f70ed1eb23ed14b6", "8accd64783894c6c", "1ab66843d4a7f9fd"]);
const lang = {};
for (const base of [BP, RP]) {
  const name = basename(base), dir = join(base, "texts"); lang[name] = new Map(); const list = load(join(dir, "languages.json")) ?? []; if (!list.length) err(join(dir, "languages.json"), "missing or empty");
  for (const l of list) { const f = join(dir, `${l}.lang`); if (!existsSync(f)) { err(f, "missing"); continue; } readFileSync(f, "utf8").split(/\r?\n/).forEach((line, i) => { if (!line.trim() || line.startsWith("##")) return; const eq = line.indexOf("="); if (eq < 1) return err(f, `line ${i + 1} is not key=value`); const k = line.slice(0, eq), v = line.slice(eq + 1); if (k !== k.trim()) err(f, `space around key "${k}"`); if (l === "en_US") { if (lang[name].has(k)) err(f, `key "${k}" twice`); lang[name].set(k, v); } if (!v.trim()) err(f, `"${k}" is empty`); for (const w of v.toLowerCase().match(/[a-z]+/g) ?? []) if (NOT_YET.has(createHash("sha256").update(w).digest("hex").slice(0, 16))) err(f, `"${k}" mentions something that is not in this version: ${v}`); }); }
  for (const k of ["pack.name", "pack.description"]) if (!lang[name].has(k)) err(join(dir, "en_US.lang"), `lacks ${k}`);
}
const L = lang.JJK_RP; const LF = join(RP, "texts/en_US.lang"); const used = new Set();
const need = (key, from) => { used.add(key); if (!L.has(key)) err(from, `lang key "${key}" is missing from the resource pack`); };
for (const [f, s] of allStrings) if (/^jjk\.[a-z_]+(\.[\w:]+)+$/.test(s)) need(s, f);
/** Keys built from templates: `jjk.move.${key}.name` must match at least one key for every grade or move it can meet. */
for (const [f, s] of code) for (const m of s.matchAll(/`(jjk\.(?:[\w.]|\$\{[^}]*\})+)`/g)) { if (!m[1].includes("${")) continue; const re = new RegExp(`^${m[1].replace(/\./g, "\\.").replace(/\$\{[^}]*\}/g, "[\\w:.]+")}$`); const hit = [...L.keys()].filter((k) => re.test(k)); if (m[1].startsWith("jjk.${")) continue; if (!hit.length) err(f, `no lang key matches \`${m[1]}\``); hit.forEach((k) => used.add(k)); }
const values = (key) => ((L.get(key) ?? "").match(/%(?:\d+\$?)?s|%\d/g) ?? []).length;
/** A toast gets exactly as many values as its text has places for. */
for (const [f, c] of code) for (const m of c.matchAll(/(?:\b(?:toast|deny)\([^()"]*(?:"\w+",\s*)?|\breturn\s+)"(jjk\.toast\.\w+)"(?:\s*,\s*([^\n]*))?/g)) { const n = countArgs(m[2] ?? ""); if (L.has(m[1]) && n !== undefined && n !== values(m[1])) err(f, `${m[1]} takes ${values(m[1])} values, this call gives ${n}`); }
for (const key of Object.keys(CONFIG.MOVES)) for (const part of ["name", "what", "how"]) need(`jjk.move.${key}.${part}`, LF);
for (const key of Object.keys(CONFIG.TECHNIQUES)) for (const part of ["", ".short", ".what"]) need(`jjk.technique.${key}${part}`, LF);
for (const { id } of CONFIG.GRADES) need(`jjk.grade.${id}`, LF);
for (const key of Object.keys(CONFIG.PARTICLE_LEVELS ?? {})) need(`jjk.settings.particles.${key}`, LF);

// ---------------------------------------------------------------- PNG
const pngs = new Map();
/** Largest side per kind of texture, from the contract. Particle sheets hold many frames; every creature has the same grain, so big ones need more. */
const budgetOf = (rel) => [[/^textures\/particle\/jjk_(fx_|mask)/, 512], [/^textures\/items\//, 32], [/^textures\/entity\/(void|palace|garden)/, 1024], [/^textures\/entity\/(latchkey|ganesha|elephant|tidal_bull|mahoraga)/, 256], [/^textures\/entity\/(lurker|mimic|slit_woman|held_frame_run|tiger|totality|ox|toad|nue|serpent|agito)/, 128], [/^textures\/ui\/jjk_hud\//, 768], [/^textures\/ui\//, 256]].find(([re]) => re.test(rel))?.[1] ?? 64;
const particleBytes = inDir(RP, "textures/particle", ".png").reduce((n, f) => n + statSync(f).size, 0); if (particleBytes > 420 * 1024) err(null, `particle textures total ${(particleBytes / 1024).toFixed(0)} KB, budget 420 KB`);
for (const f of files.filter((x) => x.endsWith(".png"))) {
  let p; try { p = PNG.sync.read(readFileSync(f)); } catch (e) { err(f, `unreadable PNG: ${e.message}`); continue; }
  pngs.set(f, p); const { width: w, height: h } = p, pow = (n) => (n & (n - 1)) === 0;
  if (/pack_icon/.test(f)) { if (w !== h || w < 64 || w > 256) err(f, `pack icon is ${w}x${h}`); } else if (/glyph_/.test(f)) { if (w !== h || w % 16 || !pow(w)) err(f, `glyph sheet is ${w}x${h}, must be square, a power of two and divisible by 16`); if (w > 256) warn(f, `${w} px is large for a phone`); } else { const most = budgetOf(relative(RP, f)); if (w > most || h > most) err(f, `${w}x${h} is over the ${most} px budget`); if ((!pow(w) || !pow(h)) && !/textures\/ui\/jjk_hud\//.test(f)) (/textures\/items/.test(f) ? warn : err)(f, `${w}x${h} is not a power of two`); }
}
const tex = (p, from) => { if (!["png", "tga"].some((e) => existsSync(join(RP, `${p}.${e}`)))) err(from, `texture ${p} does not exist`); else usedTex.add(`${p}.png`); };
const usedTex = new Set(["pack_icon.png"]);
/** The game screens: every picture of ours they name has to exist. Theirs are not checked, they are the game's own. */
for (const [f, j] of json) if (f.startsWith(join(RP, "ui"))) for (const m of JSON.stringify(j ?? "").matchAll(/"(textures\/[^"]*jjk[^"]*)"/g)) tex(m[1].replace(/\.png$/, ""), f);
// glyphs used in scripts and lang must have pixels
const sheet = pngs.get(join(RP, "font/glyph_E2.png")); if (!sheet) err(join(RP, "font/glyph_E2.png"), "is missing"); usedTex.add("font/glyph_E2.png");
const glyphs = new Set([...allCode.matchAll(/\\u\{?([Ee][0-9a-fA-F]{3}|[Ff][0-8][0-9a-fA-F]{2})\}?/g)].map((m) => parseInt(m[1], 16))); for (const c of allCode + [...L.values()].join("")) { const n = c.codePointAt(0); if (n >= 0xe000 && n <= 0xf8ff) glyphs.add(n); }
for (const n of allCode.matchAll(/0x([eE]2[0-9a-fA-F]{2})/g)) glyphs.add(parseInt(n[1], 16));
for (const g of glyphs) { const hi = g >> 8; if (hi !== 0xe2 && hi !== 0xe0 && hi !== 0xe1) err(null, `glyph U+${g.toString(16)} has no sheet`); if (hi === 0xe2 && sheet) { const c = sheet.width / 16, x0 = (g & 15) * c, y0 = ((g >> 4) & 15) * c; let ink = 0; for (let y = y0; y < y0 + c; y++) for (let x = x0; x < x0 + c; x++) if (sheet.data[(y * sheet.width + x) * 4 + 3]) ink++; if (!ink) err(join(RP, "font/glyph_E2.png"), `cell U+${g.toString(16)} is used but empty`); } }

// ---------------------------------------------------------------- items
const itemTex = load(join(RP, "textures/item_texture.json"))?.texture_data ?? {};
for (const [k, v] of Object.entries(itemTex)) for (const t of [v.textures].flat()) tex(t.path ?? t, join(RP, "textures/item_texture.json"));
/** What strong curses leave behind. Held and swung like a weapon, so they are no moves. */
const tools = new Set(Object.values(CONFIG.TOOLS ?? {}).map((t) => t.item));
const registered = new Set([...allCode.matchAll(/registerCustomComponent\(\s*["'`]([^"'`]+)/g)].map((m) => m[1])); const itemIds = new Set(), usedComp = new Set();
for (const [f, j] of docs(BP, "items")) {
  const it = j["minecraft:item"], id = it?.description?.identifier, c = it?.components ?? {}; if (!id?.startsWith("jjk:")) { err(f, `identifier ${id}`); continue; } itemIds.add(id);
  const icon = c["minecraft:icon"], key = typeof icon === "string" ? icon : icon?.textures?.default ?? icon?.texture; if (!key) err(f, "has no icon"); else if (!itemTex[key]) err(f, `icon "${key}" is not in item_texture.json`);
  const nm = c["minecraft:display_name"]?.value; if (nm) need(nm, f); else need(`item.${id}`, f); const ib = c["minecraft:interact_button"]; if (typeof ib === "string") need(ib, f);
  for (const k of [...Object.keys(c), ...(c["minecraft:custom_components"] ?? [])]) if (!k.startsWith("minecraft:")) { usedComp.add(k); if (!registered.has(k)) err(f, `custom component ${k} is never registered in scripts`); }
  const ms = c["minecraft:max_stack_size"]; if ((ms?.value ?? ms) !== 1) err(f, "max_stack_size must be 1"); if (!tools.has(id)) { if (!("jjk:cast" in c)) err(f, "lacks the jjk:cast component"); if (c["minecraft:cooldown"]?.category !== id) err(f, "cooldown category must equal the item id"); } else if ("minecraft:durability" in c) err(f, "a cursed tool never breaks"); if (id.startsWith("minecraft:")) err(f, "overrides a vanilla item");
}
for (const k of registered) if (!usedComp.has(k)) warn(null, `component ${k} is registered but no item uses it`);
const kit = new Set(["jjk:handbook", CONFIG.MAXIMUM.item, ...Object.values(CONFIG.MOVES).map((m) => m.item), ...Object.values(CONFIG.SHADOWS).map((s) => s.item), ...tools]);
for (const id of kit) if (!itemIds.has(id)) err(null, `item ${id} is missing`); for (const id of itemIds) if (!kit.has(id)) err(null, `item ${id} belongs to no move`);
for (const [t, moves] of Object.entries(CONFIG.TECHNIQUES)) { if (moves.length !== 4) err(null, `${t} has ${moves.length} moves`); moves.forEach((k, i) => { if (!CONFIG.MOVES[k]) err(null, `${t}: move ${k} does not exist`); else if (CONFIG.MOVES[k].gradeIndex !== i) err(null, `${t}: ${k} unlocks at grade index ${CONFIG.MOVES[k].gradeIndex}, but is move ${i + 1}`); }); }

// ---------------------------------------------------------------- entities
const names = (sub, key) => new Map(docs(RP, sub).flatMap(([f, j]) => Object.keys(j[key] ?? {}).map((n) => [n, [f, j[key][n]]])));
const anims = names("animations", "animations"), ctrls = names("animation_controllers", "animation_controllers"), rcs = names("render_controllers", "render_controllers");
const geos = new Map(docs(RP, "models").flatMap(([f, j]) => (j["minecraft:geometry"] ?? []).map((g) => [g.description.identifier, [f, g]])));
const VANILLA_MATERIALS = new Set(["entity", "entity_static", "entity_alphatest", "entity_alphablend", "entity_emissive", "entity_emissive_alpha", "entity_nocull", "entity_alphatest_glint", "entity_alphatest_change_color", "entity_change_color", "entity_dissolve_layer0", "entity_dissolve_layer1", "slime_outer", "phantom", "spider", "enderman", "drowned", "blaze_head", "villager_v2", "villager_v2_masked", "breeze_wind"]);
/** Files of the game itself that a model of ours only names: the Mimic wears the real chest and the real villager. Each by its full name, so a slip of the pen still shows. */
const GAME_FILES = new Set(["textures/entity/chest/normal", "textures/entity/villager2/villager", "textures/entity/villager2/levels/level_stone",
  ...["plains", "desert", "jungle", "savanna", "snow", "swamp", "taiga"].map((n) => `textures/entity/villager2/biomes/biome_${n}`),
  ...["unskilled", "leatherworker", "toolsmith", "weaponsmith", "stonemason"].map((n) => `textures/entity/villager2/professions/${n}`),
  "animation.villager.general", "animation.villager.move", "animation.common.look_at_target"]);
/** Items with a model of their own in the hand. */
const held = new Map(); const soundIds = new Set(Object.keys(load(join(RP, "sounds/sound_definitions.json"))?.sound_definitions ?? {}));
const bpEnt = new Map(), rpEnt = new Map(), spawnEvents = new Set(), entityProps = new Set(), modelParts = new Set(), modelSounds = new Set();
for (const [f, j] of docs(BP, "entities")) {
  const e = j["minecraft:entity"], d = e?.description, id = d?.identifier; if (!id?.startsWith("jjk:") || !e.components) { err(f, `identifier ${id}`); continue; } bpEnt.set(id, f); const all = { ...e.components }; const groups = e.component_groups ?? {}; for (const g of Object.values(groups)) Object.assign(all, g);
  const isEv = (n, w) => { if (n && !n.startsWith("minecraft:") && !(n in (e.events ?? {}))) err(f, `${w}: event ${n} does not exist`); };
  const visit = (o, p) => { if (Array.isArray(o)) return o.forEach((x, i) => visit(x, `${p}[${i}]`)); if (!o || typeof o !== "object") return; if (typeof o.event === "string") isEv(o.event, p); for (const w of ["add", "remove"]) for (const g of [o[w]?.component_groups ?? []].flat()) if (!(g in groups)) err(f, `${p}.${w}: component group ${g} does not exist`); for (const k of Object.keys(o.set_property ?? {})) if (!(k in (d.properties ?? {}))) err(f, `${p}: property ${k} is not declared`); if (/_property$/.test(o.test ?? "") && !(o.domain in (d.properties ?? {}))) err(f, `${p}: property ${o.domain} is not declared`); for (const [k, v] of Object.entries(o)) visit(v, `${p}.${k}`); };
  visit(e.components, "components"); visit(groups, "component_groups"); visit(e.events ?? {}, "events"); for (const n of Object.keys(e.events ?? {})) spawnEvents.add(n);
  for (const k of Object.keys(d.properties ?? {})) entityProps.add(k); const family = e.components["minecraft:type_family"]?.family ?? []; const flies = "minecraft:projectile" in all, creature = family.includes("mob"), part = (CONFIG.CURSE_PARTS ?? []).includes(id);
  if (!("minecraft:physics" in all)) err(f, "has no physics component"); if (creature && !("minecraft:despawn" in all)) err(f, "has no despawn component");
  // Effects are never saved with the world, and end on their own should the script that made them be gone.
  if (!creature) { if (!("minecraft:transient" in e.components)) err(f, "an effect must be minecraft:transient"); const t = e.components["minecraft:timer"]; const ends = (n) => (e.events?.[n]?.add?.component_groups ?? []).some((g) => "minecraft:instant_despawn" in (groups[g] ?? {})); if (!t || !ends(t.time_down_event?.event)) err(f, "an effect needs a minecraft:timer that ends in minecraft:instant_despawn"); else if (t.time > (part ? 40 : 20)) warn(f, `stays for ${t.time} s when its script is gone`); }
  if (part) { if (!("minecraft:health" in e.components)) err(f, "part of a curse that can be hit, but has no health"); if (e.components["minecraft:knockback_resistance"]?.value !== 1) err(f, "part of a curse must have knockback_resistance 1"); for (const x of ["curse", "mob", "monster", "inanimate"]) if (family.includes(x)) err(f, `part of a curse must not be in the family ${x}`); }
  if (flies && (family.includes("inanimate") || family.includes("mob"))) err(f, "a projectile must be neither inanimate nor mob, or Infinity does not see it"); if (!flies && !creature && !family.includes(part ? "curse_part" : "inanimate")) err(f, part ? "part of a curse must carry the family curse_part" : "an effect must carry the family inanimate, or the moves will target it");
  if (id in CONFIG.CURSES) { for (const x of ["curse", "monster", "mob"]) if (!family.includes(x)) err(f, `family lacks ${x}`); if (!("jjk:flinch" in (e.events ?? {})) && id !== "jjk:flyhead") err(f, "has no jjk:flinch event: a Black Flash close by triggers it"); if (!d.is_spawnable) err(f, "a curse needs a spawn egg"); }
  if (id === "jjk:flyhead") { const fam = e.components["minecraft:type_family"]?.family ?? []; for (const x of ["curse", "monster", "mob"]) if (!fam.includes(x)) err(f, `family lacks ${x}`); const h = e.components["minecraft:health"]; if ((h?.max ?? h?.value) !== 6) err(f, "Flyhead must have 6 HP"); const a = e.components["minecraft:attack"]?.damage; if (a !== 2) err(f, `bite is ${a}, contract says 2`); if ("minecraft:burns_in_daylight" in all) err(f, "must not burn in daylight"); }
  need(`entity.${id}.name`, f); if (d.is_spawnable) need(`item.spawn_egg.entity.${id}.name`, f);
}
const models = [...docs(RP, "entity").map(([f, j]) => [f, j["minecraft:client_entity"]?.description, rpEnt]), ...docs(RP, "attachables").map(([f, j]) => [f, j["minecraft:attachable"]?.description, held])];
for (const [f, d, table] of models) {
  if (!d?.identifier) { err(f, "has no description"); continue; } if (table.has(d.identifier)) err(f, `${d.identifier} is described twice`); table.set(d.identifier, f); const an = d.animations ?? {};
  const locators = new Set([...Object.keys(d.locators ?? {}), ...Object.values(d.geometry ?? {}).flatMap((g) => (geos.get(g)?.[1].bones ?? []).flatMap((b) => Object.keys(b.locators ?? {})))]);
  for (const [k, id] of Object.entries(d.particle_effects ?? {})) { if (!particleIds().has(id)) err(f, `particle ${k} -> ${id} does not exist`); modelParts.add(id); }
  for (const [k, id] of Object.entries(d.sound_effects ?? {})) { if (id.startsWith("jjk") && !soundIds.has(id)) err(f, `sound ${k} -> ${id} is not defined`); modelSounds.add(id); }
  /** What a state or an animation starts: known here, at a place the model has. */
  const starts = (x, w) => { for (const p of [x.particle_effects ?? []].flat().flatMap((o) => (o.effect ? [o] : Object.values(o).flat()))) { if (!(p.effect in (d.particle_effects ?? {}))) err(f, `${w}: particle ${p.effect} is not listed`); if (p.locator && !locators.has(p.locator)) err(f, `${w}: the model has no locator "${p.locator}"`); } for (const p of [x.sound_effects ?? []].flat().flatMap((o) => (o.effect ? [o] : Object.values(o).flat()))) if (!(p.effect in (d.sound_effects ?? {}))) err(f, `${w}: sound ${p.effect} is not listed`); };
  for (const a of Object.values(an)) { const x = anims.get(a)?.[1]; if (x) starts(x, a); }
  for (const m of Object.values(d.materials ?? {})) if (!VANILLA_MATERIALS.has(m)) err(f, `material ${m} is not a known vanilla material`); for (const t of Object.values(d.textures ?? {})) if (t !== "textures/misc/enchanted_item_glint" && !GAME_FILES.has(t)) tex(t, f); for (const g of Object.values(d.geometry ?? {})) if (!geos.has(g)) err(f, `geometry ${g} does not exist`);
  for (const [k, a] of Object.entries(an)) if (!(a.startsWith("controller.") ? ctrls : anims).has(a) && !GAME_FILES.has(a)) err(f, `animation ${k} -> ${a} does not exist`);
  const short = (n, w) => { if (!(n in an)) err(f, `${w} uses undefined animation "${n}"`); }; for (const a of d.scripts?.animate ?? []) for (const n of typeof a === "string" ? [a] : Object.keys(a)) short(n, "scripts.animate");
  for (const a of Object.values(an)) { const c = ctrls.get(a)?.[1]; if (!c) continue; if (!(c.initial_state in c.states) && c.initial_state) err(f, `${a}: initial_state ${c.initial_state} missing`); for (const [sn, s] of Object.entries(c.states)) { for (const x of s.animations ?? []) for (const n of typeof x === "string" ? [x] : Object.keys(x)) short(n, `${a}/${sn}`); for (const t of s.transitions ?? []) for (const n of Object.keys(t)) if (!(n in c.states)) err(f, `${a}/${sn}: transition to missing state ${n}`); starts(s, `${a}/${sn}`); } }
  for (const r of d.render_controllers ?? []) { for (const n of typeof r === "string" ? [r] : Object.keys(r)) { const c = rcs.get(n)?.[1]; if (!c) { if (n.includes("jjk")) err(f, `render controller ${n} does not exist`); continue; } const t = JSON.stringify(c); for (const [re, tab, w] of [[/Geometry\.(\w+)/gi, d.geometry, "geometry"], [/Texture\.(\w+)/gi, d.textures, "texture"], [/Material\.(\w+)/gi, d.materials, "material"]]) for (const m of t.matchAll(re)) if (!(m[1] in (tab ?? {})) && !t.includes(`"Array.`)) err(f, `${n} uses undefined ${w} "${m[1]}"`); } }
  // animation bones must exist in the model, or the animation silently does nothing
  const bones = new Set(Object.values(d.geometry ?? {}).flatMap((g) => (geos.get(g)?.[1].bones ?? []).map((b) => b.name.toLowerCase()))); for (const a of Object.values(an)) for (const b of Object.keys(anims.get(a)?.[1].bones ?? {})) if (!bones.has(b.toLowerCase())) err(f, `${a} moves bone "${b}", which the model lacks`);
  for (const [part, g] of Object.entries(d.geometry ?? {})) { const G = geos.get(g)?.[1]; if (!G) continue; for (const b of G.bones ?? []) if (b.parent && !bones.has(b.parent.toLowerCase())) err(geos.get(g)[0], `bone ${b.name} has missing parent ${b.parent}`); const png = pngs.get(join(RP, `${d.textures[part] ?? Object.values(d.textures)[0]}.png`)); if (png && (png.width !== G.description.texture_width || png.height !== G.description.texture_height)) err(f, `texture is ${png.width}x${png.height}, the model says ${G.description.texture_width}x${G.description.texture_height}`); }
  if (table === held) { if (!itemIds.has(d.identifier)) err(f, `${d.identifier} is not an item`); if (basename(f) !== `${d.identifier.slice(4)}.entity.json`) err(f, `is about ${d.identifier}`); continue; }
  const bp = load(bpEnt.get(d.identifier) ?? ""); const props = bp?.["minecraft:entity"].description.properties ?? {}; for (const m of JSON.stringify([d, ...Object.values(an).map((a) => (ctrls.get(a) ?? anims.get(a))?.[1])]).matchAll(/q(?:uery)?\.property\('([^']+)'\)/g)) if (!props[m[1]]) err(f, `query.property('${m[1]}') is not declared`); else if (!props[m[1]].client_sync) err(f, `${m[1]} is not client_sync`);
}
for (const id of itemIds) if (!held.has(id)) err(null, `item ${id} has no model for the hand (attachables)`);
for (const [id, f] of bpEnt) if (!rpEnt.has(id)) err(f, `${id} has no client entity`); for (const [id, f] of rpEnt) if (!bpEnt.has(id)) err(f, `${id} has no behaviour entity`);
for (const [f, s] of allStrings) { if (/^jjk:[a-z_]+$/.test(s) && !itemIds.has(s) && !bpEnt.has(s) && !registered.has(s) && !spawnEvents.has(s) && !entityProps.has(s) && s !== "jjk:save" && !new RegExp(`Tag\\(["']${s}`).test(allCode)) (particleIds().has(s) ? () => {} : err)(f, `id "${s}" is not an item, entity, event, component or particle`); }
for (const m of allCode.matchAll(/triggerEvent\(\s*["']([^"']+)/g)) if (m[1].startsWith("jjk:") && !spawnEvents.has(m[1])) err(null, `triggerEvent("${m[1]}"): no entity has it`);

// ---------------------------------------------------------------- particles
function particleIds() { return particleIds.m ??= new Map(docs(RP, "particles").map(([f, j]) => [j.particle_effect?.description?.identifier, [f, j.particle_effect]])); }
const parts = particleIds(); const MATERIALS = new Set(["particles_alpha", "particles_blend", "particles_add", "particles_opaque"]);
for (const [id, [f, p]] of parts) {
  if (!id?.startsWith("jjk:")) err(f, `identifier ${id}`); const r = p.description.basic_render_parameters; if (!MATERIALS.has(r?.material)) err(f, `material ${r?.material}`); if (r?.texture?.startsWith("textures/particle/jjk")) tex(r.texture, f); else if (r?.texture !== "textures/particle/particles") err(f, `texture ${r?.texture}`);
  const c = p.components ?? {}; if (!Object.keys(c).some((k) => /^minecraft:emitter_rate_/.test(k))) err(f, "has no emitter rate"); if (!Object.keys(c).some((k) => /^minecraft:emitter_lifetime_/.test(k))) err(f, "has no emitter lifetime"); if (!c["minecraft:particle_lifetime_expression"]) err(f, "has no particle lifetime"); const steady = c["minecraft:emitter_rate_steady"];
  if (c["minecraft:emitter_lifetime_looping"]) { if (!modelParts.has(id)) err(f, "loops for ever; only an entity can stop it"); else if (!(steady?.max_particles <= 20)) err(f, `a trail is not thinned by the particle setting, so it may hold 20 at most, not ${steady?.max_particles}`); } if (c["minecraft:emitter_rate_manual"]) warn(f, "manual rate never emits from script"); if (c["minecraft:particle_motion_collision"]) warn(f, "uses collision, which is costly on phones");
  const uv = c["minecraft:particle_appearance_billboard"]?.uv, png = r?.texture && pngs.get(join(RP, `${r.texture}.png`)); if (uv && png) { if (uv.texture_width !== png.width || uv.texture_height !== png.height) err(f, `uv is laid out for ${uv.texture_width}x${uv.texture_height}, the texture is ${png.width}x${png.height}`); const box = uv.flipbook ? [uv.flipbook.base_UV, uv.flipbook.size_UV] : [uv.uv, uv.uv_size]; if (box.every((b) => b?.every?.((n) => typeof n === "number")) && (box[0][0] + box[1][0] > png.width || box[0][1] + box[1][1] > png.height)) err(f, "uv leaves the texture"); }
  // every variable must be defined by a curve, by the emitter, by the engine, by the script, or have a ?? default
  const text = JSON.stringify(p); const own = new Set([...Object.keys(p.curves ?? {}).map((k) => k.replace(/^v(ariable)?\./, "")), ...[...text.matchAll(/(?:v|variable)\.(\w+)\s*=(?!=)/g)].map((m) => m[1])]);
  for (const m of text.matchAll(/(?<![\w.])(?:v|variable)\.(\w+)(\s*\?\?)?/g)) if (!m[2] && !own.has(m[1]) && !/^(particle|emitter|entity)_/.test(m[1])) { const bare = [...text.matchAll(new RegExp(`(?<![\\w.])(?:v|variable)\\.${m[1]}(?!\\w)(\\s*\\?\\?)?`, "g"))].some((x) => !x[1]); if (bare && !new RegExp(`["'\`.\\s{,]${m[1]}["'\`]?\\s*[:,}]|variable\\.${m[1]}\\b`).test(allCode)) err(f, `variable.${m[1]} is never set`); }
  // One big sprite is the effect itself. Anything that comes in numbers has to follow the particle setting.
  const alone = c["minecraft:emitter_rate_instant"]?.num_particles === 1; if (!text.includes("amt") && !alone && !modelParts.has(id)) warn(f, "ignores variable.amt, so the particle setting cannot thin it");
}
const usedParts = new Set(allStrings.map(([, s]) => s).flatMap((s) => [s, `jjk:${s}`]).filter((s) => parts.has(s)));
for (const m of allCode.matchAll(/(?<![\w.])(?:emit|extra|send|puff)\(\s*[\w.()]+\s*,\s*["'](?:jjk:)?([a-z0-9_]+)["']/g)) if (!parts.has(`jjk:${m[1]}`)) err(null, `script sends particle jjk:${m[1]}, which does not exist`);
for (const [id, [f]] of parts) if (!usedParts.has(id) && !modelParts.has(id)) err(f, `${id} is not used by any script or entity`);

// ---------------------------------------------------------------- sounds
const sdFile = join(RP, "sounds/sound_definitions.json"), sd = load(sdFile)?.sound_definitions ?? {}, usedOgg = new Set(); let soundBytes = 0;
for (const [id, d] of Object.entries(sd)) { if (!d.sounds?.length) err(sdFile, `${id} has no files`); for (const s of d.sounds ?? []) { const n = typeof s === "string" ? s : s.name; const f = join(RP, `${n}.ogg`); usedOgg.add(f); if (!existsSync(f)) err(sdFile, `${id}: ${n}.ogg does not exist`); } if (!["player", "hostile", "ambient", "neutral", "block", "ui", "weather", "music", "record"].includes(d.category)) warn(sdFile, `${id} category ${d.category}`); }
for (const f of files.filter((x) => /\.(ogg|wav|fsb|mp3)$/.test(x))) {
  if (!f.endsWith(".ogg")) { err(f, "must be ogg"); continue; } const b = readFileSync(f); soundBytes += b.length; if (!usedOgg.has(f)) err(f, "is not in sound_definitions.json");
  const v = b.indexOf("\x01vorbis"); if (b.toString("latin1", 0, 4) !== "OggS" || v < 0) { err(f, "is not Ogg Vorbis"); continue; } const ch = b[v + 11]; if (ch !== 1) err(f, `${ch} channels; positional sound needs mono`);
}
if (soundBytes > 3 * 1024 * 1024) err(null, `sounds total ${(soundBytes / 1048576).toFixed(2)} MB, budget 3 MB`);
const usedSounds = new Set(); const eventSounds = JSON.stringify(load(join(RP, "sounds.json")) ?? {});
for (const m of eventSounds.matchAll(/"sound":"([^"]+)"/g)) { usedSounds.add(m[1]); if (m[1].startsWith("jjk") && !sd[m[1]]) err(join(RP, "sounds.json"), `sound ${m[1]} is not defined`); }
for (const id of Object.keys(load(join(RP, "sounds.json"))?.entity_sounds?.entities ?? {})) if (!bpEnt.has(id)) err(join(RP, "sounds.json"), `entity ${id} does not exist`);
for (const m of allCode.matchAll(/(?<![\w.])(?:sound|soundTo)\(\s*[\w.]+\s*,\s*["'](?:jjk\.)?([a-z0-9_]+)["']/g)) { usedSounds.add(`jjk.${m[1]}`); if (!sd[`jjk.${m[1]}`]) err(null, `script plays jjk.${m[1]}, which is not defined`); }
for (const m of allCode.matchAll(/playSound\(\s*["']([^"']+)["']/g)) { usedSounds.add(m[1]); if (m[1].startsWith("jjk") && !sd[m[1]]) err(null, `script plays ${m[1]}, which is not defined`); }
for (const id of Object.keys(sd)) if (!usedSounds.has(id) && !modelSounds.has(id) && !allStrings.some(([, s]) => s === id || `jjk.${s}` === id)) warn(sdFile, `${id} is never played`);

// ---------------------------------------------------------------- leftovers and size
/** The HUD puts the names of its pictures together from what the script sends, e.g. 'h' and the step of the health bar. Every such name has to have its picture. */
{ const steps = (k, n) => [...Array(n).keys()].map((i) => `${k}${String(i).padStart(n > 10 ? 2 : 1, "0")}`), moves = [0, 1, 2, 3, 4].flatMap((t) => [0, 1, 2, 3].flatMap((m) => [0, 1, 2, 3, 4].map((s) => `b${t}${m}${s}`)));
  const want = new Set(["press", ...moves, ...steps("h", 41), ...steps("g", 41), ...steps("c", 41), ...steps("m", 21), ...steps("f", 5), ...steps("k", 5), ...steps("t", 5), ...steps("s", 8), ...[0, 1, 2, 3].map((s) => `bmx${s}`)]);
  for (const n of want) tex(`textures/ui/jjk_hud/${n}`, join(RP, "ui/jjk_hud.json")); }
for (const [, s] of allStrings) if (/^textures\//.test(s)) usedTex.add(`${s.replace(/\.png$/, "")}.png`);
for (const [f, s] of allStrings) { const n = /^(jjk_\w+)(\.png)?$/.exec(s)?.[1]; if (n && !itemTex[n]) { if (existsSync(join(RP, `textures/items/${n}.png`))) usedTex.add(`textures/items/${n}.png`); else err(f, `icon ${n} does not exist`); } }
for (const [f, s] of allStrings) if (/^textures\/.*jjk/.test(s) && !existsSync(join(RP, `${s.replace(/\.png$/, "")}.png`))) err(f, `icon ${s} does not exist`);
for (const m of allCode.matchAll(/`(textures\/[^`]*)`/g)) { const re = new RegExp(`^${m[1].replace(/\$\{[^}]*\}/g, "[\\w]+")}(\\.png)?$`); let n = 0; for (const f of pngs.keys()) if (re.test(relative(RP, f)) || re.test(relative(RP, f).replace(/\.png$/, ""))) { usedTex.add(relative(RP, f)); n++; } if (!n) err(null, `no texture matches \`${m[1]}\``); }
for (const f of pngs.keys()) if (f.startsWith(RP) && !/_(mers|normal)\.png$/.test(f) && !usedTex.has(relative(RP, f))) warn(f, "is not used");
for (const k of L.keys()) if (/^jjk\./.test(k) && !used.has(k) && !allStrings.some(([, s]) => s.length > 3 && k.endsWith(s) && s.includes("."))) warn(LF, `key ${k} looks unused`);
/* package.py packs JSON without its indentation */ const total = files.reduce((n, f) => n + (f.endsWith(".json") ? (() => { try { return Buffer.byteLength(JSON.stringify(JSON.parse(readFileSync(f, "utf8")))); } catch { return statSync(f).size; } })() : statSync(f).size), 0); if (total > 12 * 1048576) err(null, `packs total ${(total / 1048576).toFixed(1)} MB, 12 MB is plenty for a phone`);
if (/\bplayer\.json\b|createExplosion|setBlockType|fillBlocks|runCommand/.test(allCode)) warn(null, "scripts edit blocks or run commands");

// ---------------------------------------------------------------- building blocks newer than the file says it is: the game ignores them silently
(() => {
  const dir = join(ROOT, "dev/node_modules/@minecraft/bedrock-schemas/forms/entity"); if (!existsSync(dir)) return warn(null, "bedrock-schemas is not installed, minimum versions skipped");
  const forms = new Map(); for (const f of readdirSync(dir)) if (f.endsWith(".form.json")) { const j = JSON.parse(readFileSync(join(dir, f), "utf8")); if (j.id) forms.set(j.id, j); }
  const num = (v) => { const [a = 0, b = 0, c = 0] = (Array.isArray(v) ? v : String(v).split(".")).map(Number); return a * 1e6 + b * 1e3 + c; };
  for (const name of readdirSync(join(ROOT, "JJK_BP/entities"))) {
    const file = join(ROOT, "JJK_BP/entities", name), j = JSON.parse(readFileSync(file, "utf8")), has = num(j.format_version), e = j["minecraft:entity"], seen = new Set();
    const need = (what, version) => { if (version && num(version) > has && !seen.has(what)) { seen.add(what); err(file, `${what} needs format_version ${version}, the file says ${j.format_version}`); } };
    for (const group of [e.components ?? {}, ...Object.values(e.component_groups ?? {})]) for (const [id, body] of Object.entries(group)) {
      const form = forms.get(id); if (!form) continue;
      need(id, form.versionIntroduced);
      if (form.versionDeprecated && num(form.versionDeprecated) <= has) err(file, `${id} stopped working with format_version ${form.versionDeprecated}`);
      if (body && typeof body === "object") for (const x of form.fields ?? []) if (x.id in body) need(`${id}.${x.id}`, x.versionIntroduced);
    }
  }
})();

// ---------------------------------------------------------------- Mojang schemas
await (async () => {
  let Ajv; try { ({ default: Ajv } = await import("ajv")); } catch { return warn(null, "ajv is not installed, schemas skipped"); }
  const S = join(DEV, "node_modules/@minecraft/bedrock-schemas/schemas"); const ajv = new Ajv({ strict: false, allErrors: true, validateFormats: false, logger: false }); const known = new Set(); const refs = new Set();
  // The published $id values do not match the relative $refs, so ids are replaced by file paths; refs to files that were not published become "anything".
  for (const f of walk(S).filter((x) => x.endsWith(".schema.json"))) { const j = JSON.parse(readFileSync(f, "utf8")); delete j.$schema; j.$id = `file://${f}`; known.add(j.$id); (function v(o) { if (o && typeof o === "object") { if (typeof o.$ref === "string" && !o.$ref.startsWith("#")) refs.add(new URL(o.$ref, j.$id).href.split("#")[0]); Object.values(o).forEach(v); } })(j); ajv.addSchema(j); }
  for (const r of refs) if (!known.has(r)) ajv.addSchema({ $id: r });
  const IGNORE = [[/^\/minecraft:geometry\/.* must be (string|object|array)$/, "the published model schema types every number as a string and knows only one of the two uv forms per cube"], [/random_hover\/hover_height.*object/, "vanilla bee.json itself writes hover_height as [min, max]"], [/part_visibility must be object/, "the game's own horse writes part_visibility as a list"]];
  // No plan for attachables: the published schema wants an object where the game has a string, and refuses the game's own bow.
  const plan = [["bp/entities", BP, "entities"], ["bp/items", BP, "items"], ["rp/entity", RP, "entity"], ["rp/models", RP, "models"], ["rp/particles", RP, "particles"], ["rp/render_controllers", RP, "render_controllers"], ["bp/animations", RP, "animations"], ["bp/animation_controllers", RP, "animation_controllers"]]; let n = 0;
  for (const [dir, base, sub] of plan) { const sf = join(S, dir, "index.schema.json"); if (!existsSync(sf)) continue; let v; try { v = ajv.getSchema(`file://${sf}`); } catch (e) { warn(null, `schema ${dir} does not compile: ${e.message}`); continue; }
    for (const [f, j] of docs(base, sub)) { n++; if (v(j)) continue; const seen = new Set(); for (const e of v.errors) { if (["anyOf", "oneOf", "if"].includes(e.keyword)) continue; const m = `${e.instancePath} ${e.message}${e.params.additionalProperty ? ` (${e.params.additionalProperty})` : ""}${e.params.allowedValues ? ` (${e.params.allowedValues.slice(0, 6)})` : ""}`; if (!IGNORE.some(([r]) => r.test(m)) && !seen.has(m)) { seen.add(m); warn(f, `schema: ${m}`); } } } }
  console.log(`schemas: ${n} files checked`);
})();

// ---------------------------------------------------------------- Vibrant Visuals
{
  const sets = files.filter((f) => f.endsWith(".texture_set.json"));
  for (const f of sets) {
    const set = load(f)?.["minecraft:texture_set"] ?? {}, at = (name) => join(dirname(f), `${name}.png`), mers = set.metalness_emissive_roughness_subsurface;
    if (!set.color || !existsSync(at(set.color))) err(f, `colour ${set.color} is missing`);
    if (typeof mers === "string") { if (!existsSync(at(mers))) err(f, `${mers} is missing`); else if (readFileSync(at(mers))[25] !== 6) err(f, `${mers} needs four channels`); } else if (!Array.isArray(mers) || mers.length !== 4) err(f, "needs metal, glow, rough and subsurface");
    if (set.normal && !existsSync(at(set.normal))) err(f, `${set.normal} is missing`);
  }
  for (const f of files.filter((x) => /textures\/(entity|particle)\/[^/]+\.png$/.test(x) && !/_(mers|normal)\.png$/.test(x))) if (!sets.includes(f.replace(/png$/, "texture_set.json"))) err(f, "has no texture set, run make_pbr.py");
  if (!load(join(RP, "manifest.json"))?.capabilities?.includes("pbr")) err(join(RP, "manifest.json"), 'needs the capability "pbr"');
}

// ---------------------------------------------------------------- mct validate
if (!process.argv.includes("--no-mct")) {
  /** [generator, pattern, why it is safe to ignore] */
  const IGNORE = [
    ["UNLINK", /ui_\w+\.png/, "handbook icons are referenced from ui.js, which mct does not read"],
    ["JSONF", /texture_set\.json.*metalness_emissive_roughness_subsurface/, "the game takes one value for the whole texture as [m, e, r, s] too"],
    ["JSONF", /random_hover\.hover_height/, "vanilla bee.json writes hover_height as [min, max]"],
    ["JSONF", /acid_spit\.json.*impact_damage\.damage/, "the game takes a plain number as well as [min, max]; the 2 HP were measured on the real server"],
    ["STRICT", /(acid_spit|pebble|fuga_arrow)\.json Uses a runtime_identifier/, "the three projectiles fly with the game's own snowball and arrow code on purpose"],
    ["UNLINK", /#texture/, "a binding: the HUD script says which picture it is, and the check above knows every name it can make"],
    ["UNLINK", /textures\/misc\/enchanted_item_glint/, "every vanilla attachable names this texture for the enchanted look"],
    ["UNLINK", new RegExp(`Link to vanilla texture item.* (${[...GAME_FILES].join("|")})$`), "the Mimic wears the game's own chest and villager on purpose"],
    ["FORMATVER", /.*/, "asks for 26.70 formats; we target 26.60 on purpose"], ["ITEMTYPE", /format version/, "same"], ["ENTITYTYPE", /format version/, "same"], ["PATHLENGTH", /non-lowercase/, "pack folder names JJK_BP/JJK_RP and glyph_E2.png (the game requires that name)"],
  ];
  const tmp = mkdtempSync(join(tmpdir(), "jjk-mct-"));
  try {
    for (const d of [BP, RP]) cpSync(d, join(tmp, "p", basename(d)), { recursive: true }); const cli = join(DEV, "node_modules/@minecraft/creator-tools/cli/index.mjs"); let out;
    try { out = execFileSync(process.execPath, [cli, "validate", "main", "-i", join(tmp, "p"), "-o", join(tmp, "o"), "--json"], { encoding: "utf8", timeout: 180000, stdio: ["ignore", "pipe", "pipe"], maxBuffer: 1 << 28 }); } catch (e) { out = e.stdout ?? ""; if (!out) throw e; }
    const items = JSON.parse(out.slice(out.indexOf("{"))).projects[0].items; let ignored = 0;
    if (items.length < 50) err(null, `mct returned only ${items.length} results, it did not really run`);
    for (const i of items) { if (!/^(error|warning|recommendation|testFail|internal)/i.test(i.type)) continue; const m = `${i.path ?? ""} ${i.message} ${i.data ?? ""}`; if (IGNORE.some(([g, r]) => g === i.generatorId && r.test(m)) && !/^error|^internal/i.test(i.type)) { ignored++; continue; } (/error|Fail|internal/i.test(i.type) ? err : warn)(null, `mct ${i.generatorId} ${m.trim()}`); }
    console.log(`mct validate: ${items.length} results, ${ignored} ignored with a reason`);
  } catch (e) { err(null, `mct validate did not run: ${String(e.stderr ?? e.message).slice(0, 300)}`); } finally { rmSync(tmp, { recursive: true, force: true }); }
}

for (const w of new Set(warnings)) console.log(`warning  ${w}`);
for (const e of new Set(errors)) console.log(`ERROR    ${e}`);
console.log(`particle textures ${(particleBytes / 1024).toFixed(0)} of 420 KB, ${bpEnt.size} entities, ${held.size} held models, ${itemIds.size} items`);
console.log(`${files.length} files, ${(total / 1024).toFixed(0)} KB (sounds ${(soundBytes / 1024).toFixed(0)} KB), ${parts.size} particles, ${Object.keys(sd).length} sounds, ${L.size} lang keys: ${new Set(errors).size} errors, ${new Set(warnings).size} warnings`);
process.exitCode = errors.length ? 1 : 0;

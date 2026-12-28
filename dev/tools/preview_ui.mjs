#!/usr/bin/env node
/**
 * Shows our own menus the way the game would lay them out, from the real files in JJK_RP/ui and the forms the real scripts send in the
 * mock game, and finds what the game would complain about.
 *
 *   node dev/tools/preview_ui.mjs                        docs/preview/gui_*.png
 *   node dev/tools/preview_ui.mjs --sheet out.png [512x236] [page,page] [columns] [dots]   pages at one screen size in one picture
 *   TECHNIQUE=projection before it shows the book of somebody with another technique
 *   node dev/tools/preview_ui.mjs --game <folder>        are the names we use in the game's own files? one folder in it for each version
 *
 * It knows as much of the game's UI language as our files use: inheritance, variables, sizes (px, %, %c, %cm, %x, %y, default), anchors,
 * offsets, layers, stack panels, collections, view bindings, nine-slices. Anything else is an error on purpose. The font is drawn here;
 * its widths are the game's as well as we know them.
 */
import { existsSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { PNG } from "pngjs";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "../..");
const RP = join(ROOT, "JJK_RP");
const json = (path) => JSON.parse(readFileSync(path, "utf8"));

/** Sizes of the screen in menu pixels: two iPhones on their side at the two usual scales, an iPad, and the smallest the game goes. */
export const SCREENS = { phone: [640, 295], phone_large: [512, 236], tablet: [480, 360], smallest: [320, 240] };

// ---------------------------------------------------------------- the language

/** What we take from the game, as far as the layout needs it. Both are the same in 26.60.5, 26.70.3 and 1.27.0.22. */
const GAME = { "common.button": { type: "button", size: ["100%", "100%"], layer: 1 }, "common.scrolling_panel": { type: "scrolling_panel" }, "hud.gui_hotbar_slot_button_prototype": { type: "button", layer: 2, "$pressed_button_name|default": "button.hotbar_select" } };
const TYPES = new Set(["panel", "collection_panel", "stack_panel", "image", "label", "button", "scrolling_panel"]);
const ANCHORS = { top_left: [0, 0], top_middle: [0.5, 0], top_right: [1, 0], left_middle: [0, 0.5], center: [0.5, 0.5], right_middle: [1, 0.5], bottom_left: [0, 1], bottom_middle: [0.5, 1], bottom_right: [1, 1] };
const KEYS = new Set(["type", "size", "min_size", "max_size", "offset", "anchor_from", "anchor_to", "layer", "alpha", "controls", "bindings", "texture", "keep_ratio", "text", "color", "font_scale_factor", "text_alignment", "orientation", "collection_name", "collection_index", "factory", "property_bag", "bilinear", "shadow", "localize", "default_control", "hover_control", "pressed_control"]);
const SOURCES = { "#title_text": "title", "#form_text": "body", "#hud_title_text_string": "title" };

/** Every control of our files by its full name. */
export function loadUi() {
  const files = ["ui/server_form.json", "ui/hud_screen.json", ...json(join(RP, "ui/_ui_defs.json")).ui_defs], ui = new Map();
  for (const file of files) {
    const { namespace, ...controls } = json(join(RP, file));
    for (const [key, props] of Object.entries(controls)) { const [name, base] = key.split("@"); ui.set(`${namespace}.${name}`, { base, props }); }
  }
  return ui;
}

/** A binding expression as a tree. Throws where the game would call it malformed. */
export function parse(source) {
  const tokens = source.match(/'[^']*'|#[\w.]+|\$\w+|[\d.]+|\b(?:not|and|or)\b|[()=<>+*/-]|\S/g) ?? []; let i = 0;
  const take = (want) => { const t = tokens[i++]; if (t === undefined || (want && t !== want)) throw new Error(`malformed binding: ${source}`); return t; };
  const level = (ops, next) => () => { let a = next(); while (ops.includes(tokens[i])) { const op = take(); a = [op, a, next()]; } return a; };
  const one = () => { const t = take(); if (t === "(") { const inner = any(); take(")"); return inner; } if (t === "not") return ["not", one()]; if (t[0] === "'") return ["text", t.slice(1, -1)]; if (t[0] === "#" && t.length > 1) return ["get", t]; if (/^[\d.]+$/.test(t)) return ["number", Number(t)]; throw new Error(`malformed binding: ${source}`); };
  const product = level(["*", "/"], one), sum = level(["+", "-"], product), same = level(["=", "<", ">"], sum), both = level(["and"], same), any = level(["or"], both);
  const tree = any(); if (i < tokens.length) throw new Error(`malformed binding: ${source}`); return tree;
}
function evaluate([op, a, b], bag) {
  switch (op) {
    case "text": case "number": return a;
    case "get": return bag[a] ?? "";
    case "not": return !evaluate(a, bag);
    case "and": return evaluate(a, bag) && evaluate(b, bag);
    case "or": return evaluate(a, bag) || evaluate(b, bag);
    case "=": return evaluate(a, bag) === evaluate(b, bag);
    case "-": { const x = evaluate(a, bag), y = evaluate(b, bag); return typeof x === "string" ? x.split(String(y)).join("") : x - y; }
    case "+": return evaluate(a, bag) + evaluate(b, bag);
    case "*": { const x = evaluate(a, bag), y = evaluate(b, bag), cut = /^%\.(\d+)s$/.exec(String(x)); return cut ? Buffer.from(String(y)).subarray(0, Number(cut[1])).toString() : x * y; }
    default: return op === "<" ? evaluate(a, bag) < evaluate(b, bag) : evaluate(a, bag) > evaluate(b, bag);
  }
}

/** One control with everything it inherits, its variables filled in, and its children. */
function make(ui, form, key, own, scope, parent) {
  const [name, first] = key.split("@"), path = `${parent ? parent.path : ""}/${name}`, chain = [own];
  for (let ref = first; ref; ) { const def = GAME[ref] ? { props: GAME[ref] } : ui.get(ref); if (!def) throw new Error(`${path}: there is no ${ref}`); chain.unshift(def.props); ref = def.base; }
  const props = Object.assign({}, ...chain), vars = { ...scope };
  for (const [k, v] of Object.entries(props)) if (k[0] === "$" && !k.endsWith("|default")) vars[k] = v;
  for (const [k, v] of Object.entries(props)) if (k.endsWith("|default") && !(k.slice(0, -8) in vars)) vars[k.slice(0, -8)] = v;
  const value = (name) => { if (!(name in vars)) throw new Error(`${path}: ${name} has no value`); return vars[name]; };
  const node = { path, parent, props: {}, children: [], sizes: [], busy: [] };
  for (const [k, v] of Object.entries(props)) {
    if (k[0] === "$" || k === "controls") continue; if (!KEYS.has(k)) throw new Error(`${path}: unknown property ${k}`);
    node.props[k] = typeof v === "string" && v[0] === "$" ? value(v) : k === "bindings" ? v.map((b) => (b.source_property_name ? { ...b, source_property_name: b.source_property_name.replace(/\$\w+/g, (n) => `'${value(n)}'`) } : b)) : v;
  }
  const type = (node.type = node.props.type); if (!TYPES.has(type)) throw new Error(`${path}: unknown type ${type}`);
  for (const k of ["anchor_from", "anchor_to"]) if (k in node.props && !ANCHORS[node.props[k]]) throw new Error(`${path}: unknown anchor ${node.props[k]}`);
  if (type === "button") node.press = value("$pressed_button_name");
  for (const child of props.controls ?? []) for (const [k, v] of Object.entries(child)) node.children.push(make(ui, form, k, v, vars, node));
  if (type === "scrolling_panel") node.children.push(make(ui, form, `content@${value("$scrolling_content")}`, {}, vars, node));
  const { factory } = node.props; if (factory) { if (factory.name !== "buttons") throw new Error(`${path}: unknown factory`); const id = factory.control_ids.button.replace(/^@?/, "@"); form.buttons.forEach((_, i) => node.children.push(make(ui, form, `button_${i}${id}`, { collection_index: i }, vars, node))); }
  bind(node, form); return node;
}

/** Fills in what the form and the view bindings say. */
function bind(node, form) {
  const bag = (node.bag = { ...node.props.property_bag }), view = []; (form.named ??= {})[node.path.split("/").at(-1)] = bag;
  for (const b of node.props.bindings ?? []) {
    if (b.binding_type === "view") { view.push(b); continue; }
    if (b.binding_type === "collection" || b.binding_type === "collection_details") {
      let at = node; while (at && at.props.collection_index === undefined) at = at.parent;
      if (!at || at.parent?.props.collection_name !== b.binding_collection_name) throw new Error(`${node.path}: no place in ${b.binding_collection_name}`);
      node.index = at.props.collection_index; const button = form.buttons[node.index]; if (!button) { node.outside = true; continue; } if (b.binding_type === "collection_details") continue;
      const found = { "#form_button_text": button.text, "#form_button_texture": button.icon ?? "", "#form_button_texture_file_system": "" }[b.binding_name]; if (found === undefined) throw new Error(`${node.path}: ${b.binding_name} is nothing the game offers`); bag[b.binding_name_override ?? b.binding_name] = found;
    } else if (b.binding_name in SOURCES) bag[b.binding_name_override ?? b.binding_name] = form[SOURCES[b.binding_name]] ?? "";
    else if (b.binding_name !== "#form_button_contents") throw new Error(`${node.path}: ${b.binding_name} is nothing the game offers`);
  }
  for (const b of view) for (const other of view) if (!b.source_control_name && parseNames(b.source_property_name).includes(other.target_property_name)) throw new Error(`${node.path}: view bindings feed each other`);
  for (const b of view) {
    const from = b.source_control_name ? form.named[b.source_control_name] : bag; if (!from) throw new Error(`${node.path}: there is no control called ${b.source_control_name}`);
    bag[b.target_property_name] = evaluate(parse(b.source_property_name), from);
  }
  node.shown = node.props.visible !== false && bag["#visible"] !== false;
}
const parseNames = (source) => source.match(/#\w+/g) ?? [];

// ---------------------------------------------------------------- the font

/** Seven rows of five dots for each letter and an eighth for tails, one base-32 digit a row. */
const FONT = Object.fromEntries(`A ehvhhhh0 B uhuhhhu0 C ehggghe0 D uhhhhhu0 E vgsgggv0 F vgsgggg0 G fgjhhhe0 H hhvhhhh0 I s88888s0 J 11111he0 K hisihhh0 L ggggggv0 M hrlhhhh0 N hpljhhh0 O ehhhhhe0 P uhugggg0 Q ehhhhid0 R uhuhhhh0 S fge11he0 T v4444440 U hhhhhhe0 V hhhhaa40 W hhhhlrh0 X ha4ahhh0 Y ha444440 Z v1248gv0
a 00e1fhf0 b ggmphhu0 c 00ehghe0 d 11djhhf0 e 00ehvgf0 f 68u88880 g 00fhhf1u h ggmphhh0 i g0ggggg0 j 10111hhe k ggikoki0 l gggggg80 m 00qllhh0 n 00uhhhh0 o 00ehhhe0 p 00mphugg q 00djhf11 r 00mpggg0 s 00fge1u0 t 8s888840 u 00hhhhf0 v 00hhha40 w 00hhllf0 x 00ha4ah0 y 00hhhf1u z 00v248v0
0 ehjlphe0 1 4c4444v0 2 eh168hv0 3 eh161he0 4 359hv110 5 vgu11he0 6 68guhhe0 7 vh124440 8 ehhehhe0 9 ehhf12c0 . 00000gg0 , 00000ggg : 0gg00gg0 ; 0gg00ggg ! ggggg0g0 ' gg000000 " kk000000 - 000v0000 / 12248g00 ? eh124040 ( 48ggg840 ) g84448g0 + 0044v440 % hi2489h0 = 00v00v00`.split(/\s+/).reduce((all, part, i, list) => (i % 2 ? all : [...all, [part, [...list[i + 1]].map((c) => parseInt(c, 32))]]), []));
const NARROW = { " ": 4, i: 2, "!": 2, ".": 2, ",": 2, ":": 2, ";": 2, "|": 2, l: 3, "'": 3, t: 4, I: 4, "[": 4, "]": 4, f: 5, k: 5, "(": 5, ")": 5, "{": 5, "}": 5, "<": 5, ">": 5, '"': 5, "*": 5, "@": 7, "~": 7 };
const LINE = 10;
const isGlyph = (c) => c >= "\ue000" && c <= "\uf8ff";
const advance = (c) => (isGlyph(c) ? 10 : NARROW[c] ?? 6);
const long = (text) => [...text].reduce((n, c) => n + advance(c), 0);
/** The colour codes we use in the middle of a text; §r goes back to the colour of the label. */
const TINTS = { f: "FFFFFF", 7: "AAAAAA", h: "E3D4D1", e: "FFFF55", g: "DDD605" };
/** The colour of every letter that shows, if it has one of its own. */
function tints(text) {
  const out = []; let now;
  for (let i = 0; i < text.length; i++) if (text[i] === "§") { const hex = TINTS[text[++i]]; now = hex && [0, 2, 4].map((k) => parseInt(hex.slice(k, k + 2), 16)); } else out.push(now);
  return out;
}
/** Lines as the game breaks them, without colour codes. */
function wrap(text, width, scale) {
  const out = [];
  for (const line of text.replace(/§./g, "").split("\n")) { let now = ""; for (const word of line.split(" ")) { const next = now ? `${now} ${word}` : word; if (now && long(next) * scale > width + 0.01) { out.push(now); now = word; } else now = next; } out.push(now); }
  return out;
}

// ---------------------------------------------------------------- layout

const textOf = (node, form) => { const { text } = node.props; return text[0] === "#" ? node.bag[text] ?? (text in SOURCES ? form[SOURCES[text]] ?? "" : "") : text; };

function size(node, axis, form) {
  if (node.sizes[axis] !== undefined) return node.sizes[axis];
  if (node.busy[axis]) throw new Error(`${node.path}: its ${axis ? "height" : "width"} depends on itself`);
  node.busy[axis] = true;
  const measure = (spec) => {
    if (typeof spec === "number") return spec;
    if (spec === "default") {
      if (node.type !== "label") return size(node.parent, axis, form);
      const scale = node.props.font_scale_factor ?? 1, text = textOf(node, form);
      return axis === 0 ? Math.max(...wrap(text, Infinity, scale).map((l) => long(l) * scale)) : wrap(text, size(node, 0, form), scale).length * LINE * scale;
    }
    let total = 0, rest = spec.replace(/\s/g, "");
    while (rest) {
      const m = /^([+-]?)(\d+(?:\.\d+)?)(px|%cm|%c|%x|%y|%)?/.exec(rest); if (!m) throw new Error(`${node.path}: cannot read the size ${spec}`); rest = rest.slice(m[0].length);
      const n = (m[1] === "-" ? -1 : 1) * Number(m[2]), kids = () => node.children.filter((c) => c.shown).map((c) => size(c, axis, form));
      total += { px: () => n, undefined: () => n, "%": () => (n / 100) * size(node.parent, axis, form), "%x": () => (n / 100) * size(node, 0, form), "%y": () => (n / 100) * size(node, 1, form), "%c": () => (n / 100) * kids().reduce((a, b) => a + b, 0), "%cm": () => (n / 100) * Math.max(0, ...kids()) }[m[3]]();
    }
    return total;
  };
  let out = measure((node.props.size ?? ["default", "default"])[axis]); const { min_size: least, max_size: most } = node.props;
  if (most) out = Math.min(out, measure(most[axis])); if (least) out = Math.max(out, measure(least[axis]));
  node.busy[axis] = false; return (node.sizes[axis] = out);
}

/**
 * Every visible thing on the screen, back to front: { kind: "image" | "label" | "tap", x, y, w, h, clip, … }.
 * @param {{ title: string, body?: string, buttons: { text: string, icon?: string }[] }} form
 */
export function layout(ui, form, [w, h], first = "jjk_book.look") {
  const screen = { path: "", props: { collection_name: undefined }, sizes: [w, h], busy: [], children: [] }, root = make(ui, form, `look@${first}`, {}, {}, screen), out = []; let order = 0;
  const walk = (node, x, y, z, clip, alpha) => {
    if (!node.shown) return; const W = size(node, 0, form), H = size(node, 1, form), { props } = node, add = (kind, more) => out.push({ kind, path: node.path, x, y, w: W, h: H, z, order: order++, clip, index: node.index, node, ...more });
    if (node.outside) throw new Error(`${node.path} shows a button the form does not have`);
    alpha *= props.alpha ?? 1; if (node.type === "image") { const texture = node.bag["#texture"] ?? props.texture; if (texture) add("image", { texture, alpha, smooth: props.bilinear === true }); }
    if (node.type === "label") add("label", { lines: wrap(textOf(node, form), W, props.font_scale_factor ?? 1), tints: tints(textOf(node, form)), scale: props.font_scale_factor ?? 1, color: props.color ?? [1, 1, 1], align: props.text_alignment ?? "left" });
    if (node.type === "button") { add("tap", { press: node.press }); node = { ...node, children: node.children.filter((c) => c.path.endsWith("/default")) }; }
    if (node.type === "scrolling_panel") clip = { x: x + 2, y, w: W - 4, h: H - 2 };
    let along = 0; for (const child of node.children) {
      if (!child.shown) continue; const cw = size(child, 0, form), ch = size(child, 1, form), from = ANCHORS[child.props.anchor_from ?? "center"], to = ANCHORS[child.props.anchor_to ?? "center"];
      const [ox, oy] = (child.props.offset ?? [0, 0]).map((v, axis) => { if (typeof v === "number") return v; let n = 0; for (const m of v.replace(/\s/g, "").matchAll(/([+-]?)(\d+(?:\.\d+)?)(px|%)?/g)) n += (m[1] === "-" ? -1 : 1) * Number(m[2]) * (m[3] === "%" ? [W, H][axis] / 100 : 1); return n; });
      let cx = x + from[0] * W - to[0] * cw + ox, cy = y + from[1] * H - to[1] * ch + oy;
      if (node.type === "stack_panel") { if (props.orientation === "horizontal") cx = x + along + ox; else cy = y + along + oy; along += props.orientation === "horizontal" ? cw : ch; }
      if (node.type === "scrolling_panel") { cx = x + 2; cy = y; }
      walk(child, cx, cy, z + (child.props.layer ?? 0), clip, alpha);
    }
  };
  walk(root, 0, 0, 0, undefined, 1); return out.sort((a, b) => a.z - b.z || a.order - b.order);
}

// ---------------------------------------------------------------- what is wrong

/** Things the game's content log would report, whatever form is open: names, types, anchors, bindings, sizes. */
export function complaints(ui) {
  const out = [], seen = (key, props, where) => {
    const ref = key.split("@")[1]; if (ref && !GAME[ref] && !ui.has(ref)) out.push(`${where}: there is no ${ref}`);
    for (const b of props.bindings ?? []) if (b.source_property_name) try { parse(b.source_property_name.replace(/\$\w+/g, "'x'")); } catch (e) { out.push(`${where}: ${e.message}`); }
    for (const id of Object.values(props.factory?.control_ids ?? {})) if (!ui.has(id.replace(/^@/, ""))) out.push(`${where}: there is no ${id}`);
    for (const k of ["anchor_from", "anchor_to"]) if (props[k] !== undefined && !ANCHORS[props[k]]) out.push(`${where}: unknown anchor ${props[k]}`);
    if (props.type && !TYPES.has(props.type)) out.push(`${where}: unknown type ${props.type}`);
    if (JSON.stringify([props.size, props.min_size, props.max_size] ?? "").includes("fill")) out.push(`${where}: "fill" is not used here, the previewer cannot check it`);
    for (const t of [props.texture, props.$press]) if (typeof t === "string" && !/^[$#]/.test(t) && !existsSync(join(RP, `${t}.png`))) out.push(`${where}: there is no picture ${t}`);
    for (const m of props.modifications ?? []) for (const v of m.value) if (m.array_name !== "bindings") for (const [k, p] of Object.entries(v)) seen(k, p, `${where}/${k}`); else seen("", { bindings: [v] }, where);
    for (const child of props.controls ?? []) for (const [k, p] of Object.entries(child)) seen(k, p, `${where}/${k}`);
  };
  for (const [name, { base, props }] of ui) seen(`${name}${base ? `@${base}` : ""}`, props, name);
  // Sizes: every control there is, whether a page shows it or not.
  const form = { title: "", body: "words", buttons: Array.from({ length: 40 }, () => ({ text: "words", icon: "x" })) }, sizes = (node) => { for (const axis of [0, 1]) try { size(node, axis, form); } catch (e) { out.push(e.message); } node.children.forEach(sizes); };
  try { sizes(make(ui, form, "look@jjk_book.look", {}, {}, { path: "", props: {}, sizes: [640, 295], busy: [], children: [] })); } catch (e) { out.push(e.message); } return out;
}

/** What we name of the game's own, against copies of its files: one folder for each version, anywhere under `folder`. */
export function strangers(ui, folder) {
  const out = [], versions = readdirSync(folder, { withFileTypes: true }).filter((d) => d.isDirectory()).map((d) => d.name).filter((v) => readdirSync(join(folder, v), { recursive: true }).some((f) => String(f).endsWith("server_form.json")));
  const names = new Set([...ui.values()].flatMap(({ base, props }) => [base, ...JSON.stringify(props).matchAll(/@((?:common|server_form)\.\w+)"/g)].map((m) => (Array.isArray(m) ? m[1] : m))).filter((n) => n && !ui.has(n))); names.add("server_form.main_screen_content").add("server_form.long_form");
  for (const v of versions) for (const name of names) {
    const [space, own] = name.split("."), file = readdirSync(join(folder, v), { recursive: true }).map(String).find((f) => f.endsWith(space === "common" ? "ui_common.json" : `${space}.json`)), text = file ? readFileSync(join(folder, v, file), "utf8") : "";
    if (!new RegExp(`^ {2}"${own}(@[\\w.]+)?":`, "m").test(text)) out.push(`${v}: no ${name}`);
  }
  if (!versions.length) out.push(`${folder}: no version of the game's files`); return { out, versions, names: [...names] };
}

const over = (a, b, slack = 0.5) => Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x) > slack && Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y) > slack;
const within = (a, b) => a.x >= b.x - 1 && a.y >= b.y - 1 && a.x + a.w <= b.x + b.w + 1 && a.y + a.h <= b.y + b.h + 1;
/** The words themselves, not the room they were given. */
function ink(label) {
  const wide = Math.max(...label.lines.map((l) => long(l) * label.scale)), dx = { left: 0, center: 0.5, right: 1 }[label.align] * (label.w - wide);
  const box = { ...label, x: label.x + dx, w: wide }; if (label.clip) { const y = Math.max(box.y, label.clip.y); box.h = Math.min(box.y + box.h, label.clip.y + label.clip.h) - y; box.y = y; } return box;
}
/** What does not fit on one page: words over words or over the edge, touch targets that are small or overlap. least: how small one may be. */
export function misfits(items, [w, h], least = 24) {
  const out = [], words = items.filter((i) => i.kind === "label" && i.lines.join("").trim()).map(ink), taps = items.filter((i) => i.kind === "tap");
  words.forEach((a, n) => {
    if (a.x < -0.5 || a.y < -0.5 || a.x + a.w > w + 0.5 || a.y + a.h > h + 0.5) out.push(`"${a.lines.join(" ")}" runs off the screen`);
    if (a.w > a.node.sizes[0] + 0.5) out.push(`"${a.lines.join(" ")}" is wider than its place`);
    for (const b of words.slice(n + 1)) if (over(a, b)) out.push(`"${a.lines.join(" ")}" and "${b.lines.join(" ")}" overlap`);
    for (const t of taps) if (over(a, t, 2) && !within(a, t)) out.push(`"${a.lines.join(" ")}" lies across the edge of button ${t.index}`);
  });
  for (const i of items) if (i.kind === "image" && i.node.props.keep_ratio !== false) { const im = picture(i.texture); if (!im.slices && Math.abs(i.w * im.height - i.h * im.width) > 0.02 * i.w * im.height) out.push(`${i.path}: its picture is stretched`); }
  taps.forEach((a, n) => { if (a.w < least || a.h < least) out.push(`button ${a.index} is only ${a.w.toFixed(1)} by ${a.h.toFixed(1)}`); for (const b of taps.slice(n + 1)) if (over(a, b)) out.push(`buttons ${a.index} and ${b.index} overlap`); });
  return out;
}

// ---------------------------------------------------------------- drawing

const pictures = new Map();
function picture(name) {
  const path = join(RP, `${name.replace(/\.png$/, "")}.png`);
  if (!pictures.has(path)) { const png = PNG.sync.read(readFileSync(path)), side = path.replace(/\.png$/, ".json"); pictures.set(path, { ...png, slices: existsSync(side) ? json(side).nineslice_size : 0 }); }
  return pictures.get(path);
}
export class Sheet {
  constructor(w, h) { this.w = w; this.h = h; this.data = Buffer.alloc(w * h * 4, 255); }
  dot(x, y, r, g, b, a) { if (x < 0 || y < 0 || x >= this.w || y >= this.h || a <= 0) return; const i = (y * this.w + x) * 4; for (const [k, v] of [r, g, b].entries()) this.data[i + k] = Math.round(this.data[i + k] + (v - this.data[i + k]) * a); }
  rect(x0, y0, x1, y1, [r, g, b], a = 1) { for (let y = Math.round(y0); y < Math.round(y1); y++) for (let x = Math.round(x0); x < Math.round(x1); x++) this.dot(x, y, r, g, b, a); }
  /** The same with soft edges ("bilinear"): every dot takes the average of what lies under it. */
  smooth(im, x0, y0, w, h, k, alpha, limit) {
    const X0 = Math.round(x0 * k), Y0 = Math.round(y0 * k), X1 = Math.round((x0 + w) * k), Y1 = Math.round((y0 + h) * k), fx = im.width / (X1 - X0), fy = im.height / (Y1 - Y0), rx = Math.max(1, fx) / 2, ry = Math.max(1, fy) / 2;
    const parts = (mid, r, end) => { const out = []; for (let i = Math.floor(mid - r); i < mid + r; i++) out.push([Math.min(end - 1, Math.max(0, i)), Math.min(i + 1, mid + r) - Math.max(i, mid - r)]); return out; };
    for (let y = Math.max(Y0, limit.y); y < Math.min(Y1, limit.y + limit.h); y++) { const down = parts((y + 0.5 - Y0) * fy, ry, im.height); for (let x = Math.max(X0, limit.x); x < Math.min(X1, limit.x + limit.w); x++) {
      const sum = [0, 0, 0, 0]; for (const [tx, u] of parts((x + 0.5 - X0) * fx, rx, im.width)) for (const [ty, v] of down) { const i = (ty * im.width + tx) * 4, a = im.data[i + 3] * u * v; sum[3] += a; for (let c = 0; c < 3; c++) sum[c] += im.data[i + c] * a; }
      if (sum[3] > 0) this.dot(x, y, sum[0] / sum[3], sum[1] / sum[3], sum[2] / sum[3], (sum[3] / (255 * 4 * rx * ry)) * alpha);
    } }
  }
  image(im, x0, y0, w, h, k, alpha, limit) {
    const cut = im.slices, map = (u, full, tex) => (!cut ? (u / full) * tex : u < cut ? u : u > full - cut ? tex - (full - u) : cut + ((u - cut) / (full - 2 * cut)) * (tex - 2 * cut));
    const X0 = Math.round(x0 * k), Y0 = Math.round(y0 * k), X1 = Math.round((x0 + w) * k), Y1 = Math.round((y0 + h) * k);
    for (let y = Math.max(Y0, limit.y); y < Math.min(Y1, limit.y + limit.h); y++) for (let x = Math.max(X0, limit.x); x < Math.min(X1, limit.x + limit.w); x++) {
      const sx = Math.min(im.width - 1, Math.max(0, Math.floor(map((x + 0.5 - X0) / k, w, im.width)))), sy = Math.min(im.height - 1, Math.max(0, Math.floor(map((y + 0.5 - Y0) / k, h, im.height)))), i = (sy * im.width + sx) * 4;
      this.dot(x, y, im.data[i], im.data[i + 1], im.data[i + 2], (im.data[i + 3] / 255) * alpha);
    }
  }
  write(path) { writeFileSync(path, PNG.sync.write({ width: this.w, height: this.h, data: this.data }, { colorType: 2 })); }
}
/** Draws a page with k real pixels for each pixel of the menu, its corner at (left, top) of the sheet. */
export function draw(sheet, items, [w, h], k, left = 0, top = 0) {
  for (const item of items) {
    const c = item.clip ?? { x: 0, y: 0, w, h }, limit = { x: Math.round(left + Math.max(0, c.x) * k), y: Math.round(top + Math.max(0, c.y) * k), w: Math.round(Math.min(w, c.w) * k), h: Math.round(Math.min(h, c.h) * k) };
    if (item.kind === "image") sheet[item.smooth ? "smooth" : "image"](picture(item.texture), item.x + left / k, item.y + top / k, item.w, item.h, k, item.alpha, limit);
    if (item.kind !== "label") continue;
    const own = item.color.map((v) => v * 255), s = item.scale * k; let letter = 0;
    item.lines.forEach((line, n) => {
      let x = left + (item.x + { left: 0, center: 0.5, right: 1 }[item.align] * (item.w - long(line) * item.scale)) * k; const y = top + (item.y + (n * LINE + 1) * item.scale) * k;
      for (const c of line) {
        const rgb = item.tints[letter++] ?? own;
        if (isGlyph(c)) { const code = c.charCodeAt(0) & 255, sheetPng = picture("font/glyph_E2"), one = { width: 16, height: 16, slices: 0, data: Buffer.alloc(1024) }; for (let r = 0; r < 16; r++) sheetPng.data.copy(one.data, r * 64, (((code >> 4) * 16 + r) * 256 + (code & 15) * 16) * 4, (((code >> 4) * 16 + r) * 256 + (code & 15) * 16 + 16) * 4); sheet.image(one, x / k, y / k - item.scale * 0.5, 9 * item.scale, 9 * item.scale, k, 1, limit); }
        else (FONT[c] ?? (c === " " ? [] : [31, 17, 17, 17, 17, 17, 31])).forEach((bits, r) => { for (let b = 0; b < 5; b++) if (bits & (16 >> b)) { const y0 = y + r * s, y1 = y0 + s; if (y0 >= limit.y - 1 && y1 <= limit.y + limit.h + 1) sheet.rect(x + b * s, y0, x + (b + 1) * s, y1, rgb); } });
        x += advance(c) * s;
      }
      letter++; // the space or the end of the line that was here
    });
  }
}
/** Something to stand behind a small panel: the edge of a wood at night, in blocks. */
export function scene(sheet, w, h, left, top) {
  const b = w / 64, noise = (x, y) => { const v = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return v - Math.floor(v); }, rows = Math.ceil(h / b), line = Math.round(rows * 0.56);
  for (let y = 0; y < rows; y++) for (let x = 0; x < 64; x++) {
    const far = line - 3 - Math.round(3 * noise(x >> 2, 1) + noise(x, 2)), near = line - 7 - Math.round(5 * noise(x >> 3, 5) + noise(x >> 1, 6)), n = noise(x, y), wood = (x >> 3) % 2 === 0;
    let c = [16 + y * 0.9, 21 + y * 1.1, 38 + y * 1.5]; if (y >= far) c = [20 + n * 3, 27 + n * 3, 34 + n * 3];
    if (wood && y >= near && y < line - 2) c = [16 + n * 5, 25 + n * 6, 21 + n * 5]; if (wood && x % 8 === 4 && y >= line - 2 && y < line) c = [27, 22, 18]; if (y >= line) { const path = Math.abs(x - 34 + (y - line) * 0.5) < 3 + (y - line) * 0.55; c = path ? [50 + n * 7, 44 + n * 6, 36 + n * 5] : [24 + n * 6, 34 + n * 8, 25 + n * 5]; }
    sheet.rect(left + x * b, top + y * b, left + Math.min(w, (x + 1) * b), top + Math.min(h, (y + 1) * b), c);
  }
}

// ---------------------------------------------------------------- the forms, from the real scripts

/** A form of the mock game as the menu gets it. */
export const received = (form, render) => ({ title: render(form.title), body: form.parts.filter((p) => p.type === "body").map((p) => render(p.label)).join("\n"), buttons: form.parts.filter((p) => p.type === "button").map((p) => ({ text: render(p.label), icon: p.icon })) });

/** A form with its colour codes taken out, for looking up a button by its words. */
export const plainly = (text) => text.replace(/§./g, "");
/** The button a player would tap: its place, or the first one with these words (or these as its first line). */
export function find(form, want) {
  if (typeof want === "number") return want;
  const at = form.buttons.findIndex(({ text }) => plainly(text).split("\n")[0] === want); if (at < 0) throw new Error(`no button "${want}" on ${plainly(form.title)}: ${form.buttons.map(({ text }) => plainly(text)).filter(Boolean).join(" | ")}`); return at;
}
/**
 * Opens the book, taps along `path` (places, or the words on the buttons) and answers with the form that is open at the end: nothing if the
 * book closed on the way.
 */
export async function follow({ W, p }, path, sneak = false) {
  const { render } = await import("../tests/helpers.mjs"), seen = []; let wrong;
  p.formResponder = (form) => {
    const want = path[seen.length]; seen.push(form);
    try { if (want !== undefined && form.kind === "action") return { selection: find(received(form, render), want) }; } catch (e) { wrong = e; }
    return { canceled: true, cancelationReason: "UserClosed" };
  };
  W.use(p, "jjk:handbook", { sneak }); await W.run(path.length * 4 + 8); p.isSneaking = false;
  if (wrong) throw wrong; return seen.length === path.length + 1 ? seen.at(-1) : undefined;
}
/** Every page of the book, each with one way to it. What changes the player (the choice, the grades for testing) is looked at and not tapped. */
export async function everyPage(who, sneak = false) {
  const { render, lang } = await import("../tests/helpers.mjs"), { PAGE } = who.W.handbook, { SKIN } = who.W.forms, pages = new Map(), todo = [[]];
  const rail = new Set(["tree", "moves", "journal", "guide", "settings", "back"].map((key) => lang[`jjk.book.${key}`])), changes = new Set([lang["jjk.choice.title"], lang["jjk.book.test"]]);
  while (todo.length) {
    const path = todo.shift(), form = await follow(who, path, sneak); if (!form) continue;
    const page = received(form, render), title = plainly(page.title), key = JSON.stringify([title, page.body, page.buttons.slice(sneak ? 0 : 7)]); if (pages.has(key)) continue;
    pages.set(key, { path, form, page, title, kind: Object.keys(PAGE).find((k) => page.title.startsWith(SKIN.book + PAGE[k])) }); if (form.kind !== "action" || changes.has(title)) continue;
    page.buttons.forEach(({ text, icon }, i) => { if ((plainly(text) || icon) && !(path.length && (sneak ? rail.has(plainly(text)) : i < 7))) todo.push([...path, i]); });
  }
  return [...pages.values()];
}

/** What the examples show of each technique: a move, a topic of the guide, somebody who has it too. @type {Record<string, [string, string, string]>} */
const OWN_PAGES = { limitless: ["red", "sneak", "gojo"], shrine: ["cleave", "sneak", "sukuna"], boogie_woogie: ["partner_swap", "zone", "todo"], projection: ["freeze_frame", "speed", "naoya"], ten_shadows: ["shadow_merge", "shadows", "megumi"] };

/** One example of every kind of page, as a player with some progress sees it. */
export async function examples(technique = process.env.TECHNIQUE ?? "limitless") {
  const { solo, render, lang } = await import("../tests/helpers.mjs"), { W, p, st } = await solo({ grade: 2 });
  st().xp = 610; st().journal = { "jjk:flyhead": 41, "jjk:lurker": 9, "jjk:mimic": 2, "jjk:slit_woman": 1, "jjk:latchkey": 0 }; st().kills = 53; st().blackFlashes = 6; st().bestChain = 2; st().chosen = true;
  if (technique !== "limitless") { await W.run(120); W.abilities.changeTechnique(p.$h, technique); await W.run(20); }
  const [move, topic, somebody] = OWN_PAGES[technique], theirs = technique === "shrine" ? "Curse users" : "Sorcerers";
  const open = async (...path) => received(await follow({ W, p }, path), render);
  const says = (skin, title, body, ...answers) => ({ title: W.forms.SKIN[skin] + lang[title], body: lang[body], buttons: answers.map((key) => ({ text: lang[key] })) });
  const pages = {
    tree: await open(), moves: await open("Moves"), move: await open("Moves", lang[`jjk.move.${move}.name`]), technique: await open(8), stats: await open(5),
    journal: await open("Journal"), spirits: await open("Journal", "Cursed spirits"), curse: await open("Journal", "Cursed spirits", lang["entity.jjk:lurker.name"]), unmet: await open("Journal", "Cursed spirits", lang["jjk.journal.unmet"]),
    tools: await open("Journal", "Cursed tools"), tool: await open("Journal", "Cursed tools", lang["item.jjk:tool_shears"]), people: await open("Journal", "Sorcerers"), users: await open("Journal", "Curse users"), person: await open("Journal", theirs, lang[`jjk.who.${somebody}.name`]),
    guide: await open("Guide"), topic: await open("Guide", lang[`jjk.guide.${topic}`]), settings: await open("Settings"), choice: await open("Settings", lang["jjk.settings.change"]),
  };
  st().chosen = false; pages.born = await open(); st().chosen = true;
  return {
    ...pages,
    talk: says("talk_masked", "jjk.slit_woman.masked", "jjk.slit_woman.ask.1", "jjk.slit_woman.yes.3", "jjk.slit_woman.no.2", "jjk.slit_woman.soso.1", "jjk.slit_woman.sweet.2"),
    talk_bare: says("talk_bare", "jjk.slit_woman.bare", "jjk.slit_woman.even.2", "jjk.slit_woman.yes.2", "jjk.slit_woman.no.1"),
  };
}

/** Which pages stand for the look in docs/preview. */
const SHOWN = ["tree", "moves", "move", "journal", "spirits", "curse", "tools", "people", "choice", "talk"];

async function main() {
  const ui = loadUi(), args = process.argv.slice(2); if (args[0] === "--game") return console.log(strangers(ui, args[1]));
  const forms = await examples(), wrong = complaints(ui);
  for (const [name, form] of Object.entries(forms)) for (const [screen, dim] of Object.entries(SCREENS)) for (const m of misfits(layout(ui, form, dim), dim, name.startsWith("talk") ? 24 : 28)) wrong.push(`${name}, ${screen}: ${m}`);
  for (const m of wrong) console.log(m);
  const paint = (names, dim, k, columns, path) => { const gap = names.length > 1 ? 8 : 0, w = dim[0] * k, h = dim[1] * k, rows = Math.ceil(names.length / columns), sheet = new Sheet(columns * (w + gap) - gap, rows * (h + gap) - gap); names.forEach((name, i) => { const x = (i % columns) * (w + gap), y = Math.floor(i / columns) * (h + gap); scene(sheet, w, h, x, y); draw(sheet, layout(ui, forms[name], dim), dim, k, x, y); }); sheet.write(path); console.log(path); };
  if (args[0] === "--sheet") return paint(args[3] ? args[3].split(",") : Object.keys(forms), (args[2] ?? "512x236").split("x").map(Number), Number(args[5] ?? 2), Number(args[4] ?? 2), args[1]);
  for (const name of SHOWN) paint([name], SCREENS.phone, 2, 1, join(ROOT, `docs/preview/gui_${name}.png`));
}
if (process.argv[1] === fileURLToPath(import.meta.url)) await main();

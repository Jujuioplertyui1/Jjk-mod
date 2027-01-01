// Small Molang evaluator for previews and tests: numbers, math, queries, variables, logic, ?:, ??, arrays by name.
const D = Math.PI / 180;
const MATH = {
  sin: (a) => Math.sin(a * D), cos: (a) => Math.cos(a * D), abs: Math.abs, floor: Math.floor, ceil: Math.ceil, round: Math.round,
  sqrt: (a) => Math.sqrt(Math.max(0, a)), pow: Math.pow, exp: Math.exp, ln: Math.log, min: Math.min, max: Math.max, trunc: Math.trunc, sign: Math.sign,
  mod: (a, b) => a % b, clamp: (v, a, b) => Math.min(b, Math.max(a, v)), lerp: (a, b, t) => a + (b - a) * t,
  lerprotate: (a, b, t) => { let d = ((b - a + 180) % 360 + 360) % 360 - 180; return a + d * t; },
  hermite_blend: (t) => 3 * t * t - 2 * t * t * t, atan2: (y, x) => Math.atan2(y, x) / D, atan: (a) => Math.atan(a) / D, asin: (a) => Math.asin(a) / D, acos: (a) => Math.acos(a) / D,
  random: (a, b) => a + (b - a) * RAND.next(), random_integer: (a, b) => Math.floor(a + (b + 1 - a) * RAND.next()), die_roll: (n, a, b) => { let s = 0; for (let i = 0; i < n; i++) s += a + (b - a) * RAND.next(); return s; },
};
export const RAND = { s: 1, seed(n) { this.s = (n >>> 0) || 1; }, next() { let t = (this.s += 0x6d2b79f5); t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; } };
const cache = new Map();
const TOK = /\s*(?:(\d+\.?\d*(?:e[+-]?\d+)?|\.\d+)f?|('[^']*')|([a-zA-Z_][\w.]*)|(\?\?|&&|\|\||==|!=|<=|>=|->|[-+*/()!<>?:,;=[\]{}]))/y;
function lex(s) { const out = []; TOK.lastIndex = 0; let m; while (TOK.lastIndex < s.length) { const at = TOK.lastIndex; m = TOK.exec(s); if (!m) { if (/^\s*$/.test(s.slice(at))) break; throw new Error(`Molang: cannot read "${s.slice(at)}" in "${s}"`); } out.push(m[1] !== undefined ? { n: +m[1] } : m[2] !== undefined ? { s: m[2].slice(1, -1) } : m[3] !== undefined ? { id: m[3].toLowerCase() } : { op: m[4] }); } return out; }
export function compile(src) {
  if (typeof src === "number") return () => src;
  if (typeof src === "boolean") return () => (src ? 1 : 0);
  let f = cache.get(src); if (f) return f;
  const t = lex(src); let i = 0;
  const op = (o) => t[i]?.op === o && (i++, true);
  const need = (o) => { if (!op(o)) throw new Error(`Molang: expected "${o}" in "${src}"`); };
  const statements = () => { const list = []; while (i < t.length && t[i].op !== "}") { let ret = false; if (t[i].id === "return") { i++; ret = true; } const e = assign(); list.push([ret, e]); if (!op(";")) break; } return list; };
  const assign = () => { if (t[i]?.id && /^(v|variable|t|temp)\./.test(t[i].id) && t[i + 1]?.op === "=") { const k = t[i].id.replace(/^variable\./, "v.").replace(/^temp\./, "t."); i += 2; const e = tern(); return (c) => { c.v[k] = e(c); return 0; }; } return tern(); };
  const tern = () => { const a = or(); if (op("?")) { const b = tern(); if (op(":")) { const d = tern(); return (c) => (a(c) ? b(c) : d(c)); } return (c) => (a(c) ? b(c) : 0); } return a; };
  const bin = (next, table) => () => { let a = next(); for (;;) { const o = t[i]?.op; if (o && table[o]) { i++; const b = next(), g = table[o], l = a; a = (c) => g(l, b, c); } else return a; } };
  const prim = () => {
    const k = t[i++]; if (!k) throw new Error(`Molang: ends early: "${src}"`);
    if (k.n !== undefined) return () => k.n;
    if (k.s !== undefined) return () => k.s;
    if (k.op === "(") { const e = tern(); need(")"); return e; }
    if (k.op === "-") { const e = prim(); return (c) => -e(c); }
    if (k.op === "+") return prim();
    if (k.op === "!") { const e = prim(); return (c) => (e(c) ? 0 : 1); }
    if (k.id) {
      let args = null;
      if (op("(")) { args = []; if (!op(")")) { do args.push(tern()); while (op(",")); need(")"); } }
      if (k.id === "true") return () => 1; if (k.id === "false") return () => 0; if (k.id === "math.pi") return () => Math.PI;
      if (k.id.startsWith("math.")) { const g = MATH[k.id.slice(5)]; if (!g) throw new Error(`Molang: no ${k.id}`); return (c) => g(...(args ?? []).map((a) => a(c))); }
      if (/^(v|variable|t|temp)\./.test(k.id)) { const n = k.id.replace(/^variable\./, "v.").replace(/^temp\./, "t."); const e = (c) => c.v[n] ?? 0; e.has = (c) => c.v[n] !== undefined; return e; }
      if (/^(q|query|c|context)\./.test(k.id)) { const n = k.id.replace(/^(query|q|context|c)\./, ""); return (c) => { const g = c.q[n]; return typeof g === "function" ? g(...(args ?? []).map((a) => a(c))) : g ?? 0; }; }
      if (op("[")) { const e = tern(); need("]"); return (c) => c.arrays[k.id][Math.floor(e(c)) % c.arrays[k.id].length]; }
      return () => k.id;
    }
    throw new Error(`Molang: unexpected "${k.op}" in "${src}"`);
  };
  const mul = bin(prim, { "*": (a, b, c) => a(c) * b(c), "/": (a, b, c) => { const d = b(c); return d === 0 ? 0 : a(c) / d; } });
  const add = bin(mul, { "+": (a, b, c) => a(c) + b(c), "-": (a, b, c) => a(c) - b(c) });
  const cmp = bin(add, { "<": (a, b, c) => +(a(c) < b(c)), ">": (a, b, c) => +(a(c) > b(c)), "<=": (a, b, c) => +(a(c) <= b(c)), ">=": (a, b, c) => +(a(c) >= b(c)) });
  const eq = bin(cmp, { "==": (a, b, c) => +(a(c) === b(c)), "!=": (a, b, c) => +(a(c) !== b(c)) });
  const and = bin(eq, { "&&": (a, b, c) => +(!!a(c) && !!b(c)) });
  const orr = bin(and, { "||": (a, b, c) => +(!!a(c) || !!b(c)) });
  const or = bin(orr, { "??": (a, b, c) => (a.has && !a.has(c) ? b(c) : a(c)) });
  const list = statements();
  if (i < t.length) throw new Error(`Molang: left over after ${i} tokens in "${src}"`);
  f = list.length === 1 && !list[0][0] ? list[0][1] : (c) => { for (const [ret, e] of list) { const r = e(c); if (ret) return r; } return 0; };
  cache.set(src, f); return f;
}
export const evalv = (v, c) => compile(v)(c);

/** Value of an animation channel at a time. */
export function channel(ch, time, c, dflt) {
  if (ch === undefined) return dflt;
  const vec = (v) => (Array.isArray(v) ? v.map((x) => evalv(x, c)) : [evalv(v, c), evalv(v, c), evalv(v, c)]);
  if (typeof ch !== "object" || Array.isArray(ch)) return vec(ch);
  const ks = Object.keys(ch).map(Number).sort((a, b) => a - b), raw = new Map(Object.keys(ch).map((k) => [Number(k), ch[k]]));
  const post = (k) => { const v = raw.get(k); return vec(v.post ?? v); }, pre = (k) => { const v = raw.get(k); return vec(v.pre ?? v.post ?? v); };
  if (time <= ks[0]) return pre(ks[0]);
  if (time >= ks.at(-1)) return post(ks.at(-1));
  let i = 0; while (ks[i + 1] <= time) i++;
  const a = ks[i], b = ks[i + 1], t = (time - a) / (b - a), va = post(a), vb = pre(b);
  if (raw.get(a).lerp_mode === "catmullrom" || raw.get(b).lerp_mode === "catmullrom") {
    const p0 = i > 0 ? post(ks[i - 1]) : va, p3 = i + 2 < ks.length ? pre(ks[i + 2]) : vb;
    return va.map((_, j) => 0.5 * (2 * va[j] + (vb[j] - p0[j]) * t + (2 * p0[j] - 5 * va[j] + 4 * vb[j] - p3[j]) * t * t + (3 * va[j] - p0[j] - 3 * vb[j] + p3[j]) * t * t * t));
  }
  return va.map((x, j) => x + (vb[j] - x) * t);
}

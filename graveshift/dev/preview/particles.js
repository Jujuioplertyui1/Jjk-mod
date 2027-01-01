// Plays a Bedrock particle file on paper: enough of the format for the effects in this pack.
import { evalv, channel, RAND } from "./molang.js";
const norm = (v) => { const l = Math.hypot(...v) || 1; return v.map((x) => x / l); };
export function simulate(file, p) {
  const eff = file.particle_effect, comp = eff.components, time = p.time ?? 0.3, dt = 1 / 60, at = p.pos ?? [0, 0, 0], out = [], curves = eff.curves ?? {};
  const base = { ...(p.vars ?? {}) }, em = { age: 0, life: 1, r: [1, 2, 3, 4].map(() => RAND.next()) };
  const ctx = (part) => { const v = { ...base }; v["v.emitter_age"] = em.age; v["v.emitter_lifetime"] = em.life; em.r.forEach((x, i) => (v[`v.emitter_random_${i + 1}`] = x)); if (part) { v["v.particle_age"] = part.age; v["v.particle_lifetime"] = part.life; part.r.forEach((x, i) => (v[`v.particle_random_${i + 1}`] = x)); Object.assign(v, part.v); } const c = { v, arrays: {}, q: {} }; for (const [n, cu] of Object.entries(curves)) v[n.replace(/^variable\./, "v.")] = curve(cu, c); return c; };
  const curve = (cu, c) => { const x = evalv(cu.input, c), rg = evalv(cu.horizontal_range ?? 1, c), t = Math.min(1, Math.max(0, x / rg)); if (cu.type === "linear" || cu.type === "catmull_rom") { const n = cu.nodes.map((q) => evalv(q, c)); if (cu.type === "catmull_rom") { const s = t * (n.length - 3), i = Math.min(n.length - 4, Math.floor(s)), f = s - i, [a, b, d, e] = n.slice(i, i + 4); return 0.5 * (2 * b + (d - a) * f + (2 * a - 5 * b + 4 * d - e) * f * f + (3 * b - a - 3 * d + e) * f ** 3); } const s = t * (n.length - 1), i = Math.min(n.length - 2, Math.floor(s)); return n[i] + (n[i + 1] - n[i]) * (s - i); } if (cu.type === "bezier") { const n = cu.nodes.map((q) => evalv(q, c)), u = 1 - t; return u ** 3 * n[0] + 3 * u * u * t * n[1] + 3 * u * t * t * n[2] + t ** 3 * n[3]; } return 0; };
  const once = comp["minecraft:emitter_lifetime_once"], loop = comp["minecraft:emitter_lifetime_looping"], exp = comp["minecraft:emitter_lifetime_expression"];
  { const c = ctx(); for (const s of [comp["minecraft:emitter_initialization"]?.creation_expression]) if (s) { evalv(s, c); for (const k in c.v) if (!(k in base)) base[k] = c.v[k]; } }
  em.life = once ? evalv(once.active_time ?? 10, ctx()) : loop ? evalv(loop.active_time ?? 10, ctx()) : 1e9;
  const parts = []; let acc = 0;
  const spawn = () => {
    const q = { age: 0, r: [1, 2, 3, 4].map(() => RAND.next()), v: {} }; q.life = 1; const c = ctx(q);
    q.life = evalv(comp["minecraft:particle_lifetime_expression"]?.max_lifetime ?? 1, c); let pos = [0, 0, 0], dir = [0, 0, 0];
    const key = Object.keys(comp).find((k) => k.startsWith("minecraft:emitter_shape")), s = comp[key] ?? {}, off = (s.offset ?? [0, 0, 0]).map((x) => evalv(x, c)), surf = s.surface_only ? 1 : 0;
    if (key === "minecraft:emitter_shape_sphere") { const d = norm([RAND.next() - 0.5, RAND.next() - 0.5, RAND.next() - 0.5]), rr = evalv(s.radius ?? 1, c) * (surf ? 1 : Math.cbrt(RAND.next())); pos = d.map((x) => x * rr); dir = d; }
    else if (key === "minecraft:emitter_shape_box") { const h = s.half_dimensions.map((x) => evalv(x, c)); pos = h.map((x) => x * (RAND.next() * 2 - 1)); dir = norm(pos); }
    else if (key === "minecraft:emitter_shape_disc") { const rr = evalv(s.radius ?? 1, c) * (surf ? 1 : Math.sqrt(RAND.next())), a = RAND.next() * Math.PI * 2; let n = s.plane_normal ?? [0, 1, 0]; if (n === "x") n = [1, 0, 0]; if (n === "y") n = [0, 1, 0]; if (n === "z") n = [0, 0, 1]; n = norm(n.map((x) => evalv(x, c))); const u = norm(Math.abs(n[1]) > 0.9 ? [1, 0, 0] : [n[2], 0, -n[0]]), w = [n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0]]; pos = [0, 1, 2].map((i) => (u[i] * Math.cos(a) + w[i] * Math.sin(a)) * rr); dir = norm(pos); }
    if (Array.isArray(s.direction)) dir = norm(s.direction.map((x) => evalv(x, c))); else if (s.direction === "inwards") dir = dir.map((x) => -x);
    const sp = comp["minecraft:particle_initial_speed"] ?? 0, vel = Array.isArray(sp) ? sp.map((x) => evalv(x, c)) : dir.map((x) => x * evalv(sp, c));
    q.pos = pos.map((x, i) => x + off[i] + at[i]); q.vel = vel; const sn = comp["minecraft:particle_initial_spin"] ?? {}; q.rot = evalv(sn.rotation ?? 0, c); q.rr = evalv(sn.rotation_rate ?? 0, c); q.dir0 = dir; q.o = q.pos.slice(); parts.push(q);
  };
  const inst = comp["minecraft:emitter_rate_instant"], steady = comp["minecraft:emitter_rate_steady"]; let did = false;
  const steps = Math.max(1, Math.round(time / dt));
  for (let i = 0; i < steps; i++) {
    em.age = i * dt; const on = em.age <= em.life;
    if (inst && !did) { const n = evalv(inst.num_particles ?? 10, ctx()); for (let k = 0; k < n; k++) spawn(); did = true; }
    if (steady && on) { acc += evalv(steady.spawn_rate, ctx()) * dt; while (acc >= 1) { if (parts.filter((q) => q.age < q.life).length < evalv(steady.max_particles ?? 50, ctx())) spawn(); acc--; } }
    const dyn = comp["minecraft:particle_motion_dynamic"], par = comp["minecraft:particle_motion_parametric"];
    for (const q of parts) { q.age += dt; if (q.age > q.life) continue; const c = ctx(q); if (dyn) { const a = (dyn.linear_acceleration ?? [0, 0, 0]).map((x) => evalv(x, c)), k = evalv(dyn.linear_drag_coefficient ?? 0, c); q.vel = q.vel.map((v, j) => v + (a[j] - k * v) * dt); q.rr += (evalv(dyn.rotation_acceleration ?? 0, c) - evalv(dyn.rotation_drag_coefficient ?? 0, c) * q.rr) * dt; } if (par?.relative_position) q.pos = par.relative_position.map((x, j) => evalv(x, c) + q.o[j]); else q.pos = q.pos.map((x, j) => x + q.vel[j] * dt); q.rot = par?.rotation !== undefined ? evalv(par.rotation, c) : q.rot + q.rr * dt; }
  }
  const bb = comp["minecraft:particle_appearance_billboard"], tint = comp["minecraft:particle_appearance_tinting"]?.color;
  for (const q of parts) {
    if (q.age > q.life) continue; const c = ctx(q), uv = bb.uv, W = uv.texture_width ?? 1, H = uv.texture_height ?? 1; let u;
    if (uv.flipbook) { const f = uv.flipbook, n = evalv(f.max_frame, c), fr = Math.min(n - 1, f.stretch_to_lifetime ? Math.floor((q.age / q.life) * n) : f.loop ? Math.floor(q.age * f.frames_per_second) % n : Math.floor(q.age * f.frames_per_second)); const b = f.base_UV.map((x) => evalv(x, c)), st = f.step_UV.map((x) => evalv(x, c)); u = [b[0] + st[0] * fr, b[1] + st[1] * fr, ...f.size_UV.map((x) => evalv(x, c))]; }
    else u = [...uv.uv.map((x) => evalv(x, c)), ...uv.uv_size.map((x) => evalv(x, c))];
    let color = [1, 1, 1, 1];
    if (Array.isArray(tint)) color = tint.map((x) => evalv(x, c)); else if (tint?.gradient) { const t = evalv(tint.interpolant, c), g = tint.gradient; const h = (s) => { s = s.replace("#", ""); const n = s.match(/../g).map((z) => parseInt(z, 16) / 255); return n.length === 4 ? [n[1], n[2], n[3], n[0]] : [...n, 1]; }; const ks = Array.isArray(g) ? g.map((_, i) => i / (g.length - 1)) : Object.keys(g).map(Number).sort((a, b) => a - b); const val = (k) => h(Array.isArray(g) ? g[Math.round(k * (g.length - 1))] : g[Object.keys(g).find((z) => +z === k)]); if (t <= ks[0]) color = val(ks[0]); else if (t >= ks.at(-1)) color = val(ks.at(-1)); else { let i = 0; while (ks[i + 1] <= t) i++; const a = val(ks[i]), b = val(ks[i + 1]), f = (t - ks[i]) / (ks[i + 1] - ks[i]); color = a.map((x, j) => x + (b[j] - x) * f); } }
    const dirc = bb.direction?.mode === "custom" ? bb.direction.custom_direction.map((x) => evalv(x, c)) : q.vel;
    out.push({ pos: q.pos, size: bb.size.map((x) => Math.max(0, evalv(x, c))), rot: q.rot, uv: [u[0] / W, u[1] / H, u[2] / W, u[3] / H], color: color.map((x) => Math.min(1, Math.max(0, x))), facing: bb.facing_camera_mode, dir: dirc, lit: !!comp["minecraft:particle_appearance_lighting"] });
  }
  return out;
}

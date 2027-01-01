/** Small vector helpers. Yaw as the game counts it: 0 looks to +z, 90 to -x. */
export const vec = (x, y, z) => ({ x, y, z });
export const add = (a, b) => ({ x: a.x + b.x, y: a.y + b.y, z: a.z + b.z });
export const sub = (a, b) => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z });
export const mul = (a, s) => ({ x: a.x * s, y: a.y * s, z: a.z * s });
export const len = (a) => Math.hypot(a.x, a.y, a.z);
export const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
export const dist2 = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
export const dot = (a, b) => a.x * b.x + a.y * b.y + a.z * b.z;
export const mix = (a, b, t) => ({ x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t, z: a.z + (b.z - a.z) * t });
export const up = (a, h) => ({ x: a.x, y: a.y + h, z: a.z });
export function norm(a) { const l = len(a); return l > 1e-6 ? mul(a, 1 / l) : { x: 0, y: 0, z: 1 }; }
/** The same direction, lying on the ground. */
export function flat(a) { const l = Math.hypot(a.x, a.z); return l > 1e-6 ? { x: a.x / l, y: 0, z: a.z / l } : { x: 0, y: 0, z: 1 }; }
export const yawOf = (d) => (Math.atan2(-d.x, d.z) * 180) / Math.PI;
export function dirOf(yaw, pitch = 0) { const y = (yaw * Math.PI) / 180, p = (pitch * Math.PI) / 180; return { x: -Math.sin(y) * Math.cos(p), y: -Math.sin(p), z: Math.cos(y) * Math.cos(p) }; }
/** A point seen from somebody who stands at `o` and looks along `yaw`: right, up, forward. */
export function place(o, yaw, right, high, ahead) { const f = dirOf(yaw); return { x: o.x - f.z * right + f.x * ahead, y: o.y + high, z: o.z + f.x * right + f.z * ahead }; }
/** Turns a flat direction by some degrees (clockwise from above). */
export const turn = (d, deg) => dirOf(yawOf(d) + deg);
export const wrap = (a) => ((((a + 180) % 360) + 360) % 360) - 180;
export const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
export const rand = (a, b) => a + Math.random() * (b - a);
export const pick = (list) => list[Math.floor(Math.random() * list.length)];
/** Shortest distance from point p to the line a..b. */
export function toLine(p, a, b) { const d = sub(b, a), l = dot(d, d); const t = l ? clamp(dot(sub(p, a), d) / l, 0, 1) : 0; return dist(p, add(a, mul(d, t))); }

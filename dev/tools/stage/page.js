// Runs in the browser: draws what record.mjs wrote down. Wintersky plays the particle files, the models are put together here.
import * as THREE from "three";
import Wintersky from "wintersky";
import Molang from "molangjs";
const { PACK } = window,
  RATE = 40; // two steps a tick
const [wide, high] = PACK.size;
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(wide, high);
document.body.appendChild(renderer.domElement);
const world = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(70, wide / high, 0.05, 400);
const sky = new THREE.Color("#7FA9FF");
world.background = sky.clone();
const load = (url) =>
  new Promise((ok, no) => {
    const im = new Image();
    im.onload = () => {
      const t = new THREE.Texture(im);
      t.magFilter = t.minFilter = THREE.NearestFilter;
      t.needsUpdate = true;
      ok(t);
    };
    im.onerror = no;
    im.src = url;
  });
// the ground
{
  const c = document.createElement("canvas");
  c.width = c.height = 64;
  const g = c.getContext("2d");
  for (let y = 0; y < 64; y++)
    for (let x = 0; x < 64; x++) {
      const k = Math.random() * 26;
      g.fillStyle = `rgb(${84 + k},${126 + k},${52 + k * 0.6})`;
      g.fillRect(x, y, 1, 1);
    }
  const t = new THREE.CanvasTexture(c);
  t.magFilter = THREE.NearestFilter;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(75, 75);
  const m = new THREE.Mesh(new THREE.PlaneGeometry(300, 300), new THREE.MeshBasicMaterial({ map: t }));
  m.rotation.x = -Math.PI / 2;
  m.position.y = 64;
  world.add(m);
}
const box = (w, h, d, colour, x, y, z) => {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshLambertMaterial({ color: colour }));
  m.position.set(x, y, z);
  return m;
};
world.add(new THREE.AmbientLight(0xffffff, 0.75));
const sun = new THREE.DirectionalLight(0xffffff, 0.5);
sun.position.set(3, 8, -4);
world.add(sun);
function body(type) {
  const g = new THREE.Group();
  const add = (...a) => g.add(box(...a));
  if (type === "player") {
    add(0.5, 0.5, 0.5, "#F2D3BC", 0, 1.65, 0);
    add(0.54, 0.28, 0.54, "#EDF1F4", 0, 1.86, 0);
    add(0.5, 0.72, 0.25, "#1D2230", 0, 1.06, 0);
    add(0.24, 0.72, 0.24, "#1D2230", -0.37, 1.06, 0);
    add(0.24, 0.72, 0.24, "#1D2230", 0.37, 1.06, 0);
    add(0.24, 0.72, 0.24, "#161A26", -0.125, 0.36, 0);
    add(0.24, 0.72, 0.24, "#161A26", 0.125, 0.36, 0);
  } else if (/golem/.test(type)) {
    add(1.1, 0.9, 0.7, "#C9C2B8", 0, 1.75, 0);
    add(0.5, 0.6, 0.5, "#D8CFC2", 0, 2.45, 0.2);
    add(0.3, 1.7, 0.4, "#BDB5AA", -0.75, 1.3, 0);
    add(0.3, 1.7, 0.4, "#BDB5AA", 0.75, 1.3, 0);
    add(0.35, 1.2, 0.35, "#ADA59A", -0.3, 0.6, 0);
    add(0.35, 1.2, 0.35, "#ADA59A", 0.3, 0.6, 0);
  } else {
    add(0.5, 0.5, 0.5, "#5E8C52", 0, 1.65, 0);
    add(0.5, 0.72, 0.25, "#3A8F94", 0, 1.06, 0);
    add(0.5, 0.72, 0.24, "#3F3B8C", 0, 0.36, 0);
    add(0.2, 0.2, 0.7, "#5E8C52", -0.35, 1.3, 0.3);
    add(0.2, 0.2, 0.7, "#5E8C52", 0.35, 1.3, 0.3);
  }
  return g;
}
// models of ours
const num = (v, m) => (typeof v === "number" ? v : typeof v === "string" ? m.parse(v) : 0);
function model(type) {
  const pack = PACK.models[type];
  if (!pack?.geo) return null;
  const all = pack.geo["minecraft:geometry"].slice(0, pack.parts.length).map((g, i) => part({ ...pack, geo: { "minecraft:geometry": [g] }, ...pack.parts[i] }));
  const whole = new THREE.Group();
  all.forEach((m) => whole.add(m));
  whole.userData.update = (t) => all.forEach((m) => m.userData.update(t));
  return whole;
}
function part(pack) {
  const geo = pack.geo["minecraft:geometry"][0],
    root = new THREE.Group(),
    inner = new THREE.Group();
  root.add(inner);
  inner.scale.setScalar(1 / 16);
  inner.rotation.y = Math.PI;
  const tw = geo.description.texture_width,
    th = geo.description.texture_height,
    bones = {},
    tex = PACK.tex[pack.texture].clone();
  tex.needsUpdate = true;
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  const mat = new THREE.MeshBasicMaterial({ map: tex, transparent: true, alphaTest: 0.02, side: THREE.DoubleSide, depthWrite: true });
  for (const b of geo.bones) {
    const g = new THREE.Group();
    g.rotation.order = "ZYX";
    const o = b.pivot ?? [0, 0, 0];
    g.userData = { pivot: [-o[0], o[1], o[2]], rot: (b.rotation ?? [0, 0, 0]).map((r, i) => ((i < 2 ? -r : r) * Math.PI) / 180) };
    bones[b.name] = g;
    const par = b.parent ? bones[b.parent] : null,
      po = par?.userData.pivot ?? [0, 0, 0];
    g.userData.base = g.userData.pivot.map((v, i) => v - po[i]);
    (par ?? inner).add(g);
    for (const c of b.cubes ?? []) {
      const [w, h, d] = c.size,
        inf = c.inflate ?? 0;
      const G = new THREE.BoxGeometry(Math.max(w + 2 * inf, 0.01), Math.max(h + 2 * inf, 0.01), Math.max(d + 2 * inf, 0.01));
      const uv = G.attributes.uv;
      const faces = ["east", "west", "up", "down", "south", "north"];
      const flat = c.uv && !Array.isArray(c.uv);
      const boxUv = () => {
        const [u, v] = c.uv;
        return {
          east: [u, v + d, d, h],
          west: [u + d + w, v + d, d, h],
          up: [u + d + w, v + d, -w, -d],
          down: [u + d + 2 * w, v, -w, d],
          south: [u + 2 * d + w, v + d, w, h],
          north: [u + d, v + d, w, h],
        };
      };
      const map = flat ? Object.fromEntries(Object.entries(c.uv).map(([f, q]) => [f, [q.uv[0], q.uv[1], q.uv_size?.[0] ?? w, q.uv_size?.[1] ?? h]])) : boxUv();
      faces.forEach((f, i) => {
        const q = map[f === "east" ? "west" : f === "west" ? "east" : f];
        const k = i * 4;
        if (!q) {
          for (let j = 0; j < 4; j++) uv.setXY(k + j, 0, 1);
          G.attributes.position.array.fill(0, k * 3, k * 3 + 12);
          return;
        }
        const [u, v, uw, vh] = q;
        const U = (x) => x / tw,
          V = (y) => 1 - y / th;
        uv.setXY(k, U(u), V(v));
        uv.setXY(k + 1, U(u + uw), V(v));
        uv.setXY(k + 2, U(u), V(v + vh));
        uv.setXY(k + 3, U(u + uw), V(v + vh));
      });
      const m = new THREE.Mesh(G, mat),
        cx = -(c.origin[0] + w / 2),
        cy = c.origin[1] + h / 2,
        cz = c.origin[2] + d / 2,
        pv = c.pivot ? [-c.pivot[0], c.pivot[1], c.pivot[2]] : [cx, cy, cz];
      const h2 = new THREE.Group();
      h2.rotation.order = "ZYX";
      h2.position.set(pv[0] - g.userData.pivot[0], pv[1] - g.userData.pivot[1], pv[2] - g.userData.pivot[2]);
      if (c.rotation) h2.rotation.set((-c.rotation[0] * Math.PI) / 180, (-c.rotation[1] * Math.PI) / 180, (c.rotation[2] * Math.PI) / 180);
      m.position.set(cx - pv[0], cy - pv[1], cz - pv[2]);
      h2.add(m);
      g.add(h2);
    }
  }
  const molang = new Molang();
  let life = 0;
  molang.variables;
  const params = () => ({ "query.life_time": life, "query.anim_time": life });
  const parse = (v) => (typeof v === "string" ? molang.parse(v, params()) : v);
  const at = (ch, t) => {
    if (ch === undefined) return null;
    if (typeof ch !== "object" || Array.isArray(ch)) return (Array.isArray(ch) ? ch : [ch, ch, ch]).map(parse);
    const keys = Object.keys(ch)
        .map(Number)
        .sort((a, b) => a - b),
      val = (k) => {
        let v = ch[Object.keys(ch).find((q) => Number(q) === k)];
        if (v && typeof v === "object" && !Array.isArray(v)) v = v.post ?? v.pre;
        return (Array.isArray(v) ? v : [v, v, v]).map(parse);
      };
    if (t <= keys[0]) return val(keys[0]);
    for (let i = 1; i < keys.length; i++)
      if (t < keys[i]) {
        const f = (t - keys[i - 1]) / (keys[i] - keys[i - 1]),
          a = val(keys[i - 1]),
          b = val(keys[i]);
        return a.map((v, j) => v + (b[j] - v) * f);
      }
    return val(keys[keys.length - 1]);
  };
  root.userData.update = (t) => {
    life = t;
    const sum = {};
    for (const an of pack.anims) {
      const len = an.animation_length;
      let u = t;
      if (len) u = an.loop === true ? t % len : Math.min(t, len);
      for (const [name, ch] of Object.entries(an.bones ?? {})) {
        const s = (sum[name] ??= { r: [0, 0, 0], p: [0, 0, 0], s: [1, 1, 1] });
        const r = at(ch.rotation, u),
          q = at(ch.position, u),
          k = at(ch.scale, u);
        if (r) s.r = s.r.map((v, i) => v + r[i]);
        if (q) s.p = s.p.map((v, i) => v + q[i]);
        if (k) s.s = s.s.map((v, i) => v * k[i]);
      }
    }
    for (const [name, g] of Object.entries(bones)) {
      const s = sum[name] ?? { r: [0, 0, 0], p: [0, 0, 0], s: [1, 1, 1] },
        R = g.userData.rot,
        D = Math.PI / 180;
      g.rotation.set(R[0] - s.r[0] * D, R[1] - s.r[1] * D, R[2] + s.r[2] * D);
      g.position.set(g.userData.base[0] - s.p[0], g.userData.base[1] + s.p[1], g.userData.base[2] + s.p[2]);
      g.scale.set(...s.s.map((v) => Math.max(v, 1e-4)));
    }
    if (pack.uv) {
      const o = pack.uv.offset.map(parse);
      tex.offset.set(o[0], -o[1]);
    }
  };
  root.userData.update(0);
  return root;
}

window.play = async (rec, views) => {
  for (const [k, url] of Object.entries(PACK.textures)) PACK.tex = { ...(PACK.tex ?? {}), [k]: await load(url) };
  const scene = new Wintersky.Scene({
    fetchTexture: (c) => PACK.textures[c.particle_texture_path],
    tick_rate: RATE,
    loop_mode: "once",
    parent_mode: "world",
    ground_collision: false,
  });
  world.add(scene.space);
  const things = new Map(),
    live = [],
    made = {},
    shots = [];
  let fog = null;
  /** Where somebody starts: `watch` and `along` stay there while they run. */
  let home = null;
  const start = (id, loc, vars, follow) => {
    const file = PACK.particles[id];
    if (!file) return console.log("no particle " + id);
    const e = new Wintersky.Emitter(scene, JSON.parse(JSON.stringify(file)), {
      loop_mode: follow ? "auto" : "once",
      parent_mode: follow ? "locator" : "world",
    });
    e.pre_effect_expression = Object.entries(vars ?? {})
      .map(([k, v]) => {
        k = k.replace(/^variable\./, "");
        return typeof v === "object" ? "" : `variable.${k} = ${v};`;
      })
      .join("");
    if (follow?.script) e.pre_effect_expression += follow.script;
    e.global_space.position.set(0, 0, 0);
    if (follow) {
      follow.group.add(e.local_space);
      e.local_space.position.set(...follow.off);
    } else {
      e.local_space.position.set(loc.x, loc.y, loc.z);
      scene.space.add(e.local_space);
    }
    e.start();
    live.push(e);
    return e;
  };
  await Promise.all(Object.values(PACK.textures).slice(0, 0));
  const total = Math.max(...views.map((v) => v.t));
  const byTick = (list, t) => list.filter((x) => x.t === t);
  for (let step = 0; step <= total * RATE + 0.5; step++) {
    const tick = Math.floor(step / 2),
      half = (step % 2) / 2,
      a = rec.frames[Math.min(tick, rec.frames.length - 1)],
      b = rec.frames[Math.min(tick + 1, rec.frames.length - 1)];
    const seen = new Set();
    for (const e of a.list) {
      seen.add(e.id);
      const n = b.list.find((x) => x.id === e.id) ?? e;
      let th = things.get(e.id);
      if (!th) {
        const pk = PACK.models[e.type];
        const g = new THREE.Group();
        const m = pk ? model(e.type) : body(e.type === "minecraft:player" || e.id === rec.player ? "player" : e.type);
        if (m) g.add(m);
        world.add(g);
        th = { g, m, born: step, em: [] };
        things.set(e.id, th);
        g.position.set(e.x, e.y, e.z);
        for (const fx of pk?.effects ?? []) th.em.push(start(fx.id, null, null, { group: g, off: fx.at, script: fx.script }));
      }
      th.g.position.set(e.x + (n.x - e.x) * half, e.y + (n.y - e.y) * half, e.z + (n.z - e.z) * half);
      th.g.rotation.y = (-(e.yaw ?? 0) * Math.PI) / 180;
      th.at = e;
      th.m?.userData.update?.((step - th.born) / RATE);
    }
    for (const [id, th] of things)
      if (!seen.has(id)) {
        world.remove(th.g);
        for (const e of th.em) {
          e?.stop(true);
          live.splice(live.indexOf(e), 1);
        }
        things.delete(id);
      }
    if (step % 2 === 0) {
      for (const x of byTick(rec.parts, tick)) start(x.id, x.loc, x.vars);
      for (const c of byTick(rec.cmds, tick)) {
        const [, , verb, x, y] = c.c.split(" ");
        fog = verb === "push" ? PACK.fogs[x] : null;
      }
    }
    for (const e of live) e?.tick();
    if (!home) {
      const me = things.get(rec.player);
      const yaw = ((me.at.yaw ?? 0) * Math.PI) / 180;
      const f = { x: -Math.sin(yaw), z: Math.cos(yaw) };
      home = { p: me.g.position.clone(), f, s: { x: -f.z, z: f.x } };
    }
    for (const v of views)
      if (Math.round(v.t * RATE) === step) {
        const me = things.get(rec.player),
          p = me.g.position,
          yaw = ((me.at.yaw ?? 0) * Math.PI) / 180,
          f = { x: -Math.sin(yaw), z: Math.cos(yaw) },
          s = { x: -f.z, z: f.x }; // s = to the right hand
        me.g.visible = v.cam !== "first";
        const fixed = (ahead, right, h, la, lr, lh) => {
          const { p, f, s } = home;
          camera.position.set(p.x + f.x * ahead + s.x * right, p.y + h, p.z + f.z * ahead + s.z * right);
          camera.lookAt(p.x + f.x * la + s.x * lr, p.y + lh, p.z + f.z * la + s.z * lr);
        };
        const put = (ahead, right, h, la, lr, lh) => {
          camera.position.set(p.x + f.x * ahead + s.x * right, p.y + h, p.z + f.z * ahead + s.z * right);
          camera.lookAt(p.x + f.x * la + s.x * lr, p.y + lh, p.z + f.z * la + s.z * lr);
        };
        camera.fov = v.cam === "near" ? 44 : { close: 46, wide: 52 }[v.cam] ?? 70;
        camera.updateProjectionMatrix();
        if (v.cam === "watch") fixed(6, 8, 2.4, 6, 0, 1.2);
        else if (v.cam === "close") fixed(3.4, 6, 2, 2.3, 0, 1.05);
        else if (v.cam === "wide") fixed(7.5, 10, 2.8, 6.8, 0, 1.2);
        else if (v.cam === "along") fixed(-3.4, 1.6, 2.4, 9, 0, 1);
        else if (v.cam === "high") fixed(-3.5, 7, 6.5, 4.5, 0, 0.6);
        else if (v.cam === "eye") put(4.4, -1.7, 1.9, -9, 0, 4.2);
        else if (v.cam === "first") put(0, 0, 1.62, 10, 0, 1.62);
        else if (v.cam === "near") put(-4.6, 2, 2.6, 8, 0.4, 1.5);
        else if (v.cam === "side") put(6, 13, 3.5, 6, 0, 1.5);
        else if (v.cam === "far") put(-10, 9, 7, 8, 0, 1);
        else if (v.cam === "front") put(9, 4, 2, 0, 0, 1.4);
        else if (v.cam === "out") put(-26, 16, 12, 0, 0, 5);
        else put(-4.6, 1.5, 2.6, 9, 0.4, 1.2);
        camera.updateMatrixWorld();
        if (fog && v.cam !== "out") {
          world.fog = new THREE.Fog(fog.color, fog.start, fog.end);
          world.background = new THREE.Color(fog.color);
        } else {
          world.fog = null;
          world.background = sky.clone();
        }
        world.traverse((o) => {
          if (o.material?.isMeshBasicMaterial || o.material?.isMeshLambertMaterial) o.material.needsUpdate = true;
        });
        await new Promise((r) => setTimeout(r, 30));
        scene.updateFacingRotation(camera);
        renderer.render(world, camera);
        shots.push(renderer.domElement.toDataURL("image/png"));
      }
    if (step % 40 === 0) await new Promise((r) => setTimeout(r, 0));
  }
  return shots;
};
window.ready = true;

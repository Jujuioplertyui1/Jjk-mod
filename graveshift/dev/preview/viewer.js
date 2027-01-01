// Draws pack files the way the game does: geometry, texture alpha rules, bones, animations, Molang, render-controller colour, particles.
import * as THREE from "three";
import { channel, evalv, RAND } from "./molang.js";
import { simulate } from "./particles.js";

const R = Math.PI / 180;
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, alpha: false });
renderer.outputColorSpace = THREE.LinearSRGBColorSpace; // the game multiplies light in sRGB numbers
const cache = new Map();
const getJson = (u) => { if (!cache.has(u)) cache.set(u, fetch(u).then(async (r) => { if (!r.ok) throw new Error(`${r.status} ${u}`); return JSON.parse((await r.text()).replace(/^\uFEFF/, "")); })); return cache.get(u); };
const texLoader = new THREE.TextureLoader();
const getTex = (u) => { if (!cache.has(u)) cache.set(u, texLoader.loadAsync(u).then((t) => { t.magFilter = t.minFilter = THREE.NearestFilter; t.generateMipmaps = false; t.flipY = false; t.premultiplyAlpha = false; t.colorSpace = THREE.NoColorSpace; return t; })); return cache.get(u); };

const VERT = `varying vec2 vUv; varying vec3 vN; varying float vFog; uniform vec2 uUvOff; uniform vec2 uUvScale;
void main(){ vUv = uv*uUvScale + uUvOff; vN = normalize(mat3(modelMatrix)*normal); vec4 p = modelViewMatrix*vec4(position,1.0); vFog = length(p.xyz); gl_Position = projectionMatrix*p; }`;
const FRAG = `precision highp float; varying vec2 vUv; varying vec3 vN; varying float vFog;
uniform sampler2D map; uniform vec3 light; uniform vec4 tint; uniform vec4 overlay; uniform int mode; uniform vec3 fogColor; uniform vec2 fogRange; uniform float unlit;
void main(){ vec4 c = texture2D(map, vUv);
  if (mode==0 && c.a < 0.5) discard;                 // alphatest
  if (mode==1 && c.a < 0.004) discard;               // emissive_alpha: 0 cut, lower alpha glows
  vec3 n = normalize(vN); if(!gl_FrontFacing) n = -n;
  float d = n.y > 0.5 ? 1.0 : n.y < -0.5 ? 0.55 : mix(0.68, 0.84, abs(n.z));
  d = mix(d, 0.72 + 0.28*n.y, 0.35);
  vec3 l = light*d; if (unlit>0.5) l = vec3(1.0);
  vec3 col = c.rgb*tint.rgb;
  col = mix(col, overlay.rgb, overlay.a);
  float a = 1.0;
  if (mode==1) { col *= mix(vec3(1.0), l, c.a); a = 1.0; }
  else { col *= l; a = (mode==2 || mode==3) ? c.a*tint.a : 1.0; }
  float f = clamp((vFog-fogRange.x)/max(0.001,fogRange.y-fogRange.x),0.0,1.0);
  if (mode==3) { gl_FragColor = vec4(col*(1.0-f), a); } else gl_FragColor = vec4(mix(col, fogColor, f), a);
}`;
const MODES = { alphatest: 0, emissive_alpha: 1, blend: 2, additive: 3 };
function material(map, kind, env, tint = [1, 1, 1, 1], overlay = [0, 0, 0, 0], unlit = 0) {
  const m = new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, side: THREE.DoubleSide, transparent: kind === "blend" || kind === "additive",
    depthWrite: !(kind === "blend" || kind === "additive"), blending: kind === "additive" ? THREE.AdditiveBlending : THREE.NormalBlending,
    uniforms: { map: { value: map }, light: { value: new THREE.Vector3(...env.light) }, tint: { value: new THREE.Vector4(...tint) }, overlay: { value: new THREE.Vector4(...overlay) }, mode: { value: MODES[kind] }, unlit: { value: unlit },
      fogColor: { value: new THREE.Vector3(...env.fog) }, fogRange: { value: new THREE.Vector2(...env.fogRange) }, uUvOff: { value: new THREE.Vector2(0, 0) }, uUvScale: { value: new THREE.Vector2(1, 1) } } });
  return m;
}

/** Corner order of a face: top-left, top-right, bottom-right, bottom-left, seen from outside. Space: x already flipped (Blockbench space). */
function corners(face, a, b) {
  const [x0, y0, z0] = a, [x1, y1, z1] = b;
  switch (face) {
    case "north": return [[x1, y1, z0], [x0, y1, z0], [x0, y0, z0], [x1, y0, z0]];
    case "south": return [[x0, y1, z1], [x1, y1, z1], [x1, y0, z1], [x0, y0, z1]];
    case "east": return [[x1, y1, z1], [x1, y1, z0], [x1, y0, z0], [x1, y0, z1]];
    case "west": return [[x0, y1, z0], [x0, y1, z1], [x0, y0, z1], [x0, y0, z0]];
    case "up": return [[x1, y1, z1], [x0, y1, z1], [x0, y1, z0], [x1, y1, z0]];   // top of the picture = back, left = the creature's right
    case "down": return [[x1, y0, z0], [x0, y0, z0], [x0, y0, z1], [x1, y0, z1]]; // top of the picture = front
  }
}
const NORMAL = { north: [0, 0, -1], south: [0, 0, 1], east: [1, 0, 0], west: [-1, 0, 0], up: [0, 1, 0], down: [0, -1, 0] };
function cubeMesh(cube, W, H, mat, pivot) {
  const [ox, oy, oz] = cube.origin, [sx, sy, sz] = cube.size, k = cube.inflate ?? 0;
  const a = [-(ox + sx) - k, oy - k, oz - k], b = [-ox + k, oy + sy + k, oz + sz + k];
  const pos = [], uvs = [], nor = [], idx = [];
  let uvMap = cube.uv;
  if (Array.isArray(uvMap)) { // box uv
    const [u, v] = uvMap, [w, h, d] = [Math.floor(sx), Math.floor(sy), Math.floor(sz)];
    uvMap = { east: { uv: [u, v + d], uv_size: [d, h] }, north: { uv: [u + d, v + d], uv_size: [w, h] }, west: { uv: [u + d + w, v + d], uv_size: [d, h] }, south: { uv: [u + 2 * d + w, v + d], uv_size: [w, h] }, up: { uv: [u + d, v], uv_size: [w, d] }, down: { uv: [u + d + w, v + d], uv_size: [w, -d] } };
  }
  for (const [face, m] of Object.entries(uvMap)) {
    const c = corners(face, a, b), [u, v] = m.uv, [uw, vh] = m.uv_size ?? [1, 1], n = pos.length / 3;
    c.forEach((p) => { pos.push(p[0] - pivot[0], p[1] - pivot[1], p[2] - pivot[2]); nor.push(...NORMAL[face]); });
    uvs.push(u / W, v / H, (u + uw) / W, v / H, (u + uw) / W, (v + vh) / H, u / W, (v + vh) / H);
    idx.push(n, n + 2, n + 1, n, n + 3, n + 2);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2)); g.setAttribute("normal", new THREE.Float32BufferAttribute(nor, 3)); g.setIndex(idx);
  return new THREE.Mesh(g, mat);
}

async function entity(e, env) {
  const geoFile = await getJson(e.geo), geos = geoFile["minecraft:geometry"], geo = e.geoId ? geos.find((g) => g.description.identifier === e.geoId) : geos[0];
  const tex = await getTex(e.tex), W = geo.description.texture_width, H = geo.description.texture_height;
  const kind = e.material ?? "emissive_alpha", mat = material(tex, kind, env, e.tint, e.overlay, e.unlit ?? 0);
  if (e.frames) { mat.uniforms.uUvScale.value.set(1, 1 / e.frames[1]); mat.uniforms.uUvOff.value.set(0, e.frames[0] / e.frames[1]); } // flipbook: [frame, count]
  const v = { ...(e.vars ?? {}) }, c = { v, arrays: e.arrays ?? {}, q: { anim_time: 0, life_time: e.life ?? 0, delta_time: 0.05, is_on_ground: 1, modified_move_speed: 0, modified_distance_moved: 0, target_x_rotation: 0, target_y_rotation: 0, head_x_rotation: () => 0, head_y_rotation: () => 0, variant: 0, ...(e.q ?? {}), property: (n) => (e.props ?? {})[n] ?? 0, has_property: () => 1 } };
  const pose = {}; // bone -> {rot, pos, scale}
  for (const an of e.anims ?? []) {
    const file = await getJson(an.file), a = file.animations[an.name]; if (!a) throw new Error(`no animation ${an.name} in ${an.file}`);
    let t = an.time ?? e.life ?? 0; const len = a.animation_length ?? 0;
    if (a.anim_time_update) { c.q.anim_time = t; t = evalv(a.anim_time_update, c); }
    if (len) { if (a.loop === true) t %= len; else t = Math.min(t, len); }
    c.q.anim_time = t; const wgt = an.weight ?? 1;
    for (const [bone, ch] of Object.entries(a.bones ?? {})) {
      const p = (pose[bone.toLowerCase()] ??= { rot: [0, 0, 0], pos: [0, 0, 0], scale: [1, 1, 1] });
      const r = channel(ch.rotation, t, c, [0, 0, 0]), o = channel(ch.position, t, c, [0, 0, 0]), s = channel(ch.scale, t, c, [1, 1, 1]);
      for (let i = 0; i < 3; i++) { p.rot[i] += r[i] * wgt; p.pos[i] += o[i] * wgt; p.scale[i] *= 1 + (s[i] - 1) * wgt; }
    }
  }
  const root = new THREE.Group(), nodes = {}, pats = (e.hide ?? []).map((n) => new RegExp('^' + n.toLowerCase().replace(/\*/g, '.*') + '$')), hidden = { has: (n) => pats.some((p) => p.test(n)) };
  for (const b of geo.bones) nodes[b.name.toLowerCase()] = { b, g: new THREE.Group() };
  for (const { b, g } of Object.values(nodes)) {
    const pv = [-b.pivot[0], b.pivot[1], b.pivot[2]], par = b.parent ? nodes[b.parent.toLowerCase()] : null, pp = par ? [-par.b.pivot[0], par.b.pivot[1], par.b.pivot[2]] : [0, 0, 0];
    const p = pose[b.name.toLowerCase()] ?? { rot: [0, 0, 0], pos: [0, 0, 0], scale: [1, 1, 1] }, br = b.rotation ?? [0, 0, 0];
    g.position.set(pv[0] - pp[0] - p.pos[0], pv[1] - pp[1] + p.pos[1], pv[2] - pp[2] + p.pos[2]);
    g.rotation.order = "ZYX"; g.rotation.set(-(br[0] + p.rot[0]) * R, -(br[1] + p.rot[1]) * R, (br[2] + p.rot[2]) * R);
    g.scale.set(...p.scale.map((s) => (s === 0 ? 1e-5 : s)));
    if (!hidden.has(b.name.toLowerCase())) for (const cb of b.cubes ?? []) {
      if (cb.rotation) { const cp = [-cb.pivot[0], cb.pivot[1], cb.pivot[2]], h = new THREE.Group(); h.position.set(cp[0] - pv[0], cp[1] - pv[1], cp[2] - pv[2]); h.rotation.order = "ZYX"; h.rotation.set(-cb.rotation[0] * R, -cb.rotation[1] * R, cb.rotation[2] * R); h.add(cubeMesh(cb, W, H, mat, cp)); g.add(h); }
      else g.add(cubeMesh(cb, W, H, mat, pv));
    }
    (par ? par.g : root).add(g);
  }
  const s = (e.scale ?? 1) / 16; root.scale.set(s, s, s);
  const out = new THREE.Group(); out.add(root); out.position.set(...(e.pos ?? [0, 0, 0])); out.rotation.y = (180 - (e.yaw ?? 180)) * R; // yaw 180 looks north (-z), the way models are drawn
  if (e.pitch) root.rotation.x = e.pitch * R;
  out.userData = { nodes };
  return out;
}

function groundTex(kind) {
  const key = "ground:" + kind; if (cache.has(key)) return cache.get(key);
  const pal = { grass: ["#5d8a3a", "#547f34", "#679440", "#4c752f"], stone: ["#7d7d7d", "#747474", "#868686", "#6b6b6b"], night: ["#2c4526", "#274021", "#314c2a", "#22381d"], grid: ["#2c3038", "#2c3038", "#2c3038", "#353a44"] }[kind] ?? ["#444"];
  const cv = document.createElement("canvas"); cv.width = cv.height = 64; const x = cv.getContext("2d"); let s = 7;
  for (let j = 0; j < 64; j++) for (let i = 0; i < 64; i++) { s = (s * 1103515245 + 12345) & 0x7fffffff; x.fillStyle = kind === "grid" ? ((i >> 4) + (j >> 4)) % 2 ? pal[0] : pal[3] : pal[(s >> 8) % pal.length]; x.fillRect(i, j, 1, 1); }
  const t = new THREE.CanvasTexture(cv); t.magFilter = t.minFilter = THREE.NearestFilter; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.generateMipmaps = false; t.colorSpace = THREE.NoColorSpace; cache.set(key, t); return t;
}
async function ground(g, env) {
  const grp = new THREE.Group(), size = g.size ?? 64;
  if (g.tiles) { // real block textures: {size:[w,l], at:[x,y,z], tex:(list of urls), pick:[[..]]}
    const geo = new THREE.PlaneGeometry(1, 1); geo.rotateX(-Math.PI / 2);
    const uv = geo.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setY(i, 1 - uv.getY(i));
    for (const [x, z, url, rot] of g.tiles) { const m = new THREE.Mesh(geo, material(await getTex(url), "alphatest", env)); m.position.set(x + 0.5, g.y ?? 0, z + 0.5); if (rot) m.rotation.y = rot * R; grp.add(m); }
    return grp;
  }
  const t = groundTex(g.kind ?? "grass").clone(); t.needsUpdate = true; const m = material(t, "alphatest", env); m.uniforms.uUvScale.value.set(size / 4, size / 4);
  const p = new THREE.Mesh(new THREE.PlaneGeometry(size, size), m); p.rotation.x = -Math.PI / 2; p.position.y = g.y ?? 0; grp.add(p); return grp;
}

/** Billboards for one simulated particle system at a moment. */
async function particles(p, env, cam) {
  const file = await getJson(p.file), sys = simulate(file, p), grp = new THREE.Group(); if (!sys.length) return grp;
  const d = file.particle_effect.description.basic_render_parameters, mk = { particles_add: "additive", particles_blend: "blend", particles_alpha: "alphatest", particles_opaque: "alphatest" }[d.material];
  const tex = await getTex((p.root ?? "/graveshift/RP/") + d.texture + ".png");
  for (const q of sys) {
    const g = new THREE.PlaneGeometry(2, 2), uv = g.attributes.uv, [u, v, uw, vh] = q.uv;
    uv.setXY(0, u, v); uv.setXY(1, u + uw, v); uv.setXY(2, u, v + vh); uv.setXY(3, u + uw, v + vh);
    const m = new THREE.Mesh(g, material(tex, mk, env, q.color, [0, 0, 0, 0], q.lit ? 0 : 1)); m.scale.set(q.size[0], q.size[1], 1); m.position.set(...q.pos);
    if (q.facing.startsWith("lookat_xyz") || q.facing.startsWith("rotate_xyz")) { m.quaternion.copy(cam.quaternion); m.rotateZ(q.rot * R); }
    else if (q.facing.endsWith("_y") && !q.facing.startsWith("direction")) { const dx = cam.position.x - q.pos[0], dz = cam.position.z - q.pos[2]; m.rotation.y = Math.atan2(dx, dz); m.rotateZ(q.rot * R); }
    else if (q.facing === "emitter_transform_xz") { m.rotation.x = -Math.PI / 2; m.rotateZ(q.rot * R); }
    else if (q.facing === "emitter_transform_yz") { m.rotation.y = Math.PI / 2; m.rotateZ(q.rot * R); }
    else if (q.facing === "emitter_transform_xy") m.rotateZ(q.rot * R);
    else if (q.facing.startsWith("direction") || q.facing.startsWith("lookat_direction")) {
      const dir = new THREE.Vector3(...q.dir); if (dir.lengthSq() < 1e-9) dir.set(0, 1, 0); dir.normalize(); const look = cam.position.clone().sub(m.position).normalize();
      if (q.facing === "lookat_direction") { const x = new THREE.Vector3().crossVectors(dir, look).normalize(), z = new THREE.Vector3().crossVectors(x, dir); m.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, dir, z)); }
      else if (q.facing === "direction_y") m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir);
      else if (q.facing === "direction_x") m.quaternion.setFromUnitVectors(new THREE.Vector3(1, 0, 0), dir);
      else m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), dir);
    }
    grp.add(m);
  }
  return grp;
}

function sky(color) { const c = new THREE.Color(); c.setRGB(...color); return c; }
const hex = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);

/** spec: {cols, cells:[{label,w,h,bg,light,fog,camera:{pos,look,fov,rot},entities,particles,ground,overlay}]} -> PNG data url */
window.renderSheet = async (spec) => {
  const cols = spec.cols ?? 4, W = Math.max(...spec.cells.map((c) => c.w ?? spec.w ?? 320)), H = Math.max(...spec.cells.map((c) => c.h ?? spec.h ?? 240)), rows = Math.ceil(spec.cells.length / cols), pad = spec.pad ?? 4;
  const cv = document.createElement("canvas"); cv.width = cols * (W + pad) + pad; cv.height = rows * (H + pad) + pad; const x = cv.getContext("2d"); x.fillStyle = spec.sheet ?? "#0c0d10"; x.fillRect(0, 0, cv.width, cv.height);
  for (let i = 0; i < spec.cells.length; i++) {
    const c = { ...spec.base, ...spec.cells[i] }, w = c.w ?? W, h = c.h ?? H, bg = hex(c.bg ?? "#23262e");
    const env = { light: c.light ?? [1, 1, 1], fog: hex(c.fogColor ?? c.bg ?? "#23262e"), fogRange: c.fogRange ?? [900, 1000] };
    const scene = new THREE.Scene(); scene.background = sky(bg);
    const cam = new THREE.PerspectiveCamera(c.camera?.fov ?? 45, w / h, 0.05, 400); cam.position.set(...(c.camera?.pos ?? [2.2, 1.8, -3.2]));
    if (c.camera?.rot) { cam.rotation.order = "YXZ"; cam.rotation.set(-c.camera.rot[0] * R, (180 - c.camera.rot[1]) * R, 0); } else cam.lookAt(new THREE.Vector3(...(c.camera?.look ?? [0, 1, 0])));
    cam.updateMatrixWorld();
    if (c.ground) scene.add(await ground(c.ground, env));
    for (const e of c.entities ?? []) scene.add(await entity(e, env));
    for (const p of c.particles ?? []) { RAND.seed(p.seed ?? 5); scene.add(await particles(p, env, cam)); }
    renderer.setPixelRatio(spec.ss ?? 2); renderer.setSize(w, h, false); renderer.render(scene, cam);
    const px = pad + (i % cols) * (W + pad), py = pad + Math.floor(i / cols) * (H + pad);
    x.imageSmoothingEnabled = true; x.drawImage(renderer.domElement, px, py, w, h);
    if (c.screen) { x.fillStyle = c.screen; x.fillRect(px, py, w, h); }
    if (c.letterbox) { x.fillStyle = "#000"; const b = h * 0.12; x.fillRect(px, py, w, b); x.fillRect(px, py + h - b, w, b); }
    if (c.caption) { x.font = "bold 13px sans-serif"; x.textAlign = "center"; x.fillStyle = "#000"; x.fillText(c.caption, px + w / 2 + 1, py + h - 11); x.fillStyle = "#fff"; x.fillText(c.caption, px + w / 2, py + h - 12); x.textAlign = "left"; }
    if (c.label) { x.font = "12px sans-serif"; x.fillStyle = "rgba(0,0,0,.55)"; x.fillRect(px, py, x.measureText(c.label).width + 10, 18); x.fillStyle = "#fff"; x.fillText(c.label, px + 5, py + 13); }
    scene.traverse((o) => { o.geometry?.dispose(); o.material?.dispose?.(); });
  }
  return cv.toDataURL("image/png");
};
window.ready = true;

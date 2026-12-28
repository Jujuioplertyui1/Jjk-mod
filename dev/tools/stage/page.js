// Runs in the browser: draws what record.mjs wrote down. Wintersky plays the particle files; the models are put together here from the pack's own geometry,
// animations, controllers and render controllers. Light, bloom and grading stand in for what Vibrant Visuals does with the pack's PBR and grading files.
import * as THREE from "three";
import Wintersky from "wintersky";
import Molang from "molangjs";
import { EffectComposer } from "three/examples/jsm/postprocessing/EffectComposer.js";
import { RenderPass } from "three/examples/jsm/postprocessing/RenderPass.js";
import { ShaderPass } from "three/examples/jsm/postprocessing/ShaderPass.js";
import { UnrealBloomPass } from "three/examples/jsm/postprocessing/UnrealBloomPass.js";
const { PACK } = window,
  RATE = 40; // two steps a tick
const [wide, high] = PACK.size;
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(wide, high);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
document.body.appendChild(renderer.domElement);
const world = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(70, wide / high, 0.05, 400);
let seed = 7;
const rnd = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;
const paint = (w, h, colour) => {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  const g = c.getContext("2d");
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const one = colour(x, y);
      if (!one) continue;
      g.fillStyle = one;
      g.fillRect(x, y, 1, 1);
    }
  const t = new THREE.CanvasTexture(c);
  t.magFilter = THREE.NearestFilter;
  t.minFilter = THREE.NearestMipmapLinearFilter;
  return t;
};
const rgb = (r, g, b) => `rgb(${r | 0},${g | 0},${b | 0})`;

// ---------------------------------------------------------------- the place: a meadow, hills of blocks, trees, clouds, a low sun
const sunWay = new THREE.Vector3(0.42, 0.52, 0.74).normalize();
const dome = new THREE.Mesh(
  new THREE.SphereGeometry(180, 32, 16),
  new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    uniforms: { sun: { value: sunWay } },
    vertexShader: "varying vec3 d; void main(){ d = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
    fragmentShader: `varying vec3 d; uniform vec3 sun; void main(){ vec3 n = normalize(d); float h = clamp(n.y, 0.0, 1.0);
      vec3 c = mix(vec3(0.80, 0.86, 0.93), vec3(0.24, 0.46, 0.82), pow(h, 0.55)); float s = max(dot(n, sun), 0.0);
      c += vec3(1.0, 0.72, 0.42) * pow(s, 9.0) * 0.32 + vec3(1.0, 0.92, 0.75) * pow(s, 500.0) * 1.6; gl_FragColor = vec4(c, 1.0); }`,
  }),
);
world.add(dome);
const outside = new THREE.Group();
world.add(outside);
{
  const top = paint(16, 16, () => ((k) => rgb(82 + k, 124 + k * 1.2, 50 + k * 0.5))(rnd() * 28));
  const side = paint(16, 16, (x, y) => (y < 3 + ((x * 7) % 3) ? ((k) => rgb(82 + k, 124 + k, 50))(rnd() * 24) : ((k) => rgb(118 + k, 84 + k, 58 + k))(rnd() * 26)));
  const std = (map, more) => new THREE.MeshStandardMaterial({ map, roughness: 0.95, metalness: 0, envMapIntensity: 0.22, ...more });
  const field = top.clone();
  field.needsUpdate = true;
  field.wrapS = field.wrapT = THREE.RepeatWrapping;
  field.repeat.set(300, 300);
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(300, 300), std(field));
  ground.rotation.x = -Math.PI / 2;
  ground.position.set(0, 64, 0);
  ground.receiveShadow = true;
  outside.add(ground);
  const block = new THREE.BoxGeometry(1, 1, 1);
  /** One draw call for each kind of block, however many there are. */
  const many = (material, places, shadow = true) => {
    const mesh = new THREE.InstancedMesh(block, material, places.length);
    const m = new THREE.Matrix4();
    places.forEach(([x, y, z, sx = 1, sy = 1, sz = 1], i) => mesh.setMatrixAt(i, m.compose(new THREE.Vector3(x, y, z), new THREE.Quaternion(), new THREE.Vector3(sx, sy, sz))));
    mesh.castShadow = mesh.receiveShadow = shadow;
    outside.add(mesh);
  };
  const hills = [], logs = [], leaves = [];
  const hill = (x, z) => {
    const r = Math.hypot(x, z - 8);
    if (r < 27) return 0;
    return Math.max(0, Math.floor((r - 25) * 0.16 + 2.2 * Math.sin(x * 0.13 + 1) + 2.4 * Math.cos(z * 0.11 + x * 0.05)));
  };
  for (let x = -70; x <= 70; x++) for (let z = -64; z <= 80; z++) {
    const h = hill(x, z);
    if (h > 0) hills.push([x + 0.5, 64 + h - 0.5, z + 0.5]);
    if (h > 1 && [hill(x + 1, z), hill(x - 1, z), hill(x, z + 1), hill(x, z - 1)].some((o) => o < h - 1)) hills.push([x + 0.5, 64 + h - 1.5, z + 0.5]);
    if (h >= 0 && Math.hypot(x, z - 8) > 23 && rnd() < 0.013) {
      const tall = 4 + Math.floor(rnd() * 2);
      for (let i = 0; i < tall; i++) logs.push([x + 0.5, 64.5 + h + i, z + 0.5]);
      for (let a = -2; a <= 2; a++) for (let b = -2; b <= 2; b++) for (let c = 0; c < 4; c++) if (Math.abs(a) + Math.abs(b) < (c < 2 ? 4 : 2 + (c === 2))) leaves.push([x + 0.5 + a, 62.5 + h + tall + c, z + 0.5 + b]);
    }
  }
  const [cap, wall] = [std(top), std(side)];
  many([wall, wall, cap, wall, wall, wall], hills);
  many(std(paint(16, 16, (x) => ((k) => rgb(92 + k, 70 + k, 44 + k))(rnd() * 18 + (x % 4 === 0 ? -18 : 0)))), logs);
  many(std(paint(16, 16, () => (rnd() < 0.13 ? null : ((k) => rgb(46 + k, 92 + k * 1.5, 34 + k * 0.6))(rnd() * 34))), { alphaTest: 0.5 }), leaves);
  const clouds = [];
  for (let i = 0; i < 26; i++) clouds.push([rnd() * 300 - 150, 128 + rnd() * 3, rnd() * 300 - 150, 14 + rnd() * 22, 4, 10 + rnd() * 14]);
  many(new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.7 }), clouds, false);
  const blade = paint(16, 16, (x, y) => (y > 15 - ((x * 7 + 3) % 11) && x % 3 !== 1 ? ((k) => rgb(74 + k, 122 + k, 44 + k * 0.5))(rnd() * 40) : null));
  const grass = new THREE.InstancedMesh(new THREE.PlaneGeometry(0.9, 0.75), std(blade, { alphaTest: 0.5, side: THREE.DoubleSide }), 700);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), upward = new THREE.Vector3(0, 1, 0);
  for (let i = 0; i < 350; i++) {
    const a = rnd() * 6.28, r = 5 + rnd() * 24, x = Math.floor(Math.cos(a) * r) + 0.5, z = Math.floor(Math.sin(a) * r) + 8.5;
    const near = Math.abs(x) < 5 && z > -4 && z < 22;
    for (const k of [0, 1]) grass.setMatrixAt(i * 2 + k, m.compose(new THREE.Vector3(x, near ? 40 : 64.37, z), q.setFromAxisAngle(upward, 0.785 + k * 1.571), new THREE.Vector3(1, 1, 1)));
  }
  grass.receiveShadow = true;
  outside.add(grass);
}
const ambient = new THREE.HemisphereLight(0xc9dcff, 0x6f7a52, 0.42);
world.add(ambient);
const sun = new THREE.DirectionalLight(0xffe6c0, 0.72);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -26, right: 26, top: 26, bottom: -26, near: 1, far: 120 });
sun.shadow.bias = -0.0006;
sun.shadow.normalBias = 0.03;
world.add(sun, sun.target);
{
  // the sky once more as a panorama, so that glass and wet things have something to mirror
  const c = document.createElement("canvas");
  c.width = 256;
  c.height = 128;
  const g = c.getContext("2d"), fall = g.createLinearGradient(0, 0, 0, 128);
  for (const [k, colour] of [[0, "#4d7fc4"], [0.45, "#cfe0ee"], [0.5, "#dfe6ea"], [0.52, "#6d8450"], [1, "#4a5a36"]]) fall.addColorStop(k, colour);
  g.fillStyle = fall;
  g.fillRect(0, 0, 256, 128);
  const x = (0.5 + Math.atan2(sunWay.z, sunWay.x) / (2 * Math.PI)) * 256, y = (0.5 - Math.asin(sunWay.y) / Math.PI) * 128, glow = g.createRadialGradient(x, y, 1, x, y, 26);
  glow.addColorStop(0, "#fff8e6");
  glow.addColorStop(0.25, "#ffe9bfcc");
  glow.addColorStop(1, "#ffe9bf00");
  g.fillStyle = glow;
  g.fillRect(0, 0, 256, 128);
  const map = new THREE.CanvasTexture(c);
  map.mapping = THREE.EquirectangularReflectionMapping;
  world.environment = new THREE.PMREMGenerator(renderer).fromEquirectangular(map).texture;
}

// ---------------------------------------------------------------- bloom, light shafts, grading
const target = new THREE.WebGLMultisampleRenderTarget(wide, high, { type: THREE.HalfFloatType, format: THREE.RGBAFormat });
const composer = new EffectComposer(renderer, target);
composer.addPass(new RenderPass(world, camera));
const bloom = new UnrealBloomPass(new THREE.Vector2(wide, high), 0.42, 0.55, 0.88);
composer.addPass(bloom);
const grade = new ShaderPass({
  uniforms: { tDiffuse: { value: null }, sun: { value: new THREE.Vector2() }, rays: { value: 0 }, warm: { value: 1 } },
  vertexShader: "varying vec2 v; void main(){ v = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
  fragmentShader: `uniform sampler2D tDiffuse; uniform vec2 sun; uniform float rays; uniform float warm; varying vec2 v;
    void main(){ vec3 c = texture2D(tDiffuse, v).rgb; vec3 shaft = vec3(0.0); vec2 p = v; vec2 d = (sun - v) / 22.0; float k = 1.0;
      if (rays > 0.0) { for (int i = 0; i < 22; i++) { p += d; vec3 s = texture2D(tDiffuse, clamp(p, 0.0, 1.0)).rgb; shaft += max(s - 0.86, 0.0) * k; k *= 0.94; } c += shaft * 0.09 * rays * vec3(1.0, 0.86, 0.62); }
      c = c * (1.0 + 0.14 * c) / (0.94 + 0.27 * c);
      float l = dot(c, vec3(0.299, 0.587, 0.114)); c = mix(vec3(l), c, 1.14);
      c = mix(c * mix(vec3(1.0), vec3(0.93, 1.0, 1.09), warm), c * mix(vec3(1.0), vec3(1.05, 1.0, 0.94), warm), smoothstep(0.1, 0.75, l));
      c = (c - 0.5) * 1.07 + 0.5; vec2 e = v - 0.5; c *= 1.0 - 0.42 * dot(e, e);
      gl_FragColor = vec4(c, 1.0); }`,
});
composer.addPass(grade);

// ---------------------------------------------------------------- stand-ins for whoever is not ours: the player model with a skin painted here
const LIMBS = [
  ["body", [0, 24, 0], [-4, 12, -2], [8, 12, 4], [16, 16]],
  ["head", [0, 24, 0], [-4, 24, -4], [8, 8, 8], [0, 0]],
  ["rightArm", [-5, 22, 0], [-8, 12, -2], [4, 12, 4], [40, 16]],
  ["leftArm", [5, 22, 0], [4, 12, -2], [4, 12, 4], [40, 16]],
  ["rightLeg", [-1.9, 12, 0], [-3.9, 0, -2], [4, 12, 4], [0, 16]],
  ["leftLeg", [1.9, 12, 0], [-0.1, 0, -2], [4, 12, 4], [0, 16]],
];
const HUMAN = {
  description: { texture_width: 64, texture_height: 32 },
  bones: [{ name: "root", pivot: [0, 0, 0] }, ...LIMBS.map(([name, pivot, origin, size, uv]) => ({ name, parent: name === "head" || /Arm/.test(name) ? "body" : "root", pivot, cubes: [{ origin, size, uv }] }))],
};
function clothes(kind) {
  const [skin, hair, coat, trim, legs, shoes, eye] = kind === "player" ? ["#eec5a4", "#efe9dc", "#23262f", "#c9b27a", "#191c25", "#0f1118", "#2f6f9e"] : ["#5f8d55", "#4a7443", "#2f7f86", "#276a72", "#3d3a86", "#4a4a52", "#101510"];
  return paint(64, 32, (x, y) => {
    const tone = (c, k) => rgb(...[1, 3, 5].map((i) => Math.min(255, parseInt(c.slice(i, i + 2), 16) * k)));
    const grain = 0.92 + 0.13 * rnd();
    if (y < 16 && x < 32) {
      if (y < 8) return x < 16 ? tone(hair, grain) : tone(skin, grain * 0.9);
      const front = x >= 8 && x < 16;
      if (y < (front ? 10 : 13) || (front && y === 10 && x % 3 === 0)) return tone(hair, grain);
      if (front && y === 12) return x === 9 || x === 14 ? "#ffffff" : x === 10 || x === 13 ? eye : tone(skin, grain);
      return tone(skin, grain);
    }
    if (y >= 16 && x < 16) return tone(y > 28 ? shoes : legs, grain * (x < 4 || x > 11 ? 0.9 : 1));
    if (y >= 16 && x < 40) return tone(y === 27 || ((x === 23 || x === 24) && y > 19 && y < 23) ? trim : coat, grain);
    if (y >= 16 && x < 56) return tone(y > 27 ? skin : coat, grain * 0.96);
    return null;
  });
}
const skins = {};
function standIn(type) {
  if (/golem|cow|pig|sheep/.test(type)) return null;
  const kind = type === "player" ? "player" : "zombie";
  const made = build(HUMAN, new THREE.MeshStandardMaterial({ map: (skins[kind] ??= clothes(kind)), roughness: 0.8, metalness: 0, envMapIntensity: 0.4 }));
  let walked = 0, lean = 0;
  made.root.userData.update = (t, e, speed) => {
    walked += speed / RATE;
    const run = Math.min(1, speed / 5), swing = Math.sin(walked * 3.2) * (18 + 44 * run) * run, idle = Math.sin(t * 1.9) * 2;
    lean += ((speed > 9 ? 32 : speed > 5 ? 14 : 0) - lean) * 0.35;
    const arms = kind === "zombie" ? -82 : 0;
    made.set({
      body: { r: [lean, 0, 0] }, head: { r: [-lean * 0.8, 0, 0] },
      rightArm: { r: [arms + idle + (speed > 9 ? 40 : -swing * 0.9), 0, 3] }, leftArm: { r: [arms - idle + (speed > 9 ? 40 : swing * 0.9), 0, -3] },
      rightLeg: { r: [swing, 0, 0] }, leftLeg: { r: [-swing, 0, 0] },
    });
  };
  return made.root;
}
function golem() {
  const g = new THREE.Group();
  const map = paint(16, 16, (x, y) => ((k) => rgb(196 + k, 186 + k, 172 + k))(rnd() * 22 - (y % 5 === 0 ? 16 : 0)));
  const add = (w, h, d, x, y, z) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshStandardMaterial({ map, roughness: 0.7, metalness: 0.15 }));
    m.position.set(x, y, z);
    m.castShadow = true;
    g.add(m);
  };
  add(1.12, 0.75, 0.69, 0, 1.69, 0), add(0.56, 0.31, 0.38, 0, 1.16, 0), add(0.5, 0.63, 0.5, 0, 2.38, 0.16), add(0.12, 0.25, 0.12, 0, 2.2, 0.47);
  add(0.25, 1.88, 0.38, -0.69, 1.12, 0), add(0.25, 1.88, 0.38, 0.69, 1.12, 0), add(0.38, 1, 0.31, -0.3, 0.5, 0), add(0.38, 1, 0.31, 0.3, 0.5, 0);
  return g;
}

// ---------------------------------------------------------------- models of ours
const D = Math.PI / 180;
/** Bones and cubes of one geometry. @returns {{ root: any, set: (pose: any) => void, bones: any }} */
function build(geo, material) {
  const root = new THREE.Group(), inner = new THREE.Group(), bones = {};
  root.add(inner);
  inner.scale.setScalar(1 / 16);
  inner.rotation.y = Math.PI;
  const tw = geo.description.texture_width, th = geo.description.texture_height;
  for (const b of geo.bones) {
    const g = new THREE.Group();
    g.rotation.order = "ZYX";
    const o = b.pivot ?? [0, 0, 0];
    g.userData = { pivot: [-o[0], o[1], o[2]], rot: (b.rotation ?? [0, 0, 0]).map((r, i) => (i < 2 ? -r : r) * D) };
    bones[b.name.toLowerCase()] = g;
    const par = b.parent ? bones[b.parent.toLowerCase()] : null, po = par?.userData.pivot ?? [0, 0, 0];
    g.userData.base = g.userData.pivot.map((v, i) => v - po[i]);
    (par ?? inner).add(g);
    for (const c of b.cubes ?? []) {
      const [w, h, d] = c.size, inf = c.inflate ?? 0;
      const G = new THREE.BoxGeometry(Math.max(w + 2 * inf, 0.01), Math.max(h + 2 * inf, 0.01), Math.max(d + 2 * inf, 0.01));
      const uv = G.attributes.uv, faces = ["east", "west", "up", "down", "south", "north"];
      const boxUv = () => {
        const [u, v] = c.uv;
        return { east: [u, v + d, d, h], west: [u + d + w, v + d, d, h], up: [u + d + w, v + d, -w, -d], down: [u + d + 2 * w, v, -w, d], south: [u + 2 * d + w, v + d, w, h], north: [u + d, v + d, w, h] };
      };
      const map = c.uv && !Array.isArray(c.uv) ? Object.fromEntries(Object.entries(c.uv).map(([f, q]) => [f, [q.uv[0], q.uv[1], q.uv_size?.[0] ?? w, q.uv_size?.[1] ?? h]])) : boxUv();
      faces.forEach((f, i) => {
        const q = map[f === "east" ? "west" : f === "west" ? "east" : f], k = i * 4;
        if (!q) {
          for (let j = 0; j < 4; j++) uv.setXY(k + j, 0, 1);
          G.attributes.position.array.fill(0, k * 3, k * 3 + 12);
          return;
        }
        const [u, v, uw, vh] = q, U = (x) => x / tw, V = (y) => 1 - y / th;
        uv.setXY(k, U(u), V(v));
        uv.setXY(k + 1, U(u + uw), V(v));
        uv.setXY(k + 2, U(u), V(v + vh));
        uv.setXY(k + 3, U(u + uw), V(v + vh));
      });
      const m = new THREE.Mesh(G, material), cx = -(c.origin[0] + w / 2), cy = c.origin[1] + h / 2, cz = c.origin[2] + d / 2, pv = c.pivot ? [-c.pivot[0], c.pivot[1], c.pivot[2]] : [cx, cy, cz];
      m.castShadow = !material.userData.glass && !material.isMeshBasicMaterial;
      m.receiveShadow = m.castShadow;
      const h2 = new THREE.Group();
      h2.rotation.order = "ZYX";
      h2.position.set(pv[0] - g.userData.pivot[0], pv[1] - g.userData.pivot[1], pv[2] - g.userData.pivot[2]);
      if (c.rotation) h2.rotation.set(-c.rotation[0] * D, -c.rotation[1] * D, c.rotation[2] * D);
      m.position.set(cx - pv[0], cy - pv[1], cz - pv[2]);
      h2.add(m);
      g.add(h2);
    }
  }
  const none = { r: [0, 0, 0], p: [0, 0, 0], s: [1, 1, 1] };
  const set = (pose) => {
    for (const [name, g] of Object.entries(bones)) {
      const { r = none.r, p = none.p, s = none.s } = pose[name] ?? pose[g.userData.name] ?? none, R = g.userData.rot;
      g.rotation.set(R[0] - r[0] * D, R[1] - r[1] * D, R[2] + r[2] * D);
      g.position.set(g.userData.base[0] - p[0], g.userData.base[1] + p[1], g.userData.base[2] + p[2]);
      g.scale.set(...s.map((v) => Math.max(v, 1e-4)));
    }
  };
  for (const b of geo.bones) bones[b.name.toLowerCase()].userData.name = b.name;
  return { root, set, bones };
}

/** What a texture means depends on the material: glass, or light that comes out of whatever is less than opaque. */
const coats = {};
function coat(path, material, unlit) {
  return (coats[`${path}|${material}|${unlit}`] ??= (() => {
    const map = PACK.tex[path], glass = /alphablend|breeze/.test(material), glows = /emissive/.test(material);
    if (/breeze/.test(material) || (unlit && !glass && !glows)) return new THREE.MeshBasicMaterial({ map, transparent: true, alphaTest: 0.02, side: THREE.DoubleSide });
    if (glass) {
      const m = new THREE.MeshStandardMaterial({ map, transparent: true, alphaTest: 0.02, roughness: 0.08, metalness: 0.1, envMapIntensity: 0.45, emissive: 0xffffff, emissiveMap: map, emissiveIntensity: unlit ? 0.42 : 0.15, side: THREE.FrontSide });
      m.userData.glass = true;
      return m;
    }
    const im = map.image, c = document.createElement("canvas"), e = document.createElement("canvas");
    c.width = e.width = im.width;
    c.height = e.height = im.height;
    const g = c.getContext("2d"), k = e.getContext("2d");
    g.drawImage(im, 0, 0);
    const px = g.getImageData(0, 0, c.width, c.height), lit = k.createImageData(c.width, c.height);
    let any = false;
    for (let i = 0; i < px.data.length; i += 4) {
      const a = px.data[i + 3], light = a > 0 && a < 255 && glows ? 1 - a / 255 : 0;
      any ||= light > 0;
      for (let j = 0; j < 3; j++) lit.data[i + j] = px.data[i + j] * light;
      lit.data[i + 3] = 255;
      px.data[i + 3] = a > 0 ? 255 : 0;
    }
    g.putImageData(px, 0, 0);
    k.putImageData(lit, 0, 0);
    const near = (canvas) => Object.assign(new THREE.CanvasTexture(canvas), { magFilter: THREE.NearestFilter, minFilter: THREE.NearestFilter });
    return new THREE.MeshStandardMaterial({ map: near(c), alphaTest: 0.5, roughness: 0.55, metalness: 0.05, envMapIntensity: 0.35, side: THREE.DoubleSide, ...(any && { emissive: 0xffffff, emissiveMap: near(e), emissiveIntensity: 1.25 }) });
  })());
}

/** One of ours: every part of it (a render controller each), its clips, its states. */
function model(type) {
  const pack = PACK.models[type];
  const { description: d, geos, clips, states, looks } = pack;
  const root = new THREE.Group(), molang = new Molang(), about = { life: 0, anim: 0, props: {}, speed: 0, dt: 1 / RATE, moved: 0 };
  molang.variableHandler = (name, _context, args) => {
    switch (name.replace(/^q\./, "query.")) {
      case "query.life_time": return about.life;
      case "query.anim_time": return about.anim;
      case "query.delta_time": return about.dt;
      case "query.property": return Number(about.props[args?.[0]] ?? 0);
      case "query.ground_speed": return about.speed;
      case "query.modified_move_speed": return Math.min(1, about.speed / 4);
      case "query.modified_distance_moved": return about.moved;
      case "query.is_alive": return about.dead ? 0 : 1;
      case "query.is_on_ground": return 1;
      case "query.all_animations_finished": return about.done ? 1 : 0;
      case "query.any_animation_finished": return about.done ? 1 : 0;
      default: return 0;
    }
  };
  const ask = (v) => (typeof v === "number" ? v : typeof v === "string" ? molang.parse(v) : v ? 1 : 0);
  for (const line of d.scripts?.initialize ?? []) molang.parse(line);
  const parts = (d.render_controllers ?? []).map((one) => {
    const [name, when] = typeof one === "string" ? [one, 1] : Object.entries(one)[0];
    const look = looks[name], pick = (text, table) => table[text.split(".")[1]] ?? Object.entries(table).find(([k]) => k.toLowerCase() === text.split(".")[1].toLowerCase())?.[1];
    const geo = geos[pick(look.geometry, d.geometry)], material = pick(Object.values(look.materials[0])[0], d.materials);
    const holder = new THREE.MeshBasicMaterial();
    if (/alphablend/.test(material)) holder.userData.glass = true;
    const made = build(geo, holder), meshes = [];
    made.root.traverse((o) => o.isMesh && meshes.push(o));
    root.add(made.root);
    const chosen = () => {
      const text = look.textures[0], arr = /^(Array\.\w+)\[(.*)\]$/i.exec(text);
      if (!arr) return pick(text, d.textures);
      const list = Object.entries(look.arrays.textures).find(([k]) => k.toLowerCase() === arr[1].toLowerCase())[1];
      return pick(list[Math.max(0, Math.floor(ask(arr[2]))) % list.length], d.textures);
    };
    let now = null, own = null;
    return () => {
      made.root.visible = ask(when) !== 0;
      const path = chosen();
      if (path !== now) {
        now = path;
        own = coat(path, material, look.ignore_lighting);
        if (look.uv_anim) {
          own = own.clone();
          own.map = PACK.tex[path].clone();
          own.map.needsUpdate = true;
          own.map.wrapS = own.map.wrapT = THREE.RepeatWrapping;
        }
        for (const m of meshes) m.material = own;
      }
      if (look.uv_anim) own.map.offset.set(ask(look.uv_anim.offset[0]), -ask(look.uv_anim.offset[1]));
      return made;
    };
  });
  // clips and states
  const at = (ch, t) => {
    if (ch === undefined) return null;
    const read = (v) => (Array.isArray(v) ? v : [v, v, v]).map(ask);
    if (typeof ch !== "object" || Array.isArray(ch)) return read(ch);
    const keys = Object.keys(ch).filter((k) => !Number.isNaN(Number(k))).map((k) => [Number(k), ch[k]]).sort((a, b) => a[0] - b[0]);
    const val = (v, side) => read(v && typeof v === "object" && !Array.isArray(v) ? v[side] ?? v.post ?? v.pre : v);
    if (!keys.length) return null;
    if (t <= keys[0][0]) return val(keys[0][1], "pre");
    for (let i = 1; i < keys.length; i++) if (t < keys[i][0]) {
      const f = (t - keys[i - 1][0]) / (keys[i][0] - keys[i - 1][0]), a = val(keys[i - 1][1], "post"), b = val(keys[i][1], "pre");
      return a.map((v, j) => v + (b[j] - v) * f);
    }
    return val(keys[keys.length - 1][1], "post");
  };
  const clocks = {}; // per clip: seconds since it began
  const play = (id, weight, sum) => {
    const clip = clips[id];
    if (!clip || weight === 0) return;
    const c = (clocks[id] ??= { t: 0 });
    c.on = true;
    const len = clip.animation_length;
    about.anim = c.t;
    if (clip.anim_time_update) c.t = ask(clip.anim_time_update);
    let u = c.t;
    if (len) {
      about.done = u >= len;
      u = clip.loop === true ? u % len : Math.min(u, len);
      if (!clip.loop && c.t > len) return;
    }
    about.anim = u;
    for (const [name, ch] of Object.entries(clip.bones ?? {})) {
      const s = (sum[name.toLowerCase()] ??= { r: [0, 0, 0], p: [0, 0, 0], s: [1, 1, 1] });
      const r = at(ch.rotation, u), q = at(ch.position, u), k = at(ch.scale, u);
      if (r) s.r = s.r.map((v, i) => v + r[i] * weight);
      if (q) s.p = s.p.map((v, i) => v + q[i] * weight);
      if (k) s.s = s.s.map((v, i) => v * (1 + (k[i] - 1) * weight));
    }
    if (!clip.anim_time_update) c.t += about.dt;
  };
  const machines = {};
  const run = (name, weight, sum) => {
    const id = d.animations[name];
    if (!id?.startsWith("controller.")) return play(id, weight, sum);
    const machine = states[id];
    if (!machine) return;
    const m = (machines[id] ??= { state: machine.initial_state ?? "default" });
    for (const one of machine.states[m.state].transitions ?? []) {
      const [to, when] = Object.entries(one)[0];
      about.done = m.done;
      if (ask(when)) {
        m.state = to;
        for (const a of machine.states[to].animations ?? []) delete clocks[d.animations[typeof a === "string" ? a : Object.keys(a)[0]]];
        break;
      }
    }
    about.done = true;
    let done = true;
    for (const a of machine.states[m.state].animations ?? []) {
      const [n, k] = typeof a === "string" ? [a, 1] : Object.entries(a)[0];
      about.done = true;
      run(n, ask(k) * weight, sum);
      done &&= about.done;
    }
    m.done = done;
  };
  let before = -1;
  root.userData.update = (t, e, speed) => {
    if (t === before) return;
    before = t;
    about.life = t;
    about.speed = speed;
    about.moved += speed / RATE;
    about.props = e?.props ?? {};
    about.dead = e?.dead;
    about.dt = 1 / RATE;
    for (const line of d.scripts?.pre_animation ?? []) molang.parse(line);
    const sum = {};
    for (const one of d.scripts?.animate ?? []) {
      const [name, when] = typeof one === "string" ? [one, 1] : Object.entries(one)[0];
      run(name, Number(ask(when)), sum);
    }
    const scale = ask(d.scripts?.scale ?? 1);
    root.scale.setScalar(scale || 1);
    for (const part of parts) part().set(sum);
  };
  return root;
}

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

window.play = async (rec, views, cine) => {
  PACK.tex = {};
  for (const [k, url] of Object.entries(PACK.textures)) PACK.tex[k] = await load(url);
  const scene = new Wintersky.Scene({ fetchTexture: (c) => PACK.textures[c.particle_texture_path], tick_rate: RATE, loop_mode: "once", parent_mode: "world", ground_collision: false });
  world.add(scene.space);
  const things = new Map(), live = [], shots = [];
  let fog = null;
  /** Where somebody starts: `watch` and `along` stay there while they run. */
  let home = null;
  const start = (id, loc, vars, follow) => {
    const file = PACK.particles[id];
    if (!file) return console.log("no particle " + id);
    const e = new Wintersky.Emitter(scene, JSON.parse(JSON.stringify(file)), { loop_mode: follow ? "auto" : "once", parent_mode: follow ? "locator" : "world" });
    e.pre_effect_expression = Object.entries(vars ?? {})
      .map(([k, v]) => (typeof v === "object" ? "" : `variable.${k.replace(/^variable\./, "")} = ${v};`))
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
  const total = Math.max(...views.map((v) => v.t));
  const byTick = (list, t) => list.filter((x) => x.t === t);
  for (let step = 0; step <= total * RATE + 0.5; step++) {
    const tick = Math.floor(step / 2), half = (step % 2) / 2, a = rec.frames[Math.min(tick, rec.frames.length - 1)], b = rec.frames[Math.min(tick + 1, rec.frames.length - 1)];
    const seen = new Set(), panes = a.list.filter((e) => e.type === "jjk:glass_pane");
    for (const e of a.list) {
      seen.add(e.id);
      const n = b.list.find((x) => x.id === e.id) ?? e;
      let th = things.get(e.id);
      if (!th) {
        const pk = PACK.models[e.type], g = new THREE.Group();
        const m = pk ? model(e.type) : standIn(e.type === "minecraft:player" || e.id === rec.player ? "player" : e.type) ?? golem();
        if (m) g.add(m);
        world.add(g);
        th = { g, m, born: step, em: [], yaw: e.yaw ?? 0 };
        things.set(e.id, th);
        for (const fx of pk?.effects ?? []) th.em.push(start(fx.id, null, null, { group: g, off: fx.at, script: fx.script }));
      }
      const speed = Math.hypot(n.x - e.x, n.z - e.z) * 20;
      th.speed = speed > 200 ? 0 : speed;
      th.g.position.set(e.x + (n.x - e.x) * half, e.y + (n.y - e.y) * half, e.z + (n.z - e.z) * half);
      th.yaw += ((((n.yaw ?? 0) - th.yaw + 540) % 360) - 180) * (e.type.startsWith("jjk:") && th.em.length ? 1 : 0.6);
      if (step === th.born) th.yaw = e.yaw ?? 0;
      th.g.rotation.y = -th.yaw * D;
      th.at = e;
      const still = panes.some((p) => p.id !== e.id && Math.hypot(p.x - e.x, p.y - e.y, p.z - e.z) < 0.35);
      // whoever is frozen plays animation.jjk.projection.flat
      if (still) {
        const pane = panes.find((p) => Math.hypot(p.x - e.x, p.y - e.y, p.z - e.z) < 0.35);
        if (!e.type.startsWith("jjk:glass")) (th.g.rotation.y = -(pane.yaw ?? 0) * D), th.g.scale.set(1, 1, 0.12);
      } else {
        th.g.scale.set(1, 1, 1);
        th.m?.userData.update?.((step - th.born) / RATE, e, th.speed);
      }
      if (/glass_pane/.test(e.type)) th.g.scale.set(1, 1, 1), th.m?.userData.update?.((step - th.born) / RATE, e, 0);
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
        const [, , verb, x] = c.c.split(" ");
        fog = verb === "push" ? PACK.fogs[x] : null;
      }
    }
    for (const e of live) e?.tick();
    if (!home) {
      const me = things.get(rec.player), yaw = (me.at.yaw ?? 0) * D, f = { x: -Math.sin(yaw), z: Math.cos(yaw) };
      home = { p: me.g.position.clone(), f, s: { x: -f.z, z: f.x } };
    }
    for (const v of views)
      if (Math.round(v.t * RATE) === step) {
        const me = things.get(rec.player), p = me.g.position, yaw = me.yaw * D, f = { x: -Math.sin(yaw), z: Math.cos(yaw) }, s = { x: -f.z, z: f.x }; // s = to the right hand
        me.g.visible = v.cam !== "first";
        const from = ({ p, f, s }) => (ahead, right, h, la, lr, lh) => {
          camera.position.set(p.x + f.x * ahead + s.x * right, p.y + h, p.z + f.z * ahead + s.z * right);
          camera.lookAt(p.x + f.x * la + s.x * lr, p.y + lh, p.z + f.z * la + s.z * lr);
        };
        const fixed = from(home), put = from({ p, f, s });
        camera.fov = v.cam === "near" ? 44 : { close: 46, wide: 52 }[v.cam] ?? 70;
        if (v.cam === "cine") {
          // keys [seconds, ahead, right, high, look ahead, look right, look high, fov, follow]
          const keys = cine, i = Math.max(1, keys.findIndex(([t]) => t >= v.t)), A = keys[Math.min(i, keys.length - 1) - 1] ?? keys[0], B = keys[Math.min(i, keys.length - 1)];
          let k = B[0] === A[0] ? 1 : Math.min(1, Math.max(0, (v.t - A[0]) / (B[0] - A[0])));
          k = k * k * (3 - 2 * k);
          const q = A.map((x, j) => x + ((B[j] ?? 0) - x) * k);
          camera.fov = q[7];
          fixed(q[1], q[2], q[3], q[4], q[5], q[6]);
        } else if (v.cam === "watch") fixed(6, 8, 2.4, 6, 0, 1.2);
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
        camera.updateProjectionMatrix();
        camera.updateMatrixWorld();
        const inside = fog && v.cam !== "out";
        world.fog = inside ? new THREE.Fog(fog.color, fog.start, fog.end) : new THREE.Fog("#c3d3e6", 60, 190);
        world.background = inside ? new THREE.Color(fog.color) : null;
        dome.visible = !inside;
        ambient.intensity = inside ? 0.3 : 0.42;
        sun.intensity = inside ? 0.38 : 0.72;
        sun.color.set(inside ? "#bcd4ff" : "#ffe6c0");
        grade.uniforms.warm.value = inside ? 0 : 1;
        sun.target.position.copy(p);
        sun.position.copy(p).addScaledVector(sunWay, 60);
        dome.position.copy(camera.position);
        const spot = camera.position.clone().addScaledVector(sunWay, 100).project(camera), before = camera.getWorldDirection(new THREE.Vector3()).dot(sunWay);
        grade.uniforms.sun.value.set(spot.x / 2 + 0.5, spot.y / 2 + 0.5);
        grade.uniforms.rays.value = inside ? 0 : Math.max(0, before);
        await new Promise((r) => setTimeout(r, 8));
        scene.updateFacingRotation(camera);
        composer.render();
        shots.push(renderer.domElement.toDataURL("image/png"));
      }
    if (step % 40 === 0) await new Promise((r) => setTimeout(r, 0));
  }
  return shots;
};
window.ready = true;

"""Model, texture and animation builder for Bedrock entities.

A model is described once: bones, cubes and a painter for every cube. The builder paints each face, packs the faces into one
atlas (identical faces share their pixels) and writes geometry and texture together, so they can never disagree.

Space: 16 units = 1 block. The face of a creature looks to -z. Its right hand is at -x (as in Mojang's own files).
Face pictures are painted as seen from outside. For `up`, the top of the picture is the creature's back.
Alpha (entity_emissive_alpha): 255 = lit by the world, 1..254 = glows by itself (lower glows more), 0 = cut out.
"""
from __future__ import annotations

import json
import math
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
RP = ROOT / "RP"
BP = ROOT / "BP"
FACES = ("north", "south", "east", "west", "up", "down")


def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def col(c, a=None):
    """'#rrggbb', '#rrggbbaa' or a tuple -> (r, g, b, a)."""
    if isinstance(c, str):
        c = c.lstrip("#")
        v = [int(c[i:i + 2], 16) for i in range(0, len(c), 2)]
        if len(v) == 3:
            v.append(255)
        c = tuple(v)
    c = tuple(int(x) for x in c)
    if len(c) == 3:
        c += (255,)
    return c if a is None else c[:3] + (int(a),)


def mix(a, b, t):
    a, b = col(a), col(b)
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(4))


def rng(*key):
    """A random generator that depends only on its key: every build gives the same bytes."""
    return np.random.default_rng(zlib.crc32("|".join(map(str, key)).encode()))


class Mat:
    """A material: a ramp of tones from dark to light, hue-shifted by hand. mat[3] is its middle."""

    def __init__(self, ramp: str, alpha: int = 255):
        self.tones = [col(c, alpha) for c in ramp.split()]

    def __getitem__(self, i):
        return self.tones[max(0, min(len(self.tones) - 1, int(i)))]

    def __len__(self):
        return len(self.tones)

    def glow(self, alpha):
        m = Mat("#000000")
        m.tones = [t[:3] + (alpha,) for t in self.tones]
        return m


# ---------------------------------------------------------------- tiny fonts (own pixels)
F35 = {
    "A": "010 101 111 101 101", "B": "110 101 110 101 110", "C": "011 100 100 100 011", "D": "110 101 101 101 110", "E": "111 100 110 100 111",
    "F": "111 100 110 100 100", "G": "011 100 101 101 011", "H": "101 101 111 101 101", "I": "111 010 010 010 111", "J": "001 001 001 101 010",
    "K": "101 101 110 101 101", "L": "100 100 100 100 111", "M": "101 111 111 101 101", "N": "110 101 101 101 101", "O": "010 101 101 101 010",
    "P": "110 101 110 100 100", "Q": "010 101 101 110 011", "R": "110 101 110 101 101", "S": "011 100 010 001 110", "T": "111 010 010 010 010",
    "U": "101 101 101 101 111", "V": "101 101 101 101 010", "W": "101 101 111 111 101", "X": "101 101 010 101 101", "Y": "101 101 010 010 010",
    "Z": "111 001 010 100 111", "0": "111 101 101 101 111", "1": "010 110 010 010 111", "2": "110 001 010 100 111", "3": "110 001 010 001 110",
    "4": "101 101 111 001 001", "5": "111 100 110 001 110", "6": "011 100 111 101 111", "7": "111 001 010 010 010", "8": "111 101 111 101 111",
    "9": "111 101 111 001 110", " ": "000 000 000 000 000", "!": "010 010 010 000 010", "?": "110 001 010 000 010", "-": "000 000 111 000 000",
    "%": "101 001 010 100 101", "+": "000 010 111 010 000", ".": "000 000 000 000 010", ":": "000 010 000 010 000", "/": "001 001 010 100 100",
}


class C:
    """A small canvas with pixel tools."""

    def __init__(self, w, h, fill=(0, 0, 0, 0)):
        self.w, self.h = int(w), int(h)
        self.a = np.zeros((self.h, self.w, 4), np.uint8)
        self.a[:, :] = col(fill)

    @staticmethod
    def of(arr):
        c = C(arr.shape[1], arr.shape[0])
        c.a = arr.astype(np.uint8).copy()
        return c

    def copy(self):
        return C.of(self.a)

    def px(self, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x] = col(c)
        return self

    def rect(self, x, y, w, h, c):
        x0, y0, x1, y1 = max(0, int(x)), max(0, int(y)), min(self.w, int(x + w)), min(self.h, int(y + h))
        if x1 > x0 and y1 > y0:
            self.a[y0:y1, x0:x1] = col(c)
        return self

    def frame(self, x, y, w, h, c):
        return self.rect(x, y, w, 1, c).rect(x, y + h - 1, w, 1, c).rect(x, y, 1, h, c).rect(x + w - 1, y, 1, h, c)

    def bevel(self, x, y, w, h, light, dark):
        return self.rect(x, y, w, 1, light).rect(x, y, 1, h, light).rect(x, y + h - 1, w, 1, dark).rect(x + w - 1, y, 1, h, dark)

    def line(self, x0, y0, x1, y1, c):
        n = int(max(abs(x1 - x0), abs(y1 - y0), 1))
        for i in range(n + 1):
            self.px(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), c)
        return self

    def disc(self, cx, cy, r, c, squash=1.0):
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        self.a[((xx - cx) ** 2 + ((yy - cy) / squash) ** 2) <= r * r] = col(c)
        return self

    def ring(self, cx, cy, r0, r1, c, squash=1.0):
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        d = np.sqrt((xx - cx) ** 2 + ((yy - cy) / squash) ** 2)
        self.a[(d >= r0) & (d <= r1)] = col(c)
        return self

    def paste(self, src, x, y):
        s = src.a if isinstance(src, C) else src
        for j in range(s.shape[0]):
            for i in range(s.shape[1]):
                if s[j, i, 3] and 0 <= x + i < self.w and 0 <= y + j < self.h:
                    self.a[y + j, x + i] = s[j, i]
        return self

    def art(self, rows, legend, x=0, y=0):
        """Pixels from rows of letters. '.' and ' ' keep what is there."""
        rows = rows.strip("\n").split("\n") if isinstance(rows, str) else rows
        for j, r in enumerate(rows):
            for i, ch in enumerate(r.strip() if not r.startswith(" ") else r):
                if ch not in ". ":
                    self.px(x + i, y + j, legend[ch])
        return self

    def text(self, x, y, s, c, scale=1, gap=1):
        for ch in s.upper():
            g = F35.get(ch, F35["?"]).split()
            for j, r in enumerate(g):
                for i, b in enumerate(r):
                    if b == "1":
                        self.rect(x + i * scale, y + j * scale, scale, scale, c)
            x += (3 + gap) * scale
        return self

    @staticmethod
    def text_w(s, scale=1, gap=1):
        return (len(s) * (3 + gap) - gap) * scale

    def ctext(self, y, s, c, scale=1, gap=1):
        return self.text((self.w - C.text_w(s, scale, gap)) // 2, y, s, c, scale, gap)

    def flipx(self):
        return C.of(self.a[:, ::-1])

    def flipy(self):
        return C.of(self.a[::-1])

    def rot180(self):
        return C.of(self.a[::-1, ::-1])

    def rot90(self, k=1):
        return C.of(np.rot90(self.a, k))

    def up(self, k):
        return C.of(np.kron(self.a, np.ones((k, k, 1), np.uint8)))


def blobs(w, h, key, scale=3, amount=0.28):
    """-1 / 0 / +1 in soft patches, never single-pixel noise: worn paint, stone, cloth."""
    r = rng("blobs", key, w, h)
    gw, gh = max(2, math.ceil(w / scale) + 2), max(2, math.ceil(h / scale) + 2)
    g = r.random((gh, gw))
    yy, xx = np.mgrid[0:h, 0:w]
    fx, fy = xx / scale + r.random(), yy / scale + r.random()
    x0, y0 = fx.astype(int) % (gw - 1), fy.astype(int) % (gh - 1)
    tx, ty = fx - np.floor(fx), fy - np.floor(fy)
    v = (g[y0, x0] * (1 - tx) + g[y0, x0 + 1] * tx) * (1 - ty) + (g[y0 + 1, x0] * (1 - tx) + g[y0 + 1, x0 + 1] * tx) * ty
    lo, hi = np.quantile(v, amount), np.quantile(v, 1 - amount)
    return np.where(v < lo, -1, np.where(v > hi, 1, 0)).astype(int)


FACE_LIGHT = {"up": 1, "north": 0, "south": 0, "east": 0, "west": 0, "down": -2}


def surface(w, h, mat, face="north", level=3, key="s", top=0.6, bottom=-0.9, grain=0.24, scale=3, edge=True):
    """One painted face: light from above, soft patches, a lit top edge and a dark foot."""
    w, h = int(w), int(h)
    c = C(w, h)
    lv = level + FACE_LIGHT[face]
    n = blobs(w, h, (key, face), scale, grain) if grain else np.zeros((h, w), int)
    for y in range(h):
        t = y / max(1, h - 1)
        g = (top + (bottom - top) * t) if face not in ("up", "down") else 0
        for x in range(w):
            step = g + 0.55 * n[y, x]
            # ordered dither keeps the ramp steps from turning into hard bands
            d = ((x * 2 + y * 3) % 5) / 5 - 0.4
            c.a[y, x] = mat[math.floor(lv + step + 0.5 + d * 0.35)]
    if edge and w > 2 and h > 2 and face != "down":
        for x in range(w):
            if (x * 7 + len(str(key))) % 11:
                c.a[0, x] = mat[lv + 1 + (1 if face == "up" else 0)]
        c.a[h - 1, :] = mat[lv - 1]
        if face != "up":
            c.a[1:h - 1, w - 1] = mat[lv - 1]
    return c


def paint(mat, level=3, key="s", **kw):
    """A painter that covers every face with one material."""
    return lambda face, w, h: surface(w, h, mat, face, level, key, **kw)


def flat(c):
    return lambda face, w, h: C(w, h, c)


def faces(default, **by_face):
    """A painter with exceptions: faces(steel, north=front_painter). None leaves the face out."""
    def f(face, w, h):
        p = by_face.get(face, default)
        return None if p is None else p(face, w, h)
    return f


class Model:
    def __init__(self, name, size=128, density=1, bounds=(3, 3), bounds_offset=(0, 1, 0)):
        self.name, self.size, self.density = name, size, density
        self.bones, self.order, self.items = {}, [], []
        self.bounds, self.bounds_offset = bounds, bounds_offset

    def bone(self, name, pivot=(0, 0, 0), parent=None, rot=None, locators=None):
        assert name not in self.bones, name
        b = {"name": name, "pivot": list(pivot)}
        if parent:
            assert parent in self.bones, parent
            b["parent"] = parent
        if rot:
            b["rotation"] = list(rot)
        if locators:
            b["locators"] = locators
        self.bones[name] = b
        self.order.append(name)
        return name

    def cube(self, bone, origin, size, painter, rot=None, pivot=None, inflate=0, density=None, only=None, mirror=False):
        """`only` limits the faces. mirror flips every picture left to right (for the other arm, leg, wing)."""
        d = density or self.density
        w, h, z = size
        dims = {"north": (w, h), "south": (w, h), "east": (z, h), "west": (z, h), "up": (w, z), "down": (w, z)}
        pics = {}
        for face, (fw, fh) in dims.items():
            if fw == 0 or fh == 0 or (only and face not in only):
                continue
            src = {"east": "west", "west": "east"}.get(face, face) if mirror else face
            pic = painter(src, max(1, round(fw * d)), max(1, round(fh * d)))
            if pic is None:
                continue
            a = pic.a if isinstance(pic, C) else pic
            if not a[..., 3].any():
                continue
            pics[face] = a[:, ::-1] if mirror else a
        cube = {"origin": [round(v, 4) for v in origin], "size": [round(v, 4) for v in size]}
        if inflate:
            cube["inflate"] = inflate
        if rot:
            cube["rotation"] = list(rot)
            cube["pivot"] = list(pivot if pivot is not None else [origin[i] + size[i] / 2 for i in range(3)])
        self.items.append((bone, cube, pics))
        return cube

    # ------------------------------------------------------------ output
    def _pack(self, want):
        uniq = {}
        for _, _, pics in self.items:
            for a in pics.values():
                uniq.setdefault((a.shape, a.tobytes()), a)
        rects = sorted(uniq.items(), key=lambda kv: (-kv[1].shape[0], -kv[1].shape[1], kv[0][1][:64]))
        W = H = want
        while True:
            pos, shelves, ok = {}, [], True  # shelves: [y, height, x]
            for k, a in rects:
                h, w = a.shape[:2]
                for s in shelves:
                    if s[1] >= h and s[2] + w <= W and s[1] <= h * 1.6 + 2:
                        pos[k] = (s[2], s[0])
                        s[2] += w
                        break
                else:
                    y = shelves[-1][0] + shelves[-1][1] if shelves else 0
                    if y + h > H or w > W:
                        ok = False
                        break
                    shelves.append([y, h, w])
                    pos[k] = (0, y)
            if ok:
                return W, H, pos, uniq
            if H <= W:
                H *= 2
            else:
                W *= 2
            assert W <= 1024, f"{self.name}: texture too big"

    def build(self, geo_id=None):
        W, H, pos, uniq = self._pack(64 if self.size < 64 else self.size // 2 if self.size >= 128 else self.size)
        atlas = np.zeros((H, W, 4), np.uint8)
        for k, a in uniq.items():
            x, y = pos[k]
            atlas[y:y + a.shape[0], x:x + a.shape[1]] = a
        bones = {n: dict(self.bones[n]) for n in self.order}
        for bone, cube, pics in self.items:
            uv = {}
            for face, a in pics.items():
                x, y = pos[(a.shape, a.tobytes())]
                uv[face] = {"uv": [x, y], "uv_size": [a.shape[1], a.shape[0]]}
            if uv:
                bones[bone].setdefault("cubes", []).append({**cube, "uv": uv})
        geo = {"format_version": "1.12.0", "minecraft:geometry": [{
            "description": {"identifier": geo_id or f"geometry.gs.{self.name}", "texture_width": W, "texture_height": H,
                            "visible_bounds_width": self.bounds[0], "visible_bounds_height": self.bounds[1],
                            "visible_bounds_offset": list(self.bounds_offset)},
            "bones": list(bones.values())}]}
        return geo, atlas

    def save(self, texture=None, folder="entity"):
        geo, atlas = self.build()
        write_json(RP / "models" / "entity" / f"{self.name}.geo.json", geo)
        save_png(atlas, RP / "textures" / folder / f"{texture or self.name}.png")
        cubes = sum(len(b.get("cubes", [])) for b in geo["minecraft:geometry"][0]["bones"])
        print(f"  {self.name}: {len(self.order)} bones, {cubes} cubes, texture {atlas.shape[1]}x{atlas.shape[0]}")
        return geo, atlas


def variants(make, keys, name, folder="entity", quiet=False):
    """One geometry, several skins. make(key) builds the same cubes with other pictures; faces share pixels only when they
    match in every skin. Writes textures/<folder>/<name>_<key>.png (a key of None writes <name>.png)."""
    ms = {k: make(k) for k in keys}
    first = ms[keys[0]]
    joint = Model(name, first.size, bounds=first.bounds, bounds_offset=first.bounds_offset)
    joint.bones, joint.order = first.bones, first.order
    for i, (bone, cube, pics) in enumerate(first.items):
        stack = {}
        for f in pics:
            stack[f] = np.concatenate([ms[k].items[i][2][f][None] for k in keys])
        joint.items.append((bone, cube, stack))
    sizes = {}
    for _, _, st in joint.items:
        for a in st.values():
            sizes.setdefault((a.shape[1:3], a.tobytes()), a)

    class P(Model):
        pass
    probe = P(name, first.size)
    probe.items = []
    ids = {}
    for n, ((sh, by), a) in enumerate(sizes.items()):  # a stand-in picture per stack, unique by its number
        img = np.zeros((sh[0], sh[1], 4), np.uint8)
        img.reshape(-1)[:4] = [n & 255, n >> 8 & 255, n >> 16 & 255, 255]
        ids[by, sh] = img
        probe.items.append(("x", {}, {"north": img}))
    W, H, pos, _ = probe._pack(64 if first.size < 64 else first.size // 2 if first.size >= 128 else first.size)
    bones = {n: dict(joint.bones[n]) for n in joint.order}
    atl = {k: np.zeros((H, W, 4), np.uint8) for k in keys}
    for bone, cube, st in joint.items:
        uv = {}
        for f, a in st.items():
            img = ids[a.tobytes(), a.shape[1:3]]
            x, y = pos[(img.shape, img.tobytes())]
            uv[f] = {"uv": [x, y], "uv_size": [a.shape[2], a.shape[1]]}
            for j, k in enumerate(keys):
                atl[k][y:y + a.shape[1], x:x + a.shape[2]] = a[j]
        if uv:
            bones[bone].setdefault("cubes", []).append({**cube, "uv": uv})
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.gs.{name}", "texture_width": W, "texture_height": H,
                        "visible_bounds_width": first.bounds[0], "visible_bounds_height": first.bounds[1],
                        "visible_bounds_offset": list(first.bounds_offset)}, "bones": list(bones.values())}]}
    write_json(RP / "models" / "entity" / f"{name}.geo.json", geo)
    for k in keys:
        save_png(atl[k], RP / "textures" / folder / (f"{name}.png" if k is None else f"{name}_{k}.png"))
    if not quiet:
        cubes = sum(len(b.get("cubes", [])) for b in bones.values())
        print(f"  {name}: {len(bones)} bones, {cubes} cubes, {len(keys)} skins {W}x{H}")
    return geo, atl


def save_png(a, path: Path):
    a = a.a if isinstance(a, C) else a
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(a, "RGBA").save(path, optimize=True)


# ---------------------------------------------------------------- animation
def _ease(kind, t):
    c1 = 1.70158
    if kind == "linear":
        return t
    if kind == "in":
        return t * t * t
    if kind == "out":
        return 1 - (1 - t) ** 3
    if kind == "inout":
        return 4 * t * t * t if t < .5 else 1 - (-2 * t + 2) ** 3 / 2
    if kind == "sine":
        return 0.5 - math.cos(math.pi * t) / 2
    if kind == "in5":
        return t ** 5
    if kind == "out5":
        return 1 - (1 - t) ** 5
    if kind == "back":
        return 1 + (c1 + 1) * (t - 1) ** 3 + c1 * (t - 1) ** 2
    if kind == "inback":
        return (c1 + 1) * t ** 3 - c1 * t * t
    if kind == "elastic":
        return 0 if t == 0 else 1 if t == 1 else 2 ** (-10 * t) * math.sin((t * 10 - 0.75) * 2 * math.pi / 3) + 1
    if kind == "bounce":
        n, d = 7.5625, 2.75
        if t < 1 / d:
            return n * t * t
        if t < 2 / d:
            t -= 1.5 / d
            return n * t * t + .75
        if t < 2.5 / d:
            t -= 2.25 / d
            return n * t * t + .9375
        t -= 2.625 / d
        return n * t * t + .984375
    raise ValueError(kind)


class Anim:
    """Keyframes with real easing. Curves are baked to 24 keys a second; straight and smooth parts stay single keys."""

    FPS = 24

    def __init__(self, name, length, loop=False, hold=False):
        self.name, self.length = name, length
        self.loop = "hold_on_last_frame" if hold else loop
        self.bones, self.extra = {}, {}

    def _track(self, bone, channel, keys):
        out = {}
        last = None
        if len(keys) == 1 and isinstance(keys[0], (int, float)):  # a constant
            keys = ((0, keys[0]),)
        for k in keys:
            t, v = k[0], k[1]
            kind = k[2] if len(k) > 2 else "linear"
            v = [v] * 3 if isinstance(v, (int, float, str)) else list(v)
            if last is not None and kind == "step":
                out[max(last[0] + 0.0001, t - 0.0005)] = last[1]
            elif last is not None and kind not in ("linear",) and not any(isinstance(x, str) for x in v + last[1]):
                n = max(1, round((t - last[0]) * self.FPS))
                for i in range(1, n):
                    e = _ease(kind, i / n)
                    out[last[0] + (t - last[0]) * i / n] = [last[1][j] + (v[j] - last[1][j]) * e for j in range(3)]
            out[t] = v
            last = (t, v)
        fmt = {f"{round(t, 4):g}" if t else "0.0": [round(x, 3) if not isinstance(x, str) else x for x in v] for t, v in sorted(out.items())}
        fmt = {(k if "." in k else k + ".0"): v for k, v in fmt.items()}
        self.bones.setdefault(bone, {})[channel] = fmt if len(fmt) > 1 else next(iter(fmt.values()))
        return self

    def rot(self, bone, *keys):
        return self._track(bone, "rotation", keys)

    def pos(self, bone, *keys):
        return self._track(bone, "position", keys)

    def scale(self, bone, *keys):
        return self._track(bone, "scale", keys)

    def expr(self, bone, rotation=None, position=None, scale=None):
        b = self.bones.setdefault(bone, {})
        for k, v in (("rotation", rotation), ("position", position), ("scale", scale)):
            if v is not None:
                b[k] = v
        return self

    def sound(self, t, effect):
        self.extra.setdefault("sound_effects", {})[f"{t:.2f}"] = {"effect": effect}
        return self

    def particle(self, t, effect, locator=None):
        p = {"effect": effect}
        if locator:
            p["locator"] = locator
        self.extra.setdefault("particle_effects", {}).setdefault(f"{t:.2f}", []).append(p)
        return self

    def json(self):
        d = {"animation_length": self.length, "bones": self.bones, **self.extra}
        if self.loop:
            d["loop"] = self.loop
        return d


def save_anims(file, *anims):
    write_json(RP / "animations" / f"{file}.animation.json", {"format_version": "1.10.0", "animations": {a.name: a.json() for a in anims}})

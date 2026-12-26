#!/usr/bin/env python3
"""Shows our models the way the game would: texture, bone poses, glow, light, distance. Nothing here goes into the pack.

    python3 dev/tools/preview.py lurker                                   the stance from four sides
    python3 dev/tools/preview.py lurker idle@0,1.5,3.2 claw_l@0:0.8:7     moments of two animations (a:b:n = n moments from a to b)
    python3 dev/tools/preview.py lurker crawl+look@0.3 --set q.target_y_rotation=40 --view three,front,eye8 --night
    python3 dev/tools/preview.py mimic idle@1 --hide villager,robe --zoom 1.6 --size 420 --out /some/where.png

Clips are named without the prefix `animation.jjk.<model>.`; several joined with + are added up, as the game does. `@` gives the clip's own time
(what anim_time_update would return). Views: front back left right top three (from the front, a little above) low (from below) eye3 eye8 eye16 (what a
player sees from that many blocks away), or yaw/pitch/blocks such as 30/15/4. --night = cave light: only the glow stands out. --set gives Molang
values (v.x, q.x). --only / --hide take bone names with everything below them. --texture, --model and --anims take paths for anything unusual.
--sheet prints the texture itself, enlarged. Without --out the picture goes to dev/out/<model>.png (not in git).
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from creature_kit import flipx, turn, unit  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RP = ROOT / "JJK_RP"

# ================================================================ a small Molang


class Molang:
    """Enough Molang for animations: numbers, math.*, q./v., ?:, ??, comparisons, && || !. Angles are in degrees."""
    MATH = {
        "sin": lambda a: math.sin(math.radians(a)), "cos": lambda a: math.cos(math.radians(a)), "abs": abs, "floor": math.floor, "ceil": math.ceil, "round": round, "sqrt": lambda a: math.sqrt(max(0, a)),
        "exp": math.exp, "ln": math.log, "pow": math.pow, "mod": math.fmod, "min": min, "max": max, "clamp": lambda v, a, b: max(a, min(b, v)), "lerp": lambda a, b, u: a + (b - a) * u,
        "random": lambda a=0, b=1: (a + b) / 2, "trunc": math.trunc, "asin": lambda a: math.degrees(math.asin(a)), "acos": lambda a: math.degrees(math.acos(a)), "atan": lambda a: math.degrees(math.atan(a)),
        "atan2": lambda a, b: math.degrees(math.atan2(a, b)), "hermite_blend": lambda t: 3 * t * t - 2 * t ** 3, "lerprotate": lambda a, b, u: a + ((b - a + 180) % 360 - 180) * u, "min_angle": lambda a: (a + 180) % 360 - 180,
    }
    LONG = {"q": "query", "v": "variable", "t": "temp", "c": "context"}

    def __init__(self, values):
        self.values = {self.full(k): float(v) for k, v in values.items()}
        self.missing = set()

    def full(self, name):
        head, _, rest = name.lower().partition(".")
        return f"{self.LONG.get(head, head)}.{rest}"

    def __call__(self, text):
        if isinstance(text, (int, float)):
            return float(text)
        self.toks = re.findall(r"\d+\.?\d*(?:e-?\d+)?f?|\.\d+|'[^']*'|[A-Za-z_][\w.:]*|\?\?|&&|\|\||[<>=!]=|[-+*/()?:,<>!=;]", text)
        self.i = 0
        value = self.ternary()
        assert self.i >= len(self.toks), f"left over in Molang: {text!r} at {self.toks[self.i:]}"
        return float(value)

    def peek(self):
        return self.toks[self.i] if self.i < len(self.toks) else None

    def take(self, want=None):
        tok = self.peek()
        assert tok is not None and (want is None or tok == want), f"Molang: wanted {want}, got {tok} in {' '.join(self.toks)}"
        self.i += 1
        return tok

    def ternary(self):
        a = self.binary(0)
        if self.peek() == "?":
            self.take()
            b = self.ternary()
            c = 0.0
            if self.peek() == ":":
                self.take()
                c = self.ternary()
            return b if a else c
        return a

    LEVELS = [("??",), ("||",), ("&&",), ("==", "!="), ("<", ">", "<=", ">="), ("+", "-"), ("*", "/")]

    def binary(self, level):
        if level == len(self.LEVELS):
            return self.unary()
        a = self.binary(level + 1)
        while self.peek() in self.LEVELS[level]:
            op = self.take()
            b = self.binary(level + 1)
            a = {"??": lambda: b if a is None else a, "||": lambda: float(bool(a) or bool(b)), "&&": lambda: float(bool(a) and bool(b)), "==": lambda: float(a == b), "!=": lambda: float(a != b), "<": lambda: float(a < b),
                 ">": lambda: float(a > b), "<=": lambda: float(a <= b), ">=": lambda: float(a >= b), "+": lambda: a + b, "-": lambda: a - b, "*": lambda: a * b, "/": lambda: a / b if b else 0.0}[op]()
        return a

    def unary(self):
        tok = self.take()
        if tok == "-":
            return -self.unary()
        if tok == "+":
            return self.unary()
        if tok == "!":
            return float(not self.unary())
        if tok == "(":
            v = self.ternary()
            self.take(")")
            return v
        if tok[0].isdigit() or tok[0] == ".":
            return float(tok.rstrip("f"))
        if tok[0] == "'":
            return tok
        args = []
        if self.peek() == "(":
            self.take()
            while self.peek() != ")":
                args.append(self.ternary())
                if self.peek() == ",":
                    self.take()
            self.take(")")
        name = self.full(tok)
        if name.startswith("math."):
            return math.pi if name == "math.pi" else float(self.MATH[name[5:]](*args))
        if args and name not in self.values:  # e.g. query.property('jjk:mood')
            name = f"{name}({args[0]})"
        if name not in self.values:
            if self.peek() == "??":
                return None
            self.missing.add(name)
        return self.values.get(name, 0.0)


# ================================================================ model, pose


GAME = "(the game)"  # what the game does to the whole body, on top of our bones


class Model:
    def __init__(self, path, texture, which=None):
        geos = json.loads(Path(path).read_text())["minecraft:geometry"]
        geo = next(g for g in geos if which in (None, g["description"]["identifier"]))
        self.bones = {b["name"]: b for b in geo["bones"]}
        self.size = geo["description"]["texture_width"], geo["description"]["texture_height"]
        self.texture = np.array(Image.open(texture).convert("RGBA"))
        self.order = []
        for name in self.bones:
            line = []
            while name and name not in self.order:
                line.append(name)
                name = self.bones[name].get("parent")
            self.order += reversed(line)

    def below(self, names):
        """These bones and all that hang on them."""
        out = set()
        for name in self.order:
            if name in names or self.bones[name].get("parent") in out:
                out.add(name)
        return out

    def world(self, deltas):
        """{bone: (matrix, offset)} in the world frame, for {bone: {rotation, position, scale}} on top of the stance."""
        out = {}
        whole = turn(deltas[GAME]["rotation"]) if GAME in deltas else np.eye(3)
        for name in self.order:
            b, d = self.bones[name], deltas.get(name, {})
            A, o = out.get(b.get("parent"), (whole, np.zeros(3)))
            pv = flipx(b.get("pivot", (0, 0, 0)))
            m = turn(np.array(b.get("rotation", (0, 0, 0)), float) + d.get("rotation", 0)) @ np.diag(np.broadcast_to(np.array(d.get("scale", 1.0), float), 3))
            out[name] = (A @ m, A @ (pv + flipx(d.get("position", (0, 0, 0))) - m @ pv) + o)
        return out

    def quads(self, deltas, shown):
        """Every visible face as (four corners in the world, four texture corners)."""
        world = self.world(deltas)
        for name in self.order:
            if name not in shown:
                continue
            A, o = world[name]
            for c in self.bones[name].get("cubes", []):
                grow = c.get("inflate", 0)
                (x, y, z), (w, h, d) = c["origin"], c["size"]
                lo, hi = np.array((x - grow, y - grow, z - grow), float), np.array((x + w + grow, y + h + grow, z + d + grow), float)
                M, shift = np.eye(3), np.zeros(3)
                if "rotation" in c:
                    pv = flipx(c.get("pivot", (0, 0, 0)))
                    M = turn(c["rotation"])
                    shift = pv - M @ pv
                for face, uv in faces(c, w, h, d).items():
                    pts = [A @ (M @ flipx(p) + shift) + o for p in corners(face, lo, hi)]
                    yield np.array(pts) / 16, uv


def corners(face, lo, hi):
    """Top left, top right, bottom right, bottom left of a face as its viewer sees it, in file coordinates (the creature's left is +x, front is -z)."""
    (x, y, z), (X, Y, Z) = lo, hi
    return {
        "north": ((x, Y, z), (X, Y, z), (X, y, z), (x, y, z)), "south": ((X, Y, Z), (x, Y, Z), (x, y, Z), (X, y, Z)),
        "east": ((x, Y, Z), (x, Y, z), (x, y, z), (x, y, Z)), "west": ((X, Y, z), (X, Y, Z), (X, y, Z), (X, y, z)),
        "up": ((x, Y, Z), (X, Y, Z), (X, Y, z), (x, Y, z)), "down": ((x, y, z), (X, y, z), (X, y, Z), (x, y, Z)),
    }[face]


def faces(c, w, h, d):
    """{face: (u, v, width, height)} of a cube, from per-face or box mapping."""
    uv = c["uv"]
    if isinstance(uv, dict):
        out = {}
        for face, f in uv.items():
            size = {"north": (w, h), "south": (w, h), "east": (d, h), "west": (d, h), "up": (w, d), "down": (w, d)}[face]
            out[face] = (*f["uv"], *f.get("uv_size", size))
        return out
    u, v = uv
    out = {"up": (u + d, v, w, d), "down": (u + d + w, v, w, d), "east": (u, v + d, d, h), "north": (u + d, v + d, w, h), "west": (u + d + w, v + d, d, h), "south": (u + 2 * d + w, v + d, w, h)}
    if c.get("mirror"):
        out["east"], out["west"] = out["west"], out["east"]
        out = {k: (a + p, b, -p, q) for k, (a, b, p, q) in out.items()}
    return {k: f for k, f in out.items() if f[2] and f[3]}


def sample(channel, t, molang):
    """Value of one animation channel at time t."""
    def value(v):
        v = v.get("post", v.get("pre")) if isinstance(v, dict) else v
        v = v if isinstance(v, list) else [v] * 3
        return np.array([molang(x) for x in v], float)
    if not isinstance(channel, dict):
        return value(channel)
    keys = sorted((float(k), v) for k, v in channel.items())
    if t <= keys[0][0]:
        return value(keys[0][1])
    for i, ((t0, a), (t1, b)) in enumerate(zip(keys, keys[1:])):
        if t <= t1:
            u = (t - t0) / (t1 - t0)
            before = b.get("pre", b.get("post")) if isinstance(b, dict) else b
            p, q = value(a), value(before)
            if any(isinstance(k, dict) and k.get("lerp_mode") == "catmullrom" for k in (a, b)):
                o = value(keys[max(0, i - 1)][1])
                r = value(keys[min(len(keys) - 1, i + 2)][1])
                return 0.5 * (2 * p + (q - o) * u + (2 * o - 5 * p + 4 * q - r) * u * u + (3 * p - o - 3 * q + r) * u ** 3)
            return p * (1 - u) + q * u
    return value(keys[-1][1])


def pose(clips, names, t, molang):
    """Sum of several clips at time t, as {bone: {rotation, position, scale}}. During `die` the game tips the body over; the clip has to turn it back."""
    out = {}
    if any(name.rpartition(".")[2] == "die" for name in names):
        out[GAME] = {"rotation": np.array((0, 0, 90 * min(math.sqrt(max(0, t * 20 - 0.5) / 20 * 1.6), 1)))}
    for name in names:
        clip = clips[name]
        for bone, channels in clip.get("bones", {}).items():
            for channel, data in channels.items():
                if channel == "relative_to":
                    continue
                molang.values["query.anim_time"] = t
                v = sample(data, t, molang)
                have = out.setdefault(bone, {})
                have[channel] = v if channel not in have else have[channel] * v if channel == "scale" else have[channel] + v
    return out


# ================================================================ drawing

LIGHTS = (unit((0.2, 1.0, 0.7)), unit((-0.2, 1.0, -0.7)))  # one from the front, one from the back, as in the game
VIEWS = {  # yaw around the creature (0 = its face), pitch from above, distance in blocks (None = fits the picture)
    "front": (0, 5, None), "right": (90, 5, None), "back": (180, 5, None), "left": (-90, 5, None), "top": (20, 75, None), "three": (35, 22, None), "low": (25, -18, None), "back3": (145, 22, None),
}


class Canvas:
    def __init__(self, w, h, fine, eye, target, fov, night, ground=True):
        self.w, self.h, self.night = w * fine, h * fine, night
        self.fine = fine
        self.eye, forward = np.array(eye, float), unit(np.array(target, float) - eye)
        right = unit(np.cross(forward, (0, 1, 0)))
        self.view = np.array([right, np.cross(right, forward), forward])
        self.focus = 0.5 * self.h / math.tan(math.radians(fov) / 2)
        ys, xs = np.mgrid[0:self.h, 0:self.w]
        rays = np.dstack(((xs + 0.5 - self.w / 2) / self.focus, (self.h / 2 - ys - 0.5) / self.focus, np.ones_like(xs, float))) @ self.view
        up = rays[..., 1] / np.linalg.norm(rays, axis=2)
        sky = ((12, 13, 18), (24, 26, 34)) if night else ((150, 166, 180), (196, 204, 208))
        self.image = (np.array(sky[1]) + (np.array(sky[0], float) - sky[1]) * np.clip(up * 1.6, 0, 1)[..., None])
        self.depth = np.full((self.h, self.w), np.inf)
        if ground:
            with np.errstate(divide="ignore", invalid="ignore"):
                far = np.where(rays[..., 1] < -1e-4, -self.eye[1] / rays[..., 1], np.inf)
                spot = self.eye + rays * np.where(np.isfinite(far), far, 0)[..., None]
            cell = (np.floor(spot[..., 0] + 0.5) + np.floor(spot[..., 2] + 0.5)) % 2
            fade = np.clip(far / 26, 0, 1)[..., None]
            base = np.where(cell[..., None] > 0, (104, 101, 97), (95, 92, 89)) * (0.2 if night else 1.0)
            seen = np.isfinite(far) & (far > 0)
            self.image = np.where(seen[..., None], base * (1 - fade) + self.image * fade, self.image)
            self.depth = np.where(seen, far, self.depth)

    def quad(self, pts, uv, texture, size, tint=None):
        """One textured face; far and near pieces sort themselves out per pixel. Both sides show, like entity_emissive_alpha in the game."""
        cam = (pts - self.eye) @ self.view.T
        if np.any(cam[:, 2] < 0.05):
            return
        n = np.cross(pts[1] - pts[0], pts[3] - pts[0])
        length = np.linalg.norm(n)
        if length < 1e-9:
            return
        n = n / length
        if np.dot(n, self.eye - pts[0]) < 0:
            n = -n
        light = min(1.0, 0.45 + 0.6 * sum(max(0.0, float(np.dot(n, l))) for l in LIGHTS)) * (0.17 if self.night else 1.0)
        sx, sy = self.w / 2 + cam[:, 0] / cam[:, 2] * self.focus, self.h / 2 - cam[:, 1] / cam[:, 2] * self.focus
        u0, v0, uw, vh = uv
        tex = np.array([(u0, v0), (u0 + uw, v0), (u0 + uw, v0 + vh), (u0, v0 + vh)], float)
        for tri in ((0, 1, 2), (0, 2, 3)):
            X, Y, Z = sx[list(tri)], sy[list(tri)], cam[list(tri), 2]
            x0, x1 = max(0, int(X.min())), min(self.w, int(X.max()) + 2)
            y0, y1 = max(0, int(Y.min())), min(self.h, int(Y.max()) + 2)
            area = (X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0])
            if x0 >= x1 or y0 >= y1 or abs(area) < 1e-9:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
            b = ((X[2] - X[1]) * (gy - Y[1]) - (Y[2] - Y[1]) * (gx - X[1])) / area
            c = ((X[0] - X[2]) * (gy - Y[2]) - (Y[0] - Y[2]) * (gx - X[2])) / area
            a = 1 - b - c
            inside = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6)
            # b belongs to corner 0, c to corner 1, a to corner 2
            w = np.dstack((b / Z[0], c / Z[1], a / Z[2]))
            z = 1 / w.sum(2)
            hit = inside & (z < self.depth[y0:y1, x0:x1] - 1e-6)
            if not hit.any():
                continue
            coord = (w @ tex[list(tri)]) * z[..., None]
            H, W = texture.shape[:2]
            tu = np.clip(np.floor(coord[..., 0] * W / size[0] - 1e-6 * np.sign(uw)), 0, W - 1).astype(int)
            tv = np.clip(np.floor(coord[..., 1] * H / size[1] - 1e-6 * np.sign(vh)), 0, H - 1).astype(int)
            px = texture[tv, tu].astype(float)
            hit &= px[..., 3] > 0
            lit = px[..., 3:4] / 255
            colour = px[..., :3] * (lit * light + (1 - lit)) * (1 if tint is None else np.array(tint))
            self.image[y0:y1, x0:x1][hit] = colour[hit]
            self.depth[y0:y1, x0:x1][hit] = z[hit]

    def box(self, lo, hi, colour):
        """A plain box, e.g. a player for scale."""
        flat = np.array([[(*colour, 255)]], np.uint8)
        for face in ("north", "south", "east", "west", "up", "down"):
            self.quad(np.array(corners(face, lo, hi), float) * (-1, 1, 1), (0, 0, 1, 1), flat, (1, 1))

    def done(self):
        small = self.image.reshape(self.h // self.fine, self.fine, self.w // self.fine, self.fine, 3).mean((1, 3))
        return Image.fromarray(np.clip(small, 0, 255).astype(np.uint8))


def player(canvas, x, z):
    """A person of 1.8 blocks at (x, z), for scale."""
    for lo, hi, colour in (((-0.24, 0, -0.12), (0.24, 0.72, 0.12), (62, 70, 92)), ((-0.25, 0.72, -0.13), (0.25, 1.36, 0.13), (84, 98, 124)), ((-0.4, 0.74, -0.12), (-0.25, 1.34, 0.12), (150, 122, 104)),
                           ((0.25, 0.74, -0.12), (0.4, 1.34, 0.12), (150, 122, 104)), ((-0.23, 1.36, -0.23), (0.23, 1.8, 0.23), (164, 134, 114))):
        canvas.box(np.array(lo) + (x, 0, z), np.array(hi) + (x, 0, z), colour)


def camera(view, pts, fov, zoom):
    """Eye and target for a view. Without a distance the picture is as close as it can be with every point still inside."""
    lo, hi = pts.min(0), pts.max(0)
    centre = (lo + hi) / 2
    if view.startswith("eye"):
        far = float(view[3:] or 4)
        return np.array((0.0, 1.62, -far)), np.array((0.0, min(centre[1], 1.62 + far * 0.2), 0.0))
    yaw, pitch, far = VIEWS[view] if view in VIEWS else [float(v) if v else None for v in (view.split("/") + [""])[:3]]
    y, p = math.radians(yaw), math.radians(pitch)
    way = np.array((math.sin(y) * math.cos(p), math.sin(p), -math.cos(y) * math.cos(p)))
    if far is None:
        right = unit(np.cross(-way, (0, 1, 0)))
        up = np.cross(right, -way)
        rel = pts - centre
        room = math.tan(math.radians(fov) / 2) * 0.93
        far = float(np.max(np.maximum(np.abs(rel @ right), np.abs(rel @ up)) / room + rel @ way))
    return centre + way * far / zoom, centre


def shot(model, deltas, view, size, night, fov=50, zoom=1.0, shown=None, frame=None, scale=False, ground=True, extras=()):
    """One picture. `frame`: points that have to fit (default: this pose). `extras`: more (model, deltas, offset in blocks, yaw) in the same scene."""
    shown = set(model.order) if shown is None else shown
    quads = list(model.quads(deltas, shown))
    frame = np.concatenate([q[0] for q in quads]) if frame is None else frame
    beside = frame.max(0)[0] + 0.7
    if scale:
        frame = np.concatenate([frame, [(beside - 0.4, 0, 0), (beside + 0.4, 1.8, 0)]])
    eye, target = camera(view, frame, 70 if view.startswith("eye") else fov, zoom)
    canvas = Canvas(size, size, 2, eye, target, 70 if view.startswith("eye") else fov, night, ground)
    for p, uv in quads:
        canvas.quad(p, uv, model.texture, model.size)
    for other, d, offset, yaw in extras:
        spin = turn((0, yaw, 0))
        for p, uv in other.quads(d, set(other.order)):
            canvas.quad(p @ spin.T + offset, uv, other.texture, other.size)
    if scale:
        player(canvas, beside, 0.0)
    return canvas.done()


def moments(text):
    """'a+b@0,1,2' or 'a@0:1:5' -> (clips, times)"""
    names, _, times = text.partition("@")
    out = []
    for part in (times or "0").split(","):
        if ":" in part:
            a, b, n = part.split(":")
            out += [float(v) for v in np.linspace(float(a), float(b), int(n))]
        else:
            out.append(float(part))
    return names.split("+"), out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name")
    ap.add_argument("poses", nargs="*")
    ap.add_argument("--view", default="")
    ap.add_argument("--size", type=int, default=300)
    ap.add_argument("--zoom", type=float, default=1.0)
    ap.add_argument("--fov", type=float, default=50)
    ap.add_argument("--night", action="store_true")
    ap.add_argument("--scale", action="store_true", help="a person next to it")
    ap.add_argument("--no-ground", action="store_true")
    ap.add_argument("--set", action="append", default=[], metavar="q.x=1")
    ap.add_argument("--only", default="")
    ap.add_argument("--hide", default="")
    ap.add_argument("--texture")
    ap.add_argument("--model")
    ap.add_argument("--geometry")
    ap.add_argument("--anims")
    ap.add_argument("--columns", type=int, default=0)
    ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()
    out = Path(a.out) if a.out else ROOT / "dev" / "out" / f"{a.name}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    texture = Path(a.texture) if a.texture else RP / "textures" / "entity" / f"{a.name}.png"
    if a.sheet:
        px = Image.open(texture).convert("RGBA")
        k = max(1, 1024 // px.width)
        big = px.resize((px.width * k, px.height * k), Image.NEAREST)
        flat = Image.new("RGBA", big.size, (120, 40, 120, 255))
        opaque = big.copy()
        opaque.putalpha(big.getchannel("A").point(lambda v: 255 if v else 0))
        flat.alpha_composite(opaque)
        flat.convert("RGB").save(out)
        print(out)
        return
    model = Model(a.model or RP / "models" / "entity" / f"{a.name}.geo.json", texture, a.geometry)
    anims = Path(a.anims) if a.anims else RP / "animations" / f"{a.name}.animation.json"
    clips = {}
    if anims.exists():
        for name, clip in json.loads(anims.read_text())["animations"].items():
            clips[name] = clips[name.removeprefix(f"animation.jjk.{a.name}.")] = clip
    molang = Molang(dict(s.split("=") for s in a.set))
    shown = model.below(set(a.only.split(","))) if a.only else set(model.order)
    shown -= model.below(set(a.hide.split(","))) if a.hide else set()
    views = a.view.split(",") if a.view else (["three"] if a.poses else ["front", "right", "back", "three"])
    cells = []
    for text in a.poses or [""]:
        names, times = moments(text) if text else ([], [0.0])
        for t in times:
            cells.append((text.partition("@")[0], t, pose(clips, names, t, molang)))
    # one frame for all moments, so that movement shows as movement
    pts = np.concatenate([q[0] for _, _, d in cells for q in model.quads(d, shown)])
    box = (pts.min(0), pts.max(0))
    shots = [(f"{label} {t:.3g}s {v}" if label else v, shot(model, d, v, a.size, a.night, a.fov, a.zoom, shown, pts, a.scale, not a.no_ground)) for v in views for label, t, d in cells]
    columns = a.columns or (len(cells) if len(cells) > 1 and len(cells) <= 8 else min(len(shots), 6))
    rows = math.ceil(len(shots) / columns)
    sheet = Image.new("RGB", (columns * (a.size + 4) - 4, rows * (a.size + 4) - 4), (30, 30, 34))
    draw = ImageDraw.Draw(sheet)
    for i, (label, px) in enumerate(shots):
        x, y = i % columns * (a.size + 4), i // columns * (a.size + 4)
        sheet.paste(px, (x, y))
        draw.text((x + 5, y + 4), label, (255, 240, 200) if a.night else (24, 24, 30))
    sheet.save(out)
    size = (box[1] - box[0])
    print(f"{out}  model {size[0]:.2f} wide, {size[1]:.2f} high, {size[2]:.2f} deep (blocks), lowest point {box[0][1]:.2f}")
    if molang.missing:
        print("Molang names without a value (taken as 0):", ", ".join(sorted(molang.missing)))


if __name__ == "__main__":
    main()

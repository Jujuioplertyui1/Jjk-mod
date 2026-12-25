"""Kit for our own creatures: paint faces, build bones, put hands and feet where they belong, bake poses to keyframes, write files.

One generator per creature (`make_<name>.py`) uses it. Texture, geometry and every animation come from that one file.
No random noise anywhere: a clean rerun gives the same bytes. Look at the result with `preview.py`.

How it works
  * Limb bones hang straight down in the file and get their stance from the bone rotation (the solver fills it in).
  * A pose says where each wrist or ankle is and to which side the joint bends. The solver turns that into bone rotations,
    so hands and feet stay exactly where they were put.
  * Animations are exported as the difference to the stance, because Bedrock adds them to the bone rotation.

Model space as in the geometry file: 16 units = one block = 16 texels, the ground is y 0, the face looks to -z, the creature's left is +x.
Rotations in the file: +x tips the front down, +y turns the face to the creature's own right, +z leans it towards its left.
(Check a new sign once with preview.py; it follows the same rules as the game.)
Emissive rule of `entity_emissive_alpha`: alpha 255 = lit by the world, lower = glows on its own, 0 = cut out (then the colour must be 0 too).

A minimal creature:

    K = Creature("crab", sheet=(64, 64), limbs={"arm_l": (("arm_l1", "arm_l2", "hand_l"), (8, 8), 1), ...},
                 stances={"arm": dict(at=(9, 1, -6), bend=(1, 0.4, 0), hand=(0, 0, 0)), ...})
    K.bone("root", None, (0, 0, 0)); K.bone("body", "root", (0, 6, 0)).cube((-5, 4, -4), (10, 5, 8), all=flesh(4, 1))
    ...
    rig = K.rig()                                       # solves the stance
    K.save({"idle": rig.bake(idle, 4, 20, True), ...})  # texture, geometry, animations
"""
import json
import math
import re
from pathlib import Path

import numpy as np
from PIL import Image

RP = Path(__file__).resolve().parents[2] / "JJK_RP"

# ================================================================ colours

RAMPS = {  # dark to light; six letters each, no letter twice
    "flesh": ("012345", "#1e161d #2b2029 #43323f #5A4456 #6f5566 #84677a"),
    "stone": ("ABCDEF", "#1f211d #2e302a #41453b #565b4e #6b7061 #858a77"),
    "olive": ("NOPQRS", "#1f211a #2b2e23 #3b4030 #4B5240 #5f674d #78815f"),
    "moss": ("UVWXYZ", "#262b1a #343b22 #454e2c #58633a #6d7a49 #85925c"),
    "bone": ("hijklm", "#2e2a22 #544d3e #776f57 #a39a78 #c4bb95 #dcd4b0"),
    "mouth": ("HIJKLM", "#140d11 #22151b #321a25 #4a2733 #633444 #7d4455"),
}
LETTER = {  # one letter = one colour; the lower the alpha, the more it glows. p q r e o g w = the one sickly accent, dark to bright
    ".": (0, 0, 0, 0), "p": (0x15, 0x16, 0x0F, 255), "q": (0x2A, 0x2F, 0x17, 255),
    "r": (0x39, 0x45, 0x1A, 230), "e": (0x7D, 0x9A, 0x2B, 130), "o": (0xA6, 0xCB, 0x38, 70), "g": (0xC8, 0xF0, 0x4A, 40), "w": (0xED, 0xFF, 0xB4, 26),
}


def rgb(text):
    return tuple(int(text[i:i + 2], 16) for i in (1, 3, 5))


def ramp(name, letters, colours):
    """Adds a colour ramp (dark to light, six colours). Every letter may stand for one colour only; Greek letters are free for you."""
    colours = colours.split()
    assert len(letters) == len(colours) == 6, name
    for letter, c in zip(letters, colours):
        colour = (*rgb(c), 255)
        assert LETTER.get(letter, colour) == colour, f"{letter} is taken"
        LETTER[letter] = colour
    RAMPS[name] = (letters, " ".join(colours))


for _name, (_letters, _colours) in list(RAMPS.items()):
    ramp(_name, _letters, _colours)

# Grain drawn by hand and laid over a ramp: # two steps darker, - one darker, + one lighter.
STONE = """
..+....-.......+...-....  .++..--#-...+.....-#-...  +....-....-....++..-....  ...-......-#-......--..+
..-#--...-.....-.......+  .....#-......+.--#-...-.  +.....-..+.......-...-#-  +...+..-#-..-...-.....-.
..++......-.#-......+...  -.......+...--...+.++..-  #-..-.......-..-....-...  -..-#-..++....-#-.......
....-.......+..-...+..-.  .+......--.......-....#-  ..+..+..-#-...+.--......  -.........-..+......+...
""".split()
FLESH = """
....+.....--......+.....  .--......-#-...........-  ...--.......-...--.....-  .+...-........-#-...+...
.......+...--...........  --...........--....--...  -#-...--..+.......-#....  ....--#-......+....-....
...........--......-..+.  ..+......-#-...-........  ....--.......-..--......  -......+...........+...-
""".split()
STEP = {"#": -2, "-": -1, ".": 0, "+": 1}


def stamp(rows):
    """Pixels from rows of letters (one string per row, or one string with spaces between the rows)."""
    rows = rows.split() if isinstance(rows, str) else rows
    assert len({len(r) for r in rows}) == 1, rows
    return np.array([[LETTER[c] for c in r] for r in rows], np.uint8)


def shade(w, h, ramp, top, bottom, grain=None, at=(0, 0), over=None):
    """A face that runs from `top` to `bottom` on a ramp (0 dark, 5 light), with grain, then a stamp `over` it ('_' keeps)."""
    letters = RAMPS[ramp][0]
    rows = []
    for y in range(h):
        base = round(top + (bottom - top) * y / max(1, h - 1))
        row = ""
        for x in range(w):
            step = STEP[grain[(y + at[1]) % len(grain)][(x + at[0]) % len(grain[0])]] if grain else 0
            row += letters[max(0, min(5, base + step))]
        rows.append(row)
    for y, line in enumerate((over or "").split()):
        rows[y] = "".join(old if new == "_" else new for old, new in zip(rows[y], line.ljust(w, "_")))
    return stamp(rows)


def over(px, rows, at=(0, 0)):
    """Lays a stamp on a finished face at (x, y); '_' keeps what is there, '.' cuts a hole."""
    px = px.copy()
    for y, line in enumerate(rows.split() if isinstance(rows, str) else rows):
        for x, c in enumerate(line):
            if c != "_":
                px[y + at[1], x + at[0]] = LETTER[c]
    return px


def painted(ramp, top, bottom, grain=None, at=(0, 0), over=None):
    """A paint function for `cube`: it is called with the size of the face."""
    return lambda w, h: shade(w, h, ramp, top, bottom, grain, at, over)


def flesh(top, bottom, at=(0, 0), over=None):
    return painted("flesh", top, bottom, FLESH, at, over)


def stone(top, bottom, at=(0, 0), over=None):
    return painted("stone", top, bottom, STONE, at, over)


def olive(top, bottom, at=(0, 0), over=None):
    return painted("olive", top, bottom, FLESH, at, over)


def bone(top, bottom, over=None):
    return painted("bone", top, bottom, None, (0, 0), over)


def flip(px):
    """The same face for the other side of the body."""
    return (stamp(px) if isinstance(px, (str, list)) else px)[:, ::-1]


# ================================================================ rotations

def flipx(p):
    """Bedrock mirrors x between the file and the world. All vector maths happens in the world's frame."""
    return np.array([-p[0], p[1], p[2]], float)


def turn(r):
    """Rotation matrix of a bone's (x, y, z) angles as Bedrock applies them."""
    a, b, c = math.radians(-r[0]), math.radians(-r[1]), math.radians(r[2])
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    return np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]]) @ np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]]) @ np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])


def angles(m, near):
    """The angles behind a matrix, in the turn that lies closest to `near`, so that no joint spins the long way round."""
    b = math.asin(max(-1, min(1, -m[2, 0])))
    a, c = math.atan2(m[2, 1], m[2, 2]), math.atan2(m[1, 0], m[0, 0])
    best = None
    for t in ((a, b, c), (a + math.pi, math.pi - b, c + math.pi)):
        r = [-math.degrees(t[0]), -math.degrees(t[1]), math.degrees(t[2])]
        r = [v - 360 * round((v - n) / 360) for v, n in zip(r, near)]
        cost = sum((v - n) ** 2 for v, n in zip(r, near))
        if best is None or cost < best[0]:
            best = (cost, r)
    return np.array(best[1])


def unit(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


def arc(a, b):
    """The shortest turn that takes direction a to direction b."""
    v, c = np.cross(a, b), float(np.dot(a, b))
    if c < -0.9999:
        axis = unit(np.cross(a, (0, 0, 1)) if abs(a[2]) < 0.9 else np.cross(a, (1, 0, 0)))
        return 2 * np.outer(axis, axis) - np.eye(3)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


# ================================================================ timing

def smooth(u):
    return u * u * (3 - 2 * u)


def fast(u):  # leaves at once, settles late
    return 1 - (1 - u) ** 3


def late(u):  # hangs, then goes
    return u ** 3


def straight(u):
    return u


def track(t, *keys):
    """Value at time t of keys (time, number or tuple[, easing into this key])."""
    if t <= keys[0][0]:
        return np.array(keys[0][1], float)
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            u = (b[2] if len(b) > 2 else smooth)((t - a[0]) / (b[0] - a[0]))
            return np.array(a[1], float) * (1 - u) + np.array(b[1], float) * u
    return np.array(keys[-1][1], float)


def wave(t, period, lag=0.0):
    return math.sin(2 * math.pi * (t / period - lag))


def mix(a, b, u):
    """Limb target between two others."""
    keys = set(a) | set(b)
    return {k: tuple(np.array(a[k], float) * (1 - u) + np.array(b[k], float) * u) for k in keys}


def add(*layers):
    """Sum of body layers {bone: {rotation/position/scale/spin}}: rotations and positions add, scales multiply."""
    out = {}
    for layer in layers:
        for name, d in layer.items():
            o = out.setdefault(name, {})
            for k, v in d.items():
                v = np.array(v, float)
                o[k] = v if k not in o else (o[k] * v if k == "scale" else o[k] + v)
    return out


def scaled(layer, u):
    """A body layer at strength u (0 = none, 1 = whole)."""
    return {n: {k: (1 + (np.array(v, float) - 1) * u if k == "scale" else np.array(v, float) * u) for k, v in d.items()} for n, d in layer.items()}


def chain(names, bend, t=0.0, sway=0.0, period=2.0, lag=0.12, axis=0, grow=1.0):
    """A tail, trunk, tongue or strand: every link turns by `bend` degrees (a number or one per link) about `axis` (0 x, 1 y, 2 z),
    plus a wave of `sway` degrees that runs down it; `grow` makes the tip move more than the root."""
    out = {}
    for i, name in enumerate(names):
        r = [0.0, 0.0, 0.0]
        r[axis] = float(bend[i] if hasattr(bend, "__len__") else bend) + sway * grow ** i * wave(t, period, lag * i)
        out[name] = {"rotation": tuple(r)}
    return out


def step(p, reach, lift, duty=0.6):
    """Place of a foot in a walk at phase p (0..1) as (how far ahead, how high): on the ground it moves back as fast as the body moves on.
    `reach` = what the body travels in one cycle; the client entity divides the distance walked by the same number."""
    half = reach * duty / 2
    if p < duty:
        return half - 2 * half * p / duty, 0.0
    u = (p - duty) / (1 - duty)
    return -half + 2 * half * smooth(u), lift * math.sin(math.pi * u) ** 0.8


# ================================================================ the creature

class Bone:
    def __init__(self, name, parent, pivot, rest=(0, 0, 0)):
        self.name, self.parent, self.pivot, self.rest, self.cubes, self.locators = name, parent, pivot, tuple(rest), [], {}

    def cube(self, origin, size, **faces):
        """Faces: north (front), south, east (the creature's right), west (left), up, down. `side` = all four walls, `all` = default.
        A face is a stamp, a pixel array or a paint function(w, h). Seen from outside, not mirrored; the top row of `up` lies at the back,
        the top row of `down` at the front. A side left out or None is not drawn. Sizes are whole numbers: one unit = one texel."""
        w, h, d = size
        full = {}
        for face, (fw, fh) in {"north": (w, h), "south": (w, h), "east": (d, h), "west": (d, h), "up": (w, d), "down": (w, d)}.items():
            paint = faces.get(face, faces.get("side" if face not in ("up", "down") else "all", faces.get("all")))
            if not fw or not fh or paint is None:
                continue
            px = paint(fw, fh) if callable(paint) else stamp(paint) if isinstance(paint, (str, list)) else paint
            assert px.shape[:2] == (fh, fw), (self.name, face, px.shape, (fh, fw))
            full[face] = px
        self.cubes.append((origin, size, full))
        return self

    def locator(self, name, at):
        """A named point that particles and sounds can hold on to; it moves with the bone."""
        self.locators[name] = at
        return self


class Creature:
    def __init__(self, name, sheet=(64, 64), bounds=(5, 3, (0, 1, 0)), limbs=None, stances=None, neck=()):
        """limbs: {"arm_l": (bones, lengths of the segments, side)}: three bones and two lengths (upper arm, forearm, hand),
        or four bones and three lengths; side 1 = left, -1 = right.
        stances, written for the left side: {"arm" or "arm_l": dict(at=wrist, bend=side the joint bends to, hand=(pitch, yaw outwards, roll)[, up=direction of
        the first of three segments])}.
        neck: bones whose `spin` (a turn about their own long axis) must not swing the bones below them aside."""
        self.name, self.sheet, self.bounds, self.limbs, self.stances, self.neck = name, sheet, bounds, limbs or {}, stances or {}, tuple(neck)
        self.bones = {}

    def bone(self, name, parent, pivot, rest=(0, 0, 0)):
        assert name not in self.bones and (parent is None or parent in self.bones), (name, parent)
        self.bones[name] = Bone(name, parent, pivot, rest)
        return self.bones[name]

    def __getitem__(self, name):
        return self.bones[name]

    def stance(self, limb, **change):
        return {**(self.stances.get(limb) or self.stances[limb.split("_")[0]]), **change}

    def rig(self):
        return Rig(self)

    # ------------------------------------------------------------ files

    def pack(self):
        """Every face gets its own place on the sheet; equal faces share one. Returns the sheet and {(bone, cube, face): uv}."""
        width, height = self.sheet
        pieces, uses = {}, []
        for b in self.bones.values():
            for i, (_, _, faces) in enumerate(b.cubes):
                for face, px in faces.items():
                    key = (px.shape, px.tobytes())
                    pieces[key] = px
                    uses.append(((b.name, i, face), key))
        sheet, places = np.zeros((height, width, 4), np.uint8), {}
        skyline = [0] * width
        for key, px in sorted(pieces.items(), key=lambda kv: (-kv[1].shape[0], -kv[1].shape[1], kv[0][1])):
            h, w = px.shape[:2]
            y, x = min((max(skyline[x:x + w]), x) for x in range(width - w + 1))
            assert y + h <= height, "the sheet is full"
            assert not np.any(px[px[..., 3] == 0]), (self.name, "a cut-out pixel must have no colour")
            sheet[y:y + h, x:x + w] = px
            skyline[x:x + w] = [y + h] * w
            places[key] = [x, y]
        print(f"{self.name}: {len(pieces)} faces, {max(skyline)} of {height} rows used")
        return sheet, {use: places[key] for use, key in uses}

    def geometry(self, places):
        bones = []
        for b in self.bones.values():
            out = {"name": b.name}
            if b.parent:
                out["parent"] = b.parent
            out["pivot"] = [tidy(v) for v in b.pivot]
            if any(b.rest):
                out["rotation"] = [tidy(v) for v in b.rest]
            cubes = [{
                "origin": [tidy(v) for v in origin], "size": list(size),
                "uv": {face: {"uv": places[(b.name, i, face)], "uv_size": [px.shape[1], px.shape[0]]} for face, px in faces.items()},
            } for i, (origin, size, faces) in enumerate(b.cubes)]
            if cubes:
                out["cubes"] = cubes
            if b.locators:
                out["locators"] = {name: [tidy(v) for v in at] for name, at in b.locators.items()}
            bones.append(out)
        wide, high, offset = self.bounds
        return {"format_version": "1.12.0", "minecraft:geometry": [{
            "description": {"identifier": f"geometry.jjk.{self.name}", "texture_width": self.sheet[0], "texture_height": self.sheet[1],
                            "visible_bounds_width": wide, "visible_bounds_height": high, "visible_bounds_offset": list(offset)},
            "bones": bones,
        }]}

    def save(self, clips):
        """Writes texture, geometry and {short name: clip} as animation.jjk.<creature>.<short name>.
        The clip `die` also turns the top bone back against the game, which tips every dying body over onto its side."""
        if "die" in clips:
            top = next(iter(self.bones.values()))
            still = clips["die"].setdefault("bones", {}).setdefault(top.name, {})
            assert top.parent is None and not any(top.pivot) and "rotation" not in still, "die: the top bone stands at 0 0 0, holds everything, and is not turned by the clip"
            still["rotation"] = [0, 0, UPRIGHT]
        sheet, places = self.pack()
        path = RP / "textures" / "entity" / f"{self.name}.png"
        Image.fromarray(sheet).save(path, optimize=True)
        write(RP / "models" / "entity" / f"{self.name}.geo.json", self.geometry(places))
        write(RP / "animations" / f"{self.name}.animation.json", {"format_version": "1.8.0", "animations": {f"animation.jjk.{self.name}.{n}": c for n, c in clips.items()}})
        cubes = sum(len(b.cubes) for b in self.bones.values())
        print(f"{len(self.bones)} bones, {cubes} cubes, {len(clips)} animations")


# From the Bedrock Wiki: exactly the turn the game gives a dying body, backwards.
UPRIGHT = "math.min(math.sqrt(math.max(0.0, query.anim_time * 20.0 - 0.5) / 20.0 * 1.6), 1.0) * -90.0"


# ================================================================ turning poses into rotations

class Rig:
    def __init__(self, creature):
        self.creature, self.bones = creature, creature.bones
        self.frames, self.rest = {}, {b.name: np.array(b.rest, float) for b in self.bones.values()}
        solved = self.solve({}, {})  # the stance itself
        for name in self.frames:
            self.rest[name] = np.round(self.rest[name] + solved[name]["rotation"], 2)
            self.bones[name].rest = tuple(float(v) for v in self.rest[name])

    def solve(self, body, limbs, last=None):
        """body: {bone: {rotation/position/scale as a difference to the stance, spin: turn about its own long axis}},
        limbs: {limb: changes to its stance}. Returns the same differences for every bone."""
        out, world, plain = {}, {}, {}
        limb_of = {b: limb for limb, (bones, _, _) in self.creature.limbs.items() for b in bones}
        near = lambda name: self.rest[name] + (last[name] if last and name in last else 0)
        unknown = set(body) - set(self.bones) | set(limbs) - set(self.creature.limbs)
        assert not unknown, f"no such bone or limb: {sorted(unknown)}"

        def place(b, r, pos=(0, 0, 0)):
            A, o = world.get(b.parent, (np.eye(3), np.zeros(3)))
            pv = flipx(b.pivot)
            world[b.name] = (A @ r, A @ (pv + flipx(pos) - r @ pv) + o)

        hung = []  # bones that hang on a limb (fingers, a tool in a hand) wait until the limb is solved
        for b in self.bones.values():
            if b.name in limb_of:
                continue
            up = b.parent
            while up and up not in limb_of:
                up = self.bones[up].parent
            if up:
                hung.append(b)
                continue
            d = body.get(b.name, {})
            r = turn(self.rest[b.name] + np.array(d.get("rotation", (0, 0, 0)), float))
            out[b.name] = {k: np.array(v, float) for k, v in d.items() if k != "spin"}
            plain[b.name] = plain.get(b.parent, np.eye(3)) @ r
            if b.name in self.creature.neck:  # a twisted neck must not swing the head aside, so the spin is taken out again below it
                a = math.radians(float(d.get("spin", 0)))
                r = world[b.parent][0].T @ plain[b.name] @ np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
                e = angles(r, near(b.name))
                out[b.name]["rotation"] = e - self.rest[b.name]
            place(b, r, d.get("position", (0, 0, 0)))
        for limb, (bones, lens, s) in self.creature.limbs.items():
            p = self.creature.stance(limb, **limbs.get(limb, {}))
            side = lambda v: flipx((v[0] * s, v[1], v[2]))
            first = self.bones[bones[0]]
            A, o = world[first.parent]
            shoulder = A @ flipx(first.pivot) + o
            wrist, bend = side(p["at"]), side(p["bend"])
            if len(lens) == 3:
                up = unit(side(p["up"]))
                for _ in range(60):  # an elbow that is out of reach gives way towards the wrist
                    elbow = shoulder + up * lens[0]
                    if np.linalg.norm(wrist - elbow) <= (lens[1] + lens[2]) * 0.995:
                        break
                    up = unit(up + 0.06 * unit(wrist - shoulder))
            else:
                elbow = shoulder
            one, two = lens[-2:]
            line = wrist - elbow
            dist = max(abs(one - two) * 1.02, 0.01, min((one + two) * 0.995, np.linalg.norm(line)))
            line = unit(line)
            along = (one ** 2 - two ** 2 + dist ** 2) / (2 * dist)
            off = unit(bend - np.dot(bend, line) * line)
            joint = elbow + line * along + off * math.sqrt(max(0, one ** 2 - along ** 2))
            wrist = elbow + line * dist
            dirs = (unit(joint - elbow), unit(wrist - joint))
            if len(lens) == 3:
                dirs = (up, *dirs)
            pitch, yaw, roll = p["hand"]
            parent = A
            for i, name in enumerate(bones):
                b = self.bones[name]
                if i < len(lens):
                    if name not in self.frames:  # first call: remember how the segment lies in the stance
                        y = -dirs[i]
                        z = unit(np.array([0, 0, 1.0]) - y[2] * y) if abs(y[2]) < 0.999 else unit(np.array([0, 1.0, 0]) - y[1] * y)
                        self.frames[name] = (dirs[i], np.column_stack((np.cross(y, z), y, z)))
                    d0, w0 = self.frames[name]
                    w = arc(d0, dirs[i]) @ w0
                else:
                    self.frames.setdefault(name, None)
                    w = turn((-pitch, -yaw * s, roll * s))
                r = angles(parent.T @ w, near(name))
                out[name] = {"rotation": r - self.rest[name]}
                if name in body:  # scale or an extra nudge for one segment
                    out[name].update({k: np.array(v, float) for k, v in body[name].items() if k in ("scale", "position")})
                place(b, turn(r))
                parent = world[name][0]
        for b in hung:
            d = body.get(b.name, {})
            out[b.name] = {k: np.array(v, float) for k, v in d.items() if k != "spin"}
            place(b, turn(self.rest[b.name] + np.array(d.get("rotation", (0, 0, 0)), float)), d.get("position", (0, 0, 0)))
        self.world = world
        return out

    def where(self, bone, at=None):
        """After solve(): where a point of a bone (default its pivot) is now, in file coordinates."""
        A, o = self.world[bone]
        return flipx(A @ flipx(self.bones[bone].pivot if at is None else at) + o)

    def bake(self, pose, length, fps, loop):
        """Samples pose(t) -> (body, limbs), solves the limbs and keeps only the keys that matter. loop: True, False or "hold_on_last_frame"."""
        count = max(2, round(length * fps))
        times = [round(length * i / count, 4) for i in range(count + 1)]
        data, last = {}, None
        for t in times:
            solved = self.solve(*pose(t), last)
            last = {n: d["rotation"] for n, d in solved.items() if "rotation" in d}
            for name, channels in solved.items():
                for channel, v in channels.items():
                    data.setdefault((name, channel), {})[t] = v
        bones = {}
        for (name, channel), values in data.items():
            rows = [values.get(t, np.full(3, REST[channel])) for t in times]
            if max(np.max(np.abs(r - REST[channel])) for r in rows) < SLACK[channel] / 4:
                continue
            digits = 3 if channel == "scale" else 2
            text = lambda r: [tidy(round(float(v), digits)) for v in r]
            keep = reduce(times, rows, SLACK[channel])
            if len(keep) == 2 and np.max(np.abs(rows[0] - rows[-1])) < SLACK[channel] / 4:
                bones.setdefault(name, {})[channel] = text(rows[0])
            else:
                bones.setdefault(name, {})[channel] = {f"{times[i]:.4g}" if times[i] else "0.0": text(rows[i]) for i in keep}
        order = {n: i for i, n in enumerate(self.bones)}
        return {"loop": loop, "animation_length": length, "bones": dict(sorted(bones.items(), key=lambda kv: order[kv[0]]))}


HOLD = "hold_on_last_frame"
SLACK = {"rotation": 0.35, "position": 0.04, "scale": 0.006}
REST = {"rotation": 0.0, "position": 0.0, "scale": 1.0}


def reduce(times, rows, slack):
    """Drop every key that a straight line between its neighbours already gives."""
    keep = [0]
    for i in range(1, len(times) - 1):
        a = keep[-1]
        ok = True
        for j in range(a + 1, i + 1):
            u = (times[j] - times[a]) / (times[i + 1] - times[a])
            if np.max(np.abs(rows[a] * (1 - u) + rows[i + 1] * u - rows[j])) > slack:
                ok = False
                break
        if not ok:
            keep.append(i)
    return keep + [len(times) - 1]


# ================================================================ files

def write(path, data):
    """JSON with one line per vector, so that a change stays readable in a diff."""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = re.sub(r"\[\s+([^\[\]{}]*?)\s+\]", lambda m: "[" + " ".join(m[1].split()) + "]", json.dumps(data, indent=1)) + "\n"
    if not path.exists() or path.read_text() != text:
        path.write_text(text)


def tidy(v):
    v = round(float(v), 3)
    return int(v) if v == int(v) else v

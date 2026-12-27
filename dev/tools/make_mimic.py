#!/usr/bin/env python3
"""Rigs the Mimic (jjk:mimic) and the copies it hides among (jjk:mimic_shell): one skeleton, three models, every animation.

  mimic_chest   the chest: the boxes of the game's own chest, wearing the game's own texture, cut into boards so that it can come apart
  mimic_man     the villager: the boxes and textures of the game's villager, the head cut in two along the mouth
  mimic         all that is alive in there, painted here: gums, teeth, throat, tongue, eyes

The three share their bones, so one clip moves them all, and nothing of the game is copied: its files are only named. The file stands as the
chest stands: shut, square, and everything soft has room inside. So a Mimic at rest cannot be told from a chest, not by a single pixel.
Original art. No random noise: a clean rerun gives the same bytes. How the kit works is written in creature_kit.py.
Run:  python3 dev/tools/make_mimic.py
"""
import math

import numpy as np

from creature_kit import FLESH, HOLD, LETTER, RP, Creature, add, angles, fast, flipx, late, over, ramp, rgb, scaled, shade, smooth, stamp, straight, tidy, track, turn, unit, wave, write

ramp("gum", "αβγδεζ", "#54202a #7f3440 #a4485a #c4606a #d87f86 #f0adae")
ramp("tongue", "ηθικλμ", "#74323f #9b4e5b #bd6b76 #d98088 #e79a9f #f8c8c8")
ramp("tooth", "νξοπρσ", "#6f5134 #a08255 #c9ae7c #e2cf9f #f2e6c8 #fffaea")
ramp("throat", "τυφχψω", "#0b0405 #19080b #290c11 #3a1216 #571b22 #7a2a34")
LETTER.update({  # eyes glow a little, so that they are there at night. The lower the last number, the more
    "a": (*rgb("#f6f1e6"), 105), "b": (*rgb("#dccfbd"), 130), "c": (*rgb("#d58f86"), 150),  # white, its shadow, a vein
    "d": (*rgb("#f0a030"), 70), "f": (*rgb("#ffd071"), 40), "n": (*rgb("#a85a12"), 120), "s": (*rgb("#1c0a06"), 255), "t": (*rgb("#fff8e8"), 60),  # amber, its light, its rim, pupil, glint
    "u": (*rgb("#774235"), 255), "v": (*rgb("#5a2c25"), 255),  # the lips of a villager
})

CHEST, MAN = "mimic_chest", "mimic_man"
BODY = ((-7, 0, -7), (14, 10, 14), (0, 19))  # origin, size and place on the texture of the game's boxes
LID = ((-7, 9, -7), (14, 5, 14), (0, 0))
HEAD = ((-4, 24, -4), (8, 10, 8), (0, 0))
NOSE = ((-1, 23, -6), (2, 4, 2), (24, 0))


def region(box, face, lo, hi):
    """The part of a texture that one face of a piece wears when the piece was cut out of a box of the game (box mapping)."""
    (ox, oy, oz), (w, h, d), (u, v) = box
    (x, y, z), (X, Y, Z) = lo, hi
    top = v + d + oy + h - Y
    return {
        "east": (u + oz + d - Z, top, Z - z, Y - y), "north": (u + d + x - ox, top, X - x, Y - y), "west": (u + d + w + z - oz, top, Z - z, Y - y),
        "south": (u + 2 * d + w + ox + w - X, top, X - x, Y - y), "up": (u + d + x - ox, v + oz + d - Z, X - x, Z - z), "down": (u + d + w + x - ox, v + d + oz - z, X - x, z - Z),
    }[face]


class Mimic(Creature):
    """A creature whose outside belongs to the game: beside its own cubes it has bones that carry pieces of the game's boxes, one more file for each model."""

    def __init__(self, *args, **how):
        super().__init__(*args, **how)
        self.borrowed = {CHEST: {}, MAN: {}}  # model -> bone -> cubes as they stand in the file
        self.grown = {}                       # (bone, number of the cube) -> inflate, for our own cubes

    def cut(self, model, bone, box, lo=None, hi=None, faces=("north", "south", "east", "west", "up", "down")):
        """A piece of a box of the game, from corner lo to corner hi. Inside it shows what the box shows on the same side."""
        lo = lo or box[0]
        hi = hi or tuple(o + s for o, s in zip(*box[:2]))
        uv = {}
        for face in faces:
            u, v, w, h = region(box, face, lo, hi)
            if w and h:
                uv[face] = {"uv": [u, v], "uv_size": [w, h]}
        self.borrowed[model].setdefault(bone, []).append({"origin": list(lo), "size": [b - a for a, b in zip(lo, hi)], "uv": uv})

    def whole(self, model, bone, origin, size, uv, **more):
        """A box of the game as it is."""
        self.borrowed[model].setdefault(bone, []).append({"origin": list(origin), "size": list(size), "uv": list(uv), **more})

    def soft(self, bone, origin, size, grow=0.0, **faces):
        """One of our own cubes, a hair smaller or larger than its texels say."""
        self[bone].cube(origin, size, **faces)
        if grow:
            self.grown[bone, len(self[bone].cubes) - 1] = grow

    def geometry(self, places):
        out = super().geometry(places)
        for b in out["minecraft:geometry"][0]["bones"]:
            for i, cube in enumerate(b.get("cubes", [])):
                if (b["name"], i) in self.grown:
                    cube["inflate"] = self.grown[b["name"], i]
        return out

    def save(self, clips):
        super().save(clips)
        wide, high, offset = self.bounds
        for model, cubes in self.borrowed.items():
            used = set()
            for name in cubes:
                while name:
                    used.add(name)
                    name = self.bones[name].parent
            bones = []
            for b in (b for b in self.bones.values() if b.name in used):
                bone = {"name": b.name, **({"parent": b.parent} if b.parent else {}), "pivot": [tidy(v) for v in b.pivot]}
                bones.append(bone | ({"cubes": cubes[b.name]} if b.name in cubes else {}))
            write(RP / "models" / "entity" / f"{model}.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{
                "description": {"identifier": f"geometry.jjk.{model}", "texture_width": 64, "texture_height": 64,
                                "visible_bounds_width": wide, "visible_bounds_height": high, "visible_bounds_offset": list(offset)},
                "bones": bones}]})
            print(f"{model}: {len(bones)} bones, {sum(map(len, cubes.values()))} cubes")


K = Mimic("mimic", sheet=(128, 128), bounds=(14, 5, (0, 1.4, 0)))

# ================================================================ paint


def levels(name, rows):
    """Numbers from 0 (dark) to 5 (light) on a ramp."""
    letters = {"gum": "αβγδεζ", "tongue": "ηθικλμ", "tooth": "νξοπρσ", "throat": "τυφχψω"}[name]
    return stamp(["".join(letters[int(max(0, min(5, round(float(v)))))] for v in row) for row in rows])


def gum(top, bottom, at=(0, 0), wet=()):
    """Gums: lighter where they are wet (columns)."""
    def paint(w, h):
        px = shade(w, h, "gum", top, bottom, FLESH, at)
        for x in wet:
            if x < w:
                px[0, x] = LETTER["ζ"]
        return px
    return paint


def ivory(seed, root_down=True):
    """A tooth: yellow at the root, a crack here and there, no two alike."""
    def paint(w, h):
        v = np.empty((h, w))
        for y in range(h):
            deep = y / max(1, h - 1) if root_down else 1 - y / max(1, h - 1)
            for x in range(w):
                v[y, x] = 5.0 - 2.4 * max(0, deep - 0.3) - (0.8 if (x * 3 + seed) % 7 == 0 and h > 3 and deep > 0.3 else 0) - (0.5 if x == w - 1 and w > 1 else 0)
        return levels("tooth", v)
    return paint


def lick(i, side):
    """The skin of the tongue, link i: a groove down the middle, buds in rows, pale edges. side: up, down or edge."""
    def paint(w, h):
        v = np.empty((h, w))
        for y in range(h):
            for x in range(w):
                off = abs(x - (w - 1) / 2)
                if side == "up":
                    v[y, x] = 3.2 - (0.9 if off < 0.6 else 0) + (0.8 if off > w / 2 - 1 else 0) + (0.9 if (x + 2 * (y + 4 * i)) % 5 == 0 and off > 0.6 else 0) - (0.5 if (y + i) % 4 == 0 else 0)
                elif side == "down":
                    v[y, x] = 1.8 - (0.8 if off < 0.6 else 0) + (0.4 if (x + y + i) % 4 == 0 else 0)
                else:
                    v[y, x] = 3.0 - 1.1 * y + (0.6 if (x + i) % 3 == 0 else 0)
        return levels("tongue", v)
    return paint


# ================================================================ the skeleton

LINKS, LINK = 10, 4                   # the tongue: so many links of this length
ROOT = (0, 3.3, 4.4)                  # where it grows out of the throat
FOLDS = (-1, -1, 1, 1, -1, -1, 1, 1, -1, -1)  # to the front (-1) and back again, a little higher every time: how it lies in there, shut
TONGUE = tuple(f"tongue{i}" for i in range(1, LINKS + 1))
BOARDS = {"b_n": (0, 0, -6), "b_s": (0, 0, 6), "b_e": (-6, 0, 0), "b_w": (6, 0, 0), "b_f": (0, 0, 0), "l_t": (0, 13, 0), "l_n": (0, 10, -6), "l_s": (0, 10, 6), "l_e": (-6, 10, 0), "l_w": (6, 10, 0)}
EYES = {  # middle on the palate (x, z), size, how far its iris can go
    "a": ((-2.5, 1.5), 5, 1.0), "b": ((3, 0), 4, 0.9), "c": ((3, 4), 2, 0.5),
}


def smoothed(points, fine=14):
    """A soft line through all points."""
    p = [np.array(q, float) for q in points]
    p = [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]
    line = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(fine):
            u = i / fine
            line.append(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return line + [p[-2]]


def along(line, links=(LINK,) * LINKS):
    """Directions of links of these lengths laid end to end along a line; past its end they go on straight."""
    here, i, out = line[0], 1, []
    for link in links:
        while i < len(line) and np.linalg.norm(line[i] - here) < link:
            i += 1
        if i < len(line):
            a, b = line[i - 1], line[i]
            lo, hi = 0.0, 1.0
            for _ in range(24):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if np.linalg.norm(a + (b - a) * mid - here) < link else (lo, mid)
            way = unit(a + (b - a) * hi - here)
        else:
            way = out[-1] if out else unit(line[-1] - line[0])
        out.append(way)
        here = here + way * link
    return out


def bends(ways, twist=0.0):
    """Directions of the links as turns of each against the one before it."""
    out, before, last = [], np.eye(3), 0.0
    for i, (x, y, z) in enumerate(ways):
        pitch, yaw = math.degrees(math.atan2(-y, math.hypot(x, z))), math.degrees(math.atan2(-x, -z)) if math.hypot(x, z) > 0.05 else 0.0
        if abs(yaw) > 90:  # folded back over itself, not turned round
            yaw, pitch = yaw - math.copysign(180, yaw), 180 - pitch
        pitch = last + (pitch - last + 180) % 360 - 180
        world = turn((pitch, yaw, twist * i / LINKS))
        out.append(angles(before.T @ world, (0, 0, 0)))
        before, last = world, pitch
    return out


COILED = [np.round(r, 1) for r in bends([unit((0, 0.16, z)) for z in FOLDS])]


def chest():
    """The game's chest, in boards of two units: the body has a floor, the lid is hollow."""
    K.bone("root", None, (0, 0, 0))
    K.bone("box", "root", (0, 0, 0))
    K.bone("lid", "box", (0, 9, 7))
    for name, pivot in BOARDS.items():
        K.bone(name, "box" if name[0] == "b" else "lid", pivot)
    K.cut(CHEST, "b_n", BODY, (-7, 0, -7), (7, 10, -5)), K.cut(CHEST, "b_s", BODY, (-7, 0, 5), (7, 10, 7))
    K.cut(CHEST, "b_e", BODY, (-7, 0, -5), (-5, 10, 5)), K.cut(CHEST, "b_w", BODY, (5, 0, -5), (7, 10, 5))
    K.cut(CHEST, "b_f", BODY, (-5, 0, -5), (5, 2, 5))
    K.cut(CHEST, "l_t", LID, (-7, 12, -7), (7, 14, 7))
    K.cut(CHEST, "l_n", LID, (-7, 9, -7), (7, 12, -5)), K.cut(CHEST, "l_s", LID, (-7, 9, 5), (7, 12, 7))
    K.cut(CHEST, "l_e", LID, (-7, 9, -5), (-5, 12, 5)), K.cut(CHEST, "l_w", LID, (5, 9, -5), (7, 12, 5))
    # an empty copy looks like any opened chest: flat and black inside
    K.bone("hollow_b", "box", (0, 10, 0)), K.bone("hollow_l", "lid", (0, 9, 0))
    K.cut(CHEST, "hollow_b", BODY, (-5, 10, -5), (5, 10, 5), ("up",)), K.cut(CHEST, "hollow_l", LID, (-5, 9, -5), (5, 9, 5), ("down",))
    K.bone("latch", "lid", (0, 11, -7))
    K.whole(CHEST, "latch", (-1, 7, -8), (2, 4, 1), (0, 0))


def tooth(bone, x, y, z, w, h, seed, up, d=1):
    """One tooth of a jaw, its root in the gum. up: it stands in the lower jaw."""
    face = ivory(seed, up)
    K.soft(bone, (x, y, z), (w, h, d), -0.04, side=face, up="σ" * w if up and d == 1 else levels("tooth", np.full((d, w), 4)), down=None if up else levels("tooth", np.full((d, w), 4)))


def mouth():
    """Gums on both rims, teeth in them, a palate under the lid, a throat in the box."""
    K.bone("gum_low", "box", (0, 10, 0)), K.bone("gum_up", "lid", (0, 9, 0))
    for bone, y, out, inn in (("gum_low", 10, "up", "down"), ("gum_up", 8, "down", "up")):
        for origin, size, at, wet in (((-7, y, -7), (14, 1, 2), (0, 0), (2, 3, 9)), ((-7, y, 5), (14, 1, 2), (5, 1), ()), ((-7, y, -5), (2, 1, 10), (3, 2), (1, 6)), ((5, y, -5), (2, 1, 10), (9, 0), (3, 8))):
            K.soft(bone, origin, size, -0.1, side=gum(4, 3, at, wet), **{out: gum(3, 4, at), inn: None})
    K.bone("throat", "box", (0, 2, 0)).cube((-5, 2, -5), (10, 8, 10), side=lambda w, h: over(shade(w, h, "throat", 5, 0, FLESH), ["γβγγβγγγβγ", "βωβββωββωβ"]), down=lambda w, h: shade(w, h, "throat", 1, 1, FLESH), up=None)
    K.grown["throat", 0] = -0.06
    ridges = [[3.2 + 1.2 * (z % 3 == 1) - 1.0 * (abs(x - 4.5) > 4) - 0.8 * (z < 2) for x in range(10)] for z in range(10)]
    K.bone("palate", "lid", (0, 11, 0)).cube((-5, 9, -5), (10, 2, 10), side=lambda w, h: shade(w, h, "throat", 5, 3, FLESH), up=levels("throat", ridges), down=None)
    K.grown["palate", 0] = -0.06

    K.bone("teeth_low", "gum_low", (0, 10.5, -5)), K.bone("teeth_up", "gum_up", (0, 8.5, -5))
    for i, (x, w, h) in enumerate(((-6, 1, 2), (-5, 2, 3), (3, 1, 2), (4, 2, 3))):
        tooth("teeth_low", x, 11, -6, w, h, i, True)
    tooth("teeth_low", -3, 11, -6, 1, 1, 7, True), tooth("teeth_low", 1, 11, -6, 1, 1, 8, True)
    for i, (z, d, h) in enumerate(((-4, 2, 2), (-1, 2, 1), (2, 1, 2))):
        tooth("teeth_low", -6, 11, z, 1, h, 11 + i, True, d)
        tooth("teeth_low", 5, 11, z + (0 if i % 2 else -1), 1, 3 - h if i else 2, 15 + i, True, d)
    for i, (x, w, h) in enumerate(((-5, 2, 3), (-3, 1, 1), (-1, 2, 2), (2, 2, 4), (4, 1, 2))):
        tooth("teeth_up", x, 8 - h, -6, w, h, 20 + i, False)
    for i, (z, d, h) in enumerate(((-4, 1, 2), (-2, 2, 1), (2, 2, 1))):
        tooth("teeth_up", -6, 8 - h, z, 1, h, 30 + i, False, d)
        tooth("teeth_up", 5, 8 - h - (i == 0), z + (i == 1), 1, h + (i == 0), 35 + i, False, d)


def tongue():
    """Ten links, one behind the other. In the file they lie folded in the throat."""
    z = ROOT[2]
    for i, (name, rest) in enumerate(zip(TONGUE, COILED)):
        wide = (6, 6, 6, 6, 6, 5, 5, 5, 4, 4)[i]
        K.bone(name, TONGUE[i - 1] if i else "box", (0, ROOT[1], z), rest)
        origin = (-wide / 2, ROOT[1] - 1, z - LINK - 0.5) if i < LINKS - 1 else (-wide / 2, ROOT[1] - 1, z - LINK + 0.5)
        K.soft(name, origin, (wide, 2, LINK + 1 - (i == LINKS - 1)), -0.03 * (i % 2) - 0.04 * i / LINKS, up=lick(i, "up"), down=lick(i, "down"), side=lick(i, "edge"))
        z -= LINK
    K.soft(TONGUE[-1], (-1, ROOT[1] - 1, z - 0.5), (2, 2, 1), -0.1, up="μμ", down="θθ", side=lick(3, "edge"))


BALL = {5: "_aaa_ aaaaa aaaab caabb _bcb_", 4: "_aa_ aaab aabb _bb_", 2: "aa ab"}
IRIS = {5: ".f. dsd .n.", 4: "fd sn", 2: "s"}


def eyes():
    """Three of them on the palate, none like the next. Each has a ball, an iris that slides over it, and a lid of its own."""
    for name, ((x, z), size, _) in EYES.items():
        ball, half = f"eye_{name}", size / 2
        K.bone(ball, "palate", (x, 11, z))
        rows = BALL[size].replace("_", ".")  # a corner left out makes it round
        edge = lambda w, h: stamp([("." + "b" * (w - 2) + ".") if size > 2 else "b" * w] * h)
        K.soft(ball, (x - half, 9, z - half), (size, 2, size), 0, down=rows, side=edge)
        n = (size + 1) // 2
        K.bone(f"iris_{name}", ball, (x, 9, z))
        K.soft(f"iris_{name}", (x - n / 2, 9, z - n / 2), (n, 0, n), 0.04, down=IRIS[size])
        K.bone(f"brow_{name}", ball, (x, 9, z - half))
        lid = shade(size, size, "gum", 1, 2, FLESH, (size, 0))
        if size > 2:
            lid[0, 0] = lid[0, -1] = lid[-1, 0] = lid[-1, -1] = 0
        K.soft(f"brow_{name}", (x - half, 9, z - half), (size, 0, size), 0.08, down=lid)


def peepers():
    """Two eyes that look out through the slit under a lid that stands a little open. They wait inside the front board, which is hollow; PEEP brings them up."""
    for name, x, wide, iris in (("a", -6, 5, "dsd dsd"), ("b", 2, 4, "sd sd")):
        n = len(iris) // 2
        K.bone(f"peep_{name}", "box", (x + wide / 2, 7, -6))
        K.soft(f"peep_{name}", (x, 7, -6), (wide, 2, 0), north=["a" * wide, "b" + "a" * (wide - 2) + "b"])
        K.bone(f"peek_{name}", f"peep_{name}", (x + wide / 2, 7, -6.02))
        K.soft(f"peek_{name}", (x + (wide - n) / 2, 7, -6.02), (n, 2, 0), north=iris)


def man():
    """The game's villager. His head comes in two along the upper edge of the mouth, and what opens there is ours."""
    K.bone("man", "root", (0, 0, 0))
    K.bone("body", "man", (0, 0, 0))
    K.whole(MAN, "body", (-4, 12, -3), (8, 12, 6), (16, 20)), K.whole(MAN, "body", (-4, 6, -3), (8, 18, 6), (0, 38), inflate=0.5)
    K.bone("head", "body", (0, 24, 0))
    K.cut(MAN, "head", HEAD, (-4, 24, -4), (4, 26, 4), ("north", "south", "east", "west", "down"))
    K.bone("skull", "head", (0, 26, 4))
    K.cut(MAN, "skull", HEAD, (-4, 26, -4), (4, 34, 4), ("north", "south", "east", "west", "up")), K.cut(MAN, "skull", NOSE)
    K.bone("arms", "body", (0, 22, 0))
    K.whole(MAN, "arms", (-4, 16, -2), (8, 4, 4), (40, 38)), K.whole(MAN, "arms", (-8, 16, -2), (4, 8, 4), (44, 22)), K.whole(MAN, "arms", (4, 16, -2), (4, 8, 4), (44, 22), mirror=True)
    K.bone("leg0", "body", (-2, 12, 0)), K.bone("leg1", "body", (2, 12, 0))
    K.whole(MAN, "leg0", (-4, 0, -2), (4, 12, 4), (0, 22)), K.whole(MAN, "leg1", (0, 0, -2), (4, 12, 4), (0, 22), mirror=True)


def man_mouth():
    """Behind the villager's face: gums, teeth and a tongue. And just under its skin a smile that does not end where it should: SMILE brings it out."""
    ring = lambda w, h: shade(w, h, "gum", 3, 3, FLESH, over="________ _χψωωψχ_ _χφυυφχ_ _φυττυφ_ _φυττυφ_ _φυττυφ_ _χφυυφχ_ ________")
    K.bone("man_low", "head", (0, 25, 0)), K.bone("man_up", "skull", (0, 26, 0))
    K.soft("man_low", (-4, 25, -4), (8, 1, 8), -0.05, up=ring)
    K.soft("man_up", (-4, 26, -4), (8, 1, 8), -0.05, down=ring)
    for i, (x, z, w, h, d) in enumerate(((-3, -3, 2, 2, 1), (0, -3, 1, 1, 1), (1, -3, 2, 3, 1), (-3, -1, 1, 1, 2), (2, 0, 1, 2, 1))):
        tooth("man_low", x, 26, z, w, h, 40 + i, True, d)
    for i, (x, z, w, h, d) in enumerate(((-3, -3, 1, 2, 1), (-1, -3, 2, 2, 1), (2, -3, 1, 1, 1), (-3, 0, 1, 1, 2), (2, -1, 1, 2, 1))):
        tooth("man_up", x, 26 - h, z, w, h, 50 + i, False, d)
    for i in range(3):
        K.bone(f"man_tongue{i + 1}", f"man_tongue{i}" if i else "man_low", (0, 26.5, 2.8 - 3 * i), (0, 0, 0) if i < 2 else (-172, 0, 0))
        K.soft(f"man_tongue{i + 1}", (-2 + (i == 2) * 0.5, 26, -0.2 - 3 * i), (4 - (i == 2), 1, 3), -0.03 * i, up=lick(i, "up"), down=lick(i, "down"), side=lick(i, "edge"))
    for s, tag, side in ((1, "l", "west"), (-1, "r", "east")):  # it runs on to the corner of the face, turns up, and goes round to the ear
        span = lambda a, b: min(a * s, b * s)
        K.bone(f"man_grin_{tag}1", "head", (2 * s, 25.5, -3.5)), K.soft(f"man_grin_{tag}1", (span(2, 4), 25, -3.5), (2, 1, 0), north="uu")
        K.bone(f"man_grin_{tag}2", "skull", (3 * s, 26, -3.5)), K.soft(f"man_grin_{tag}2", (span(3, 4), 26, -3.5), (1, 1, 0), north="u")
        K.bone(f"man_grin_{tag}3", "skull", (3.5 * s, 26.5, -4)), K.soft(f"man_grin_{tag}3", (3.5 * s, 26, -4), (0, 1, 2), **{side: "uu"})
        K.bone(f"man_grin_{tag}4", "skull", (3.5 * s, 27, -2)), K.soft(f"man_grin_{tag}4", (3.5 * s, 27, -2), (0, 1, 1), **{side: "v"})


def build():
    chest(), mouth(), tongue(), eyes(), peepers(), man(), man_mouth()


# ================================================================ postures

GAPE = 74      # how far the lid stands open when it waits
CORNERS = [np.array((x, y, z), float) for x in (-7, 7) for y in (0, 10) for z in (-7, 7)]
LID_CORNERS = [np.array((x, y, z), float) for x in (-7, 7) for y in (9, 14) for z in (-7, 7)]


def lid_turn(gape):
    return turn((-float(gape), 0, 0))


def lowest(rotation, squash, gape=None):
    """The lowest corner of the box (and of the lid, if it stands so far open) under a turn about the middle of its floor."""
    m = turn(rotation) @ np.diag(squash)
    points = [flipx(p) for p in CORNERS]
    if gape is not None:
        hinge, r = flipx((0, 9, 7)), lid_turn(gape)
        points += [hinge + r @ (flipx(p) - hinge) for p in LID_CORNERS]
    return min(float((m @ p)[1]) for p in points)


def stand(turned=(0, 0, 0), at=(0, 0, 0), flat=0.0, lift=0.0, on_lid=None):
    """The box on the ground, wherever it is tipped to. at: moved by so much. flat: squashed (above 0) or stretched (below). lift: how far off
    the ground. on_lid: how far the lid stands open, if that is what it lies on."""
    s = 1 - float(flat)
    squash = np.array((s ** -0.5, s, s ** -0.5))
    turned = np.array(turned, float)
    y = -lowest(turned, squash, on_lid) + float(lift)
    return {"box": {"rotation": turned, "position": np.array((at[0], y + at[1], at[2]), float), "scale": squash}}


def into(point, box):
    """A place in the world as the box sees it that stands like this."""
    d = box["box"]
    m = turn(d["rotation"]) @ np.diag(d["scale"])
    return flipx(np.linalg.inv(m) @ (flipx(point) - flipx(d["position"])))


def lolling(points, box, inside=((0, 6.5, 0.5), (0, 11.4, -5), (0, 11.9, -7.6)), twist=0.0, out=1.0):
    """The tongue on its way: up through the mouth, by these places in the box, and on through these places in the world. out: 1 = there, 0 = still folded."""
    line = smoothed([ROOT, *inside, *(into(p, box) for p in points)])
    return {n: {"rotation": (a - c) * float(out)} for n, a, c in zip(TONGUE, bends(along(line), twist), COILED)}


def drawn(points, box, loose=5):
    """The same, but the tip is at the last of these places: from link `loose` on it is as long as it has to be, and the longer the thinner."""
    line = smoothed([ROOT, (0, 6.5, 0.5), (0, 11.4, -5), (0, 11.9, -7.6), *(into(p, box) for p in points)])
    long = sum(np.linalg.norm(b - a) for a, b in zip(line, line[1:]))
    pull = min(2.0, max(0.4, (long - loose * LINK) / ((LINKS - loose) * LINK)))
    ways = along(line, (LINK,) * loose + (LINK * pull,) * (LINKS - loose))
    out = {n: {"rotation": a - c} for n, a, c in zip(TONGUE, bends(ways), COILED)}
    out[TONGUE[loose]]["scale"] = (pull ** -0.35, pull ** -0.35, pull)
    return out


def gaze(open_=(1, 1, 1), look=((0, 0), (0, 0), (0, 0)), big=1.0, out=1.0):
    """The eyes a, b, c: how far each lid is up, where each iris looks (right, up: -1 to 1), how large they swell, how far they come out from under the lid."""
    layer = {}
    for (name, (_, size, reach)), o, (right, up) in zip(EYES.items(), np.broadcast_to(open_, 3), look):
        layer[f"eye_{name}"] = {"scale": (big, 1, big), "position": (0, -1.2 * out, 0)}
        layer[f"iris_{name}"] = {"position": (-reach * right, 0, -reach * up)}
        layer[f"brow_{name}"] = {"scale": (1, 1, max(0.0, 1 - float(o)))}
    return layer


# ================================================================ motion

FANG = 1.3      # awake the teeth stand further out of the gums
STRIDE = 160 / 3  # units it travels in one cycle of the hop (two leaps, a step of the game each); the client entity divides by the same number
HAUL = 20       # the same for one pull at its tongue
OUT = ((0, 5, -9.2), (0, 1.5, -11.5), (0, 1.1, -17), (0, 1.2, -22), (0, 2.4, -26))  # where the tongue lies when nothing happens
PEEP = {n: {"position": (0, 3, -0.94)} for n in ("peep_a", "peep_b")}
THIN = {n: {"scale": (1, 0.3, 1)} for n in ("gum_low", "gum_up")}


def jaw(gape, teeth=FANG):
    """The lid, and teeth that draw back into the gums as far as they must so that none comes through the wood."""
    g = float(gape)
    long = 1 + (float(teeth) - 1) * min(1.0, max(0.0, (g - 24) / 14))
    return {"lid": {"rotation": (-g, 0, 0)}, "teeth_low": {"scale": (1, long, 1)}, "teeth_up": {"scale": (1, long, 1)}}


def rattle(t, start, strong=1.0, long=0.45):
    """The teeth are loose: they are still at it when the box has come to rest."""
    u = (t - start) / long
    k = strong * (1 - u) ** 2 if 0 < u < 1 else 0.0
    return {"teeth_low": {"rotation": (0, 0, 5 * k * wave(t, 0.093)), "position": (0, 0.5 * k * abs(wave(t, 0.13)), 0)}, "teeth_up": {"rotation": (0, 0, -6 * k * wave(t, 0.107)), "position": (0, 0.6 * k * wave(t, 0.11), 0)},
            "latch": {"rotation": (-26 * k * abs(wave(t, 0.17)), 0, 0)}}


def within(pose):
    """With the lid down there is no room for loose teeth: they are quiet as long as it is shut."""
    def kept(t):
        body, limbs = pose(t)
        room = min(1.0, max(0.0, (-body.get("lid", {}).get("rotation", (0,))[0] - 16) / 12))
        for jaw_ in {"teeth_low", "teeth_up"} & set(body):
            body[jaw_] = {k: v if k == "scale" else np.array(v, float) * room for k, v in body[jaw_].items()}
        return body, limbs
    return kept


def swayed(points, t, wide=1.6, period=3.0):
    """A tongue is never quite still: a slow wave runs out along it."""
    return [(x + wide * (i + 1) / len(points) * wave(t, period, 0.17 * i), y, z) for i, (x, y, z) in enumerate(points)]


def between(a, b, u):
    return [tuple(np.array(p, float) * (1 - float(u)) + np.array(q, float) * float(u)) for p, q in zip(a, b)]


def blinks(t, *when):
    """1 = open. Shut for a moment at these times."""
    return min([1.0] + [abs(t - w) / 0.07 for w in when])


def breath(t, start, long=1.7, high=6.0):
    u = (t - start) / long
    return high * math.sin(math.pi * u) ** 2 if 0 < u < 1 else 0.0


def awake(t, box=None, points=None, eyes=None, gape=None, tongue=1.0, big=1.0, teeth=FANG):
    """What all postures of the open box have in common."""
    box = box or stand()
    return add(box, jaw(GAPE if gape is None else gape, teeth), lolling(points or OUT, box, out=tongue), eyes or gaze(1, big=big))


# ---------------------------------------------------------------- a chest

def sit(t):
    """A chest. Every five seconds it breathes, and the lid lifts by a hair."""
    return {"lid": {"rotation": (-sum(breath(t, b) for b in (1.5, 6.5, 11.5)), 0, 0)}}, {}


def trick(t):
    """The real one among its copies: it cannot hold its breath."""
    air = breath(t, 0.1, 1.0, 7.5) + breath(t, 1.35, 1.0, 7.5)
    return add({"lid": {"rotation": (-air, 0, 0)}}, {"box": {"scale": (1 + 0.004 * air, 1 - 0.002 * air, 1 + 0.004 * air)}}), {}


def shuffle(t):
    """One hop to the next block. Six ticks; the script moves the body."""
    u = min(1.0, t / 0.3)
    hop = math.sin(math.pi * u)
    flat = float(track(t, (0, 0), (0.05, 0.1, fast), (0.12, -0.05), (0.27, 0), (0.31, 0.12, fast), (0.4, 0)))
    gape = 4 * hop + float(track(t, (0.28, 0), (0.32, 3), (0.38, 0)))
    return add(stand((-6 * math.sin(2 * math.pi * u), 0, 3 * hop), flat=flat, lift=2.4 * hop), {"lid": {"rotation": (-gape, 0, 0)}}), {}


# ---------------------------------------------------------------- waking up

def reveal(t):
    """The lid creaks open for twelve ticks and something looks out; the bite lands on tick 14 (0.7 s)."""
    gape = track(t, (0, 0), (0.05, 6, fast), (0.12, 5), (0.24, 17), (0.3, 16), (0.42, 40), (0.48, 38), (0.6, 126, fast), (0.7, 0, late), (0.75, 16, fast), (0.81, 2), (0.92, 66, fast), (1.02, 60), (1.2, GAPE))
    rear = float(track(t, (0.4, 0), (0.6, 1, fast), (0.7, 0, late)))
    cut = float(track(t, (0.58, 0), (0.7, 1, late), (0.8, 1), (1.12, 0)))
    shake = wave(t, 0.075) * float(track(t, (0, 0), (0.1, 1), (0.55, 1.6), (0.62, 0)))
    flat = track(t, (0, 0), (0.04, 0.1), (0.1, 0), (0.42, 0.12), (0.58, -0.12), (0.68, -0.06), (0.72, 0.26, fast), (0.84, -0.04), (0.95, 0))
    box = stand((-24 * rear + 13 * math.sin(math.pi * min(1, max(0, (t - 0.6) / 0.16))), 1.5 * shake, 1.2 * shake), (0, 0, 4 * rear - 10 * cut), flat, lift=3 * float(track(t, (0.55, 0), (0.62, 1), (0.7, 0))))
    out = track(t, (0.88, 0), (1.14, 1))
    seen = track(t, (0.12, 0), (0.22, 0.5), (0.45, 0.6), (0.55, 1.1), (0.68, 1), (0.71, 0), (0.86, 0), (0.95, 1))
    look = (float(track(t, (0.24, -1), (0.32, 1), (0.42, 1), (0.48, 0))), 0)
    return add(awake(t, box, OUT, gaze(seen, (look, look, look), 1 + 0.25 * rear, track(t, (0.1, 0), (0.5, 1))), gape, out, teeth=track(t, (0.2, 1), (0.6, 1.5), (0.8, FANG))), rattle(t, 0.7, 1.4)), {}


def snap(t):
    """The lid falls shut on a hand (tick 2) and keeps it for 25 ticks, and the whole box shakes it like a dog a rag."""
    hold = float(track(t, (0.1, 0), (0.2, 1), (1.15, 1), (1.3, 0)))
    gape = track(t, (0, 0), (0.05, 58, fast), (0.1, 12, late), (0.14, 16), (0.2, 13), (1.25, 13), (1.42, 108, fast), (1.7, GAPE))
    jerk = wave(t, 0.35) * hold
    flat = track(t, (0, 0), (0.05, -0.1), (0.11, 0.2, fast), (0.2, 0), (1.25, 0.05), (1.4, -0.08), (1.55, 0))
    box = stand((6 * hold - 5 * abs(jerk), 17 * jerk, 7 * jerk), (1.5 * jerk, 0, -2 * hold), flat, lift=1.6 * abs(wave(t, 0.35, 0.25)) * hold)
    glare = scaled(PEEP, float(track(t, (0.12, 0), (0.18, 1), (1.24, 1), (1.3, 0))))
    look = {"peek_a": {"position": (0.8 * jerk, 0, 0)}, "peek_b": {"position": (0.8 * jerk, 0, 0)}}
    return add(awake(t, box, OUT, gaze(track(t, (1.25, 0), (1.4, 1)), out=track(t, (1.2, 0), (1.4, 1))), gape, track(t, (1.38, 0), (1.7, 1)), teeth=track(t, (0, 1), (0.05, 1.5), (1.7, FANG))),
               glare, look, scaled(THIN, float(track(t, (0.1, 0), (0.15, 1), (1.2, 1), (1.3, 0)))), rattle(t, 0.1, 1.2)), {}


def shut(t):
    """The tongue goes in, the lid comes down, and there is a chest. It is shut after six ticks."""
    gape = track(t, (0, GAPE), (0.08, 96), (0.26, 0, late), (0.31, 5, fast), (0.37, 0))
    flat = track(t, (0, 0), (0.1, -0.06), (0.26, 0), (0.29, 0.16, fast), (0.35, -0.03), (0.4, 0))
    return add(awake(t, stand(flat=flat), OUT, gaze(track(t, (0.05, 1), (0.2, 0)), out=track(t, (0.05, 1), (0.22, 0))), gape, track(t, (0, 1), (0.17, 0, fast)), teeth=track(t, (0.05, FANG), (0.24, 1)))), {}


# ---------------------------------------------------------------- awake

def idle(t):
    """It waits, tongue on the ground. Eyes that do not agree; once it tastes the air, once its teeth chatter."""
    b, c = wave(t, 3), wave(t, 3, 0.18)
    taste = float(track(t, (3.3, 0), (3.6, 1), (4.0, 1), (4.16, 0, late)))
    slap = float(track(t, (4.12, 0), (4.17, 1, fast), (4.35, 0)))
    points = swayed(OUT, t)
    up = [(0, 6.5, -10), (0, 7 + 1.5 * wave(t, 0.3), -15), (0, 10 + 2 * wave(t, 0.3, 0.2), -19), (0, 14 + 3 * wave(t, 0.3, 0.35), -20), (0, 18 + 3 * wave(t, 0.3, 0.45), -18)]
    points = between(points, up, taste)
    chatter = float(track(t, (4.9, 0), (4.95, 1), (5.3, 1), (5.4, 0))) * abs(wave(t, 0.2))
    a = (float(track(t, (0.7, 0), (0.76, -1), (2.0, -1), (2.06, 0.6), (3.2, 0.6), (3.26, 0), (5.6, 0))), float(track(t, (2.0, 0), (2.06, 0.5), (3.3, 0.5), (3.4, 1), (4.1, 1), (4.2, 0))))
    e = (float(track(t, (1.2, 0), (1.26, 1), (2.7, 1), (2.76, -0.8), (4.6, -0.8), (4.66, 0))), float(track(t, (1.2, 0), (1.26, -0.7), (2.7, -0.7), (2.76, 0.3), (4.6, 0.3), (4.66, 0))))
    d = (float(track(t, (0.4, 0), (0.45, 0.8), (1.6, 0.8), (1.65, -0.8), (3.0, -0.8), (3.05, 0.4), (5.2, 0.4), (5.25, 0))), 0)
    eyes_ = gaze((blinks(t, 1.0, 5.55), blinks(t, 2.5, 4.14), blinks(t, 3.7)), (a, e, d), 1 + 0.02 * b)
    box = stand((1.6 * c - 5 * taste + 3 * slap, 1.5 * wave(t, 6), 1.3 * wave(t, 6, 0.1)), flat=0.014 * b + 0.05 * slap)
    return add(awake(t, box, points, eyes_, GAPE + 4 * c + 10 * taste - 7 * slap - 30 * chatter), rattle(t, 4.9, 0.6, 0.9)), {}


def play(t):
    """The other way to wait: it shuts, as if nobody had noticed, looks whether you are still there, and gives up."""
    gone = float(track(t, (0.5, 0), (0.78, 1), (3.5, 1), (3.95, 0)))
    gape = track(t, (0, GAPE), (0.55, GAPE), (0.68, 92), (0.88, 0, late), (0.94, 7, fast), (1.02, 0), (1.75, 0), (2.0, 12.6), (3.0, 12.6), (3.07, 0, fast), (3.35, 0), (3.52, 118, fast), (3.8, 66), (4.1, GAPE), (6, GAPE))
    flat = 0.014 * wave(t, 3) * (1 - gone) + float(track(t, (0.8, 0), (0.92, 0.18, fast), (1.05, 0), (3.2, 0), (3.36, 0.14), (3.5, -0.12, fast), (3.75, 0.03), (3.95, 0)))
    peep = float(track(t, (1.8, 0), (2.0, 1), (3.0, 1), (3.05, 0)))
    side = float(track(t, (2.1, -1), (2.2, 1), (2.55, 1), (2.65, -1), (2.95, -1)))
    look = {"peek_a": {"position": (0.9 * side, 0, 0)}, "peek_b": {"position": (0.9 * side, 0, 0)}}
    lids = track(t, (0.6, 1), (0.8, 0), (3.4, 0), (3.5, 1))
    lids = (min(float(lids), blinks(t, 4.9)), min(float(lids), blinks(t, 5.3)), float(lids))
    calm = 1 - gone
    box = stand((1.6 * wave(t, 3, 0.18) * calm, 1.5 * wave(t, 6) * calm, 1.3 * wave(t, 6, 0.1) * calm), flat=flat, lift=1.6 * float(track(t, (3.36, 0), (3.46, 1, fast), (3.6, 0))))
    out = add(awake(t, box, swayed(OUT, t), gaze(lids, out=1 - gone), float(gape) + 4 * wave(t, 3, 0.18) * (1 - gone), 1 - gone, teeth=FANG - (FANG - 1) * gone), scaled(PEEP, peep), look, scaled(THIN, peep))
    return add(out, rattle(t, 0.88, 1.0), rattle(t, 3.6, 0.8)), {}


def walk(t):
    """A heavy box in a hurry: it crouches, leaps, and comes down hard. The lid claps with every landing, the teeth rattle after it, the tongue
    flies beside it out of the corner of the mouth. Two leaps to a cycle, one leaning left, one right."""
    p = (2 * t) % 1.0
    side = 1 if t < 0.5 else -1
    air = min(1.0, max(0.0, (p - 0.36) / 0.64))
    ahead, _ = step_of(p, STRIDE / 2, 0.36)
    up = 8.5 * math.sin(math.pi * air) ** 0.85 if air > 0 else 0.0
    flat = track(p, (0, -0.05), (0.06, 0.26, fast), (0.17, 0.02), (0.27, 0.17), (0.38, -0.15, fast), (0.6, -0.02), (1, -0.05))
    pitch = track(p, (0, 10), (0.05, 0, fast), (0.25, 4), (0.4, -13, fast), (0.7, -3), (1, 10))
    lean = side * float(track(p, (0, 3), (0.07, 0), (0.36, 0), (0.62, 6), (1, 3)))
    gape = track(p, (0, 108), (0.055, 20, late), (0.12, 52, fast), (0.2, 44), (0.36, 58), (0.44, 48), (0.75, 92), (1, 108))
    box = stand((pitch, 0.7 * lean, lean), (0, 0, -ahead), flat, lift=up)
    fly = float(track(p, (0, 1), (0.12, 0, fast), (0.36, 0.05), (0.62, 1), (1, 1)))
    drop = [(10.5, 7, -2), (11.5, 3.2, 1), (12, 2.0, 5), (12.4, 1.6, 9)]
    high = [(11, 13.5, 0), (13.5, 17 + 2 * wave(p, 0.5), 4), (14, 19 + 3 * wave(p, 0.5, 0.2), 9), (15, 19 + 4 * wave(p, 0.5, 0.35), 14)]
    high = [(x, y + up * 0.55, z - ahead) for x, y, z in high]
    drop = [(x, y, z - ahead) for x, y, z in drop]
    eyes_ = gaze((1, 1, 1), ((0, 0.4), (0, 0.4), (0, 0.4)), 1 + 0.18 * float(track(p, (0, 0), (0.05, 1, fast), (0.25, 0), (1, 0))))
    tail = lolling(between(drop, high, fly), box, inside=((1.5, 7, 0.5), (4.2, 11.4, -2.4), (8.2, 11.9, -3)))
    return add(box, jaw(gape), tail, eyes_, rattle(p * 0.5, 0.03, 1.3, 0.3)), {}


def step_of(p, reach, duty):
    """How far ahead of its middle a body is that stands still for `duty` of the cycle and leaps the rest."""
    half = reach * duty / 2
    if p < duty:
        return half - 2 * half * p / duty, 0.0
    u = (p - duty) / (1 - duty)
    return -half + 2 * half * (u * 0.65 + 0.35 * smooth(u)), 0.0


def haul(t):
    """No legs: it throws its tongue over its head, the tongue holds on to the ground, and pulls the box after it."""
    hold, let = 0.2, 0.84
    gone = float(track(t, (0.32, 0), (0.48, 0.3), (0.82, 1)))                # how much of the way the box has gone
    box_z = -(gone - t) * HAUL - 4
    tip = -36 + HAUL * (max(hold, min(t, let)) - 0.5)                       # it stays where it was put down, so in our eyes it comes back
    fling = float(track(t, (0, 0.05), (0.07, 0), (hold, 1, late), (let, 1), (1.0, 0.05, fast)))
    pull = float(track(t, (0.22, 0), (0.34, 1), (0.72, 1), (0.86, 0)))
    idle_ = float(track(t, (0, 1), (0.2, 0), (0.86, 0), (1, 1)))
    scrape = wave(t, 0.11) * pull
    box = stand((7 * pull - 6 * idle_, 2.2 * scrape, 1.6 * scrape), (0.3 * scrape, 0, box_z), 0.05 * pull - 0.03 * idle_)
    curl = [(0, 15, box_z - 11.5), (0, 20, box_z - 11), (0, 23.5, box_z - 8), (0, 24.5, box_z - 3.5), (0, 23.5, box_z + 0.5)]
    sag = 2.6 * float(track(t, (0.3, 0), (0.45, 0.2), (let, 1)))
    lip = box_z - 11
    down = [(0, 9.6 - 0.6 * sag, lip), (0, 7.2 - 1.5 * sag, lip + (tip - lip) * 0.3), (0, 4.6 - sag, lip + (tip - lip) * 0.6), (0, 1.6, lip + (tip - lip) * 0.88), (0, 1.1, tip)]
    look = (0, float(track(t, (0, 0.6), (0.2, -0.6), (0.8, -0.6), (1, 0.6))))
    strain = float(track(t, (0.2, 1), (0.36, 0.55), (0.75, 0.55), (0.9, 1)))
    return add(box, jaw(GAPE - 16 * pull + 14 * idle_ + 4 * scrape), drawn(between(curl, down, fling), box), gaze(strain, (look, look, look)), rattle(t, 0.3, 0.5, 0.6)), {}


# ---------------------------------------------------------------- the fight

def bite(t):
    """Up on its hind edge with the lid flung open, and down. It lands on tick 11 (0.54 s)."""
    wind = float(track(t, (0, 0), (0.28, 1, fast), (0.44, 1.08), (0.54, 0, late)))
    cut = float(track(t, (0.42, 0), (0.54, 1, late), (0.62, 1), (0.88, 0)))
    gape = track(t, (0, GAPE), (0.28, 122, fast), (0.44, 130), (0.54, 0, late), (0.58, 15, fast), (0.63, 2), (0.74, 60, fast), (0.9, GAPE))
    shake = wave(t, 0.08) * float(track(t, (0.22, 0), (0.34, 1), (0.46, 0)))
    flat = track(t, (0, 0), (0.08, 0.12), (0.26, -0.1), (0.44, -0.04), (0.52, -0.1), (0.57, 0.27, fast), (0.68, -0.04), (0.78, 0))
    fall = math.sin(math.pi * min(1.0, max(0.0, (t - 0.45) / 0.13)))
    box = stand((-26 * wind + 16 * fall, 0, 2.5 * wind + 1.4 * shake), (0.4 * shake, 0, 4 * wind - 12 * cut), flat, lift=3.5 * fall)
    curl = [(0, 13, -11), (0, 17, -12), (0, 20, -9), (0, 21, -5), (0, 20, -2)]
    out = track(t, (0, 1), (0.28, 0.8), (0.46, 0.7), (0.52, 0), (0.7, 0), (0.9, 1))
    eyes_ = gaze(track(t, (0.5, 1), (0.54, 0), (0.62, 0), (0.7, 1)), ((0, -0.4 * wind),) * 3, 1 + 0.25 * wind)
    return add(awake(t, box, between(OUT, curl, wind if t < 0.54 else 0), eyes_, gape, out, teeth=FANG + 0.3 * wind), rattle(t, 0.54, 1.5, 0.36)), {}


SHOT = 0.7      # tick 14


def lash(t):
    """The tongue: it sucks it in and swells for 14 ticks (0.7 s), shoots it out, reels in what it caught, and the jaws fall shut on tick 26 (1.3 s).
    How far it goes comes from variable.reach, see finish()."""
    load = float(track(t, (0, 0), (0.22, 1, fast), (0.64, 1.12), (0.72, 0, late)))
    out = float(track(t, (0.66, 0), (0.72, 1, fast), (1.02, 1), (1.2, 0)))
    gulp = float(track(t, (1.14, 0), (1.3, 1, late), (1.42, 0.9), (1.75, 0)))
    tired = float(track(t, (1.5, 0), (1.75, 1), (2.0, 1), (2.3, 0)))
    gape = track(t, (0, GAPE), (0.1, 40), (0.3, 34), (0.6, 44), (0.7, 112, fast), (1.1, 100), (1.18, 124), (1.3, 0, late), (1.35, 16, fast), (1.42, 2), (1.54, 58, fast), (1.75, 50), (2.3, GAPE))
    shake = wave(t, 0.075) * float(track(t, (0.15, 0), (0.6, 1.3), (0.7, 0)))
    pant = wave(t, 0.28) * tired
    flat = float(track(t, (0, 0), (0.2, 0.14), (0.62, 0.2), (0.7, -0.14, fast), (0.85, 0), (1.18, -0.05), (1.33, 0.27, fast), (1.45, 0), (1.75, 0.08), (2.3, 0))) + 0.03 * pant
    box = stand((-13 * load + 5 * tired + 14 * math.sin(math.pi * min(1.0, max(0.0, (t - 1.2) / 0.14))), 0, 1.4 * shake), (0.35 * shake, 0, 4 * load - 3 * out - 8 * gulp), flat)
    straight_ = {n: {"rotation": -c} for n, c in zip(TONGUE, COILED)}
    if SHOT - 0.04 <= t <= 1.2:  # dead straight, so that it can be drawn long
        tail = add(scaled(straight_, min(1.0, out * 3)), {TONGUE[0]: {"position": (0, 8.9 * min(1.0, out * 3), 0), "rotation": np.array(box["box"]["rotation"]) * (-1, 0, 0) * min(1.0, out * 3)}})
    else:
        tail = lolling(between(OUT, [(0, 8, -9.4), (0, 4, -11), (0, 1.4, -13), (0, 1.1, -18), (0, 1.1, -23)], tired), box, out=track(t, (0, 1), (0.16, 0, fast), (1.49, 0), (1.76, 1)))
    eyes_ = gaze(track(t, (0, 1), (0.2, 0.75), (0.6, 0.7), (0.68, 1), (1.26, 1), (1.3, 0), (1.45, 0), (1.6, 0.45), (2.05, 0.5), (2.3, 1)), ((0, 0.2 * load - 0.6 * tired),) * 3, 1 + 0.3 * out)
    return add(box, jaw(float(gape) + 6 * pant, FANG), tail, eyes_, rattle(t, 1.3, 1.5)), {}


def stagger(t):
    """Thrown back on its hind edge, tongue flying, and down again with a thud. Sixteen ticks."""
    k = float(track(t, (0, 0), (0.1, 1, fast), (0.26, 0.9), (0.42, 0, late)))
    away = float(track(t, (0, 0), (0.12, 1, fast), (0.42, 1), (0.8, 0)))
    gape = track(t, (0, GAPE), (0.06, 10, fast), (0.16, 118, fast), (0.38, 104), (0.44, 14, late), (0.54, 60), (0.8, GAPE))
    flat = track(t, (0, 0), (0.05, 0.16), (0.14, -0.08), (0.4, 0), (0.46, 0.24, fast), (0.58, -0.03), (0.68, 0))
    daze = float(track(t, (0.44, 0), (0.5, 1), (0.8, 0)))
    box = stand((-30 * k, 24 * k + 5 * wave(t, 0.16) * daze, 15 * k), (-3 * away, 0, 7 * away), flat, lift=2.5 * k)
    whip = [(8, 14, -8), (13, 18, -9), (17, 21, -7), (20, 21, -4), (23, 19, -1)]
    roll = (math.cos(t * 26) * daze, math.sin(t * 26) * daze)
    eyes_ = gaze(track(t, (0, 1), (0.04, 0, fast), (0.2, 0.2), (0.44, 0.3), (0.52, 0.9), (0.8, 1)), (roll, (-roll[0], roll[1]), roll), 1.1)
    return add(awake(t, box, between(OUT, whip, min(1.0, k * 1.2)), eyes_, gape), rattle(t, 0.44, 1.5, 0.36), rattle(t, 0.02, 1.0, 0.3)), {}


def lying(shaken, gape):
    """The box upside down on its open lid. shaken: how the lid lies on the ground (pitch, yaw, roll)."""
    pitch, yaw, roll = shaken
    m = turn((pitch, yaw, 180 + roll)) @ lid_turn(gape).T
    return angles(m, (0, 0, 180))


def found(t):
    """Caught: it goes up like a frightened cat, turns over in the air, comes down on its lid (0.3 s) and cannot get up: it rocks like a beetle,
    the box flapping on the lid, the tongue slapping the ground. At last a kick rights it."""
    turned = float(track(t, (0.04, 0), (0.27, 1, straight), (1.7, 1), (1.94, 0, straight)))             # it rolls back the way it came: a full turn would unwind when the next clip fades in
    flap = float(track(t, (0.3, 0), (0.42, 1), (1.6, 1), (1.7, 0)))
    gape = float(track(t, (0, 0), (0.06, 96, fast), (0.24, 70), (0.3, 16, late), (0.42, 40), (1.6, 40), (1.68, 6), (1.78, 90, fast), (1.94, 24, late), (2.0, 50))) + 24 * wave(t, 0.4, 0.05) * flap
    rock = 11 * wave(t, 0.8, 0.1) * flap
    lift = float(track(t, (0, 0), (0.12, 17, fast), (0.28, 0, late), (0.33, 2), (0.38, 0), (1.68, 0), (1.82, 15, fast), (1.94, 0, late))) + 1.4 * max(0.0, wave(t, 0.4, 0.3)) * flap
    down = float(track(t, (0.22, 0), (0.3, 1), (1.68, 1), (1.76, 0)))
    flat = track(t, (0, 0), (0.04, 0.16), (0.1, -0.12), (0.27, 0), (0.32, 0.24, fast), (0.42, 0), (1.62, 0), (1.7, 0.14), (1.78, -0.08), (1.93, 0), (1.96, 0.22, fast), (2.05, 0))
    upside = lying((4 * wave(t, 0.4, 0.2) * flap, 7 * wave(t, 1.6) * flap, rock), gape)
    spin = np.array((0, 0, 180 * turned))
    rotation = spin * (1 - down) + upside * down
    box = stand(rotation, flat=flat, lift=lift, on_lid=gape)
    hit = wave(t, 0.8, -0.25)                                             # left and right; it is down on every eighth tick, like the slap you hear
    air = abs(wave(t, 0.8))
    slaps = [(6.5 * hit, 3 + 5 * air, -15), (11 * hit, 2 + 8 * air, -18), (15 * hit, 1.5 + 11 * air, -19)]
    scream = [(2, 22, -13), (-2, 27, -11), (1, 31, -10)]
    hinge = np.array((0, 9, 7), float)
    rim = hinge + lid_turn(gape) @ (np.array((0, 6.4, -8.6)) - hinge)      # just over the edge of the lid, wherever that is
    mouth_at = ((0, 6.5, 0.5), tuple(between([(0, 11.4, -5)], [tuple(rim * 0.5 + np.array((0, 8.5, -1)) * 0.5)], down)[0]), tuple(between([(0, 11.9, -7.6)], [rim], down)[0]))
    tail = lolling(between(scream, slaps, down), box, inside=mouth_at, out=track(t, (0, 0), (0.1, 1, fast), (1.62, 1), (1.72, 0.2), (1.85, 0.4), (2.1, 1)))
    roll = [(wave(t, 0.37, i * 0.3), wave(t, 0.29, i * 0.2)) for i in range(3)]
    return add(box, jaw(gape), tail, gaze(track(t, (0, 0), (0.06, 1, fast)), roll, 1.2), rattle(t, 0.3, 1.5, 0.5), rattle(t, 0.7, 0.7, 0.8), rattle(t, 1.94, 1.2, 0.3)), {}


def choke(t):
    """It licks up the emerald and swallows it (tick 10), and it goes down the wrong way: it swells like a frog and coughs, every nine ticks."""
    lap = float(track(t, (0.12, 0), (0.28, 1, fast), (0.4, 1), (0.5, 0)))
    bad = float(track(t, (0.72, 0), (0.86, 1), (3.5, 1), (3.75, 0)))
    n = (t - 0.9) % 0.45 / 0.45                                          # 0 = the cough
    cough = float(track(n, (0, 1), (0.35, 0), (0.55, 0), (0.97, -1), (1, 1))) * (bad if t > 0.86 else 0) * float(track(t, (0.9, 1), (3.5, 0.7)))
    burst, swell = max(0.0, cough), max(0.0, -cough)
    gape = float(track(t, (0, 0), (0.12, 60, fast), (0.4, 78), (0.5, 0, late), (0.56, 8), (0.62, 0), (0.78, 4), (0.88, 60), (3.5, 62), (3.8, GAPE))) + bad * (58 * burst - 34 * swell)
    gulp = float(track(t, (0.48, 0), (0.56, 1), (0.7, 0)))
    flat = 0.16 * gulp + bad * (0.2 * burst - 0.16 * swell)
    box = stand((9 * lap - 6 * gulp + bad * (12 * burst - 9 * swell), 4 * wave(t, 0.9) * bad, 5 * wave(t, 0.9, 0.2) * bad), (0, 0, -2 * lap + bad * (2 * swell - 3 * burst)), flat, lift=2.6 * bad * burst * float(track(n, (0, 0), (0.12, 1), (0.3, 0), (1, 0))))
    reach = [(0, 4, -10), (0, 1.3, -14), (0, 1.1, -20), (0, 1.6, -25), (0, 4, -27)]
    spat = [(0, 10, -12), (0, 8, -17), (1, 5, -21), (0, 3, -25), (-1, 2, -28)]
    limp = [(0, 5, -9.2), (1.5, 1.6, -11), (3, 1.1, -14), (4, 1.1, -18), (2, 1.1, -21)]
    points = between(reach, between(limp, spat, burst), 1 if t > 0.6 else 0)
    out = track(t, (0.05, 0), (0.22, 1, fast), (0.4, 1), (0.49, 0), (0.8, 0), (0.92, 1), (3.8, 1))
    cross = float(track(t, (0.6, 0), (0.8, 1), (3.5, 1), (3.7, 0)))      # both big eyes look at the thing in the throat
    eyes_ = gaze(track(t, (0, 0), (0.1, 1, fast)), ((-cross, -cross), (cross, -cross), (cross, 0)), 1 + 0.35 * bad * (0.4 + swell))
    chest_ = add(box, jaw(gape), lolling(points, box, out=out), eyes_, rattle(t, 0.5, 1.0, 0.3))
    return add(chest_, rattle((t - 0.9) % 0.45, 0.0, 1.2 * bad, 0.3)), {}


# ---------------------------------------------------------------- the end

def fade(t):
    """Daylight. It shuts, trembles, and the ground takes it. When only the lid is left it takes one more look round."""
    u = float(track(t, (0, 0), (0.22, 1)))
    down = float(track(t, (0.3, 0), (0.56, 8.6), (0.7, 9.4), (0.87, 14.6, late)))
    shiver = wave(t, 0.09) * float(track(t, (0.2, 0), (0.34, 1), (0.9, 0.4)))
    gape = track(t, (0, GAPE), (0.24, 0, late), (0.28, 5), (0.33, 0), (0.48, 0), (0.55, 12.6), (0.74, 12.6), (0.79, 0, late))
    peep = float(track(t, (0.48, 0), (0.55, 1), (0.74, 1), (0.78, 0)))
    side = float(track(t, (0.56, -1), (0.6, 1), (0.66, 1), (0.7, -1)))
    look = {"peek_a": {"position": (0.9 * side, 0, 0)}, "peek_b": {"position": (0.9 * side, 0, 0)}}
    box = stand((0, 2.4 * shiver, 1.2 * shiver), (0.5 * shiver, -down, 0), track(t, (0.2, 0), (0.27, 0.12, fast), (0.4, 0)))
    gone = (0, 0, 0) if t >= 0.88 else (1, 1, 1)
    out = awake(t, box, OUT, gaze(1 - u, out=1 - u), gape, track(t, (0, 1), (0.16, 0, fast)), teeth=FANG - (FANG - 1) * u)
    return add(out, scaled(PEEP, peep), look, scaled(THIN, peep), {"root": {"scale": gone}}), {}


def apart(k):
    """The boards fall away from what is inside, each to its own side: 0 = as it was, 1 = flat on the ground."""
    fall = 90 * k ** 2
    return {
        "b_n": {"rotation": (fall, 5 * k, 0), "position": (0, 0.6 * k, -2.5 * k)}, "b_s": {"rotation": (-fall, -7 * k, 0), "position": (0, 0.6 * k, 2 * k)},
        "b_e": {"rotation": (0, 6 * k, -fall), "position": (-2 * k, 0.6 * k, 0)}, "b_w": {"rotation": (0, -4 * k, fall), "position": (2.5 * k, 0.6 * k, 0)},
    }


def die(t):
    """It throws its lid wide open once more, the boards fall off, and what sat in them has nothing to hold it up."""
    leap = float(track(t, (0, 0), (0.1, 1, fast), (0.26, 0, late)))
    burst = float(track(t, (0.2, 0), (0.46, 1, straight)))
    slump = float(track(t, (0.36, 0), (0.62, 1), (0.66, 0.9), (0.72, 1)))
    gone = float(track(t, (0.7, 0), (1.0, 1, late)))
    shake = wave(t, 0.06) * float(track(t, (0, 0), (0.06, 1), (0.3, 0)))
    box = stand((-10 * leap, 2 * shake, 2 * shake), flat=-0.12 * leap, lift=4 * leap)
    stiff = [(0, 17, -8.5), (0, 22, -9), (0, 27, -8), (0, 32, -8), (0, 36, -7)]
    flop = [(1, 5, -10), (3, 1.4, -13), (6, 1.1, -17), (10, 1.1, -19), (14, 1.1, -19)]
    points = between(between(OUT, stiff, float(track(t, (0, 0), (0.12, 1, fast)))), flop, float(track(t, (0.24, 0), (0.42, 1, late))))
    gape = track(t, (0, GAPE), (0.1, 128, fast), (0.24, 118), (0.5, 170, late), (0.55, 164), (0.6, 170))
    eyes_ = gaze(track(t, (0, 1), (0.3, 1), (0.6, 0)), ((0, 1.0), (0, 1.0), (0, 1.0)), 1 + 0.3 * leap)
    flesh_ = {n: {"scale": (1 + 0.1 * slump, 1 - 0.62 * slump, 1 + 0.1 * slump)} for n in ("throat",)}
    soft = add(box, jaw(gape), lolling(points, box), eyes_, apart(burst), flesh_, {
        "gum_low": {"position": (0, -5 * slump, 0), "rotation": (0, 0, 4 * slump)}, "lid": {"position": (0, -5.4 * slump, 3 * slump)}, "root": {"scale": (1 + 0.12 * gone, 1 - 0.95 * gone, 1 + 0.12 * gone)}})
    return add(soft, rattle(t, 0.3, 1.5, 0.4)), {}


def crumble(t):
    """A copy that was touched: it snaps at the hand (tick 3), and there is nothing in it. Its boards fall apart on tick 5."""
    gape = track(t, (0, 0), (0.08, 62, fast), (0.15, 0, late), (0.19, 12, fast), (0.25, 4), (0.45, 30))
    burst = float(track(t, (0.23, 0), (0.45, 1, straight)))
    gone = float(track(t, (0.4, 0), (0.6, 1, late)))
    lift = 2.2 * math.sin(math.pi * min(1.0, t / 0.15))
    box = stand((-5 * math.sin(math.pi * min(1.0, t / 0.15)), 0, 0), flat=track(t, (0, 0), (0.1, -0.06), (0.17, 0.2, fast), (0.25, 0)), lift=lift)
    fall = {"lid": {"rotation": (-float(gape), 14 * burst, 9 * burst), "position": (0, 1.5 * math.sin(math.pi * min(1.0, burst)) - 8.6 * burst ** 2, 0)}, "hollow_b": {"scale": (0, 0, 0) if burst > 0 else (1, 1, 1)},
            "root": {"scale": (1 + 0.1 * gone, 1 - 0.97 * gone, 1 + 0.1 * gone)}}
    return add(box, apart(burst), fall), {}


# ---------------------------------------------------------------- a villager

SMALL = 0.9375  # the game draws its villagers this much smaller than their model


def man_idle(t):
    """He does what the game's villagers do, and nothing else: their own clips move him. Only the smile is ours, see finish()."""
    return {}, {}


def man_reveal(t):
    """The head comes open at the mouth like a lid. Same beat as reveal: he bites on tick 14. Meanwhile the box has come up round his feet, and
    now it swallows him: he is crushed down into it, and the lid claps shut over him."""
    gape = track(t, (0, 0), (0.08, -3), (0.2, 26), (0.27, 22), (0.42, 58), (0.47, 54), (0.6, 138, fast), (0.7, 0, late), (0.75, 24, fast), (0.84, 70), (0.95, 20))
    nod = float(track(t, (0, 0), (0.1, 1), (0.5, 0.4), (0.6, 0)))
    rear = float(track(t, (0.42, 0), (0.6, 1, fast), (0.7, 0, late)))
    bow = float(track(t, (0.58, 0), (0.7, 1, late), (0.74, 0.96), (0.84, 0)))
    down = float(track(t, (0.76, 0), (0.94, 1, late)))
    grow = float(track(t, (0.58, 0), (0.72, 1.1, fast), (0.8, 1)))
    shake = wave(t, 0.075) * float(track(t, (0.05, 0), (0.2, 1), (0.55, 1.6), (0.62, 0)))
    lean = -20 * rear + 72 * bow                                          # from the hips: the legs stand where they stood
    a = math.radians(lean)
    man_ = {
        "man": {"scale": (1 - 0.38 * down, 1 - 0.74 * down, 1 - 0.1 * down) if down < 1 else (0, 0, 0)},
        "body": {"rotation": (lean, 1.5 * shake, 1.2 * shake), "position": (0, 12 - 12 * math.cos(a), 12 * math.sin(a))}, "leg0": {"rotation": (-lean, 0, 0)}, "leg1": {"rotation": (-lean, 0, 0)},
        "head": {"rotation": (8 * nod - 14 * rear - 34 * bow, 6 * shake, 10 * nod + 3 * shake)}, "skull": {"rotation": (-float(gape), 0, 0)},
        "arms": {"rotation": (26 * rear - 50 * bow - 70 * float(track(t, (0.76, 0), (0.86, 1))), 0, 2 * shake), "position": (0, 1.5 * rear, 0)},
        "man_low": {"scale": (1, 1 + 0.35 * rear, 1)}, "man_up": {"scale": (1, 1 + 0.35 * rear, 1)},
    }
    lick_ = float(track(t, (0.2, 0), (0.45, 1), (0.64, 1), (0.69, 0), (0.76, 0), (0.84, 1)))
    man_ |= {"man_tongue1": {"rotation": (-34 * lick_, 0, 0)}, "man_tongue2": {"rotation": (30 * lick_ + 6 * wave(t, 0.2), 8 * wave(t, 0.33) * lick_, 0)}, "man_tongue3": {"rotation": (200 * lick_, 0, 0)}}
    lid = track(t, (0.58, 100), (0.72, 124, fast), (0.86, 112), (0.96, 0, late), (1.06, 104, fast), (1.2, GAPE))
    flat = track(t, (0.62, 0), (0.8, -0.1), (0.97, 0.26, late), (1.06, -0.1, fast), (1.16, 0))
    small = max(0.001, grow)
    chest_ = awake(t, stand(flat=flat), OUT, gaze(track(t, (0.98, 0), (1.06, 1)), out=track(t, (0.98, 0), (1.06, 1))), lid, track(t, (1.0, 0), (1.2, 1)), teeth=track(t, (0.95, 1), (1.1, FANG)))
    return add(chest_, {"box": {"scale": (small, small, small)}}, man_, rattle(t, 0.96, 1.4, 0.3)), {}


def man_fold(t):
    """He was seen through: no scene, he just drops into the box that was in him all the time. Six ticks, driven by variable.fold."""
    u = t / 0.3
    down = u ** 1.6
    return {"man": {"scale": (1 - 0.25 * u, max(0.02, 1 - 0.98 * down), 1 - 0.25 * u), "position": (0, 5 * math.sin(math.pi * u), 0)}, "skull": {"rotation": (-120 * math.sin(math.pi * min(1.0, u * 1.2)), 0, 0)},
            "arms": {"rotation": (-60 * u, 0, 0)}, "head": {"rotation": (0, 0, 14 * u)}}, {}


def finish(clips):
    """What only the game can know: how far away the prey is, how close the player looks, where the target stands."""
    clips["walk"]["anim_time_update"] = clips["haul"]["anim_time_update"] = "variable.walk"
    for name in ("sit", "idle", "play"):
        clips[name]["anim_time_update"] = "variable.t"
    clips["man_fold"]["anim_time_update"] = "variable.fold * 0.3"
    # out in 0.08 s, held, and reeled in until 1.2 s; all but the last link are drawn long
    far = "(1.0 + (variable.reach - 1.0) * math.clamp((query.anim_time - 0.66) * 14.0, 0.0, 1.0) * math.clamp((1.2 - query.anim_time) * 4.0, 0.0, 1.0))"
    clips["tongue"]["bones"][TONGUE[0]]["scale"] = [1, 1, far]
    clips["tongue"]["bones"].setdefault(TONGUE[-1], {})["scale"] = [1, 1, f"1.0 / {far}"]
    # the lid stands open a little while nobody looks, and two eyes go from side to side in the slit
    side = "math.clamp(math.sin(variable.t * 71.0) * 2.4, -1.0, 1.0) * 0.9"
    clips["peek"] = {"loop": True, "bones": {
        "lid": {"rotation": ["variable.peek * -12.6", 0, 0]},
        **{n: {"position": [0, "variable.peek * 3.0", "variable.peek * -0.94"]} for n in PEEP}, **{n: {"scale": [1, "1.0 - variable.peek * 0.7", 1]} for n in THIN},
        "peek_a": {"position": [side, 0, 0]}, "peek_b": {"position": [side, 0, 0]},
    }}
    # the villager: as small as the game's, and a smile that is a little too wide for anybody who comes close
    wide = lambda start: f"math.clamp(variable.smile * 2.6 - {start}, 0.0, 1.0)"
    grin = {}
    for s, tag in ((1, "l"), (-1, "r")):
        grin[f"man_grin_{tag}1"] = {"position": [0, 0, "variable.smile > 0.0 ? -0.53 : 0.0"], "scale": [wide("0.0"), 1, 1]}
        grin[f"man_grin_{tag}2"] = {"position": [0, 0, "variable.smile > 0.0 ? -0.53 : 0.0"], "scale": [1, wide("0.7"), 1]}
        grin[f"man_grin_{tag}3"] = {"position": [f"variable.smile > 0.0 ? {0.53 * s} : 0.0", 0, 0], "scale": [1, 1, wide("1.1")]}
        grin[f"man_grin_{tag}4"] = {"position": [f"variable.smile > 0.0 ? {0.53 * s} : 0.0", 0, 0], "scale": [1, 1, wide("1.6")]}
    clips["man_idle"] = {"loop": True, "bones": {"man": {"scale": SMALL}, **grin}}
    # eyes first, then the lid, then the box
    yaw, pitch = "math.clamp(query.target_y_rotation, -60.0, 60.0)", "math.clamp(query.target_x_rotation, -35.0, 35.0)"
    dart = lambda i, reach: [f"math.clamp(query.target_y_rotation * -0.04, -1.0, 1.0) * {0.7 * reach:.2f} + math.sin(variable.t * {37 + 11 * i}.0) * 0.1", 0, f"math.clamp(query.target_x_rotation * 0.05, -1.0, 1.0) * {0.7 * reach:.2f}"]
    clips["look"] = {"loop": True, "bones": {"box": {"rotation": [f"{pitch} * 0.2", f"{yaw} * 0.7", 0]}, "lid": {"rotation": [f"{pitch} * -0.3", 0, 0]}, **{f"iris_{n}": {"position": dart(i, EYES[n][2])} for i, n in enumerate(EYES)}}}
    clips["hurt"] = {"loop": True, "bones": {
        "box": {"position": [0, 0, "variable.hit * 2.6"], "rotation": ["variable.hit * -8.0", "math.sin(variable.hit * 540.0) * 7.0", "math.sin(variable.hit * 540.0) * 5.0"]},
        "lid": {"rotation": ["math.sin(variable.hit * 360.0) * 30.0", 0, 0]}, "tongue3": {"rotation": [0, "variable.hit * 30.0", 0]},
        **{f"brow_{n}": {"scale": [1, 1, "1.0 + variable.hit * 0.6"]} for n in EYES},
    }}
    return clips


def animations(rig):
    bake = lambda pose, *how: rig.bake(within(pose), *how)
    return finish({
        "sit": bake(sit, 15, 12, True), "trick": bake(trick, 2.5, 24, True), "shuffle": bake(shuffle, 0.4, 30, HOLD),
        "reveal": bake(reveal, 1.2, 40, HOLD), "snap": bake(snap, 1.7, 40, HOLD), "shut": bake(shut, 0.4, 40, HOLD),
        "idle": bake(idle, 6, 20, True), "play": bake(play, 6, 24, True), "walk": bake(walk, 1, 50, True), "haul": bake(haul, 1, 40, True),
        "bite": bake(bite, 0.9, 50, HOLD), "tongue": bake(lash, 2.3, 40, HOLD), "stagger": bake(stagger, 0.8, 40, HOLD),
        "found": bake(found, 2.1, 40, HOLD), "choke": bake(choke, 3.8, 40, HOLD), "fade": bake(fade, 0.9, 40, HOLD), "die": bake(die, 1.0, 40, HOLD),
        "crumble": bake(crumble, 0.6, 40, HOLD), "man_reveal": bake(man_reveal, 1.2, 40, HOLD), "man_fold": bake(man_fold, 0.3, 40, HOLD),
    })


def main():
    build()
    K.save(animations(K.rig()))


if __name__ == "__main__":
    main()

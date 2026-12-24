#!/usr/bin/env python3
"""Draws and rigs the Lurker (jjk:lurker): texture, geometry and every animation come from this one file.

Original art. No random noise: a clean rerun gives the same bytes.
Emissive rule of `entity_emissive_alpha`: alpha 255 = lit by the world, lower = glows on its own, 0 = cut out.

How it works
  * Limb bones hang straight down in the file and get their stance from the bone rotation.
  * A pose says where each wrist is, which way the upper limb points and to which side the second joint bends.
    The solver turns that into bone rotations, so hands and feet stay exactly where they were put.
  * Animations are exported as the difference to the stance, because Bedrock adds them to the bone rotation.

Model space as in the geometry file: 16 units = one block, the face looks to -z, the creature's left is +x.
Run:  python3 dev/tools/make_lurker.py
"""
import json
import math
import re
from pathlib import Path

import numpy as np
from PIL import Image

RP = Path(__file__).resolve().parents[2] / "JJK_RP"
WIDTH, HEIGHT = 64, 64

# ================================================================ colours

RAMPS = {  # dark to light
    "flesh": ("012345", "#1e161d #2b2029 #43323f #5A4456 #6f5566 #84677a"),
    "stone": ("ABCDEF", "#1f211d #2e302a #41453b #565b4e #6b7061 #858a77"),
    "olive": ("NOPQRS", "#1f211a #2b2e23 #3b4030 #4B5240 #5f674d #78815f"),
    "moss": ("UVWXYZ", "#262b1a #343b22 #454e2c #58633a #6d7a49 #85925c"),
    "bone": ("hijklm", "#2e2a22 #544d3e #776f57 #a39a78 #c4bb95 #dcd4b0"),
    "mouth": ("HIJKLM", "#140d11 #22151b #321a25 #4a2733 #633444 #7d4455"),
}
LETTER = {  # one letter = one colour; the lower the alpha, the more it glows
    ".": (0, 0, 0, 0), "p": (0x15, 0x16, 0x0F, 255), "q": (0x2A, 0x2F, 0x17, 255),
    "r": (0x39, 0x45, 0x1A, 230), "e": (0x7D, 0x9A, 0x2B, 130), "o": (0xA6, 0xCB, 0x38, 70), "g": (0xC8, 0xF0, 0x4A, 40), "w": (0xED, 0xFF, 0xB4, 26),
}
for letters, colours in RAMPS.values():
    for letter, c in zip(letters, colours.split()):
        LETTER[letter] = (int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16), 255)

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
    """Pixels from rows of letters."""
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


# ================================================================ the body, bone by bone

BONES = {}


class Bone:
    def __init__(self, name, parent, pivot, rest=(0, 0, 0)):
        self.name, self.parent, self.pivot, self.rest, self.cubes = name, parent, pivot, tuple(rest), []
        BONES[name] = self

    def cube(self, origin, size, **faces):
        """Faces: north (front), south, east (the creature's right), west (left), up, down. `side` = all four walls, `all` = default."""
        w, h, d = size
        full = {}
        for face, (fw, fh) in {"north": (w, h), "south": (w, h), "east": (d, h), "west": (d, h), "up": (w, d), "down": (w, d)}.items():
            paint = faces.get(face, faces.get("side" if face not in ("up", "down") else "all", faces.get("all")))
            if not fw or not fh or paint is None:
                continue
            px = paint(fw, fh) if callable(paint) else stamp(paint) if isinstance(paint, str) else paint
            assert px.shape[:2] == (fh, fw), (self.name, face, px.shape, (fh, fw))
            full[face] = px
        self.cubes.append((origin, size, full))
        return self


def flesh(top, bottom, at=(0, 0), over=None):
    return lambda w, h: shade(w, h, "flesh", top, bottom, FLESH, at, over)


def stone(top, bottom, at=(0, 0), over=None):
    return lambda w, h: shade(w, h, "stone", top, bottom, STONE, at, over)


def olive(top, bottom, at=(0, 0), over=None):
    return lambda w, h: shade(w, h, "olive", top, bottom, FLESH, at, over)


def bone(top, bottom, over=None):
    return lambda w, h: shade(w, h, "bone", top, bottom, None, (0, 0), over)


def flip(px):
    return px[:, ::-1]


def build():
    """All bones with their cubes and painted faces. Limb rests are filled in later by the solver."""
    Bone("root", None, (0, 0, 0))
    Bone("body", "root", (0, 9, 2))

    # ---- torso: ribs under a broken shell, a waist that is far too thin
    ribs = "344344343 341341341 413413412 413412412 132131121 021010010"
    Bone("chest", "body", (0, 9, 2), (8, 0, 0))
    Bone("ribs", "chest", (0, 9, -2)).cube(
        (-5, 6, -7), (10, 6, 9),
        up="0123lk3210 0123kj3210 0123lk3210 0122kj2210 0123lk3210 0123kj3210 0122lk2210 0113kj3110 0012lk2100",
        down="0012442100 1223553221 0112442110 1223553221 0112442110 1223553221 0112442110 1223443221 0111331110",
        west=ribs, east=flip(stamp(ribs)), north=flesh(3, 0, (3, 2)), south=flesh(3, 0, (9, 5)))
    Bone("plate_l", "chest", (1, 12, -3), (0, 0, 9)).cube(
        (0.5, 11.5, -8), (6, 2, 8),
        up="CDDDCB DEEDDC DEEEDC CDDDCB BBCDEX DDBBWY DEEDXY EEEEDX",
        north="XDEEXW WCDBWV", south="CDDCBB ABBAAA", west="YXEEDDCC WVCBBCBA", east="CCDDEEDX ABBABBCV", down=stone(1, 0))
    Bone("plate_r", "chest", (-1, 12, -2), (0, 0, -7)).cube(
        (-6, 11.5, -6), (5, 2, 7),
        up="BCCDC CDDED XDDEC YXDCB YDDDD XEEED DEEDD",
        north="DEFED BCDCB", south="BCDDC ABBBA", west="DEDDCCB BBCBBAA", east="BCXYDEE ABWVCDC", down=stone(1, 0))
    Bone("waist", "body", (0, 9, 2), (-9, 0, 0)).cube(
        (-2.5, 7, 1), (5, 4, 7),
        up="12k21 23l32 12j21 23k32 12l21 23j32 12k21", down="01210 12321 01210 12321 01210 12321 01110",
        west="4443344 3242324 2131213 1020102", east=flip(stamp("4443344 3242324 2131213 1020102")), north=flesh(2, 0), south=flesh(2, 0))
    BONES["waist"].cube((-1, 10.5, 2.5), (2, 2, 1), all=bone(4, 2)).cube((-1, 10.5, 5.5), (2, 2, 1), all=bone(4, 2))
    Bone("hips", "waist", (0, 9, 7), (-6, 0, 0)).cube(
        (-4, 6, 7), (8, 6, 5),
        west="34432 45431 34321 23210 12100 01000", east=flip(stamp("34432 45431 34321 23210 12100 01000")),
        south="23433432 34322343 23200232 12100121 11000011 00000000", north=flesh(1, 0), up=flesh(3, 2, (4, 1)), down=flesh(1, 0))
    BONES["hips"].cube(
        (-3.5, 11.5, 6.5), (7, 2, 5),
        up="CDDDCWV DEEDDXW DEEEDDC CDDDCCB BXYYXCB", north="DEEDDXW BCCBBWV", south="CDXYWDC ABVWVBA", west="DEEDC BBCBA", east="WXEDC VWCBB", down=stone(1, 0))

    # ---- neck and head: a flat skull, a jaw one size too big
    Bone("neck", "chest", (0, 9.5, -6), (24, 0, 0)).cube(
        (-2, 7.5, -10), (4, 4, 5), up="1k21 2l32 1k21 2l32 1j21", west="34343 23232 12121 01010", east="43434 32323 21212 10101", down=flesh(1, 0), north=flesh(2, 1), south=flesh(1, 0))
    Bone("neck2", "neck", (0, 9.5, -9.5), (8, 0, 0)).cube(
        (-1.5, 8, -14), (3, 3, 5), up="1k2 2l3 1k2 2l3 1j2", west="43434 32323 10101", east="34343 23232 01010", down=flesh(1, 0), north=flesh(1, 1), south=flesh(1, 0))
    Bone("head", "neck2", (0, 9.5, -13), (-36, 0, 0)).cube(
        (-5, 8, -22), (10, 5, 9),
        north="3443344554 4543234554 4542210001 1013343343 0010001000",
        west="455443322 344554432 233445321 233321210 011010100", east="223344554 234455443 123443332 012334321 001001010",
        south=flesh(2, 0, (5, 3)), up=flesh(2, 1),
        down="HHIIJJIIHH HIJKKKKJIH IJKLJJLKJI HIJKKKKJIH IJKLJJLKJI HIJKKKKJIH IJKLJJLKJI HIJKKKKJIH HHIJJJJIHH")
    BONES["head"].cube(
        (-6.5, 12, -21), (12, 3, 8),
        up="WVCCDDCCCCVW XWCDDDDCCDWX YXCDDDDBCDDC WCCCDDBBDDDC CDDBBBCDDEED CDEEDCCDEEED DEEEEDCCDEDD XYEEDDDXYXDD",
        north="DEEDXYEEEEDD CDDCWXDDDDCC BCBBVBCCBBBB", south="BCCCBCCCCBBC ABBBABBBBAAB AAAAAAAAAAAA",
        west="DEEDDCDC CDDCCCCB BBVBBBAA", east="CDCDDEED BCCCCDDC AABBBVBB", down=stone(1, 0))
    Bone("eye_big", "head", (3.5, 13.5, -20.5)).cube(
        (1, 11, -23.5), (5, 5, 2), north="reeer ewwge egoge eoggo reoer", west="er oe oe oe er", east="re eo eo eo re", up="reeer eooge", down="reeer eoooe")
    Bone("pupil_big", "eye_big", (3.5, 13.5, -23.5)).cube((2, 13, -23.7), (3, 1, 1), all=lambda w, h: stamp(["p" * w] * h))
    Bone("eye_mid", "head", (-3.5, 10.5, -21.2)).cube(
        (-5, 9, -23), (3, 3, 2), north="ewo ogo eoe", west="oe go oe", east="eo og eo", up="eoe oge", down="eee eoe")
    Bone("pupil_mid", "eye_mid", (-3.5, 10.5, -23)).cube((-4.5, 10, -23.2), (2, 1, 1), all=lambda w, h: stamp(["p" * w] * h))
    Bone("eye_small", "head", (4.8, 9, -18)).cube((4, 8, -19), (2, 2, 2), all="eo oe")
    Bone("jaw", "head", (0, 8.5, -14)).cube(
        (-6, 5, -24), (12, 3, 10),
        north="KLKJKKLKJKLK 344334543343 122112321121", west="KLKJKLKJIH 4443343321 2121121100", east="HIJKLKJKLK 1233433444 0011211212",
        south=flesh(2, 0), down=flesh(1, 0, (2, 4)),
        up="1HrreeerrrH1 2HreooeerIH2 2IrreerrrIH3 2IIrMMrIIJI2 3IKLMMLKIJI3 3JKMLLMKJJK3 3JKLMMLKJKJ4 4JJKLLKJKJK4 4KJJKKJJKKJ4 4KLKJKKLKJL4")
    front, side = "....m...... m...m.....m l...lm....m lm..lk.m..l kl.mklmk.lk", "..m...m m.l.m.l lmk.lmk"
    BONES["jaw"].cube((-5.5, 8, -23.4), (11, 5, 0), north=front, south=flip(stamp(front)))
    BONES["jaw"].cube((5.4, 8, -23), (0, 3, 7), west=side, east=flip(stamp(side))).cube((-5.4, 8, -23), (0, 3, 7), west=side, east=flip(stamp(side)))
    BONES["jaw"].cube((5, 7, -24.5), (1, 6, 1), side="m m m l k j", up="m", down="j").cube((-6, 7, -24.5), (1, 4, 1), side="m l k j", up="m", down="j")
    fangs = "klkkllkklk lm.lml.lml .m..m...m."
    BONES["head"].cube((-5, 5, -21.6), (10, 3, 0), north=fangs, south=flip(stamp(fangs)))

    # ---- limbs: three long segments each, bark skin, stone on the joints and forearms
    for side, s in (("l", 1), ("r", -1)):
        k = 0 if s == 1 else 7  # the two sides use different pieces of the grain

        def limb(name, parent, x, y, z, size, along=0, **paint):
            w, h, d = size
            Bone(name, parent, (s * x, y, z)).cube((s * x - w / 2, y - h + along, z - d / 2), size, **paint)

        limb(f"arm_{side}1", "chest", 5, 10, -5, (3, 10, 3), 1, side=flesh(4, 2, (k, 0)), up=flesh(4, 4), down=flesh(1, 1))
        limb(f"arm_{side}2", f"arm_{side}1", 5, 1, -5, (2, 11, 2), 1, side=olive(3, 2, (k, 3)), up=olive(4, 4), down=olive(1, 1))
        BONES[f"arm_{side}2"].cube((s * 5 - 2, -1, -7), (4, 4, 4), side=stone(4, 1, (k, 4), "WX_Y XWX_ _V__"), up=stone(4, 4, (k, 9), "XW__ YXW_ XW__ W___"), down=stone(1, 0))
        limb(f"arm_{side}3", f"arm_{side}2", 5, -9, -5, (3, 9, 3), 1, side=stone(4, 2, (k + 2, 1), "_X_ XWX _V_ ___ ___ ___ _W_"), up=stone(4, 4), down=stone(1, 1))
        Bone(f"hand_{side}", f"arm_{side}3", (s * 5, -17, -5)).cube(
            (s * 5 - 2, -18.5, -8), (4, 2, 4), up="2332 3443 2342 1231", north=flesh(3, 1), south=flesh(2, 1), west=flesh(3, 1, (4, 2)), east=flesh(3, 1, (8, 2)), down=flesh(1, 0))
        for dx, dz in ((-2, 0), (-0.5, -1), (1, 0.5)):
            BONES[f"hand_{side}"].cube((s * 5 + dx, -18.5, -12.5 + dz), (1, 1, 5), up="j k l l m", down="i i j j k", west="mllkj", east="jkllm", north="m", south="i")
        limb(f"leg_{side}1", "hips", 3.5, 9, 9.5, (4, 10, 4), 1, side=flesh(4, 1, (k + 5, 2)), up=flesh(4, 4), down=flesh(1, 1))
        limb(f"leg_{side}2", f"leg_{side}1", 3.5, 0, 9.5, (2, 12, 2), 1, side=olive(3, 2, (k + 3, 5)), up=olive(4, 4), down=olive(1, 1))
        BONES[f"leg_{side}2"].cube((s * 3.5 - 1.5, -1.5, 8), (3, 4, 3), side=stone(4, 1, (k + 8, 2), "X_W WXV _V_"), up=stone(4, 4, (k, 9), "XW_ YXW _X_"), down=stone(1, 0))
        limb(f"leg_{side}3", f"leg_{side}2", 3.5, -11, 9.5, (2, 7, 2), 1, side=flesh(3, 1, (k + 9, 1)), up=flesh(3, 3), down=flesh(1, 1))
        Bone(f"foot_{side}", f"leg_{side}3", (s * 3.5, -17, 9.5)).cube(
            (s * 3.5 - 1.5, -18.5, 7), (3, 2, 4), up="232 343 232 121", side=flesh(3, 1, (k + 1, 6)), down=flesh(1, 0))
        for dx in (-1.5, 0.5):
            BONES[f"foot_{side}"].cube((s * 3.5 + dx, -18.5, 4), (1, 1, 3), up="k l m", down="i j k", west="mlk", east="klm", north="m", south="i")


# ================================================================ turning poses into rotations

def flipx(p):
    """Bedrock mirrors x between the file and the world. All vector maths below happens in the world's frame."""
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


LIMBS = {  # bones, lengths of the three segments
    "arm_l": (("arm_l1", "arm_l2", "arm_l3", "hand_l"), (9, 10, 8), 1),
    "arm_r": (("arm_r1", "arm_r2", "arm_r3", "hand_r"), (9, 10, 8), -1),
    "leg_l": (("leg_l1", "leg_l2", "leg_l3", "foot_l"), (9, 11, 6), 1),
    "leg_r": (("leg_r1", "leg_r2", "leg_r3", "foot_r"), (9, 11, 6), -1),
}
# Stance, written for the left side: wrist, direction of the upper limb, side the second joint bends to, hand (pitch, yaw outwards, roll)
STANCE = {
    "arm": dict(at=(13.5, 1.5, -9), up=(0.62, 0.74, 0.18), bend=(1, 0.1, 0.25), hand=(0, 12, 0)),
    "leg": dict(at=(12, 1.5, 13), up=(0.66, 0.68, 0.25), bend=(0.35, 0.1, 1), hand=(0, 24, 0)),
}


def stance(limb, **change):
    return {**STANCE[limb[:3]], **change}


class Rig:
    def __init__(self):
        self.frames, self.rest = {}, {b.name: np.array(b.rest, float) for b in BONES.values()}
        solved = self.solve({}, {})  # the stance itself
        for name in self.frames:
            self.rest[name] = np.round(self.rest[name] + solved[name]["rotation"], 2)
            BONES[name].rest = tuple(float(v) for v in self.rest[name])

    def solve(self, body, limbs, last=None):
        """body: {bone: {rotation/position/scale as a difference to the stance, spin: turn about its own long axis}},
        limbs: {limb: changes to its stance}. Returns the same differences for every bone."""
        out, world, plain = {}, {}, {}
        limb_of = {b: limb for limb, (bones, _, _) in LIMBS.items() for b in bones}
        near = lambda name: self.rest[name] + (last[name] if last and name in last else 0)

        def place(b, r, pos=(0, 0, 0)):
            A, o = world.get(b.parent, (np.eye(3), np.zeros(3)))
            pv = flipx(b.pivot)
            world[b.name] = (A @ r, A @ (pv + flipx(pos) - r @ pv) + o)

        for b in BONES.values():
            if b.name in limb_of:
                continue
            d = body.get(b.name, {})
            r = turn(self.rest[b.name] + np.array(d.get("rotation", (0, 0, 0)), float))
            out[b.name] = {k: np.array(v, float) for k, v in d.items() if k != "spin"}
            plain[b.name] = plain.get(b.parent, np.eye(3)) @ r
            if b.name in ("neck", "neck2", "head"):  # a twisted neck must not swing the head aside, so the spin is taken out again below it
                a = math.radians(float(d.get("spin", 0)))
                r = world[b.parent][0].T @ plain[b.name] @ np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
                e = angles(r, near(b.name))
                out[b.name]["rotation"] = e - self.rest[b.name]
            place(b, r, d.get("position", (0, 0, 0)))
        for limb, (bones, lens, s) in LIMBS.items():
            p = stance(limb, **limbs.get(limb, {}))
            side = lambda v: flipx((v[0] * s, v[1], v[2]))
            first = BONES[bones[0]]
            A, o = world[first.parent]
            shoulder = A @ flipx(first.pivot) + o
            wrist, up, bend = side(p["at"]), unit(side(p["up"])), side(p["bend"])
            for _ in range(60):  # an elbow that is out of reach gives way towards the wrist
                elbow = shoulder + up * lens[0]
                if np.linalg.norm(wrist - elbow) <= (lens[1] + lens[2]) * 0.995:
                    break
                up = unit(up + 0.06 * unit(wrist - shoulder))
            line = wrist - elbow
            dist = max(abs(lens[1] - lens[2]) * 1.02, min((lens[1] + lens[2]) * 0.995, np.linalg.norm(line)))
            line = unit(line)
            along = (lens[1] ** 2 - lens[2] ** 2 + dist ** 2) / (2 * dist)
            off = unit(bend - np.dot(bend, line) * line)
            joint = elbow + line * along + off * math.sqrt(max(0, lens[1] ** 2 - along ** 2))
            wrist = elbow + line * dist
            dirs = (up, unit(joint - elbow), unit(wrist - joint))
            pitch, yaw, roll = p["hand"]
            parent = A
            for i, name in enumerate(bones):
                b = BONES[name]
                if i < 3:
                    if name not in self.frames:  # first call: remember how the segment lies in the stance
                        y = -dirs[i]
                        z = unit(np.array([0, 0, 1.0]) - y[2] * y)
                        self.frames[name] = (dirs[i], np.column_stack((np.cross(y, z), y, z)))
                    d0, w0 = self.frames[name]
                    w = arc(d0, dirs[i]) @ w0
                else:
                    self.frames.setdefault(name, None)
                    w = turn((-pitch, -yaw * s, roll * s))
                r = angles(parent.T @ w, near(name))
                out[name] = {"rotation": r - self.rest[name]}
                place(b, turn(r))
                parent = world[name][0]
        self.world = world
        return out


# ================================================================ motion

STRIDE = 26  # units the body travels in one crawl cycle; the client entity divides by the same number


def smooth(u):
    return u * u * (3 - 2 * u)


def fast(u):  # leaves at once, settles late
    return 1 - (1 - u) ** 3


def late(u):  # hangs, then goes
    return u ** 3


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


ALL = ("arm_l", "arm_r", "leg_l", "leg_r")
EYES = {"eye_big": 0, "eye_mid": 1, "eye_small": 2}


def eyes(big, mid=None, small=None):
    """How far each eye is open: 1 = normal, 0 = shut. Wide eyes grow in both directions."""
    out = {}
    for name, v in zip(EYES, (big, big if mid is None else mid, big if small is None else small)):
        v = float(v)
        out[name] = {"scale": (1 + max(0, v - 1) * 0.8, max(0.01, v), 1) if v > 0.05 else (0.6 if name != "eye_small" else 0.01, 0.01, 0.01)}
    return out


# ---- lying in wait

FOLDED = {  # the forearms lie in front of the face like a rim of stones; hands and feet are pushed into the ground
    "arm_l": dict(at=(4.6, 0.9, -18), up=(0.8, 0.12, -0.24), bend=(1, 0, -0.4), hand=(-80, 0, 0)),
    "arm_r": dict(at=(5.6, 0.7, -16.5), up=(0.84, 0.2, -0.1), bend=(1, 0.15, -0.3), hand=(-80, 0, 0)),
    "leg_l": dict(at=(5.5, 0.4, 18), up=(0.85, 0.12, -0.5), bend=(1, 0.05, 0), hand=(-80, 0, 0)),
    "leg_r": dict(at=(6.5, 0.4, 16.5), up=(0.8, 0.22, -0.55), bend=(1, 0.15, 0), hand=(-80, 0, 0)),
}
FLAT = {  # sunk into the ground up to the shell, the face under the edge of the brow
    "body": {"position": (0, -8.3, 0)}, "chest": {"rotation": (-8, 0, 2)}, "waist": {"rotation": (9, 0, 0)}, "hips": {"rotation": (6, 5, -3)},
    "neck": {"rotation": (-24, 0, 0), "position": (0, 0, 4)}, "neck2": {"rotation": (-8, 0, 0), "position": (0, 0, 4)}, "head": {"rotation": (50, 7, 3)}, "jaw": {"rotation": (30, 0, 0)},
    "plate_l": {"rotation": (4, 0, 3)}, "plate_r": {"rotation": (-3, 6, -8)},
}


def add(*layers):
    """Sum of body layers: rotations and positions add, scales multiply."""
    out = {}
    for layer in layers:
        for name, d in layer.items():
            o = out.setdefault(name, {})
            for k, v in d.items():
                v = np.array(v, float)
                o[k] = v if k not in o else (o[k] * v if k == "scale" else o[k] + v)
    return out


def scaled(layer, u):
    return {n: {k: (1 + (np.array(v, float) - 1) * u if k == "scale" else np.array(v, float) * u) for k, v in d.items()} for n, d in layer.items()}


def hide(t):
    """Nine seconds: two slow breaths, and once the big eye opens a slit and looks around."""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4.5)
    slit = track(t, (5.4, 0), (5.75, 0.24, fast), (7.2, 0.24), (7.35, 0.0))
    seek = track(t, (5.9, 0), (6.05, 0.9), (6.6, 0.9), (6.75, -0.8), (7.2, -0.8), (7.3, 0))
    body = add(FLAT, eyes(slit, 0, 0), {
        "ribs": {"scale": (1 + 0.03 * breath, 1 + 0.09 * breath, 1 + 0.015 * breath)},
        "plate_l": {"position": (0, 0.7 * breath, 0), "rotation": (0, 0, -3 * breath)}, "plate_r": {"position": (0, 0.6 * breath, 0), "rotation": (0, 0, 3 * breath)},
        "hips": {"rotation": (-1.2 * breath, 0, 0)}, "neck": {"position": (0, 0.25 * breath, 0)}, "pupil_big": {"position": (seek, 0, 0)},
    })
    return body, FOLDED


# ---- awake

def idle(t):
    """Six seconds on the spot: heavy breath, weight that shifts, and a head that rolls over while the eyes stay on the prey."""
    breath, sway = wave(t, 1.5), wave(t, 3)
    roll = track(t, (2.0, 0), (2.15, 24, fast), (2.6, 30), (3.1, 148), (4.1, 156), (4.22, -14, fast), (4.45, 0))
    shiver = wave(t, 0.09) * (1.6 if 3.1 < t < 4.1 else 0)
    tap = track(t, (0.7, 0), (0.82, 1), (0.94, 0), (1.02, 0.7), (1.12, 0), (4.9, 0), (5.0, 1), (5.1, 0))
    blink = track(t, (1.3, 1), (1.36, 0), (1.45, 1), (4.2, 1), (4.26, 0.1), (4.36, 1.2), (4.7, 1))
    body = add(eyes(blink, track(t, (1.34, 1), (1.4, 0), (1.52, 1)), track(t, (3.4, 1), (3.46, 0), (3.55, 1))), {
        "body": {"position": (0.7 * sway, 0.45 * breath - 0.4, 0), "rotation": (0, 0, 1.6 * sway)},
        "chest": {"rotation": (1.4 * breath, 1.8 * sway, 0)}, "ribs": {"scale": (1 + 0.02 * breath, 1 + 0.035 * breath, 1)}, "hips": {"rotation": (-1.5 * breath, -2.5 * sway, 0)},
        "plate_l": {"rotation": (0, 0, -3 * breath)}, "plate_r": {"rotation": (0, 0, 3 * breath)},
        "neck": {"rotation": (1.5 * wave(t, 1.5, 0.15) - 0.31 * abs(roll) - 3, 0, 0), "spin": roll * 0.25}, "neck2": {"rotation": (0, 2 * sway, 0), "spin": roll * 0.6},
        "head": {"rotation": (0.29 * abs(roll) + 3 - 2 * wave(t, 1.5, 0.25), 0, 0), "spin": roll + shiver}, "jaw": {"rotation": (4 + 3 * wave(t, 1.5, 0.3) + track(t, (3.0, 0), (3.4, 16), (4.1, 18), (4.22, -4, fast), (4.4, 0)), 0, 0)},
    })
    s = STANCE["arm"]
    return body, {"arm_l": {"hand": (track(t, (0, 0)) + 22 * tap, 12, 0)}, "arm_r": {"hand": (18 * track(t, (2.3, 0), (2.4, 1), (2.5, 0), (2.62, 1), (2.72, 0)), s["hand"][1], 0)}}


def step(limb, p, reach, lift, duty=0.6):
    """Place of a hand or foot in the crawl at phase p: on the ground it moves back as fast as the body moves on."""
    half = reach * duty / 2
    if p < duty:
        return half - 2 * half * p / duty, 0.0
    u = (p - duty) / (1 - duty)
    return -half + 2 * half * smooth(u), lift * math.sin(math.pi * u) ** 0.8


def crawl(p):
    """One cycle, played by distance. Diagonal pairs a little out of step, spine like a lizard's, elbows pumping."""
    limbs = {}
    for limb, lag in (("arm_l", 0), ("leg_r", 0.08), ("arm_r", 0.5), ("leg_l", 0.58)):
        s = STANCE[limb[:3]]
        ahead, up = step(limb, (p + lag) % 1, STRIDE, 5.5 if limb[:3] == "arm" else 4)
        k = ahead / (STRIDE * 0.3)
        x, y, z = s["at"]
        limbs[limb] = dict(
            at=(x + 1.1 * up / 5.5, y + up, z - ahead + (1 if limb[:3] == "arm" else 0)),
            up=(s["up"][0], s["up"][1] + 0.05 * up, s["up"][2] - 0.3 * k), bend=s["bend"],
            hand=(-7 * up if ahead < 0 else 4 * up, s["hand"][1], 0))
    a = 2 * math.pi * p
    bob = math.cos(2 * a - 0.6)
    body = add(eyes(1), {
        "body": {"position": (0.8 * math.sin(a), 0.7 * bob - 1.3, 0), "rotation": (1.5 * math.sin(2 * a), 0, 4.5 * math.sin(a + 0.5))},
        "chest": {"rotation": (1.5 * bob, 7 * math.cos(a), 0)}, "waist": {"rotation": (0, -9 * math.cos(a - 0.5), 0)}, "hips": {"rotation": (-2 * bob, -7 * math.cos(a - 0.9), 3 * math.sin(a))},
        "neck": {"rotation": (-26 + 2.5 * math.cos(2 * a - 1.2), -4 * math.cos(a - 0.2), 0)}, "neck2": {"rotation": (0, -3 * math.cos(a - 0.4), -2 * math.sin(a))},
        "head": {"rotation": (24 - 2.5 * math.cos(2 * a - 1.6), -2 * math.cos(a - 0.6), -4.5 * math.sin(a + 0.2))}, "jaw": {"rotation": (7 + 4 * math.cos(2 * a - 2.2), 0, 0)},
        "plate_l": {"rotation": (0, 0, -5 * math.cos(2 * a - 1.4))}, "plate_r": {"rotation": (0, 0, 5 * math.cos(2 * a - 1.0))},
    })
    return body, limbs


COILED = add(eyes(1.3, 1.25, 1.2), {  # the lying bar of each pupil turns into an upright slit: it has picked you
    "body": {"position": (0, -2.4, 4.5), "rotation": (-5, 0, 0)}, "chest": {"rotation": (-1, 0, 0)}, "waist": {"rotation": (-6, 0, 0)}, "hips": {"rotation": (-8, 0, 0)},
    "neck": {"rotation": (-26, 0, 0), "position": (0, 0, 2)}, "neck2": {"rotation": (-10, 0, 0), "position": (0, 0, 1)}, "head": {"rotation": (36, 0, 9)}, "jaw": {"rotation": (17, 0, 0)},
    "plate_l": {"rotation": (0, 0, -20), "position": (0, 1.2, 0)}, "plate_r": {"rotation": (0, 0, 18), "position": (0, 1.0, 0)}, "pupil_big": {"scale": (0.4, 3.3, 1)}, "pupil_mid": {"scale": (0.45, 2.4, 1)},
})
GATHERED = {  # hands and feet of the coil: planted, elbows folded up high
    "arm_l": dict(at=(13, 1.5, -10), up=(0.5, 0.82, 0.3), bend=(1, 0.2, 0.3), hand=(0, 18, 0)), "arm_r": dict(at=(13.5, 1.5, -8.5), up=(0.5, 0.82, 0.36), bend=(1, 0.2, 0.3), hand=(0, 22, 0)),
    "leg_l": dict(at=(11, 1.5, 12), up=(0.55, 0.8, 0.1), bend=(0.4, 0.1, 1), hand=(0, 24, 0)), "leg_r": dict(at=(11.5, 1.5, 10), up=(0.55, 0.8, 0.05), bend=(0.4, 0.1, 1), hand=(0, 24, 0)),
}


def coil(t):
    """Feet stay, everything else draws back and trembles; then the leap follows. The warning the player gets."""
    u = float(track(t, (0, 0), (0.24, 1, fast)))
    shake = wave(t, 0.075) * float(track(t, (0.2, 0), (0.45, 1)))
    body = add(scaled(COILED, u), eyes(1), {"body": {"position": (0.35 * shake, -0.4 * float(track(t, (0.24, 0), (0.5, 1))), 0)}, "jaw": {"rotation": (4 * shake, 0, 0)}, "head": {"rotation": (0, 0, 1.6 * shake)}})
    return body, {n: mix(stance(n), GATHERED[n], u) for n in ALL}


def burst(t):
    """Out of hiding: first only the eyes, then the shell breaks open and the limbs hit the ground, then the coil."""
    up = float(track(t, (0.05, 0), (0.16, 1, fast)))
    co = float(track(t, (0.18, 0), (0.33, 1)))
    shake = wave(t, 0.075) * float(track(t, (0.25, 0), (0.4, 1)))
    wide = float(track(t, (0, 0.3), (0.05, 1.4, fast), (0.2, 1.1), (0.35, 1)))
    jolt = float(track(t, (0.05, 0), (0.13, 1, fast), (0.26, 0)))
    body = add(scaled(FLAT, 1 - up), scaled({k: v for k, v in COILED.items() if k not in EYES}, co), eyes(wide * (1 + 0.3 * co)), {
        "body": {"position": (0.35 * shake, 3.5 * jolt, 0), "rotation": (-9 * jolt, 0, 0)}, "head": {"rotation": (-16 * jolt, 0, 25 * jolt + 1.6 * shake)}, "jaw": {"rotation": (30 * jolt, 0, 0)},
        "plate_l": {"rotation": (0, 0, -34 * jolt), "position": (0, 3 * jolt, 0)}, "plate_r": {"rotation": (0, 0, 30 * jolt), "position": (0, 2.4 * jolt, 0)}, "hips": {"rotation": (0, 0, -8 * jolt)},
    })
    limbs = {}
    for n, lag in zip(ALL, (0, 0.03, 0.02, 0.05)):
        v = float(track(t, (0.03 + lag, 0), (0.15 + lag, 1, fast)))
        p = mix(mix(FOLDED[n], stance(n), v), GATHERED[n], co)
        arch = 6 * math.sin(math.pi * v) if v < 1 else 0
        p["at"] = (p["at"][0], p["at"][1] + arch, p["at"][2])
        limbs[n] = p
    return body, limbs


FLYING = {
    "arm_l": dict(at=(11, 13, -25), up=(0.55, 0.62, -0.6), bend=(1, 0.5, 0), hand=(18, 8, 0)), "arm_r": dict(at=(12, 10, -24), up=(0.6, 0.5, -0.65), bend=(1, 0.4, 0), hand=(14, 14, 0)),
    "leg_l": dict(at=(8, 3, 29), up=(0.55, 0.3, 0.8), bend=(0.8, 0.5, 0), hand=(-70, 8, 0)), "leg_r": dict(at=(7.5, 5, 28), up=(0.55, 0.42, 0.75), bend=(0.8, 0.5, 0), hand=(-80, 6, 0)),
}


def leap(t):
    """Half a second in the air: hind legs push off and trail, arms and jaws open towards the prey."""
    u = float(track(t, (0, 0), (0.12, 1, fast)))
    gape = float(track(t, (0, 0.35), (0.16, 1), (0.5, 0.92)))
    fall = float(track(t, (0.2, 0), (0.5, 1)))
    grab = wave(t, 0.16) * 0.7
    body = add(scaled(COILED, 1 - u), eyes(1.18), {
        "body": {"position": (0, 1.5 * u, -2 * u), "rotation": (-16 * u + 22 * fall, 0, 3 * u)}, "waist": {"rotation": (10 * u, 0, 0)}, "hips": {"rotation": (12 * u, 0, 0)},
        "neck": {"rotation": (-14 * u - 6 * fall, 0, 0)}, "neck2": {"rotation": (-8 * u, 0, 0)}, "head": {"rotation": (12 * u - 18 * fall, 0, -10 * u)}, "jaw": {"rotation": (64 * gape, 0, 0)},
        "plate_l": {"rotation": (0, 0, -30 * u)}, "plate_r": {"rotation": (0, 0, 28 * u)},
    })
    limbs = {n: mix(GATHERED[n], FLYING[n], u) for n in ALL}
    for n, k in (("arm_l", 1), ("arm_r", -1)):
        x, y, z = limbs[n]["at"]
        limbs[n]["at"] = (x + grab * k * u, y - 9 * fall, z + 1.5 * fall)
    return body, limbs


def land(t):
    """Jaws snap shut, the body goes flat over the hands and is dragged back on its claws, then it gets up."""
    hit = float(track(t, (0, 0), (0.07, 1, fast), (0.32, 0.85), (0.6, 0)))
    drag = float(track(t, (0.05, 0), (0.16, 1, fast), (0.34, 0.8), (0.62, 0)))
    body = add(eyes(track(t, (0, 1.2), (0.08, 0.5), (0.2, 1.1), (0.5, 1))), {
        "body": {"position": (0, -3 * hit, 2.5 * drag), "rotation": (4 * hit, 0, 3 * wave(t, 0.3) * drag)}, "hips": {"rotation": (12 * hit, 0, 0)},
        "neck": {"rotation": (-34 * hit, 0, 0)}, "head": {"rotation": (20 * hit, 0, 12 * drag)}, "jaw": {"rotation": (track(t, (0, 30), (0.07, -3, late), (0.14, 10), (0.22, 0), (0.6, 5)), 0, 0)},
        "plate_l": {"rotation": (0, 0, track(t, (0, -30), (0.08, 8, late), (0.18, -8), (0.3, 0)))}, "plate_r": {"rotation": (0, 0, track(t, (0, 28), (0.09, -8, late), (0.2, 7), (0.32, 0)))},
    })
    limbs = {}
    for n in ALL:
        s = stance(n)
        arm = n[:3] == "arm"
        reach = dict(s, at=(s["at"][0] + 1.5, s["at"][1], s["at"][2] - (7 if arm else -2)), up=(s["up"][0], s["up"][1] - 0.2, s["up"][2] - (0.35 if arm else 0)))
        limbs[n] = mix(reach, s, float(track(t, (0.3, 0), (0.45 if n in ("arm_l", "leg_r") else 0.6, 1))))
        if 0.3 < t < 0.6:
            u = (t - 0.3) / (0.15 if n in ("arm_l", "leg_r") else 0.3)
            x, y, z = limbs[n]["at"]
            limbs[n]["at"] = (x, y + (2.5 * math.sin(math.pi * u) if u < 1 else 0), z)
    return body, limbs


def claw(s):
    """One arm goes up and back, the body leans away; the slash crosses the whole front and connects at 0.41 s."""
    arm, other = ("arm_l", "arm_r") if s == 1 else ("arm_r", "arm_l")

    def pose(t):
        wind = float(track(t, (0, 0), (0.26, 1, fast), (0.33, 1), (0.42, 0, late)))
        cut = float(track(t, (0.31, 0), (0.42, 1, late), (0.52, 0.9), (0.8, 0)))
        body = add(eyes(track(t, (0, 1), (0.2, 1.25), (0.6, 1.1), (0.8, 1))), {
            "body": {"position": (-1.8 * s * wind + 1.6 * s * cut, 2.6 * wind - 2.2 * cut, 2.6 * wind - 4.5 * cut), "rotation": (-11 * wind + 7 * cut, -9 * s * wind + 10 * s * cut, -9 * s * wind + 9 * s * cut)},
            "chest": {"rotation": (-9 * wind + 4 * cut, -12 * s * wind + 15 * s * cut, 0)}, "hips": {"rotation": (4 * wind, 8 * s * wind - 6 * s * cut, 0)},
            "neck": {"rotation": (9 * wind - 32 * cut, 9 * s * wind - 6 * s * cut, 0), "position": (0, 0, 2.5 * cut)}, "head": {"rotation": (8 * wind + 23 * cut, 10 * s * wind - 6 * s * cut, 0), "spin": 16 * s * wind - 14 * s * cut},
            "jaw": {"rotation": (track(t, (0, 4), (0.26, 34), (0.36, 40), (0.45, -2, late), (0.55, 8), (0.8, 4)), 0, 0)},
            "plate_l": {"rotation": (0, 0, -16 * wind)}, "plate_r": {"rotation": (0, 0, 16 * wind)},
        })
        r = stance(arm)
        at = track(t, (0, r["at"]), (0.12, (17, 11, -5)), (0.27, (17, 25, 0), fast), (0.33, (16, 25, -1)), (0.38, (15, 15, -19)), (0.43, (5, 6, -28)), (0.5, (-5, 3, -25)), (0.6, (3, 7, -25)), (0.7, (13, 5, -16)), (0.8, r["at"]))
        up = track(t, (0, r["up"]), (0.27, (0.55, 0.8, 0.35)), (0.33, (0.55, 0.8, 0.3)), (0.4, (0.8, 0.5, -0.4)), (0.5, (0.62, 0.4, -0.72)), (0.62, (0.7, 0.5, -0.5)), (0.8, r["up"]))
        hand = track(t, (0, r["hand"]), (0.27, (62, 0, 0)), (0.33, (66, 0, 0)), (0.4, (0, -30, 0)), (0.47, (-38, -60, 0)), (0.66, (-15, -20, 0)), (0.8, r["hand"]))
        q = stance(other)
        limbs = {arm: dict(at=at, up=up, bend=(1, 0.5, 0), hand=hand), other: dict(at=q["at"], up=tuple(np.array(q["up"]) + np.array((0, 0.1, 0.1)) * wind), bend=q["bend"], hand=q["hand"])}
        return body, limbs

    return pose


def flinch(t):
    """A Black Flash close by: thrown back on its heels, head wrenched round, one arm over the face; shudders and gets going."""
    k = float(track(t, (0, 0), (0.09, 1, fast), (0.42, 0.8), (0.8, 0)))
    shake = wave(t, 0.085) * float(track(t, (0.05, 0), (0.12, 1), (0.6, 0)))
    body = add(eyes(track(t, (0, 1), (0.06, 0.1, fast), (0.4, 0.15), (0.6, 1.2), (0.8, 1)), track(t, (0, 1), (0.05, 0), (0.45, 0), (0.62, 1.1), (0.8, 1)), track(t, (0, 1), (0.05, 0), (0.5, 0), (0.7, 1))), {
        "body": {"position": (-2 * k + 0.6 * shake, -2.6 * k, 5 * k), "rotation": (-10 * k, 8 * k, 12 * k + 2 * shake)}, "chest": {"rotation": (-8 * k, 14 * k, 0)}, "hips": {"rotation": (6 * k, -10 * k, 0)},
        "neck": {"rotation": (-18 * k, 16 * k, 0), "spin": 20 * k}, "neck2": {"rotation": (-6 * k, 12 * k, 0), "spin": 50 * k}, "head": {"rotation": (10 * k, 8 * k, 0), "spin": 96 * k + 5 * shake}, "jaw": {"rotation": (30 * k + 6 * shake, 0, 0)},
        "plate_l": {"rotation": (0, 0, -24 * k)}, "plate_r": {"rotation": (0, 0, 26 * k)},
    })
    s = stance("arm_l")
    limbs = {"arm_l": mix(s, dict(at=(5, 12, -19), up=(0.6, 0.55, -0.55), bend=(1, 0.4, 0), hand=(70, -40, 0)), k)}
    q = stance("arm_r")
    limbs["arm_r"] = mix(q, dict(q, at=(17, 1.5, -5)), k)
    return body, limbs


def startle(t):
    """The same shock while it hides: the heap jumps, one eye flies open, then it plays dead again."""
    k = float(track(t, (0, 0), (0.06, 1, fast), (0.2, 0.35), (0.55, 0.2), (0.8, 0)))
    shake = wave(t, 0.08) * float(track(t, (0, 0), (0.08, 1), (0.45, 0)))
    body = add(FLAT, eyes(track(t, (0, 0), (0.06, 0.9, fast), (0.4, 0.5), (0.7, 0.0)), 0, 0), {
        "body": {"position": (0.4 * shake, 1.8 * k, 0), "rotation": (0, 0, 1.5 * shake)}, "head": {"rotation": (-5 * k, 0, 4 * shake)},
        "plate_l": {"rotation": (0, 0, -18 * k), "position": (0, 1.5 * k, 0)}, "plate_r": {"rotation": (0, 0, 16 * k), "position": (0, 1.2 * k, 0)},
    })
    limbs = {n: dict(p, at=(p["at"][0] - 1.2 * k, p["at"][1], p["at"][2] * (1 - 0.06 * k))) for n, p in FOLDED.items()}
    return body, limbs


SPLAYED = {
    "arm_l": dict(at=(21, 1.2, -12), up=(0.9, 0.2, -0.3), bend=(0.4, 1, 0), hand=(0, 40, 0)), "arm_r": dict(at=(22, 1.2, -7), up=(0.95, 0.2, -0.1), bend=(0.4, 1, 0), hand=(0, 60, 0)),
    "leg_l": dict(at=(18, 1.2, 18), up=(0.85, 0.2, 0.4), bend=(0.4, 1, 0), hand=(0, 60, 0)), "leg_r": dict(at=(19, 1.2, 14), up=(0.9, 0.2, 0.2), bend=(0.4, 1, 0), hand=(0, 70, 0)),
}


def fade(t):
    """Daylight: the limbs slide out from under it, the eyes go out one after the other, and it sinks into the ground."""
    k = float(track(t, (0, 0), (0.35, 1)))
    sink = float(track(t, (0.3, 0), (0.88, 1, late)))
    body = add(scaled(FLAT, k), eyes(track(t, (0.3, 1), (0.5, 0)), track(t, (0.1, 1), (0.25, 0)), track(t, (0, 1), (0.12, 0))), {
        "root": {"scale": (1 + 0.25 * sink, 1 - 0.97 * sink, 1 + 0.25 * sink)}, "head": {"rotation": (0, 0, 20 * k)}, "jaw": {"rotation": (16 * k, 0, 0)},
        "body": {"position": (0.4 * wave(t, 0.11) * (1 - sink), 0, 0)}, "neck": {"position": (0, 0, -3 * k)},
    })
    return body, {n: mix(stance(n), SPLAYED[n], k) for n in ALL}


CURLED = {
    "arm_l": dict(at=(4, 13, -7), up=(0.75, 0.6, -0.3), bend=(1, 0.8, -0.3), hand=(-60, -40, 0)), "arm_r": dict(at=(3, 12, -9), up=(0.8, 0.5, -0.35), bend=(1, 0.8, -0.3), hand=(-70, -30, 0)),
    "leg_l": dict(at=(3, 11, 8), up=(0.75, 0.6, 0.2), bend=(1, 0.8, 0.3), hand=(-60, -30, 0)), "leg_r": dict(at=(4, 10, 6), up=(0.7, 0.65, 0.1), bend=(1, 0.8, 0.3), hand=(-70, -20, 0)),
}


def die(t):
    """The limbs clench over the back like a dead spider's, the light leaves the eyes, the heap falls in on itself."""
    k = float(track(t, (0.04, 0), (0.42, 1)))
    arch = float(track(t, (0, 0), (0.1, 1, fast), (0.32, 0)))
    crumble = float(track(t, (0.58, 0), (0.95, 1, late)))
    shake = wave(t, 0.07) * float(track(t, (0.1, 0), (0.2, 1), (0.6, 0)))
    body = add(eyes(track(t, (0, 1.5), (0.3, 1), (0.6, 0)), track(t, (0, 1.4), (0.2, 0)), track(t, (0, 1.4), (0.4, 0))), scaled(FLAT, 0.8 * k), {
        "root": {"scale": (1 + 0.15 * crumble, 1 - 0.95 * crumble, 1 + 0.15 * crumble)},
        "body": {"position": (0.5 * shake, 4 * arch - 0.5 * k, 0), "rotation": (-14 * arch, 0, 10 * arch)}, "neck": {"rotation": (-16 * arch, 0, 0), "spin": 35 * k}, "neck2": {"rotation": (0, 0, 0), "spin": 80 * k},
        "head": {"rotation": (-20 * arch, 0, 0), "spin": 150 * k}, "jaw": {"rotation": (50 * arch + 26 * k + 5 * shake, 0, 0)},
        "plate_l": {"rotation": (0, 0, -40 * arch - 14 * k), "position": (3 * crumble, 2 * arch, 0)}, "plate_r": {"rotation": (0, 0, 40 * arch + 14 * k), "position": (-3 * crumble, 2 * arch, 0)},
    })
    return body, {n: mix(stance(n), CURLED[n], k) for n in ALL}


# ---- from poses to keyframes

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


SLACK = {"rotation": 0.35, "position": 0.04, "scale": 0.006}
REST = {"rotation": 0.0, "position": 0.0, "scale": 1.0}


def bake(rig, pose, length, fps, loop):
    """Samples a pose function, solves the limbs and keeps only the keys that matter."""
    count = max(2, round(length * fps))
    times = [round(length * i / count, 4) for i in range(count + 1)]
    data, last = {}, None
    for t in times:
        solved = rig.solve(*pose(t), last)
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
    order = {n: i for i, n in enumerate(BONES)}
    clip = {"loop": loop, "animation_length": length, "bones": dict(sorted(bones.items(), key=lambda kv: order[kv[0]]))}
    return clip


def animations(rig):
    hold = "hold_on_last_frame"
    clips = {
        "hide": bake(rig, hide, 9, 10, True), "startle": bake(rig, startle, 0.8, 30, hold), "burst": bake(rig, burst, 0.5, 40, hold),
        "idle": bake(rig, idle, 6, 20, True), "crawl": bake(rig, crawl, 1, 24, True), "coil": bake(rig, coil, 0.6, 30, hold), "leap": bake(rig, leap, 0.5, 30, hold), "land": bake(rig, land, 0.65, 30, hold),
        "claw_l": bake(rig, claw(1), 0.8, 36, hold), "claw_r": bake(rig, claw(-1), 0.8, 36, hold), "flinch": bake(rig, flinch, 0.8, 30, hold), "fade": bake(rig, fade, 0.9, 24, hold), "die": bake(rig, die, 1.0, 24, hold),
    }
    clips["crawl"]["anim_time_update"] = "variable.walk"
    clips["hide"]["anim_time_update"] = clips["idle"]["anim_time_update"] = "variable.t"
    yaw, pitch = "math.clamp(query.target_y_rotation, -75.0, 75.0)", "math.clamp(query.target_x_rotation, -40.0, 40.0)"
    clips["look"] = {"loop": True, "bones": {  # the neck follows first, the head tips over the further it turns
        "neck": {"rotation": [f"{pitch} * 0.2", f"{yaw} * 0.25", 0]}, "neck2": {"rotation": [f"{pitch} * 0.2", f"{yaw} * 0.25", f"{yaw} * 0.2"]}, "head": {"rotation": [f"{pitch} * 0.5", f"{yaw} * 0.5", f"{yaw} * 0.45"]},
        "pupil_big": {"position": ["math.sin(variable.t * 37.0) * 0.3 - math.clamp(query.target_y_rotation, -45.0, 45.0) * 0.012", "math.sin(variable.t * 23.0) * 0.2", 0]},
        "pupil_mid": {"position": ["math.sin(variable.t * 71.0) * 0.45", "math.sin(variable.t * 53.0) * 0.4", 0]},
    }}
    clips["hurt"] = {"loop": True, "bones": {
        "body": {"position": [0, "variable.hit * -1.6", "variable.hit * 2.2"], "rotation": ["variable.hit * -7.0", 0, "math.sin(variable.hit * 540.0) * 7.0"]},
        "head": {"rotation": ["variable.hit * -16.0", 0, "math.sin(variable.hit * 400.0) * 34.0"]}, "jaw": {"rotation": ["variable.hit * 34.0", 0, 0]},
        "plate_l": {"rotation": [0, 0, "variable.hit * -26.0"]}, "plate_r": {"rotation": [0, 0, "variable.hit * 26.0"]},
        "eye_big": {"scale": [1, "1.0 - variable.hit * 0.75", 1]}, "eye_mid": {"scale": [1, "1.0 - variable.hit * 0.9", 1]},
    }}
    return {f"animation.jjk.lurker.{name}": clip for name, clip in clips.items()}


# ================================================================ files

def write(path, data):
    """JSON with one line per vector, so that a change stays readable in a diff."""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = re.sub(r"\[\s+([^\[\]{}]*?)\s+\]", lambda m: "[" + " ".join(m[1].split()) + "]", json.dumps(data, indent=1)) + "\n"
    if not path.exists() or path.read_text() != text:
        path.write_text(text)


def pack():
    """Every face gets its own place on the sheet; equal faces share one. Returns {(cube id, face): uv}."""
    pieces, uses = {}, []
    for b in BONES.values():
        for i, (_, _, faces) in enumerate(b.cubes):
            for face, px in faces.items():
                key = (px.shape, px.tobytes())
                pieces[key] = px
                uses.append(((b.name, i, face), key))
    sheet, places = np.zeros((HEIGHT, WIDTH, 4), np.uint8), {}
    skyline = [0] * WIDTH
    for key, px in sorted(pieces.items(), key=lambda kv: (-kv[1].shape[0], -kv[1].shape[1], kv[0][1])):
        h, w = px.shape[:2]
        y, x = min((max(skyline[x:x + w]), x) for x in range(WIDTH - w + 1))
        assert y + h <= HEIGHT, "the sheet is full"
        sheet[y:y + h, x:x + w] = px
        skyline[x:x + w] = [y + h] * w
        places[key] = [x, y]
    print(f"sheet: {len(pieces)} faces, {max(skyline)} of {HEIGHT} rows used")
    return sheet, {use: places[key] for use, key in uses}


def tidy(v):
    v = round(float(v), 3)
    return int(v) if v == int(v) else v


def geometry(places):
    bones = []
    for b in BONES.values():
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
        bones.append(out)
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.jjk.lurker", "texture_width": WIDTH, "texture_height": HEIGHT, "visible_bounds_width": 5, "visible_bounds_height": 3, "visible_bounds_offset": [0, 1, 0]},
        "bones": bones,
    }]}


def main():
    build()
    rig = Rig()
    sheet, places = pack()
    path = RP / "textures" / "entity" / "lurker.png"
    Image.fromarray(sheet).save(path, optimize=True)
    write(RP / "models" / "entity" / "lurker.geo.json", geometry(places))
    clips = animations(rig)
    write(RP / "animations" / "lurker.animation.json", {"format_version": "1.8.0", "animations": clips})
    cubes = sum(len(b.cubes) for b in BONES.values())
    print(f"{len(BONES)} bones, {cubes} cubes, {len(clips)} animations")


if __name__ == "__main__":
    main()

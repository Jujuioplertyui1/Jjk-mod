#!/usr/bin/env python3
"""Draws and rigs Ganesha (jjk:ganesha), its giant hands (jjk:ganesha_hand) and its seals (jjk:ganesha_seal).

Not the god: a curse that grew out of everybody's dread of what stands in their way, and put on the god's shape. A pale giant with an
elephant's head that walks upright, as slowly as a procession. No script and no holy signs anywhere; its only marks are two black stars.

Original art. No random noise: a clean rerun gives the same bytes. How the kit works is written in creature_kit.py.
Run:  python3 dev/tools/make_ganesha.py
"""
import json
import math

import numpy as np
from PIL import Image

import creature_kit
from creature_kit import (HOLD, LETTER, RAMPS, STEP, Creature, add, angles, arc, chain, fast, flipx, late, ramp, scaled, smooth, stamp, step,
                          over, straight, track, turn, unit, wave)

ramp("skin", "αβγδεζ", "#47272d #83514f #b9836f #d6ae95 #E3CDB4 #f5e9d6")    # pale, with rose in every shadow
ramp("gold", "ηθικλμ", "#3b2210 #714719 #a9751f #D9A23B #efc566 #fdeeb4")    # the vest, and every edge that shines
ramp("black", "νξοπρσ", "#0b0a0c #141216 #1E1A1F #2c272c #423b3e #655b59")   # trousers, sash, bands, beads, the two stars
ramp("iron", "τυφχψω", "#101217 #1d2028 #2d313c #474d5b #7a8292 #c3c9d4")    # what it carries, polished
ramp("crown", "БГДЖЗИ", "#6e4610 #a87519 #d49e2a #F2C84B #ffe284 #fff7d2")   # what grows out of the back of its head: this glows
ramp("tear", "ЦЧШЩЭЮ", "#0a080c #1a1416 #6b5a48 #d8c9a8 #fff6e2 #ffffff")    # a hole in the air and its torn white edge
for _c, _glow in zip(RAMPS["crown"][0], (255, 235, 180, 120, 80, 50)):
    LETTER[_c] = (*LETTER[_c][:3], _glow)
for _c, _glow in zip(RAMPS["tear"][0], (255, 255, 160, 80, 40, 26)):
    LETTER[_c] = (*LETTER[_c][:3], _glow)
LETTER.update({"ᚠ": (0x16, 0x09, 0x0D, 255), "ᚢ": (0x8E, 0x1C, 0x1C, 120), "ᚦ": (0xD8, 0x34, 0x2C, 70), "ᚨ": (0xFF, 0x7A, 0x55, 40)})  # its eyes: the dark round the iris, and three reds

# ================================================================ paint

def astroid(n):
    """The mark it carries twice: a star of four points with hollow sides, `n` texels across."""
    far = (n / 2) ** (2 / 3)
    return " ".join("".join("0" if abs(x - n // 2) ** (2 / 3) + abs(y - n // 2) ** (2 / 3) <= far else "_" for x in range(n)) for y in range(n))


BLOTS = ("__22__ _2222_ 222222 _22221 __211_", "_22_ 2222 2221 _21_ _2__ _1__", "22__ 222_ 2222 _221 __1_", "_2_ 222 221 _1_", "__222_ 22222_ _22221 ___11_", "_2 22 21")


class Face:
    """One painted face: light that runs down a ramp in calm bands, a lit upper edge, a dark lower one, sides that turn away. Then what lies on it."""

    def __init__(self, kind, top, bottom=None, lip=.7, foot=.7, round=.7, soft=.3, seed=0, ball=0.0, folds="", rim=0.0):
        self.kind, self.top, self.bottom = kind, top, top if bottom is None else bottom
        self.lip, self.foot, self.round, self.soft, self.seed, self.ball, self.folds, self.rim = lip, foot, round, soft, seed, ball, folds, rim
        self.cuts, self.marks = [], []

    def crease(self, *points, deep=1.3):
        """A fold: a dark line through points given as 0..1 across and down, with light under it."""
        self.cuts.append((points, deep))
        return self

    def ink(self, rows, at=(0, 0), kind=None):
        """Rows laid on at (x, y), counted from the far side when negative; digits are steps of `kind`, '_' keeps, '.' cuts a hole."""
        self.marks.append((rows.split(), at, RAMPS[kind][0] if kind else None, False))
        return self

    def band(self, y, rows, kind=None, shift=0):
        """Rows that run round the whole face again and again."""
        self.marks.append((rows.split(), (shift, y), RAMPS[kind][0] if kind else None, True))
        return self

    def blots(self, seed, cell=(10, 8), room=(1, 1, 1, 1)):
        """The black blots of its vest. `room`: rows and columns that stay free (left, top, right, bottom)."""
        self.marks.append((seed, cell, room, "blots"))
        return self

    def star(self, size, at):
        return self.ink(astroid(size), at, "black")

    def __call__(self, w, h):
        level = np.zeros((h, w))
        for y in range(h):
            for x in range(w):
                v = self.top + (self.bottom - self.top) * y / max(1, h - 1)
                v += self.soft * (math.sin(x * .83 + self.seed * 1.7) * math.cos(y * .61 + self.seed * .9) + .6 * math.sin((x + y) * .37 + self.seed * 2.3))
                if self.folds:
                    v += STEP[self.folds[(x + self.seed * 3 + y // 7) % len(self.folds)]] * .8
                if self.ball:
                    v -= self.ball * 4 * (((x + .5) / w - .44) ** 2 + ((y + .5) / h - .3) ** 2)
                edge = min(x, w - 1 - x)
                v -= self.round * (1 if w > 4 and edge == 0 else .4 if w > 9 and edge == 1 else 0)
                if self.rim and min(edge, y, h - 1 - y) == 0:
                    v += self.rim
                if h > 2:
                    v += self.lip * (y == 0) - self.foot * (y == h - 1)
                level[y, x] = v
        for points, deep in self.cuts:
            line = set()
            points = [(x * (w - 1), y * (h - 1)) for x, y in points]
            for a, b in zip(points, points[1:]):
                n = max(1, math.ceil(max(abs(b[0] - a[0]), abs(b[1] - a[1]))))
                line |= {(int(a[0] + (b[0] - a[0]) * i / n + .5), int(a[1] + (b[1] - a[1]) * i / n + .5)) for i in range(n + 1)}
            for x, y in sorted(line):
                level[y, x] -= deep
                if y + 1 < h and (x, y + 1) not in line:
                    level[y + 1, x] += .5
        letters = RAMPS[self.kind][0]
        rows = [[letters[int(max(0, min(5, math.floor(v + .5))))] for v in line] for line in level]
        for ink, at, kind, how in self.marks:
            if how == "blots":
                self.spots(rows, w, h, ink, at, kind)
                continue
            ox, oy = (at[0] if at[0] >= 0 or how else w + at[0]), (at[1] if at[1] >= 0 else h + at[1])
            for j, line in enumerate(ink):
                for i in range(w if how else len(line)):
                    c, x = (line[(i + ox) % len(line)], i) if how else (line[i], i + ox)
                    if c != "_" and 0 <= x < w and 0 <= j + oy < h:
                        rows[j + oy][x] = kind[int(c)] if kind and c in "012345" else c
        return stamp(["".join(r) for r in rows])

    @staticmethod
    def spots(rows, w, h, seed, cell, room):
        letters = RAMPS["black"][0]
        for j in range(h // cell[1] + 1):
            for i in range(w // cell[0] + 1):
                a, b = math.sin(i * 12.9 + j * 78.2 + seed * 3.7) * 43.7, math.sin(i * 39.3 + j * 11.1 + seed * 5.3) * 24.6
                a, b = a - math.floor(a), b - math.floor(b)
                blot = BLOTS[(i * 3 + j * 5 + seed) % len(BLOTS)].split()
                x0, y0 = int(i * cell[0] + a * 3 + (j % 2) * cell[0] / 2 - 1), int(j * cell[1] + b * 3)
                for q, line in enumerate(blot):
                    for p, c in enumerate(line if (i + j) % 2 else line[::-1]):
                        x, y = x0 + p, y0 + q
                        if c != "_" and room[0] <= x < w - room[2] and room[1] <= y < h - room[3]:
                            rows[y][x] = letters[int(c)]


def flat(kind, level, seed=0, **more):
    """A face that looks up or down."""
    return Face(kind, level, level, **{"lip": 0, "foot": 0, "round": 0, "seed": seed, **more})


def mirrored(paint):
    return lambda w, h: paint(w, h)[:, ::-1]


def skin(top, bottom=None, seed=0, **more):
    return Face("skin", top, bottom, seed=seed, **more)


def cloth(top, bottom=None, seed=0, **more):
    return Face("black", top, bottom, seed=seed, **{"folds": "...+....-......+...-..", "soft": .12, "round": .4, **more})


def metal(kind, top, bottom=None, seed=0, **more):
    return Face(kind, top, bottom, seed=seed, **{"soft": .15, "round": -.9, "lip": 1.2, "foot": 1, **more})


def upright(*rests, want=(0, 0, 0)):
    """The rest that a bone needs at the end of turned bones so that it stands as if none of them were turned."""
    m = np.eye(3)
    for r in rests:
        m = m @ turn(r)
    return tuple(float(v) for v in np.round(angles(m.T @ turn(want), (0, 0, 0)), 2))

# ================================================================ the boss

HIP, KNEE, THIGH, SHANK = 30, 16, 14, 14
UPPER, FORE = 13.5, 12.5
SHOULDER = {"axe": (-15.5, 56, 3.5), "rope": (15.5, 56, 3.5), "bell": (-15, 47, -1.5), "free": (15, 47, -1.5)}  # it has four arms, and this is what is in them
SIDE = {"axe": -1, "rope": 1, "bell": -1, "free": 1}


def aim(fingers, palm):
    """How a hand is turned (pitch, yaw outwards, roll) when its fingers point along `fingers` and its palm looks along `palm`, written for the left side."""
    f = unit(flipx(fingers))
    p = flipx(palm)
    p = unit(p - np.dot(p, f) * f)
    a, b = np.array([0, -1.0, 0]), np.array([1.0, 0, 0])  # in the file a left hand hangs: fingers down, palm to the body
    e = angles(np.column_stack((f, p, np.cross(f, p))) @ np.column_stack((a, b, np.cross(a, b))).T, (0, 0, 0))
    return (-e[0], -e[1], e[2])


FIST = aim((0, 0, -1), (-1, 0, 0))    # round something upright: the thumb is on top
CARRY = aim((0, -.25, -1), (0, -1, .25))  # round a handle: what hangs in it hangs below
OFFER = aim((.62, .12, -.8), (-.1, 1, .1))   # the palm lies open, as if something were still missing in it

STANCE = {  # written for the left side
    "leg": dict(at=(9, 3, 1), bend=(.22, 0, -1), hand=(0, 13, 0)),
    "axe": dict(at=(30, 57, -6), bend=(.7, -1, .5), hand=FIST), "rope": dict(at=(31, 67, -5), bend=(1, -.7, .3), hand=FIST),
    "bell": dict(at=(23, 38, -11), bend=(1, -.5, .7), hand=CARRY), "free": dict(at=(20, 35, -13), bend=(1, -.5, .7), hand=OFFER),
}
LIMBS = {"leg_l": (("leg_l1", "leg_l2", "foot_l"), (THIGH, SHANK), 1), "leg_r": (("leg_r1", "leg_r2", "foot_r"), (THIGH, SHANK), -1),
         **{n: ((f"{n}1", f"{n}2", f"{n}h"), (UPPER, FORE), s) for n, s in SIDE.items()}}

K = Creature("ganesha", sheet=(256, 256), bounds=(8, 9, (0, 2, 0)), limbs=LIMBS, stances=STANCE)


def hand_turn(limb):
    """The turn of a hand in the stance, as the solver will give it."""
    p, y, r = STANCE[limb]["hand"]
    return (-p, -y * SIDE[limb], r * SIDE[limb])


# ---------------------------------------------------------------- legs

def leg(s):
    x = 7.5 * s
    side = 1 if s > 0 else 0
    n = "l" if s > 0 else "r"
    m = (lambda p: p) if s > 0 else mirrored
    out, inn = ("west", "east") if s > 0 else ("east", "west")
    K.bone(f"leg_{n}1", "hips", (x, HIP, 1)).cube(
        (x - 6.5, KNEE - 1, -6), (13, 17, 14), north=m(cloth(2.7, 1.8, 1 + side).crease((.15, .75), (.5, .9), (.9, .78), deep=1)), south=cloth(2, 1.4, 3), up=flat("black", 2), down=flat("black", 0),
        **{out: m(cloth(2.7, 1.8, 2)), inn: cloth(1.6, .8, 5)})
    K.bone(f"leg_{n}2", f"leg_{n}1", (x, KNEE, 1)).cube(
        (x - 6, 3, -5.5), (12, 14, 12), north=m(cloth(2.8, 1.8, 4 + side).crease((.1, .3), (.5, .18), (.85, .3), deep=1)), south=cloth(2, 1.4, 6), up=flat("black", 2), down=flat("black", 0),
        **{out: m(cloth(2.6, 1.8, 7)), inn: cloth(1.6, .8, 8)})
    K[f"leg_{n}2"].cube((x - 7, 4, -6.5), (14, 4, 14), side=cloth(3, 2, 9, foot=0).band(-2, "3 2", "gold").band(-2, "____5___", "gold", 3), up=flat("black", 3), down=flat("black", 0))
    # a broad bare foot: five toes, the big one inside
    big = m(lambda w, h: Face("skin", 4, 3, lip=.6, foot=1, round=0, soft=.1).ink("2__2_2_2__ 2__2_2_2__ 1__1_1_1__", (0, 0), "skin").ink("_55_5_5_5_", (0, 0), "skin")(w, h))
    K.bone(f"foot_{n}", f"leg_{n}2", (x, KNEE - SHANK, 1)).cube(
        (x - 5, -1, -8), (10, 5, 14), side=skin(4, 2.6, 2 + side, ball=.3), up=flat("skin", 4, 3), down=flat("skin", 2))
    K.bone(f"toes_{n}", f"foot_{n}", (x, 0, -8)).cube(
        (x - 5, -1, -12), (10, 3, 5), side=skin(4, 3, 4), north=big, up=m(flat("skin", 4).ink("5555555555 2__2_2_2__ 2__2_2_2__", (0, 2), "skin").ink("_mm_m_m_m_".replace("m", "5"), (0, 4), "skin")), down=flat("skin", 2))


# ---------------------------------------------------------------- arms and hands

def arm(n, i):
    s = SIDE[n]
    x, y, z = SHOULDER[n]
    m = (lambda p: p) if s > 0 else mirrored
    out, inn = ("west", "east") if s > 0 else ("east", "west")
    wrap = "33_33333333 22222222222 12211222112 11111111111"
    K.bone(f"{n}1", "chest", (x, y, z)).cube(
        (x - 3.5, y - 14, z - 3.5), (7, 18, 7), north=m(skin(4.3, 3.4, i, ball=.4).band(9, wrap, "black", i)), south=m(skin(3.6, 2.8, i + 3).band(9, wrap, "black", i + 2)),
        up=flat("skin", 5, i), down=flat("skin", 2), **{out: m(skin(4.4, 3.4, i + 1, ball=.3).band(9, wrap, "black", i + 4)), inn: m(skin(3, 2.4, i + 2).band(9, wrap, "black", i + 6))})
    y -= UPPER
    K.bone(f"{n}2", f"{n}1", (x, y, z)).cube(
        (x - 3, y - 12, z - 3), (6, 14, 6), north=m(skin(3.6, 4, i + 4, lip=-.6, ball=.3)), south=m(skin(3, 3.2, i + 5, lip=-.8).crease((.1, .1), (.9, .16))),
        up=flat("skin", 3), down=flat("skin", 2), **{out: m(skin(3.8, 4, i + 6, lip=-.6)), inn: m(skin(2.8, 3, i + 7, lip=-.4))})
    K[f"{n}2"].cube((x - 3.5, y - 10, z - 3.5), (7, 3, 7), side=cloth(3, 2, i).band(0, "4332433343", "black", i), up=flat("black", 3), down=flat("black", 1))
    y -= FORE
    beads, lying = "040040040 253253253 010010010", "030030030 253253253 010000010 030...030 253...253 010...010 030030030 253253253 010010010"
    round_ = Face("black", 1).ink(beads, (0, 0), "black")
    K.bone(f"beads_{n}", f"{n}2", (x, y + 1, z)).cube((x - 4.5, y - .5, z - 4.5), (9, 3, 9), side=round_, up=Face("black", 1).ink(lying, (0, 0), "black"), down=Face("black", 1).ink(lying, (0, 0), "black"))
    # the hand: hangs in the file, thumb in front, palm to the body
    K.bone(f"{n}h", f"{n}2", (x, y, z)).cube(
        (x - 2, y - 7, z - 4), (4, 8, 8), side=skin(4, 3.4, i), up=flat("skin", 4), down=flat("skin", 2),
        **{out: m(skin(4.4, 3.8, i + 2).ink("3_3_3_3_ 23232323", (0, -2), "skin")), inn: m(skin(3.4, 3, i + 1).crease((.1, .35), (.5, .5), (.8, .3), deep=1).crease((.3, .9), (.35, .6), (.8, .5), deep=.8))})
    grip = {"axe": (72, 80), "rope": (72, 84), "bell": (62, 84), "free": (14, 26)}[n]
    palm = x - s
    if n == "free":
        for j in range(4):
            fz, long = z - 3 + 2 * j, (5, 6, 6, 5)[j]
            K.bone(f"{n}f{j}", f"{n}h", (palm, y - 7, fz), (0, 0, s * (grip[0] + 5 * j))).cube(
                (palm - 1, y - 7 - long, fz - 1), (2, long + 1, 2), side=skin(4.3, 3.6, j, lip=0, round=0), down=flat("skin", 3))
            K.bone(f"{n}g{j}", f"{n}f{j}", (palm, y - 7 - long, fz), (0, 0, s * (grip[1] + 6 * j))).cube(
                (palm - 1, y - 11 - long, fz - 1), (2, 5, 2), side=skin(4.4, 3.8, j + 2, lip=0, round=0, foot=0), down=flat("skin", 3), **{out: lambda w, h: skin(4, 4, 0, soft=0, lip=0, foot=0, round=0).ink("35 55", (0, 3), "skin")(w, h)})
    else:
        knuckles, ends = "43434343 43434343 43434343 43434343 32323232", "43434343 54545454 55555555 .555555."
        K.bone(f"{n}f", f"{n}h", (palm, y - 7, z), (0, 0, s * grip[0])).cube(
            (palm - 1.5, y - 11, z - 4), (3, 5, 8), side=skin(4, 3, 1, soft=0), down=flat("skin", 2), up=flat("skin", 3), **{out: m(skin(4).ink(knuckles, (0, 0), "skin")), inn: m(skin(3).ink(knuckles, (0, 0), "skin"))})
        K.bone(f"{n}g", f"{n}f", (palm, y - 11, z), (0, 0, s * grip[1])).cube(
            (palm - 1, y - 15, z - 4), (2, 4, 8), side=skin(4, 3, 1, soft=0), down=flat("skin", 3), **{out: m(skin(4).ink(ends, (0, 0), "skin")), inn: m(skin(3).ink(ends, (0, 0), "skin"))})
    turn_in = {"free": (-34, 0, s * -12)}.get(n, (-12, 0, s * 52))
    K.bone(f"{n}t", f"{n}h", (palm, y - 2, z - 3), turn_in).cube((palm - 1.5, y - 8, z - 4.5), (3, 7, 3), side=skin(4.2, 3.6, i + 1, round=.3), down=flat("skin", 3), up=flat("skin", 3))
    return palm - s * 2.4, y - 8, z  # where the thing it holds passes through the fist


# ---------------------------------------------------------------- belly, chest and what it wears

def vest(top, bottom=None, seed=0, blots=True, **more):
    f = Face("gold", top, bottom, seed=seed, **{"soft": .35, "round": .5, "lip": .4, "foot": .6, **more})
    return f.blots(seed) if blots else f


HEM = "5555 1111 0000"


def strip(name, parent, at, w, longs, side="n", seed=0, edge=True):
    """A strip of black cloth in links, with a gold end, that hangs from an edge."""
    x, y, z = at
    for i, h in enumerate(longs):
        paint = cloth(2.8 - .3 * i, 2, seed + i, lip=0, foot=0)
        paint.ink(" ".join("3" * h), (0, 0), "gold").ink(" ".join("2" * h), (w - 1, 0), "gold")
        if i == len(longs) - 1:
            paint.band(-2, "43 21", "gold")
        b = K.bone(name + "abc"[i], parent if i == 0 else name + "abc"[i - 1], (x, y, z))
        if side in "ns":
            b.cube((x - w / 2, y - h, z), (w, h, 0), north=paint, south=mirrored(paint))
        else:
            b.cube((x, y - h, z - w / 2), (0, h, w), east=paint, west=mirrored(paint))
        y -= h


def torso():
    K.bone("body", "root", (0, 0, 0))
    K.bone("hips", "body", (0, HIP, 1))
    K["hips"].cube((-13.5, 25, -6.5), (27, 9, 16), side=cloth(2.6, 1.6, 2), up=flat("black", 2), down=flat("black", 0))
    sash = "3433343433 2322232322 2222222222 1121112111 0000000000"
    K["hips"].cube((-14.5, 30, -7.5), (29, 5, 19), side=cloth(3, 2, 1).band(0, sash, "black").band(0, "_", "gold"), up=flat("black", 3), down=flat("black", 1))
    K["hips"].cube((9, 28, -9), (6, 6, 3), side=cloth(3.4, 2, 4).ink("__44__ _3223_ 3_22_2 _3223_ __11__", (0, 1), "gold"), up=flat("black", 4), down=flat("black", 1))
    strip("sash1", "hips", (0, 29, -8.2), 7, (9, 8), "n", 1)
    strip("sash2", "hips", (11, 29, -8.6), 5, (8, 7), "n", 3)
    strip("sash3", "hips", (0, 31, 11.7), 6, (9, 8), "s", 2)

    # ---- the belly: one great round weight in front of the sash
    K.bone("waist", "hips", (0, 34, 3))
    glow = dict(ball=.8, soft=.12, round=.3)
    b = K.bone("belly", "waist", (0, 45, 5))
    quiet = dict(lip=0, round=0, foot=.3, soft=.12)
    b.cube((-14, 29, -10), (28, 19, 19), side=skin(4.4, 3.2, 1, ball=.5, round=.4), north=skin(4.2, 2.8, 2), up=flat("skin", 4), down=flat("skin", 2))
    b.cube((-16.5, 32, -7), (33, 12, 14), side=skin(4.4, 3.2, 5, ball=.5), up=flat("skin", 4), down=flat("skin", 2))
    b.cube((-14, 31, -14), (28, 11, 5), side=skin(4.2, 3.2, 3, **quiet), north=skin(4.3, 3, 4, **quiet), up=flat("skin", 4), down=flat("skin", 2))
    b.cube((-10, 27, -14.5), (20, 18, 6), side=skin(4.2, 3, 3, **quiet), north=skin(4.4, 2.8, 4, **quiet), up=flat("skin", 4), down=flat("skin", 2))
    b.cube((-9.5, 29, -17), (19, 14, 4), side=skin(4.4, 3.2, 6, **quiet), north=skin(5, 3.7, 4, **glow).star(13, (3, 1)), up=flat("skin", 4), down=flat("skin", 3))
    b.cube((-9, 25.5, -12), (18, 2, 13), side=skin(3, 2.4, 6), up=flat("skin", 3), down=flat("skin", 1))
    b.locator("star", (0, 35.5, -18.5))

    # ---- the chest under a golden vest that no longer closes
    K.bone("chest", "waist", (0, 45, 4))

    def front(w, h):
        px = vest(3.6, 3, 1).band(-3, HEM.replace("5555", "4445"), "gold")(w, h)
        px[-2] = stamp(RAMPS["black"][0][2] * w)[0]
        middle = skin(4.4, 3.5, 3, round=0).crease((.5, .1), (.5, 1), deep=.9).crease((.1, .72), (.45, .8), deep=.8).crease((.55, .8), (.9, .72), deep=.8)(12, h)
        for y in range(h):  # the opening grows wider downwards
            half = 2 + (y * 5) // h
            px[y, w // 2 - half:w // 2 + half] = middle[y, 6 - min(6, half):6 + min(6, half)] if half <= 6 else px[y, w // 2 - half:w // 2 + half]
            for c in (w // 2 - half - 1, w // 2 + half):
                px[y, c] = LETTER[RAMPS["gold"][0][5 if y % 5 else 4]]
                px[y, c + (-1 if c < w // 2 else 1)] = LETTER[RAMPS["black"][0][2]]
        return px
    hem = lambda f: f.band(-1, "5", "gold").band(-2, "2", "black").band(-3, "4", "gold")
    K["chest"].cube((-13, 45, -7), (26, 14, 17), north=front, south=hem(vest(3.4, 2.8, 2)), east=hem(vest(3.4, 2.8, 3)), west=hem(vest(3.4, 2.8, 4)), up=flat("gold", 4, 1).blots(3), down=flat("gold", 1))
    yoke = lambda s: vest(3.8, 3.4, s).band(0, "5", "gold")
    K["chest"].cube((-10.5, 58, -5), (21, 4, 13), side=yoke(5), north=lambda w, h: over_middle(yoke(6)(w, h), skin(4.3, 4, 2)(5, h)), up=flat("gold", 4, 2, rim=.8), down=None)
    # flaps: two lie on the belly, two hang under the arms, and the back ends in a tail
    for s in (1, -1):
        n = "l" if s > 0 else "r"
        m = (lambda p: p) if s > 0 else mirrored
        lap = hem(vest(3.6, 3, 2 + s)).ink(" ".join(["52"] * 17), (0, 0), "gold")
        lap.ink(" ".join(["_2"] * 17), (0, 0), "black")
        K.bone(f"vest_{n}", "chest", (14 * s, 47, -10), (-3, 0, 4 * s)).cube((14 * s - 4, 31, -11.2), (8, 17, 1), side=Face("gold", 3, 2), north=m(lap), south=m(vest(2.6, 2, 5, blots=False)), up=flat("gold", 4), down=flat("gold", 2))
        side = hem(vest(3.4, 2.8, 6 + s))
        K.bone(f"wing_{n}", "chest", (17 * s, 47, 1), (0, 0, 3 * s)).cube((17 * s - (0 if s > 0 else 1), 32, -10), (1, 16, 19), side=Face("gold", 3, 2), **{"west" if s > 0 else "east": side, "east" if s > 0 else "west": vest(2, 1.5, 3, blots=False)}, up=flat("gold", 4), down=flat("gold", 2))
    K.bone("back", "chest", (0, 46, 10), (4, 0, 0)).cube((-12, 32, 9.6), (24, 15, 1), side=Face("gold", 3, 2), south=vest(3.2, 2.8, 8), north=vest(2, 1.5, 3, blots=False), up=flat("gold", 4), down=flat("gold", 2))
    for s in (1, -1):  # the coat tails come out again below the sash
        n = "l" if s > 0 else "r"
        x = 7.5 * s
        K.bone(f"tail_{n}", "hips", (x, 31, 10.6), (5, 0, 3 * s)).cube((x - 5.5, 17, 10.1), (11, 14, 1), side=Face("gold", 3, 2), south=hem(vest(3.2, 2.6, 9 + s)), north=vest(2, 1.5, 4, blots=False), up=flat("gold", 4), down=flat("gold", 2))


def over_middle(px, patch):
    h, w = px.shape[:2]
    a = (w - patch.shape[1]) // 2
    px[:, a:a + patch.shape[1]] = patch
    return px


# ---------------------------------------------------------------- the head

LINKS = ((7, 4, 7), (7, 4, 6), (6, 4, 6), (6, 4, 6), (6, 4, 5), (5, 4, 5), (5, 4, 5), (5, 4, 4), (4, 4, 4), (4, 4, 4), (4, 3, 3), (3, 3, 3))
TRUNKS = [f"tr{i + 1}" for i in range(len(LINKS))]
ROOT = np.array((0, 62.5, -14.5))  # where the trunk leaves the face
CURL = ((0, 62.5, -14.5), (0, 55, -21), (1.5, 48, -23), (7, 43.5, -22.5), (13, 44.5, -21), (16, 49, -20.5), (14, 53, -21.5), (11, 52, -22.5))  # how it hangs: down the chest, aside, and rolled up again


def follow(points):
    """The turn of every link when the trunk runs along a smooth line through `points` (as if the head stood at rest)."""
    p = [np.array(q, float) for q in points]
    p = [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]
    line = []
    for i in range(1, len(p) - 2):
        for u in np.linspace(0, 1, 16, endpoint=False):
            line.append(.5 * (2 * p[i] + (p[i + 1] - p[i - 1]) * u + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * u * u + (3 * p[i] - p[i - 1] - 3 * p[i + 1] + p[i + 2]) * u ** 3))
    line.append(p[-2])
    line.append(p[-2] + unit(p[-2] - p[-3]) * 60)  # a line that is too short runs straight on
    at, seg, here, frame, out = 0.0, 0, line[0], np.eye(3), []
    for _, long, _ in LINKS:
        while np.linalg.norm(line[seg + 1] - here) < long:
            seg += 1
        a, b = line[seg], line[seg + 1]  # the point on the line that lies one link away
        d, f = b - a, a - here
        A, B, C = d @ d, 2 * f @ d, f @ f - long * long
        u = (-B + math.sqrt(max(0, B * B - 4 * A * C))) / (2 * A)
        there = a + d * u
        way = flipx(unit(there - here))
        now = arc(frame @ np.array([0, -1.0, 0]), way) @ frame
        out.append(angles(frame.T @ now, (0, 0, 0)))
        frame, here = now, there
    return out


HANGING = follow(CURL)


def trunk_link(i, w, h, d):
    t = 4.4 - .06 * i
    ring = lambda k: Face("skin", t - k, t - k - .3, lip=-1.5, foot=0, round=.8 if w > 4 else .4, soft=.12, seed=i)
    front = ring(0)
    under = Face("skin", 3, 2.6, lip=-1, foot=0, round=.6, soft=.1, seed=i)
    return dict(north=front, south=under, east=ring(.5), west=ring(.5), up=flat("skin", 3), down=flat("skin", 2))


def head():
    K.bone("neck", "chest", (0, 57, 1)).cube((-7, 54, -8), (14, 9, 12), side=skin(3.6, 2.6, 1).crease((0, .45), (.5, .6), (1, .45)), up=flat("skin", 3), down=None)
    K.bone("head", "neck", (0, 62, -2))
    h = K["head"]
    h.cube((-9, 60, -12), (18, 13, 15), side=skin(4.5, 3.2, 2, ball=.3), north=skin(4.6, 3.2, 1, ball=.3), south=skin(4, 2.8, 5), up=flat("skin", 4), down=flat("skin", 2))
    h.cube((-6, 73, -11), (12, 3, 11), side=skin(4.8, 4.2, 3, foot=0), up=flat("skin", 5, 2, rim=-.6))
    h.cube((-7.5, 69, -13), (15, 6, 3), side=skin(4.6, 3.8, 5), up=flat("skin", 5), down=flat("skin", 2))
    h.cube((-5.5, 67.5, -14.5), (11, 9, 3), side=skin(4.6, 4, 4, foot=.4), north=skin(5, 4.2, 4, ball=.5, foot=.4).star(9, (1, 0)), up=flat("skin", 5), down=flat("skin", 2))  # a forehead that comes forward, with the third mark on it
    h.cube((-4.5, 55, -16), (9, 13, 5), side=skin(4.2, 3, 6, ball=.2), north=skin(4.6, 3.8, 7, ball=.2).crease((.1, .3), (.9, .3), deep=1).crease((.1, .55), (.9, .55), deep=1), up=flat("skin", 4), down=flat("skin", 2))
    h.cube((-10, 58, -9), (20, 8, 9), side=skin(4.2, 3, 8, ball=.5), up=flat("skin", 4), down=flat("skin", 2))  # cheeks
    K.bone("jaw", "head", (0, 59, -4)).cube((-4, 54, -12), (8, 4, 9), side=skin(3.4, 2.6, 2).band(0, "1", "skin"), up=flat("skin", 1), down=flat("skin", 2))
    h.locator("eye", (0, 72, -16))

    for s in (1, -1):
        n = "l" if s > 0 else "r"
        m = (lambda p: p) if s > 0 else mirrored
        x = 7.4 * s
        # the eye: a dark slanted almond, a red iris that moves by itself, a heavy lid
        dark = lambda w, hh: stamp("_1ᚠᚠᚠᚠ 1ᚠᚠᚠᚠ1 _1ᚠᚠ1_".replace("_", RAMPS["skin"][0][3]).replace("1", RAMPS["skin"][0][1]))
        K.bone(f"eye_{n}", "head", (x, 66, -12), (0, 0, 14 * s)).cube((x - 3, 64.5, -12.7), (6, 3, 1), north=m(dark), side=flat("skin", 2), up=flat("skin", 2), down=flat("skin", 2))
        K.bone(f"iris_{n}", f"eye_{n}", (x, 66, -12.7)).cube((x - 1, 65, -13), (2, 2, 1), all=lambda w, hh: stamp("ᚦᚨ ᚢᚦ")[:hh, :w])
        K.bone(f"lid_{n}", f"eye_{n}", (x, 68, -12.6)).cube((x - 3.5, 67, -13.4), (7, 1, 1), side=flat("skin", 3), north=flat("skin", 4), up=flat("skin", 4), down=flat("skin", 1))
        K.bone(f"brow_{n}", "head", (x, 69, -12), (0, 0, 15 * s)).cube((x - 4, 68, -14.2), (8, 2, 3), side=skin(4.6, 3.6, 2, round=0), up=flat("skin", 5), down=flat("skin", 1))
        # a short tusk in a gold ring
        ivory = lambda level: skin(level, soft=0, round=0)
        K.bone(f"tusk_{n}", "head", (5.5 * s, 57.5, -13), (24, -16 * s, 0)).cube((5.5 * s - 1, 56.5, -22), (2, 2, 9), side=skin(5, 4, soft=0, round=0), north=ivory(5), up=ivory(5), down=ivory(4))
        K[f"tusk_{n}"].cube((5.5 * s - 1.5, 56, -16), (3, 3, 2), all=metal("gold", 4, 3))
        # the ear: a long horn of skin, bent back and up to a point
        parts = (((7, 7, 3), (0, 24, 14)), ((7, 5, 3), (0, 14, -12)), ((6, 4, 2), (0, 8, -14)), ((6, 2, 1), (0, 6, -14)))
        ex, ey, ez, parent = 8.5 * s, 66.5, -3, "head"
        for i, ((w, hh, d), (rx, ry, rz)) in enumerate(parts):
            name = f"ear_{n}{i + 1}"
            o = (ex if s > 0 else ex - w - 1, ey - hh / 2, ez - d / 2)
            paint = skin(4.6 - .2 * i, 3.6, i + 1, round=0).ink(" ".join("2" * (w + 1) for _ in range(max(1, hh - 4))) if hh > 4 else "", (0, 2), "skin")
            K.bone(name, parent, (ex, ey, ez), (rx, -ry * s, rz * s)).cube(o, (w + 1, hh, d), side=skin(4.2, 3.4, i, round=0), north=m(paint), south=m(skin(4, 3, i, round=0)), up=flat("skin", 5), down=flat("skin", 2))
            ex, parent = ex + w * s, name

    # ---- the trunk
    at = ROOT.copy()
    for i, (w, hh, d) in enumerate(LINKS):
        K.bone(TRUNKS[i], "head" if i == 0 else TRUNKS[i - 1], tuple(float(v) for v in at), tuple(float(v) for v in np.round(HANGING[i], 2))).cube((-w / 2, at[1] - hh, at[2] - d / 2), (w, hh + 1, d), **trunk_link(i, w, hh + 1, d))
        at[1] -= hh

    # ---- the crown: horn that grows out of the back of the skull like a ring of flames
    glow = lambda top, bottom, seed=0: Face("crown", top, bottom, soft=.2, round=0, lip=.4, foot=0, seed=seed)
    K.bone("crown", "head", (0, 70, 0), (-6, 0, 0)).cube((-10, 64, -2), (20, 8, 5), side=glow(3, .4, 1), up=flat("crown", 2), down=flat("crown", 0))
    for name, x, y, tilt, lean in (("crown_m", 0, 71, 0, 0), ("crown_l", 5, 70.5, 15, -.5), ("crown_r", -5, 70.5, -15, .5), ("crown_ll", 8.5, 67.5, 36, -.5), ("crown_rr", -8.5, 67.5, -36, .5)):
        c = K.bone(name, "crown", (x, y, .5), (0, 0, tilt))
        c.cube((x - 2, y, -1), (4, 6, 3), side=glow(3.2, 1.6, 1), up=flat("crown", 3))
        c.cube((x - 1.5 + lean, y + 6, -.5), (3, 5, 2), side=glow(4.2, 3, 2), up=flat("crown", 4))
        c.cube((x - 1 + 2 * lean, y + 11, 0), (2, 4, 1), side=glow(5, 4.4, 3), up=flat("crown", 5))


# ---------------------------------------------------------------- what it carries: dark polished iron, set with gold

def make_axe(at):
    x, y, z = at
    b = K.bone("axe", "axeh", at, upright(hand_turn("axe")))
    b.cube((x - 1, y - 18, z - 1), (2, 41, 2), side=metal("iron", 2.4, 1.6, 1, lip=0, foot=0).band(8, "4 3", "gold").band(26, "4 3 2", "gold"), up=flat("iron", 3), down=flat("iron", 1))
    b.cube((x - 1.5, y - 21, z - 1.5), (3, 4, 3), all=metal("gold", 4, 3))
    b.cube((x - 2, y + 12, z - 2), (4, 9, 4), side=metal("gold", 4, 3, 2).band(4, "2 1", "black"), up=flat("gold", 4), down=flat("gold", 2))
    # the blade: a broad half moon, its edge ground bright
    b.cube((x - 7, y + 12, z - 1), (5, 9, 2), side=metal("iron", 2.6, 1.6, 2, round=0).ink("_444_ 4___4 4_5_4 4___4 _444_", (0, 2), "gold"), up=flat("iron", 4), down=flat("iron", 1))
    b.cube((x - 11, y + 10, z - 1), (4, 13, 2), side=metal("iron", 2.8, 1.8, 3, round=0), up=flat("iron", 4), down=flat("iron", 1))
    b.cube((x - 14, y + 5, z - 1), (3, 23, 2), side=metal("iron", 3.2, 2, 5, round=0), up=flat("iron", 5), down=flat("iron", 2))
    b.cube((x - 16, y + 8, z - .5), (2, 17, 1), side=Face("iron", 5, 4, soft=.2, round=0, lip=0), up=flat("iron", 5), down=flat("iron", 4))
    b.cube((x + 2, y + 14, z - 1), (4, 4, 2), side=metal("iron", 3, 2, 4), up=flat("iron", 4), down=flat("iron", 1))
    b.locator("edge", (x - 14, y + 16, z))


def make_noose(at):
    x, y, z = at
    def twist(w, h):
        """Two strands laid round each other."""
        rows = ["41" if j % 4 == 0 else "13" if j % 4 == 1 else "32" if j % 4 == 2 else "24" for j in range(h)] if w == 2 else ["".join("4132"[(i + 2 * j) % 4] for i in range(w)) for j in range(h)]
        return Face("iron", 2, soft=0, round=0, lip=0, foot=0).ink(" ".join(rows), (0, 0), "iron")(w, h)

    b = K.bone("noose", "ropeh", at, upright(hand_turn("rope")))
    b.cube((x - 1, y - 5, z - 1), (2, 9, 2), all=twist)
    b.cube((x - 2, y - 9, z - 2), (4, 5, 4), side=metal("gold", 4, 2.6, 1).band(2, "1", "gold"), up=flat("gold", 4), down=flat("gold", 2))
    loop = K.bone("loop", "noose", (x, y - 8, z))
    for ox, oy, w, h in ((-3, -11, 6, 2), (-5, -13, 3, 2), (2, -13, 3, 2), (-7, -21, 2, 9), (5, -21, 2, 9), (-6, -23, 3, 2), (3, -23, 3, 2), (-4, -25, 8, 2)):
        loop.cube((x + ox, y + oy, z - 1), (w, h, 2), all=twist)
    tail = K.bone("rope_end", "noose", (x, y + 3, z))
    tail.cube((x - 1, y + 3, z - 1), (2, 3, 2), all=twist)
    loop.locator("loop", (x, y - 18, z))


def make_bell(at):
    x, y, z = at
    b = K.bone("bell", "bellh", at, upright(hand_turn("bell")))
    b.cube((x - 1.5, y - 4, z - 1), (3, 5, 2), all=metal("gold", 4, 3))
    b.cube((x - 3, y - 6, z - 3), (6, 2, 6), side=metal("iron", 3, 2, 1), up=flat("iron", 4))
    ring = "_444_ 4___4 4_5_4 4___4 _444_"  # an empty ring round a dot, as on the axe
    b.cube((x - 4.5, y - 15, z - 4.5), (9, 9, 9), side=metal("iron", 2.6, 1.6, 2).band(0, "4 2", "gold").band(-1, "4", "gold").ink(ring, (2, 3), "gold"), up=flat("iron", 4), down=flat("iron", 0))
    b.cube((x - 5.5, y - 17, z - 5.5), (11, 2, 11), side=metal("iron", 3.4, 2, 3).band(1, "4", "gold"), up=flat("iron", 4), down=flat("iron", 0))
    K.bone("clapper", "bell", (x, y - 9, z)).cube((x - 1, y - 20, z - 1), (2, 5, 2), all=metal("gold", 4, 3))
    b.locator("mouth", (x, y - 17, z))


# ---------------------------------------------------------------- the hole it tears into the air

def torn(w, h, inner):
    """A tall tear: white, frayed edges, as if the air were paper, round a dark that is not quite empty."""
    rows, kind = [], RAMPS["tear"][0]
    fray = lambda y, side: 1.2 * math.sin(y * .31 + side * 2.1) + .9 * math.sin(y * .77 + side * 4.4) + .7 * math.sin(y * 1.93 + side)
    for y in range(h):
        v = (y + .5) / h * 2 - 1
        round_ = max(0, 1 - abs(v) ** 1.9)
        row = ""
        for x in range(w):
            u = x + .5 - w / 2
            half = round_ * (w / 2 - 3.6) + fray(y, 1 if u > 0 else 0) * min(1, round_ * 1.6)
            d = half - abs(u)
            if inner:
                gleam = math.sin(x * 12.99 + y * 78.23) * 43.7
                deep = math.sin(x * .31 + y * .13) + math.sin(y * .21 - x * .17)
                row += "." if d < 2.4 else "1" if d < 4.2 or deep > 1.1 else "3" if gleam - math.floor(gleam) > .985 else "0"
            else:
                row += "." if d < 0 else "5" if d < 1.4 else "4" if d < 2.5 else "3" if d < 3.6 else "."
        rows.append("".join(kind[int(c)] if c != "." else c for c in row))
    return stamp(rows)


def rift():
    b = K.bone("rift", "root", (0, 38, 0))
    b.cube((-16, 4, 0), (32, 68, 0), north=torn(32, 68, False), south=torn(32, 68, False))
    K.bone("rift_in", "rift", (0, 38, .4)).cube((-16, 4, .4), (32, 68, 0), north=torn(32, 68, True), south=torn(32, 68, True)).locator("gap", (0, 38, -1))


def build():
    K.bone("root", None, (0, 0, 0))
    torso()
    leg(1)
    leg(-1)
    grips = {n: arm(n, i) for i, n in enumerate(("rope", "axe", "bell", "free"))}
    make_axe(grips["axe"])
    make_noose(grips["rope"])
    make_bell(grips["bell"])
    head()
    rift()


build()


# ================================================================ the giant hand: it rises round the arena, and it comes down

H = Creature("ganesha_hand", sheet=(128, 128), bounds=(5, 12, (0, 3, 0)))


def build_hand():
    """One of its hands, as high as two people, without the rest of it: the same skin, black cloth and beads. Upright it grasps at the sky; turned over it stands on its palm."""
    H.bone("root", None, (0, 0, 0))
    arm = H.bone("arm", "root", (0, 18, 0)).cube((-6, -3, -5), (12, 22, 10), side=skin(4.4, 3, 1, ball=.3).crease((.2, .1), (.35, .4), (.25, .7), deep=.8), up=flat("skin", 3), down=Face("skin", 0, 0).ink("01110 12221 12321 01210", (3, 3), "skin"))
    arm.cube((-6.5, 5, -5.5), (13, 9, 11), side=cloth(3, 2, 2).band(1, "4432333443", "black").band(4, "_44433__33", "black", 3).band(-2, "3332_33443", "black", 5), up=flat("black", 3), down=flat("black", 1))
    arm.cube((-5, 18, -4), (10, 12, 8), side=skin(3.8, 4.2, 3, lip=-.6).crease((.1, .7), (.9, .76), deep=.8), up=flat("skin", 3), down=flat("skin", 1))
    round_ = lambda w, h: Face("black", 1, seed=0).band(0, "_33_ 3443 2332 _11_".replace("_", "0"), "black")(w, h)
    H.bone("beads", "arm", (0, 25, 0)).cube((-8, 22, -7), (16, 4, 14), side=round_, up=Face("black", 1, rim=2), down=Face("black", 1, rim=2))
    H.bone("string", "beads", (4, 23, -7)).cube((2.5, 13, -8.5), (3, 9, 3), side=lambda w, h: Face("black", 1).ink("040 253 010 040 253 010 040 354 121", (0, 0), "black")(w, h), up=flat("black", 2), down=flat("gold", 3))
    H.bone("rag", "arm", (-4, 12, -5.8)).cube((-6, 1, -5.8), (5, 11, 0), north=cloth(2.8, 2, 3, lip=0, foot=0).ink("___2. .__.. .___.", (0, 8)).ink("3 3 3 3 3 3 3 3", (0, 0), "gold"), south=cloth(2, 1.4, 4, lip=0, foot=0).ink(".2___ ..__. .___.", (0, 8)))
    # the palm carries the black star as well
    H.bone("palm", "arm", (0, 30, 0)).cube((-7.5, 29, -3.5), (15, 13, 7), side=skin(4, 3.2, 2), north=skin(4, 3.2, 4, ball=.4).crease((.1, .15), (.4, .1), (.9, .22), deep=.9).star(9, (3, 3)), south=skin(4.6, 3.8, 5, ball=.3).ink("_3___3___3___3_ 333_333_333_333", (0, 1), "skin"), up=flat("skin", 4), down=flat("skin", 2))
    for i, (x, long, tip) in enumerate(((5.6, 8, 6), (1.9, 9, 8), (-1.9, 9, 8), (-5.6, 8, 7))):
        y = 41 + (0, 1, 1, 0)[i]
        H.bone(f"f{i}", "palm", (x, y, 0), (8 + i * 3, 0, (1.5 - i) * 9)).cube((x - 2, y - 1, -2), (4, long + 1, 4), side=skin(4.4, 3.8, i * 4, round=0), north=skin(3.8, 3.2, i, round=0).crease((0, .1), (1, .1), deep=.9), up=flat("skin", 4))
        H.bone(f"g{i}", f"f{i}", (x, y + long, 0), (22 + (i * 5) % 3 * 8, 0, 0)).cube((x - 1.5, y + long - 1, -1.5), (3, tip + 1, 3), side=skin(4.8, 4, i * 2, round=0), north=skin(4, 3.6, i, round=0).crease((0, .85), (1, .85), deep=.9), up=flat("skin", 5), south=skin(4.6, 4, i, round=0).ink("353 555 353", (0, 0), "skin"))
    H.bone("t1", "palm", (-7, 33, -1), (14, 0, -46)).cube((-9, 32, -3), (4, 10, 4), side=skin(4.4, 3.6, 3, round=.3), up=flat("skin", 4), down=flat("skin", 2))
    H.bone("t2", "t1", (-7, 41, -1), (24, 0, 30)).cube((-8.5, 40, -2.5), (3, 7, 3), side=skin(4.8, 4, 6, round=0), up=flat("skin", 5), south=skin(4.6, 4, 1, round=0).ink("353 555 353", (0, 0), "skin"))


# ================================================================ the seal: a golden plate with the black star, held out by a hand from below

E = Creature("ganesha_seal", sheet=(64, 64), bounds=(3, 4, (0, 1, 0)))
PLATE = 17  # texels across


def plate():
    """The whole round plate as one picture: a raised rim, a hammered field, the star."""
    px, gold = Face("gold", 4.2, 3.2, soft=.25, round=0, lip=0, foot=0, seed=3)(PLATE, PLATE), RAMPS["gold"][0]
    for y in range(PLATE):
        for x in range(PLATE):
            far = math.hypot(x - 8, y - 8)
            if far >= 7:
                px[y, x] = LETTER[gold[5 if x + y < 14 else 4 if x + y < 20 else 3]]
            elif far >= 6:
                px[y, x] = LETTER[gold[1]]
    return over(px, astroid(11).replace("0", RAMPS["black"][0][0]), (3, 3))


def build_seal():
    E.bone("root", None, (0, 0, 0))
    stem = E.bone("stem", "root", (0, 0, 0)).cube((-2, -4, -2), (4, 11, 4), side=skin(4, 3.2, 2).ink("0000 2422 1211", (0, 4), "black"), up=flat("skin", 3), down=flat("skin", 1))
    stem.cube((-3, 5, -3), (6, 3, 6), side=Face("black", 1).ink("040040 253253 010010", (0, 0), "black"), up=flat("black", 2), down=flat("black", 1))
    E.bone("hand", "stem", (0, 8, 0)).cube((-4, 7, -2.5), (8, 3, 5), side=skin(4.2, 3.4, 3), up=flat("skin", 3), down=flat("skin", 2))
    whole, middle = plate(), 18.5
    E.bone("plate", "hand", (0, middle, 0))
    for name, x0, w, y0, h in (("p0", 0, 9, 0, 9), ("p1", -8, 8, 0, 9), ("p2", 0, 9, -8, 8), ("p3", -8, 8, -8, 8)):  # four pieces that only its breaking parts
        b = E.bone(name, "plate", (.5, middle, 0))
        cut = 3  # each piece is two boxes, so that the corner of the round stays free
        for bx, bw, by, bh in ((x0 + (cut if x0 else 0), w - cut, y0, h), (x0 if x0 else w - cut, cut, y0 + (cut if y0 else 0), h - cut)):
            col, row = bx + 8, 9 - (by + bh)
            face = whole[row:row + bh, col:col + bw]
            b.cube((bx - .5, middle + by - .5, -1), (bw, bh, 2), north=face, south=face[:, ::-1], east=flat("gold", 4), west=flat("gold", 3), up=flat("gold", 5), down=flat("gold", 2))
    for i, (x, z, way) in enumerate(((-3, -1.6, 0), (0, -1.6, 0), (3, -1.6, 0), (2, 1.6, 180), (-2, 1.6, 180))):
        E.bone(f"f{i}", "hand", (x, 9, z), (-6, way, 0)).cube((x - 1, 8, z - 1), (2, 4, 2), side=skin(4.4, 3.8, i, round=0), up=flat("skin", 4))
        E.bone(f"g{i}", f"f{i}", (x, 11.5, z), (20, 0, 0)).cube((x - 1, 11, z - 1), (2, 2, 2), side=skin(4.8, 4.4, i, round=0, foot=0), up=flat("skin", 5))


build_hand()
build_seal()


# ================================================================ poses. Times in seconds; what the script counts on is written beside it

STRIDE = 48  # what it walks in one round of two steps; the client entity divides the distance by the same number
SPINE = ("root", "body", "hips", "waist", "chest", "neck", "head")


def num(*keys):
    """A track that gives a plain number."""
    return float(track(*keys))


def frame(body, upto="chest"):
    """Where a pose of the body has taken the chest: (turn, shift) in the world."""
    A, o = np.eye(3), np.zeros(3)
    for n in SPINE[:SPINE.index(upto) + 1]:
        d, pv = body.get(n, {}), flipx(K[n].pivot)
        r = turn(np.array(d.get("rotation", (0, 0, 0)), float))
        A, o = A @ r, A @ (pv + flipx(d.get("position", (0, 0, 0))) - r @ pv) + o
    return A, o


HELD = {"rope": "noose", "bell": "bell"}  # what hangs straight down from a hand
TOOLS = {**HELD, "axe": "axe"}
_last = {}  # the angles of the moment before, so that nothing turns the long way round


def pose(body, hands=None, feet=None):
    """Body and legs as they are, and the four arms where the chest takes them.
    hands: {arm: dict(at, bend, hand[, grip][, swing][, fix, ground, laid][, lost, lay, lies])}, as if the chest stood at rest and written for
    the left side. grip: 1 closed as in the stance, 0 open. swing: turn of what hangs in the hand. fix 0..1: how far the hand is not carried
    but holds on to the place `ground` in the world, turned as `laid`. lost 0..1: how far the thing has left the hand for the place `lay` in
    the world, turned as `lies`."""
    A, o = frame(body)
    limbs, more = dict(feet or {}), {}
    for n, s in SIDE.items():
        w = {**STANCE[n], **(hands or {}).get(n, {})}
        side = lambda v: flipx((v[0] * s, v[1], v[2]))
        about = lambda h: turn((-h[0], -h[1] * s, h[2] * s))
        at, M, bend, fix = A @ side(w["at"]) + o, A @ about(w["hand"]), A @ side(w["bend"]), float(w.get("fix", 0))
        if fix > 0:
            at = at * (1 - fix) + side(w["ground"]) * fix
            M = blend(M, about(w.get("laid", w["hand"])), fix)
        e = angles(M, (0, 0, 0))
        limbs[n] = dict(at=tuple(flipx(at) * (s, 1, 1)), bend=tuple(flipx(bend) * (s, 1, 1)), hand=(-e[0], -e[1] * s, e[2] * s))
        lost = float(w.get("lost", 0))
        if n in HELD or lost > 0:
            thing = K[TOOLS[n]]
            rest = np.array(thing.rest)
            m = turn(w.get("swing", (0, 0, 0))) if n in HELD else M @ turn(rest)
            if lost > 0:
                m = blend(m, turn(np.array(w["lies"]) * (1, s, s)), min(1, lost))
                grip = at + M @ (flipx(thing.pivot) - flipx(K[f"{n}h"].pivot))
                more[thing.name] = {"position": flipx(M.T @ (side(w["lay"]) - grip)) * lost}
            now = angles(M.T @ m, _last.get(n, rest))
            _last[n] = now
            more.setdefault(thing.name, {})["rotation"] = now - rest
        if "grip" in w:
            u = float(w["grip"])
            for f in K.bones.values():
                if f.name[:-1] == n and f.name[-1] in "fg" or f.name[:-2] == n and f.name[-2] in "fg":
                    more[f.name] = {"rotation": (np.array((0, 0, s * (78 if f.name[len(n)] == "f" else 86))) * u - f.rest) if n == "free" else np.array(f.rest) * (u - 1)}
            more[f"{n}t"] = {"rotation": np.array((0, 0, s * (40 * u if n == "free" else 52 * (u - 1))))}
    bend = sum(float(body.get(b, {}).get("rotation", (0, 0, 0))[0]) for b in ("waist", "chest"))  # what hangs from the chest goes on hanging when it bends
    return add(body, more, {"wing_l": {"rotation": (-.8 * bend, 0, 0)}, "wing_r": {"rotation": (-.8 * bend, 0, 0)}, "back": {"rotation": (-.85 * max(0, bend), 0, 0)}}), limbs


def blend(a, b, u):
    """The turn between two turns."""
    m = a.T @ b
    c = max(-1, min(1, (np.trace(m) - 1) / 2))
    w = math.acos(c) * u
    if abs(w) < 1e-6:
        return a
    axis = np.array([m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1]])
    if np.linalg.norm(axis) < 1e-6:
        return b if u > .5 else a
    k = unit(axis)
    x = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return a @ (np.eye(3) + math.sin(w) * x + (1 - math.cos(w)) * x @ x)


def go(arm_, u, **target):
    """An arm on its way (0..1) from its stance to `target`."""
    rest = {"swing": (0, 0, 0), **STANCE[arm_]}
    if "ground" in target:
        rest.update(fix=0, ground=target["ground"], laid=target.get("laid", STANCE[arm_]["hand"]))
        target = {"fix": 1, **target}
    if "grip" in target:
        rest["grip"] = .2 if arm_ == "free" else 1
    return {k: np.array(v, float) * (1 - u) + np.array(target.get(k, v), float) * u for k, v in rest.items()}


def lean(x=0.0, y=0.0, z=0.0, hips=(0, 0, 0), share=(.25, .35, .4)):
    """A bend that hips, waist and chest share, and where the hips are."""
    return {b: {"rotation": (x * k, y * k, z * k), **({"position": hips} if b == "hips" else {})} for b, k in zip(("hips", "waist", "chest"), share)}


def head_turn(x=0.0, y=0.0, z=0.0):
    return {"neck": {"rotation": (x * .4, y * .4, z * .4)}, "head": {"rotation": (x * .6, y * .6, z * .6)}}


def calm(body, k=1.0):
    """The head stays level whatever the body does."""
    r = sum(np.array(body.get(b, {}).get("rotation", (0, 0, 0)), float) for b in ("hips", "waist", "chest"))
    return add(body, head_turn(*(-k * r)))


def put(limb, dx=0.0, dy=0.0, dz=0.0, pitch=0.0, yaw=0.0, **more):
    """A foot moved from its place: outwards, up, back."""
    p = STANCE["leg"]
    return dict(at=(p["at"][0] + dx, p["at"][1] + dy, p["at"][2] + dz), hand=(p["hand"][0] + pitch, p["hand"][1] + yaw, p["hand"][2]), **more)


def ears(open_=0.0, up=0.0, tip=0.0):
    """open_: both forward; up: both raised; tip: how far the points follow."""
    out = {}
    for n, s in (("l", 1), ("r", -1)):
        for i, k in enumerate((1, .5, .4, .4)):
            out[f"ear_{n}{i + 1}"] = {"rotation": (0, s * (open_ * k + tip * (.3, .8, 1, 1.2)[i]), s * up * k)}
    return out


def lids(shut):
    """0 as it is, 1 closed, less than 0 wide open."""
    return {f"lid_{n}": {"scale": (1, max(.05, 1 + 2.6 * float(shut)), 1)} for n in "lr"}


def trunk(points, u=1.0):
    """The trunk along another line, given as if the head stood at rest."""
    return {n: {"rotation": (a - b) * u} for n, a, b in zip(TRUNKS, follow(points), HANGING)}


def trunk_at(body, points, u=1.0, size=1.0):
    """The trunk along a line that is given in the world, whatever the head does; `size`: how far it stretches."""
    A, o = frame(body, "head")
    here = [flipx(A.T @ (flipx(p) - o)) for p in points]
    return {**trunk([ROOT + (p - ROOT) / size for p in [ROOT, *here]], u)}


def lines(a, b, u):
    return [tuple(np.array(p) * (1 - u) + np.array(q) * u) for p, q in zip(a, b)]


def sway(t, size, period, axis=2, lag=.07, grow=1.12):
    return chain(TRUNKS, 0, t, size, period, lag, axis=axis, grow=grow)


def closed(clip):
    """There is no hole in the air in this clip."""
    def f(t):
        if t == 0:
            _last.clear()
        body, limbs = clip(t)
        return add(body, {"rift": {"scale": (0, 0, 0)}}), limbs
    return f


def torn_open(clip):
    """A clip that brings its own hole in the air."""
    def f(t):
        if t == 0:
            _last.clear()
        return clip(t)
    return f


# ---------------------------------------------------------------- standing and walking

def idle(t):
    """6 s. It stands like a gate. The belly fills and sinks, the weight goes from one foot to the other, an ear strikes, it blinks; the trunk is never still."""
    breath, side = wave(t, 3), wave(t, 6)
    late_ = wave(t, 3, .14)
    flick = max(0, 1 - abs(t - 1.5) / .16) - .5 * max(0, 1 - abs(t - 1.78) / .14) + .8 * max(0, 1 - abs(t - 4.4) / .16) - .4 * max(0, 1 - abs(t - 4.68) / .14)
    blink = max(0, 1 - abs(t - 2.6) / .11, 1 - abs(t - 5.5) / .11, 1 - abs(t - 5.75) / .1)
    body = calm(add(lean(-.8 * breath, 1.6 * wave(t, 6, .1), 1.0 * side, hips=(1.3 * side, -.5 - .25 * breath, 0)), {
        "hips": {"rotation": (0, 0, -.8 * side)}, "chest": {"position": (0, .45 * breath, 0)},
        "belly": {"scale": (1 + .012 * late_, 1 + .01 * late_, 1 + .03 * late_), "position": (0, .25 * late_, 0)},
        "crown": {"scale": (1, 1 + .035 * wave(t, 1.5), 1)},
    }), .9)
    body = add(body, head_turn(1.4 * wave(t, 6, .3), 0, -.8 * wave(t, 6, .2)), ears(2 * late_, 1.5 * breath, 9 * flick), lids(blink), sway(t, 2.6, 6), sway(t, 1.8, 3, 0, .09), {f"beads_{n}": {"rotation": (0, 0, 2 * wave(t, 3, .3))} for n in SIDE})
    for j in range(4):  # one finger after the other tries what is not there
        u = max(0, wave(t, 6, .1 + .06 * j)) ** 2
        body[f"freef{j}"], body[f"freeg{j}"] = {"rotation": (0, 0, 26 * u)}, {"rotation": (0, 0, 34 * u)}
    return pose(body, {"axe": dict(at=(30, 57 + .5 * breath, -6)), "rope": dict(at=(31, 67 + .5 * late_, -5), swing=(2.5 * wave(t, 3, .2), 0, 3.5 * wave(t, 6, .1))),
                       "bell": dict(at=(23, 38 + .4 * late_, -11), swing=(2 * wave(t, 3, .3), 0, 3 * wave(t, 6, .22))), "free": dict(at=(20, 35 + .5 * wave(t, 6, .4), -13))})


FEEL = ((0, 62.5, -14.5), (0, 58, -23), (0, 55, -31), (-1, 58, -39), (-1, 65, -43), (0, 71, -41), (1, 74, -36), (1, 73, -32))    # raised to the forehead of whoever stands before it


def wait(t):
    """5 s, now and then: the trunk unrolls and feels the air in front of it, the open hand closes on something, and lets it go."""
    out = num(t, (0, 0), (1.3, 1), (2.9, 1), (4.2, 0))
    fist = num(t, (.8, 0), (1.9, 1), (2.3, 1), (2.45, 1.05), (3.2, 0))
    lift = num(t, (.5, 0), (1.9, 1), (2.4, 1), (3.4, 0))
    sniff = num(t, (1.2, 0), (1.6, 1), (2.6, 1), (3, 0)) * wave(t, .42)
    breath = wave(t, 5)
    body = calm(add(lean(-2.5 * out, -4 * lift, 0, hips=(-1.2 * lift, -.5 - .3 * out, 0)), {"belly": {"scale": (1 + .015 * out, 1 + .012 * out, 1 + .035 * out + .01 * sniff)}, "chest": {"position": (0, .5 * out, 0)}}), .8)
    body = add(body, head_turn(-5 * out + 1.0 * sniff, 0, 4 * out), ears(5 * out, 3 * out, 3 * sniff), trunk(lines(CURL, FEEL, out)), sway(t, 2.5, 2.5), sway(t, 2 * abs(out), .84, 0, .08), lids(.18 * lift))
    return pose(body, {"free": {**go("free", lift, at=(19, 43, -16)), "grip": .2 + .8 * fist}, "bell": dict(swing=(4 * lift * wave(t, 1.6), 0, 2 * wave(t, 5))), "rope": dict(swing=(2 * wave(t, 5, .2), 0, 4 * wave(t, 2.5, .1)))})


def tread(p, reach, lift, duty=.64):
    """A heavy step: up in one go, a moment in the air, straight down and flat. How far ahead, how high, how far the toes hang."""
    half = reach * duty / 2
    if p < duty:
        return half - 2 * half * p / duty, 0.0, 0.0
    u = (p - duty) / (1 - duty)
    ahead = -half + 2 * half * smooth(min(1, u / .84))
    high = lift * (smooth(min(1, u / .5)) if u < .62 else 1 - ((u - .62) / .38) ** 2)
    return ahead, high, math.sin(math.pi * min(1, u / .7)) if u < .7 else 0.0


def thud(p, lag=0.0, back=.5):
    """What a step does to a part of the body: down at once, slowly up again, a little too far. p: time since the foot landed, in rounds; two steps in one."""
    p = (p - lag) % .5
    return smooth(p / .07) if p < .07 else math.cos(math.pi * 1.5 * (p - .07) / .43) * (1 - (p - .07) / .43) ** 1.2 * (1 if p < .21 else back)


def walk(t):
    """One round of two steps (t 0..1; the left foot lands at 0, the right one at .5). The foot lands flat; then the belly arrives, then the gold, then the beads and the ears."""
    feet, body = {}, {}
    for n, k in (("l", 0), ("r", .5)):
        ahead, up, hang = tread((t + k) % 1, STRIDE, 8.5)
        feet[f"leg_{n}"] = put("leg", -1.2, up, -ahead, pitch=10 * hang, yaw=-4)
        body[f"toes_{n}"] = {"rotation": (12 * hang, 0, 0)}
    side = -math.cos(2 * math.pi * (t - .07))  # over the foot that carries: at .3 the left one
    over_ = math.sin(2 * math.pi * (t - .05))
    hit = [thud(t, lag) for lag in (0, .05, .09, .13, .17)]
    body = add(body, lean(3, -5 * side, -2.2 * over_, hips=(2.2 * over_, -3.6 - 1.5 * hit[0], -.5)), {
        "hips": {"rotation": (0, 9 * side, 2.6 * over_)}, "chest": {"position": (0, -.5 * hit[1], 0), "rotation": (1.2 * hit[1], 0, 0)},
        "belly": {"position": (0, -1.5 * hit[1], -.4 * hit[1]), "rotation": (2.6 * hit[2], 0, 1.6 * over_), "scale": (1 + .012 * hit[1], 1 - .02 * hit[1], 1)},
        "vest_l": {"rotation": (-5 * hit[2], 0, 3 + 3 * hit[3])}, "vest_r": {"rotation": (-5 * hit[2], 0, -3 - 3 * hit[3])}, "wing_l": {"rotation": (0, 0, 2 + 3 * hit[3])}, "wing_r": {"rotation": (0, 0, -2 - 3 * hit[3])},
        "tail_l": {"rotation": (5 + 6 * hit[3], 0, 0)}, "tail_r": {"rotation": (5 + 6 * thud(t, .16), 0, 0)}, "back": {"rotation": (1 + 2 * hit[2], 0, 0)},
        **{f"beads_{n}": {"position": (0, 1.1 * hit[3], 0), "rotation": (9 * hit[4], 0, 6 * over_)} for n in SIDE},
    })
    body = add(calm(body, .92), {"head": {"position": (-1.2 * over_, .9 * hit[0], 0)}}, head_turn(1.0 * hit[2], 0, 0), ears(-3 - 3 * hit[3], -4 * hit[3], -5 * hit[4]), sway(t, -5.5, 1, 2, .07, 1.06), sway(t, 2.2, .5, 0, .08), {"tr1": {"rotation": (0, 0, 5 * over_)}})
    return pose(body, {
        "axe": dict(at=(30, 56 - .8 * hit[2], -6 + 2.5 * side)), "rope": dict(at=(31, 67 - .9 * hit[2], -5 - 2.5 * side), swing=(9 * hit[4], 0, 9 * math.sin(2 * math.pi * (t - .22)))),
        "bell": dict(at=(23, 38 - .9 * hit[2], -11 + 3 * side), swing=(6 * hit[4] + 5 * side, 0, 10 * math.sin(2 * math.pi * (t - .2)))), "free": dict(at=(20, 35 - .8 * hit[2], -13 - 2.5 * side)),
    }, feet)


# ---------------------------------------------------------------- the Procession: it lowers its head, and then nothing stops it

COIL = ((0, 62.5, -14.5), (0, 55, -20.5), (0, 48, -22), (0, 43.5, -18.5), (0, 45, -14.5), (0, 50, -14), (0, 52, -17.5), (0, 49, -19))  # rolled up out of the way
BACK = aim((0, -.55, -.83), (-1, 0, 0))   # a fist that trails, what it holds leaning forwards
TRAIL = {"axe": dict(at=(31, 52, 13), hand=BACK, bend=(1, -.3, .8)), "rope": dict(at=(31, 54, 13), hand=BACK, bend=(1, -.3, .8)), "bell": dict(at=(25, 40, 11), bend=(1, 0, .8)), "free": dict(at=(24, 40, 9), hand=aim((.3, -.8, .1), (-1, 0, .3)), bend=(1, 0, .8), grip=.7)}


def lowered(k):
    """How it stands behind its own forehead: bent forward, the points of ears and crown laid back, the trunk rolled up."""
    return add(lean(36 * k, share=(.3, .35, .35)), head_turn(-14 * k), ears(-16 * k, 5 * k), trunk(lines(CURL, COIL, min(1, max(0, k)))), {"belly": {"rotation": (-9 * k, 0, 0), "position": (0, -.6 * k, 0)}})


def brace(t):  # 1.5 s = 30 ticks: the lane is on the ground all this time
    """First the weight goes back. Then the head goes down, one foot rakes the ground twice, and it holds its breath."""
    back = num(t, (0, 0), (.24, 1), (.6, 0))
    k = num(t, (.12, 0), (.55, 1.05), (.75, 1))
    coil = num(t, (1.12, 0), (1.36, 1))
    rake, dust = 0.0, 0.0
    for at in (.56, .86):
        u = num(t, (at, 0), (at + .1, 1), (at + .24, 2, late))
        rake += -9 * min(1, u) + 9 * max(0, u - 1)
        dust = max(dust, 3.4 * math.sin(math.pi * min(1, u)) if 0 < u < 1 else 0)
    body = add(lean(-9 * back), lowered(k), {"hips": {"position": (.25 * coil * wave(t, .07), -1 - 5.5 * k - 1.6 * coil, 2.5 * back + 4.5 * k + 2.6 * coil)}, "belly": {"position": (0, -.8 * coil, 0)}})
    feet = {"leg_l": put("leg", 1.5 * k, 0, -5 * num(t, (.1, 0), (.4, 1)), yaw=-6 * k), "leg_r": put("leg", 1.5 * k, 4 * math.sin(math.pi * num(t, (.08, 0), (.42, 1, straight))) + dust, 9 * num(t, (.08, 0), (.42, 1)) + rake, pitch=2.2 * dust)}
    hold = num(t, (.2, 0), (.75, 1))
    return pose(add(body, lids(-.12 * k)), {n: go(n, hold, **d, **({"swing": (16, 0, 0)} if n in HELD else {})) for n, d in TRAIL.items()}, feet)


def charge(t):  # .44 s a round; the script says how fast it moves
    """The weight runs, and it runs after it: two great steps a round, and for a moment both feet are off the ground."""
    feet, body = {}, {}
    p = t / .44
    for n, k in (("l", 0), ("r", .5)):
        ahead, up = step((p + k) % 1, 97, 10, .35)
        feet[f"leg_{n}"] = put("leg", -1, up, -ahead - 3, pitch=2.6 * up, yaw=-8)
        body[f"toes_{n}"] = {"rotation": (2 * up, 0, 0)}
    beat, roll = wave(p, .5, .1), wave(p, 1, .1)
    flap = lambda lag, base, size: {"rotation": (base + size * wave(p, .5, lag), 0, 4 * wave(p, 1, lag))}
    body = add(body, lowered(1), lean(4 + 2 * beat, 7 * roll, 2 * roll, hips=(1.2 * roll, -4.6 + 1.5 * beat, -3)), {
        "belly": {"position": (0, -1.2 * wave(p, .5, .3), 0), "rotation": (4 * wave(p, .5, .35), 0, 3 * wave(p, 1, .3))}, "tail_l": flap(.2, 44, 12), "tail_r": flap(.35, 44, 12), "back": flap(.15, 7, 4),
        "sash1a": flap(.2, 40, 14), "sash1b": flap(.4, 24, 18), "sash2a": flap(.3, 34, 14), "sash2b": flap(.5, 22, 18), "sash3a": flap(.1, 50, 12), "sash3b": flap(.3, 20, 16),
        "vest_l": flap(.2, 16, 7), "vest_r": flap(.3, 16, 7), "crown": {"scale": (1, 1.08 + .06 * wave(p, .25), 1)},
        **{f"beads_{n}": {"rotation": (12 * wave(p, .5, .3), 0, 10 * wave(p, .5, .1))} for n in SIDE},
    }, head_turn(-3 * beat, -5 * roll, -2 * roll), lids(-.15))
    hands = {n: {**go(n, 1, **d), "at": np.array(d["at"], float) + (0, 1.2 * beat, 3 * roll * (1 if n in ("axe", "bell") else -1))} for n, d in TRAIL.items()}
    for n in HELD:
        hands[n]["swing"] = (30 + 12 * wave(p, .5, .2), 0, 12 * wave(p, 1, .3))
    return pose(body, hands, feet)


def stuck(t):  # 2 s = 40 ticks: the opening
    """The charge is over and the weight goes on: it tips over its own feet, catches itself on two hands, hangs there panting, and heaves itself up again."""
    k = num(t, (0, .45), (.14, 1.12, fast), (.32, 1), (1.3, 1), (1.42, 1.07), (1.95, 0))
    low = num(t, (0, 1), (.2, .5), (1.3, .35), (1.8, 0))
    hands = num(t, (0, 0), (.16, 1, late), (1.38, 1), (1.7, 0))
    gasp = num(t, (.25, 0), (.5, 1), (1.25, 1), (1.45, 0)) * wave(t, .44)
    jolt = num(t, (.12, 1), (.5, 0)) * wave(t, .13) if t > .12 else 0
    body = add(lean(46 * k + 2 * jolt, -7 * k, 3 * k, hips=(0, -7.5 * k + .5 * gasp, -4 * k), share=(.34, .33, .33)), {
        "belly": {"rotation": (-15 * k + 3 * jolt, 0, 0), "position": (0, -1.2 * k + .8 * gasp, -1 * k), "scale": (1 + .02 * gasp, 1, 1 + .04 * gasp)}, "chest": {"position": (0, .7 * gasp, 0)},
        "vest_l": {"rotation": (-22 * k, 0, 0)}, "vest_r": {"rotation": (-22 * k, 0, 0)},
    }, head_turn(8 * k - 26 * low + 5 * gasp, 6 * k, 5 * k), ears(-14 * low + 10 * k, -20 * k, 4 * gasp), lids(.22 * k))
    body = add(body, trunk_at(body, ((2, 24, -44), (5, 12, -45), (9, 4.5, -41), (14, 3.5, -35), (18, 5, -30)), k if k < 1 else 1), sway(t, 2 * k, .88, 2, .08))
    feet = {"leg_l": put("leg", 2 * k, 0, -13 * k, yaw=4 * k), "leg_r": put("leg", 1 * k, 0, 9 * k, pitch=0)}
    return pose(body, {
        "free": {**go("free", 1, ground=(21, 6.5, -31), laid=aim((.25, -.1, -1), (0, -1, 0)), bend=(1, .2, .6), grip=.05), "fix": hands},
        "bell": {**go("bell", 1, at=(24, 54, -14), ground=(20, 20.5, -27), laid=CARRY, bend=(1, .2, .6), swing=(1.5 * gasp, 0, 0)), "fix": hands},
        "axe": go("axe", k, at=(31, 50, -4), hand=aim((0, .25, -1), (-1, 0, 0))), "rope": go("rope", k, at=(30, 64, -8), swing=(10 * gasp, 0, 12 * jolt)),
    }, feet)


# ---------------------------------------------------------------- the four blows

def sweep(t):  # .7 s = 14 ticks of tell; the trunk passes from .7 to .9, from its left to its right
    """It bows as if to greet somebody, lays the trunk out behind its left side, waits, and wipes the ground clean in front of it."""
    low = num(t, (0, 0), (.42, 1), (1.35, 1), (2.15, 0))
    way = num(t, (0, 0), (.45, -1), (.68, -1.12), (.9, 1.1, straight), (1.12, 1.18), (1.4, 1.05), (2.15, 0))
    drag = num(t, (.68, 0), (.76, 1), (.9, .9), (1.06, -.25), (1.3, 0))
    body = add(lean(46 * low, 34 * way, -6 * way, hips=(3 * way, -8.5 * low, 3 * low), share=(.3, .35, .35)), {"belly": {"rotation": (-12 * low, 0, -7 * drag), "position": (2 * drag, -.6 * low, 0)}, "vest_l": {"rotation": (-14 * low, 0, 6 * drag)}, "vest_r": {"rotation": (-14 * low, 0, 6 * drag)}},
               head_turn(-6 * low, 12 * way, 5 * way), ears(10 * low, -6 * low, -14 * drag), lids(-.1 * low))
    a = 90 + 88 * way / 1.1  # 0 is its left, 90 straight ahead, 180 its right
    on = lambda far, high, lag: (far * math.cos(math.radians(a - lag * drag)), high, -far * math.sin(math.radians(a - lag * drag)) - 6)
    body = add(body, {k: {c: np.array(v) for c, v in d.items()} for k, d in trunk_at(body, (on(30, 17, -12), on(43, 6, -4), on(54, 4, 12), on(62, 4.5, 34)), low, 1 + .28 * low).items()}, {"tr1": {"scale": (1 + .28 * low,) * 3}})
    feet = {"leg_l": put("leg", 5 * low, 0, -5 * low), "leg_r": put("leg", 5 * low, 0, 5 * low)}
    return pose(body, {"axe": go("axe", low, at=(31, 52, 10)), "rope": go("rope", low, at=(31, 60, 9), swing=(0, 0, 24 * drag)), "bell": go("bell", low, at=(26, 40, 5), swing=(0, 0, 26 * drag)), "free": go("free", low, at=(24, 42, 3), grip=.4)}, feet)


def bell(t):  # 1.0 s = 20 ticks of tell; the bell stands on the ground at 1.0
    """The bell goes up as high as the arm reaches. Everything waits. It comes down on its mouth, and the ground rings."""
    lift = num(t, (0, 0), (.68, 1), (.86, 1.05), (.99, 0, late))
    hit = num(t, (.88, 0), (1.0, 1, late), (1.4, 1), (2.1, 0))
    dip = num(t, (0, 0), (.16, 1), (.4, 0))
    ring = num(t, (1.0, 0), (1.03, 1), (2.1, 0)) * wave(t, .17)
    body = add(lean(-7 * lift + 30 * hit + 6 * dip, -7 * lift + 14 * hit, -9 * lift + 7 * hit, hips=(-2.4 * lift + 2 * hit, 1.2 * lift - 2 - 7 * hit - 1.5 * dip, -2 * hit)), {
        "belly": {"rotation": (-10 * hit, 0, 0), "position": (0, 1.0 * lift - 1.4 * hit + .35 * ring, 0)}, "clapper": {"rotation": (34 * ring, 0, 24 * hit * wave(t, .23))},
        "vest_l": {"rotation": (-12 * hit, 0, 0)}, "vest_r": {"rotation": (-12 * hit, 0, 0)},
    }, head_turn(-9 * lift - 14 * hit + 1.2 * ring, 10 * lift, 5 * lift + 1.5 * ring), ears(12 * lift - 6 * hit, 6 * lift - 9 * hit, 6 * ring), trunk(lines(CURL, FEEL, .55 * min(1, lift))), sway(t, 4 * hit, .5, 2, .1), lids(.25 * lift - .1 * hit))
    up = np.array(track(t, (0, STANCE["bell"]["at"]), (.68, (20, 71, -7)), (.86, (20, 72.5, -6)), (1.0, (18, 28, -26), late), (1.4, (18, 28, -26)), (1.62, (21, 49, -20)), (2.1, STANCE["bell"]["at"])))
    feet = {"leg_r": put("leg", 3 * max(lift, hit), 5 * math.sin(math.pi * num(t, (.8, 0), (1.0, 1, straight))), -8 * num(t, (.8, 0), (1.0, 1), (1.6, 1), (2.1, 0)) + 4 * num(t, (0, 0), (.5, 1), (.8, 1), (1.0, 0))), "leg_l": put("leg", 3 * hit, 0, 5 * hit)}
    ground = num(t, (.94, 0), (1.0, 1, late), (1.4, 1), (1.7, 0))
    return pose(body, {
        "bell": {**go("bell", 1, at=tuple(up), bend=(1, -.3, .5 + .5 * lift), ground=(17, 20.5, -29), laid=CARRY, swing=(-16 * lift * (1 - hit) + 3 * ring, 0, 4 * ring)), "fix": ground},
        "axe": go("axe", max(lift, hit), at=(32, 52, 7)), "rope": go("rope", max(0, lift), at=(31, 62, 2), swing=(9 * ring, 0, 10 * ring)), "free": go("free", max(lift, hit), at=(23, 41, -10), grip=.1),
    }, feet)


def noose(t):  # .6 s = 12 ticks of tell; the rope flies at .6 and pulls until 1.45
    """The loop goes round twice over the head and flies. Then both left hands have the rope, and the whole weight leans back on it."""
    k = num(t, (0, 0), (.24, 1), (.5, 1), (.62, 0, late))
    out = num(t, (.48, 0), (.62, 1, late), (.84, 1), (1.1, .55), (1.6, .5), (2.25, 0))
    pull = num(t, (.78, 0), (1.12, 1), (1.45, 1.05), (1.7, .8), (2.3, 0))
    tug = num(t, (.8, 0), (.9, 1), (1.4, 1), (1.5, 0)) * wave(t, .2)
    whirl = math.radians(360 * num(t, (.06, 0), (.6, 2.1, straight)))
    gone = num(t, (.6, 0), (.64, 1), (1.5, 1), (1.9, 0))
    body = add(lean(-6 * k + 12 * out - 19 * pull + 1.2 * tug, -13 * k + 17 * out - 6 * pull, 4 * k, hips=(0, -1 - 5 * pull - 1.5 * out, -3 * out + 6 * pull)), {"belly": {"rotation": (5 * pull, 0, 0), "position": (0, -.6 * pull + .5 * tug, 0)}, "loop": {"scale": (max(0, 1 - gone),) * 3}, "rope_end": {"scale": (1, 1 + .5 * pull, 1)}},
               head_turn(2 * k + 13 * pull - 4 * out, 7 * k - 12 * out + 4 * pull, -3 * k), ears(8 * out, 3 * k - 6 * pull, 4 * tug), sway(t, 3 * k, .27, 2, .08), trunk(lines(CURL, COIL, .5 * pull)), lids(-.12 * out + .15 * pull))
    at = np.array(STANCE["rope"]["at"]) * 1.0 + np.array((-7, 9, 6)) * k + np.array((-15, -7, -15)) * out + np.array((3, -3, 1)) * pull
    spin = (76 * k * math.sin(whirl), 0, 76 * k * math.cos(whirl)) if k > .02 else (-62 * out, 0, 0)
    feet = {"leg_l": put("leg", 1, 4 * math.sin(math.pi * num(t, (.42, 0), (.62, 1, straight))), -9 * num(t, (.42, 0), (.62, 1), (1.7, 1), (2.3, 0))), "leg_r": put("leg", 2 * pull, 0, 6 * pull)}
    return pose(body, {
        "rope": dict(at=tuple(at), bend=(1, -.6 + .9 * k, .4), swing=spin, hand=aim((0, -.35 * out, -1), (-1, 0, 0))),
        "free": go("free", num(t, (.5, 0), (.86, 1), (1.5, 1), (2.1, 0)), at=(13 + 3 * pull, 47, -19 + 6 * pull), hand=aim((-.5, .1, -1), (-1, .2, .5)), grip=1),
        "axe": go("axe", max(k, pull), at=(31, 53, 5)), "bell": go("bell", max(k, pull), at=(26, 38, -2), swing=(8 * tug, 0, -14 * k)),
    }, feet)


def axe(t):  # 1.0 s = 20 ticks of tell; the blade is in the ground at 1.0
    """Up and back over the head, a long moment, one step, and straight down in front of it. Then it has to pull the blade out again."""
    lift = num(t, (0, 0), (.58, 1), (.86, 1.06), (1.0, 0, late))
    hit = num(t, (.86, 0), (1.0, 1, late), (1.52, 1), (1.62, 1.04), (2.25, 0))
    jolt = num(t, (1.0, 1), (1.45, 0)) * wave(t, .1) if t >= 1 else 0
    tug = num(t, (1.5, 0), (1.66, 1), (1.8, 0))
    turned = num(t, (.1, 0), (.5, .25), (.86, .3), (.98, 1), (1.7, 1), (2.2, 0))  # held up it shows its broad side; it turns on its way down
    body = add(lean(-13 * lift + 44 * hit + 1.4 * jolt - 6 * tug, 11 * lift - 12 * hit, -5 * lift, hips=(0, 1.0 * lift - 1 - 8 * hit + .6 * jolt, 2 * lift - 5 * hit), share=(.3, .35, .35)), {
        "belly": {"rotation": (-14 * hit + 2 * jolt, 0, 0), "position": (0, .9 * lift - 1.2 * hit + .7 * jolt, 0)}, "vest_l": {"rotation": (-16 * hit, 0, 0)}, "vest_r": {"rotation": (-16 * hit, 0, 0)}, "axe": {"rotation": (0, 0, -90 * turned)},
    }, head_turn(-3 * lift - 16 * hit + 2 * jolt, -7 * lift, 0), ears(6 * lift + 5 * hit, 5 * lift - 12 * hit, 5 * jolt), trunk(lines(CURL, COIL, .7 * max(min(1, lift), hit))), lids(-.15 * lift))
    fist = lambda a: aim((0, math.sin(math.radians(a)), -math.cos(math.radians(a))), (-1, 0, 0))
    lie = num(t, (0, 0), (.58, 34), (.86, 48), (1.0, -92, late), (1.55, -92), (2.25, 0))
    at = track(t, (0, STANCE["axe"]["at"]), (.58, (20, 79, 2)), (.86, (19, 80, 6)), (1.0, (12, 52, -21), late), (1.55, (12, 52, -21)), (2.25, STANCE["axe"]["at"]))
    ground = num(t, (.95, 0), (1.0, 1, late), (1.52, 1), (1.75, 0))
    feet = {"leg_r": put("leg", -1 * hit, 7 * math.sin(math.pi * num(t, (.72, 0), (1.0, 1, straight))), 5 * num(t, (.1, 0), (.5, 1), (.72, 1), (1.0, 0)) - 13 * num(t, (.72, 0), (1.0, 1), (1.7, 1), (2.25, 0))), "leg_l": put("leg", 2 * hit, 0, 6 * hit)}
    return pose(body, {
        "axe": {**go("axe", 1, at=tuple(at), hand=fist(lie), bend=(1, -.2, .5), ground=(8, 17, -34), laid=fist(-96)), "fix": ground},
        "bell": go("bell", max(lift, hit), at=(26, 40, 2), swing=(10 * jolt, 0, 0)), "rope": go("rope", max(lift, hit), at=(31, 60, 4), swing=(12 * jolt, 0, 8 * jolt)), "free": go("free", max(lift, hit), at=(24, 43, -8), grip=.15),
    }, feet)


def drop(t):  # 1.2 s = 24 ticks of tell; the foot comes down at 1.2
    """One foot goes up, higher than a man. It stands on the other and trembles. Then the foot comes down with everything that hangs on it."""
    up = num(t, (0, 0), (.14, -.12), (.66, 1), (1.02, 1.04), (1.2, 0, late))
    down = num(t, (1.02, 0), (1.2, 1, late), (1.34, .86), (2.0, .9), (2.75, 0))
    shake = num(t, (.55, 0), (1.0, 1), (1.05, 0)) * wave(t, .08)
    jolt = num(t, (1.2, 1), (1.75, 0)) * wave(t, .15) if t >= 1.2 else 0
    body = add(lean(-7 * up + 17 * down + 1.5 * jolt, 5 * up, 9 * up + .8 * shake, hips=(3.6 * up + .3 * shake, -1 + .8 * up - 10.5 * down + .7 * jolt, 1.5 * up - 1.5 * down), share=(.4, .3, .3)), {
        "belly": {"position": (0, 1.4 * up - 2.2 * down + 1.4 * jolt, 0), "rotation": (-4 * up + 5 * jolt, 0, 0), "scale": (1 + .03 * down, 1 - .04 * down, 1)},
        "vest_l": {"rotation": (-12 * jolt, 0, 8 * up + 8 * abs(jolt))}, "vest_r": {"rotation": (-12 * jolt, 0, -8 * up - 8 * abs(jolt))}, "tail_l": {"rotation": (16 * jolt, 0, 0)}, "tail_r": {"rotation": (16 * jolt, 0, 0)},
        **{f"beads_{n}": {"position": (0, 2.2 * abs(jolt), 0)} for n in SIDE},
    }, head_turn(-3 * up - 6 * down + 2 * jolt, -4 * up, -8 * up), ears(8 * up - 10 * down, 9 * up - 14 * down, 8 * jolt), trunk(lines(CURL, FEEL, max(0, min(1, up)))), lids(-.1 * up + .2 * down))
    feet = {"leg_r": dict(at=(9 + 4 * up + 4 * down, 3 + 23 * max(0, up), 1 - 10 * up - 3 * down), hand=(16 * max(0, up), 13 + 12 * up, 0), bend=(.22 + .5 * up, 0, -1)), "leg_l": put("leg", 3 * down, 0, 1 * down)}
    body["toes_r"] = {"rotation": (-16 * max(0, up), 0, 0)}
    return pose(body, {
        "axe": go("axe", 1, at=tuple(np.array((30, 57, -6)) + np.array((5, 5, 4)) * up + np.array((2, -9, 2)) * down)), "rope": go("rope", 1, at=tuple(np.array((31, 67, -5)) + np.array((4, 2, 4)) * up + np.array((2, -10, 0)) * down), swing=(12 * jolt, 0, 12 * jolt + 8 * up)),
        "bell": go("bell", 1, at=tuple(np.array((23, 38, -11)) + np.array((7, 11, 5)) * up + np.array((3, 4.5, 0)) * down), swing=(12 * jolt, 0, 10 * jolt - 8 * up)), "free": go("free", 1, at=tuple(np.array((20, 35, -13)) + np.array((9, 16, 5)) * up + np.array((3, -1, 0)) * down), grip=.05 + .3 * down),
    }, feet)


# ---------------------------------------------------------------- the Narrow Gate: it tears the air open with its bare hands

PRY = aim((-.25, 0, -1), (1, 0, 0))   # back to back, thumbs down, as one forces a door
UP_IN, LOW_IN = dict(at=(6, 51, -19), hand=PRY, bend=(1, .1, .4)), dict(at=(6.5, 34, -21), hand=PRY, bend=(1, -.3, .4))
UP_OUT, LOW_OUT = dict(at=(19, 55, -17), hand=aim((-.5, 0, -1), (1, 0, -.3)), bend=(1, .3, .7)), dict(at=(18, 30, -18), hand=aim((-.5, 0, -1), (1, 0, -.3)), bend=(1, -.4, .7))
ASIDE = ((0, 62.5, -14.5), (0, 60, -23), (1, 63, -30), (4, 69, -33), (8, 75, -31), (9, 80, -27), (7, 83, -23), (4, 82, -21))    # held high, out of the way of its hands


def empty(k):
    """What it carried is gone while it needs its hands. k: 1 there, 0 gone."""
    return {n: {"scale": (k, k, k)} for n in ("axe", "noose", "bell")}


def prying(meet, out, t=0.0, shiver=0.0, beat=.11):
    """Four hands that meet in front of the belly (meet 0..1) and pull something apart (out 0..1)."""
    q = shiver * wave(t, beat)
    hands = {}
    for n, inn, away in (("rope", UP_IN, UP_OUT), ("axe", UP_IN, UP_OUT), ("free", LOW_IN, LOW_OUT), ("bell", LOW_IN, LOW_OUT)):
        w = go(n, 1, **{k: np.array(v, float) * (1 - out) + np.array(away[k], float) * out for k, v in inn.items()}, grip=.25 + .3 * min(1, out))
        rest = go(n, 0, at=(0, 0, 0), grip=1)
        hands[n] = {k: np.array(rest[k], float) * (1 - meet) + np.array(v, float) * meet for k, v in w.items()}
        hands[n]["at"] = hands[n]["at"] + np.array((.5 * q, .4 * q * (1 if n in ("rope", "free") else -1), 0))
    return hands


def hole(wide, high, y=36.0, z=-29.0):
    return {"rift": {"scale": (max(0, wide), max(0, high), 1), "position": (0, y - 38, z)}}


def straining(k, t=0.0):
    """It holds the tear open: leaning back, the head over it, the crown blazing."""
    slow, quick = wave(t, 4), wave(t, 1)
    return add(lean(-8 * k + .8 * slow, 1.5 * wave(t, 4, .3) * k, 0, hips=(0, -3.2 * k + .4 * wave(t, 2), 3 * k)), {
        "belly": {"position": (0, .8 * k + .5 * wave(t, 2, .15) * k, 0), "scale": (1, 1, 1 + .02 * k * wave(t, 2, .2))}, "crown": {"scale": (1 + .05 * k, 1 + .16 * k + .05 * k * quick, 1)},
        "vest_l": {"rotation": (-6 * k, 0, 7 * k + 2 * k * quick)}, "vest_r": {"rotation": (-6 * k, 0, -7 * k - 2 * k * wave(t, 1, .2))}, "tail_l": {"rotation": (12 * k + 4 * k * quick, 0, 0)}, "tail_r": {"rotation": (12 * k + 4 * k * wave(t, 1, .3), 0, 0)},
    }, head_turn(17 * k + 1.2 * wave(t, 2, .3) * k, 0, 1.5 * slow * k), ears(10 * k, 8 * k, 4 * k * wave(t, 2)), trunk(lines(CURL, ASIDE, min(1, max(0, k)))), sway(t, 3 * k, 4), sway(t, 2 * k, 2, 0, .1), lids(-.15 * k))


WIDE = {"leg_l": (4, 0, -3), "leg_r": (4, 0, 3)}


def gate(t):  # 1.5 s = 30 ticks: at .65 the air tears
    """Its hands let everything go. They meet in front of it, the fingers find an edge where there is none, and pull."""
    gone = num(t, (0, 1), (.05, 1.08), (.17, 0))
    meet = num(t, (.04, 0), (.34, 1))
    out = num(t, (.58, 0), (.66, .12, late), (.92, 1.1, fast), (1.2, 1))
    seek = num(t, (.3, 0), (.42, 1), (.6, 1), (.66, 0))
    k = num(t, (.6, 0), (.95, 1.1), (1.3, 1))
    bow = num(t, (.02, 0), (.32, 1), (.58, 1.1), (.8, 0))
    body = add(straining(k, 0), lean(15 * bow, 0, 0, hips=(0, -2.2 * bow, 1.5 * bow)), {"belly": {"rotation": (-6 * bow, 0, 0)}}, head_turn(4 * bow + .8 * seek * wave(t, .08), 0, 0), trunk(lines(CURL, ASIDE, .55 * bow)), empty(gone),
               hole(.05 * num(t, (.32, 0), (.4, 1)) + out * 1.0, num(t, (.32, 0), (.6, .5), (.72, .74), (.95, .82), (1.2, .78))))
    return pose(body, prying(meet, out, t, .8 * seek + .5 * num(t, (.7, 0), (.9, 1))), {n: put("leg", *(np.array(d) * num(t, (.1, 0), (.5, 1)))) for n, d in WIDE.items()})


def held(t):
    """4 s, again and again: the edges pull back, and it does not let them."""
    give = .04 * wave(t, 2) + .025 * wave(t, .8, .3)
    body = add(straining(1, t), empty(0), hole(1 + give, .78 + .02 * wave(t, 4, .2)))
    return pose(body, prying(1, 1 + 1.2 * give, t, .45, .4), {n: put("leg", *d) for n, d in WIDE.items()})


def kneel(t):  # 4 s = 80 ticks: the seals are broken
    """The tear snaps shut between its hands. It loses its footing, one knee and two hands come down, and there it stays, breathing, with its head within reach."""
    snap = num(t, (0, 0), (.1, 1, fast), (.34, 0))
    k = num(t, (.06, 0), (.42, 1.06, late), (.6, 1), (3.25, 1), (3.95, 0))
    down = num(t, (.2, 0), (.44, 1, late), (3.2, 1), (3.55, 0))
    gasp = num(t, (.6, 0), (1, 1), (3.1, 1), (3.35, 0)) * wave(t, .92)
    jolt = num(t, (.42, 1), (.95, 0)) * wave(t, .14) if t > .42 else 0
    fore = num(t, (0, 1), (.2, 0))
    tools = num(t, (0, 0), (3.5, 0), (3.72, 1.1), (3.85, 1))
    body = add(scaled({n: d for n, d in straining(1, 0).items() if n not in TRUNKS}, fore), lean(-15 * snap + 42 * k + 1.5 * gasp + 2 * jolt, -7 * k, 4 * k, hips=(-1.5 * k, -11.5 * k + .5 * gasp + .6 * jolt, 4 * snap - 2 * k), share=(.36, .32, .32)), {
        "belly": {"rotation": (-15 * k + 3 * jolt, 0, 0), "position": (0, -1.2 * k + .9 * gasp - 1.2 * jolt, -k), "scale": (1 + .02 * gasp, 1, 1 + .035 * gasp)}, "chest": {"position": (0, .7 * gasp, 0)},
        "vest_l": {"rotation": (-20 * k, 0, 4 * jolt)}, "vest_r": {"rotation": (-20 * k, 0, -4 * jolt)}, "crown": {"scale": (1, 1 - .22 * k, 1)}, "toes_r": {"rotation": (-44 * down, 0, 0)},
    }, empty(tools), hole(1.0 - num(t, (0, 0), (.09, 1, late)), .78 * (1 - num(t, (.05, 0), (.13, 1)))), head_turn(-16 * snap + 6 * k + 4 * gasp + 3 * jolt, 9 * k, -7 * k), ears(-8 * k, -26 * k, 4 * gasp + 5 * jolt), lids(num(t, (.05, 0), (.2, .7), (.5, .85), (.9, .3), (3.2, .25), (3.7, 0))))
    body = add(body, trunk_at(body, ((-2, 26, -40), (-4, 13, -42), (-6, 4.5, -40), (-11, 3.5, -35), (-16, 4, -31)), min(1, k)), sway(t, 2 * k, .92, 2, .08))
    feet = {"leg_l": put("leg", 4 * k, 3 * math.sin(math.pi * num(t, (.1, 0), (.4, 1, straight))), -9 * k), "leg_r": dict(at=(9 + 2 * k, 3 + 2.6 * down, 1 + 15 * k), hand=(58 * down, 13, 0))}
    paws = {"free": dict(ground=(20, 6.5, -28), laid=aim((.3, -.1, -1), (0, -1, 0)), bend=(1, .2, .6), grip=.05), "bell": dict(ground=(19, 6.5, -27), laid=aim((.3, -.1, -1), (0, -1, 0)), bend=(1, .2, .6), grip=.1)}
    full = num(t, (3.3, 0), (3.6, 1))
    hands = {n: {**go(n, 1, **{**d, "grip": d["grip"] * (1 - full) + full * (1 if n == "bell" else .2)}), "fix": down} for n, d in paws.items()}
    fling = prying(1, 1 + .4 * snap)
    for n, d in (("rope", dict(at=(27, 46, -8), hand=aim((.2, -.9, -.3), (-1, 0, 0)))), ("axe", dict(at=(27, 45, -10), hand=aim((.2, -.9, -.3), (-1, 0, 0))))):
        limp = go(n, num(t, (0, 1), (3.3, 1), (3.9, 0)), **d, grip=.35)
        limp["grip"] = .35 + .65 * full
        hands[n] = {c: np.array(limp[c], float) * (1 - fore) + np.array(fling[n].get(c, limp[c]), float) * fore for c in limp}
    return pose(body, hands, feet)


def flinch(t):  # .8 s
    """It does not stagger far: one step back, and the belly keeps the blow for a while."""
    k = num(t, (0, 0), (.07, 1, fast), (.3, .7), (.78, 0))
    ring = num(t, (0, 0), (.07, 1), (.8, 0)) * wave(t, .22, .1)
    body = add(lean(-13 * k, 7 * k, -4 * k, hips=(-1 * k, -2.6 * k, 4 * k)), {"belly": {"position": (1.2 * ring, .8 * ring, 1.5 * k), "rotation": (6 * ring, 0, 4 * ring), "scale": (1 + .03 * k, 1, 1 - .05 * k)}, "vest_l": {"rotation": (4 * ring, 0, 6 * abs(ring))}, "vest_r": {"rotation": (4 * ring, 0, -6 * abs(ring))}},
               head_turn(-12 * k + 3 * ring, -12 * k, 7 * k), ears(-14 * k, 6 * ring, 10 * ring), sway(t, 7 * k, .4, 2, .1), {"tr1": {"rotation": (-8 * k, 0, 0)}}, lids(.8 * num(t, (0, 0), (.06, 1), (.3, .8), (.5, 0))))
    return pose(body, {"axe": go("axe", k, at=(31, 60, 2)), "rope": go("rope", k, at=(32, 68, 2), swing=(24 * ring, 0, 22 * ring)), "bell": go("bell", k, at=(26, 41, -6), swing=(26 * ring, 0, 24 * ring)), "free": go("free", k, at=(23, 41, -12), grip=.7)},
                {"leg_r": put("leg", 1.5 * k, 3.5 * math.sin(math.pi * num(t, (0, 0), (.22, 1, straight))), 7 * num(t, (0, 0), (.22, 1), (.45, 1), (.76, 0)))})


# ---------------------------------------------------------------- it comes, and it goes

def rise(t):  # 3.2 s = 64 ticks
    """A white line stands in the air. Fingers come through it, four hands pull it wide, and what stood behind it steps out and closes the world again."""
    line = num(t, (0, 0), (.38, 1, fast))
    out = num(t, (.7, 0), (.8, .1), (1.25, 1.12, fast), (1.5, 1), (2.1, 1), (2.75, .04, late), (2.9, 0))
    depth = num(t, (.4, .03), (1.35, .03), (1.95, 1.04, fast), (2.15, 1))
    near = num(t, (0, .7), (1.35, .74), (1.96, 1.02), (2.15, 1))
    seen = num(t, (.42, 0), (.55, .1), (.72, .1), (1.25, 1.05, fast), (1.5, 1)) * near
    step_ = num(t, (1.4, 0), (1.95, 1))
    land = num(t, (1.92, 0), (1.99, 1), (2.7, 0))
    free = num(t, (1.55, 1), (2.15, 0))
    things = num(t, (2.05, 0), (2.4, 1.12), (2.6, 1))
    k = num(t, (.7, .4), (1.25, 1), (1.6, 1), (2.2, 0))
    body = add(straining(k, 0), lean(4 * land, 0, 0, hips=(0, -3.5 * land, 0)), {"belly": {"position": (0, -1.6 * num(t, (1.97, 0), (2.05, 1), (2.5, 0)), 0)}, "body": {"scale": (max(.001, seen), near, depth), "position": (0, 0, 7 * (1 - step_))}},
               head_turn(num(t, (0, 14), (1.9, 14), (2.7, 0)) - 14 * k * .5, 0, 0), lids(num(t, (0, 1), (2.0, 1), (2.25, -.2), (2.8, 0))), empty(things), hole(.05 * line + 1.45 * out, line * (1 - .9 * num(t, (2.6, 0), (2.9, 1))) * 1.3, 44, 9))
    feet = {"leg_l": put("leg", 2 * k, 7 * math.sin(math.pi * num(t, (1.45, 0), (1.95, 1, straight))), 6 * (1 - step_)), "leg_r": put("leg", 2 * k, 5 * math.sin(math.pi * num(t, (2.05, 0), (2.45, 1, straight))), 5 * (1 - num(t, (2.05, 0), (2.45, 1))))}
    return pose(body, prying(free, min(1.15, num(t, (.7, 0), (1.25, 1.1, fast), (1.5, 1))), t, .7 * num(t, (.4, 0), (.6, 1), (1.4, 0))), feet)


def sink(t):  # 2.6 s = 52 ticks
    """It opens the same door behind itself, steps back without turning round, and is only a line again."""
    out = num(t, (.25, 0), (.75, 1.1, fast), (.95, 1), (1.6, 1), (2.15, .05, late), (2.4, 0))
    line = num(t, (.1, 0), (.35, 1), (2.15, 1), (2.42, 0))
    away = num(t, (.7, 0), (1.25, 1))
    depth = num(t, (0, 1), (.85, 1), (1.45, .03, late))
    near = num(t, (0, 1), (.7, 1), (1.4, .72))
    seen = num(t, (0, 1), (1.6, 1), (2.15, .05, late), (2.3, 0)) * near
    k = num(t, (.1, 0), (.7, 1))
    gone = num(t, (0, 1), (.08, 1.06), (.3, 0))
    body = add(straining(k, 0), {"body": {"scale": (max(.001, seen), near, depth), "position": (0, 0, 7 * away)}}, head_turn(-10 * k, 0, 0), lids(num(t, (1.0, 0), (1.5, 1))), empty(gone), hole(.05 * line + 1.45 * out, line * 1.3, 44, 9))
    feet = {"leg_l": put("leg", 2 * k, 4 * math.sin(math.pi * num(t, (.6, 0), (.95, 1, straight))), 5 * num(t, (.6, 0), (.95, 1))), "leg_r": put("leg", 2 * k, 4 * math.sin(math.pi * num(t, (.9, 0), (1.3, 1, straight))), 6 * num(t, (.9, 0), (1.3, 1)))}
    return pose(body, prying(num(t, (.05, 0), (.4, 1)), num(t, (.25, 0), (.75, 1.1, fast), (1.6, 1), (2.15, .2)), t, .4), feet)


def die(t):
    """Only a moment of stillness: then the last scene (jjk:ganesha_ruin) stands in its place."""
    return pose({"root": {"scale": (num(t, (0, 1), (.12, 1), (.14, 0), (1, 0)),) * 3}})


KNEE_AT, ON_KNEE = (14, 16.5, -13), aim((-.35, -.35, -1), (-.2, -1, .3))  # where its hands rest at last


def ruin(t):  # 5.2 s: the noose falls at 1.0, the bell at 1.35, it sits at 2.3, the axe at 3.05; from 3.3 on it comes apart, and at 5.1 nothing is left
    """The end: it is tired. One thing after the other slips from its hands, it leans on the axe and lets itself down like an old man, and the light in the crown goes out."""
    sway_ = num(t, (0, 0), (.3, 1), (.9, .4), (1.4, 0))
    bow = num(t, (.2, 0), (1.0, .35), (2.3, 1), (3.2, 1.25))
    sit = num(t, (.55, 0), (1.15, .3), (1.55, .42), (2.3, 1, late))
    jolt = num(t, (2.3, 1), (2.9, 0)) * wave(t, .2) if t > 2.3 else 0
    rest = num(t, (2.4, 0), (3.3, 1))
    breath = num(t, (2.5, 0), (2.8, 1), (3.3, 0)) * wave(t, .8)
    slide = num(t, (1.1, 0), (2.25, 1))
    body = add({"root": {"scale": (1 - num(t, (5.04, 0), (5.12, 1)),) * 3}}, lean(-5 * num(t, (0, 0), (.16, 1), (.5, 0)) + 20 * bow - 4 * jolt, -5 * sway_ + 4 * rest, 5 * sway_ * wave(t, 1.3) - 5 * rest, hips=(0, -23.6 * sit + .5 * abs(jolt), 7 * sit)), {
        "belly": {"position": (0, -1.5 * jolt + .6 * breath, 0), "rotation": (-7 * bow + 4 * jolt, 0, 0), "scale": (1 + .04 * rest, 1 - .05 * rest, 1 + .02 * breath)}, "crown": {"scale": (1, 1 - .3 * num(t, (2.3, 0), (3.2, 1)), 1)},
        "vest_l": {"rotation": (-10 * bow, 0, 5 * rest)}, "vest_r": {"rotation": (-10 * bow, 0, -5 * rest)}, "tail_l": {"rotation": (62 * sit, 0, 0)}, "tail_r": {"rotation": (62 * sit, 0, 0)}, "sash1a": {"rotation": (-76 * sit, 0, 0)}, "sash1b": {"rotation": (-10 * sit, 0, 0)}, "sash2a": {"rotation": (-72 * sit, 0, 0)}, "sash2b": {"rotation": (-14 * sit, 0, 0)}, "sash3a": {"rotation": (55 * sit, 0, 0)}, "sash3b": {"rotation": (24 * sit, 0, 0)},
    }, head_turn(-9 * bow + 15 * rest + 1.5 * breath, -6 * rest, 8 * rest), ears(-8 * rest, -34 * rest - 8 * bow, 0), lids(num(t, (0, 0), (.9, .35), (2.2, .5), (3.1, 1))))
    body = add(body, trunk_at(body, ((-1, 30, -30), (-2, 21, -30), (-4, 13.5, -28), (-9, 9, -26), (-15, 7, -26)), num(t, (.6, 0), (2.3, 1))), sway(t, 2.5 * (1 - rest), 2.6))
    feet = {}
    for n, lag, dx in (("leg_l", 0, 3), ("leg_r", .22, 4)):
        u = num(t, (1.1 + lag, 0), (2.0 + lag, 1))
        feet[n] = dict(at=(9 + dx * u, 3 + 1.2 * math.sin(math.pi * u), 1 - 24 * u), hand=(-8 * num(t, (2.2, 0), (2.5, 1)), 13 + 12 * u, 0), bend=(.22 + .25 * u, .3 * u, -1))
    open_ = lambda a: num(t, (a, 1), (a + .14, .1), (a + .9, .3))
    cane = num(t, (.9, 0), (1.5, 1), (2.75, 1), (3.0, .4))
    tip = num(t, (2.72, 0), (3.05, 1, late), (3.14, .96), (3.22, 1))
    return pose(body, {
        "rope": {**go("rope", num(t, (.5, 0), (1.5, 1)), at=(25, 46, -8), hand=aim((.1, -.95, -.25), (-1, 0, 0))), "grip": open_(.72), "lost": num(t, (.75, 0), (1.0, 1, late)), "lay": (34, 3, -14), "lies": (84, 0, 14)},
        "bell": {**go("bell", num(t, (.9, 0), (1.2, 1)), at=(22, 36, -12), hand=aim((.1, -.9, -.4), (-1, 0, 0)), ground=KNEE_AT, laid=ON_KNEE), "fix": num(t, (1.5, 0), (2.4, 1)), "grip": open_(1.06), "lost": num(t, (1.1, 0), (1.35, 1, late)), "lay": (28, num(t, (1.35, 17), (1.75, 6)), -30), "lies": (8, 0, 78 * num(t, (1.35, 0), (1.75, 1)))},
        "axe": {**go("axe", 1, at=(28, 57 - 6 * bow, -9), ground=(27, 22, -10), laid=FIST, bend=(1, -.2, .5)), "fix": cane, "grip": num(t, (2.7, 1), (2.85, .15)), "lost": tip, "lay": (38, (21 * math.cos(math.radians(88 * tip)) + 2.5 - 22 * (1 - tip)) / max(.01, tip), -17), "lies": (0, -90, 88)} if t > 2.7 else {**go("axe", 1, at=(28, 57 - 6 * bow, -9), ground=(27, 22, -10), laid=FIST, bend=(1, -.2, .5)), "fix": cane},
        "free": {**go("free", 1, at=(21, 38, -14), ground=KNEE_AT, laid=ON_KNEE, bend=(1, .1, .5), grip=.2), "fix": num(t, (1.3, 0), (2.3, 1))},
    }, feet)


# ---------------------------------------------------------------- what runs beside the clips

def drift():
    """What never stops, whatever else it does: cloth, vest and beads hang in a wind of their own, and a small wave runs down the trunk."""
    bones = {}
    for i, (name, size) in enumerate((("sash1a", 4), ("sash1b", 7), ("sash2a", 4), ("sash2b", 7), ("sash3a", 4), ("sash3b", 7), ("tail_l", 2.5), ("tail_r", 2.5), ("vest_l", 1.6), ("vest_r", 1.6))):
        lag = 50 if name.endswith("b") else 0
        bones[name] = {"rotation": [f"math.sin(variable.t * {58 + i * 7 % 11}.0 + {(i * 67 - lag) % 360}.0) * {size}.0".replace(".5.0", ".5").replace(".6.0", ".6") + (f" + math.sin(variable.walk * 720.0 + {(200 - lag) % 360}.0) * {size + 3} * variable.gait" if name.startswith("sash") else ""), 0, 0]}
    for i in range(2, len(TRUNKS)):
        bones[TRUNKS[i]] = {"rotation": [f"math.sin(variable.t * 71.0 - {i * 26}.0) * {.5 + .13 * i:.2f}", 0, f"math.sin(variable.t * 47.0 - {i * 31}.0) * {.6 + .16 * i:.2f}"]}
    return {"loop": True, "bones": bones}


def look():
    """First the eyes go to you, then the head, and last, and only a little, the whole body."""
    bones = {"chest": {"rotation": [0, "variable.turned", 0]}, "neck": {"rotation": ["variable.head_x * 0.3", "variable.head_y * 0.3", 0]}, "head": {"rotation": ["variable.head_x * 0.6", "variable.head_y * 0.5", 0]},
             "tr1": {"rotation": ["variable.head_x * -0.4", 0, "variable.head_y * -0.12"]}, "tr2": {"rotation": [0, 0, "variable.head_y * -0.12"]}, "belly": {"rotation": [0, "variable.turned * 0.4", 0]}}
    for n in "lr":
        bones[f"iris_{n}"] = {"position": ["math.clamp((variable.head_y - variable.eye_y) * 0.045, -1.3, 1.3)", "math.clamp((variable.head_x - variable.eye_x) * 0.02, -0.6, 0.4)", 0]}
    return {"loop": True, "bones": bones}


def hurt():
    hit = "variable.hit"
    return {"loop": True, "bones": {
        "belly": {"position": [f"math.sin({hit} * 720.0) * 0.6", 0, f"{hit} * 0.9"], "rotation": [f"math.sin({hit} * 540.0) * 3.0", 0, 0]}, "chest": {"rotation": [f"{hit} * -2.5", 0, f"math.sin({hit} * 540.0) * 1.2"]},
        "head": {"rotation": [f"{hit} * -5.0", 0, f"math.sin({hit} * 720.0) * 2.5"]}, "ear_l1": {"rotation": [0, f"{hit} * 14.0", 0]}, "ear_r1": {"rotation": [0, f"{hit} * -14.0", 0]}, "tr1": {"rotation": [f"{hit} * -7.0", 0, 0]},
        "lid_l": {"scale": [1, f"1.0 + {hit} * 1.6", 1]}, "lid_r": {"scale": [1, f"1.0 + {hit} * 1.6", 1]},
    }}


def lighter(clip):
    """A file that a phone reads faster: one digit after the point, and fewer keys where nobody would miss them (links, fingers, beads and what else is small).
    The legs and the body keep all of their keys, so that the feet stay where they are."""
    coarse = {"rotation": 2.0, "position": .16, "scale": .022}
    short = lambda v, channel: [creature_kit.tidy(round(float(x), 2 if channel == "scale" else 1)) for x in v]
    for name, channels in clip["bones"].items():
        whole = name in SPINE or name.startswith(("leg", "foot", "belly", "rift")) or name in TOOLS.values()
        for channel, keys in channels.items():
            if channel not in coarse or isinstance(keys, list):
                continue
            if not whole:
                slack = coarse[channel] * (.6 if name[:-1] in SIDE else 1)  # an arm is long: less for its joints
                names = list(keys)
                keys = {names[i]: keys[names[i]] for i in creature_kit.reduce([float(t) for t in names], [np.array(v, float) for v in keys.values()], slack)}
            channels[channel] = {t: short(v, channel) for t, v in keys.items()}
    return clip


def animations(rig):
    clips = {
        "idle": rig.bake(closed(idle), 6, 20, True), "wait": rig.bake(closed(wait), 5, 20, HOLD), "walk": rig.bake(closed(walk), 1, 32, True),
        "brace": rig.bake(closed(brace), 1.5, 30, HOLD), "charge": rig.bake(closed(charge), .44, 50, True), "stuck": rig.bake(closed(stuck), 2, 24, HOLD),
        "sweep": rig.bake(closed(sweep), 2.2, 30, HOLD), "bell": rig.bake(closed(bell), 2.2, 30, HOLD), "noose": rig.bake(closed(noose), 2.4, 30, HOLD), "axe": rig.bake(closed(axe), 2.4, 30, HOLD), "drop": rig.bake(closed(drop), 2.8, 30, HOLD),
        "gate": rig.bake(torn_open(gate), 1.5, 30, HOLD), "open": rig.bake(torn_open(held), 4, 20, True), "kneel": rig.bake(torn_open(kneel), 4, 24, HOLD), "flinch": rig.bake(closed(flinch), .8, 30, HOLD),
        "rise": rig.bake(torn_open(rise), 3.2, 24, HOLD), "sink": rig.bake(torn_open(sink), 2.6, 24, HOLD), "die": rig.bake(closed(die), 1, 50, HOLD), "ruin": rig.bake(closed(ruin), 5.2, 30, HOLD),
        "drift": drift(), "look": look(), "hurt": hurt(),
    }
    for name, clip in clips.items():
        if name not in ("drift", "look", "hurt"):
            lighter(clip)
    clips["walk"]["anim_time_update"] = "variable.walk"
    clips["idle"]["anim_time_update"] = "variable.t"
    return clips


# ---------------------------------------------------------------- the giant hand

def turned():
    """Turned over: the stump points at the sky, the palm lies on the ground with the fingers spread."""
    body = {"arm": {"rotation": (180, 0, 0), "position": (0, -.5, 0)}, "palm": {"rotation": (-84, 0, 0), "position": (0, -2, 0)}, "rag": {"rotation": (180, 0, 0)}, "string": {"rotation": (180, 0, 0)}, "t1": {"rotation": (-12, 0, -14)}, "t2": {"rotation": (-20, 0, -20)}}
    for i in range(4):
        body[f"f{i}"] = {"rotation": (-10 - i * 3, 0, (1.5 - i) * 7)}
        body[f"g{i}"] = {"rotation": (-14, 0, 0)}
    return body


def hand_clips(rig):
    def up(t):  # 1.2 s: it breaks through, stops, and pushes on; the beads arrive last
        y = num(t, (0, -62), (.35, -36, fast), (.5, -35), (1.05, 1.5), (1.2, 0))
        shake = num(t, (0, 1), (1, .5), (1.2, 0)) * wave(t, .09)
        curl = num(t, (0, 1), (.9, 1), (1.2, 0))
        return {"root": {"position": (.4 * shake, y, 0), "rotation": (0, 0, 1.5 * shake)}, "beads": {"position": (0, num(t, (0, 0), (.3, -2.2), (.5, 0), (.95, -2.6), (1.2, 0)), 0)}, **{f"f{i}": {"rotation": (30 * curl, 0, 0)} for i in range(4)}, **{f"g{i}": {"rotation": (45 * curl, 0, 0)} for i in range(4)}}, {}

    def fall(t):  # the palm is on the ground at .4 s = 8 ticks
        size = num(t, (0, .2), (.12, 1))
        y = num(t, (0, 118), (.14, 112), (.4, 0, late))
        squash = num(t, (.38, 0), (.44, 1), (.7, 0))
        return {"root": {"position": (0, y, 0), "scale": (size * (1 + .1 * squash), size * (1 - .12 * squash), size * (1 + .1 * squash))}, "arm": {"rotation": (0, 0, 3 * squash)}, "beads": {"position": (0, 4 * squash, 0)}}, {}

    def down(t):  # 1.2 s
        return {"root": {"position": (.3 * wave(t, .09), num(t, (0, 0), (.25, -3), (1.2, -66, late)), 0)}}, {}

    clips = {"rise": rig.bake(up, 1.2, 30, HOLD), "fall": rig.bake(fall, .8, 40, HOLD), "sink": rig.bake(down, 1.2, 24, HOLD), "turned": rig.bake(lambda t: (turned(), {}), 1, 2, True)}
    grasp = {"palm": {"rotation": ["math.sin(variable.t * 41.0) * 5.0", "math.sin(variable.t * 29.0) * 7.0", "math.sin(variable.t * 23.0) * 4.0"]}, "rag": {"rotation": ["math.sin(variable.t * 63.0) * 6.0", 0, 0]},
             "beads": {"rotation": ["math.sin(variable.t * 41.0 - 40.0) * 3.0", 0, "math.sin(variable.t * 23.0 - 40.0) * 3.0"]}, "string": {"rotation": ["math.sin(variable.t * 77.0) * 5.0", 0, "math.sin(variable.t * 53.0) * 7.0"]}}
    for i in range(4):  # one finger after the other closes on nothing
        grasp[f"f{i}"] = {"rotation": [f"math.sin(variable.t * 67.0 - {i * 40}.0) * 13.0 + 6.0", 0, 0]}
        grasp[f"g{i}"] = {"rotation": [f"math.sin(variable.t * 67.0 - {i * 40 + 30}.0) * 20.0 + 10.0", 0, 0]}
    clips["grasp"] = {"loop": True, "bones": grasp}
    return clips


# ---------------------------------------------------------------- the seal

def seal_clips(rig):
    def up(t):  # 1.0 s: the plate comes out edge on, and turns its face to the light
        y = num(t, (0, -30), (.7, 1.5), (1, 0))
        shut = num(t, (0, 1), (.7, 1), (1, 0))
        return {"root": {"position": (.25 * wave(t, .09) * shut, y, 0)}, "plate": {"rotation": (0, num(t, (0, 90), (.45, 90), (1, 0)), 0)}, **{f"g{i}": {"rotation": (24 * shut, 0, 0)} for i in range(5)}}, {}

    def down(t):  # .9 s
        return {"root": {"position": (.25 * wave(t, .09), num(t, (0, 0), (.9, -32, late)), 0)}, "plate": {"rotation": (0, num(t, (0, 0), (.4, 90)), 0)}}, {}

    def burst(t):  # the plate breaks in four, the hand opens and lets the ground have it
        k = num(t, (0, 0), (.1, .5, fast), (.6, 1))
        fall = num(t, (.08, 0), (.62, 1, late))
        out = {"root": {"position": (0, -26 * num(t, (.4, 0), (.98, 1, late)), 0)}, "plate": {"scale": (num(t, (0, 1), (.05, 1.12), (.12, 1)),) * 3}}
        for name, x, y in (("p0", 1, 1), ("p1", -1, 1), ("p2", 1, -1), ("p3", -1, -1)):
            size = num(t, (.4, 1), (.8, 0))
            out[name] = {"position": (x * (9 * k + 4 * fall), y * 5 * k + (6 * k if y > 0 else 0) - 24 * fall, -6 * k * x * y), "rotation": (70 * k * y, 90 * k * x, -80 * k * x), "scale": (size, size, size)}
        return {**out, **{f"f{i}": {"rotation": (-40 * num(t, (0, 0), (.12, 1, fast)), 0, 0)} for i in range(5)}}, {}

    clips = {"rise": rig.bake(up, 1, 30, HOLD), "sink": rig.bake(down, .9, 24, HOLD), "die": rig.bake(burst, 1, 40, HOLD)}
    clips["idle"] = {"loop": True, "bones": {
        "plate": {"rotation": ["math.sin(variable.t * 61.0) * 3.0 + math.sin(variable.hit * 720.0) * 16.0", "math.sin(variable.t * 47.0) * 28.0", "math.sin(variable.hit * 540.0) * 7.0"], "position": [0, "math.sin(variable.t * 94.0) * 0.35", 0], "scale": "1.0 + math.sin(variable.t * 190.0) * 0.02 + variable.hit * 0.12"},
        "stem": {"rotation": ["variable.hit * -7.0", 0, "math.sin(variable.hit * 540.0) * 5.0"]},
        **{f"g{i}": {"rotation": [f"math.sin(variable.t * 110.0 + {i * 71}.0) * 5.0 + variable.hit * 14.0", 0, 0]} for i in range(5)},
    }}
    return clips


# ---------------------------------------------------------------- the same skin at its end

COLD = dict(zip(RAMPS["crown"][0], "#2a2114 #43361f #5f4f30 #7d6a45 #97845c #ae9d78".split()), **{"ᚢ": "#2c0d10", "ᚦ": "#4a1a1a", "ᚨ": "#6a2a26"})  # crown and eyes without their light
FLAKES = (.12, .32, .54, .76, .93)  # how much of it is gone in each of the last pictures


def heights(shape):
    """How high above the ground every spot of the skin sits when it stands: it goes from the crown down."""
    high = np.zeros(shape)
    for bone in json.loads((creature_kit.RP / "models" / "entity" / "ganesha.geo.json").read_text())["minecraft:geometry"][0]["bones"]:
        for cube in bone.get("cubes", []):
            low, tall = cube["origin"][1], cube["size"][1]
            for face, at in cube["uv"].items():
                (u, v), (w, h) = at["uv"], at["uv_size"]
                x0, x1, y0, y1 = (round(k) for k in (min(u, u + w), max(u, u + w), min(v, v + h), max(v, v + h)))
                rows = np.full(y1 - y0, low + tall * (face == "up")) if face in ("up", "down") else low + tall * (1 - (np.arange(y1 - y0) + .5) / max(1, y1 - y0))
                high[y0:y1, x0:x1] = rows[:, None]
    return high


def later_skins():
    """Two things the texture tells: `dim`, the light in crown and eyes gone out (it kneels, it is stuck, it dies), and `gone1` to `gone5`: flake by flake it goes, from the crown down, and the edge of every hole shines."""
    folder = creature_kit.RP / "textures" / "entity"
    sheet = np.array(Image.open(folder / "ganesha.png").convert("RGBA"))
    dim = sheet.copy()
    for letter, colour in COLD.items():
        dim[np.all(sheet == LETTER[letter], axis=-1)] = (*creature_kit.rgb(colour), 255)
    Image.fromarray(dim).save(folder / "ganesha_dim.png", optimize=True)
    y, x = np.mgrid[:sheet.shape[0], :sheet.shape[1]]
    speck = lambda a, b, k: np.modf(np.abs(np.sin(a * 12.9898 + b * 78.233 + k) * 43758.5453))[0]
    order = .24 * speck(x // 2, y // 2, 1) + .16 * speck((x + y) // 6, (x - y + 512) // 5, 2) - .60 * heights(sheet.shape[:2]) / 80
    order[sheet[..., 3] == 0] = 9
    rank = np.empty(order.size)
    rank[np.argsort(np.round(order, 9).ravel(), kind="stable")] = np.arange(order.size) / np.count_nonzero(sheet[..., 3])
    rank = rank.reshape(order.shape)
    for i, gone in enumerate(FLAKES):
        px = dim.copy()
        there = px[..., 3] > 0
        px[there & (rank < gone + .09)] = LETTER["Ж"]
        px[there & (rank < gone + .03)] = LETTER["И"]
        px[rank < gone] = 0
        Image.fromarray(px).save(folder / f"ganesha_gone{i + 1}.png", optimize=True)


def main():
    creature_kit.SLACK = {"rotation": .9, "position": .09, "scale": .014}  # heavy, slow moves: half the keys do
    K.save(animations(K.rig()))
    later_skins()
    H.save(hand_clips(H.rig()))
    E.save(seal_clips(E.rig()))


if __name__ == "__main__":
    main()

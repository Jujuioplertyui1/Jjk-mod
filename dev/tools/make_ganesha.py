#!/usr/bin/env python3
"""Draws and rigs Ganesha (jjk:ganesha), its great hands (jjk:ganesha_hand) and its seals (jjk:ganesha_seal).

Not the god: a curse that grew out of everybody's dread of what stands in their way, and put on the god's shape. An idol of cracked
stone that eight stone arms carry about. No script and no holy signs anywhere: the cloth is blank, the reliefs are empty niches.

Original art. No random noise: a clean rerun gives the same bytes. How the kit works is written in creature_kit.py.
Run:  python3 dev/tools/make_ganesha.py
"""
import math

import numpy as np

import creature_kit
from creature_kit import (FLESH, HOLD, RAMPS, STEP, STONE, Creature, add, angles, arc, chain, fast, flip, flipx, late, mix, ramp, scaled, smooth, stamp, step,
                          straight, track, turn, unit, wave)

ramp("idol", "χψωΓΔΘ", "#24261f #3a3d33 #545847 #6f745e #8a8f78 #a8ac94")    # the idol: olive-grey stone, paler than what carries it
ramp("brass", "αβγδεζ", "#23211a #3a372a #57523f #7b7459 #a0987a #cbc3a2")  # tarnished until no colour is left in it
ramp("cloth", "ηθικλμ", "#2a262b #423b40 #61575a #857a76 #a89d8f #c6bca8")  # old linen with nothing written on it
ramp("limb", "νξπρστ", "#1d1a1d #2f2a2e #484045 #62595d #7d7375 #9b918c")   # the arms that carry: stone that remembers skin

# ================================================================ paint

CRACKS = {  # broken lines over a face, 0..1 across and down
    "fork": [((.5, 0), (.4, .25), (.55, .5), (.35, .75), (.45, 1)), ((.55, .5), (.8, .65), (.85, .95))],
    "long": [((.2, 0), (.32, .2), (.24, .45), (.5, .6), (.45, 1))],
    "side": [((0, .4), (.25, .3), (.45, .5), (.7, .42), (1, .6))],
    "edge": [((1, .1), (.8, .25), (.85, .5), (.6, .65)), ((.8, .25), (.5, .15))],
    "star": [((.5, .5), (.2, .3), (0, .4)), ((.5, .5), (.75, .2), (.7, 0)), ((.5, .5), (.62, .8), (.5, 1))],
    "hair": [((.7, 0), (.62, .3), (.76, .6))],
    "low": [((.3, 1), (.4, .7), (.3, .5)), ((.4, .7), (.7, .6), (.8, .4))],
}


class Rock:
    """One worn face: light that runs from top to bottom on a ramp, hand-drawn grain, chipped edges; then what is cut, laid or grown on it."""

    def __init__(self, kind, top, bottom=None, at=(0, 0), grain=STONE, lip=1, foot=1, edge=1, rim=0, rough=.45):
        self.rough, self.kind, self.top, self.bottom, self.at, self.grain = rough, kind, top, top if bottom is None else bottom, at, grain
        self.lip, self.foot, self.edge, self.rim, self.cuts, self.inks = lip, foot, edge, rim, [], []

    def crack(self, name, mirror=False):
        self.cuts.append((name, mirror))
        return self

    def ink(self, rows, at=(0, 0), kind=None):
        """Rows of letters laid on at (x, y), counted from the far side when negative; digits are steps of `kind`. '_' keeps, '.' cuts a hole."""
        self.inks.append((rows.split(), at, RAMPS[kind][0] if kind else None))
        return self

    def moss(self, lengths, shift=0):
        """Moss that hangs down from the upper edge: one digit per column."""
        self.inks.append((lengths, shift, "moss"))
        return self

    def __call__(self, w, h):
        level = np.zeros((h, w))
        for y in range(h):
            for x in range(w):
                sign = self.grain[(y + self.at[1]) % len(self.grain)][(x + self.at[0]) % len(self.grain[0])] if self.grain else "."
                v = self.top + (self.bottom - self.top) * y / max(1, h - 1) + STEP[sign] * self.rough
                worn = sign not in "#-"
                if self.edge and w > 4 and x in (0, w - 1) and worn:
                    v += self.edge * .6
                if y == 0 and worn:
                    v += self.lip
                if y == h - 1 and h > 2:
                    v -= self.foot
                if self.rim and (x in (0, w - 1) or y in (0, h - 1)) and worn:
                    v += self.rim
                level[y, x] = v
        dark = set()
        for name, mirror in self.cuts:
            for line in CRACKS[name][:1 if w < 7 or h < 7 else 9]:
                points = [((1 - x if mirror else x) * (w - 1), y * (h - 1)) for x, y in line]
                for a, b in zip(points, points[1:]):
                    n = max(1, round(max(abs(b[0] - a[0]), abs(b[1] - a[1]))))
                    dark |= {(round(a[0] + (b[0] - a[0]) * i / n), round(a[1] + (b[1] - a[1]) * i / n)) for i in range(n + 1)}
        for x, y in sorted(dark):
            if x + 1 < w and (x + 1, y) not in dark:
                level[y, x + 1] += 1
        for x, y in dark:
            level[y, x] = 0 if w > 7 else max(0, level[y, x] - 1.7)
        letters = RAMPS[self.kind][0]
        rows = ["".join(letters[int(max(0, min(5, round(v))))] for v in line) for line in level]
        for ink, at, kind in self.inks:
            if kind == "moss":
                for x in range(w):
                    n = min(h, int(ink[(x + at) % len(ink)]))
                    for y in range(n):
                        rows[y] = rows[y][:x] + RAMPS["moss"][0][max(1, 4 - y - (x + at) % 2)] + rows[y][x + 1:]
                continue
            ox, oy = (at[0] if at[0] >= 0 else w + at[0]), (at[1] if at[1] >= 0 else h + at[1])
            for j, line in enumerate(ink):
                for i, c in enumerate(line):
                    if c != "_" and 0 <= i + ox < w and 0 <= j + oy < h:
                        c = kind[int(c)] if kind and c in "012345" else c
                        rows[j + oy] = rows[j + oy][:i + ox] + c + rows[j + oy][i + ox + 1:]
        return stamp(rows)


def flat(kind, level, at=(0, 0), rim=1, **more):
    """A face that looks up or down."""
    return Rock(kind, level, level, at, lip=0, foot=0, edge=0, rim=rim, **more)


def mirrored(paint):
    return lambda w, h: paint(w, h)[:, ::-1]


def overturned(paint):
    return lambda w, h: paint(w, h)[::-1]


def upright(*rests, want=(0, 0, 0)):
    """The rest that a bone needs at the end of turned bones so that it stands as if none of them were turned."""
    m = np.eye(3)
    for r in rests:
        m = m @ turn(r)
    return tuple(float(v) for v in np.round(angles(m.T @ turn(want), (0, 0, 0)), 2))


MOSS = ("__WX_____ _WXYXW___ WXYZYXXW_ _WXYXWXW_ __WXW_WX_ ___W_____", "_WXW__ WXYXWX _WXYXW __WW__", "WX_W XYXX WXW_ _W__")

# ================================================================ the boss

ARMS = {  # shoulder under the plinth, wrist on the ground, side the elbow bends to, how far the hand is turned outwards
    "a1": ((10, 11, -9), (17, 2, -19), (.8, 1, -.5), 20), "a2": ((12, 11, -3.5), (23, 2, -7), (1, 1.2, -.1), 62),
    "a3": ((12, 11, 3), (23, 2, 7), (1, 1.2, .1), 108), "a4": ((9, 11, 9), (15, 2, 19), (.7, 1, .5), 158),
}
UPPER, FORE = 10, 13
SEAT = 20
STANCE = {}
for _n, (_, _at, _bend, _yaw) in ARMS.items():
    STANCE[_n] = dict(at=_at, bend=_bend, hand=(0, _yaw, 0))
STANCE["a2_r"] = dict(at=(22, 2, -5.5), bend=(1, 1.3, -.1), hand=(0, 52, 0))
STANCE["a3_r"] = dict(at=(23.5, 2, 5.5), bend=(1, 1.1, .1), hand=(0, 98, 0))
STANCE["a1_r"] = dict(at=(15.5, 2, -20.5), bend=(.8, 1, -.5), hand=(0, 12, 0))
LIMBS = {f"{n}_{s}": ((f"{n}_{s}1", f"{n}_{s}2", f"{n}_{s}h"), (UPPER, FORE), 1 if s == "l" else -1) for s in "lr" for n in ARMS}

K = Creature("ganesha", sheet=(256, 256), bounds=(8, 9, (0, 2, 0)), limbs=LIMBS, stances=STANCE)

FINGERS = "4344344 4.3.4.3 3.4.3.3 4.3.3.4 3.4.4.3 ..3.4.."  # knuckles at the top, four fingers with nothing between them


def hand_plate(level=3, rows=FINGERS):
    """The faces of a flat set of fingers, knuckles first: broad side, back of it, and the outer edges (which end where their finger ends)."""
    lines = rows.split()
    broad = Rock("limb", level).ink(rows, kind="limb")
    pale = Rock("limb", level - 1).ink(rows.replace("4", "2").replace("3", "1"), kind="limb")
    edges = [[RAMPS["limb"][0][3 - i % 2] if r[c] != "." else "." for i, r in enumerate(lines)] for c in (0, 6)]
    return broad, pale, edges


def carrier(n, s, i):
    """One of the eight arms under the plinth; `i` picks the paint."""
    side = 1 if s == "l" else -1
    (x, y, z), a = ARMS[n][0], f"{n}_{s}"
    x *= side
    c1, c2 = [("fork", "long"), ("long", "side"), ("star", "hair"), ("edge", "fork")][i % 4]
    K.bone(a + "1", "plinth", (x, y, z)).cube(
        (x - 2, y - 11, z - 2), (4, 12, 4), side=Rock("limb", 4, 3, (i * 5, i * 3)).crack(c1, i % 2 == 0), up=flat("limb", 4), down=flat("limb", 2))
    K.bone(a + "2", a + "1", (x, y - UPPER, z)).cube(
        (x - 1.5, y - 23, z - 1.5), (3, 13, 3), side=Rock("limb", 4, 2, (i * 7 + 3, i * 2)).ink("111 343 121" if i % 3 else "454 343 111", (0, 9), "limb" if i % 3 else "brass"),
        up=flat("limb", 5), down=flat("limb", 1))
    K.bone(a + "h", a + "2", (x, y - 23, z)).cube(
        (x - 3, y - 25, z - 4), (6, 2, 6), side=Rock("limb", 4, 2, (i, i), edge=0), up=flat("limb", 4, (i * 3, 2)).crack(c2), down=flat("limb", 1))
    broad, under, (e, w) = hand_plate(3 + i % 2)
    if side < 0:
        broad, under, e, w = mirrored(broad), mirrored(under), w, e
    K.bone(a + "f", a + "h", (x, y - 24, z - 4)).cube(
        (x - 3.5, y - 25, z - 10), (7, 1, 6), north=stamp(["..ρ.ρ.."]), east=stamp(["".join(e)[::-1]]), west=stamp(["".join(w)]), up=broad, down=overturned(under))


def strip(name, at, w, long, side, cut, tone=4):
    """A strip of blank cloth in two pieces that hangs from an edge of the plinth. `cut` = how much of each column is gone at the end."""
    x, y, z = at
    one, two = long
    folds = "0_1_0_2__1"

    def cloth(h, top, bottom, end=False):
        paint = Rock("cloth", top, bottom, (w, h), grain=FLESH, lip=0, foot=0, edge=0)
        for c in range(w):
            if folds[(c + w) % len(folds)] == "0":
                paint.ink(" ".join(["_", *"3" * (h - 1)]) if top > 3 else " ".join("2" * h), (c, 0), "cloth")
        if end:
            for c in range(w):
                n = int(cut[c % len(cut)])
                if n:
                    paint.ink(" ".join("." * n), (c, h - n))
                if n < h:
                    paint.ink("1", (c, h - n - 1), "cloth")
        return paint

    for part, parent, top, h, light, end in (("", "plinth", y, one, (tone, tone - 1), False), ("b", name, y - one, two, (tone - 1, tone - 2), True)):
        b = K.bone(name + part, parent, (x, top, z))
        paint = cloth(h, *light, end)
        if side in "ns":
            b.cube((x - w / 2, top - h, z), (w, h, 0), north=paint, south=mirrored(paint))
        else:
            b.cube((x, top - h, z - w / 2), (0, h, w), east=paint, west=mirrored(paint))


RESTS = {}  # how each arm of the idol rests: upper arm, forearm, fist, and what hangs in the hand
HANGS = {"rope": "noose", "bell": "gong", "bowl": "dish"}


def reach(shoulder, wrist, bend, near=((0, 0, 0), (0, 0, 0)), one=9, two=8):
    """How upper arm and forearm of the idol turn so that the wrist comes to `wrist` (in the resting frame of the torso)."""
    a, w, side = flipx(shoulder), flipx(wrist), flipx(bend)
    line = w - a
    far = min((one + two) * .995, max(one - two + .2, float(np.linalg.norm(line))))
    line = unit(line)
    along = (one ** 2 - two ** 2 + far ** 2) / (2 * far)
    joint = a + line * along + unit(side - np.dot(side, line) * line) * math.sqrt(max(0, one ** 2 - along ** 2))
    first, second = unit(joint - a), unit(a + line * far - joint)
    r = arc(np.array([0, -1.0, 0]), first)
    return angles(r, near[0]), angles(r.T @ arc(first, second) @ r, near[1])


HOLDS = {  # shoulder, wrist, side of the elbow, turn of the fist
    "rope": ((10, 37, 4), (21, 43, 4.5), (.6, -1, 0), (0, 0, 0)), "axe": ((-10, 37, 4), (-20, 41.5, 4), (-.6, -1, 0), (0, 0, -10)),
    "bell": ((-10, 35, -2), (-17.5, 36.5, -11), (-1, -.9, .4), (0, 0, 0)), "bowl": ((10, 35, -2), (12.5, 25.5, -13), (1, -.6, .4), (0, 0, 0)),
}


def idol_arm(name, parent, i):
    """Upper arm, forearm and fist of the idol. The bones hang in the file; `HOLDS` says where the hand is."""
    at, wrist, bend, fist = HOLDS[name]
    rests = (*(tuple(float(v) for v in np.round(r, 2)) for r in reach(at, wrist, bend)), fist)
    RESTS[name] = (*rests, upright(*rests))
    x, y, z = at
    ring = "4544 2323 1111"
    K.bone(name + "1", parent, at, rests[0]).cube(
        (x - 2.5, y - 9, z - 2.5), (5, 11, 5), side=Rock("idol", 4, 3, (i * 6, i * 4)).crack(("side", "fork", "hair", "edge")[i]).ink("45454 32323 11111", (0, 4), "brass"),
        up=flat("idol", 4), down=flat("idol", 2))
    K.bone(name + "2", name + "1", (x, y - 9, z), rests[1]).cube(
        (x - 2, y - 17, z - 2), (4, 9, 4), side=Rock("idol", 4, 3, (i * 3, i * 7)).crack(("hair", "long", "side", "hair")[i]).ink(ring, (0, 5), "brass"),
        up=flat("idol", 4), down=flat("idol", 2))
    K.bone(name + "3", name + "2", (x, y - 17, z), rests[2]).cube(
        (x - 2.5, y - 21, z - 2.5), (5, 4, 5), side=Rock("idol", 4, 3, (i, i)).ink("_1_1_ _1_1_", (0, 1), "idol"), up=flat("idol", 3), down=flat("idol", 3))
    return (x, y - 19, z), rests


def build():
    K.bone("root", None, (0, 0, 0))

    # ---- the plinth: a rough core, a slab with one corner gone, a step
    K.bone("plinth", "root", (0, 12, 0)).cube(
        (-9, 8, -8), (18, 3, 16), side=Rock("olive", 2, 0, (3, 1)).crack("side"), down=flat("olive", 0),
    )
    niches = "_______ _11111_ _12222_ _24434_ _______"
    front = Rock("olive", 4, 3, (2, 5)).moss("0120003100201")
    for x in (0, 7, 14):
        front.ink(niches, (x, 0), "olive")
    walls = Rock("olive", 4, 3, (9, 2)).moss("20013000120").crack("fork")
    for x in (2, 9, 16):
        walls.ink(niches, (x, 0), "olive")
    K["plinth"].cube((-14, 11, -12), (21, 5, 24), north=front.crack("hair"), south=Rock("olive", 4, 2, (6, 1)).moss("0300120001").crack("side"), east=walls,
                     west=Rock("olive", 1, 1, (4, 4)), up=flat("olive", 4, (1, 3)).crack("star"), down=flat("olive", 1))
    K["plinth"].cube((7, 11, -12), (7, 5, 19), north=Rock("olive", 4, 3, (4, 5)).ink(niches, (0, 0), "olive").crack("long"), south=Rock("olive", 2, 1, (2, 2)).crack("star"),
                     west=mirrored(walls), up=flat("olive", 4, (7, 7)).crack("edge"), down=flat("olive", 1))
    step_side = Rock("stone", 4, 3, (5, 8)).ink("4543454345434543454345434 2323232323232323232323232", (0, 0), "brass")
    K["plinth"].cube((-12, 16, -10), (24, 4, 20), side=step_side.crack("low"), up=flat("stone", 3, (3, 0)).ink(MOSS[0], (0, 0)).ink(MOSS[1], (17, 14)).crack("edge", True))
    K.bone("chip", "plinth", (10, 12, 9), (14, 24, -16)).cube((8, 9, 7), (6, 5, 5), side=Rock("olive", 3, 2, (8, 8)).crack("star"), up=flat("olive", 4), down=flat("olive", 1))

    for i, (n, s) in enumerate(((n, s) for n in ARMS for s in "lr")):
        carrier(n, s, i)

    strip("cl1", (-9.5, 16, -12.3), 4, (6, 6), "n", "2013", 4)
    strip("cl2", (-.5, 16, -12.4), 6, (7, 6), "n", "301024", 5)
    strip("cl3", (9, 16, -12.3), 4, (5, 5), "n", "1302", 3)
    strip("cl4", (14.3, 16, -.5), 4, (6, 6), "e", "0213", 4)
    strip("cl5", (-14.3, 16, -1), 5, (6, 6), "e", "20130", 4)
    strip("cl6", (-14.3, 16, 8.5), 3, (5, 4), "e", "102", 3)
    strip("cl7", (-7, 16, 12.3), 5, (6, 6), "s", "13020", 4)
    strip("cl8", (2, 16, 12.3), 4, (6, 5), "s", "2031", 3)

    # ---- the idol: crossed legs, and a body in two halves that only the ruin takes apart
    K.bone("idol", "plinth", (0, SEAT, 0))
    for s, x, i in (("l", 1, 0), ("r", -1, 1)):
        knee = Rock("idol", 4, 2, (i * 9, 3)).crack("side", i == 0)
        K.bone(f"leg_{s}", "idol", (6 * x, 23, 2), (0, -50 * x, 0)).cube(
            (6 * x - 3.5, 20, -10), (7, 7, 14), side=knee, up=flat("idol", 4, (i * 5, 6)).crack("long", i == 0), down=flat("idol", 1))
        K.bone(f"shin_{s}", f"leg_{s}", (6 * x, 22, -8), (0, 112 * x, 0)).cube(
            (6 * x - 2.5, 20 + i, -22), (5, 5, 13), side=Rock("idol", 4, 2, (4, i * 6)).ink("454 232 121", (-4, 0), "brass"), up=flat("idol", 4, (3, i * 4)), down=flat("idol", 1))
        K[f"shin_{s}"].cube((6 * x - 3, 20 + i, -26), (6, 4, 4), side=Rock("idol", 4, 3, (i, 1)).ink("1_1_1_ 1_1_1_", (0, 2), "idol"), up=flat("idol", 4), down=flat("idol", 2))

    K.bone("torso", "idol", (0, 21, 2))
    seam = "0 0_ 00 _0 0 00 0 0_ _0 00 0 0"
    inside = Rock("olive", 1, 0, (5, 5), edge=0).ink("_jk__ kl_j_ _j_kl __lk_ j____ _kj_k __l__ jk_j_", (3, 3))
    for s, x in (("l", 0), ("r", -1)):
        half = K.bone(f"half_{s}", "torso", (0, 21, 2))
        m = (lambda p: p) if s == "l" else mirrored
        inner = {"east" if s == "l" else "west": inside}
        belly = Rock("idol", 4, 2, (2, 9)).crack("side").ink(seam, (0, 0), "idol").ink("45454545 23222322 _1_1_1_1", (0, 9), "brass")
        half.cube((8 * x, 21, -6), (8, 12, 12), **{"side": Rock("idol", 3, 2, (7, 3)).crack("fork", s == "r").ink("45454545454545 23222322232223", (0, 9), "brass"),
                  "north": m(belly), "up": flat("idol", 3), **inner})
        half.cube((6 * x, 23, -8), (6, 8, 2), side=Rock("idol", 4, 3, (4, 4)), north=m(Rock("idol", 5, 3, (11, 2)).ink(seam, (0, 0), "idol").crack("edge")), up=flat("idol", 4), down=flat("idol", 1), **inner)
        chest = Rock("idol", 4, 3, (1, 1)).crack("hair").ink(seam, (0, 0), "idol")
        half.cube((9 * x, 32, -5), (9, 9, 10), **{"side": Rock("idol", 4, 3, (3, 7)).crack("long", s == "r"), "north": m(chest),
                  "up": flat("idol", 4, (2, 2)).ink(MOSS[1], (2, 4)), "down": flat("idol", 1), **inner})
        collar = Rock("brass", 4, 3, (3, 3), grain=FLESH).ink("55455545 21212121 43434343 32_32_32 1__1__1_", (0, 0), "brass")
        half.cube((8 * x, 36, -7), (8, 5, 2), side=Rock("brass", 3, 2, grain=FLESH), north=m(collar), up=flat("brass", 4, grain=FLESH), down=flat("brass", 1, grain=FLESH))

    # ---- four arms: the axe and the noose raised, the bell and the bowl held low
    (x, y, z), rests = idol_arm("rope", "half_l", 0)
    K.bone("noose", "rope3", (x, y, z), upright(*rests)).cube((x - 1.5, y - 5, z - 1.5), (3, 3, 3), all=Rock("bone", 3, 2, grain=FLESH, lip=0).ink("_1_ 1_1 _1_", (0, 0), "bone"))
    K["noose"].cube((x - .5, y - 7, z - .5), (1, 3, 1), all=Rock("bone", 3, 2, grain=FLESH, lip=0))
    loop = "....l.... ...kjl... ..lk.jk.. .kj...lk. .lk...jl. jl.....kj kj.....lk lk.....jl jl.....kj .kj...lk. .lkj.jlk. ..jlklj.."
    K.bone("loop", "noose", (x, y - 6, z)).cube((x - 4.5, y - 18, z), (9, 12, 0), north=loop, south=mirrored(lambda w, h: stamp(loop)))

    (x, y, z), rests = idol_arm("axe", "half_r", 1)
    K.bone("blade", "axe3", (x, y, z))
    K["blade"].cube((x - 1, y - 19, z - 1), (2, 24, 2), side=Rock("bone", 2, 1, grain=FLESH, edge=0).ink("44 23 11", (0, 9), "brass"), up=flat("bone", 1), down=flat("brass", 3))
    K["blade"].cube((x + 1, y - 16, z - 1), (3, 5, 2), side=Rock("brass", 3, 2, (3, 1), grain=FLESH), up=flat("brass", 3), down=flat("brass", 2))
    K["blade"].cube((x + 4, y - 17, z - 1), (3, 8, 2), side=Rock("brass", 4, 2, (1, 1), grain=FLESH).crack("hair"), up=flat("brass", 4), down=flat("brass", 2))
    K["blade"].cube((x + 7, y - 20, z - .5), (2, 13, 1), side=Rock("brass", 4, 3, (1, 4), grain=FLESH, edge=0).ink("_5 _5 _4 _5 _5 _5 _3 _5 _5 _4 _5 _5 _5", (0, 0), "brass"), up=flat("brass", 5), down=flat("brass", 3))

    (x, y, z), rests = idol_arm("bell", "half_r", 2)
    K.bone("gong", "bell3", (x, y - 1, z), upright(*rests)).cube((x - 1, y - 6, z - 1), (2, 5, 2), all=Rock("brass", 3, 2, grain=FLESH))
    K["gong"].cube((x - 3, y - 11, z - 3), (6, 5, 6), side=Rock("brass", 5, 3, (4, 2), grain=FLESH).ink("111111", (0, 3), "brass").crack("hair"), up=flat("brass", 4))
    K["gong"].cube((x - 4, y - 13, z - 4), (8, 2, 8), side=Rock("brass", 4, 3, grain=FLESH), up=flat("brass", 4), down=flat("brass", 0, rim=2))
    K.bone("clapper", "gong", (x, y - 10, z)).cube((x - 1, y - 15, z - 1), (2, 3, 2), all=Rock("bone", 3, 2, grain=FLESH))

    (x, y, z), rests = idol_arm("bowl", "half_l", 3)
    dish = K.bone("dish", "bowl3", (x, y, z), upright(*rests))
    dish.cube((x - 4, y + 2, z - 5), (8, 4, 8), side=Rock("brass", 4, 2, (2, 2), grain=FLESH).ink("55455545 11111111", (0, 0), "brass"), down=flat("brass", 1), up=flat("brass", 1))
    dish.cube((x - 3, y + 5, z - 4), (6, 3, 6), side="l.m.kl mkllml lhmhkh", up="kmhlkh hlkmhm mkhlmk lhmkhl kmlhkm hkhmlh")

    # ---- the halo: nine grasping hands on a broken ring
    K.bone("halo", "torso", (0, 49, 8))
    for i in range(9):
        b = K.bone(f"h{i}", "halo", (0, 49, 8), (0, 0, 40 * i))
        b.cube((-4, 59, 6.5), (8, 3, 3), side=Rock("idol", 4, 2, (i * 5, i)).ink(("", "3_ _1", "", "_4 1_")[i % 4], (3, 1), "brass"), up=flat("idol", 4, (i, 0)), down=flat("idol", 1))
        b.cube((-2.5, 62, 7), (5, 5, 2), side=Rock("limb", 3, 3, (i * 4, i * 2)).crack(("hair", "side", "long")[i % 3], i % 2 == 0), up=flat("limb", 3), down=flat("limb", 1))
        near, far = hand_plate(3 + i % 2, "3434343 4.3.4.3 3.4.3.3"), hand_plate(4 - i % 2, "3.4.3.4 4.3.4.3 ..4.3..")
        for bone, parent, y, (broad, under, (e, w)), rest, end in ((f"h{i}f", f"h{i}", 66.5, near, 26 + (i * 7) % 4 * 7, None), (f"h{i}t", f"h{i}f", 69.5, far, 40 + (i * 5) % 3 * 9, "..σ.σ..")):
            K.bone(bone, parent, (0, y, 8), (rest, 0, 0)).cube(
                (-3.5, y, 7.5), (7, 3, 1), north=overturned(under), south=overturned(broad), up=stamp([end]) if end else None, east=stamp(e[::-1]), west=stamp(w[::-1]))

    # ---- the head
    K.bone("head", "torso", (0, 42, -1))
    face = Rock("idol", 4, 2, (6, 2)).ink("11100 10000 10000 10000 10000 12121 _1_1_", (0, 6), "idol").ink("00111 00001 00001 00001 00001 12121 _1_1_", (11, 6), "idol")
    K["head"].cube((-8, 42, -10), (16, 13, 13), side=Rock("idol", 4, 2, (1, 6)).crack("fork"), north=face, south=Rock("idol", 4, 2, (8, 1)).crack("star"),
                   up=flat("idol", 4, (5, 5)).ink(MOSS[0], (3, 6)), down=flat("idol", 1))
    for x, i in ((-6.5, 0), (.5, 1)):
        K["head"].cube((x, 55, -8), (6, 3, 9), side=Rock("idol", 4, 4, (i * 7, 4)).moss("01001200", i * 3), up=flat("idol", 5, (i * 3, 1)).ink(MOSS[2], (1 + i, 3)))
    K["head"].cube((-4, 39, -8), (8, 3, 7), side=Rock("idol", 2, 1, (3, 3)), down=flat("idol", 1))
    eye = "βγδεεεεδγβ γpqreerqpγ δqrgppgrqδ δregppgerδ δqrgppgrqδ γpqreerqpγ αβγδδδδγβα"
    K["head"].cube((-5, 48, -11), (10, 7, 1), side=flat("brass", 3, grain=FLESH), up=flat("brass", 4), north=eye)
    K["head"].locator("eye", (0, 51.5, -12))
    K.bone("lid_up", "head", (0, 54, -11)).cube((-4, 51, -12), (8, 3, 1), side=flat("idol", 4), up=flat("idol", 5), north=Rock("idol", 4).ink("12344321 24555542 p555555p", kind="idol"))
    K.bone("lid_low", "head", (0, 49, -11)).cube((-4, 49, -12), (8, 2, 1), side=flat("idol", 3), north=Rock("idol", 4).ink("4prrrrp4 13444431", kind="idol"), up=flat("idol", 1), down=flat("idol", 1))
    lid = "24542 45554 03430 20002"
    K["head"].cube((3, 43.5, -11), (5, 4, 1), side=flat("idol", 3), up=flat("idol", 5), down=flat("idol", 1), north=Rock("idol", 4).ink(lid, kind="idol"))
    K["head"].cube((-8, 43.5, -11), (5, 4, 1), side=flat("idol", 3), up=flat("idol", 5), down=flat("idol", 1), north=mirrored(Rock("idol", 4).ink(lid, kind="idol")))
    K["head"].cube((-3, 42, -13), (6, 6, 3), side=trunk(4), up=flat("idol", 4), down=flat("idol", 1))

    # ---- the trunk: seven links
    y, at = 43.5, -11.5
    for i, (w, h, d) in enumerate(LINKS):
        K.bone(f"tr{i + 1}", "head" if i == 0 else f"tr{i}", (0, y, at), TRUNK[i]).cube(
            (-w / 2, y - h, at - d / 2), (w, h + 1, d), side=trunk(4 - (i > 4), i), up=flat("idol", 2), down=flat("idol", 1) if i < 6 else "ABA CDC BBB")
        y -= h

    # ---- one long tusk, one broken off
    ivory = lambda top, bottom: Rock("bone", top, bottom, grain=FLESH, foot=0)
    K.bone("tusk1", "head", (6, 40, -8), (26, -20, 0)).cube((4, 38, -17), (4, 4, 9), side=ivory(4, 2).crack("side"), north=ivory(3, 3), up=ivory(5, 5), down=ivory(2, 2))
    K["tusk1"].cube((3.5, 37.5, -11), (5, 5, 2), all=Rock("brass", 4, 2, grain=FLESH))
    K.bone("tusk2", "tusk1", (6, 40, -16.5), (-24, 7, 0)).cube((4.5, 38.5, -25), (3, 3, 9), side=ivory(4, 3).crack("hair"), north=ivory(4, 4), up=ivory(5, 5), down=ivory(3, 3))
    K.bone("tusk3", "tusk2", (6, 40, -24.5), (-24, 7, 0)).cube((5, 39, -32), (2, 2, 8), side=ivory(5, 4), north=ivory(5, 5), up=ivory(5, 5), down=ivory(3, 3))
    K.bone("stub", "head", (-6, 40, -8), (24, 16, 0)).cube((-8, 38, -14), (4, 4, 6), side=ivory(4, 2).crack("edge"), up=ivory(4, 4), down=ivory(2, 2), north="lkjk kihj jhik ikjh")
    K["stub"].cube((-7.5, 39.5, -16), (2, 2, 2), side=ivory(4, 3), up=ivory(5, 5), down=ivory(2, 2), north="kj ih")
    K["stub"].cube((-8.5, 37.5, -11), (5, 5, 2), all=Rock("brass", 3, 2, grain=FLESH))

    # ---- ears like broken slabs
    slab = lambda top, bottom, at: Rock("idol", top, bottom, at)
    broken = {"l": ((0, 52, 13, 8), (0, 44, 11, 8), (1, 37, 7, 7)), "r": ((0, 50, 12, 8), (0, 45, 9, 5), (1, 39, 6, 6))}
    for s, x in (("l", 1), ("r", -1)):
        ear = K.bone(f"ear_{s}", "head", (8 * x, 50, -3), (0, -13 * x, -5 * x))
        for i, ((u, y, w, h), px) in enumerate(zip(broken[s], ear_faces(broken[s]))):
            ear.cube((8 + u if x > 0 else -8 - u - w, y, -4), (w, h, 2), side=slab(3, 2, (4 + i, 4)), north=px if x > 0 else flip(px), south=slab(3, 2, (2, 2 + i * 5)).crack(("fork", "hair", "low")[i], x < 0),
                     up=flat("idol", 5), down=flat("idol", 1))
    K.bone("ear_l2", "ear_l", (19, 51, -3), (0, -12, -10)).cube((19.5, 41, -4), (4, 10, 2), side=slab(4, 3, (1, 8)), north=slab(4, 3, (6, 6)).crack("edge", True), south=slab(3, 2, (6, 1)), up=flat("idol", 5), down=flat("idol", 2))
    K.bone("ear_r2", "ear_r", (-20, 55, -3), (0, 14, 14)).cube((-24.5, 51, -4), (4, 6, 2), side=slab(4, 3, (1, 8)), north=slab(4, 3, (9, 6)).crack("hair"), south=slab(3, 2, (9, 1)), up=flat("idol", 5), down=flat("idol", 2))


def ear_faces(slabs):
    """One picture over all slabs of an ear, near the head on the left: a worn rim round bruised flesh that has turned to stone too. Returns the front of each slab."""
    low, wide = min(y for _, y, _, _ in slabs), max(u + w for u, _, w, _ in slabs)
    high = max(y + h for _, y, _, h in slabs) - low
    there = np.zeros((high + 2, wide + 2), bool)
    boxes = [(high - (y + h - low), u, h, w) for u, y, w, h in slabs]
    for r, c, h, w in boxes:
        there[r + 1:r + h + 1, c + 1:c + w + 1] = True
    there[1:-1, 0] = True  # the head
    level = np.zeros((high, wide))
    for y in range(high):
        for x in range(wide):
            level[y, x] = (1.4 + 2.2 * min(1, x / 5) - .9 * y / high) + STEP[FLESH[y % len(FLESH)][(x + 3) % len(FLESH[0])]] * .5
    root = (0, high * .42)
    for end in ((wide - 2, 2), (wide - 2, high * .36), (wide * .75, high * .62), (wide * .4, high - 3)):  # folds that run out from the head
        n = int(max(abs(end[0] - root[0]), abs(end[1] - root[1])))
        for i in range(1, n + 1):
            x, y = round(root[0] + (end[0] - root[0]) * i / n), round(root[1] + (end[1] - root[1]) * i / n + 1.5 * math.sin(3.1 * i / n))
            if y < high and x < wide:
                level[y, x] -= 1.3
                if y + 1 < high:
                    level[y + 1, x] += .7
    rows = []
    for y in range(high):
        row = ""
        for x in range(wide):
            near = there[y:y + 3, x:x + 3]
            if near.all():
                row += RAMPS["flesh"][0][int(max(0, min(5, round(level[y, x] - (0 if there[max(0, y - 1), x + 1] else 1.4)))))]
            else:
                worn = STEP[STONE[(y + 2) % len(STONE)][(x * 3) % len(STONE[0])]]
                row += RAMPS["idol"][0][max(1, min(5, (5 if not there[y, x + 1] else 4 if not there[y + 1, x + 2] else 3) + min(0, worn)))]
        rows.append(row)
    px = stamp(rows)
    return [px[r:r + h, c:c + w] for r, c, h, w in boxes]


LINKS = ((6, 5, 6), (6, 5, 5), (5, 5, 5), (5, 5, 4), (4, 4, 4), (4, 4, 3), (3, 4, 3))
TRUNK = ((-24, 0, 0), (4, 0, -3), (12, 0, -7), (10, 0, -5), (-14, 0, 9), (-32, 0, 14), (-32, 0, 16))


def trunk(top, i=0):
    """Rings of wrinkled stone."""
    rings = "3 4 1 3 4 2 1 4 3 1"
    paint = Rock("idol", top, top - 1, (i * 5, i * 3), lip=0, edge=0)
    for y, c in enumerate(rings.split()):
        if c in "14":
            paint.ink("".join(c if (x + y + i) % 7 else "2" for x in range(8)), (0, y), "idol")
    return paint


# ================================================================ the great hand: it rises round the arena, and it comes down

H = Creature("ganesha_hand", sheet=(128, 128), bounds=(5, 12, (0, 3, 0)))


def build_hand():
    """A stone arm as high as two people. Upright it grasps at the sky; turned over it stands on its palm."""
    H.bone("root", None, (0, 0, 0))
    skin = lambda top, bottom, at: Rock("limb", top, bottom, at, rough=.4)
    arm = H.bone("arm", "root", (0, 18, 0)).cube((-6, -3, -5), (12, 22, 10), side=skin(4, 2, (2, 3)).crack("long").crack("edge"), up=flat("limb", 3),
                                                 down=flat("limb", 1, rim=2).ink("_010_ 01210 _0110 __00_", (3, 3), "limb"))
    arm.cube((-5, 19, -4), (10, 11, 8), side=skin(4, 3, (7, 1)).crack("fork"), up=flat("limb", 3), down=flat("limb", 1))
    arm.cube((-6, 17, -5), (12, 4, 10), side=Rock("brass", 4, 2, (1, 1), grain=FLESH).ink("5455545554555 1111111111111 3433343334333 0000000000000", (0, 0), "brass"), up=flat("brass", 4, grain=FLESH), down=flat("brass", 1))
    H.bone("rag", "arm", (3, 18, -5.3)).cube((1, 8, -5.3), (5, 10, 0), north=Rock("cloth", 4, 2, grain=FLESH, lip=0, foot=0, edge=0).ink("3__2_ 3__2_ 3__2_ 3__2_ 3__2_ 3__2_ 3__2_ ___2. .__.. .___.", (0, 0), "cloth").ink(".__.. .1_.. ..__.", (0, 7), "cloth"),
                                             south=Rock("cloth", 3, 1, grain=FLESH, lip=0, foot=0, edge=0).ink("..__. ..1_. .__..", (0, 7), "cloth"))
    lines = "______________ __1________1__ ___1______1___ ____11__11____ ______11______ _1____________ __11______11__ ____111111____"
    H.bone("palm", "arm", (0, 30, 0)).cube((-7, 29, -3), (14, 13, 6), side=skin(3, 3, (5, 2)), north=skin(3, 2, (4, 4)).ink(lines, (0, 2), "limb"), south=skin(4, 3, (3, 8)).crack("star"), up=flat("limb", 4), down=flat("limb", 1))
    nail = "2222 3553 3553 3553"
    for i, (x, long, tip) in enumerate(((5.25, 8, 6), (1.75, 9, 8), (-1.75, 9, 8), (-5.25, 8, 7))):
        y = 41 + (0, 1, 1, 0)[i]
        H.bone(f"f{i}", "palm", (x, y, 0), (8 + i * 3, 0, (1.5 - i) * 9)).cube((x - 1.5, y - 1, -2), (3, long + 1, 4), side=skin(4, 3, (i * 4, i * 3)).crack("hair", i % 2 == 0), up=flat("limb", 4), down=None)
        H.bone(f"g{i}", f"f{i}", (x, y + long, 0), (22 + (i * 5) % 3 * 8, 0, 0)).cube((x - 1.5, y + long - 1, -1.5), (3, tip + 1, 3), side=skin(4, 3, (i * 2, i * 5)), up=flat("limb", 5),
                                                                                     south=skin(4, 3, (i, i)).ink("454 555 454", (0, 0), "bone"))
    H.bone("t1", "palm", (-7, 33, -1), (14, 0, -46)).cube((-9, 32, -3), (4, 10, 4), side=skin(4, 3, (3, 3)).crack("long"), up=flat("limb", 4), down=flat("limb", 1))
    H.bone("t2", "t1", (-7, 41, -1), (24, 0, 30)).cube((-8.5, 40, -2.5), (3, 7, 3), side=skin(4, 3, (6, 3)), up=flat("limb", 5), south=skin(4, 3, (1, 1)).ink("454 555 454", (0, 0), "bone"))


# ================================================================ the seal: a hand that will not let go of an open eye

E = Creature("ganesha_seal", sheet=(64, 64), bounds=(3, 4, (0, 1, 0)))
GRIP = ((-4, -3.5, 0), (0, -4.5, 0), (4, -3.5, 0), (3.5, 4.5, 180), (-3.5, 4.5, 180))  # where each finger stands, and which way it bends


def build_seal():
    E.bone("root", None, (0, 0, 0))
    E.bone("stem", "root", (0, 0, 0)).cube((-3, -4, -3), (6, 11, 6), side=Rock("limb", 4, 2, (2, 2)).crack("long").ink("454545 232323 111111", (0, 3), "brass"), up=flat("limb", 3), down=flat("limb", 0))
    E.bone("palm", "stem", (0, 7, 0)).cube((-5, 7, -5), (10, 3, 10), side=Rock("limb", 4, 2, (4, 1)), up=flat("limb", 2, (2, 2)).crack("star"), down=flat("limb", 1))
    iris = "qreeerq reoooer eogpgoe eogpgoe eogpgoe reoooer qreeerq"
    white = Rock("bone", 4, 2, (2, 1), grain=FLESH, edge=0).ink("___r___ r___r__ _r_____ __r___r _____r_ _r_____", (0, 1))
    E.bone("eye", "palm", (0, 13.5, 0)).cube((-3.5, 10, -3.5), (7, 7, 7), side=white, north=iris, up=flat("bone", 4, (1, 3), rim=0, grain=FLESH).ink("__r__ ___r_ _r___", (1, 2)), down=flat("bone", 2))
    for i, (x, z, way) in enumerate(GRIP):
        skin = Rock("limb", 4, 3, (i * 4, i * 3), rough=.55)
        E.bone(f"f{i}", "palm", (x, 9, z), (-12, way, 0)).cube((x - 1, 8, z - 1), (2, 7, 2), side=skin, up=flat("limb", 4))
        E.bone(f"g{i}", f"f{i}", (x, 14.5, z), (58, 0, 0)).cube((x - 1, 14, z - 1), (2, 5, 2), side=skin, south=Rock("limb", 4, 3).ink("44 55", (0, 0), "bone"), up=flat("limb", 5))


build()
build_hand()
build_seal()


# ================================================================ poses. Times in seconds; what the script counts on is written beside it

TRUNKS = [f"tr{i}" for i in range(1, 8)]
STRIDE = 22  # what the procession walks in one round of its eight hands; the client entity divides the distance by the same number
GAIT = {"a1_l": 0, "a3_r": 1, "a4_l": 2, "a2_r": 3, "a2_l": 4, "a4_r": 5, "a3_l": 6, "a1_r": 7}  # eighths of a round: no two hands ever fall together


def num(*keys):
    """A track that gives a plain number."""
    return float(track(*keys))


def holding(body, **want):
    """The four arms of the idol: where each wrist goes (as if the torso stood at rest), where the elbow points, how the fist turns.
    What hangs in a hand or is balanced on it stays upright whatever carries it, plus `swing`."""
    lean = np.eye(3)
    for b in ("plinth", "idol", "torso"):
        lean = lean @ turn(np.array(body.get(b, {}).get("rotation", (0, 0, 0)), float))
    out = {}
    for name, (shoulder, wrist, bend, fist) in HOLDS.items():
        w, rest = want.get(name, {}), RESTS[name]
        turns = (*reach(shoulder, w.get("at", wrist), w.get("bend", bend), rest), np.array(w.get("fist", fist), float))
        for i, r in enumerate(turns):
            out[f"{name}{i + 1}"] = {"rotation": r - np.array(rest[i])}
        if name in HANGS:
            m = lean @ turn(turns[0]) @ turn(turns[1]) @ turn(turns[2])
            out[HANGS[name]] = {"rotation": angles(m.T @ turn(w.get("swing", (0, 0, 0))), rest[3]) - np.array(rest[3])}
    return add(body, out)


def go(name, u, **target):
    """An arm of the idol on its way (0..1) from where it rests to `target`."""
    _, wrist, bend, fist = HOLDS[name]
    rest = dict(at=wrist, bend=bend, fist=fist, swing=(0, 0, 0))
    return mix(rest, {**rest, **target}, float(u))


def put(limb, dx=0.0, dy=0.0, dz=0.0, pitch=0.0, yaw=0.0, **more):
    """A carrying hand moved from its place: outwards, up, back."""
    p = K.stance(limb)
    return dict(at=(p["at"][0] + dx, p["at"][1] + dy, p["at"][2] + dz), hand=(p["hand"][0] + pitch, p["hand"][1] + yaw, p["hand"][2]), **more)


def ears(open_, flap=0.0):
    """open_: how far both ears stand forward; flap moves both the same way as wings."""
    return {"ear_l": {"rotation": (0, open_ + flap, 0)}, "ear_r": {"rotation": (0, -open_ - flap, 0)},
            "ear_l2": {"rotation": (0, open_ * .4 - flap * .8, 0)}, "ear_r2": {"rotation": (0, -open_ * .4 + flap * .8, 0)}}


def lids(u):
    """The third eye: two stone shutters slide apart."""
    return {"lid_up": {"position": (0, 3.2 * float(u), .35 * float(u))}, "lid_low": {"position": (0, -2.2 * float(u), .35 * float(u))}}


def bend(degrees, u=1.0, side=None):
    """The trunk: degrees per link about x (a minus lifts it forwards), and about z."""
    side = side or [0] * 7
    return {n: {"rotation": (d * u, 0, z * u)} for n, d, z in zip(TRUNKS, degrees, side)}


STRAIGHT = [-r[0] for r in TRUNK]  # takes the resting curve out of the trunk
PLAIN = [-r[2] for r in TRUNK]


def scuttle(t, stride, lift, duty):
    body, hands = {}, {}
    for limb, k in GAIT.items():
        ahead, up = step((t + k / 8) % 1, stride, lift, duty)
        hands[limb] = put(limb, 0, up, -ahead, pitch=-4 * up)
        body[limb + "f"] = {"rotation": (7 * up, 0, 0)}
    return body, hands


REPLANT = (("a2_l", .9), ("a4_r", 2.3), ("a1_r", 3.6), ("a3_l", 4.9))


def idle(t):
    """It breathes on its arms. Now and then one hand lifts and takes a better hold."""
    flap = max(0, wave(t, 3, .1)) ** 3
    body = add({
        "plinth": {"position": (.35 * wave(t, 6, .2), .55 * wave(t, 3), 0), "rotation": (.6 * wave(t, 6, .1), 0, .9 * wave(t, 6))},
        "torso": {"rotation": (.9 * wave(t, 3, .2), 1.4 * wave(t, 6, .3), -.9 * wave(t, 6, .08))},
        "head": {"rotation": (2.2 * wave(t, 3, .3), 2 * wave(t, 6, .45), 1.4 * wave(t, 6, .2))},
    }, ears(0, 9 * flap), chain(TRUNKS, 0, t, 2.0, 6, .09, axis=2, grow=1.25), chain(TRUNKS, 0, t, 1.5, 3, .1, axis=0, grow=1.2))
    hands = {}
    for limb, at in REPLANT:
        u = max(0, min(1, (t - at) / .6))
        hop = math.sin(math.pi * u)
        hands[limb] = put(limb, .8 * math.sin(2 * math.pi * u), 3 * hop, -1.6 * math.sin(2 * math.pi * u), pitch=-10 * hop)
        body[limb + "f"] = {"rotation": (24 * hop, 0, 0)}
    return holding(body, bell=dict(swing=(3 * wave(t, 3, .2), 0, 3 * wave(t, 6, .1))), rope=dict(swing=(3 * wave(t, 3, .4), 0, 5 * wave(t, 6, .15))),
                   axe=go("axe", 1, at=(-20, 41.5 + .5 * wave(t, 6, .3), 4))), hands


def walk(t):
    """One round (t 0..1): it is carried, it does not walk. The idol lags behind its own weight."""
    body, hands = scuttle(t, STRIDE, 4.5, .68)
    body = add(body, {
        "plinth": {"position": (.9 * wave(t, 1), .5 * wave(t, .5, .1), 0), "rotation": (1.0 * wave(t, .5), 0, 1.7 * wave(t, 1, .1))},
        "torso": {"rotation": (1.5 + 1.2 * wave(t, .5, .2), 1.5 * wave(t, 1, .2), -2.6 * wave(t, 1, .22))},
        "head": {"rotation": (2.5 * wave(t, .5, .4), 3 * wave(t, 1, .3), 2.2 * wave(t, 1, .1))},
    }, ears(-4, 4 * wave(t, 1, .2)), chain(TRUNKS, 0, t, 4.0, 1, .08, axis=2, grow=1.18))
    return holding(body, bell=dict(swing=(4 * wave(t, .5, .2), 0, 9 * wave(t, 1, .3))), rope=dict(swing=(3 * wave(t, .5), 0, 11 * wave(t, 1, .35)))), hands


COIL = [-34, -10, -24, -32, -30, -20, -12]  # the trunk rolled up out of the way


def lowered(k, shake=0.0):
    """How it stands behind its own head: low, tipped forwards, ears wide, trunk rolled up."""
    return add({
        "plinth": {"position": (shake, -4.5 * k, 3 * k), "rotation": (7 * k, 0, 0)}, "torso": {"rotation": (10 * k, 0, 0)},
        "head": {"rotation": (24 * k + 2 * shake, 0, 1.5 * shake)},
    }, ears(34 * k), bend(COIL, k))


GUARD = dict(axe=dict(at=(-19, 40, 9)), bell=dict(at=(-16, 30, -4)), bowl=dict(at=(14, 27, -5)), rope=dict(at=(20, 39, 9)))


def guard(k, t=0.0, sway=0.0):
    """The four arms drawn back for the charge."""
    out = {n: go(n, k, **d) for n, d in GUARD.items()}
    for n in ("bell", "rope"):
        out[n]["swing"] = (22 * k + sway * wave(t, .24), 0, sway * wave(t, .3, .2))
    return out


def brace(t):  # 1.5 s = 30 ticks: the lane is on the ground all this time
    """The hands dig in. The front ones claw the ground back twice; everything leans into what is coming."""
    k = num(t, (0, 0), (.55, 1))
    tense = num(t, (.6, 0), (1.45, 1))
    body, hands = lowered(k, .35 * tense * wave(t, .09)), {}
    for limb in LIMBS:
        n, s = limb.split("_")
        if n == "a1":
            at = .3 if s == "l" else .75
            u = num(t, (at, 0), (at + .22, 1), (at + .5, 2), (at + .7, 2))
            lift = 5 * math.sin(math.pi * min(1, u)) if u < 1 else 0
            hands[limb] = put(limb, 0, lift, -5 * min(1, u) + 11 * max(0, u - 1), pitch=-3 * lift)
            body[limb + "f"] = {"rotation": (6 * lift + 14 * k, 0, 0)}
        else:
            hands[limb] = put(limb, 1.2 * k, 0, 3 * tense)
            body[limb + "f"] = {"rotation": (12 * k, 0, 0)}
    return holding(add(body, {"plinth": {"position": (0, 0, 3 * tense)}}), **guard(k)), hands


def charge(t):  # .36 s a round; the script says how fast it moves
    body, hands = scuttle(t / .36, 42, 7, .45)
    rush = add(lowered(1, .3 * wave(t, .09)), {
        "plinth": {"position": (0, 1.0 * wave(t, .18), -3), "rotation": (1.5 * wave(t, .18, .2), 0, 2 * wave(t, .36))}, "head": {"rotation": (3 * wave(t, .18, .3), 0, 0)},
        **{f"cl{i}": {"rotation": (34 + 9 * wave(t, .18, i * .3), 0, 0)} for i in (1, 2, 3, 7, 8)}, **{f"cl{i}b": {"rotation": (16 + 12 * wave(t, .18, i * .3 + .3), 0, 0)} for i in (1, 2, 3, 7, 8)},
        **{f"cl{i}": {"rotation": (30 + 9 * wave(t, .18, i * .3), 0, 0)} for i in (4, 5, 6)}, **{f"cl{i}b": {"rotation": (14, 0, 0)} for i in (4, 5, 6)},
    })
    return holding(add(body, rush), **guard(1, t, 9)), hands


SPRAWL = {"a1_l": (7, 0, 6, 26), "a1_r": (8, 0, 7, 30), "a2_l": (2, 0, -2, 0), "a2_r": (2, 0, -3, 0), "a3_l": (-1, 0, -2, 0), "a3_r": (-1, 0, -1, 0), "a4_l": (-2, 0, -4, 0), "a4_r": (-1, 0, -5, 0)}


def stuck(t):  # 2 s = 40 ticks: the opening
    """The charge is over and the weight goes on: it tips on its own front, hangs there, and heaves itself up again."""
    k = num(t, (0, .4), (.12, 1.1, fast), (.3, 1), (1.3, 1), (1.95, 0))
    low = num(t, (0, 1), (1.3, 1), (1.9, 0))
    gasp = num(t, (.2, 0), (.5, 1), (1.3, 1), (1.6, 0)) * wave(t, .5)
    body = add(scaled(lowered(1), .35 * low), {
        "plinth": {"position": (0, -4.5 * k + .5 * gasp, -3 * k), "rotation": (12 * k, 0, 2.5 * k)}, "torso": {"rotation": (14 * k + 1.5 * gasp, 0, 0)},
        "head": {"rotation": (6 * k + 3 * gasp, -8 * k, 5 * k)},
    }, bend([-6, 4, 0, -14, -22, -24, -10], k), {f"{n}f": {"rotation": (-16 * k, 0, 0)} for n in ("a1_l", "a1_r")})
    hands = {n: put(n, dx * k, dy * k, dz * k, yaw=yaw * k) for n, (dx, dy, dz, yaw) in SPRAWL.items()}
    return holding(body, axe=go("axe", k, at=(-22, 35, -3)), bell=go("bell", k, at=(-19, 27, -8), swing=(8 * gasp, 0, 0)), bowl=go("bowl", k, at=(15, 26, -10)),
                   rope=go("rope", k, at=(22, 34, -2), swing=(8 * gasp, 0, 0))), hands


def sweep(t):  # .7 s = 14 ticks of tell, the trunk passes from .7 to .9
    """The idol turns on its plinth, the trunk stretches out behind it, then it all comes round just above the ground."""
    way = num(t, (0, 0), (.5, 1), (.7, 1.1), (.92, -1.1, straight), (1.3, -1), (2.15, 0))
    low = num(t, (0, 0), (.45, 1), (1.3, 1), (2.15, 0))
    drag = num(t, (.7, 0), (.78, 1), (.9, 1), (1.05, -.5), (1.25, 0))
    body = add({
        "plinth": {"position": (0, -6.5 * low, 0), "rotation": (5 * low, 0, 4 * way)}, "idol": {"rotation": (0, -52 * way, 0)}, "torso": {"rotation": (20 * low, 0, 0)},
        "head": {"rotation": (6 * low, -18 * way, -6 * way)}, "tr1": {"scale": (1 + .4 * low,) * 3},
    }, ears(20 * low), bend([a + b for a, b in zip(STRAIGHT, (-92, -2, 0, 4, 2, -8, -12))], low, PLAIN), {n: {"rotation": (0, -5.5 * drag, 0)} for n in TRUNKS})
    return holding(body, axe=go("axe", low, at=(-19, 38, 9)), bell=go("bell", low, at=(-17, 31, -3)), bowl=go("bowl", low, at=(14, 28, -6)), rope=go("rope", low, at=(20, 39, 8))), {}


def bell(t):  # 1.0 s = 20 ticks of tell, the bell strikes the plinth at 1.0
    """The bell goes up as high as the arm reaches, hangs there, and comes down on the stone."""
    up = track(t, (0, HOLDS["bell"][1]), (.7, (-14, 52, -10)), (.88, (-14, 53, -8)), (1.0, (-13, 38, -16), late), (1.35, (-14, 39, -15)), (2.1, HOLDS["bell"][1]))
    lift, hit = num(t, (0, 0), (.7, 1), (.9, 1), (1.0, 0, late)), num(t, (.95, 0), (1.0, 1), (2.2, 0))
    ring = hit * wave(t, .24)
    body = add({
        "plinth": {"position": (0, 1.5 * lift - 2.5 * hit, 0), "rotation": (-2 * lift + 3 * hit, 0, 2 * lift)}, "torso": {"rotation": (-6 * lift + 7 * hit, 9 * lift - 5 * hit, 3 * lift)},
        "head": {"rotation": (-9 * lift + 8 * hit + 1.5 * ring, 12 * lift, 2 * ring)}, "clapper": {"rotation": (40 * ring, 0, 25 * hit * wave(t, .31))},
    }, ears(22 * hit, 5 * ring), chain(TRUNKS, 0, t, 5 * hit, .5, .1, axis=2, grow=1.15))
    return holding(body, bell=dict(at=tuple(up), bend=(-1, -.5, .6), swing=(-48 * lift + 30 * ring, 0, 14 * ring)), rope=dict(swing=(8 * ring, 0, 6 * ring))), {}


def noose(t):  # .6 s = 12 ticks of tell, the rope flies at .6 and has pulled at 1.2
    """The loop goes round twice over the head, flies, and the whole weight of the idol leans back on the rope."""
    k = num(t, (0, 0), (.25, 1), (.52, 1), (.64, 0, late))
    out, pull = num(t, (.5, 0), (.64, 1, late), (.85, 1), (1.2, 0)), num(t, (.8, 0), (1.15, 1), (1.6, 1), (2.3, 0))
    whirl = 360 * num(t, (.1, 0), (.6, 2, straight))
    at = np.array(HOLDS["rope"][1]) + np.array((-2, 11, -2)) * k + np.array((-7, 2, -20)) * out + np.array((-1, -2, 7)) * pull
    body = add({
        "plinth": {"position": (0, 0, -2 * out + 3 * pull), "rotation": (3 * out - 4 * pull, 0, 2 * k)}, "torso": {"rotation": (-5 * k + 9 * out - 9 * pull, 8 * k - 14 * out + 8 * pull, -3 * k)},
        "head": {"rotation": (3 * out - 4 * pull, 9 * out, 0)}, "loop": {"scale": (max(.02, 1 - num(t, (.6, 0), (.66, 1), (1.25, 1), (1.45, 0))),) * 3},
    }, bend([-3, -4, -5, -6, -6, -5, -4], pull))
    swing = (70 * k * math.sin(math.radians(whirl)), 0, 70 * k * math.cos(math.radians(whirl))) if k > .02 else (-60 * out - 30 * pull, 0, 0)
    return holding(body, rope=dict(at=tuple(at), bend=(.8, -.7 + .6 * k, .3 * pull), swing=swing)), {}


def axe(t):  # 1.0 s = 20 ticks of tell, the blade is down at 1.0
    """Up and back over the head, a long moment, and straight down in front of the plinth."""
    at = track(t, (0, HOLDS["axe"][1]), (.6, (-13, 53, 6)), (.88, (-13, 54, 8)), (1.0, (-9, 33, -24), late), (1.55, (-9, 33, -24)), (2.3, HOLDS["axe"][1]))
    lift, hit = num(t, (0, 0), (.6, 1), (.9, 1), (1.0, 0, late)), num(t, (.9, 0), (1.0, 1, late), (1.55, 1), (2.25, 0))
    jolt = num(t, (1.0, 1), (1.4, 0)) * wave(t, .11) if t >= 1 else 0
    fist = track(t, (0, HOLDS["axe"][3]), (.6, (12, 0, 0)), (.88, (24, 0, 0)), (1.0, (-34, 0, 0), late), (1.55, (-34, 0, 0)), (2.3, HOLDS["axe"][3]))
    body = add({
        "plinth": {"position": (0, 1.2 * lift - 6 * hit + .5 * jolt, -4 * hit), "rotation": (-3 * lift + 9 * hit, 0, -1.5 * lift)}, "torso": {"rotation": (-9 * lift + 24 * hit + jolt, -8 * lift + 10 * hit, 0)},
        "head": {"rotation": (-6 * lift - 8 * hit + 2 * jolt, 6 * lift, 0)},
    }, ears(24 * hit), bend([-8, -4, -6, -10, -12, -8, -6], hit), {"blade": {"rotation": (0, -90 * num(t, (.1, 0), (.55, 1), (1.6, 1), (2.2, 0)), 0)}})
    return holding(body, axe=dict(at=tuple(at), bend=(-1, -.4 + .5 * lift, .5), fist=tuple(fist)), bowl=go("bowl", max(lift, hit), at=(15, 29, -6)), rope=go("rope", hit, swing=(-10, 0, 0)), bell=go("bell", max(lift, hit), at=(-18, 32, 0))), {}


def drop(t):  # 1.2 s = 24 ticks of tell, the plinth hits the ground at 1.2
    """The arms push it up as high as they can. They tremble. They let go."""
    up = num(t, (0, 0), (.7, 1), (1.02, 1.06), (1.2, 0, late))
    down = num(t, (1.02, 0), (1.2, 1, late), (2.0, 1), (2.75, 0))
    shake = num(t, (.5, 0), (1.0, 1), (1.05, 0)) * wave(t, .08)
    jolt = num(t, (1.2, 1), (1.7, 0)) * wave(t, .14) if t >= 1.2 else 0
    body = add({
        "plinth": {"position": (.4 * shake, 8.5 * up - 8 * down + .8 * abs(jolt), 0), "rotation": (jolt, 0, 1.2 * shake + 1.5 * jolt)}, "torso": {"rotation": (-4 * up + 8 * down * (t < 2.2) + 2 * jolt, 0, 0)},
        "head": {"rotation": (-6 * up + 10 * down + 4 * jolt, 0, 0)},
    }, ears(-10 * up + 26 * down), bend([-6, -4, -6, -10, -12, -8, -6], down), {f"{n}f": {"rotation": (10 * up - 14 * down, 0, 0)} for n in LIMBS})
    hands = {n: put(n, -4 * up + 3.5 * down, 0, 0, pitch=6 * down) for n in LIMBS}
    return holding(body, axe=go("axe", down, at=(-22, 35, 0)), bell=go("bell", down, at=(-19, 31, -9), swing=(14 * jolt, 0, 10 * jolt)), bowl=go("bowl", down, at=(14, 24, -11)), rope=go("rope", down, at=(22, 37, 1), swing=(12 * jolt, 0, 10 * jolt))), hands


WIDE = dict(axe=dict(at=(-22, 47, 2), fist=(0, 0, 6)), rope=dict(at=(22, 48, 2)), bell=dict(at=(-21, 34, -9)), bowl=dict(at=(20, 31, -10)))


def opened(k, t=0.0):
    """All four arms wide, the head up, the third eye open; the hands of the halo stretch."""
    body = add({
        "plinth": {"position": (0, 4 * k + .5 * wave(t, 4), 0), "rotation": (-2 * k, 0, .8 * wave(t, 4, .2))}, "torso": {"rotation": (-5 * k + .8 * wave(t, 2), 0, 0)}, "head": {"rotation": (-7 * k + 1.2 * wave(t, 2, .2), 0, wave(t, 4))},
        "halo": {"scale": (1 + .22 * k,) * 3, "position": (0, 2.5 * k, 0)},
        **{f"h{i}f": {"rotation": (-24 * k, 0, 0)} for i in range(9)}, **{f"h{i}t": {"rotation": (-34 * k, 0, 0)} for i in range(9)},
    }, ears(26 * k, 3 * wave(t, 2, .1)), lids(k + .05 * wave(t, .5) * k), bend([-22, -8, -8, -14, -18, -16, -12], k), chain(TRUNKS, 0, t, 2.2 * k, 4, .1, axis=2, grow=1.2))
    out = {n: go(n, k, **d) for n, d in WIDE.items()}
    out["bell"]["swing"], out["rope"]["swing"] = (4 * wave(t, 2), 0, 4 * wave(t, 4)), (4 * wave(t, 2, .2), 0, 5 * wave(t, 4, .1))
    return holding(body, **out), {n: put(n, -1.5 * k) for n in LIMBS}


def gate(t):  # 1.5 s = 30 ticks: the eye is open from .9 on
    """First everything sinks together, then it opens."""
    shut = num(t, (0, 0), (.45, 1), (.75, 0))
    body, hands = opened(num(t, (.45, 0), (.95, 1.12, fast), (1.45, 1)))
    grind = num(t, (.35, 0), (.5, 1), (.9, 0)) * wave(t, .07)
    return add(body, {"plinth": {"position": (.3 * grind, -4 * shut, 0)}, "torso": {"rotation": (10 * shut, 0, 0)}, "head": {"rotation": (16 * shut, 0, 1.5 * grind)}, "lid_up": {"position": (.25 * grind, 0, 0)}}), hands


def kneel(t):  # 4 s = 80 ticks: the seals are broken and it is on its knees
    """The front arms give way. The eye shuts. It hangs in its own shoulders until it finds the ground again."""
    k = num(t, (0, 0), (.18, .35), (.42, 1.08, late), (.6, 1), (3.3, 1), (3.95, 0))
    gasp = num(t, (.6, 0), (1, 1), (3.2, 1), (3.5, 0)) * wave(t, .8)
    jolt = num(t, (0, 1), (.4, .6), (.9, 0)) * wave(t, .1)
    body = add({
        "plinth": {"position": (.4 * jolt, -7.5 * k + .4 * gasp, -4 * k), "rotation": (15 * k, 0, 3 * k + jolt)}, "torso": {"rotation": (17 * k + 1.8 * gasp, 0, -4 * k)},
        "head": {"rotation": (12 * k + 3 * gasp + 2 * jolt, 7 * k, -8 * k)}, "halo": {"rotation": (9 * k, 0, 0), "position": (0, -2 * k, 0)},
        **{f"h{i}f": {"rotation": (34 * k, 0, 0)} for i in range(9)}, **{f"h{i}t": {"rotation": (30 * k, 0, 0)} for i in range(9)},
    }, ears(-14 * k, 4 * gasp), lids(num(t, (0, 1), (.35, .15), (.5, .3), (.7, 0))), bend([-14, 2, -4, -16, -20, -18, -10], k))
    hands = {n: put(n, dx * k, dy * k, dz * k, yaw=yaw * k) for n, (dx, dy, dz, yaw) in SPRAWL.items()}
    return holding(body, axe=go("axe", k, at=(-20, 28, -8), fist=(0, -40, 0)), bell=go("bell", k, at=(-18, 26, -10), swing=(6 * gasp, 0, 0)), bowl=go("bowl", k, at=(16, 25, -9)),
                   rope=go("rope", k, at=(21, 30, -6), swing=(6 * gasp, 0, 0))), hands


def flinch(t):  # .8 s
    """Stone does not stagger far: it rings."""
    k = num(t, (0, 0), (.07, 1, fast), (.75, 0))
    ring = k * wave(t, .13)
    body = add({"plinth": {"position": (0, -1.5 * k, 2.5 * k), "rotation": (-4 * k, 0, 1.5 * ring)}, "torso": {"rotation": (-7 * k, 0, 2 * ring)}, "head": {"rotation": (-9 * k, 0, 5 * ring)}}, ears(-10 * k, 8 * ring), bend([-8, -6, -4, -4, -4, -4, -4], k))
    return holding(body, bell=dict(swing=(20 * ring, 0, 16 * ring)), rope=dict(swing=(16 * ring, 0, 16 * ring))), {}


def rise(t):  # 3.2 s = 64 ticks
    """The halo first, then the face, then eight hands that find the edge of the ground and push."""
    y = num(t, (0, -76), (.4, -70), (1.9, -15), (2.25, -14), (2.9, 1.2), (3.15, 0))
    shake = num(t, (0, 1), (1.9, 1), (2.9, 0)) * wave(t, .1)
    grip = num(t, (1.8, 0), (2.2, 1), (2.9, 1), (3.1, 0))
    body = add({"plinth": {"position": (.5 * shake, y, 0), "rotation": (3 * grip, 0, 1.2 * shake)}, "torso": {"rotation": (num(t, (0, 14), (2.2, 10), (3.1, 0)), 0, 0)}, "head": {"rotation": (num(t, (0, 22), (2.3, 16), (3.1, 0)), 0, 0)}},
               ears(num(t, (0, -26), (2.4, -20), (3.1, 0))), bend(COIL, num(t, (0, .8), (2.2, .6), (3.0, 0))), {f"{n}f": {"rotation": (16 * grip, 0, 0)} for n in LIMBS})
    return holding(body, axe=go("axe", num(t, (0, 1), (2.2, 1), (3.1, 0)), at=(-14, 46, 4)), rope=go("rope", num(t, (0, 1), (2.2, 1), (3.1, 0)), at=(14, 46, 4)),
                   bell=go("bell", num(t, (0, 1), (2.4, 1), (3.1, 0)), at=(-13, 32, -8)), bowl=go("bowl", num(t, (0, 1), (2.4, 1), (3.1, 0)), at=(11, 27, -9))), {}


def sink(t):  # 2.6 s = 52 ticks
    """It lets itself down as slowly as it came. The hands go last."""
    y = num(t, (0, 0), (.5, -4), (2.5, -78, late))
    k = num(t, (0, 0), (.8, 1))
    body = add({"plinth": {"position": (.35 * wave(t, .1), y, 0), "rotation": (3 * k, 0, 0)}, "torso": {"rotation": (12 * k, 0, 0)}, "head": {"rotation": (22 * k, 0, 0)}}, ears(-24 * k), bend(COIL, .8 * k))
    return holding(body, axe=go("axe", k, at=(-14, 46, 4)), rope=go("rope", k, at=(14, 46, 4)), bell=go("bell", k, at=(-13, 32, -8)), bowl=go("bowl", k, at=(11, 27, -9))), {}


def die(t):
    """Only a moment of stillness: then the ruin (jjk:ganesha_ruin) stands in its place."""
    return holding({"root": {"scale": (num(t, (0, 1), (.12, 1), (.14, 0), (1, 0)),) * 3}}), {}


FALL = ("a1_l", "a3_r", "a2_l", "a4_r", "a1_r", "a3_l", "a2_r", "a4_l")  # the order in which the arms let go


def ruin(t):  # 5.2 s: arms .4 to 2.1, the plinth drops at 2.3, the idol splits at 2.5, all down by 3.6, gone into the ground at 5.1
    """What is left of it. The arms let go one by one, the plinth drops, the idol splits, and then there is only dust."""
    body, hands, lean = {}, {}, np.zeros(3)
    for i, limb in enumerate(FALL):
        u = num(t, (.4 + .24 * i, 0), (.75 + .24 * i, 1, late))
        side, front = (1 if limb.endswith("l") else -1), {"1": -1, "2": -.4, "3": .4, "4": 1}[limb[1]]
        hands[limb] = dict(at=tuple(np.array(K.stance(limb)["at"]) + np.array((9, -.6, 5 * front)) * u), hand=(0, K.stance(limb)["hand"][1] + 25 * u, 20 * u), bend=tuple(np.array(K.stance(limb)["bend"]) * (1, 1 - .9 * u, 1)))
        body[limb + "f"] = {"rotation": (-20 * u, 0, 0)}
        lean += np.array((-4.5 * front, 0, 4.5 * side)) * u * num(t, (0, 1), (2.15, 1), (2.32, .15, late))
    lost = sum(num(t, (.4 + .24 * i, 0), (.75 + .24 * i, 1, late)) for i in range(8)) / 8
    fall = num(t, (2.12, 0), (2.32, 1, late))
    jolt = num(t, (2.32, 1), (2.8, 0)) * wave(t, .13) if t > 2.32 else 0
    split, drop_ = num(t, (2.45, 0), (2.7, .16), (3.35, 1, late)), num(t, (2.55, 0), (3.05, 1, late))
    back = num(t, (2.5, 0), (3.25, 1, late))
    gone = num(t, (3.9, 0), (5.1, 1, late))
    tremble = num(t, (0, 1), (2.1, .4), (2.3, 0)) * wave(t, .09)
    lie = -8 * fall - 3.5 * lost * (1 - fall)
    body = add(body, {
        "root": {"position": (0, -26 * gone, 0)},
        "plinth": {"position": (.4 * tremble, lie + .8 * abs(jolt), 0), "rotation": tuple(lean + np.array((jolt, 0, 1.5 * jolt)))},
        "torso": {"rotation": (4 * lost + 3 * jolt, 0, 0)},
        "half_l": {"rotation": (9 * split, -12 * split, 66 * split), "position": (3 * split, -2 * split, 0)}, "half_r": {"rotation": (-6 * split, 16 * split, -72 * split), "position": (-3 * split, -2 * split, 0)},
        "head": {"rotation": (10 * lost + 48 * drop_, 14 * drop_, -20 * drop_), "position": (0, -25 * drop_, -15 * drop_)},
        "halo": {"rotation": (-86 * back, 0, 25 * back), "position": (0, -34 * back, 13 * back)},
        "tusk2": {"rotation": (0, 26 * drop_, 0), "position": (3 * drop_, -5 * drop_, -3 * drop_)}, "chip": {"position": (3 * fall, -2 * fall, 5 * fall)},
        **{f"h{i}f": {"rotation": (45 * num(t, (.3 + .15 * i, 0), (.8 + .15 * i, 1)), 0, 0)} for i in range(9)},
    }, ears(-20 * lost + 24 * drop_), bend([4, -2, -2, 4, 14, 20, 20], lost), bend([-10, -10, -8, -4, 0, 0, 0], drop_))
    limp = max(lost * .6, split)
    return holding(body, axe=go("axe", limp, at=(-22, 28, -4), fist=(0, -30, 0)), bell=go("bell", limp, at=(-17, 23, -8)), bowl=go("bowl", limp, at=(17, 23, -9), swing=(0, 0, 50 * split)), rope=go("rope", limp, at=(22, 28, -3))), hands


def drift():
    """What never stops, whatever else it does: the ring turns, its hands open and close, the cloth hangs in a wind that is not there."""
    bones = {"halo": {"rotation": [0, 0, "variable.t * 5.0"]}}
    for i in range(9):
        bones[f"h{i}f"] = {"rotation": [f"math.sin(variable.t * {31 + i * 4 % 7}.0 + {i * 83 % 360}.0) * 13.0 + 3.0", 0, 0]}
        bones[f"h{i}t"] = {"rotation": [f"math.sin(variable.t * {31 + i * 4 % 7}.0 + {(i * 83 - 35) % 360}.0) * 19.0 + 4.0", 0, 0]}
    for i in range(1, 9):
        axis = 2 if i in (4, 5, 6) else 0
        for part, size, lag in (("", 4.0, 0), ("b", 8.0, 50)):
            r = [0, 0, 0]
            r[axis] = f"math.sin(variable.t * {58 + i * 7 % 11}.0 + {(i * 67 - lag) % 360}.0) * {size} + math.sin(variable.walk * 360.0 + {(i * 45 - lag) % 360}.0) * {size + 3} * variable.gait"
            bones[f"cl{i}{part}"] = {"rotation": r}
    return {"loop": True, "bones": bones}


def animations(rig):
    clips = {
        "idle": rig.bake(idle, 6, 20, True), "walk": rig.bake(walk, 1, 32, True), "brace": rig.bake(brace, 1.5, 30, HOLD), "charge": rig.bake(charge, .36, 60, True), "stuck": rig.bake(stuck, 2, 24, HOLD),
        "sweep": rig.bake(sweep, 2.2, 30, HOLD), "bell": rig.bake(bell, 2.2, 30, HOLD), "noose": rig.bake(noose, 2.4, 30, HOLD), "axe": rig.bake(axe, 2.4, 30, HOLD), "drop": rig.bake(drop, 2.8, 30, HOLD),
        "gate": rig.bake(gate, 1.5, 30, HOLD), "open": rig.bake(lambda t: opened(1, t), 4, 20, True), "kneel": rig.bake(kneel, 4, 20, HOLD), "flinch": rig.bake(flinch, .8, 30, HOLD),
        "rise": rig.bake(rise, 3.2, 20, HOLD), "sink": rig.bake(sink, 2.6, 20, HOLD), "die": rig.bake(die, 1, 50, HOLD), "ruin": rig.bake(ruin, 5.2, 30, HOLD), "drift": drift(),
    }
    clips["walk"]["anim_time_update"] = "variable.walk"
    clips["idle"]["anim_time_update"] = "variable.t"
    yaw, pitch = "math.clamp(query.target_y_rotation, -50.0, 50.0)", "math.clamp(query.target_x_rotation, -30.0, 30.0)"
    clips["look"] = {"loop": True, "bones": {  # it turns its head to you as slowly as a door
        "torso": {"rotation": [0, f"{yaw} * 0.2", 0]}, "head": {"rotation": [f"{pitch} * 0.7", f"{yaw} * 0.6", 0]}, "tr1": {"rotation": [f"{pitch} * -0.4", 0, f"{yaw} * -0.1"]}, "tr2": {"rotation": [0, 0, f"{yaw} * -0.1"]},
    }}
    clips["hurt"] = {"loop": True, "bones": {
        "torso": {"rotation": ["variable.hit * -2.0", 0, "math.sin(variable.hit * 540.0) * 1.2"]}, "head": {"rotation": ["variable.hit * -5.0", 0, "math.sin(variable.hit * 720.0) * 3.0"]},
        "ear_l": {"rotation": [0, "variable.hit * -12.0", 0]}, "ear_r": {"rotation": [0, "variable.hit * 12.0", 0]},
    }}
    return clips


# ---------------------------------------------------------------- the great hand

def turned(t=0.0):
    """Turned over: the stump points at the sky, the palm lies on the ground with the fingers spread."""
    body = {"arm": {"rotation": (180, 0, 0), "position": (0, -.5, 0)}, "palm": {"rotation": (-84, 0, 0), "position": (0, -2, 0)}, "rag": {"rotation": (180, 0, 0), "position": (0, 0, 0)}, "t1": {"rotation": (-12, 0, -14)}, "t2": {"rotation": (-20, 0, -20)}}
    for i in range(4):
        body[f"f{i}"] = {"rotation": (-10 - i * 3, 0, (1.5 - i) * 7)}
        body[f"g{i}"] = {"rotation": (-14, 0, 0)}
    return body


def hand_clips(rig):
    def up(t):  # 1.2 s: it breaks through, stops, and pushes on
        y = num(t, (0, -62), (.35, -36, fast), (.5, -35), (1.05, 1.5), (1.2, 0))
        shake = num(t, (0, 1), (1, .5), (1.2, 0)) * wave(t, .09)
        curl = num(t, (0, 1), (.9, 1), (1.2, 0))
        return {"root": {"position": (.4 * shake, y, 0), "rotation": (0, 0, 1.5 * shake)}, **{f"f{i}": {"rotation": (30 * curl, 0, 0)} for i in range(4)}, **{f"g{i}": {"rotation": (45 * curl, 0, 0)} for i in range(4)}}, {}

    def fall(t):  # the palm is on the ground at .4 s = 8 ticks
        size = num(t, (0, .2), (.12, 1))
        y = num(t, (0, 118), (.14, 112), (.4, 0, late))
        squash = num(t, (.38, 0), (.44, 1), (.7, 0))
        return {"root": {"position": (0, y, 0), "scale": (size * (1 + .1 * squash), size * (1 - .12 * squash), size * (1 + .1 * squash))}, "arm": {"rotation": (0, 0, 3 * squash)}}, {}

    def down(t):  # 1.2 s
        return {"root": {"position": (.3 * wave(t, .09), num(t, (0, 0), (.25, -3), (1.2, -66, late)), 0)}}, {}

    clips = {"rise": rig.bake(up, 1.2, 30, HOLD), "fall": rig.bake(fall, .8, 40, HOLD), "sink": rig.bake(down, 1.2, 24, HOLD), "turned": rig.bake(lambda t: (turned(), {}), 1, 2, True)}
    grasp = {"palm": {"rotation": ["math.sin(variable.t * 41.0) * 5.0", "math.sin(variable.t * 29.0) * 7.0", "math.sin(variable.t * 23.0) * 4.0"]}, "rag": {"rotation": ["math.sin(variable.t * 63.0) * 6.0", 0, 0]}}
    for i in range(4):  # one finger after the other closes on nothing
        grasp[f"f{i}"] = {"rotation": [f"math.sin(variable.t * 67.0 - {i * 40}.0) * 13.0 + 6.0", 0, 0]}
        grasp[f"g{i}"] = {"rotation": [f"math.sin(variable.t * 67.0 - {i * 40 + 30}.0) * 20.0 + 10.0", 0, 0]}
    clips["grasp"] = {"loop": True, "bones": grasp}
    return clips


# ---------------------------------------------------------------- the seal

def seal_clips(rig):
    def up(t):  # 1.0 s
        y = num(t, (0, -20), (.75, 1), (1, 0))
        shut = num(t, (0, 1), (.7, 1), (1, 0))
        return {"root": {"position": (.25 * wave(t, .09) * shut, y, 0)}, **{f"f{i}": {"rotation": (12 * shut, 0, 0)} for i in range(5)}, **{f"g{i}": {"rotation": (30 * shut, 0, 0)} for i in range(5)}}, {}

    def down(t):  # .9 s
        return {"root": {"position": (.25 * wave(t, .09), num(t, (0, 0), (.9, -22, late)), 0)}, **{f"g{i}": {"rotation": (30 * num(t, (0, 0), (.3, 1)), 0, 0)} for i in range(5)}}, {}

    def burst(t):  # the hand springs open, the eye goes out
        k = num(t, (0, 0), (.12, 1, fast))
        return {"eye": {"scale": (max(.02, 1 + .5 * num(t, (0, 0), (.06, 1), (.16, -2))),) * 3}, "root": {"position": (0, -16 * num(t, (.35, 0), (.95, 1, late)), 0)},
                **{f"f{i}": {"rotation": (-46 * k, 0, 0)} for i in range(5)}, **{f"g{i}": {"rotation": (-50 * k, 0, 0)} for i in range(5)}}, {}

    clips = {"rise": rig.bake(up, 1, 30, HOLD), "sink": rig.bake(down, .9, 24, HOLD), "die": rig.bake(burst, 1, 40, HOLD)}
    clips["idle"] = {"loop": True, "bones": {
        "eye": {"rotation": ["math.sin(variable.t * 83.0) * 9.0", "math.sin(variable.t * 37.0) * 30.0 + math.sin(variable.t * 211.0) * 5.0", 0], "scale": "1.0 + math.sin(variable.t * 190.0) * 0.035 - variable.hit * 0.25"},
        "stem": {"rotation": ["variable.hit * -9.0", 0, "math.sin(variable.hit * 540.0) * 8.0"]},
        **{f"f{i}": {"rotation": [f"math.sin(variable.t * 110.0 + {i * 71}.0) * 4.0 + variable.hit * 14.0", 0, 0]} for i in range(5)}, **{f"g{i}": {"rotation": [f"math.sin(variable.t * 110.0 + {i * 71 - 30}.0) * 7.0 + variable.hit * 16.0", 0, 0]} for i in range(5)},
    }}
    return clips


def main():
    creature_kit.SLACK = {"rotation": .7, "position": .07, "scale": .01}  # heavy, slow moves: half the keys do
    K.save(animations(K.rig()))
    H.save(hand_clips(H.rig()))
    E.save(seal_clips(E.rig()))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Draws and rigs the Latchkey (jjk:latchkey): a crooked little house on four long arms. Texture, geometry and every animation come from this one file.

Original art. The grain is made of sums over the pixel's own place (`dice`), so a clean rerun gives the same bytes. How the kit works is written in creature_kit.py.
Run:  python3 dev/tools/make_latchkey.py

The house is a face: two windows are the eyes (curtain = eyelid, hood = brow, a small shadow behind the glass = pupil), the door is the mouth, the doormat the tongue.
Everything stands on `body`; `house` is the ground floor, `upper` the upstairs (the head), `roof` sits on it like a hat. The arms hang on `body`, so hands stay planted when the house leans.
"""
import math

import numpy as np

from creature_kit import HOLD, RAMPS, Creature, add, fast, flip, late, mix, over, painted, ramp, scaled, smooth, stamp, step, stone, track, unit, wave

ramp("paper", "αβγδεζ", "#211f1a #38352b #55503f #746d55 #938b6d #afa688")  # wallpaper and pyjama stripes
ramp("skin", "ηθικλμ", "#2b2129 #493b45 #6a5762 #8a7580 #a8949b #c2b2b3")
ramp("trim", "τυφχψω", "#2a2824 #48453d #69655a #8b8675 #a9a491 #c5c0ad")  # what is left of white paint
ramp("brass", "νξοπρσ", "#26231a #423c27 #635a37 #857a4a #a5985f #c0b47c")

STANCE = {  # written for the left side: wrist, direction of the upper arm, side the second elbow bends to, hand (pitch, yaw outwards, roll)
    "arm": dict(at=(22, 1, -15), up=(0.6, 0.78, -0.2), bend=(1, 0.35, -0.2), hand=(0, 16, 0)),
    "leg": dict(at=(21, 1, 15), up=(0.62, 0.76, 0.22), bend=(1, 0.35, 0.25), hand=(0, 128, 0)),
}
LIMBS = {f"{k}_{s}": ((f"{k}_{s}1", f"{k}_{s}2", f"{k}_{s}3", f"hand_{s}" if k == "arm" else f"foot_{s}"), (14, 14, 13), v) for k in ("arm", "leg") for s, v in (("l", 1), ("r", -1))}
K = Creature("latchkey", sheet=(256, 256), bounds=(18, 7, (0, 2.5, 0)), limbs=LIMBS, stances=STANCE)
stance = K.stance
ALL = ("arm_l", "arm_r", "leg_l", "leg_r")

# ================================================================ painting


def dice(*keys):
    """0..1 out of whole numbers: the same numbers give the same answer, always."""
    n = 0x9E3779B1
    for k in keys:
        n = ((n ^ (int(k) + 0x7F4A7C15)) * 0x85EBCA6B) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 0xC2B2AE35) & 0xFFFFFFFF
        n ^= n >> 16
    return n / 0x100000000


class Px:
    """A face while it is painted: every pixel has a ramp and a tone (0 dark .. 5 light); letters laid over it win."""

    def __init__(self, w, h, ramp, tone=3.0):
        self.w, self.h = w, h
        self.ramp = [[ramp] * w for _ in range(h)]
        self.tone = np.full((h, w), float(tone))
        self.letter = [[None] * w for _ in range(h)]

    def lay(self, rows, at=(0, 0)):
        for y, line in enumerate(rows.split() if isinstance(rows, str) else rows):
            for x, c in enumerate(line):
                if c != "_" and 0 <= x + at[0] < self.w and 0 <= y + at[1] < self.h:
                    self.letter[y + at[1]][x + at[0]] = c
        return self

    def cut(self, x, y, w, h):
        return self.lay(["." * w] * h, (x, y))

    def done(self):
        tone = lambda x, y: RAMPS[self.ramp[y][x]][0][max(0, min(5, int(math.floor(self.tone[y, x] + 0.5))))]
        return stamp(["".join(self.letter[y][x] or tone(x, y) for x in range(self.w)) for y in range(self.h)])


def boards(seed, tone=3.0, sag=0.0, rise=0.0, top=-1.2, low=-0.8, bare=3, holes=(), post=True):
    """Weathered clapboards, three rows each, the lowest in its own shadow; seams, nails, grain, flaked paint, a corner post at both ends."""
    def paint(w, h):
        px, rows = Px(w, h, "olive", tone), np.zeros((h, w), int)
        mid = (w - 1) / 2
        for x in range(w):
            bend = sag * (1 - ((x - mid) / max(1, mid)) ** 2) + rise * x / w
            for y in range(h):
                n, r = divmod(math.floor(y + 60 - bend + 0.5), 3)
                rows[y, x] = r
                seam = int(dice(seed, n, 1) * (w + 4)) - 2
                v = tone + (0.9, 0.0, -1.9)[r] + (dice(seed, n) - 0.5) * 1.3
                v -= 1.5 * (r < 2 and x == seam) + 0.9 * (r == 1 and abs(x - seam) == 2) + 0.7 * (r == 1 and dice(seed, n, x // 3, 2) < 0.3)
                px.tone[y, x] = v + top * max(0, 1 - y / 3) + low * max(0, 1 - (h - 1 - y) / 4)
        for k in range(bare):
            cx, cy, rx, ry = dice(seed, k, 3) * w, dice(seed, k, 4) * h, 1.6 + 2.6 * dice(seed, k, 5), 1 + 1.6 * dice(seed, k, 6)
            for y in range(h):
                for x in range(w):
                    if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 < 1 and rows[y, x] < 2:
                        px.ramp[y][x], px.tone[y, x] = "bone", 1.6 - 0.7 * rows[y, x]
        if post:
            for y in range(h):
                for x in (0, w - 1):
                    px.ramp[y][x], px.tone[y, x] = "trim", 2.3 - (dice(seed, y, x, 7) < 0.3) - 0.9 * (y < 2)
        for hole in holes:
            px.cut(*hole)
        return px.done()
    return paint


def scales(seed, tone=2.7, down=0):
    """Roof tiles like scales: four wide, three long, round at the end. `down`: where the slope goes in the picture (0 to the bottom, 1 to the right, -1 to the left)."""
    def paint(w, h):
        a, b = (h, w) if down else (w, h)
        px = Px(a, b, "flesh", tone)
        for y in range(b):
            n, r = divmod(y, 3)
            for x in range(a):
                k, c = divmod(x + 2 * (n % 2) + int(dice(seed, n) * 2), 4)
                v = tone + (dice(seed, n, k) - 0.5) * 1.6 + (-1.1, 0.4, 1.1)[r]
                if r == 2 and c in (0, 3):
                    v = 0.2 if c == 0 else v - 1.2
                elif c == 0:
                    v -= 0.7
                if dice(seed, n, k, 1) < 0.06:
                    px.ramp[y][x], v = "moss", v - 1.3
                px.tone[y, x] = 0.4 if dice(seed, n, k, 2) < 0.02 else v
        out = px.done()
        return out if not down else out.transpose(1, 0, 2) if down > 0 else out.transpose(1, 0, 2)[:, ::-1]
    return paint


def wallpaper(seed, tone=1.7, foot=3, holes=(), marks=None):
    """Dull stripes with a small flower on every second one, damp at the edges, a skirting board."""
    def paint(w, h):
        px = Px(w, h, "paper", tone)
        for y in range(h):
            for x in range(w):
                light = (x + seed) % 4 < 2
                v = tone + (0.5 if light else -0.1) + 0.9 * (light and (x + seed) % 4 == 0 and (y + 3 * ((x + seed) // 4 % 2)) % 6 == 2)
                v -= 0.9 * max(0, 1 - y / 3) + 0.8 * (dice(seed, x // 3, y // 4) < 0.18)
                px.ramp[y][x], px.tone[y, x] = "paper" if light else "flesh", v
                if y >= h - foot:
                    px.ramp[y][x], px.tone[y, x] = "bone", (1.7, 0.9, 0.4)[min(2, y - h + foot)]
        for hole in holes:
            px.cut(*hole)
        if marks:
            px.lay(*marks)
        return px.done()
    return paint


def sleeve(seed, tone=3.2):
    """Pyjamas out of the same stripes as the wallpaper, creased, darker towards the cuff."""
    def paint(w, h):
        px = Px(w, h, "paper", tone)
        for y in range(h):
            for x in range(w):
                light = (x + seed) % 2 == 0
                px.ramp[y][x] = "paper" if light else "flesh"
                px.tone[y, x] = tone + (0.7 if light else -0.4) - 0.9 * ((y + x // 2 + seed) % 6 == 0) - 0.8 * y / max(1, h - 1)
        return px.done()
    return paint


def bricks(seed, tone=2.6):
    def paint(w, h):
        px = Px(w, h, "flesh", tone)
        for y in range(h):
            n, r = divmod(y, 3)
            for x in range(w):
                k, c = divmod(x + 2 * (n % 2) + seed, 4)
                if r == 2 or c == 3:
                    px.ramp[y][x], px.tone[y, x] = "stone", 0.9
                else:
                    px.tone[y, x] = tone + (dice(seed, n, k) - 0.5) * 2 + 0.6 * (r == 0) - (y / h)
        return px.done()
    return paint


def trim(tone=2.3, seed=0):
    """Old white paint on wood: window frames, door frame, edges."""
    def paint(w, h):
        px = Px(w, h, "trim", tone)
        for y in range(h):
            for x in range(w):
                px.tone[y, x] = tone + 0.5 * (y == 0) - 0.8 * (h > 1 and y == h - 1) - 1.1 * (dice(seed, x // 2, y // 2, w) < 0.22)
        return px.done()
    return paint


def timber(tone=1.3, seed=0, every=3):
    """Dark beams with the ends of the joists."""
    def paint(w, h):
        px = Px(w, h, "bone", tone)
        for y in range(h):
            for x in range(w):
                px.tone[y, x] = tone + 0.5 * (y == 0) - 1.0 * (every and (x + seed) % every == 0) - 0.6 * (dice(seed, x, y) < 0.2)
        return px.done()
    return paint


def skin(top, bottom, at=(0, 0)):
    """Human skin that has been dead for a while: smooth, darker at the edges, a vein here and there."""
    def paint(w, h):
        px = Px(w, h, "skin", top)
        for y in range(h):
            for x in range(w):
                v = top + (bottom - top) * y / max(1, h - 1) + (0.35 if 0 < x < w - 1 else -0.3) * (w > 2)
                px.tone[y, x] = v - 0.8 * (dice(at[0] + x, (at[1] + y) // 2, 9) < 0.1)
        return px.done()
    return paint


def ring(w, h, edge, cross=False, bottom=True, tone=2.6):
    """The front of a frame: wood all round, holes where the panes are."""
    def paint(pw, ph):
        px = Px(pw, ph, "trim", tone)
        for y in range(h):
            for x in range(w):
                px.tone[y, x] = tone + 0.6 * (y == 0) + 0.3 * (x == 0) - 0.7 * (y == h - 1) - 1.1 * (dice(w, x, y) < 0.16)
        x0, y0, x1, y1 = edge, edge, w - edge, h - (edge if bottom else 0)
        for y in range(y0, y1):
            for x in range(x0, x1):
                if not cross or (x != w // 2 and y != h // 2):
                    px.cut(x, y, 1, 1)
                elif cross:
                    px.tone[y, x] = tone - 0.9
        return px.done()
    return paint


LIGHT = "reeeeeeer reeoooeer eeoooooee eoooooooe eooggoooe eogggggoe oggwwwggo oggwwwggo eogggggoe"
DOOR = "43143143 54554555 21121121 43143143 43143143 4jkkkkj3 4hHHHHh3 43143143 54545455 21121121"
DOOR_IN = "21021021 32322323 2k1k1k21 2k1k1k11 2k1k1kk1 210210k1 2j1j121k 2j1j1j21 32323233 10010010"  # somebody has counted the days
TEETH = "m.lm.m.l l..m.l.k k..l.... ........ l......k k......l ........ ...k..k. l.m.l..l m.m.ml.m"
GUEST = "p........p pp.pppp.pp .p.pppp.p. .p.pppp.p. .pp.pp.pp. ..pppppp.. ...pppp... ...pppp... ...pppp... ...pppp... ..pppppp.. ..pp..pp.. ..pp..pp.. ..pp..pp.."
CURTAIN = "323142313 343143324 343243324 233143324 343143323 343142324 343143324 454254435 k.k.k.k.k"
FLOWERS = "h........ ih.....h."


def gullet(w, h):
    """The throat behind the door: a wet ring, the room behind it."""
    rows = []
    for y in range(h):
        row = ""
        for x in range(w):
            d = math.hypot((x - 6.5) / 4.2, (y - 6.2) / 5.6) + 0.12 * (dice(x, y, 5) - 0.5)
            row += "." if d < 0.86 else "M" if d < 1.04 else "K" if d < 1.24 else "J" if d < 1.46 else "I" if d < 1.75 else "H"
        rows.append(row)
    return stamp(rows)


# ================================================================ the roof line: three rows of tiles on each side, steep above, flaring at the eaves

COURSES, _at = [], np.array((0.0, 55.0))
for _angle, _long in ((57, 9), (47, 9), (27, 10)):
    _a = math.radians(_angle)
    COURSES.append((tuple(np.round(_at, 2)), _angle, _long))
    _at = _at + np.array((math.cos(_a), -math.sin(_a))) * (_long - 1.4) - np.array((math.sin(_a), math.cos(_a))) * 0.9


def gable_half(y):
    """How far the gable wall reaches to the side at a height, so that it stays under the tiles."""
    best = 0.0
    for (px, py), angle, long in COURSES:
        a = math.radians(angle)
        n = (py - 2.2 * math.cos(a) - y) / math.sin(a)
        if 0 <= n <= long:
            best = max(best, px + n * math.cos(a) - 2.2 * math.sin(a))
    return best


def gable(seed, vent):
    def paint(w, h):
        px = boards(seed, 2.7, sag=-1, top=0, low=0, bare=2, post=False)(w, h).copy()
        if vent:
            face = Px(w, h, "bone", 2)
            face.lay("_kkk_ kihik khihk kihik _jjj_", (w // 2 - 2, h - 9))
            art, keep = face.done(), np.array([[c is not None for c in row] for row in face.letter])
            px[keep] = art[keep]
        for y in range(h):
            for x in range(w):
                if abs(x + 0.5 - w / 2) > gable_half(39 + h - 1 - y + 0.5):
                    px[y, x] = 0
        return px
    return paint


# ================================================================ the house, bone by bone

WINDOWS = (("l", 1), ("r", -1))


def build():
    K.bone("root", None, (0, 0, 0))
    K.bone("body", "root", (0, 16, 0))
    # what it tore out of the ground with it
    K["body"].cube((-6, 12, -4), (4, 3, 5), side=stone(3, 1), down=stone(1, 0), up=stone(2, 2))

    # ---- ground floor
    house = K.bone("house", "body", (0, 17, 0), (0, 0, 4))
    house.cube((-8.5, 15, -7.5), (17, 2, 15), side=timber(1.6), down=timber(0.9, 1, 4), up=timber(1.3, 2, 4))
    house.cube((-8, 17, -6.5), (16, 12, 13), north=boards(11, 2.9, sag=-1, bare=2, holes=((4, 2, 8, 10),)), south=boards(12, 2.7, sag=1.5), east=boards(13, 2.7, rise=1.6), west=boards(14, 2.7, rise=-1.6))
    marks = ("__jj__ ______ __jj__ __jj__ ______ __ii__ __jj__", (3, 2))  # how tall they were, year by year
    house.cube((-7, 17, -5.5), (14, 12, 11), north=wallpaper(1, 0.7, holes=((3, 2, 8, 10),)), south=wallpaper(0, 0.6, marks=marks), east=wallpaper(2, 0.7), west=wallpaper(3, 0.7))
    house.cube((-5, 17, -8), (10, 11, 2), north=ring(10, 11, 1, bottom=False), south=None, side=trim(2.0, 3), up=trim(2, 1))
    house.cube((-6.5, 28, -10), (13, 2, 4), north=trim(3.0, 5), side=trim(2.2, 6), up=scales(21, 2.8, 0), down=timber(0.8, 0, 0))
    house.cube((-6, 15, -11), (12, 2, 5), side=stone(4, 2, (3, 1)), up=stone(4, 3, (2, 5)), down=stone(1, 0))
    K.bone("gullet", "house", (0, 23, -4)).cube((-7, 17, -4), (14, 12, 0), north=gullet)
    K.bone("drop", "gullet", (0, 28, -3.5)).cube((-0.5, 24, -3.9), (1, 4, 1), side="K L M L", down="M")
    teeth = K.bone("teeth", "house", (0, 22, -6)).cube((-4, 17, -6.3), (8, 10, 0), north=TEETH)
    for x, y, h in ((-3.2, 24, 3), (1.6, 23, 4), (-1.8, 17, 3)):
        teeth.cube((x, y, -6.9), (1, h, 1), side=painted("bone", 5 if y > 20 else 3, 3 if y > 20 else 5), up="m", down="l")
    K.bone("chair", "house", (3.5, 17, 1.5)).cube((2, 17, 0), (3, 3, 3), side="kkk j.j i.i", up="kjk jkj kjk").cube((2, 20, 3), (3, 4, 0), south="kkk k.k kjk j.j")
    K.bone("guest", "house", (0, 16, 7), (90, 0, 0)).cube((-5, 16, 7), (10, 14, 0), north=GUEST)  # lies hidden inside the floor until somebody sits upstairs

    # the mouth: door, latchkey, doormat
    K.bone("door", "house", (4, 17, -7.5)).cube((-4, 17, -8), (8, 10, 1), north=DOOR, south=DOOR_IN, side="3 4 1 3 3 3 2 3 4 1", up="33333333", down="11111111").cube((-3, 24, -9), (1, 1, 1), all="σ")
    K.bone("cord", "door", (-2.5, 24.5, -9.2)).cube((-3, 23, -9.2), (1, 2, 0), north="k j")
    K.bone("key", "cord", (-2.5, 23, -9.3)).cube((-4, 17, -9.3), (3, 6, 0), north="πσσ σ.π ρσρ .σ. .ρσ .πρ")
    mat = dict(down=painted("mouth", 2, 1))
    K.bone("mat1", "house", (0, 17, -7)).cube((-3, 17, -11), (6, 1, 4), north="JKJJKJ", west="JKJK", east="KJKJ", down=mat["down"], up="KLJJLK LMKKML LLKKLL LMKKML")
    K.bone("mat2", "mat1", (0, 17.5, -11), (82, 0, 0)).cube((-3, 17, -15), (6, 1, 4), north="JKJJKJ", west="JKJK", east="KJKJ", down=mat["down"], up="LMKKML LLKKLL LMKKML KLKKLK")
    K.bone("mat3", "mat2", (0, 17.5, -15), (6, 0, 0)).cube((-2, 17, -18), (4, 1, 3), north=".KK.", west="JKJ", east="JKJ", down="KKKK KKKK .JJ.", up=".LL. LMML MLLM")

    # ---- upstairs, wider than what carries it
    upper = K.bone("upper", "house", (0, 29, 0), (3, 0, -9))
    holes = ((2, 3, 7, 7), (15, 3, 7, 7))
    under = lambda w, h: Px(w, h, "bone", 0.8).lay(["i" * w if y % 4 == 0 else "h" * w for y in range(h)]).cut(5, 3, 14, 11).done()
    upper.cube((-12, 29, -8.5), (24, 12, 17), north=boards(31, 3.2, sag=-1.6, bare=3, holes=holes), south=boards(32, 2.9, sag=1.5, bare=4), east=boards(33, 2.9, rise=2, bare=3), west=boards(34, 2.9, rise=-2, bare=3), down=under)
    upper.cube((-11, 29, -7.5), (22, 12, 15), north=wallpaper(1, 1.7, 1, ((1, 3, 7, 7), (14, 3, 7, 7))), south=wallpaper(0, 2.1, 1), east=wallpaper(2, 1.7, 1), west=wallpaper(3, 1.7, 1))
    for side, s in WINDOWS:
        x = lambda a, w: a if s == 1 else -a - w  # left edge of something `w` wide that starts `a` away from the middle
        win = K.bone(f"win_{side}", "upper", (s * 6.5, 34.5, -9), (0, 0, s * 4))
        win.cube((x(2, 9), 30, -9.5), (9, 9, 1), north=ring(9, 9, 1, True, tone=3.0), south=None, side=trim(1.8, 9), up=trim(2, 2), down=trim(1.2, 2))
        if s == 1:
            win.cube((x(1.5, 10), 29, -11), (10, 1, 3), all=trim(2.6, 4))
        else:  # the flower box: bags under one eye
            win.cube((x(1.5, 10), 28, -12), (10, 3, 3), side=timber(1.9, 1, 4), up=painted("mouth", 1, 0), down=timber(0.8)).cube((x(2, 9), 31, -10.6), (9, 2, 0), north=FLOWERS)
        K.bone(f"light_{side}", win.name, (s * 6.5, 34.5, -7)).cube((x(2, 9), 30, -7), (9, 9, 0), north=LIGHT if s == 1 else flip(stamp(LIGHT)))
        K.bone(f"shade_{side}", win.name, (s * 6.5, 31, -7.3)).cube((x(4, 5), 31, -7.3), (5, 5, 0), north=".ppp. ppppp .ppp. ppppp ppppp")
        K.bone(f"lid_{side}", win.name, (s * 6.5, 39, -8)).cube((x(2, 9), 30, -8), (9, 9, 0), north=CURTAIN if s == 1 else flip(stamp(CURTAIN)))
        K.bone(f"brow_{side}", win.name, (s * 6.5, 39.5, -10), (0, 0, s * 6)).cube((x(1, 11), 39, -12), (11, 2, 4), north=trim(3.4, 7 + s), side=trim(2.4, 6), up=scales(22 + s, 2.8), down=timber(0.7, 0, 0))
        hang = (0, 30, 5) if s == 1 else (4, -38, 13)  # the right one hangs on one hinge
        K.bone(f"shutter_{side}", "upper", (s * 11.2, 34.5 if s == 1 else 38, -9), hang).cube(
            (x(11, 4), 30, -9.5), (4, 9, 1), north="3443 4554 1221 3443 1221 3443 1221 4554 2332", south="1221 2332 0110 1221 0110 1221 0110 2332 1111", side=trim(1.6, 2), up="3443", down="1111")

    # ---- roof and chimney
    roof = K.bone("roof", "upper", (0, 41, 0), (-1, 0, 6.5))
    roof.cube((-12, 39, -8.3), (24, 15, 0), north=gable(41, True)).cube((-12, 39, 8.3), (24, 15, 0), south=gable(42, False))
    for i, ((px, py), angle, long) in enumerate(COURSES):
        front, deep = ((-11.5, 22), (-12.5, 23), (-12, 23))[i]
        for side, s in WINDOWS:
            fringe = lambda w, h, k=i * 2 + (s > 0): stamp(["".join("5" if (x + k) % 4 else "2" for x in range(w)), "".join("3" if (x + k) % 4 else "." for x in range(w))])
            faces = {"west" if s == 1 else "east": fringe, "east" if s == 1 else "west": painted("flesh", 1, 0)}
            K.bone(f"tile_{side}{i + 1}", "roof", (s * px, py, 0), (0, 0, s * angle)).cube(
                (px if s == 1 else -px - long, py - 2, front), (long, 2, deep), up=scales(51 + 2 * i + (s > 0), 2.9 - 0.15 * i, s), north=trim(2.9, i + s), south=trim(2.0, i), down=timber(0.7, 1, 4), **faces)
    K.bone("ridge1", "roof", (0, 54, 0), (-1.5, 0, 0)).cube((-1.5, 53.8, -14), (3, 2, 14), side=painted("flesh", 4, 2), up=scales(61, 3.4), north="343 121")
    K.bone("ridge2", "roof", (0, 54, 0), (4, 0, 0)).cube((-1.5, 53.6, 0), (3, 2, 12), side=painted("flesh", 4, 2), up=scales(62, 3.2), south="343 121")
    K.bone("chimney1", "roof", (6.5, 45, 4), (2, 0, 5)).cube((4, 43, 1.5), (5, 11, 5), side=bricks(1), up=bricks(2, 2))
    chimney = K.bone("chimney2", "chimney1", (6.5, 53, 4), (5, 0, -27)).cube((4.5, 53, 2), (4, 5, 4), side=bricks(3, 2.4))
    chimney.cube((3.5, 57, 1), (6, 2, 6), side=painted("stone", 4, 2), up="DEEEED EAAAAE EAAAAE EAAAAE EAAAAE DEEEED", down=painted("stone", 1, 1)).locator("smoke", (6.5, 59, 4))

    # ---- the porch lamp on its stalk
    K.bone("stalk1", "roof", (0, 53.5, -11), (66, 0, 5)).cube((-0.5, 53, -11.5), (1, 9, 1), side=painted("stone", 3, 2), up="C", down="B")
    K.bone("stalk2", "stalk1", (0, 61.5, -11), (80, 0, 0)).cube((-0.5, 61, -11.5), (1, 12, 1), side=painted("stone", 3, 1), up="C", down="B")
    lamp = K.bone("lamp", "stalk2", (0, 72.5, -11), (-148, 0, 0))
    lamp.cube((-2.5, 65, -13.5), (5, 6, 5), side="CDDDC B...B B...B B...B B...B ABBBA", up="CCCCC CDDDC CDEDC CDDDC CCCCC", down="ABBBA BAAAB BAAAB BAAAB ABBBA").cube((-1.5, 71, -12.5), (3, 2, 3), side="CDC BCB", up="CDC DED CDC")
    K.bone("flame", "lamp", (0, 68, -11)).cube((-1.5, 66, -12.5), (3, 4, 3), side="ogo gwg gwg ogo", up="ogo gwg ogo", down="ogo gwg ogo")

    # ---- four long arms in pyjama sleeves
    for side, s in WINDOWS:
        for kind, z in (("arm", -5), ("leg", 5)):
            x, name, k = s * 7.5, f"{kind}_{side}", (s > 0) * 2 + (z > 0)
            K.bone(f"{name}1", "body", (x, 16, z)).cube((x - 2, 2, z - 2), (4, 15, 4), side=sleeve(k), up=sleeve(k + 1, 3)).cube((x - 2.5, -0.5, z - 2.5), (5, 5, 5), side=lambda w, h, k=k: over(sleeve(k, 3.4)(w, h), "_____ _QRQ_ _RSR_ _QRQ_ β1β1β"), down=sleeve(k, 1.6), up=sleeve(k, 3.2))
            K.bone(f"{name}2", f"{name}1", (x, 2, z)).cube((x - 1.5, -12, z - 1.5), (3, 15, 3), side=skin(3, 4, (k * 5, 0)), up=skin(3, 3), down=skin(2, 2))
            K.bone(f"{name}3", f"{name}2", (x, -12, z)).cube((x - 2, -14, z - 2), (4, 4, 4), side=skin(4, 2, (k * 3, 4)), up=skin(4, 4), down=skin(2, 1)).cube((x - 1.5, -25, z - 1.5), (3, 12, 3), side=skin(3, 3, (k * 4, 2)), down=skin(2, 2))
            hand = K.bone(f"hand_{side}" if kind == "arm" else f"foot_{side}", f"{name}3", (x, -25, z))
            hand.cube((x - 2.5, -26, z - 4.5), (5, 2, 5), up="λμλμλ κλκλκ κκλκκ ικκκι ικκκι", side=skin(3, 2, (k, 3)), down=skin(3, 2, (6, 1)))
            for i, (dx, one, two) in enumerate(((-2.5, 4, 3), (-1.17, 4, 3), (0.17, 4, 3), (1.5, 3, 2))):  # from the thumb's side outwards
                fx = x + s * (dx + 0.5) - 0.5
                nail = dict(side=skin(3, 2), north="μ", down=skin(1, 1))
                if kind == "leg":
                    hand.cube((fx, -26, z - 4.5 - one - 2), (1, 1, one + 2), up=["m"] + ["λ"] * one + ["κ"], **nail)
                    continue
                K.bone(f"fin_{side}{i + 1}", hand.name, (fx + 0.5, -24.8, z - 4.4), (-16, 0, 0)).cube((fx, -25.3, z - 4.5 - one), (1, 1, one), up=["μ"] + ["κ"] * (one - 1), side=skin(3, 2, (i, 0)), down=skin(2, 2))
                K.bone(f"tip_{side}{i + 1}", f"fin_{side}{i + 1}", (fx + 0.5, -24.8, z - 4.4 - one), (30, 0, 0)).cube((fx, -25.3, z - 4.5 - one - two), (1, 1, two), up=["m", "λ", "κ"][:two], **nail)
            inner = x - s * 2.5
            thumb = K.bone(f"thumb_{side}", hand.name, (inner, -25, z - 1), (0, s * 42, 0)) if kind == "arm" else None
            (thumb or hand).cube((inner - 0.5 - (0 if thumb else s * 0.7), -26, z - 5.5), (1, 1, 5), up="m λ κ κ ι", side=skin(3, 2), north="μ", down="ι ι θ θ θ")


# ================================================================ layers: one part of the body each

STRIDE = 24  # units the body travels in one walk cycle; the client entity divides by the same number
UPRIGHT = {n: stance(n) for n in ALL}


def windows(left, right=None, lit=1.0, lit_r=None):
    """How far each curtain is open (0 drawn, 1 up) and how bright it is behind the glass (0 dark, 1 lit)."""
    out = {}
    for side, o, g in (("l", left, lit), ("r", left if right is None else right, lit if lit_r is None else lit_r)):
        o, g = float(o), float(g)
        out[f"lid_{side}"] = {"scale": (1, max(0.14, 1.04 - 0.84 * min(o, 1.08)), 1)}
        out[f"light_{side}"] = {"scale": (g, g, 1) if g > 0.05 else (0.01, 0.01, 0.01)}
        if g <= 0.05:
            out[f"shade_{side}"] = {"scale": (0.01, 0.01, 0.01)}
    return out


def flame(g):
    g = float(g)
    return {"flame": {"scale": (g, g, g) if g > 0.05 else (0.01, 0.01, 0.01)}}


def brows(sad, lift=0.0, sad_r=None, lift_r=None):
    """Outer ends down = sad, inner ends down (negative) = angry."""
    return {"brow_l": {"rotation": (0, 0, float(sad)), "position": (0, float(lift), 0)},
            "brow_r": {"rotation": (0, 0, -float(sad if sad_r is None else sad_r)), "position": (0, float(lift if lift_r is None else lift_r), 0)}}


def door(wide, jolt=0.0):
    """0 shut, 1 open against the wall."""
    return {"door": {"rotation": (0, -128 * float(wide), 0), "position": (0, 0, float(jolt))}}


def tongue(out, lift=0.0, side=0.0):
    """0 = a doormat on the step, 1 = out of the door as far as it goes."""
    out = float(out)
    return {"mat1": {"position": (0, 0.8 * out, -5 * out), "rotation": (-5 * out, side * 0.4, 0)}, "mat2": {"rotation": (-64 * out - lift, side, 0)}, "mat3": {"rotation": (-10 * out - 0.7 * lift, 1.3 * side, 0)}}


def bite(k):
    """The teeth come forward and grow."""
    k = float(k)
    return {"teeth": {"position": (0, 0, -1.6 * k), "scale": (1 + 0.05 * k, 1 + 0.05 * k, 1 + 0.8 * k)}, "gullet": {"scale": (1, 1, 1), "position": (0, 0, -0.8 * k)}}


def bristle(k, t=0.0, shake=0.0):
    """The rows of tiles stand up like hackles, the lowest most."""
    out = {}
    for side, s in WINDOWS:
        for i in range(3):
            out[f"tile_{side}{i + 1}"] = {"rotation": (0, 0, -s * (float(k) * (7 + 6 * i) + shake * (2 + i) * wave(t, 0.13 + 0.02 * i, 0.3 * i + 0.2 * s)))}
    return out


def fingers(side, curl=0.0, tips=None, spread=0.0, thumb=0.0):
    """Fingers from the thumb's side outwards: curl 0 = resting on their tips, 90 = a fist; the tips follow unless told otherwise."""
    curl = [float(curl)] * 4 if np.ndim(curl) == 0 else [float(c) for c in curl]
    tips = [c * 0.75 for c in curl] if tips is None else [float(tips)] * 4 if np.ndim(tips) == 0 else tips
    s = 1 if side == "l" else -1
    out = {f"thumb_{side}": {"rotation": (0.5 * float(thumb), s * -0.7 * float(thumb), 0)}}
    for i in range(4):
        out[f"fin_{side}{i + 1}"] = {"rotation": (curl[i], -s * float(spread) * (i - 1.5), 0)}
        out[f"tip_{side}{i + 1}"] = {"rotation": (tips[i], 0, 0)}
    return out


def dangling(t, k=1.0, lag=0.0):
    """What hangs on it and never quite stops: lamp, key, shutters."""
    return {
        "lamp": {"rotation": (5 * k * wave(t, 2, 0.1 + lag), 0, 7 * k * wave(t, 3, lag))}, "stalk1": {"rotation": (2.5 * k * wave(t, 3, 0.3), 0, 2 * k * wave(t, 6, 0.1))}, "stalk2": {"rotation": (4 * k * wave(t, 3, 0.45), 0, 0)},
        "cord": {"rotation": (0, 0, 9 * k * wave(t, 1.5, 0.2 + lag))}, "key": {"rotation": (0, 0, 14 * k * wave(t, 1.5, 0.42 + lag))},
        "shutter_l": {"rotation": (0, 4 * k * wave(t, 3, 0.7), 0)}, "shutter_r": {"rotation": (0, 0, 5 * k * wave(t, 2, 0.5))}, "drop": {"rotation": (8 * k * wave(t, 1.2), 0, 0)},
    }


def puff(k):
    """The chimney swells, then lets go."""
    k = float(k)
    return {"chimney2": {"scale": (1 + 0.16 * k, 1 - 0.1 * k, 1 + 0.16 * k)}, "chimney1": {"scale": (1 + 0.05 * k, 1 + 0.04 * k, 1 + 0.05 * k)}}


RIG = None


def grown(body, limb, at, k):
    """Wrist for a limb that is `k` times as big (its first bone is scaled): the solver works with the small one."""
    RIG.solve(body, {})
    side, s = LIMBS[limb][0][0], LIMBS[limb][2]
    x, y, z = RIG.where(side)
    return ((x + (at[0] * s - x) / k) * s, y + (at[1] - y) / k, z + (at[2] - z) / k)


# ================================================================ standing as an ordinary house

FOLDED = {  # the front hands lie one over the other before the step; the hind ones are under the floor
    "arm_l": dict(at=(3.5, 0.9, -14.5), up=(0.24, 0.05, 0.97), bend=(1, 0.02, -0.1), hand=(0, -74, 0)), "arm_r": dict(at=(2.5, 2.4, -13.4), up=(0.24, 0.05, 0.97), bend=(1, 0.04, -0.1), hand=(-6, -82, 0)),
    "leg_l": dict(at=(-3, -6, 8), up=(-0.4, -0.45, -0.8), bend=(0.2, -1, 0), hand=(0, 0, 0)), "leg_r": dict(at=(-3, -7, 6), up=(-0.4, -0.5, -0.76), bend=(0.2, -1, 0), hand=(0, 0, 0)),
}
SAT = {"body": {"position": (0, -15, 0)}, "house": {"rotation": (0, 0, -4)}, "upper": {"rotation": (-2.5, 0, 4)}, "roof": {"rotation": (1, 0, -2.5)}, "mat2": {"rotation": (-58, 0, 0)}, "mat3": {"rotation": (-24, 0, 0)}}
FLAT_FINGERS = add(fingers("l", 6, 0), fingers("r", 10, 6))


def house(t):
    """Eight seconds of an ordinary house: it breathes too slowly, one curtain is held aside for a moment, one finger gets up and lies down again."""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4)
    peep = track(t, (4.6, 0), (4.9, 0.2), (5.9, 0.2), (6.05, 0))
    tap = track(t, (2.2, 0), (2.4, -26), (2.6, 0), (2.75, -18), (2.9, 0))
    body = add(SAT, windows(peep, 0, 0), flame(0), brows(0, -0.6), FLAT_FINGERS, {"fin_r2": {"rotation": (tap, 0, 0)}}, dangling(t * 1, 0.0), {
        "house": {"scale": (1 + 0.012 * breath, 1, 1 + 0.012 * breath)}, "upper": {"rotation": (0.5 * breath, 0, 0.5 * wave(t, 8))}, "roof": {"position": (0, 0.22 * breath, 0)},
        "lamp": {"rotation": (0, 0, 3 * wave(t, 4))}, "key": {"rotation": (0, 0, 5 * wave(t, 2))}, "shutter_r": {"rotation": (0, 0, 2 * wave(t, 8, 0.3))}, "chimney2": {"scale": (1 + 0.05 * breath, 1, 1 + 0.05 * breath)},
    })
    return body, FOLDED


def wake(t):
    """2.4 s: one window, then the other; the hands unfold and plant themselves; it stands up like somebody with a bad back; last of all the lamp."""
    up = float(track(t, (0.75, 0), (1.15, 0.35), (1.3, 0.3), (1.85, 1.05), (2.1, 0.97), (2.35, 1)))
    left, right = track(t, (0.1, 0), (0.16, 1), (0.22, 0.1), (0.34, 1)), track(t, (0.62, 0), (0.68, 1), (0.76, 0), (0.86, 1))
    open_l, open_r = track(t, (0.05, 0), (0.3, 0.35), (1.3, 0.45), (1.6, 1.05), (2.2, 1)), track(t, (0.58, 0), (0.85, 0.3), (1.4, 0.4), (1.75, 1.05), (2.2, 1))
    strain = float(track(t, (0.7, 0), (0.95, 1), (1.7, 0.8), (1.95, 0)))
    shake = wave(t, 0.11) * strain
    body = add(scaled({k: v for k, v in SAT.items()}, 1 - up), windows(open_l, open_r, left, right), flame(track(t, (1.95, 0), (2.0, 1.2), (2.06, 0.2), (2.15, 1))), brows(track(t, (0, 0), (0.9, 9), (1.8, 14), (2.35, 0)), track(t, (0, -0.6), (1.7, 0.6), (2.3, 0))),
               scaled(FLAT_FINGERS, 1 - float(track(t, (0.3, 0), (0.6, 1)))), bristle(track(t, (1.2, 0), (1.5, 0.9), (1.85, 0)), t, 0.7 * strain), dangling(t, 1.4 * up), puff(track(t, (1.8, 0), (2.0, 1.2), (2.2, 0))), door(track(t, (1.55, 0), (1.75, 0.22), (2.1, 0.16), (2.2, 0))), {
        "body": {"position": (0.5 * shake, 0, 0), "rotation": (6 * strain, 0, 3 * float(track(t, (0.8, 0), (1.2, 1), (1.7, -1), (2.2, 0))))},
        "house": {"rotation": (2 * strain, 0, 1.2 * shake)}, "upper": {"rotation": (9 * strain - 7 * float(track(t, (1.7, 0), (1.95, 1), (2.35, 0))), 0, 2 * shake + 6 * float(track(t, (1.0, 0), (1.35, 1), (1.8, -0.6), (2.3, 0))))},
    })
    limbs = {}
    for n, a, b, high in (("arm_l", 0.35, 0.72, 9), ("arm_r", 0.5, 0.9, 10), ("leg_l", 0.55, 0.95, 5), ("leg_r", 0.68, 1.05, 5)):
        u = float(track(t, (a, 0), (b, 1)))
        p = mix(FOLDED[n], stance(n), u)
        lift = high * math.sin(math.pi * u)
        p["at"] = (p["at"][0] + 0.4 * lift, p["at"][1] + lift, p["at"][2])
        limbs[n] = p
    return body, limbs


# ================================================================ awake

def drum(t, at, once=0.09):
    """Four fingers tapping one after the other, twice."""
    return [-30 * max(0.0, math.sin(math.pi * (t - at - i * once) / 0.2)) * (0 < t - at - i * once < 0.2) - 30 * max(0.0, math.sin(math.pi * (t - at - 0.6 - i * once) / 0.2)) * (0 < t - at - 0.6 - i * once < 0.2) for i in range(4)]


def idle(t):
    """Six seconds on the spot: it breathes through the chimney, sways like somebody rocking a child, blinks one eye at a time, drums its fingers."""
    breath, sway = wave(t, 3), wave(t, 6)
    left = track(t, (1.2, 1), (1.27, 0), (1.4, 1), (4.7, 1), (4.78, 0.1), (4.86, 0.9), (4.94, 0), (5.1, 1))
    right = track(t, (1.42, 1), (1.5, 0), (1.66, 1), (3.3, 1), (3.5, 0.45), (4.3, 0.45), (4.42, 1))
    body = add(windows(left, right), brows(2 * wave(t, 6, 0.2), 0.25 * breath, 3 * wave(t, 6, 0.35) - 4 * float(track(t, (3.2, 0), (3.5, 1), (4.3, 1), (4.5, 0))), 0.25 * wave(t, 3, 0.1)), dangling(t), puff(0.5 + 0.5 * wave(t, 3, 0.1)), bristle(0.06 + 0.06 * wave(t, 3, 0.2)), door(0.035 + 0.035 * wave(t, 2, 0.6)), {
        "body": {"position": (0.9 * sway, 0.7 * breath - 0.5, 0), "rotation": (0, 0, 1.2 * sway)}, "house": {"rotation": (1.1 * wave(t, 3, 0.08), 0, 1.6 * wave(t, 6, 0.06)), "scale": (1 + 0.012 * breath, 1, 1 + 0.02 * breath)},
        "upper": {"rotation": (1.8 * wave(t, 3, 0.2), 2.5 * wave(t, 6, 0.3), -3 * wave(t, 6, 0.12))}, "roof": {"rotation": (0, 0, 1.6 * wave(t, 6, 0.24)), "position": (0, 0.3 * wave(t, 3, 0.25), 0)}, "mat3": {"rotation": (0, 0, 5 * wave(t, 2, 0.1))}, "mat2": {"rotation": (4 * wave(t, 3, 0.4), 0, 0)},
        "shade_l": {"position": (0.7 * wave(t, 3, 0.15), 0.2 * wave(t, 1.5), 0)}, "shade_r": {"position": (0.8 * wave(t, 6, 0.6), 0.2 * wave(t, 1.2), 0)},
    }, fingers("l", drum(t, 2.1)), fingers("r", drum(t, 4.5)))
    return body, {}


def walk(p):
    """One cycle, played by distance. Never more than one hand off the ground; each is lifted high, hangs, feels for its place and is set down fingers first."""
    limbs, extra = {}, {}
    for limb, lag in (("leg_l", 0), ("arm_l", 0.25), ("leg_r", 0.5), ("arm_r", 0.75)):
        s, q = STANCE[limb[:3]], (p + lag) % 1
        ahead, high = step(q, STRIDE, 10, 0.77)
        u = max(0.0, (q - 0.77) / 0.23)
        x, y, z = s["at"]
        droop = float(track(u, (0, 0), (0.35, -58), (0.78, 16), (1, 0)))
        limbs[limb] = dict(at=(x - 0.18 * high, y + high, z - ahead), up=(s["up"][0], s["up"][1] + 0.03 * high, s["up"][2] - 0.03 * ahead), bend=s["bend"], hand=(droop if limb[:3] == "arm" else -droop * 0.6, s["hand"][1], 0))
        if limb[:3] == "arm":
            extra.update(fingers(limb[-1], float(track(u, (0, 0), (0.3, 30), (0.75, -26), (1, 0))), spread=float(track(u, (0.4, 0), (0.8, 9), (1, 0)))))
    a = 2 * math.pi * p
    body = add(windows(1), brows(2 * math.sin(a), 0), dangling(p * 6, 1.5), puff(0.4 + 0.4 * math.sin(2 * a)), bristle(0.08 + 0.08 * math.sin(4 * a)), door(0.05 + 0.05 * math.sin(2 * a)), {
        "body": {"position": (1.5 * math.sin(a + 0.9), 0.8 * math.cos(4 * a) - 1.2, 0), "rotation": (1.4 * math.sin(4 * a + 0.6), 3 * math.cos(a), 2.6 * math.sin(a + 0.9))},
        "house": {"rotation": (1.6 * math.sin(4 * a), 0, 2 * math.sin(a + 0.4))}, "upper": {"rotation": (3 + 2 * math.sin(4 * a - 0.7), -3 * math.cos(a - 0.4), -4.5 * math.sin(a + 0.2))},
        "roof": {"rotation": (0, 0, 2.5 * math.sin(a - 0.4)), "position": (0, 0.3 + 0.3 * math.cos(4 * a - 1), 0)}, "mat2": {"rotation": (9 * math.sin(4 * a), 0, 0)}, "mat3": {"rotation": (8 * math.sin(4 * a - 1), 0, 8 * math.sin(2 * a))},
    }, extra)
    return body, limbs


# ================================================================ attacks

NEAR, MIDDLE, FAR = 27, 54, 80  # where the slam lands, in units before it; the client mixes the three by `jjk:far`


def slam(s, far):
    """An arm grows, stands over the roof and comes down flat. Lands at 1.0 s (tick 20), lies there until 1.5 s, is home at 2.1 s."""
    arm, other, side = ("arm_l", "arm_r", "l") if s == 1 else ("arm_r", "arm_l", "r")
    big = max(1.45, (far - 5) / 40.5)

    def pose(t):
        wind = float(track(t, (0, 0), (0.45, 1, fast), (0.84, 1.12), (0.98, 0, late)))
        hit = float(track(t, (0.86, 0), (1.0, 1, late), (1.5, 0.9), (2.0, 0)))
        jolt = float(track(t, (0.98, 0), (1.03, 1, fast), (1.3, 0)))
        shake = wave(t, 0.09) * float(track(t, (0.45, 0), (0.8, 1), (0.9, 0)))
        k = float(track(t, (0, 1), (0.5, 1.3), (0.84, 1.5), (1.0, big), (1.5, big), (2.1, 1)))
        body = add(windows(track(t, (0, 1), (0.3, 1.08), (0.98, 1.08), (1.03, 0.2), (1.2, 1)), track(t, (0, 1), (0.35, 1.08), (0.98, 1.08), (1.04, 0), (1.25, 1))), brows(-13 * wind - 6 * hit, 0.5 * wind), dangling(t, 1 + 2 * jolt), bristle(0.7 * wind + 0.5 * jolt), door(0.12 * wind + 0.2 * jolt), {
            "body": {"position": (-3 * s * wind + 1.5 * s * hit, 2.4 * wind - 5 * hit, 3.4 * wind - 5 * hit), "rotation": (-7 * wind + 9 * hit, -5 * s * wind + 6 * s * hit, -7 * s * wind + 5 * s * hit)},
            "house": {"rotation": (-3 * wind + 3 * hit, 0, -2 * s * wind)}, "upper": {"rotation": (-7 * wind + 9 * hit + 4 * jolt, 4 * s * wind, -6 * s * wind + 5 * s * hit)}, "roof": {"rotation": (-3 * wind + 4 * jolt, 0, -4 * s * wind), "position": (0, 2.2 * jolt, 0)},
            f"{arm}1": {"scale": (k, k, k)},
        }, fingers(side, track(t, (0, 0), (0.3, 20), (0.6, -14), (0.92, -10), (1.0, 14), (1.5, 14), (2.0, 0)), tips=track(t, (0, 0), (0.5, -18), (0.92, -24), (1.0, -28), (1.5, -20), (2.0, 0)), spread=9 * wind + 8 * hit))
        r = stance(arm)
        at = track(t, (0, r["at"]), (0.16, (21, 15, -12)), (0.45, (15, 56, -4), fast), (0.84, (13, 60, 2)), (0.92, (9, 50, -0.45 * far)), (1.0, (1.5, big, -far), late), (1.5, (1.5, big, -far)), (1.75, (10, 14, -0.62 * far)), (2.1, r["at"]))
        at = np.array(at) + (0.7 * shake, 0, 0)
        up = track(t, (0, r["up"]), (0.45, (0.42, 0.9, 0.05)), (0.84, (0.4, 0.9, 0.2)), (0.94, (0.3, 0.75, -0.6)), (1.0, (0.1, 0.3, -1)), (1.5, (0.1, 0.3, -1)), (1.8, (0.45, 0.8, -0.5)), (2.1, r["up"]))
        hand = track(t, (0, r["hand"]), (0.16, (-40, 10, 0)), (0.45, (62, 0, 0)), (0.84, (84, 0, 0)), (0.93, (40, 0, 0)), (1.0, (0, 0, 0)), (1.5, (0, 0, 0)), (1.72, (-45, 0, 0)), (2.1, r["hand"]))
        return body, {arm: dict(at=grown(body, arm, at, k), up=up, bend=track(t, (0, r["bend"]), (0.4, (1, 0.3, 0.6)), (0.9, (0.8, 1, 0.3)), (1.6, (0.8, 1, 0.3)), (2.1, r["bend"])), hand=hand)}

    return pose


REACH = 128  # the whole lane: eight blocks


def arm_out(body, at, k, thick=1.3, hand=1.5):
    """The left arm lies straight along the ground and is `k` times as long: scales for the arm and against it for the hand, and where the solver has to aim."""
    RIG.solve(body, {})
    x, y, z = RIG.where("arm_l1")
    way = unit(np.array(at) - (x, y, z))
    small = np.array((x, y, z)) + way * 40.9
    return {"arm_l1": {"scale": (thick, k, thick)}, "hand_l": {"scale": (hand / thick, hand / thick, hand / k)}}, dict(at=tuple(small), up=tuple(way), bend=(0.2, 1, 0), hand=(0, 0, 0))


def out_long(body, at):
    RIG.solve(body, {})
    return float(np.linalg.norm(np.array(at) - RIG.where("arm_l1")) / 40.9)


CROUCH = {"body": {"position": (0, -9, 4), "rotation": (7, 0, 0)}, "house": {"rotation": (3, 0, 0)}, "upper": {"rotation": (6, 0, 4)}}


def reach(t):
    """It crouches, an arm lies down and walks its fingers forward; at 1.0 s (tick 20) it is eight blocks long. Lies there until 1.5 s, is dragged home by 2.4 s."""
    low = float(track(t, (0, 0), (0.4, 1), (1.6, 1), (2.3, 0)))
    go = float(track(t, (0.84, 0), (1.0, 1, late), (1.5, 1), (2.15, 0)))
    pull = float(track(t, (0.6, 0), (0.86, 1), (0.96, 0, late)))
    jolt = float(track(t, (0.96, 0), (1.02, 1, fast), (1.3, 0)))
    body = add(scaled(CROUCH, low), windows(track(t, (0, 1), (0.4, 0.55), (0.85, 0.55), (0.98, 1.08), (1.4, 1)), track(t, (0, 1), (0.5, 0.5), (0.85, 0.5), (0.98, 1.08), (1.5, 1))), brows(8 * low - 22 * go, 0.4 * go), dangling(t, 1 + 1.5 * jolt), bristle(0.5 * go + 0.4 * jolt), door(0.1 * low + 0.3 * go), {
        "body": {"position": (1.5 * pull, 0, 5 * pull - 3 * go), "rotation": (-4 * pull + 3 * jolt, 0, 4 * low)}, "upper": {"rotation": (4 * jolt, 0, 0)}, "roof": {"position": (0, 1.2 * jolt, 0)},
    })
    r = stance("arm_l")
    if 0.84 < t < 2.15:
        target = np.array((9.0, 1.4, -24.0)) * (1 - go) + np.array((0.5, 1.5, -REACH)) * go
        scales_, limb = arm_out(body, target, max(1.0, out_long(body, target)), 1 + 0.3 * go, 1 + 0.5 * go)
        blend = float(track(t, (0.84, 0), (0.9, 1), (1.95, 1), (2.15, 0)))
        rest = dict(at=(11, 1.2, -19), up=(0.62, 0.5, 0.1), bend=(1, 0.5, 0), hand=(0, 0, 0))
        limb = mix(rest, limb, blend)
        return add(body, scales_, fingers("l", -10 * go + 8, -12 * go, 8 * go)), {"arm_l": limb}
    creep = float(track(t, (0.1, 0), (0.45, 1, smooth), (0.84, 1), (2.15, 1), (2.4, 0)))
    rest = dict(at=(11, 1.2 + 5 * math.sin(math.pi * min(1, max(0, (t - 0.1) / 0.35))) * (t < 0.45), -19), up=(0.62, 0.5, 0.1), bend=(1, 0.5, 0), hand=(0, 0, 0))
    return add(body, fingers("l", drum(t, 0.42, 0.05) if t < 1 else 0)), {"arm_l": mix(r, rest, creep)}


def swallow(t):
    """The hand closes, the arm comes home in 0.4 s, whoever it holds goes in, the door shuts at 0.5 s and the house gulps."""
    go = float(track(t, (0, 1), (0.08, 1), (0.42, 0)))
    gape = float(track(t, (0, 0.3), (0.1, 1, fast), (0.42, 1), (0.52, 0, late)))
    gulp = float(track(t, (0.5, 0), (0.62, 1, fast), (0.85, -0.3), (1.05, 0.4), (1.2, 0)))
    low = float(track(t, (0, 1), (0.42, 1), (1.0, 0.3), (1.2, 0.35)))
    body = add(scaled(CROUCH, low), windows(track(t, (0, 1.08), (0.5, 1.08), (0.56, 0), (0.9, 0), (1.05, 1)), track(t, (0, 1.08), (0.5, 1.08), (0.57, 0), (0.95, 0), (1.12, 1))), brows(-14 * gape + 8 * float(track(t, (0.55, 0), (0.9, 1))), 0), dangling(t, 2), bristle(0.6 * gape + 0.5 * max(0, gulp)), door(gape), bite(gape), scaled(tongue(1, 8 * wave(t, 0.2)), gape), {
        "body": {"position": (0, 0, -4 * gape), "rotation": (5 * gape - 6 * gulp, 0, 0)}, "house": {"scale": (1 + 0.14 * gulp, 1 - 0.08 * gulp, 1 + 0.14 * gulp)}, "upper": {"rotation": (-8 * gape - 9 * gulp, 0, 0)}, "roof": {"position": (0, 2.4 * max(0, gulp), 0)},
    })
    if t < 0.42:
        target = np.array((4.0, 6.0, -20.0)) * (1 - go) + np.array((0.5, 1.5, -REACH)) * go
        scales_, limb = arm_out(body, target, max(1.0, out_long(body, target)), 1 + 0.3 * go, 1 + 0.5 * go)
        return add(body, scales_, fingers("l", 62 * float(track(t, (0, 0), (0.07, 1))), 50 * float(track(t, (0, 0), (0.07, 1))))), {"arm_l": limb}
    u = float(track(t, (0.42, 0), (0.8, 1)))
    from_ = dict(at=(6, 8, -20), up=(0.5, 0.3, -0.8), bend=(1, 0.5, 0), hand=(0, -20, 0))
    return add(body, fingers("l", 40 * (1 - u))), {"arm_l": mix(from_, stance("arm_l"), u)}


INSIDE = add({  # the lamps move to the back wall and the guest stands up in front of them
    "light_l": {"position": (-1, 0, 13.4), "scale": (1.5, 1.35, 1)}, "light_r": {"position": (1, 0, 13.4), "scale": (1.5, 1.35, 1)}, "shade_l": {"scale": (0.01, 0.01, 0.01)}, "shade_r": {"scale": (0.01, 0.01, 0.01)},
    "lid_l": {"scale": (1, 0.16, 1)}, "lid_r": {"scale": (1, 0.16, 1)},
})


def full(t):
    """Two seconds with somebody inside: the walls bulge, the door is hammered from within, a small shadow beats against the light. Moves nothing below the ground floor."""
    beat = lambda at: float(track(t, (at, 0), (at + 0.05, 1, fast), (at + 0.2, 0)))
    knock = beat(0.3) + beat(0.55) + beat(1.3) + beat(1.7)
    body = add(INSIDE, brows(5 + 3 * wave(t, 2), 0.3, 9 + 2 * wave(t, 2, 0.3), 0.3), dangling(t, 1.6), puff(0.5 + 0.5 * wave(t, 1)), door(0.0, -0.7 * knock), bristle(0.15 * knock), {
        "house": {"scale": (1.05 + 0.03 * wave(t, 1) + 0.03 * knock, 1 - 0.02 * knock, 1.05 + 0.03 * wave(t, 1, 0.3) + 0.03 * knock), "rotation": (0, 0, 2.5 * wave(t, 0.4) * (0.4 + 0.6 * knock))},
        "upper": {"rotation": (2 * wave(t, 1, 0.2), 0, -3 * wave(t, 0.4, 0.2) * (0.3 + 0.7 * knock))}, "roof": {"position": (0, 0.9 * knock, 0)},
        "guest": {"rotation": (-90, 0, 9 * wave(t, 0.4, 0.1)), "position": (float(track(t, (0, 6.4), (0.8, 6.4), (1.05, -6.4), (1.75, -6.4), (2, 6.4))) + 0.5 * wave(t, 0.2), 9.5 + 0.8 * knock, -1.6)},
    })
    return body, {}


HOLDS = dict(at=(3, 24, -15.5), up=(0.75, 0.1, -0.65), bend=(1, -0.2, -0.3), hand=(35, -158, 0))  # one hand keeps the door shut


def heavy(t):
    """Standing with a full belly: low, broad, one hand on the door."""
    b = wave(t, 1.5)
    return add({"body": {"position": (0, -3.5 + 0.7 * b, 1), "rotation": (3, 0, 0)}}, fingers("r", 30)), {"arm_r": dict(HOLDS, at=(3, 24 + 0.5 * b, -15.5))}


def trudge(p):
    """The same on the move: three hands walk, short and low."""
    limbs = {"arm_r": HOLDS}
    for limb, lag in (("leg_l", 0), ("arm_l", 0.33), ("leg_r", 0.66)):
        s = STANCE[limb[:3]]
        ahead, high = step((p + lag) % 1, STRIDE, 4, 0.7)
        x, y, z = s["at"]
        limbs[limb] = dict(at=(x + 1, y + high, z - ahead), up=(s["up"][0], s["up"][1], s["up"][2] - 0.03 * ahead), bend=s["bend"], hand=(-4 * high, s["hand"][1], 0))
    a = 2 * math.pi * p
    return add({"body": {"position": (1.6 * math.sin(a), -3.5 + 0.9 * math.cos(3 * a), 1), "rotation": (3 + 1.5 * math.sin(3 * a), 3 * math.cos(a), 4 * math.sin(a))}}, fingers("r", 30)), limbs


DAZED = {"body": {"position": (1, -6, 2), "rotation": (4, 0, 5)}, "house": {"rotation": (2, 0, 2)}, "upper": {"rotation": (6, -6, 6)}, "roof": {"rotation": (3, 9, 10), "position": (-1, 1, 0)}}


def spit(t):
    """It heaves (0.1 s, tick 2: out they go) and is dazed for two seconds: roof askew, curtains at half height, the tongue out, the lamp going round."""
    draw = float(track(t, (0, 1), (0.08, 0, late)))
    heave = float(track(t, (0, 0), (0.1, 1, late), (0.4, 0.5), (0.7, 0)))
    daze = float(track(t, (0.4, 0), (0.75, 1), (2.1, 1), (2.45, 0)))
    body = add(scaled(DAZED, daze), windows(track(t, (0, 0.3), (0.08, 1.08), (0.6, 0.45), (1.2, 0.3), (1.5, 0.55), (2.1, 0.4), (2.4, 1)), track(t, (0, 0.2), (0.08, 1.08), (0.7, 0.7), (1.4, 0.75), (1.7, 0.4), (2.1, 0.7), (2.4, 1))),
               brows(14 * daze - 6 * draw, 0.6 * daze, 4 * daze, 1.2 * daze), dangling(t, 1), bristle(0.9 * heave), door(track(t, (0, 0), (0.08, 1, late), (0.8, 0.8), (1.5, 0.62), (2.1, 0.55), (2.35, 0))), bite(heave), scaled(tongue(1, 10 * wave(t, 0.7)), float(track(t, (0, 0), (0.12, 1, fast), (0.6, 0.55), (2.1, 0.5), (2.4, 0)))), {
        "body": {"position": (0, 2 * draw - 3 * heave, 5 * draw - 8 * heave), "rotation": (-10 * draw + 16 * heave, 0, 3 * daze * wave(t, 1.1))}, "house": {"scale": (1 + 0.12 * draw, 1 - 0.06 * draw, 1 + 0.12 * draw)}, "upper": {"rotation": (-12 * draw + 14 * heave, 0, 4 * daze * wave(t, 1.1, 0.2))},
        "roof": {"position": (0, 3 * heave, 0)}, "lamp": {"rotation": (24 * daze * wave(t, 0.8), 0, 24 * daze * wave(t, 0.8, 0.25))},
    }, fingers("l", -8 * daze), fingers("r", -6 * daze))
    return body, {}


def curfew(t):
    """Three seconds: curtains down, shutters to, the lamp out; then it swings like a bell. Tolls at 0.9, 1.7 and 2.5 s (ticks 18, 34, 50)."""
    shut = float(track(t, (0.1, 0), (0.7, 1)))
    swing = float(track(t, (0.55, 0), (0.75, -0.7), (0.9, 1, late), (1.3, -0.35), (1.55, -1), (1.7, 1, late), (2.1, -0.35), (2.35, -1), (2.5, 1, late), (2.9, 0)))
    hum = wave(t, 0.06) * float(track(t, (0.9, 0), (0.92, 1), (1.4, 0.1), (1.7, 0), (1.72, 1), (2.2, 0.1), (2.5, 0), (2.52, 1), (3, 0)))
    body = add(windows(1 - shut, float(track(t, (0.25, 1), (0.85, 0))), track(t, (0.6, 1), (0.75, 0)), track(t, (0.75, 1), (0.88, 0))), flame(track(t, (0.75, 1), (0.9, 0))), brows(10 * shut, -1.2 * shut), {
        "body": {"position": (4 * swing, -1.5 * shut, 0), "rotation": (0, 0, 5 * swing)}, "house": {"rotation": (0, 0, 6 * swing + 0.5 * hum)}, "upper": {"rotation": (4 * shut, 0, 5 * swing - 0.9 * hum)}, "roof": {"rotation": (0, 0, 3 * swing), "position": (0, 0.35 * hum, 0)},
        "shutter_l": {"rotation": (0, 0, 0), "scale": (1, 1, 1)}, "lamp": {"rotation": (0, 0, -34 * swing)}, "stalk1": {"rotation": (0, 0, -8 * swing)}, "cord": {"rotation": (0, 0, -20 * swing)}, "key": {"rotation": (0, 0, -16 * swing)}, "chimney2": {"rotation": (0, 0, 7 * swing)}, "mat3": {"rotation": (0, 0, -10 * swing)},
    })
    return body, {}


DARK = add(windows(0, 0, 0), flame(0))


def knock(t):
    """Dark. One hand comes round and raps on its own door at 0.5, 0.9 and 1.3 s (ticks 10, 18, 26). Then the lights go on."""
    rap = sum(float(track(t, (a - 0.13, 0), (a, 1, late), (a + 0.16, 0))) for a in (0.5, 0.9, 1.3))
    jolt = sum(float(track(t, (a, 0), (a + 0.03, 1, fast), (a + 0.16, 0))) for a in (0.5, 0.9, 1.3))
    here = float(track(t, (0.05, 0), (0.36, 1), (1.5, 1), (1.8, 0)))
    on = track(t, (1.5, 0), (1.55, 1), (1.6, 0.2), (1.68, 1))
    body = add(windows(track(t, (1.45, 0), (1.62, 1.08)), track(t, (1.52, 0), (1.7, 1.08)), on, track(t, (1.58, 0), (1.63, 1), (1.7, 0.4), (1.76, 1))), flame(track(t, (1.6, 0), (1.7, 1))), brows(9 * here - 16 * float(track(t, (1.45, 0), (1.7, 1))), -0.8 * here), dangling(t, 0.5 + jolt), door(0, 0.5 * jolt), {
        "body": {"position": (1.5 * here, -1 * here, 0.5 * jolt), "rotation": (2 * here, 0, 3 * here)}, "house": {"rotation": (-1.5 * jolt, 0, 0)}, "upper": {"rotation": (4 * here, -7 * here, 9 * here)}, "roof": {"position": (0, 0.5 * jolt, 0)},
    }, fingers("r", 88 * here, 84 * here, 0, 40 * here))
    fist = dict(at=(5, 22.5, -21.5 + 6.2 * rap), up=(0.72, 0.36, -0.6), bend=(1, 0.1, -0.5), hand=(10 - 24 * rap, -168, 0))
    p = mix(stance("arm_r"), fist, here)
    arch = 9 * math.sin(math.pi * here) * (t < 0.4 or t > 1.5)
    p["at"] = (p["at"][0] + 0.5 * arch, p["at"][1] + 0.5 * arch, p["at"][2] - 0.6 * arch)
    return body, {"arm_r": p}


COILED = {"body": {"position": (0, -4, 9), "rotation": (-9, 0, 0)}, "house": {"rotation": (-4, 0, 0)}, "upper": {"rotation": (-8, 0, 0)}}


def lunge(t):
    """The door swings open, everything draws back; springs at 1.0 s (tick 20), the door snaps at 1.2 s; then it stands there panting, wide open, until 2.2 s."""
    coil = float(track(t, (0, 0), (0.45, 1), (0.86, 1.15), (1.0, 0, late)))
    leap = float(track(t, (0.9, 0), (1.02, 1, late), (1.25, 0.9), (1.6, 0.1), (1.8, 0)))
    pant = float(track(t, (1.45, 0), (1.65, 1), (2.05, 1), (2.25, 0)))
    snap = track(t, (0, 0), (0.14, 0.2), (0.4, 0.85, fast), (0.86, 1.02), (1.15, 1.02), (1.24, 0.1, late), (1.32, 0.35), (1.6, 0.6), (2.05, 0.55), (2.2, 0))
    shake = wave(t, 0.085) * float(track(t, (0.35, 0), (0.7, 1), (0.95, 0)))
    body = add(scaled(COILED, coil), windows(1.08, 1.08), brows(-17 * coil - 14 * leap + 9 * pant, 0.8 * coil), dangling(t, 1.6), bristle(0.9 * coil + 0.8 * leap, t, 0.6 * abs(shake)), door(snap), bite(coil + leap), tongue(float(track(t, (0.2, 0), (0.6, 0.7), (0.95, 0.5), (1.05, 1.1), (1.2, 1), (1.3, 0.6), (2.0, 0.5), (2.2, 0))), 14 * wave(t, 0.4) * coil + 24 * leap, 9 * wave(t, 0.7)), {
        "body": {"position": (0.5 * shake, 1.5 * leap - 2.5 * pant + 0.8 * pant * wave(t, 0.4), -13 * leap), "rotation": (17 * leap + 3 * pant, 0, 1.2 * shake)}, "house": {"rotation": (6 * leap, 0, 0), "scale": (1 + 0.04 * pant * wave(t, 0.4), 1, 1 + 0.05 * pant * wave(t, 0.4))}, "upper": {"rotation": (-13 * leap + 5 * pant * wave(t, 0.4, 0.2), 0, 2 * shake)},
        "gullet": {"scale": (1, 1, 1)}, "roof": {"position": (0, 1.8 * leap, 0), "rotation": (-6 * leap, 0, 0)},
    }, fingers("l", 14 * coil), fingers("r", 14 * coil))
    limbs = {}
    for n in ALL:
        s = stance(n)
        fore = n[:3] == "arm"
        x, y, z = s["at"]
        wide = dict(s, at=(x - 2, y, z - (3 if fore else -2)))
        fly = dict(s, at=(x - 1, y + (5 if fore else 0), z - (11 if fore else 5)), hand=(18 if fore else 0, s["hand"][1], 0))
        limbs[n] = mix(mix(s, wide, coil), fly, leap)
    return body, limbs


def door_hit(t):
    """The door slams on its own tongue (0.06 s). It hops, holds its mouth, squints, shakes; two seconds."""
    hurt = float(track(t, (0, 0), (0.08, 1, fast), (1.6, 1), (2.0, 0)))
    back = float(track(t, (0, 0), (0.1, 1, fast), (0.5, 0.3), (0.9, 0)))
    hop = max(0.0, math.sin(math.pi * (t - 0.12) / 0.26)) * (0.12 < t < 0.38) + 0.6 * max(0.0, math.sin(math.pi * (t - 0.42) / 0.22)) * (0.42 < t < 0.64)
    throb = wave(t, 0.24) * float(track(t, (0.1, 0), (0.3, 1), (1.3, 0.6), (1.8, 0)))
    body = add(windows(track(t, (0, 1.08), (0.07, 0, fast), (0.5, 0.12), (1.4, 0.35), (2.0, 1)), track(t, (0, 1.08), (0.07, 0, fast), (0.8, 0.05), (1.5, 0.5), (2.0, 1))), brows(17 * hurt, 1.0 * hurt), dangling(t, 1 + 2 * back), bristle(1.1 * back + 0.25 * hurt, t, throb), door(track(t, (0, 0.95), (0.06, 0.1, late), (1.5, 0.12), (1.85, 0.2), (2.0, 0))), {
        "body": {"position": (0, 5 * hop - 3 * hurt, 7 * back), "rotation": (-9 * back + 5 * hurt, 0, 4 * throb)}, "house": {"rotation": (3 * hurt, 0, 2 * throb)}, "upper": {"rotation": (10 * hurt - 16 * back, 9 * throb, -5 * throb)}, "roof": {"position": (0, 4 * back, 0), "rotation": (-8 * back, 0, 3 * throb)},
        "mat1": {"position": (0, 0.8 * hurt, -5 * hurt)}, "mat2": {"rotation": (-30 * hurt + 10 * throb, 0, 0), "scale": (1 + 0.25 * hurt, 1 + 0.6 * hurt, 1 + 0.1 * hurt)}, "mat3": {"rotation": (24 * throb, 0, 0), "scale": (1.1, 1.2, 1)},
    }, fingers("l", 25 * hurt), fingers("r", 25 * hurt))
    k = float(track(t, (0.15, 0), (0.42, 1), (1.45, 1), (1.85, 0)))
    limbs = {}
    for n in ("arm_l", "arm_r"):
        hold = dict(at=(6.5, 19 + 0.8 * throb, -17), up=(0.75, 0.25, -0.6), bend=(1, -0.1, -0.4), hand=(30, -140, 20))
        limbs[n] = mix(stance(n), hold, k)
    return body, limbs


def cough(t):
    """The chimney swells and coughs three times: 0.55, 0.8 and 1.05 s (ticks 11, 16, 21)."""
    draw = float(track(t, (0, 0), (0.45, 1), (0.55, 0, late)))
    hack = sum(float(track(t, (a - 0.03, 0), (a + 0.03, 1, fast), (a + 0.2, 0))) for a in (0.55, 0.8, 1.05))
    body = add(windows(track(t, (0, 1), (0.4, 0.3), (0.52, 0), (1.2, 0), (1.45, 1))), brows(12 * float(track(t, (0, 0), (0.4, 1), (1.2, 1), (1.5, 0))), 0.5), dangling(t, 1 + hack), bristle(0.4 * draw + 0.8 * hack), door(0.18 * hack), {
        "body": {"position": (0, 1.5 * draw - 3 * hack, 2 * draw - 1.5 * hack), "rotation": (-5 * draw + 8 * hack, 0, 0)}, "house": {"scale": (1 + 0.08 * draw - 0.04 * hack, 1, 1 + 0.08 * draw - 0.04 * hack)}, "upper": {"rotation": (-9 * draw + 13 * hack, 0, 5 * draw)}, "roof": {"position": (0, 2.4 * hack, 0), "rotation": (5 * hack, 0, 0)},
        "chimney1": {"scale": (1 + 0.22 * draw, 1 - 0.08 * draw + 0.05 * hack, 1 + 0.22 * draw)}, "chimney2": {"scale": (1 + 0.42 * draw - 0.12 * hack, 1 - 0.12 * draw + 0.32 * hack, 1 + 0.42 * draw - 0.12 * hack), "rotation": (0, 0, 20 * hack)},
    })
    return body, {}


def stagger(t):
    """A Black Flash close by: the whole house rings, the roof jumps, one hand loses its place."""
    k = float(track(t, (0, 0), (0.08, 1, fast), (0.42, 0.7), (0.8, 0)))
    shake = wave(t, 0.085) * float(track(t, (0.04, 0), (0.1, 1), (0.65, 0)))
    body = add(windows(track(t, (0, 1), (0.06, 0.05, fast), (0.4, 0.1), (0.62, 1.08), (0.8, 1)), track(t, (0, 1), (0.05, 0), (0.5, 0), (0.7, 1)), track(t, (0, 1), (0.05, 0.3), (0.12, 1), (0.18, 0.4), (0.26, 1)), track(t, (0, 1), (0.08, 0.2), (0.2, 1), (0.28, 0.3), (0.36, 1))), brows(16 * k, 1.4 * k), dangling(t, 1 + 3 * k), bristle(1.2 * k, t, 1.5 * abs(shake)), door(0.45 * k), scaled(tongue(0.6), k), {
        "body": {"position": (-3 * k + 0.6 * shake, -3 * k, 6 * k), "rotation": (-8 * k, 5 * k, -10 * k + 2 * shake)}, "house": {"rotation": (-3 * k, 0, -4 * k + shake)}, "upper": {"rotation": (-10 * k, 8 * k, 13 * k + 3 * shake)}, "roof": {"rotation": (-8 * k, 10 * k, -9 * k), "position": (0, 4 * k, 0)},
    }, fingers("l", -14 * k, spread=8 * k))
    return body, {"arm_l": mix(stance("arm_l"), dict(at=(19, 16, -16), up=(0.7, 0.7, -0.1), bend=(1, 0.2, 0), hand=(48, 10, 0)), k)}


# ================================================================ keeping itself tidy

def shutter(t):
    """2.4 s: the right hand sets the crooked shutter straight, pats it twice, takes the hand away. It holds for a moment, then drops again."""
    k = float(track(t, (0.05, 0), (0.55, 1), (1.45, 1), (1.95, 0)))
    pat = max(0.0, math.sin(math.pi * (t - 0.95) / 0.16)) * (0.95 < t < 1.11) + max(0.0, math.sin(math.pi * (t - 1.2) / 0.16)) * (1.2 < t < 1.36)
    straight = float(track(t, (0.55, 0), (0.85, 1), (2.0, 1), (2.12, -0.25, late), (2.24, 0.1), (2.36, 0)))
    body = add(windows(track(t, (0, 1), (0.5, 0.7), (1.9, 0.8), (2.1, 1.08), (2.3, 1)), track(t, (0, 1), (0.5, 0.6), (1.9, 0.7), (2.05, 0.2), (2.3, 1))), brows(5 * k, 0), dangling(t), {
        "body": {"position": (1.5 * k, 0, 0), "rotation": (0, 0, 2 * k)}, "upper": {"rotation": (2 * k, 5 * k, -6 * k)}, "shutter_r": {"rotation": (-4 * straight, 8 * straight + 5 * pat, -13 * straight)},
    }, fingers("r", 12 * k, 10 * k, 4 * k))
    p = mix(stance("arm_r"), dict(at=(19, 30, -20 + 2.5 * pat), up=(0.8, 0.5, -0.3), bend=(1, 0.2, -0.3), hand=(58, -118, 0)), k)
    p["at"] = (p["at"][0] + 4 * math.sin(math.pi * k), p["at"][1], p["at"][2])
    return body, {"arm_r": p}


def polite(t):
    """2.2 s: the door has come open again; a hand closes it without a sound and pats it."""
    ajar = float(track(t, (0, 0), (0.5, 0.42), (0.95, 0.46), (1.45, 0.0)))
    k = float(track(t, (0.35, 0), (0.9, 1), (1.65, 1), (2.1, 0)))
    pat = max(0.0, math.sin(math.pi * (t - 1.5) / 0.18)) * (1.5 < t < 1.68)
    body = add(windows(track(t, (0, 1), (0.9, 0.75), (1.6, 0.6), (2.1, 1))), brows(7 * k, 0.3 * k), dangling(t), door(ajar), {"upper": {"rotation": (7 * k, 0, 4 * k)}, "body": {"rotation": (2 * k, 0, 0)}}, fingers("r", 8 * k))
    push = float(track(t, (0.95, 0), (1.45, 1)))
    hold = dict(at=(9 - 4.5 * push, 22, -25 + 6.5 * push - 1.5 * pat), up=(0.78, 0.3, -0.6), bend=(1, 0.1, -0.4), hand=(48, -150, 0))
    return body, {"arm_r": mix(stance("arm_r"), hold, k)}


def wipe(t):
    """2.4 s: it wipes its left hand on its own doormat, thoroughly."""
    k = float(track(t, (0.05, 0), (0.45, 1), (1.85, 1), (2.3, 0)))
    rub = wave(t, 0.36) * float(track(t, (0.4, 0), (0.55, 1), (1.7, 1), (1.85, 0)))
    body = add(windows(track(t, (0, 1), (0.5, 0.6), (1.8, 0.6), (2.2, 1))), brows(6 * k, 0), dangling(t, 1.2), scaled(tongue(0.25), k), {
        "body": {"position": (-1.5 * k, -1 * k, 0), "rotation": (3 * k, 0, -2 * k)}, "upper": {"rotation": (9 * k, 3 * rub, -3 * k)}, "mat2": {"rotation": (-20 * k + 5 * rub, 0, 0)}, "mat1": {"position": (0.5 * rub, 0, -0.5 * rub)},
    }, fingers("l", -6 * k))
    p = mix(stance("arm_l"), dict(at=(3 + 2.2 * rub, 19.6, -13.5), up=(0.78, 0.45, -0.45), bend=(1, 0.2, -0.3), hand=(-4, 0, 0)), k)
    p["at"] = (p["at"][0] + 3 * math.sin(math.pi * k), p["at"][1] + 4 * math.sin(math.pi * k), p["at"][2] - 4 * math.sin(math.pi * k))
    return body, {"arm_l": p}


# ================================================================ leaving

def fade(t):
    """Three seconds: it sits down with its hands folded, the lights go out one by one, an old shed is left, then only dust."""
    down = float(track(t, (0, 0), (0.75, 1.03), (0.9, 1)))
    sink = float(track(t, (2.1, 0), (2.95, 1, late)))
    body = add(scaled(SAT, down), windows(track(t, (0.4, 1), (1.0, 0)), track(t, (0.8, 1), (1.4, 0)), track(t, (0.95, 1), (1.05, 0)), track(t, (1.35, 1), (1.45, 0))), flame(track(t, (1.6, 1), (1.66, 0.3), (1.72, 0.8), (1.8, 0))), brows(9 * down, -0.6 * down), scaled(FLAT_FINGERS, down), dangling(t, 1 - 0.9 * down), {
        "root": {"scale": (1 + 0.1 * sink, 1 - 0.97 * sink, 1 + 0.1 * sink)}, "upper": {"rotation": (7 * sink, 0, 14 * sink)}, "roof": {"rotation": (6 * sink, 0, -16 * sink)}, "body": {"position": (0.35 * wave(t, 0.12) * (sink > 0) * (1 - sink), 0, 0)},
    }, bristle(-0.5 * sink))
    limbs = {}
    for n in ALL:
        p = mix(stance(n), FOLDED[n], min(1.0, down))
        lift = 5 * math.sin(math.pi * min(1.0, down)) * (n[:3] == "arm")
        p["at"] = (p["at"][0], p["at"][1] + lift, p["at"][2])
        limbs[n] = p
    return body, limbs


HEAP = {  # everything that was upright lies on top of everything else
    "body": {"position": (0, -14.5, 0)}, "house": {"rotation": (0, 6, 5), "scale": (1.12, 0.32, 1.12)}, "upper": {"rotation": (10, -14, 11), "position": (2, -1, -1), "scale": (0.98, 0.3, 0.98)}, "roof": {"rotation": (-8, 19, -10), "position": (-3, -2, 1), "scale": (0.94, 1.6, 0.94)},
    "tile_l1": {"rotation": (0, 0, -30)}, "tile_r1": {"rotation": (0, 0, 34)}, "tile_l2": {"rotation": (0, 0, -22)}, "tile_r2": {"rotation": (0, 0, 26)}, "tile_l3": {"rotation": (0, 0, -8)}, "tile_r3": {"rotation": (0, 0, 10)},
    "chimney1": {"rotation": (12, 0, 40)}, "chimney2": {"rotation": (0, 0, -30)}, "stalk1": {"rotation": (24, 0, 0)}, "door": {"rotation": (0, -60, 0)},
}
CURLED = {
    "arm_l": dict(at=(13, 1, -17), up=(0.9, 0.25, -0.2), bend=(0.6, 0.6, -0.3), hand=(0, -50, 30)), "arm_r": dict(at=(15, 1, -13), up=(0.9, 0.3, 0.1), bend=(0.6, 0.6, -0.3), hand=(0, -40, 60)),
    "leg_l": dict(at=(15, 1, 12), up=(0.9, 0.3, 0.1), bend=(0.6, 0.6, 0.3), hand=(0, 60, 40)), "leg_r": dict(at=(13, 1, 16), up=(0.9, 0.25, 0.2), bend=(0.6, 0.6, 0.3), hand=(0, 80, 30)),
}


def die(t):
    """One second: a last look up, the lights go one by one, the walls give, the roof lies down on the heap and the hands turn over."""
    gasp = float(track(t, (0, 0), (0.12, 1, fast), (0.34, 0)))
    k = float(track(t, (0.24, 0), (0.66, 1, late), (0.74, 0.95), (0.84, 1)))
    dust = float(track(t, (0.8, 0), (1.0, 1)))
    shake = wave(t, 0.07) * float(track(t, (0.05, 0), (0.2, 1), (0.6, 0)))
    body = add(windows(track(t, (0, 1.08), (0.3, 0.6), (0.6, 0.5)), track(t, (0, 1.08), (0.35, 0.6), (0.6, 0.4)), track(t, (0.14, 1), (0.2, 0)), track(t, (0.32, 1), (0.38, 0))), flame(track(t, (0.48, 1), (0.55, 0))), brows(18 * gasp + 10 * k, 1.5 * gasp), scaled(HEAP, k), door(0.7 * gasp), bristle(0.8 * gasp - 0.2 * k, t, abs(shake)), {
        "root": {"scale": (1 + 0.04 * dust, 1 - 0.45 * dust, 1 + 0.04 * dust)}, "body": {"position": (0.6 * shake, 2.5 * gasp, 0), "rotation": (-7 * gasp, 0, 4 * shake)}, "upper": {"rotation": (-14 * gasp, 0, 0)}, "roof": {"position": (0, 3 * gasp, 0)},
    }, fingers("l", 40 * k, 50 * k), fingers("r", 46 * k, 40 * k))
    return body, {n: mix(stance(n), CURLED[n], k) for n in ALL}


def animations(rig):
    global RIG
    RIG = rig
    clips = {
        "house": rig.bake(house, 8, 8, True), "wake": rig.bake(wake, 2.4, 25, HOLD), "idle": rig.bake(idle, 6, 16, True), "walk": rig.bake(walk, 1, 32, True),
        "reach": rig.bake(reach, 2.4, 25, HOLD), "swallow": rig.bake(swallow, 1.2, 25, HOLD), "full": rig.bake(full, 2, 20, True), "heavy": rig.bake(heavy, 1.5, 12, True), "trudge": rig.bake(trudge, 1, 24, True), "spit": rig.bake(spit, 2.5, 20, HOLD),
        "curfew": rig.bake(curfew, 3, 20, HOLD), "knock": rig.bake(knock, 1.9, 25, HOLD), "lunge": rig.bake(lunge, 2.25, 25, HOLD), "door_hit": rig.bake(door_hit, 2, 25, HOLD), "cough": rig.bake(cough, 1.5, 25, HOLD), "stagger": rig.bake(stagger, 0.8, 25, HOLD),
        "shutter": rig.bake(shutter, 2.4, 20, HOLD), "polite": rig.bake(polite, 2.2, 20, HOLD), "wipe": rig.bake(wipe, 2.4, 20, HOLD), "fade": rig.bake(fade, 3, 16, HOLD), "die": rig.bake(die, 1, 25, HOLD),
    }
    for side, s in WINDOWS:
        for name, far in (("near", NEAR), ("middle", MIDDLE), ("far", FAR)):
            clips[f"slam_{side}_{name}"] = rig.bake(slam(s, far), 2.1, 20, HOLD)
    clips["walk"]["anim_time_update"] = clips["trudge"]["anim_time_update"] = "variable.walk"
    for name in ("house", "idle", "full", "heavy"):
        clips[name]["anim_time_update"] = "variable.t"
    yaw, pitch = "math.clamp(query.target_y_rotation, -60.0, 60.0)", "math.clamp(query.target_x_rotation, -35.0, 35.0)"
    clips["look"] = {"loop": True, "bones": {  # the shadows in the windows go first, then the head, then the hat; the lamp swings after
        "house": {"rotation": [f"{pitch} * 0.12", f"{yaw} * 0.18", f"{yaw} * 0.05"]}, "upper": {"rotation": [f"{pitch} * 0.45", f"{yaw} * 0.42", f"{yaw} * 0.16"]}, "roof": {"rotation": [0, f"{yaw} * 0.08", f"{yaw} * 0.1"]},
        "shade_l": {"position": [f"{yaw} * -0.045", f"{pitch} * -0.03", 0]}, "shade_r": {"position": [f"{yaw} * -0.045", f"{pitch} * -0.03", 0]}, "lamp": {"rotation": [0, 0, "variable.swing * -0.6"]}, "cord": {"rotation": [0, 0, "variable.swing * -0.4"]},
    }}
    clips["jolt"] = {"loop": True, "bones": {  # variable.beat jumps to 1 whenever the script changes jjk:beat, and dies away
        "door": {"position": [0, 0, "variable.beat * -0.9"]}, "house": {"scale": ["1.0 + variable.beat * 0.03", 1, "1.0 + variable.beat * 0.05"]}, "roof": {"position": [0, "variable.beat * 0.9", 0]}, "lamp": {"rotation": ["variable.beat * 9.0", 0, 0]}, "cord": {"rotation": [0, 0, "math.sin(variable.beat * 540.0) * 14.0"]},
    }}
    clips["hurt"] = {"loop": True, "bones": {
        "house": {"rotation": ["variable.hit * -5.0", 0, "math.sin(variable.hit * 540.0) * 4.0"]}, "upper": {"rotation": ["variable.hit * -9.0", 0, "math.sin(variable.hit * 420.0) * 10.0"]}, "roof": {"rotation": [0, "variable.hit * 6.0", "math.sin(variable.hit * 360.0) * 9.0"], "position": [0, "variable.hit * 3.0", 0]},
        "brow_l": {"rotation": [0, 0, "variable.hit * 12.0"]}, "brow_r": {"rotation": [0, 0, "variable.hit * -12.0"]}, "lamp": {"rotation": ["variable.hit * 30.0", 0, 0]}, "shutter_l": {"rotation": [0, "variable.hit * 30.0", 0]}, "shutter_r": {"rotation": [0, "variable.hit * -24.0", 0]},
        "tile_l3": {"rotation": [0, 0, "variable.hit * -16.0"]}, "tile_r3": {"rotation": [0, 0, "variable.hit * 16.0"]}, "tile_l2": {"rotation": [0, 0, "variable.hit * -9.0"]}, "tile_r2": {"rotation": [0, 0, "variable.hit * 9.0"]},
    }}
    return clips


def main():
    build()
    K.save(animations(K.rig()))


if __name__ == "__main__":
    main()

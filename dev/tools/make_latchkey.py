#!/usr/bin/env python3
"""Draws and rigs the Latchkey (jjk:latchkey): a pretty little old Japanese house that gets up and walks on its knuckles. Texture, geometry and every
animation come from this one file.

Original art. The grain is made of sums over the pixel's own place (`dice`), so a clean rerun gives the same bytes. How the kit works is written in creature_kit.py.
Run:  python3 dev/tools/make_latchkey.py

The file holds it as it sleeps: a house on the ground, front to -z. Its limbs are hidden in plain sight: the posts at the front corners are the upper arms, the
timber stacked along the walls the forearms, the squared beams behind them the fists, the blocks under the porch its sandals. `STAND` gets it up.
The face: two paper windows are the eyes (shutter = lid, a shadow behind the paper = pupil), the beam with the curtain is the upper lip, the porch the lower one,
its floorboards the teeth, the runner in the hall the tongue. `upper` with the roof is the head. The arms hang on `body`, so fists stay planted when the house leans.
"""
import math

import numpy as np

from creature_kit import HOLD, Creature, add, angles, fast, flipx, late, mix, reduce, scaled, smooth, track, unit, wave

SIDES = (("l", 1), ("r", -1))
UPPER_ARM, FOREARM, THIGH, SHIN = 15, 16, 7, 7
STANCE = {  # asleep, written for the left side: wrist or ankle, the side the joint bends to, hand or foot (pitch, yaw outwards, roll)
    "arm": dict(at=(14.5, 4.5, 6), bend=(0, -1, -1), hand=(0, 180, 0)),
    "leg": dict(at=(6, 3.4, -8.5), bend=(0, -1, 0), hand=(0, 0, 0)),
}
LIMBS = {f"{k}_{s}": ((f"{k}_{s}1", f"{k}_{s}2", f"{'fist' if k == 'arm' else 'foot'}_{s}"), (UPPER_ARM, FOREARM) if k == "arm" else (THIGH, SHIN), v) for k in ("arm", "leg") for s, v in SIDES}
K = Creature("latchkey", sheet=(256, 256), bounds=(18, 7, (0, 2.5, 0)), limbs=LIMBS, stances=STANCE)

# ================================================================ painting

INKS = {  # dark to light, six tones each: the shadows cooler and richer, the lights warmer
    "plaster": "#5d5a63 #8c8580 #b7aa95 #d7cab2 #EDE3D0 #fcf6ea", "timber": "#1a1115 #32201b #472c21 #5A3B28 #7b5337 #a2744c", "honey": "#38241a #5c3c26 #845a37 #aa7b4b #cb9f67 #e8c795",
    "cut": "#54351f #87603a #b48a55 #d4b07a #ead09f #f8e9c6", "tile": "#10152d #1b2547 #273659 #34466B #4f678f #8aa0ba", "cloth": "#4d1420 #7f2225 #9d2f27 #B8402F #d4643f #f0a070",
    "brass": "#48280f #7c4d18 #ac7a27 #D8A53C #f1cb62 #fff1b8", "rope": "#4a3723 #755833 #9d7b48 #c0a063 #dac088 #f1e0b5", "stone": "#282a36 #42444f #5e6067 #7d7c7c #9d988f #c1baab",
    "paper": "#6f675f #9c917f #c2b59b #ddd1b8 #efe6d3 #fdf9ee", "rug": "#2a0a14 #4c1120 #701d2b #8E2F3B #b54c53 #D9707A", "hall": "#0b0504 #190b07 #2c160c #472813 #6e3d1d #a9642b",
    "glow": "#7a3410:200 #b85c1c:130 #e98a2e:90 #FFB04A:62 #ffd388:42 #fff2cf:28", "ink": "#120a08 #1c100b #28170f #352016 #44291b #553523",
}


def tones(text):
    out = []
    for c in text.split():
        c, _, a = c.partition(":")
        out.append((*(int(c[i:i + 2], 16) for i in (1, 3, 5)), int(a or 255)))
    return np.array(out, float)


INKS = {name: tones(text) for name, text in INKS.items()}
NAMES = list(INKS)


def dice(*keys):
    """0..1 out of whole numbers: the same numbers give the same answer, always."""
    n = 0x9E3779B1
    for k in keys:
        n = ((n ^ (int(k) + 0x7F4A7C15)) * 0x85EBCA6B) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 0xC2B2AE35) & 0xFFFFFFFF
        n ^= n >> 16
    return n / 0x100000000


class Px:
    """A face while it is painted: every pixel has an ink and a tone (0 dark .. 5 light, in halves)."""

    def __init__(self, w, h, ink="plaster", tone=4.0):
        self.w, self.h = w, h
        self.ink, self.tone, self.hole = np.full((h, w), NAMES.index(ink)), np.full((h, w), float(tone)), np.zeros((h, w), bool)

    def part(self, x, y, w, h):
        return slice(max(0, y), max(0, y + h)), slice(max(0, x), max(0, x + w))

    def box(self, x, y, w, h, ink=None, tone=None, plus=0.0):
        """A rectangle in another ink or tone, or the same a little lighter; what hangs over the edge is lost."""
        s = self.part(x, y, w, h)
        if ink:
            self.ink[s] = NAMES.index(ink)
            self.hole[s] = False
        if tone is not None:
            self.tone[s] = tone
        self.tone[s] += plus
        return self

    def cut(self, x, y, w, h):
        self.hole[self.part(x, y, w, h)] = True
        return self

    def art(self, rows, at, key):
        """A small drawing: one letter per pixel, `key` says what it stands for as (ink, tone); '_' keeps, '.' cuts a hole."""
        for y, line in enumerate(rows.split() if isinstance(rows, str) else rows):
            for x, c in enumerate(line):
                if c == ".":
                    self.cut(x + at[0], y + at[1], 1, 1)
                elif c != "_":
                    self.box(x + at[0], y + at[1], 1, 1, *key[c])
        return self

    def beam(self, x, y, w, h, tone=3.0, seed=0, ink="timber", along=None):
        """A piece of timber: long grain, a lit edge, one in the shade, dark at its ends."""
        along = along or ("y" if h >= w else "x")
        wide, long = (w, h) if along == "y" else (h, w)
        for b in range(long):
            for a in range(wide):
                v = tone + 0.7 * (dice(seed, a) - 0.5) + 0.8 * (dice(seed, a, b // 5) - 0.5) - 0.9 * (dice(seed, a, b // 3, 3) < 0.08)
                if wide > 1:
                    v += 0.7 * (a == 0) - (0.9 if wide > 2 else 0.5) * (a == wide - 1)
                self.box(*((x + a, y + b) if along == "y" else (x + b, y + a)), 1, 1, ink, v - 0.5 * (b == 0 or b == long - 1))
        return self

    def shadows(self, under=0.9, beside=0.45):
        """The plaster lies deeper than the timber: a line of shade under every beam and to the right of every post."""
        p, t = NAMES.index("plaster"), NAMES.index("timber")
        for y in range(self.h):
            for x in range(self.w):
                if self.ink[y, x] == p:
                    self.tone[y, x] -= under * (y > 0 and self.ink[y - 1, x] == t) + beside * (x > 0 and self.ink[y, x - 1] == t)
        return self

    def done(self):
        t = np.clip(np.round(self.tone * 2) / 2, 0, 5)
        lo = np.floor(t).astype(int)
        hi, u = np.minimum(lo + 1, 5), (t - lo)[..., None]
        table = np.array([INKS[n] for n in NAMES])
        px = np.round(table[self.ink, lo] * (1 - u) + table[self.ink, hi] * u).astype(np.uint8)
        px[self.hole] = 0
        return px


def beam(tone=3.0, seed=0, ink="timber", along=None):
    return lambda w, h: Px(w, h).beam(0, 0, w, h, tone, seed, ink, along).done()


def flat(ink, tone, seed=0, speck=0.0):
    """One colour that is not quite one colour."""
    def paint(w, h):
        px = Px(w, h, ink, tone)
        for y in range(h):
            for x in range(w):
                px.tone[y, x] += 0.5 * (dice(seed, x, y) < speck) - 0.5 * (dice(seed, x, y, 1) < speck)
        return px.done()
    return paint


def wall(seed, beams=(), windows=(), holes=(), top=0, splash=2, crack=None):
    """Plaster between timber. beams: (x, y, w, h[, tone]); windows: (x, y, w, h) with a frame of their own; top: rows that lie in the shade of a roof."""
    def paint(w, h):
        px = Px(w, h)
        for y in range(h):
            for x in range(w):
                px.tone[y, x] = 4.1 - 0.5 * (dice(seed, x // 3, y // 2) < 0.14) - (1.6 - 0.35 * (y - top) if y >= top else 1.6) * (y < top + 4) * (top > 0) - 0.55 * (y >= h - splash) * (dice(seed, x // 2, 5) < 0.75)
        if crack:
            x, y, n = crack
            for i in range(n):
                px.box(x, y, 1, 1, plus=-1.4)
                x, y = x + (dice(seed, i, 8) < 0.55) * (1 if dice(seed, i, 9) < 0.7 else -1), y + 1
        for x, y, bw, bh in windows:
            px.box(x, y, bw, bh, "timber", 2.4).box(x, y, bw, 1, plus=0.8).box(x + 1, y + 1, bw - 2, bh - 2, "paper", 3.2)
            for i in range(x + 1, x + bw - 1):
                for j in range(y + 1, y + bh - 1):
                    if (i - x) % 3 == 0 or (j - y) % 3 == 0:
                        px.box(i, j, 1, 1, "timber", 3.2)
                    else:
                        px.box(i, j, 1, 1, plus=0.5 * (dice(seed, i, j) < 0.3) - 0.8 * (j == y + 1))
        for i, b in enumerate(beams):
            px.beam(*b[:4], tone=b[4] if len(b) > 4 else 3.0, seed=seed * 7 + i)
        px.shadows()
        if top:
            for y in range(top + 1):
                px.box(0, y, w, 1, plus=-0.9 + 0.35 * y)
        for hole in holes:
            px.cut(*hole)
        return px.done()
    return paint


def tiles(seed, half=None, tone=3.0, down="s", rows=0):
    """Rounded tiles in ribs, four wide, that run down the slope. half(share of the way down) = half width of the roof there; what lies outside is cut away.
    `down`: where the slope goes in the picture (s bottom, n top, e right, w left)."""
    def paint(w, h):
        a, b = (w, h) if down in "sn" else (h, w)
        px = Px(a, b, "tile", tone)
        for y in range(b):
            for x in range(a):
                k, c = divmod(x - a // 2 + 400, 4)
                n, r = divmod(y + rows - (c < 2) + 4, 4)  # the round upper tiles reach one pixel lower than the hollows between them
                v = tone + (0.6, 0.2, -1.2, -0.7)[c] + 0.3 * (dice(seed, n, k) - 0.5) + 0.7 * (y / b - 0.5)
                if c < 2:
                    v += (-0.9, 0.0, 0.0, 0.5)[r] + 0.6 * (dice(seed, n, k, 1) < 0.03)
                px.tone[y, x] = v
                if half and abs(x + 0.5 - a / 2) > half((y + 0.5) / b):
                    px.cut(x, y, 1, 1)
        return np.ascontiguousarray(np.rot90(px.done(), {"s": 0, "n": 2, "e": 1, "w": 3}[down]))
    return paint


def rafters(half=None, down="s"):
    """The underside of a roof: rafters with pale ends."""
    def paint(w, h):
        a, b = (w, h) if down in "sn" else (h, w)
        px = Px(a, b, "timber", 1.0)
        for y in range(b):
            for x in range(a):
                c = (x - a // 2 + 400) % 4
                px.tone[y, x] = 2.6 if c == 1 else 1.7 if c == 2 else 0.9
                if y >= b - 1 and c in (1, 2):
                    px.box(x, y, 1, 1, "cut", 3.6)
                if half and abs(x + 0.5 - a / 2) > half((y + 0.5) / b):
                    px.cut(x, y, 1, 1)
        # seen from below the picture is upside down: its top row lies at the front
        return np.ascontiguousarray(np.rot90(px.done(), {"s": 2, "n": 0, "e": 1, "w": 3}[down])[:, ::-1] if down in "sn" else np.rot90(px.done(), {"e": 1, "w": 3}[down])[::-1])
    return paint


def eave(w, h):
    """The edge of a roof: the round ends of the tiles, the ends of the rafters under them."""
    px = Px(w, h, "tile", 2)
    for x in range(w):
        c = (x - w // 2 + 400) % 4
        px.box(x, 0, 1, 1, "tile", (4.6, 3.6, 1.2, 2.2)[c])
        if h > 1:
            px.box(x, 1, 1, h - 1, *(("cut", 3.8) if c == 0 else ("timber", 1.6 if c == 1 else 0.8)))
    return px.done()


def ring(w, h, edge=1, bars=(), tone=3.0, seed=0):
    """The front of a frame: wood all round, holes where the paper is. bars: (x, y, w, h)."""
    def paint(pw, ph):
        px = Px(pw, ph, "timber", tone)
        px.beam(0, 0, w, edge, tone + 0.5, seed).beam(0, h - edge, w, edge, tone - 0.4, seed + 1).beam(0, 0, edge, h, tone + 0.2, seed + 2).beam(w - edge, 0, edge, h, tone - 0.2, seed + 3)
        px.cut(edge, edge, w - 2 * edge, h - 2 * edge)
        for b in bars:
            px.box(*b, "timber", tone - 0.4)
        return px.done()
    return paint


def logs(seed, tone=2.8, ink="timber"):
    """The long side of a round log: light on the upper left, dark where it turns away."""
    def paint(w, h):
        px = Px(w, h, ink, tone)
        for y in range(h):
            for x in range(w):
                u = (x + 0.5) / w
                v = tone + (0.6 if 0.2 < u < 0.55 else -0.9 if u > 0.75 else -0.2) + 0.8 * (dice(seed, x, y // 4) - 0.5) - 1.0 * (dice(seed, x, y // 3, 2) < 0.07)
                if dice(seed, y // 7, 4) < 0.35 and y % 7 == 3 and x == int(dice(seed, y // 7, 5) * w):
                    v -= 1.6  # a knot
                px.tone[y, x] = v
        return px.done()
    return paint


def rings(tone=3.6, seed=0):
    """Sawn across: a pale end with year rings and a dark rim."""
    def paint(w, h):
        px = Px(w, h, "cut", tone)
        for y in range(h):
            for x in range(w):
                d = max(abs(x + 0.5 - w / 2) / (w / 2), abs(y + 0.5 - h / 2) / (h / 2))
                px.tone[y, x] = tone + (-1.7 if d > 0.99 - 1.0 / max(w, h) and w > 3 else 0.5 if d < 0.3 else -0.6 if 0.45 < d < 0.7 else 0) + 0.5 * (dice(seed, x, y) - 0.5)
        return px.done()
    return paint


def rope(seed=0, tone=3.0):
    """Straw rope, wound round: slanting strands."""
    def paint(w, h):
        px = Px(w, h, "rope", tone)
        for y in range(h):
            for x in range(w):
                px.tone[y, x] = tone + (0.9, 0.1, -1.4)[(x + 2 * y + seed) % 3] - 0.7 * (y == h - 1 and h > 1)
        return px.done()
    return paint


def stone(tone=3.0, seed=0):
    def paint(w, h):
        px = Px(w, h, "stone", tone)
        for y in range(h):
            for x in range(w):
                px.tone[y, x] = tone + 1.0 * (dice(seed, x // 3, y // 2) - 0.5) + 0.6 * (y == 0) - 0.8 * (y == h - 1) + 0.6 * (dice(seed, x, y, 1) - 0.5)
        return px.done()
    return paint


def planks(seed, along="x", every=2, tone=3.0, ink="honey"):
    """Floorboards: a dark joint between them, each with its own tone, worn lighter in the middle."""
    def paint(w, h):
        px = Px(w, h, ink, tone)
        for y in range(h):
            for x in range(w):
                a, b, wide = (y, x, w) if along == "x" else (x, y, h)
                n, r = divmod(a, every)
                worn = 0.5 * math.exp(-((x + 0.5 - w / 2) / (w * 0.22)) ** 2)
                px.tone[y, x] = tone + 0.9 * (dice(seed, n, (b + int(9 * dice(seed, n))) // 9) - 0.5) - 1.2 * (r == every - 1) + worn + 0.4 * (dice(seed, a, b // 4) - 0.5)
        return px.done()
    return paint


def mats(w, h):
    """Straw mats with dark borders."""
    px = Px(w, h, "rope", 2.6)
    for y in range(h):
        for x in range(w):
            px.tone[y, x] = 2.7 + 0.4 * (y % 2) + 0.4 * (dice(130, x // 2, y) - 0.5)
    for b in ((0, 0, w, 1), (0, h - 1, w, 1), (w // 3, 0, 1, h), (2 * w // 3, 0, 1, h)):
        px.box(*b, "tile", 1.6)
    return px.done()


# ================================================================ parts that lie on a slant

def bar(name, parent, a, b, size, sink=0.0, **faces):
    """A bone with one bar that runs from point a towards point b (as long as they are apart, in whole units); its top stays up."""
    a, b = np.array(a, float), np.array(b, float)
    way = unit(flipx(b - a))
    z = -way
    x = unit(np.cross((0, 1, 0), z))
    long = max(1, round(float(np.linalg.norm(b - a))))
    w, h = size
    r = np.round(angles(np.column_stack((x, np.cross(z, x), z)), (0, 0, 0)), 2)
    return K.bone(name, parent, tuple(np.round(a, 2)), tuple(r)).cube((a[0] - w / 2, a[1] - sink, a[2] - long), (w, h, long), **faces)


# ================================================================ the roof: two rows of tiles on each of four sides, steep above, flat at the eaves

MID, TOP, RIDGE = 1.0, 43.0, 8.0  # its middle (z), the height of the ridge, half its length


def slope(start, angle, long):
    """Where a row of tiles ends that starts at (out, up)."""
    a = math.radians(angle)
    return start[0] + long * math.cos(a), start[1] - long * math.sin(a)


FRONT = [((0.5, TOP), 52, 12), ((7.3, 33.9), 30, 11)]  # (out, up) of the upper edge, slant, length; out counts from the middle
FLANK = [((RIDGE, TOP), 60, 11), ((12.9, 33.9), 34, 10)]
ENDS = [[slope(*row) for row in side] for side in (FRONT, FLANK)]


def reach_of(side, row):
    """Half width of the tiles of a side at a share of the way down: up to where they meet the next side."""
    other = FLANK if side is FRONT else FRONT
    (x0, y0), angle, long = side[row]

    def half(u):
        y = y0 - u * long * math.sin(math.radians(angle))
        best = 0.0
        for (px, py), a, n in other:
            v = (py - y) / math.sin(math.radians(a))
            if -0.6 <= v <= n + 0.6:
                best = max(best, px + v * math.cos(math.radians(a)))
        return best
    return half


def build_roof():
    roof = K.bone("roof", "upper", (0, 30, MID))
    for i in (0, 1):
        (out, up), angle, long = FRONT[i]
        wide = (30, 44)[i]
        half = reach_of(FRONT, i)
        for name, s in (("f", -1), ("b", 1)):
            faces = {"up": tiles(11 + i * 2 + (s > 0), half, 3.0, "s" if s < 0 else "n", i * 2), "down": rafters(half, "s" if s < 0 else "n"), "north" if s < 0 else "south": eave if i else None}
            K.bone(f"tile_{name}{i + 1}", "roof", (0, up, MID + s * out), (-s * angle, 0, 0)).cube((-wide / 2, up - 2, MID + s * out - (long if s < 0 else 0)), (wide, 2, long), **faces)
        (out, up), angle, long = FLANK[i]
        deep = (18, 36)[i]
        half = reach_of(FLANK, i)
        for name, s in SIDES:
            faces = {"up": tiles(21 + i * 2 + (s > 0), half, 3.0, "e" if s > 0 else "w", i * 2), "down": rafters(half, "e" if s > 0 else "w"), "west" if s > 0 else "east": eave if i else None}
            K.bone(f"tile_{name}{i + 1}", "roof", (s * out, up, MID), (0, 0, s * angle)).cube((s * out - (0 if s > 0 else long), up - 2, MID - deep / 2), (long, 2, deep), **faces)
    cap = dict(side=lambda w, h: Px(w, h, "tile", 2.4).box(0, 0, w, 1, tone=4.2).box(0, h - 1, w, 1, tone=1.2).done(), up=lambda w, h: Px(w, h, "tile", 3.6).box(1, 0, 1, h, tone=4.6).done(), down=flat("tile", 1))
    for z, zs in (("f", -1), ("b", 1)):
        for x, xs in SIDES:
            a = (xs * RIDGE, TOP + 0.4, MID + zs * 0.5)
            b = (xs * ENDS[1][0][0], ENDS[0][0][1] + 0.6, MID + zs * ENDS[0][0][0])
            c = (xs * ENDS[1][1][0], ENDS[0][1][1] + 0.5, MID + zs * ENDS[0][1][0])
            bar(f"hip_{z}{x}1", "roof", a, b, (3, 2), 1, **cap)
            bar(f"hip_{z}{x}2", "roof", b, c, (3, 2), 1, **cap)
            tip = np.array(c) + (xs * 3.6, 3.4, zs * 3.6)
            bar(f"tip_{z}{x}", "roof", c, tip, (3, 2), 1.2, north=lambda w, h: Px(w, h, "tile", 4.4).box(1, 0, 1, 1, "brass", 3).done(), **cap)
    ridge = K.bone("ridge", "roof", (0, TOP, MID))
    layers = lambda w, h: np.vstack([Px(w, 1, "tile", t).done() for t in (4.4, 2.2, 3.4, 1.4)[:h]])
    ridge.cube((-9, TOP - 1, MID - 1.5), (18, 3, 3), side=layers, up=lambda w, h: Px(w, h, "tile", 3.4).box(0, 1, w, 1, tone=4.6).done())
    for x, s in SIDES:  # the ends of the ridge turn up, each with a brass boss
        ridge.cube((9 if s > 0 else -11, TOP - 1, MID - 2), (2, 6, 4), all=lambda w, h: Px(w, h, "tile", 3.2).box(0, 0, w, 1, tone=4.6).box(0, h - 1, w, 1, tone=1.6).done(),
                   **{"west" if s > 0 else "east": lambda w, h: Px(w, h, "tile", 3).box(0, 0, w, 1, tone=4.6).box(1, 2, 2, 2, "brass", 3).box(1, 2, 1, 1, "brass", 4.5).done()})
    vent = K.bone("vent", "ridge", (0, TOP + 2, MID))
    vent.cube((-4, TOP + 1, MID - 2.5), (8, 4, 5), side=lambda w, h: Px(w, h, "ink", 0.6).box(0, 0, 1, h, "timber", 3).box(w - 1, 0, 1, h, "timber", 2.4).box(0, 2, w, 1, "timber", 3).done())
    vent.cube((-6, TOP + 5, MID - 4.5), (12, 2, 9), up=tiles(31, None, 3.4), side=eave, down=flat("timber", 1.4)).locator("smoke", (0, TOP + 5, MID))


# ================================================================ the house, bone by bone

def build():
    K.bone("root", None, (0, 0, 0))
    K.bone("body", "root", (0, 5, 3))
    house = K.bone("house", "body", (0, 5, 3))
    slats = lambda w, h: Px(w, h, "timber", 1.0).done() if h < 2 else np.vstack([Px(w, 1, "timber", 2.4).done()] + [np.hstack([Px(1, 1, "timber", 2.6 if x % 2 else 0.4).done() for x in range(w)])] * (h - 1))
    house.cube((-8, 0, -4), (16, 4, 11), side=slats, down=planks(3, "z", 3, 1.6, "timber"))

    # ---- ground floor
    posts = lambda w, h: [(0, 0, 1, h), (w - 1, 0, 1, h), (0, h - 2, w, 2, 2.8), (0, 0, w, 1, 2.4)]
    front = wall(1, posts(20, 14), holes=((4, 0, 12, 12),), top=1)
    flank = wall(2, posts(13, 14) + [(0, 6, 13, 1)], windows=((4, 2, 7, 5),), top=1, crack=(2, 8, 3))
    back = wall(3, posts(20, 14) + [(0, 6, 20, 1), (9, 0, 2, 14)], top=1, crack=(4, 2, 4))
    house.cube((-10, 4, -5), (20, 14, 13), north=front, south=back, east=flank, west=flank, down=flat("timber", 1))
    # the hall: frame behind frame, boards that lead inwards, and painted at the end the same again, smaller and smaller, down to a door with a light in it
    hall = K.bone("hall", "house", (0, 6, 0))

    def frame(n, w0, h0, tone):
        def paint(w, h):
            px = Px(w, h, "hall", tone - 1.6)
            x, y = (w - w0) // 2, h - h0
            for j in range(w):
                px.box(j, 0, 1, h, plus=-0.5 * ((j + n) % 3 == 0))
            px.beam(x - 1, y - 1, 1, h0 + 1, tone, 111 + n, "hall").beam(x + w0, y - 1, 1, h0 + 1, tone - 0.6, 112 + n, "hall").beam(x - 1, y - 1, w0 + 2, 1, tone + 0.4, 113 + n, "hall")
            return px.cut(x, y, w0, h0).done()
        return paint

    def far(w, h):
        px = Px(w, h, "hall", 1.6)
        for i, (a, b, y) in enumerate(((10, 10, 2), (8, 7, 4), (6, 5, 5), (4, 3, 6))):
            x = (w - a) // 2
            px.box(x, y, a, b, "hall", 3.2 + i * 0.5).box(x + 1, y + 1, a - 2, b - 1, "hall", 1.4 + 0.3 * i)
            for j in range(a - 2):  # the floor between two frames
                px.box(x + 1 + j, y + b - 1, 1, 1, "hall", 2.4 + 0.4 * i + 0.5 * (j % 2))
        return px.box(w // 2 - 1, 6, 2, 3, "glow", 4).done()
    boards = lambda w, h: Px(w, h, "hall", 3.0).done() if h < 2 else planks(114, "z", 2, 3.6, "hall")(w, h)
    hall.cube((-7, 6, -3.2), (14, 12, 0), north=frame(0, 10, 10, 4.4)).cube((-7, 6, 1.4), (14, 12, 0), north=frame(1, 8, 8, 3.8)).cube((-7, 6, 6.4), (14, 12, 0), north=far).cube((-6, 6.05, -5), (12, 0, 12), up=boards)
    sleeve = lambda w, h: Px(w, h, "hall", 1.6).box(0, 0, w, 1, plus=0.8).done()  # its sides, for when the upper floor lifts off

    # ---- the porch: the lower lip. Its boards stand up as teeth
    jaw = K.bone("jaw", "house", (0, 5, -5))
    jaw.cube((-11, 4, -14), (22, 2, 9), up=planks(5), north=lambda w, h: Px(w, h, "honey", 2.6).box(0, 0, w, 1, tone=4.2).done(), side=beam(2.4, 5, "honey"), down=planks(6, "x", 3, 1.8, "timber"))
    teeth = K.bone("teeth", "jaw", (0, 6.1, -5.6), (90, 0, 0))

    def fangs(w, h):
        px = Px(w, h, "honey", 3.4)
        for x in range(w):
            n, side = divmod(x, 2)
            high = h if n in (0, w // 2 - 1) else 3 + int(dice(7, n) * (h - 2))
            top = h - high + (1 if side == n % 2 else 0)
            px.box(x, 0, 1, h, plus=0.5 - 0.9 * side).box(x, top, 1, 2, "cut", 4.6 - 0.8 * side).cut(x, 0, 1, top)
        return px.done()
    teeth.cube((-7, 6, -5.6), (14, 6, 0), north=fangs, south=fangs)

    # ---- the front door: two leaves, a beam over them with the curtain and the lock
    for side, s in SIDES:
        leaf = lambda w, h: Px(w, h, "paper", 2.4).box(0, h - 3, w, 3, "timber", 2.2).box(0, h - 3, w, 1, "timber", 3).done()

        def lattice(w, h, leaf=leaf):
            px = Px(w, h, "paper", 2.2)
            for x in range(w):
                if x % 2 == 0 or x == w - 1:
                    px.beam(x, 0, 1, h, 2.6, 40 + x)
            return px.beam(0, 0, w, 1, 3, 44).beam(0, h // 2, w, 1, 2.8, 45).box(0, h - 2, w, 2, "timber", 2.2).done()
        K.bone(f"door_{side}", "house", (s * 6, 6, -5.4)).cube((0 if s > 0 else -6, 6, -5.8), (6, 11, 1), north=lattice, south=lattice, side=beam(2, 9), up=beam(2.4, 8))
    lip = K.bone("lip", "house", (0, 18, 8))
    studs = lambda w, h: Px(w, h).beam(0, 0, w, h, 3.2, 12, "timber", "x").box(3, 1, 1, 1, "brass", 3.6).box(w - 4, 1, 1, 1, "brass", 3.6).done()
    lip.cube((-12, 15.5, -9), (24, 3, 3), north=studs, side=rings(3), up=beam(3.4, 13, along="x"), down=beam(1.6, 14, along="x"))
    lip.cube((-9, 13, -4.5), (18, 5, 12), east=sleeve, west=sleeve, south=sleeve)

    def splinters(w, h):
        px = Px(w, h, "honey", 2.4)
        for x in range(w):
            long = 1 + int(dice(9, x // 2) * (h - 1)) + (x % 2)
            px.box(x, long - 1, 1, 1, "cut", 4.2).cut(x, long, 1, h)
        return px.done()
    K.bone("fringe", "lip", (0, 16, -5.2)).cube((-6, 12, -5.2), (12, 4, 0), north=splinters)
    for i in range(3):
        def cloth(w, h, i=i):
            px = Px(w, h, "cloth", 3.0)
            for y in range(h):
                for x in range(w):
                    px.tone[y, x] = 3.0 + (0.5, 0.1, -0.2, -0.7)[(x + i) % 4] - 0.8 * (y == 0) + 0.3 * (y == h - 1)
            return px.box(0, 2, w, 1, "paper", 4.4).box(0, h - 1, w, 1, "cloth", 1.8).done()
        K.bone(f"noren{i + 1}", "lip", (i * 4 - 4, 15.6, -6.6)).cube((i * 4 - 6, 9.6, -6.6), (4, 6, 0), north=cloth, south=cloth)
    lock = K.bone("lock", "lip", (0, 16, -9.4))
    lock.cube((-2.5, 7, -10), (5, 5, 2), north=lambda w, h: Px(w, h, "brass", 3.0).box(0, 0, w, 1, tone=4.4).box(0, 0, 1, h, plus=0.8).box(w - 1, 1, 1, h - 1, tone=1.8).box(0, h - 1, w, 1, tone=1.6).art("_i_ _i_", (1, 1), {"i": ("ink", 0.5)}).done(),
              south=flat("brass", 2), side=lambda w, h: Px(w, h, "brass", 2.4).box(0, 0, w, 1, tone=4).done(), up=flat("brass", 4), down=flat("brass", 1.4))
    lock.cube((-1.5, 12, -9), (3, 4, 0), north=lambda w, h: Px(w, h, "stone", 4).box(0, 0, w, 1, tone=5).box(w - 1, 1, 1, h, tone=2.6).cut(1, 1, 1, h).done())

    # ---- upstairs: the face
    upper = K.bone("upper", "house", (0, 18, 3))
    timber = lambda w: [(0, 0, 1, 13), (w - 1, 0, 1, 13), (0, 0, w, 3, 2.4), (0, 11, w, 2, 2.8)]
    face = wall(4, timber(24), top=3, splash=0)
    cheek = wall(5, timber(16) + [(7, 0, 2, 13)], top=3, splash=0)
    nape = wall(6, timber(24) + [(7, 0, 1, 13), (16, 0, 1, 13)], windows=((8, 4, 8, 6),), top=3, splash=0)
    upper.cube((-12, 18, -7), (24, 13, 16), north=face, south=nape, east=cheek, west=cheek, down=planks(8, "x", 3, 1.4, "timber"))
    # the room behind the face: only whoever was swallowed sees it. The windows are the eyes from behind
    def room(seed, eyes=False, marks=False):
        def paint(w, h):
            px = Px(w, h, "plaster", 2.6)
            for y in range(h):
                for x in range(w):
                    px.tone[y, x] = 2.8 - 0.5 * (dice(seed, x // 3, y // 2) < 0.2) - 1.2 * (y < 2) - 0.12 * abs(x - w / 2) * (w > 16) / 2
            px.beam(0, 0, w, 2, 2.4, seed).beam(0, h - 1, w, 1, 2.4, seed + 1).beam(0, 0, 1, h, 2.6, seed + 2).beam(w - 1, 0, 1, h, 2.4, seed + 3)
            if eyes:
                for x in (1, w - 9):
                    px.box(x, 5, 8, 8, "timber", 1.6).box(x + 1, 6, 6, 6, "glow", 2.6)
                    for i in range(6):
                        px.box(x + 1 + i, 9, 1, 1, "glow", 0.5).box(x + 4, 6 + i, 1, 1, "glow", 0.5)
            if marks:  # how tall everybody was who stayed: one notch below the other, and none of them ever grew
                px.beam(4, 2, 3, h - 3, 3.2, seed + 4, "honey")
                for y in (6, 7, 9, 11):
                    px.box(4, y, 2 if y % 2 else 3, 1, "ink", 1)
            return px.done()
        return paint
    tatami = lambda w, h: Px(w, h, "rope", 3).done() if h < 2 else mats(w, h)
    upper.cube((-11, 19, -6), (22, 14, 14), north=room(121, eyes=True), south=room(122), east=room(123, marks=True), west=room(124), up=planks(9, "x", 4, 1.6, "timber"), down=tatami)
    for side, s in SIDES:
        x = s * 6.5
        win = K.bone(f"win_{side}", "upper", (x, 23.5, -7))
        win.cube((x - 4, 19.5, -8), (8, 8, 1), north=ring(8, 8, 1, (), 3.0, 50 + s), side=beam(2.4, 51), up=beam(3.4, 52), down=beam(1.6, 53))
        grid = [(3, 0, 1, 6), (0, 3, 6, 1)]

        def paper(w, h):
            px = Px(w, h, "paper", 3.6).box(0, 0, w, 1, plus=-0.9).box(0, 0, 1, h, plus=-0.4)
            for b in grid:
                px.box(*b, "timber", 3.6)
            return px.done()

        def glow(w, h):
            px = Px(w, h, "glow", 3).art("233332 344443 345543 345543 344443 233332", (0, 0), {str(i): ("glow", i) for i in range(6)})
            for b in grid:
                px.box(*b, "glow", 2.0)
            return px.done()
        win.cube((x - 3, 20.5, -7.15), (6, 6, 0), north=paper)
        K.bone(f"light_{side}", win.name, (x, 23.5, -7.3)).cube((x - 3, 20.5, -7.3), (6, 6, 0), north=glow)
        # the pupil: somebody stands behind the paper, or it is a keyhole
        K.bone(f"shade_{side}", win.name, (x, 23.5, -7.5)).cube((x - 1.5, 21.5, -7.5), (3, 4, 0), north=lambda w, h: Px(w, h, "ink", 0.5).art(["___", "___", "._.", "___"], (0, 0), {}).done())

        def shutter(w, h):
            px = Px(w, h, "timber", 3.4)
            for y in range(h):
                px.box(0, y, w, 1, tone=3.9 if y % 2 == 0 else 2.5)
            return px.beam(0, 0, 1, h, 3.4, 61).beam(w - 1, 0, 1, h, 2.8, 62).beam(0, 0, w, 1, 3.8, 63).beam(0, h - 1, w, 1, 3, 64).done()
        K.bone(f"lid_{side}", win.name, (x, 27.6, -8.3), (-62, 0, 0)).cube((x - 4, 19.6, -9), (8, 8, 1), north=shutter, south=shutter, side=beam(2.4, 65), up=beam(3.4, 66), down=beam(2, 67))
    build_roof()

    # ---- a paper lantern on a bracket
    K.bone("bracket", "upper", (13, 28, -7)).cube((12, 27, -20), (2, 2, 13), side=beam(3, 71, along="x"), up=beam(3.4, 72), down=beam(2, 73), north=rings(3))
    lamp = K.bone("lamp", "bracket", (13, 27, -18))

    def chochin(w, h):
        px = Px(w, h, "paper", 3.8)
        for y in range(h):
            px.box(0, y, w, 1, plus=-0.7 * (y % 2)).box(0, y, 1, 1, plus=-0.6).box(w - 1, y, 1, 1, plus=-0.9)
        return px.box(0, h - 2, w, 1, "cloth", 3).art(MARK, (1, 1), {"#": ("cloth", 2.6)}).done()

    def lit(w, h):
        px = Px(w, h, "glow", 3)
        for y in range(h):
            for x in range(w):
                px.tone[y, x] = 4.6 - 0.7 * abs(x + 0.5 - w / 2) - 0.35 * abs(y + 0.5 - h / 2) - 0.6 * (y % 2)
        return px.box(0, h - 2, w, 1, "cloth", 4).art(MARK, (1, 1), {"#": ("glow", 0.5)}).done()
    lamp.cube((10, 17, -21), (6, 8, 6), side=chochin, up=flat("ink", 2), down=flat("ink", 2)).cube((11, 25, -20), (4, 1, 4), all=flat("ink", 2))
    K.bone("flame", "lamp", (13, 21, -18)).cube((10, 17, -21), (6, 8, 6), side=lit, up=flat("glow", 2), down=flat("glow", 3))

    # ---- arms: post, timber, squared beams; on each shoulder a piece of roof
    for side, s in SIDES:
        x = 14.5 * s
        K.bone(f"pad_{side}", "body", (12 * s, 24, -2.5), (0, 0, 22 * s)).cube((12 if s > 0 else -22, 22, -14), (10, 2, 23), up=tiles(33 + s, None, 3.0, "e" if s > 0 else "w"), down=rafters(None, "e" if s > 0 else "w"),
                                                                             north=lambda w, h: Px(w, h, "tile", 3).box(0, 0, w, 1, tone=4.4).box(0, 1, w, 1, "timber", 2).done(), south=lambda w, h: Px(w, h, "tile", 3).box(0, 0, w, 1, tone=4.4).box(0, 1, w, 1, "timber", 2).done(),
                                                                             **{"west" if s > 0 else "east": eave})
        one = K.bone(f"arm_{side}1", "body", (x, 19.5, -10))
        post = lambda w, h: Px(w, h).beam(0, 0, w, h, 3.2, 81).box(0, h - 3, w, 1, "brass", 2.6).box(0, h - 2, w, 2, "timber", 1.6).box(2, 3, 2, 2, "brass", 3).box(2, 3, 1, 1, "brass", 4.6).done()
        one.cube((x - 3, 0, -13), (6, 20, 6), side=post, up=rings(3), down=rings(2.4))
        two = K.bone(f"arm_{side}2", one.name, (x, 4.5, -10))
        ram = K.bone(f"ram_{side}", two.name, (x, 4.5, -10))  # two of the four logs slide: with them the arm grows, like a ladder
        for i, (dx, dz, a, b) in enumerate(((-4, -4, 1, 17), (0, -4, 2, 15), (-4, 0, 2, 16), (0, 0, 0, 17))):
            (two if i in (0, 3) else ram).cube((x + dx, 4.5 - a - b + 2, -10 + dz), (4, b, 4), side=logs(90 + i, *((2.8, "timber") if i in (0, 3) else (3.0, "honey"))), up=rings(3.4, i), down=rings(3.4, i))
        for i, y in enumerate((-1.5, -8.5)):
            two.cube((x - 4.5, y - 1, -14.5), (9, 2, 9), side=rope(i), up=rope(i, 2), down=rope(i, 2))
        K.bone(f"rod_{side}", two.name, (x, 4.5, -10)).cube((x - 1.5, -12, -11.5), (3, 16, 3), side=beam(2.4, 97))  # ... and this one, hidden between them, carries the fist
        fist = K.bone(f"fist_{side}", two.name, (x, -11.5, -10))
        fist.cube((x - 6, -16.5, -14), (12, 4, 9), side=stone(3.2, 5), up=stone(3.4, 6), down=stone(2.4, 7))
        for i in range(3):
            fx = x - 6 + 4 * i
            K.bone(f"knuckle_{side}{i + 1}", fist.name, (fx + 2, -10.5, -6)).cube((fx, -12.5, -18), (4, 4, 12), north=rings(4, i), south=rings(3.4, i), side=beam(2.9 - 0.3 * (i == 1), 95 + i, along="x"), up=beam(3.4 - 0.3 * (i == 1), 98 + i, along="y"), down=beam(2, 99))
        fist.cube((x - 6.5, -13, -12), (13, 5, 2), all=rope(1))

    # ---- legs and sandals
    for side, s in SIDES:
        x = 5.5 * s
        one = K.bone(f"leg_{side}1", "body", (x, 5, 4)).cube((x - 3, -3, 1), (6, 9, 6), side=logs(101, 3), up=rings(3), down=rings(3))
        two = K.bone(f"leg_{side}2", one.name, (x, -2, 4)).cube((x - 2.5, -9, 1.5), (5, 9, 5), side=lambda w, h: Px(w, h).beam(0, 0, w, h, 2.8, 102).box(0, 3, w, 1, "rope", 3.6).box(0, 4, w, 1, "rope", 2.4).done())
        foot = K.bone(f"foot_{side}", two.name, (x, -9, 4))
        foot.cube((x - 3, -11, 1), (6, 2, 6), side=lambda w, h: Px(w, h, "cloth", 3).box(0, 0, w, 1, tone=3.8).done(), up=lambda w, h: Px(w, h, "cloth", 3.4).box(2, 0, 2, h, "timber", 2).done())
        foot.cube((x - 3, -12, -2), (6, 1, 11), side=beam(3.4, 103, "honey"), up=beam(3.6, 104, "honey", "y"), down=beam(2.4, 105, "honey", "y"))
        for z in (0, 5):
            foot.cube((x - 3, -14, z), (6, 2, 2), side=beam(2.8, 106, "honey"), down=rings(2.4))

    # ---- the runner: the tongue
    at = 0
    for i, long in enumerate(RUNNER):
        def rug(w, h, at=at):
            px = Px(w, h, "rug", 3.0)
            for y in range(h):
                n = at + h - 1 - y  # counted from the hall outwards the pattern goes on
                for x in range(w):
                    c = min(x, w - 1 - x)
                    d = (n + abs(2 * x + 1 - w) // 2) % 9
                    px.tone[y, x] = 3.1 + (1.2 if d == 0 else 0.6 if d == 1 else 0) - 0.5 * (d == 5) + 0.3 * (dice(110, x, n) - 0.5)
                    if c == 0:
                        px.box(x, y, 1, 1, "rug", 1.8)
                    elif c == 1:
                        px.box(x, y, 1, 1, "brass", 3.2 if n % 3 else 2.0)
            return px.done()
        bone = K.bone(f"run{i + 1}", "hall", (0, 6.6, 4)).cube((-5, 6.1, 4 - long), (10, 1, long), up=rug, down=lambda w, h: Px(w, h, "rug", 1.8).box(0, 0, 1, h, tone=1).box(w - 1, 0, 1, h, tone=1).done(), side=flat("rug", 2.2))
        at += long
    tassels = ["_._._.._._"[:10], "___.__.___", "__________"]
    bone.cube((-5, 6.6, 1 - RUNNER[-1]), (10, 0, 3), up=lambda w, h: Px(w, h, "cut", 4).box(0, h - 1, w, 1, tone=2.4).art(tassels, (0, 0), {}).done(), down=lambda w, h: Px(w, h, "cut", 3).art(tassels[::-1], (0, 0), {}).done())
    K.bone("cloth", "house", (0, 2, 2)).cube((-4, 1.5, -1), (8, 1, 6), up=lambda w, h: Px(w, h, "paper", 4.4).box(1, 0, 1, h, "tile", 3.4).box(w - 2, 0, 1, h, "tile", 3.4).done(), side=flat("paper", 3.6), down=flat("paper", 3))


MARK = ["_##_", "####", "#__#", "#__#"]  # the crest on the lantern: a house
RUNNER = (18, 18, 18, 18, 16, 12, 10, 8, 6)  # the pieces of the runner from the hall outwards: long ones first, short ones where it curls


# ================================================================ layers

RIG = None
NEAR, MIDDLE, FAR = 27, 54, 80  # how far ahead of its middle a fist lands; latchkey.js mixes the three clips with jjk:far
STRIDE = 32  # how far one swing of the arms carries it; the client entity divides the way it walked by the same two blocks
GONE = {"scale": (0.01, 0.01, 0.01)}
LAST = {}

FIST = dict(at=(23, 5, -21), bend=(1, 0.2, 0.6), hand=(0, -8, 0))
FOOT = dict(at=(7, 5, 6), bend=(0.4, 0, -1), hand=(0, 12, 0))
STANDING = {"arm_l": FIST, "arm_r": FIST, "leg_l": FOOT, "leg_r": FOOT}
SITTING = {"arm_l": STANCE["arm"], "arm_r": STANCE["arm"], "leg_l": STANCE["leg"], "leg_r": STANCE["leg"]}


def limbs(base=STANDING, **change):
    return {n: {**p, **change.get(n, {})} for n, p in base.items()}


def blend(a, b, u, only=None):
    """Limbs on the way from one pose to another; u: one number, or one for each."""
    u = u if isinstance(u, dict) else {n: float(u) for n in a}
    return {n: mix(a[n], b[n], u.get(n, 0)) for n in a}


def stand(x=0.0, y=0.0, z=0.0, pitch=0.0, yaw=0.0, roll=0.0):
    """It is up: the house hangs forward between its arms, the face looks straight ahead."""
    return {"body": {"position": (x, 11 + y, z), "rotation": (11 + pitch, yaw, roll)}, "upper": {"rotation": (-6, 0, 0)}, "pad_l": {"position": (0.5, 3.6, 0), "rotation": (0, 0, 8)}, "pad_r": {"position": (-0.5, 3.6, 0), "rotation": (0, 0, -8)}}


def head(pitch=0.0, yaw=0.0, roll=0.0, late=0.0):
    """The upper floor nods, turns, tilts. late: how much further the roof goes, like a hat."""
    return {"upper": {"rotation": (pitch, yaw, roll)}, "roof": {"rotation": (pitch * late, yaw * late, roll * late)}}


def eyes(left=0.86, right=None, lit=1.0, lit_r=None, at=(0, 0), size=1.0, brow=-9.0):
    """How far each shutter is open (0 shut, 1 up), how bright it is behind the paper, where the shadow stands, and how the shutters slant: > 0 angry, < 0 worried."""
    out = {}
    for (side, v), o, g in zip(SIDES, (left, left if right is None else right), (lit, lit if lit_r is None else lit_r)):
        o, g = float(o), float(g)
        out[f"lid_{side}"] = {"rotation": (62 - 92 * o, 0, -v * float(brow))}
        out[f"light_{side}"] = {} if g > 0.05 else GONE
        out[f"shade_{side}"] = {"position": (at[0], at[1], 0), "scale": (size, size, 1)} if g > 0.05 else GONE
    return out


def lantern(on=1.0, x=0.0, z=0.0):
    on = float(on)
    return {"lamp": {"rotation": (x, 0, z)}, "flame": {"scale": (1.05, 1.02, 1.05)} if on > 0.05 else GONE}


def door(o):
    """How far the two leaves stand open: 0 shut, 1 folded into the walls."""
    return {f"door_{s}": {"position": (v * 0.2 * float(o), 0, 0), "scale": (1 - 0.86 * float(o), 1, 1)} for s, v in SIDES}


def lock(o=1.0, swing=0.0, x=0.0):
    """0: it hangs before the door, shut. 1: it has sprung open and dangles from the end of the beam."""
    o = float(o)
    return {"lock": {"position": (-9.6 * o, 2.6 * math.sin(math.pi * min(1, max(0, o))) - 0.6 * o, 0), "rotation": (x, 0, swing + 9 * o)}}


def gape(o=0.0, teeth=1.0):
    """The mouth: the porch drops, the beam and the whole head go up. teeth: 0 floorboards, 1 on end."""
    o = float(o)
    return {"jaw": {"rotation": (24 * o, 0, 0)}, "lip": {"rotation": (-15 * o, 0, 0)}, "upper": {"rotation": (-15 * o, 0, 0)}, "teeth": {"rotation": (-90 * float(teeth) - 12 * o, 0, 0), "position": (0, -0.7 * (1 - min(1, float(teeth) * 2)), 0)}}


def noren(out=0.0, t=0.0, flap=3.0, period=1.5):
    """The curtain: out > 0 breath blows it out of the door, < 0 it is sucked in."""
    return {f"noren{i + 1}": {"rotation": (-out * (1 + 0.15 * (i - 1)) + flap * wave(t, period, 0.13 * i), 0, 0)} for i in range(3)}


def rattle(a, t=0.0):
    """The roof comes loose: every row of tiles lifts and claps on its own beat."""
    a, out = float(a), {}
    if a < 0.05:
        return out
    for i, (name, axis, sign) in enumerate((("f", 0, -1), ("b", 0, 1), ("l", 2, -1), ("r", 2, 1))):
        for row in (1, 2):
            r = [0.0, 0.0, 0.0]
            r[axis] = sign * a * (4.0 if row == 2 else 1.6) * (0.55 + 0.45 * wave(t, 0.19 + 0.03 * i, 0.3 * row + 0.17 * i))
            out[f"tile_{name}{row}"] = {"rotation": tuple(r)}
    for i, name in enumerate(("fl", "fr", "bl", "br")):
        out[f"tip_{name}"] = {"rotation": (-9 * a * (0.5 + 0.5 * wave(t, 0.23, 0.21 * i)), 0, 0)}
    out["vent"] = {"position": (0, 1.1 * a * (0.5 + 0.5 * wave(t, 0.17)), 0), "rotation": (0, 0, 5 * a * wave(t, 0.29))}
    return out


def ring_out(t, *hits, fall=0.16):
    """What is left of the last blow: 1 right after it, then less and less."""
    past = [t - h for h in hits if t >= h]
    return math.exp(-min(past) / fall) if past else 0.0


def curve(points, n=14):
    """A smooth line through the points."""
    p = [np.array(q, float) for q in points]
    p = [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for u in np.arange(n) / n:
            out.append(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - 3 * c + d - a) * u ** 3))
    return np.array([*out, p[-2]])


def runner(body, points=None, wide=(1, 1), side=(1, 0, 0)):
    """Lays the runner along a line of points from the hall to its tip (the creature's own space); what is not needed stays rolled up inside.
    wide: how broad it is at the door and at its tip. Returns `body` with the pieces of the runner in it."""
    names = [f"run{i + 1}" for i in range(len(RUNNER))]
    if points is None:
        return add(body, {n: GONE for n in names})
    RIG.solve(body, {})
    A, o = RIG.world["hall"]
    line = curve(points)
    along = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))))
    total = along[-1]
    k = max(1.0, total / sum(RUNNER))
    spot = lambda s: np.array([np.interp(max(0, total - s), along, line[:, i]) for i in range(3)])  # s: counted from the tip
    out, s = {}, 0.0
    for name, long in zip(names[::-1], RUNNER[::-1]):
        front, back = spot(s), spot(s + long * k)
        s += long * k
        way = np.linalg.norm(front - back)
        if way < 0.3:
            out[name] = GONE
            continue
        z = -unit(flipx(front - back))
        x = np.array(side, float)
        x = unit(x - np.dot(x, z) * z)
        r = LAST[name] = angles(A.T @ np.column_stack((x, np.cross(z, x), z)), LAST.get(name, (0, 0, 0)))
        w = wide[0] + (wide[1] - wide[0]) * min(1, max(0, (total - s) / (0.8 * total)))
        out[name] = {"rotation": r, "position": flipx(A.T @ (flipx(back) - o)) - np.array(K[name].pivot), "scale": (w, 1, way / long)}
    return add(body, out)


def mouth(body, *beyond):
    """Points for the runner: out of the hall, over the sill and the edge of the porch, then wherever it goes."""
    RIG.solve(body, {})
    return [RIG.where("hall", (0, 6.6, 6)), RIG.where("hall", (0, 6.7, -6)), RIG.where("jaw", (0, 6.7, -13.5)), *beyond]


def long_arm(body, limb, at, more, bend, hand=(0, 0, 0)):
    """An arm whose forearm slides out by `more`: a beam-long reach. Returns (body, pose of the limb)."""
    side, v = limb[-1], 1 if limb[-1] == "l" else -1
    more = max(0.0, float(more))
    RIG.solve(body, {})
    own = lambda p: np.array([p[0] * v, p[1], p[2]], float)  # poses are written for the left side
    shoulder, goal, off = own(RIG.where(f"{limb}1")), np.array(at, float), np.array(bend, float)
    line = goal - shoulder
    two = FOREARM + more
    dist = max(abs(UPPER_ARM - two) * 1.02, min((UPPER_ARM + two) * 0.995, np.linalg.norm(line)))
    line = unit(line)
    along = (UPPER_ARM ** 2 - two ** 2 + dist ** 2) / (2 * dist)
    off = unit(off - np.dot(off, line) * line)
    elbow = shoulder + line * along + off * math.sqrt(max(0, UPPER_ARM ** 2 - along ** 2))
    wrist = elbow + FOREARM * unit(shoulder + line * dist - elbow)
    return add(body, {f"fist_{side}": {"position": (0, -more, 0)}, f"rod_{side}": {"position": (0, -more, 0)}, f"ram_{side}": {"position": (0, -0.55 * more, 0)}}), dict(at=wrist, bend=bend, hand=hand)


def touch(body, bone, point, way, side, gap=0.0, bend=(1, -0.2, -0.5)):
    """An arm whose knuckles rest on a point of the house, coming from `way` (written for the left side); gap: how far off they still are."""
    v = 1 if side == "l" else -1
    RIG.solve(body, {})
    p = np.array(RIG.where(bone, point)) * (v, 1, 1)
    way = unit(way)
    return dict(at=p - way * (8 + gap) - (0, 1, 0), bend=bend, hand=(-math.degrees(math.asin(way[1])), math.degrees(math.atan2(way[0], -way[2])) % 360, 0))


def taps(t, times, before=0.15):
    """1 just before each of the times, 0 on it: how far a knuckle is drawn back for the next rap."""
    return max(float(track(t, (a - before, 0), (a - before * 0.45, 1), (a, 0, late), (a + 0.01, 0))) for a in times)


def breath(t, period=3.0, deep=1.0):
    """In: the walls and the roof lift. Out: the curtain blows, the vent smokes."""
    b = wave(t, period)
    return {"house": {"scale": (1 + 0.006 * deep * b, 1 + 0.016 * deep * b, 1 + 0.01 * deep * b)}, "roof": {"position": (0, 0.35 * deep * b, 0)}}


def calm(t):
    """What never quite stops while it is up."""
    return add(breath(t), lantern(1, 4 * wave(t, 1.5), 5 * wave(t, 2)), lock(1, 6 * wave(t, 2, 0.2), 4 * wave(t, 3, 0.1)), noren(4 - 6 * wave(t, 3, 0.2), t))


# ================================================================ asleep and awake

MAT = [(0, 7.1, 4), (0, 7.1, -4), (0, 7.1, -13.6)]  # asleep the tip of the tongue lies before the door as a mat


def house(t):
    """Eight seconds of a house at night: it hardly breathes, the wind moves the curtain and the lantern, and once a shutter comes down slowly, as an eyelid would."""
    b = wave(t, 8)
    left = track(t, (0, 0.8), (4.6, 0.8), (5.3, 0.12), (5.7, 0.12), (6.3, 0.8))
    right = track(t, (0, 0.8), (4.9, 0.8), (5.5, 0.35), (5.75, 0.35), (6.2, 0.8))
    layer = add(eyes(left, right, 0, brow=0), lantern(0, 2 * wave(t, 4), 3 * wave(t, 2.667)), door(0), lock(0, 1.5 * wave(t, 4, 0.3)), gape(0, 0), noren(2 + 2 * b, t, 2.5, 2), {"upper": {"rotation": (0.4 * b, 0, 0)}, "roof": {"position": (0, 0.12 * wave(t, 8, 0.1), 0)}})
    return runner(layer, MAT), SITTING


def idle(t):
    """It rocks from fist to fist as if it had a child on its arm, blinks one shutter after the other, looks about, drums its knuckles: where are you."""
    rock = wave(t, 3)
    blink = lambda *at: 0.86 * (1 - max(track(t, (a, 0), (a + 0.12, 1), (a + 0.2, 1), (a + 0.36, 0)) for a in at))
    look = track(t, (0, (0, 0)), (1.1, (0, 0)), (1.3, (-1, 0)), (2.0, (-1, 0)), (2.2, (1, 0)), (3.0, (1, 0.3)), (3.2, (0, 0)), (4.3, (0, 0)), (4.45, (0, -1)), (5.2, (0, -1)), (5.4, (0, 0)))
    tilt = track(t, (0, 0), (1.2, 0), (1.6, 5), (2.1, 5), (2.6, -6), (3.1, -6), (3.6, 0))
    peek = float(track(t, (4.1, 0), (4.5, 1), (5.1, 1), (5.6, 0)))
    layer = add(stand(1.1 * rock, 0.5 * wave(t, 1.5, 0.2), 0, 0.8 * wave(t, 3, 0.3) + 3 * peek, 0, 2.2 * rock), calm(t), eyes(blink(0.5, 4.0), blink(0.62, 3.4), at=look), door(1), gape(0.06 + 0.04 * wave(t, 3)), head(7 * peek, 0, tilt - 1.6 * rock, 0.35),
                {"house": {"rotation": (0, 0, -1.0 * wave(t, 3, 0.08))}, "pad_l": {"rotation": (0, 0, 2 * rock)}, "pad_r": {"rotation": (0, 0, 2 * rock)}})
    for i in range(3):  # knuckles on the floor, twice over
        for beat in (2.3, 2.75):
            a = beat + 0.09 * i
            up = float(track(t, (a, 0), (a + 0.09, 1, fast), (a + 0.16, 0, late)))
            layer = add(layer, {f"knuckle_r{3 - i}": {"rotation": (-17 * up, 0, 0)}})
    return runner(layer), limbs()


def fall(t, lands, at, duty, lift):
    """Where a fist or foot is that comes down at the times `lands` and is carried back under the walking house: (z, height, share of the way through the air)."""
    for a, b in zip(lands, lands[1:]):
        if a <= t < b:
            if t < a + duty:
                return at + STRIDE * (t - a), 0.0, 0.0
            u = (t - a - duty) / (b - a - duty)
            return at + STRIDE * duty * (1 - smooth(u)), lift * math.sin(math.pi * u ** 0.85), u
    raise ValueError(t)


def swinging(t, power=1.0):
    """The body in a walk on its knuckles: it falls onto the fists, swings through between them, lands on its feet, and the roof comes after."""
    p = t % 1
    c = math.cos(2 * math.pi * (p - 0.03))
    lead = math.cos(math.pi * t)  # 1 in the stride that the left fist leads, -1 in the other
    hop = track(p, (0, -1.0), (0.07, -1.8), (0.27, 2.2), (0.5, -0.6), (0.57, -1.9), (0.78, 1.0), (1, -1.0))
    clap = ring_out(p, -0.95, 0.03, 0.53, fall=0.12)
    return add(stand(0, hop * power, 2.4 * c * power, 7.5 * c * power, 3 * lead * power, -3.2 * lead * power), rattle(0.9 * clap * power, t), {
        "house": {"rotation": (2.4 * math.cos(2 * math.pi * (p - 0.16)) * power, 0, 1.2 * math.cos(math.pi * (t - 0.15)) * power)},
        "upper": {"rotation": (-6.5 * math.cos(2 * math.pi * (p - 0.09)) * power, -2 * lead * power, 2.6 * math.cos(math.pi * (t - 0.1)) * power)},
        "roof": {"rotation": (4.5 * math.cos(2 * math.pi * (p - 0.27)) * power, 0, 2.4 * math.cos(math.pi * (t - 0.3)) * power), "position": (0, 1.3 * float(track(p, (0.02, 0), (0.1, 1, fast), (0.2, 0), (0.53, 0), (0.61, 1, fast), (0.72, 0))) * power, 0)},
        "pad_l": {"rotation": (0, 0, 5 * math.cos(2 * math.pi * (p - 0.8)) * power)}, "pad_r": {"rotation": (0, 0, -5 * math.cos(2 * math.pi * (p - 0.8)) * power)},
    })


def walk(t):
    """Two strides on its knuckles; the left fist lands first in one, the right in the other."""
    layer = add(swinging(t), eyes(0.8, brow=-3), door(1), gape(0.1 + 0.1 * ring_out(t % 1, 0.0, 0.53)), lantern(1, 20 * math.cos(2 * math.pi * (t - 0.3)), 9 * math.cos(math.pi * (t - 0.2))),
                lock(1, 10 * math.cos(math.pi * (t - 0.4)), 24 * math.cos(2 * math.pi * (t - 0.38))), noren(8 - 14 * math.cos(2 * math.pi * (t - 0.1)), t, 3, 0.5))
    out = {}
    for side, own, other in (("l", 0.0, 0.1), ("r", 0.1, 0.0)):
        z, up, u = fall(t, (own - 1, other, 1 + own, 2 + other, 3 + own) if own else (own, 1 + other, 2 + own, 3 + other), -26, 0.62, 7)
        out[f"arm_{side}"] = {**FIST, "at": (22 + 2.5 * math.sin(math.pi * u), 5 + up, z), "hand": (track(u, (0, 0), (0.3, 40), (0.78, -14), (1, 0, late)), -8 + 6 * math.sin(math.pi * u), 0)}
        z, up, u = fall(t, (own * 0.6 - 0.5, other * 0.6 + 0.5, own * 0.6 + 1.5, other * 0.6 + 2.5), -2, 0.43, 4.5)
        out[f"leg_{side}"] = {**FOOT, "at": (7 + 1.5 * math.sin(math.pi * u), 5 + up, z), "hand": (track(u, (0, 0), (0.25, 30), (0.8, -22), (1, 0)), 12, 0)}
    return runner(layer), out


# ================================================================ the clips of a fight

def wake(t):
    """One window, then the other; the lock springs open; the woodpiles come round and are fists; it pushes itself up, stops half way with a hand's worth of bad back, yawns."""
    left, right = float(track(t, (0.08, 0), (0.12, 1))), float(track(t, (0.58, 0), (0.62, 1)))
    who = track(t, (0.1, (0, -4)), (0.4, (0, 0)), (0.62, (1.2, 0)), (0.9, (-1.2, 0)), (1.2, (0, 0)))
    spring = float(track(t, (0.64, 0), (0.98, 1, fast)))
    up = float(track(t, (0.95, 0), (1.12, -0.12), (1.42, 0.55), (1.6, 0.5), (1.92, 1.16), (2.2, 1.0)))
    yawn = float(track(t, (1.55, 0), (1.85, 1), (2.0, 0.9), (2.25, 0)))
    strain = wave(t, 0.08) * float(track(t, (1.0, 0), (1.35, 1), (1.6, 1), (1.75, 0)))
    clap = ring_out(t, 0.12, 0.62, 1.02, 1.2, 1.98, fall=0.14)
    u = max(0.0, min(1.0, up))
    full = add(stand(), {"body": {"rotation": (-9 * yawn, 0, 0)}})
    layer = add(scaled(full, u), {"body": {"position": (0, 11 * (up - u) + min(0, up) * 6, 0), "rotation": (6 * float(track(t, (1.0, 0), (1.4, 1), (1.7, 0))), 0, 1.6 * strain)}},
                eyes(track(t, (0.08, 0.8), (0.14, 1.05), (0.5, 0.9), (1.35, 0.45), (1.6, 0.45), (1.85, 0.2), (2.2, 0.86)), track(t, (0.58, 0.8), (0.64, 1.05), (0.9, 0.9), (1.35, 0.5), (1.6, 0.5), (1.85, 0.15), (2.2, 0.86)), left, right, at=who),
                lantern(track(t, (1.98, 0), (2.02, 1)), 10 * wave(t, 0.8) * ring_out(t, 1.98, fall=0.5), 16 * wave(t, 0.62) * ring_out(t, 1.15, fall=0.5)), door(track(t, (1.4, 0), (1.62, 1))), lock(spring, 30 * wave(t, 0.4) * ring_out(t, 0.64, fall=0.4)),
                gape(0.9 * yawn, track(t, (1.5, 0), (1.7, 1))), noren(26 * yawn - 3, t), rattle(0.9 * clap, t),
                {"upper": {"rotation": (4 * float(track(t, (0.7, 0), (1.3, 1), (1.7, 0))), 0, 2 * strain)}, "roof": {"position": (0, 1.6 * clap, 0), "rotation": (0, 0, 3 * strain)}})
    out = blend(SITTING, STANDING, {"arm_l": float(track(t, (0.72, 0), (1.02, 1))), "arm_r": float(track(t, (0.88, 0), (1.2, 1))), "leg_l": float(track(t, (1.22, 0), (1.44, 1))), "leg_r": float(track(t, (1.4, 0), (1.62, 1)))})
    for n, a, b in (("arm_l", 0.72, 1.02), ("arm_r", 0.88, 1.2)):  # the piles swing round outside
        h = math.sin(math.pi * float(track(t, (a, 0), (b, 1), )))
        x, y, z = out[n]["at"]
        out[n]["at"] = (x + 11 * h, y + 7 * h, z)
    for n, a, b in (("leg_l", 1.22, 1.44), ("leg_r", 1.4, 1.62)):
        x, y, z = out[n]["at"]
        out[n]["at"] = (x + 1.5 * math.sin(math.pi * float(track(t, (a, 0), (b, 1)))), y + 3 * math.sin(math.pi * float(track(t, (a, 0), (b, 1)))), z)
    mat = float(track(t, (0.9, 0), (1.35, 1), (1.36, 1)))  # the mat before the door is drawn in
    return runner(layer, None if mat >= 0.98 else [(0, 7.1, 6), (0, 7.1, 5 - 9 * (1 - mat)), (0, 7.1, 4.5 - 18.1 * (1 - mat))] if t < 1.0 else None), out


def slam(s, far):
    """One fist goes up over the roof, hangs, trembles, and comes down with the whole house behind it; for the far ones the arm runs out like a ladder."""
    side, other = ("l", "r") if s > 0 else ("r", "l")
    share = (far - NEAR) / (FAR - NEAR)

    def pose(t):
        lift = float(track(t, (0, 0), (0.12, -0.1), (0.5, 1), (0.8, 1.06), (0.9, 0.9, late), (1.0, 0, late)))
        down = float(track(t, (0.8, 0), (1.0, 1, late), (1.5, 1), (1.95, 0)))
        home = float(track(t, (1.5, 0), (2.02, 1)))
        shiver = wave(t, 0.09) * float(track(t, (0.45, 0), (0.6, 1), (0.8, 1), (0.84, 0)))
        jump = ring_out(t, 1.0, fall=0.13)
        back = float(track(t, (0, 0), (0.5, 1), (0.8, 1.15), (0.98, 0, late)))
        layer = add(stand(-s * 2.5 * back + s * 1.5 * down, 3 * back - (3 + 4 * share) * down, 4 * back - (3 + 17 * share) * down, -13 * back + (6 + 7 * share) * down, s * (7 * back - 9 * down), s * (-8 * back + 5 * down) + 0.8 * shiver),
                    head(6 * back - (5 + 5 * share) * down, -s * 4 * back + s * 7 * down, s * 5 * back - s * 4 * down, 0.4), eyes(0.72 + 0.2 * back - 0.3 * down * (t < 1.2), at=(0, -0.7 * back), brow=14 * max(back, down)), door(1),
                    gape(0.25 * back + 0.5 * jump), lantern(1, 22 * wave(t, 0.7) * ring_out(t, 1.0, fall=0.45) + 8 * back, 14 * wave(t, 0.9) * ring_out(t, 1.0, fall=0.5) - s * 10 * back), lock(1, 24 * wave(t, 0.5) * ring_out(t, 1.0, fall=0.4), 12 * back),
                    noren(10 * back + 40 * jump, t), rattle(1.3 * float(track(t, (1.0, 0), (1.06, 1, fast), (1.5, 0))) + 0.25 * abs(shiver), t), {"roof": {"position": (0, 2.6 * float(track(t, (1.0, 0), (1.1, 1, fast), (1.24, 0), (1.32, 0.35), (1.42, 0))), 0)}, f"pad_{side}": {"rotation": (0, 0, -s * 34 * lift)}, "house": {"rotation": (0, 0, 1.2 * shiver)}})
        high = np.array((23, 61, -3.0)) + (0.8 * shiver, 0, 0)
        spot = np.array((3.0, 5, -far))
        plant = np.array(FIST["at"], float)
        if t < 0.8:
            u = float(track(t, (0.08, 0), (0.5, 1)))
            at = plant * (1 - u) + high * u + np.array((9, 0, 0)) * math.sin(math.pi * u)
            hand = np.array((30 * math.sin(math.pi * min(1, 1.6 * u)) - 62 * u, -8 * (1 - u), 0))
            bend = np.array(FIST["bend"]) * (1 - u) + np.array((1, 0.1, 0.5)) * u
        elif t < 1.5:
            u = float(track(t, (0.8, 0), (1.0, 1, late)))
            at = high * (1 - u) + spot * u + np.array((0, 0, -16 - 12 * share)) * math.sin(math.pi * u)
            at[1] += 1.4 * float(track(t, (1.0, 0), (1.05, 1, fast), (1.12, 0)))
            hand = np.array((-62 * (1 - u), 0, 0))
            bend = np.array((1, 0.4, 0.3))
        else:
            u = home
            at = spot * (1 - u) + plant * u + np.array((4, 5, 0)) * math.sin(math.pi * u)
            hand = np.array((22 * math.sin(math.pi * u), -8 * u, 0))
            bend = np.array((1, 0.4, 0.3)) * (1 - u) + np.array(FIST["bend"]) * u
        RIG.solve(layer, {})
        x, y, z = RIG.where(f"arm_{side}1")
        far_off = np.linalg.norm(np.array((x * s, y, z)) - at)
        layer, arm = long_arm(layer, f"arm_{side}", at, max(0, far_off / 0.985 - UPPER_ARM - FOREARM), bend, hand)
        prop = float(track(t, (0.05, 0), (0.35, 1), (1.6, 1), (2.0, 0)))  # the other fist takes the weight and moves in
        rest = {**FIST, "at": tuple(plant + np.array((-3, 3 * math.sin(math.pi * min(1, max(0, (t - 0.05) / 0.3))) * (t < 0.35) + 3 * math.sin(math.pi * min(1, max(0, (t - 1.6) / 0.4))) * (t > 1.6), -4 - 5 * share)) * (prop, 1, prop))}
        feet = {f"leg_{side}": {**FOOT, "at": (7, 5, 6 - 2 * back + 1.5 * down)}, f"leg_{other}": {**FOOT, "at": (7, 5, 6 + 1 * back)}}
        return runner(layer), {f"arm_{side}": arm, f"arm_{other}": rest, **feet}
    return pose


def reach(t):
    """It goes down on its elbows and opens up. The tip of the runner tastes the air, slips back, and the whole carpet shoots out along the ground and lies there."""
    down = float(track(t, (0, 0), (0.4, 1), (1.6, 1), (2.25, 0)))
    wide = float(track(t, (0.15, 0), (0.45, 0.75), (0.84, 0.6), (0.92, 1.25, fast), (1.5, 1.05), (2.1, 0.7), (2.26, 0)))
    pull = float(track(t, (0.55, 0), (0.86, 1), (0.96, -0.6, fast), (1.3, 0), (1.55, 0), (1.75, 0.8), (2.2, 0)))
    clap = ring_out(t, 1.0, fall=0.16)
    layer = add(stand(0, -8.5 * down, 3 * down + 4 * pull, -5 * down - 5 * pull), eyes(0.86 + 0.16 * wide, at=(0, -0.8 * down), brow=-9 + 20 * down), lantern(1, 14 * wave(t, 0.8) * ring_out(t, 0.96, fall=0.6), 6 * wave(t, 1.1)), door(1), gape(wide), lock(1, 16 * wave(t, 0.5) * ring_out(t, 0.96, fall=0.4), -14 * pull),
                noren(16 * wide + 34 * clap - 22 * max(0, pull), t), rattle(0.9 * clap + 0.3 * max(0, pull), t), head(-4 * pull, 0, 0, 0.5))
    if t < 0.84:  # a tongue that tastes the air
        n = float(track(t, (0.22, 0), (0.5, 1), (0.66, 0.85), (0.84, 0)))
        if n < 0.03:
            line = None
        else:
            m = mouth(layer)
            edge = m[-1]
            lick = wave(t, 0.34)
            line = [*m[:2], m[1] * (1 - n) + edge * n, m[1] * (1 - n) + (edge + np.array((2.5 * lick, -1 + 2.5 * lick, -9))) * n, m[1] * (1 - n) + (edge + np.array((4 * lick, 4 + 3 * lick, -13))) * n]
            wide_at = (1.05, 1.15)
    else:
        out = float(track(t, (0.84, 0.0), (1.0, 1, fast), (1.5, 1), (1.62, 0.97), (2.2, 0, late)))
        if out < 0.02:
            line = None
        else:
            m = mouth(layer)
            edge = m[-1]
            tip = edge[2] + (-126 - edge[2]) * out
            wild = float(track(t, (0.84, 1), (1.0, 0.75), (1.1, 0), (1.5, 0), (1.62, 1), (2.2, 1)))  # its end is rolled up until it slaps down
            ripple = 3.4 * float(track(t, (1.0, 0), (1.05, 1), (1.5, 0)))
            ground = [(0, 0.7 + ripple * max(0, math.sin(7.5 * u - 22 * (t - 1.0))) * (0.2 < u < 0.95), edge[2] - 7 + (tip + 14 - edge[2] + 7) * u) for u in np.linspace(0, 1, 7)] if tip < edge[2] - 34 else [(0, 0.8 + (edge[1] - 0.8) * 0.4 * (1 - out), (edge[2] + tip) / 2)]
            line = [*m, *ground, (0, 0.8 + 3 * wild, tip), (0, 0.9 + 11 * wild, tip + 1.5 + 2 * wild), (0, 1 + 13 * wild, tip - 1 + 11 * wild)] if wild > 0.02 else [*m, *ground, (0, 0.7, tip)]
            wide_at = (1.05, 1.05 + 0.95 * min(1, 1.4 * out))
    fists = {n: {**FIST, "at": (23 + 5 * down, 5, -21 + 2 * down), "bend": (1, 0.2 + 0.5 * down, 0.6), "hand": (0, -8 + 22 * down, 0)} for n in ("arm_l", "arm_r")}
    feet = {n: {**FOOT, "at": (7 + 3 * down, 5, 6 - 1 * down), "bend": (0.4 + down, 0.4 * down, -1), "hand": (0, 12 + 16 * down, 0)} for n in ("leg_l", "leg_r")}
    return runner(layer, line, wide_at) if line is not None else runner(layer), {**fists, **feet}


# ================================================================ somebody inside

HOLD_DOOR = {  # the right fist lies across the door like a bar, the left one carries
    "arm_l": {**FIST, "at": (20, 5, -22)}, "arm_r": dict(at=(8, 23.5, -25), bend=(1, -0.6, -0.3), hand=(90, 0, 82)),
    "leg_l": {**FOOT, "at": (8, 5, 6)}, "leg_r": {**FOOT, "at": (8, 5, 4)},
}


def guest(t, wild=1.0):
    """From the house up, while somebody sits in it: the lights flicker, and the shadow in the windows is theirs now."""
    kick = wave(t, 0.5) + 0.5 * wave(t, 0.333, 0.2)
    return add(door(0), lock(0, 7 * wave(t, 0.5) * wild, 6 * abs(wave(t, 0.5, 0.1)) * wild), gape(0.05, 1), noren(-14 + 4 * wave(t, 1), t, 4, 0.5),
               eyes(1.0, 0.96, at=(1.2 * kick * wild, 0.5 * abs(wave(t, 0.5, 0.2)) * wild), size=1.35, brow=-14), lantern(1, 5 * wave(t, 1), 6 * wave(t, 0.667)),
               head(1.5 * wave(t, 1, 0.1) * wild, 1.6 * wave(t, 0.667) * wild, 1.8 * wave(t, 0.5, 0.15) * wild, 0.5), {"house": {"scale": (1 + 0.012 * wave(t, 1), 1 + 0.02 * wave(t, 1, 0.25), 1 + 0.015 * wave(t, 1))}}, rattle(0.16 * wild, t))


def full(t):
    return runner({k: v for k, v in guest(t).items() if k not in ("body", "pad_l", "pad_r")}), {}


def heavy(t):
    """With somebody inside it stands and rocks them, as one rocks a child that will not sleep."""
    r = wave(t, 1.5)
    body = add(stand(1.6 * r, -2 + 0.6 * wave(t, 0.75), 0, -3, 1.5 * r, 5 * r), {"upper": {"rotation": (6, 0, 0)}, "pad_r": {"rotation": (0, 0, 8)}, "pad_l": {"rotation": (0, 0, 2 * r)}})
    keep = ("body", "pad_l", "pad_r")
    return {k: v for k, v in body.items() if k in keep}, with_door(body, HOLD_DOOR)


def with_door(body, pose):
    """The fist that bars the door goes where the door goes."""
    RIG.solve(body, {})
    x, y, z = RIG.where("house", (-7.5, 12.5, -14.5))
    return {**pose, "arm_r": {**pose["arm_r"], "at": (-x, y, z)}}


def trudge(t):
    """It limps along on one fist and two feet; the other fist holds the door."""
    p = t % 1
    c = math.cos(2 * math.pi * (p - 0.03))
    hop = track(p, (0, -1), (0.08, -2.2), (0.3, 1.2), (0.52, -1.6), (0.75, 0.6), (1, -1))
    body = {k: v for k, v in add(stand(1.5, hop - 1.5, 2 * c, 6 * c - 1, 0, 5 * c), {"pad_r": {"rotation": (0, 0, 8)}}).items() if k != "upper"}
    z, up, u = fall(t, (0, 1, 2), -25, 0.6, 6)
    out = {**HOLD_DOOR, "arm_l": {**FIST, "at": (19, 5 + up, z), "hand": (track(u, (0, 0), (0.3, 36), (0.78, -14), (1, 0, late)), -8, 0)}}
    for side, a in (("l", 0.52), ("r", 0.36)):
        z, up, u = fall(t, (a - 1, a, a + 1), -2, 0.5, 4)
        out[f"leg_{side}"] = {**FOOT, "at": (7.5, 5 + up, z), "hand": (track(u, (0, 0), (0.25, 28), (0.8, -20), (1, 0)), 12, 0)}
    return body, with_door(body, out)


def swallow(t):
    """The tip curls round whoever stands there, the runner comes home, the door falls shut, the lock snaps to, and a lump goes down the house."""
    if t < 0.42:
        home = float(track(t, (0.06, 0), (0.42, 1, late)))
        wide, down = 1.1, 1.0
    else:
        home, wide, down = 1.0, float(track(t, (0.42, 1.3), (0.48, 0.0, late))), float(track(t, (0.42, 1), (0.9, 0)))
    shut = float(track(t, (0.4, 0), (0.46, 1)))
    lump = ring_out(t, 0.47, fall=0.2)
    gulp = float(track(t, (0.46, 0), (0.56, 1), (0.72, 0)))
    set_ = float(track(t, (0.5, 0), (0.95, 1)))
    layer = add(stand(0, -8.5 * down - 2 * set_ + 3 * gulp, 3 * down + 5 * gulp, -5 * down - 3 * set_ - 12 * gulp), scaled(guest(t, 0.8), shut) if shut > 0 else {}, gape(wide), head(-9 * gulp + 6 * set_, 0, 0, 0.6), lantern(1, 18 * wave(t, 0.6) * lump), rattle(1.2 * lump, t),
                {"house": {"scale": (1 + 0.1 * gulp, 1 - 0.08 * gulp, 1 + 0.12 * gulp)}, "roof": {"position": (0, 3 * float(track(t, (0.46, 0), (0.54, 1, fast), (0.7, 0))), 0)}})
    if shut <= 0:
        layer = add(layer, door(1), eyes(1.05, at=(0, -1), brow=12), lock(1, 0, 14 * home), noren(-24 * home, t))
    else:
        layer["door_l"], layer["door_r"], layer["lock"] = door(1 - shut)["door_l"], door(1 - shut)["door_r"], lock(1 - float(track(t, (0.44, 0), (0.56, 1))), 30 * wave(t, 0.3) * ring_out(t, 0.56, fall=0.2))["lock"]
    line = None
    if home < 0.98:
        m = mouth(layer)
        edge = m[-1]
        tip = edge[2] + (-124 - edge[2]) * (1 - home)
        curl = float(track(t, (0, 0.2), (0.08, 1)))
        ground = [(0, 0.8 + 5 * home * math.sin(math.pi * u) ** 2, edge[2] - 7 + (tip + 13 - edge[2] + 7) * u) for u in np.linspace(0, 1, 5)] if tip < edge[2] - 34 else [(0, 0.8 + (edge[1] - 0.8) * home, (edge[2] + tip) / 2)]
        line = [*m, *ground, (0, 1 + 2 * curl, tip), (0, 1 + 13 * curl, tip + 1), (0, 1 + 21 * curl, tip + 7 * curl), (0, 1 + 17 * curl, tip + 16 * curl)]
    keep = {n: blend(STANDING, HOLD_DOOR, set_)[n] for n in STANDING}
    out = {}
    for n in ("arm_l", "arm_r"):
        out[n] = mix(keep[n], {**FIST, "at": (28, 5, -19), "bend": (1, 0.7, 0.6), "hand": (0, 14, 0)}, down * (1 - set_))
    for n in ("leg_l", "leg_r"):
        out[n] = mix(keep[n], {**FOOT, "at": (10, 5, 5), "bend": (1.4, 0.4, -1), "hand": (0, 28, 0)}, down)
    if set_ > 0.98:
        out = with_door(layer, HOLD_DOOR)
    return runner(layer, line, (1.05, 1.9 - 0.7 * home)) if line is not None else runner(layer), out


def spit(t):
    """Out: everything flies open at once, the roof hops off and lands askew. Then it sits on the ground with its tongue out and the lights go round, until it shakes itself."""
    burst = float(track(t, (0, 0), (0.08, 1.35, fast), (0.4, 0.9), (0.7, 0.45), (2.0, 0.35), (2.3, 0)))
    kick = float(track(t, (0, 0), (0.12, 1, fast), (0.5, 0)))
    sit = float(track(t, (0.25, 0), (0.62, 1, late), (0.7, 0.92), (0.78, 1), (2.0, 1), (2.4, 0)))
    dizzy = float(track(t, (0.5, 0), (0.8, 1), (1.9, 1), (2.1, 0)))
    shake = wave(t, 0.11) * float(track(t, (2.05, 0), (2.15, 1), (2.32, 1), (2.45, 0)))
    turn_ = 2 * math.pi * t / 0.8
    askew = float(track(t, (0.08, 0), (0.4, 1), (2.05, 1), (2.3, 0)))
    thud = ring_out(t, 0.62, fall=0.16)
    layer = add(stand(0, -14 * sit + 2 * kick, 7 * kick + 3 * sit, -19 * kick - 13 * sit, 3 * math.cos(turn_) * dizzy + 5 * shake, 3 * math.sin(turn_) * dizzy + 5 * shake), head(4 * sit - 6 * kick + 3 * math.sin(turn_ - 0.6) * dizzy, 6 * shake, 5 * math.cos(turn_ - 0.6) * dizzy, 0.5),
                {"roof": {"rotation": (-6 * askew, 9 * askew, 13 * askew + 6 * shake), "position": (2 * askew, 8 * float(track(t, (0.04, 0), (0.2, 1, fast), (0.4, 0), (0.62, 0), (0.7, 0.3), (0.8, 0))) + 1.2 * askew, 0)}},
                eyes(1.05 - 0.1 * dizzy, 1.05 - 0.62 * dizzy, at=(1.4 * math.cos(turn_ * 1.5) * dizzy, 1.2 * math.sin(turn_ * 1.5) * dizzy), size=1 - 0.25 * dizzy, brow=-16 * dizzy), lantern(1, 26 * wave(t, 0.7) * ring_out(t, 0.1, fall=0.8), 20 * wave(t, 0.9) * ring_out(t, 0.62, fall=0.7)),
                door(track(t, (0, 0), (0.05, 1))), lock(track(t, (0, 0), (0.22, 1, fast)), 40 * wave(t, 0.45) * ring_out(t, 0.2, fall=0.5)), gape(burst), noren(60 * kick + 6, t), rattle(1.3 * max(thud, 0.8 * kick) + abs(shake), t))
    loll = float(track(t, (0, 0), (0.09, 1.5, fast), (0.45, 1), (1.95, 1), (2.15, 0)))
    line = None
    if loll > 0.04:
        m = mouth(layer)
        edge, a = m[-1], min(1, loll)
        fly = float(track(t, (0, 1), (0.12, 1), (0.5, 0)))
        far = 16 * loll + 4 * fly
        droop = np.array((3 + 2 * math.sin(turn_) * dizzy, max(0.7, edge[1] - 9), edge[2] - far * 0.55)) * (1 - fly) + np.array((0, edge[1] - 1, edge[2] - far * 0.6)) * fly
        tip = np.array((5 + 3 * math.sin(turn_) * dizzy, 0.7, edge[2] - far)) * (1 - fly) + np.array((0, edge[1] + 1, edge[2] - far * 1.3)) * fly
        line = [m[0], m[1], m[1] * (1 - a) + edge * a, m[1] * (1 - a) + droop * a, m[1] * (1 - a) + tip * a]
    slack = {"arm_l": dict(at=(30, 5, -10), bend=(0.6, 0.9, 0.4), hand=(0, 55, 0)), "arm_r": dict(at=(28, 5, -16), bend=(0.7, 0.8, 0.5), hand=(0, 38, 0)),
             "leg_l": dict(at=(11, 4.4, -8), bend=(0.5, 1, 0), hand=(-58, 22, 0)), "leg_r": dict(at=(10, 4.4, -9), bend=(0.5, 1, 0), hand=(-50, 30, 0))}
    out = blend(STANDING, slack, sit)
    for n in ("arm_l", "arm_r"):
        x, y, z = out[n]["at"]
        out[n] = {**out[n], "at": (x + 5 * kick, y + 6 * kick * (1 - sit), z)}
    return runner(layer, line, (1.05, 1.15)) if line is not None else runner(layer), out


# ================================================================ after dark

def curfew(t):
    """It draws the shutters, puts the lights out, and swings between its fists like a bell; the lock is the clapper."""
    shut = float(track(t, (0.15, 0), (0.6, 1, late)))
    dark = float(track(t, (0.62, 1), (0.66, 0))), float(track(t, (0.74, 1), (0.78, 0))), float(track(t, (0.86, 1), (0.9, 0)))
    up = float(track(t, (0.1, 0), (0.7, 1), (2.75, 1), (2.98, 0)))
    swing = float(track(t, (0, 0), (0.62, -1), (0.9, 1, late), (1.4, -1), (1.7, 1, late), (2.18, -1), (2.5, 1.15, late), (2.8, 0)))
    hit = ring_out(t, 0.9, 1.7, 2.5, fall=0.14)
    layer = add(stand(0, 3.5 * up, 5 * swing * up, 13 * swing * up - 2 * up), {"house": {"rotation": (5 * swing * up, 0, 0)}, "roof": {"position": (0, 1.6 * hit, 0)}}, head(-5 * swing * up, 0, 0, 0.8),
                eyes(0.86 * (1 - shut), 0.86 * (1 - shut), dark[0], dark[1], brow=-9 * (1 - shut)), lantern(dark[2], -30 * swing * up + 10 * wave(t, 0.2) * hit), door(1 - float(track(t, (0.3, 0), (0.6, 1)))), lock(1, 6 * wave(t, 0.3) * hit, 46 * swing * up), gape(0.1 * hit, 1), noren(-10 * swing * up, t), rattle(0.9 * hit, t))
    fists = {n: {**FIST, "at": (22, 5, -14), "bend": (1, 0, 0.5)} for n in ("arm_l", "arm_r")}
    feet = {n: {**FOOT, "at": (7, 5 + 2.5 * up * max(0, -swing), 6 + 4 * swing * up), "hand": (16 * up * max(0, -swing), 12, 0)} for n in ("leg_l", "leg_r")}
    out = blend(STANDING, {**fists, **feet}, up)
    return runner(layer), {**out, **{n: feet[n] for n in feet}}


def knock(t):
    """It stands behind you in the dark and raps on its own door, three times, because one knocks before one comes in, and holds its head aside to listen. Then the lights go on."""
    raps = (0.5, 0.9, 1.3)
    lit = float(track(t, (1.52, 0), (1.56, 1)))
    up = float(track(t, (0, 0), (0.34, 1), (1.45, 1), (1.85, 0)))
    tap = taps(t, raps, 0.2)
    hit = ring_out(t, *raps, fall=0.08)
    tilt = float(track(t, (0.2, 0), (0.5, 0.5), (0.75, 1), (1.4, 1.1), (1.55, -0.3), (1.8, 0)))
    glad = float(track(t, (1.5, 0), (1.6, 1), (1.9, 0.4)))
    layer = add(stand(1.5 * up, 0.6 * hit, 0, 2 * up - 3 * glad, 0, 2 * up), head(5 * up - 8 * glad, -5 * tilt, 11 * tilt, 0.4), eyes(track(t, (0, 0.1), (1.5, 0.1), (1.56, 1.08), (1.9, 0.86)), track(t, (0, 0.1), (1.46, 0.1), (1.54, 1.08), (1.9, 0.86)), lit, lit, at=(0, -0.6), brow=-10),
                lantern(lit, 8 * wave(t, 0.5) * hit, 4 * wave(t, 1)), door(track(t, (1.55, 0), (1.8, 1))), lock(1, 14 * wave(t, 0.3) * hit), gape(0.5 * glad, 1), noren(3 + 9 * hit, t), rattle(0.35 * hit + 0.6 * ring_out(t, 1.55), t), {"house": {"position": (0, 0, 0.6 * hit)}, "pad_r": {"rotation": (0, 0, 14 * up)}})
    rap = touch(layer, "house", (-3.5, 13.5, -6.6), (-0.75, 0.1, 0.8), "r", 6 * tap)
    return runner(layer), {**limbs(), "arm_r": mix(FIST, rap, up)}


def lunge(t):
    """The door goes up as far as it will, it draws the house back like a bow, springs, and snaps. Then it stands there with its mouth open and pants."""
    wide = float(track(t, (0.06, 0), (0.22, 0.8, fast), (0.9, 1.15), (1.05, 1.5), (1.2, 1.4), (1.25, 0.0, late), (1.36, 0.55, fast), (1.95, 0.5), (2.06, 0)))
    back = float(track(t, (0.1, 0), (0.75, 1), (0.98, 1.1), (1.06, 0, fast)))
    leap = float(track(t, (0.98, 0), (1.1, 1, fast), (1.25, 0.9), (1.5, 0)))
    pant = wave(t, 0.3) * float(track(t, (1.4, 0), (1.55, 1), (1.95, 1), (2.05, 0)))
    shiver = wave(t, 0.09) * float(track(t, (0.5, 0), (0.9, 1), (1.0, 0)))
    snap = ring_out(t, 1.25, fall=0.16)
    layer = add(stand(0, -3 * back + 3 * leap - 2 * snap + 0.6 * pant, 10 * back - 7 * leap, -9 * back + 9 * leap + 4 * snap + 1.5 * pant, 0, 0.9 * shiver), head(3 * back - 5 * leap + 2 * pant, 0, 1.2 * shiver, 0.5), eyes(1.05 - 0.3 * snap, at=(0, -0.4), size=1 - 0.25 * back - 0.2 * leap, brow=16), door(track(t, (0.05, 0.98), (0.15, 1), (1.22, 1))),
                lantern(1, -20 * back + 34 * wave(t, 0.7) * ring_out(t, 1.05, fall=0.5), 8 * wave(t, 0.9)), lock(1, 20 * wave(t, 0.4) * ring_out(t, 1.25, fall=0.4), -26 * back + 30 * leap), gape(wide), noren(-18 * back + 45 * leap + 14 * max(0, pant) + 30 * snap, t), rattle(1.2 * snap + 0.3 * back + 0.5 * leap, t),
                {"roof": {"position": (0, 2.4 * float(track(t, (1.25, 0), (1.33, 1, fast), (1.5, 0))), 0)}})
    tongue = float(track(t, (0.14, 0), (0.4, 0.5), (0.95, 0.35), (1.08, 1.1, fast), (1.2, 0.9), (1.25, 0), (1.42, 0), (1.55, 0.55), (1.95, 0.5), (2.05, 0)))
    line = None
    if tongue > 0.03:
        m = mouth(layer)
        edge = m[-1]
        lick = wave(t, 0.3)
        line = [m[0], m[1], m[1] * (1 - min(1, tongue * 1.6)) + edge * min(1, tongue * 1.6), m[1] * (1 - tongue) + (edge + np.array((1.5 * lick, 1 - 5 * (1 - leap) + lick, -8))) * tongue, m[1] * (1 - tongue) + (edge + np.array((2.5 * lick, 5 * leap - 6 * (1 - leap) + 2 * lick, -14))) * tongue]
    fly = max(0.0, float(track(t, (0.98, 0), (1.05, 1), (1.2, 1), (1.3, 0))))
    arms = {}
    for n, v in (("arm_l", 0), ("arm_r", 0.03)):
        go = float(track(t, (0.96 + v, 0), (1.08 + v, 1, fast), (1.22 + v, 1), (1.32 + v, 0.35, late), (1.75 + v, 0)))
        arms[n] = {**FIST, "at": (23 + 3 * back + 3 * go, 5 + 9 * go * (1 - 0.55 * go), -21 - 13 * go), "hand": (-16 * go, -8, 0)}
    feet = {n: {**FOOT, "at": (7 + back, 5 + 3 * fly, 6 + 2 * back + 7 * fly), "hand": (34 * fly, 12, 0)} for n in ("leg_l", "leg_r")}
    return runner(layer, line, (1.05, 1.15)) if line is not None else runner(layer), {**arms, **feet}


MUFFLED = {"arm_l": dict(at=(10, 26, -26), bend=(1, -0.4, -0.2), hand=(84, 0, 78)), "arm_r": dict(at=(9, 20, -32), bend=(1, -0.4, -0.2), hand=(84, 0, 88)), "leg_l": FOOT, "leg_r": FOOT}


def door_hit(t):
    """The door has come down on its own tongue. It squeezes the shutters shut, claps both fists over its mouth and hops on the spot."""
    hurt = float(track(t, (0, 0), (0.06, 1, fast), (1.55, 1), (1.95, 0)))
    crash = float(track(t, (0, 0), (0.07, 1, fast), (0.32, 0)))
    held = float(track(t, (0.22, 0), (0.5, 1), (1.5, 1), (1.85, 0)))
    hop = [0.55, 0.9, 1.25]
    air = max(math.sin(math.pi * min(1, max(0, (t - a) / 0.27))) for a in hop)
    land = ring_out(t, *[a + 0.27 for a in hop], fall=0.09)
    side = float(track(t, (0.5, 0), (0.7, 1), (0.95, -1), (1.3, 1), (1.6, 0)))
    layer = add(stand(1.5 * side * held, 6 * air * held - 2.5 * land * held - 1.5 * crash, 9 * crash, -20 * crash + 5 * held, 0, 5 * side * held), head(-8 * crash + 4 * held, 0, 7 * side * held + 3 * wave(t, 0.12) * crash, 0.6), eyes(0.86 - 0.86 * hurt + 0.08 * land, 0.86 - 0.86 * hurt + 0.05 * land, brow=-9 - 14 * hurt),
                lantern(1, 26 * wave(t, 0.6) * ring_out(t, 0.05, fall=0.9), 14 * wave(t, 0.45) * held), door(track(t, (0, 1), (0.04, 0.12), (1.5, 0.12), (1.8, 1))), lock(1, 30 * wave(t, 0.36) * ring_out(t, 0.05, fall=0.7)), gape(track(t, (0, 0.9), (0.05, 0.12), (1.5, 0.12), (1.9, 0.05)), 1), noren(24 * crash + 4, t), rattle(1.2 * crash + 0.8 * land * held, t),
                {"roof": {"position": (0, 5 * float(track(t, (0.03, 0), (0.14, 1, fast), (0.3, 0))) + 2.4 * land * held, 0), "rotation": (0, 6 * hurt * (t < 1.6), 0)}})
    out = float(track(t, (0, 1.4), (0.08, 1.1), (1.5, 1), (1.75, 0)))
    line = None
    if out > 0.03:
        m = mouth(layer)
        edge, a = m[-1], min(1, out)
        throb = 1 + 0.12 * wave(t, 0.35)
        line = [m[0], m[1], m[1] * (1 - a) + edge * a, m[1] * (1 - a) + (edge + np.array((0.8 * side, -5, -3.5 * throb))) * a, m[1] * (1 - a) + (edge + np.array((1.5 * side + 2 * wave(t, 0.2) * crash, -11 * throb, -3))) * a]
    pose = blend(STANDING, MUFFLED, {"arm_l": held, "arm_r": held})
    for n in ("arm_l", "arm_r"):
        x, y, z = pose[n]["at"]
        pose[n] = {**pose[n], "at": (x + 7 * math.sin(math.pi * held) * (held < 1), y + (6 * air * held - 2.5 * land * held) * held, z + 9 * crash * (1 - held))}
    for i, n in enumerate(("leg_l", "leg_r")):
        pose[n] = {**FOOT, "at": (7, 5 + 5 * air * held, 6), "hand": (24 * air * held, 12, 0)}
    return runner(layer, line, (1.05, 1.2)) if line is not None else runner(layer), pose


def cough(t):
    """Soot in the flue: it draws breath, coughs three times into its fist, and the vent jumps on the roof."""
    beats = (0.55, 0.8, 1.05)
    draw = float(track(t, (0, 0), (0.42, 1), (0.55, 0, late)))
    hack = max(float(track(t, (b - 0.05, 0), (b, 1, fast), (b + 0.17, 0))) for b in beats) * (1.25 if t > 1.0 else 1)
    pop = max(float(track(t, (b - 0.01, 0), (b + 0.05, 1, fast), (b + 0.18, 0))) for b in beats) * (1.5 if t > 1.0 else 1)
    fist = float(track(t, (0.12, 0), (0.45, 1), (1.18, 1), (1.45, 0)))
    layer = add(stand(0, 1.8 * draw - 2.2 * hack, 3 * draw - 2 * hack, -10 * draw + 11 * hack, 0, -2 * fist), head(-9 * draw + 12 * hack, 6 * fist, 0, 0.3), eyes(0.86 + 0.15 * draw - 0.86 * min(1, hack * 1.3), at=(0, draw), brow=-14), lantern(1, 24 * wave(t, 0.5) * ring_out(t, *beats, fall=0.3), 6 * wave(t, 0.8)), door(1), lock(1, 0, 24 * hack - 14 * draw),
                gape(0.35 * draw + 0.5 * hack), noren(-20 * draw + 46 * hack, t), rattle(0.9 * pop, t), {"vent": {"position": (0, 5.5 * pop, 0), "rotation": (8 * pop, 0, 13 * pop)}, "roof": {"position": (0, 1.4 * pop, 0)}, "house": {"scale": (1 + 0.03 * draw - 0.02 * hack, 1 + 0.04 * draw - 0.05 * hack, 1 + 0.03 * draw)}})
    into = dict(at=(9, 23 - 2.5 * hack, -29 - 3 * hack), bend=(1, -0.4, -0.2), hand=(84, 0, 84))
    return runner(layer), {**limbs(), "arm_r": mix(FIST, into, fist)}


def stagger(t):
    """A blow it did not see coming: the head goes, the arms catch the house, the tiles come last."""
    hit = float(track(t, (0, 0), (0.08, 1, fast), (0.26, 0.85), (0.7, 0)))
    late_ = float(track(t, (0.08, 0), (0.2, 1, fast), (0.5, 0.2), (0.75, 0)))
    layer = add(stand(3 * hit, -2.5 * hit, 6 * hit, -12 * hit, 7 * hit, -9 * hit), head(-10 * hit, 6 * hit, -11 * hit, 0.5), eyes(0.86 + 0.15 * hit, 0.86 - 0.7 * hit, at=(1.2 * wave(t, 0.25) * hit, 0), size=1 - 0.2 * hit, brow=-18 * hit - 9 * (1 - hit)), lantern(1, 30 * wave(t, 0.6) * ring_out(t, 0.05, fall=0.4), 26 * wave(t, 0.5) * ring_out(t, 0.05, fall=0.4)), door(1),
                lock(1, 34 * wave(t, 0.36) * ring_out(t, 0.05, fall=0.4)), gape(0.4 * hit), noren(20 * hit, t), rattle(1.3 * late_, t), {"roof": {"position": (1.5 * late_, 3 * late_, 0), "rotation": (0, 8 * late_, 0)}})
    slip = float(track(t, (0.04, 0), (0.2, 1), (0.4, 1), (0.66, 0)))
    hop = math.sin(math.pi * float(track(t, (0.04, 0), (0.2, 1)))) + math.sin(math.pi * float(track(t, (0.44, 0), (0.66, 1))))
    return runner(layer), {**limbs(), "arm_l": {**FIST, "at": (23 + 5 * slip, 5 + 4 * hop, -21 + 6 * slip)}, "arm_r": {**FIST, "at": (23 - 2 * slip, 5, -21 + 2 * slip)}, "leg_r": {**FOOT, "at": (7 + 2 * slip, 5 + 3 * hop, 6 + 4 * slip)}}


# ================================================================ housework

def shutter(t):
    """One shutter hangs askew. It feels for it, knocks it straight, pats it. It drops again."""
    crooked = float(track(t, (0, 0), (0.12, 1, fast), (0.2, 0.8), (1.02, 0.8), (1.1, 0, late), (1.95, 0), (2.05, 0.8, late), (2.12, 0.6), (2.35, 0)))
    up = float(track(t, (0.15, 0), (0.7, 1), (1.7, 1), (2.15, 0)))
    tap = taps(t, (1.1, 1.36, 1.56))
    hit = ring_out(t, 1.1, 1.36, 1.56, fall=0.09)
    sigh = float(track(t, (2.05, 0), (2.2, 1), (2.4, 0.2)))
    look = track(t, (0.1, (0, 0)), (0.3, (-1.3, 0.5)), (1.6, (-1.3, 0.5)), (1.8, (0, 0)), (2.05, (-1.3, 0.4)), (2.35, (0, 0)))
    layer = add(stand(2 * up, 0.5 * hit, 0, -4 * up + 4 * sigh, 0, 3 * up), head(-3 * up + 7 * sigh, -9 * up, -7 * up + 6 * sigh + 1.5 * hit, 0.4), eyes(0.86, 0.86, at=look), calm(t), door(1), gape(0.06), rattle(0.45 * hit, t),
                {"lid_r": {"rotation": (34 * crooked, 0, -30 * crooked)}, "pad_r": {"rotation": (0, 0, 34 * up)}})
    hand = touch(layer, "win_r", (-9.5, 21.5, -11), (-0.55, 0.35, 0.75), "r", 6 * tap, (1, -0.6, -0.3))
    return runner(layer), {**limbs(), "arm_r": mix(FIST, hand, up)}


def polite(t):
    """It notices that its door stands open, looks about whether anybody saw, closes it with one finger's care and pats it."""
    seen = track(t, (0, (0, 0)), (0.25, (0, -1.4)), (0.55, (0, -1.4)), (0.7, (-1.4, 0)), (0.95, (1.4, 0)), (1.15, (0, -1.2)), (1.7, (0, -1.2)), (1.95, (0, 0)))
    shut = float(track(t, (0.75, 0), (1.28, 1, late), (1.85, 1), (2.15, 0)))
    up = float(track(t, (0.35, 0), (0.75, 1), (1.7, 1), (2.05, 0)))
    pat = taps(t, (1.46, 1.64), 0.12)
    hit = ring_out(t, 1.3, 1.46, 1.64, fall=0.08)
    layer = add(stand(1.2 * up, -0.5 * up, 0, 4 * up, 0, 2 * up), calm(t), head(9 * float(track(t, (0.1, 0), (0.3, 1), (0.6, 0.6), (1.1, 1), (1.7, 1), (2.0, 0))), 7 * float(track(t, (0.55, 0), (0.72, 1), (0.95, -1), (1.15, 0))), 3 * up, 0.35), eyes(0.86, at=seen, brow=-16 * up - 9 * (1 - up)), door(1 - shut), gape(0.02, 1 - shut), noren(-8 * up, t), rattle(0.25 * hit, t), {"pad_r": {"rotation": (0, 0, 10 * up)}})
    push = touch(layer, "house", (-7.5 + 4.5 * shut, 12.5, -6.6), (-0.7, 0.1, 0.8), "r", 5 * pat)
    return runner(layer), {**limbs(), "arm_r": mix(FIST, push, up)}


def wipe(t):
    """A spot on the porch. It bends down, wipes it with a cloth, three strokes, looks at it from close by, one more."""
    up = float(track(t, (0.05, 0), (0.45, 1), (1.95, 1), (2.35, 0)))
    x = float(track(t, (0.45, 7), (0.72, -7), (0.98, 7), (1.24, -6), (1.4, -1), (1.7, -1), (1.8, 3), (1.88, -3), (1.96, 2)))
    close = float(track(t, (1.3, 0), (1.45, 1), (1.68, 1), (1.85, 0.3), (2.1, 0)))
    layer = add(stand(-1.0 * up, -3 * up, 2 * up, 5 * up, 0, -2 * up + 0.12 * x * up), calm(t), head(13 * up + 5 * close, 0.7 * x * up, 0, 0.25), eyes(0.9 - 0.3 * close, at=(0.16 * x * up, -1.4 * up), brow=-6), door(1), gape(-0.1 * up, 1 - up), {"pad_l": {"rotation": (0, 0, -6 * up)}})
    RIG.solve(layer, {})
    p = RIG.where("jaw", (x, 7, -11))
    rag = dict(at=(p[0] + 2, p[1] + 5.5, p[2] - 1), bend=(1, 0.3, -0.3), hand=(4, 24, 0))
    if up > 0.3:
        A, o = RIG.world["house"]
        q = flipx(A.T @ (flipx(np.array(p) + (0, 0.7, -1)) - o))
        layer = add(layer, {"cloth": {"position": q - np.array(K["cloth"].pivot), "rotation": (0, 8 * wave(t, 0.52), 0), "scale": (1.9, 1, 2.1)}})
    return runner(layer), {**limbs(), "arm_l": mix(FIST, rag, up)}


# ================================================================ the end

def fade(t):
    """Morning. It folds its arms where the wood was, sits down, one light after the other goes out, the lantern last, and it is an old house that sinks into its own dust."""
    k = float(track(t, (0.15, 0), (0.95, 1)))
    sink = float(track(t, (2.05, 0), (2.95, 1, late)))
    thud = ring_out(t, 0.95, fall=0.16)
    glow = lambda a: float(track(t, (a, 1), (a + 0.05, 0)))
    layer = add(scaled(stand(), 1 - k), eyes(track(t, (0, 0.86), (0.9, 0.6), (1.2, 0.8)), track(t, (0, 0.86), (0.9, 0.6), (1.2, 0.8)), glow(1.15), glow(1.45), at=(0, -0.8 * k), brow=-12 * (1 - k)), lantern(glow(1.8), 8 * wave(t, 1), 14 * wave(t, 0.9) * ring_out(t, 0.95, fall=0.6)), door(1 - float(track(t, (0.4, 0), (0.85, 1)))), lock(1 - float(track(t, (0.7, 0), (1.0, 1)))), gape(0, 1 - float(track(t, (0.4, 0), (0.7, 1)))), noren(3, t),
                rattle(0.8 * thud + 0.5 * sink, t), {"root": {"scale": (1 + 0.05 * sink, 1 - 0.9 * sink, 1 + 0.05 * sink)}, "roof": {"rotation": (0, 0, 7 * sink)}})
    out = blend(STANDING, SITTING, {"arm_l": float(track(t, (0.15, 0), (0.75, 1))), "arm_r": float(track(t, (0.3, 0), (0.92, 1))), "leg_l": k, "leg_r": k})
    for n, a, b in (("arm_l", 0.15, 0.75), ("arm_r", 0.3, 0.92)):
        h = math.sin(math.pi * float(track(t, (a, 0), (b, 1))))
        x, y, z = out[n]["at"]
        out[n]["at"] = (x + 9 * h, y + 5 * h, z)
    return runner(layer), out


def die(t):
    """A pop-up book that somebody shuts: it throws up its arms, the walls go flat, it lies down, and the arms are folded over it one after the other. A lit window is the last thing between the pages."""
    gasp = float(track(t, (0, 0), (0.12, 1, fast), (0.32, 0)))
    lay = float(track(t, (0.24, 0), (0.6, 1, late), (0.66, 0.95), (0.72, 1)))
    thin = float(track(t, (0.2, 0), (0.56, 1)))
    layer = add(scaled(stand(), 1 - lay), {"body": {"position": (0, 2.5 * gasp - 12.4 * lay, -20 * lay), "rotation": (-10 * gasp - 90 * lay, 0, 5 * gasp)}, "house": {"scale": (1 + 0.05 * thin, 1, 1 - 0.94 * thin), "position": (0, 0, -9 * lay)}}, head(-10 * gasp, 0, 0, 0.6),
                eyes(1.05 - 1.05 * thin * (t < 0.72), 1.05 - 1.05 * thin, 1 - float(track(t, (0.92, 0), (0.95, 1))), 1 - float(track(t, (0.4, 0), (0.44, 1))), size=1 - 0.4 * gasp, brow=-18), lantern(1 - float(track(t, (0.24, 0), (0.28, 1)))), door(1), lock(1, 40 * gasp), gape(0.8 * gasp), noren(30 * gasp, t), rattle(1.2 * gasp, t),
                {"roof": {"position": (0, 4 * gasp, 0)}, "pad_l": {"rotation": (0, 0, 60 * thin)}, "pad_r": {"rotation": (0, 0, -60 * thin)}, "arm_l1": {"scale": (1, 1, 1 - 0.45 * lay)}, "arm_r1": {"scale": (1, 1, 1 - 0.45 * lay)}})
    up = {**FIST, "at": (30, 46, -14), "bend": (1, 0.2, 0.4), "hand": (-50, 10, 0)}
    wide = dict(at=(43, 5, -6), bend=(0.3, 0.6, -0.6), hand=(0, 90, 0))
    over = {"arm_l": dict(at=(1, 8, -4), bend=(0.3, 0, 1), hand=(0, -90, 0)), "arm_r": dict(at=(2, 13, 6), bend=(0.5, 0, -1), hand=(0, -90, 0))}
    out = {}
    for n, a in (("arm_l", 0.62), ("arm_r", 0.74)):
        pose = mix(FIST, up, gasp) if t < 0.12 else mix(mix(FIST, up, gasp), wide, float(track(t, (0.14, 0), (0.56, 1))))
        out[n] = mix(pose, over[n], float(track(t, (a, 0), (a + 0.2, 1, late))))
        x, y, z = out[n]["at"]
        out[n]["at"] = (x, y + 20 * math.sin(math.pi * float(track(t, (a, 0), (a + 0.2, 1, late)))), z)
    for n in ("leg_l", "leg_r"):
        out[n] = mix(FOOT, dict(at=(6, -3, -10), bend=(0.4, 0.3, -1), hand=(60, 10, 0)), lay)
    return runner(layer), out


# ================================================================ all of them

COARSE = {  # how much a track may be off: (start of the bone's name: degrees, units). No fist or foot strays more than a fortieth of a block, and the file is a fifth smaller.
    "arm_": (0.45, 0.05), "fist_": (0.9, 0.05), "body": (0.4, 0.08), "upper": (0.6, 0.08),
    "leg_": (0.45, 0.05), "foot_": (0.8, 0.05), "noren": (1.6, 0.1), "lamp": (1.2, 0.1), "lock": (1.6, 0.12), "tile_": (1.0, 0.1), "tip_": (1.6, 0.1), "vent": (1.6, 0.15), "ridge": (1, 0.1), "roof": (0.45, 0.12), "lid_": (1.6, 0.1),
    "shade_": (1, 0.12), "jaw": (0.7, 0.1), "teeth": (1.2, 0.1), "lip": (0.5, 0.1), "run": (0.9, 0.14), "door_": (1, 0.08), "pad_": (0.8, 0.1), "knuckle_": (1, 0.1),
}


def thin(clip):
    """Leaves out keys that nobody would miss, and digits that nobody would see."""
    for name, channels in clip["bones"].items():
        turn_, move = next((v for k, v in COARSE.items() if name.startswith(k)), (None, None))
        for channel, keys in channels.items():
            if turn_ is None or not isinstance(keys, dict):
                continue
            times, rows = list(keys), [np.array(v, float) for v in keys.values()]
            keep = reduce([float(t) for t in times], rows, {"rotation": turn_, "position": move, "scale": 0.012}[channel])
            digits = {"rotation": 1, "position": 2, "scale": 3}[channel]
            channels[channel] = {times[i]: [int(x) if x == int(x) else x for x in (round(float(v), digits) for v in rows[i])] for i in keep}
    return clip


def knuckles(pose):
    """In the poses here a hand or foot tips its front down with a positive pitch, as every other bone does; the kit counts hands the other way."""
    def turned(t):
        body, out = pose(t)
        return body, {n: {**p, "hand": (-p["hand"][0], p["hand"][1], p["hand"][2])} for n, p in out.items()}
    return turned


def animations(rig):
    global RIG
    RIG = rig
    plan = {  # clip: (pose, seconds, frames a second, loop)
        "house": (house, 8, 8, True), "wake": (wake, 2.4, 25, HOLD), "idle": (idle, 6, 16, True), "walk": (walk, 2, 24, True), "reach": (reach, 2.4, 25, HOLD), "swallow": (swallow, 1.2, 25, HOLD), "full": (full, 2, 20, True), "heavy": (heavy, 1.5, 12, True), "trudge": (trudge, 1, 24, True),
        "spit": (spit, 2.5, 20, HOLD), "curfew": (curfew, 3, 20, HOLD), "knock": (knock, 1.9, 25, HOLD), "lunge": (lunge, 2.25, 25, HOLD), "door_hit": (door_hit, 2, 25, HOLD), "cough": (cough, 1.5, 25, HOLD), "stagger": (stagger, 0.8, 25, HOLD),
        "shutter": (shutter, 2.4, 20, HOLD), "polite": (polite, 2.2, 20, HOLD), "wipe": (wipe, 2.4, 20, HOLD), "fade": (fade, 3, 16, HOLD), "die": (die, 1, 25, HOLD),
    }
    for side, s in SIDES:
        for name, far in (("near", NEAR), ("middle", MIDDLE), ("far", FAR)):
            plan[f"slam_{side}_{name}"] = (slam(s, far), 2.1, 20, HOLD)
    clips = {}
    for name, (pose, *how) in plan.items():
        LAST.clear()
        clips[name] = thin(rig.bake(knuckles(pose), *how))
    clips["walk"]["anim_time_update"] = clips["trudge"]["anim_time_update"] = "variable.walk"
    for name in ("house", "idle", "full", "heavy"):
        clips[name]["anim_time_update"] = "variable.t"
    yaw, pitch = "math.clamp(query.target_y_rotation, -60.0, 60.0)", "math.clamp(query.target_x_rotation, -35.0, 35.0)"
    clips["look"] = {"loop": True, "bones": {  # the shadows in the windows go first, then the head, then the roof; the lantern swings after
        "house": {"rotation": [f"{pitch} * 0.12", f"{yaw} * 0.18", f"{yaw} * 0.05"]}, "upper": {"rotation": [f"{pitch} * 0.45", f"{yaw} * 0.42", f"{yaw} * 0.16"]}, "roof": {"rotation": [0, f"{yaw} * 0.08", f"{yaw} * 0.1"]},
        "shade_l": {"position": [f"{yaw} * -0.03", f"{pitch} * -0.03", 0]}, "shade_r": {"position": [f"{yaw} * -0.03", f"{pitch} * -0.03", 0]}, "lamp": {"rotation": [0, 0, "variable.swing * -0.6"]}, "lock": {"rotation": [0, 0, "variable.swing * -0.8"]},
    }}
    clips["jolt"] = {"loop": True, "bones": {  # variable.beat jumps to 1 whenever the script changes jjk:beat, and dies away
        "door_l": {"position": [0, 0, "variable.beat * -0.9"]}, "door_r": {"position": [0, 0, "variable.beat * -0.9"]}, "house": {"scale": ["1.0 + variable.beat * 0.03", 1, "1.0 + variable.beat * 0.05"]}, "roof": {"position": [0, "variable.beat * 0.9", 0]},
        "lamp": {"rotation": ["variable.beat * 9.0", 0, 0]}, "lock": {"rotation": ["variable.beat * -26.0", 0, "math.sin(variable.beat * 540.0) * 14.0"]}, "noren2": {"rotation": ["variable.beat * -16.0", 0, 0]},
    }}
    clips["hurt"] = {"loop": True, "bones": {
        "house": {"rotation": ["variable.hit * -5.0", 0, "math.sin(variable.hit * 540.0) * 4.0"]}, "upper": {"rotation": ["variable.hit * -9.0", 0, "math.sin(variable.hit * 420.0) * 10.0"]}, "roof": {"rotation": [0, "variable.hit * 6.0", "math.sin(variable.hit * 360.0) * 9.0"], "position": [0, "variable.hit * 3.0", 0]},
        "lid_l": {"rotation": ["variable.hit * 62.0", 0, 0]}, "lid_r": {"rotation": ["variable.hit * 74.0", 0, 0]}, "lamp": {"rotation": ["variable.hit * 30.0", 0, 0]}, "lock": {"rotation": [0, 0, "math.sin(variable.hit * 540.0) * 30.0"]},
        "tile_l2": {"rotation": [0, 0, "variable.hit * -12.0"]}, "tile_r2": {"rotation": [0, 0, "variable.hit * 12.0"]}, "tile_f2": {"rotation": ["variable.hit * -10.0", 0, 0]},
    }}
    return clips


def main():
    build()
    K.save(animations(K.rig()))


if __name__ == "__main__":
    main()

"""The street inside the Grand Opening: ten shopfronts, the roof, the stage with the prize board."""
import math

import numpy as np

from .core import C, Anim, Model, col, faces, flat, mix, paint, rng, save_anims, surface, variants
from .draw import D, mural
from .palette import BRASS, CREAM, GALV, INK, LAMP, LEAF, NIGHT, PAPER, RUBBER, RUST, STEEL, TEAL, TILE, VERMIL, WALLP, WOOD, G

# kind: sign text, sign colour, awning stripes, what stands at the door
SHOPS = {
    "umbrella": ("UMBRELLAS", "#2f567a", ("#c8432f", "#efdcae"), "stand"),
    "fish": ("FRESH FISH", "#1f5a57", ("#3c6a8c", "#e8e2cc"), "crates"),
    "ramen": ("NOODLES", "#8c2f26", ("#e0a63a", "#8c2f26"), "stool"),
    "lamp": ("LAMPS", "#23304a", ("#e0a63a", "#23304a"), "board"),
    "bell": ("BELLS", "#3f6a4c", ("#3f6a4c", "#efdcae"), "pots"),
    "key": ("KEYS CUT", "#9a5f22", ("#a86b2a", "#2a2a33"), "board"),
    "glasses": ("SPECTACLES", "#56506e", ("#8fc2cf", "#f2ead2"), "pots"),
    "bath": ("BATH HOUSE", "#2e5f86", ("#2e5f86", "#f2ead2"), "stool"),
    "clock": ("CLOCKS", "#6a3150", ("#6a3150", "#d9b56a"), "crates"),
    "star": ("PRIZES", "#a5352a", ("#b5392b", "#f1b23c"), "stand"),
}


def lamp_px(c, lit, glow=40):
    """A pixel that belongs to a light: glows when the street is open, dull when it is not."""
    c = col(c)
    return c[:3] + (glow,) if lit else tuple(int(v) for v in mix(c, "#2a2430", .62)[:3]) + (255,)


def lantern_skin(lit, body="#ff6a3c", mark=True):
    def f(face, w, h):
        c = C(w, h)
        for y in range(h):
            t = y / max(1, h - 1)
            k = 1 - abs(t - .5) * 1.1
            base = mix(body, "#ffe9b0", max(0, k - .25) * .85)
            if y % 3 == 2:
                base = mix(base, "#6a1c14", .28)
            for x in range(w):
                e = abs(x / max(1, w - 1) - .5)
                c.a[y, x] = lamp_px(mix(base, "#8a2416", max(0, e - .25) * 1.2), lit, int(36 + 40 * e))
        if mark and face in ("north", "south") and w >= 7:
            x, y = w // 2 - 1, h // 2 - 2
            for dx, dy in ((0, 0), (2, 0), (1, 1), (0, 2), (2, 2), (1, 3)):
                c.px(x + dx, y + dy, lamp_px("#5a1610", lit, 90))
        return c
    return f


def lantern(m, bone, x, y, z, s=1.0, lit=True, parent="root", body="#ff6a3c", cord=6):
    """y is the top of the cord."""
    m.bone(bone, (x, y, z), parent)
    w, h = 8 * s, 10 * s
    if cord:
        m.cube(bone, (x - .5, y - cord, z - .5), (1, cord, 1), paint(INK, 2, "cord", grain=0))
    top = y - cord
    cap = paint(INK, 2, "cap", grain=0)
    m.cube(bone, (x - w * .3, top - 1.5, z - w * .3), (w * .6, 1.5, w * .6), cap)
    m.cube(bone, (x - w / 2, top - 1.5 - h, z - w / 2), (w, h, w), lantern_skin(lit, body))
    m.cube(bone, (x - w * .3, top - 3 - h, z - w * .3), (w * .6, 1.5, w * .6), cap)
    return top - 3 - h


def sign(text, c, lit, w, h, icon=None):
    d = D(w, h)
    d.rect(0, 0, w, h, mix(c, "#000000", .25)).rect(1, 1, w - 2, h - 2, c)
    d.rect(1, 1, w - 2, 1, mix(c, "#ffffff", .25)).rect(1, h - 3, w - 2, 2, mix(c, "#000000", .35))
    r = rng("sign", text)
    for _ in range(w // 6):
        x, y = r.integers(2, w - 5), r.integers(2, h - 4)
        d.rect(x, y, r.integers(1, 4), 1, mix(c, "#ffffff", .12) if r.random() < .5 else mix(c, "#000000", .2))
    sc = 2 if C.text_w(text, 2) <= w - 8 else 1
    tw = C.text_w(text, sc)
    x, y = (w - tw) // 2, (h - 5 * sc) // 2
    d.text(x + 1, y + 1, text, mix(c, "#000000", .55), sc)
    t = C(w, h).text(x, y, text, "#fff1c8", sc)
    on = t.a[..., 3] > 0
    d.a[on] = lamp_px("#fff1c8", lit, 24)
    # the lower pixel row of every letter is warmer: looks like a bulb behind painted glass
    rows = np.zeros_like(on)
    rows[y + 4 * sc:y + 5 * sc] = True
    d.a[on & rows] = lamp_px("#ffc46a", lit, 30)
    d.frame(0, 0, w, h, BRASS[2]).rect(0, 0, w, 1, BRASS[4])
    for bx in range(3, w - 2, 8):  # bulbs on the frame
        d.px(bx, 0, lamp_px("#ffe7a0", lit, 20)).px(bx, h - 1, lamp_px("#ffe7a0", lit, 20))
    return d


def awning(a, b):
    def f(face, w, h):
        if face not in ("up", "down"):
            return C(w, h, mix(a, "#000000", .3))
        c = C(w, h)
        for x in range(w):
            cc = a if (x // 8) % 2 == 0 else b
            for y in range(h):
                t = y / h if face == "up" else 1 - y / h
                k = mix(cc, "#ffffff", .10) if x % 8 == 1 else mix(cc, "#1a1020", .22 * t + (.12 if x % 8 == 7 else 0) + (.42 if face == "down" else 0))
                c.a[y, x] = k
        r = rng("awn", a, face)
        for _ in range(10):
            x, y = r.integers(w - 6), r.integers(h - 2)
            c.a[y:y + 2, x:x + r.integers(2, 6), :3] = (c.a[y:y + 2, x:x + 1, :3] * .86).astype(np.uint8)
        return c
    return f


def scallop(a, b):
    def f(face, w, h):
        c = C(w, h)
        for x in range(w):
            i = (x if face == "north" else w - 1 - x)
            cc = a if (i // 8) % 2 == 0 else b
            n = h - (2 if i % 8 in (0, 7) else 1 if i % 8 in (1, 6) else 0)
            c.rect(x, 0, 1, n, mix(cc, "#1a1020", .14)).px(x, n - 1, mix(cc, "#1a1020", .4))
        return c
    return f


def plaster(w, h, key, face="north"):
    c = surface(w, h, TILE, face, 2, ("plaster", key), top=.3, bottom=-.5, grain=.22, scale=6, edge=False)
    r = rng("plaster", key, w)
    for _ in range(3):  # damp running down from above
        x, n = r.integers(w), r.integers(h // 3, max(h // 3 + 1, h - 2))
        c.a[:n, x:x + 2, :3] = (c.a[:n, x:x + 2, :3] * .88).astype(np.uint8)
    return c


def window(lit, key, w=26, h=22):
    """A small upstairs window. Somebody is at home, or nobody is."""
    r = rng("window", key)
    c = C(w, h, WOOD[1]).frame(1, 1, w - 2, h - 2, WOOD[3])
    warm, far = ("#ffdf94", "#f2a548") if r.random() < .7 else ("#cfe9ff", "#7fb0e0")
    for y in range(2, h - 2):
        for x in range(2, w - 2):
            c.px(x, y, lamp_px(mix(warm, far, y / h), lit, 70))
    cloth = ("#b5392b", "#3f6a4c", "#56506e", "#d9b56a")[r.integers(4)]
    for x in list(range(2, 7)) + list(range(w - 7, w - 2)):
        c.rect(x, 2, 1, h - 4, mix(cloth, "#000000", .15 + .2 * (x % 3 == 0)))
    if r.random() < .6:  # a plant, or somebody standing there
        c.rect(w // 2 - 2, h - 8, 5, 6, INK[2]).rect(w // 2 - 3, h - 12, 2, 5, LEAF[2]).rect(w // 2 + 1, h - 13, 2, 6, LEAF[3])
    else:
        c.disc(w // 2, h - 10, 3, INK[2]).rect(w // 2 - 4, h - 7, 9, 5, INK[2])
    c.rect(w // 2, 2, 1, h - 4, WOOD[2]).rect(2, h // 2 - 2, w - 4, 1, WOOD[2])
    return c


def pillar(f, w, h):
    c = plaster(w, h, ("pillar", f))
    n = min(h, 30)
    for y in range(h - n, h):  # tiled foot
        for x in range(w):
            j = (y - (h - n)) // 5
            g = (y - (h - n)) % 5 == 0 or (x + (j % 2) * 4) % 8 == 0
            c.a[y, x] = TEAL[1] if g else TEAL[3 if (x // 8 + j) % 3 else 4]
    c.rect(0, h - n - 2, w, 2, WOOD[2]).rect(0, h - n - 2, w, 1, WOOD[4])
    return c


def shopfront(key):
    kind, lit = key.rsplit("_", 1)
    lit = lit == "on"
    text, sc, (a, b), prop = SHOPS[kind]
    m = Model("shopfront", 512, bounds=(9, 12), bounds_offset=(0, 4.5, 0))
    m.bone("root")
    for s in (-1, 1):
        m.cube("root", (-56 if s < 0 else 51, 0, -7), (5, 152, 12), faces(pillar, up=None, down=None, south=None))
    # upstairs: wall, two windows, sill, pipe, a box that hums
    m.cube("root", (-51, 112, -3), (102, 40, 3), faces(lambda f, w, h: plaster(w, h, ("up", "x")), south=None, up=None, down=None, east=None, west=None))
    for i, x in enumerate((-36, 10)):
        m.cube("root", (x, 121, -5), (26, 22, 2), faces(paint(WOOD, 2, "win"), north=lambda f, w, h, i=i: window(lit, (kind, i)), south=None))
        m.cube("root", (x - 2, 118.5, -8), (30, 2.5, 5), paint(WOOD, 3, "sill"))
    m.cube("root", (-51, 148, -8), (102, 4, 6), faces(paint(WOOD, 2, "beam", scale=6), south=None))
    m.cube("root", (43, 112, -6), (3, 38, 3), faces(paint(GALV, 2, "pipe"), south=None, up=None))
    m.cube("root", (-8, 119, -9), (14, 10, 6), faces(paint(GALV, 4, "ac"), north=ac, south=None))
    m.cube("root", (-50, 84, -9), (100, 26, 7), faces(paint(WOOD, 2, "signbox", scale=6), north=lambda f, w, h: sign(text, sc, lit, w, h), south=None))
    m.bone("awning", (0, 84, -4), "root", rot=(24, 0, 0))
    m.cube("awning", (-49, 83.5, -27), (98, 1, 24), awning(a, b))
    m.bone("valance", (0, 84, -27), "awning", rot=(-24, 0, 0))
    m.cube("valance", (-49, 78, -27), (98, 6, 0), scallop(a, b), only=("north", "south"))
    # blade sign, sticks out into the street
    m.bone("blade", (-45, 126, -8), "root")
    m.cube("blade", (-46, 124, -26), (2, 2, 20), paint(GALV, 2, "bracket", grain=0))
    m.cube("blade", (-47, 92, -27), (4, 32, 17), faces(paint(BRASS, 3, "bl", grain=0), east=lambda f, w, h: blade(kind, lit, w, h), west=lambda f, w, h: blade(kind, lit, w, h)))
    lantern(m, "lan0", -34, 78, -19, 1.0, lit, cord=5)
    lantern(m, "lan1", 34, 78, -19, 1.0, lit, cord=5)
    door_props(m, lit)
    return m


def ac(f, w, h):
    c = surface(w, h, GALV, f, 4, "ac2", grain=.1)
    c.disc(w / 2 - 2, h / 2, 3.6, GALV[1]).disc(w / 2 - 2, h / 2, 2.6, GALV[2]).px(w // 2 - 2, h // 2, GALV[5])
    return c.rect(w - 3, 2, 2, 5, GALV[2])


def blade(kind, lit, w, h):
    sc = SHOPS[kind][1]
    c = C(w, h, mix(sc, "#000000", .3)).frame(0, 0, w, h, BRASS[3])
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            c.a[y, x] = lamp_px(mix("#fff0c4", "#f6c26a", abs(y / h - .5) * 1.3), lit, 60)
    # the mural's middle, as a small dark stencil
    pic = mural(kind, 96, 72).a
    lum = pic[..., :3].astype(int).sum(2)
    bg = np.median(lum)
    n = w - 4
    st = pic[6:66, 18:78]
    for y in range(n):
        for x in range(n):
            p = st[int(y * 60 / n), int(x * 60 / n)]
            if abs(int(p[:3].sum()) - bg) > 90:
                c.a[3 + y, 2 + x] = lamp_px(mix(sc, "#200a10", .25), lit, 140)
    for i in range(3):
        c.rect(3, h - 11 + i * 3, w - 6 - (i == 2) * 4, 2, lamp_px(mix(sc, "#200a10", .25), lit, 140))
    return c


def door_props(m, lit):
    """Six small still lifes; the render controller shows one of them."""
    m.bone("p_stand", (-44, 0, -12), "root")
    m.cube("p_stand", (-48, 0, -16), (8, 14, 8), faces(paint(GALV, 3, "stand"), up=flat(INK[1])))
    for i, c in enumerate(("#c8432f", "#3c6a8c", "#e0a63a")):
        m.cube("p_stand", (-47 + i * 2.4, 8, -14 + (i % 2) * 3), (1.6, 18 + i * 2, 1.6), lambda f, w, h, c=c: C(w, h, c).rect(0, 0, w, 3, WOOD[3]).rect(0, 3, 1, h, mix(c, "#000000", .3)), rot=(0, 0, 6 - i * 6), pivot=(-44, 8, -12))
    m.bone("p_crates", (-43, 0, -12), "root")
    cr = faces(crate, up=lambda f, w, h: crate_top(w, h))
    m.cube("p_crates", (-50, 0, -18), (14, 8, 11), cr)
    m.cube("p_crates", (-49, 8, -17), (12, 7, 10), cr, rot=(0, 9, 0))
    m.bone("p_stool", (-43, 0, -12), "root")
    m.cube("p_stool", (-48, 10, -17), (10, 2, 10), paint(VERMIL, 4, "seat"))
    for x, z in ((-47.5, -16.5), (-40.5, -16.5), (-47.5, -9.5), (-40.5, -9.5)):
        m.cube("p_stool", (x, 0, z), (1.5, 10, 1.5), paint(GALV, 3, "leg", grain=0))
    m.bone("p_board", (-43, 0, -14), "root")
    m.cube("p_board", (-50, 0, -18), (14, 22, 1.5), faces(paint(WOOD, 3, "aframe"), north=chalk), rot=(-10, 0, 0), pivot=(-43, 0, -18))
    m.cube("p_board", (-49, 0, -11), (12, 20, 1), paint(WOOD, 2, "aframe2"), rot=(12, 0, 0), pivot=(-43, 0, -11))
    m.bone("p_pots", (-43, 0, -12), "root")
    m.cube("p_pots", (-50, 0, -17), (8, 7, 8), paint(RUST, 4, "pot"))
    m.cube("p_pots", (-41, 0, -13), (6, 5, 6), paint(TEAL, 3, "pot2"))
    for x, z, s in ((-46, -13, 14), (-38, -10, 10)):
        for r in (20, 110):
            m.cube("p_pots", (x - s / 2, 5, z), (s, s, 0), leaves, rot=(0, r, 0), pivot=(x, 5, z), only=("north", "south"))


def crate(f, w, h):
    c = C(w, h, WOOD[1])
    for y in range(0, h, 3):
        c.rect(0, y, w, 2, WOOD[4]).rect(0, y + 1, w, 1, WOOD[3])
    return c.rect(1, 0, 2, h, WOOD[2]).rect(w - 3, 0, 2, h, WOOD[2]).px(1, 1, GALV[5]).px(w - 2, 1, GALV[5])


def crate_top(w, h):
    c, r = C(w, h, WOOD[1]).frame(0, 0, w, h, WOOD[4]), rng("fruit", w)
    for y in range(1, h - 2, 3):
        for x in range(1, w - 2, 3):
            k = ("#e0813f", "#d9a02e", "#c8432f")[r.integers(3)]
            c.rect(x, y, 2, 2, k).px(x, y, mix(k, "#ffffff", .4))
    return c


def chalk(f, w, h):
    c = C(w, h, "#26352e").frame(0, 0, w, h, WOOD[4])
    c.ctext(2, "3", "#f4efe0").rect(3, 9, w - 6, 1, "#9fb8a8").rect(3, 11, w - 8, 1, "#e0a63a").rect(3, 13, w - 6, 1, "#9fb8a8").rect(3, 15, w - 9, 1, "#9fb8a8")
    return c


def leaves(f, w, h):
    c, r = C(w, h), rng("leaves", w)
    for i in range(7):
        x0, x1, y1 = w / 2, r.integers(0, w), r.integers(0, h // 2)
        c.line(x0, h - 1, x1, y1, LEAF[2 + i % 3]).px(x1, y1, LEAF[5]).px(x1 + 1, y1 + 1, LEAF[4]).px(x1 - 1, y1 + 1, LEAF[3])
    return c


# ------------------------------------------------------------------ roof
def arch(key):
    lit = key == "on"
    m = Model("arch", 256, bounds=(18, 14), bounds_offset=(0, 9, 0))
    m.bone("root")
    R = [(-122, 146), (-96, 168), (-60, 184), (-20, 191), (20, 191), (60, 184), (96, 168), (122, 146)]
    truss = lambda f, w, h: truss_skin(w, h)
    for (x0, y0), (x1, y1) in zip(R, R[1:]):
        L, a = math.hypot(x1 - x0, y1 - y0), math.degrees(math.atan2(y1 - y0, x1 - x0))
        m.cube("root", (x0, y0 - 3, -3), (round(L) + 2, 6, 6), faces(truss, east=None, west=None), rot=(0, 0, -a), pivot=(x0, y0, 0))
    for x, y in R[1:-1:1]:  # purlins to the next rib
        m.cube("root", (x - 1.5, y + 1, 3), (3, 3, 106), faces(paint(GALV, 1, "purlin", scale=8), north=None, south=None, up=None))
    # glass: only the streaks of light on it
    for (x0, y0), (x1, y1) in list(zip(R, R[1:]))[1:6]:
        L, a = math.hypot(x1 - x0, y1 - y0), math.degrees(math.atan2(y1 - y0, x1 - x0))
        m.cube("root", (x0, y0 + 4, 4), (round(L), 0, 104), lambda f, w, h: glass(w, h), rot=(0, 0, -a), pivot=(x0, y0, 0), only=("down",))
    m.cube("root", (-122, 140, -1), (244, 2, 2), paint(INK, 2, "cable", grain=0), only=("north", "south", "down"))
    for i, x in enumerate((-84, -42, 0, 42, 84)):
        lantern(m, f"l{i}", x, 141, 0, 1.5 if i == 2 else 1.2, lit, cord=5 + (4 if i == 2 else 0), body="#ff6a3c" if i % 2 == 0 else "#ffc24a")
    return m


def truss_skin(w, h):
    c = C(w, h, STEEL[1])
    c.rect(0, 0, w, 1, STEEL[4]).rect(0, 1, w, 1, STEEL[2]).rect(0, h - 1, w, 1, STEEL[0])
    for x in range(0, w, 6):
        c.line(x, h - 2, x + 3, 2, STEEL[3]).line(x + 3, 2, x + 6, h - 2, STEEL[2]).px(x, 0, STEEL[6])
    return c


def glass(w, h):
    c, r = C(w, h), rng("glass", w)
    for i in range(4):
        x = int(r.integers(0, max(1, w - 8)))
        for y in range(0, h):
            xx = (x + y // 3) % w
            if (y // 9 + i) % 3:
                c.px(xx, y, "#4a6a8a5a")
    for y in range(0, h, 26):
        c.rect(0, y, w, 1, STEEL[1])
    return c


# ------------------------------------------------------------------ stage
def stage_board(key):
    """key: off, a, b (two states of the running lights)"""
    lit = key != "off"
    m = Model("board", 512, bounds=(18, 14), bounds_offset=(0, 5, 0))
    m.bone("root")
    for i, (z, h, d) in enumerate(((-58, 6, 14), (-44, 12, 48))):
        m.cube("root", (-88 + i * 8, 0, z), (176 - i * 16, h, d), faces(lambda f, w, hh: step(w, hh), up=carpet, down=None, south=None))
    m.cube("root", (-120, 0, 6), (240, 152, 0), lambda f, w, h: velvet(w, h), only=("north",))
    for s in (-1, 1):  # drawn curtains at both sides
        m.cube("root", (-120 if s < 0 else 92, 0, -4), (28, 152, 8), faces(lambda f, w, h: velvet(w, h, 1), up=None, down=None, south=None))
        m.cube("root", (-121 if s < 0 else 91, 56, -5.5), (30, 5, 11), faces(paint(BRASS, 4, "tie", grain=0), south=None))
    m.cube("root", (-120, 132, -8), (240, 20, 0), lambda f, w, h: swag(w, h), only=("north", "south"))
    m.bone("board", (0, 124, -12), "root")
    m.cube("board", (-76, 100, -16), (152, 50, 8), faces(paint(WOOD, 2, "bside", scale=6), north=lambda f, w, h: board_face(key, w, h), south=None))
    m.cube("board", (-30, 150, -15), (60, 13, 6), faces(paint(WOOD, 2, "crown"), north=lambda f, w, h: crown(lit, w, h), south=None))
    for i in range(5):  # how warm the drum is
        m.bone(f"heat{i}", (-24 + i * 12, 96, -16), "board")
        m.cube(f"heat{i}", (-27 + i * 12, 92, -17), (6, 6, 4), flat(("#ffd24a18", "#ffb03c18", "#ff8a34", "#ff6030", "#ff3a2c")[i][:7] + "18"))
    m.cube("board", (-32, 90, -14), (64, 10, 3), paint(INK, 2, "heatbox", grain=0))
    return m


def step(w, h):
    c = C(w, h, WOOD[2]).rect(0, 0, w, 1, BRASS[4]).rect(0, 1, w, 1, BRASS[2])
    for x in range(0, w, 12):
        c.rect(x, 2, 1, h, WOOD[1])
    return c


def carpet(f, w, h):
    c = surface(w, h, VERMIL, "north", 2, "carpet", top=0, bottom=0, grain=.3, scale=5, edge=False)
    return c.rect(3, 0, 2, h, BRASS[3]).rect(w - 5, 0, 2, h, BRASS[3])


def velvet(w, h, lv=0):
    c = C(w, h)
    for x in range(w):
        v = math.sin(x / 2.6) + .55 * math.sin(x / 1.17 + 1)
        t = WALLP[max(0, min(5, round(2.0 + lv * .7 + v * 1.15)))]
        for y in range(h):
            c.a[y, x] = mix(t, "#12040a", .55 * (y / h) ** 2 + (.35 if y < 14 and (y + x // 3) % 4 == 0 else 0))
    c.rect(0, h - 5, w, 2, BRASS[3]).rect(0, h - 3, w, 1, BRASS[1])
    return c


def swag(w, h):
    c = C(w, h)
    for x in range(w):
        k = abs(((x % 40) - 20) / 20)
        n = int(h * (.55 + .45 * (1 - k * k)))
        for y in range(n):
            c.a[y, x] = WALLP[3 if (y + int(6 * (1 - k * k))) % 5 else 2] if y < n - 3 else BRASS[4 if y == n - 3 else 3 if y == n - 2 else 2]
    return c


def board_face(key, w, h):
    lit = key != "off"
    d = D(w, h)
    d.rect(0, 0, w, h, "#2a0e12").rect(3, 3, w - 6, h - 6, "#6e1f22").rect(4, 4, w - 8, h - 8, "#8a2a26")
    for i in range(18):  # rays behind the sockets
        a0, a1 = math.radians(i * 20), math.radians(i * 20 + 9)
        d.poly([(w / 2, h / 2), (w / 2 + math.cos(a0) * 130, h / 2 + math.sin(a0) * 130), (w / 2 + math.cos(a1) * 130, h / 2 + math.sin(a1) * 130)], "#a33a2c")
    d.rect(0, 0, w, 4, "#2a0e12").rect(0, h - 4, w, 4, "#2a0e12").rect(0, 0, 4, h, "#2a0e12").rect(w - 4, 0, 4, h, "#2a0e12")
    for i, x in enumerate((32, 76, 120)):
        d.ell(x - 20, h / 2 - 20, x + 20, h / 2 + 20, INK[1]).ell(x - 19, h / 2 - 19, x + 19, h / 2 + 19, BRASS[4]).ell(x - 17, h / 2 - 17, x + 17, h / 2 + 17, BRASS[2])
        d.ell(x - 15, h / 2 - 15, x + 15, h / 2 + 15, INK[0]).arc(x - 15, h / 2 - 15, x + 15, h / 2 + 15, 30, 150, INK[3], 2)
    n = 0
    for x in range(2, w - 1, 6):
        for y in (1, h - 2):
            on = lit and ((n // 2) % 2 == (key == "b"))
            d.rect(x, y - (y > 2), 2, 2, lamp_px("#fff0b0", on, 14) if on else BRASS[3])
            n += 1
    for y in range(7, h - 6, 6):
        for x in (1, w - 3):
            on = lit and ((y // 6) % 2 == (key == "b"))
            d.rect(x, y, 2, 2, lamp_px("#fff0b0", on, 14) if on else BRASS[3])
    return d


def crown(lit, w, h):
    c = C(w, h, "#3a1216").frame(0, 0, w, h, BRASS[3])
    t = C(w, h).ctext(4, "LAST LIGHT", "#ffd98a", 1, 1)
    c.a[t.a[..., 3] > 0] = lamp_px("#ffe3a0", lit, 20)
    return c


def anims():
    p = "animation.gs.shopfront"
    a = Anim(f"{p}.sway", 4, loop=True)
    for i in (0, 1):
        o = 1 if i else -1
        a.rot(f"lan{i}", (0, (0, 0, 3 * o)), (2, (2, 0, -3 * o), "sine"), (4, (0, 0, 3 * o), "sine"))
    b = Anim(f"{p}.shake", 0.7)  # a shutter flew open, everything on the wall jumps
    b.rot("lan0", (0, 0), (.1, (-18, 0, 10)), (.25, (14, 0, -8), "sine"), (.42, (-8, 0, 5), "sine"), (.7, 0, "sine"))
    b.rot("lan1", (0, 0), (.1, (-16, 0, -10)), (.25, (13, 0, 8), "sine"), (.42, (-8, 0, -5), "sine"), (.7, 0, "sine"))
    b.rot("blade", (0, 0), (.08, (0, 6, 0)), (.2, (0, -5, 0), "sine"), (.35, (0, 3, 0), "sine"), (.7, 0, "sine"))
    save_anims("shopfront", a, b)
    a = Anim("animation.gs.arch.sway", 5, loop=True)
    for i in range(5):
        o = 1 if i % 2 else -1
        a.rot(f"l{i}", (0, (4 * o, 0, 2)), (2.5, (-4 * o, 0, -2), "sine"), (5, (4 * o, 0, 2), "sine"))
    save_anims("arch", a)
    p = "animation.gs.board"
    a = Anim(f"{p}.rise", 1.1, hold=True)
    a.pos("board", (0, (0, 70, 0)), (0.6, (0, -4, 0), "in"), (0.72, (0, 3, 0), "out"), (0.84, 0, "in"))
    a.rot("board", (.6, 0), (.66, (0, 0, 2)), (.76, (0, 0, -1.4)), (.9, 0))
    b = Anim(f"{p}.hit", 0.4)
    b.scale("board", (0, 1), (.06, (1.05, 1.07, 1)), (.2, 1, "out")).rot("board", (0, 0), (.06, (0, 0, .8)), (.14, (0, 0, -.8)), (.25, 0))
    save_anims("board", a, b)


def main():
    keys = [f"{k}_{s}" for k in SHOPS for s in ("off", "on")]
    variants(shopfront, keys, "shopfront", "entity/street")
    variants(arch, ["off", "on"], "arch", "entity/street")
    variants(stage_board, ["off", "a", "b"], "board", "entity/street")
    anims()


if __name__ == "__main__":
    main()

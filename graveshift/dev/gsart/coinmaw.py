"""Coinmaw: a vending machine that is not one. The whole front is a door, and the door is a jaw."""
import math

from .core import C, Anim, Model, col, faces, flat, mix, paint, rng, save_anims, surface
from .draw import D
from .palette import BRASS, CREAM, GALV, INK, PAPER, RUBBER, RUST, STEEL, TEAL, VERMIL, VIOLET, WALLP, G

GUM = WALLP


def panel(w, h, key, face="north", top=CREAM, low=TEAL, split=.45):
    """Sun-bleached two-tone enamel: rust creeping up from the feet and in along the seams."""
    if w < 4 or h < 6:  # a thin edge: one flat worn strip
        return surface(w, h, low if split < .5 else top, face, 2, (key, "edge"), grain=.3, scale=3, edge=False)
    c = surface(w, h, top, face, 3, (key, "a"), grain=.2, scale=6, edge=False)
    lo = surface(w, h, low, face, 3, (key, "b"), grain=.22, scale=6, edge=False)
    y0 = int(h * split)
    c.a[y0:] = lo.a[y0:]
    c.rect(0, y0, w, 1, mix(low[5], "#ffffff", .2)).rect(0, y0 - 1, w, 1, top[1])
    r = rng("rust", key, face)
    for _ in range(max(3, w // 3)):
        x, n = int(r.integers(0, w)), int(r.integers(1, max(2, h // 5)))
        c.rect(x, h - n, int(r.integers(1, 3)), n, RUST[int(r.integers(2, 5))])
    for _ in range(4):  # chips
        x, y = int(r.integers(1, w - 2)), int(r.integers(2, h - 3))
        c.rect(x, y, 2, 1, RUST[3]).px(x, y + 1, RUST[2]).px(x + 2, y, GALV[5])
    c.rect(0, 0, 1, h, mix(top[1], low[1], .4)).rect(w - 1, 0, 1, h, mix(top[1], low[1], .6)).rect(0, h - 1, w, 1, RUST[1])
    return c


def side(f, w, h):
    c = panel(w, h, "side", f)
    if w < 4 or h < 20:
        return c
    for y in range(h - 12, h - 4, 2):  # vent
        c.rect(2, y, w - 4, 1, INK[1]).rect(2, y + 1, w - 4, 1, TEAL[4])
    # half-torn sticker: a bear with its face scratched off
    return c.rect(3, 6, 6, 6, PAPER[5]).rect(3, 6, 6, 1, PAPER[3]).disc(6, 9, 2, VERMIL[3]).px(4, 7, VERMIL[3]).px(8, 7, VERMIL[3]).rect(4, 9, 4, 1, PAPER[4]).px(8, 11, GALV[2])


CANS = ("#c8432f", "#2f7f76", "#e0a63a", "#3c6a8c", "#b9a0e0")


def front(f, w, h):
    """The door: a lit window with cans, buttons, a coin slot, and a smile of scratches nobody notices."""
    c = panel(w, h, "front", "north", split=.62)
    wy, wh = 2, int(h * .46)
    c.rect(1, wy, w - 2, wh, INK[1])
    for y in range(wy + 1, wy + wh - 1):  # inner light: sick green-white, glows
        for x in range(2, w - 2):
            e = abs(x - w / 2) / (w / 2)
            c.a[y, x] = col(mix("#eafff0", "#8fd6b0", e * .8 + .15 * ((y - wy) % 5 == 4)), 70)
    for row in range(2):
        y = wy + 1 + row * 5
        for i in range(4):
            x = 2 + i * 3
            if (row, i) == (1, 2):  # one is missing, something looks out of the gap
                c.rect(x, y, 2, 4, INK[0]).px(x, y + 1, G["violet_hot"])
                continue
            k = CANS[(i * 2 + row) % 5]
            c.rect(x, y, 2, 4, k).rect(x, y, 2, 1, GALV[5]).px(x, y + 1, mix(k, "#ffffff", .4))
        c.rect(1, y + 4, w - 2, 1, GALV[2])
    by = wy + wh + 1
    for i in range(4):
        c.px(2 + i * 3, by, "#ff5a3a30" if i != 2 else INK[2]).px(3 + i * 3, by, PAPER[4])
    c.rect(w - 5, by + 2, 3, 4, GALV[4]).rect(w - 4, by + 3, 1, 2, INK[0]).px(w - 5, by + 2, GALV[6])
    c.rect(2, by + 3, 6, 3, VERMIL[3]).rect(3, by + 4, 4, 1, CREAM[5])
    c.rect(2, h - 7, w - 4, 4, INK[0]).rect(2, h - 7, w - 4, 1, GALV[3]).rect(3, h - 5, w - 6, 1, INK[2])
    return c


def gum(f, w, h):
    """The inside: shelves that turned into ribs, wet."""
    c = surface(w, h, GUM, "north", 2, ("gum", f), grain=.3, scale=3, edge=False)
    for y in range(2, h, 5):
        c.rect(0, y, w, 1, GUM[0]).rect(0, y + 1, w, 1, GUM[4])
        for x in range(1, w, 4):
            c.px(x, y + 2, GUM[5])
    return c


def cap(f, w, h):
    """A bottle cap used as a tooth: crimped edge."""
    c = surface(w, h, GALV, f, 5, "cap", grain=0)
    for x in range(0, w, 2):
        c.rect(x, h - 1, 1, 1, GALV[2])
    return c.px(0, 0, "#ffffff")


def build():
    m = Model("coinmaw", 256, bounds=(6, 5), bounds_offset=(0, 1.5, 0))
    m.bone("root")
    m.bone("body", (0, 6, 0), "root")
    # cabinet: back, sides, top, floor. hollow, so that the open front shows the throat
    m.cube("body", (-8, 6, 4), (16, 30, 2), faces(None, south=lambda f, w, h: backp(w, h), north=gum))
    for s in (-1, 1):
        m.cube("body", (-8 if s < 0 else 6, 6, -5), (2, 30, 9), faces(side, **{("west" if s < 0 else "east"): gum}))
    m.cube("body", (-8, 34, -5), (16, 3, 11), faces(lambda f, w, h: panel(w, h, "top", f, split=2), down=gum))
    m.cube("body", (-8, 4, -5), (16, 3, 11), faces(lambda f, w, h: panel(w, h, "floor", f, split=-1), up=gum))
    m.bone("sign", (0, 37, 0), "body")
    m.cube("sign", (-7, 37, -4), (14, 4, 5), faces(lambda f, w, h: panel(w, h, "signb", f, split=2), north=lambda f, w, h: C(w, h, VERMIL[3]).frame(0, 0, w, h, VERMIL[2]).ctext(0, "COLD", "#ffe9b848") if h >= 5 else C(w, h, "#ffe9b848").rect(0, 0, w, 1, VERMIL[3]).rect(2, 1, 2, 2, VERMIL[3]).rect(6, 1, 3, 2, VERMIL[3]).rect(11, 1, 1, 2, VERMIL[3])))
    # the throat: a dark core that glows at the back, and a coil instead of a tongue
    m.bone("throat", (0, 18, 3), "body")
    m.cube("throat", (-4, 13, 2), (8, 12, 2), lambda f, w, h: eye_hole(w, h), only=("north",))
    m.bone("eyes", (0, 27, 1), "throat")
    for x, y, s in ((-4.5, 27, 3), (1.5, 29, 2), (3.5, 25, 2), (-1.5, 25, 1.5)):
        m.cube("eyes", (x, y, 1), (s, s, 1.5), lambda f, w, h: C(w, h, G["violet"]).rect(w // 2, 0, 1, h, INK[0]) if w > 1 else C(w, h, G["violet_hot"]), density=2)
    for i in range(7):  # the coil: links sit inside each other until it strikes, then the spring stretches
        b = m.bone(f"coil{i}", (0, 15, 0), "throat")
        r = 3.3 - i * .22
        m.cube(b, (-r, 15 - r, -8), (2 * r, 2 * r, 8), lambda f, w, h, i=i: spring(f, 8, 6, i), only=("east", "west", "up", "down"))
    m.bone("hook", (0, 15, 0), "throat")
    m.cube("hook", (-1.5, 13.5, -2.5), (3, 3, 2), paint(GUM, 4, "tip"))
    m.cube("hook", (-.5, 11, -2.5), (1, 3, 1.5), paint(GALV, 5, "barb", grain=0))
    # the door is two jaws: the big lit one swings up, the small one drops
    m.bone("jaw", (0, 35, -5), "body")
    m.cube("jaw", (-8, 15, -7), (16, 21, 2), faces(lambda f, w, h: panel(w, h, "dooredge", f, split=.8), north=lambda f, w, h: C.of(front(f, 16, 30).a[:21]), south=gum))
    for i in range(5):
        m.cube("jaw", (-7.3 + i * 3.1, 12.6 + (i % 2) * .8, -5.9), (2.2, 2.6, 1.4), cap, density=1.5)
    m.bone("lip", (0, 6, -5), "body")
    m.cube("lip", (-8, 6, -7), (16, 9, 2), faces(lambda f, w, h: panel(w, h, "lipedge", f, split=-1), north=lambda f, w, h: C.of(front(f, 16, 30).a[21:]), south=gum))
    for i in range(4):
        m.cube("lip", (-5.8 + i * 3.1, 14.6, -5.9), (2.2, 2.2 + (i % 2) * .7, 1.4), cap, density=1.5)
    # arms: power cables with plugs for hands; legs: stubby levelling feet
    for s, n in ((-1, "r"), (1, "l")):
        x = -8 if s < 0 else 8
        m.bone(f"arm_{n}", (x, 30, 0), "body")
        m.cube(f"arm_{n}", (x - 1 if s > 0 else x - 2, 28.5, -1.5), (3, 3, 3), paint(RUBBER, 4, "gland"))
        m.cube(f"arm_{n}", (x + (0 if s > 0 else -2), 17, -1), (2, 12, 2), lambda f, w, h: cable(w, h))
        m.bone(f"fore_{n}", (x + s, 17, 0), f"arm_{n}")
        m.cube(f"fore_{n}", (x + (0 if s > 0 else -2), 6, -1), (2, 11, 2), lambda f, w, h: cable(w, h))
        m.cube(f"fore_{n}", (x + (-1 if s > 0 else -3), 2, -2), (4, 4, 4), paint(RUBBER, 3, "plug"))
        for px in (0, 2):
            m.cube(f"fore_{n}", (x + (-.5 if s > 0 else -2.5) + px, -1, -.5), (1, 3, 1), paint(BRASS, 4, "prong", grain=0))
        m.bone(f"leg_{n}", (s * 4.5, 5, 0), "root")
        m.cube(f"leg_{n}", (s * 4.5 - 2, 1, -2), (4, 5, 4), paint(GALV, 2, "legc"))
        m.cube(f"leg_{n}", (s * 4.5 - 3, 0, -4), (6, 1.5, 7), paint(RUBBER, 3, "footc"))
    m.bone("light", (0, 24, -9), "body")  # it lights the ground in front of it
    m.save()


def spring(f, w, h, i):
    """Diagonal wire with air between; the picture runs along the coil so that it stretches like a real one."""
    c = C(w, h) if f in ("east", "west") else C(h, w)
    for y in range(h):
        for x in range(w):
            k = (x * 2 + y + {"east": 0, "up": 2, "west": 4, "down": 6}[f]) % 8
            if k < 4:
                t = GALV[(6, 5, 4, 2)[k]] if f != "down" else GALV[(3, 2, 2, 1)[k]]
                c.px(*((x, y) if f in ("east", "west") else (y, x)), t)
    return c


def backp(w, h):
    c = surface(w, h, GALV, "south", 2, "back", grain=.3, scale=5)
    for y in range(h - 14, h - 3, 2):
        c.rect(2, y, w - 4, 1, INK[0]).rect(2, y + 1, w - 4, 1, GALV[3])
    c.rect(3, 4, 9, 6, BRASS[4]).rect(4, 5, 7, 1, INK[1]).rect(4, 7, 5, 1, INK[1]).line(0, 14, 5, h - 15, RUST[3])
    return c


def eye_hole(w, h):
    c = C(w, h, INK[0])
    return c.disc(w / 2 - .5, h / 2 - .5, 3.2, "#3a0f5050", 1.4).disc(w / 2 - .5, h / 2 - .5, 1.8, G["violet"], 1.5)


def cable(w, h):
    c = C(w, h, RUBBER[3])
    for y in range(0, h, 3):
        c.rect(0, y, w, 1, RUBBER[1]).rect(0, y + 1, w, 1, RUBBER[5])
    return c


def anims():
    p = "animation.gs.coinmaw"
    A = []
    shut = lambda a: a.scale("eyes", 0).scale("light", 1)

    def coil(a, *keys):  # keys: (time, reach of the coil in units, easing)
        for i in range(7):
            a.pos(f"coil{i}", *[(t, (0, 0, -v * i / 7 - i * .4), *e) for t, v, *e in keys])
            a.scale(f"coil{i}", *[(t, (1, 1, .13 + v / 56 * 1.02), *e) for t, v, *e in keys])
        a.pos("hook", *[(t, (0, 0, -v - 2), *e) for t, v, *e in keys])
    # the act: standing there, humming. Only now and then does something shift its weight inside.
    a = Anim(f"{p}.disguise", 8, loop=True)
    a.scale("arm_r", 0).scale("arm_l", 0).scale("leg_r", 0).scale("leg_l", 0).scale("eyes", 0)
    a.pos("body", (0, (0, -4, 0))).rot("body", (0, 0), (5.9, 0), (5.96, (0, 0, .9)), (6.05, (0, 0, -.6)), (6.15, 0), (8, 0))
    a.rot("jaw", (0, 0), (6.9, 0), (7.1, (-3, 0, 0), "sine"), (7.35, 0, "in"), (8, 0))
    coil(a, (0, 0))
    A.append(a)
    # opens: lurches up on its feet, the door splits, the cabinet screams
    a = Anim(f"{p}.wake", 1.25, hold=True)
    a.pos("body", (0, (0, -4, 0)), (.12, (0, -4.6, 0)), (.3, (0, 2.5, 0), "out"), (.42, 0, "in"), (1.25, 0))
    a.scale("leg_r", (0, 0), (.14, 0), (.24, 1.15, "out"), (.34, 1)).scale("leg_l", (0, 0), (.14, 0), (.24, 1.15, "out"), (.34, 1))
    a.scale("arm_r", (0, 0), (.26, 0), (.4, 1.2, "out"), (.5, 1)).scale("arm_l", (0, 0), (.32, 0), (.46, 1.2, "out"), (.56, 1))
    a.rot("arm_r", (.26, (0, 0, 120)), (.56, (-20, 0, 30), "out"), (.9, (-50, 0, 60), "sine"), (1.25, (0, 0, 8), "sine"))
    a.rot("arm_l", (.32, (0, 0, -120)), (.6, (-20, 0, -30), "out"), (.9, (-50, 0, -60), "sine"), (1.25, (0, 0, -8), "sine"))
    a.rot("jaw", (.4, 0), (.5, (-10, 0, 0)), (.62, (-74, 0, 0), "out"), *[(.66 + i * .04, (-70 - (4 if i % 2 else 0), 0, 0)) for i in range(10)], (1.25, (-7, 0, 0), "in"))
    a.rot("lip", (.4, 0), (.62, (46, 0, 0), "out"), (1.02, (42, 0, 0)), (1.25, (5, 0, 0), "in"))
    a.rot("body", (.4, 0), (.6, (-14, 0, 0), "out"), (1.05, (8, 0, 0), "sine"), (1.25, 0, "sine"))
    a.scale("eyes", (0, 0), (.5, 0), (.6, 1.4, "out"), (.7, 1))
    coil(a, (.5, 0), (.66, 7, "out"), (.9, 5, "sine"), (1.1, 0, "in"))
    A.append(a)
    a = Anim(f"{p}.idle", 2.2, loop=True)
    a.rot("jaw", (0, (-6, 0, 0)), (1.1, (-13, 0, 0), "sine"), (2.2, (-6, 0, 0), "sine")).rot("lip", (0, (4, 0, 0)), (1.1, (9, 0, 0), "sine"), (2.2, (4, 0, 0), "sine"))
    a.scale("body", (0, 1), (1.1, (1.015, .985, 1.02), "sine"), (2.2, 1, "sine"))
    a.rot("arm_r", (0, (0, 0, 7)), (1.1, (6, 0, 12), "sine"), (2.2, (0, 0, 7), "sine")).rot("arm_l", (0, (0, 0, -7)), (1.1, (-6, 0, -12), "sine"), (2.2, (0, 0, -7), "sine"))
    a.rot("fore_r", (0, (-12, 0, 0)), (1.1, (-20, 0, 0), "sine"), (2.2, (-12, 0, 0), "sine")).rot("fore_l", (0, (-16, 0, 0)), (1.1, (-8, 0, 0), "sine"), (2.2, (-16, 0, 0), "sine"))
    a.pos("eyes", (0, 0), (.7, (.5, 0, 0)), (.75, (-.6, .3, 0)), (1.5, (-.6, .3, 0)), (1.55, 0), (2.2, 0))
    coil(a, (0, 0), (1.1, 1.6, "sine"), (2.2, 0, "sine"))
    A.append(a)
    # walks like a fridge being moved: corner, corner, thump
    a = Anim(f"{p}.walk", 1.0, loop=True)
    a.rot("root", (0, (0, 0, 9)), (.25, (0, 7, 0), "sine"), (.5, (0, 0, -9), "sine"), (.75, (0, -7, 0), "sine"), (1, (0, 0, 9), "sine"))
    a.pos("root", (0, (0, 1.6, 0)), (.22, (0, 0, 0), "in"), (.28, 0), (.5, (0, 1.6, 0), "out"), (.72, 0, "in"), (.78, 0), (1, (0, 1.6, 0), "out"))
    a.rot("leg_r", (0, (22, 0, 0)), (.5, (-22, 0, 0), "sine"), (1, (22, 0, 0), "sine")).rot("leg_l", (0, (-22, 0, 0)), (.5, (22, 0, 0), "sine"), (1, (-22, 0, 0), "sine"))
    a.rot("arm_r", (0, (-26, 0, 14)), (.5, (20, 0, 10), "sine"), (1, (-26, 0, 14), "sine")).rot("arm_l", (0, (20, 0, -10)), (.5, (-26, 0, -14), "sine"), (1, (20, 0, -10), "sine"))
    a.rot("jaw", (0, (-4, 0, 0)), (.24, (-3, 0, 0)), (.3, (-16, 0, 0), "out"), (.5, (-4, 0, 0), "sine"), (.74, (-3, 0, 0)), (.8, (-16, 0, 0), "out"), (1, (-4, 0, 0), "sine"))
    a.rot("lip", (0, (3, 0, 0)), (.3, (12, 0, 0)), (.5, (3, 0, 0)), (.8, (12, 0, 0)), (1, (3, 0, 0)))
    coil(a, (0, 0))
    A.append(a)
    # throw: reaches into its own mouth, finds a can, shakes it, overarm
    a = Anim(f"{p}.throw", 1.15)
    a.rot("jaw", (0, (-6, 0, 0)), (.14, (-58, 0, 0), "out"), (.34, (-58, 0, 0)), (.44, (-8, 0, 0), "in"), (1.15, (-6, 0, 0)))
    a.rot("arm_r", (0, (0, 0, 7)), (.2, (-96, 38, 0), "out"), (.34, (-88, 44, 0)), (.5, (-170, 0, 22), "sine"), (.56, (-158, 0, 30)), (.62, (-172, 0, 18)), (.68, (-158, 0, 30)), (.74, (-178, 0, 18)), (.84, (-34, 0, 4), "in"), (.95, (-16, 0, 6), "out"), (1.15, (0, 0, 7), "sine"))
    a.rot("fore_r", (0, (-12, 0, 0)), (.2, (-60, 0, 0)), (.5, (-70, 0, 0)), (.76, (-88, 0, 0)), (.86, (0, 0, 0), "in"), (1.15, (-12, 0, 0), "sine"))
    a.rot("body", (0, 0), (.5, (-8, 14, 0), "sine"), (.74, (-15, 20, 0), "sine"), (.86, (15, -16, 0), "in"), (1.15, 0, "sine"))
    coil(a, (0, 0))
    A.append(a)
    # timber: rocks back, holds its breath, falls flat on its face, lies there, heaves itself up
    a = Anim(f"{p}.tip", 2.7)
    a.rot("root", (0, 0), (.42, (-17, 0, 0), "out"), (.56, (-18, 0, 0)), (.82, (90, 0, 0), "in"), (.88, (83, 0, 0), "out"), (.95, (90, 0, 0), "in"), (1.95, (90, 0, 0)), (2.05, (94, 0, 0)), (2.5, (-9, 0, 0), "inout"), (2.7, 0, "sine"))
    a.pos("root", (0, 0), (.42, (0, 0, 2)), (.56, (0, 0, 2)), (.82, (0, 7, -5), "in"), (1.95, (0, 7, -5)), (2.5, 0, "inout"))
    a.scale("body", (.8, 1), (.85, (1.14, 1, .8)), (.97, 1, "out"), (1.95, 1))
    a.rot("arm_r", (0, (0, 0, 7)), (.42, (-150, 0, 30), "out"), (.8, (-170, 0, 24)), (.95, (-90, 0, 80), "out"), (1.25, (-40, 0, 80)), (1.45, (-80, 0, 84)), (1.65, (-40, 0, 80)), (1.95, (-130, 0, 50)), (2.4, (-20, 0, 20), "sine"), (2.7, (0, 0, 7)))
    a.rot("arm_l", (0, (0, 0, -7)), (.42, (-150, 0, -30), "out"), (.8, (-170, 0, -24)), (.95, (-90, 0, -80), "out"), (1.35, (-80, 0, -84)), (1.55, (-40, 0, -80)), (1.75, (-80, 0, -84)), (1.95, (-130, 0, -50)), (2.4, (-20, 0, -20), "sine"), (2.7, (0, 0, -7)))
    a.rot("leg_r", (0, 0), (.42, (16, 0, 0)), (.95, (-30, 0, 0)), (1.2, (30, 0, 0)), (1.45, (-30, 0, 0)), (1.7, (30, 0, 0)), (2.2, 0)).rot("leg_l", (0, 0), (.42, (16, 0, 0)), (.95, (30, 0, 0)), (1.2, (-30, 0, 0)), (1.45, (30, 0, 0)), (1.7, (-30, 0, 0)), (2.2, 0))
    a.rot("jaw", (0, (-6, 0, 0)), (.42, (-44, 0, 0), "out"), (.8, (-2, 0, 0), "in"), (2.7, (-6, 0, 0)))
    coil(a, (0, 0))
    A.append(a)
    # coil pull: out it shoots, hooks, winds back in
    a = Anim(f"{p}.coil", 1.4)
    a.rot("jaw", (0, (-6, 0, 0)), (.2, (-20, 0, 0)), (.34, (-80, 0, 0), "out"), (1.02, (-76, 0, 0)), (1.14, (2, 0, 0), "in"), (1.2, (-12, 0, 0)), (1.28, 0), (1.4, (-6, 0, 0)))
    a.rot("lip", (0, (4, 0, 0)), (.34, (52, 0, 0), "out"), (1.02, (48, 0, 0)), (1.14, 0, "in"), (1.4, (4, 0, 0)))
    a.rot("body", (0, 0), (.26, (-13, 0, 0), "out"), (.4, (16, 0, 0), "in"), (.6, (12, 0, 0)), (1.0, (-10, 0, 0), "inout"), (1.16, (9, 0, 0), "in"), (1.4, 0, "sine"))
    coil(a, (0, 0), (.3, 0), (.44, 112, "out"), (.58, 108), (1.02, 0, "in"))
    a.rot("arm_r", (0, (0, 0, 7)), (.3, (30, 0, 40), "out"), (1.0, (20, 0, 34)), (1.14, (-70, 30, 0), "in"), (1.4, (0, 0, 7), "sine")).rot("arm_l", (0, (0, 0, -7)), (.3, (30, 0, -40), "out"), (1.0, (20, 0, -34)), (1.14, (-70, -30, 0), "in"), (1.4, (0, 0, -7), "sine"))
    A.append(a)
    a = Anim(f"{p}.hurt", .32)
    a.rot("body", (0, 0), (.05, (-9, 0, 4)), (.14, (5, 0, -3)), (.32, 0, "sine")).rot("jaw", (0, (-6, 0, 0)), (.05, (-30, 0, 0)), (.32, (-6, 0, 0), "sine"))
    A.append(a)
    # short circuit: shudders, every can tries to leave, folds into its own slot
    a = Anim(f"{p}.death", 1.5, hold=True)
    a.rot("body", *[(i * .05, (0, 0, (3 if i % 2 else -3) * (1 + i / 9))) for i in range(18)], (.95, (-12, 0, 0), "out"), (1.5, (-12, 0, 0)))
    a.rot("jaw", (0, (-6, 0, 0)), (.3, (-50, 0, 0)), (.5, (-20, 0, 0)), (.86, (-95, 0, 0), "out"), (1.5, (-95, 0, 0)))
    a.rot("lip", (0, 0), (.86, (70, 0, 0), "out"), (1.5, (70, 0, 0)))
    a.scale("root", (0, 1), (.9, 1), (1.05, (1.12, 1.1, 1.12), "out"), (1.45, (.05, .02, 1.4), "in"), (1.5, 0))
    a.scale("eyes", (0, 1), (.9, 1.6), (1.1, 0))
    coil(a, (0, 0), (.86, 0), (1.05, 30, "out"), (1.3, 0, "in"))
    A.append(a)
    save_anims("coinmaw", *A)


def main():
    build(), anims()


if __name__ == "__main__":
    main()

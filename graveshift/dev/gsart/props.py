"""The raffle drum, its balls, the shop bell, and things that get thrown."""
import math

import numpy as np

from .core import C, Anim, Model, col, faces, flat, mix, paint, rng, save_anims, surface
from .draw import D
from .palette import BRASS, CREAM, GALV, INK, RUBBER, RUST, STEEL, TEAL, TILE, VERMIL, WOOD, G


def octagon(m, bone, cx, cy, z0, depth, r, painter, rot0=0.0):
    """An octagonal drum along z from four boxes. End faces are left out: a plate covers them."""
    side = 2 * r * math.tan(math.pi / 8)
    for i in range(4):
        m.cube(bone, (cx - r, cy - side / 2, z0), (2 * r, side, depth), lambda f, w, h, i=i: painter(f, w, h, i) if f in ("east", "west") else None,
               rot=(0, 0, rot0 + 45 * i), pivot=(cx, cy, z0))


def plate(s, back=False):
    """The drum's painted end: eight red and cream segments, brass rim and a star."""
    d = D(s, s)
    c, R = (s - 1) / 2, s / 2 - .5
    pts = lambda r: [(c + math.cos(math.radians(22.5 + 45 * i)) * r, c + math.sin(math.radians(22.5 + 45 * i)) * r) for i in range(8)]
    k = 1 / math.cos(math.pi / 8)
    d.poly(pts(R * k), BRASS[1]).poly(pts((R - 1) * k), BRASS[4]).poly(pts((R - 3) * k), BRASS[2])
    for i in range(8):
        a, b = pts((R - 4) * k)[i], pts((R - 4) * k)[(i + 1) % 8]
        d.poly([(c, c), a, b], VERMIL[3] if i % 2 else CREAM[4])
        d.stroke([(c, c), a], INK[2], 1)
    if not back:
        d.ell(c - R * .44, c - R * .44, c + R * .44, c + R * .44, INK[2]).ell(c - R * .4, c - R * .4, c + R * .4, c + R * .4, CREAM[5])
        d.star(c, c, R * .15, R * .37, 5, VERMIL[3])
    for x, y in pts((R - 2) * k):
        d.rect(x - 1, y - 1, 2, 2, BRASS[6])
    # light from above, wear
    g = np.linspace(1.10, .78, s)[:, None, None]
    d.a[..., :3] = np.clip(d.a[..., :3] * g, 0, 255)
    r = rng("plate", s)
    for _ in range(s // 4):
        x, y = r.integers(3, s - 5, 2)
        if d.a[y, x, 3]:
            d.a[y, x:x + 2, :3] = (d.a[y, x:x + 2, :3] * .8).astype(np.uint8)
    return d


def drum_side(f, w, h, i):
    c = surface(w, h, WOOD, "north", 4, ("drumside", i % 2), grain=.25, scale=4)
    for x in range(0, w, max(4, w // 4)):
        c.rect(x, 0, 1, h, WOOD[2])
    for x in (1, w - 3):
        c.rect(x, 0, 2, h, BRASS[4]).rect(x + 1, 0, 1, h, BRASS[2])
    return c


def drum():
    m = Model("drum", 128, bounds=(9, 9), bounds_offset=(0, 3, 0))
    m.bone("root")
    m.bone("stand", parent="root")
    wood = paint(WOOD, 3, "stand", scale=4)
    for s in (-1, 1):
        z = -14 if s < 0 else 12
        for t in (-1, 1):  # A-frames
            m.cube("stand", (t * 12 - 1.5, 3, z), (3, 26, 2), wood, rot=(0, 0, t * 24), pivot=(t * 2, 27, z))
        m.cube("stand", (-3.5, 23.5, z - .25), (7, 6, 2.5), paint(BRASS, 3, "bearing", grain=0))
    m.cube("stand", (-20, 0, -17), (40, 4, 32), faces(paint(VERMIL, 3, "base"), up=paint(WOOD, 3, "basetop", scale=5), north=base_front))
    m.cube("stand", (-12, 4, -17), (24, 1, 9), faces(paint(BRASS, 3, "tray", grain=0), up=tray))
    m.cube("stand", (-13, 4, -18), (26, 2.5, 1), paint(BRASS, 4, "lip", grain=0))
    m.bone("wheel", (0, 26, 0), "root")
    octagon(m, "wheel", 0, 26, -11, 22, 17, drum_side)
    m.cube("wheel", (-17, 9, -11.05), (34, 34, 0), lambda f, w, h: plate(w) if f == "north" else None, only=("north",))
    m.cube("wheel", (-17, 9, 11.05), (34, 34, 0), lambda f, w, h: plate(w, True) if f == "south" else None, only=("south",))
    m.cube("wheel", (-3, 42.2, -3), (6, 1.5, 6), faces(paint(BRASS, 3, "spout", grain=0), up=lambda f, w, h: C(w, h, BRASS[2]).rect(1, 1, w - 2, h - 2, INK[0])))
    m.bone("crank", (0, 26, -14), "wheel")
    m.cube("crank", (-2, 24, -16.5), (4, 4, 6), paint(BRASS, 4, "axle", grain=0))
    m.cube("crank", (-1.5, 24.5, -18), (3, 15, 2), paint(GALV, 4, "arm", grain=0))
    m.cube("crank", (-2, 36.5, -24), (4, 4, 6), paint(VERMIL, 4, "grip", grain=0))
    m.bone("drop", (0, 9, 0), "root")  # the ball on its way down
    m.cube("drop", (-2, 7, -2), (4, 4, 4), flat(G["white"]))
    m.save()

    p = "animation.gs.drum"
    idle = Anim(f"{p}.idle", 6, loop=True)
    idle.rot("wheel", (0, 0), (3, (0, 0, 3), "sine"), (6, 0, "sine")).scale("drop", (0, 0))
    spin = Anim(f"{p}.draw", 1.5, hold=True)  # wind back, three turns, hole at the bottom, ball out
    spin.rot("wheel", (0, 0), (0.18, (0, 0, 22), "out"), (1.02, (0, 0, -1260), "inout"), (1.1, (0, 0, -1266), "out"), (1.2, (0, 0, -1260), "sine"))
    spin.scale("drop", (0, 0), (1.04, 0), (1.05, 1, "step"), (1.5, 1), )
    spin.pos("drop", (1.04, (0, 0, -4)), (1.2, (0, -3.4, -8), "in"), (1.27, (0, -1.6, -10), "out"), (1.34, (0, -3.4, -12), "in"), (1.5, (0, -3.4, -14), "out"))
    spin.pos("root", (1.0, 0), (1.05, (0, -.5, 0)), (1.12, 0))
    spin.sound(0.0, "rattle")
    fever = Anim(f"{p}.fever", 0.8, loop=True)  # jackpot: turns by itself and rocks on its feet
    fever.rot("wheel", (0, 0), (0.8, (0, 0, -720))).scale("drop", (0, 0))
    fever.rot("root", (0, 0), (0.1, (0, 0, 1.5)), (0.2, 0), (0.3, (0, 0, -1.5)), (0.4, 0), (0.5, (0, 0, 1.5)), (0.6, 0), (0.7, (0, 0, -1.5)), (0.8, 0))
    fever.pos("root", *[(i * .1, (0, .8 if i % 2 else 0, 0)) for i in range(9)])
    reach = Anim(f"{p}.reach", 2, loop=True)  # the last ball: it turns slowly, and the handle trembles
    reach.rot("wheel", (0, 0), (2, (0, 0, -360))).scale("drop", (0, 0))
    reach.pos("root", *[(i * .125, (.25 if i % 2 else -.25, 0, 0)) for i in range(17)])
    enter = Anim(f"{p}.enter", 1.0, hold=True)
    enter.scale("drop", (0, 0)).pos("root", (0, (0, -60, 0)), (0.5, (0, 3, 0), "out"), (0.62, 0, "in")).scale("root", (0.5, 1), (0.64, (1.08, .9, 1.08)), (0.8, 1, "out"))
    enter.rot("wheel", (0, 0), (0.9, (0, 0, -360), "out"))
    save_anims("drum", idle, spin, fever, reach, enter)


def base_front(f, w, h):
    c = surface(w, h, VERMIL, f, 3, "basef", grain=.15)
    for x in range(2, w - 2, 6):
        c.rect(x, 1, 3, h - 2, CREAM[4])
    return c


def tray(f, w, h):
    c = C(w, h, VERMIL[2]).frame(0, 0, w, h, BRASS[3])
    c.rect(1, 1, w - 2, 1, VERMIL[1])
    return c


BALLS = {"white": "#fbf6e6", "red": "#ef4a30", "blue": "#4aa3ea", "green": "#78cf57", "gold": "#ffcb3a"}


def ball():
    """A round thing from three boxes, one skin per colour (array in the render controller)."""
    for k, c in BALLS.items():
        m = Model("ball", 32, bounds=(2, 2), bounds_offset=(0, 0, 0))
        m.bone("root", (0, 0, 0))
        m.bone("ball", (0, 0, 0), "root")
        lo, hi = mix(c, "#2a1a30", .45), mix(c, "#ffffff", .55)

        def skin(f, w, h):
            a = 90 if k != "gold" else 36
            s = C(w, h, col(c, a))
            if f == "down":
                return C(w, h, col(lo, a))
            s.rect(0, h - max(1, h // 4), w, h, col(lo, a))
            if f == "up":
                return C(w, h, col(mix(c, "#ffffff", .2), a))
            s.rect(1, 1, max(1, w // 3), max(1, h // 4), col(hi, 20))
            return s
        m.cube("ball", (-4, -2.5, -2.5), (8, 5, 5), skin)
        m.cube("ball", (-2.5, -4, -2.5), (5, 8, 5), skin)
        m.cube("ball", (-2.5, -2.5, -4), (5, 5, 8), skin)
        m.cube("ball", (-3.3, -3.3, -3.3), (6.6, 6.6, 6.6), skin)
        m.save(texture=f"ball/{k}")
    p = "animation.gs.ball"
    a = Anim(f"{p}.fly", 0.5, loop=True)
    a.rot("ball", (0, 0), (0.5, (-360, 0, 90)))
    b = Anim(f"{p}.pop", 0.5, hold=True)  # into its socket on the board
    b.scale("root", (0, 0), (0.12, 1.5, "out"), (0.24, .85), (0.34, 1.08), (0.44, 1))
    c = Anim(f"{p}.tease", 0.3, loop=True)  # the third one, not decided yet
    c.rot("ball", (0, 0), (0.3, (0, 360, 0))).scale("root", (0, 1), (0.15, 1.18, "sine"), (0.3, 1, "sine"))
    d = Anim(f"{p}.cheer", 0.6, loop=True)
    d.scale("root", (0, 1.1), (0.08, 1.5, "out"), (0.3, 1.1, "sine"), (0.6, 1.1)).rot("ball", (0, 0), (0.6, (0, 360, 0)))
    e = Anim(f"{p}.sit", 0.3, hold=True)  # settled: a hard stop, then it lies still
    e.scale("root", (0, 1.9), (0.1, .88, "out"), (0.2, 1.06), (0.3, 1)).rot("ball", (0, (-200, 0, 0)), (0.3, (0, 0, 0), "out"))
    save_anims("ball", a, b, c, d, e)


def bell():
    m = Model("bell", 128, bounds=(6, 7), bounds_offset=(0, 2, 0))
    m.bone("root")
    m.bone("yoke", (0, 46, 0), "root")
    m.cube("yoke", (-3, 42, -3), (6, 6, 6), paint(BRASS, 3, "knob", grain=0))
    m.cube("yoke", (-1, 48, -1), (2, 14, 2), lambda f, w, h: rope(w, h))
    m.bone("bell", (0, 44, 0), "yoke")

    def body(level, key, band=False):
        def f(face, w, h):
            c = surface(w, h, BRASS, face, level, ("bell", key), top=1.2, bottom=-1.4, grain=.12, scale=5)
            if face in ("up", "down"):
                return c
            c.rect(1, 1, 2, h - 2, BRASS[5]).rect(w - 3, 0, 3, h, BRASS[2])
            if band:
                c.rect(0, h - 5, w, 1, BRASS[1]).rect(0, h - 6, w, 1, BRASS[5]).rect(0, 2, w, 1, BRASS[2])
                for x in range(3, w - 3, 6):
                    c.rect(x, h // 2 - 2, 3, 3, BRASS[1]).px(x + 1, h // 2 - 1, BRASS[6])
            return c
        return f
    m.cube("bell", (-6, 38, -6), (12, 6, 12), body(4, "a"))
    m.cube("bell", (-9, 24, -9), (18, 14, 18), body(4, "b", True))
    m.cube("bell", (-7.5, 24.5, -10), (15, 13, 20), body(4, "b2", True))
    m.cube("bell", (-10, 24.5, -7.5), (20, 13, 15), body(4, "b3", True))
    m.cube("bell", (-11, 19, -11), (22, 5, 22), faces(body(4, "c"), down=flat(INK[1])))
    m.cube("bell", (-13, 16, -13), (26, 3, 26), faces(body(5, "lip"), down=lambda f, w, h: C(w, h, BRASS[2]).rect(3, 3, w - 6, h - 6, INK[0])))
    m.bone("clapper", (0, 38, 0), "bell")
    m.cube("clapper", (-1, 16, -1), (2, 20, 2), paint(GALV, 2, "rod", grain=0))
    m.cube("clapper", (-3, 11, -3), (6, 6, 6), paint(BRASS, 2, "clap", grain=0))
    m.save()
    p = "animation.gs.bell"
    # comes down swinging, hits once, sings
    a = Anim(f"{p}.strike", 1.5, hold=True)
    a.scale("root", (0, 0.1), (0.1, 1.12, "out"), (0.16, 1), (1.15, 1), (1.5, (0, 1.3, 0), "in"))
    a.rot("yoke", (0, (-58, 0, 0)), (0.12, (-66, 0, 0), "out"), (0.24, (38, 0, 0), "in"), (0.5, (-26, 0, 0), "sine"), (0.78, (17, 0, 0), "sine"), (1.06, (-9, 0, 0), "sine"), (1.4, 0, "sine"))
    a.rot("clapper", (0, (30, 0, 0)), (0.24, (34, 0, 0), "in"), (0.27, (-40, 0, 0)), (0.5, (28, 0, 0), "sine"), (0.78, (-20, 0, 0), "sine"), (1.1, 0, "sine"))
    a.scale("bell", (0.24, 1), (0.27, (1.14, .9, 1.14)), (0.33, (.95, 1.06, .95)), (0.4, (1.05, .97, 1.05)), (0.5, 1))
    b = Anim(f"{p}.hang", 2.0, loop=True)
    b.rot("yoke", (0, (3, 0, 0)), (1, (-3, 0, 0), "sine"), (2, (3, 0, 0), "sine"))
    c = Anim(f"{p}.fever", 0.8, loop=True)
    c.rot("yoke", (0, (42, 0, 0)), (0.4, (-42, 0, 0), "sine"), (0.8, (42, 0, 0), "sine"))
    c.rot("clapper", (0, (-26, 0, 0)), (0.4, (26, 0, 0), "sine"), (0.8, (-26, 0, 0), "sine"))
    save_anims("bell", a, b, c)


def rope(w, h):
    c = C(w, h)
    for y in range(h):
        for x in range(w):
            c.px(x, y, VERMIL[4] if (x + y) % 4 < 2 else CREAM[5])
    return c


def can():
    m = Model("can", 32, density=2, bounds=(1.5, 1.5), bounds_offset=(0, 0, 0))
    m.bone("root")
    m.bone("can", (0, 0, 0), "root")

    def side(f, w, h):
        if f in ("up", "down"):
            c = C(w, h, GALV[4]).frame(0, 0, w, h, GALV[2])
            return c.rect(w // 2 - 1, h // 2 - 2, 2, 3, GALV[1]) if f == "up" else c
        c = surface(w, h, TEAL, f, 4, "can", grain=.1)
        c.rect(0, 0, w, 1, GALV[5]).rect(0, h - 1, w, 1, GALV[3]).rect(0, 5, w, 4, CREAM[4]).rect(w // 2 - 1, 5, 3, 4, VERMIL[3]).rect(1, 2, 1, h - 4, TEAL[6])
        return c
    m.cube("can", (-2, -3.5, -2), (4, 7, 4), side)
    m.cube("can", (-1.5, 3.5, -.5), (3, 2, 1), flat("#dff8f060"))
    m.save()
    a = Anim("animation.gs.can.fly", 0.6, loop=True)
    a.rot("can", (0, 0), (0.6, (-720, 0, 360)))
    save_anims("can", a)


def key_model():
    m = Model("key", 64, density=1, bounds=(3, 3), bounds_offset=(0, 0, 0))
    m.bone("root")
    m.bone("key", (0, 0, 0), "root")
    b = lambda lv, k: paint(BRASS, lv, ("key", k), grain=.15)
    # the bow is a square ring, the bit has two teeth; it flies bit first (-z)
    m.cube("key", (-5, -1, 6), (10, 2, 2), b(4, 1))
    m.cube("key", (-5, -1, 14), (10, 2, 2), b(4, 1))
    m.cube("key", (-5, -1, 8), (2, 2, 6), b(4, 2))
    m.cube("key", (3, -1, 8), (2, 2, 6), b(4, 2))
    m.cube("key", (-2, -1.5, 4), (4, 3, 2), b(5, 3))
    m.cube("key", (-1, -1, -14), (2, 2, 18), b(4, 4))
    m.cube("key", (1, -1, -14), (5, 2, 2), b(4, 5))
    m.cube("key", (1, -1, -10), (4, 2, 2), b(4, 5))
    m.cube("key", (1, -1, -7), (2.5, 2, 1.5), b(4, 5))
    m.cube("key", (-3, 0, 16), (6, 0, 9), lambda f, w, h: tag(w, h), only=("up", "down"))
    m.save()
    a = Anim("animation.gs.key.fly", 0.4, loop=True)
    a.rot("key", (0, 0), (0.4, (0, 0, 360)))
    b_ = Anim("animation.gs.key.stuck", 0.3, hold=True)
    b_.rot("key", (0, (14, 0, 0)), (0.05, (-9, 0, 0)), (0.11, (6, 0, 0)), (0.18, (-3, 0, 0)), (0.3, 0))
    save_anims("key", a, b_)


def tag(w, h):
    c = C(w, h, CREAM[4]).frame(0, 0, w, h, CREAM[2])
    return c.rect(2, 3, w - 4, 1, VERMIL[3]).rect(2, 5, w - 3, 1, INK[3])


def main():
    drum(), ball(), bell(), can(), key_model()


if __name__ == "__main__":
    main()

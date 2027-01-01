"""The four little shows that decide the last ball. Each stands in an open shop and plays a lead-up, then an ending."""
import math

from .core import C, Anim, Model, col, faces, flat, mix, paint, rng, save_anims, surface
from .arcade import crate, lamp_px, lantern
from .draw import D
from .palette import BRASS, CREAM, FLESH, GALV, GINGER, INK, LAMP, LEAF, NIGHT, PAPER, RUBBER, STEEL, TEAL, TILE, VERMIL, WOOD, G


def room(m, wall, floor=WOOD, paint_wall=None):
    """The inside of a shop: back wall with a painted picture, side walls, floor, ceiling light."""
    m.bone("room", parent="root")
    m.cube("room", (-50, 0, 46), (100, 76, 1), lambda f, w, h: back(w, h, wall, paint_wall), only=("north",))
    for s in (-1, 1):
        m.cube("room", (-50 if s < 0 else 49, 0, 2), (1, 76, 44), lambda f, w, h: side(w, h, wall), only=("west" if s < 0 else "east",))
    m.cube("room", (-50, -.2, 2), (100, .4, 44), lambda f, w, h: planks(w, h, floor), only=("up",))
    m.cube("room", (-50, 76, 2), (100, 1, 44), lambda f, w, h: C(w, h, mix(wall, "#000000", .7)), only=("down",))


def planks(w, h, mat):
    c = C(w, h)
    for y in range(h):
        r = rng("plank", y // 6)
        o = int(r.integers(0, 30))
        for x in range(w):
            c.a[y, x] = mat[2 if y % 6 == 5 or (x + o) % 34 == 0 else 3 + int(((x + o) // 34) % 2)]
    return c


def side(w, h, wall):
    c = C(w, h)
    for y in range(h):
        for x in range(w):
            c.a[y, x] = mix(mix(wall, "#ffdca0", .18), "#0c0814", .25 + .45 * (y / h) + (.1 if x % 9 == 0 else 0))
    for y in (18, 36):  # shelves with boxes
        c.rect(2, y, w - 4, 2, WOOD[4])
        r = rng("shelf", y, wall)
        x = 3
        while x < w - 8:
            n, k = int(r.integers(4, 8)), ("#c8432f", "#efdcae", "#3c6a8c", "#e0a63a", "#4da696")[r.integers(5)]
            hh = int(r.integers(6, 12))
            c.rect(x, y - hh, n, hh, mix(k, "#1a1020", .3)).rect(x, y - hh, n, 1, mix(k, "#ffffff", .2))
            x += n + 1
    return c


def back(w, h, wall, fn):
    d = D(w, h)
    for y in range(h):
        for x in range(w):
            g = max(0.0, 1 - math.hypot((x - w / 2) / 46, (y - 26) / 46))
            d.a[y, x] = mix(mix(wall, "#0c0814", .55), mix(wall, "#ffdca0", .45), g)
    if fn:
        fn(d, w, h)
    d.rect(0, h - 10, w, 10, WOOD[2]).rect(0, h - 10, w, 1, WOOD[4])
    return d


def bulb(m, x=0, y=76, z=24):
    m.bone("bulb", (x, y, z), "root")
    m.cube("bulb", (x - .5, y - 12, z - .5), (1, 12, 1), flat(INK[2]))
    m.cube("bulb", (x - 5, y - 14, z - 5), (10, 2, 10), paint(TEAL, 3, "shade", grain=0))
    m.cube("bulb", (x - 2, y - 18, z - 2), (4, 4, 4), flat(G["amber_hot"]))


# ------------------------------------------------------------------ 1 star: the umbrella
def umbrella():
    m = Model("show_umbrella", 256, bounds=(8, 8), bounds_offset=(0, 2.4, 0))
    m.bone("root")

    def rain(d, w, h):
        d.rect(30, 10, 40, 36, WOOD[2]).rect(32, 12, 36, 32, "#3b5878").rect(49, 12, 2, 32, WOOD[2]).rect(32, 27, 36, 2, WOOD[2])
        r = rng("rain")
        for _ in range(40):
            x, y = r.integers(33, 66), r.integers(13, 40)
            d.rect(x, y, 1, 3, "#a8c8e0")
    room(m, "#4a6a8a", paint_wall=rain)
    bulb(m, 26)
    m.cube("room", (-16, 0, 14), (32, 7, 20), faces(paint(VERMIL, 3, "podium"), up=paint(CREAM, 4, "podtop", scale=5)))
    for x in (-40, 34):
        m.cube("room", (x, 0, 30), (9, 16, 9), faces(paint(GALV, 2, "bin"), up=flat(INK[0])))
        for i in range(3):
            c = ("#3f6a4c", "#e0a63a", "#56506e")[i]
            m.cube("room", (x + 1 + i * 2.6, 8, 33 + i), (2, 26 + i * 2, 2), flat(c), rot=(0, 0, 7 - 7 * i), pivot=(x + 4, 8, 34))
    # the hero: an old umbrella on one leg, with a face sewn on. It tries.
    m.bone("um", (0, 7, 24), "root")
    m.bone("pole", (0, 7, 24), "um")
    m.cube("pole", (-1, 11, 23), (2, 44, 2), paint(WOOD, 4, "pole", grain=.1))
    m.cube("pole", (-1, 7, 23), (2, 4, 2), paint(VERMIL, 4, "foot", grain=0))
    m.cube("pole", (1, 7, 23), (4, 2, 2), paint(VERMIL, 4, "foot2", grain=0))
    m.cube("pole", (-1.5, 53, 22.5), (3, 4, 3), paint(BRASS, 4, "tip", grain=0))

    def panel(i):
        c = VERMIL if i % 2 == 0 else CREAM

        def f(face, w, h):
            p = C(w, h)
            for y in range(h):
                half = (w / 2) * min(1, (y + 1.5) / (h - 3)) if y < h - 2 else w / 2 - 1.5 * (y - h + 2)
                for x in range(w):
                    if abs(x - w / 2 + .5) <= half:
                        e = abs(x - w / 2 + .5) > half - 1.2
                        p.a[y, x] = c[2 if e else 3 if (face == "south") else 4]
            p.rect(0, h - 4, w, 1, c[2])
            return p
        return f
    for i in range(8):
        m.bone(f"ray{i}", (0, 53, 24), "pole", rot=(0, 45 * i + 22.5, 0))
        m.bone(f"cloth{i}", (0, 53, 24), f"ray{i}")
        m.cube(f"cloth{i}", (-10, 27, 24), (20, 26, 0), panel(i), only=("north", "south"))
        m.cube(f"cloth{i}", (-.4, 27, 23.7), (.8, 26, .8), flat(INK[2]), only=("north", "south"))
    m.bone("face", (0, 44, 22), "pole")
    m.cube("face", (-5, 40, 19.5), (4, 4, 1), flat(CREAM[6]))
    m.cube("face", (1, 40, 19.5), (4, 4, 1), flat(CREAM[6]))
    m.bone("pupils", (0, 42, 19), "face")
    m.cube("pupils", (-3.6, 41, 19), (2, 2, 1), flat(INK[0]))
    m.cube("pupils", (1.8, 41, 19), (2, 2, 1), flat(INK[0]))
    m.cube("face", (-2, 36, 19.5), (4, 1.5, 1), flat(INK[1]))
    m.save(folder="entity/street")
    p = "animation.gs.show_umbrella"

    def opened(a, *keys):
        for i in range(8):
            a.rot(f"cloth{i}", *[(t, (v, 0, 0), *e) for t, v, *e in keys])
    a = Anim(f"{p}.play", 3.0, hold=True)  # shake, hop, strain - nearly - fall back - one more time
    opened(a, (0, 6), (.5, 6), (.8, 26, "out"), (1.0, 8, "in"), (1.35, 8), (1.75, 46, "out"), (1.95, 42), (2.15, 9, "in"), (2.5, 6), (3.0, 30, "in"))
    a.rot("um", (0, 0), (.2, (0, 0, 6)), (.35, (0, 0, -6)), (.5, 0), (1.35, (-10, 0, 0), "out"), (1.75, (8, 0, 0), "out"), (2.15, (0, 0, -9), "in"), (2.4, 0, "out"), (3.0, (-7, 0, 0)))
    a.pos("um", (0, 0), (.5, 0), (.65, (0, 5, 0), "out"), (.8, 0, "in"), (1.4, (0, -2, 0)), (1.75, (0, 6, 0), "out"), (1.95, 0, "in"), (2.5, 0), (3.0, (0, -3, 0), "sine"))
    a.scale("um", (1.35, 1), (1.45, (1.1, .86, 1.1)), (1.75, (.95, 1.1, .95)), (2.0, 1), (2.5, 1), (3.0, (1.14, .82, 1.14), "sine"))
    a.pos("pupils", (0, 0), (.9, (0, 1, 0)), (1.8, (0, 1, 0)), (2.0, (0, -1, 0)), (2.6, 0))
    w = Anim(f"{p}.win", 1.6, hold=True)
    opened(w, (0, 30), (.1, 78, "out"), (.2, 62), (.32, 70), (1.6, 66))
    w.scale("um", (0, (1.14, .82, 1.14)), (.1, (.9, 1.25, .9), "out"), (.25, 1)).pos("um", (0, (0, -3, 0)), (.3, (0, 16, 0), "out"), (.8, (0, 10, 0), "sine"), (1.6, (0, 14, 0), "sine"))
    w.rot("um", (0, 0), (1.6, (0, 540, 0), "out"))
    l = Anim(f"{p}.lose", 1.6, hold=True)  # turns inside out
    opened(l, (0, 30), (.12, 60, "out"), (.3, 125, "in"), (.5, 118), (.7, 122), (1.6, 120))
    l.rot("um", (0, (-7, 0, 0)), (.3, (0, 0, 8)), (.6, (0, 0, -4)), (1.0, (16, 0, 5), "sine"), (1.6, (18, 0, 6))).pos("um", (0, (0, -3, 0)), (.3, (0, 2, 0)), (.5, 0))
    l.scale("um", (0, (1.14, .82, 1.14)), (.2, 1)).pos("pupils", (.5, 0), (.8, (0, -1, 0)))
    save_anims("show_umbrella", a, w, l)


# ------------------------------------------------------------------ 2 stars: the cat and the mackerel
def fish():
    m = Model("show_fish", 256, bounds=(8, 8), bounds_offset=(0, 2.4, 0))
    m.bone("root")

    def tiles(d, w, h):
        for y in range(0, h, 7):
            for x in range(0, w, 7):
                if (x // 7 + y // 7) % 2:
                    d.a[y:y + 6, x:x + 6, :3] = (d.a[y:y + 6, x:x + 6, :3] * .88).astype("uint8")
        d.rect(18, 8, 64, 14, "#f4ead0").rect(18, 20, 64, 2, VERMIL[3]).text(21, 11, "TODAY: ONE FISH", "#8c2f26", 1)
    room(m, "#5f9a92", paint_wall=tiles)
    bulb(m, -30)
    m.cube("room", (-34, 0, 16), (68, 18, 22), faces(paint(TEAL, 3, "counter", scale=5), up=ice, north=lambda f, w, h: counter(w, h)))
    m.bone("fish", (8, 20, 26), "root")
    blue = lambda f, w, h: mackerel(f, w, h)
    m.cube("fish", (-4, 18, 23), (22, 5, 6), blue)
    m.cube("fish", (-9, 18.5, 24), (5, 4, 4), faces(paint(STEEL, 5, "fh", grain=0), north=lambda f, w, h: C(w, h, STEEL[5]).rect(1, 1, 2, 2, INK[0]).px(1, 1, CREAM[6]), up=paint(STEEL, 3, "fh2")))
    m.bone("tail", (18, 20, 26), "fish")
    m.cube("tail", (18, 17.5, 25.5), (7, 7, 1), paint(STEEL, 3, "ft"))
    # the cat: round, grey, one ear torn, a shopkeeper's bib
    fur = lambda lv, k: paint(GINGER, lv, ("cat", k), grain=.25)
    m.bone("cat", (-20, 18, 26), "root")
    m.bone("cbody", (-26, 24, 26), "cat")
    m.cube("cbody", (-38, 20, 20), (20, 11, 12), faces(fur(3, 1), north=stripes))
    m.cube("cbody", (-21, 20, 20.5), (3, 9, 11), paint(VERMIL, 4, "bib"))
    for i, (x, z) in enumerate(((-36, 21), (-36, 28), (-22, 21), (-22, 28))):
        m.bone(f"leg{i}", (x + 1.5, 21, z + 1.5), "cbody")
        m.cube(f"leg{i}", (x, 18, z), (3, 4, 3), fur(5 if i > 1 else 4, 2))
    m.bone("ctail", (-38, 29, 26), "cbody")
    m.cube("ctail", (-51, 28, 25), (14, 3, 3), faces(fur(3, 3), west=flat(CREAM[5])))
    m.bone("chead", (-18, 29, 26), "cbody")
    m.cube("chead", (-20, 25, 20), (11, 10, 12), faces(fur(4, 4), north=cat_side, west=cat_face))
    for z, hgt in ((20, 5), (28, 3.5)):
        m.cube("chead", (-16, 35, z), (2, hgt, 4), faces(fur(3, 5), west=flat("#d98a86")))
    m.save(folder="entity/street")
    p = "animation.gs.show_fish"
    a = Anim(f"{p}.play", 3.0, hold=True)  # sneaks up. stops when the fish twitches. sneaks. crouches, wiggles.
    a.pos("cat", (0, (-34, 0, 0)), (.5, (-20, 0, 0), "sine"), (.95, (-20, 0, 0)), (1.4, (-9, 0, 0), "sine"), (1.9, (-9, 0, 0)), (2.3, (-3, -1, 0), "sine"), (3, (-5, -2, 0), "sine"))
    for i in range(4):
        s = 1 if i in (0, 3) else -1
        a.rot(f"leg{i}", *[(t / 8, (0, 0, s * (26 if t % 2 else -26) if t / 8 < .5 or 1 < t / 8 < 1.4 else 0)) for t in range(0, 19)])
    a.rot("cbody", (1.9, 0), (2.3, (0, 0, 9), "sine"), (2.45, (4, 0, 10)), (2.55, (-4, 0, 10)), (2.65, (4, 0, 10)), (2.75, (-4, 0, 10)), (2.85, (4, 0, 10)), (3, (0, 0, 12)))
    a.rot("chead", (0, 0), (.6, 0), (.7, (0, -32, 0), "out"), (.95, (0, -32, 0)), (1.1, 0), (2, (0, 0, -8)))
    a.rot("ctail", (0, (0, 0, 20)), (.75, (0, 0, 20)), (.85, (0, 0, -40), "out"), (1.2, (0, 20, -10), "sine"), (1.9, (0, -20, 0), "sine"), (2.6, (0, 24, -20), "sine"), (3, (0, -20, -20), "sine"))
    a.rot("fish", (.55, 0), (.62, (0, 0, 14), "out"), (.72, 0, "in"), (1.65, 0), (1.72, (0, 0, -12)), (1.8, 0), (2.9, 0))
    a.rot("tail", (.55, 0), (.62, (0, 40, 0)), (.72, 0), (1.65, 0), (1.72, (0, -40, 0)), (1.8, 0))
    w = Anim(f"{p}.win", 1.6, hold=True)  # pounce, fish in its mouth, sits up proud
    w.pos("cat", (0, (-5, -2, 0)), (.2, (12, 18, 0), "out"), (.38, (16, 0, 0), "in"), (.9, (6, 0, 0), "sine"), (1.6, (6, 0, 0)))
    w.rot("cbody", (0, (0, 0, 12)), (.2, (0, 0, -24)), (.38, (0, 0, 14)), (.55, 0), (1.0, (0, 0, -18), "sine"), (1.6, (0, 0, -18)))
    w.rot("chead", (.4, 0), (.6, (0, 0, 20)), (.9, (0, -50, -6), "sine"), (1.6, (0, -50, 4), "sine"))
    w.pos("fish", (.36, 0), (.6, (-6, 10, -8), "out"), (.9, (-14, 15, -6), "sine"), (1.6, (-14, 15, -6)))
    w.rot("fish", (.36, 0), (.6, (0, 30, 0)), (.9, (0, 70, 0)), (1.1, (0, 70, 12)), (1.3, (0, 70, -8)), (1.6, (0, 70, 0)))
    w.rot("ctail", (0, (0, 0, -20)), (.3, (0, 0, -80)), (1.0, (0, 30, -60), "sine"), (1.6, (0, -30, -60), "sine"))
    l = Anim(f"{p}.lose", 1.6, hold=True)  # the fish gets up on its tail and slaps it
    l.pos("cat", (0, (-5, -2, 0)), (.16, (2, 6, 0), "out"), (.34, (2, 2, 0)), (.42, (-8, 6, 0), "out"), (.9, (-44, 0, 0), "in"), (1.6, (-44, 0, 0)))
    l.rot("cbody", (0, (0, 0, 12)), (.16, (0, 0, -14)), (.38, 0), (.46, (0, 0, -50), "out"), (.9, (0, 0, -180)), (1.6, (0, 0, -180)))
    l.pos("fish", (0, 0), (.2, (-4, 8, 0), "out"), (.5, (-4, 8, 0)), (.9, 0, "in"))
    l.rot("fish", (0, 0), (.2, (0, 0, 70), "out"), (.3, (0, 0, 84)), (.38, (0, 0, -30), "in"), (.55, (0, 0, -20)), (.9, 0, "in"))
    l.rot("tail", (.2, 0), (.38, (0, 0, -40)), (.6, 0))
    save_anims("show_fish", a, w, l)


def ice(f, w, h):
    c, r = C(w, h, "#bcdde4"), rng("ice")
    for _ in range(90):
        x, y = r.integers(w - 3), r.integers(h - 2)
        c.rect(x, y, 3, 2, ("#e9f7f8", "#a3cbd6", "#d4ecef", "#ffffff")[r.integers(4)])
    return c.frame(0, 0, w, h, GALV[4])


def counter(w, h):
    c = surface(w, h, TEAL, "north", 3, "counterf", grain=.2, scale=5)
    for x in range(4, w - 8, 16):
        c.rect(x, 4, 10, 10, CREAM[4]).rect(x + 1, 6, 7, 1, INK[3]).rect(x + 1, 9, 5, 2, VERMIL[3])
    return c


def mackerel(f, w, h):
    c = surface(w, h, STEEL, f, 5 if f != "up" else 2, "mack", top=-2.2, bottom=1.4, grain=0)
    if f in ("north", "south", "up"):
        for x in range(1, w, 3):
            c.rect(x, 0, 1, 2 if f != "up" else h - 1, STEEL[1])
        if f != "up":
            c.rect(0, 2, w, 1, "#8fd0d8")
    return c


def stripes(f, w, h):
    c = surface(w, h, GINGER, f, 3, "catn", grain=.2)
    for x in (4, 8, 12):
        c.rect(x, 0, 2, 5, GINGER[1]).rect(x + 1, 5, 1, 2, GINGER[2])
    return c.rect(0, h - 2, w, 2, GINGER[6])


def cat_side(f, w, h):
    c = surface(w, h, GINGER, "north", 4, "cats", grain=.2)
    return c.rect(w - 4, 3, 2, 3, "#9be36a").rect(w - 3, 3, 1, 3, INK[0]).rect(w - 3, 7, 3, 2, GINGER[6]).rect(1, 2, 3, 1, GINGER[2]).rect(1, 5, 2, 1, GINGER[2]).rect(w - 8, 7, 5, 1, GINGER[6])


def cat_face(f, w, h):
    c = surface(w, h, GINGER, "north", 4, "catf", grain=.2)
    c.rect(2, 3, 2, 3, "#9be36a").rect(w - 4, 3, 2, 3, "#9be36a").rect(3, 3, 1, 3, INK[0]).rect(w - 3, 3, 1, 3, INK[0])
    c.rect(w // 2 - 2, 6, 4, 3, GINGER[6]).rect(w // 2 - 1, 6, 2, 1, "#d98a86").px(w // 2 - 1, 8, INK[1]).px(w // 2, 8, INK[1])
    return c.rect(4, 0, 1, 2, GINGER[1]).rect(w - 5, 0, 1, 2, GINGER[1]).rect(w // 2, 0, 1, 2, GINGER[1])


# ------------------------------------------------------------------ 3 stars: the last egg
def ramen():
    m = Model("show_ramen", 256, bounds=(8, 8), bounds_offset=(0, 2.4, 0))
    m.bone("root")

    def wall(d, w, h):
        for i in range(5):
            x = 12 + i * 16
            d.rect(x, 6, 12, 22, "#f2e4c0").rect(x, 6, 12, 2, VERMIL[3])
            for y in (11, 15, 19, 23):
                d.rect(x + 3, y, 6 - (y % 3), 2, INK[3])
    room(m, "#a8503c", paint_wall=wall)
    m.cube("room", (-47, 0, 9), (94, 13, 32), faces(paint(WOOD, 3, "cart", scale=6), up=paint(WOOD, 5, "carttop", scale=7)))
    m.bone("hero", (0, 16, 25), "root")
    for i in range(4):  # short door curtains
        m.bone(f"noren{i}", (-36 + i * 24, 74, 8), "root")
        m.cube(f"noren{i}", (-47 + i * 24, 56, 8), (22, 18, 0), lambda f, w, h, i=i: noren(w, h, i), only=("north", "south"))
    m.bone("bowl", (0, 16, 25), "hero")
    b = lambda f, w, h: bowl_side(f, w, h)
    m.cube("bowl", (-8, 16, 17), (16, 3, 16), paint(CREAM, 3, "foot"))
    m.cube("bowl", (-15, 19, 10), (30, 11, 30), faces(b, up=soup))
    for s in (-1, 1):
        m.cube("bowl", (-17 if s < 0 else 15, 23, 10), (2, 8, 30), b)
        m.cube("bowl", (-17, 23, 8 if s < 0 else 40), (34, 8, 2), b)
    m.cube("bowl", (-10, 30, 26), (12, 1.5, 9), faces(flat("#e8c9a0"), up=pork))
    m.cube("bowl", (4, 29, 31), (9, 9, 1), flat("#1f3a2c"), rot=(-14, 0, 6))
    m.bone("yolk", (5, 30, 18), "bowl")  # the other half, already there
    m.cube("yolk", (1, 29.5, 14), (8, 2, 8), faces(flat("#fdf6e4"), up=yolk))
    for i in range(3):
        m.bone(f"steam{i}", (-8 + i * 8, 32, 24), "hero")
        m.cube(f"steam{i}", (-11 + i * 8, 32, 24), (6, 22, 0), steam, only=("north", "south"))
    m.bone("ladle", (26, 60, 25), "hero")
    m.cube("ladle", (25, 34, 24), (2, 34, 2), paint(WOOD, 4, "handle", grain=.1))
    m.cube("ladle", (18, 30, 20), (12, 4, 10), faces(paint(GALV, 4, "cup"), up=lambda f, w, h: C(w, h, GALV[1]).frame(0, 0, w, h, GALV[5])))
    m.bone("egg", (24, 37, 25), "hero")
    m.cube("egg", (20, 33.5, 21.5), (8, 7, 7), egg)
    m.cube("egg", (18.8, 34.5, 22.5), (10.4, 5, 5), egg)
    m.cube("egg", (21, 32.7, 22.5), (6, 8.6, 5), egg)
    m.cube("egg", (21, 34.5, 20.7), (6, 5, 8.6), egg)
    m.bone("crack", (24, 16, 25), "hero")
    m.cube("crack", (14, 16.1, 15), (20, .3, 18), faces(None, up=splat))
    m.save(folder="entity/street")
    p = "animation.gs.show_ramen"

    def warm(a, L):
        a.scale("hero", 1.4).pos("hero", (0, (-4, -3, 0)))
        for i in range(3):
            o = i * .37
            a.scale(f"steam{i}", (0, (1, .8 + .2 * math.sin(o * 6), 1)), (L / 2, (1.15, 1.1, 1), "sine"), (L, (1, .8 + .2 * math.sin(o * 6), 1), "sine"))
        for i in range(4):
            a.rot(f"noren{i}", (0, (3, 0, 0)), (L / 2, (-3, 0, 0), "sine"), (L, (3, 0, 0), "sine"))
    a = Anim(f"{p}.play", 3.0, hold=True)  # wobbling on the ladle, rolls to one lip, to the other, and up it goes
    warm(a, 3.0)
    a.scale("crack", 0)
    a.pos("ladle", (0, (30, 10, 0)), (.5, 0, "out"), (2.2, (-6, 0, 0), "sine"), (2.45, (-6, -5, 0), "sine"), (2.6, (-6, 8, 0), "out"), (3, (-6, 2, 0), "sine"))
    a.rot("ladle", (.5, 0), (.9, (0, 0, 10), "sine"), (1.3, (0, 0, -12), "sine"), (1.7, (0, 0, 13), "sine"), (2.1, (0, 0, -6), "sine"), (2.45, 0))
    a.pos("egg", (0, (30, 10, 0)), (.5, 0, "out"), (.9, (-4, 0, 0), "sine"), (1.3, (4.5, 0, 0), "sine"), (1.7, (-7, 0, 0), "sine"), (2.1, (-4, 0, 0), "sine"), (2.45, (-6, -5, 0), "sine"), (2.6, (-7, 8, 0), "out"), (3, (-14, 27, 0), "out"))
    a.rot("egg", (.5, 0), (.9, (0, 0, 60), "sine"), (1.3, (0, 0, -80), "sine"), (1.7, (0, 0, 80), "sine"), (2.2, (0, 0, 0), "sine"), (2.6, 0), (3, (0, 0, 300)))
    w = Anim(f"{p}.win", 1.6, hold=True)
    warm(w, 1.6)
    w.scale("crack", 0)
    w.pos("egg", (0, (-14, 27, 0)), (.3, (-30, -4, -6), "in"), (.36, (-30, -7, -6)), (.5, (-30, -3, -6), "out"), (1.6, (-30, -4, -6))).rot("egg", (0, (0, 0, 300)), (.3, (0, 0, 720)), (1.6, (0, 0, 720)))
    w.pos("bowl", (.28, 0), (.33, (0, -1.5, 0)), (.45, (0, 2.5, 0), "out"), (.58, 0, "in")).scale("bowl", (.28, 1), (.33, (1.08, .9, 1.08)), (.5, 1, "out"))
    w.pos("ladle", (0, (-6, 2, 0)), (.5, (20, 30, 0), "in")).rot("ladle", (0, 0), (.5, (0, 0, 30)))
    l = Anim(f"{p}.lose", 1.6, hold=True)
    warm(l, 1.6)
    l.pos("egg", (0, (-14, 27, 0)), (.34, (0, -18, -2), "in")).scale("egg", (.33, 1), (.36, (1.4, .1, 1.4)), (.38, 0)).rot("egg", (0, (0, 0, 300)), (.34, (0, 0, 420)))
    l.scale("crack", (0, 0), (.36, 0), (.42, 1.25, "out"), (.55, 1), (1.6, 1))
    l.pos("ladle", (0, (-6, 2, 0)), (.3, (-10, 2, 0)), (.4, (-10, 2, 0)), (.9, (-4, -12, 0), "in")).rot("ladle", (.4, 0), (.9, (0, 0, 50), "in"), (1.1, (0, 0, 42)), (1.6, (0, 0, 46)))
    save_anims("show_ramen", a, w, l)


def noren(w, h, i):
    c = C(w, h)
    for y in range(h):
        for x in range(w):
            c.a[y, x] = mix("#8c2f26", "#1a0a12", .3 * (y / h) + (.18 if x % 5 == 0 else 0))
    c.rect(0, 0, w, 2, WOOD[4])
    k = "#f2e4c0"
    if i in (1, 2):
        c.disc(w / 2 - .5, h / 2 + 1, 5, k).disc(w / 2 - .5, h / 2 + 1, 3.2, "#8c2f26")
    else:
        for y in (6, 9, 12):
            c.rect(6, y, 10, 2, k)
    return c


def bowl_side(f, w, h):
    c = surface(w, h, VERMIL, "north" if f in ("up", "down") else f, 3, ("bowl", f), grain=0)
    if f not in ("up", "down"):
        c.rect(0, 1, w, 1, CREAM[5])
        for x in range(1, w - 3, 6):  # a key pattern around the rim
            c.rect(x, 3, 4, 1, CREAM[5]).rect(x, 3, 1, 3, CREAM[5]).rect(x + 3, 4, 1, 2, CREAM[5])
    return c


def soup(f, w, h):
    c, r = C(w, h, "#b56a2c"), rng("soup")
    for y in range(h):
        for x in range(w):
            c.a[y, x] = mix("#c87c34", "#8a4a1c", ((x - w / 2) ** 2 + (y - h / 2) ** 2) / (w * h / 2.2))
    for i in range(9):  # noodles
        y = 3 + i * 3
        for x in range(1, w - 1):
            c.px(x, y + round(1.4 * math.sin(x / 3 + i)), "#f5dc98" if i % 2 else "#e6c478")
    for _ in range(14):
        x, y = r.integers(1, w - 2, 2)
        c.px(x, y, "#7fb04c").px(x + 1, y, "#a8d06a")
    return c


def pork(f, w, h):
    c = C(w, h, "#e0a684").frame(0, 0, w, h, "#9a5a3c")
    return c.line(1, h // 2, w - 2, 2, "#f6d8be").line(2, h - 3, w - 3, h // 2, "#f6d8be")


def yolk(f, w, h):
    return C(w, h, "#fdf6e4").disc(w / 2 - .5, h / 2 - .5, 2.6, "#f6a52a").px(w // 2 - 1, h // 2 - 2, "#ffd98a")


def egg(f, w, h):
    return surface(w, h, PAPER, f, 5, "egg", top=.8, bottom=-1.2, grain=0, edge=False)


def splat(f, w, h):
    c = C(w, h)
    c.disc(w / 2, h / 2, 8, "#fbf4e2", .8).disc(4, 5, 2, "#fbf4e2").disc(w - 4, h - 5, 2.4, "#fbf4e2").disc(w / 2 - 1, h / 2, 3.6, "#f6a52a", .9)
    return c.rect(3, h - 5, 3, 2, PAPER[4]).rect(w - 6, 3, 3, 2, PAPER[4])


def steam(f, w, h):
    c = C(w, h)
    for y in range(h):
        x = w / 2 - .5 + 1.9 * math.sin(y / 3.4)
        if y > 3 and (y > 9 or y % 3):
            c.px(round(x), y, "#fff0d470")
            if y > h * .6:
                c.px(round(x) + 1, y, "#e8c8a070")
    return c


# ------------------------------------------------------------------ 4 stars: the last match
def lamp():
    m = Model("show_lamp", 256, bounds=(8, 8), bounds_offset=(0, 2.4, 0))
    m.bone("root")

    def night(d, w, h):
        for y in range(h):
            d.rect(0, y, w, 1, mix("#0c1226", "#2c3c66", y / h))
        r = rng("stars")
        for _ in range(26):
            x, y = r.integers(0, w - 1), r.integers(0, 40)
            d.px(x, y, "#fff4cc40")
        for x, n in ((4, 20), (18, 28), (70, 24), (84, 32)):
            d.rect(x, h - 10 - n, 13, n, "#0a0e1c").rect(x + 3, h - 6 - n, 3, 3, "#e0923c60")
    room(m, "#1c2440", STEEL, night)
    m.bone("post", (16, 0, 26), "root")
    iron = paint(INK, 3, "iron", grain=.1)
    m.cube("post", (11, 0, 21), (10, 4, 10), iron)
    m.cube("post", (14.5, 4, 24.5), (3, 42, 3), iron)
    m.cube("post", (10, 40, 25), (12, 2, 2), iron)
    m.cube("post", (11, 46, 21), (10, 1.5, 10), iron)
    m.cube("post", (10.5, 60, 20.5), (11, 2, 11), iron)
    m.cube("post", (13, 62, 23), (6, 3, 6), iron)
    for x, z in ((11, 21), (20, 21), (11, 30), (20, 30)):
        m.cube("post", (x, 47.5, z), (1, 12.5, 1), iron)
    m.cube("post", (11.5, 47.5, 21.5), (9, 12.5, 9), lambda f, w, h: C(w, h).line(1, h - 2, 4, 1, "#bcd8e8").line(5, h - 3, 7, 4, "#bcd8e8"), only=("north", "east", "west"))
    m.bone("flame", (16, 49, 26), "root")
    m.cube("flame", (13.5, 48.5, 23.5), (5, 9, 5), lambda f, w, h: flame(w, h))
    m.bone("halo", (16, 54, 26), "root")
    m.cube("halo", (-10, 28, 32), (52, 52, 0), lambda f, w, h: halo(w, h), only=("north",))
    # an old man in a long coat, bent, one long match on a pole
    m.bone("man", (-16, 0, 26), "root")
    coat = paint(NIGHT, 3, "coat", scale=4)
    m.cube("man", (-22, 0, 22), (4, 8, 7), paint(INK, 2, "boot"))
    m.cube("man", (-15, 0, 22), (4, 8, 7), paint(INK, 2, "boot"))
    m.bone("torso", (-16, 8, 26), "man")
    m.cube("torso", (-24, 6, 20), (15, 22, 11), faces(coat, north=coatf))
    m.bone("mhead", (-16, 28, 24), "torso")
    m.cube("mhead", (-21, 27, 17), (10, 10, 10), faces(paint(FLESH, 4, "mh"), north=old_face, west=lambda f, w, h: old_side(w, h)))
    m.cube("mhead", (-22.5, 36, 15.5), (13, 2, 13), paint(INK, 3, "brim"))
    m.cube("mhead", (-20.5, 38, 17.5), (9, 6, 9), paint(INK, 2, "crown"))
    m.cube("mhead", (-20, 24, 15.5), (8, 6, 2), paint(PAPER, 5, "beard"))
    m.bone("marm", (-10, 25, 24), "torso")
    m.cube("marm", (-12, 23, 22), (14, 4.5, 4.5), coat)
    m.cube("marm", (2, 23.2, 22.2), (4, 4, 4), paint(FLESH, 4, "hand"))
    m.bone("rod", (4, 25, 24), "marm")
    m.cube("rod", (3.3, 20, 23.3), (1.4, 30, 1.4), paint(WOOD, 4, "rodw", grain=0))
    m.bone("match", (4, 50, 24), "rod")
    m.cube("match", (2.6, 49, 22.6), (3, 5, 3), lambda f, w, h: flame(w, h))
    m.save(folder="entity/street")
    p = "animation.gs.show_lamp"

    def flick(a, L, base=1.0):
        a.scale("match", *[(round(i * .1, 2), base * (1 + .18 * math.sin(i * 2.3))) for i in range(int(L * 10) + 1)])
    a = Anim(f"{p}.play", 3.0, hold=True)  # shuffles over, the wind takes the flame down to a spark, and back
    a.pos("man", (0, (-16, 0, 0)), (.8, (0, 0, 0), "sine")).rot("man", (0, 0), (.2, (0, 0, 2)), (.4, (0, 0, -2)), (.6, (0, 0, 2)), (.8, 0))
    a.rot("torso", (0, (0, 0, -6)), (.8, (0, 0, -6)), (1.4, (0, 0, -2), "sine"), (1.6, (0, 0, -9)), (2.2, (0, 0, -4), "sine"), (3, (0, 0, -3)))
    a.rot("marm", (0, (0, 0, 10)), (.8, (0, 0, 10)), (1.5, (0, 0, -8), "sine"), (1.7, (0, 0, 2)), (2.3, (0, 0, -10), "sine"), (3, (0, 0, -18), "sine"))
    a.rot("rod", (0, 0), (1.5, (0, 0, 8), "sine"), (1.7, (0, 0, -4)), (2.3, (0, 0, 12), "sine"), (3, (0, 0, 20), "sine"))
    a.scale("match", *[(round(i * .1, 2), 1 + .18 * math.sin(i * 2.3)) for i in range(15)], (1.6, .3, "out"), (1.75, .18), (1.9, .3), (2.05, .16), (2.3, .5), (2.6, 1.1, "out"), (2.8, .9), (3, 1.1))
    a.rot("match", (1.4, 0), (1.6, (0, 0, 70)), (2.0, (0, 0, 60)), (2.4, 0, "sine"))
    a.scale("flame", 0).scale("halo", 0)
    w = Anim(f"{p}.win", 1.6, hold=True)
    flick(w, 1.6)
    w.scale("flame", (0, 0), (.08, .4), (.16, .1), (.3, 1.7, "out"), (.45, 1), (.9, 1.15, "sine"), (1.6, 1, "sine"))
    w.scale("halo", (0, 0), (.16, 0), (.34, 1.5, "out"), (.6, 1.1), (1.6, 1.25, "sine")).rot("halo", (0, 0), (1.6, (0, 0, 40)))
    w.rot("torso", (0, (0, 0, -3)), (.3, (0, 0, 6), "out"), (1.6, (0, 0, 4))).rot("marm", (0, (0, 0, -18)), (.3, (0, 0, -30), "out"), (.9, (0, 0, -70), "sine"), (1.6, (0, 0, -66)))
    w.rot("mhead", (0, 0), (.4, (-16, -20, 0), "out"), (1.6, (-16, -20, 0))).rot("rod", (0, (0, 0, 20)), (.9, (0, 0, 60), "sine"))
    l = Anim(f"{p}.lose", 1.6, hold=True)
    l.scale("match", (0, 1.1), (.15, .4), (.3, .5), (.42, 0)).scale("flame", 0).scale("halo", 0)
    l.rot("torso", (0, (0, 0, -3)), (.5, (0, 0, -3)), (1.1, (14, 0, -8), "sine")).rot("marm", (0, (0, 0, -18)), (.5, (0, 0, -18)), (1.1, (0, 0, 26), "in")).rot("rod", (0, (0, 0, 20)), (1.1, (0, 0, -10)))
    l.rot("mhead", (.5, 0), (1.1, (26, 0, 0), "sine"))
    save_anims("show_lamp", a, w, l)


def flame(w, h):
    c = C(w, h)
    for y in range(h):
        half = (w / 2) * (1 if y > h * .55 else .35 + .65 * (y / (h * .55)))
        for x in range(w):
            if abs(x - w / 2 + .5) <= half:
                c.a[y, x] = col(mix("#fff8d8", "#ff9a2e", abs(x - w / 2 + .5) / max(1, w / 2) * (1 - y / h * .5)), 14)
    return c


def halo(w, h):
    d = D(w, h)
    c = w / 2 - .5
    for i in range(16):
        a, r = math.radians(i * 22.5), (w / 2 - 1) * (1 if i % 2 == 0 else .66)
        n = .16 if i % 2 == 0 else .1
        d.poly([(c + math.cos(a - n) * w * .2, c + math.sin(a - n) * w * .2), (c + math.cos(a) * r, c + math.sin(a) * r), (c + math.cos(a + n) * w * .2, c + math.sin(a + n) * w * .2)], "#ffb84a24")
    return d.ell(c - w * .2, c - w * .2, c + w * .2, c + w * .2, "#ffcf6a20").ell(c - w * .15, c - w * .15, c + w * .15, c + w * .15, "#fff2c014")


def coatf(f, w, h):
    c = surface(w, h, NIGHT, f, 3, "coatf", grain=.2, scale=4)
    c.rect(w // 2, 0, 1, h, NIGHT[1])
    for y in range(3, h - 2, 5):
        c.rect(w // 2 + 2, y, 2, 2, BRASS[4])
    return c.rect(2, 0, 11, 3, VERMIL[3]).rect(3, 3, 3, 7, VERMIL[2])


def old_face(f, w, h):
    c = surface(w, h, FLESH, f, 4, "old", grain=.1)
    c.rect(2, 4, 2, 1, INK[1]).rect(6, 4, 2, 1, INK[1]).rect(1, 2, 3, 1, PAPER[5]).rect(6, 2, 3, 1, PAPER[5]).rect(4, 5, 2, 2, FLESH[5]).rect(2, 7, 6, 2, PAPER[5])
    return c


def old_side(w, h):
    c = surface(w, h, FLESH, "north", 4, "olds", grain=.1)
    return c.rect(w - 4, 4, 2, 1, INK[1]).rect(3, 4, 2, 3, FLESH[3]).rect(0, 6, w, 3, PAPER[4])


def main():
    umbrella(), fish(), ramen(), lamp()


if __name__ == "__main__":
    main()

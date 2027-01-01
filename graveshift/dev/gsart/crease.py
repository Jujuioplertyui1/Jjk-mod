"""Crease: a flyer that peeled off a wall. Its head is a paper fortune teller. Moves like stop motion: pose, hold, pose."""
import math

from .core import C, Anim, Model, col, faces, flat, mix, rng, save_anims
from .draw import D
from .palette import INK, NEWS, PAPER, VERMIL, VIOLET, G

PINK, BLUE, YEL, GRN = "#d8556a", "#4a86b8", "#e0b03a", "#6a9a58"


def news(w, h, key, lv=4, folds=(), dark=0.0):
    """Newsprint: pale paper first, print second. A headline, short grey columns, yellowed edges."""
    c, r = C(w, h), rng("news", key)
    for y in range(h):
        for x in range(w):
            e = min(x, y, w - 1 - x, h - 1 - y)
            c.a[y, x] = NEWS[lv + (1 if (x * 3 + y * 5) % 13 < 3 else 0) - (1 if e == 0 and w > 3 else 0)]
    y = int(r.integers(1, 3))
    while y < h - 1:
        if r.random() < .3 and w > 5:
            c.rect(1, y, w - 2 - int(r.integers(0, w // 3)), 1, NEWS[0])
            y += 3
        elif r.random() < .62:
            x, n = 1, w - 2 - int(r.integers(0, max(1, w // 2)))
            c.rect(x, y, max(1, n), 1, NEWS[max(0, lv - 2)])
            y += 2
        else:
            y += 2
    for f in folds:
        c.rect(0, f, w, 1, NEWS[lv - 2]).rect(0, f + 1, w, 1, NEWS[6])
    if dark:
        c.a[..., :3] = (c.a[..., :3] * (1 - dark)).astype("uint8")
    return c


def tear(c, key, bottom=True, sides=False):
    """Ragged edge."""
    r, a = rng("tear", key), c.a
    h, w = a.shape[:2]
    n = 1
    for x in range(w):
        n = max(0, min(3, n + int(r.integers(-1, 2))))
        if bottom and n:
            a[h - n:, x] = 0
            a[h - n - 1, x] = NEWS[6]
    return c


def sheet(key, lv=4, **kw):
    return lambda f, w, h: news(w, h, (key, f), lv if f == "north" else lv - 1, **kw)


def poster(f, w, h):
    """The front of the chest: somebody is missing, and the photo has no face."""
    c = C(w, h)
    for y in range(h):
        for x in range(w):
            c.a[y, x] = NEWS[5 if (x + y * 2) % 9 else 4]
    c.rect(0, 0, w, 5, VERMIL[3]).text(0, 0, "LOST", CREAMY, 1, 0)
    c.rect(3, 6, w - 6, h - 9, INK[4]).disc(w / 2 - .5, h / 2 + 1, 2.4, NEWS[5]).rect(w // 2 - 3, h - 5, 6, 2, INK[2])
    return c.rect(1, h - 2, w - 2, 1, INK[3])


CREAMY = "#fbf3dc"


def petal(i):
    k = (PINK, BLUE, YEL, GRN)[i]

    def f(face, w, h):
        """A folded square. The cube is turned by 45 degrees, so a corner is the hinge and the opposite one the tip."""
        inner = face == "north"
        c = C(w, h)
        for y in range(h):
            for x in range(w):
                u = x if inner else w - 1 - x
                up, right = h - 1 - y, u  # both grow towards the tip
                lit = up > right
                t = PAPER[6 if lit else 4] if inner else NEWS[5 if lit else 3]
                if inner and (up == h - 1 or right == w - 1):  # the two outer edges carry paper teeth
                    t = PAPER[6] if (up + right) % 2 else mix(k, "#200818", .3)
                elif min(up, right) >= w * .42 and max(up, right) <= w * .86:
                    t = mix(k, "#200818", .0 if lit else .22)
                elif up == right:
                    t = PAPER[2] if inner else NEWS[1]
                c.a[y, x] = t
        return c
    return f


NUM = {1: ["..#..", ".##..", "..#..", "..#..", ".###."], 2: [".###.", "....#", "..##.", ".#...", ".####"],
       3: [".###.", "....#", "..##.", "....#", ".###."], 4: [".#.#.", ".#.#.", ".####", "...#.", "...#."]}


def number(n):
    def f(face, w, h):
        c = C(w, h, PAPER[6]).frame(0, 0, w, h, PAPER[3])
        k = (w - 2) // 5
        for y, row in enumerate(NUM[n]):
            for x, ch in enumerate(row):
                if ch == "#":
                    c.rect(1 + x * k, 1 + y * k, k, k, "#d02a3a30")
        return c
    return f


def blade(f, w, h):
    """A hand folded to a point; the edge is the thing that cuts."""
    c = C(w, h)
    for y in range(h):
        half = (w / 2) * (1 - (y / h) ** 1.6)
        for x in range(w):
            if abs(x - w / 2 + .5) <= max(.5, half):
                c.a[y, x] = PAPER[6] if x < w / 2 - half + 1.1 else NEWS[5 if x < w / 2 else 4]
    return c.rect(0, 0, w, 1, INK[4])


def wing(f, w, h):
    """Paper plane wing: nose at the top of the picture."""
    c = C(w, h)
    n = news(w, h, ("wing", f), 5 if f == "up" else 3)
    for y in range(h):
        for x in range(w):
            if x <= w * (y + 1) / h:
                c.a[y, x] = n.a[y, x] if x < w * (y + 1) / h - 1 else NEWS[6]
    return c


def build():
    m = Model("crease", 128, bounds=(5, 4), bounds_offset=(0, 1.2, 0))
    m.bone("root")
    m.bone("man", (0, 0, 0), "root")
    # two legs: strips folded at the knee, standing on their corners
    for s, n in ((-1, "r"), (1, "l")):
        m.bone(f"leg_{n}", (s * 2.4, 13, 0), "man")
        m.cube(f"leg_{n}", (s * 2.4 - 1.5, 6, 0), (3, 7, 0), sheet(("leg", n)), density=1)
        m.bone(f"shin_{n}", (s * 2.4, 6, 0), f"leg_{n}")
        m.cube(f"shin_{n}", (s * 2.4 - 1.5, 0, 0), (3, 6, 0), lambda f, w, h: blade(f, w, h))
    # the body is one sheet, folded like an accordion
    prev = "man"
    for i in range(3):
        b = m.bone(f"fold{i}", (0, 12 + i * 5, 0), prev)
        w = (9, 10, 12)[i]
        m.cube(b, (-w / 2, 12 + i * 5, 0), (w, 5, 0), (lambda f, a, b_, i=i: C.of(poster("north", 12, 15).a[(2 - i) * 5:(2 - i) * 5 + 5, (12 - a) // 2:(12 - a) // 2 + a]) if f == "north" else news(a, b_, ("fold", i, f), 3)))
        prev = b
    for i, x in enumerate((-4.5, -1.5, 1.5)):  # torn strips at the hem
        m.bone(f"strip{i}", (x + 1.5, 12, 0), "man")
        m.cube(f"strip{i}", (x, 6 - i % 2, .2 + i * .1), (3, 6 + i % 2, 0), lambda f, w, h, i=i: tear(news(w, h, ("strip", i), 3), i))
    for s, n in ((-1, "r"), (1, "l")):
        m.bone(f"arm_{n}", (s * 6, 26, 0), "fold2")
        m.cube(f"arm_{n}", (s * 6 - 1.5, 17, .1), (3, 9, 0), sheet(("arm", n)))
        m.bone(f"fore_{n}", (s * 6, 17, 0), f"arm_{n}")
        m.cube(f"fore_{n}", (s * 6 - 1.5, 9, .1), (3, 8, 0), sheet(("fore", n)))
        m.bone(f"hand_{n}", (s * 6, 9, 0), f"fore_{n}")
        m.cube(f"hand_{n}", (s * 6 - 2, 0, .1), (4, 9, 0), blade)
    # neck: a twisted strip. head: four petals round a card with a number
    m.bone("neck", (0, 27, 0), "fold2")
    m.cube("neck", (-1, 26, 0), (2, 5, 0), sheet("neck"), rot=(0, 30, 0))
    m.cube("neck", (-1, 26, 0), (2, 5, 0), sheet("neck2"), rot=(0, 120, 0))
    m.bone("head", (0, 31, 0), "neck")
    for i in range(4):
        m.bone(f"pet{i}", (0, 35, -1), "head", rot=(0, 0, 45 + 90 * i))
        m.bone(f"flap{i}", (0, 35.6, -1), f"pet{i}")
        m.cube(f"flap{i}", (0, 35.6, -1), (7, 7, 0), petal(i), rot=(0, 0, -45), pivot=(0, 35.6, -1))
    for n in range(1, 5):
        m.bone(f"n{n}", (0, 35, -1.4), "head")
        m.cube(f"n{n}", (-3.5, 31.5, -1.3), (7, 7, 0), number(n), density=1.72, only=("north",))
    m.cube("head", (-2.6, 32.4, -.9), (5.2, 5.2, 0), lambda f, w, h: news(w, h, "headback", 2), only=("south",))
    m.bone("eye", (0, 35, -1.5), "head")  # between attacks: one eye, drawn in biro, moves
    m.cube("eye", (-3.5, 31.5, -1.35), (7, 7, 0), lambda f, w, h: C(w, h, PAPER[6]).frame(0, 0, w, h, PAPER[3]).ring(w / 2 - .5, h / 2 - .5, w * .3, w * .4, INK[3], .7), density=1.72, only=("north",))
    m.bone("pupil", (0, 35, -1.5), "eye")
    m.cube("pupil", (-1, 34, -1.5), (2, 2, 0), lambda f, w, h: C(w, h, G["violet"]).rect(w // 2 - 1, h // 2 - 1, 2, 2, INK[0]), density=2, only=("north",))
    # the plane it folds into
    m.bone("plane", (0, 12, 0), "root")
    m.cube("plane", (.4, 12, -14), (11, 0, 24), wing)
    m.cube("plane", (-11.4, 12, -14), (11, 0, 24), lambda f, w, h: wing(f, w, h).flipx())
    m.cube("plane", (-.3, 7, -14), (.6, 5, 24), lambda f, w, h: keel(w, h, f == "east"), only=("east", "west"))
    m.save()


def keel(w, h, flip):
    c, n = C(w, h), news(w, h, "keel", 4)
    for y in range(h):
        for x in range(w):
            if y <= h * (x + 1) / w:
                c.a[y, x] = n.a[y, x]
    return c if not flip else c.flipx() if False else c


def anims():
    p = "animation.gs.crease"
    A = []
    closed, half, wide = 78, 52, -6

    def head(a, *keys):
        for i in range(4):
            a.rot(f"flap{i}", *[(t, (v, 0, 0), *e) for t, v, *e in keys])
    S = "step"
    nop = lambda a: a.scale("plane", 0)
    accordion = lambda a, *keys: [a.rot(f"fold{i}", *[(t, ((1 if i % 2 == 0 else -1) * v, 0, 0), *e) for t, v, *e in keys]) for i in range(3)]
    a = Anim(f"{p}.idle", 2.0, loop=True)
    nop(a)
    accordion(a, (0, 14), (.5, 17, S), (1, 12, S), (1.5, 15, S), (2, 14, S))
    head(a, (0, half), (.5, 46, S), (1, half, S), (1.25, 60, S), (1.5, half, S), (2, half, S))
    a.rot("head", (0, (0, 0, 8)), (.5, (0, 0, -6), S), (1, (6, 14, 4), S), (1.5, (0, -12, 10), S), (2, (0, 0, 8), S))
    a.pos("pupil", (0, 0), (.5, (1, .5, 0), S), (1, (-1.2, 0, 0), S), (1.5, (0, -.8, 0), S), (2, 0, S))
    a.rot("arm_r", (0, (4, 0, 12)), (.75, (-6, 0, 18), S), (1.5, (4, 0, 9), S), (2, (4, 0, 12), S)).rot("arm_l", (0, (-4, 0, -12)), (.75, (6, 0, -9), S), (1.5, (-4, 0, -18), S), (2, (-4, 0, -12), S))
    a.rot("fore_r", (0, (-22, 0, 0))).rot("fore_l", (0, (-30, 0, 0)))
    for i in range(3):
        a.rot(f"strip{i}", (0, (6, 0, 0)), (1, (-8 + i * 5, 0, 0), "sine"), (2, (6, 0, 0), "sine"))
    A.append(a)
    # walks: eight poses a second, no in-between, hands drag like oars
    a = Anim(f"{p}.walk", 1.0, loop=True)
    nop(a)
    n = 8
    seq = lambda fn: [(i / n, fn(i / n * 2 * math.pi)) + ((S,) if i else ()) for i in range(n + 1)]
    a.rot("leg_r", *seq(lambda t: (34 * math.sin(t), 0, 0))).rot("leg_l", *seq(lambda t: (-34 * math.sin(t), 0, 0)))
    a.rot("shin_r", *seq(lambda t: (26 + 24 * math.cos(t), 0, 0))).rot("shin_l", *seq(lambda t: (26 - 24 * math.cos(t), 0, 0)))
    a.pos("man", *seq(lambda t: (0, -1.6 + 1.2 * abs(math.sin(t)), 0))).rot("man", *seq(lambda t: (9, 5 * math.sin(t), 7 * math.cos(t))))
    a.rot("arm_r", *seq(lambda t: (-30 * math.sin(t) - 8, 0, 14))).rot("arm_l", *seq(lambda t: (30 * math.sin(t) - 8, 0, -14)))
    a.rot("fore_r", *seq(lambda t: (-30 - 20 * math.cos(t), 0, 0))).rot("fore_l", *seq(lambda t: (-30 + 20 * math.cos(t), 0, 0)))
    accordion(a, *seq(lambda t: 13 + 7 * math.cos(2 * t)))
    head(a, *seq(lambda t: 54 + 10 * math.sin(2 * t)))
    a.rot("head", *seq(lambda t: (4, -6 * math.sin(t), -9 * math.cos(t))))
    A.append(a)
    # comes off the wall: flat sheet, corner lifts, folds itself into somebody
    a = Anim(f"{p}.peel", 1.3, hold=True)
    nop(a)
    a.scale("man", (0, (1.3, 1.1, .05)), (.4, (1.3, 1.1, .05)), (.5, (1.1, 1.15, 1), S), (.65, (.9, 1.08, 1), S), (.8, 1, S))
    a.rot("man", (0, (-6, 0, 0)), (.15, (8, 0, 4), S), (.3, (-4, 0, -3), S), (.5, (20, 0, 0), S), (.65, (-8, 0, 0), S), (.8, 0, S))
    accordion(a, (0, 0), (.5, 50, S), (.65, 34, S), (.8, 20, S), (.95, 14, S))
    head(a, (0, -2), (.65, 30, S), (.8, closed, S), (1.05, 10, S), (1.2, half, S))
    a.scale("head", (0, .1), (.5, .1), (.65, .8, S), (.8, 1.15, S), (.95, 1, S))
    a.rot("arm_r", (0, (0, 0, 0)), (.65, (0, 0, 88), S), (.8, (0, 0, 50), S), (.95, (4, 0, 12), S)).rot("arm_l", (0, (0, 0, 0)), (.8, (0, 0, -88), S), (.95, (0, 0, -50), S), (1.1, (-4, 0, -12), S))
    A.append(a)
    # the fortune: snaps twice, then opens and shows the number
    a = Anim(f"{p}.count", .9, hold=True)
    nop(a)
    head(a, (0, half), (.1, closed, S), (.2, 20, S), (.3, closed, S), (.4, 20, S), (.5, closed, S), (.56, wide, S))
    a.scale("head", (0, 1), (.5, .9, S), (.56, 1.45, S), (.66, 1.25, S), (.9, 1.25)).rot("head", (0, 0), (.1, (0, 0, 20), S), (.2, (0, 0, -20), S), (.3, (0, 0, 20), S), (.4, (0, 0, -20), S), (.5, 0, S), (.56, (-6, 0, 0), S))
    a.scale("eye", (0, 1), (.56, 0, S))
    a.rot("arm_r", (0, (4, 0, 12)), (.3, (-120, 0, -40), S), (.56, (-146, 0, -46), S)).rot("arm_l", (0, (-4, 0, -12)), (.3, (-120, 0, 40), S), (.56, (-146, 0, 46), S))
    a.rot("fore_r", (0, (-22, 0, 0)), (.3, (-40, 0, 0), S)).rot("fore_l", (0, (-30, 0, 0)), (.3, (-40, 0, 0), S))
    accordion(a, (0, 14), (.3, 30, S), (.56, 4, S))
    A.append(a)
    for k, side in (("cut_r", 1), ("cut_l", -1)):  # one slash, full extension on the second pose
        a = Anim(f"{p}.{k}", .34, hold=True)
        nop(a)
        r, l = ("arm_r", "arm_l") if side > 0 else ("arm_l", "arm_r")
        fr = "fore_r" if side > 0 else "fore_l"
        a.rot(r, (0, (-160, 0, 44 * side)), (.06, (-172, 0, 60 * side), S), (.12, (-70, -60 * side, 0), S), (.2, (-20, -84 * side, 0), S), (.3, (4, 0, 12 * side), S))
        a.rot(fr, (0, (-50, 0, 0)), (.12, 0, S), (.3, (-22, 0, 0), S)).rot(l, (0, (10, 0, -40 * side)), (.12, (40, 0, -50 * side), S), (.3, (-20, 0, -16 * side), S))
        a.rot("man", (0, (-6, 24 * side, 0)), (.12, (22, -34 * side, 0), S), (.2, (16, -46 * side, 0), S), (.3, 0, S)).pos("man", (0, 0), (.12, (0, -2, -7), S), (.3, 0, S))
        a.scale("hand_r" if side > 0 else "hand_l", (0, 1), (.12, (1.2, 1.7, 1), S), (.2, (1.1, 1.35, 1), S), (.3, 1, S))
        head(a, (0, wide), (.12, 12, S), (.2, wide, S))
        a.scale("eye", 0).scale("head", 1.25)
        A.append(a)
    # into a plane: four folds
    a = Anim(f"{p}.fold", .6, hold=True)
    a.scale("man", (0, 1), (.1, (1, 1.1, .4), S), (.2, (1.3, .5, .3), S), (.3, (.8, .3, 1), S), (.36, 0, S))
    a.rot("man", (0, 0), (.1, (30, 0, 0), S), (.2, (60, 0, 0), S), (.3, (88, 0, 0), S))
    a.scale("plane", (0, 0), (.3, (1.6, 1, .5), S), (.4, (.6, 1, 1.2), S), (.48, 1, S)).pos("plane", (0, 0), (.3, (0, 8, 0), S), (.6, (0, 12, 0)))
    a.rot("plane", (.3, 0), (.48, (-14, 0, 0), S), (.6, (-20, 0, 0)))
    A.append(a)
    a = Anim(f"{p}.dive", .5, loop=True)
    a.scale("man", 0).pos("plane", (0, (0, 8, 0))).rot("plane", (0, (0, 0, 0)), (.12, (2, 0, 14), S), (.25, (0, 0, 0), S), (.37, (-2, 0, -14), S), (.5, 0, S))
    A.append(a)
    a = Anim(f"{p}.unfold", .45, hold=True)
    a.scale("plane", (0, 1), (.1, (1.3, 1, .6), S), (.16, 0, S)).scale("man", (0, 0), (.16, (1.3, .5, .6), S), (.26, (.85, 1.2, 1), S), (.36, 1, S)).rot("man", (.16, (70, 0, 0)), (.26, (-14, 0, 0), S), (.36, 0, S))
    accordion(a, (0, 50), (.26, 26, S), (.36, 14, S))
    A.append(a)
    # soaked: everything hangs
    a = Anim(f"{p}.soggy", 2.4, loop=True)
    nop(a)
    accordion(a, (0, 30), (1.2, 34, "sine"), (2.4, 30, "sine"))
    head(a, (0, 96), (1.2, 104, "sine"), (2.4, 96, "sine"))
    a.rot("head", (0, (34, 0, 10)), (1.2, (40, 0, -6), "sine"), (2.4, (34, 0, 10), "sine")).rot("man", (0, (12, 0, 0)))
    a.rot("arm_r", (0, (-18, 0, 4))).rot("arm_l", (0, (-10, 0, -4))).rot("fore_r", (0, (-4, 0, 0))).rot("fore_l", (0, (-4, 0, 0)))
    a.rot("leg_r", (0, (16, 0, 0)), (1.2, (-10, 0, 0), "sine"), (2.4, (16, 0, 0), "sine")).rot("leg_l", (0, (-10, 0, 0)), (1.2, (16, 0, 0), "sine"), (2.4, (-10, 0, 0), "sine"))
    A.append(a)
    a = Anim(f"{p}.hurt", .25)
    a.rot("man", (0, (-24, 10, 0)), (.08, (14, -8, 0), S), (.16, (-8, 0, 0), S), (.25, 0, S)).scale("man", (0, (1.1, .8, 1)), (.08, (.9, 1.1, 1), S), (.16, 1, S))
    A.append(a)
    # crumpled by an invisible hand
    a = Anim(f"{p}.death", 1.0, hold=True)
    nop(a)
    accordion(a, (0, 14), (.1, 40, S), (.2, 80, S), (.3, 120, S))
    head(a, (0, wide), (.1, closed, S), (.2, 120, S), (.3, 150, S))
    a.scale("root", (0, 1), (.1, (1.1, .8, 1.1), S), (.2, (.8, .6, .9), S), (.3, (.6, .42, .6), S), (.42, (.5, .34, .5), S), (.54, (.44, .3, .44), S), (.9, (.4, .28, .4)), (1.0, 0))
    a.rot("root", (0, 0), (.2, (0, 40, 10), S), (.3, (20, 90, -14), S), (.42, (0, 150, 20), S), (.54, (0, 200, 0), S))
    for n_, v in (("arm_r", 130), ("arm_l", -130)):
        a.rot(n_, (0, 0), (.1, (-60, 0, v * .5), S), (.2, (-120, 40, v), S), (.3, (-170, 90, v), S))
    for n_ in ("leg_r", "leg_l"):
        a.rot(n_, (0, 0), (.1, (-50, 0, 0), S), (.2, (-100, 0, 0), S), (.3, (-140, 0, 0), S))
    A.append(a)
    save_anims("crease", *A)


def main():
    build(), anims()


if __name__ == "__main__":
    main()

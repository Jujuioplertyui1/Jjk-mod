"""Six townspeople, and the one who wears them. Everybody has the same bones and the same kind of head, so looking at the
model never gives him away. Inside every head there is a small room; only his is ever shown."""
import math

import numpy as np

from .core import C, Anim, Model, col, faces, flat, mix, paint, rng, save_anims, surface
from .draw import D
from .palette import BRASS, CREAM, FLESH, GALV, INK, LAMP, PAPER, RUBBER, TEAL, VERMIL, WALLP, WOOD, G


def tone(a, b, c, d):
    """Skin: shade, mid, light, highlight."""
    return dict(zip("sSLl", (a, b, c, d)))


LOOKS = [
    dict(id="clerk", skin=tone("#b98563", "#dca983", "#eabf9a", "#f4d3b2"), H="#2b2526", h="#4a3d3a",
         face=["HHHHHHHH", "HhHHHHHH", "HLhHLLLH", "SBBLLBBS", "SWILLIWS", "SuSNNSuS", "SsSMMSsS", "ssssssss"], leg={"B": "#2b2526", "I": "#4b3a2c", "u": "#a8765f", "N": "#c6906c", "M": "#9a5a4e"}),
    dict(id="student", skin=tone("#c98f74", "#eeb999", "#f8cfb2", "#ffe0c8"), H="#6e3b25", h="#96583a",
         face=["HHhHHHhH", "HHHHHHHH", "HHLHHLHH", "HLLLLLLH", "HWILLIWH", "HcSLLScH", "HSSMMSSH", "HsSSSSsH"], leg={"I": "#2f6f68", "c": "#e79a86", "M": "#b85a56"}),
    dict(id="baker", skin=tone("#c08060", "#e6ab88", "#f2c3a0", "#fbd8ba"), H="#c9a06a", h="#e3c08a",
         face=["SSSSSSSS", "LLLLLLLL", "SLLLLLLS", "ShhLLhhS", "SKKLLKKS", "ccSNNScc", "SHHhhHHS", "SSHMMHSS"], leg={"K": "#3a2a26", "c": "#e2907a", "N": "#d28f72", "M": "#8f4238"}),
    dict(id="courier", skin=tone("#8a5636", "#b57a4e", "#c98f60", "#d8a474"), H="#1c1718", h="#3a2c2a",
         face=["HLLLLLLH", "HLLLLLLH", "hLLLLLLh", "SBBLLBBS", "SWILLIWS", "SfSNNSfS", "SSSSMMSS", "sSSSSSSs"], leg={"B": "#1c1718", "I": "#3b2a1e", "f": "#96603c", "N": "#9c6540", "M": "#6e3428"}),
    dict(id="grandma", skin=tone("#c69a84", "#e6bfa6", "#f1d2bb", "#fbe4d2"), H="#a9a6a4", h="#cfccc6",
         face=["HHhHHhHH", "HLLLLLLH", "hLLLLLLh", "SHHLLHHS", "PWIPPIWP", "SPPNNPPS", "SsSSSSsS", "SSMMMMSS"], leg={"P": "#6a4a8c", "I": "#4a6a8a", "N": "#d4a68e", "M": "#b0625c"}),
    dict(id="nurse", skin=tone("#54331f", "#7c4f32", "#8f6040", "#a37350"), H="#171316", h="#2e2528",
         face=["HHHhhHHH", "HHHHHHHH", "HLLLLLLH", "SBBLLBBS", "SWILLIWS", "SSSNNSSS", "SSSRRSSS", "SSSSSKSS"], leg={"B": "#171316", "I": "#2a1a12", "N": "#66402a", "R": "#a8483f", "K": "#3a2014"}),
]
W = "#f6f2ea"


def legend(L):
    return {**L["skin"], "H": L["H"], "h": L["h"], "W": W, "K": "#241c1c", "B": L["H"], **L["leg"]}


def head_face(L, face):
    """The six sides of the head as one 8x8x8 block would have them."""
    lg, c = legend(L), C(8, 8, L["skin"]["S"])
    H, h, r = L["H"], L["h"], rng("hair", L["id"], face)
    hair = lambda a, b, w_, hh: [c.px(x, y, h if r.random() < .22 else H) for x in range(a, a + w_) for y in range(b, b + hh)]
    i = L["id"]
    if face == "north":
        return c.art(L["face"], lg)
    if face in ("east", "west"):  # picture: front is at the right for east, left for west
        f = face == "west"
        X = lambda x: x if f else 7 - x  # x = 0 is the front
        for y in range(8):
            for x in range(8):
                c.px(X(x), y, lg["L" if y < 5 and x < 5 else "S" if y < 7 else "s"])
        deep = {"clerk": 4, "student": 8, "baker": 2, "courier": 3, "grandma": 5, "nurse": 4}[i]
        for y in range(deep):
            a = 0 if y < 2 or i == "student" else (1 if y < 3 else 3)
            for x in range(a if i != "baker" else 3, 8):
                c.px(X(x), y, h if r.random() < .2 else H)
        if i not in ("student",):  # ear
            c.px(X(3), 4, lg["S"]).px(X(4), 4, lg["s"]).px(X(3), 5, lg["s"]).px(X(4), 5, lg["S"])
        if i == "grandma":
            c.px(X(0), 4, L["leg"]["P"]).px(X(1), 4, L["leg"]["P"]).px(X(2), 4, L["leg"]["P"])
        return c
    if face == "south":
        n = {"clerk": 6, "student": 8, "baker": 5, "courier": 6, "grandma": 7, "nurse": 7}[i]
        for y in range(8):
            for x in range(8):
                c.px(x, y, (h if r.random() < .2 else H) if y < n else lg["s"])
        return c
    if face == "up":
        hair(0, 0, 8, 8)
        if i == "clerk":
            c.rect(2, 1, 1, 7, lg["L"])  # the parting
        return c if i != "baker" else C(8, 8, lg["L"])
    return C(8, 8, lg["s"])


def cloth(c, key, lv=3, **kw):
    """A quick seven-tone cloth from one colour."""
    from .core import Mat
    m = Mat("#000000")
    m.tones = [mix(c, "#140c1c", .72), mix(c, "#1a1024", .5), mix(c, "#1c1228", .26), col(c), mix(c, "#fff2d8", .16), mix(c, "#fff6e4", .34), mix(c, "#ffffff", .55)]
    return m


def dress(L, m):
    """Clothes. Every look gets its own few extra boxes; that is what makes them people and not recolours."""
    i, sk = L["id"], L["skin"]
    hand = lambda c, w, h, n=3: [c.rect(0, h - n, w, n, sk["S"]).rect(0, h - 1, w, 1, sk["s"]).rect(0, h - n, w, 1, mix(sk["s"], "#000000", .1)), c][1]
    body_, arm_, leg_ = {}, {}, {}
    P = lambda mat, key, lv=3, fn=None, **kw: (lambda f, w, h: (fn or (lambda c, f, w, h: c))(surface(w, h, mat, f, lv, (i, key), grain=.16, **kw), f, w, h) or None)

    def body(mat, fn=None):
        m.cube("body", (-4, 12, -2), (8, 12, 4), P(mat, "body", fn=fn))

    def arms(mat, fn=None, bare=3):
        for s, n in ((-1, "rightArm"), (1, "leftArm")):
            def skin(f, w, h):
                c = surface(w, h, mat, f, 3, (i, "arm"), grain=.16)
                if f == "down":
                    return C(w, h, sk["s"])
                if f != "up":
                    if fn:
                        fn(c, f, w, h)
                    hand(c, w, h, bare)
                return c
            m.cube(n, (-8 if s < 0 else 4, 12, -2), (4, 12, 4), skin, mirror=s > 0)

    def legs(mat, shoe="#2a2022", fn=None):
        for s, n in ((-1, "rightLeg"), (1, "leftLeg")):
            def skin(f, w, h):
                c = surface(w, h, mat, f, 3, (i, "leg"), grain=.16)
                if f == "down":
                    return C(w, h, mix(shoe, "#000000", .3))
                if f != "up":
                    if fn:
                        fn(c, f, w, h)
                    c.rect(0, h - 3, w, 3, shoe).rect(0, h - 3, w, 1, mix(shoe, "#ffffff", .2)).rect(0, h - 1, w, 1, mix(shoe, "#000000", .4))
                return c
            m.cube(n, (-3.9 if s < 0 else -.1, 0, -2), (4, 12, 4), skin, mirror=s > 0)

    if i == "clerk":
        shirt, suit, tie = cloth("#dcd8cc", 1), cloth("#3f4657", 2), "#a5352a"

        def f(c, f, w, h):
            if f == "north":
                c.rect(3, 0, 2, 9, shirt[4]).rect(2, 0, 4, 2, shirt[5]).rect(3, 1, 2, 1, tie).rect(3, 2, 1, 7, tie).rect(4, 2, 1, 6, mix(tie, "#000000", .25)).px(2, 3, suit[5]).px(5, 3, suit[5]).px(3, 10, BRASS[4]).px(1, 4, shirt[6])
            return c
        body(suit, f), arms(suit, lambda c, f, w, h: c.rect(0, h - 4, w, 1, shirt[5])), legs(suit, "#33211b")
        m.cube("body", (-4.4, 21, -2.4), (8.8, 3, 4.8), lambda f, w, h: surface(w, h, suit, f, 4, "col", grain=.1) if f != "north" else C(w, h).rect(0, 0, 3, 3, suit[4]).rect(w - 3, 0, 3, 3, suit[4]).px(2, 2, (0, 0, 0, 0)).px(w - 3, 2, (0, 0, 0, 0)))
        m.cube("head", (-4.3, 30, -4.3), (5, 2.5, 3), paint(cloth(L["H"], 9), 4, "quiff", grain=.3))
        m.cube("leftArm", (5, 5, -4), (2, 6, 8), faces(paint(cloth("#6a4226", 1), 3, "case", scale=4), north=flat("#4a2c18")))
        m.cube("leftArm", (5.5, 11, -1.5), (1, 1, 3), flat(BRASS[3]))
    elif i == "student":
        blaz, skirt, sock = cloth("#2f4a6a", 1), cloth("#8c3a3a", 2), "#f2ede0"

        def f(c, f, w, h):
            if f == "north":
                c.rect(3, 0, 2, 5, W).rect(2, 0, 4, 1, W).rect(3, 1, 2, 2, "#c8432f").px(2, 2, "#c8432f").px(5, 2, "#c8432f").px(3, 7, BRASS[5]).px(3, 9, BRASS[5]).px(1, 4, BRASS[5])
            c.rect(0, h - 2, w, 2, skirt[3])
            return c
        body(blaz, f), arms(blaz, lambda c, f, w, h: c.rect(0, h - 4, w, 1, W))
        legs(cloth(sk["S"], 3), "#3a2420", lambda c, f, w, h: c.rect(0, 5, w, 4, sock).rect(0, 5, w, 1, mix(sock, "#2f4a6a", .5)))

        def pleat(f, w, h):
            c = C(w, h)
            for x in range(w):
                c.rect(x, 0, 1, h, skirt[(3, 4, 2)[x % 3]])
            return c.rect(0, h - 2, w, 1, W) if f not in ("up", "down") else C(w, h, skirt[2])
        m.cube("body", (-4.6, 8, -2.6), (9.2, 5, 5.2), pleat)
        m.cube("head", (-4.6, 22.6, -1), (9.2, 9.8, 5.4), faces(paint(cloth(L["H"], 9), 3, "bob", grain=.3, scale=2), north=None, down=None))
        m.cube("head", (-5.4, 26, -1.6), (1.2, 3.6, 3.2), paint(cloth("#e0a63a", 9), 4, "phones", grain=0))
        m.cube("head", (4.2, 26, -1.6), (1.2, 3.6, 3.2), paint(cloth("#e0a63a", 9), 4, "phones", grain=0))
        m.cube("head", (-4.9, 32, -.6), (9.8, 1, 1.4), flat("#e0a63a"))
        m.cube("body", (-3.5, 13, 2), (7, 9, 3.5), faces(paint(cloth("#4da696", 2), 3, "pack", scale=4), south=lambda f, w, h: surface(w, h, cloth("#4da696", 2), f, 3, "packb").rect(1, 5, 5, 3, "#2f7f76").rect(3, 5, 1, 1, BRASS[5])))
    elif i == "baker":
        coat, apron = cloth("#e8e0d0", 1), cloth("#b5493a", 2)

        def f(c, f, w, h):
            if f == "north":
                c.rect(1, 3, 6, 9, apron[3]).rect(1, 3, 6, 1, apron[5]).rect(2, 7, 4, 3, apron[2]).rect(1, 0, 1, 3, apron[3]).rect(6, 0, 1, 3, apron[3]).rect(3, 5, 1, 1, W).px(5, 9, W)
            elif f == "south":
                c.rect(0, 6, 8, 1, apron[3]).rect(3, 6, 2, 3, apron[4])
            return c
        body(coat, f), arms(coat, lambda c, f, w, h: c.rect(0, 5, w, 1, coat[5]).rect(0, 6, w, 6, sk["S"]).rect(0, 7, w, 1, sk["L"])), legs(cloth("#5a6470", 3), "#3a2c24")
        m.cube("body", (-3.5, 12.5, -3.6), (7, 7.5, 2), faces(paint(apron, 3, "belly", scale=4), south=None))
        m.cube("body", (-3.2, 8, -2.5), (6.4, 5, .8), paint(apron, 3, "apr"))
        m.cube("head", (-4.3, 31, -4.3), (8.6, 2, 8.6), paint(coat, 4, "band", grain=.1))
        m.cube("head", (-5, 33, -5), (10, 4, 10), paint(coat, 5, "puff", grain=.3, scale=4))
        m.cube("head", (-4, 37, -4), (8, 1.5, 8), paint(coat, 5, "puff2", grain=.3, scale=4))
        m.cube("head", (-4.2, 24.4, -4.9), (1, 1.5, 1), flat(L["h"]))
        m.cube("head", (3.2, 24.4, -4.9), (1, 1.5, 1), flat(L["h"]))
        m.cube("leftArm", (5, 8, -5), (2, 3, 12), paint(cloth("#c98a44", 4), 4, "loaf", scale=2))
    elif i == "courier":
        vest, shirt = cloth("#d9782c", 1), cloth("#5b6a78", 2)

        def f(c, f, w, h):
            c.rect(0, 5, w, 2, "#f4efd8").rect(0, 6, w, 1, "#c9c4a8")
            if f == "north":
                c.rect(3, 0, 2, 12, shirt[3]).rect(3, 0, 1, 12, shirt[4]).rect(5, 2, 2, 2, "#f4efd8").line(0, 0, 7, 11, "#3a2a22")
            return c
        body(vest, f), arms(shirt, lambda c, f, w, h: c.rect(0, h - 4, w, 4, "#2b2a30")), legs(cloth("#3b4250", 3), "#b5493a")
        for n, x in (("rightArm", -8), ("leftArm", 4)):
            m.cube(n, (x + .3, 11.8, -1.7), (3.4, 3, 3.4), flat("#2b2a30"))
        m.cube("head", (-4.4, 30.6, -4.4), (8.8, 3, 8.8), paint(vest, 3, "cap", grain=.1))
        m.cube("head", (-3.6, 31, -7.6), (7.2, 1, 3.4), paint(vest, 2, "visor", grain=0))
        m.cube("head", (-1.5, 31.6, -4.8), (3, 2, .6), flat("#f4efd8"))
        m.cube("body", (4, 9, -3.5), (3, 7, 7), faces(paint(cloth("#6a4226", 1), 3, "bag", scale=3)))
        m.cube("leftArm", (3.6, 9, -7.5), (7, 6, 6), faces(paint(cloth("#c79a62", 6), 4, "parcel", grain=.2), up=lambda f, w, h: C(w, h, "#d3a870").rect(3, 0, 1, h, "#efe6cf").rect(1, 1, 2, 1, INK[3])))
    elif i == "grandma":
        knit, skirt = cloth("#7a5a9a", 1), cloth("#4a4458", 2)

        def f(c, f, w, h):
            for y in range(1, h, 3):
                for x in range(y % 2, w, 2):
                    c.px(x, y, knit[4])
            if f == "north":
                c.rect(3, 0, 2, 2, W).rect(3, 2, 2, 2, BRASS[4]).px(3, 2, BRASS[6]).px(4, 6, BRASS[4]).px(4, 9, BRASS[4])
            return c
        body(knit, f), arms(knit, lambda c, f, w, h: [c.px(x, y, knit[4]) for y in range(1, h - 3, 3) for x in range(y % 2, w, 2)]), legs(cloth("#8a7a78", 3), "#4a3030")
        m.cube("body", (-4.8, 4, -2.8), (9.6, 9, 5.6), faces(paint(skirt, 3, "skirt", scale=4, bottom=-1.4)))
        m.cube("body", (-5.2, 18.5, -3), (10.4, 5, 6), lambda f, w, h: shawl(w, h, f))
        m.cube("head", (-2.5, 31, 1.5), (5, 4, 5), paint(cloth(L["H"], 9), 4, "bun", grain=.35, scale=2))
        m.cube("head", (-3, 34, 3.4), (6, .8, .8), flat("#a5352a"), rot=(0, 20, 12))
        m.cube("leftArm", (5.4, 0, -2.6), (1.2, 13, 1.2), paint(WOOD, 3, "cane", grain=.1))
        m.cube("leftArm", (5.4, 12, -4.6), (1.2, 1.2, 3), paint(WOOD, 4, "cane2", grain=0))
    else:  # nurse
        dr, card = cloth("#dfe8ec", 1), cloth("#2c5560", 2)

        def f(c, f, w, h):
            if f == "north":
                c.rect(2, 0, 4, 12, dr[4]).rect(3, 0, 2, 2, sk["S"]).rect(3, 3, 1, 9, dr[2]).rect(5, 3, 2, 3, "#f4efd8").rect(5, 4, 2, 1, "#c8432f").px(2, 5, BRASS[5]).rect(2, 6, 1, 2, GALV[5])
            return c
        body(card, f), arms(card, lambda c, f, w, h: c.rect(0, h - 4, w, 1, dr[5])), legs(cloth(mix(sk["S"], "#ffffff", .12)[:3], 3), W)
        m.cube("body", (-4.5, 7, -2.5), (9, 6, 5), faces(paint(dr, 4, "nsk", scale=4)))
        m.cube("head", (-4.2, 30, 0), (8.4, 2.6, 4.5), paint(cloth(L["H"], 9), 3, "nh", grain=.3))
        m.cube("head", (-2, 27, 4), (4, 4, 3), paint(cloth(L["H"], 9), 3, "nb", grain=.35, scale=2))
        m.cube("head", (-3.5, 32, -3.4), (7, 2.4, 3), faces(flat("#f2f5f6"), north=lambda f, w, h: C(w, h, "#ffffff").rect(3, 0, 1, h, "#c8432f").rect(2, h // 2, 3, 1, "#c8432f")))
        m.cube("leftArm", (3.4, 11, -6), (.8, 8, 6), faces(flat("#8a5a34"), east=lambda f, w, h: C(w, h, "#f4f0e2").rect(1, 2, w - 2, 1, INK[4]).rect(1, 4, w - 3, 1, INK[4]).rect(1, 6, w - 2, 1, "#c8432f").rect(1, 0, 3, 1, GALV[3])))


def shawl(w, h, f):
    c = C(w, h)
    for y in range(h):
        for x in range(w):
            c.a[y, x] = col(("#c98f5a", "#a86b42", "#e6c592")[(x + y) % 3 if (x // 3 + y // 2) % 2 else 1])
    if f not in ("up", "down"):
        for x in range(0, w, 2):
            c.px(x, h - 1, (0, 0, 0, 0))
    return c


# ---------------------------------------------------------------- the room in the head
def wallpaper(w, h, key="a"):
    d = D(w, h)
    for y in range(h):
        for x in range(w):
            d.a[y, x] = col(WALLP[3 if (x // 3) % 2 else 2])
    for y in range(3, h - 8, 7):
        for x in range(3 + ((y // 7) % 2) * 4, w - 2, 8):  # small damask lamps
            for dx, dy in ((0, -2), (-1, -1), (0, -1), (1, -1), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (0, 1), (0, 2)):
                d.px(x + dx, y + dy, WALLP[4 if dy < 1 else 5])
    d.rect(0, h - 8, w, 8, WOOD[2]).rect(0, h - 8, w, 1, WOOD[5])
    for x in range(2, w - 4, 7):
        d.frame(x, h - 6, 5, 5, WOOD[1]).rect(x + 1, h - 5, 3, 3, WOOD[3])
    return d


def lamplit(c, cx, cy, r, floor_a=150):
    """Turns a picture into something lit by a lamp at cx, cy: near pixels glow."""
    a = c.a
    for y in range(a.shape[0]):
        for x in range(a.shape[1]):
            if not a[y, x, 3]:
                continue
            k = max(0.0, 1 - math.hypot(x - cx, y - cy) / r)
            a[y, x, :3] = mix(mix(tuple(int(v) for v in a[y, x, :3]), "#12040a", .45 * (1 - k)), "#ffc060", .38 * k * k)[:3]
            a[y, x, 3] = int(200 - 130 * k)
    return c


def room(m, q=4):
    """7.8 x 7.6 x 6.8 units of somebody's home, painted four times finer than the face that hides it."""
    m.bone("inside", (0, 28, 0), "head")
    n = lambda fn: (lambda f, w, h: fn(w, h))

    def backw(w, h):
        c = wallpaper(w, h)
        c.frame(4, 4, 8, 7, BRASS[3]).rect(5, 5, 6, 5, "#3a4a5a").disc(7.5, 7.5, 1.6, FLESH[4])  # a portrait: somebody he was
        c.frame(w - 11, 3, 6, 8, BRASS[3]).rect(w - 10, 4, 4, 6, "#4a3a2a").disc(w - 8.5, 6, 1.2, FLESH[3])
        return lamplit(c, w / 2, 6, 24)

    def sidew(w, h):
        c = wallpaper(w, h)
        c.rect(3, 6, w - 6, 1, WOOD[5])  # a rail with keys, one for each person he has worn
        for x in range(4, w - 4, 4):
            c.rect(x, 7, 1, 4, BRASS[4]).px(x + 1, 10, BRASS[4]).px(x, 7, BRASS[6])
        return lamplit(c, w / 2, 6, 26)
    m.cube("inside", (-3.9, 24.2, 3.9), (7.8, 7.6, 0), n(backw), density=q, only=("north",))
    m.cube("inside", (-3.9, 24.2, -2.9), (0, 7.6, 6.8), n(sidew), density=q, only=("west",))
    m.cube("inside", (3.9, 24.2, -2.9), (0, 7.6, 6.8), n(lambda w, h: sidew(w, h)), density=q, only=("east",))

    def floor_(w, h):
        c = C(w, h)
        for y in range(h):
            for x in range(w):
                c.a[y, x] = col(WOOD[3 if (y // 3 + (x // 9)) % 2 else 2])
        c.rect(5, 4, w - 10, h - 8, WALLP[3]).frame(5, 4, w - 10, h - 8, BRASS[4]).frame(7, 6, w - 14, h - 12, WALLP[5])
        return lamplit(c, w / 2, h / 2, 24)
    m.cube("inside", (-3.9, 24.2, -2.9), (7.8, 0, 6.8), n(floor_), density=q, only=("up",))
    m.cube("inside", (-3.9, 31.8, -2.9), (7.8, 0, 6.8), n(lambda w, h: lamplit(C(w, h, WOOD[1]), w / 2, h / 2, 20)), density=q, only=("down",))
    ch = lambda f, w, h: lamplit(surface(w, h, TEAL, f, 3, "chair", grain=.1), w / 2, -4, 20)
    m.cube("inside", (-1.7, 24.2, .6), (3.4, 1.3, 2.4), ch, density=q)
    m.cube("inside", (-1.7, 25.5, 2.3), (3.4, 2.6, .8), ch, density=q)
    for s in (-1, 1):
        m.cube("inside", (-2.2 if s < 0 else 1.5, 24.2, .5), (.7, 2.2, 2.5), ch, density=q)
    m.cube("inside", (-3.5, 24.2, -.4), (1.2, 1.6, 1.2), lambda f, w, h: lamplit(surface(w, h, WOOD, f, 4, "table", grain=0), 2, 0, 12), density=q)  # side table
    bulb_man(m, "inside", (0, 25.5, 1.6), .32, "li", q)


def skin_c(f, w, h, q=1):
    """Lamp-lit from inside: a pale bulb with warm veins."""
    c = C(w, h)
    for y in range(h):
        for x in range(w):
            e = abs(x / max(1, w - 1) - .5) * 2
            t = mix("#fff0cc", "#e9a878", min(1, .25 + .75 * e ** 2 + .35 * (y / h)))
            c.a[y, x] = t[:3] + (int(70 + 90 * e),)
    if f == "down":
        c.a[..., :3] = (c.a[..., :3] * .7).astype(np.uint8)
    return c


def keyhole(w, h):
    """The one eye: a round hole over a flared slot, a brass plate around it, and somebody looking out."""
    c = C(w, h)
    cx, cy, r = (w - 1) / 2, h * .33, h * .25
    for y in range(h):
        for x in range(w):
            round_ = math.hypot(x - cx, y - cy)
            slot = abs(x - cx) - (h * .09 + max(0, y - cy) * .22) if y > cy else 99
            slot = slot if y < h * .9 else 99
            d = min(round_ - r, slot)
            if d <= 0:
                c.a[y, x] = col("#14040a")
            elif d <= max(1, h * .075):
                c.a[y, x] = col("#9a5a24" if x > cx else "#d9963c", 150)
    k = max(1, round(h * .11))
    c.rect(round(cx) - k // 2, round(cy) - k // 2, k, k, G["amber_hot"])
    if h > 8:
        c.rect(round(cx) - k // 2 - 1, round(cy), 1, max(1, k - 1), G["amber"]).px(round(cx) + k // 2 + 1, round(cy) - k // 2, "#ffffff10")
    return c


def shade_cloth(f, w, h):
    """One side of a tapered lampshade: pleated cloth with the lamp behind it."""
    c = C(w, h)
    for y in range(h):
        k = y / max(1, h - 1)
        half = w / 2 * (.5 + .5 * k) + .01
        for x in range(w):
            d = x - w / 2 + .5
            if abs(d) <= half:
                u = d / half
                t = mix(mix("#a8322a", "#ffb850", .15 + .8 * k * (1 - .5 * u * u)), "#6a1a20", .5 if (int((u + 1) * 5.5) % 2 and w > 12) else .18 if int((u + 1) * 4) % 2 else 0)
                if abs(d) > half - 1:
                    t = mix(t, "#7a4a1c", .5)
                c.a[y, x] = t[:3] + (int(150 - 90 * k),)
    n = max(1, h // 9)
    for y in list(range(n)) + list(range(h - n, h)):
        on = c.a[y, :, 3] > 0
        c.a[y, on] = col("#ffd774", 110)
    return c


def fringe(f, w, h):
    c = C(w, h)
    for x in range(w):
        if x % 2 == 0:
            c.rect(x, 0, 1, h - (x % 4 == 0), col("#ffcf6a", 60)).px(x, h - 1 - (x % 4 == 0), col("#a13238", 90))
    return c


def bulb_man(m, parent, o, k, p, q=1):
    """The Lodger himself: a pale bulb with a keyhole, under his own fringed lampshade, on six long finger-legs."""
    X = lambda x, y, z: (o[0] + x * k, o[1] + y * k, o[2] + z * k)
    S = lambda x, y, z: (x * k, y * k, z * k)
    small = k < 1
    m.bone(f"{p}_root", X(0, 0, 0), parent)
    m.bone(f"{p}_body", X(0, 4, 0), f"{p}_root")
    B = f"{p}_body"
    lift = 0 if small else 5  # the small one sits
    m.cube(B, X(-2.5, lift, -2.5), S(5, 6.5, 5), skin_c, density=q)
    m.cube(B, X(-3, lift + 1, -2), S(6, 4, 4), skin_c, density=q)
    m.cube(B, X(-2, lift + 1, -3), S(4, 4, 6), skin_c, density=q)
    m.bone(f"{p}_eye", X(0, lift + 3.4, -3.1), B)
    m.cube(f"{p}_eye", X(-1.5, lift + 1.4, -3.15), S(3, 4, 0), lambda f, w, h: keyhole(w, h), density=12 if small else 4, only=("north",))
    m.bone(f"{p}_shade", X(0, lift + 6, 0), B)
    dq = q if small else 2
    tilt = 24
    for (x0, z0, sx, sz, rx, rz) in ((-5, -5, 10, 0, -tilt, 0), (-5, 5, 10, 0, tilt, 0), (-5, -5, 0, 10, 0, tilt), (5, -5, 0, 10, 0, -tilt)):
        m.cube(f"{p}_shade", X(x0, lift + 5.2, z0), S(sx, 6, sz), shade_cloth, density=dq, rot=(rx, 0, rz), pivot=X(x0 if sz else 0, lift + 5.2, z0 if sx else 0))
    m.cube(f"{p}_shade", X(-2.6, lift + 10.5, -2.6), S(5.2, .5, 5.2), lambda f, w, h: C(w, h, "#8a2a24").frame(0, 0, w, h, "#ffd774"), density=dq)
    for z in (-5.05, 5.05):
        m.cube(f"{p}_shade", X(-5, lift + 3.6, z), S(10, 1.8, 0), fringe, density=dq, only=("north", "south"))
    for x in (-5.05, 5.05):
        m.cube(f"{p}_shade", X(x, lift + 3.6, -5), S(0, 1.8, 10), fringe, density=dq, only=("east", "west"))
    m.cube(f"{p}_shade", X(-.6, lift + 11, -.6), S(1.2, 1.2, 1.2), flat(BRASS[5]), density=q)
    fin = lambda f, w, h: surface(w, h, FLESH, f, 5, "finger", top=.8, bottom=-1.2, grain=.1)
    if small:  # legs crossed, tea in one hand
        m.cube(B, X(-1.8, -3.4, -3.4), S(1, 4.4, 1), fin, density=q)
        m.cube(B, X(.6, -.4, -5.6), S(1, 1, 5), fin, density=q, rot=(-12, 14, 0))
        m.bone(f"{p}_arm", X(3, 3, -1), B)
        m.cube(f"{p}_arm", X(2.8, 1.4, -5), S(.9, .9, 4.4), fin, density=q)
        m.cube(f"{p}_arm", X(2, 1.6, -7.2), S(2.4, 1.8, 2.4), lambda f, w, h: C(w, h, PAPER[6]).rect(0, h // 2, w, 1, VERMIL[3]) if f != "up" else C(w, h, "#8a4a1c"), density=q)
        return
    warm = lambda f, w, h: glowy(surface(w, h, FLESH, f, 5, "finger", top=.8, bottom=-1.2, grain=.1))
    for i in range(6):  # up and out, then straight down: a spider made of fingers
        a = 30 + 60 * i
        m.bone(f"{p}_turn{i}", X(0, lift + 1, 0), B, rot=(0, a, 0))
        m.bone(f"{p}_leg{i}", X(0, lift + 1, -2), f"{p}_turn{i}", rot=(-34, 0, 0))
        m.cube(f"{p}_leg{i}", X(-.5, lift + .5, -8), S(1, 1, 6.4), warm)
        m.cube(f"{p}_leg{i}", X(-.7, lift + .3, -8.4), S(1.4, 1.4, 1.4), warm)
        m.bone(f"{p}_tip{i}", X(0, lift + 1, -7.7), f"{p}_leg{i}", rot=(34, 0, 0))
        m.cube(f"{p}_tip{i}", X(-.45, lift + 1 - 9.6, -8.2), S(.9, 9.6, .9), warm)
        m.cube(f"{p}_tip{i}", X(-.45, lift + 1 - 9.6, -8.4), S(.9, 1.6, .25), flat("#d98a7a"))


def glowy(c, a=190):
    c.a[..., 3] = np.where(c.a[..., 3] > 0, a, 0)
    return c


def person(L):
    m = Model(f"person_{L['id']}", 128, bounds=(4, 4), bounds_offset=(0, 1.3, 0))
    m.bone("root")
    m.bone("waist", (0, 12, 0), "root")
    m.bone("body", (0, 24, 0), "waist")
    m.bone("head", (0, 24, 0), "body", locators={"face": [0, 28, -5]})
    m.bone("rightArm", (-5, 22, 0), "body", locators={"hand_r": [-6, 12, -1]})
    m.bone("leftArm", (5, 22, 0), "body")
    m.bone("rightLeg", (-1.9, 12, 0), "root")
    m.bone("leftLeg", (1.9, 12, 0), "root")
    front = head_face(L, "north")

    def shell(f, w, h):
        c = head_face(L, f)
        if f == "north":
            return None
        if f == "east":
            return C.of(c.a[:, :7])  # its front column belongs to the doors
        if f == "west":
            return C.of(c.a[:, 1:])
        return C.of(c.a[:7]) if f == "up" else C.of(c.a[1:])
    m.cube("head", (-4, 24, -3), (8, 8, 7), shell)
    for s, n in ((-1, "r"), (1, "l")):  # the face: two doors, hinged at the temples
        b = m.bone(f"door_{n}", (s * 4, 28, -4), "head")
        x0 = -4 if s < 0 else 0
        m.cube(b, (x0, 24, -4), (4, 8, 1), lambda f, w, h, s=s: C.of(front.a[:, :4] if s < 0 else front.a[:, 4:]) if f == "north" else
               C.of(head_face(L, "east").a[:, 7:]) if f == "east" and s < 0 else C.of(head_face(L, "west").a[:, :1]) if f == "west" and s > 0 else
               C.of(head_face(L, "up").a[7:, :4] if s < 0 else head_face(L, "up").a[7:, 4:]) if f == "up" else C(w, h, L["skin"]["s"]) if f == "down" else None)
        m.cube(b, (x0 + .05, 24.1, -2.98), (3.9, 7.8, 0), lambda f, w, h, s=s: door_in(w, h, s), density=4, only=("south",))
    m.bone("seam", (0, 28, -4.06), "head")
    m.cube("seam", (-.14, 24, -4.08), (.28, 8, 0), flat(G["amber_hot"]), only=("north",))
    m.bone("smile", (0, 26, -4.05), "head")
    m.cube("smile", (-3, 25, -4.05), (6, 2, 0), lambda f, w, h: smile(w, h), density=2, only=("north",))
    m.bone("rays", (0, 28, -3), "head")
    for i, (rx, ry) in enumerate(((0, 0), (0, 24), (0, -24), (20, 0), (-20, 0))):
        m.cube("rays", (-5, 28, -25), (10, 0, 22), ray, rot=(rx, ry, 0 if i < 3 else 90), pivot=(0, 28, -3), only=("up", "down"), density=2)
    dress(L, m)
    room(m)
    # the long arm: folded away in the room, comes out through the doors
    fin = paint(FLESH, 5, "long", grain=.15)
    m.bone("long", (0, 27, -1), "head")
    for i in range(5):
        b = m.bone(f"long{i}", (0, 27, -1), "long")
        r = .95 - i * .08
        m.cube(b, (-r, 27 - r, -9), (2 * r, 2 * r, 8), fin)
        m.cube(b, (-r - .25, 27 - r - .25, -2), (2 * r + .5, 2 * r + .5, 1.2), paint(FLESH, 4, "joint", grain=0))
    m.bone("lhand", (0, 27, -1), "long")
    m.cube("lhand", (-2, 26.2, -4), (4, 1.6, 3.4), fin)
    for i in range(4):
        m.bone(f"lf{i}", (-1.6 + i * 1.07, 27, -4), "lhand", rot=(0, -12 + i * 8, 0))
        m.cube(f"lf{i}", (-2 + i * 1.07, 26.6, -9), (.8, .8, 5.2), fin)
    m.cube("lhand", (1.8, 26.4, -4.6), (3.4, .8, .8), fin, rot=(0, 24, 0))
    return m


def door_in(w, h, s):
    """The back of his face: a panelled front door, painted, with a letterbox and a chain."""
    c = C(w, h, WALLP[2]).frame(0, 0, w, h, WALLP[1])
    for y, hh in ((2, 11), (16, 13)):
        c.frame(2, y, w - 4, hh, WALLP[1]).rect(3, y + 1, w - 6, hh - 2, WALLP[3]).rect(3, y + 1, w - 6, 1, WALLP[4])
    c.rect(w - 4 if s > 0 else 2, h // 2, 2, 2, BRASS[5]).rect(w // 2 - 3, 13, 6, 2, BRASS[3])
    return lamplit(c, w / 2, h / 2, 30)


def smile(w, h):
    c = C(w, h)
    for x in range(w):
        y = round((h - 1) * (1 - abs(x - (w - 1) / 2) / (w / 2)) ** .55)
        c.px(x, min(h - 1, y), "#2a0a10").px(x, min(h - 1, y) - 1, "#f6ecd8" if 1 < x < w - 2 and x % 2 else "#2a0a10")
    return c


def ray(f, w, h):
    """Light leaving a doorway: a few thin slivers that start together and end apart."""
    c, r = C(w, h), rng("ray", w, h)
    for i, (x0, slope, n) in enumerate(((.5, 0, 1.0), (.5, -.34, .72), (.5, .30, .84), (.5, -.16, .5), (.5, .15, .58))):
        L = int(h * n)
        for j in range(L):
            d = j / h
            y = h - 1 - j if f == "up" else j
            x = (x0 + slope * d) * w
            if d > .7 * n and (j // 2) % 2:  # breaks up towards its end
                continue
            c.px(round(x - .5), y, col(mix("#fff2c8", "#ffb44a", d), 22))
    return c


def core_entity():
    m = Model("lodger_core", 64, bounds=(3, 3), bounds_offset=(0, .6, 0))
    m.bone("root")
    bulb_man(m, "root", (0, 0, 0), 1, "li")
    m.save()


def main():
    for L in LOOKS:
        person(L).save(folder="entity/people")
    core_entity()


if __name__ == "__main__":
    main()

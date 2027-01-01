"""Things in the hand. Each is a real 3D model hung on the hand (point 0, 24, 0 is the grip) plus a 16x16 icon."""
import math

from .core import C, Anim, Model, RP, BP, col, faces, flat, mix, paint, save_anims, save_png, surface, write_json
from .draw import D
from .palette import BRASS, CREAM, GALV, INK, LAMP, LEAF, PAPER, RUST, STEEL, TEAL, VERMIL, WALLP, WOOD, G
from .props import drum_side, octagon, plate

H = 24
ARM = (95, -45, 115)  # how the first-person arm is turned by the game's own animation


def _mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def _turned(v):
    x, y, z = (math.radians(a) for a in v)
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    return _mul([[cz, sz, 0], [-sz, cz, 0], [0, 0, 1]], _mul([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], [[1, 0, 0], [0, cx, sx], [0, -sx, cx]]))


def in_arm(move, turn):
    """A place and turn as the player sees it (right, up, forward) -> what the animation must say to undo the arm."""
    back = [list(r) for r in zip(*_turned(ARM))]
    m = _mul(back, _turned(turn))
    a = (math.atan2(-m[2][1], m[2][2]), math.asin(max(-1, min(1, -m[2][0]))), math.atan2(-m[1][0], m[0][0]))
    return [round(sum(back[i][k] * move[k] for k in range(3)), 3) for i in range(3)], [round(math.degrees(v), 2) for v in a]


# item: first person move, turn, scale / third person move, turn, scale
HOLD = {
    "shift_book": ((-1.5, 2.5, 0), (-30, 18, 4), .40, (0, -3, -4), (40, 0, 0), .5),
    "lucky_draw": ((-.5, 2.4, 0), (-6, 30, 0), .36, (0, -3, -5), (0, 0, 0), .5),
    "closing_time": ((.5, 3.0, 0), (-24, 14, 12), .40, (0, 1, -2), (70, 0, 0), .62),
    "side_door": ((-.5, 3.0, 0), (-4, 30, 0), .38, (0, -3, -4), (10, 0, 0), .5),
    "bell_ringer": ((0, 3.0, 0), (-10, 20, 8), .42, (0, -1, -2), (60, 0, 0), .55),
    "open_arcade": ((-.5, 3.0, 0), (-16, 24, 10), .42, (0, -1, -3), (70, 0, 0), .6),
    "hex_sense": ((0, 1.6, 0), (-4, 22, 0), .40, (0, -5, -3), (0, 0, 0), .55),
}


def new(name):
    m = Model(f"held_{name}", 64, bounds=(4, 4), bounds_offset=(0, 1.5, 0))
    m.bone("held")
    m.bones["held"]["binding"] = "query.item_slot_to_bone_name(context.item_slot)"
    m.bones["held"]["pivot"] = [0, H, 0]
    return m


def book():
    m = new("shift_book")
    m.bone("book", (0, H, 0), "held")
    cover = lambda f, w, h: cover_art(w, h) if f == "north" else surface(w, h, WALLP, f, 3, "cov", grain=.2)
    m.bone("lid", (-6.5, H, -1.2), "book")
    m.cube("lid", (-6.5, H - 9, -2), (13, 18, .8), faces(cover, south=lambda f, w, h: C(w, h, PAPER[4]).frame(0, 0, w, h, WALLP[2])))
    m.cube("book", (-6, H - 8.5, -1.2), (12, 17, 2.4), lambda f, w, h: page(w, h) if f == "north" else surface(w, h, PAPER, f, 4, "pages", grain=0))
    m.cube("book", (-6.5, H - 9, 1.2), (13, 18, .8), lambda f, w, h: surface(w, h, WALLP, f, 3, "cov2", grain=.2))
    m.cube("book", (-7, H - 9, -2), (1, 18, 4), paint(WALLP, 2, "spine"))
    m.cube("book", (2, H - 12, 0), (1.6, 4, .3), flat("#f1b23c"))
    m.save(folder="entity/held")


def cover_art(w, h):
    d = D(w, h)
    d.rect(0, 0, w, h, WALLP[3]).frame(0, 0, w, h, WALLP[1]).frame(1, 1, w - 2, h - 2, BRASS[3])
    d.ell(w / 2 - 4, 4, w / 2 + 3, 11, LAMP[3]).rect(w // 2 - 2, 3, 3, 1, INK[1]).rect(w // 2 - 2, 11, 3, 1, INK[1]).rect(w // 2 - 1, 6, 1, 4, LAMP[6])
    return d.rect(3, h - 4, w - 6, 1, BRASS[4]).rect(4, h - 6, w - 8, 1, BRASS[2])


def page(w, h):
    c = C(w, h, PAPER[5]).rect(1, 1, w - 2, 2, VERMIL[3])
    for y in range(5, h - 1, 2):
        c.rect(1, y, w - 5, 1, PAPER[2]).px(w - 3, y, VERMIL[3] if y % 4 == 1 else PAPER[3])
    return c


def drum():
    m = new("lucky_draw")
    m.bone("stand", (0, H, 0), "held")
    for z in (-7.6, 5.6):
        for t in (-1, 1):
            m.cube("stand", (t * 6 - .8, H - 8, z), (1.6, 11, 1.6), paint(WOOD, 3, "st"), rot=(0, 0, t * 26), pivot=(t, H + 3, z))
    m.cube("stand", (-9, H - 9.5, -8), (18, 2, 16), paint(VERMIL, 3, "base"))
    m.bone("wheel", (0, H + 2, 0), "held")
    octagon(m, "wheel", 0, H + 2, -5.5, 11, 8.5, lambda f, w, h, i: drum_side(f, w, h, i))
    m.cube("wheel", (-8.5, H - 6.5, -5.55), (17, 17, 0), lambda f, w, h: plate(w), only=("north",))
    m.cube("wheel", (-8.5, H - 6.5, 5.55), (17, 17, 0), lambda f, w, h: plate(w, True), only=("south",))
    m.cube("wheel", (-1, H + 1, -9), (2, 2, 4), paint(BRASS, 4, "ax", grain=0))
    m.cube("wheel", (-.8, H + 1.2, -9.5), (1.6, 7, 1.2), paint(GALV, 4, "ar", grain=0))
    m.cube("wheel", (-1.1, H + 6.6, -13), (2.2, 2.2, 4), paint(VERMIL, 4, "gr", grain=0))
    m.save(folder="entity/held")


def pole():
    """The hook every shopkeeper owns, to pull the shutter down."""
    m = new("closing_time")
    m.bone("pole", (0, H, 0), "held")
    m.cube("pole", (-.9, H - 16, -.9), (1.8, 34, 1.8), paint(WOOD, 4, "pole", grain=.15))
    m.cube("pole", (-1.3, H - 5, -1.3), (2.6, 9, 2.6), lambda f, w, h: wrap(w, h))
    m.cube("pole", (-1.3, H - 17, -1.3), (2.6, 2, 2.6), paint(BRASS, 4, "ferr", grain=0))
    m.cube("pole", (-1.3, H + 17, -1.3), (2.6, 2.4, 2.6), paint(BRASS, 4, "ferr2", grain=0))
    st = paint(GALV, 5, "hook", grain=0)
    m.cube("pole", (-.7, H + 19, -.7), (1.4, 5, 1.4), st)
    m.cube("pole", (-.7, H + 23, -5), (1.4, 1.4, 5), st)
    m.cube("pole", (-.7, H + 18.5, -6), (1.4, 5.5, 1.4), st)
    m.cube("pole", (-.7, H + 18.5, -5), (1.4, 1.4, 2), st)
    m.save(folder="entity/held")


def wrap(w, h):
    c = C(w, h)
    for y in range(h):
        for x in range(w):
            c.a[y, x] = VERMIL[3 if (x + y) % 3 else 2]
    return c


def knob():
    """A door handle with a piece of the door still on it."""
    m = new("side_door")
    m.bone("door", (0, H, 0), "held")

    def wood(f, w, h):
        c = surface(w, h, LEAF, f, 3, "doorp", grain=.25, scale=4)
        if f in ("north", "south"):
            c.frame(2, 2, w - 4, h - 4, LEAF[2]).rect(3, h - 3, w - 6, 1, LEAF[5])
            for x in range(0, w, 3):  # splintered
                c.rect(x, 0, 1, (x * 7) % 3, (0, 0, 0, 0)).rect(x + 1, h - (x * 5) % 3, 1, 3, (0, 0, 0, 0))
        return c
    m.cube("door", (-6, H - 8, .5), (12, 17, 2), wood)
    m.cube("door", (-2.2, H - 5, -.4), (4.4, 10, 1), faces(paint(BRASS, 3, "esc", grain=.1), north=esc))
    m.bone("knob", (0, H + 1.5, -1), "door")
    m.cube("knob", (-1, H + .5, -2.4), (2, 2, 2.2), paint(BRASS, 3, "neck", grain=0))
    m.cube("knob", (-2.6, H - 1.1, -5.6), (5.2, 5.2, 3.4), lambda f, w, h: shiny(w, h, f))
    m.save(folder="entity/held")


def esc(f, w, h):
    c = surface(w, h, BRASS, f, 4, "escn", grain=0)
    return c.rect(w // 2 - 1, h - 4, 2, 2, INK[0]).px(w // 2 - 1, h - 2, INK[0]).px(1, 0, BRASS[6]).px(w - 2, h - 1, BRASS[1])


def shiny(w, h, f):
    c = surface(w, h, BRASS, f, 4, "kn", grain=0, top=1, bottom=-1.5)
    return c.rect(1, 1, 2, 1, BRASS[6]).px(1, 2, BRASS[6])


def handbell():
    m = new("bell_ringer")
    m.bone("bell", (0, H, 0), "held")
    m.cube("bell", (-1.2, H - 4, -1.2), (2.4, 8, 2.4), paint(WOOD, 3, "bh"))
    m.cube("bell", (-1.6, H - 5, -1.6), (3.2, 1.4, 3.2), paint(BRASS, 3, "bh2", grain=0))
    m.cube("bell", (-1.8, H + 4, -1.8), (3.6, 1.2, 3.6), paint(BRASS, 4, "bc", grain=0))
    m.cube("bell", (-3, H + 5, -3), (6, 2.5, 6), paint(BRASS, 5, "b1", grain=0))
    m.cube("bell", (-4, H + 7.5, -4), (8, 5, 8), lambda f, w, h: surface(w, h, BRASS, f, 4, "b2", grain=.1, top=1.2).rect(1, 1, 1, h - 2, BRASS[6]))
    m.cube("bell", (-5.2, H + 12.5, -5.2), (10.4, 1.6, 10.4), faces(paint(BRASS, 5, "b3", grain=0), up=lambda f, w, h: C(w, h, BRASS[3]).rect(1, 1, w - 2, h - 2, INK[0])))
    m.bone("clap", (0, H + 6, 0), "bell")
    m.cube("clap", (-.4, H + 7, -.4), (.8, 6, .8), flat(GALV[3]))
    m.cube("clap", (-1.2, H + 12.6, -1.2), (2.4, 2.4, 2.4), paint(GALV, 4, "cl", grain=0))
    m.save(folder="entity/held")


def scissors():
    """What a grand opening needs: big brass scissors, and the ribbon."""
    m = new("open_arcade")
    m.bone("all", (0, H, 0), "held")
    for s, n in ((-1, "a"), (1, "b")):
        m.bone(n, (0, H + 5, 0), "all", rot=(0, 0, s * 10))
        z = -.9 if s < 0 else .1
        m.cube(n, (-1.3, H + 4, z), (2.6, 15, .8), lambda f, w, h, s=s: blade(w, h, s, f))
        m.cube(n, (-.9, H - 2, z), (1.8, 6, .8), paint(BRASS, 4, "sh", grain=0))
        x = -3.6 if s > 0 else .2
        for (ox, oy, w, h) in ((0, -8, 3.6, 1.1), (0, -2.9, 3.6, 1.1), (0, -7, 1.1, 4.4), (2.5, -7, 1.1, 4.4)):
            m.cube(n, (x + ox, H + oy, z), (w, h, .9), paint(BRASS, 4, "bow", grain=0))
    m.cube("all", (-.9, H + 4.2, -1.3), (1.8, 1.8, 2.6), paint(VERMIL, 4, "pin", grain=0))
    m.bone("ribbon", (0, H + 16, 0), "all")
    m.cube("ribbon", (-10, H + 13.6, .2), (20, 3.2, 0), lambda f, w, h: C(w, h, VERMIL[3]).rect(0, 0, w, 1, VERMIL[5]).rect(0, h - 1, w, 1, VERMIL[2]).px(0, 1, (0, 0, 0, 0)).px(w - 1, 1, (0, 0, 0, 0)), only=("north", "south"))
    for s in (-1, 1):  # bow on the ribbon
        m.cube("ribbon", (-5.5 if s < 0 else .5, H + 12.8, -.4), (5, 4.6, 0), lambda f, w, h: C(w, h, VERMIL[4]).frame(0, 0, w, h, VERMIL[2]).rect(1, 1, 2, 2, VERMIL[2]), rot=(0, 0, s * 16), only=("north", "south"))
    m.cube("ribbon", (-1.2, H + 13.8, -.7), (2.4, 2.4, 1), paint(VERMIL, 4, "knot", grain=0))
    m.save(folder="entity/held")


def blade(w, h, s, f):
    c = C(w, h)
    for y in range(h):
        k = y / h
        n = max(1, round(w * (.35 + .65 * k)))
        for x in range(w):
            i = x if (s < 0) == (f == "north") else w - 1 - x
            if i < n:
                c.a[y, x] = GALV[6 if i == n - 1 else 5 if i else 4]
    return c


def lantern_():
    m = new("hex_sense")
    m.bone("rod", (0, H, 0), "held")
    m.cube("rod", (-.6, H - 4, -.6), (1.2, 15, 1.2), paint(WOOD, 3, "rod"))
    m.cube("rod", (-.6, H + 10, -7), (1.2, 1.2, 7), paint(WOOD, 4, "rod2"))
    m.bone("lan", (0, H + 10, -6.4), "rod")
    m.cube("lan", (-.25, H + 7, -6.65), (.5, 3, .5), flat(INK[2]))
    m.cube("lan", (-2, H + 6, -8.4), (4, 1, 4), paint(INK, 3, "cap", grain=0))

    def skin(f, w, h):
        c = C(w, h)
        for y in range(h):
            for x in range(w):
                e = abs(x / (w - 1) - .5)
                c.a[y, x] = col(mix("#e9f8ff", "#6fb4e8", min(1, e * 1.5 + .2 * (y % 3 == 2))), int(24 + 60 * e))
        if f in ("north", "south", "east", "west"):  # an eye painted on the paper
            c.rect(w // 2 - 2, h // 2 - 1, 4, 2, "#1e3a5a78").px(w // 2 - 1, h // 2 - 2, "#1e3a5a78").px(w // 2, h // 2 - 2, "#1e3a5a78").px(w // 2 - 1, h // 2 + 1, "#1e3a5a78").px(w // 2, h // 2 + 1, "#1e3a5a78").rect(w // 2 - 1, h // 2 - 1, 2, 2, "#fbffff10")
        return c
    m.cube("lan", (-3.5, H - 2.5, -9.9), (7, 8.5, 7), skin)
    m.cube("lan", (-2, H - 3.5, -8.4), (4, 1, 4), paint(INK, 3, "cap2", grain=0))
    m.cube("lan", (-.4, H - 7.5, -6.8), (.8, 4, .8), flat("#c8432f"))
    m.save(folder="entity/held")


# ------------------------------------------------------------------ icons
def icons():
    I = {}
    L = {"k": "#1a1420", "K": "#3a2c34", "r": VERMIL[2], "R": VERMIL[3], "o": VERMIL[4], "O": VERMIL[5], "b": BRASS[2], "B": BRASS[3], "y": BRASS[4], "Y": BRASS[5], "w": CREAM[6], "W": CREAM[5], "c": CREAM[4], "C": CREAM[3],
         "n": WOOD[2], "N": WOOD[3], "m": WOOD[4], "M": WOOD[5], "g": GALV[2], "G": GALV[3], "s": GALV[4], "S": GALV[5], "h": GALV[6], "p": WALLP[2], "P": WALLP[3], "q": WALLP[4], "t": TEAL[2], "T": TEAL[3], "u": TEAL[4], "U": TEAL[5],
         "e": "#23485e", "E": "#3f7fa6", "f": "#7fc4e8", "F": "#c6ecff", "l": LEAF[2], "L": LEAF[3], "i": LEAF[4], "x": STEEL[1], "X": STEEL[2], "z": STEEL[3], "Z": STEEL[4]}
    I["shift_book"] = """
................
..kkkkkkkkkkk...
.kpPPPPPPPPPqk..
.kpPyyyyyyyPqkk.
.kpPyPkkkPyPqSk.
.kpPyPYwYPyPqWk.
.kpPykYwYkyPqSk.
.kpPykYwYkyPqWk.
.kpPykYYYkyPqSk.
.kpPyPkkkPyPqWk.
.kpPyPPPPPyPqSk.
.kpPyyyyyyyPqWk.
.kpPPPPPPPPPqSk.
.kpppppppppppk..
..kkkkkykkkkk...
......kyk.......
"""
    I["lucky_draw"] = """
.....kkkkk......
...kkbYYYbkk....
..kbYrWWWrYbk...
..kYrrWcWrrYk.oo
.kbrrrkykrrrbkOo
.kYWWkyYykWWYGs.
.kYWckYwYkcWGsk.
.kYWWkyYykWGYkk.
.kbrrrkykrGrbk..
..kYrrWcWrrYk...
..kbYrWWWrYbk...
..knkbYYYbknk...
.knNkkkkkkkNnk..
.kkkkkkkkkkkkkk.
kRRWRRWRRWRRWRRk
kkkkkkkkkkkkkkkk
"""
    I["closing_time"] = """
.........kkkkk..
........kShhhSk.
........kSkkkSk.
........kGk.kSk.
.........k..kSk.
...........kbYk.
..........kmMk..
.........kmMk...
........kmMk....
.......kroNk....
......krork.....
.....krork......
....kmrrk.......
...kmMkk........
..kbYk..........
..kkk...........
"""
    I["side_door"] = """
..k.kkk.kkkk....
.klkLLLkLLLLk...
.klLLLLLLLLLk...
.klLllllllLLk...
.klLlkkkklLLk...
.klLlkYYklkkkk..
.klLlkyykkYYYYk.
.klLlkykkYwwYYbk
.klLlkykkYwYYYbk
.klLlkykkYYYYybk
.klLlkkykkYYybk.
.klLlkkykkkkkk..
.klLllkkkllLk...
.klLLLLLLLLLk...
.kkLkLLLkLLkk...
...k.kkk.kk.....
"""
    I["bell_ringer"] = """
.............k..
...........kkmk.
..........kmMmk.
.........kmMmk..
........kmMmk...
......kkbBmk....
.....kYYybk.....
....kYwYyyk.....
...kYwYyyybk....
..kYwYyyyybbk...
..kYYyyyyyBbk...
.kYYyyyyBBbk....
kYYYYyyBBbk.....
.kkkYYYBbk......
..kGkkkkk.......
..kk............
"""
    I["open_arcade"] = """
..kk.......kk...
..kSk.....kSk...
..khSk...kShk...
...khSk.kShk....
oRRkhSkkShkRRRo.
RrrrkhSShkrrrrR.
.kkRRkhhkRRkkk..
...krrRRrrk.....
....kkbYkk......
.....kYYk.......
....kYkkYk......
..kkYk..kYkk....
.kYYYk..kYYYk...
.kYkYk..kYkYk...
.kYYYk..kYYYk...
..kkk....kkk....
"""
    I["hex_sense"] = """
....kkkkkkkk....
...kMmmmmmMNk...
....kkkkkkkNk...
.....k....kNk...
...kkkkk..kNk...
..kkkkkkk.kNk...
..keFFFek.kNk...
.kEfFwFfEkkNk...
.kEkkkkkEk.kNk..
.kkkwwkkkk.kNk..
.kEkkkkkEk.kNk..
.kEfFwFfEk.kNk..
..keFFFek..kNk..
..kkkkkkk..kkk..
....krk.........
....kRk.........
"""
    atlas = {}
    for n, rows in I.items():
        c = C(16, 16).art(rows, L)
        save_png(c, RP / "textures/items" / f"{n}.png")
        atlas[f"gs_{n}"] = {"textures": f"textures/items/{n}"}
    # spawn eggs are drawn by colour, tickets and stamps have their own little pictures
    c = C(16, 16).art("""
................
................
.kkkkkkkkkkkkkk.
.kWRWWWWWWWWRWk.
.kWRWkkkkkWWRWk.
..kRWWWWWWWWRk..
..kRWRRRRRRWRk..
.kWRWRRRRRRWRWk.
.kWRWWWWWWWWRWk.
..kRWkkkkWWWRk..
..kRWWWWWWWWRk..
.kWRWWWWWWWWRWk.
.kkkkkkkkkkkkkk.
................
................
................
""", L)
    save_png(c, RP / "textures/items/stamp_card.png")
    atlas["gs_stamp_card"] = {"textures": "textures/items/stamp_card"}
    write_json(RP / "textures/item_texture.json", {"resource_pack_name": "graveshift", "texture_name": "atlas.items", "texture_data": atlas})
    return list(I)


def holds():
    A = []
    for n, (m1, t1, s1, m3, t3, s3) in HOLD.items():
        pos, rot = in_arm(m1, t1)
        a = Anim(f"animation.gs.held.{n}.fp", 1, loop=True)
        a.pos("held", (0, pos)).rot("held", (0, rot)).scale("held", s1)
        b = Anim(f"animation.gs.held.{n}.tp", 1, loop=True)
        b.pos("held", (0, m3)).rot("held", (0, t3)).scale("held", s3)
        o = Anim(f"animation.gs.held.{n}.off", 1, loop=True)
        o.pos("held", (0, (round(-17.4 - m1[0], 3), round(1.9 + m1[1], 3), round(16.2 + m1[2], 3)))).rot("held", (0, (t1[0], -t1[1], -t1[2]))).scale("held", s1)
        A += [a, b, o]
    # used: how far the cooldown has run, 1 just after use, 0 when ready again
    u = "variable.gs_use"
    life = {
        "shift_book": {"lid": ("rotation", [0, "-6 - 5 * math.sin(query.life_time * 90)", 0]), "book": ("rotation", [0, 0, "2 * math.sin(query.life_time * 60)"])},
        "lucky_draw": {"wheel": ("rotation", [0, 0, f"-math.pow({u}, 2) * 1440 + 4 * math.sin(query.life_time * 80)"])},
        "closing_time": {"pole": ("rotation", [f"{u} * 70", 0, "2 * math.sin(query.life_time * 70)"])},
        "side_door": {"knob": ("rotation", [0, 0, f"{u} * -200"]), "door": ("rotation", [0, f"{u} * 60", 0])},
        "bell_ringer": {"bell": ("rotation", [f"math.sin({u} * 720) * 40 * {u}", 0, 0]), "clap": ("rotation", [f"math.sin(query.life_time * 130) * 6 + math.sin({u} * 1300) * 30 * {u}", 0, 0])},
        "open_arcade": {"a": ("rotation", [0, 0, f"-12 + {u} * 22 + 3 * math.sin(query.life_time * 90)"]), "b": ("rotation", [0, 0, f"12 - {u} * 22 - 3 * math.sin(query.life_time * 90)"]), "ribbon": ("position", [0, f"-8 * {u}", 0])},
        "hex_sense": {"lan": ("rotation", ["5 * math.sin(query.life_time * 100)", 0, "7 * math.sin(query.life_time * 76)"])},
    }
    for n, bones in life.items():
        a = Anim(f"animation.gs.held.{n}.life", 1, loop=True)
        for b, (ch, v) in bones.items():
            a.expr(b, **{ch: v})
        A.append(a)
    save_anims("held", *A)


def main():
    book(), drum(), pole(), knob(), handbell(), scissors(), lantern_()
    icons(), holds()


if __name__ == "__main__":
    main()

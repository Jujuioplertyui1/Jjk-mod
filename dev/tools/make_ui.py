#!/usr/bin/env python3
"""Our own look for the Handbook, and for somebody who speaks to you: the screens in JJK_RP/ui and their pictures in textures/ui.

    python3 dev/tools/make_ui.py                    writes everything (the portraits come from make_portraits.py)
    node dev/tools/preview_ui.mjs                   draws the pages from those files and checks them

server_form.json holds only the hook: a second panel for forms whose title starts with one of our marks, and one binding that hides the
game's own list for them. If something here is wrong, the game's own forms stay as they are. Everything else is in jjk_book.json.
Every button of a page has a fixed place, picked by `collection_index`; the scripts always send the same number (SLOTS in handbook.js).
The marks are read from the scripts, so each is written down once. All lengths are points of the menu, and one pixel of a picture is one
point unless noted. The buttons are those of the HUD: same metal, same cut corners (make_hud_art.py).
"""
import json
import math
import re
from pathlib import Path

from PIL import Image

import make_hud_art as hud
from make_ui_art import BRONZE, BROWN, CREAM, GOLD, GOLD_HI, GOLD_LO, NONE, PEOPLE, SIGNS, dark, glyph_cells, rgb

ROOT = Path(__file__).resolve().parents[2]
RP, SCRIPTS = ROOT / "JJK_RP", ROOT / "JJK_BP" / "scripts"
OUT, ITEMS = RP / "textures" / "ui", RP / "textures" / "items"

INK, CARD, CARD_DIM, RAISED, BRONZE_LO = rgb("15100C"), rgb("2A2019"), rgb("221A14"), rgb("3A2C20"), rgb("4A3927")
CONFIG = (SCRIPTS / "config.js").read_text()
GRADES = re.findall(r'\{ id: "(\w+)", xp:', CONFIG)
TOOLS = re.findall(r'item: "jjk:tool_(\w+)"', CONFIG)


def marks(file, name):
    body = re.search(rf"export const {name} = \{{(.*?)\}};", (SCRIPTS / file).read_text(), re.S)[1]
    return dict(re.findall(r'(\w+): "((?:§\w)+)"', body))


SKIN, PAGE, FLAG = marks("forms.js", "SKIN"), marks("handbook.js", "PAGE"), marks("handbook.js", "FLAG")

# ================================================================ where things stand

WINDOW = (294, 190)  # the same on every screen: 92 % of the narrowest one
LEFT, TOP, WIDE, HIGH = 44, 38, 242, 145  # the room of a page in it, beside the rail and under the title
RAIL, STEP = 6, 29  # the column of buttons, and from one of them to the next
# Where a page begins to use the buttons for itself: before that come five tabs, the grade and Back.
GRADE, BACK, OWN = 5, 6, 7
TALL = 5  # a page of curses has one row for every grade, and room for this many in each

# The tree: the emblem, the four moves in a row, and under them MAX and the domain. The middle of each, on its page.
EMBLEM = (34, 56)
MOVES = [(86 + 42 * i, 19) for i in range(4)]
MAXIMUM, DOMAIN = (128, 90), (212, 90)
NODE = 30

# ================================================================ pictures


def save(im, name, slices=0):
    """slices: this many pixels at every edge keep their size when the picture is stretched (the file beside it tells the game)."""
    im.save(OUT / f"{name}.png", optimize=True)
    if slices:
        write(OUT / f"{name}.json", {"nineslice_size": slices, "base_size": list(im.size)})


def tidy(data, depth=0):
    """JSON with everything on one line that fits on one."""
    line = json.dumps(data, ensure_ascii=False)
    if not isinstance(data, (dict, list)) or not data or len(line) + depth * 2 < 150:
        return line
    pad = "\n" + "  " * (depth + 1)
    if isinstance(data, dict):
        inside, ends = (f"{json.dumps(k, ensure_ascii=False)}: {tidy(v, depth + 1)}" for k, v in data.items()), "{}"
    else:
        inside, ends = (tidy(v, depth + 1) for v in data), "[]"
    return ends[0] + pad + f",{pad}".join(inside) + "\n" + "  " * depth + ends[1]


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(tidy(data) + "\n")


def drawn(w, h, colour):
    """colour(x, y) for every pixel; None stays empty."""
    im = Image.new("RGBA", (w, h), NONE)
    px = im.load()
    for y in range(h):
        for x in range(w):
            c = colour(x, y)
            if c:
                px[x, y] = c
    return im


def blend(a, b, u):
    return tuple(round(p + (q - p) * u) for p, q in zip(a[:3], b[:3])) + (255,)


def bead(im, cx, cy, r, lit):
    """The one ornament of the book: a prayer bead. Twelve of them make the emblem, one sits in every corner."""
    px = im.load()
    for y in range(max(0, int(cy - r - 1)), min(im.height, int(cy + r + 2))):
        for x in range(max(0, int(cx - r - 1)), min(im.width, int(cx + r + 2))):
            dx, dy = x - cx, y - cy
            d = r - math.hypot(dx, dy)
            if d < 0:
                continue
            if lit:
                px[x, y] = GOLD_HI if dx + dy < -r * 0.55 and d > 0.6 else GOLD_LO if dx + dy > r * 0.75 else GOLD
            else:
                px[x, y] = BRONZE if d < 1 else CARD_DIM


def frame(n, line, fill, beads=None, top=None):
    """A flat box with one line around it and its corner pixels cut."""
    def colour(x, y):
        a, b = min(x, n - 1 - x), min(y, n - 1 - y)
        if a + b < 1:
            return None
        if a == 0 or b == 0 or a + b < 2:
            return line
        return top if top and y == 1 else fill
    im = drawn(n, n, colour)
    if beads:
        for x in (1, 2, n - 3, n - 2):
            for y in (1, 2, n - 3, n - 2):
                im.putpixel((x, y), beads if (x in (2, n - 3)) == (y in (2, n - 3)) else GOLD_LO)
    return im


def border(n, inset, fill=None):
    """A thin gold line with a bead in every corner."""
    far = n - 1 - inset

    def colour(x, y):
        inner = inset <= x <= far and inset <= y <= far
        on = inner and (x in (inset, far) or y in (inset, far))
        near = min(abs(x - inset), abs(x - far)) + min(abs(y - inset), abs(y - far))
        if on:
            return None if near < 5 else GOLD_LO
        return fill if inner else None
    im = drawn(n, n, colour)
    for x in (inset + 0.5, far - 0.5):
        for y in (inset + 0.5, far - 0.5):
            bead(im, x, y, 2.3, True)
    return im


def emblem(lit):
    def colour(x, y):
        r = math.hypot(x - 31.5, y - 31.5)
        if r < 21:
            return INK
        if r < 22:
            return BRONZE
        return BRONZE_LO if 26.5 <= r < 27.5 else None
    im = drawn(64, 64, colour)
    for i in range(12):
        a = math.radians(30 * i - 90)
        bead(im, 31.5 + 27 * math.cos(a), 31.5 + 27 * math.sin(a), 3.6, i < lit)
    return im


def octagon(units, px, colours, ring=False):
    """The button of the HUD in any size, its metal always as wide as there. units: as make_hud_art.py counts them, 24 for 30 points."""
    corner = units * 5 / 24

    def cut(inset, c):
        a, b = inset, units - inset
        return [(a + c, a), (b - c, a), (b, a + c), (b, b - c), (b - c, b), (a + c, b), (a, b - c), (a, a + c)]
    kept, hud.K = hud.K, px / units
    try:
        size = (units, units)
        return hud.finish(hud.metal(hud.Shape(size, cut(0.9, corner)).cut(cut(2.5, corner - 0.6)), colours, 0.9, 5) if ring
                          else hud.flat(hud.Shape(size, cut(1.4, corner - 0.2)), *colours, 0.96))
    finally:
        hud.K = kept


def octagon_press(n):
    """Under a finger: the button lights up."""
    r, c = n * 0.46, n * 0.655

    def colour(x, y):
        dx, dy = abs(x - (n - 1) / 2), abs(y - (n - 1) / 2)
        d = min(r - max(dx, dy), (c - dx - dy) / math.sqrt(2))
        return None if d < 0 else (*GOLD_HI[:3], 235) if d < n / 28 else (*GOLD_HI[:3], 66)
    return drawn(n, n, colour)


def power(n):
    return max(4, 2 ** math.ceil(math.log2(n)))


def edge(a, b, near, far):
    """One stretch of a path from the middle of a to the middle of b, without what lies under the two: its corner on the page, and both pictures."""
    long = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / long, (b[1] - a[1]) / long
    (x0, y0), (x1, y1) = ((a[0] + ux * d, a[1] + uy * d) for d in (near, long - far))
    left, top = math.floor(min(x0, x1)) - 1, math.floor(min(y0, y1)) - 1
    size = [power(max(p, q) - corner + 2) for p, q, corner in ((x0, x1, left), (y0, y1, top))]

    def draw(lit):
        def colour(x, y):
            px, py = x + 0.5 + left - x0, y + 0.5 + top - y0
            along, off = px * ux + py * uy, py * ux - px * uy
            if not 0 <= along <= long - near - far:
                return None
            if lit:
                return GOLD if -1 <= off < 0.4 else GOLD_LO if 0.4 <= off < 1.2 else None
            return BRONZE if abs(off) < 1 and along % 5 < 2 else None
        return drawn(*size, colour)
    return (left, top), {"way": draw(True), "dots": draw(False)}


BY_PLATE = NODE * 0.46  # from the middle of a node to its edge
EDGES = {
    "up": edge(EMBLEM, MOVES[0], 33, BY_PLATE), "on": edge(MOVES[0], MOVES[1], BY_PLATE, BY_PLATE),
    "down": edge(EMBLEM, MAXIMUM, 33, BY_PLATE), "far": edge(MAXIMUM, DOMAIN, BY_PLATE, BY_PLATE),
}


def window():
    """What a portrait stands in front of: a dim light in a dark room."""
    return drawn(64, 64, lambda x, y: blend(INK, rgb("4A3726"), round(max(0, 1 - math.hypot((x - 28) / 36, (y - 28) / 40)) ** 1.2 * 10) / 10))


def cross():
    return drawn(16, 16, lambda x, y: CREAM if 3 <= x <= 12 and 3 <= y <= 12 and (abs(x - y) < 2 or abs(x + y - 15) < 2) else None)


def arrow():
    return drawn(16, 16, lambda x, y: CREAM if 3 <= x <= 12 and (abs(y - 7.5) < 1 and x > 4 or x - 3 <= abs(y - 7.5) < x - 1 and x < 8) else None)


def journal_icon():
    """For the plain list: a framed picture of something with two eyes."""
    def colour(x, y):
        if not (4 <= x <= 27 and 2 <= y <= 29):
            return None
        if x in (4, 27) or y in (2, 29):
            return GOLD_LO
        if x in (5, 26) or y in (3, 28):
            return GOLD
        dx, dy = x - 15.5, y - 19
        if y == 14 and x in (12, 13, 18, 19):
            return rgb("C8F04A")
        horn = y < 12 and (abs(dx) - 5) ** 2 + (y - 11) ** 2 < 5
        return INK if horn or dx * dx / 49 + dy * dy / 64 < 1 or y > 23 else rgb("4A3222")
    return drawn(32, 32, colour)


TOPICS = {  # 16 by 16 each: # gold, + dark gold, o light
    "shadows": """
...#............
..###...........
..####+.........
.#######........
.####oo####.....
.############...
.###########....
.######+++......
.######.........
.######.........
.######.........
.........+......
.++..+++....++..
++++++++++++++++
.++++++++++++++.
...++++++++++...""",
    "curses": """
................
................
.....######.....
...##......##...
..#....++....#..
.#....+oo+....#.
#....+o##o+....#
#....+o##o+....#
.#....+oo+....#.
..#....++....#..
...##......##...
.....######.....""",
    "tools": """
.............oo.
............o##.
...........o##..
..........o##...
.........o##....
........o##.....
.......o##......
..+...o##.......
..++.o##........
...++##.........
....++..........
...+.++.........
..+...+.........
.+..............""",
    "black_flash": """
..........oo....
.........o#.....
........o#......
.......o#.......
......o#........
.....o######....
....######o.....
........#o......
.......#o.......
......#o........
.....#o.........
....#o..........
....o...........""",
    "zone": """
.....++++++.....
...++......++...
..+..........+..
.+....####....+.
.+...#....#...+.
+...#......#...+
+...#..oo..#...+
+...#..oo..#...+
+...#......#...+
.+...#....#...+.
.+....####....+.
..+..........+..
...++......++...
.....++++++.....""",
    "dash": """
................
................
.......o....o...
.......##...##..
........##...##.
.+++.....##...##
..........##...#
.++++++...##...#
..........##...#
.+++.....##...##
........##...##.
.......##...##..
.......#....#...""",
    "speed": """
................
................
.+...#....oo....
.++..##...ooo...
..++..##...ooo..
...++..##...ooo.
....++..##...ooo
...++..##...ooo.
..++..##...ooo..
.++..##...ooo...
.+...#....oo....
................""",
    "sneak": """
................
..oo........oo..
...##......##...
....##....##....
.....##..##.....
......####......
.......##.......
................
..############..
................
..++++++++++++..""",
    "technique": """
.......oo.......
.....oo..##.....
...oo......##...
.oo..........##.
.o............#.
.o.....++.....#.
.o....+oo+....#.
.o....+oo+....#.
.o.....++.....#.
.o............#.
.##..........##.
...##......##...
.....##..##.....
.......##.......""",
    "energy": """
.......#........
.......##.......
......##........
.....###..#.....
....####.##.....
....#######.....
...###o####.....
...##oo####.....
...##ooo###.....
...##ooo###.....
....##oo##......
.....####.......""",
    "maximum": """
.......oo.......
.......oo.......
..#....##....#..
...#...##...#...
....#..##..#....
.....#o##o#.....
.....o####o.....
oo####o##o####oo
oo####o##o####oo
.....o####o.....
.....#o##o#.....
....#..##..#....
...#...##...#...
..#....##....#..
.......oo.......
.......oo.......""",
    "buttons": """
.....######.....
....#......#....
...#..####..#...
...#.##oo##.#...
...#.##oo##.#...
...#..#oo#..#...
....#..oo..#....
.....##oo##.....
.......oooo.....
.....+.oooooo...
.....++ooooooo..
......+oooooo+..
.......+oooo+...
........++++....""",
    "menus": """
................
................
..oo..########..
..oo..########..
................
................
..oo..########..
..oo..########..
................
................
..oo..########..
..oo..########..""",
}


SECTIONS = {  # the same, for the Journal and the settings; its cursed spirits and tools have the pictures of those topics
    "sorcerers": """
....########....
....#oooooo#....
....#o++++o#....
....#oo++oo#....
....#o++++o#....
....#oo++oo#....
....#o+oo+o#....
....#o++++o#....
....#oo++oo#....
....#oo++oo#....
....#o+oo+o#....
....#oooooo#....
....########....""",
    "users": """
...########.....
...+......+.....
...+.####.+.....
...+..##..+.....
...+.####.+.....
...+..##..+.....
...+.#..+#......
....+.++..+.#...
.....+...+.#+...
.......#+.##.+..
......+..##..+..
......+.####.+..
......+..##..+..
......+.#..#.+..
......+......+..
......########..""",
    "change": """
................
..........#.....
..........##....
..###########...
..############..
..........##....
..........#.....
................
.....+..........
....++..........
..++++++++++++..
...+++++++++++..
....++..........
.....+..........""",
}


def topic_icon(rows):
    rows = rows.strip("\n").split("\n")
    top, colours = (16 - len(rows)) // 2, {"#": GOLD, "+": GOLD_LO, "o": GOLD_HI}
    small = drawn(16, 16, lambda x, y: colours.get(rows[y - top][x]) if top <= y < top + len(rows) else None)
    return small.resize((32, 32), Image.NEAREST)


FIELD = ("3A2C20", "17110C")
RIMS = {"dim": ("120C08", "4A3927", "7A6040"), "next": hud.BRONZE, "lit": hud.GOLD}


def pictures():
    OUT.mkdir(parents=True, exist_ok=True)
    save(Image.new("RGBA", (4, 4), BRONZE_LO), "jjk_bronze")
    save(Image.new("RGBA", (4, 4), INK), "jjk_ink")
    save(border(32, 3, (*BROWN[:3], 240)), "jjk_talk", 10)
    save(frame(16, GOLD_LO, CARD, GOLD_HI), "jjk_card_lit", 5)
    save(frame(16, BRONZE, CARD), "jjk_card_next", 5)
    save(frame(16, BRONZE, RAISED, top=BRONZE), "jjk_button", 5)
    save(frame(16, GOLD_HI, (*GOLD_HI[:3], 46)), "jjk_press", 5)
    save(window(), "jjk_window")
    save(cross(), "jjk_close")
    save(arrow(), "jjk_back")
    # The button is two pictures, the thing on it lies between them. Drawn finer than a point and shown smooth, like the HUD.
    save(octagon(24, 128, FIELD), "jjk_oct")
    save(octagon(60, 256, FIELD), "jjk_oct_big")
    save(octagon(60, 256, RIMS["next"], True), "jjk_oct_big_rim")
    for state, metal in RIMS.items():
        save(octagon(24, 128, metal, True), f"jjk_oct_{state}")
    save(octagon_press(64), "jjk_oct_press")
    for name, (_, both) in EDGES.items():
        for kind, im in both.items():
            save(im, f"jjk_{kind}_{name}")
    for lit in range(13):
        save(emblem(lit), f"jjk_ring_{lit}")
    cells = glyph_cells()
    for i, grade in enumerate(GRADES):  # the badge of the HUD, twice as large and in the middle
        badge = cells[0x30 + i].crop(cells[0x30 + i].getbbox())
        badge, im = badge.resize((badge.width * 2, badge.height * 2), Image.NEAREST), Image.new("RGBA", (32, 32), NONE)
        im.paste(badge, ((32 - badge.width) // 2, (32 - badge.height) // 2))
        save(im, f"jjk_grade_{grade}")
    for name, draw in PEOPLE.items():
        save(draw(), f"jjk_who_{name}")
        save(dark(draw()), f"jjk_who_{name}_dark")
    for name in TOOLS:
        save(dark(Image.open(ITEMS / f"jjk_tool_{name}.png").convert("RGBA")), f"jjk_tool_{name}_dark")
    drawings = {f"topic_{name}": topic_icon(rows) for name, rows in TOPICS.items()}
    for name, im in {"journal": journal_icon(), **drawings, **{k: topic_icon(v) for k, v in SECTIONS.items()}, **{k: draw() for k, draw in SIGNS.items()}}.items():
        im.save(ITEMS / f"jjk_ui_{name}.png", optimize=True)


# ================================================================ screens

WORDS = "#form_button_text"
TITLE = "#title_text"
CREAM_T, GOLD_T, DIM_T, DARK_T = ([round(v / 255, 3) for v in rgb(c)[:3]] for c in ("F3E6C8", "F2C14E", "AD9A78", "1E1712"))
SMALL = 0.8


def collection(name, **more):
    return {"binding_name": name, "binding_type": "collection", "binding_collection_name": "form_buttons", **more}


def shown(when):
    return {"binding_type": "view", "source_property_name": when, "target_property_name": "#visible"}


def has(what, mark):
    return f"(not (({what} - {mark}) = {what}))"


def lacks(what, *found):
    return f"(({what}{''.join(f' - {m}' for m in found)}) = {what})"


def q(mark):
    return f"'{mark}'"


def at(where, own=None):
    return {"anchor_from": where, "anchor_to": own or where}


def pct(value):
    return f"{value:g}%"


def img(name, size=("100%", "100%"), **more):
    return {"type": "image", "texture": f"textures/ui/{name}", "size": list(size), **more}


def flat(name, size=("100%", "100%"), **more):
    """A picture that may be stretched any way."""
    return img(name, size, keep_ratio=False, **more)


def panel(size, controls, **more):
    return {"type": "panel", "size": list(size), **more, "controls": controls}


def places(size, controls, **more):
    """A panel whose children name the button they show."""
    return {"type": "collection_panel", "collection_name": "form_buttons", "size": list(size), **more, "controls": controls}


def place(index, size, offset, controls, name="place", **more):
    return {f"{name}_{index}@jjk_book.slot": {"collection_index": index, "size": list(size), "offset": list(offset), **at("top_left"), **more, "controls": controls}}


def plate(side, icon, big=False):
    """A button of metal with a picture on it. Its rim says how things stand: gold, bronze, or hardly there."""
    size, smooth = [side, side], {"bilinear": True}
    rims = [{"rim": img("jjk_oct_big_rim", size, layer=3, **smooth)}] if big else [
        {"rim@jjk_book.neither": {"texture": "textures/ui/jjk_oct_dim", "size": size, "layer": 3, **smooth}},
        *({f"rim_{state}@jjk_book.flagged": {"texture": f"textures/ui/jjk_oct_{state}", "$flag": FLAG[state], "size": size, "layer": 3, **smooth}} for state in ("next", "lit")),
    ]
    return [{"field": img("jjk_oct_big" if big else "jjk_oct", size, layer=1, **smooth)}, {"icon@jjk_book.icon": {"size": [icon, icon], "layer": 2}}, *rims]


def tap(box=None, round=None):
    """What a finger hits: all of its panel, or a box of its own size in the middle. It lights up as a whole, or only a round button in it."""
    return {"tap@jjk_book.tap": {
        **({"$press": "textures/ui/jjk_oct_press", "$press_size": [round, round]} if round else {}), **({"size": list(box)} if box else {}),
    }}


def title(back=False, width=None, **where):
    """The name of the page, over its room and beside the way back, and the line under it."""
    x = 28 if back else 2
    return [
        {"title": {"type": "label", "text": TITLE, "bindings": [{"binding_name": TITLE}], "color": GOLD_T, "font_scale_factor": 1.3, "layer": 4,
                   "size": [width or WIDE - x - 28, "default"], "offset": [x, -24], **at("top_left"), **where}},
        {"line": flat("jjk_bronze", (WIDE, 1), offset=[0, -4], **at("top_left"), layer=1)},
    ]


def note(width, offset, **more):
    return {"note@jjk_book.small": {"size": [width, "default"], "offset": list(offset), **at("top_left"), **more}}


def tree():
    out = [
        place(OWN, (64, 64), EMBLEM, [
            {"ring@jjk_book.icon": {"size": [64, 64], "layer": 2}},
            {"words@jjk_book.small": {"text_alignment": "center", "color": CREAM_T, "size": [76, "default"], "offset": [0, 34], **at("center", "top_middle")}},
        ], **at("top_left", "center")),
        place(OWN + 1, (44, 44), EMBLEM, [{"crest@jjk_book.icon": {"size": [32, 32], "layer": 4}}, tap(round=44)], **at("top_left", "center")),
    ]
    for i, (x, y) in enumerate([*MOVES, MAXIMUM, DOMAIN]):
        name = ("up", "on", "on", "on", "down", "far")[i]
        (left, top), both = EDGES[name]
        shift = MOVES[i - 1][0] - MOVES[0][0] if name == "on" else 0
        way = {"size": list(both["way"].size), "offset": [left + shift, top], **at("top_left"), "layer": 1}
        words = {"font_scale_factor": SMALL, "text_alignment": "center", "size": [58 if i > 3 else 43, "default"], "offset": [0, 2], **at("bottom_middle", "top_middle")}
        out.append(place(OWN + 2 + i, ("100%", "100%"), (0, 0), [
            {"open@jjk_book.flagged": {"texture": f"textures/ui/jjk_way_{name}", **way}},
            {"closed@jjk_book.unflagged": {"texture": f"textures/ui/jjk_dots_{name}", **way}},
            {"node": panel((NODE, NODE), [*plate(NODE, 20), {"words@jjk_book.lit_words": words}, {"words_dim@jjk_book.dim_words": words}, tap(round=NODE)],
                           offset=[x, y], **at("top_left", "center"), layer=2)},
        ]))
    return [*title(), {"stage": places(("100%", "100%"), out)}, {"next@jjk_book.caption": {}}]


def cells(columns, rows, side, icon):
    """Buttons with a name and, from the button after them, a short note beside each."""
    w, h, out = WIDE // columns, HIGH // rows, []
    x, y, width = side + 6, (h - 28) // 2, w - side - 7
    for i in range(columns * rows):
        spot = (w * (i % columns), h * (i // columns))
        name = {"size": [width, "default"], "offset": [x, y + 10], **at("top_left", "bottom_left")}  # a long one takes a second line above the first
        out += [
            place(OWN + 2 * i, (w, h), spot, [{"button": panel((side, side), plate(side, icon), **at("left_middle"), offset=[1, 0], layer=1)},
                                              {"name@jjk_book.lit_words": name}, {"name_dim@jjk_book.dim_words": name}, tap((w - 2, h - 2))]),
            place(OWN + 2 * i + 1, (w, h), spot, [note(width, (x, y + 12))]),
        ]
    return places(("100%", "100%"), out)


def single(columns, rows, side, icon, dim_scale=SMALL, lit_scale=1.0, lit_width=None):
    """Buttons with a name beside each, in the middle of its height. lit_width: a long name takes two lines before it comes near the next button."""
    w, h, out = WIDE // columns, HIGH // rows, []
    for i in range(columns * rows):
        name = {"size": [w - side - 6, "default"], "offset": [side + 5, 0], **at("left_middle")}
        out.append(place(OWN + i, (w, h), (w * (i % columns), h * (i // columns)), [
            {"button": panel((side, side), plate(side, icon), **at("left_middle"), offset=[1, 0], layer=1)},
            {"name@jjk_book.lit_words": {**name, "font_scale_factor": lit_scale, "size": [lit_width or name["size"][0], "default"]}}, {"name_dim@jjk_book.dim_words": {**name, "font_scale_factor": dim_scale}},
            tap((w - 2, max(28, h - 2))),
        ]))
    return places(("100%", "100%"), out)


def spirits():
    """One row for every grade. One or two curses in it have their names beside them; when there are more, the portraits stand close together."""
    out, h, first = [], HIGH // TALL, 42
    for row in range(TALL):
        out.append(place(OWN + row, (first - 2, h), (0, h * row), [{"grade@jjk_book.words": {"color": GOLD_T, "font_scale_factor": SMALL, "size": ["100%", "default"], **at("left_middle"), "offset": [2, 0]}}]))
        for i in range(TALL):
            index, face = OWN + TALL + TALL * row + i, [{"face": panel((h, h), plate(h, 24), **at("left_middle"), layer=1)}]
            next(iter(face[0].values()))["controls"][1] = {"icon@jjk_book.icon": {"size": [24, 24], "layer": 2, "bilinear": True}}
            wide, close = {"$flag": FLAG["wide"], "size": [100, h]}, {"$flag": FLAG["wide"], "size": [40, h]}
            looks = [{"close@jjk_book.without": {**close, **at("left_middle"), "controls": [*face, tap((h, h), h)]}}]
            if i < 2:
                looks[0]["close@jjk_book.without"]["offset"] = [0, 0]
                looks.append({"wide@jjk_book.with": {**wide, "offset": [60 * i, 0], **at("left_middle"), "controls": [
                    *face, {"words@jjk_book.small": {"size": [100 - h - 4, "default"], "offset": [h + 3, 0], **at("left_middle")}}, tap((98, h))]}})
            out.append(place(index, (40, h), (first + 40 * i, h * row), looks))
    return places(("100%", "100%"), out)


def cards(x):
    """Who you are: a card for every technique in two columns, a line over them, and the last place for chance. x: from the left edge of the window."""
    w, h, out, many = 119, 38, [], 5
    spot = lambda i: (i % 2 * (w + 4), 15 + i // 2 * (h + 4))
    for i in range(many):
        out += [
            place(OWN + 2 * i, (w, h), spot(i), [
                {"card": img("jjk_card_next", layer=1)}, {"card_lit@jjk_book.flagged": {"texture": "textures/ui/jjk_card_lit", "layer": 1}},
                {"crest@jjk_book.icon": {"size": [26, 26], "offset": [3, 0], **at("left_middle")}},
                {"name@jjk_book.words": {"size": [w - 33, "default"], "font_scale_factor": SMALL, "offset": [32, 5], **at("top_left")}}, tap()]),
            place(OWN + 2 * i + 1, (w, h), spot(i), [{"note@jjk_book.small": {"size": [w - 33, "default"], "offset": [32, 17], **at("top_left")}}]),
        ]
    out.append(place(OWN + 2 * many, (w, h), spot(many), [{"box": img("jjk_button", layer=1)}, {"words@jjk_book.words": {"text_alignment": "center", "size": ["100% - 6px", "default"]}}, tap()]))
    return [{"about": {"type": "label", "text": "#form_text", "color": DIM_T, "font_scale_factor": SMALL, "text_alignment": "center", "size": ["100%", "default"], "offset": [0, 0], **at("top_left"), "layer": 4}},
            {"cards": places(("100%", "100%"), out)}]


def text(size, offset, **where):
    """The game's own scrolling text, set up like the one in its ordinary form."""
    return {"text@common.scrolling_panel": {
        "size": list(size), "offset": list(offset), **where, "$show_background": False, "$scrolling_content": "jjk_book.page_text",
        "$scroll_box_visible_touch": True, "$scroll_size": [5, "100% - 4px"], "$scrolling_pane_size": ["100% - 4px", "100% - 2px"], "$scrolling_pane_offset": [1, 0], "$scroll_bar_right_padding_size": [0, 0],
    }}


def detail():
    """One thing in full: its picture on the left, the text on the right. Portraits in a frame, everything else on a large button."""
    size = 76
    who = [{"column": {"type": "stack_panel", "orientation": "vertical", "size": ["100%", "100%c"], **at("top_left"), "controls": [
        {"frame": panel((size, size), [
            {"portrait@jjk_book.with": {"$flag": FLAG["lit"], "controls": [
                {"box": img("jjk_card_next", layer=1)}, {"window": flat("jjk_window", (size - 8, size - 8), layer=2)}, {"picture@jjk_book.icon": {"size": [size - 8, size - 8]}}]}},
            {"thing@jjk_book.without": {"$flag": FLAG["lit"], "controls": plate(size, 48, True)}},
        ])},
        {"gap": {"type": "panel", "size": ["100%", 4]}},
        {"words@jjk_book.small": {"text_alignment": "center"}},
    ]}}]
    return [*title(True), {"places": places((size, "100%"), [place(OWN, ("100%", "100%"), (0, 0), who)], **at("top_left"))}, text((WIDE - size - 8, HIGH), (size + 8, 0), **at("top_left"))]


def talk():
    """Low on the screen: who speaks, the words, the answers. As many answers as there are, so these come from the game's own factory."""
    def face(name):
        return img(f"jjk_{name}", (96, 96), layer=2, bindings=[{"binding_name": TITLE}, shown(has(TITLE, q(SKIN[name])))])
    return {
        "type": "panel", "size": ["80%", 120], "min_size": [300, 120], "max_size": [440, 120], "offset": [0, -8], **at("bottom_middle"),
        "bindings": [{"binding_name": TITLE}, shown(f"(not {lacks(TITLE, q(SKIN['talk_masked']), q(SKIN['talk_bare']))})")],
        "controls": [
            {"box": img("jjk_talk", layer=1)},
            {"face": panel((100, 100), [{"frame": img("jjk_card_next")}, {"window": flat("jjk_window", (96, 96), layer=1)}, {"masked": face("talk_masked")}, {"bare": face("talk_bare")}], offset=[11, 0], **at("left_middle"), layer=2)},
            {"rest": panel(("100% - 132px", "100% - 16px"), [
                {"left": panel(("46%", "100%"), [
                    {"title": {"type": "label", "text": TITLE, "bindings": [{"binding_name": TITLE}], "color": DIM_T, "font_scale_factor": SMALL, "size": ["100%", "default"], "offset": [0, 10], **at("top_left")}},
                    {"words": {"type": "label", "text": "#form_text", "color": CREAM_T, "size": ["100%", "default"], "offset": [0, 26], **at("top_left")}},
                ], **at("left_middle"))},
                {"right": panel(("52%", "100%"), [{"answers@jjk_book.answers": {}}], **at("right_middle"))},
            ], offset=[-14, 0], **at("right_middle"), layer=3)},
            # On a phone nothing else closes a form. It stands on the panel's edge, away from the answers.
            {"leave": panel((28, 26), [{"box": img("jjk_button")}, {"close@jjk_book.close": {"size": ["100%", "100%"]}}], offset=[0, -27], **at("top_right"), layer=2)},
        ],
    }


def leaf(name, controls, x=LEFT):
    return {f"{name}@jjk_book.leaf": {"$mark": PAGE[name], "offset": [x, TOP], "controls": controls}}


def closing(press, size, plate_under=False):
    """The way out. The game itself closes the form, so it works whatever our scripts do."""
    cross_ = [*([{"plate": img("jjk_oct", (22, 22), bilinear=True)}, {"rim": img("jjk_oct_dim", (22, 22), bilinear=True, layer=2)}] if plate_under else []), {"cross": img("jjk_close", (12, 12) if plate_under else (16, 16), layer=3)}]
    box = img(press, *([(22, 22)] if plate_under else []), layer=4, **({"bilinear": True} if plate_under else {}))
    return {"$pressed_button_name": "button.menu_exit", "size": list(size), "layer": 8, "controls": [
        {"default": panel(("100%", "100%"), cross_)}, {"hover": panel(("100%", "100%"), [*cross_, {"box": {**box, "alpha": 0.6}}])}, {"pressed": panel(("100%", "100%"), [*cross_, {"box": box}])},
    ]}


def frame_of_book():
    """The same on every page: the ground, the rail with the grade and the five tabs, the way back and the way out."""
    tabs = [place(0, (39, WINDOW[1] - 9), (4, 5), [{"shade": flat("jjk_ink", ("100%", "100%"), alpha=0.5)}, {"line": flat("jjk_bronze", (1, "100%"), **at("right_middle"), layer=1)}], name="strip")]
    for i in range(5):  # the sign of a technique leaves room around it, so it is shown larger
        tabs.append(place(i, (30, STEP), (RAIL, 8 + STEP * (i + 1)), [*plate(NODE, 26 if i == 0 else 20), tap(round=NODE)], layer=2))
    return [
        {"ground": img("jjk_talk", layer=1)},
        {"rail": places(("100%", "100%"), [
            *tabs, place(GRADE, (30, STEP), (RAIL, 8), [{"icon@jjk_book.icon": {"size": [32, 32]}}, tap(round=NODE)], layer=2),
            place(BACK, (28, 28), (LEFT - 3, 6), [{"plate": img("jjk_oct", (22, 22), bilinear=True, layer=1)}, {"rim": img("jjk_oct_dim", (22, 22), bilinear=True, layer=2)}, {"arrow": img("jjk_back", (12, 12), layer=3)}, tap(round=22)], layer=2),
        ], layer=2)},
        {"close@jjk_book.shut": {}},
    ]


def book():
    nothing = {"type": "panel"}
    lit, nxt, by_flag = q(FLAG["lit"]), q(FLAG["next"]), [collection(WORDS)]
    parts = {
        "namespace": "jjk_book",
        # ---- small parts
        "slot": {"type": "panel", "bindings": [*by_flag, shown(lacks(WORDS, q(FLAG["empty"])))]},
        "flagged": {"type": "image", "$flag|default": FLAG["lit"], "size": ["100%", "100%"], "bindings": [*by_flag, shown(has(WORDS, "$flag"))]},
        "unflagged": {"type": "image", "$flag|default": FLAG["lit"], "size": ["100%", "100%"], "bindings": [*by_flag, shown(lacks(WORDS, "$flag"))]},
        "neither": {"type": "image", "size": ["100%", "100%"], "bindings": [*by_flag, shown(lacks(WORDS, lit, nxt))]},
        "with": {"type": "panel", "$flag|default": FLAG["lit"], "size": ["100%", "100%"], "bindings": [*by_flag, shown(has(WORDS, "$flag"))]},
        "without": {"type": "panel", "$flag|default": FLAG["lit"], "size": ["100%", "100%"], "bindings": [*by_flag, shown(lacks(WORDS, "$flag"))]},
        "icon": {"type": "image", "layer": 3, "bindings": [
            collection("#form_button_texture", binding_name_override="#texture"),
            collection("#form_button_texture_file_system", binding_name_override="#texture_file_system"),
            shown("(not ((#texture = '') or (#texture = 'loading')))"),
        ]},
        "words": {"type": "label", "text": WORDS, "color": CREAM_T, "size": ["100%", "default"], "layer": 4, "bindings": by_flag},
        "small@jjk_book.words": {"font_scale_factor": SMALL, "color": DIM_T},
        "lit_words@jjk_book.words": {"bindings": [*by_flag, shown(has(WORDS, lit))]},
        "dim_words@jjk_book.words": {"color": DIM_T, "bindings": [*by_flag, shown(lacks(WORDS, lit))]},
        "touch": {"type": "image", "texture": "$press", "size": "$press_size"},
        "tap@common.button": {
            "$pressed_button_name": "button.form_button_click", "$press|default": "textures/ui/jjk_press", "$press_size|default": ["100%", "100%"],
            "size": ["100%", "100%"], "layer": 8, "bindings": [{"binding_type": "collection_details", "binding_collection_name": "form_buttons"}],
            "controls": [{"default": nothing}, {"hover@jjk_book.touch": {"alpha": 0.6}}, {"pressed@jjk_book.touch": {}}],
        },
        "close@common.button": closing("jjk_press", (32, 28)) | at("right_middle"),
        "shut@common.button": closing("jjk_oct_press", (28, 28), True) | at("top_right") | {"offset": [-6, 6]},
        "caption": {"type": "label", "text": "#form_text", "color": CREAM_T, "font_scale_factor": SMALL, "text_alignment": "center", "size": ["100%", "default"], "layer": 4, **at("bottom_middle")},
        "page_text": {"type": "stack_panel", "size": ["100% - 6px", "100%c"], "orientation": "vertical", **at("top_left"), "controls": [
            {"holder": panel(("100%", "100%c"), [{"words": {"type": "label", "text": "#form_text", "color": CREAM_T, "size": ["100%", "default"], "offset": [0, 1], **at("top_left")}}])},
            {"end": {"type": "panel", "size": ["100%", 6]}},
        ]},
        # ---- the pages: all of them are there, the mark in the title shows one
        "leaf": {"type": "panel", "$mark|default": PAGE["tree"], "size": [WIDE, HIGH], **at("top_left"), "bindings": [{"binding_name": TITLE}, shown(has(TITLE, "$mark"))]},
        **leaf("tree", tree()),
        **leaf("moves", [*title(), {"cells": cells(2, 3, 36, 24)}]),
        **leaf("sections", [*title(), {"cells": cells(2, 2, 40, 26)}]),
        **leaf("settings", [*title(), {"cells": cells(1, 3, 40, 26)}]),
        **leaf("tools", [*title(True), {"cells": cells(1, 3, 40, 28)}]),
        **leaf("spirits", [*title(True), {"rows": spirits()}, {"count": {"type": "label", "text": "#form_text", "color": DIM_T, "font_scale_factor": SMALL, "text_alignment": "right", "size": [88, "default"], "offset": [-26, -21], **at("top_right"), "layer": 4}}]),
        **leaf("people", [*title(True), {"cells": single(2, 5, 29, 20, lit_width=80)}, {"about@jjk_book.caption": {"color": DIM_T}}]),
        **leaf("guide", [*title(), {"cells": single(3, 4, 30, 20, SMALL, SMALL)}]),
        **leaf("page", detail()),
        **leaf("topic", [*title(True), text((WIDE, HIGH), (0, 0), **at("top_left"))]),
        **leaf("choice", [*title(True), *cards(LEFT)]),
        **leaf("born", [*title(width=WIDE - 40, offset=[0, -24], text_alignment="center", **at("top_middle")), *cards((WINDOW[0] - WIDE) // 2)], (WINDOW[0] - WIDE) // 2),
        "book": {"type": "panel", "size": list(WINDOW), "bindings": [{"binding_name": TITLE}, shown(has(TITLE, q(SKIN["book"])))], "controls": [
            *frame_of_book(), *({f"{name}@jjk_book.{name}": {"layer": 3}} for name in PAGE),
        ]},
        # ---- somebody speaks
        "nothing": {"type": "panel", "size": [0, 0]},
        "answer": panel(("100%", 26), [
            {"box": img("jjk_button", ("100%", "100% - 2px"), layer=1)},
            {"words@jjk_book.words": {"font_scale_factor": SMALL, "text_alignment": "center", "size": ["100% - 8px", "default"]}},
            {"tap@jjk_book.tap": {"size": ["100%", "100% - 2px"]}},
        ]),
        "answers": {
            "type": "stack_panel", "orientation": "vertical", "size": ["100%", "100%c"], "collection_name": "form_buttons",
            "factory": {"name": "buttons", "control_ids": {"button": "@jjk_book.answer", "label": "@jjk_book.nothing", "header": "@jjk_book.nothing", "divider": "@jjk_book.nothing"}},
            "bindings": [{"binding_name": "#form_button_contents", "binding_name_override": "#collection_length"}],
        },
        "talk": talk(),
        "look": panel(("100%", "100%"), [{"book@jjk_book.book": {}}, {"talk@jjk_book.talk": {}}], layer=4),
    }
    return parts


def hook():
    """Everything we change in the game's own file."""
    def add(array, *value):
        return [{"array_name": array, "operation": "insert_back", "value": list(value)}]
    return {
        "namespace": "server_form",
        "main_screen_content": {
            "size": ["100%", "100%"],  # was 0 by 0: the game's own forms stand in its middle with a size of their own, ours fills it
            "modifications": add("controls", {"jjk_form_factory": {
                "type": "panel", "size": ["100%", "100%"], "factory": {"name": "server_form_factory", "control_ids": {"long_form": "@jjk_book.look"}},
            }}),
        },
        "long_form": {"modifications": add("bindings", {"binding_name": TITLE}, shown(lacks(TITLE, *map(q, SKIN.values()))))},
    }


def main():
    pictures()
    write(RP / "ui" / "_ui_defs.json", {"ui_defs": ["ui/jjk_book.json", "ui/jjk_hud.json"]})
    write(RP / "ui" / "server_form.json", hook())
    write(RP / "ui" / "jjk_book.json", book())
    size = sum(f.stat().st_size for f in OUT.glob("*.png"))
    print(f"{len(list(OUT.glob('*.png')))} pictures, {size / 1024:.0f} KB; {(RP / 'ui' / 'jjk_book.json').stat().st_size / 1024:.0f} KB of screens")


if __name__ == "__main__":
    main()

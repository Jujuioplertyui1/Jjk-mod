#!/usr/bin/env python3
"""Our own look for the Handbook, and for somebody who speaks to you: the screens in JJK_RP/ui and their pictures in textures/ui.

    python3 dev/tools/make_ui.py                    writes everything (the portraits come from make_portraits.py)
    node dev/tools/preview_ui.mjs                   draws the pages from those files and checks them

server_form.json holds only the hook: a second panel for forms whose title starts with one of our marks, and one binding that hides the
game's own list for them. If something here is wrong, the game's own forms stay as they are. Everything else is in jjk_book.json.
Every button of a page has a fixed place, picked by `collection_index`; the scripts always send the same number (SLOTS in handbook.js).
The marks are read from the scripts, so each is written down once. One pixel of a picture is one pixel of the menu, unless noted.
"""
import json
import math
import random
import re
from pathlib import Path

from PIL import Image

from make_ui_art import BRONZE, BROWN, CREAM, GOLD, GOLD_HI, GOLD_LO, NONE, glyph_cells, rgb

ROOT = Path(__file__).resolve().parents[2]
RP, SCRIPTS = ROOT / "JJK_RP", ROOT / "JJK_BP" / "scripts"
OUT = RP / "textures" / "ui"

INK, CARD, CARD_DIM, RAISED, BRONZE_LO = rgb("15100C"), rgb("2A2019"), rgb("221A14"), rgb("3A2C20"), rgb("4A3927")
GRADES = re.findall(r'\{ id: "(\w+)", xp:', (SCRIPTS / "config.js").read_text())


def marks(file, name):
    body = re.search(rf"export const {name} = \{{(.*?)\}};", (SCRIPTS / file).read_text(), re.S)[1]
    return dict(re.findall(r'(\w+): "((?:§\w)+)"', body))


SKIN, PAGE, FLAG = marks("forms.js", "SKIN"), marks("handbook.js", "PAGE"), marks("handbook.js", "FLAG")

# ================================================================ where things stand on the tree, in percent of its stage

EMBLEM = (40, 50)
OWN = [(57, 50), (66.1, 31), (75.2, 69), (84.3, 31), (93.4, 69)]  # the crest, then four moves; the last one is the big one
COLUMNS = (24.4, 19.2, 14, 8.8, 3.6)
OTHERS = [[(x, y) for x, y in zip(COLUMNS, rows)] for rows in ((31, 11, 31, 11, 31), (69, 89, 69, 89, 69))]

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


def edge(shape, r):
    """How far inside the outline a point lies, for the three shapes of the tree."""
    k = math.sqrt(3) / 2
    return {
        "node": lambda x, y: r - math.hypot(x, y),
        "gem": lambda x, y: (r - abs(x) - abs(y)) / math.sqrt(2),
        "hex": lambda x, y: min(r * k - abs(x), r * k - (abs(x) / 2 + abs(y) * k)),
    }[shape]


def plate(n, shape, r, state):
    inside = edge(shape, r)

    def colour(x, y):
        dx, dy = x - (n - 1) / 2, y - (n - 1) / 2
        d = inside(dx, dy)
        if d < 0:
            return None
        if state == "lit":
            if d < 2:
                return GOLD_HI if dx + dy < -r * 0.75 else GOLD_LO if dx + dy > r * 0.75 else GOLD
            return INK if d < 3 else CARD
        if state == "next":  # broken, but bright: one step away
            if d < 2:
                return GOLD if int((math.degrees(math.atan2(dy, dx)) + 360 + 11.25) // 22.5) % 2 == 0 else BRONZE_LO
            return CARD_DIM
        return BRONZE if d < 1 else CARD_DIM
    return drawn(n, n, colour)


def highlight(n, shape, r):
    """Under a finger: the shape lights up."""
    inside = edge(shape, r)
    glow = GOLD_HI[:3]
    return drawn(n, n, lambda x, y: next((c for d in [inside(x - (n - 1) / 2, y - (n - 1) / 2)] for c in [None if d < 0 else (*glow, 255) if d < 1 else (*glow, 60)]), None))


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


def way(rising, lit):
    """One stretch of a path, corner to corner. Open: a line. Not yet: dots. The game stretches it to the right slope."""
    w, h = 32, 64

    def colour(x, y):
        t = (h - 1 - y if rising else y) / (h - 1)
        off = abs(x - t * (w - 1))
        if lit:
            return GOLD if off < 0.8 else GOLD_LO if off < 1.5 else None
        return BRONZE if off < 1.1 and y % 8 in (3, 4) else None
    return drawn(w, h, colour)


def other_ways():
    """The dotted paths of the two techniques that are not taken, for the whole stage. Stretched, so its dots are small."""
    im = Image.new("RGBA", (256, 128), NONE)
    for branch in OTHERS:
        points = [EMBLEM, *branch]
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            ax, bx, ay, by = ax * 2.56, bx * 2.56, ay * 1.28, by * 1.28
            steps = round(math.hypot(bx - ax, by - ay) / 4)
            for i in range(1, steps):
                im.putpixel((round(ax + (bx - ax) * i / steps), round(ay + (by - ay) * i / steps)), BRONZE)
    return im


def sky():
    """The page: dark brown, with a few faint stars and the lines between them. Stretched over the screen."""
    rng = random.Random(11)
    im = Image.new("RGBA", (256, 128), BROWN)
    stars = []
    while len(stars) < 46:
        p = (rng.randrange(4, 252), rng.randrange(4, 124))
        if all(math.dist(p, q) > 15 for q in stars):
            stars.append(p)
    for a in stars[:22]:
        b = min((q for q in stars if q != a), key=lambda q: math.dist(a, q))
        steps = int(math.dist(a, b))
        for i in range(3, steps - 2, 2):
            im.putpixel((round(a[0] + (b[0] - a[0]) * i / steps), round(a[1] + (b[1] - a[1]) * i / steps)), blend(BROWN, BRONZE, 0.22))
    for i, p in enumerate(stars):
        im.putpixel(p, blend(BROWN, BRONZE, 0.75 if i % 4 == 0 else 0.45))
    return im


def window():
    """What a portrait stands in front of: a dim light in a dark room."""
    return drawn(64, 64, lambda x, y: blend(INK, rgb("4A3726"), round(max(0, 1 - math.hypot((x - 28) / 36, (y - 28) / 40)) ** 1.2 * 10) / 10))


def cross():
    return drawn(16, 16, lambda x, y: CREAM if 3 <= x <= 12 and 3 <= y <= 12 and (abs(x - y) < 2 or abs(x + y - 15) < 2) else None)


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


def topic_icon(rows):
    rows = rows.strip("\n").split("\n")
    top, colours = (16 - len(rows)) // 2, {"#": GOLD, "+": GOLD_LO, "o": GOLD_HI}
    small = drawn(16, 16, lambda x, y: colours.get(rows[y - top][x]) if top <= y < top + len(rows) else None)
    return small.resize((32, 32), Image.NEAREST)


def pictures():
    OUT.mkdir(parents=True, exist_ok=True)
    save(Image.new("RGBA", (16, 16), BROWN), "jjk_fill")
    save(Image.new("RGBA", (4, 4), BRONZE_LO), "jjk_bronze")
    save(Image.new("RGBA", (4, 4), GOLD), "jjk_gold")
    save(sky(), "jjk_sky")
    save(border(32, 3), "jjk_border", 10)
    save(border(32, 3, (*BROWN[:3], 240)), "jjk_talk", 10)
    save(frame(16, GOLD_LO, CARD, GOLD_HI), "jjk_card_lit", 5)
    save(frame(16, BRONZE, CARD), "jjk_card_next", 5)
    save(frame(16, BRONZE_LO, CARD_DIM), "jjk_card_dim", 5)
    save(frame(16, BRONZE, RAISED, top=BRONZE), "jjk_button", 5)
    save(frame(16, GOLD_LO, GOLD, top=GOLD_HI), "jjk_button_gold", 5)
    save(frame(16, GOLD_HI, (*GOLD_HI[:3], 46)), "jjk_press", 5)
    save(window(), "jjk_window")
    save(cross(), "jjk_close")
    for state in ("lit", "next", "dim"):
        save(plate(32, "node", 15.6, state), f"jjk_node_{state}")
        save(plate(64, "gem", 23, state), f"jjk_gem_{state}")
    save(plate(64, "hex", 21, "lit"), "jjk_hex_lit")
    for shape, r in (("node", 11.8), ("gem", 14.5), ("hex", 13)):
        save(plate(32, shape, r, "dim"), f"jjk_mini_{shape}")
    for shape, n, r in (("node", 32, 15.6), ("gem", 64, 23), ("hex", 64, 21), ("mini", 32, 12)):
        save(highlight(n, "node" if shape == "mini" else shape, r), f"jjk_press_{shape}")
    for lit in range(13):
        save(emblem(lit), f"jjk_ring_{lit}")
    cells = glyph_cells()
    for i, grade in enumerate(GRADES):  # the badge of the HUD, twice as large and in the middle: it stands inside the ring of beads
        badge = cells[0x30 + i].crop(cells[0x30 + i].getbbox())
        badge, im = badge.resize((badge.width * 2, badge.height * 2), Image.NEAREST), Image.new("RGBA", (32, 32), NONE)
        im.paste(badge, ((32 - badge.width) // 2, (32 - badge.height) // 2))
        save(im, f"jjk_grade_{grade}")
    for name, rising in (("up", True), ("down", False)):
        save(way(rising, True), f"jjk_way_{name}")
        save(way(rising, False), f"jjk_dots_{name}")
    save(other_ways(), "jjk_ways")
    for name, im in {"journal": journal_icon(), **{f"topic_{topic}": topic_icon(rows) for topic, rows in TOPICS.items()}}.items():
        im.save(RP / "textures" / "items" / f"jjk_ui_{name}.png", optimize=True)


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


def place(index, size, offset, controls, **more):
    return {f"place_{index}@jjk_book.slot": {"collection_index": index, "size": list(size), "offset": list(offset), **at("top_left"), **more, "controls": controls}}


def states(kind, canvas=None, layer=1):
    """The same frame three times: only the one that fits the button's flag shows."""
    size = {"size": [canvas, canvas]} if canvas else {}
    return [{f"{state}@jjk_book.flagged": {"texture": f"textures/ui/jjk_{kind}_{state}", "$flag": FLAG[state], "layer": layer, **size}} for state in ("dim", "next", "lit")]


def tap(press="jjk_press", canvas=None, box=None):
    """What a finger hits: all of its panel, or a box of so many pixels in the middle. The highlight's picture may be larger."""
    return {"tap@jjk_book.tap": {
        **({"$press": f"textures/ui/{press}"} if press != "jjk_press" else {}),
        **({"$press_size": [canvas, canvas]} if canvas else {}), **({"size": [box, box]} if box else {}),
    }}


def tree():
    out = [{"ways": flat("jjk_ways", layer=1)}]
    (ex, ey), crest = EMBLEM, OWN[0]
    out.append({"start": flat("jjk_gold", (pct(crest[0] - ex), 2), layer=1, offset=[pct(ex), pct(ey)], **at("top_left", "left_middle"))})
    # The emblem: twelve beads around the grade. The picture in its middle is the badge from the corner of the page (button 4).
    out.append(place(5, (64, 64), (pct(ex), pct(ey)), [
        {"ring@jjk_book.icon": {"size": [64, 64], "layer": 2}},
        {"words@jjk_book.words": {"font_scale_factor": SMALL, "text_alignment": "center", "size": [84, "default"], "offset": [0, 34], **at("center", "top_middle")}},
        tap("jjk_press_node", 64, 48),
    ], **at("top_left", "center")))
    out.append(place(4, (32, 32), (pct(ex), pct(ey)), [{"grade@jjk_book.icon": {"size": [32, 32], "layer": 4}}], **at("top_left", "center")))
    # The player's own branch.
    x, y = crest
    out.append(place(6, (36, 36), (pct(x), pct(y)), [
        {"plate": img("jjk_hex_lit", (64, 64), layer=2)},
        {"icon@jjk_book.icon": {"size": [26, 26], "layer": 3}},
        {"words@jjk_book.words": {"font_scale_factor": SMALL, "text_alignment": "center", "color": GOLD_T, "size": [72, "default"], "offset": [0, 21], **at("center", "top_middle")}},
        tap("jjk_press_hex", 64),
    ], **at("top_left", "center")))
    for i in range(1, 5):
        (ax, ay), (x, y) = OWN[i - 1], OWN[i]
        big, rising = i == 4, y < ay
        box, name = (40, "gem") if big else (32, "node")
        slope = "up" if rising else "down"
        where = {"size": [pct(x - ax), pct(abs(y - ay))], "offset": [pct(ax), pct(min(ay, y))], **at("top_left"), "layer": 1, "keep_ratio": False}
        words = {"font_scale_factor": SMALL, "text_alignment": "center", "offset": [0, -2 if rising else 5 if big else 2], **(at("top_middle", "bottom_middle") if rising else at("bottom_middle", "top_middle"))}
        out.append(place(6 + i, ("100%", "100%"), (0, 0), [
            {"open@jjk_book.flagged": {"texture": f"textures/ui/jjk_way_{slope}", **where}},
            {"closed@jjk_book.unflagged": {"texture": f"textures/ui/jjk_dots_{slope}", **where}},
            {"node": panel(("19%", box), [
                *states(name, 64 if big else 32),
                {"icon@jjk_book.icon": {"size": [22, 22] if big else [20, 20], "layer": 3}},
                {"words@jjk_book.lit_words": words},
                {"words_dim@jjk_book.dim_words": words},
                tap(f"jjk_press_{name}", 64 if big else 32, box),
            ], offset=[pct(x), pct(y)], **at("top_left", "center"), layer=2)},
        ]))
    # The other two techniques: small, dim, the name between them.
    for b, branch in enumerate(OTHERS):
        for i, (x, y) in enumerate(branch):
            shape = "hex" if i == 0 else "gem" if i == 4 else "node"
            words = {"text_alignment": "right", "size": [80, "default"], "offset": [12, 14 if b == 0 else -14], **at("center", "top_right" if b == 0 else "bottom_right")}
            out.append(place(11 + 5 * b + i, (28, 28), (pct(x), pct(y)), [
                {"plate": img(f"jjk_mini_{shape}", (32, 32), layer=2)},
                {"icon@jjk_book.icon": {"size": [16, 16], "layer": 3, "alpha": 0.6}},
                *([{"words@jjk_book.small": words}] if i == 0 else []),
                tap("jjk_press_mini", 32),
            ], **at("top_left", "center")))
    return [{"stage": places(("100%", "100% - 14px"), out, **at("top_middle"))}, {"next@jjk_book.caption": {}}]


def moves():
    out = []
    for i in range(4):
        size, offset, first = ("50%", "50%"), (pct(50 * (i % 2)), pct(50 * (i // 2))), 5 + 4 * i
        inner = {"font_scale_factor": SMALL, "size": ["100% - 24px", "default"]}
        out += [
            place(first, size, offset, [{"card": panel(("100% - 8px", "100% - 8px"), [
                *states("card"),
                {"disc": panel((32, 32), [*states("node", 32), {"icon@jjk_book.icon": {"size": [20, 20], "layer": 3}}], offset=[8, 7], **at("top_left"), layer=2)},
                {"name@jjk_book.words": {"size": ["100% - 56px", "default"], "offset": [48, 7], **at("top_left")}},
                tap(),
            ])}]),
            place(first + 1, size, offset, [{"price@jjk_book.small": {"size": ["100% - 60px", "default"], "offset": [52, 22], **at("top_left")}}]),
            place(first + 2, size, offset, [{"what@jjk_book.words": {**inner, "offset": [12, 48], **at("top_left")}}]),
            place(first + 3, size, offset, [{"how@jjk_book.small": {**inner, "offset": [12, -11], **at("bottom_left")}}]),
        ]
    return [{"cards": places(("100%", "100%"), out)}]


def journal():
    out = []
    for i in range(6):
        size, offset, first = ("33.3333%", "50%"), (pct(round(100 / 3 * (i % 3), 4)), pct(50 * (i // 3))), 5 + 3 * i
        out += [
            place(first, size, offset, [{"card": panel(("100% - 8px", "100% - 8px"), [
                *states("card"),
                {"window": flat("jjk_window", ("100% - 8px", "100% - 27px"), offset=[0, 4], **at("top_middle"), layer=2)},
                {"portrait@jjk_book.icon": {"size": ["100%y", "100% - 27px"], "offset": [0, 4], **at("top_middle"), "layer": 3}},
                {"name@jjk_book.words": {"font_scale_factor": SMALL, "text_alignment": "center", "size": ["100% - 2px", "default"], "offset": [0, -12], **at("bottom_middle")}},
                tap(),
            ])}]),
            place(first + 1, size, offset, [{"note@jjk_book.small": {"text_alignment": "center", "size": ["100% - 10px", "default"], "offset": [0, -7], **at("bottom_middle")}}]),
            place(first + 2, size, offset, [{"grade@jjk_book.words": {"font_scale_factor": 1.6, "size": [20, "default"], "offset": [11, 9], **at("top_left")}}]),
        ]
    return [{"cards": places(("100%", "100% - 14px"), out, **at("top_middle"))}, {"progress@jjk_book.caption": {}}]


def guide():
    out = []
    for i in range(12):
        out.append(place(5 + i, ("33.3333%", "25%"), (pct(round(100 / 3 * (i % 3), 4)), pct(25 * (i // 3))), [{"card": panel(("100% - 6px", "100% - 6px"), [
            {"box": img("jjk_card_next", layer=1)},
            {"name@jjk_book.words": {"size": ["100% - 32px", "default"], "offset": [9, 0], **at("left_middle")}},
            {"icon@jjk_book.icon": {"size": [16, 16], "offset": [-7, 0], **at("right_middle")}},
            tap(),
        ])}]))
    return [{"topics": places(("100%", "100% - 20px"), out, **at("top_middle"))}, {"about@jjk_book.caption": {"font_scale_factor": SMALL}}]


def text(size, offset, **where):
    """The game's own scrolling text, set up like the one in its ordinary form."""
    return {"text@common.scrolling_panel": {
        "size": list(size), "offset": list(offset), **where, "$show_background": False, "$scrolling_content": "jjk_book.page_text",
        "$scroll_size": [5, "100% - 4px"], "$scrolling_pane_size": ["100% - 4px", "100% - 2px"], "$scrolling_pane_offset": [1, 0], "$scroll_bar_right_padding_size": [0, 0],
    }}


def heading(width, **where):
    return [
        {"title": {"type": "label", "text": TITLE, "bindings": [{"binding_name": TITLE}], "color": GOLD_T, "font_scale_factor": 1.3, "size": [width, "default"], "offset": [1, 2], "layer": 4, **where}},
        {"line": flat("jjk_bronze", (width, 1), offset=[0, 18], layer=1, **where)},
    ]


def button(look, colour):
    return [{"box": img(look, layer=1)}, {"words@jjk_book.words": {"text_alignment": "center", "color": colour, "size": ["100% - 6px", "default"]}}, tap()]


def detail():
    """One thing in full: a big picture on the left, its text on the right, the buttons under it."""
    who = [{"column": {"type": "stack_panel", "orientation": "vertical", "size": ["100%", "100%c"], **at("top_left"), "controls": [
        {"frame": panel(("100%", "100%x"), [
            {"box": img("jjk_card_next", layer=1)},
            {"window": flat("jjk_window", ("100% - 8px", "100% - 8px"), layer=2)},
            {"portrait@jjk_book.only_lit": panel(("100% - 8px", "100% - 8px"), [{"picture@jjk_book.icon": {"size": ["100%", "100%"]}}], layer=2)},
            {"small@jjk_book.not_lit": panel((96, 96), [{"picture@jjk_book.icon": {"size": ["100%", "100%"]}}], layer=2)},
        ])},
        {"gap": {"type": "panel", "size": ["100%", 4]}},
        {"words@jjk_book.small": {"text_alignment": "center"}},
    ]}}]
    for part in who[0]["column"]["controls"][0]["frame"]["controls"][2:]:
        next(iter(part.values())).pop("type")
    return [
        {"places": places(("100%", "100%"), [
            place(5, ("36%", "100%"), (0, 0), who),
            place(6, ("39%", 28), (0, 0), button("jjk_button_gold", DARK_T), **at("bottom_right")),
            place(7, ("19%", 28), ("41%", 0), button("jjk_button", CREAM_T), **at("bottom_left")),
        ])},
        {"page": panel(("59%", "100% - 32px"), [*heading("100%", **at("top_left")), text(("100%", "100% - 22px"), (0, 22), **at("top_left"))], **at("top_right"))},
    ]


def topic():
    return [
        {"places": places(("76%", "100%"), [place(7, ("30%", 28), (0, 0), button("jjk_button", CREAM_T), **at("bottom_left"))])},
        {"page": panel(("76%", "100% - 32px"), [*heading("100%", **at("top_left")), text(("100%", "100% - 22px"), (0, 22), **at("top_left"))], **at("top_middle"))},
    ]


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


def leaf(name, controls):
    return {f"{name}@jjk_book.leaf": {"$mark": PAGE[name], "controls": controls}}


def book():
    nothing = {"type": "panel"}
    lit, by_flag = q(FLAG["lit"]), [collection(WORDS)]
    parts = {
        "namespace": "jjk_book",
        # ---- small parts
        "slot": {"type": "panel", "bindings": [*by_flag, shown(lacks(WORDS, q(FLAG["empty"])))]},
        "flagged": {"type": "image", "$flag|default": FLAG["lit"], "size": ["100%", "100%"], "bindings": [*by_flag, shown(has(WORDS, "$flag"))]},
        "unflagged": {"type": "image", "$flag|default": FLAG["lit"], "size": ["100%", "100%"], "bindings": [*by_flag, shown(lacks(WORDS, "$flag"))]},
        "only_lit": {"type": "panel", "bindings": [*by_flag, shown(has(WORDS, lit))]},
        "not_lit": {"type": "panel", "bindings": [*by_flag, shown(lacks(WORDS, lit))]},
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
        "caption": {"type": "label", "text": "#form_text", "color": CREAM_T, "text_alignment": "center", "size": ["100%", "default"], "layer": 4, **at("bottom_middle")},
        "page_text": {"type": "stack_panel", "size": ["100% - 4px", "100%c"], "orientation": "vertical", **at("top_left"), "controls": [
            {"holder": panel(("100%", "100%c"), [{"words": {"type": "label", "text": "#form_text", "color": CREAM_T, "size": ["100%", "default"], "offset": [0, 2], **at("top_left")}}])},
            {"end": {"type": "panel", "size": ["100%", 6]}},
        ]},
        # ---- the top of every page
        "tab@jjk_book.slot": {"size": ["25%", "100%"], **at("top_left"), "controls": [
            {"words@jjk_book.dim_words": {"text_alignment": "center"}},
            {"words_lit@jjk_book.lit_words": {"text_alignment": "center", "color": GOLD_T}},
            {"bar@jjk_book.flagged": {"texture": "textures/ui/jjk_gold", "keep_ratio": False, "size": ["100% - 12px", 2], "offset": [0, 2], **at("bottom_middle"), "layer": 2}},
            tap(),
        ]},
        "close@common.button": {"$pressed_button_name": "button.menu_exit", "size": [32, 28], **at("right_middle"), "layer": 8, "controls": [
            {"default": panel(("100%", "100%"), [{"cross": img("jjk_close", (16, 16))}])},
            {"hover": panel(("100%", "100%"), [{"cross": img("jjk_close", (16, 16))}, {"box": img("jjk_press", alpha=0.6)}])},
            {"pressed": panel(("100%", "100%"), [{"cross": img("jjk_close", (16, 16))}, {"box": img("jjk_press")}])},
        ]},
        "header": panel(("100%", 28), [
            {"line": flat("jjk_bronze", ("100%", 1), offset=[0, 1], **at("bottom_middle"), layer=1)},
            {"badge": places((32, 28), [place(4, ("100%", "100%"), (0, 0), [{"icon@jjk_book.icon": {"size": [24, 24]}}, tap()])], **at("left_middle"))},
            {"tabs": places(("100% - 72px", "100%"), [{f"tab_{i}@jjk_book.tab": {"collection_index": i, "offset": [pct(25 * i), 0]}} for i in range(4)])},
            {"close@jjk_book.close": {}},
        ], offset=[0, 5], **at("top_middle")),
        # ---- the pages: all of them are there, the mark in the title shows one
        "leaf": {"type": "panel", "$mark|default": PAGE["tree"], "size": ["100%", "100% - 45px"], "offset": [0, -9], **at("bottom_middle"),
                 "bindings": [{"binding_name": TITLE}, shown(has(TITLE, "$mark"))]},
        **leaf("tree", tree()), **leaf("moves", moves()), **leaf("journal", journal()), **leaf("guide", guide()), **leaf("page", detail()), **leaf("topic", topic()),
        "book": {"type": "panel", "size": ["100%", "100%"], "bindings": [{"binding_name": TITLE}, shown(has(TITLE, q(SKIN["book"])))], "controls": [
            {"ground": flat("jjk_fill", ("150%", "150%"))},  # wider than the screen: it also covers what lies outside the safe area
            {"sky": flat("jjk_sky", layer=1)},
            {"border": img("jjk_border", ("100% - 2px", "100% - 2px"), layer=2)},
            {"middle": panel(("80%", "100%"), [{"header@jjk_book.header": {}}, *({f"{name}@jjk_book.{name}": {}} for name in PAGE)], min_size=[300, 0], layer=3)},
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

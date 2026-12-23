#!/usr/bin/env python3
"""Draws every UI texture in the add-on. Deterministic: same code, same pixels.

    python3 dev/tools/make_ui_art.py            write textures + docs/preview/ui.png

Colours come from the colour script in dev/CONTRACT.md. The glyph cell map is mirrored in JJK_BP/scripts/ui.js.
The sheet is glyph_E2, not glyph_E1: a pack's glyph_E1.png replaces the vanilla sheet, blanking E100-E10D.
"""
import math
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RP, BP = os.path.join(ROOT, "JJK_RP"), os.path.join(ROOT, "JJK_BP")
ITEMS = os.path.join(RP, "textures", "items")


def rgb(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


# falloff -> core, five steps each
BLUE = [rgb(c) for c in ("12305E", "1C5F9E", "3FB8FF", "93DAFF", "E8FAFF")]
RED = [rgb(c) for c in ("5E1712", "A82A18", "FF5A36", "FFA57C", "FFF0E0")]
PURPLE = [rgb(c) for c in ("2C1152", "5E27A3", "A24BFF", "CB97FF", "F6E8FF")]
STILL = [rgb(c) for c in ("2A4450", "6F9BAA", "BFE6F2", "DDF3F9", "F8FDFF")]
GOLD, BROWN, BRONZE = rgb("F2C14E"), rgb("1E1712"), rgb("6B5236")
GOLD_HI, GOLD_LO = rgb("FFE9A8"), rgb("A8782A")
LEATHER, LEATHER_HI, LEATHER_LO = rgb("4A3222"), rgb("6A4A32"), rgb("33211A")
BLACK, CRIMSON = rgb("050308"), rgb("FF1232")
CREAM = rgb("F3E6C8")
NONE = (0, 0, 0, 0)


def canvas(n=32):
    return Image.new("RGBA", (n, n), NONE)


def outline(im, colour):
    """One-pixel dark edge so the shape holds on light backdrops."""
    src, out = im.load(), im.copy()
    dst = out.load()
    for y in range(im.height):
        for x in range(im.width):
            if src[x, y][3]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if 0 <= x + dx < im.width and 0 <= y + dy < im.height and src[x + dx, y + dy][3]:
                    dst[x, y] = colour
                    break
    return out


def shade(fn, n=32):
    """fn(dx, dy) in 32-px units from the centre -> colour or None."""
    im, k = canvas(n), 32 / n
    px = im.load()
    for y in range(n):
        for x in range(n):
            c = fn((x + 0.5) * k - 16, (y + 0.5) * k - 16)
            if c:
                px[x, y] = c
    return im


def orb(r, radius, ramp):
    """Bright core, saturated ring, dark falloff."""
    t = r / radius
    for limit, i in ((0.34, 4), (0.54, 3), (0.82, 2), (0.94, 1), (1.0, 0)):
        if t <= limit:
            return ramp[i]
    return None


# ---- item icons ----------------------------------------------------------------------------------------

def icon_blue(n=32):
    """Everything winds inward: thick arms that brighten as they reach the core."""
    def f(dx, dy):
        r = math.hypot(dx, dy)
        if r < 5.2:
            return orb(r, 6.6, BLUE)
        if r > 14.6:
            return None
        phase = (math.atan2(dy, dx) - 2.5 * math.log(r / 5)) % math.pi
        d = min(phase, math.pi - phase) * r
        width = 5.4 * (1 - ((r - 5) / 10) ** 2) + 0.4
        if d > width:
            return None
        if d > width * 0.74:
            return BLUE[1]
        return BLUE[3] if d < width * 0.3 and r < 11 else BLUE[2]
    return outline(shade(f, n), BLUE[0])


def icon_red(n=32):
    """Everything leaves: long and short spikes flung from a white-hot centre, with loose shards at the tips."""
    def f(dx, dy):
        r, a = math.hypot(dx, dy), math.atan2(dy, dx) + math.pi / 8
        step = math.tau / 8
        k = round(a / step)
        off = abs(a - k * step) * r
        reach = 14.8 if k % 2 == 1 else 10.8
        if r < 5.0:
            return orb(r, 6.4, RED)
        if r > reach:
            return None
        if 10.6 < r < 11.9:  # gap: the tips have already broken away
            return None
        w = 3.5 * (1 - (r / (reach + 1.4))) + (0.5 if r > 11.8 else 0)
        if off > w:
            return None
        return RED[3] if off < w * 0.42 and r < 8.5 else RED[2] if off < w * 0.8 else RED[1]
    return outline(shade(f, n), RED[0])


def icon_infinity(n=32):
    """The lemniscate held between two quiet arcs: nothing in it moves."""
    pts = []
    for i in range(720):
        t = math.tau * i / 720
        d = 1 + math.sin(t) ** 2
        pts.append((12.4 * math.cos(t) / d, 16.5 * math.sin(t) * math.cos(t) / d))

    def f(dx, dy):
        r = math.hypot(dx, dy)
        d = min(math.hypot(dx - x, dy - y) for x, y in pts)
        if d < 0.75:
            return STILL[4]
        if d < 1.6:
            return STILL[2]
        a = abs(math.degrees(math.atan2(dy, dx)))
        if 13.2 < r < 14.4 and 42 < a < 138:
            return STILL[1]
        return None
    return outline(shade(f, n), STILL[0])


def icon_purple(n=32):
    """Blue and Red pressed together; Hollow Purple is born in the overlap."""
    def f(dx, dy):
        a, b = math.hypot(dx + 6.3, dy - 4.2), math.hypot(dx - 6.3, dy + 4.2)
        c = math.hypot(dx, dy)
        if c < 6.9:
            return orb(c, 7.4, PURPLE)
        for d, ramp in ((a, BLUE), (b, RED)):
            if d < 8.2:
                return ramp[0] if d > 7.3 else ramp[1] if d > 5.9 else ramp[2]
        return None
    im = outline(shade(f, n), PURPLE[0])
    if n == 32:
        px = im.load()
        for x, y, c in ((7, 7, PURPLE[3]), (8, 8, PURPLE[2]), (24, 24, PURPLE[3]), (23, 23, PURPLE[2])):
            px[x, y] = c
    return im


def icon_handbook():
    im = canvas()
    d = ImageDraw.Draw(im)
    d.rectangle((6, 3, 26, 28), fill=LEATHER_LO)            # back cover
    d.rectangle((8, 24, 25, 26), fill=rgb("D9C9A0"))        # pages
    d.line((8, 25, 25, 25), fill=rgb("A8946A"))
    d.rectangle((6, 3, 25, 23), fill=LEATHER)               # front cover
    d.line((10, 3, 25, 3), fill=LEATHER_HI)
    d.rectangle((6, 3, 8, 27), fill=LEATHER_LO)             # spine
    for y in (6, 13, 20):
        d.line((6, y, 8, y), fill=GOLD_LO)
    d.rectangle((11, 5, 23, 21), outline=GOLD_LO)
    for x, y in ((11, 5), (23, 5), (11, 21), (23, 21)):     # corner pieces
        d.rectangle((x - (x > 17), y - (y > 13), x + (x < 17), y + (y < 13)), fill=GOLD)
    for y, w in ((8, 0), (9, 1), (10, 2), (11, 3), (12, 4), (13, 4), (14, 4), (15, 3), (16, 2), (17, 1), (18, 0)):
        d.line((17 - w, y, 17 + w, y), fill=GOLD)           # diamond seal
    d.rectangle((15, 11, 19, 15), fill=LEATHER_LO)
    d.rectangle((16, 12, 18, 14), fill=BLUE[2])
    d.point((16, 12), fill=BLUE[4])
    d.rectangle((20, 24, 22, 29), fill=GOLD)                # ribbon
    d.point((21, 29), fill=NONE)
    return outline(im, BROWN)


# ---- form-only icons -----------------------------------------------------------------------------------

def icon_locked():
    im = canvas()
    d = ImageDraw.Draw(im)
    d.arc((9, 4, 22, 21), 180, 360, fill=BRONZE, width=3)
    d.rectangle((9, 12, 11, 16), fill=BRONZE)
    d.rectangle((20, 12, 22, 16), fill=BRONZE)
    d.rectangle((6, 15, 25, 27), fill=BRONZE)
    d.line((6, 15, 25, 15), fill=rgb("8D7150"))
    d.line((6, 27, 25, 27), fill=rgb("47351F"))
    d.rectangle((14, 18, 17, 21), fill=BROWN)
    d.rectangle((15, 21, 16, 24), fill=BROWN)
    return outline(im, BROWN)


def icon_stats():
    im = canvas()
    d = ImageDraw.Draw(im)
    for x, h in ((5, 8), (13, 14), (21, 21)):
        d.rectangle((x, 26 - h, x + 5, 26), fill=GOLD)
        d.line((x, 26 - h, x + 5, 26 - h), fill=GOLD_HI)
        d.line((x + 5, 27 - h, x + 5, 26), fill=GOLD_LO)
    return outline(im, BROWN)


def icon_guide():
    im = canvas()
    d = ImageDraw.Draw(im)
    d.polygon(((4, 7), (15, 10), (15, 26), (4, 23)), fill=CREAM)
    d.polygon(((27, 7), (16, 10), (16, 26), (27, 23)), fill=rgb("D9C9A0"))
    for y in (12, 15, 18):
        d.line((6, y, 13, y + 2), fill=BRONZE)
    d.line((15, 10, 15, 26), fill=GOLD_LO)
    d.line((16, 10, 16, 26), fill=GOLD_LO)
    for y, w in ((12, 1), (13, 2), (14, 2), (15, 1), (16, 0)):
        d.line((21 - w, y, 21 + w, y), fill=GOLD_LO)
    d.point((21, 19), fill=GOLD_LO)
    return outline(im, BROWN)


def icon_settings():
    im = canvas()
    d = ImageDraw.Draw(im)
    for y, k in ((7, 19), (15, 9), (23, 15)):
        d.rectangle((4, y, 27, y + 1), fill=GOLD_LO)
        d.rectangle((k, y - 3, k + 4, y + 4), fill=GOLD)
        d.line((k, y - 3, k + 4, y - 3), fill=GOLD_HI)
    return outline(im, BROWN)


def icon_test():
    im = canvas()
    d = ImageDraw.Draw(im)
    for y in range(10):
        w = y
        d.line((15 - w, 4 + y, 16 + w, 4 + y), fill=GOLD if y % 9 else GOLD_HI)
    d.rectangle((12, 14, 19, 27), fill=GOLD)
    d.line((19, 14, 19, 27), fill=GOLD_LO)
    d.line((12, 20, 19, 20), fill=BROWN)
    d.line((12, 24, 19, 24), fill=BROWN)
    return outline(im, BROWN)


# ---- glyph sheet ---------------------------------------------------------------------------------------
# rows 0/1/2 = calm/low/zone. Columns: 0-7 fill in 2 px steps with a bright tip, 8 full + tip, 9 full (more follows),
# A emblem, B end cap. Row 3: grade badges. Row 4: move icons, lock, clock, handbook.

def bar_calm(level, tip):
    im = canvas(16)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 4, 15, 11), fill=rgb("0A1A33"))
    d.rectangle((0, 5, 15, 10), fill=BLUE[0])
    w = level * 2
    if w:
        for y, c in ((5, "93DAFF"), (6, "5CC5FF"), (7, "3FB8FF"), (8, "3FB8FF"), (9, "2B93D6"), (10, "1C5F9E")):
            d.line((0, y, w - 1, y), fill=rgb(c))
        if tip:
            d.rectangle((w - 2, 5, w - 1, 10), fill=BLUE[4])
    return im


def bar_low(level, tip):
    """A broken rail: thin, dashed, with separate splinters instead of a solid fill."""
    im = canvas(16)
    px = im.load()
    for x in range(16):
        for y in range(5, 11):
            px[x, y] = rgb("0F2547")
        if x % 4 != 3:
            px[x, 4] = px[x, 11] = rgb("0A1A33")
    for x in range(level * 2):
        for y in range(5, 11):
            if (x + (y - 5) // 2) % 4 != 3:
                px[x, y] = BLUE[4] if y < 7 else rgb("7FB4D6")
    if tip and level:
        for y in range(3, 13):
            px[level * 2 - 1, y] = BLUE[4]
    return im


ZONE_TOP = [3, 2, 1, 2, 3, 3, 2, 3, 3, 2, 1, 0, 1, 2, 3, 3]
ZONE_BOLT = [8, 7, 6, 5, 6, 7, 8, 9, 10, 9, 8, 7, 6, 7, 8, 9]


def bar_zone(level, tip):
    """Spiked black body with a crimson bolt inside. The only black and crimson in the interface."""
    im = canvas(16)
    px = im.load()
    for x in range(16):
        for y in range(ZONE_TOP[x], 16 - ZONE_TOP[(x + 5) % 16]):
            px[x, y] = BLACK
        lit = x < level * 2
        for y in range(5, 11):
            if lit:
                px[x, y] = CRIMSON
        by = ZONE_BOLT[x]
        if lit:
            px[x, by] = rgb("FFE3E6")
            px[x, min(10, by + 1)] = rgb("FF8794")
        else:
            px[x, by] = rgb("5C0A18")
    if tip and level:
        for y in range(4, 12):
            px[level * 2 - 1, y] = rgb("FFE3E6")
    return im


def art(rows, colours, ox=0, oy=0):
    im = canvas(16)
    px = im.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in colours:
                px[ox + x, oy + y] = colours[ch]
    return im


def with_rail(im, top, bottom, colour):
    """Bridge the emblem to the bar so they read as one object."""
    px = im.load()
    for x in range(13, 16):
        for y in range(top, bottom + 1):
            if px[x, y][3] == 0:
                px[x, y] = colour
    return im


def emblem_calm():
    im = canvas(16)
    px = im.load()
    for y in range(16):
        for x in range(16):
            r = math.hypot(x + 0.5 - 7.5, y + 0.5 - 8)
            c = orb(r, 7.0, [rgb("0A1A33"), BLUE[1], BLUE[2], BLUE[3], BLUE[4]])
            if c:
                px[x, y] = c
    return with_rail(im, 4, 11, rgb("0A1A33"))


def emblem_low():
    """Hollow, cracked ring with a warning mark."""
    im = canvas(16)
    px = im.load()
    dark = rgb("0A1A33")
    for y in range(16):
        for x in range(16):
            r = math.hypot(x + 0.5 - 7.5, y + 0.5 - 8)
            if r < 7.4:
                px[x, y] = dark
            if 5.4 < r < 6.7 and not (x > 9 and y < 5) and not (x < 5 and y > 10):
                px[x, y] = rgb("7FB4D6")
    for y in (4, 5, 6, 7, 8, 10, 11):
        px[7, y] = px[8, y] = BLUE[4]
    return with_rail(im, 5, 10, dark)


def emblem_zone():
    rows = ["..........##....", ".....#####w#....", "....#cccww#.....", "...#cccww#......", "...#ccww#####...",
            "..#cccwwwwwc####", "..#ccwwwwwc#####", "..#####cwwc#####", ".....#cwwc######", ".....#cwc#######",
            "....#cwc########", "....#wc#####....", "...#wc#...##....", "...#c#..........", "..##............", "..#............."]
    return art(rows, {"#": BLACK, "c": CRIMSON, "w": rgb("FFE3E6")})


def cap(style):
    im = canvas(16)
    d = ImageDraw.Draw(im)
    if style == "zone":
        for x, (a, b) in enumerate(((3, 12), (4, 11), (5, 10), (7, 9))):
            d.line((x, a, x, b), fill=BLACK)
    else:
        d.line((0, 4, 0, 11), fill=rgb("0A1A33"))
        if style == "calm":
            d.line((1, 5, 1, 10), fill=rgb("0A1A33"))
    return im


DIGITS = {
    "4": ["#..#", "#..#", "#..#", "####", "...#", "...#", "...#"],
    "3": ["###.", "...#", "...#", ".##.", "...#", "...#", "###."],
    "2": ["###.", "...#", "...#", ".##.", "#...", "#...", "####"],
    "1": [".##.", "###.", ".##.", ".##.", ".##.", ".##.", "####"],
    "S": [".###", "#...", "#...", ".##.", "...#", "...#", "###."],
}


def badge(ch):
    """A bronze plaque; Special grade is a gold plaque with points."""
    im = canvas(16)
    d = ImageDraw.Draw(im)
    if ch == "S":
        d.polygon(((6, 0), (12, 6), (12, 9), (6, 15), (5, 15), (0, 9), (0, 6), (5, 0)), fill=GOLD, outline=BROWN)
        ink = BROWN
    else:
        d.rectangle((0, 2, 11, 13), fill=BROWN)
        d.rectangle((1, 3, 10, 12), outline=BRONZE)
        for p in ((0, 2), (11, 2), (0, 13), (11, 13)):
            d.point(p, fill=NONE)
        ink = CREAM
    ox = 5 if ch == "S" else 4
    for y, row in enumerate(DIGITS[ch]):
        for x, c in enumerate(row):
            if c == "#":
                d.point((ox + x, 4 + y + (ch != "S")), fill=ink)
    return im


def small_blue():
    return icon_blue(16)


def small_red():
    rows = [".....r.....", ".r...r...r.", "..r..r..r..", "...rwwwr...", "...wwwww...", "rrrwwwwwrrr",
            "...wwwww...", "...rwwwr...", "..r..r..r..", ".r...r...r.", ".....r....."]
    return outline(art(rows, {"r": RED[2], "w": RED[4]}, 1, 2), RED[0])


def small_infinity():
    rows = [".ss....ss.", "s..s..s..s", "s...ss...s", "s...ss...s", "s..s..s..s", ".ss....ss."]
    im = canvas(16)
    px = im.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == "s":
                px[x + 2, y + 5] = STILL[4]
    return outline(im, STILL[0])


def small_purple():
    im = canvas(16)
    px = im.load()
    for y in range(16):
        for x in range(16):
            a, b = math.hypot(x - 4.5, y - 9.5), math.hypot(x - 9.5, y - 5.5)
            c = math.hypot(x - 7, y - 7.5)
            if c < 3.3:
                px[x, y] = PURPLE[4] if c < 1.6 else PURPLE[2]
            elif a < 3.7:
                px[x, y] = BLUE[2]
            elif b < 3.7:
                px[x, y] = RED[2]
    return outline(im, PURPLE[0])


def small_lock():
    rows = ["..kkkk..", ".k....k.", ".k....k.", "kkkkkkkk", "kkkookkk", "kkkookkk", "kkkkkkkk", "kkkkkkkk"]
    return outline(art(rows, {"k": rgb("B08A5A"), "o": BROWN}, 1, 3), BROWN)


def small_clock():
    rows = ["ggggggg", ".g...g.", ".ggggg.", "..ggg..", "...g...", "..g.g..", ".g.g.g.", ".ggggg.", "ggggggg"]
    return outline(art(rows, {"g": rgb("C9C2B4")}, 1, 3), BROWN)


def small_book():
    rows = ["sslllllll", "sslllllll", "ssllgglll", "sslgggglll"[:9], "ssllgglll", "sslllllll", "sslllllll", "sspppppgp", "ssllllgll"]
    return outline(art(rows, {"s": GOLD_LO, "l": LEATHER_HI, "g": GOLD, "p": CREAM}, 1, 3), BROWN)


def glyph_cells():
    cells = {}
    for row, (fill, emblem, style) in enumerate(((bar_calm, emblem_calm, "calm"), (bar_low, emblem_low, "low"),
                                                 (bar_zone, emblem_zone, "zone"))):
        for level in range(9):
            cells[row * 16 + level] = fill(level, True)
        cells[row * 16 + 9] = fill(8, False)
        cells[row * 16 + 10] = emblem()
        cells[row * 16 + 11] = cap(style)
    for i, ch in enumerate("4321S"):
        cells[0x30 + i] = badge(ch)
    for i, f in enumerate((small_blue, small_red, small_infinity, small_purple, small_lock, small_clock, small_book)):
        cells[0x40 + i] = f()
    return cells


# ---- pack icon -----------------------------------------------------------------------------------------

def pack_icon():
    """Blue and Red spiral into one white core. Rendered at 64 px and scaled up so it stays pixel art."""
    n = 64
    im = Image.new("RGBA", (n, n), rgb("0D0A16"))
    px = im.load()
    for y in range(n):
        for x in range(n):
            dx, dy = x + 0.5 - 32, y + 0.5 - 32
            r, a = math.hypot(dx, dy), math.atan2(dy, dx)
            for limit, c in ((23, "24104A"), (28, "1B0E38"), (34, "140C28")):
                if r < limit:
                    px[x, y] = rgb(c)
                    break
            if 8 < r < 30:
                phase = (a - 1.5 * math.log(r / 8) + 0.5) % math.tau
                for start, ramp in ((0, RED), (math.pi, BLUE)):
                    d = abs((phase - start + math.pi) % math.tau - math.pi) * r
                    w = 13 * (1 - (r / 30) ** 2) + 0.6
                    if d < w:
                        mix = PURPLE if r < 13 else ramp
                        px[x, y] = mix[3] if d < w * 0.3 and r < 22 else mix[2] if d < w * 0.72 else mix[1]
            if r < 11.5:
                px[x, y] = orb(r, 11.5, PURPLE)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 63, 63), outline=BROWN)
    d.rectangle((1, 1, 62, 62), outline=GOLD_LO)
    for x in (1, 57):
        for y in (1, 57):
            d.rectangle((x, y, x + 5, y + 5), fill=GOLD_LO)
            d.rectangle((x + 1, y + 1, x + 4, y + 4), fill=GOLD)
            d.rectangle((x + 2, y + 2, x + 3, y + 3), fill=BROWN)
    return im.resize((256, 256), Image.NEAREST)


# ---- preview -------------------------------------------------------------------------------------------

def hud_line(cells, parts, scale=3):
    """parts: ints are glyph cells, (text, colour) tuples are words. Mock only: the game's font differs a little."""
    font = ImageFont.load_default(9 * scale)
    im = Image.new("RGBA", (330 * scale, 18 * scale), NONE)
    d = ImageDraw.Draw(im)
    x = 0
    for p in parts:
        if isinstance(p, int):
            g = cells[p]
            w = g.getbbox()[2]
            im.alpha_composite(g.resize((16 * scale, 16 * scale), Image.NEAREST), (x, 0))
            x += w * scale
        else:
            text, colour = p
            for o, c in ((scale, "3F3F3F"), (0, colour)):
                d.text((x + o, 2.4 * scale + o), text, font=font, fill=rgb(c), stroke_width=0)
            x += int(d.textlength(text, font=font))
    return im.crop((0, 0, x + scale, im.height))


def bar_parts(style, share, cells=5):
    steps = max(1 if share > 0 else 0, round(share * cells * 8))
    row, out = style * 16, [style * 16 + 10]
    for i in range(cells):
        n = max(0, min(8, steps - i * 8))
        out.append(row + (9 if n == 8 and steps > (i + 1) * 8 else n))
    return out + [row + 11]


def preview(icons, cells, sheet, pack):
    W, H = 1500, 1330
    im = Image.new("RGBA", (W, H), rgb("16151A"))
    d = ImageDraw.Draw(im)
    d.rectangle((W // 2, 0, W, 560), fill=rgb("D8D4C8"))
    names = list(icons)
    for half in (0, 1):
        for i, name in enumerate(names):
            x, y = half * W // 2 + 20 + (i % 5) * 145, 16 + (i // 5) * 175
            im.alpha_composite(icons[name].resize((128, 128), Image.NEAREST), (x, y))
            im.alpha_composite(icons[name], (x, y + 134))
    im.alpha_composite(pack.resize((170, 170), Image.NEAREST), (20, 375))
    im.alpha_composite(pack.resize((64, 64), Image.BOX), (210, 480))
    used = sheet.crop((0, 0, 192, 80))
    im.alpha_composite(used.resize((192 * 2, 160), Image.NEAREST), (330, 385))
    im.alpha_composite(used.resize((192 * 2, 160), Image.NEAREST), (W // 2 + 150, 372))
    white, grey, gold = "FFFFFF", "AAAAAA", "FFAA00"
    sp = (" ", white)
    lines = [
        [0x30, sp, *bar_parts(0, 0.87), (" 87  ", white), 0x40, (" Blue", white)],
        [0x31, sp, *bar_parts(0, 0.5), (" 75  ", white), 0x41, (" Red ", grey), 0x45, (" 6", white)],
        [0x30, sp, *bar_parts(1, 0.14), (" 14  ", white), 0x44, (" Red ", grey), ("Grade 3", gold)],
        [0x32, sp, *bar_parts(0, 0.7), (" 157  ", white), 0x42, (" Infinity on", white)],
        [0x33, sp, *bar_parts(2, 0.62), (" 201  ", white), 0x43, (" Hollow Purple", white)],
        [0x34, sp, *bar_parts(0, 1), (" 450  ", white), ("Exorcised. +5 XP", gold)],
    ]
    for i, parts in enumerate(lines):
        y = 610 + i * 116
        for half, bg in ((0, "2C3A2A"), (1, "BFD9E8")):
            d.rectangle((half * W // 2, y - 14, (half + 1) * W // 2, y + 92), fill=rgb(bg))
            big = hud_line(cells, parts)
            plate = Image.new("RGBA", (big.width + 24, big.height + 4), (0, 0, 0, 110))
            im.alpha_composite(plate, (half * W // 2 + 8, y - 6))
            im.alpha_composite(big, (half * W // 2 + 20, y - 4))
            small = hud_line(cells, parts, 1)
            im.alpha_composite(small, (half * W // 2 + 20, y + 60))
    return im.convert("RGB")


def save(im, *path):
    out = os.path.join(*path)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im.save(out, optimize=True)


def main():
    icons = {"jjk_blue": icon_blue(), "jjk_red": icon_red(), "jjk_infinity": icon_infinity(),
             "jjk_hollow_purple": icon_purple(), "jjk_handbook": icon_handbook(), "jjk_ui_locked": icon_locked(),
             "jjk_ui_stats": icon_stats(), "jjk_ui_guide": icon_guide(), "jjk_ui_settings": icon_settings(),
             "jjk_ui_test": icon_test()}
    for name, im in icons.items():
        save(im, ITEMS, name + ".png")
    cells = glyph_cells()
    sheet = Image.new("RGBA", (256, 256), NONE)
    for i, im in cells.items():
        sheet.paste(im, ((i % 16) * 16, (i // 16) * 16))
    save(sheet, RP, "font", "glyph_E2.png")
    pack = pack_icon()
    save(pack, RP, "pack_icon.png")
    save(pack, BP, "pack_icon.png")
    save(preview(icons, cells, sheet, pack), ROOT, "docs", "preview", "ui.png")


if __name__ == "__main__":
    main()

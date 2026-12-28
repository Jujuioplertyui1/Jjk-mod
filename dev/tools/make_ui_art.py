#!/usr/bin/env python3
"""Draws every UI texture in the add-on. Deterministic: same code, same pixels.

    python3 dev/tools/make_ui_art.py            write textures + docs/preview/ui.png

Colours come from the colour script in dev/CONTRACT.md. The glyph cell map is mirrored in JJK_BP/scripts/ui.js.
The sheet is glyph_E2, not glyph_E1: a pack's glyph_E1.png replaces the vanilla sheet, blanking E100-E10D.
"""
import functools
import math
import os
from pathlib import Path
import numpy as np
import particles_projection as pencil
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
BONE = [rgb(c) for c in ("3A0E17", "7A1F2B", "C7A596", "F4EDE4", "FFFFFF")]  # Shrine: a white cut with a wine edge
FIRE = [rgb(c) for c in ("4A1405", "C2470E", "FFB23E", "FFD98A", "FFF6DC")]
TEAL = [rgb(c) for c in ("0A3B3A", "149185", "35E0C2", "A9FBEA", "F4FFFC")]
STONE = [rgb(c) for c in ("1C2628", "43545A", "66797E", "8C9EA0", "C0CCCA")]
WINE_HI, WINE_LO, FLAME = rgb("A33A48"), rgb("5A1420"), rgb("FF7A1E")
HOLLOW, HOLLOW_HI = rgb("0E3433"), rgb("123F3D")  # inside a hand that is not really clapping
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


def art(rows, colours, ox=0, oy=0, n=16):
    """Pixel art typed out as text; characters without a colour stay empty."""
    im = canvas(n)
    px = im.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in colours:
                px[ox + x, oy + y] = colours[ch]
    return im


def stack(*layers):
    im = layers[0].copy()
    for layer in layers[1:]:
        im.alpha_composite(layer)
    return im


def stroke(x, y, a, b, bulge=0.0):
    """Where a point sits on a bowed line from a to b: share of the way along, and distance to its left."""
    ux, uy, px, py = b[0] - a[0], b[1] - a[1], x - a[0], y - a[1]
    n = math.hypot(ux, uy)
    t = (px * ux + py * uy) / (n * n)
    return t, (px * uy - py * ux) / n - bulge * (1 - (2 * t - 1) ** 2)


def near(x, y, a, b):
    """Distance to the straight line between a and b."""
    ux, uy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((x - a[0]) * ux + (y - a[1]) * uy) / (ux * ux + uy * uy)))
    return math.hypot(x - a[0] - t * ux, y - a[1] - t * uy)


def hard(im, colour, draw, k=4):
    """Shapes with hard pixel edges: draw(d, k) paints k times larger, and a pixel counts when half of it is covered."""
    big = Image.new("L", (im.width * k, im.height * k), 0)
    draw(ImageDraw.Draw(big), k)
    cover, px = big.resize(im.size, Image.BOX).load(), im.load()
    for y in range(im.height):
        for x in range(im.width):
            if cover[x, y] >= 128:
                px[x, y] = colour
    return im


def polygon(im, points, colour):
    return hard(im, colour, lambda d, k: d.polygon([(p[0] * k, p[1] * k) for p in points], fill=255))


def curve(points, steps=6):
    """A closed curve through the points; a point written (x, y, 1) stays a sharp tip."""
    n, out = len(points), []
    for i in range(n):
        a, b, c, d = (points[(i + j) % n] for j in (-1, 0, 1, 2))
        leave = (0, 0) if len(b) > 2 else ((c[0] - a[0]) / 2, (c[1] - a[1]) / 2)
        arrive = (0, 0) if len(c) > 2 else ((d[0] - b[0]) / 2, (d[1] - b[1]) / 2)
        for s in range(steps):
            t = s / steps
            h = (2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2)
            out.append(tuple(h[0] * b[q] + h[1] * leave[q] + h[2] * c[q] + h[3] * arrive[q] for q in (0, 1)))
    return out


# ---- item icons: Limitless and the Handbook -------------------------------------------------------------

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


# ---- item icons: Shrine --------------------------------------------------------------------------------

def icon_dismantle():
    """One long clean cut: the edge that arrives is white, wine follows behind it."""
    def f(dx, dy):
        t, d = stroke(dx + 16, dy + 16, (1.6, 29.4), (30.6, 2.0), 3.0)
        if not 0 <= t <= 1:
            return None
        w = 2.7 * math.sin(math.pi * t) ** 0.9 + 0.12
        if d > w * 0.55 + 0.3 or d < -w - 0.3:
            return None
        return BONE[4] if d > w * -0.3 else BONE[3] if d > w * -0.62 else BONE[1]
    return outline(shade(f), BONE[0])


def icon_cleave():
    """Many cuts through one body. Each cut slides the pieces on its two sides apart."""
    cuts = (((1.0, 18.5), (29.5, 6.5)), ((3.0, 28.0), (31.0, 16.0)), ((7.0, 3.0), (17.0, 31.0)), ((18.5, 1.0), (27.5, 28.5)))

    def body(x, y):  # head and shoulders, the same person as in Partner Swap
        if math.hypot(x, y + 7.2) < 4.6:
            return True
        k = max(0, 1 - (y + 1.6) / 4.6)
        return -1.6 < y < 9.4 and abs(x) < 9.4 * math.sqrt(max(0, 1 - 0.86 * k * k))

    def f(dx, dy):
        ox = oy = 0
        line, seam = None, False
        for a, b in cuts:
            t, d = stroke(dx + 16, dy + 16, a, b)
            n = math.hypot(b[0] - a[0], b[1] - a[1])
            ux, uy, side = (b[0] - a[0]) / n, (b[1] - a[1]) / n, 1 if d < 0 else -1
            ox += side * (0.6 * ux - 0.68 * uy)
            oy += side * (0.6 * uy + 0.68 * ux)
            if 0 <= t <= 1:
                w = 0.8 * math.sin(math.pi * t) ** 0.6 + 0.12
                if abs(d) < w:
                    line = BONE[4] if abs(d) < w * 0.72 or line == BONE[4] else BONE[3]
                seam = seam or abs(d) < w + 0.7
        x, y = dx - ox, dy - oy
        if line or not body(x, y):
            return line
        return BONE[0] if seam else WINE_HI if x + y * 1.3 < -6 else BONE[1] if x + y < 8 else WINE_LO
    return outline(shade(f), BONE[0])


def icon_spiderweb():
    """Cracks run out through the ground and join into a web. Squashed a little, because it lies flat."""
    spokes = ((-70.4, 15.1, 0.7), (-10.5, 14.5, 0.7), (40.6, 15.0, 0.7), (100.8, 15.0, 0.7), (168.4, 14.9, 0.7), (227.4, 14.3, -0.7))
    n, cx, cy = len(spokes), 16, 16.4

    def at(i, share, side=0.0):
        angle, reach, _ = spokes[i % n]
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        return cx + share * reach * c - side * s, cy + (share * reach * s + side * c) * 0.84

    def sag(p, q, k):
        return cx + ((p[0] + q[0]) / 2 - cx) * k, cy + ((p[1] + q[1]) / 2 - cy) * k

    def line(points, colour):
        d.line([(round(x - 0.5), round(y - 0.5)) for x, y in points], fill=colour)

    ground = [p for i in range(n) for p in (at(i, 0.94), sag(at(i, 0.94), at(i + 1, 0.94), 0.86))]
    im = polygon(canvas(), ground, BONE[1])
    d = ImageDraw.Draw(im)
    for share, colour in ((0.42, BONE[3]), (0.78, BONE[2])):
        for i in range(n):
            p, q = at(i, share), at(i + 1, share)
            line((p, sag(p, q, 0.84), q), colour)
    for i, (_, _, side) in enumerate(spokes):
        line(((cx, cy), at(i, 0.42, side), at(i, 0.72, -side), at(i, 1)), BONE[4])
    core = shade(lambda dx, dy: BONE[4] if math.hypot(dx, (dy + 16 - cy) / 0.84) < 1.5 else None)
    return outline(stack(im, core), BONE[0])


def icon_fuga():
    """A burning arrow: the flames stream back from its head."""
    flame = ((29, 2.5, 1), (27.5, 12), (20, 18.5), (11, 24.5), (7, 25), (5.5, 21), (1.5, 18.5, 1), (8.5, 15.5), (6, 11.5),
             (2.5, 7.5, 1), (10.5, 9), (12, 6), (10, 0.8, 1), (17, 3.5), (20, 0.5, 1), (23.5, 2))
    fire = canvas()
    for size, (cx, cy), colour in ((1, (0, 0), FIRE[1]), (0.82, (19, 12), FLAME), (0.56, (20.5, 11.5), FIRE[2])):
        polygon(fire, curve([(cx + (p[0] - cx) * size, cy + (p[1] - cy) * size, *p[2:]) for p in flame]), colour)
    arrow = canvas()
    d = ImageDraw.Draw(arrow)
    for i in range(24):
        d.point((4 + i, 27 - i), fill=FIRE[4])
        d.point((5 + i, 27 - i), fill=FIRE[3])
    for k in (0, 3):  # fletching
        d.line((4 + k, 27 - k, 1 + k, 27 - k), fill=FIRE[3])
        d.line((4 + k, 27 - k, 4 + k, 30 - k), fill=FIRE[3])
    polygon(arrow, ((30.2, 1.8), (18.6, 5.6), (22.2, 9.8), (26.4, 13.4)), FIRE[3])
    polygon(arrow, ((30.2, 1.8), (18.6, 5.6), (22.2, 9.8)), FIRE[4])
    return outline(stack(fire, outline(arrow, FIRE[0])), FIRE[0])


# ---- item icons: Boogie Woogie -------------------------------------------------------------------------

FINGERS = ((-4.2, 1.6, -10, 6.4), (-1.45, 2.6, -3, 8.6), (1.45, 2.6, 3, 8.2), (4.1, 1.8, 10, 6.2))  # side, root, spread, length


def hand(x0, y0, angle, flip, scale, main, cuff, gap, lit=None):
    """An open hand that points along `angle`. The dark gaps between the fingers are what make it read as a hand."""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    spread = [((root - 3, side), (root + size * math.cos(math.radians(a)), side + size * math.sin(math.radians(a))))
              for side, root, a, size in FINGERS]

    def f(dx, dy):
        x, y = (dx + 16 - x0) / scale, (dy + 16 - y0) / scale
        u, v = x * c + y * s, (y * c - x * s) * flip
        skin = lit if lit and v < -2.2 and u < 9 else main
        first, second = sorted(near(u, v, a, b) for a, b in spread)[:2]
        if u > 1.8 and first < 1.18:
            return skin
        if u > 1.8 and second < 2.05:
            return gap
        if near(u, v, (-2.6, 3.6), (3.2, 8.0)) < 1.35:  # thumb
            return main
        if -4.6 < u <= 2.6 and abs(v) < 5.3 + min(0, 0.35 * (u + 1)) or -7.4 < u <= -4.6 and abs(v) < 3.4:
            return skin
        return cuff if -11 < u <= -7.4 and abs(v) < 4.3 else None
    return shade(f)


def icon_clap():
    """Two hands meet, and the sound flies off."""
    rays = canvas()
    d = ImageDraw.Draw(rays)
    for a, near_end, far_end in ((-90, 8.6, 14.2), (-122, 10.2, 15.4), (-58, 10.2, 15.4)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        rays = stack(rays, shade(lambda dx, dy: TEAL[4] if near_end <= dx * c + (dy + 1) * s <= far_end
                                 and abs((dy + 1) * c - dx * s) < 0.85 else None))
    back = hand(12, 20.5, -50, -1, 0.92, TEAL[2], rgb("0F6B63"), TEAL[0])
    front = hand(20, 20.5, 230, 1, 0.92, TEAL[3], TEAL[1], TEAL[0], TEAL[4])
    return stack(outline(rays, TEAL[1]), outline(back, TEAL[0]), outline(front, TEAL[0]))


def icon_fake_clap():
    """The same hands with nothing in them; the ring of sound around them is broken."""
    gaps = ((270, 8), (322, 12), (218, 12), (12, 18), (168, 18), (90, 44))

    def ring(dx, dy):
        a = math.degrees(math.atan2(dy, dx)) % 360
        broken = any(abs((a - at + 180) % 360 - 180) < half for at, half in gaps)
        return TEAL[3] if 13.2 < math.hypot(dx, dy) < 14.7 and not broken else None
    back = hand(12, 21, -50, -1, 0.86, HOLLOW, rgb("0A3030"), TEAL[2])
    front = hand(20, 21, 230, 1, 0.86, HOLLOW_HI, HOLLOW, TEAL[3])
    return stack(outline(shade(ring), TEAL[0]), outline(outline(back, TEAL[2]), TEAL[0]), outline(outline(front, TEAL[3]), TEAL[0]))


def icon_partner_swap():
    """Two people, and two arrows that send each to the other's place."""
    person = ("...lll...", "..lmmmm..", "..mmmmd..", "..mmmmd..", "...mdd...", ".........", "..lmmmm..", ".lmmmmmd.",
              "lmmmmmmmd", "mmmmmmmdd", "mmmmmmddd")
    arrows = canvas()
    for cy, turn in ((11.6, 0), (20.9, 180)):
        path = [(16 + 8.6 * math.cos(math.radians(a)), cy + 8 * math.sin(math.radians(a)))
                for a in (turn + 205 + 113 * i / 24 for i in range(25))]
        (x0, y0), (x1, y1) = path[-3], path[-1]
        n = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / n, (y1 - y0) / n
        x, y = x1 - ux * 0.4, y1 - uy * 0.4
        head = ((x + ux * 4, y + uy * 4), (x - uy * 3.6, y + ux * 3.6), (x + uy * 3.6, y - ux * 3.6))

        def draw(d, k, path=path, head=head):
            d.line([(px * k, py * k) for px, py in path], fill=255, width=int(2.1 * k), joint="curve")
            d.polygon([(px * k, py * k) for px, py in head], fill=255)
        hard(arrows, TEAL[3], draw)
    one = art(person, {"l": TEAL[3], "m": TEAL[2], "d": TEAL[1]}, 1, 11, 32)
    other = art(person, {"l": TEAL[4], "m": rgb("D5F3EC"), "d": rgb("8FC4BB")}, 22, 11, 32)
    return stack(*(outline(im, TEAL[0]) for im in (arrows, one, other)))


def icon_pebble():
    """An ordinary stone with cursed energy in its crack."""
    im = polygon(canvas(), ((4.2, 20.3), (6.4, 13), (12, 8.6), (19.8, 7.7), (26.4, 11.9), (28.6, 18.6), (25.3, 25.3), (17, 28.1), (8.7, 27)), STONE[2])
    polygon(im, ((4.2, 20.3), (6.4, 13), (12, 8.6), (19.8, 7.7), (22.5, 11.3), (14.2, 13), (9.8, 18.6)), STONE[3])
    polygon(im, ((6.4, 13), (12, 8.6), (19.8, 7.7), (18, 10.1), (12, 11.4), (8.7, 14.8)), STONE[4])
    polygon(im, ((28.6, 18.6), (25.3, 25.3), (17, 28.1), (8.7, 27), (14.8, 24.8), (22.5, 22), (26, 14.1)), STONE[1])
    crack, branch = [(5, 21), (10, 20), (12, 22), (17, 16), (20, 17), (26, 11)], [(12, 22), (14, 25), (17, 27)]
    glow = canvas()
    d = ImageDraw.Draw(glow)
    d.line(crack, fill=TEAL[1], width=3)
    d.line(branch, fill=TEAL[1], width=2)
    d.line([(x, y + 1) for x, y in crack[1:-1]], fill=TEAL[2])
    d.line(branch, fill=TEAL[2])
    d.line(crack, fill=TEAL[4])
    rock, px, light = im.copy().load(), im.load(), glow.load()
    for y in range(32):
        for x in range(32):
            if rock[x, y][3] and light[x, y][3]:
                px[x, y] = light[x, y]
    im = outline(im, STONE[0])
    d = ImageDraw.Draw(im)
    for x, y, c in ((8, 6, TEAL[2]), (23, 4, TEAL[3]), (15, 3, TEAL[1])):
        d.point((x, y), fill=c)
    return im


# ---- item icons: Projection Sorcery. Glass, and players made of it -------------------------------------------

FILM = [rgb(c) for c in ("0C2B3C", "1B6E92", "5CCBE6", "B4F2FF", "F4FFFF")]
PENCIL = [rgb(c) for c in ("0E3550", "1A7FAE", "3FC0E4", "8CE9FC", "DDFBFF")]


def drawn(im, picture, k, size, at, light, shade, edge):
    """A player in glass, the same as in the game, laid onto an icon."""
    there, dark = pencil.small(picture, k, size)
    one, px = canvas(im.width), None
    px = one.load()
    for y in range(size):
        for x in range(size):
            if there[y, x] and 0 <= x + at[0] < im.width and 0 <= y + at[1] < im.height:
                px[x + at[0], y + at[1]] = shade if dark[y, x] else light
    im.alpha_composite(outline(one, edge))
    return im


def film_frame(box, glass=None, pitch=4):
    """A frame of a film: two dark edges with holes, and room for a picture."""
    im = canvas()
    d, (x0, y0, x1, y1) = ImageDraw.Draw(im), box
    d.rectangle(box, fill=glass or NONE, outline=FILM[4])
    for x in (x0, x1 - 3):
        d.rectangle((x, y0, x + 3, y1), fill=FILM[0])
        for y in range(y0 + 1, y1, pitch): d.rectangle((x + 1, y, x + 2, y + 1), fill=FILM[3])
    return im


def icon_frame_run():
    """One run in three drawings: where they were is blue, where they are is paper."""
    im = drawn(canvas(), pencil.stride, 2, 20, (-3, 1), PENCIL[1], PENCIL[1], PENCIL[0])
    drawn(im, pencil.stride, 3, 22, (2, 4), PENCIL[2], PENCIL[1], PENCIL[0])
    return drawn(im, pencil.stride, 4, 26, (6, 5), FILM[4], FILM[2], FILM[0])


def icon_freeze_frame():
    """Somebody in a pane, and the first crack in it."""
    im = film_frame((4, 2, 27, 29), rgb("BFD9F2", 190))
    drawn(im, pencil.pose, 5, 25, (4, 4), PENCIL[2], PENCIL[1], PENCIL[0])
    d = ImageDraw.Draw(im)
    d.line((9, 13, 15, 3), fill=rgb("F4FAFF", 230), width=2)
    for line in ((23, 3, 19, 9, 20, 13, 14, 19), (19, 9, 15, 10), (20, 13, 23, 16), (17, 16, 18, 21)): d.line(line, fill=FILM[4])
    return outline(im, FILM[0])


def icon_missing_frame():
    """A film with one picture fallen out of it."""
    im = canvas()
    d = ImageDraw.Draw(im)
    for x0, x1 in ((0, 9), (22, 31)):
        d.rectangle((x0, 5, x1, 22), fill=FILM[0])
        d.rectangle((x0 + 1, 9, x1 - 1, 18), fill=FILM[3])
        for x in range(x0 + 1, x1, 3):
            for y in (6, 20): d.rectangle((x, y, x + 1, y + 1), fill=FILM[3])
    for x0, k in ((0, 2), (22, 4)): drawn(im, pencil.stride, k, 12, (x0 - 1, 8), PENCIL[1], PENCIL[1], FILM[3])
    d = ImageDraw.Draw(im)
    for x in (11, 14, 17, 20): d.line((x, 5, x, 5), fill=PENCIL[3]); d.line((x, 22, x, 22), fill=PENCIL[3])
    polygon(im, ((10, 14), (20, 11), (24, 27), (14, 30)), FILM[0])
    polygon(im, ((12.4, 15.4), (19.2, 13.4), (21.8, 25.6), (15, 27.6)), PENCIL[4])
    drawn(im, pencil.pose, 4, 13, (11, 14), PENCIL[2], PENCIL[1], PENCIL[4])
    return outline(im, rgb("08080A"))


def icon_top_speed():
    """Through the wall of sound: a collar of cloud, and somebody already on the other side."""
    im, white = canvas(), [rgb(c) for c in ("8FA3BF", "C9D6E8", "FFFFFF")]
    def ring(front):
        def f(dx, dy):
            x, y = (dx + 3.4) / 6.2, dy / 13.4
            r = math.hypot(x, y)
            if not .66 < r < 1.04 or (dx + 3.4 > 0) != front: return None
            return white[2] if r > .86 else white[1] if r > .75 else white[0]
        return outline(shade(f), rgb("33405A"))
    im.alpha_composite(ring(True))
    d = ImageDraw.Draw(im)
    for x0, x1, y in ((0, 8, 9), (1, 7, 15), (0, 9, 21), (2, 6, 26)): d.line((x0, y, x1, y), fill=PENCIL[3])
    drawn(im, pencil.stride, 0, 27, (5, 3), FILM[4], FILM[2], FILM[0])
    im.alpha_composite(ring(False))
    return im


# ---- technique crests ----------------------------------------------------------------------------------
# One gold frame for all of them, so a technique never looks like a move. The field is the technique's darkest tone.

def crest(field, *figures):
    def f(dx, dy):
        r = max(abs(dx), abs(dy), (abs(dx) + abs(dy)) * 0.735)
        if r < 13:
            return field
        return None if r >= 15 else GOLD_HI if dx + dy < -15.5 else GOLD if dx + dy < 9 else GOLD_LO
    return stack(outline(shade(f), BROWN), *figures)


def crest_limitless():
    """Blue and Red on one endless loop; purple where they meet."""
    pts = []
    for i in range(720):
        t = math.tau * i / 720
        d = 1 + math.sin(t) ** 2
        pts.append((10.4 * math.cos(t) / d, 14.6 * math.sin(t) * math.cos(t) / d))

    def f(dx, dy):
        r = math.hypot(dx, dy)
        if r < 3.1:
            return PURPLE[4] if r < 1.6 else PURPLE[3] if r < 2.4 else PURPLE[2]
        d, ramp = min(math.hypot(dx - x, dy - y) for x, y in pts), BLUE if dx < 0 else RED
        return ramp[3] if d < 0.75 else ramp[2] if d < 2.1 else None
    return crest(rgb("14122C"), outline(shade(f), rgb("0A0918")))


def crest_shrine():
    """A shrine gate in bone and wine."""
    gate = canvas()
    d = ImageDraw.Draw(gate)
    for x in (9, 20):
        d.rectangle((x, 11, x + 2, 24), fill=BONE[3])
        d.line((x + 2, 11, x + 2, 24), fill=BONE[2])
    d.rectangle((15, 11, 16, 14), fill=BONE[3])
    for x0, x1, y, c in ((4, 5, 7, 4), (26, 27, 7, 4), (5, 8, 8, 4), (23, 26, 8, 4), (6, 25, 9, 4), (8, 23, 10, 3), (7, 24, 11, 1),
                         (8, 23, 15, 4), (8, 23, 16, 1), (8, 12, 24, 1), (19, 23, 24, 1), (8, 12, 25, 1), (19, 23, 25, 1)):
        d.line((x0, y, x1, y), fill=BONE[c])
    return crest(rgb("2E0B13"), gate)


def crest_boogie_woogie():
    """Two open hands, just before the clap."""
    hands = [outline(hand(16 + side * 5.4, 17.5, -90, side, 0.62, TEAL[2 if side < 0 else 3], TEAL[1], TEAL[0]), TEAL[0])
             for side in (-1, 1)]
    return crest(rgb("0B2E2D"), *hands)


def crest_projection():
    """A film reel with its end loose."""
    def f(dx, dy):
        x, y = dx + 1.6, dy + 1.6
        r = math.hypot(x, y)
        if r > 10.4: return None
        if r > 9 or r < 2.4: return FILM[4] if x + y < 2 else FILM[3]
        if min(math.hypot(x - 5.7 * math.cos(k), y - 5.7 * math.sin(k)) for k in (math.tau * (i + .25) / 5 for i in range(5))) < 2.5: return FILM[0]
        return FILM[3] if x + y < 0 else FILM[2]
    tail = canvas()
    d = ImageDraw.Draw(tail)
    polygon(tail, ((12, 24), (18, 25), (27.4, 20.4), (28.4, 24), (19, 29), (12, 28)), FILM[1])
    for x, y in ((14, 25), (17, 26), (20, 25), (23, 23), (26, 22)): d.point((x, y), fill=FILM[4])
    return crest(rgb("161C2E"), outline(tail, FILM[0]), outline(shade(f), FILM[0]))


# ---- Ten Shadows ---------------------------------------------------------------------------------------

SHADE = [rgb(c) for c in ("070B18", "141B36", "27335E", "4C61A0", "93A8E6", "DCE6FF")]
PAPER = [rgb(c) for c in ("0A0E1C", "2B2A33", "CFC3A2", "EFE6CB", "FFFBEA")]
"""Which part of which model looks out of a talisman, and from where: (model, bones, yaw, pitch)."""
FACES = {"dogs": ("dog_white", "head", 32, 12), "toad": ("toad", "", 24, 14), "rabbits": ("rabbits", "", 30, 24), "nue": ("nue", "head", 26, 6), "serpent": ("serpent", "head", 38, 10),
         "deer": ("deer", "head", 34, 6), "tiger": ("tiger", "head", 28, 8), "ox": ("ox", "head", 30, 10), "elephant": ("elephant", "head", 32, 8), "mahoraga": ("mahoraga", "head", 26, 4)}


@functools.cache
def face(name, bone, yaw, pitch, size):
    """A model as it is, drawn straight on (no perspective) and small. Four samples per pixel, and the colour that most of them have."""
    from preview import Model, turn
    model = Model(Path(RP) / f"models/entity/{name}.geo.json", Path(RP) / f"textures/entity/{name}.png")
    shown = set(model.order)
    if bone and bone in model.order: shown = model.below({bone})
    shown = {b for b in shown if not (name == "mahoraga" and b.startswith(("tail", "wheel")))}  # the braid and the wheel would leave no room for the face
    spin = turn((pitch, 0, 0)) @ turn((0, yaw, 0))
    quads = [(np.asarray(q) @ spin.T, uv) for q, uv in model.quads({}, shown)]
    pts = np.concatenate([q for q, _ in quads])
    if name == "rabbits":  # one of them is enough
        quads = quads[:len(quads) // 16 * 2]; pts = np.concatenate([q for q, _ in quads])
    lo, hi = pts.min(0), pts.max(0)
    n = size * 4
    k = n / max(hi[0] - lo[0], hi[1] - lo[1]) * .98
    mid = (lo + hi) / 2
    out, depth = np.zeros((n, n, 4)), np.full((n, n), 1e9)
    tex = np.asarray(model.texture, dtype=float)
    ys, xs = np.mgrid[0:n, 0:n] + .5
    for q, uv in quads:
        x, y, z = -(q[:, 0] - mid[0]) * k + n / 2, n / 2 - (q[:, 1] - mid[1]) * k, q[:, 2]
        u0, v0, uw, vh = uv
        ax, ay, bx, by = x[1] - x[0], y[1] - y[0], x[3] - x[0], y[3] - y[0]
        det = ax * by - ay * bx
        if abs(det) < 1e-6: continue
        s = ((xs - x[0]) * by - (ys - y[0]) * bx) / det
        t = (ax * (ys - y[0]) - ay * (xs - x[0])) / det
        on = (s >= 0) & (s < 1) & (t >= 0) & (t < 1)
        far = z[0] + s * (z[1] - z[0]) + t * (z[3] - z[0])
        u, v = u0 + s * uw, v0 + t * vh
        c = tex[np.clip(v.astype(int), 0, tex.shape[0] - 1), np.clip(u.astype(int), 0, tex.shape[1] - 1)]
        normal = np.cross(q[1] - q[0], q[3] - q[0]); normal = normal / (np.linalg.norm(normal) + 1e-9)
        light = .72 + .28 * abs(normal[1]) + .12 * abs(normal[2])
        on &= (far < depth) & (c[..., 3] > 0)
        depth[on] = far[on]; out[on, :3] = np.minimum(255, c[on, :3] * light); out[on, 3] = 255
    im = canvas(size)
    for y in range(size):
        for x in range(size):
            cell = out[y * 4:y * 4 + 4, x * 4:x * 4 + 4].reshape(-1, 4)
            some = cell[cell[:, 3] > 0]
            if len(some) >= 8: im.putpixel((x, y), (*(int(v) for v in np.round(np.median(some[:, :3], 0) / 6) * 6), 255))
    return im


def icon_seal(key, n=32):
    """A strip of paper with a shadow painted on it, and somebody who looks out of that shadow."""
    im = canvas()
    d = ImageDraw.Draw(im)
    d.rectangle((5, 1, 26, 30), fill=PAPER[3])
    d.line((26, 2, 26, 30), fill=PAPER[2]); d.line((5, 30, 26, 30), fill=PAPER[2]); d.line((5, 1, 5, 29), fill=PAPER[4])
    d.ellipse((6, 4, 25, 25), fill=SHADE[1], outline=SHADE[0])
    d.arc((8, 6, 23, 23), 200, 300, fill=SHADE[3])
    for x, tall in ((9, 27), (12, 28), (15, 27), (18, 28), (21, 27)): d.line((x, 26, x + 1, tall), fill=SHADE[2])
    d.rectangle((14, 0, 17, 2), fill=GOLD, outline=GOLD_LO)
    head = outline(paste_middle(face(*FACES[key], 23), 32, (15.5, 15)), SHADE[0])
    im.alpha_composite(head)
    return outline(im, PAPER[0])


def paste_middle(figure, n, middle):
    """On an empty picture, by the middle of what is drawn."""
    box = figure.getbbox()
    part = figure.crop(box)
    im = canvas(n)
    im.paste(part, (round(middle[0] - part.width / 2 + .5), round(middle[1] - part.height / 2 + .5)))
    return im


def pool_of(im, y, wide, high, light=True):
    d = ImageDraw.Draw(im)
    d.ellipse((16 - wide, y - high, 15 + wide, y + high), fill=SHADE[0], outline=SHADE[3])
    if light: d.arc((16 - wide + 3, y - high + 2, 15 + wide - 3, y + high - 1), 20, 150, fill=SHADE[2])
    return im


def dog_head(im, dx=0, dy=0, tones=(1, 2, 5)):
    """The dog that two hands make in front of a lamp."""
    move = lambda pts: [(x + dx, y + dy) for x, y in pts]
    polygon(im, move([(6, 14), (8, 6), (11, 3), (12.6, 8), (17, 9), (20, 11.6), (27, 13), (28, 16), (25, 17.6), (18, 18.6), (18, 27), (6, 27)]), SHADE[tones[0]])
    polygon(im, move([(8, 6), (11, 3), (12.6, 8), (17, 9), (20, 11.6), (14, 12), (10, 16), (6.4, 15)]), SHADE[tones[1]])
    polygon(im, move([(18, 18.6), (25, 17.8), (24, 20.6), (18.4, 21.6)]), SHADE[tones[1]])
    polygon(im, move([(15.6, 12.4), (19, 12.6), (18, 14.2)]), SHADE[tones[2]])
    return im


def icon_shadow_call():
    """A dog rises out of a shadow."""
    im = pool_of(canvas(), 26, 14, 4)
    dog = dog_head(canvas(), 0, -1)
    ImageDraw.Draw(dog).rectangle((0, 26, 31, 31), fill=NONE)
    im.alpha_composite(outline(dog, SHADE[4]))
    d = ImageDraw.Draw(im)
    for x, y in ((4, 19), (24, 21), (27, 18), (2, 23)): d.line((x, y, x, y + 1), fill=SHADE[4])
    return outline(im, SHADE[0])


def icon_shadow_hunt():
    """Three claws that come out of the dark, and an eye behind them."""
    im = canvas()
    for i, (x, long) in enumerate(((5, 22), (12, 26), (19, 24))):
        polygon(im, [(x + 7, 2 + i), (x + 9.5, 3 + i), (x + 4, 2 + long), (x - 1, 4 + long), (x + 2, long * .6)], SHADE[1])
        polygon(im, [(x + 8, 3 + i), (x + 9.5, 3 + i), (x + 4.4, 1 + long), (x + 1, 3 + long), (x + 4.6, long * .55)], SHADE[5 if i == 1 else 4])
    return outline(im, SHADE[0])


def icon_shadow_merge():
    """Three shadows run into one, and it has antlers."""
    im = canvas()
    d = ImageDraw.Draw(im)
    for x, y in ((4, 25), (16, 28), (27, 25)):
        polygon(im, curve([(x - 3, y + 1), (x, y - 5), (x + 3, y + 1), (x, y + 3)]), SHADE[2])
        d.line((x, y - 4, 16, 17), fill=SHADE[3])
    polygon(im, [(9, 12), (12, 8), (20, 8), (23, 12), (21, 19), (16, 23), (11, 19)], SHADE[1])
    polygon(im, [(9, 12), (12, 8), (16, 8), (16, 23), (11, 19)], SHADE[2])
    for side in (-1, 1):
        for a, b in (((3, 8), (7, 1)), ((5, 5), (10, 4)), ((6, 3), (9, 0))): d.line((15.5 + side * a[0], a[1], 15.5 + side * b[0], b[1]), fill=PAPER[3])
        d.line((15.5 + side * 2, 14, 15.5 + side * 5, 12), fill=SHADE[5])
    return outline(im, SHADE[0])


def wheel_of(im, middle, radius, turned=0.):
    """Eight handles round a ring of gold."""
    d = ImageDraw.Draw(im)
    x0, y0 = middle
    for i in range(8):
        a = turned + math.tau * i / 8
        x, y = x0 + math.cos(a) * radius * 1.38, y0 + math.sin(a) * radius * 1.38
        d.line((x0, y0, x, y), fill=GOLD_LO if i % 2 else GOLD, width=2 if radius > 6 else 1)
        if radius > 6: d.rectangle((round(x) - 1, round(y) - 1, round(x) + 1, round(y) + 1), fill=GOLD_HI)
        else: d.point((round(x), round(y)), fill=GOLD_HI)
    for r, c in ((radius, GOLD_LO), (radius - 1, GOLD), (radius * .34, GOLD_HI)):
        d.ellipse((x0 - r, y0 - r, x0 + r, y0 + r), outline=c, width=1)
    return im


def icon_wheel():
    return outline(wheel_of(canvas(), (15.5, 15.5), 9.6, math.pi / 8), BROWN)


def crest_ten_shadows():
    """The dog of two hands."""
    return crest(rgb("0E1326"), outline(dog_head(canvas(), -1, 1, (2, 3, 5)), SHADE[4]))


def sign_ten_shadows_domain():
    """The Chimera Shadow Garden: a moon over reeds, and eyes between them."""
    def f(dx, dy):
        r = math.hypot(dx, dy)
        if r > 14: return None
        if r > 12.6: return SHADE[3]
        if math.hypot(dx - 4, dy + 6) < 3.4 and math.hypot(dx - 6, dy + 7) > 3: return SHADE[5]
        if dy > 7.5: return SHADE[3] if abs(dy - 9.5 - .6 * math.sin(dx)) < .6 else SHADE[0]
        reed = abs((dx * .42 + .3 * math.sin(dy * .3)) % 1 - .5) * 2
        if dy > -3 - 4 * math.sin(math.floor(dx * .42) * 2.4) and reed < .55: return SHADE[2]
        return SHADE[1] if dy > -2 else SHADE[0]
    im = shade(f)
    for x in (9, 12, 19, 22): im.putpixel((x, 18), SHADE[5])
    return outline(im, SHADE[0])


def small_shadow_call():
    im = canvas(16)
    d = ImageDraw.Draw(im)
    dog = dog_head(canvas()).resize((16, 16), Image.BOX)
    for x in range(16):
        for y in range(14):
            p = dog.getpixel((x, y))
            if p[3] > 120: im.putpixel((x, y), SHADE[4] if sum(p[:3]) > 190 else SHADE[3])
    d.line((1, 14, 14, 14), fill=SHADE[2])
    return outline(im, SHADE[0])


def small_shadow_hunt():
    im = canvas(16)
    d = ImageDraw.Draw(im)
    for x in (3, 7, 11): d.line((x + 3, 1, x + 1, 8), fill=SHADE[5]); d.line((x + 1, 8, x - 1, 13), fill=SHADE[4])
    return outline(im, SHADE[0])


def small_shadow_merge():
    im = canvas(16)
    d = ImageDraw.Draw(im)
    for x in (2, 7, 12): d.rectangle((x, 11, x + 1, 13), fill=SHADE[3]); d.line((x, 10, 7, 7), fill=SHADE[3])
    d.rectangle((5, 4, 10, 8), fill=SHADE[4])
    for x0, x1 in ((5, 2), (10, 13)): d.line((x0, 4, x1, 1), fill=PAPER[3])
    return outline(im, SHADE[0])


def small_wheel():
    return outline(wheel_of(canvas(16), (7.5, 7.5), 4.4, math.pi / 8), BROWN)


def icon_maximum():
    """All of it at once: a burst in the octagon of the HUD button. The same on both sides of every axis, so it reads as nothing but a burst."""
    def f(dx, dy):
        r, a = math.hypot(dx, dy), math.atan2(dy, dx)
        side = max(abs(dx), abs(dy), (abs(dx) + abs(dy)) * 0.7071)  # distance in an octagon
        if side < 12.2:
            ray = 9.6 * abs(math.cos(2 * a)) ** 7 + 6.6 * abs(math.sin(2 * a)) ** 12 + 1.6
            if r < 2.7:
                return rgb("FFFFFF")
            return GOLD_HI if r < ray * 0.55 else GOLD if r < ray else rgb("2A1C0A")
        if side < 14.6:
            return GOLD_HI if dx + dy < -9 else GOLD_LO if dx + dy > 9 else GOLD
        return None
    return outline(shade(f), BROWN)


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


# ---- signs of the Handbook: people from the story, each by a thing and never by a face -------------------

STEEL = [rgb(c) for c in ("2B313C", "5D6877", "98A4B3", "D3DCE6", "FFFFFF")]
WOOD = [rgb(c) for c in ("2E1C10", "5A3A20", "8A5C34", "B98650")]
SKIN = [rgb(c) for c in ("5C3524", "9C6547", "D29B74", "EFC6A0")]
NIGHT = rgb("0C0E1A")
RIM = rgb("A88256")  # the light around a dark shape, as on the portraits


def dark(im):
    """Only the shape of something nobody has met or found yet: nearly black, with a thin light around it."""
    out, solid = canvas(im.width), im.getchannel("A").point(lambda a: 255 * (a > 127))
    out.paste(rgb("0A0806"), (0, 0, *im.size), solid)
    return outline(out, RIM)


def rows(*boxes):
    """Boxes of one colour each: (x0, y0, x1, y1, colour)."""
    im = canvas()
    for x0, y0, x1, y1, colour in boxes:
        ImageDraw.Draw(im).rectangle((x0, y0, x1, y1), fill=colour)
    return im


def sign_maximum():
    """The burst of the MAX item without its octagon: here it always stands on a button."""
    def f(dx, dy):
        r, a = math.hypot(dx, dy), math.atan2(dy, dx)
        ray = 13 * abs(math.cos(2 * a)) ** 7 + 9 * abs(math.sin(2 * a)) ** 12 + 2.2
        return rgb("FFFFFF") if r < 3.4 else GOLD_HI if r < ray * 0.55 else GOLD if r < ray else None
    return outline(shade(f), BROWN)


def sign_limitless_domain():
    """Unlimited Void: a black hole with its ring of light."""
    def f(dx, dy):
        r, flat = math.hypot(dx, dy), math.hypot(dx * 0.72, dy * 3.6)
        if flat < 10.2 and (dy > -0.5 or r > 7):
            return PURPLE[4] if flat < 8.6 else PURPLE[3]
        if r < 6.4:
            return rgb("050308")
        return PURPLE[4] if r < 7.8 else PURPLE[3] if r < 9.2 else PURPLE[2] if r < 10.4 and (dx + dy < 2) else None
    im = outline(shade(f), PURPLE[0])
    for x, y, c in ((5, 5, STILL[3]), (26, 4, STILL[2]), (28, 25, STILL[3]), (4, 24, STILL[2]), (21, 28, STILL[1]), (11, 2, STILL[1])):
        im.putpixel((x, y), c)
    return im


def sign_projection_domain():
    """Time Cell Moon Palace: an eye that has a film reel for an iris."""
    flesh = [rgb(c) for c in ("2A0E14", "5A2028", "8A383E", "B45A58")]
    def f(dx, dy):
        r, lid = math.hypot(dx, dy), 8.6 * (1 - (dx / 13.6) ** 2)
        if r > 13.6: return None
        if abs(dy) > lid: return flesh[3] if abs(dy) < lid + 1.5 else flesh[2 if dx + dy < 0 else 1]
        if r < 6.8:
            if r < 2.1: return rgb("050308")
            if min(math.hypot(dx - 4.3 * math.cos(k), dy - 4.3 * math.sin(k)) for k in (math.tau * i / 6 for i in range(6))) < 1.1: return PENCIL[0]
            return PENCIL[3] if r < 3.2 else PENCIL[2] if r < 5.9 else PENCIL[1]
        return rgb("E6DCC8") if dy < 3 else rgb("B9A898")
    return outline(shade(f), flesh[0])


def sign_naoya():
    """Fair hair that is dark at its ends, a ring in the ear, and a look down on everybody."""
    im = canvas()
    skin, blond, tips, dark = [rgb(c) for c in ("F0D3BC", "CFA48E")], [rgb(c) for c in ("F3DD9A", "D3B060")], rgb("3A3226"), rgb("2A1E1A")
    polygon(im, curve([(9, 11), (23, 11), (23.4, 19), (20, 26), (16, 28.6), (12, 26), (8.6, 19)]), skin[0])
    polygon(im, curve([(20, 12), (23, 11), (23.4, 19), (20, 26), (16, 28.6), (19, 22)]), skin[1])
    polygon(im, ((5.4, 13), (8, 5.6), (13, 2.4), (19, 2.4), (24, 5.6), (26.6, 13), (25.4, 20), (23, 15), (21.4, 10.6), (18, 13.4), (15.6, 9.6), (12.4, 13.6), (10.4, 10.6), (9, 15), (6.6, 20)), blond[0])
    polygon(im, ((24, 5.6), (26.6, 13), (25.4, 20), (23, 15), (21.4, 10.6), (19.6, 6)), blond[1])
    for tip in (((6.6, 20), (5.6, 14.6), (8.9, 14.8)), ((25.4, 20), (26.4, 14.6), (23.1, 14.8)), ((12.4, 13.6), (11.2, 11.8), (13.8, 11.6)), ((18, 13.4), (16.8, 11.4), (19.4, 11.8))): polygon(im, tip, tips)
    d = ImageDraw.Draw(im)
    for x0, x1, y0, y1 in ((10, 14, 16, 18), (21, 17, 16, 18)): d.line((x0, y0, x1, y1), fill=dark)
    d.point(((12, 18), (19, 18)), fill=rgb("8A6A2A")); d.line((14, 24, 18, 23), fill=rgb("8E4A44")); d.point(((24, 21), (24, 22)), fill=GOLD)
    return outline(im, rgb("1E1712"))


def sign_gojo():
    """One very blue eye."""
    def f(dx, dy):
        lid = 8.4 * (1 - (dx / 14.6) ** 2)
        if abs(dx) > 14.4 or abs(dy) > lid:
            return None
        r = math.hypot(dx, dy)
        if dy < -lid + 1.9:
            return STILL[4]
        if r < 6.6:
            star = min(abs(dx), abs(dy)) < 0.6 and r < 4.6
            return rgb("FFFFFF") if star or r < 1.7 else BLUE[3] if r < 3.4 else BLUE[2] if r < 5.7 else BLUE[1]
        return STILL[1] if dy > lid - 1.7 else STILL[3]
    im = outline(shade(f), rgb("12305E"))
    for a, b in (((8, 7), (5, 3)), ((15, 5), (15, 1)), ((23, 7), (26, 3))):
        ImageDraw.Draw(im).line((*a, *b), fill=STILL[3])
    return im


def sign_todo():
    """A hand on its way to the other one."""
    im = outline(hand(17, 20, -90, -1, 1.0, TEAL[3], TEAL[1], TEAL[0]), TEAL[0])
    for a, b in (((3, 9), (6, 12)), ((1, 17), (5, 17)), ((3, 25), (6, 22))):
        ImageDraw.Draw(im).line((*a, *b), fill=TEAL[2], width=2)
    return im


def sign_sukuna():
    """One of his twenty fingers."""
    im = canvas()
    polygon(im, curve([(13, 3), (19, 3), (22, 8), (21.4, 16), (22, 23), (20, 29), (12, 29), (10, 23), (10.8, 16), (10, 8)]), rgb("5E2A38"))
    polygon(im, curve([(12.4, 5), (15, 4), (15, 14), (13.6, 20), (14.6, 28), (12, 28), (10.8, 22), (11.6, 16), (10.8, 9)]), rgb("8C4757"))
    polygon(im, curve([(14, 4), (18.4, 4), (20, 8), (19, 12), (13.6, 12), (12.6, 8)]), rgb("14070C"))
    d = ImageDraw.Draw(im)
    d.line((14, 5, 14, 9), fill=rgb("6B5560"))
    for y in (15, 17, 23):
        d.line((12, y, 19, y), fill=rgb("37141F"))
    d.rectangle((12, 28, 19, 29), fill=rgb("A6303F"))
    return outline(im, rgb("2A0E18"))


def sign_geto():
    """A beaten spirit, small enough to swallow."""
    def f(dx, dy):
        r, light = math.hypot(dx, dy), math.hypot(dx + 4.4, dy + 4.8)
        if r > 11.4:
            return None
        if light < 3.1:
            return rgb("EDE8FF") if light < 1.5 else rgb("8F84BC")
        swirl = math.sin(math.atan2(dy, dx) * 2 + r * 0.75)
        if r > 9.9:
            return rgb("5B5188") if dx + dy > 0 else rgb("2C2547")
        return rgb("231C3A") if swirl > 0.72 and r > 3 else rgb("0B0914")
    im = outline(shade(f), rgb("6E62A0"))
    for x, y in ((4, 5), (27, 8), (28, 26), (5, 26)):
        im.putpixel((x, y), rgb("6E62A0"))
    return im


def sign_kenjaku():
    """Stitches across a forehead."""
    im = canvas()
    for x in range(2, 30):
        y = 17 - round(2.6 * (1 - ((x - 15.5) / 14) ** 2))
        im.putpixel((x, y), rgb("7A2230"))
        im.putpixel((x, y + 1), rgb("B4485A"))
    for i, x in enumerate((4, 9, 14, 19, 24)):
        y = 17 - round(2.6 * (1 - ((x + 1 - 15.5) / 14) ** 2))
        ImageDraw.Draw(im).line((x, y - 5, x + 3, y + 6), fill=CREAM, width=2)
    return outline(im, rgb("2A1013"))


def sign_toji():
    """A blade on a chain."""
    im = canvas()
    polygon(im, [(12.5, 16), (26, 1.5), (29.5, 1.5), (29.5, 5), (16, 19.5)], STEEL[2])
    polygon(im, [(14, 17.6), (29.5, 1.5), (29.5, 5), (16, 19.5)], STEEL[3])
    polygon(im, [(9, 13), (12, 11.5), (20.5, 20), (19, 23)], WOOD[2])
    polygon(im, [(4, 24.5), (11.5, 17), (15, 20.5), (7.5, 28)], WOOD[1])
    d = ImageDraw.Draw(im)
    for x, y in ((9, 27), (14, 28), (19, 27), (24, 25), (27, 21)):
        d.ellipse((x - 2, y - 2, x + 2, y + 1), outline=STEEL[2])
    return outline(im, STEEL[0])


def sign_uraume():
    """Ice."""
    def f(dx, dy):
        r, a = math.hypot(dx, dy), (math.atan2(dy, dx) + math.pi / 6) % (math.pi / 3) - math.pi / 6
        along, off = r * math.cos(a), abs(r * math.sin(a))
        if r < 2.3:
            return rgb("FFFFFF")
        if off < 0.95 and along < 14:
            return STILL[4] if along < 9 else STILL[3]
        for root in (5.4, 9.4):  # the side branches
            if 0 <= along - root < 3.4 and abs(off - (along - root) * 1.5) < 1.0:
                return STILL[2]
        return None
    return outline(shade(f), rgb("1C4A66"))


def sign_haruta():
    """A sword, and the hand that is its grip."""
    im = canvas()
    polygon(im, [(13, 16), (13, 4), (16, 0.5), (19, 4), (19, 16)], STEEL[2])
    polygon(im, [(16, 16), (16, 0.5), (19, 4), (19, 16)], STEEL[3])
    out = stack(im, rows(
        (8, 16, 23, 17, GOLD_LO), (8, 16, 23, 16, GOLD),
        (11, 18, 20, 24, SKIN[2]), (11, 25, 12, 29, SKIN[2]), (14, 25, 15, 30, SKIN[3]), (17, 25, 18, 30, SKIN[2]), (20, 24, 21, 28, SKIN[1]),
        (8, 19, 10, 20, SKIN[2]), (7, 21, 8, 24, SKIN[2]), (20, 18, 20, 23, SKIN[1]), (12, 22, 18, 22, SKIN[1])))
    return outline(out, rgb("2E1810"))


def sign_juzo():
    """The coat rack he dreamt of, in the colour of bone."""
    bone, low = rgb("E2D3B0"), rgb("A08A62")
    im = rows((15, 3, 16, 27, bone), (16, 3, 16, 27, low), (14, 1, 17, 3, bone), (13, 27, 18, 28, low))
    d = ImageDraw.Draw(im)
    for y, wide in ((6, 9), (12, 7)):
        for side in (-1, 1):
            x = 15.5 + side * wide
            d.line((15.5, y + 4, x, y + 3), fill=bone, width=2)
            d.line((x, y + 3, x, y), fill=bone, width=2)
            d.rectangle((x - 1, y - 1, x + 1, y), fill=low)
    for a in ((6, 30), (25, 30), (15, 30)):
        d.line((15.5, 26, *a), fill=bone, width=2)
    return outline(im, rgb("2C2115"))


def sign_yuji():
    """A fist."""
    skin = rows((7, 9, 25, 23, SKIN[2]), (8, 8, 24, 8, SKIN[3]), (7, 9, 24, 10, SKIN[3]), (8, 24, 24, 24, SKIN[1]), (10, 25, 22, 30, rgb("A82A18")), (10, 25, 22, 25, rgb("D8432C")))
    lines = rows((11, 9, 11, 15, SKIN[1]), (16, 9, 16, 15, SKIN[1]), (21, 9, 21, 15, SKIN[1]), (7, 16, 18, 19, SKIN[3]), (7, 20, 18, 20, SKIN[1]), (19, 16, 19, 19, SKIN[1]))
    im = outline(stack(skin, lines), SKIN[0])
    for a, b in (((4, 6), (1, 3)), ((16, 4), (16, 0)), ((28, 6), (31, 3))):
        ImageDraw.Draw(im).line((*a, *b), fill=GOLD_HI)
    return im


def sign_megumi():
    """A dog made of shadow."""
    im = canvas()
    polygon(im, [(5, 1), (12, 8), (20, 8), (27, 1), (28, 14), (25, 20), (19, 24), (18, 29), (14, 29), (13, 24), (7, 20), (4, 14)], rgb("1A2038"))
    polygon(im, [(5, 1), (12, 8), (16, 8), (16, 29), (14, 29), (13, 24), (7, 20), (4, 14)], rgb("272F52"))
    for points in ([(8, 13), (14, 16), (13, 18), (9, 16.5)], [(24, 13), (18, 16), (19, 18), (23, 16.5)]):
        polygon(im, points, STILL[4])
    polygon(im, [(14, 26), (18, 26), (17.4, 29), (14.6, 29)], NIGHT)
    return outline(im, rgb("5B78B8"))


def sign_nobara():
    """Hammer and nail."""
    im = canvas()
    polygon(im, [(6.5, 27), (19, 11), (22, 13.5), (9.5, 29.5)], WOOD[2])
    polygon(im, [(12, 7), (17, 1.5), (30, 12), (25, 17.5)], STEEL[2])
    polygon(im, [(14.5, 4.2), (17, 1.5), (30, 12), (27.4, 14.8)], STEEL[3])
    polygon(im, [(3, 5), (6.4, 2), (8.4, 4.4), (13, 15.5), (5.2, 7.6)], STEEL[3])
    polygon(im, [(1.5, 6), (6.5, 0.8), (8, 2.4), (3, 7.6)], STEEL[2])
    return outline(im, rgb("241A16"))


def sign_nanami():
    """A line, cut at seven to three."""
    im = rows((2, 13, 20, 18, rgb("E3C983")), (2, 13, 20, 14, GOLD_HI), (22, 13, 29, 18, rgb("8A7146")), (22, 13, 29, 14, rgb("B29562")))
    d = ImageDraw.Draw(im)
    for i in range(1, 10):
        if i != 7:
            d.line((2 + i * 2.72, 21, 2 + i * 2.72, 23), fill=BRONZE)
    im = outline(im, BROWN)
    d = ImageDraw.Draw(im)
    d.line((24, 4, 18, 27), fill=rgb("FFFFFF"), width=2)
    return im


def sign_maki():
    """A blade on a long pole."""
    im = canvas()
    polygon(im, [(2, 28.5), (18.5, 11), (21, 13.4), (4.4, 30.8)], rgb("7E2F36"))
    polygon(im, curve([(18, 13, 1), (17.5, 8), (21, 3.5), (30, 1, 1), (27, 9), (22, 14.4, 1)]), STEEL[2])
    polygon(im, curve([(20, 14, 1), (23, 7), (30, 1, 1), (27, 9), (22, 14.4, 1)]), STEEL[4])
    polygon(im, [(16, 11.4), (18, 9.6), (22.6, 14.2), (20.6, 16)], GOLD)
    return outline(im, rgb("22161A"))


def sign_inumaki():
    """A rice ball."""
    im = canvas()
    polygon(im, curve([(16, 3), (22, 9), (28, 20), (26.5, 26.5), (16, 28), (5.5, 26.5), (4, 20), (10, 9)]), rgb("F6F1E6"))
    polygon(im, curve([(27, 19), (26.5, 26.5), (16, 28), (6, 26.8), (16, 25.6), (23.5, 23.5)]), rgb("CFC3AE"))
    polygon(im, [(11, 18), (21, 18), (21.6, 28), (10.4, 28)], rgb("23352A"))
    polygon(im, [(11, 18), (21, 18), (21.1, 19.6), (10.9, 19.6)], rgb("3C5745"))
    return outline(im, rgb("3A3026"))


def sign_panda():
    """A paw."""
    im = canvas()
    d = ImageDraw.Draw(im)
    d.ellipse((3, 3, 28, 29), fill=rgb("EFE9DC"))
    d.ellipse((3, 3, 28, 29), outline=rgb("C2B8A4"))
    for box in ((9, 16, 22, 26), (6, 10, 10, 15), (11, 6, 15, 12), (17, 6, 21, 12), (22, 10, 26, 15)):
        d.ellipse(box, fill=rgb("17141C"))
    d.ellipse((11, 17, 15, 20), fill=rgb("3A3542"))
    return outline(im, rgb("2A2630"))


def sign_yuta():
    """The ring he wears for Rika."""
    def f(dx, dy):
        r = math.hypot(dx, (dy - 2.4) * 0.94)
        if math.hypot(dx * 0.9, dy + 10.2) < 3.3:
            return rgb("FFFFFF") if dx + dy < -11.5 else STILL[2]
        if not 7.2 < r < 11.2:
            return None
        return GOLD_HI if dx + dy < -6 and r > 8.6 else GOLD_LO if dx + dy > 9 or r < 8.4 else GOLD
    im = outline(shade(f), BROWN)
    for a, b in (((8, 5), (6, 3)), ((24, 5), (26, 3))):
        ImageDraw.Draw(im).line((*a, *b), fill=STILL[3])
    return im


def without_frame(crest_of, field):
    """The sign of a technique alone, for a button that brings its own frame."""
    im, px = crest_of(), None
    px = im.load()
    for y in range(32):
        for x in range(32):
            dx, dy = abs(x - 15.5), abs(y - 15.5)
            if px[x, y] == rgb(field) or max(dx, dy, (dx + dy) * 0.735) >= 12.9:
                px[x, y] = NONE
    return im


PEOPLE = {name[5:]: draw for name, draw in list(globals().items()) if name.startswith("sign_") and name not in ("sign_maximum", "sign_limitless_domain", "sign_projection_domain", "sign_ten_shadows_domain")}
SIGNS = {
    "sign_limitless": lambda: without_frame(crest_limitless, "14122C"), "sign_shrine": lambda: without_frame(crest_shrine, "2E0B13"),
    "sign_boogie_woogie": lambda: without_frame(crest_boogie_woogie, "0B2E2D"), "maximum": sign_maximum, "domain_limitless": sign_limitless_domain,
    "sign_projection": lambda: without_frame(crest_projection, "161C2E"), "domain_projection": sign_projection_domain,
    "sign_ten_shadows": lambda: without_frame(crest_ten_shadows, "0E1326"), "domain_ten_shadows": sign_ten_shadows_domain,
}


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


def small_dismantle():
    rows = ["............ww", ".........wwww.", ".......wwwwv..", ".....wwwwvv...", "....wwwwv.....", "...wwwwv......",
            "..wwwwv.......", "..wwwv........", ".wwwv.........", ".wwv..........", "wwv...........", "wv............"]
    return outline(art(rows, {"w": BONE[4], "v": BONE[1]}, 1, 2), BONE[0])


def small_cleave():
    rows = ["....w....w....", "....wvvvvw....", "....wvvvvw..ww", "...vwvvvwwww..", "...vwwwwvwv...", "wwwwwvvvvwvv..",
            "..vvwvvvvwvv..", "..vvwvvvvwvvww", "..vvwvvwwwww..", "..vwwwwvvwvv..", "wwwvwvvvvwvv..", "....w....w....",
            "....w....w...."]
    return outline(art(rows, {"w": BONE[4], "v": BONE[1]}, 1, 2), BONE[0])


def small_spiderweb():
    rows = ["......w......", ".w..bbwbb..w.", "..wbvvwvvbw..", "..bwvvwvvwb..", ".bvvwwwwwvvb.", ".bvvwvwvwvvb.", "wwwwwwwwwwwww"]
    return outline(art(rows + rows[-2::-1], {"w": BONE[4], "v": BONE[1], "b": BONE[2]}, 1, 2), BONE[0])


def small_fuga():
    rows = [".....f...wwwww", "..f..ff...wwww", "..ffffaa..wwww", "...ffaaaawwwww", "f..faaaaww.www", "ff.faaaww...ww",
            ".fffaawwaaa.ww", "..ffawwaaaf..w", "..ffwwaaff....", "w..wwaff......", "ww.wwf........", "wwww..........",
            ".www.........."]
    return outline(art(rows, {"w": FIRE[4], "a": FIRE[2], "f": FLAME}, 1, 2), FIRE[0])


def small_clap():
    rays = art(["..r....r....r", "...r...r...r."], {"r": TEAL[4]}, 0, 1)
    rows = ["..tt.ww.ww...", ".ttkww.ww.ww.", ".tttkww.ww.w.", ".ttWkwwwwwww.", ".tttWwwwwwww.", ".ttttWwwwwww.",
            "tttttkWwwwwcc", "ccttk.kWwwccc", ".cck....wccc.", "..c.......c.."]
    hands = art(rows, {"w": TEAL[3], "W": TEAL[4], "t": TEAL[2], "c": TEAL[1], "k": TEAL[0]}, 1, 5)
    return stack(outline(rays, TEAL[1]), outline(hands, TEAL[0]))


def small_fake_clap():
    sound = art(["...rr...rr...", "..r.......r.."], {"r": TEAL[2]}, 1, 1)
    rows = ["..tt.oo.oo...", ".txxo.xo.oo..", ".txxxoxxxxxo.", ".txooxxxxxxo.", ".txoxxxxxxxo.", ".txxoxxxxxxo.",
            "txxxxoxxxxxxo", "txxt..oxxxxxo", ".tt....ooxxo.", ".........oo.."]
    hands = art(rows, {"t": TEAL[1], "o": TEAL[3], "x": HOLLOW}, 1, 5)
    return stack(outline(sound, TEAL[0]), outline(hands, TEAL[0]))


def small_partner_swap():
    rows = [".ttt..wwww....", "ttttt.....w...", "ttttt.....w...", "ttttt...wwwww.", ".ttt.....www..", "..........w...",
            "..............", "...t..........", "..ttt.....www.", ".ttttt...wwwww", "...t.....wwwww", "...t.....wwwww",
            "....tttt..www."]
    return outline(art(rows, {"w": TEAL[4], "t": TEAL[2]}, 1, 2), TEAL[0])


def small_pebble():
    rows = ["....hhhhh....", "..hhhhmmmmm..", ".hhhmmmmmmgg.", "hhhmmmmgmgglm", "hhmmmmggggllm", "ggmmmggglllmm",
            "mgggggllmllll", "mmlgglmmllll.", ".llllgmlllll.", "...lllgll...."]
    return outline(art(rows, {"h": rgb("A9B8B8"), "m": rgb("7A8C90"), "l": STONE[1], "g": TEAL[3]}, 1, 3), STONE[0])


def small_frame_run():
    im = drawn(canvas(16), pencil.stride, 3, 12, (-1, 1), PENCIL[2], PENCIL[2], PENCIL[0])
    return drawn(im, pencil.stride, 4, 15, (1, 1), FILM[4], FILM[2], FILM[0])


def small_freeze_frame():
    rows = ["kkccccccckk", "kwcccccwckk", "kkccwwwwckw"[:11], "kwcccwcccwk", "kkccwcccckk", "kwcwcccccwk", "kkcccwccckk", "kwccccwccwk", "kkcccccwckk", "kwccccccwwk", "kkccccccckk", "kwcccccccwk"]
    return outline(art(rows, {"k": FILM[1], "w": FILM[4], "c": PENCIL[3]}, 2, 2), FILM[0])


def small_missing_frame():
    rows = ["wkwk.....wkwk", "kkkk.....kkkk", "pppk.....kppp", "pppk.....kppp", "pppk.bbb.kppp", "pppk.bbb.kppp", "kkkk.bbb.kkkk", "wkwk.bbb.wkwk", ".....bbb....."]
    return outline(art(rows, {"k": FILM[1], "w": FILM[4], "p": FILM[3], "b": PENCIL[2]}, 1, 3), FILM[0])


def small_top_speed():
    rows = ["......www....", ".....w..ww...", "....w....w...", "bbb.w....w...", "....w..p..w..", "..bbw..ppp.w.", "pppppppppppp.", "..bbw..ppp.w.", "....w..p..w..", "bbb.w....w...", "....w....w...", ".....w..ww...", "......www...."]
    return outline(art(rows, {"w": rgb("E4ECF8"), "b": PENCIL[3], "p": GOLD}, 1, 1), rgb("20283C"))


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
    for i, f in enumerate((small_blue, small_red, small_infinity, small_purple, small_lock, small_clock, small_book,
                           small_dismantle, small_cleave, small_spiderweb, small_fuga,
                           small_clap, small_fake_clap, small_partner_swap, small_pebble)):
        cells[0x40 + i] = f()
    for i, f in enumerate((small_frame_run, small_freeze_frame, small_missing_frame, small_top_speed, small_shadow_call, small_shadow_hunt, small_shadow_merge, small_wheel)):
        cells[0x50 + i] = f()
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
    """Every picture on a dark and a light ground, large and at the size it has in the game."""
    white, grey, gold, sp = "FFFFFF", "AAAAAA", "FFAA00", (" ", "FFFFFF")
    lines = [
        [0x30, sp, *bar_parts(0, 0.87), (" 87  ", white), 0x40, (" Blue", white)],
        [0x31, sp, *bar_parts(0, 0.5), (" 75  ", white), 0x41, (" Red ", grey), 0x45, (" 6", white)],
        [0x30, sp, *bar_parts(1, 0.14), (" 14  ", white), 0x44, (" Red ", grey), ("Grade 3", gold)],
        [0x32, sp, *bar_parts(0, 0.7), (" 157  ", white), 0x42, (" Infinity on", white)],
        [0x33, sp, *bar_parts(2, 0.62), (" 201  ", white), 0x43, (" Hollow Purple", white)],
        [0x34, sp, *bar_parts(0, 1), (" 450  ", white), ("Exorcised. +5 XP", gold)],
        [0x30, sp, *bar_parts(0, 0.92), (" 92  ", white), 0x47, (" Dismantle", white)],
        [0x31, sp, *bar_parts(0, 0.6), (" 90  ", white), 0x48, (" Cleave ", grey), 0x45, (" 4", white)],
        [0x32, sp, *bar_parts(0, 0.8), (" 180  ", white), 0x49, (" Spiderweb", white)],
        [0x33, sp, *bar_parts(1, 0.12), (" 39  ", white), 0x4A, (" Fuga ", grey), ("needs 50", white)],
        [0x30, sp, *bar_parts(0, 1), (" 100  ", white), 0x4B, (" Clap", white)],
        [0x31, sp, *bar_parts(2, 0.75), (" 112  ", white), 0x4C, (" Fake Clap", white)],
        [0x32, sp, *bar_parts(0, 0.44), (" 99  ", white), 0x4D, (" Partner Swap", white)],
        [0x33, sp, *bar_parts(0, 0.95), (" 308  ", white), 0x4E, (" Tap to swap", white)],
    ]
    top, pitch = 660, 92
    W, H = 1500, top + pitch * ((len(lines) + 1) // 2) * 2 + 10
    im = Image.new("RGBA", (W, H), rgb("16151A"))
    d = ImageDraw.Draw(im)
    d.rectangle((W // 2, 0, W, top - 20), fill=rgb("D8D4C8"))
    for half in (0, 1):
        for i, icon in enumerate(icons.values()):
            x, y = half * W // 2 + 14 + (i % 7) * 104, 12 + (i // 7) * 146
            im.alpha_composite(icon.resize((96, 96), Image.NEAREST), (x, y))
            im.alpha_composite(icon, (x, y + 102))
        used = sheet.crop((0, 0, 240, 80))
        im.alpha_composite(used.resize((480, 160), Image.NEAREST), (half * W // 2 + 250, 462))
    im.alpha_composite(pack.resize((160, 160), Image.NEAREST), (14, 462))
    im.alpha_composite(pack.resize((56, 56), Image.BOX), (184, 566))
    # each HUD line once in a dark place and once under a bright sky
    for i, parts in enumerate(lines * 2):
        n = len(lines)
        x, y = (i % 2) * W // 2, top + pitch * (i // 2)
        d.rectangle((x, y, x + W // 2, y + pitch), fill=rgb("2C3A2A" if i < n else "BFD9E8"))
        big = hud_line(cells, parts)
        im.alpha_composite(Image.new("RGBA", (big.width + 24, big.height + 4), (0, 0, 0, 110)), (x + 8, y + 6))
        im.alpha_composite(big, (x + 20, y + 8))
        im.alpha_composite(hud_line(cells, parts, 1), (x + 20, y + 68))
    return im.convert("RGB")


def save(im, *path):
    out = os.path.join(*path)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im.save(out, optimize=True)


def main():
    icons = {
        "jjk_ui_limitless": crest_limitless(), "jjk_blue": icon_blue(), "jjk_red": icon_red(), "jjk_infinity": icon_infinity(),
        "jjk_hollow_purple": icon_purple(), "jjk_handbook": icon_handbook(), "jjk_ui_locked": icon_locked(),
        "jjk_ui_shrine": crest_shrine(), "jjk_dismantle": icon_dismantle(), "jjk_cleave": icon_cleave(),
        "jjk_spiderweb": icon_spiderweb(), "jjk_fuga": icon_fuga(), "jjk_ui_stats": icon_stats(), "jjk_ui_guide": icon_guide(),
        "jjk_ui_boogie_woogie": crest_boogie_woogie(), "jjk_clap": icon_clap(), "jjk_fake_clap": icon_fake_clap(),
        "jjk_partner_swap": icon_partner_swap(), "jjk_pebble": icon_pebble(), "jjk_ui_settings": icon_settings(),
        "jjk_ui_test": icon_test(), "jjk_maximum": icon_maximum(),
        "jjk_ui_projection": crest_projection(), "jjk_frame_run": icon_frame_run(), "jjk_freeze_frame": icon_freeze_frame(),
        "jjk_missing_frame": icon_missing_frame(), "jjk_top_speed": icon_top_speed(),
        "jjk_ui_ten_shadows": crest_ten_shadows(), "jjk_shadow_call": icon_shadow_call(), "jjk_shadow_hunt": icon_shadow_hunt(), "jjk_shadow_merge": icon_shadow_merge(), "jjk_wheel_call": icon_wheel(),
        **{f"jjk_seal_{key}": icon_seal(key) for key in FACES},
    }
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

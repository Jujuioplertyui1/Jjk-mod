#!/usr/bin/env python3
"""Every picture of the HUD: the panel at the top left and the buttons for the thumb. Same code, same pixels.

    python3 dev/tools/make_hud_art.py                 writes JJK_RP/textures/ui/jjk_hud/*.png
    python3 dev/tools/make_hud_art.py sheet.png       also a sheet to look at

The menu file picks each picture by its name, so the names are the language between the script and the HUD (make_hud.py, hud.js):
  h00-h40 health, g00-g40 the health that was just lost, c00-c40 cursed energy, m00-m20 the MAX gauge
  f0-f4 the bars' housing, k0-k4 the crest around the emblem, one per grade; t0-t3 the emblem of each technique; s0-s7 what is going on
  b<technique><move><state> a move's button, bmx<state> the MAX button
Metal is not painted but lit: a shape becomes a height map, and the light comes from the top left. All lengths are units of the panel.
"""
import functools
import math
import multiprocessing
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

import make_ui_art as art

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "JJK_RP" / "textures" / "ui" / "jjk_hud"

K = 4  # pixels of the saved picture for one unit
S = 2  # and this many times larger while drawing
PANEL = (172, 60)
CREST = (30, 28)  # the middle of the diamond
RIM, WINDOW = 23, 17  # half its diagonal, outside and inside
GEM = (30, 52)
HEAD = (60, 60)  # the crest and all that grows out of it
CUT = 8 / 12  # every end is cut at this one angle
STEPS, MAX_STEPS = 40, 20
SIDE = 24  # a button, in units; saved at K pixels each

# x0: where an empty bar begins, x1: its right end at the top; both follow the cut downwards
BARS = {
    "h": dict(x0=48, x1=168, y0=16, y1=28, empty=("2A0D13", "14070A"), fill=("FF8A78", "D9202F", "7A0B1A"), tip="FFE3D8"),
    "c": dict(x0=46, x1=150, y0=31, y1=38, empty=("0D1A30", "070C17"), fill=("A6E6FF", "2F8FF2", "123A8E"), tip="F0FBFF"),
    "m": dict(x0=39, x1=131, y0=41, y1=45, empty=("241A09", "120C04"), fill=("FFE9A8", "E2A52E", "8A5A12"), tip="FFFBEA"),
}
LEFT = 34  # the bars start here, hidden behind the crest
MARGIN = 1.7  # metal around a bar

IRON = ("131418", "4B4E59", "9AA0AF")
BRONZE = ("1E0F09", "7F4D2C", "E3A66B")
STEEL = ("1B1F28", "7C8799", "F2F7FF")
GOLD = ("2C1804", "BC7F1D", "FFE794")
VIOLET = ("14082A", "6331A6", "D3AEFF")
METALS = [IRON, BRONZE, STEEL, GOLD, VIOLET]
GEMS = ["5E636F", "B4622C", "9FD4EA", "FFC93C", "E23BFF"]


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float)


# ---------------------------------------------------------------- shapes

class Shape:
    """A mask over the panel, or over any other rectangle of units."""

    def __init__(self, size=PANEL, *polygons, origin=(0, 0)):
        self.size, self.origin = size, origin
        self.im = Image.new("L", (round(size[0] * K * S), round(size[1] * K * S)), 0)
        for points in polygons:
            self.add(points)

    def add(self, points, value=255):
        ox, oy = self.origin
        ImageDraw.Draw(self.im).polygon([((x - ox) * K * S, (y - oy) * K * S) for x, y in points], fill=value)
        return self

    def cut(self, points):
        return self.add(points, 0)

    def grown(self, units):
        out, n = Shape(self.size), round(units * K * S)
        out.im = self.im.filter(ImageFilter.MaxFilter(2 * n + 1))
        return out

    def array(self):
        return np.asarray(self.im, dtype=float) / 255


def diamond(c, r, squash=1.0):
    return [(c[0], c[1] - r), (c[0] + r * squash, c[1]), (c[0], c[1] + r), (c[0] - r * squash, c[1])]


def curve(*points, steps=18):
    """A Bezier curve of any degree."""
    out = []
    for i in range(steps + 1):
        t, row = i / steps, [np.array(p, dtype=float) for p in points]
        while len(row) > 1:
            row = [a + (b - a) * t for a, b in zip(row, row[1:])]
        out.append(tuple(row[0]))
    return out


def mirror(points):
    return [(2 * CREST[0] - x, y) for x, y in points]


def blade(base, angle, length, width, bend=0.0):
    """A feather or a horn: broad at the root, a point at the end, swept to one side."""
    a = math.radians(angle)
    along, across = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))

    def at(u, v):
        return (base[0] + along[0] * u + across[0] * v, base[1] + along[1] * u + across[1] * v)
    return curve(at(0, -width / 2), at(length * 0.55, -width * 0.62 + bend * 0.5), at(length, bend)) + \
        curve(at(length, bend), at(length * 0.5, width * 0.5 + bend * 0.35), at(0, width / 2))


# ---------------------------------------------------------------- light

def ramp(colours, t):
    dark, mid, light = (rgb(c) for c in colours)
    t = np.clip(t, 0, 1)[..., None]
    return np.where(t < 0.5, dark + (mid - dark) * t * 2, mid + (light - mid) * (t * 2 - 1))


def metal(shape, colours, depth=1.6, seed=1):
    """Metal with a bevel `depth` units wide, a dark seam around it and a few old scratches. RGBA, 0..1 alpha."""
    n, height, step = max(2, round(depth * K * S)), np.zeros(shape.im.size[::-1]), shape.im
    for i in range(n):
        height += np.asarray(step, dtype=float) / 255
        step = step.filter(ImageFilter.MinFilter(3)) if i % 2 else ImageChops.darker(
            step, ImageChops.darker(ImageChops.darker(ImageChops.offset(step, 1, 0), ImageChops.offset(step, -1, 0)),
                                    ImageChops.darker(ImageChops.offset(step, 0, 1), ImageChops.offset(step, 0, -1))))
    height = np.asarray(Image.fromarray((height / n * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(S * 0.7)), dtype=float) / 255 * n
    dy, dx = np.gradient(height)
    size = np.sqrt(dx * dx + dy * dy + 0.9)
    light = (dx * 0.55 + dy * 0.75 + 0.42) / size
    h, w = height.shape
    y = np.linspace(0, 1, h)[:, None]
    grain = np.random.default_rng(seed).normal(0, 1, (h, w))
    grain = np.asarray(Image.fromarray((np.clip(grain * 40 + 128, 0, 255)).astype("uint8")).filter(ImageFilter.BoxBlur(S * 2)), dtype=float) / 128 - 1
    tone = 0.5 + light * 0.52 - y * 0.12 + grain * 0.35 * 0.4
    colour = ramp(colours, tone)
    shine = np.clip(light - 0.82, 0, 1)[..., None] * 1.6
    colour = colour + (255 - colour) * shine
    out = np.zeros((h, w, 4))
    seam = shape.grown(0.75).array()
    out[..., :3] = rgb("08080A")
    out[..., 3] = seam
    inside = shape.array()[..., None]
    out[..., :3] = out[..., :3] * (1 - inside) + colour * inside
    return out


def flat(shape, top, bottom, alpha=1.0):
    a = shape.array()
    ys = np.where(a.any(axis=1))[0]
    h = a.shape[0]
    t = np.clip((np.arange(h) - ys[0]) / max(1, ys[-1] - ys[0]), 0, 1)[:, None, None]
    out = np.zeros((*a.shape, 4))
    out[..., :3] = rgb(top) * (1 - t) + rgb(bottom) * t
    out[..., 3] = a * alpha
    return out


def over(*layers):
    out = np.zeros_like(layers[0])
    for top in layers:
        a, b = top[..., 3:4], out[..., 3:4]
        alpha = a + b * (1 - a)
        out[..., :3] = np.where(alpha > 0, (top[..., :3] * a + out[..., :3] * b * (1 - a)) / np.maximum(alpha, 1e-6), 0)
        out[..., 3:4] = alpha
    return out


def finish(layer):
    data = np.clip(layer * [1, 1, 1, 255], 0, 255)
    data[..., :3] *= data[..., 3:4] / 255  # shrink with the colours weighted by what is there, or edges turn grey
    im = Image.fromarray(data.round().astype("uint8"), "RGBA")
    im = im.resize((im.width // S, im.height // S), Image.BOX)
    a = np.asarray(im, dtype=float)
    out = a.copy()
    out[..., :3] = np.where(a[..., 3:4] > 0, a[..., :3] * 255 / np.maximum(a[..., 3:4], 1), 0)
    return Image.fromarray(np.clip(out, 0, 255).round().astype("uint8"), "RGBA")


# ---------------------------------------------------------------- bars

def bar_box(b, share=1.0, x0=LEFT, grow=0.0):
    """The bar, or its filled part, cut at the slant."""
    end = b["x1"] if share >= 1 else b["x0"] + (b["x1"] - b["x0"]) * share
    y0, y1 = b["y0"] - grow, b["y1"] + grow
    slant = CUT * (b["y1"] - b["y0"])
    more = grow * (1 + CUT)
    return [(x0 - grow, y0), (end + more, y0), (end - slant + grow * 0.45, y1), (x0 - grow, y1)]


def bar_rect(key):
    b = BARS[key]
    return LEFT, b["y0"], b["x1"] + 1, b["y1"]


def housing(grade):
    outer, inner = Shape(), Shape()
    for b in BARS.values():
        outer.add(bar_box(b, grow=MARGIN))
    if grade >= 2:  # a blade carries on where the health bar ends
        b = BARS["h"]
        outer.add([(b["x1"] - 9, b["y0"] - MARGIN), (b["x1"] + 3.6, b["y0"] - MARGIN - (0.6 if grade == 2 else 2.4)), (b["x1"] - 1, b["y0"] + 5)])
    if grade >= 3:
        outer.add([(60, 16), (66, 13), (120, 13.4), (138, 16)])
    for b in BARS.values():
        inner.add(bar_box(b))
    shell = Shape()
    shell.im = ImageChops.subtract(outer.im, inner.im)
    layers = [metal(shell, METALS[grade], 1.1, 3 + grade)]
    for b in BARS.values():
        one = Shape(PANEL, bar_box(b))
        shade = Shape(PANEL, [(LEFT, b["y0"]), (200, b["y0"]), (200, b["y0"] + (b["y1"] - b["y0"]) * 0.22), (LEFT, b["y0"] + (b["y1"] - b["y0"]) * 0.22)])
        shade.im = ImageChops.multiply(shade.im, one.im)
        layers += [flat(one, *b["empty"], 0.94), flat(shade, "000000", "000000", 0.45)]
    if grade == 4:  # the last rank has its own metal around the bars: gold on violet
        line = Shape()
        line.im = ImageChops.subtract(Shape(PANEL, *[bar_box(b, grow=0.75) for b in BARS.values()]).im, inner.im)
        layers.append(metal(line, GOLD, 0.5, 9))
    return over(*layers)


def fill(key, step, steps, ghost=False):
    b, (x0, y0, x1, y1) = BARS[key], bar_rect(key)
    share = step / steps
    a = Shape((x1 - x0, y1 - y0), *([bar_box(b, share)] if step else []), origin=(x0, y0)).array()
    h, w = a.shape
    y, x = np.mgrid[0:h, 0:w] / (K * S)
    x, y = x + x0, y + y0
    v = (y - b["y0"]) / (b["y1"] - b["y0"])
    end = b["x0"] + (b["x1"] - b["x0"]) * share
    back = end - (y - b["y0"]) * CUT - x  # how far behind the cut
    out = np.zeros((h, w, 4))
    if ghost:
        out[..., :3] = rgb("FFE9DC") * (1 - 0.25 * v[..., None])
        out[..., 3] = a * 0.85
        return out
    tone = 1.02 - v * 0.95
    if key == "c":  # energy licks along the bar like a low flame
        tone += 0.13 * np.sin(x * 0.55 + np.sin(x * 0.21 + v * 3) * 2.2) * (1 - v)
    if key == "h":  # brushed on, not poured in
        tone += 0.055 * np.sin((x + y * 1.5) * 0.9) + 0.045 * np.sin((x + y * 1.5) * 2.3 + 1)
    full = key == "m" and step == steps
    if full:
        tone = tone * 0.6 + 0.5 + 0.12 * np.sin(x * 0.8 + v * 2)
    colour = ramp(b["fill"][::-1], tone)
    edge = np.clip(1 - (v - 0.05) / 0.13, 0, 1) * (v >= 0.05)  # the light along the top
    tip = np.clip(1 - back / (1.7 if share < 1 or full else 0.01), 0, 1) * (back > -1)
    colour += (rgb(b["tip"]) - colour) * np.maximum(edge * 0.5, tip * 0.95)[..., None]
    out[..., :3] = colour
    out[..., 3] = a
    return out


# ---------------------------------------------------------------- crest

def both(*blades):
    return [side for points in blades for side in (points, mirror(points))]


def ornaments(grade):
    """What grows out of the diamond. Behind the ring, so each piece has its own seam."""
    x, y = CREST
    if grade == 0:
        return []
    if grade == 1:
        return [[[(x - 4.6, y - 19), (x, y - 27.4), (x + 4.6, y - 19)]], [[(x - 25.6, y - 3), (x - 21, y - 6), (x - 21, y + 6), (x - 25.6, y + 3)]]]
    if grade == 2:
        horn = curve((x - 7, y + 19), (x - 31, y + 23), (x - 27, y - 9)) + curve((x - 27, y - 9), (x - 25, y + 13), (x - 12, y + 12))
        spur = curve((x - 12, y + 15), (x - 23, y + 24), (x - 28, y + 19)) + curve((x - 28, y + 19), (x - 21, y + 18), (x - 14, y + 9))
        return [both(spur), both(horn), [[(x - 5, y - 18), (x - 2.2, y - 23), (x, y - 27.6), (x + 2.2, y - 23), (x + 5, y - 18)]]]
    if grade == 3:
        feathers = [blade((x - 13, y + 9), a, l, w, b) for a, l, w, b in ((172, 16, 7, 7), (196, 17.5, 6.6, 6), (222, 17, 6, 5))]
        low = [blade((x - 10, y + 13), 150, 15, 6, 4)]
        crown = [[(x - 7.5, y - 15), (x - 6.4, y - 23), (x - 3, y - 20.5), (x, y - 28), (x + 3, y - 20.5), (x + 6.4, y - 23), (x + 7.5, y - 15)]]
        return [both(*low), both(feathers[0]), both(feathers[1]), both(feathers[2]), crown]
    flames = []
    for a, l, w, b in ((146, 17, 6, 5), (168, 19, 7.4, 8), (190, 21, 7.4, 8), (212, 20.5, 7, 7), (234, 18, 6, 6)):
        flames.append(both(blade((x - 12, y + 7), a, l, w, b)))
    crown = [curve((x - 9.5, y - 13), (x - 12, y - 21), (x - 6.2, y - 27.4)) + curve((x - 6.2, y - 27.4), (x - 7, y - 21), (x - 3, y - 20)) +
             [(x, y - 28), (x + 3, y - 20)] + mirror(curve((x - 9.5, y - 13), (x - 12, y - 21), (x - 6.2, y - 27.4)) + curve((x - 6.2, y - 27.4), (x - 7, y - 21), (x - 3, y - 20)))[::-1]]
    return [*flames, crown]


DIGITS = {
    "4": "00010 00110 01010 10010 11111 00010 00010", "3": "11110 00001 00001 01110 00001 00001 11110",
    "2": "01110 10001 00001 00110 01000 10000 11111", "1": "00100 01100 00100 00100 00100 00100 01110",
    "S": "01111 10000 10000 01110 00001 00001 11110", "M": "10001 11011 10101 10101 10001 10001 10001",
    "A": "01110 10001 10001 11111 10001 10001 10001", "X": "10001 10001 01010 00100 01010 10001 10001",
}


def write(im, text, middle, dot, colour, seam=None):
    """Letters of square dots, in pixels of the finished picture."""
    width = len(text) * 6 - 1
    x0, y0 = middle[0] - width * dot / 2, middle[1] - 7 * dot / 2
    d = ImageDraw.Draw(im)
    for grown, c in ((dot * 0.75, seam), (0, colour)):
        if c is None:
            continue
        for i, ch in enumerate(text):
            for r, row in enumerate(DIGITS[ch].split()):
                for n, bit in enumerate(row):
                    if bit == "1":
                        x, y = x0 + (i * 6 + n) * dot, y0 + r * dot
                        d.rectangle((round(x - grown), round(y - grown), round(x + dot - 1 + grown), round(y + dot - 1 + grown)), fill=c)
    return im


def crest(grade):
    layers = [metal(Shape(HEAD, *group), METALS[grade], 1.7, 20 + i) for i, group in enumerate(ornaments(grade))]
    ring = Shape(HEAD, diamond(CREST, RIM)).cut(diamond(CREST, WINDOW))
    layers.append(metal(ring, METALS[grade], 2.2, 40 + grade))
    inner = Shape(HEAD, diamond(CREST, WINDOW + 1.5)).cut(diamond(CREST, WINDOW))
    layers.append(metal(inner, GOLD if grade == 4 else METALS[grade], 0.6, 50 + grade))
    if grade >= 3:  # studs where the ring turns
        for dx, dy in ((-1, 0), (1, 0), (0, -1)):
            layers.append(metal(Shape(HEAD, diamond((CREST[0] + dx * 20, CREST[1] + dy * 20), 2.4)), GOLD if grade == 4 else STEEL, 1.1, 60))
    seat = Shape(HEAD, diamond(GEM, 7.6))
    layers.append(metal(seat, METALS[grade], 1.4, 70 + grade))
    stone = Shape(HEAD, diamond(GEM, 5.7))
    tint = rgb(GEMS[grade])
    dark = "%02x%02x%02x" % tuple(int(v * 0.32) for v in tint)
    layers.append(flat(stone, "%02x%02x%02x" % tuple(int(v * 0.72) for v in tint), dark))
    glint = Shape(HEAD, [(GEM[0], GEM[1] - 5.7), (GEM[0] - 5.7, GEM[1]), (GEM[0] - 3.6, GEM[1]), (GEM[0], GEM[1] - 3.6)])
    layers.append(flat(glint, "FFFFFF", "FFFFFF", 0.35))
    im = finish(over(*layers))
    return write(im, "4321S"[grade], (GEM[0] * K, GEM[1] * K + 0.5), 3, (255, 255, 255, 255), (10, 9, 12, 235))


def emblem(index):
    """The technique's own sign, in the window of the diamond."""
    art.crest = lambda field, *figures: art.stack(*figures)
    figure = (art.crest_limitless, art.crest_shrine, art.crest_boogie_woogie, art.crest_projection, art.crest_ten_shadows)[index]()
    size = 2 * (WINDOW + 1)
    shape = Shape((size, size), diamond((size / 2, size / 2), WINDOW + 0.6))
    top, bottom = (("2B2A5E", "0B0A1C"), ("5A1421", "17060A"), ("14524E", "061817"), ("0E3A52", "06121C"), ("222B52", "070A16"))[index]
    im = finish(flat(shape, top, bottom))
    figure = figure.resize((32 * (4 if index == 0 else 3),) * 2, Image.NEAREST)
    room = Image.new("RGBA", im.size)
    room.paste(figure, ((im.width - figure.width) // 2, (im.height - figure.height) // 2 + (4 if index == 1 else 0)), figure)
    room.putalpha(ImageChops.multiply(room.getchannel("A"), im.getchannel("A")))
    return Image.alpha_composite(im, room)


def bolt(points, width, seed):
    """A jagged line with a point at both ends."""
    rng, line = random.Random(seed), [points[0]]
    for a, b in zip(points, points[1:]):
        for t in (0.3, 0.62, 1):
            wild = 0 if t == 1 else rng.uniform(-2.2, 2.2)
            line.append((a[0] + (b[0] - a[0]) * t + wild, a[1] + (b[1] - a[1]) * t - wild * 0.6))
    n, left, right = len(line) - 1, [], []
    for i, (x, y) in enumerate(line):
        x0, y0 = line[max(0, i - 1)]
        x1, y1 = line[min(n, i + 1)]
        long = math.hypot(x1 - x0, y1 - y0) or 1
        half = width * math.sin(math.pi * (0.06 + 0.88 * i / n)) / 2
        left.append((x - (y1 - y0) / long * half, y + (x1 - x0) / long * half))
        right.append((x + (y1 - y0) / long * half, y - (x1 - x0) / long * half))
    return left + right[::-1]


def state(index):
    """Lies over the crest: nothing, Infinity, the zone, burnt out, an open domain, and three steps of speed."""
    size = HEAD
    if index == 0:
        return Image.new("RGBA", (4, 4))
    c = CREST
    if index == 1:
        lines = Shape(size)
        for r, w in ((RIM + 2.4, 0.9), (WINDOW - 1, 0.7)):
            lines.add(diamond(c, r)).cut(diamond(c, r - w))
        soft = Shape(size, diamond(c, RIM + 3.2)).cut(diamond(c, RIM - 0.2))
        return finish(over(*(flat(part.cut(diamond(GEM, 8.4)), *paint) for part, paint in ((soft, ("8FD8F2", "8FD8F2", 0.22)), (lines, ("F4FEFF", "9FE4FA"))))))
    if index == 2:
        paths = [[(c[0] - 27, c[1] + 6), (c[0] - 12, c[1] - 14), (c[0] + 2, c[1] - 27)], [(c[0] + 27, c[1] - 7), (c[0] + 13, c[1] + 13), (c[0] - 3, c[1] + 26)],
                 [(c[0] - 26, c[1] - 9), (c[0] - 8, c[1] + 4), (c[0] + 7, c[1] - 3), (c[0] + 26, c[1] + 10)]]
        glow, core = Shape(size), Shape(size)
        for i, path in enumerate(paths):
            glow.add(bolt(path, 4.6, i))
            core.add(bolt(path, 2.1, i))
        return finish(over(*(flat(part.cut(diamond(GEM, 8.4)), *paint) for part, paint in ((glow, ("FF1F3D", "B00022")), (core, ("0A0206", "0A0206"))))))
    if index > 4:
        # the rim fills up like the dial of a countdown: a third for every run in a row
        round_ = [c] + [(c[0] + 60 * math.sin(a), c[1] - 60 * math.cos(a)) for a in np.linspace(0, math.tau * (index - 4) / 3, 40)]
        rest = [c] + [(c[0] + 60 * math.sin(a), c[1] - 60 * math.cos(a)) for a in np.linspace(math.tau * (index - 4) / 3, math.tau, 40)]
        lines, soft = Shape(size, diamond(c, RIM + 2.6)).cut(diamond(c, RIM + 0.6)), Shape(size, diamond(c, RIM + 3.6)).cut(diamond(c, RIM - 0.4))
        inner = Shape(size, diamond(c, WINDOW - 0.4)).cut(diamond(c, WINDOW - 1.5))
        if index < 7:
            for part in (lines, soft, inner): part.cut(rest)
        tone = ("FFFDF4", "93B6F6") if index < 7 else ("FFFFFF", "E8DEC6")
        return finish(over(*(flat(part.cut(diamond(GEM, 8.4)), *paint) for part, paint in ((soft, ("5C86DC", "5C86DC", 0.4)), (lines, tone), (inner, tone)))))
    window = Shape(size, diamond(c, WINDOW + 0.4))
    if index == 3:
        cracks = Shape(size)
        for i, path in enumerate(([(c[0] - 13, c[1] - 3), (c[0] - 2, c[1] + 1), (c[0] + 12, c[1] - 4)], [(c[0] + 1, c[1] - 15), (c[0] - 2, c[1] + 1), (c[0] + 3, c[1] + 14)])):
            cracks.add(bolt(path, 1.5, i + 5))
        return finish(over(flat(window, "17171A", "0B0B0D", 0.72), flat(cracks, "8B8F99", "5A5D66")))
    h, w = window.array().shape
    y, x = np.mgrid[0:h, 0:w] / (K * S)
    r = np.hypot(x - c[0], (y - c[1]) * 1.02)
    ring = np.exp(-((r - 7.2) / 0.8) ** 2) + 0.4 * np.exp(-((r - 9.6) / 2.6) ** 2)
    stars = np.zeros((h, w))
    rng = random.Random(7)
    for _ in range(34):
        sx, sy = rng.uniform(c[0] - 16, c[0] + 16), rng.uniform(c[1] - 16, c[1] + 16)
        if math.hypot(sx - c[0], sy - c[1]) > 9:
            stars += np.exp(-(((x - sx) ** 2 + (y - sy) ** 2) / 0.1))
    v = np.clip(ring + stars, 0, 1)[..., None]
    out = np.zeros((h, w, 4))
    out[..., :3] = rgb("05060F") * (1 - v) + rgb("EAF4FF") * v
    out[..., 3] = window.array()
    return finish(out)


# ---------------------------------------------------------------- buttons

MOVES = [("blue", "red", "infinity", "purple"), ("dismantle", "cleave", "spiderweb", "fuga"), ("clap", "fake_clap", "partner_swap", "pebble"),
         ("frame_run", "freeze_frame", "missing_frame", "top_speed"), ("shadow_call", "shadow_hunt", "shadow_merge", "wheel")]
FIELD = [("1E2036", "0C0D16"), ("2A1318", "100709"), ("122A2A", "070F0F"), ("0F2A3C", "070F18"), ("1A2142", "080B18")]
RIMS = {0: STEEL, 1: ("0C0D10", "2C2E36", "4A4D58"), 2: ("0A1020", "27406B", "4C77B8"), 3: ("2A6072", "A9E6F7", "FFFFFF"), 4: GOLD}


@functools.cache
def plate(rim, field, alpha=0.9):
    """A square with its corners cut off at the angle of the bars."""
    def octagon(inset, corner):
        a, b = inset, SIDE - inset
        return [(a + corner, a), (b - corner, a), (b, a + corner), (b, b - corner), (b - corner, b), (a + corner, b), (a, b - corner), (a, a + corner)]
    ring = Shape((SIDE, SIDE), octagon(0.9, 5)).cut(octagon(2.5, 4.4))
    return over(flat(Shape((SIDE, SIDE), octagon(1.4, 4.8)), *field, alpha), metal(ring, rim, 0.9, 5))


def button(technique, index, state_index):
    icon = getattr(art, f"icon_{MOVES[technique][index]}")().resize((64, 64), Image.NEAREST)
    im = finish(plate(RIMS[state_index], FIELD[technique]))
    if state_index in (1, 2):
        a = np.asarray(icon, dtype=float).copy()
        grey = a[..., :3].mean(axis=2, keepdims=True)
        cold = rgb("5E86C8") if state_index == 2 else rgb("A0A0AA")
        a[..., :3] = (a[..., :3] * 0.3 + grey * 0.7) * cold / 255 * 0.62
        icon = Image.fromarray(a.round().astype("uint8"), "RGBA")
    room = Image.new("RGBA", im.size)
    room.paste(icon, ((im.width - 64) // 2, (im.height - 64) // 2), icon)
    return Image.alpha_composite(im, room)


def maximum(state_index):
    rim, field, ink, seam = [
        (BRONZE, ("1C150D", "0D0A06"), "8A6A3E", "120C05"), (GOLD, ("4A3208", "1C1203"), "FFE794", "1E1204"),
        (GOLD, ("FFE794", "D99A24"), "2A1804", None), (RIMS[1], ("17171A", "0B0B0D"), "55575F", "08080A")][state_index]
    im = finish(plate(rim, field, 0.95))
    solid = lambda h: None if h is None else (*[int(v) for v in rgb(h)], 255)
    return write(im, "MAX", (SIDE * K / 2, SIDE * K / 2 + 0.5), 4, solid(ink), solid(seam))


# ---------------------------------------------------------------- all of it

def save(im, name):
    OUT.mkdir(parents=True, exist_ok=True)
    if im.width > 8:
        im = im.quantize(48 if name[0] in "hgcm" else 128, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).convert("RGBA")
    im.save(OUT / f"{name}.png", optimize=True)
    return im


def work(job):
    """One picture. Every job stands alone, so they run side by side."""
    kind, *a = job
    if kind == "bar":
        key, name, step, steps, ghost = a
        return f"{name}{step:02}", save(finish(fill(key, step, steps, ghost)), f"{name}{step:02}")
    name = {"f": "f{}", "k": "k{}", "t": "t{}", "s": "s{}", "b": "b{}{}{}", "bmx": "bmx{}"}[kind].format(*a)
    draw = {"f": lambda g: finish(housing(g)), "k": crest, "t": emblem, "s": state, "b": button, "bmx": maximum}[kind]
    return name, save(draw(*a), name)


def main():
    jobs = [("bar", key, name, step, steps, name == "g") for key, name, steps in (("h", "h", STEPS), ("h", "g", STEPS), ("c", "c", STEPS), ("m", "m", MAX_STEPS)) for step in range(steps + 1)]
    jobs += [(kind, i) for kind, n in (("f", 5), ("k", 5), ("t", 5), ("s", 8), ("bmx", 4)) for i in range(n)]
    jobs += [("b", t, m, s) for t in range(5) for m in range(4) for s in range(5)]
    with multiprocessing.Pool(3) as pool:
        made = dict(pool.map(work, sorted(jobs, key=lambda job: job[0] not in "fk"), chunksize=4))
    made["press"] = save(finish(flat(Shape((SIDE, SIDE), [(6, 1.4), (18, 1.4), (22.6, 6), (22.6, 18), (18, 22.6), (6, 22.6), (1.4, 18), (1.4, 6)]), "FFFFFF", "FFFFFF", 0.3)), "press")
    total = sum(f.stat().st_size for f in OUT.glob("*.png"))
    print(f"{len(made)} pictures, {total // 1024} KB")
    if len(sys.argv) > 1:
        sheet(made).save(sys.argv[1])


def sheet(made):
    """All five grades with their bars at work, the techniques, the states and the buttons."""
    w, h = PANEL[0] * K, PANEL[1] * K
    out = Image.new("RGBA", (2 * w + 60, 5 * h // 2 + 730), "#2C3A34")
    shares = [(40, 40, 40, 3), (31, 26, 33, 9), (40, 12, 22, 14), (17, 17, 40, 20), (28, 9, 30, 20)]
    for i, (g, hp, ce, mx) in enumerate(shares):
        one = Image.new("RGBA", (w, h))
        for name, at in ((f"f{i}", (0, 0)), (f"g{g:02}", bar_rect("h")), (f"h{hp:02}", bar_rect("h")), (f"c{ce:02}", bar_rect("c")), (f"m{mx:02}", bar_rect("m")),
                         (f"t{i % 5}", (CREST[0] - WINDOW - 1, CREST[1] - WINDOW - 1)), (f"k{i}", (0, 0)), (f"s{(0, 1, 2, 6, 4)[i]}", (0, 0))):
            part = Image.new("RGBA", (w, h))
            part.paste(made[name], (round(at[0] * K), round(at[1] * K)))
            one = Image.alpha_composite(one, part)
        out.alpha_composite(one, (20 + (i % 2) * (w + 20), 20 + (i // 2) * (h + 14)))
    y = 20 + 3 * (h + 14) + 10
    for t in range(5):
        for m in range(4):
            out.alpha_composite(made[f"b{t}{m}{(0, 1, 2, 3)[m] if t == 0 else 4 if t == 1 else 0}"], (20 + (t % 2 * 4 + m) * 102, y + t // 2 * 104))
    for s in range(4):
        out.alpha_composite(made[f"bmx{s}"], (20 + s * 102, y + 316))
    return out


if __name__ == "__main__":
    main()

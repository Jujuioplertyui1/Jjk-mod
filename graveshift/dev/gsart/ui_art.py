"""Every picture of the interface: the Shift Book, the skill street, the cards, the HUD. Drawn at two art pixels per interface pixel."""
import math
from pathlib import Path

import numpy as np
from PIL import Image

from .core import RP, C, blobs, col, rng, save_png, write_json
from .draw import D
from .palette import BRASS, CREAM, GALV, GINGER, INK, LAMP, LEAF, NIGHT, PAPER, RUST, STEEL, TEAL, VERMIL, VIOLET, WALLP, WOOD

OUT = RP / "textures/ui/gs"
SHOTS = Path(__file__).parent / "shots"
GROUP = {"draw": VERMIL, "close": STEEL, "door": TEAL, "bell": BRASS, "sense": NIGHT, "open": WALLP}
MOVES = {"lucky_draw": "draw", "fan": "draw", "closing_time": "close", "half_shut": "close", "side_door": "door", "trapdoor": "door", "bell_ringer": "bell", "ring_out": "bell"}
SKILLS = {"draw": "draw", "extra": "draw", "loaded": "draw", "golden": "draw", "close": "close", "half": "close", "double": "close", "door": "door", "trap": "door",
          "bell": "bell", "ringout": "bell", "breath": "sense", "wind": "sense", "sense": "sense", "long": "sense", "second": "sense", "open": "open", "pity": "open", "encore": "open"}
COST = {"draw": 0, "extra": 2, "loaded": 4, "golden": 6, "close": 1, "half": 2, "double": 5, "door": 1, "trap": 3, "bell": 1, "ringout": 3, "breath": 2, "wind": 3, "sense": 0, "long": 2, "second": 4, "open": 5, "pity": 4, "encore": 5}


# ------------------------------------------------------------------ tools
def over(dst, src, x=0, y=0, k=1.0):
    """Puts a picture with soft edges on another."""
    s = src.a if isinstance(src, C) else src
    h, w = min(s.shape[0], dst.h - y), min(s.shape[1], dst.w - x)
    sy, sx = max(0, -y), max(0, -x)
    if h <= sy or w <= sx:
        return dst
    s = s[sy:h, sx:w].astype(float)
    d = dst.a[y + sy:y + h, x + sx:x + w].astype(float)
    a = s[..., 3:] / 255 * k
    b = d[..., 3:] / 255
    o = a + b * (1 - a)
    rgb = np.where(o > 0, (s[..., :3] * a + d[..., :3] * b * (1 - a)) / np.maximum(o, 1e-6), 0)
    dst.a[y + sy:y + h, x + sx:x + w] = np.dstack([rgb, o * 255]).round().clip(0, 255).astype(np.uint8)
    return dst


def shade(w, h, c0, c1, alpha0=255, alpha1=255, steps=0):
    """A vertical run from one colour to another, dithered when steps are asked for."""
    t = np.linspace(0, 1, h)[:, None].repeat(w, 1)
    if steps:
        yy, xx = np.mgrid[0:h, 0:w]
        t = np.floor(t * steps + ((xx * 2 + yy * 3) % 5) / 5 * .9) / steps
    a, b = np.array(col(c0), float), np.array(col(c1), float)
    out = a[:3] + (b[:3] - a[:3]) * t[..., None].clip(0, 1)
    return C.of(np.dstack([out, alpha0 + (alpha1 - alpha0) * t]))


def grain(c, key, k=.07, scale=5):
    n = blobs(c.w, c.h, key, scale, .3)[..., None]
    c.a[..., :3] = (c.a[..., :3] * (1 + n * k)).clip(0, 255)
    return c


def dim(c, k=.5, grey=.6):
    a = c.a.astype(float)
    g = a[..., :3].mean(-1, keepdims=True)
    a[..., :3] = (a[..., :3] * (1 - grey) + g * grey) * k
    return C.of(a.clip(0, 255))


def round_corners(c, r=4):
    for y in range(r):
        n = r - int(round(math.sqrt(max(0, r * r - (r - y - .5) ** 2))))
        for yy in (y, c.h - 1 - y):
            c.a[yy, :n] = 0
            c.a[yy, c.w - n:] = 0
    return c


def plate(w, h, mat, lv=2, rim=None, r=4, key="p"):
    """A painted metal plate: dark line, bright rim, body lit from above."""
    c = shade(w, h, mat[lv + 1], mat[max(0, lv - 1)], steps=6)
    grain(c, (key, w, h))
    c.frame(0, 0, w, h, INK[0]).frame(1, 1, w - 2, h - 2, INK[0])
    rim = rim or mat
    c.rect(2, 2, w - 4, 2, rim[5]).rect(2, 2, 2, h - 4, rim[4]).rect(2, h - 4, w - 4, 2, rim[1]).rect(w - 4, 2, 2, h - 4, rim[2])
    return round_corners(c, r)


def screws(c, mat=GALV, at=8):
    for x in (at, c.w - at - 4):
        for y in (at, c.h - at - 4):
            c.rect(x, y, 4, 4, INK[0]).rect(x, y, 3, 3, mat[4]).px(x, y, mat[6]).px(x + 2, y + 2, mat[2])
    return c


def burst(w, h, mat, lv=2, n=14, cx=.5, cy=.62, turn=.1):
    yy, xx = np.mgrid[0:h, 0:w]
    dx, dy = xx - w * cx, yy - h * cy
    ray = (np.floor((np.arctan2(dy, dx) / (2 * math.pi) + 1 + turn / n) * n * 2) % 2).astype(int)
    d = np.sqrt((dx / w) ** 2 + (dy / h) ** 2)
    a = np.array([col(mat[lv])[:3], col(mat[lv + 1])[:3]], float)[ray]
    a *= (1.25 - d[..., None] * .95).clip(.35, 1.2)
    return C.of(np.dstack([a.clip(0, 255), np.full((h, w), 255.0)]))


def shot(name, w, h, crop=None):
    im = Image.open(SHOTS / f"{name}.png").convert("RGBA")
    if crop:
        im = im.crop(crop)
    a = np.array(im).astype(float)
    a[..., :3] *= a[..., 3:] / 255  # so that edges do not darken when it shrinks
    im = Image.fromarray(a.astype(np.uint8), "RGBA").resize((w, h), Image.LANCZOS)
    a = np.array(im).astype(float)
    a[..., :3] = np.where(a[..., 3:] > 4, a[..., :3] * 255 / np.maximum(a[..., 3:], 1), 0)
    return C.of(a.clip(0, 255))


def grow(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + .5:
                out |= np.roll(np.roll(m, dy, 0), dx, 1)
    return out


def sticker(c, rim="#fff6e0", width=2):
    """Cut out with a pale edge and a dark line, like something stuck onto a poster."""
    pad = width + 2
    b = C(c.w + pad * 2, c.h + pad * 2)
    b.a[pad:-pad, pad:-pad] = c.a
    m = b.a[..., 3] > 110
    o = C(b.w, b.h)
    o.a[grow(m, width + 1)] = col(INK[0])
    o.a[grow(m, width)] = col(rim)
    return over(o, b)


def shadow(c, k=.45, blur=1):
    o = C(c.w, c.h)
    m = c.a[..., 3] > 60
    o.a[grow(m, blur)] = (6, 4, 10, int(255 * k))
    return o


def glow(w, h, cx, cy, r, c, k=.8, p=2.0):
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    a = ((1 - d).clip(0, 1) ** p) * 255 * k
    return C.of(np.dstack([np.full((h, w, 3), col(c)[:3], float), a]))


def slats(w, h, mat, lv=3, step=8, key="sl", worn=True):
    """Rolled steel, seen from the street."""
    c = C(w, h)
    for y in range(h):
        k = y % step
        c.a[y, :] = col(mat[lv + 1] if k == 0 else mat[lv - 2] if k == step - 1 else mat[lv - 1] if k == step - 2 else mat[lv])
    if worn:
        n = blobs(w, h, (key, "rust"), 7, .1)
        c.a[n > 0, :3] = (c.a[n > 0, :3] * .55 + np.array(col(RUST[4])[:3]) * .45)
    return grain(c, key, .06, 6)


def lock(d, x, y):
    d.ell(x + 4, y, x + 15, y + 14, INK[0], 4).ell(x + 5, y + 1, x + 14, y + 13, GALV[5], 2)
    d.rect(x, y + 8, 20, 15, INK[0]).rect(x + 2, y + 10, 16, 11, BRASS[3]).rect(x + 2, y + 10, 16, 3, BRASS[5]).rect(x + 2, y + 19, 16, 2, BRASS[2]).rect(x + 8, y + 13, 4, 5, INK[0])
    return d


# ------------------------------------------------------------------ skill icons, 32 x 32
def icon(k):
    d = D(32, 32)
    o = "#120c12"
    v, c, b = VERMIL, CREAM, BRASS
    ball = lambda x, y, r, f, hot="#ffffff": d.ell(x - r - 1, y - r - 1, x + r + 1, y + r + 1, o).ell(x - r, y - r, x + r, y + r, f).ell(x - r + 2, y - r + 1, x - r + 4, y - r + 3, hot)
    def drum(x, y, r):
        d.ell(x - r - 1, y - r - 1, x + r + 1, y + r + 1, o).ell(x - r, y - r, x + r, y + r, b[4])
        for i in range(8):
            d.pie(x - r + 2, y - r + 2, x + r - 2, y + r - 2, i * 45, i * 45 + 45, v[3] if i % 2 else c[5])
        d.ell(x - 2, y - 2, x + 2, y + 2, b[5])
    if k == "draw":
        drum(15, 13, 11)
        d.rect(4, 26, 23, 4, o).rect(5, 27, 21, 2, v[3]).stroke([(15, 13), (27, 9)], GALV[5], 2).rect(26, 6, 4, 5, v[4])
        ball(25, 24, 4, b[4])
    elif k == "extra":
        for x, y, f in ((4, 20, "#f6efdc"), (9, 11, "#e2452f"), (16, 7, "#f6b93a"), (23, 11, "#3f8fd0"), (27, 20, "#58b04a")):
            d.stroke([(16, 29), (x, y)], "#ffe7a3", 1)
            ball(x, y, 4, f)
        d.ell(12, 25, 20, 31, o).ell(13, 26, 19, 30, b[3])
    elif k == "loaded":
        drum(14, 16, 12)
        d.star(22, 10, 4, 10, 5, o).star(22, 10, 3, 8, 5, b[5]).star(22, 9, 1, 4, 5, "#ffffff")
    elif k == "golden":
        d.poly([(3, 14), (24, 4), (30, 17), (9, 27)], o).poly([(5, 15), (23, 6), (28, 16), (10, 25)], b[4]).poly([(5, 15), (23, 6), (24, 8), (6, 17)], b[6])
        d.star(16, 16, 2.5, 6, 5, v[3]).star(27, 5, 1, 4, 4, "#ffffff").star(6, 26, 1, 3, 4, "#ffffff")
    elif k in ("close", "half", "double"):
        x0 = 3 if k != "double" else 1
        w = 26 if k != "double" else 17
        h = 27 if k != "half" else 13
        d.rect(x0, 2, w, 28, o).rect(x0 + 2, 4, w - 4, 3, GALV[5])
        if k == "half":
            d.rect(x0 + 2, 7, w - 4, 21, LAMP[3]).rect(x0 + 2, 18, w - 4, 10, LAMP[5])
        for y in range(7, h, 4):
            d.rect(x0 + 2, y, w - 4, 3, STEEL[4]).rect(x0 + 2, y, w - 4, 1, STEEL[6])
        for i in range(0, w - 4, 6):
            d.rect(x0 + 2 + i, h, 3, 2, b[4])
        if k == "double":
            d.rect(14, 8, 17, 22, o).rect(16, 10, 13, 3, GALV[5])
            for y in range(13, 27, 4):
                d.rect(16, y, 13, 3, v[3]).rect(16, y, 13, 1, v[5])
        if k == "half":
            d.stroke([(4, 30), (10, 24), (20, 24)], o, 3)
    elif k == "door":
        d.rect(6, 2, 20, 28, o).rect(8, 4, 16, 24, LAMP[5]).poly([(8, 4), (18, 8), (18, 31), (8, 28)], o).poly([(9, 5), (17, 9), (17, 29), (9, 27)], TEAL[3]).rect(14, 17, 2, 4, b[5])
        d.poly([(20, 14), (20, 20), (24, 17)], v[3])
    elif k == "trap":
        d.poly([(2, 19), (16, 13), (30, 19), (16, 25)], o).poly([(5, 19), (16, 15), (27, 19), (16, 23)], "#050408").poly([(2, 19), (16, 25), (16, 31), (4, 26)], STEEL[2])
        d.rect(13, 1, 6, 8, v[3]).poly([(9, 8), (23, 8), (16, 16)], v[3]).rect(14, 1, 2, 7, v[5])
    elif k in ("bell", "ringout"):
        if k == "ringout":
            for r, a in ((15, 4), (11, 5)):
                d.arc(16 - r, 15 - r, 16 + r, 15 + r, 140, 220, b[a], 2).arc(16 - r, 15 - r, 16 + r, 15 + r, -40, 40, b[a], 2)
        s = 0 if k == "bell" else 4
        d.rect(13, 1 + s, 6, 4, o).poly([(4 + s, 26 - s // 2), (8 + s, 10), (16, 4 + s), (24 - s, 10), (28 - s, 26 - s // 2)], o).poly([(7 + s, 24 - s // 2), (10 + s // 2, 11), (16, 6 + s), (22 - s // 2, 11), (25 - s, 24 - s // 2)], b[4])
        d.poly([(9 + s, 23 - s // 2), (11 + s // 2, 12), (15, 8 + s), (14, 23 - s // 2)], b[6]).rect(7 + s, 20 - s // 2, 18 - s * 2, 2, b[2]).ell(13, 24 - s // 2, 19, 30 - s // 2, o).ell(14, 25 - s // 2, 18, 29 - s // 2, GALV[5])
    elif k in ("breath", "wind"):
        if k == "breath":
            for x, y, r in ((9, 12, 7), (22, 16, 9)):
                d.ell(x - r, y - r, x + r, y + r + 2, o).ell(x - r + 2, y - r + 2, x + r - 2, y + r, v[4]).ell(x - r + 4, y - r + 4, x + r - 4, y + r - 2, LAMP[5])
                d.rect(x - 3, y - r - 2, 7, 3, INK[4]).rect(x - 3, y + r + 1, 7, 3, INK[4])
            d.rect(3, 25, 8, 2, "#ffffff").rect(6, 22, 2, 8, "#ffffff")
        else:
            for y, l, r in ((9, 22, 5), (16, 27, 4), (23, 18, 4)):
                d.stroke([(3, y), (l - r, y)], "#ffffff", 2).arc(l - r * 2, y - r * 2, l, y, -90, 90, "#ffffff", 2)
            d.stroke([(3, 12), (14, 12)], NIGHT[6], 1).stroke([(3, 19), (20, 19)], NIGHT[6], 1)
    elif k in ("sense", "long", "second"):
        d.poly([(1, 16), (8, 9), (16, 6), (24, 9), (31, 16), (24, 23), (16, 26), (8, 23)], o).poly([(4, 16), (9, 11), (16, 8), (23, 11), (28, 16), (23, 21), (16, 24), (9, 21)], "#f4f8ff")
        ic = {"sense": "#4aa4e0", "long": "#58b04a", "second": "#b174f0"}[k]
        d.ell(10, 10, 22, 22, o).ell(11, 11, 21, 21, ic).ell(13, 13, 19, 19, "#101626").rect(13, 13, 3, 3, "#ffffff")
        if k == "long":
            for i in range(3):
                d.poly([(20 + i * 4, 1), (24 + i * 4, 4), (20 + i * 4, 7)], LEAF[5])
        if k == "second":
            for x in (5, 20):
                d.ell(x, 25, x + 4, 29, v[4]).ell(x + 3, 25, x + 7, 29, v[4]).poly([(x, 28), (x + 7, 28), (x + 3, 31)], v[4])
    elif k == "open":
        d.rect(1, 4, 30, 26, o).rect(3, 6, 26, 22, NIGHT[1]).rect(3, 6, 26, 5, v[3])
        for i in range(0, 26, 6):
            d.rect(3 + i, 6, 3, 5, c[5]).ell(3 + i, 9, 5 + i, 12, c[5]).ell(6 + i, 9, 8 + i, 12, v[3])
        d.rect(6, 15, 8, 13, LAMP[4]).rect(18, 15, 8, 13, LAMP[4]).rect(7, 16, 6, 11, LAMP[6]).rect(19, 16, 6, 11, LAMP[6]).star(16, 21, 2, 5, 5, b[5])
    elif k == "pity":
        d.rect(9, 2, 14, 5, o).rect(10, 3, 12, 3, b[3]).poly([(6, 9), (26, 9), (28, 13), (28, 29), (4, 29), (4, 13)], o).poly([(7, 11), (25, 11), (26, 14), (26, 27), (6, 27), (6, 14)], "#a9d6d0")
        for x, y in ((9, 24), (15, 25), (21, 24), (12, 20), (18, 20), (15, 16)):
            d.ell(x - 3, y - 3, x + 3, y + 2, o).ell(x - 2, y - 2, x + 2, y + 1, b[5])
        d.rect(8, 13, 2, 9, "#ffffff")
    elif k == "encore":
        d.rect(10, 4, 18, 5, o).rect(12, 5, 14, 3, b[5]).rect(10, 4, 4, 20, o).rect(11, 5, 2, 18, b[5]).rect(24, 4, 4, 18, o).rect(25, 5, 2, 16, b[5])
        d.ell(4, 20, 14, 28, o).ell(5, 21, 13, 27, b[4]).ell(18, 18, 28, 26, o).ell(19, 19, 27, 25, b[4])
    return d


# ------------------------------------------------------------------ the book
def waves(w, h, mat, lv, k=.5, s=14):
    """Overlapping fans, hardly lighter than what is under them."""
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    best = np.full((h, w), 99.0)
    for row in range(int(h / (s / 2)) + 4):  # the nearest fan in front wins
        cy, off = row * s / 2, (row % 2) * s
        cx = np.round((xx - off) / (2 * s)) * 2 * s + off
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / s
        best = np.where(d <= 1, d, best)
    on = ((best * 4) % 1 < .32) & (best < 2)
    c = C(w, h)
    c.a[on] = col(mat[lv])
    c.a[..., 3] = (c.a[..., 3] * k).astype(np.uint8)
    return c


def bulbs(c, pts, lit=True):
    for x, y in pts:
        if lit:
            over(c, glow(28, 28, 14, 14, 13, "#ffb84a", .55), x - 12, y - 12)
        c.rect(x - 1, y - 2, 6, 8, INK[0]).rect(x, y - 1, 4, 6, LAMP[5] if lit else INK[4]).rect(x + 1, y, 2, 2, "#fffdf0" if lit else INK[5])
    return c


def book():
    w, h = 760, 396
    c = shade(w, h, "#1d1224", "#0c0914", steps=14)
    over(c, waves(w, h, VIOLET, 2, .28))
    over(c, glow(w, h, 380, 30, 420, "#6a2a22", .5, 1.6))
    grain(c, "book", .05, 9)
    # frame of dark wood with a brass line
    for i, m in enumerate((INK[0], INK[0], WOOD[1], WOOD[3], WOOD[3], WOOD[2], WOOD[1], INK[0], BRASS[3], BRASS[1])):
        c.frame(i, i, w - 2 * i, h - 2 * i, m)
    # the awning the tabs hang from
    for i in range(0, w - 20, 24):
        m = VERMIL if (i // 24) % 2 == 0 else CREAM
        ww = min(24, w - 20 - i)
        over(c, shade(ww, 34, m[2], m[4 if m is VERMIL else 5], steps=5), 10 + i, 10)
        d = D(24, 12).ell(0, -12, 23, 11, m[3 if m is VERMIL else 4])
        over(c, C.of(d.a[:, :ww]), 10 + i, 44)
    c.rect(10, 10, w - 20, 3, INK[0])
    over(c, shade(w - 20, 16, "#000000", "#000000", 120, 0), 10, 50)
    for x in (4, w - 30):  # corner irons
        for y in (4, h - 30):
            over(c, plate(26, 26, BRASS, 3, r=6, key=("iron", x, y)), x, y)
            c.rect(x + 9, y + 9, 8, 8, INK[0]).rect(x + 10, y + 10, 6, 6, BRASS[5]).rect(x + 12, y + 10, 2, 6, BRASS[2])
    bulbs(c, [(48 + i * 51, 2) for i in range(14)] + [(48 + i * 51, h - 10) for i in range(14)])
    return round_corners(c, 8)


def tabs():
    from .blocks import GLYPHS
    page = np.array(Image.open(RP / "font/glyph_E4.png").convert("RGBA")) if (RP / "font/glyph_E4.png").exists() else None

    def small(name):
        i = GLYPHS.index(name)
        return shrink(C.of(page[(i // 16) * 32:(i // 16) * 32 + 32, (i % 16) * 32:(i % 16) * 32 + 32]), 20, 20)
    pic = {"moves": small("ball_gold"), "street": small("stamp"), "sense": small("eye"), "haunts": small("haunt"), "settings": small("clock"), "admin": small("star")}
    for k, p in pic.items():
        for on in (0, 1):
            c = plate(112, 42, CREAM if on else WOOD, 3 if on else 1, rim=BRASS if on else WOOD, key=("tab", k))
            if on:
                over(c, glow(112, 42, 56, 21, 60, "#ffffff", .35))
                c.rect(4, 36, 104, 2, VERMIL[3])
            for x in (14, 94):
                c.rect(x, 0, 4, 4, INK[0])
            over(c, p if on else dim(p, .8, .35), 6, 11)
            save_png(c.a, OUT / f"tab_{k}_{on}.png")


def shrink(c, w, h):
    a = c.a.astype(float)
    a[..., :3] *= a[..., 3:] / 255
    a = np.array(Image.fromarray(a.astype(np.uint8), "RGBA").resize((w, h), Image.LANCZOS)).astype(float)
    a[..., :3] = np.where(a[..., 3:] > 4, a[..., :3] * 255 / np.maximum(a[..., 3:], 1), 0)
    return C.of(a.clip(0, 255))


# ------------------------------------------------------------------ move cards, 60 x 78
def halftone(c, mat, lv=1):
    for y in range(0, c.h, 6):
        r = 2.4 * (y / c.h - .55) / .45
        if r > .5:
            for x in range((y // 6 % 2) * 3, c.w, 6):
                c.rect(x, y, math.ceil(r), math.ceil(r), mat[lv])
    return c


def poster(name, mat, w, h, box, rays=14):
    c = halftone(burst(w, h, mat, 2, rays), mat)
    bw, bh = box
    s = sticker(shot(name, bw, bh))
    x, y = (w - s.w) // 2, (h - s.h) // 2
    over(c, shadow(s), x + 4, y + 4)
    return over(c, s, x, y)


def caption(c, x, y, w, h, lit=True):
    c.rect(x, y, w, h, INK[0])
    over(c, shade(w - 4, h - 4, INK[3] if lit else INK[2], INK[1], steps=5), x + 2, y + 2)
    c.rect(x + 2, y + 2, w - 4, 1, BRASS[4] if lit else INK[4])
    return c


def cards():
    for k, g in MOVES.items():
        m = GROUP[g]
        c = C(120, 156, INK[0])
        c.rect(2, 2, 116, 152, CREAM[5]).rect(2, 2, 116, 2, "#ffffff").rect(2, 150, 116, 4, CREAM[3]).rect(114, 2, 4, 152, CREAM[3])
        c.rect(6, 6, 108, 98, INK[0])
        over(c, poster(k, m, 104, 94, (102, 89)), 8, 8)
        caption(c, 6, 106, 108, 44)
        on = round_corners(c, 5)
        save_png(on.a, OUT / f"card_{k}_on.png")
        off = dim(on, .5, .75)
        caption(off, 6, 106, 108, 44, False)
        save_png(round_corners(off, 5).a, OUT / f"card_{k}_off.png")
        s = C(120, 156, INK[0])
        s.rect(2, 2, 116, 152, GALV[2]).rect(2, 2, 116, 2, GALV[4]).rect(6, 6, 108, 98, INK[0])
        over(s, slats(104, 94, STEEL if g != "close" else GALV, 2, 10, ("card", k)), 8, 8)
        s.rect(8, 8, 104, 8, INK[1]).rect(8, 9, 104, 2, GALV[3])
        over(s, dim(shrink(C.of(over(C(104, 94), icon({"lucky_draw": "draw", "fan": "extra", "closing_time": "close", "half_shut": "half", "side_door": "door", "trapdoor": "trap", "bell_ringer": "bell", "ring_out": "ringout"}[k]), 36, 24).a), 104, 94), .55, .8), 8, 2, .55)
        for i in range(0, 104, 16):  # the bottom rail
            s.rect(8 + i, 96, 8, 6, BRASS[3]).rect(16 + i, 96, 8, 6, INK[0])
        d = D(120, 156)
        lock(d, 50, 54)
        over(s, d)
        caption(s, 6, 106, 108, 44, False)
        save_png(round_corners(s, 5).a, OUT / f"card_{k}_shut.png")
    # the big one: the street itself
    im = Image.open(SHOTS / "street.png").convert("RGBA").crop((66, 46, 454, 506)).resize((204, 242), Image.LANCZOS)
    c = C(216, 256, INK[0])
    c.rect(2, 2, 212, 252, BRASS[4]).rect(2, 2, 212, 2, BRASS[6]).rect(2, 250, 212, 4, BRASS[2]).rect(210, 2, 4, 252, BRASS[2])
    c.rect(4, 5, 208, 246, INK[0])
    over(c, C.of(np.array(im)), 6, 7)
    over(c, glow(204, 242, 102, 90, 150, "#ffb04a", .3), 6, 7)
    over(c, shade(204, 96, "#000000", "#08050c", 0, 245), 6, 153)
    bulbs(c, [(16 + i * 26, 4) for i in range(8)])
    caption(c, 12, 196, 192, 50)
    save_png(round_corners(c, 6).a, OUT / "card_domain_on.png")
    off = dim(c, .42, .7)
    caption(off, 12, 196, 192, 50, False)
    save_png(round_corners(off, 6).a, OUT / "card_domain_off.png")
    s = C(216, 256, INK[0])
    s.rect(2, 2, 212, 252, GALV[2]).rect(4, 5, 208, 246, INK[0])
    over(s, slats(204, 242, WALLP, 3, 12, "domain"), 6, 7)
    d = D(216, 256)
    d.star(108, 92, 24, 62, 5, INK[0]).star(108, 92, 22, 56, 5, BRASS[3]).star(108, 92, 12, 34, 5, BRASS[2])
    over(s, d, k=.7)
    d = D(216, 256)
    lock(d, 98, 84)
    over(s, d)
    for i in range(0, 204, 16):
        s.rect(6 + i, 184, 8, 8, BRASS[3]).rect(14 + i, 184, 8, 8, INK[0])
    caption(s, 12, 196, 192, 50, False)
    save_png(round_corners(s, 6).a, OUT / "card_domain_shut.png")
    # the strip for Hex Sense
    for st in ("on", "off", "live"):
        c = plate(216, 56, NIGHT, 2 if st != "live" else 4, rim=NIGHT if st != "live" else TEAL, key="strip")
        if st != "off":
            for r in (38, 28, 18):
                over(c, glow(216, 56, 30, 28, r, "#7fc4e8", .5, 1.1))
        over(c, icon("sense"), 14, 12)
        save_png((dim(c, .55) if st == "off" else c).a, OUT / f"strip_{st}.png")


# ------------------------------------------------------------------ skill street: shops, 46 x 29
def awning(w, mat, lit, h=12):
    c = C(w, h + 4)
    for i in range(0, w, 8):
        m = mat if (i // 8) % 2 == 0 else CREAM
        lv = (4 if m is mat else 5) if lit else (2 if m is mat else 2)
        c.rect(i, 0, 8, h - 2, m[lv]).rect(i, 0, 8, 2, m[max(0, lv - 1)]).rect(i, h - 2, 8, 2, m[max(0, lv - 1)]).rect(i + 1, h, 6, 2, m[max(0, lv - 1)])
    return c


def shops():
    for k, g in SKILLS.items():
        m = GROUP[g] if g != "sense" else NIGHT
        bright = {"draw": VERMIL, "close": STEEL, "door": TEAL, "bell": BRASS, "sense": NIGHT, "open": VIOLET}[g]
        ic = icon(k)
        for st in ("shut", "half", "on"):
            lit = st == "on"
            c = C(92, 58, INK[0])
            c.rect(1, 1, 90, 56, GALV[1]).rect(1, 1, 90, 1, GALV[3])
            # inside
            if st == "shut":
                over(c, slats(84, 42, GALV, 2, 7, ("shop", k)), 4, 12)
            else:
                over(c, shade(84, 42, LAMP[2] if lit else LAMP[1], LAMP[5] if lit else LAMP[3], steps=7), 4, 12)
                over(c, glow(84, 42, 42, 24, 40, "#fff2c0", .9 if lit else .4), 4, 12)
            if st == "half":
                over(c, slats(84, 22, STEEL, 3, 7, ("shop", k, 1)), 4, 12)
                for i in range(0, 84, 12):
                    c.rect(4 + i, 32, 6, 4, BRASS[4]).rect(10 + i, 32, 6, 4, INK[0])
                over(c, shade(84, 8, "#000000", "#000000", 120, 0), 4, 36)
            pic = sticker(ic, "#fff6e0" if lit else CREAM[3], 1) if st != "shut" else ic
            if st == "on":
                over(c, shadow(pic, .35), 30, 17)
                over(c, pic, 27, 14)
            elif st == "half":
                over(c, dim(pic, .92, .15), 8, 17)
            else:
                over(c, dim(ic, .6, .85), 8, 20, .7)
            over(c, awning(90, m if lit else m, lit or st == "half"), 1, 1)
            if not lit:
                d = D(92, 58)
                if st == "shut":
                    lock(d, 58, 24)
                else:  # a price tag
                    d.poly([(50, 36), (58, 28), (84, 28), (84, 48), (58, 48)], INK[0]).poly([(53, 37), (59, 30), (82, 30), (82, 46), (59, 46)], CREAM[5]).ell(57, 35, 60, 39, INK[0])
                    n = str(COST[k])
                    d.text(66, 32, n, VERMIL[2], 2)
                    d.star(77, 38, 2, 5, 5, VERMIL[3]) if len(n) == 1 else None
                over(c, d)
            else:
                over(c, shade(84, 6, "#000000", "#000000", 0, 110), 4, 48)
                for x in (8, 80):  # lanterns at the door
                    over(c, glow(24, 24, 12, 12, 12, "#ff9a4a", .8), x - 10, 12)
                    c.rect(x - 1, 18, 6, 9, INK[0]).rect(x, 19, 4, 7, bright[5] if g != "sense" else VERMIL[4]).rect(x + 1, 21, 2, 3, LAMP[6])
            save_png(c.a, OUT / f"shop_{k}_{st}.png")


CELL = (50, 32)


def town():
    """The building the shops are in: five floors, five bays, cables between what belongs together."""
    w, h = 508, 320
    c = shade(w, h, "#2a1d2c", "#1a1220", steps=8)
    grain(c, "town", .08, 6)
    for y in range(0, h, 12):  # bricks
        for x in range((y // 12 % 2) * 12, w, 24):
            c.rect(x, y, 23, 11, mixc("#33222e", "#2a1c28", ((x * 7 + y * 13) % 5) / 5)).rect(x, y, 23, 1, "#40303a")
    for f in range(5):
        y = f * 64
        c.rect(0, y, w, 4, WOOD[1]).rect(0, y, w, 1, WOOD[3]).rect(0, y + 4, w, 2, INK[0])
    rows = {"draw": (0, 0), "extra": (0, 1), "loaded": (0, 2), "golden": (0, 3), "close": (1, 0), "half": (1, 1), "double": (1, 2), "door": (1, 3), "trap": (1, 4), "bell": (2, 0), "ringout": (2, 1), "breath": (2, 3), "wind": (2, 4),
            "sense": (3, 0), "long": (3, 1), "second": (3, 2), "open": (4, 0), "pity": (4, 1), "encore": (4, 2)}
    taken = set(rows.values())
    # empty bays have somebody living in them
    for f in range(5):
        for b in range(5):
            if (f, b) in taken or (f >= 3 and b >= 3):
                continue
            window(c, 4 + b * 100 + 20, f * 64 + 10, (f, b))
    # cables with little lamps between shops that need each other
    for a, b in (("draw", "extra"), ("extra", "loaded"), ("loaded", "golden"), ("close", "half"), ("half", "double"), ("door", "trap"), ("bell", "ringout"), ("breath", "wind"), ("sense", "long"), ("long", "second"), ("open", "pity"), ("pity", "encore")):
        y, x = rows[a][0] * 64 + 36, 4 + rows[a][1] * 100 + 94
        c.rect(x - 4, y, 16, 4, INK[0]).rect(x - 4, y + 1, 16, 2, BRASS[3]).rect(x + 1, y - 3, 6, 10, INK[0]).rect(x + 2, y - 2, 4, 8, LAMP[4]).rect(x + 3, y, 2, 3, "#ffffff")
    d = D(w, h)  # the long cable from the drum down to the opening
    d.stroke([(3, 40), (3, 296)], INK[0], 4).stroke([(3, 40), (3, 296)], BRASS[3], 2)
    for y in (76, 140, 204, 268):
        d.ell(0, y - 5, 8, y + 5, INK[0]).ell(1, y - 4, 7, y + 4, LAMP[4]).rect(3, y - 2, 2, 3, "#ffffff")
    over(c, d)
    # the stamp card hangs where two floors are empty
    over(c, card_of_stamps(), 306, 200)
    c.frame(0, 0, w, h, INK[0]).frame(1, 1, w - 2, h - 2, BRASS[2])
    return c


def mixc(a, b, t):
    a, b = col(a), col(b)
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)


def window(c, x, y, key):
    r = rng("win", *key)
    lit = r.random() < .6
    c.rect(x, y, 56, 46, INK[0]).rect(x + 2, y + 2, 52, 42, WOOD[3]).rect(x + 5, y + 5, 46, 36, INK[0])
    over(c, shade(44, 34, LAMP[3] if lit else NIGHT[2], LAMP[1] if lit else NIGHT[1], steps=5), x + 6, y + 6)
    if lit:
        for i in (0, 1):
            d = D(44, 34)
            d.poly([(0, 0), (14, 0), (4, 20), (4, 33), (0, 33)] if not i else [(43, 0), (29, 0), (39, 20), (39, 33), (43, 33)], WALLP[4])
            over(c, d, x + 6, y + 6)
        d = D(44, 34)  # a cat, or somebody who cannot sleep
        if key[1] % 2:
            d.ell(14, 18, 26, 34, INK[1]).ell(20, 10, 30, 20, INK[1]).poly([(20, 14), (21, 6), (25, 11)], INK[1]).poly([(30, 14), (29, 6), (25, 11)], INK[1]).arc(6, 20, 20, 36, 120, 270, INK[1], 3).rect(23, 14, 2, 2, LEAF[6]).rect(27, 14, 2, 2, LEAF[6])
        else:
            d.ell(16, 8, 28, 20, INK[1]).rect(12, 20, 20, 14, INK[1])
        over(c, d, x + 6, y + 6)
    c.rect(x + 26, y + 5, 3, 36, WOOD[3]).rect(x + 5, y + 21, 46, 2, WOOD[3]).rect(x - 3, y + 44, 62, 4, WOOD[4]).rect(x - 3, y + 48, 62, 2, INK[0])


def card_of_stamps():
    c = C(196, 112, INK[0])
    over(c, shade(192, 108, CREAM[6], CREAM[4], steps=8), 2, 2)
    grain(c, "stampcard", .04, 8)
    c.rect(6, 6, 184, 1, VERMIL[3]).rect(6, 105, 184, 1, VERMIL[3]).rect(6, 6, 1, 100, VERMIL[3]).rect(189, 6, 1, 100, VERMIL[3])
    d = D(196, 112)
    for i in range(5):  # little faded stamps along the foot
        x = 26 + i * 36
        d.ell(x - 13, 74, x + 13, 100, VERMIL[3], 2).star(x, 87, 4, 9, 5, VERMIL[3])
    over(c, d, k=.28)
    return c


# ------------------------------------------------------------------ paper, buttons, rows, plates
def receipt(w=212, h=260):
    c = shade(w, h, PAPER[6], PAPER[5], steps=5)
    grain(c, "receipt", .025, 12)
    for x in range(0, w, 12):  # torn off
        for i in range(6):
            c.a[h - 6 + i, x + i:x + 12 - i] = 0
            c.a[i, x:x + 6 - i] = 0
            c.a[i, x + 6 + i:x + 12] = 0
    d = D(w, h)
    d.ell(w - 84, h - 94, w - 18, h - 28, VERMIL[3], 4).ell(w - 76, h - 86, w - 26, h - 36, VERMIL[3], 2).star(w - 51, h - 61, 8, 20, 5, VERMIL[3])
    over(c, d, k=.14)
    for y in range(40, 41):
        for x in range(12, w - 12, 6):
            c.rect(x, y, 3, 1, PAPER[2])
    c.rect(0, 8, 2, h - 16, PAPER[4]).rect(w - 2, 8, 2, h - 16, PAPER[3])
    o = C(w + 6, h + 6)
    over(o, shadow(c, .5), 5, 5)
    return over(o, c, 0, 0)


def buttons():
    for k, m, lv in (("go", VERMIL, 3), ("no", GALV, 1), ("done", LEAF, 2), ("plain", WOOD, 2)):
        c = plate(212, 52, m, lv, key=("btn", k))
        if k == "go":
            over(c, shade(200, 18, "#ffffff", "#ffffff", 70, 0), 6, 5)
        save_png(screws(c, BRASS if k in ("go", "done") else GALV, 8).a, OUT / f"btn_{k}.png")
    for k, m, glowc in (("blue", NIGHT, "#7fc4e8"), ("violet", VIOLET, "#b174f0"), ("gold", BRASS, "#ffd24a"), ("amber", WALLP, "#ffb45a"), ("none", INK, None)):
        c = plate(504, 48, m, 1 if k != "none" else 2, key=("row", k))
        if glowc:
            over(c, glow(504, 48, 26, 24, 34, glowc, .9))
            d = D(504, 48).ell(17, 15, 35, 33, INK[0]).ell(19, 17, 33, 31, glowc).ell(22, 19, 27, 24, "#ffffff")
            over(c, d)
        save_png(c.a, OUT / f"row_{k}.png")
    for on in (0, 1):
        c = plate(504, 56, WOOD, 1, key=("switch", on))
        d = D(504, 56)
        d.rect(424, 14, 64, 28, INK[0]).rect(426, 16, 60, 24, LEAF[3] if on else INK[3]).rect(426, 16, 60, 4, LEAF[2] if on else INK[1])
        x = 456 if on else 426
        d.rect(x, 12, 32, 32, INK[0]).rect(x + 2, 14, 28, 28, CREAM[5] if on else GALV[4]).rect(x + 2, 14, 28, 4, "#ffffff" if on else GALV[5]).rect(x + 2, 38, 28, 4, CREAM[3] if on else GALV[2])
        for i in (10, 15, 20):
            d.rect(x + i, 20, 2, 16, CREAM[2] if on else GALV[2])
        over(c, d)
        save_png(c.a, OUT / f"switch_{on}.png")
    for k, m in (("steel", GALV), ("red", VERMIL)):
        c = plate(164, 74, m, 1, key=("plate", k))
        for i in range(-6, 74, 12):
            d = D(14, 66).poly([(0, i + 6), (13, i), (13, i + 6), (0, i + 12)], BRASS[4])
            over(c, d, 4, 4)
        c.rect(18, 4, 2, 66, INK[0])
        save_png(c.a, OUT / f"plate_{k}.png")
    save_png(receipt().a, OUT / "receipt.png")
    save_png(receipt(212, 316).a, OUT / "receipt_tall.png")
    save_png(screws(plate(248, 56, WOOD, 2, key=("btn", "wide")), GALV, 9).a, OUT / "btn_wide.png")
    # a ring of light around what is chosen, and the finger on a button
    c = C(100, 66 * 6)
    for f in range(6):  # it breathes
        t = f / 5
        for i, (k, a) in enumerate((("#ff8a3a", 40 + 120 * t), ("#ffb84a", 130 + 125 * t), ("#ffe9a8", 255), ("#ffffff", 120 + 135 * t))):
            c.frame(i, f * 66 + i, 100 - 2 * i, 66 - 2 * i, col(k)[:3] + (int(a),))
    save_png(c.a, OUT / "chosen.png")
    rim = np.full((16, 16, 4), (255, 246, 214, 245), np.uint8); rim[2:14, 2:14] = (255, 246, 214, 26); save_png(rim, OUT / "hover.png")  # a bright rim, hardly any light inside: words stay readable
    save_png(C(8, 8, (10, 4, 8, 110)).a, OUT / "press.png")
    save_png(C(8, 8, (0, 0, 0, 255)).a, OUT / "black.png")
    for on in (0, 1):
        c = plate(36, 36, VERMIL, 3 - on, key="x")
        d = D(36, 36).stroke([(11, 11), (24, 24)], "#fff6e0", 4).stroke([(24, 11), (11, 24)], "#fff6e0", 4)
        save_png(over(c, d).a, OUT / f"close_{on}.png")


def haunts():
    for k, m in (("coinmaw", TEAL), ("crease", VERMIL), ("lodger", WALLP)):
        for known in (0, 1):
            c = C(160, 320, INK[0])
            c.rect(2, 2, 156, 316, CREAM[5] if known else GALV[2]).rect(2, 2, 156, 2, "#ffffff" if known else GALV[4]).rect(6, 6, 148, 240, INK[0])
            p = halftone(burst(144, 236, m if known else INK, 1 if k != "crease" else 2, 12), m if known else INK, 0)
            s = shot(k, 251, 220)
            x = {"coinmaw": 52, "crease": 53, "lodger": 44}[k]
            s = C.of(np.vstack([np.zeros((8, 144, 4), np.uint8), s.a[:, x:x + 144], np.zeros((8, 144, 4), np.uint8)]))
            if not known:
                s.a[s.a[..., 3] > 40, :3] = col(INK[0])[:3]
            over(p, shadow(s), 5, 5)
            over(p, s, 0, 0)
            over(c, p, 8, 8)
            if not known:
                c.text(62, 96, "?", CREAM[4], 12)
            caption(c, 6, 250, 148, 64, bool(known))
            save_png(round_corners(c, 5).a, OUT / f"haunt_{k}_{known}.png")


def ask():
    w, h = 480, 290
    c = shade(w, h, "#1b0c12", "#0a060c", steps=10)
    over(c, waves(w, h, WALLP, 3, .3))
    for i, m in enumerate((INK[0], INK[0], WOOD[2], WOOD[3], INK[0], BRASS[3])):
        c.frame(i, i, w - 2 * i, h - 2 * i, m)
    over(c, glow(w, h, 90, 110, 150, "#7fc4e8", .25))
    save_png(round_corners(c, 6).a, OUT / "ask.png")
    for k in "clerk student baker courier grandma nurse".split():
        p = C(152, 176, INK[0])
        p.rect(2, 2, 148, 172, CREAM[5]).rect(8, 8, 136, 136, INK[0])
        b = burst(132, 132, NIGHT, 2, 12)
        s = shot(k, 151, 132)
        s = C.of(s.a[:, 9:141])
        over(b, shadow(s), 3, 3)
        over(p, over(b, s), 10, 10)
        save_png(p.a, OUT / f"face_{k}.png")
    p = C(152, 176, INK[0])
    p.rect(2, 2, 148, 172, CREAM[5]).rect(8, 8, 136, 136, INK[0])
    b = burst(132, 132, WALLP, 2, 12)
    s = D(132, 132).ell(24, 24, 107, 107, CREAM[5]).ell(28, 28, 103, 103, VERMIL[3], 4).star(66, 66, 14, 34, 5, VERMIL[3])
    over(b, shadow(s), 3, 3)
    over(p, over(b, s), 10, 10)
    save_png(p.a, OUT / "face_none.png")


# ------------------------------------------------------------------ HUD
def lantern(fill, gold=False):
    """20 x 26: empty 0, half 1, full 2."""
    d = D(20, 26)
    o = "#120c12"
    m = BRASS if gold else VERMIL
    d.rect(9, 0, 2, 3, o).rect(5, 2, 10, 4, o).rect(6, 3, 8, 2, INK[5])
    d.ell(1, 4, 18, 22, o).ell(2, 5, 17, 21, INK[3])
    hot = D(20, 26)
    hot.ell(2, 5, 17, 21, m[3]).ell(4, 6, 15, 20, m[4]).ell(6, 9, 13, 18, LAMP[4]).ell(8, 11, 11, 16, "#fffbe2")
    if fill:
        y0 = 5 if fill == 2 else 13
        keep = hot.a[y0:].copy()
        part = np.zeros_like(hot.a)
        part[y0:] = keep
        over(d, part)
        if fill == 1:
            d.rect(2, 13, 16, 1, m[2])
    for y in (9, 13, 17):
        d.rect(3, y, 14, 1, (18, 12, 18, 120) if fill else INK[1])
    d.rect(5, 21, 10, 4, o).rect(6, 22, 8, 2, INK[5])
    return d


def hud():
    for n in range(22):
        c = C(218, 26)
        for i in range(10):
            f = 2 if n == 21 else max(0, min(2, n - i * 2))
            if n == 21:
                over(c, glow(30, 30, 15, 13, 15, "#ffc84a", .5), i * 22 - 5, -1)
            over(c, lantern(f, n == 21), i * 22, 0)
        save_png(c.a, OUT / f"hex_{n:02d}.png")
    # the board: three sockets, tickets, clock
    w, h = 300, 76
    c = plate(w, h, WALLP, 3, rim=BRASS, r=6, key="board")
    over(c, waves(w - 8, h - 8, WALLP, 1, .5, 10), 4, 4)
    for i in range(3):
        x = 14 + i * 40
        over(c, D(40, 40).ell(0, 0, 37, 37, INK[0]).ell(1, 1, 36, 36, BRASS[4]).ell(3, 3, 34, 34, BRASS[2]).ell(5, 5, 32, 32, INK[0]), x, 8)
    c.rect(222, 10, 66, 36, INK[0]).rect(224, 12, 62, 32, "#170a08")
    c.rect(222, 10, 66, 1, BRASS[2]).rect(222, 45, 66, 1, BRASS[5])
    bulbs(c, [(10 + i * 30, 0) for i in range(10)])
    save_png(c.a, OUT / "hud_board.png")
    balls = {"white": ("#f6efdc", "#b9aa88", "#ffffff"), "red": ("#e2452f", "#7d1a1a", "#ff9a7a"), "blue": ("#3f8fd0", "#1b4070", "#9ed8ff"), "green": ("#58b04a", "#235a2a", "#b6f08e"), "gold": ("#f6b93a", "#8a4f12", "#fff2a8")}
    for k, (f, dk, ht) in balls.items():
        d = D(28, 28).ell(0, 0, 27, 27, dk).ell(0, 0, 24, 24, f).ell(5, 4, 12, 10, ht).rect(6, 5, 3, 2, "#ffffff")
        save_png(d.a, OUT / f"hud_{k}.png")
    d = D(28, 28).ell(0, 0, 27, 27, INK[3]).ell(0, 0, 24, 24, INK[4])
    d.text(10, 7, "?", CREAM[6], 3)
    save_png(d.a, OUT / "hud_q.png")
    for n in range(13):
        c = C(196, 16)
        for i in range(12):
            x = i * 15 + (i // 3) * 5
            on = i < n
            c.rect(x, 1, 13, 14, INK[0]).rect(x + 1, 2, 11, 12, CREAM[5] if on else INK[2])
            if on:
                c.rect(x + 1, 2, 11, 3, VERMIL[3]).rect(x + 4, 7, 5, 2, VERMIL[3]).rect(x + 4, 10, 5, 2, CREAM[2])
            c.px(x, 8, (0, 0, 0, 0)).px(x + 12, 8, (0, 0, 0, 0))
        save_png(c.a, OUT / f"hud_tickets_{n:02d}.png")
    F = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}
    seg = {"a": (4, 0, 10, 4), "b": (14, 3, 4, 10), "c": (14, 15, 4, 10), "d": (4, 24, 10, 4), "e": (0, 15, 4, 10), "f": (0, 3, 4, 10), "g": (4, 12, 10, 4)}
    for n, on in F.items():
        c = C(22, 30)
        for s, (x, y, ww, hh) in seg.items():
            c.rect(x + 2, y + 1, ww, hh, "#ffb43e" if s in on else "#2a1208")
            if s in on:
                c.rect(x + 3, y + 2, ww - 2, hh - 2, "#fff0b0")
        save_png(c.a, OUT / f"hud_d{n}.png")
    for n in range(1, 5):
        c = C(92, 24)
        for i in range(4):
            d = D(23, 24).star(11, 12, 4.5, 11.5, 5, "#120c12").star(11, 12, 3.6, 9, 5, BRASS[4] if i < n else INK[3])
            if i < n:
                d.star(11, 11, 2, 5, 5, BRASS[6])
            over(c, d, i * 23, 0)
        save_png(c.a, OUT / f"hud_stars_{n}.png")
    c = C(24, 24, (14, 9, 18, 185))
    c.frame(0, 0, 24, 24, (0, 0, 0, 0)).rect(1, 1, 22, 1, col(BRASS[3])[:3] + (230,)).rect(1, 22, 22, 1, col(BRASS[1])[:3] + (230,))
    save_png(c.a, OUT / "hud_plate.png")
    write_json(OUT / "hud_plate.json", {"nineslice_size": 2, "base_size": [12, 12]})
    save_png(icon("sense").a, OUT / "hud_eye.png")
    c = plate(150, 40, BRASS, 3, rim=BRASS, r=6, key="night")
    c.rect(44, 5, 62, 30, INK[0])
    save_png(c.a, OUT / "hud_night.png")


def main():
    import shutil
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    save_png(book().a, OUT / "book.png")
    save_png(town().a, OUT / "town.png")
    tabs(), cards(), shops(), buttons(), haunts(), ask(), hud()
    fs = list(OUT.glob("*.png"))
    print(f"  interface: {len(fs)} pictures, {sum(f.stat().st_size for f in fs) // 1024} KB")


if __name__ == "__main__":
    main()

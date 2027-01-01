"""Vector shapes on a pixel canvas, without smoothing: the murals, signs and effect sheets are drawn with these."""
import math

import numpy as np
from PIL import Image, ImageDraw

from .core import C, col, rng


class D(C):
    def __init__(self, w, h, fill=(0, 0, 0, 0)):
        super().__init__(w, h, fill)

    def _do(self, fn):
        im = Image.fromarray(self.a, "RGBA")
        fn(ImageDraw.Draw(im))
        self.a = np.array(im)
        return self

    def poly(self, pts, c):
        return self._do(lambda d: d.polygon([(round(x), round(y)) for x, y in pts], fill=col(c)))

    def ell(self, x0, y0, x1, y1, c, width=0):
        return self._do(lambda d: d.ellipse([round(x0), round(y0), round(x1), round(y1)], **({"outline": col(c), "width": width} if width else {"fill": col(c)})))

    def pie(self, x0, y0, x1, y1, a0, a1, c):
        return self._do(lambda d: d.pieslice([round(x0), round(y0), round(x1), round(y1)], a0, a1, fill=col(c)))

    def arc(self, x0, y0, x1, y1, a0, a1, c, width=1):
        return self._do(lambda d: d.arc([round(x0), round(y0), round(x1), round(y1)], a0, a1, fill=col(c), width=width))

    def stroke(self, pts, c, width=1):
        return self._do(lambda d: d.line([(round(x), round(y)) for x, y in pts], fill=col(c), width=width))

    def star(self, cx, cy, r0, r1, n, c, rot=0.0):
        p = []
        for i in range(n * 2):
            r, a = (r1 if i % 2 == 0 else r0), rot + math.pi * i / n
            p.append((cx + math.sin(a) * r, cy - math.cos(a) * r))
        return self.poly(p, c)


def mural(kind, w=96, h=72):
    """Faded shop paintings for the shutters. Flat shapes, three or four colours, like a sign painter on a budget."""
    d = D(w, h)
    cream, verm, ink, teal, gold, blue, green = "#efdcae", "#c8432f", "#2a2a33", "#2f6f68", "#e0a63a", "#3c6a8c", "#5c8a4c"
    cx, cy = w / 2, h / 2
    if kind == "raffle":  # a big ball bursting out of rays
        for i in range(12):
            a0, a1 = math.radians(i * 30 - 6), math.radians(i * 30 + 8)
            d.poly([(cx, cy), (cx + math.cos(a0) * 70, cy + math.sin(a0) * 70), (cx + math.cos(a1) * 70, cy + math.sin(a1) * 70)], verm if i % 2 else gold)
        d.ell(cx - 21, cy - 21, cx + 21, cy + 21, ink).ell(cx - 18, cy - 18, cx + 18, cy + 18, cream).ell(cx - 11, cy - 12, cx - 3, cy - 5, "#ffffff")
    elif kind == "umbrella":
        d.rect(0, 0, w, h, blue)
        for i in range(9):
            d.stroke([(8 + i * 11, 4 + (i * 17) % 20), (4 + i * 11, 14 + (i * 17) % 20)], "#7fa6bd", 1)
        d.pie(cx - 32, 12, cx + 32, 76, 180, 360, ink).pie(cx - 30, 14, cx + 30, 74, 180, 360, verm)
        for i, c in enumerate((cream, verm, cream)):
            x = cx - 30 + i * 20
            if c == cream:
                d.pie(x + (0 if i == 0 else 0), 14, x + 20, 74, 180, 360, cream)
        d.rect(cx - 1, 42, 3, 20, ink).arc(cx - 9, 54, cx + 1, 66, 0, 180, ink, 3).rect(cx - 1, 8, 3, 7, ink)
    elif kind == "fish":
        d.rect(0, 0, w, h, teal)
        for y in (14, 30, 58):
            for x in range(-4, w, 16):
                d.arc(x, y, x + 12, y + 8, 180, 360, "#4f9488", 1)
        d.ell(20, 20, 70, 52, ink).ell(22, 22, 68, 50, "#9fc0c4").poly([(64, 36), (84, 20), (80, 36), (84, 52)], ink).poly([(67, 36), (81, 24), (78, 36), (81, 48)], "#9fc0c4")
        d.pie(22, 22, 68, 50, 200, 340, "#3f6c7c").ell(28, 30, 35, 37, cream).ell(30, 32, 33, 35, ink).arc(36, 28, 46, 46, 280, 80, ink, 1)
    elif kind == "ramen":
        d.rect(0, 0, w, h, "#8c2f26")
        d.pie(cx - 30, 14, cx + 30, 66, 0, 180, ink).pie(cx - 28, 16, cx + 28, 64, 0, 180, cream).rect(cx - 32, 38, 64, 4, ink).rect(cx - 12, 62, 24, 5, ink)
        for i in range(5):
            x = cx - 22 + i * 11
            d.rect(x, 50, 6, 2, verm).rect(x, 50, 2, 6, verm).rect(x + 4, 50, 2, 6, verm)
        for i in range(3):
            x = cx - 16 + i * 14
            d.stroke([(x, 34), (x + 4, 28), (x, 22), (x + 4, 14)], "#f4e6c6", 2)
        d.stroke([(cx + 8, 36), (cx + 30, 6)], gold, 2).stroke([(cx + 14, 36), (cx + 36, 8)], gold, 2)
    elif kind == "lamp":
        d.rect(0, 0, w, h, "#23304a").ell(66, 6, 82, 22, cream).ell(62, 4, 77, 19, "#23304a")
        for x, y in ((10, 12), (24, 30), (82, 40), (14, 52), (52, 8), (74, 60)):
            d.px(x, y, cream).px(x + 1, y, "#8f9bb0")
        d.rect(cx - 2, 46, 5, 26, ink).poly([(cx - 12, 46), (cx + 13, 46), (cx + 16, 22), (cx - 15, 22)], ink).poly([(cx - 9, 43), (cx + 10, 43), (cx + 12, 25), (cx - 11, 25)], gold)
        d.poly([(cx - 18, 22), (cx + 19, 22), (cx, 11)], ink).ell(cx - 4, 28, cx + 5, 41, "#fff0b8")
    elif kind == "bell":
        d.rect(0, 0, w, h, "#3f6a4c")
        for r in (34, 27):
            d.arc(cx - r, 36 - r, cx + r, 36 + r, 150, 210, cream, 2).arc(cx - r, 36 - r, cx + r, 36 + r, -30, 30, cream, 2)
        d.poly([(cx - 8, 14), (cx + 8, 14), (cx + 12, 40), (cx + 19, 50), (cx - 19, 50), (cx - 12, 40)], ink).poly([(cx - 6, 16), (cx + 6, 16), (cx + 10, 41), (cx + 15, 48), (cx - 15, 48), (cx - 10, 41)], gold)
        d.rect(cx - 2, 8, 5, 7, ink).ell(cx - 4, 50, cx + 4, 58, ink)
    elif kind == "key":
        d.rect(0, 0, w, h, "#a86b2a").ell(18, 20, 50, 52, ink).ell(21, 23, 47, 49, cream).ell(28, 30, 40, 42, "#a86b2a").rect(46, 32, 36, 8, ink).rect(46, 34, 34, 4, cream).rect(68, 38, 6, 12, ink).rect(69, 38, 4, 10, cream).rect(76, 38, 5, 9, ink)
    elif kind == "glasses":
        d.rect(0, 0, w, h, "#d8c79a")
        for x in (28, 66):
            d.ell(x - 17, 20, x + 17, 54, ink).ell(x - 13, 24, x + 13, 50, "#8fc2cf").poly([(x - 8, 42), (x + 4, 26), (x + 8, 26), (x - 4, 46)], "#d8eef0")
        d.rect(42, 32, 11, 4, ink).rect(0, 30, 12, 4, ink).rect(82, 30, 14, 4, ink)
    elif kind == "bath":
        d.rect(0, 0, w, h, "#2e5f86").pie(cx - 28, 24, cx + 28, 66, 0, 180, cream).rect(cx - 28, 43, 57, 3, cream)
        for i in range(3):
            x = cx - 16 + i * 15
            d.stroke([(x, 38), (x + 5, 30), (x - 1, 21), (x + 4, 10)], cream, 4)
    elif kind == "clock":
        d.rect(0, 0, w, h, "#6a3150").ell(cx - 27, 9, cx + 27, 63, ink).ell(cx - 24, 12, cx + 24, 60, cream)
        for i in range(12):
            a = math.radians(i * 30)
            d.rect(cx + math.sin(a) * 20 - 1, 36 - math.cos(a) * 20 - 1, 3, 3, ink)
        d.stroke([(cx, 36), (cx, 20)], ink, 3).stroke([(cx, 36), (cx + 13, 44)], verm, 3)
    elif kind == "star":
        d.rect(0, 0, w, h, "#b5392b").star(cx, cy, 12, 30, 5, ink).star(cx, cy, 10, 26, 5, gold)
    return d


def graffiti(w, h, key):
    """One loose tag. Curves, not letters."""
    d, r = D(w, h), rng("tag", key)
    c = ("#d9d2c0", "#7fc7b8", "#e0813f", "#b9a0e0")[r.integers(4)]
    x, y = w * .15, h * (.35 + .3 * r.random())
    pts = [(x, y)]
    for i in range(9):
        x += w * .08
        pts.append((x, y + (h * .22) * math.sin(i * 1.9 + r.random()) * (1 if i % 2 else -1)))
    d.stroke(pts, c, 2)
    return d

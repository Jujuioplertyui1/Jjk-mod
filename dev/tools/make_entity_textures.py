#!/usr/bin/env python3
"""Paints the acid of the Flyhead: JJK_RP/textures/entity/acid_*.png. The Flyhead itself comes from make_flyhead.py, which borrows this palette.
Deterministic, original art, no random noise.

Colour script: bruised olive back, mauve belly, one sickly accent (#C8F04A) that exists only in the eyes and the acid.
Material is entity_emissive_alpha, so ALPHA MEANS GLOW: 255 = lit normally, low = glows in the dark, 0 = cut out.
Never use alpha 0 with colour, and never use partial alpha for transparency.
UV layout matches JJK_RP/models/entity/acid_*.geo.json (box UV: right, front, left, back; top/bottom above).
Run:  python3 dev/tools/make_entity_textures.py
"""
import math
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "JJK_RP" / "textures" / "entity"

PAL = {
    # olive ramp, dark to light: shadows lean cool-mauve, lights lean warm
    "0": "#25271f", "1": "#363a2c", "2": "#434936", "3": "#525A45", "4": "#666e50", "5": "#7f8560",
    # mauve ramp
    "a": "#2b2029", "b": "#43323f", "c": "#5A4456", "d": "#6f5566",
    # mouth, teeth
    "m": "#321a25", "n": "#4a2733", "t": "#a39a78", "T": "#c4bb95", "u": "#776f57",
    # wing membrane and veins
    "w": "#77776a", "W": "#8f8e7d", "v": "#3d3b38", "x": "#5f5f55",
    # pupils
    "p": "#15160f", "q": "#2a2f17",
}
# eye and acid ramp: (colour, alpha). Lower alpha glows more.
EYE = {
    "r": ("#39451a", 230), "e": ("#7d9a2b", 130), "E": ("#a6cb38", 70), "g": ("#C8F04A", 40), "G": ("#EDFFB4", 26),
}


def rgba(hex_colour, alpha=255):
    return tuple(int(hex_colour[i:i + 2], 16) for i in (1, 3, 5)) + (alpha,)


COLOURS = {k: rgba(v) for k, v in PAL.items()} | {k: rgba(*v) for k, v in EYE.items()}


def stamp(img, x, y, rows):
    """Write rows of palette letters; '.' leaves the pixel cut out."""
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch != ".":
                img.putpixel((x + dx, y + dy), COLOURS[ch])


def box(img, u, v, origin, size, letter):
    """Paint a box-UV cube by a rule: letter(x, y, z) is asked for every pixel, in model space, so patterns run on across the edges."""
    (x0, y0, z0), (w, h, d) = origin, size

    def put(x, y, ch):
        if ch != ".":
            img.putpixel((x, y), COLOURS[ch])

    for j in range(d):
        for i in range(w):
            put(u + d + i, v + j, letter(x0 + i + 0.5, y0 + h, z0 + d - j - 0.5))  # top
            put(u + d + w + i, v + j, letter(x0 + i + 0.5, y0, z0 + j + 0.5))  # bottom
    for j in range(h):
        y = y0 + h - j - 0.5
        for i in range(d):
            put(u + i, v + d + j, letter(x0, y, z0 + d - i - 0.5))  # right side
            put(u + d + w + i, v + d + j, letter(x0 + w, y, z0 + i + 0.5))  # left side
        for i in range(w):
            put(u + d + i, v + d + j, letter(x0 + i + 0.5, y, z0))  # front
            put(u + 2 * d + w + i, v + d + j, letter(x0 + w - i - 0.5, y, z0 + d))  # back


def angle(a, b):
    """Degrees between two directions."""
    return math.degrees(math.acos(max(-1, min(1, sum(p * q for p, q in zip(a, b)) / math.hypot(*a) / math.hypot(*b)))))


def ramp(letters, k):
    """The letter at position k (0..1) of a ramp."""
    return letters[max(0, min(len(letters) - 1, int(k * len(letters))))]


def acid_spit():
    """The glob in the air: near-white where it flies to, a saturated ring around that, dark at the back. Three boxes make the ball."""
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))

    def ball(x, y, z):
        off = angle((x, y - 2.4, z), (0.25, 0.4, -1))
        swirl = (math.degrees(math.atan2(y - 2.4, x)) + z * 24) % 90 < 26 and off > 28
        return ramp("GggEEeer", off / 172 + (0.14 if swirl else 0))

    box(img, 0, 0, (-3, 0.4, -2), (6, 4, 4), ball)
    box(img, 0, 8, (-2, -0.6, -2), (4, 6, 4), ball)
    box(img, 0, 18, (-2, 0.4, -3), (4, 4, 6), ball)
    # drops that trail behind, 3, 2 and 1 pixels wide
    box(img, 20, 0, (-1.5, 0.9, 3), (3, 3, 3), lambda x, y, z: ramp("gEEe", (z - 3) / 3.2 - (y - 2.4) * 0.12))
    box(img, 20, 6, (-1, 1.4, 7), (2, 2, 2), lambda x, y, z: ramp("gE", (z - 7) / 2.2 - (y - 2.4) * 0.2))
    box(img, 20, 10, (-0.5, 1.9, 10), (1, 1, 1), lambda x, y, z: "g")
    return img


def acid_puddle():
    """Two flat sheets and three sizes of bubble. The outline is a wobbly circle, cut out; the bright pools lie in the upper sheet."""
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))

    def edge(a, phase):
        return 1 + 0.10 * math.sin(3 * a + phase) + 0.07 * math.sin(5 * a + 2.1 * phase) + 0.05 * math.sin(8 * a + 0.7)

    for j in range(24):
        for i in range(24):
            x, y = i - 11.5, j - 11.5
            d = math.hypot(x, y) / (10.2 * edge(math.atan2(y, x), 1.0))
            if d < 1:
                ch = "r" if d > 0.88 else "e" if d > 0.7 else ramp("EEe", (math.sin(x * 0.75 + math.sin(y * 0.6) * 1.4) + 1) / 2)
                img.putpixel((i, j), COLOURS[ch])
    for j in range(16):
        for i in range(16):
            x, y = i - 7.5, j - 7.5
            d = math.hypot(x, y) / (6.8 * edge(math.atan2(y, x), 2.6))
            ring = math.sin(x * 0.9 + 1.3) * math.cos(y * 0.8 - 0.4)
            if d < 1 and (d < 0.45 or ring > -0.25):
                img.putpixel((24 + i, j), COLOURS["G" if d < 0.24 else "g" if d < 0.72 else "E"])
    for u, v, size in ((0, 24, (3, 2, 3)), (12, 24, (2, 2, 2)), (20, 24, (2, 1, 2)), (28, 24, (1, 1, 1))):
        box(img, u, v, (0, 0, 0), size, lambda x, y, z: ramp("GgE", 1 - (y + (0.8 if x < 1 else 0)) / 2.4))
    return img


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for paint in (acid_spit, acid_puddle):
        path = OUT / f"{paint.__name__}.png"
        paint().save(path, optimize=True)
        print(f"wrote {path.relative_to(ROOT)}")

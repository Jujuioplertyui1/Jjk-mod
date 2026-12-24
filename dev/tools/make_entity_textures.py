#!/usr/bin/env python3
"""Paints JJK_RP/textures/entity/*.png. Deterministic, original art, no random noise.

Colour script: bruised olive back, mauve belly, one sickly accent (#C8F04A) that exists only in the eyes and the acid.
Material is entity_emissive_alpha, so ALPHA MEANS GLOW: 255 = lit normally, low = glows in the dark, 0 = cut out.
Never use alpha 0 with colour, and never use partial alpha for transparency.
UV layout matches JJK_RP/models/entity/*.geo.json (box UV: right, front, left, back; top/bottom above).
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


def flyhead():
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))

    # --- head-body 10x8x9 at (0,0) ---
    stamp(img, 9, 0, [  # top: a paler ridge runs front to back
        "2334444332",
        "2344554432",
        "3344554433",
        "3445545443",
        "3344554433",
        "2334454332",
        "2333443332",
        "1233443321",
        "1223333221",
    ])
    stamp(img, 19, 0, [  # bottom: mauve belly, darker by the mouth
        "abnmmmmnba",
        "abbnnnnbba",
        "abbbccbbba",
        "bbccccccbb",
        "bbccddccbb",
        "bbccddccbb",
        "abbccccbba",
        "aabbccbbaa",
        "aaabbbbaaa",
    ])
    side_right = [  # last column touches the face
        "223344433",
        "233444433",
        "233443332",
        "223343322",
        "122333221",
        "11223221b",
        "a1122bbbb",
        "aabbbbbba",
    ]
    stamp(img, 0, 9, side_right)
    stamp(img, 9, 9, [  # face: dark sockets, wrinkled snout, ragged upper teeth over a black-mauve mouth
        "3344554433",
        "2210330011",
        "1000230000",
        "1000340000",
        "1100341000",
        "2211331001",
        "bTmTnmTntb",
        "amumtmmuma",
    ])
    stamp(img, 19, 9, [r[::-1] for r in side_right])
    stamp(img, 28, 9, [
        "1233443321",
        "2333443332",
        "2233333322",
        "1222332221",
        "1122222211",
        "a1112211ba",
        "aabbbbbbaa",
        "aaabbbbaaa",
    ])

    # --- cranium 7x2x6 at (38,0) ---
    stamp(img, 44, 0, ["3345543", "3455554", "4455544", "3455543", "3344543", "2334432"])
    stamp(img, 51, 0, ["1" * 7] * 6)
    stamp(img, 38, 6, ["344455", "233444"])
    stamp(img, 44, 6, ["4555554", "3455543"])
    stamp(img, 51, 6, ["554443", "444332"])
    stamp(img, 57, 6, ["3445443", "2334332"])

    # --- abdomen 5x5x5 at (38,8): banded like a fly, mauve between the plates ---
    stamp(img, 43, 8, ["23432", "cdddc", "23432", "bcdcb", "12321"])
    stamp(img, 48, 8, ["abbba", "bcccb", "abbba", "bcccb", "aabaa"])
    side = ["1b2d3", "1b2c3", "1a2c2", "0a1b2", "aaabb"]
    stamp(img, 38, 13, side)
    stamp(img, 43, 13, ["11111"] * 5)
    stamp(img, 48, 13, [r[::-1] for r in side])
    stamp(img, 53, 13, ["12321", "2ddd2", "1dcd1", "1bcb1", "abbba"])

    # --- jaw 6x2x5 at (38,18): inside is wet mauve with a rim of crooked teeth ---
    stamp(img, 43, 18, ["unmmmu", "mnnnnm", "mnnnnm", "unnnnt", "tmtTmt"])
    stamp(img, 49, 18, ["abbbba", "bbccbb", "bccccb", "bbccbb", "abbbba"])
    stamp(img, 38, 23, ["1223u", "abbbb"])
    stamp(img, 43, 23, ["t2T3t2", "bbccbb"])
    stamp(img, 49, 23, ["u3221", "bbbba"])
    stamp(img, 54, 23, ["112211", "abbbba"])

    # --- big eye 6x6x3 at (0,17): faceted, hot spot high and off centre ---
    stamp(img, 3, 17, ["reeeer", "eEEEEe", "eEgEge"])
    stamp(img, 9, 17, ["rrrrrr", "reeeer", "rrerrr"])
    stamp(img, 0, 20, ["reE", "eEg", "eeE", "reE", "ree", "rrr"])
    stamp(img, 3, 20, ["reEEer", "eGGgEe", "EGgEgE", "eEgEge", "eeEgEr", "rreerr"])
    stamp(img, 9, 20, ["Eer", "gEe", "Eee", "Eer", "eer", "rrr"])
    stamp(img, 12, 20, ["rrrrrr"] * 6)

    # --- small eye 4x4x2 at (18,17) ---
    stamp(img, 20, 17, ["reer", "eEge"])
    stamp(img, 24, 17, ["rrrr", "reer"])
    stamp(img, 18, 19, ["rE", "eg", "eE", "re"])
    stamp(img, 20, 19, ["EGge", "gGgE", "EgEe", "reer"])
    stamp(img, 24, 19, ["Er", "Ee", "ee", "rr"])
    stamp(img, 26, 19, ["rrrr"] * 4)

    # --- pupils ---
    stamp(img, 30, 17, ["pppppp", "pqpppp", "pppppp"])
    stamp(img, 30, 20, ["pppp", "pppp"])

    # --- legs, two pairs painted on planes 9x6: hips at the top, kinked knees, hooked feet ---
    stamp(img, 0, 27, ["..3...3..", ".43...34.", "42.....24", "3.......3", "32.....23", ".1.....1."])
    stamp(img, 9, 27, ["...3.3...", "..43.34..", ".42...24.", ".3.....3.", "32.....23", "1.......1"])

    # --- wings: root on the left, tip on the right ---
    stamp(img, 0, 33, [
        "...vvvvvvv..",
        ".vvWwWwvWWv.",
        "vvwWwvvwwWwv",
        "vwvvvwwvwwWv",
        "vvwwwvwwvwwv",
        ".vxwwwvwwvv.",
        "..vvvxvvv...",
    ])
    stamp(img, 13, 33, [  # torn: a bite is missing from the trailing edge
        "...vvvvvv...",
        ".vvWwWwvWv..",
        "vvwWwvvwwWv.",
        "vwvvvwwvwwWv",
        "vvwwwv.wvwwv",
        ".vxwv...wvv.",
        "..vv.....v..",
    ])
    stamp(img, 0, 41, [".vvvvvv.", "vwWwvwWv", "vvvwwvwv", ".vvxvvv."])
    stamp(img, 9, 41, [".vvvvv..", "vwWwvwv.", "vvvwwvwv", ".vv.vvv."])

    # --- throat sac, a ball of three boxes: hidden inside the head until it spits. The skin is stretched so thin that the acid
    #     shines through, most where it hangs lowest; dark veins run down from the throat ---
    def sac(x, y, z):
        down = angle((x, y - 9.2, z + 0.5), (0.3, -0.9, -0.35))
        vein = (math.degrees(math.atan2(x, z + 0.5)) + down * 0.5) % 72 < 17 and down > 26
        return ramp("GgEer211", down / 150 + (0.16 if vein else 0) + (0.07 if (int(x + 9) + int(y) * 2 + int(z + 9)) % 3 == 0 else 0))

    box(img, 0, 46, (-3, 7.2, -2.5), (6, 4, 4), sac)
    box(img, 20, 46, (-2, 6.2, -2.5), (4, 6, 4), sac)
    box(img, 36, 46, (-2, 7.2, -3.5), (4, 4, 6), sac)

    # --- gob 4x3x4 at (0,56): what glows between the teeth before it leaves. Drip 1x1x1 at (16,56) ---
    box(img, 0, 56, (-2, 6, -3.8), (4, 3, 4), lambda x, y, z: ramp("GgEe", angle((x, y - 7.5, z + 1.8), (-0.3, 0.5, -1)) / 160))
    box(img, 16, 56, (0, 0, 0), (1, 1, 1), lambda x, y, z: "G" if y < 0.4 else "g")
    return img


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
    for paint in (flyhead, acid_spit, acid_puddle):
        path = OUT / f"{paint.__name__}.png"
        paint().save(path, optimize=True)
        print(f"wrote {path.relative_to(ROOT)}")

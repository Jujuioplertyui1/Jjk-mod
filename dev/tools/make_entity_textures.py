#!/usr/bin/env python3
"""Paints JJK_RP/textures/entity/*.png. Deterministic, original art, no random noise.

Colour script: bruised olive back, mauve belly, one sickly accent (#C8F04A) that exists only in the eyes.
Material is entity_emissive_alpha, so ALPHA MEANS GLOW: 255 = lit normally, low = glows in the dark, 0 = cut out.
Never use alpha 0 with colour, and never use partial alpha for transparency.
UV layout matches JJK_RP/models/entity/flyhead.geo.json (box UV: right, front, left, back; top/bottom above).
Run:  python3 dev/tools/make_entity_textures.py
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "JJK_RP" / "textures" / "entity" / "flyhead.png"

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
# eye ramp: (colour, alpha). Lower alpha glows more.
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
    return img


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    flyhead().save(OUT, optimize=True)
    print(f"wrote {OUT.relative_to(ROOT)}")

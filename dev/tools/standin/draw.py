#!/usr/bin/env python3
"""Our own drawings in the place of the few textures that a model of ours takes from the game itself.

    python3 dev/tools/standin/draw.py

The Mimic names the game's chest and villager textures, so that it looks exactly like them in every player's game. Those files belong to
Mojang and are not in this repository. Pictures we show (README, journal) are drawn with these stand-ins instead: the same places on the
sheet, everything else painted here, no pixel is theirs. Nothing of this folder goes into the pack. `preview.py --game <folder>` uses real files for a check.
"""
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent / "textures" / "entity"
CLEAR = (255, 255, 255, 0)  # cut out, and in a trade: "the clothes below show here"
NAKED = (0, 0, 0, 0)        # cut out, and in a trade: "no clothes here either"


def rgb(text):
    return (*(int(text[i:i + 2], 16) for i in (1, 3, 5)), 255)


OAK = [rgb(c) for c in "#6f5023 #83602b #967034 #a87f3e #b88f4c".split()]
FRAME = [rgb(c) for c in "#231d15 #30281d #3d3426 #4a4030".split()]
METAL = [rgb(c) for c in "#6d6d6b #8b8b88 #ababa6 #cbcbc4".split()]
SKIN = [rgb(c) for c in "#7d4f3a #94614a #aa775c #bd8b6f #cc9d81".split()]
CLOTH = [rgb(c) for c in "#3f2a20 #4f3628 #614433 #735340 #84624c".split()]
SASH = [rgb(c) for c in "#5a4a34 #75623f #90794c #a88f5c".split()]
LEATHER = [rgb(c) for c in "#3a2417 #51331f #6a4529 #835935".split()]
STEEL = [rgb(c) for c in "#3a3a3c #56565a #77777c #9b9ba0".split()]
LINEN = [rgb(c) for c in "#8d8d88 #b4b4ae #d3d3cd #ecece6".split()]
SOOT = [rgb(c) for c in "#1d1b1c #2a2829 #383537 #4a4648".split()]

# which tone of a board every pixel has; read along, one row of boards after another
GRAIN = ("22322222132222 33333332333133 22223222222322 12212222232212 32222132222222 23333233333323 22122222223222 22222321222222 "
         "33233333332333 22222223222212 21222232222223 33332333233333 22321222222222 22222222132222").split()


def boards(w, h, at=0, dim=0):
    """Planks that lie across, with a dark joint every fourth row."""
    px = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        for x in range(w):
            tone = int(GRAIN[(y + at) % 14][(x + 3 * at) % 14]) + (1 if (y + at) % 4 == 1 else 0) - (2 if (y + at) % 4 == 3 else 0) - dim
            px[y, x] = OAK[max(0, min(4, tone))]
    return px


def framed(px, light=(3, 2, 2, 1)):
    """A dark iron-bound edge: top, left, right, bottom."""
    top, left, right, bottom = light
    px[:, 0], px[:, -1], px[0], px[-1] = FRAME[left], FRAME[right], FRAME[top], FRAME[bottom]
    for x in range(2, px.shape[1] - 1, 4):
        px[0, x] = FRAME[max(0, top - 1)]
    px[0, 0] = px[0, -1] = px[-1, 0] = px[-1, -1] = FRAME[0]
    return px


def chest():
    sheet = np.zeros((64, 64, 4), np.uint8)

    def put(x, y, px):
        sheet[y:y + px.shape[0], x:x + px.shape[1]] = px

    top = framed(boards(14, 14, 1))
    under = framed(boards(14, 14, 2, 1), (1, 1, 1, 1))
    under[2:12, 2:12] = [rgb("#3a2710"), rgb("#442e14")][0]
    under[2:12:3, 2:12] = rgb("#442e14")
    put(14, 0, top), put(28, 0, under)
    rim = framed(boards(14, 14, 3), (1, 1, 1, 1))
    rim[2:12, 2:12] = rgb("#0c0a08")
    put(14, 19, rim), put(28, 19, framed(boards(14, 14, 0, 1), (1, 1, 1, 1)))
    seam = np.array([[FRAME[[0, 1, 2, 1, 2, 2, 1][(x * 3) % 7]] for x in range(14)]], np.uint8)
    for i in range(4):
        side = framed(boards(14, 5, 4 + i))
        body = framed(boards(14, 10, 1 + i))
        side[-1], body[0] = seam[0], seam[0]
        if i == 1:  # the front has a dark place behind the lock
            for y, x0, x1 in ((2, 6, 8), (3, 5, 9)):
                side[y, x0:x1] = OAK[0]
            body[1, 6:8] = body[2, 6:8] = OAK[0]
        put(14 * i, 14, side), put(14 * i, 33, body)
    lock = np.array([[METAL[2], METAL[3]], [METAL[3], METAL[2]], [METAL[1], METAL[2]], [METAL[0], METAL[1]]], np.uint8)
    put(1, 1, lock), put(4, 1, lock[:, ::-1]), put(0, 1, lock[:, :1]), put(3, 1, lock[:, 1:]), put(1, 0, lock[:1]), put(3, 0, lock[3:])
    return sheet


def tones(sheet, ramp, x, y, rows):
    """Paints rows of digits (tones of a ramp); '.' keeps what is there."""
    for j, row in enumerate(rows.split()):
        for i, c in enumerate(row):
            if c != ".":
                sheet[y + j, x + i] = ramp[int(c)]


def fill(sheet, ramp, x, y, w, h, top, bottom, seams=()):
    """A piece of cloth or skin that darkens on its way down, with a few folds."""
    for j in range(h):
        tone = top + (bottom - top) * j / max(1, h - 1)
        for i in range(w):
            t = tone - (0.8 if i in seams else 0) + (0.5 if (i * 5 + j * 3) % 11 == 0 else 0) - (0.5 if (i * 3 + j * 7) % 13 == 0 else 0)
            sheet[y + j, x + i] = ramp[max(0, min(len(ramp) - 1, round(t)))]


def villager():
    """Skin, face and the plain clothes under everything."""
    s = np.zeros((64, 64, 4), np.uint8)
    fill(s, SKIN, 8, 0, 8, 8, 3, 4), fill(s, SKIN, 16, 0, 8, 8, 1, 1)               # crown, chin
    fill(s, SKIN, 0, 8, 32, 10, 4, 2)                                               # round the head
    tones(s, SKIN, 0, 10, "...2.... ..122... ..121... ...1....")                    # ears
    tones(s, SKIN, 16, 10, "....2... ...221.. ...121.. ....1...")
    tones(s, SKIN, 8, 14, "3....... 23222232 2......2 32222223")
    for x in range(9, 15):
        s[13, x] = rgb("#2f1d14")                                                   # one long brow
    for x, inner in ((9, 10), (14, 13)):
        s[14, x], s[14, inner] = rgb("#efe9df"), rgb("#3d6a3f")                     # white and iris
    for x in range(10, 14):
        s[16, x] = rgb("#6c3a2e")                                                   # the mouth
    fill(s, SKIN, 24, 0, 12, 6, 2, 1), tones(s, SKIN, 26, 2, "12 22 22 11")         # nose
    fill(s, CLOTH, 16, 20, 28, 18, 2, 1)                                            # shirt
    fill(s, CLOTH, 0, 38, 28, 24, 2, 0, (2, 9, 12, 17, 23))                         # robe
    fill(s, CLOTH, 40, 38, 24, 8, 2, 1), fill(s, CLOTH, 44, 22, 16, 12, 2, 1)       # sleeves
    fill(s, SKIN, 44, 32, 16, 2, 3, 2)
    fill(s, LEATHER, 0, 22, 16, 16, 1, 0)                                           # legs and shoes
    return s


def plains():
    """The clothes of the plains: a brown robe with a pale sash."""
    s = np.full((64, 64, 4), CLEAR, np.uint8)
    fill(s, CLOTH, 6, 38, 16, 6, 3, 3), fill(s, CLOTH, 0, 44, 28, 18, 3, 1, (3, 8, 11, 16, 21, 25))
    fill(s, SASH, 0, 55, 28, 1, 2, 2), fill(s, SASH, 9, 44, 2, 11, 3, 1)
    fill(s, CLOTH, 40, 38, 24, 8, 3, 2, (44, 57)), fill(s, CLOTH, 44, 22, 16, 10, 3, 2)
    fill(s, SASH, 44, 31, 16, 1, 2, 1)
    return s


def trade(name):
    s = np.full((64, 64, 4), CLEAR, np.uint8)
    if name == "unskilled":
        return s
    look = {"leatherworker": (LEATHER, LEATHER, None), "toolsmith": (LEATHER, STEEL, None), "stonemason": (SOOT, SOOT, LINEN), "weaponsmith": (STEEL, LEATHER, STEEL)}[name]
    apron, straps, band = look
    fill(s, apron, 6, 48, 8, 13, 3, 1, (7,)), fill(s, straps, 0, 53, 28, 1, 1, 1)
    fill(s, straps, 7, 38, 1, 10, 2, 1), fill(s, straps, 12, 38, 1, 10, 2, 1)
    if name in ("leatherworker", "weaponsmith", "stonemason"):
        fill(s, apron, 44, 26, 16, 6, 1, 0)                                         # gloves
    if name == "toolsmith":
        fill(s, STEEL, 23, 50, 4, 2, 3, 2), fill(s, LEATHER, 24, 52, 1, 5, 3, 2)    # a hammer at the back
    if name == "stonemason":
        fill(s, band, 6, 60, 8, 1, 2, 1), fill(s, band, 44, 31, 16, 1, 2, 1)        # a pale hem, and dust on the cuffs
    if name == "weaponsmith":
        fill(s, band, 32, 11, 32, 1, 0, 0), fill(s, band, 44, 12, 3, 3, 0, 0)       # a patch over one eye
    return s


def badge():
    s = np.full((64, 64, 4), CLEAR, np.uint8)
    tones(s, METAL, 10, 53, ".12. 1332 0221 .01.")
    return s


def save(px, path):
    path = OUT / path
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(px).save(path, optimize=True)


def main():
    save(chest(), "chest/normal.png")
    save(villager(), "villager2/villager.png")
    save(plains(), "villager2/biomes/biome_plains.png")
    save(badge(), "villager2/levels/level_stone.png")
    for name in ("unskilled", "leatherworker", "toolsmith", "weaponsmith", "stonemason"):
        save(trade(name), f"villager2/professions/{name}.png")


if __name__ == "__main__":
    main()

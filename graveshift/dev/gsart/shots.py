"""Cuts the model pictures out of the previewer's sheets (drawn once on black, once on white) and keeps them next to this file.

    cd dev/preview && BG=#000000 node render.mjs k.png sheets/ui_shots.mjs && BG=#ffffff node render.mjs w.png sheets/ui_shots.mjs   (and again with FACES=1)
    cd dev && python3 -m gsart.shots <folder with shots_k.png shots_w.png faces_k.png faces_w.png shots_street.png>
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).parent / "shots"
SHOTS = "lucky_draw fan closing_time half_shut side_door trapdoor bell_ringer ring_out coinmaw crease lodger".split()
FACES = "clerk student baker courier grandma nurse".split()


def matte(k, w):
    k, w = k.astype(float), w.astype(float)
    a = np.clip(1 - (w - k).mean(-1) / 255, 0, 1)
    rgb = np.where(a[..., None] > .02, k / np.maximum(a[..., None], .02), 0)
    return np.dstack([np.clip(rgb, 0, 255), a * 255]).astype(np.uint8)


def cells(path, names, cols=4, w=320, h=280, gap=4):
    im = np.array(Image.open(path).convert("RGB"))
    for i, n in enumerate(names):
        x, y = gap + (i % cols) * (w + gap), gap + (i // cols) * (h + gap)
        yield n, im[y:y + h, x:x + w]


def main(folder):
    f = Path(folder)
    HERE.mkdir(exist_ok=True)
    for base, names in (("shots", SHOTS), ("faces", FACES)):
        for (n, k), (_, w) in zip(cells(f / f"{base}_k.png", names), cells(f / f"{base}_w.png", names)):
            Image.fromarray(matte(k, w), "RGBA").save(HERE / f"{n}.png", optimize=True)
    Image.open(f / "shots_street.png").convert("RGB").crop((4, 4, 524, 624)).save(HERE / "street.png", optimize=True)
    print("  shots", len(SHOTS) + len(FACES) + 1)


if __name__ == "__main__":
    main(sys.argv[1])

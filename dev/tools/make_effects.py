#!/usr/bin/env python3
"""The pictures of the Limitless effects in docs/preview, drawn from the pack's real particle, model and fog files.

    npm ci --prefix dev/tools/stage            once
    python3 dev/tools/make_effects.py          limitless.png, domain.png and domain.gif

Not screenshots of the game: figures and ground are stand-ins, and the game's own particle engine may differ in small things.
"""
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/preview"
PAPER, INK, QUIET = (13, 16, 23), (232, 236, 242), (128, 138, 152)
BLUE, RED, PURPLE, WHITE = (64, 156, 255), (255, 72, 56), (176, 92, 255), (190, 232, 240)
WIDE, HIGH, GAP, EDGE = 440, 275, 4, 20

# title, colour, scene, one row of moments
MOVES = [
    ("Blue", BLUE, "blue", "near:0.4,1.3,1.5"),
    ("Blue at MAX: it goes wherever you look", BLUE, "blue_max", "third:1.1,4,5.35"),
    ("Red", RED, "red", "near:0.4,0.6,0.7"),
    ("Red with sneak: round the enemy and into its back", RED, "red_around", "near:0.7,1.05,1.2"),
    ("Red at MAX", RED, "red_max", "third:1.25,1.6,1.8"),
    ("Hollow Purple", PURPLE, "purple", "near:0.8,1.55,1.65"),
    ("Hollow Purple at MAX", PURPLE, "purple_max", "third:1.5,2.4,2.8"),
    ("Red fired into your own Blue", PURPLE, "unlimited", "third:0.55,0.75,1.1"),
    ("Infinity with sneak: it widens and pushes everybody away", WHITE, "widen", "third:0.1,0.2,0.5"),
]
DOMAIN = "first:2.25 third:2.45,2.6 first:3 third:4.4 out:2.45 third:15.75 out:15.9"
FILM = [("third", 1.45, 5.0), ("third", 15.0, 16.6)]  # it closes, the void, it runs off
STEP = 0.05


def shoot(folder, scene, cameras, size):
    done = subprocess.run(["node", ROOT / "dev/tools/stage/shoot.mjs", scene, folder, *cameras.split()], env={**__import__("os").environ, "SIZE": size}, capture_output=True, text=True)
    if done.returncode or "page:" in done.stdout:
        sys.exit(f"{scene}: {done.stdout[-600:]}{done.stderr[-900:]}")
    count = int(done.stdout.split(":")[-1].split()[0])
    return [Image.open(Path(folder) / f"{scene}_{k}.png").convert("RGB") for k in range(count)]


def sheet(rows, columns, note):
    """Rows of (title, colour, pictures) under each other."""
    big, small = ImageFont.load_default(22), ImageFont.load_default(16)
    w, h = rows[0][2][0].size
    lines = [-(-len(pictures) // columns) for _, _, pictures in rows]
    im = Image.new("RGB", (2 * EDGE + columns * w + (columns - 1) * GAP, EDGE + sum(44 + n * (h + GAP) + 14 for n in lines) + 34), PAPER)
    draw, y = ImageDraw.Draw(im), EDGE
    for (title, colour, pictures), n in zip(rows, lines):
        draw.rectangle((EDGE, y + 4, EDGE + 4, y + 26), fill=colour)
        draw.text((EDGE + 14, y + 1), title, INK, big)
        y += 40
        for k, picture in enumerate(pictures):
            im.paste(picture, (EDGE + k % columns * (w + GAP), y + k // columns * (h + GAP)))
        y += n * (h + GAP) + 18
    draw.text((EDGE, im.height - 34), note, QUIET, small)
    return im


def main():
    note = "Drawn from the add-on's real effect files in a preview tool, with stand-in figures. Not in-game screenshots."
    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(3) as pool:
        moves = [pool.submit(shoot, folder, scene, cameras, f"{WIDE}x{HIGH}") for _, _, scene, cameras in MOVES]
        rows = [(title, colour, job.result()) for (title, colour, _, _), job in zip(MOVES, moves)]
        sheet(rows, 3, note).save(OUT / "limitless.png", optimize=True)
        still = Path(folder) / "still"
        sheet([("Unlimited Void: opens and runs off like wet paint", WHITE, shoot(still, "domain", DOMAIN, "640x400"))], 2, note).save(OUT / "domain.png", optimize=True)
        film = Path(folder) / "film"
        frames = shoot(film, "domain", " ".join(f"{camera}:{a}-{b}/{STEP}" for camera, a, b in FILM), "480x300")
    # one palette for all, so that nothing flickers
    strip = Image.new("RGB", (480, 300 * len(frames[::6])))
    for k, frame in enumerate(frames[::6]):
        strip.paste(frame, (0, 300 * k))
    palette = strip.quantize(240, Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    flat = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames]
    flat[0].save(OUT / "domain.gif", save_all=True, append_images=flat[1:], duration=int(STEP * 1000), loop=0, optimize=True)
    for name in ("limitless.png", "domain.png", "domain.gif"):
        print(OUT / name, Image.open(OUT / name).size, (OUT / name).stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()

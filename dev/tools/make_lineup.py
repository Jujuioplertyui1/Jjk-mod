#!/usr/bin/env python3
"""docs/preview/curses.png: every curse next to a player, all at the same scale, from their real models.

    python3 dev/tools/make_lineup.py [--night] [--out picture.png]
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from creature_kit import turn  # noqa: E402
from preview import Canvas, Model, Molang, moments, player, pose  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RP = ROOT / "JJK_RP"

# key, clips@time, turned by (degrees), height above the ground, Molang values, bones left out
CAST = [
    ("flyhead", "hover+flap@0.1", -24, 1.5, {}, ""),
    ("lurker", "idle@0.4", -22, 0, {}, ""),
    ("mimic", "idle@0.4", -20, 0, {}, "man"),
    ("slit_woman", "idle@0.4", -14, 0, {}, ""),
    ("latchkey", "idle@0.4", -16, 0, {}, ""),
    ("ganesha", "idle@0.4", -10, 0, {}, ""),
]


def figure(key, text, values, hide):
    """The quads of one curse in one pose, in blocks around its feet."""
    model = Model(RP / f"models/entity/{key}.geo.json", RP / f"textures/entity/{key}.png")
    clips = {}
    for name, clip in json.loads((RP / f"animations/{key}.animation.json").read_text())["animations"].items():
        clips[name.removeprefix(f"animation.jjk.{key}.")] = clip
    names, times = moments(text)
    names = [n for n in names if n in clips] or [next(iter(clips))]
    shown = set(model.order) - (model.below(set(hide.split(","))) if hide else set())
    return model, list(model.quads(pose(clips, names, times[0], Molang(dict(values))), shown))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--night", action="store_true")
    ap.add_argument("--out", default=str(ROOT / "docs/preview/curses.png"))
    a = ap.parse_args()
    lang = dict(line.split("=", 1) for line in (RP / "texts/en_US.lang").read_text().splitlines() if "=" in line and not line.startswith("##"))
    config = (ROOT / "JJK_BP/scripts/config.js").read_text()
    grades = dict(re.findall(r'"jjk:(\w+)": \{ gradeId: "(\w+)"', config))
    # Seen from the front, +x points to the left: laid out towards -x, the smallest stands on the left of the picture.
    gap, things, x = 0.5, [], 0.8
    for key, text, yaw, up, values, hide in CAST:
        if not (RP / f"models/entity/{key}.geo.json").exists():
            continue
        model, quads = figure(key, text, values, hide)
        spin = turn((0, yaw, 0))
        placed = [(p @ spin.T + (0, up, 0), uv) for p, uv in quads]
        pts = np.concatenate([p for p, _ in placed])
        lo, hi = pts.min(0), pts.max(0)
        x += gap
        things.append((key, model, [(p - (x + hi[0], 0, 0), uv) for p, uv in placed], -x - (hi[0] - lo[0]) / 2, hi[1]))
        x += hi[0] - lo[0]
    width, tall, far = x + gap, max(2.0, *(t[4] for t in things)), 40.0
    w = 1700
    high = tall + 2.3
    h = round(high * w / width)
    eye, target = np.array((-width / 2, tall / 2 + 5, -far)), np.array((-width / 2, tall / 2 - 0.75, 0))
    canvas = Canvas(w, h, 2, eye, target, np.degrees(np.arctan(high / 2 / np.linalg.norm(eye - target))) * 2, a.night, ground=False)
    dim = 0.22 if a.night else 1.0
    canvas.box((-9, -0.3, -1.9), (width + 9, 0, 3.2), tuple(int(c * dim) for c in (96, 101, 90)))
    for _, model, quads, _, _ in things:
        for p, uv in quads:
            canvas.quad(p, uv, model.texture, model.size)
    player(canvas, 0.55, 0.0)  # `player` counts x to the right
    out = canvas.done()
    draw = ImageDraw.Draw(out)
    big, small = ImageFont.load_default(26), ImageFont.load_default(18)
    ink = (240, 226, 190) if a.night else (30, 26, 22)

    def label(at, name, under):
        cam = canvas.view @ (np.array((at, 0.0, 0.0)) - canvas.eye)
        sx = w / 2 + cam[0] / cam[2] * canvas.focus / canvas.fine
        lines = name.rsplit(" ", 1) if len(name) > 12 else [name]  # a long name would run into its neighbour's
        for text, font, y in (*((line, big, h - 62 - 27 * (len(lines) - 1 - k)) for k, line in enumerate(lines)), (under, small, h - 30)):
            draw.text((sx - draw.textlength(text, font) / 2, y), text, ink, font)

    label(-0.55, "You", "")
    for key, _, _, at, _ in things:
        grade = grades.get(key, "")
        label(at, lang.get(f"entity.jjk:{key}.name", key), lang.get(f"jjk.grade.{grade}", f"Grade {grade}"))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    out.save(a.out)
    print(a.out, out.size)


if __name__ == "__main__":
    main()

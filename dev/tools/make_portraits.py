#!/usr/bin/env python3
"""Portraits for the Journal and for the Slit-Mouthed Woman's question, taken of the real models. One command, same models = same pixels.

    python3 dev/tools/make_portraits.py                     textures/ui/jjk_curse_<key>.png, .._dark.png, jjk_talk_masked.png, jjk_talk_bare.png
    python3 dev/tools/make_portraits.py --sheet out.png     the same, and all of them in one picture

Run it again whenever a model, a texture or an animation changes. A curse whose model is missing gets a stand-in, so nothing breaks.
The pictures have no ground: the menu stands them in front of jjk_window.png.
"""
import argparse
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image

import preview
from make_ui import window
from preview import Canvas, Model, Molang, camera, moments, pose, unit

ROOT = Path(__file__).resolve().parents[2]
RP, OUT = ROOT / "JJK_RP", ROOT / "JJK_RP" / "textures" / "ui"
SIZE, FINE = 128, 3
RIM = np.array((168, 130, 86.0))
FACE = "head jaw hair mask"

# picture: model, poses (the first that works), view (yaw/pitch), zoom, look at (share of the figure's width and height from its middle),
# bones that have to fit in (none: all), bones left out with everything on them, values for the animations
CAST = {
    "curse_flyhead": ("flyhead", ["hover+flap@0.1", "fly@0.1"], "-26/6", 1.05, (0, 0), "", "gob after_l after_r", {"variable.size": 1, "variable.flap": 1}),
    "curse_lurker": ("lurker", ["idle@0.4"], "-34/10", 1.1, (0, 0), "", "", {}),
    "curse_mimic": ("mimic", ["idle@0.4"], "-28/12", 1.08, (0, 0), "", "man", {}),
    "curse_slit_woman": ("slit_woman", ["bare+grin+alive@0.4", "idle+alive@0.4"], "-16/2", 0.95, (0, -0.12), f"{FACE} chest", "", {}),
    "curse_latchkey": ("latchkey", ["idle@0.4"], "-26/6", 1.05, (0, 0), "", "", {}),
    "curse_ganesha": ("ganesha", ["idle@0.4"], "-18/2", 1.35, (0, 0.12), "", "", {}),
    "talk_masked": ("slit_woman", ["idle+alive@0.4"], "-12/0", 0.95, (0, 0), FACE, "", {}),
    "talk_bare": ("slit_woman", ["bare+grin+alive@0.4", "idle+alive@0.4"], "-12/0", 0.95, (0, 0), FACE, "", {}),
}


def clips_of(key):
    path = RP / f"animations/{key}.animation.json"
    found = json.loads(path.read_text())["animations"] if path.exists() else {}
    return {name.removeprefix(f"animation.jjk.{key}."): clip for name, clip in found.items()}


def drawn(model, clips, text, view, zoom, look, fit, hide, values):
    """The figure in one pose, lit from one side, its glow kept apart: (colour, glow, coverage). None if nothing of it is to be seen."""
    names, times = moments(text) if text else ([], [0])
    if any(n not in clips for n in names):
        return None
    deltas = pose(clips, names, times[0], Molang(dict(values)))
    gone = {b for n in hide.split() for b in model.bones if b.startswith(n)}
    shown = set(model.order) - (model.below(gone) if gone else set())
    quads = [q for q in model.quads(deltas, shown) if np.isfinite(q[0]).all() and np.ptp(q[0], axis=0).max() > 1e-6]
    fitted = [p for p, _ in model.quads(deltas, set(fit.split()) & shown)] if fit else [p for p, _ in quads]
    if not quads or not fitted:
        return None
    frame = np.concatenate(fitted)
    eye, target = camera(view, frame, 30, zoom)
    size = np.ptp(frame, axis=0)
    shift = np.array((look[0] * size[0], look[1] * size[1], 0.0))
    out = []
    for night in (False, True):
        canvas = Canvas(SIZE, SIZE, FINE, eye + shift, target + shift, 30, night, ground=False)
        for p, uv in quads:
            canvas.quad(p, uv, model.texture, model.size)
        out.append((canvas.image, np.isfinite(canvas.depth)))
    (day, mask), (dark, _) = out
    if mask.mean() < 0.03 or not np.isfinite(day[mask]).all():
        return None
    glow = np.clip(1 - (day - dark) / np.maximum(day * 0.83, 1), 0, 1)

    def small(a):
        return np.where(mask[..., None], a, 0.0).reshape(SIZE, FINE, SIZE, FINE, -1).mean((1, 3))
    cover = small(np.ones_like(day[..., :1]))
    return small(day) / np.maximum(cover, 1e-6), small(glow) / np.maximum(cover, 1e-6), cover[..., 0] > 0.5


def figure(key, poses, *how):
    geo, texture = RP / f"models/entity/{key}.geo.json", RP / f"textures/entity/{key}.png"
    if not geo.exists() or not texture.exists():
        return None
    model, clips = Model(geo, texture), clips_of(key)
    for text in [*poses, ""]:  # the last try is the model as it stands
        try:
            shape = drawn(model, clips, text, *how)
        except (KeyError, ValueError, ArithmeticError) as e:
            print(f"{key}: {text}: {e}")
            continue
        if shape:
            return shape
        print(f"{key}: no picture from {text or 'the bare model'}")
    return None


def rim(cover, dx, dy):
    """The outermost pixels on the side the light comes from."""
    behind = np.zeros_like(cover)
    behind[max(0, -dy):SIZE - max(0, dy), max(0, -dx):SIZE - max(0, dx)] = cover[max(0, dy):SIZE - max(0, -dy), max(0, dx):SIZE - max(0, -dx)]
    return (cover & ~behind)[..., None]


def finish(px, cover, colours):
    """Few colours and hard edges: smaller files, and the grain of the rest of the menus."""
    px = np.where(cover[..., None], np.clip(px, 0, 255), 0).astype(np.uint8)
    im = Image.fromarray(px, "RGB").quantize(colours, Image.MEDIANCUT, dither=Image.NONE).convert("RGB")
    im.putalpha(Image.fromarray((cover * 255).astype(np.uint8), "L"))
    out = np.array(im)
    out[~cover] = 0
    return Image.fromarray(out, "RGBA")


def portrait(shape):
    colour, glow, cover = shape
    x, y = np.linspace(0, 1, SIZE)[None, :, None], np.linspace(0, 1, SIZE)[:, None, None]
    light = np.clip(1.45 - 0.72 * x - 0.18 * y, 0.45, 1.3)  # from the upper left, falling off to the right
    return finish(colour * (light * (1 - glow) + glow) + rim(cover, -1, -1) * RIM * 0.22, cover, 56)


def silhouette(shape):
    cover = shape[2]
    return finish(np.array((10, 8, 6.0)) + np.maximum(rim(cover, -1, 0) * 0.8, np.maximum(rim(cover, 0, -1) * 0.8, rim(cover, 1, 0) * 0.3)) * RIM, cover, 8)


def stand_in():
    """Nobody has drawn this one yet: a hunched shape."""
    y, x = np.mgrid[0:SIZE, 0:SIZE]
    cover = (np.hypot((x - 64) / 34, (y - 122) / 58) < 1) | (np.hypot((x - 64) / 20, (y - 54) / 22) < 1)
    return np.broadcast_to(np.array((58, 47, 38.0)), (SIZE, SIZE, 3)), np.zeros((SIZE, SIZE, 1)), cover


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sheet")
    a = ap.parse_args()
    preview.LIGHTS = (unit((0.75, 0.75, -0.65)),)  # one lamp, to the left of the picture
    OUT.mkdir(parents=True, exist_ok=True)
    done = {}
    curses = re.findall(r'"jjk:(\w+)": \{ gradeId', (ROOT / "JJK_BP/scripts/config.js").read_text())
    for name in [*(f"curse_{key}" for key in curses), "talk_masked", "talk_bare"]:
        shape = figure(*CAST.get(name, (name.removeprefix("curse_"), ["idle@0.4"], "-22/6", 1.05, (0, 0), "", "", {})))
        if shape is None:
            print(f"{name}: stand-in")
            shape = stand_in()
        done[name] = portrait(shape)
        if name.startswith("curse_"):
            done[f"{name}_dark"] = silhouette(shape)
    for name, im in done.items():
        im.save(OUT / f"jjk_{name}.png", optimize=True)
    size = sum((OUT / f"jjk_{n}.png").stat().st_size for n in done)
    print(f"{len(done)} portraits, {size / 1024:.0f} KB; textures/ui {sum(f.stat().st_size for f in OUT.glob('*.png')) / 1024:.0f} KB in all")
    if a.sheet:
        bright = [n for n in done if n.startswith("curse_") and not n.endswith("_dark")]
        order = [*bright, "talk_masked", *(f"{n}_dark" for n in bright), "talk_bare"]
        wide = len(order) // 2
        sheet = Image.new("RGB", (wide * 200, 400), (42, 32, 25))
        for i, name in enumerate(order):
            im = window().resize((SIZE, SIZE), Image.NEAREST)
            im.alpha_composite(done[name])
            sheet.paste(im.convert("RGB").resize((192, 192), Image.NEAREST), (i % wide * 200 + 4, i // wide * 200 + 4))
        sheet.save(a.sheet)


if __name__ == "__main__":
    main()

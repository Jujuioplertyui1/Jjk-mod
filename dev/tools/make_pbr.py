#!/usr/bin/env python3
"""What the pack looks like with Vibrant Visuals: how metal, glass, wet skin and fur take the light, what glows (the game's bloom does the rest),
the colours of the picture as a whole, and light in the fog of the domains. Without Vibrant Visuals the game reads none of this.

    python3 dev/tools/make_pbr.py      after every change to a texture

Everything comes out of the textures that are there: `<name>_mers.png` (red metal, green glow, blue rough, alpha light under the skin), `<name>_normal.png`
(relief, from the brightness of the drawing) and `<name>.texture_set.json`. The game knows no clear coat and no planar reflections. A surface with
almost no roughness comes nearest to both: it mirrors the sky and the lights, and on strong devices what stands on it.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

RP = Path(__file__).resolve().parents[2] / "JJK_RP"
# (starts of names, rough, light under the skin, how deep the relief is)
KINDS = [
    (("glass_",), 10, 0, .35),
    (("toad", "serpent", "tidal_bull", "abyss", "lurker", "flyhead", "acid"), 70, 90, 1.),  # wet, or scales
    (("dog_", "totality", "rabbits", "tiger", "ox", "deer", "nue", "agito"), 215, 60, 1.2),  # fur and feathers
    (("mahoraga", "slit_woman"), 120, 110, .9),
    (("elephant", "ganesha"), 165, 40, 1.2),
    (("wheel", "latchkey", "tool_"), 70, 0, .8),
    (("mimic",), 180, 0, 1.),
    (("held_",), 90, 0, .6),
    (("",), 160, 0, .8),
]
"""Shells of a domain are far too large for a picture of their own: one value for all of it. The floor of the garden is as smooth as water."""
WHOLE = {"void": (0, 235, 255, 0), "void_hole": (0, 235, 255, 0), "palace": (0, 120, 70, 0), "palace_eye": (0, 200, 30, 0), "garden": (0, 70, 12, 0)}


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


def texture_set(path, **layers):
    write(path.with_name(path.stem + ".texture_set.json"), {"format_version": "1.21.30", "minecraft:texture_set": {"color": path.stem, **layers}})


def kind_of(name):
    return next(rest for starts, *rest in KINDS if name.startswith(starts))


def surfaces(name, px):
    """Metal, glow, rough, under the skin: for every pixel."""
    rough, under, _ = kind_of(name)
    r, g, b, a = (px[..., i].astype(float) for i in range(4))
    high, low = np.maximum(np.maximum(r, g), b), np.minimum(np.minimum(r, g), b)
    light = (r * .3 + g * .59 + b * .11) / 255
    fill = (high - low) / np.maximum(high, 1)
    glass = name.startswith("glass_")
    fur = rough > 200
    gold = (r > 130) & (r >= g) & (g > r * .58) & (b < g * .62) & (fill > .5) & (not fur)
    steel = (fill < .16) & (light > .5) & (name.startswith(("tool_", "latchkey")))
    metal = np.where(gold, 235, np.where(steel, 215, 0))
    glow = np.where((a > 0) & (a < 255), 60 + 90 * light if glass else 130 + 125 * light, 0)
    # lighter parts are more worn and smoother, dark ones hold the dust
    coarse = np.where(metal > 0, 55 + 45 * (1 - light), rough * (1.08 - .22 * light))
    out = np.stack([metal, glow, np.clip(coarse, 6, 255), np.where(metal > 0, 0, under)], -1)
    out[a == 0] = (0, 0, 255, 0)
    return Image.fromarray((np.round(out / 8) * 8).clip(0, 255).astype("uint8"), "RGBA")


def relief(name, px):
    """A normal map out of the brightness. Edges of the texture and holes stay flat."""
    height = (px[..., :3].astype(float) @ (.3, .59, .11)) / 255
    solid = px[..., 3] > 0
    height = np.where(solid, height, height[solid].mean() if solid.any() else 0)
    pad = np.pad(height, 1, mode="edge")
    dx, dy = (pad[1:-1, 2:] - pad[1:-1, :-2]) / 2, (pad[2:, 1:-1] - pad[:-2, 1:-1]) / 2
    deep = kind_of(name)[2] * 1.6
    n = np.stack([-dx * deep, dy * deep, np.ones_like(dx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    n[~solid] = (0, 0, 1)
    return Image.fromarray(np.round((np.round(n * 15) / 15 * .5 + .5) * 255).clip(0, 255).astype("uint8"), "RGB")


def main():
    folder = RP / "textures/entity"
    for old in [*folder.glob("*_mers.png"), *folder.glob("*_normal.png"), *RP.glob("textures/**/*.texture_set.json")]:
        old.unlink()
    size = 0
    for path in sorted(folder.glob("*.png")):
        if path.stem in WHOLE:
            texture_set(path, metalness_emissive_roughness_subsurface=list(WHOLE[path.stem]))
            continue
        px = np.asarray(Image.open(path).convert("RGBA"))
        for part, im in (("mers", surfaces(path.stem, px)), ("normal", relief(path.stem, px))):
            out = folder / f"{path.stem}_{part}.png"
            im.save(out, optimize=True)
            size += out.stat().st_size
        texture_set(path, metalness_emissive_roughness_subsurface=f"{path.stem}_mers", normal=f"{path.stem}_normal")
    # particles give their own light, so they bloom; smoke and rubble are lit like everything else
    for path in sorted((RP / "textures/particle").glob("jjk_*.png")):
        texture_set(path, metalness_emissive_roughness_subsurface=[0, 0 if any(word in path.stem for word in ("dust", "chip", "smoke")) else 210, 255, 0])

    # the game's own picture, a little deeper: darker shadows, richer colours, and lights that keep theirs
    write(RP / "color_grading/color_grading.json", {"format_version": "1.21.90", "minecraft:color_grading_settings": {
        "description": {"identifier": "minecraft:default_color_grading"},
        "color_grading": {
            "shadows": {"enabled": True, "shadowsMax": .08, "contrast": [1.1] * 3, "gain": [.97, .99, 1.05], "gamma": [2.2] * 3, "offset": [0., 0., 0.], "saturation": [1.05] * 3},
            "midtones": {"contrast": [1.2] * 3, "gain": [1.] * 3, "gamma": [2.2] * 3, "offset": [0., 0., 0.], "saturation": [1.12] * 3},
            "highlights": {"enabled": True, "highlightsMin": 1., "contrast": [1.1] * 3, "gain": [1.03, 1.01, 1.], "gamma": [2.2] * 3, "offset": [0., 0., 0.], "saturation": [1.1] * 3},
            "temperature": {"enabled": True, "temperature": 6500, "type": "color_temperature"},
        },
        "tone_mapping": {"operator": "generic"},
    }})
    # light that hangs in the air of a domain
    for name, dense, colour in (("garden", .10, (.10, .15, .34)), ("palace", .05, (.16, .26, .30)), ("void", .03, (.16, .18, .30)), ("purple", .06, (.24, .10, .34)), ("red", .06, (.34, .09, .07))):
        path = RP / f"fogs/{name}.json"
        data = json.loads(path.read_text())
        data["minecraft:fog_settings"]["volumetric"] = {
            "density": {"air": {"max_density": dense, "uniform": True}},
            "media_coefficients": {"air": {"scattering": list(colour), "absorption": [.02, .02, .02]}},
            "henyey_greenstein_g": {"air": {"henyey_greenstein_g": .55}},
        }
        data["format_version"] = "1.21.90"
        write(path, data)
    manifest = RP / "manifest.json"
    text = manifest.read_text()
    if '"capabilities"' not in text:
        manifest.write_text(text.replace('  "dependencies"', '  "capabilities": ["pbr"],\n  "dependencies"', 1))
    print(f"{len(list(folder.glob('*.texture_set.json')))} surfaces, {size // 1024} KB")


if __name__ == "__main__":
    main()

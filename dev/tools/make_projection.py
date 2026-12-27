#!/usr/bin/env python3
"""Time Cell Moon Palace: bands of film wind the place shut, and in the dark behind the caster an eye opens at the end of a path of flesh.

The shell and the trick that moves its picture are the ones of Unlimited Void (make_limitless.py); here the strip is a film that is wound up in a spiral.
JJK_BP/scripts/projection_fx.js knows where the eye hangs (EYE) and how long the film needs (REEL). Same script, same bytes.
Run:  python3 dev/tools/make_projection.py
"""
import math

import numpy as np
from PIL import Image

from flipbooks import clouds, noise
from make_limitless import AROUND, DOME, EVERY, FLOOR, RADIUS, SEEN, client, clip, geometry, shell
from make_models import RP, bone, entity, save, write

LASTS = 15                # seconds, DOMAINS.projection.ticks
CLOSES, OPENS = 1.8, 1.2  # seconds, REEL
FILM, WINDS = 156, 3      # pixels of loose film before and after the dark, and how many times it goes round in them
PITCH = FILM // WINDS
BEHIND, HIGH = 9.4, 4.6   # blocks, EYE

DARK, BLACK, PAPER = (23, 22, 26), (8, 5, 8), (236, 226, 202)
FLESH = [(38, 13, 18), (66, 24, 30), (98, 40, 45), (132, 60, 62), (164, 88, 84)]


def runners(size):
    """The run of the particle sheet, small enough for a film: eight times (what is drawn, how dark)."""
    sheet = Image.open(RP / "textures/particle/jjk_fx_projection.png").crop((0, 0, 512, 64))
    out = []
    for k in range(8):
        small = np.asarray(sheet.crop((k * 64, 0, k * 64 + 64, 64)).resize((size, size), Image.BOX), float)
        out.append((small[..., 3] > 90, small[..., 0] < 150))
    return out


def reel():
    """The strip: clear, film that comes off, the dark, film that winds on, clear."""
    high = 1024
    out = np.zeros((high, AROUND, 4), np.uint8)
    first, last = SEEN + FILM, 2 * SEEN + FILM
    y, x = np.mgrid[0:FILM, 0:AROUND]
    drawn = runners(24)

    def wind(row, flip):
        """row counts from the dark outward; the farther out, the more daylight between the bands."""
        h = row + PITCH * (x / AROUND if not flip else 1 - x / AROUND)
        n, f = np.floor(h / PITCH), h / PITCH % 1
        gap = np.clip(row / FILM, 0, 1) * .42
        q = (f - gap / 2) / (1 - gap)
        band = (q > 0) & (q < 1) & (h < FILM)
        img = np.zeros((FILM, AROUND, 4), np.uint8)
        img[band] = (*DARK, 255)
        edge = band & ((q < .035) | (q > .965))
        img[edge] = (74, 70, 72, 255)
        hole = band & (np.abs(np.abs(q - .5) - .4) < .045) & (np.abs(x % 8 - 3.5) < 2)
        img[hole] = 0
        cell, inner = x // 32, x % 32
        frame = band & (np.abs(q - .5) < .29) & (inner > 1) & (inner < 30)
        img[frame] = (*PAPER, 255)
        for k in range(8):
            shape, ink = drawn[k]
            here = frame & (cell % 8 == k) & (inner >= 4) & (inner < 28)
            high = (1 - q if flip else q)  # the right way up on both ends
            at = np.clip(((high - .21) / .58 * 24), 0, 23).astype(int), np.clip(inner - 4, 0, 23)
            img[here & shape[at] & ink[at]] = (62, 60, 70, 255)
            img[here & shape[at] & ~ink[at]] = (176, 190, 220, 255)
        return img

    out[last:last + FILM] = wind(y, False)
    out[SEEN:SEEN + FILM] = wind(FILM - 1 - y, True)
    # the dark: nothing at all, and in it, hardly lighter, cells that float
    out[first:last] = (*BLACK, 255)
    g, rows = np.random.default_rng(93), np.arange(DOME)[:, None]
    dark = out[first:first + DOME]
    for i in range(26):
        # rounder than they look: high up the strip is squeezed together
        cy = DOME * g.uniform(.2, .97)
        cx, r = g.uniform(0, AROUND), g.uniform(5, 13)
        wide = r / max(.25, math.sin(cy / DOME * math.pi / 2))
        dx = (np.arange(AROUND) - cx + AROUND / 2) % AROUND - AROUND / 2
        d = np.hypot(dx / wide, (rows - cy) / r)
        dark[(d < 1)] = (15, 9, 13, 255); dark[(np.abs(d - .93) < .1)] = (34, 21, 27, 255)
        dark[np.hypot((dx + r * .2) / wide, (rows - cy - r * .15) / r) < .3] = (44, 22, 28, 255)
    for i in range(150):
        sx, sy = int(g.integers(AROUND)), int(math.degrees(math.acos(1 - g.uniform(.02, 1))) / 90 * DOME * .96)
        dark[sy, sx] = (*[(120, 104, 104), (92, 66, 72), (168, 156, 146)][g.integers(3)], 255)
    return Image.fromarray(out)


def flesh(u, v, seed, along=1.0):
    """Strands with a wet edge: an index into FLESH everywhere, and where a vein runs."""
    pull = clouds(u * 2 + 5, v * 2 / along + 5, seed)
    strand = np.abs(noise(u * 9 + 4 * pull, v * 1.6 / along + 3, seed + 1) - .5) * 2
    vein = np.abs(clouds(u * 3 + 8, v * 3 / along + 8, seed + 2) - .5) < .018
    return np.clip((strand * 2.4 + pull * 2.2 - .5), 0, 4).astype(int), vein


def lay(img, where, tones, vein=None):
    for k, tone in enumerate(FLESH): img[where & (tones == k)] = (*tone, 250)
    if vein is not None: img[where & vein] = (182, 62, 62, 250)


def field(w, h):
    x, y = np.meshgrid(np.arange(w) - w / 2 + .5, np.arange(h) - h / 2 + .5)
    return x, y


def eye():
    """Everything of flesh on one picture: the socket, the ball, the iris (a film reel, what else), two lids, the path."""
    atlas = np.zeros((256, 256, 4), np.uint8)
    # the socket: rags and cords that reach out into the dark
    x, y = field(128, 128)
    r, a = np.hypot(x, y * 1.08), np.arctan2(y, x)
    ring = lambda n, seed: noise((a / (2 * math.pi) % 1) * n, a * 0 + .5, seed, n)
    edge = 47 + 9 * ring(13, 5) + 10 * np.clip(ring(23, 6) - .55, 0, 1) * 2.2
    tones, vein = flesh(x / 32, y / 32, 21)
    part = np.zeros((128, 128, 4), np.uint8)
    lay(part, r < edge, np.where(r > edge - 3, 0, tones), vein & (r < edge - 4))
    part[(r < 45) & (r > 41.5)] = (22, 7, 10, 255)
    atlas[0:128, 0:128] = part
    # the ball
    x, y = field(96, 96)
    r, a = np.hypot(x, y), np.arctan2(y, x)
    part = np.zeros((96, 96, 4), np.uint8)
    for far, tone in ((43.5, (96, 74, 72)), (41, (148, 128, 118)), (36, (188, 172, 156)), (28, (214, 202, 184))): part[np.hypot(x - 1, y + 2) * (1 if far > 40 else 1.02) < far] = (*tone, 250)
    part[r > 43.5] = 0
    for i in range(13):
        at, turn = i / 13 * 2 * math.pi + .2 * math.sin(i * 7), .5 * math.sin(i * 3.7)
        near = np.abs((a - at - turn * (43 - r) / 60 - .05 * np.sin(r * .7 + i) + math.pi) % (2 * math.pi) - math.pi) * r
        part[(near < .8) & (r > 20 + 9 * ((i * 5) % 3) / 2) & (r < 42)] = (168, 56, 58, 250)
    atlas[0:96, 128:224] = part
    # the iris
    x, y = field(48, 48)
    r, a = np.hypot(x, y), np.arctan2(y, x)
    part = np.zeros((48, 48, 4), np.uint8)
    part[r < 22] = (28, 34, 58, 250); part[r < 20.5] = (74, 102, 156, 250)
    part[(r < 20.5) & (np.sin(a * 24) > .2) & (r > 9)] = (104, 138, 200, 250); part[(r < 10.5)] = (158, 190, 240, 250)
    for i in range(6): part[np.hypot(x - 14.6 * math.cos(i / 6 * 2 * math.pi + .3), y - 14.6 * math.sin(i / 6 * 2 * math.pi + .3)) < 3.5] = (14, 14, 26, 255)
    part[r < 7.6] = (5, 4, 8, 255)
    part[np.hypot(x + 6, y + 8) < 2.4] = (246, 248, 255, 250)
    atlas[96:144, 128:176] = part
    # the lids: half a ball each, with a wet rim
    for top, (row, high) in enumerate(((128, 56), (184, 48))):
        x, y = np.meshgrid(np.arange(112) - 55.5, np.arange(high) + .5)
        up = high - y if top == 0 else y  # from the rim outward
        bow = 5 * (x / 55) ** 2
        tones, vein = flesh(x / 30, y / 22, 31 + top)
        inside = (np.hypot(x / 53, np.clip(up - bow, 0, None) / (high - 5)) < 1) & (up > bow)
        part = np.zeros((high, 112, 4), np.uint8)
        lay(part, inside, np.where(up - bow < 4, 4, np.where(np.abs(up - bow - 9) < 1, 0, tones)), vein & (up - bow > 5))
        atlas[row:row + high, 0:112] = part
    # the path: strands that run toward the eye, ragged at the sides
    x, y = field(48, 112)
    side = 19 + 5 * (noise(y / 6 + 40, y * 0 + .5, 51) - .5) * 2 + np.where(x > 0, 1, -1) * 1.5 * np.sin(y / 9)
    tones, vein = flesh(x / 14, y / 30, 41, 2.6)
    part = np.zeros((112, 48, 4), np.uint8)
    inside = (np.abs(x) < side) & (y > -55 + 3 * noise(x / 3 + 30, x * 0 + .5, 52)) & (y < 55 - 6 * noise(x / 4 + 30, x * 0 + .5, 53))
    lay(part, inside, np.where(np.abs(x) > side - 2.5, 0, np.where(np.abs(y % 14 - 7 + x * x / 90) < .9, 1, tones)), vein)
    atlas[96:208, 184:232] = part
    return Image.fromarray(atlas)


def card(size, at, uv):
    """A flat picture that looks at the caster, who stands in the middle. Both sides show it."""
    (w, h), (cx, cy, cz), (u, v) = size, at, uv
    return {"origin": [cx - w / 2, cy - h / 2, cz], "size": [w, h, 0], "uv": {"north": {"uv": [u, v], "uv_size": [w, h]}, "south": {"uv": [u + w, v], "uv_size": [-w, h]}}}


def palace():
    entity("palace", dict(EVERY), LASTS + 1)
    strip, parts = reel(), eye()
    far, high = BEHIND * 16, HIGH * 16
    bounds = (2 * RADIUS + 2, 2 * RADIUS + 2, 6)
    path = {"origin": [-32, 1.9, 16], "size": [64, 0, 134], "uv": {"up": {"uv": [184, 96], "uv_size": [48, 112]}}}
    write(RP / "models/entity/palace.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [
        geometry("palace", [*shell(), bone("mid", parent="root", locators={"mid": [0, 0, 0]})], strip.size, bounds),
        geometry("palace_eye", [
            {"name": "path", "pivot": [0, 0, far], "cubes": [path]},
            {"name": "eye", "pivot": [0, high, far]},
            {"name": "socket", "parent": "eye", "pivot": [0, high, far], "cubes": [card((128, 128), (0, high, far + 5), (0, 0))]},
            {"name": "ball", "parent": "eye", "pivot": [0, high, far], "cubes": [card((96, 96), (0, high, far + 1), (128, 0))]},
            {"name": "iris", "parent": "eye", "pivot": [0, high, far], "cubes": [card((48, 48), (0, high, far - 2), (128, 96))]},
            {"name": "lid_top", "parent": "eye", "pivot": [0, high + 46, far], "cubes": [card((112, 56), (0, high + 26, far - 6), (0, 128))]},
            {"name": "lid_low", "parent": "eye", "pivot": [0, high - 44, far], "cubes": [card((112, 48), (0, high - 22, far - 7), (0, 184))]}], parts.size, bounds)]})
    save("palace", strip)
    save("palace_eye", parts)
    shows, ends = CLOSES + .05, LASTS - OPENS
    # it blinks now and then, always in steps: nothing in here moves smoothly
    shut = "math.max(0, math.sin(query.life_time * 97) - 0.985) * 66"
    lids = lambda open_: {"0.0": [1, 1, 1], f"{shows + .35:.2f}": [1, 1, 1], f"{shows + .6:.2f}": [1, open_, 1], f"{shows + .7:.2f}": [1, f"{open_} + {1 - open_} * math.min(1, {shut})", 1],
                          f"{ends - .3:.2f}": [1, f"{open_} + {1 - open_} * math.min(1, {shut})", 1], f"{ends:.2f}": [1, 1, 1]}
    grow = {"0.0": [0, 0, 0], f"{shows:.2f}": [0, 0, 0], f"{shows + .2:.2f}": [1.22, 1.26, 1], f"{shows + .32:.2f}": [1.15, 1.15, 1], f"{ends:.2f}": [1.15, 1.15, 1], f"{ends + .2:.2f}": [0, 0, 0]}
    clip("palace", LASTS + 1, {
        "dome": {"rotation": [0, f"-170 * math.hermite_blend(math.min(query.life_time / {CLOSES}, 1)) - 1.6 * query.life_time - 170 * math.hermite_blend(math.clamp((query.life_time - {ends}) / {OPENS}, 0, 1))", 0]},
        "eye": {"scale": grow},
        "iris": {"position": ["math.round(1.4 * math.sin(query.life_time * 52)) * 4", "math.round(1.2 * math.sin(query.life_time * 37 + 60)) * 3", 0], "rotation": [0, 0, "math.floor(query.life_time * 12) * 15"]},
        "lid_top": {"scale": lids(.3)}, "lid_low": {"scale": lids(.34)},
        "path": {"scale": {"0.0": [0, 1, 0], f"{shows:.2f}": [0, 1, 0], f"{shows + .4:.2f}": [1, 1, 1], f"{ends:.2f}": [1, 1, 1], f"{ends + .25:.2f}": [0, 1, 0]}}}, [{"effect": "dust", "locator": "mid"}])
    client("palace", {"materials": {"default": "breeze_wind", "eye": "entity_emissive_alpha"}, "textures": {"default": "textures/entity/palace", "eye": "textures/entity/palace_eye"},
                      "geometry": {"default": "geometry.jjk.palace", "eye": "geometry.jjk.palace_eye"}, "particle_effects": {"dust": "jjk:projection_dust"},
                      "animations": {"live": "animation.jjk.palace.live"}, "scripts": {"animate": ["live"]}, "render_controllers": ["controller.render.jjk.palace", "controller.render.jjk.palace_eye"]})
    tall = strip.height
    start, shut_at, stop = (round(k / tall, 5) for k in (2 * SEEN + 2 * FILM, SEEN + FILM, 0))
    run = (f"query.life_time < {ends} ? math.lerp({start}, {shut_at}, math.hermite_blend(math.min(query.life_time / {CLOSES}, 1))) : "
           f"math.lerp({shut_at}, {stop}, math.hermite_blend(math.min((query.life_time - {ends}) / {OPENS - .05}, 1)))")
    write(RP / "render_controllers/palace.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {
        "controller.render.jjk.palace": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"], "ignore_lighting": True, "uv_anim": {"offset": [0.0, run], "scale": [1.0, 1.0]}},
        "controller.render.jjk.palace_eye": {"geometry": "Geometry.eye", "materials": [{"*": "Material.eye"}], "textures": ["Texture.eye"], "ignore_lighting": True}}})


if __name__ == "__main__":
    palace()

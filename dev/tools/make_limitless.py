#!/usr/bin/env python3
"""The two things Limitless puts into the world: the great Blue, which only carries its particles, and the shell of Unlimited Void. Also the skies.

The shell is a dome with a floor, made of flat pieces. Its picture is one long strip: clear, black, clear. It is pulled along inside the
dome (`uv_anim` in the render controller), so black paint runs down from the top, over the floor and to the caster's feet, and runs off again
at the end. That trick needs a material that can do it; ours cannot, the game's own `breeze_wind` can (the Breeze uses it the same way).
Same script, same bytes. Run:  python3 dev/tools/make_limitless.py
"""
import math

import numpy as np
from PIL import Image

from make_models import RP, bone, entity, save, write

EVERY = {"minecraft:type_family": {"family": ["inanimate"]}, "minecraft:collision_box": {"width": 0, "height": 0}, "minecraft:physics": {"has_gravity": False, "has_collision": False},
         "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]}, "minecraft:cannot_be_attacked": {}, "minecraft:fire_immune": {},
         "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False}, "minecraft:custom_hit_test": {"hitboxes": [{"width": 0, "height": 0, "pivot": [0, -100, 0]}]}}

RADIUS = 13  # blocks, DOMAINS.limitless.radius
LASTS = 15   # seconds, DOMAINS.limitless.ticks
CLOSES, OPENS = 1.7, 1.3  # seconds the paint needs to run down, and to run off
SECTORS, BANDS, RINGS = 16, 6, 3
AROUND, DOME, FLOOR, DRIP = 512, 128, 80, 64  # pixels: once round, from the top to the ground, from the edge to the middle, longest drip
SEEN = DOME + FLOOR


def drips(seed, most):
    """How far the paint has run in every column: a few long fingers, many short ones, no seam."""
    g, far = np.random.default_rng(seed), np.zeros(AROUND)
    x = np.arange(AROUND)
    for _ in range(46):
        at, wide, long = g.integers(AROUND), g.uniform(3, 9), most * g.uniform(.12, 1) ** 1.6
        off = np.abs((x - at + AROUND / 2) % AROUND - AROUND / 2) / wide
        far = np.maximum(far, long * np.sqrt(np.clip(1 - off ** 2, 0, 1)))
    return far + 3 + 2 * np.sin(x / AROUND * 2 * math.pi * 9)


def fingers(seed):
    """The front of something thick that runs down: wide where a finger starts, thin in the middle, a heavy drop at its tip, and here and there a drop
    that has already let go. Returns where the paint is (rows below its edge, columns) and where it shines."""
    g, x, y = np.random.default_rng(seed), np.arange(AROUND), np.arange(DRIP)[:, None]
    wet, shine, glare = np.zeros((DRIP, AROUND), bool), np.zeros((DRIP, AROUND), bool), np.zeros((DRIP, AROUND), bool)
    wet |= y < 4 + 2 * np.sin(x / AROUND * 2 * math.pi * 9) + 1.5 * np.sin(x / AROUND * 2 * math.pi * 23 + 1)
    for k in range(38):
        at, wide = (k + g.uniform(-.3, .3)) * AROUND / 38, g.uniform(2.6, 6.2)
        long = 8 + (DRIP - 26) * g.uniform(0, 1) ** 1.7
        off = (x - at + AROUND / 2) % AROUND - AROUND / 2
        neck = wide * (.5 + 1.5 * np.exp(-y / 6.) + .1 * np.sin(y / 5. + k))
        wet |= (np.abs(off) < neck) & (y < long)
        wet |= (off / wide) ** 2 + ((y - long) / (wide * np.where(y < long, 2.1, 1.05))) ** 2 < 1
        if long > 14: shine |= (np.abs(off + .3 * wide) < .6) & (y > 2) & (y < long - 1.6 * wide)
        glare |= ((off + .36 * wide) / 1.1) ** 2 + ((y - long + .2 * wide) / (.42 * wide)) ** 2 < 1
        if k % 3 == 0:
            fall, size = long + wide + g.uniform(3, 9), g.uniform(1.4, 2.4)
            if fall + 2 * size < DRIP: wet |= (off / size) ** 2 + ((y - fall) / (size * np.where(y < fall, 2.2, 1))) ** 2 < 1
    return wet, shine & wet, glare & wet


def space():
    """The strip: clear, black that hangs in from above, black with stars, black that drips, clear."""
    high = 1024  # three times what is seen, two rims, and nothing: a size every phone takes
    y, x = np.mgrid[0:high, 0:AROUND]
    top, front = SEEN + DRIP - drips(5, DRIP - 8)[x], 2 * SEEN + DRIP
    out = np.zeros((high, AROUND, 4), np.uint8)
    inside = (y >= top) & (y < front)
    wet, shine, glare = fingers(9)
    inside[front:front + DRIP] = wet
    out[inside] = (6, 4, 13, 255)
    under = lambda n: np.roll(inside, -n, 0)
    edge = inside & ~(under(1) & under(2) & np.roll(inside, 1, 0) & np.roll(inside, 2, 0))
    sides = inside & ~(np.roll(inside, 1, 1) & np.roll(inside, -1, 1))
    # it swells toward its rim: a dim band behind the bright line, and light that slides along every finger
    near = inside & ~(np.roll(inside, 3, 1) & np.roll(inside, -3, 1) & under(5) & np.roll(inside, 4, 0))
    out[near] = (30, 27, 52, 255)
    out[front:front + DRIP][shine] = (74, 78, 112, 255)
    out[edge | sides] = (176, 182, 204, 255)
    out[front:front + DRIP][glare] = (226, 232, 248, 255)
    # far clouds, barely lighter than the black, and stars in front of them. The floor stays black
    a, first = x / AROUND * 2 * math.pi, SEEN + DRIP
    row = (y - first) / DOME
    cloud = np.sin(3 * a + 5 * row + 1) + np.sin(5 * a - 7 * row + 2) + np.sin(2 * a + 11 * row)
    sky = inside & ~edge & ~sides & ~near & (row < .97)
    out[sky & (cloud > 1.2)] = (13, 9, 30, 255)
    out[sky & (cloud > 1.9)] = (22, 15, 48, 255)
    g = np.random.default_rng(77)
    for i in range(300):
        # as many stars per block high up as low down, although the strip gets narrower there
        sx, sy = int(g.integers(AROUND)), first + int(math.degrees(math.acos(1 - g.uniform(.02, 1))) / 90 * DOME * .96)
        tone = [(255, 255, 255), (196, 222, 255), (214, 196, 255), (150, 170, 220)][g.integers(4)]
        marks = [(0, 0)] if i % 5 else [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)] if i % 15 == 0 else [(0, 0), (1, 0), (0, 1), (1, 1)]
        for dx, dy in marks: out[sy + dy, (sx + dx) % AROUND] = (*tone, 255)
    return Image.fromarray(out)


def shell():
    """Every flat piece knows which part of the strip it shows. Both sides show the same."""
    def piece(size, at, turn, u, v, uv_size):
        (w, h), (du, dv) = size, uv_size
        return {"origin": [round(at[0] - w / 2, 3), round(at[1] - h / 2, 3), round(at[2], 3)], "size": [round(w, 3), round(h, 3), 0], "pivot": [round(k, 3) for k in at], "rotation": [turn, 0, 0],
                "uv": {"north": {"uv": [u + du, v], "uv_size": [-du, dv]}, "south": {"uv": [u, v], "uv_size": [du, dv]}}}

    r, wide = RADIUS * 16, 2 * math.tan(math.pi / SECTORS)
    parts = [bone("root"), bone("dome", parent="root")]
    for i in range(SECTORS):
        u, du, cubes = i * AROUND // SECTORS, AROUND // SECTORS, []
        for j in range(BANDS):
            low, high = math.pi / 2 * (1 - (j + 1) / BANDS), math.pi / 2 * (1 - j / BANDS)
            mid, reach = (low + high) / 2, r * math.cos((high - low) / 2)
            cubes.append(piece((r * math.cos(low) * wide + .6, 2 * r * math.sin((high - low) / 2) + .6), (0, reach * math.sin(mid), -reach * math.cos(mid)), -round(math.degrees(mid), 3), u, round(j * DOME / BANDS, 3), (du, round(DOME / BANDS, 3))))
        parts.append(bone(f"side{i}", cubes, "dome", rotation=[0, round(i * 360 / SECTORS, 3), 0]))
        cubes = []
        for j in range(RINGS):
            outer, inner = r * (1 - j / RINGS), r * (1 - (j + 1) / RINGS)
            # not all at one height, or neighbours that overlap would flicker
            cubes.append(piece((outer * wide + .6, outer - inner + .6), (0, .8 + .1 * (i % 2) + .2 * j, -(outer + inner) / 2), 90, u, round(DOME + j * FLOOR / RINGS, 3), (du, round(FLOOR / RINGS, 3))))
        parts.append(bone(f"floor{i}", cubes, "root", rotation=[0, round(i * 360 / SECTORS, 3), 0]))
    return parts


def hole():
    """A black ball that bends the light around it: a thin bright ring, and a flat disc of light that runs behind and before it."""
    w, h = 128, 64
    x, y = np.meshgrid(np.arange(w) - w / 2 + .5, np.arange(h) - h / 2 + .5)
    r, out = np.hypot(x, y), np.zeros((h, w, 4), np.uint8)

    def lay(where, colour, alpha=250):
        out[where] = (*colour, alpha)

    flat = np.hypot(x / 60, (y - 1) / 5.2)
    band = np.sin(np.abs(x) * .55 + 1) > -.2
    lay((flat < 1) & (np.abs(x) > 12), (92, 104, 190)); lay((flat < .84) & (np.abs(x) > 12), (150, 176, 255)); lay((flat < .84) & band, (206, 224, 255)); lay((flat < .55), (255, 255, 255))
    halo = np.abs(r - 20.5)
    lay(halo < 3.4, (108, 120, 214)); lay(halo < 2.3, (178, 200, 255)); lay(halo < 1.2, (255, 255, 255))
    lay(r < 17.6, (4, 2, 9), 255)
    lay((flat < .84) & (y > 1.5) & (r < 21), (206, 224, 255)); lay((flat < .55) & (y > 1.5) & (np.abs(y - 3) < 1.2), (255, 255, 255))
    return Image.fromarray(out)


LIT = 64  # pixels, 5 blocks wide


def lit_floor():
    """The one place that is not dark: a round spot of light in five tones, with crumbs of it along the edge."""
    y, x = np.mgrid[0:LIT, 0:LIT] - LIT / 2 + .5
    g, out = np.random.default_rng(31), np.zeros((LIT, LIT, 4), np.uint8)
    far = np.hypot(x, y) / (LIT / 2) + g.uniform(-.045, .045, (LIT, LIT))
    for edge, tone in ((.98, (24, 24, 38)), (.84, (52, 54, 76)), (.68, (96, 102, 130)), (.5, (150, 160, 190)), (.3, (206, 216, 238))): out[far < edge] = (*tone, 250)
    return Image.fromarray(out)


def geometry(key, bones, size, bounds):
    width, height, middle = bounds
    return {"description": {"identifier": f"geometry.jjk.{key}", "texture_width": size[0], "texture_height": size[1], "visible_bounds_width": width, "visible_bounds_height": height, "visible_bounds_offset": [0, middle, 0]}, "bones": bones}


def client(name, more):
    write(RP / "entity" / f"{name}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {"identifier": f"jjk:{name}", **more}}})


def clip(name, seconds, bones, effects):
    write(RP / "animations" / f"{name}.animation.json", {"format_version": "1.8.0", "animations": {f"animation.jjk.{name}.live": {"loop": "hold_on_last_frame", "animation_length": seconds, "particle_effects": {"0.0": effects}, "bones": bones}}})


def great_blue():
    entity("blue_orb_max", dict(EVERY), 6)
    write(RP / "models/entity/blue_orb_max.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [geometry("blue_orb_max", [bone("root", locators={"mid": [0, 0, 0]})], (16, 16), (14, 14, 0))]})
    save("blue_orb_max", Image.new("RGBA", (16, 16), (0, 0, 0, 0)))
    parts = ("core", "light", "halo", "ink", "ribbon")
    clip("blue_orb_max", 6, {"root": {"scale": 1}}, [{"effect": k, "locator": "mid", "pre_effect_script": "variable.s = 0.95;"} for k in parts])
    client("blue_orb_max", {"materials": {"default": "entity_emissive_alpha"}, "textures": {"default": "textures/entity/blue_orb_max"}, "geometry": {"default": "geometry.jjk.blue_orb_max"},
                            "particle_effects": {k: f"jjk:limitless_orb_{k}" for k in parts}, "animations": {"live": "animation.jjk.blue_orb_max.live"}, "scripts": {"animate": ["live"]},
                            "render_controllers": ["controller.render.jjk.blue_orb_max"]})
    write(RP / "render_controllers/blue_orb_max.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {"controller.render.jjk.blue_orb_max": {
        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}}})


def unlimited_void():
    entity("void", dict(EVERY), LASTS + 1)
    strip, ball = space(), Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    ball.paste(hole(), (0, 0))
    ball.paste(lit_floor(), (0, 64))
    far = 8.2 * 16
    card = {"origin": [-64, 50, -far], "size": [128, 64, 0], "uv": {"north": {"uv": [0, 0], "uv_size": [128, 64]}, "south": {"uv": [128, 0], "uv_size": [-128, 64]}}}
    spot = {"origin": [-40, 1.7, -40], "size": [80, 0, 80], "uv": {"up": {"uv": [0, 64], "uv_size": [LIT, LIT]}}}
    bounds = (2 * RADIUS + 2, 2 * RADIUS + 2, 6)
    write(RP / "models/entity/void.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [
        geometry("void", [*shell(), bone("mid", parent="root", locators={"mid": [0, 0, 0]})], strip.size, bounds),
        geometry("void_hole", [{"name": "hole", "pivot": [0, 82, -far], "rotation": [-24, 0, 0], "cubes": [card]}, {"name": "spot", "pivot": [0, 0, 0], "cubes": [spot]}], ball.size, bounds)]})
    save("void", strip)
    save("void_hole", ball)
    shows = CLOSES + .1
    clip("void", LASTS + 1, {"dome": {"rotation": [0, "query.life_time * 1.4", 0]}, "hole": {"rotation": [0, 0, "8 * math.sin(query.life_time * 20)"], "scale": {
        "0.0": [0, 0, 0], f"{shows:.2f}": [0, 0, 0], f"{shows + .25:.2f}": [1.15, .2, 1], f"{shows + .55:.2f}": [1, 1, 1], f"{LASTS - OPENS:.2f}": [1, 1, 1], f"{LASTS - OPENS + .25:.2f}": [0, 0, 0]}},
        "spot": {"scale": {"0.0": [0, 1, 0], "0.35": [1.1, 1, 1.1], "0.6": [1, 1, 1], f"{LASTS - .5:.2f}": [1, 1, 1], f"{LASTS:.2f}": [0, 1, 0]}}}, [{"effect": "dust", "locator": "mid"}])
    client("void", {"materials": {"default": "breeze_wind", "hole": "entity_emissive_alpha"}, "textures": {"default": "textures/entity/void", "hole": "textures/entity/void_hole"},
                    "geometry": {"default": "geometry.jjk.void", "hole": "geometry.jjk.void_hole"}, "particle_effects": {"dust": "jjk:limitless_star_dust"},
                    "animations": {"live": "animation.jjk.void.live"}, "scripts": {"animate": ["live"]}, "render_controllers": ["controller.render.jjk.void", "controller.render.jjk.void_hole"]})
    high = strip.height
    start, shut, stop = (round(k / high, 5) for k in (2 * SEEN + 2 * DRIP, SEEN + DRIP, 0))
    ends = LASTS - OPENS
    run = (f"query.life_time < {ends} ? math.lerp({start}, {shut}, math.hermite_blend(math.min(query.life_time / {CLOSES}, 1))) : "
           f"math.lerp({shut}, {stop}, math.hermite_blend(math.min((query.life_time - {ends}) / {OPENS - .05}, 1)))")
    write(RP / "render_controllers/void.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {
        "controller.render.jjk.void": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"], "ignore_lighting": True, "uv_anim": {"offset": [0.0, run], "scale": [1.0, 1.0]}},
        "controller.render.jjk.void_hole": {"geometry": "Geometry.hole", "materials": [{"*": "Material.hole"}], "textures": ["Texture.hole"], "ignore_lighting": True}}})


def skies():
    """What the air looks like for whoever is close: in the void, in the palace of film, in the garden of shadows, after the great Red, under the great Purple. In fine weather and in rain."""
    for name, (colour, start, end) in {"void": ("#07050F", 3.0, 26.0), "palace": ("#0B0508", 3.0, 26.0), "garden": ("#070B18", 4.0, 28.0), "red": ("#E8906E", 0.0, 58.0), "purple": ("#160524", 1.0, 34.0)}.items():
        air = {"fog_start": start, "fog_end": end, "fog_color": colour, "render_distance_type": "fixed"}
        write(RP / "fogs" / f"{name}.json", {"format_version": "1.21.90", "minecraft:fog_settings": {"description": {"identifier": f"jjk:{name}"}, "distance": {"air": air, "weather": air}}})


if __name__ == "__main__":
    great_blue()
    unlimited_void()
    skies()

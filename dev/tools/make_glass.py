#!/usr/bin/env python3
"""What Projection Sorcery puts into the world: the player cast in cyan glass, once for every frame of a move, and the pane somebody is frozen in.

`glass_double` is the player model of the game (64 x 64 skin, 4 pixel arms) with a skin of our own: a bright rim round every face, a bevel inside it, one glint
across it. It has a stance for every key frame, and at the end of its life it cracks and comes apart limb by limb. `glass_pane` is a slab with a raised edge.
Neither knows anything of the game: projection_fx.js says which stance (jjk:stance), how long (jjk:life) and how large (jjk:size).
Same script, same bytes. Run:  python3 dev/tools/make_glass.py
"""
import math

import numpy as np
from PIL import Image

from make_limitless import EVERY
from make_models import RP, entity, save, write

RIM, LIGHT, FILL, DEEP, HAIR = (236, 255, 255, 240), (178, 246, 255, 200), (70, 214, 246, 168), (34, 168, 224, 178), (14, 112, 182, 206)
FACES = ("east", "north", "west", "south", "up", "down")


def glass(w, h, tone=FILL, at=0, rim=True):
    """One face: the light comes from the upper left, so that side of the bevel is bright and the other one deep; a glint runs across."""
    px = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        for x in range(w):
            c = tone
            if w > 4 and h > 4 and (x == 1 or y == 1): c = LIGHT
            if w > 4 and h > 4 and (x == w - 2 or y == h - 2): c = DEEP
            if (x + y * .5 + at) % 13 < 1.6: c = LIGHT
            if rim and (x in (0, w - 1) or y in (0, h - 1)): c = RIM if (x == 0 or y == 0) else LIGHT
            px[y, x] = c
    return px


def dots(px, colour, *spots):
    for x, y, w, h in spots: px[y:y + h, x:x + w] = colour
    return px


def skin():
    """The six faces of every part, laid out the way the game lays out a player."""
    out = np.zeros((64, 64, 4), np.uint8)

    def part(u, v, w, h, d, paint):
        for name, (x, y, fw, fh) in {"east": (u, v + d, d, h), "north": (u + d, v + d, w, h), "west": (u + d + w, v + d, d, h), "south": (u + 2 * d + w, v + d, w, h),
                                     "up": (u + d, v, w, d), "down": (u + d + w, v, w, d)}.items():
            out[y:y + fh, x:x + fw] = paint(name, fw, fh)

    def head(face, w, h):
        px = glass(w, h, at=3)
        if face == "up": return dots(glass(w, h, HAIR, 5), LIGHT, (2, 2, 1, 4), (5, 1, 1, 3))
        if face == "down": return px
        fringe = {"north": ((1, 1, 6, 1), (1, 2, 2, 1), (4, 2, 3, 1), (1, 3, 1, 1), (6, 3, 1, 1)), "south": ((1, 1, 6, 5),)}.get(face, ((1, 1, 6, 3), (1 if face == "west" else 3, 4, 4, 1)))
        dots(px, HAIR, *fringe)
        if face == "north": dots(px, RIM, (1, 4, 1, 1), (6, 4, 1, 1)); dots(px, HAIR, (2, 4, 1, 1), (5, 4, 1, 1), (3, 6, 2, 1))
        return px

    def body(face, w, h):
        px = glass(w, h, at=1)
        if face == "north": dots(px, RIM, (2, 1, 1, 1), (3, 2, 1, 2), (4, 2, 1, 2), (5, 1, 1, 1)); dots(px, DEEP, (2, 2, 1, 1), (5, 2, 1, 1), (3, 4, 1, 4), (4, 5, 1, 3))
        if h == 12: dots(px, DEEP, (1, 8, w - 2, 1)); dots(px, LIGHT, (1, 9, w - 2, 1))
        return px

    def limb(at, shoe):
        def paint(face, w, h):
            px = glass(w, h, at=at)
            if h == 12: dots(px, HAIR if shoe else LIGHT, (1, 9, w - 2, 2)); dots(px, RIM, (0, 8, w, 1))
            return px
        return paint

    part(0, 0, 8, 8, 8, head); part(16, 16, 8, 12, 4, body)
    part(40, 16, 4, 12, 4, limb(2, False)); part(32, 48, 4, 12, 4, limb(7, False)); part(0, 16, 4, 12, 4, limb(4, True)); part(16, 48, 4, 12, 4, limb(9, True))
    return out


def seen(px, share):
    """The same glass, thinner."""
    px = px.copy()
    px[..., 3] = (px[..., 3] * share).astype(np.uint8)
    return px


def cracked(px, seed, lines, gone=0.):
    """Cracks that go on from face to face, and splinters that are missing already."""
    g, px = np.random.default_rng(seed), px.copy()
    h, w = px.shape[:2]
    solid = px[..., 3] > 0
    for _ in range(lines):
        x, y, way = g.uniform(0, w), g.uniform(0, h), g.uniform(0, 2 * math.pi)
        for _ in range(int(g.integers(5, 12))):
            i, j = int(x) % w, int(y) % h
            if solid[j, i]: px[j, i] = RIM
            way += g.uniform(-.7, .7); x += math.cos(way); y += math.sin(way)
    if gone:
        yy, xx = np.mgrid[0:h, 0:w]
        hole = (np.sin(xx * 1.7 + yy * .9) + np.sin(yy * 1.9 - xx * .7 + 2)) > 2 - 2.2 * gone
        px[hole & (px[..., :3].sum(-1) < 720)] = 0
    return px


# ---------------------------------------------------------------- the double
def player(name):
    def cube(origin, size, uv, inflate=None): return {"origin": origin, "size": size, "uv": uv, **({"inflate": inflate} if inflate else {})}
    bones = [
        {"name": "root", "pivot": [0, 0, 0]},
        {"name": "waist", "parent": "root", "pivot": [0, 12, 0]},
        {"name": "body", "parent": "waist", "pivot": [0, 24, 0], "cubes": [cube([-4, 12, -2], [8, 12, 4], [16, 16])]},
        {"name": "head", "parent": "body", "pivot": [0, 24, 0], "cubes": [cube([-4, 24, -4], [8, 8, 8], [0, 0])]},
        {"name": "rightArm", "parent": "body", "pivot": [-5, 22, 0], "cubes": [cube([-8, 12, -2], [4, 12, 4], [40, 16])]},
        {"name": "leftArm", "parent": "body", "pivot": [5, 22, 0], "cubes": [cube([4, 12, -2], [4, 12, 4], [32, 48])]},
        {"name": "rightLeg", "parent": "root", "pivot": [-1.9, 12, 0], "cubes": [cube([-3.9, 0, -2], [4, 12, 4], [0, 16])]},
        {"name": "leftLeg", "parent": "root", "pivot": [1.9, 12, 0], "cubes": [cube([-0.1, 0, -2], [4, 12, 4], [16, 48])]},
    ]
    return {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": f"geometry.jjk.{name}", "texture_width": 64, "texture_height": 64,
            "visible_bounds_width": 4, "visible_bounds_height": 4, "visible_bounds_offset": [0, 1, 0]}, "bones": bones}]}


# A limb hangs down: -x swings it forward, +x back; +z lifts the right arm aside, -z the left one. +x on the waist bends forward. Order as in projection_fx.js.
STANCES = {
    "run_a": dict(waist=(24, 0, 0), head=(-20, 0, 0), rightArm=(62, 0, 14), leftArm=(-74, 0, -8), rightLeg=(-58, 0, 0), leftLeg=(56, 0, 0), root=(0, 1, 0)),
    "run_b": dict(waist=(24, 0, 0), head=(-20, 0, 0), rightArm=(-74, 0, 8), leftArm=(62, 0, -14), rightLeg=(56, 0, 0), leftLeg=(-58, 0, 0), root=(0, 1, 0)),
    "dash": dict(waist=(44, 0, 0), head=(-38, 0, 0), rightArm=(48, 0, 26), leftArm=(48, 0, -26), rightLeg=(-34, 0, 4), leftLeg=(62, 0, -4), root=(0, -1.6, 0)),
    "leap": dict(waist=(14, 12, 0), head=(-10, -8, 0), rightArm=(-150, 0, 18), leftArm=(40, 0, -48), rightLeg=(-82, 0, 0), leftLeg=(38, 0, 0), root=(0, 4, 0)),
    "palm": dict(waist=(16, -22, 0), head=(-10, 20, 0), rightArm=(-104, -8, 0), leftArm=(44, 0, -22), rightLeg=(-40, 0, 6), leftLeg=(40, 0, -6), root=(0, -1.8, 0)),
    "punch": dict(waist=(18, 34, 0), head=(-12, -30, 0), rightArm=(52, 0, 30), leftArm=(-100, 14, 0), rightLeg=(36, 0, 8), leftLeg=(-42, 0, -6), root=(0, -1.8, 0)),
    "kick": dict(waist=(-22, 14, 0), head=(14, -10, 0), rightArm=(24, 0, 52), leftArm=(-28, 0, -44), rightLeg=(-98, 0, 0), leftLeg=(8, 0, 0), root=(0, 0, 0)),
    "over": dict(waist=(34, 0, 0), head=(-20, 0, 0), rightArm=(-168, 0, 12), leftArm=(-160, 0, -14), rightLeg=(-30, 0, 4), leftLeg=(46, 0, -4), root=(0, 1, 0)),
    "slide": dict(waist=(-34, 0, 0), head=(30, 0, 0), rightArm=(50, 0, 34), leftArm=(-20, 0, -40), rightLeg=(-84, 0, 6), leftLeg=(-46, 0, -6), root=(0, -5, 0)),
    "kneel": dict(waist=(30, 0, 0), head=(-24, 0, 0), rightArm=(-48, 0, 6), leftArm=(26, 0, -24), rightLeg=(-88, 0, 4), leftLeg=(58, 0, 0), root=(0, -7.6, 0)),
    "stand": dict(waist=(0, 8, 0), head=(4, -8, 0), rightArm=(-12, 0, 10), leftArm=(-92, -34, 0), rightLeg=(-6, 0, 3), leftLeg=(8, 0, -3), root=(0, 0, 0)),
    "aside": dict(waist=(-14, 30, 12), head=(8, -26, -6), rightArm=(18, 0, 30), leftArm=(-24, 0, -36), rightLeg=(-16, 0, 16), leftLeg=(12, 0, -10), root=(0, -.6, 0)),
}
# Where each part goes when it breaks: pixels to the side, up, back, and how it turns.
APART = {"head": (1, 5, 1, 34, 20, 8), "rightArm": (-5, 1, 1, 40, 0, 26), "leftArm": (5, -1, 2, -34, 0, -30), "rightLeg": (-3, -2, -2, -26, 0, 12), "leftLeg": (3, -1, 3, 30, 0, -14), "waist": (0, 2, 1, 12, -10, 0)}


def double():
    name = "glass_double"
    entity(name, {"description": {"properties": {"jjk:stance": {"type": "int", "range": [0, 15], "default": 0, "client_sync": True}, "jjk:life": {"type": "int", "range": [2, 120], "default": 10, "client_sync": True},
                                                 "jjk:size": {"type": "float", "range": [0.5, 3.0], "default": 1.0, "client_sync": True}, "jjk:faint": {"type": "int", "range": [0, 2], "default": 0, "client_sync": True}}}, **EVERY}, 7)
    write(RP / f"models/entity/{name}.geo.json", player(name))
    px = skin()
    looks = {"clear": px, "thin": seen(px, .66), "faint": seen(px, .4), "cracked": cracked(seen(px, .8), 5, 90), "broken": cracked(seen(px, .55), 5, 130, .7)}
    for look, art in looks.items(): save(f"{name}_{look}", Image.fromarray(art))
    clips = {f"animation.jjk.{name}.{key}": {"loop": True, "bones": {b: {"position" if b == "root" else "rotation": list(v)} for b, v in bones.items()}} for key, bones in STANCES.items()}
    out = "variable.apart"
    bones = {b: {"position": [f"{out} * {x}", f"{out} * {y}", f"{out} * {z}"], "rotation": [f"{out} * {a}", f"{out} * {c}", f"{out} * {d}"]} for b, (x, y, z, a, c, d) in APART.items()}
    # it is there at once, a little too large, and settles: a picture that has just been taken
    bones["root"] = {"scale": "query.property('jjk:size') * (1.0 + 0.16 * math.max(0.0, 1.0 - query.life_time * 12.0))"}
    clips[f"animation.jjk.{name}.live"] = {"loop": True, "bones": bones}
    write(RP / f"animations/{name}.animation.json", {"format_version": "1.8.0", "animations": clips})
    names = list(STANCES)
    write(RP / f"entity/{name}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": f"jjk:{name}", "materials": {"default": "entity_alphablend"}, "textures": {look: f"textures/entity/{name}_{look}" for look in looks},
        "geometry": {"default": f"geometry.jjk.{name}"}, "animations": {"live": f"animation.jjk.{name}.live", **{k: f"animation.jjk.{name}.{k}" for k in names}},
        "scripts": {"initialize": ["variable.k = 0.0;", "variable.apart = 0.0;"],
                    "pre_animation": ["variable.k = math.clamp(query.life_time * 20.0 / query.property('jjk:life'), 0.0, 1.0);", "variable.apart = math.max(0.0, variable.k - 0.72) * 3.6;"],
                    "animate": ["live", *({k: f"query.property('jjk:stance') == {i}"} for i, k in enumerate(names))]},
        "render_controllers": [f"controller.render.jjk.{name}"]}}})
    write(RP / f"render_controllers/{name}.render_controllers.json", {"format_version": "1.10.0", "render_controllers": {f"controller.render.jjk.{name}": {
        "arrays": {"textures": {"Array.looks": ["Texture.clear", "Texture.thin", "Texture.faint", "Texture.cracked", "Texture.broken"]}},
        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Array.looks[variable.k > 0.86 ? 4 : (variable.k > 0.7 ? 3 : query.property('jjk:faint'))]"], "ignore_lighting": True}}})


# ---------------------------------------------------------------- the pane
WIDE, HIGH = 16, 34  # pixels; at size 1 it is two blocks and a bit high


def plate(light=None, cracks=0, seed=0):
    """What is seen through the front: nearly clear, a light that slides over it, cracks that all begin where the blow landed."""
    w, h = WIDE - 2, HIGH - 2
    px = np.zeros((h, w, 4), np.uint8)
    px[:] = (128, 230, 250, 74)
    for y in range(h):
        for x in range(w):
            off = x + y * .5
            if light is not None and (abs(off - light) < 2.4 or abs(off - light - 4.6) < .8): px[y, x] = (238, 255, 255, 150)
            elif (off + 3) % 19 < 1: px[y, x] = (214, 250, 255, 96)
    g = np.random.default_rng(seed)
    for i in range(cracks):
        x, y, way = w * .52, h * .38, (i + g.uniform(-.3, .3)) / cracks * 2 * math.pi
        for _ in range(40):
            i0, j0 = int(x), int(y)
            if not (0 <= i0 < w and 0 <= j0 < h): break
            px[j0, i0] = (250, 255, 255, 235)
            if g.random() < .16 and 0 < i0 < w - 1: px[j0, i0 + 1] = (92, 206, 236, 190)
            x += math.cos(way) * .8; y += math.sin(way) * .8; way += g.uniform(-.42, .42)
    return px


def bar(w, h, bright):
    px = np.zeros((h, w, 4), np.uint8)
    px[:] = (168, 244, 255, 170) if bright else (74, 196, 232, 150)
    for y in range(h):
        for x in range(w):
            if abs((x * .5 + y) - h * .3) < 1.2 or x in (0, w - 1) and w > 1: px[y, x] = (246, 255, 255, 235)
    return px


def pane():
    name = "glass_pane"
    entity(name, {"description": {"properties": {"jjk:state": {"type": "int", "range": [0, 2], "default": 0, "client_sync": True}, "jjk:size": {"type": "float", "range": [0.3, 4.0], "default": 1.0, "client_sync": True}}}, **EVERY}, 9)
    w, h = WIDE - 2, HIGH - 2
    looks = {"clear": plate(), **{f"light{i}": plate(-4 + 9 * i) for i in range(1, 4)}, "cracked": plate(None, 6, 3), "broken": plate(None, 13, 3)}
    for look, front in looks.items():
        art = np.zeros((64, 64, 4), np.uint8)
        art[0:h, 0:w] = front; art[0:h, w:2 * w] = front[:, ::-1]
        art[0:HIGH, 32] = bar(1, HIGH, True)[:, 0]; art[0:HIGH, 34:38] = bar(4, HIGH, True); art[0:HIGH, 40] = bar(1, HIGH, False)[:, 0]; art[0:HIGH, 42:46] = bar(4, HIGH, False)
        art[40, 0:w] = bar(w, 1, True)[0]; art[42:46, 0:w] = bar(w, 4, True); art[48, 0:w] = bar(w, 1, False)[0]; art[50:54, 0:w] = bar(w, 4, False)
        save(f"{name}_{look}", Image.fromarray(art))
    uv = lambda x, y, a, b: {"uv": [x, y], "uv_size": [a, b]}

    def post(x, bright):
        u = 32 if bright else 40
        return {"origin": [x, 0, -2], "size": [1, HIGH, 4], "uv": {"north": uv(u, 0, 1, HIGH), "south": uv(u, 0, 1, HIGH), "east": uv(u + 2, 0, 4, HIGH), "west": uv(u + 2, 0, 4, HIGH), "up": uv(u + 2, 0, 1, 4), "down": uv(u + 2, 0, 1, 4)}}

    def beam(y, bright):
        v = 40 if bright else 48
        return {"origin": [-w / 2, y, -2], "size": [w, 1, 4], "uv": {"north": uv(0, v, w, 1), "south": uv(0, v, w, 1), "up": uv(0, v + 2, w, 4), "down": uv(0, v + 2, w, 4)}}
    plates = [{"origin": [-w / 2, 1, z], "size": [w, h, 0], "uv": {side: uv(u, 0, w, h)}} for z, side, u in ((-1.2, "north", 0), (1.2, "south", w))]
    write(RP / f"models/entity/{name}.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": f"geometry.jjk.{name}", "texture_width": 64, "texture_height": 64,
          "visible_bounds_width": 6, "visible_bounds_height": 8, "visible_bounds_offset": [0, 2, 0]}, "bones": [
              {"name": "root", "pivot": [0, 0, 0]},
              {"name": "slab", "parent": "root", "pivot": [0, HIGH / 2, 0], "cubes": [post(-WIDE / 2, True), post(WIDE / 2 - 1, False), beam(HIGH - 1, True), beam(0, False), *plates]}]}]})
    write(RP / f"animations/{name}.animation.json", {"format_version": "1.8.0", "animations": {f"animation.jjk.{name}.live": {"loop": True, "bones": {
        "root": {"scale": "query.property('jjk:size')"},
        # it closes on them from the front and the back, and trembles once it is cracked
        "slab": {"scale": [1, 1, "1.0 + 5.0 * math.max(0.0, 1.0 - query.life_time * 9.0)"], "position": ["query.property('jjk:state') > 0 ? math.sin(query.life_time * 4000.0) * 0.35 : 0.0", 0, 0]}}}}})
    write(RP / f"entity/{name}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": f"jjk:{name}", "materials": {"default": "entity_alphablend"}, "textures": {look: f"textures/entity/{name}_{look}" for look in looks},
        "geometry": {"default": f"geometry.jjk.{name}"}, "animations": {"live": f"animation.jjk.{name}.live"}, "scripts": {"animate": ["live"]}, "render_controllers": [f"controller.render.jjk.{name}"]}}})
    write(RP / f"render_controllers/{name}.render_controllers.json", {"format_version": "1.10.0", "render_controllers": {f"controller.render.jjk.{name}": {
        "arrays": {"textures": {"Array.looks": ["Texture.light1", "Texture.light2", "Texture.light3", "Texture.clear", "Texture.cracked", "Texture.broken"]}},
        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
        "textures": ["Array.looks[query.property('jjk:state') > 0 ? 3 + query.property('jjk:state') : math.min(3, math.mod(math.floor(query.life_time * 14.0), 11))]"], "ignore_lighting": True}}})
    # whoever is behind the glass is as flat as a picture; `round` takes that back. Played by the script on whatever was frozen, so it names the bones most models have
    flat = {"loop": True, "animation_length": 60, "bones": {"root": {"scale": [1, 1, .16]}, "waist": {"scale": [1, 1, .5]}}}
    write(RP / "animations/projection_flat.animation.json", {"format_version": "1.8.0", "animations": {"animation.jjk.projection.flat": flat,
          "animation.jjk.projection.round": {"loop": False, "animation_length": .1, "bones": {"root": {"scale": 1}, "waist": {"scale": 1}}}}})


if __name__ == "__main__":
    double()
    pane()
    print("glass_double and glass_pane written")

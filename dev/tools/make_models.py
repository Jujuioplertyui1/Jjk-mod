#!/usr/bin/env python3
"""Draws every technique model: what flies or hangs in the world, and what the player holds.

Writes behaviour, client entities, attachables, geometry, animations, controllers and textures.
Own art, no random noise, so a clean rerun gives the same bytes.
Emissive rule of `entity_emissive_alpha`: alpha 255 = lit by the world, lower = glows on its own, 0 = cut out.
Run:  python3 dev/tools/make_models.py
"""
import json
import math
from pathlib import Path

from PIL import Image

import particles_projection as pencil

ROOT = Path(__file__).resolve().parents[2]
BP, RP = ROOT / "JJK_BP", ROOT / "JJK_RP"


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, indent=2) + "\n"
    if not path.exists() or path.read_text() != text:
        path.write_text(text)


def save(name, img):
    path = RP / "textures" / "entity" / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, optimize=True)


def rgba(colour, alpha=255):
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5)) + (alpha,)


# ---------------------------------------------------------------- behaviour

GONE = {"jjk:gone": {"minecraft:instant_despawn": {}}}


def entity(name, components, seconds):
    """Every model cleans itself up after `seconds` if the script does not, and is never saved with the world."""
    write(BP / "entities" / f"{name}.json", {
        "format_version": "1.21.50",
        "minecraft:entity": {
            "description": {"identifier": f"jjk:{name}", "is_spawnable": False, "is_summonable": True, **components.pop("description", {})},
            "component_groups": GONE,
            "components": {
                **components,
                "minecraft:transient": {},
                "minecraft:timer": {"time": seconds, "looping": False, "time_down_event": {"event": "jjk:expire", "target": "self"}},
                "minecraft:conditional_bandwidth_optimization": {
                    "default_values": {"max_optimized_distance": 80, "max_dropped_ticks": 7, "use_motion_prediction_hints": True},
                },
            },
            "events": {"jjk:expire": {"add": {"component_groups": ["jjk:gone"]}}},
        },
    })


def behaviours():
    untouchable = {
        "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
        "minecraft:cannot_be_attacked": {},
        "minecraft:fire_immune": {},
        "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
        # without this, arrows stop on it and knock it away
        "minecraft:custom_hit_test": {"hitboxes": [{"width": 0, "height": 0, "pivot": [0, -100, 0]}]},
    }
    entity("fuga_arrow", {
        "description": {"runtime_identifier": "minecraft:arrow"},
        "minecraft:type_family": {"family": ["projectile", "fuga_arrow"]},
        "minecraft:collision_box": {"width": 0.3, "height": 0.3},
        "minecraft:physics": {},
        "minecraft:projectile": {
            "anchor": "eye_height", "power": 2.4, "gravity": 0, "inertia": 1, "liquid_inertia": 1,
            "uncertainty_base": 0, "uncertainty_multiplier": 0, "on_hit": {"remove_on_hit": {}},
        },
    }, 5)
    entity("pebble", {
        "description": {"runtime_identifier": "minecraft:snowball"},
        "minecraft:type_family": {"family": ["projectile", "pebble"]},
        "minecraft:collision_box": {"width": 0.25, "height": 0.25},
        "minecraft:physics": {},
        "minecraft:projectile": {
            "anchor": "eye_height", "power": 1.5, "gravity": 0.05, "inertia": 0.99, "liquid_inertia": 0.8,
            "uncertainty_base": 0, "uncertainty_multiplier": 0, "should_bounce": "if_no_damage_dealt",
            "on_hit": {"stick_in_ground": {"shake_time": 0}},
        },
    }, 15)


# ---------------------------------------------------------------- drawing

# Five steps per colour of the contract: core, light, colour, shade, falloff. The core glows most, the falloff takes some light.
def ramp(*colours):
    return dict(zip("wlmdk", (rgba(c, a) for c, a in zip(colours, (26, 30, 40, 70, 130)))))


BLUE = ramp("#E8FAFF", "#9ADFFF", "#3FB8FF", "#1F6FC4", "#12305E")
TEAL = ramp("#F0FFFA", "#A6FAE4", "#35E0C2", "#148C7D", "#0D4340")
RED = ramp("#FFF0E0", "#FFB08C", "#FF5A36", "#BF3325", "#5E1712")
PURPLE = ramp("#F6E8FF", "#D2A2FF", "#A24BFF", "#6A22BE", "#2C1152")
PALE = ramp("#F8FDFF", "#DDF3FA", "#BFE6F2", "#7F9FAC", "#33454F")
BONE = ramp("#FFFFFF", "#F4EDE4", "#D8BDB2", "#A8434F", "#7A1F2B")
GOLD = ramp("#FFFDF2", "#FFE9A8", "#F2C14E", "#A9741F", "#4B2E0C")
FIRE = ramp("#FFF8E2", "#FFD98C", "#FFB23E", "#EE6A1C", "#8A2C10")
FILM = ramp("#F4FFFF", "#B4F2FF", "#5CCBE6", "#1B6E92", "#0C2B3C")
PENCIL = ramp("#DDFBFF", "#8CE9FC", "#3FC0E4", "#1A7FAE", "#0E3550")


def paint(width, height, tone_at, tones):
    """`tone_at(x, y)` gives a letter of the palette, or None for a hole. x and y count from the middle."""
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    for py in range(height):
        for px in range(width):
            tone = tone_at(px + 0.5 - width / 2, py + 0.5 - height / 2)
            if tone:
                img.putpixel((px, py), tones[tone])
    return img


def stamp(rows, tones):
    """Draws rows of palette letters, a dot is a hole."""
    img = Image.new("RGBA", (len(rows[0]), len(rows)), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, tone in enumerate(row):
            if tone != ".":
                img.putpixel((x, y), tones[tone])
    return img


def bands(value, steps):
    """The letter of the first step that `value` is under: bands(r, [(1, "w"), (3, "m")])."""
    return next((tone for limit, tone in steps if value < limit), None)


def hollow(img, size):
    """The same drawing with a round hole in the middle, where a ball sits."""
    out = img.copy()
    for y in range(img.height):
        for x in range(img.width):
            if math.hypot(x + 0.5 - img.width / 2, y + 0.5 - img.height / 2) < size / 2:
                out.putpixel((x, y), (0, 0, 0, 0))
    return out


def outlined(img, colour):
    """A one pixel edge around everything drawn. The image must leave room for it."""
    out = img.copy()
    for y in range(img.height):
        for x in range(img.width):
            near = ((x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if img.getpixel((x, y))[3] == 0 and any(0 <= a < img.width and 0 <= b < img.height and img.getpixel((a, b))[3] for a, b in near):
                out.putpixel((x, y), colour)
    return out


class Sheet:
    """One model texture. Drawings are packed in rows, equal ones once. Add the big ones first."""

    def __init__(self, width=64, height=64):
        self.img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        self.rows = []  # [top, height, used width]
        self.known = {}

    def add(self, art):
        key = (art.size, art.tobytes())
        if key not in self.known:
            row = next((r for r in self.rows if r[1] >= art.height and r[2] + art.width <= self.img.width), None)
            if row is None:
                top = sum(r[1] for r in self.rows)
                if top + art.height > self.img.height:
                    raise SystemExit(f"texture is full: no room for {art.size}")
                self.rows.append(row := [top, art.height, 0])
            self.img.paste(art, (row[2], row[0]))
            self.known[key] = (row[2], row[0])
            row[2] += art.width
        return self.known[key]


LIFE = "query.life_time"

# ---------------------------------------------------------------- building. Sizes in pixels, places from the middle of the model

def cube(size, at, uv, turn=None):
    corner = [round(p - s / 2, 3) for p, s in zip(at, size)]
    return {"origin": corner, "size": list(size), "uv": uv, **({"pivot": list(at), "rotation": list(turn)} if turn else {})}


def card(sheet, art, at=(0, 0, 0), turn=None):
    """A flat drawing that looks the same from both sides, facing forward until it is turned."""
    (u, v), (w, h) = sheet.add(art), art.size
    return cube((w, h, 0), at, {"north": {"uv": [u, v], "uv_size": [w, h]}, "south": {"uv": [u + w, v], "uv_size": [-w, h]}}, turn)


def block(sheet, size, front, at=(0, 0, 0), turn=None, side=None, top=None, texel=1):
    """A box. `front` covers north and south, `side` east and west, `top` up and down.
    A drawing that is too big is cut from its middle, one that is too small is stretched."""
    w, h, d = (k / texel for k in size)
    uv = {}
    for faces, art, (fw, fh) in ((("north", "south"), front, (w, h)), (("east", "west"), side or front, (d, h)), (("up", "down"), top or side or front, (w, d))):
        u, v = sheet.add(art)
        fw, fh = min(fw, art.width), min(fh, art.height)
        for face in faces:
            uv[face] = {"uv": [u + int(art.width - fw) // 2, v + int(art.height - fh) // 2], "uv_size": [round(fw, 3), round(fh, 3)]}
    return cube(size, at, uv, turn)


# How boxes make a round ball: width, height and depth of each, for every diameter in use.
BALLS = {
    4: [(4, 2, 2), (2, 4, 2), (2, 2, 4), (3, 3, 3)],
    6: [(6, 4, 4), (4, 6, 4), (4, 4, 6)],
    8: [(8, 4, 4), (4, 8, 4), (4, 4, 8), (6, 6, 6)],
    12: [(12, 6, 6), (6, 12, 6), (6, 6, 12), (10, 10, 8), (10, 8, 10), (8, 10, 10)],
}


def ball(sheet, art, at=(0, 0, 0)):
    """A ball that shows the round drawing `art` from every side."""
    return [block(sheet, size, art, at) for size in BALLS[art.width]]


def bone(name, cubes=(), parent=None, **more):
    return {"name": name, "pivot": [0, 0, 0], **({"parent": parent} if parent else {}), **({"cubes": list(cubes)} if cubes else {}), **more}


def geometry(name, bones, sheet, bounds, lift=0):
    """`lift` moves the whole model up: bound models are built around the hand, 24 pixels up."""
    def up(place):
        return [place[0], round(place[1] + lift, 3), place[2]]

    for part in bones:
        part["pivot"] = up(part["pivot"])
        for c in part.get("cubes", []):
            c["origin"] = up(c["origin"])
            if "pivot" in c:
                c["pivot"] = up(c["pivot"])
        for key, place in part.get("locators", {}).items():
            part["locators"][key] = up(place)
    width, height, middle = bounds
    write(RP / "models" / "entity" / f"{name}.geo.json", {
        "format_version": "1.16.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": f"geometry.jjk.{name}", "texture_width": sheet.img.width, "texture_height": sheet.img.height,
                "visible_bounds_width": width, "visible_bounds_height": height, "visible_bounds_offset": [0, middle, 0],
            },
            "bones": bones,
        }],
    })
    save(name, sheet.img)


def animation(name, clips, seconds=None):
    """Clips run for ever, or once for `seconds` and then hold their last frame."""
    once = {"loop": "hold_on_last_frame", "animation_length": seconds} if seconds else {"loop": True}
    write(RP / "animations" / f"{name}.animation.json", {
        "format_version": "1.8.0", "animations": {f"animation.jjk.{name}.{key}": {**once, "bones": bones} for key, bones in clips.items()},
    })


# ---------------------------------------------------------------- client side

def client(name, *, animations, scripts, extra=None):
    write(RP / "entity" / f"{name}.entity.json", {
        "format_version": "1.10.0",
        "minecraft:client_entity": {"description": {
            "identifier": f"jjk:{name}",
            "materials": {"default": "entity_emissive_alpha"},
            "textures": {"default": f"textures/entity/{name}"},
            "geometry": {"default": f"geometry.jjk.{name}"},
            "animations": animations,
            "scripts": scripts,
            **(extra or {}),
            "render_controllers": [f"controller.render.jjk.{name}"],
        }},
    })
    write(RP / "render_controllers" / f"{name}.render_controllers.json", {
        "format_version": "1.8.0",
        "render_controllers": {f"controller.render.jjk.{name}": {
            "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"],
        }},
    })


def trail(name, moving, effects):
    """Looping particles that start with the flight and end when it lands."""
    write(RP / "animation_controllers" / f"{name}.animation_controllers.json", {
        "format_version": "1.10.0",
        "animation_controllers": {f"controller.animation.jjk.{name}.trail": {
            "initial_state": "waiting",
            "states": {
                "waiting": {"transitions": [{"flying": moving}]},
                "flying": {"particle_effects": effects, "transitions": [{"waiting": f"!({moving})"}]},
            },
        }},
    })


FLAME_FRAMES = 3


def flame(x, y, frame, length, reach):
    """Fire along an arrow that flies to the right: it starts behind the head, and its tongues lean back and tear off."""
    back = 0.5 - x / length  # 0 at the tip, 1 at the tail
    if back < 0.16:
        return None
    side = 0.45 if y > 0 else 0
    lick = (back * 3.4 - frame / FLAME_FRAMES + side) % 1  # one tongue: rises slowly, then breaks off
    end = 1 - 0.09 * ((frame + (2 if y > 0 else 0)) % FLAME_FRAMES)  # the tail is never the same length
    wide = reach * math.sin(min(1, (back - 0.1) * 3) * math.pi / 2) * (1 - 0.35 * back) * (0.4 + 0.6 * lick) * min(1, max(0, end - back) * 4)
    if abs(y) > wide:
        return None
    return bands(abs(y) / wide + back * 0.3, [(0.42, "l"), (0.8, "m"), (99, "d")])


def arrowhead(x, y):
    """Points to the right. 12 wide, 11 high, barbs swept back."""
    tip = 5.8 - x
    if abs(y) > min(tip * 0.62, 5) or (abs(y) > 1 and abs(y) < (-1.5 - x) * 1.1):
        return None
    return bands(abs(y) / max(0.8, tip * 0.62), [(0.55, "w"), (99, "l")])


def fire_arrow(sheet, length, reach):
    """The burning arrow, flying forward: solid shaft and head, flames as three drawings that take turns."""
    fire = [outlined(paint(length, reach * 2 + 2, lambda x, y: flame(x, y, i, length - 2, reach), FIRE), FIRE["k"]) for i in range(FLAME_FRAMES)]
    bones, idle = [], {}
    for i, art in enumerate(fire):
        bones.append(bone(f"flame{i}", [card(sheet, art, turn=(0, 90, 45)), card(sheet, art, turn=(0, 90, -45))]))
        idle[f"flame{i}"] = {"scale": f"math.mod(math.floor({LIFE} * 14.0), {FLAME_FRAMES}) == {i}"}
    head = outlined(paint(14, 13, arrowhead, FIRE), FIRE["k"])
    shaft = paint(22, 2, lambda x, y: bands(-x, [(2, "w"), (7, "l"), (99, "m")]), FIRE)
    end = paint(2, 2, lambda x, y: "w", FIRE)
    front = -length / 2
    (u, v), (e, f) = sheet.add(shaft), sheet.add(end)
    sides = {"west": {"uv": [u + 22, v], "uv_size": [-22, 2]}, "east": {"uv": [u, v], "uv_size": [22, 2]}}  # the white end forward
    ends = {face: {"uv": [e, f], "uv_size": [2, 2]} for face in ("north", "south")}
    bones.append(bone("arrow", [
        cube((2, 2, 22), (0, 0, front + 17), {**sides, **ends}), cube((2, 2, 22), (0, 0, front + 17), sides, (0, 0, 90)),
        card(sheet, head, (0, 0, front + 7), (0, 90, 0)), card(sheet, head, (0, 0, front + 7), (0, 90, 90)),
    ]))
    return bones, idle


def fuga_arrow():
    sheet = Sheet()
    parts, flicker = fire_arrow(sheet, 36, 9)
    body = bone("body", locators={"tail": [0, 0, 16]})
    geometry("fuga_arrow", [body, *({**part, "parent": "body"} for part in parts)], sheet, (5, 5, 0))
    animation("fuga_arrow", {
        "aim": {"body": {"rotation": ["-query.target_x_rotation", "-query.target_y_rotation", 0]}},
        "burn": {**flicker, "arrow": {"rotation": [0, 0, f"{LIFE} * 540.0"]}},
    })
    trail("fuga_arrow", "query.life_time > 0.0", [{"effect": "fire", "locator": "tail"}, {"effect": "smoke", "locator": "tail"}])
    client("fuga_arrow", animations={"aim": "animation.jjk.fuga_arrow.aim", "burn": "animation.jjk.fuga_arrow.burn",
                                     "trail": "controller.animation.jjk.fuga_arrow.trail"},
           scripts={"animate": ["aim", "burn", "trail"]}, extra={"particle_effects": {"fire": "jjk:fuga_trail", "smoke": "jjk:fuga_trail_smoke"}})


def broken_ring(x, y):
    """Two shards of a ring, thick in front and drawn out to a point behind."""
    r, turn = math.hypot(x, y), math.degrees(math.atan2(y, x)) % 180
    if turn > 128:
        return None
    thick = 2.5 * (1 - turn / 128) + 0.5
    off = 12.4 - r
    if not -0.2 < off < thick:
        return None
    return bands(turn, [(18, "w"), (48, "l"), (96, "m"), (200, "d")])


STONE = {"w": rgba("#A9B0B8"), "l": rgba("#8E959E"), "m": rgba("#737A84"), "d": rgba("#585E68"), "k": rgba("#41464F"),
         "a": TEAL["l"], "b": TEAL["m"], "c": TEAL["d"]}
# A rough stone. One glowing seam climbs over every side and meets itself at the corners,
# so that it shows when the upper or the lower half is stuck in a block.
STONE_SIDE = ("lwalmm", "mbabmm", "bamdbb", "kdckdk")
STONE_TOP = ("mllwlm", "lwwllm", "lwllmd", "mllmml", "dmllmd", "ddmmdk")


def stone(sheet, texel=1):
    """The pebble, 6 wide: one lump with the seam and two that make it uneven. `texel` makes it bigger with the same drawing."""
    side, top = (stamp(rows, STONE) for rows in (STONE_SIDE, STONE_TOP))

    def lump(size, at, front, turn=None):
        return block(sheet, [k * texel for k in size], front, [k * texel for k in at], turn, top=top, texel=texel)

    return [lump((6, 4, 5), (0, 0, 0), side), lump((4, 2, 4), (-0.4, 1.7, 0.2), top, (0, 24, 5)), lump((4, 2, 3), (0.5, -1.6, 0), top, (0, -18, 4))]


def pebble():
    sheet = Sheet(16, 16)
    # The entity sits exactly on the surface it hit (measured), which can be a floor, a wall or a ceiling: only half of it sinks in.
    geometry("pebble", [bone("body", stone(sheet), locators={"middle": [0, 0, 0]})], sheet, (1.5, 1.5, 0), lift=0.5)
    animation("pebble", {"tumble": {"body": {"rotation": ["variable.turn", "variable.turn * 0.4", "variable.turn * 0.15"]}}})
    trail("pebble", "variable.fly", [{"effect": "trail", "locator": "middle"}])
    client("pebble", animations={"tumble": "animation.jjk.pebble.tumble", "trail": "controller.animation.jjk.pebble.trail"},
           scripts={
               "initialize": ["variable.turn = 0.0;", "variable.fly = 0.0;"],
               "pre_animation": [
                   "variable.fly = math.abs(query.position_delta(0)) + math.abs(query.position_delta(1)) + math.abs(query.position_delta(2)) > 0.02;",
                   "variable.turn = variable.turn + variable.fly * query.delta_time * 900.0;",
               ],
               "animate": ["tumble", "trail"],
           }, extra={"particle_effects": {"trail": "jjk:pebble_trail"}})


# ---------------------------------------------------------------- held models

# A model bound with item_slot_to_bone_name hangs on the hand so that its point (0, 24, 0) is the grip, as in Mojang's trident.
# Every held model is built around that point in a box of about 16 pixels, so all of them share the three clips below.
HAND = 24
FIRST_PERSON_ARM = (95, -45, 115)  # animation.player.first_person.empty_hand turns the arm like this, also around an item
# Where the middle of the model goes, in pixels to the right, up and forward as the player sees it, how it is turned there, and its size.
FIRST_PERSON = {"move": (0.6, 3, 0), "turn": (-14, 30, 0), "scale": 0.38}
THIRD_PERSON = {"move": (-0.5, -4, -2.5), "turn": (18, 0, 0), "scale": 0.4}


def matmul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def turned(angles):
    """The matrix Bedrock makes of [x, y, z] degrees, with x pointing right as the player sees it."""
    x, y, z = (math.radians(a) for a in (angles[0], angles[1], angles[2]))
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    about_x, about_y = [[1, 0, 0], [0, cx, sx], [0, -sx, cx]], [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]
    about_z = [[cz, sz, 0], [-sz, cz, 0], [0, 0, 1]]
    return matmul(about_z, matmul(about_y, about_x))


def in_arm(move, turn, arm):
    """The same place and turn, seen from a bone that is itself turned by `arm`: what an animation has to say to undo it."""
    back = [list(row) for row in zip(*turned(arm))]
    m = matmul(back, turned(turn))
    angles = (math.atan2(-m[2][1], m[2][2]), math.asin(max(-1, min(1, -m[2][0]))), math.atan2(-m[1][0], m[0][0]))
    return [round(sum(back[i][k] * move[k] for k in range(3)), 3) for i in range(3)], [round(math.degrees(a), 2) for a in angles]


def hold_clips():
    place, turn = in_arm(FIRST_PERSON["move"], FIRST_PERSON["turn"], FIRST_PERSON_ARM)
    right, up, forward = FIRST_PERSON["move"]
    # The other arm is not turned in first person, it just hangs. 17.4, 1.9 and 16.2 bring its grip to the mirrored place.
    other = [round(-17.4 - right, 3), round(1.9 + up, 3), round(16.2 + forward, 3)]
    x, y, z = FIRST_PERSON["turn"]
    animation("held", {
        "first_person": {"held": {"position": place, "rotation": turn, "scale": FIRST_PERSON["scale"]}},
        "first_person_off_hand": {"held": {"position": other, "rotation": [x, -y, -z], "scale": FIRST_PERSON["scale"]}},
        "third_person": {"held": {"position": list(THIRD_PERSON["move"]), "rotation": list(THIRD_PERSON["turn"]), "scale": THIRD_PERSON["scale"]}},
    })


def held(item, sheet, bones, idle):
    """One item in the hand: geometry, its idle motion and the attachable. Without the attachable the game shows the flat icon."""
    name = f"held_{item}"
    grip = bone("held", binding="query.item_slot_to_bone_name(context.item_slot)")
    geometry(name, [grip, *(b if "parent" in b else {**b, "parent": "held"} for b in bones)], sheet, (4, 4, 1), lift=HAND)
    animation(name, {"idle": idle})
    first = "context.is_first_person == 1.0"
    write(RP / "attachables" / f"{item}.entity.json", {
        "format_version": "1.10.0",
        "minecraft:attachable": {"description": {
            "identifier": f"jjk:{item}",
            "materials": {"default": "entity_emissive_alpha", "enchanted": "entity_alphatest_glint"},
            "textures": {"default": f"textures/entity/{name}", "enchanted": "textures/misc/enchanted_item_glint"},
            "geometry": {"default": f"geometry.jjk.{name}"},
            "animations": {
                "first_person": "animation.jjk.held.first_person",
                "first_person_off_hand": "animation.jjk.held.first_person_off_hand",
                "third_person": "animation.jjk.held.third_person",
                "idle": f"animation.jjk.{name}.idle",
            },
            "scripts": {"animate": [
                {"first_person": f"{first} && context.item_slot == 'main_hand'"},
                {"first_person_off_hand": f"{first} && context.item_slot != 'main_hand'"},
                {"third_person": "context.is_first_person == 0.0"},
                "idle",
            ]},
            "render_controllers": ["controller.render.item_default"],
        }},
    })


def heart_of(size, tones, *limits):
    """The round face of a ball: near white in the middle, its colour at the rim."""
    steps = list(zip(limits, "wlmd")) + [(99, "wlmd"[len(limits)])]
    return paint(size, size, lambda x, y: bands(math.hypot(x, y), steps), tones)


def spiral(x, y, reach):
    """Two arms that wind into the middle, light on the leading edge."""
    r = math.hypot(x, y)
    if not 2 < r < reach:
        return None
    turn = (math.degrees(math.atan2(y, x)) + 62 * math.log(r)) % 180
    return bands(turn, [(18, "l"), (46, "m"), (72 - r * 2, "d")])


def held_blue():
    """The pull: a white heart, two arms winding into it, and scraps that are drawn in."""
    sheet = Sheet()
    arms = outlined(paint(22, 22, lambda x, y: spiral(x, y, 10), BLUE), BLUE["k"])
    scrap = paint(2, 2, lambda x, y: "l", BLUE)
    bones = [
        bone("disc", [card(sheet, arms, (0, 0, z)) for z in (-0.5, 0.5)]),
        bone("heart", ball(sheet, heart_of(6, BLUE, 2, 3))),
    ]
    idle = {"disc": {"rotation": [-38, 0, f"{LIFE} * 75.0"]}, "heart": {"rotation": [f"{LIFE} * 40.0", f"{LIFE} * 55.0", 0]}}
    for i in range(3):
        bones.append(bone(f"scrap{i}", [block(sheet, (2, 2, 2), scrap, (10, 0, 0))]))
        idle[f"scrap{i}"] = {"rotation": [-38 + i * 25, 0, f"{LIFE} * 130.0 + {i * 120}"], "scale": f"1.0 - math.mod({LIFE} * 0.6 + {round(i / 3, 2)}, 1.0)"}
    held("blue", sheet, bones, idle)


def star(x, y):
    """Eight rays, long and short in turn."""
    r, angle = math.hypot(x, y), math.degrees(math.atan2(y, x)) % 45
    long = int(math.degrees(math.atan2(y, x)) % 360 / 45 + 0.5) % 2 == 1
    off = r * math.sin(math.radians(min(angle, 45 - angle)))
    room = (10.6 - r) * 0.3 if long else (7.4 - r) * 0.42
    if off > room and r > 3.4:
        return None
    return bands(r + off, [(3.6, "w"), (5.2, "l"), (8.6, "m"), (99, "d")])


def held_red():
    """The push: rays that beat outwards from a white-hot heart."""
    sheet = Sheet()
    rays = hollow(outlined(paint(22, 22, star, RED), RED["k"]), 5)
    beat = f"math.pow(math.abs(math.sin({LIFE} * 110.0)), 6.0)"  # short and hard, then rest
    bones = [
        bone("spin"),
        bone("rays", [card(sheet, rays), card(sheet, rays, turn=(0, 90, 0)), card(sheet, rays, turn=(90, 0, 0))], "spin"),
        bone("heart", ball(sheet, heart_of(6, RED, 2.2, 3.2)), "spin"),
    ]
    held("red", sheet, bones, {
        "spin": {"rotation": [f"20.0 + {LIFE} * 22.0", f"{LIFE} * 34.0", 0]},
        "rays": {"scale": f"0.86 + {beat} * 0.22"},
        "heart": {"scale": f"1.0 + {beat} * 0.3"},
    })


def loops(x, y):
    """The sign for infinity as one line of light."""
    curve = ((9 * math.cos(t) / (1 + math.sin(t) ** 2), 10.5 * math.sin(t) * math.cos(t) / (1 + math.sin(t) ** 2)) for t in (k * math.tau / 160 for k in range(160)))
    return bands(min(math.hypot(x - a, y - b) for a, b in curve), [(0.6, "w"), (1.2, "l")])


def held_infinity():
    """Stillness: the sign itself, and two thin rings around it that never touch it or each other."""
    sheet = Sheet()
    sign = outlined(paint(24, 12, loops, PALE), PALE["d"])
    left, right = sign.crop((0, 0, 12, 12)), sign.crop((12, 0, 24, 12))

    def ring(size, gap):
        return paint(size, size, lambda x, y: ("m" if abs(y) > size * gap + 1 else "d")
                     if abs(math.hypot(x, y) - size / 2 + 0.7) < 0.62 and abs(y) > size * gap else None, PALE)

    bones = [
        bone("sign", [card(sheet, art, (side * 5.85, 0, z), (0, side * 16, 0)) for art, side in ((left, -1), (right, 1)) for z in (-0.5, 0.5)]),
        bone("outer", [card(sheet, ring(24, 0.2))]),
        bone("inner", [card(sheet, ring(20, 0.28))]),
    ]
    held("infinity", sheet, bones, {
        "sign": {"rotation": [0, f"math.sin({LIFE} * 28.0) * 22.0", 0], "scale": f"1.0 + math.sin({LIFE} * 56.0) * 0.03"},
        "outer": {"rotation": [0, f"{LIFE} * 16.0", 0]},
        "inner": {"rotation": [0, f"90.0 - {LIFE} * 16.0", 0]},
    })


def held_hollow_purple():
    """Blue and Red circle each other, and where they meet something else begins."""
    sheet = Sheet()
    spark = paint(2, 2, lambda x, y: "l", PURPLE)
    rim = lambda tones: paint(8, 8, lambda x, y: bands(math.hypot(x, y), [(1.5, "l"), (3.7, "m"), (99, "d")]), tones)
    bones = [
        bone("pair", [*ball(sheet, rim(BLUE), (-6.5, 0, 0)), *ball(sheet, rim(RED), (6.5, 0, 0))]),
        bone("heart", ball(sheet, heart_of(8, PURPLE, 2.3, 3.3, 5))),
    ]
    idle = {
        "pair": {"rotation": [18, 24, f"{LIFE} * -48.0"], "scale": [f"1.0 + math.sin({LIFE} * 96.0) * 0.09", 1, 1]},
        "heart": {"rotation": [f"{LIFE} * 30.0", f"{LIFE} * 41.0", 0], "scale": f"1.08 + math.sin({LIFE} * 96.0) * 0.08"},
    }
    for i in range(3):
        bones.append(bone(f"spark{i}", [block(sheet, (1.5, 1.5, 1.5), spark, (9, 0, 0))]))
        idle[f"spark{i}"] = {"rotation": [i * 50, 0, f"{i * 120} - {LIFE} * 70.0"], "scale": f"math.mod({LIFE} * 0.8 + {round(i / 3, 2)}, 1.0) * 1.2"}
    held("hollow_purple", sheet, bones, idle)


def blade(x, y, length, bend, thick):
    """A cut in the air: a slim crescent, white with a wine edge along the inside."""
    along = 2 * x / length
    if abs(along) >= 1:
        return None
    off = y - bend * (along * along - 0.5)
    half = thick * (1 - along * along) ** 0.7
    return None if abs(off) > half + 0.3 else bands(off / max(half, 0.6), [(0.3, "w"), (0.75, "l"), (9, "d")])


def held_maximum():
    """Everything at once: a burst that keeps pushing against the octagon around it."""
    sheet = Sheet()
    octagon = lambda x, y: max(abs(x), abs(y), (abs(x) + abs(y)) * 0.7071)
    rim = outlined(paint(26, 26, lambda x, y: ("l" if x + y < -6 else "m") if 10.3 < octagon(x, y) < 11.9 else None, GOLD), GOLD["d"])
    rays = hollow(outlined(paint(22, 22, star, GOLD), GOLD["k"]), 5)
    push = f"math.pow(math.abs(math.sin({LIFE} * 70.0)), 4.0)"
    bones = [
        bone("rim", [card(sheet, rim)]),
        bone("cross", [card(sheet, rim)]),
        bone("rays", [card(sheet, rays), card(sheet, rays, turn=(0, 90, 0))]),
        bone("heart", ball(sheet, heart_of(6, GOLD, 2.2, 3.2))),
    ]
    held("maximum", sheet, bones, {
        "rim": {"rotation": [0, f"{LIFE} * 24.0", 0], "scale": f"1.0 + {push} * 0.06"},
        "cross": {"rotation": [0, f"90.0 + {LIFE} * 24.0", 0], "scale": f"1.0 + {push} * 0.06"},
        "rays": {"rotation": [0, f"{LIFE} * -36.0", 0], "scale": f"0.74 + {push} * 0.22"},
        "heart": {"scale": f"1.0 + {push} * 0.35"},
    })


def held_dismantle():
    """One long blade that slowly turns about itself, and two thin echoes of it."""
    sheet = Sheet()
    main = outlined(paint(30, 11, lambda x, y: blade(x, y, 28, 5, 1.9), BONE), BONE["k"])
    echo = paint(16, 4, lambda x, y: blade(x, y, 16, 2.4, 0.4), {**BONE, "d": BONE["l"], "w": BONE["l"]})
    held("dismantle", sheet, [
        bone("cut", rotation=[0, 0, 42]),
        bone("main", [card(sheet, main, (0, 0, z)) for z in (-0.4, 0.4)] + [card(sheet, main, turn=(90, 0, 0))], "cut"),
        bone("echo0", [card(sheet, echo, (0, 6.5, 2))], "cut"),
        bone("echo1", [card(sheet, echo, (0, -6.5, -2))], "cut"),
    ], {
        "main": {"rotation": [f"math.sin({LIFE} * 40.0) * 38.0", 0, 0]},
        "echo0": {"position": [f"math.mod({LIFE} * 9.0, 14.0) - 7.0", 0, 0], "scale": f"math.sin(math.mod({LIFE} * 9.0, 14.0) / 14.0 * 180.0)"},
        "echo1": {"position": [f"7.0 - math.mod({LIFE} * 7.0, 14.0)", 0, 0], "scale": f"math.sin(math.mod({LIFE} * 7.0, 14.0) / 14.0 * 180.0)"},
    })


WINE = {"w": rgba("#B24A56"), "l": rgba("#9A3543"), "m": rgba("#7A1F2B"), "d": rgba("#571520"), "k": rgba("#3A0D16")}
FLESH = ("wwlllm", "wlllmm", "llmmlm", "lmmmmd", "lmlmmd", "mmmddk")


def held_cleave():
    """Something that is already cut: eight pieces around white-hot cuts, and the halves slide apart."""
    sheet = Sheet()
    skin = stamp(FLESH, WINE)
    cut = paint(20, 1, lambda x, y: bands(abs(x), [(7, "w"), (9, "l"), (99, "m")]), BONE)
    glow = paint(8, 8, lambda x, y: "w", BONE)
    (u, v), pieces = sheet.add(cut), {-1: [], 1: []}
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (-1, 1):
                pieces[y].append(block(sheet, (6, 6, 6), skin, (x * 3.6, y * 3.6, z * 3.6)))

    def line(at, turn):
        return cube((20, 1, 1), at, {face: {"uv": [u, v], "uv_size": [20, 1]} for face in ("north", "south", "up", "down")}, turn)

    slide = f"math.pow(math.abs(math.sin({LIFE} * 48.0)), 5.0)"
    held("cleave", sheet, [
        bone("turn"),
        bone("glow", [block(sheet, (8, 8, 8), glow)], "turn"),
        bone("upper", pieces[1], "turn"), bone("lower", pieces[-1], "turn"),
        bone("cuts", [line((0, 0, z), (0, 0, 0)) for z in (-7, 7)] + [line((0, 0, z), (0, 0, 90)) for z in (-7, 7)]
             + [line((x, 0, 0), (0, 90, 0)) for x in (-7, 7)] + [line((x, 0, 0), (0, 0, 90)) for x in (-7, 7)], "turn"),
    ], {
        "turn": {"rotation": [f"16.0 + math.sin({LIFE} * 31.0) * 8.0", f"{LIFE} * 26.0", 12]},
        "upper": {"position": [f"{slide} * 2.2", 0, 0]}, "lower": {"position": [f"{slide} * -2.2", 0, 0]},
        "cuts": {"scale": f"1.0 + {slide} * 0.12"},
    })


def web(x, y, reach):
    """Eight threads and three rounds of sagging thread between them."""
    r, angle = math.hypot(x, y), math.degrees(math.atan2(y, x)) % 45
    off = r * math.sin(math.radians(min(angle, 45 - angle)))
    if r < 1.6 or (off < 0.56 and r < reach):
        return "w"
    sag = 1 - 0.2 * math.sin(math.radians(angle * 4))
    return "l" if any(abs(r - ring * sag) < 0.55 for ring in (reach * 0.4, reach * 0.66, reach * 0.93)) else None


def held_spiderweb():
    """A net lying over the palm: threads in front, a wine-dark one turning the other way behind."""
    sheet = Sheet()
    front = paint(25, 25, lambda x, y: web(x, y, 12), BONE)
    back = paint(21, 21, lambda x, y: {"w": "d", "l": "k"}.get(web(x, y, 10)), BONE)
    knot = heart_of(4, BONE, 1.3)
    held("spiderweb", sheet, [
        bone("net", rotation=[-46, 0, 0]),
        bone("front", [card(sheet, front)], "net"), bone("back", [card(sheet, back, (0, 0, 2.5))], "net"), bone("knot", ball(sheet, knot), "net"),
    ], {
        "front": {"rotation": [0, 0, f"{LIFE} * 14.0"], "scale": f"1.0 + math.sin({LIFE} * 80.0) * 0.04"},
        "back": {"rotation": [0, 0, f"{LIFE} * -20.0"]},
        "knot": {"rotation": [0, 0, f"{LIFE} * 60.0"]},
    })


def held_fuga():
    """The arrow of fire, standing on its tail."""
    sheet = Sheet()
    parts, flicker = fire_arrow(sheet, 30, 9)
    held("fuga", sheet, [bone("up", rotation=[-68, -20, 0]), *({**part, "parent": "up"} for part in parts)],
         {"up": {"position": [0, f"math.sin({LIFE} * 70.0) * 0.8", 0]}, **flicker})


def hands(sheet, tones, edge):
    """Two open hands, palm to palm, fingers up. Each turns about its wrist."""
    def skin(width, height, shade):
        art = Image.new("RGBA", (width, height), tones[shade])
        for y in range(height):
            for x in range(width):
                if not edge:
                    line = tones["d"] if y == height - 1 else None
                elif width > 3:  # only the outline is really there
                    line = edge if x in (0, width - 1) or y in (0, height - 1) else None
                else:  # too narrow for an outline: a lit tip and one dim line down the side
                    line = edge if y == 0 else TEAL["d"] if x == 0 else None
                if line:
                    art.putpixel((x, y), line)
        return art

    def one(side):
        a, b = ("l", "m") if side > 0 else ("m", "m")
        x = side * 1.7
        parts = [block(sheet, (3, 6, 8), skin(3, 6, b), (x, -1, 0), side=skin(8, 6, a)),
                 block(sheet, (2, 5, 2), skin(2, 5, b), (x, 1.6, -4.6), (28, 0, 0), side=skin(2, 5, a)),
                 block(sheet, (4, 4, 6), skin(4, 4, "d"), (x + side * 0.4, -6, 0), side=skin(6, 4, "d"))]
        for k, tall in enumerate((5, 6, 7, 5)):
            parts.append(block(sheet, (2.6, tall, 1.7), skin(3, tall, b), (x, 2 + tall / 2, -3.05 + k * 2.05), side=skin(2, tall, a)))
        return parts

    wrist = -8
    return [bone(name, one(side), pivot=[0, wrist, 0]) for name, side in (("left", -1), ("right", 1))]


def held_clap():
    """Hands that clap softly, and light where they meet."""
    sheet = Sheet()
    ray = paint(2, 5, lambda x, y: "w" if y > 0 else "l", TEAL)
    # apart for most of the time, together for a moment
    apart = f"math.pow(math.abs(math.cos({LIFE} * 75.0)), 0.6)"
    flash = f"math.max(0.0, 1.0 - {apart} * 3.0)"
    rays = [block(sheet, (2, 5, 2), ray, at, turn) for at, turn in (((0, 13.5, 0), (0, 0, 0)), ((0, 11.5, -7), (38, 0, 0)), ((0, 11.5, 7), (-38, 0, 0)))]
    held("clap", sheet, [bone("turn", rotation=[0, 52, 0]), *({**hand, "parent": "turn"} for hand in hands(sheet, TEAL, None)), bone("rays", rays, "turn", pivot=[0, 6, 0])], {
        "left": {"rotation": [0, 0, f"{apart} * -20.0"]}, "right": {"rotation": [0, 0, f"{apart} * 20.0"]}, "rays": {"scale": flash},
    })


def held_fake_clap():
    """The same hands, but hollow, and they stop before they touch."""
    sheet = Sheet()
    ghost = {**TEAL, "l": TEAL["k"], "m": TEAL["k"], "d": TEAL["k"]}
    arc = paint(24, 24, lambda x, y: ("l" if y < 0 else "m") if abs(math.hypot(x, y) - 11.2) < 0.62 and (math.degrees(math.atan2(y, x)) + 20) % 90 < 46 else None, TEAL)
    near = f"math.abs(math.cos({LIFE} * 75.0))"
    held("fake_clap", sheet, [bone("arcs", [card(sheet, arc)]), bone("turn", rotation=[0, 52, 0]), *({**hand, "parent": "turn"} for hand in hands(sheet, ghost, TEAL["m"]))], {
        "arcs": {"rotation": [0, 0, f"{LIFE} * -25.0"]},
        "left": {"rotation": [0, 0, f"-9.0 - {near} * 14.0"]}, "right": {"rotation": [0, 0, f"9.0 + {near} * 14.0"]},
    })


def arrows(x, y):
    """Two arrows that chase each other around a circle."""
    r, turn = math.hypot(x, y), math.degrees(math.atan2(y, x)) % 180
    off = abs(r - 7.6)
    if turn < 112:
        return "m" if off < 1 and turn > 26 else None
    return "l" if turn < 152 and off < (152 - turn) / 40 * 3.3 else None


def held_partner_swap():
    """Two small figures that trade places, wait, and trade back."""
    sheet = Sheet()
    ring = outlined(paint(22, 22, arrows, TEAL), TEAL["k"])
    pale = {**TEAL, "m": rgba("#D8F3EC", 40), "d": rgba("#9CCFC5", 70), "l": rgba("#FFFFFF", 30)}

    def figure(tones, x):
        head = paint(4, 4, lambda a, b: "l" if a < 0 and b < 0 else "m", tones)
        chest = paint(7, 5, lambda a, b: "l" if b < -1.5 else "m" if b < 1 else "d", tones)
        return [block(sheet, (4, 4, 4), head, (x, 7, 0)), block(sheet, (5, 2, 3.5), chest.crop((1, 0, 6, 2)), (x, 3.4, 0), top=head),
                block(sheet, (7, 3, 4), chest.crop((0, 2, 7, 5)), (x, 0.9, 0))]

    beat = f"math.mod({LIFE} * 0.5, 1.0)"  # two seconds: half of it the trade, half the wait
    swap = f"(math.floor({LIFE} * 0.5) + 0.5 - 0.5 * math.cos(math.min(1.0, {beat} * 2.0) * 180.0)) * 180.0"
    held("partner_swap", sheet, [
        bone("tilt", rotation=[24, 0, 0]),  # shows the player the ring on the ground
        bone("ring", [card(sheet, ring, (0, -1.6, 0), (90, 0, 0))], "tilt"),
        bone("pair", [*figure(TEAL, -6), *figure(pale, 6)], "tilt"),
    ], {"pair": {"rotation": [0, swap, 0]}, "ring": {"rotation": [0, swap, 0]}})


def held_pebble():
    """The pebble itself, turning over the palm."""
    sheet = Sheet(16, 16)
    held("pebble", sheet, [bone("stone", stone(sheet, 2))], {"stone": {
        "rotation": [f"14.0 + math.sin({LIFE} * 33.0) * 10.0", f"{LIFE} * 45.0", 6], "position": [0, f"math.sin({LIFE} * 80.0) * 0.9", 0],
    }})


def drawn(picture, k, size, tones, art=None, at=(0, 0)):
    """One of the glass figures that run through the game, on a card of its own or laid onto `art`. `tones`: light, shade, edge."""
    there, dark = pencil.small(picture, k, size)
    one = Image.new("RGBA", art.size if art else (size + 2, size + 2))
    for y in range(size):
        for x in range(size):
            if there[y, x]:
                one.putpixel((x + 1 + at[0], y + 1 + at[1]), tones[1] if dark[y, x] else tones[0])
    one = outlined(one, tones[2])
    if art:
        one = Image.composite(one, art, one.getchannel("A").point(lambda a: 255 if a else 0))
    return one


NOW, BEFORE = (FILM["w"], FILM["m"], FILM["k"]), (PENCIL["m"], PENCIL["d"], PENCIL["k"])


def held_frame_run():
    """A flip book: eight drawings of a run, one after the other, and behind each of them the one before."""
    sheet, count = Sheet(128, 64), 8
    turn = f"math.mod(math.floor({LIFE} * 9.0), {count}.0)"  # it does not flow, it jumps from drawing to drawing
    bones, idle = [bone("page", rotation=[0, -14, 0])], {}
    for k in range(count):
        art = drawn(pencil.stride, (k - 1) % count, 18, BEFORE, Image.new("RGBA", (30, 22)), (0, 1))
        art = drawn(pencil.stride, k, 20, NOW, art, (8, 0))
        bones.append(bone(f"drawing{k}", [card(sheet, art)], "page"))
        idle[f"drawing{k}"] = {"scale": f"{turn} == {k}.0 ? 1.0 : 0.0"}
    held("frame_run", sheet, bones, idle)


def held_freeze_frame():
    """Somebody in a pane of glass. Now and then the first crack runs through it."""
    sheet = Sheet()
    glass = {**FILM, "g": rgba("#A9C8EC", 60), "s": rgba("#E6F2FF", 30)}

    def frame(x, y):
        if abs(x) > 8:
            return "l" if abs(x) < 10 and int(y + 40) % 4 < 2 else "k"
        return "w" if abs(y) > 11 else "s" if 5 < x - y < 7 or 8.4 < x - y < 9.4 else "g"

    pane = drawn(pencil.pose, 5, 20, BEFORE, paint(22, 24, frame, glass), (0, 1))
    lines = [((3, -11), (0, -5), (2, 0), (-4, 6), (-2, 11)), ((0, -5), (-7, -7)), ((2, 0), (8, 3)), ((-4, 6), (-8, 5))]

    def crack(x, y):
        def far(a, b):
            ux, uy = b[0] - a[0], b[1] - a[1]
            t = max(0, min(1, ((x - a[0]) * ux + (y - a[1]) * uy) / (ux * ux + uy * uy)))
            return math.hypot(x - a[0] - t * ux, y - a[1] - t * uy)
        return "w" if min(far(a, b) for path in lines for a, b in zip(path, path[1:])) < 0.72 else None

    cracks = paint(16, 22, crack, FILM)
    beat = f"math.mod({LIFE}, 3.2)"
    held("freeze_frame", sheet, [bone("pane", [card(sheet, pane)]), bone("crack", [card(sheet, cracks, (0, 0, z)) for z in (-0.6, 0.6)], "pane")], {
        "pane": {"rotation": [0, f"math.sin({LIFE} * 34.0) * 30.0", 0], "position": [f"{beat} > 2.6 && {beat} < 2.7 ? 0.7 : 0.0", 0, 0]},
        "crack": {"scale": f"{beat} > 2.6 ? 1.0 : 0.0"},
    })


def held_missing_frame():
    """Three pictures of a film. The one in the middle falls out, and is there again."""
    sheet = Sheet()

    def film(x, y):
        if abs(y) > 6:
            return "l" if abs(y) < 8 and int(x + 40) % 3 < 2 else "k"
        return "k" if abs(x) > 4 else "l"

    side = [drawn(pencil.stride, k, 10, (PENCIL["d"], PENCIL["d"], FILM["l"]), paint(10, 18, film, FILM), (-1, 3)) for k in (2, 5)]
    lost = drawn(pencil.pose, 4, 11, (PENCIL["m"], PENCIL["d"], PENCIL["w"]), paint(12, 15, lambda x, y: "d" if abs(x) > 5 or abs(y) > 6.5 else "w", PENCIL), (-1, 1))
    beat = f"math.mod({LIFE}, 2.6)"
    gone = f"math.max(0.0, {beat} - 1.1)"  # a second in its place, then it goes
    held("missing_frame", sheet, [
        bone("strip", [card(sheet, side[0], (-11, 2, 0)), card(sheet, side[1], (11, 2, 0))]), bone("lost", [card(sheet, lost, (0, 2, 0.4))], "strip", pivot=[0, 2, 0]),
    ], {
        "strip": {"rotation": [0, f"math.sin({LIFE} * 40.0) * 18.0", 0]},
        "lost": {"position": [0, f"0.0 - {gone} * {gone} * 13.0", f"{gone} * 3.0"], "rotation": [f"{gone} * -40.0", 0, f"{gone} * 34.0"], "scale": f"{beat} > 2.2 ? 0.0 : 1.0"},
    })


def held_top_speed():
    """Somebody in full stride, and the walls of sound that open around them one after another."""
    sheet = Sheet()
    runner = drawn(pencil.stride, 0, 22, NOW)
    cloud = paint(24, 24, lambda x, y: bands(math.hypot(x, y) + 0.7 * math.sin(7 * math.atan2(y, x)), [(8.2, None), (9.2, "d"), (10.2, "l"), (11.4, "w")]), PALE)
    line = paint(8, 1, lambda x, y: "l", PENCIL)
    bones, idle = [bone("way", rotation=[8, 38, 0]), bone("runner", [card(sheet, runner)], "way")], {}
    for i in range(2):
        beat = f"math.mod({LIFE} * 1.1 + {i / 2}, 1.0)"
        bones.append(bone(f"cloud{i}", [card(sheet, cloud, turn=(0, 90, 0))], "way"))
        idle[f"cloud{i}"] = {"position": [f"11.0 - {beat} * 24.0", 0, 0], "scale": f"math.min(1.0, 0.25 + {beat} * 1.3) * ({beat} > 0.92 ? 0.0 : 1.0)"}
    for i, (y, z) in enumerate(((7, 2), (0, -3), (-8, 1))):
        beat = f"math.mod({LIFE} * 2.6 + {round(i * 0.37, 2)}, 1.0)"
        bones.append(bone(f"line{i}", [card(sheet, line, (0, y, z))], "way"))
        idle[f"line{i}"] = {"position": [f"6.0 - {beat} * 24.0", 0, 0], "scale": f"math.sin({beat} * 180.0)"}
    idle["runner"] = {"position": [f"math.sin({LIFE} * 900.0) * 0.25", f"math.cos({LIFE} * 1130.0) * 0.25", 0]}
    held("top_speed", sheet, bones, idle)


BOOK = {"k": rgba("#1E1712"), "d": rgba("#33261B"), "m": rgba("#4A3826"), "l": rgba("#6B5236"), "g": rgba("#F2C14E"), "h": rgba("#B9862F"),
        "p": rgba("#E9DDBF"), "q": rgba("#C4B48F"), "b": BLUE["m"], "w": BLUE["w"]}
COVER = ("kkkkkkkkkkkk", "kmmmmmmmmmmk", "kmghhhhhhgmk", "kmhddddddhmk", "kmhdddgddhmk", "kmhddghgdhmk", "kmhdghbhghmk", "kmhdghbhghmk",
         "kmhddghgdhmk", "kmhdddgddhmk", "kmhddddddhmk", "kmghhhhhhgmk", "kmmmmmmmmmmk", "kddddddddddk", "kddddddddddk", "kkkkkkkkkkkk")


def held_handbook():
    """A little leather book with a gold frame and a gem that glows."""
    sheet = Sheet()
    cover, spine = stamp(COVER, BOOK), stamp(("kdk", "kmk", "ghg", "kmk", "kmk", "kmk", "ghg", "kmk", "kmk", "ghg", "kmk", "kmk", "kmk", "ghg", "kdk", "kkk"), BOOK)
    edge, pages = stamp(["k"] * 16, BOOK), stamp(["pqpq"] * 14, BOOK)
    flat, gem = stamp(["pppppppppppp", "qqqqqqqqqqqq", "pppppppppppp", "qqqqqqqqqqqq"], BOOK), stamp(["wb", "bb"], BOOK)
    lid = stamp(["k" * 12], BOOK)
    ribbon = stamp(["gg", "gh", "gg", "hg", "g."], BOOK)
    held("handbook", sheet, [bone("book", [
        block(sheet, (12, 16, 1), cover, (0, 0, -2.5), side=edge, top=lid), block(sheet, (12, 16, 1), cover, (0, 0, 2.5), side=edge, top=lid),
        block(sheet, (1, 16, 4), edge, (-5.5, 0, 0), side=spine, top=lid),
        block(sheet, (10, 14, 4), flat.crop((0, 0, 10, 4)).resize((10, 14)), (0, 0, 0), side=pages, top=flat),
        block(sheet, (2, 2, 1), gem, (0.5, 1, -3.4)), card(sheet, ribbon, (3, -9.5, 0)),
    ])], {"book": {"rotation": [f"math.sin({LIFE} * 37.0) * 3.0", f"math.sin({LIFE} * 24.0) * 12.0", 4], "position": [0, f"math.sin({LIFE} * 60.0) * 0.5", 0]}})


def held_shadows():
    """Ten Shadows: the pictures of the moves over a pool of shadow, a wheel that turns, and one card for all talismans."""
    import make_ui_art as art
    trim = lambda im: im.crop(im.getbbox())
    ink = {"k": rgba("#070B18"), "d": rgba("#141B36"), "m": rgba("#27335E"), "l": rgba("#93A8E6")}
    flat = paint(22, 22, lambda x, y: bands(math.hypot(x, y) + 1.1 * math.sin(5 * math.atan2(y, x)), [(3, "m"), (3.8, "l"), (8.4, "k"), (9.4, "l")]), ink)
    dog = art.outline(art.dog_head(art.canvas()), art.SHADE[4])
    for name, figure, idle in (
        ("shadow_call", dog, {"figure": {"position": [0, f"math.sin({LIFE} * 80.0) * 0.8", 0], "rotation": [0, f"math.sin({LIFE} * 50.0) * 16.0", f"math.max(0.0, math.sin({LIFE} * 160.0) - 0.8) * -30.0"]}}),
        ("shadow_hunt", art.icon_shadow_hunt(), {"figure": {"rotation": [0, f"math.sin({LIFE} * 60.0) * 24.0", f"math.sin({LIFE} * 130.0) * 5.0"], "scale": f"0.95 + math.sin({LIFE} * 260.0) * 0.05"}}),
        ("shadow_merge", art.icon_shadow_merge(), {"figure": {"position": [0, f"math.sin({LIFE} * 70.0) * 0.7", 0], "rotation": [0, f"{LIFE} * 40.0", 0]}}),
    ):
        sheet = Sheet()
        bones = [bone("figure", [card(sheet, trim(figure), (0, 1, 0))]), bone("pool", [card(sheet, flat, (0, -13, 0), (90, 0, 0))], pivot=[0, -13, 0])]
        held(name, sheet, bones, {**idle, "pool": {"rotation": [0, f"{LIFE} * -30.0", 0], "scale": f"0.8 + math.sin({LIFE} * 90.0) * 0.06"}})
    sheet = Sheet()
    wheel = trim(art.icon_wheel())
    beat = f"math.floor({LIFE} * 0.8)"
    held("wheel_call", sheet, [bone("wheel", [card(sheet, wheel, (0, 0, 0.5)), card(sheet, wheel, (0, 0, -0.5))]), bone("hub", [block(sheet, (3, 3, 3), paint(3, 3, lambda x, y: "l" if x + y < 0 else "m", GOLD))])],
         {"wheel": {"rotation": [0, 0, f"({beat} + math.min(1.0, ({LIFE} * 0.8 - {beat}) * 5.0)) * 45.0"]}, "hub": {"rotation": [0, f"{LIFE} * 40.0", 0]}})
    # the talismans: one card, and on it the picture of each
    keys = list(art.FACES)
    face = {"north": {"uv": [0, 0], "uv_size": [32, 32]}, "south": {"uv": [32, 0], "uv_size": [-32, 32]}}
    grip = bone("held", binding="query.item_slot_to_bone_name(context.item_slot)")
    blank = Sheet(32, 32)
    geometry("held_seal", [grip, bone("paper", [cube((24, 24, 0), (0, 0, 0), face)], "held")], blank, (4, 4, 1), lift=HAND)
    (RP / "textures/entity/held_seal.png").unlink()  # each wears its own picture
    animation("held_seal", {"idle": {"paper": {"position": [0, f"math.sin({LIFE} * 70.0) * 0.5", 0], "rotation": [f"math.sin({LIFE} * 90.0) * 5.0", f"math.sin({LIFE} * 45.0) * 14.0", 0]}}})
    model = json.loads((RP / "attachables/shadow_call.entity.json").read_text().replace("held_shadow_call", "held_seal"))
    for key in keys:
        about = model["minecraft:attachable"]["description"]
        about["identifier"] = f"jjk:seal_{key}"
        about["textures"]["default"] = f"textures/items/jjk_seal_{key}"
        write(RP / f"attachables/seal_{key}.entity.json", model)


if __name__ == "__main__":
    behaviours()
    fuga_arrow()
    pebble()
    hold_clips()
    for model in (held_blue, held_red, held_infinity, held_hollow_purple, held_dismantle, held_cleave, held_spiderweb, held_fuga,
                  held_clap, held_fake_clap, held_partner_swap, held_pebble, held_frame_run, held_freeze_frame, held_missing_frame, held_top_speed, held_shadows, held_maximum, held_handbook):
        model()

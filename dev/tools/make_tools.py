#!/usr/bin/env python3
"""Draws the three cursed tools: icons, held models, textures, how they sit in the hand, and how they move.

Same rules as make_models.py: a model is built around the hand, in pixels, with y along the tool. Nothing is random, a second run changes nothing.
A use starts the item's cooldown, and the model plays its motion over the first moments of it: `variable.used` = seconds since the use. Where the
game does not tell the cooldown (in other people's hands) the value is the whole cooldown, and the tool simply rests.
Run:  python3 dev/tools/make_tools.py
"""
import math
import os
import re

from PIL import Image

from make_models import BP, FIRST_PERSON_ARM, HAND, LIFE, RP, Sheet, animation, bone, card, cube, geometry, in_arm, matmul, rgba, stamp, turned, write
from make_ui_art import ITEMS, canvas, hard, outline, polygon, rgb, stack

CONFIG = (BP / "scripts" / "config.js").read_text()

# ================================================================ colours. The curses' own: rust and mauve, bone, brass without colour, one touch of green

TONES = {}
for letters, colours in (
    ("abcdef", "#241b1c #3a2c2b #55403d #715750 #8c7065 #aa9082"),  # rust
    ("hijklm", "#2e2a22 #544d3e #776f57 #a39a78 #c4bb95 #dcd4b0"),  # bone
    ("012345", "#1e161d #2b2029 #43323f #5a4456 #6f5566 #84677a"),  # mauve
    ("ABCDEF", "#26231a #423c27 #635a37 #857a4a #a5985f #c0b47c"),  # the brass of the key
    ("PQRSTU", "#23211a #3a372a #57523f #7b7459 #a0987a #cbc3a2"),  # the brass on the tusk
    ("tuvwxy", "#5a564f #89847a #b0aa9d #ccc7b9 #e0dccf #f1eee4"),  # old cloth
):
    TONES.update(zip(letters, map(rgba, colours.split())))
TONES.update(M=rgba("#f3ecd0", 120), g=rgba("#c8f04a", 20), G=rgba("#86a636", 60))  # the edge catches light of its own; the green glows


def speck(x, y, seed):
    """0 to 1, always the same for the same place."""
    n = (x * 73856093 ^ y * 19349663 ^ seed * 83492791) & 0x7FFFFFFF
    n = (n ^ n >> 13) * 1274126177 & 0x7FFFFFFF
    return (n ^ n >> 16) % 1000 / 1000


def worn(w, h, letters, light=lambda x, y: 0.5, seed=0, rough=1.3, marks=()):
    """Old stuff. `light(x, y)`, both 0 to 1 from the upper left, says how light a place is; no two spots are quite the same. marks = (x, y, letter)."""
    out = Image.new("RGBA", (w, h))
    for y in range(h):
        for x in range(w):
            k = light((x + 0.5) / w, (y + 0.5) / h) * (len(letters) - 1) + (speck(x, y, seed) - 0.5) * rough
            out.putpixel((x, y), TONES[letters[max(0, min(len(letters) - 1, round(k)))]])
    for x, y, letter in marks:
        out.putpixel((x, y), TONES[letter])
    return out


def art(text):
    return stamp(text.split(), TONES)


def box(sheet, size, at, front, side=None, top=None, turn=None, flip=False, low=None, high=None):
    """A box. The drawing of its front reads the same from behind; `flip` mirrors it. low / high: its sides towards smaller and larger x."""
    uv = {}

    def lay(face, img, w, h, mirrored=False):
        u, v = sheet.add(img)
        w, h = min(img.width, max(1, round(w))), min(img.height, max(1, round(h)))
        uv[face] = {"uv": [u + w, v], "uv_size": [-w, h]} if mirrored else {"uv": [u, v], "uv_size": [w, h]}

    w, h, d = size
    side = side or front
    lay("north", front, w, h, flip)
    lay("south", front, w, h, not flip)
    lay("east", low or side, d, h)
    lay("west", high or side, d, h)
    lay("up", top or side, w, d)
    lay("down", top or side, w, d)
    return cube(size, at, uv, turn)


# ================================================================ motion

USED = "variable.used"


def track(*keys):
    """Runs smoothly through (seconds after the use, value) and rests at the last value."""
    out = f"{float(keys[0][1])}"
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if a != b:
            out += f" {'+' if b > a else '-'} {round(abs(b - a), 3)} * math.hermite_blend(math.clamp(({USED} - {t0}) / {round(t1 - t0, 3)}, 0.0, 1.0))"
    return out


def combined(turns):
    """One matrix out of several turns; the first one is done first."""
    m = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    for t in turns:
        m = matmul(turned(t), m)
    return m


def angles(m):
    return [round(math.degrees(a), 2) for a in (math.atan2(-m[2][1], m[2][2]), math.asin(max(-1, min(1, -m[2][0]))), math.atan2(-m[1][0], m[0][0]))]


HOLDING = (-18, 0, 0)  # an arm that carries something is raised this far


def tool(key, sheet, bones, idle, use, first, third, hanging=(), aim=None):
    """One tool: model, motion and attachable. first / third = (place, turns, scale): place = right, up, ahead of the hand as the player sees it in first
    person; in third person x points to the left, z backwards. `hanging` bones point straight down however the tool is held. aim = what the bone
    `aim` does during a use, in first and in third person."""
    name = f"tool_{key}"
    seconds = int(re.search(rf'"jjk:{name}".*?cooldown: (\d+)', CONFIG, re.S).group(1)) / 20
    grip = bone("held", binding="query.item_slot_to_bone_name(context.item_slot)")
    geometry(name, [grip, bone("aim", parent="held"), *(b if "parent" in b else {**b, "parent": "aim"} for b in bones)], sheet, (4, 4, 1), lift=HAND)

    clips = {"idle": idle, "use": use}
    (right, up, ahead), turns, size = first
    seen = combined(turns)
    down = {b: {"rotation": angles([list(r) for r in zip(*seen)])} for b in hanging}
    place, turn = in_arm((right, up, ahead), angles(seen), FIRST_PERSON_ARM)
    x, y, z = angles(seen)
    swing_first, swing_third = ({"aim": a} if a else {} for a in (aim or (None, None)))
    clips["first_person"] = {"held": {"position": place, "rotation": turn, "scale": size}, **swing_first, **down}
    # as in make_models.py: these three numbers bring the grip of the other arm to the mirrored place
    clips["first_person_off_hand"] = {"held": {"position": [round(-17.4 - right, 3), round(1.9 + up, 3), round(16.2 + ahead, 3)], "rotation": [x, -y, -z], "scale": size}, **down}
    move, turns, size = third
    down = {b: {"rotation": angles([list(r) for r in zip(*combined([*turns, HOLDING]))])} for b in hanging}
    clips["third_person"] = {"held": {"position": list(move), "rotation": angles(combined(turns)), "scale": size}, **swing_third, **down}
    animation(name, clips)

    near = "context.is_first_person == 1.0"
    write(RP / "attachables" / f"{name}.entity.json", {
        "format_version": "1.10.0",
        "minecraft:attachable": {"description": {
            "identifier": f"jjk:{name}",
            "materials": {"default": "entity_emissive_alpha", "enchanted": "entity_alphatest_glint"},
            "textures": {"default": f"textures/entity/{name}", "enchanted": "textures/misc/enchanted_item_glint"},
            "geometry": {"default": f"geometry.jjk.{name}"},
            "animations": {clip: f"animation.jjk.{name}.{clip}" for clip in clips},
            "scripts": {
                "pre_animation": [f"variable.used = {seconds} - query.cooldown_time_remaining('jjk:{name}');"],
                "animate": [
                    {"first_person": f"{near} && context.item_slot == 'main_hand'"},
                    {"first_person_off_hand": f"{near} && context.item_slot != 'main_hand'"},
                    {"third_person": "context.is_first_person == 0.0"},
                    "idle", "use",
                ],
            },
            "render_controllers": ["controller.render.item_default"],
        }},
    })


# ================================================================ the Rusted Shears

def shears():
    """Two halves that cross at the bolt. The hand has the left handle; the right half opens and shuts. A strip of her mask is tied to the other handle."""
    sheet = Sheet(32, 64)
    bolt = (2.6, 10, 0)
    wood = worn(3, 10, "bcd", lambda x, y: 0.75 - 0.6 * x, 3, marks=[(0, 2, "4"), (1, 2, "3"), (2, 2, "2"), (0, 6, "5"), (1, 6, "3"), (2, 6, "2")])
    cap, ferrule = art("cddc bccb"), art("deed")
    tang = worn(2, 7, "bcde", lambda x, y: 0.7 - 0.4 * x, 5)
    # upper end first: light eats along the edge, rust comes in from the back
    long = art("Mlec Mmdc Mldb Mlec Mmdc Mkdb Mldc Mmec Mldb")
    mid, tip, point = art("Mld Mmc Mlc Mld Mkc Mld Mmc Mlc"), art("Ml Mm Md Ml Mk"), art("M m")
    back, edge = worn(1, 9, "abc", seed=7), art("m l m m l m l m m")

    def half(s):
        """s = 1 is the half in the hand, -1 its mirror image on the other side of the bolt."""
        at = lambda off, y, z=0.0: (bolt[0] + s * off, y, z)
        layer, sides = -0.6 * s, {("low" if s == 1 else "high"): edge, ("high" if s == 1 else "low"): back}
        return [
            box(sheet, (3, 10, 3), at(-2.6, -1), wood, flip=s < 0), box(sheet, (4, 2, 4), at(-2.6, -7), cap, top=wood), box(sheet, (4, 1, 4), at(-2.6, 4.5), ferrule, top=cap),
            box(sheet, (2, 7, 2), at(-1.3, 7.4), tang, turn=(0, 0, 25 * s), flip=s < 0),
            box(sheet, (4, 9, 1), at(0.5, 14.5, layer), long, flip=s < 0, top=back, **sides), box(sheet, (3, 8, 1), at(0, 23, layer), mid, flip=s < 0, top=back, **sides),
            box(sheet, (2, 5, 1), at(-0.5, 29.5, layer), tip, flip=s < 0, top=back, **sides), box(sheet, (1, 2, 1), at(-1, 33, layer), point, top=point, **sides),
        ]

    strip, end = art("xw yw xv xw yv"), art("xw wv xw w. v.")
    sheet_light = art("g g")
    run = f"math.min(1.0, math.mod({LIFE}, 5.0) / 1.1)"  # every five seconds a drop of light runs along the edge
    tool("shears", sheet, [
        bone("shears", half(1)),
        bone("half", half(-1), "shears", pivot=list(bolt)),
        bone("bolt", [box(sheet, (3, 3, 4), bolt, art("dfd fmf dfc"), side=art("cdec dfed cddc"), turn=(0, 0, 45))], "shears"),
        bone("light", [box(sheet, (1, 2, 1.5), (1.4, 10.5, -0.7), sheet_light)], "shears", pivot=[1.4, 10.5, -0.7]),
        bone("strip", [card(sheet, strip, (5.2, -10, 0))], "half", pivot=[5.2, -7.5, 0]),
        bone("strip2", [card(sheet, end, (5.2, -15, 0))], "strip", pivot=[5.2, -12.5, 0]),
    ], {
        "shears": {"rotation": [0, 0, f"7.0 + math.sin({LIFE} * 52.0) * 0.9"]},
        "half": {"rotation": [0, 0, f"-14.0 - math.sin({LIFE} * 52.0) * 1.8"]},
        "light": {"position": [0, f"21.0 * math.hermite_blend({run})", 0], "scale": f"math.sin({run} * 180.0) * 1.1"},
        "strip2": {"rotation": [f"math.sin({LIFE} * 95.0 - 60.0) * 14.0", 0, f"math.sin({LIFE} * 71.0 - 60.0) * 16.0"]},
    }, {
        "shears": {"rotation": [0, 0, track((0, 0), (0.07, 11), (0.15, -6.5), (0.36, -6.5), (0.62, 0))], "position": [0, track((0, 0), (0.07, -2), (0.15, 6), (0.32, 5), (0.7, 0)), 0]},
        "half": {"rotation": [0, 0, track((0, 0), (0.07, -22), (0.15, 13), (0.36, 13), (0.62, 0))]},
        "strip": {"rotation": [track((0, 0), (0.12, 40), (0.35, -25), (0.8, 0)), 0, 0]},
    }, first=((1.2, -1.2, 1.5), [(0, 28, 0), (0, 0, -15), (-30, 0, 0)], 0.42), third=((0, -2, -1), [(0, 52, 0), (72, 0, 0)], 0.5),
        hanging=["strip"], aim=({"rotation": [track((0, 0), (0.07, 5), (0.15, -20), (0.34, -16), (0.7, 0)), 0, track((0, 0), (0.15, -13), (0.34, -11), (0.7, 0))]},
                                {"rotation": [track((0, 0), (0.07, -10), (0.15, 14), (0.34, 12), (0.7, 0)), 0, 0]}))


# ================================================================ the Spare Key

def spare_key():
    """As long as a forearm. The teeth of the key are teeth, and now and then they chatter. It rocks as if it still hung on its string."""
    sheet = Sheet(32, 64)
    stem = worn(2, 22, "CDEF", lambda x, y: 0.85 - 0.6 * x, 11, rough=1.2, marks=[(0, 3, "C"), (1, 3, "B"), (0, 15, "C"), (1, 15, "B")])
    ring, knob = art("EFED DEDC"), art("FE ED")
    bar, post, corner = worn(6, 2, "CDEF", lambda x, y: 0.9 - 0.5 * y - 0.2 * x, 13), worn(2, 5, "BCDEF", lambda x, y: 0.75 - 0.4 * x, 17), art("ED DC")
    plate = art("EFFFED FEAAED EAggAD EAggAD EDggDC DDggDC DCAACB")
    thin, gum = worn(1, 7, "BCD", seed=19), art("45 34 45 35 44 34 23")
    molar, incisor, canine, root = art("ml mk lk"), art("Mml mlk"), art("Mmlk"), art("lk kj")
    cord, knot = worn(1, 6, "uvw", seed=23, rough=2), art("wv vu")
    teeth = [box(sheet, (2, 2, 2), (-9.2, 15.2, 0), molar, side=root), box(sheet, (3, 1.6, 1.4), (-9.6, 13.1, 0), incisor, side=root, turn=(0, 0, 4)),
             box(sheet, (4, 1.3, 1.3), (-10.1, 11.2, 0), canine, side=root, turn=(0, 0, -5)), box(sheet, (2, 2, 1.8), (-9.1, 9.3, 0), molar, side=root, turn=(0, 0, 3))]
    beat = f"math.mod({LIFE}, 6.0)"
    tool("spare_key", sheet, [
        bone("key", [
            box(sheet, (2, 22, 2), (0, 5, 0), stem), box(sheet, (3, 3, 3), (0, 17.3, 0), knob, turn=(0, 0, 45)),
            box(sheet, (4, 1, 4), (0, -5, 0), ring, top=ring), box(sheet, (4, 1, 4), (0, 7.4, 0), ring, top=ring), box(sheet, (3, 1, 3), (0, 5.6, 0), ring, top=ring),
            box(sheet, (6, 2, 2), (0, -7, 0), bar), box(sheet, (6, 2, 2), (0, -14.6, 0), bar), box(sheet, (2, 5, 2), (-4.4, -10.8, 0), post), box(sheet, (2, 5, 2), (4.4, -10.8, 0), post, flip=True),
            *(box(sheet, (2.4, 2.4, 1.8), (x * 3.5, -10.8 + y * 3.1, 0), corner, turn=(0, 0, 45)) for x in (-1, 1) for y in (-1, 1)),
            box(sheet, (6, 7, 1), (-4, 12.3, 0), plate, side=thin, top=bar), box(sheet, (2, 7, 2), (-7.6, 12.3, 0), gum),
        ]),
        bone("teeth", teeth, "key"),
        bone("cord", [box(sheet, (0.8, 6, 0.8), (-0.9, -16.6, 0), cord), box(sheet, (0.8, 6, 0.8), (0.9, -16.6, 0), cord), box(sheet, (2.2, 1.8, 1.8), (0, -20, 0), knot)], "key", pivot=[0, -14, 0]),
        bone("cord2", [box(sheet, (0.8, 6, 0.8), (-0.7, -23.6, 0), cord, turn=(0, 0, -5)), box(sheet, (0.8, 5, 0.8), (0.8, -23, 0), cord, turn=(0, 0, 8))], "cord", pivot=[0, -20, 0]),
    ], {
        "key": {"rotation": [f"math.sin({LIFE} * 47.0) * 2.0", f"math.sin({LIFE} * 39.0) * 12.0", f"math.sin({LIFE} * 74.0) * 3.6"]},
        "teeth": {"position": [f"{beat} < 0.36 ? math.abs(math.sin({beat} * 1500.0)) * -0.7 : 0.0", 0, 0]},
        "cord2": {"rotation": [f"math.sin({LIFE} * 47.0 - 70.0) * 9.0", 0, f"math.sin({LIFE} * 74.0 - 70.0) * 15.0"]},
    }, {
        "key": {"rotation": [0, track((0, 0), (0.08, -25), (0.24, 190), (0.32, 180), (0.55, 180), (1.0, 360)), 0], "position": [0, track((0, 0), (0.08, -2), (0.16, 6), (0.55, 5), (1.0, 0)), 0]},
        "cord": {"rotation": [track((0, 0), (0.2, 35), (0.5, -20), (1.0, 0)), 0, 0]},
    }, first=((1.4, 0.4, 1), [(0, 18, 0), (0, 0, -12), (-24, 0, 0)], 0.52), third=((0, -2, -1), [(0, 60, 0), (66, 0, 0)], 0.52),
        hanging=["cord"], aim=({"rotation": [track((0, 0), (0.16, -26), (0.55, -24), (1.0, 0)), 0, track((0, 0), (0.16, -10), (0.55, -9), (1.0, 0))]},
                               {"rotation": [track((0, 0), (0.16, 22), (0.55, 20), (1.0, 0)), 0, 0]}))


# ================================================================ the Broken Tusk

def tusk():
    """Heavy: ivory gone grey, a wrapped grip between two bands of brass, the break downwards. Dust still falls out of the cracks."""
    sheet = Sheet(64, 64)

    def ivory(w, h, lightest, seed, marks=()):
        return worn(w, h, "ijklm", lambda x, y: lightest - 0.22 * x - 0.2 * y, seed, rough=1.1, marks=marks)

    stump = ivory(7, 6, 0.75, 31, [(1, 5, "h"), (2, 4, "h"), (2, 3, "i"), (3, 5, "i"), (5, 5, "h"), (5, 4, "i"), (6, 2, "i")])
    one = ivory(6, 7, 0.85, 37, [(3, 6, "h"), (3, 5, "h"), (2, 4, "h"), (2, 3, "h"), (3, 2, "g"), (3, 1, "G"), (4, 5, "i")])
    two, three, four, tip = ivory(5, 7, 0.95, 41, [(1, 6, "i"), (1, 5, "h"), (2, 4, "i")]), ivory(4, 6, 1.05, 43, [(2, 5, "j")]), ivory(3, 5, 1.12, 47), art("Mm Mm ml")
    wrap = Image.new("RGBA", (5, 7))
    for y in range(7):
        for x in range(5):
            wrap.putpixel((x, y), TONES["45u32"[(x + y * 2) % 5] if (x + y * 2) % 5 != 2 or speck(x, y, 53) > 0.4 else "3"])
    band, collar, dark = art("STUUTSRR TUUTSSRQ RSSRRQQP"), art("STUTSRRQ RSTSRQQP"), worn(7, 7, "012", seed=59)
    jag = ivory(2, 4, 0.7, 61)
    chain, parent, y = [], "tusk", 13.0
    for name, size, lean, face in (("two", (5, 7, 5), -12, two), ("three", (4, 6, 4), -13, three), ("four", (3, 5, 3), -13, four), ("tip", (2, 3, 2), -9, tip)):
        chain.append(bone(name, [box(sheet, size, (0, y + size[1] / 2 - 0.4, 0), face)], parent, pivot=[0, y, 0], rotation=[lean, 0, 0]))
        parent, y = name, y + size[1] - 0.8
    crumbs, fall = [], {}
    for i, (x, high, z) in enumerate(((3.2, 9.5, -2), (-2, -9.5, 1.5), (-2.8, 13, -1))):
        crumbs += [bone(f"fall{i}", (), "tusk", pivot=[x, high, z]), bone(f"dust{i}", [box(sheet, (1, 1, 1), (x, high, z), art("l"))], f"fall{i}", pivot=[x, high, z])]
        part = f"math.mod({LIFE} * {(0.37, 0.45, 0.31)[i]} + {round(i * 0.37, 2)}, 1.0)"
        fall[f"dust{i}"] = {"position": [0, f"-19.0 * {part} * {part}", 0], "rotation": [f"{part} * 300.0", 0, f"{part} * 200.0"], "scale": f"math.min(1.0, {part} * 9.0) * (1.0 - {part}) * 1.2"}
    tool("tusk", sheet, [
        bone("tusk", [
            box(sheet, (7, 6, 7), (0, -6, 0), stump, top=dark), box(sheet, (5, 1, 5), (0, -9.2, 0), dark),
            *(box(sheet, (2, h, 2), (x, -9 - h / 2, z), jag) for x, z, h in ((-2.4, -2.4, 3), (2.3, -2, 2), (1.6, 2.4, 4), (-2.4, 2.2, 1.6), (0, -2.5, 1.4))),
            box(sheet, (5, 7, 5), (0, 0.5, 0), wrap), box(sheet, (8, 1.6, 8), (0, -3.4, 0), collar, top=dark), box(sheet, (8, 2.6, 8), (0, 5, 0), band, top=dark), box(sheet, (6, 7, 6), (0, 9.6, 0), one),
        ]),
        *chain, *crumbs,
    ], {
        "tusk": {"position": [0, f"math.sin({LIFE} * 44.0) * 0.45", 0], "rotation": [f"math.sin({LIFE} * 44.0) * 1.3", f"math.sin({LIFE} * 27.0) * 3.0", 0]}, **fall,
    }, {
        "tusk": {"rotation": [0, 0, f"math.sin({USED} * 2400.0) * 1.0 * math.clamp((0.5 - {USED}) * 4.0, 0.0, 1.0)"], "position": [0, track((0, 0), (0.06, -3), (0.16, 7), (0.45, 6), (0.95, 0)), 0]},
    }, first=((2.2, -1.6, 2.5), [(0, 118, 0), (0, 0, -14), (-26, 0, 0)], 0.44), third=((0, -2, -1), [(0, 0, 0), (74, 0, 0)], 0.5),
        hanging=[f"fall{i}" for i in range(3)], aim=({"rotation": [track((0, 0), (0.06, 6), (0.18, -38), (0.45, -36), (0.95, 0)), 0, track((0, 0), (0.18, -20), (0.45, -19), (0.95, 0))]},
                                                     {"rotation": [track((0, 0), (0.06, -8), (0.18, 27), (0.45, 25), (0.95, 0)), 0, 0]}))


# ================================================================ icons, 32 x 32, pointing to the upper right like the game's own tools

INK = {k: v[:3] + (255,) for k, v in TONES.items()}
GREEN, EDGE = rgb("C8F04A"), rgb("FFFBE4")


def leaning(origin, degrees):
    """Points measured along a line that rises to the right, and across it towards the lower right."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return lambda a, b: (origin[0] + a * c + b * s, origin[1] - a * s + b * c)


def icon_shears():
    """Open, about to shut: the two bright edges face each other."""
    bolt, layers = (13.2, 18.8), []
    for lean, inner in ((32, -1), (58, 1)):
        im, p = canvas(), leaning(bolt, lean)
        polygon(im, [p(-1, -1.6 * inner), p(9, -2.7 * inner), p(17, -1.6 * inner), p(20, 0.8 * inner), p(20, 1.4 * inner), p(-1, 1.4 * inner)], INK["d"])
        polygon(im, [p(-1, -1.6 * inner), p(9, -2.7 * inner), p(17, -1.6 * inner), p(9, -1.5 * inner)], INK["c"])
        polygon(im, [p(2, 0.2 * inner), p(20, 0.4 * inner), p(20.4, 1.6 * inner), p(2, 1.5 * inner)], INK["m"])
        polygon(im, [p(9, 0.8 * inner), p(20.4, 0.7 * inner), p(20.4, 1.6 * inner), p(9, 1.6 * inner)], EDGE)
        polygon(im, [p(-5, -1), p(0, -1), p(0, 1), p(-5, 1)], INK["c"])
        polygon(im, [p(-13.4, -1.9), p(-4, -1.9), p(-4, 1.9), p(-13.4, 1.9)], INK["3"])
        polygon(im, [p(-13.4, -1.9), p(-4, -1.9), p(-4, -0.6), p(-13.4, -0.6)], INK["5"])
        polygon(im, [p(-7.4, -1.9), p(-6.2, -1.9), p(-6.2, 1.9), p(-7.4, 1.9)], INK["l"])
        layers.append(outline(im, INK["a"]))
    im = stack(*layers)
    px = im.load()
    for x, y, c in ((12, 18, INK["m"]), (13, 18, EDGE), (12, 19, INK["k"]), (13, 19, INK["m"]), (22, 6, GREEN), (22, 5, rgb("ECFFB4")), (21, 8, GREEN)):
        px[x, y] = c
    return im


def icon_spare_key():
    """Bow, stem, and a bit with gums."""
    im, centre = canvas(), (8.2, 23.8)
    p = leaning(centre, 45)
    hard(im, INK["v"], lambda d, k: d.line([(x * k, y * k) for x, y in ((9, 25), (12, 28.5), (15, 30), (18, 29.2), (18.6, 26.6), (16.4, 25.2))], fill=255, width=round(1.3 * k), joint="curve"))
    polygon(im, [p(4, -1.6), p(24, -1.6), p(24, 1.6), p(4, 1.6)], INK["D"])
    polygon(im, [p(4, -1.6), p(24, -1.6), p(24, -0.3), p(4, -0.3)], INK["F"])
    for a in (8, 12.2):
        polygon(im, [p(a, -2.6), p(a + 1.5, -2.6), p(a + 1.5, 2.6), p(a, 2.6)], INK["E"])
    px = im.load()
    for y in range(32):
        for x in range(32):
            r, light = math.hypot(x + 0.5 - centre[0], y + 0.5 - centre[1]), (x - centre[0]) + (y - centre[1])
            if 3.1 < r < 6.3:
                px[x, y] = INK["F" if light < -3.5 else "E" if light < 1.5 else "D" if light < 5 else "C"]
    polygon(im, [p(14.6, 1.4), p(21.6, 1.4), p(21.6, 5.4), p(14.6, 5.4)], INK["D"])
    polygon(im, [p(20.4, 1.4), p(21.6, 1.4), p(21.6, 5.4), p(20.4, 5.4)], INK["F"])
    polygon(im, [p(14.6, 5.2), p(21.6, 5.2), p(21.6, 6.8), p(14.6, 6.8)], INK["5"])
    for a, b, far in ((14.6, 16.4, 9.2), (17.1, 19.1, 10.4), (19.8, 21.6, 9.2)):
        polygon(im, [p(a, 6.6), p(b, 6.6), p(b, far - 0.6), p(a, far)], INK["m"])
        polygon(im, [p(a, 6.6), p(a + 0.8, 6.6), p(a + 0.8, far - 0.8), p(a, far)], INK["k"])
    im = outline(im, INK["A"])
    px = im.load()
    x, y = (int(v) for v in p(18, 3.4))
    for dx, dy, c in ((0, 0, GREEN), (-1, 0, GREEN), (0, 1, GREEN), (-1, -1, INK["A"]), (1, 0, INK["B"]), (0, -1, INK["A"])):
        px[x + dx, y + dy] = c
    return im


def icon_tusk():
    """Thick and bent, with a clean point and an ugly break."""
    a, b, c = (6.6, 25.2), (20.5, 25.6), (28.6, 2.6)
    line = [tuple((1 - t) ** 2 * a[i] + 2 * t * (1 - t) * b[i] + t * t * c[i] for i in (0, 1)) for t in (k / 240 for k in range(241))]
    im = canvas()
    px = im.load()
    for y in range(32):
        for x in range(32):
            k = min(range(241), key=lambda i: (line[i][0] - x - 0.5) ** 2 + (line[i][1] - y - 0.5) ** 2)
            t, (u, v) = k / 240, line[k]
            n = line[min(240, k + 1)], line[max(0, k - 1)]
            wx, wy = n[0][0] - n[1][0], n[0][1] - n[1][1]
            size = math.hypot(wx, wy)
            off = ((x + 0.5 - u) * wy - (y + 0.5 - v) * wx) / size  # above the line: positive
            back = ((x + 0.5 - u) * wx + (y + 0.5 - v) * wy) / size  # only at the ends: beyond them
            wide = 0.5 + 4.9 * (1 - t) ** 0.8
            if abs(off) > wide or back > 1.5 or (k == 0 and back < -1.6 - 1.7 * (round(off * 0.6) % 2)):
                continue
            q = off / wide
            if t < 0.02:
                tone = "i" if back < -0.6 else "j"
            elif 0.11 < t < 0.27:
                tone = "53"[(x + y) // 2 % 2] if q > -0.3 else "2"
            elif 0.27 <= t < 0.36 or 0.06 < t <= 0.11:
                tone = "U" if q > 0.4 else "T" if q > -0.2 else "R"
            else:
                tone = "m" if q > 0.25 else "l" if q > -0.35 else "k" if q > -0.75 else "j"
            px[x, y] = INK[tone]
    for x, y, c in ((18, 22, "h"), (19, 21, "h"), (19, 20, "h"), (20, 19, "h"), (24, 13, "j"), (24, 14, "i"), (25, 12, "j")):
        px[x, y] = INK[c]
    for x, y in ((21, 18), (21, 17)):
        px[x, y] = GREEN
    return outline(im, INK["h"])


if __name__ == "__main__":
    for key, draw in (("shears", icon_shears), ("spare_key", icon_spare_key), ("tusk", icon_tusk)):
        draw().save(os.path.join(ITEMS, f"jjk_tool_{key}.png"), optimize=True)
    shears()
    spare_key()
    tusk()

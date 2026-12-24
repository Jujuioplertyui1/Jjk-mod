#!/usr/bin/env python3
"""Draws the particle sheets and writes every JJK_RP/particles/*.json.

Deterministic: same script, same bytes. Run: python3 dev/tools/make_particles.py
The animated sheets come from flipbooks.py; this file adds the small tintable stencils and says how each effect
moves. Colours follow the colour script in dev/CONTRACT.md. Counts scale by variable.amt (set per player in fx.js).
Billboard `size` is a half extent: 0.5 draws one block wide.
"""
import json
import math
import re

from PIL import Image

import flipbooks
from flipbooks import BOOKS, RP, TEX, WIDTH

OUT = RP / "particles"

# ---------------------------------------------------------------- stencils
def masks():
    """White 16 px shapes for motes and streaks, tinted in JSON."""
    im = Image.new("RGBA", (64, 128), (255, 255, 255, 0))
    px = im.load()

    def cell(x0, y0, fn):
        for y in range(16):
            for x in range(16):
                a = fn((x + .5) / 8 - 1, (y + .5) / 8 - 1, x, y)
                px[x0 + x, y0 + y] = (255, 255, 255, int(round(max(0, min(1, a)) * 5) / 5 * 255))

    cell(0, 0, lambda u, v, x, y: 1 if math.hypot(u, v) < .55 else .4 if math.hypot(u, v) < .85 else 0)
    cell(16, 0, lambda u, v, x, y: max(0, 1.1 - 9 * abs(u * v) - math.hypot(u, v) * .9))
    cell(32, 0, lambda u, v, x, y: max(0, 1 - math.hypot(u, v)) ** 1.3)
    # ash: a torn, angular scrap, darker along one edge
    scrap = [(3, 6), (6, 3), (9, 4), (12, 3), (13, 7), (11, 9), (12, 12), (8, 11), (6, 13), (4, 10)]

    def inside(x, y):
        hit = False
        for (x0, y0), (x1, y1) in zip(scrap, scrap[1:] + scrap[:1]):
            if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0: hit = not hit
        return hit

    cell(48, 0, lambda u, v, x, y: (1 if y < 9 else .8) if inside(x + .5, y + .5) else 0)
    # streak: head at +x, tail fades to -x
    cell(0, 16, lambda u, v, x, y: ((u + 1) / 2) ** 1.4 * (1 if abs(v) < .26 else .45 if abs(v) < .55 * (u + 1) / 2 else 0))
    cell(16, 16, lambda u, v, x, y: (1 if abs(v) > .1 else .6) if abs(v) < .42 * (1 - u * u) and abs(u) < .8 else 0)
    cell(32, 16, lambda u, v, x, y: 1 if abs(u) < .63 and abs(v) < .63 else 0)
    # the glow is drawn large: a soft edge blown up from 16 pixels shows its steps
    for y in range(64):
        for x in range(64):
            fall = max(0, 1 - math.hypot(x - 31.5, y - 31.5) / 31.5)
            px[x, 32 + y] = (255, 255, 255, int(255 * (fall * fall * (3 - 2 * fall)) ** 1.15))
    im.save(TEX / "jjk_masks.png", optimize=True)


# ---------------------------------------------------------------- JSON helpers
AGE, LIFE, T = "variable.particle_age", "variable.particle_lifetime", "(variable.particle_age / variable.particle_lifetime)"
R1, R2, R3, R4 = (f"variable.particle_random_{i}" for i in range(1, 5))
S = "(variable.s ?? 1)"
MASK = dict(dot=(0, 0), star=(16, 0), soft=(32, 0), flake=(48, 0), streak=(0, 16), leaf=(16, 16), square=(32, 16), glow=(0, 32))
written = []


def plain(v):
    """Molang needs a digit before the point: '.5' is not a number to every parser."""
    if isinstance(v, str): return re.sub(r"(?<![\w.])\.(\d)", r"0.\1", v)
    if isinstance(v, (list, tuple)): return [plain(x) for x in v]
    if isinstance(v, dict): return {k: plain(x) for k, x in v.items()}
    return v


def n(count, secondary=False):
    """Emitter count. Secondary layers may reach zero on Low; main ones never drop under one."""
    if count == 1 and not secondary: return 1
    e = f"math.round({count} * (variable.amt ?? 1))"
    return e if secondary else f"math.max(1, {e})"


def curve(nodes):
    return {"type": "linear", "input": AGE, "horizontal_range": LIFE, "nodes": nodes}


def grad(*stops):
    """(time, '#RRGGBB', alpha) -> colour and alpha over life."""
    return {"interpolant": T, "gradient": {f"{t:.2f}": "#%02X%s" % (round(a * 255), c.lstrip("#")) for t, c, a in stops}}


def alpha(*nodes):
    """Leaves the sheet's own colours alone and only fades it."""
    return {"interpolant": T, "gradient": {f"{i / (len(nodes) - 1):.2f}": "#%02XFFFFFF" % round(a * 255) for i, a in enumerate(nodes)}}


def sphere(r, way, surface=True, offset=(0, 0, 0)):
    return {"emitter_shape_sphere": {"radius": r, "surface_only": surface, "direction": way, "offset": offset}}


def disc(r, normal="y", way="outwards", surface=False, offset=(0, 0, 0)):
    return {"emitter_shape_disc": {"radius": r, "plane_normal": normal, "direction": way, "surface_only": surface, "offset": offset}}


def point(direction=(0, 1, 0), offset=(0, 0, 0)):
    return {"emitter_shape_point": {"direction": direction, "offset": offset}}


def box(half, direction=(0, 1, 0), offset=(0, 0, 0)):
    return {"emitter_shape_box": {"half_dimensions": half, "direction": direction, "offset": offset}}


def picture(look, fps, loop, pick, frame, start):
    """Texture name and UV block. "sheet/book" is an animation, from frame `start` on; a bare word is a stencil."""
    if "/" not in look:
        return "masks", dict(texture_width=64, texture_height=128, uv=list(MASK[look]), uv_size=[64, 64] if look == "glow" else [16, 16])
    sheet, book = look.split("/")
    at = BOOKS[sheet, book]
    # pick: one of several books that lie under each other, chosen per particle
    y = at["y"] if pick == 1 else f"{at['y']} + math.floor({R3} * {pick - .01}) * {at['h']}"
    uv = dict(texture_width=WIDTH, texture_height=at["height"])
    if frame is not None:  # one still from the animation, chosen by the script
        uv.update(uv=[f"({frame}) * {at['w']}", y], uv_size=[at["w"], at["h"]])
        return f"fx_{sheet}", uv
    flip = dict(base_UV=[start * at["w"], y], size_UV=[at["w"], at["h"]], step_UV=[at["w"], 0], max_frame=at["frames"] - start)
    if fps: flip.update(frames_per_second=fps, loop=loop)
    else: flip.update(frames_per_second=8, stretch_to_lifetime=True)
    uv.update(uv=[0, 0], uv_size=[at["w"], at["h"]], flipbook=flip)
    return f"fx_{sheet}", uv


def p(name, count, life, size, look, color=None, shape=None, speed=0, mat="blend", face="lookat_xyz", along=None, motion=None,
      path=None, spin=None, curves=None, secondary=False, fps=None, loop=False, pick=1, frame=None, start=0, lit=False, trail=None):
    """trail=(per second, most alive) makes a looping emitter that an entity carries along."""
    c = {}
    if trail:
        c["emitter_rate_steady"] = {"spawn_rate": trail[0], "max_particles": trail[1]}
        c["emitter_lifetime_looping"] = {"active_time": 1}
    else:
        c["emitter_rate_instant"] = {"num_particles": n(count, secondary)}
        c["emitter_lifetime_once"] = {"active_time": .05}
    c.update(shape or point())
    c["particle_lifetime_expression"] = {"max_lifetime": life}
    c["particle_initial_speed"] = speed
    if spin: c["particle_initial_spin"] = {"rotation": spin[0], "rotation_rate": spin[1]}
    if path: c["particle_motion_parametric"] = {"relative_position": path}
    else: c["particle_motion_dynamic"] = motion or {}
    texture, uv = picture(look, fps, loop, pick, frame, start)
    bill = {"size": size if isinstance(size, list) else [size, size], "facing_camera_mode": face, "uv": uv}
    if along == "velocity": bill["direction"] = {"mode": "derive_from_velocity", "min_speed_threshold": .01}
    elif along: bill["direction"] = {"mode": "custom", "custom_direction": along}
    c["particle_appearance_billboard"] = bill
    if color: c["particle_appearance_tinting"] = {"color": color}
    if lit: c["particle_appearance_lighting"] = {}
    eff = {"description": {"identifier": f"jjk:{name}", "basic_render_parameters": {
        "material": f"particles_{mat}", "texture": f"textures/particle/jjk_{texture}"}}}
    if curves: eff["curves"] = {f"variable.{k}": v for k, v in curves.items()}
    eff["components"] = {f"minecraft:{k}": v for k, v in c.items()}
    assert name not in written, name
    (OUT / f"{name}.json").write_text(json.dumps({"format_version": "1.10.0", "particle_effect": plain(eff)}, indent=2) + "\n")
    written.append(name)


V = ("variable.dx ?? 0", "variable.dy ?? 1", "variable.dz ?? 0")          # direction sent by fx.js
BACK = tuple(f"-({v})" for v in V)
TINT = [f"variable.{k} ?? 0.5" for k in ("r", "g", "b")]                   # block colour sent by fx.js
DUST = [f"0.24 + 0.76 * (variable.{k} ?? 0.5)" for k in ("r", "g", "b")]   # the same ground in the air catches more light
POP = {"k": curve([0, 1, .82, .4, 0])}
GROW = {"k": curve([0, .62, .84, .95, 1])}
FADE = {"k": curve([1, 1, .7, .3, 0])}
STREAM = dict(face="lookat_direction", along="velocity")                   # stretched along its own flight
ALONG = dict(face="lookat_direction", along=V)                             # stretched along the direction sent
FACING = dict(face="direction_z", along=V)                                 # a flat ring across the direction
FLAT = dict(face="emitter_transform_xz")                                   # lying on the ground
ANY = ("math.random(0, 360)", 0)                                           # no two look the same way up


def scatter(spread, lift=0.0, base=V):
    """Mostly along `base`, thrown around it."""
    return (f"{base[0]} + ({R1} - 0.5) * {spread}", f"{base[1]} + ({R2} - 0.5) * {spread} + {lift}", f"{base[2]} + ({R4} - 0.5) * {spread}")


# ---------------------------------------------------------------- Limitless
def blue():
    ink = grad((0, "#12305E", 0), (.3, "#2A78C8", .75), (.75, "#3FB8FF", 1), (1, "#E8FAFF", 1))
    p("blue_gather", 12, f"0.3 + {R1} * 0.15", ["0.4 * variable.k", "0.07"], "streak", ink, sphere(2.3, "inwards"), 5, "add", curves={"k": curve([.4, 1, 1, .5])}, **STREAM)
    # two discs for the whole pull: one faces you, one lies flat, so the hole has depth from every side
    breath = {"k": curve([0, .7, 1, 1.04, 1, .96, .9, .3])}
    whole = "variable.life ?? 1.2"
    p("blue_swirl", 1, whole, f"1.35 * {S} * variable.k", "blue/swirl", alpha(.4, 1, 1, 1, .8), fps=22, loop=True, curves=breath)
    p("blue_disc", 1, whole, f"2.7 * {S} * variable.k", "blue/swirl", alpha(.2, .75, .8, .8, .4), mat="add", fps=16, loop=True, curves=breath, **FLAT)
    p("blue_glow", 1, whole, f"2.1 * variable.k * (1 + 0.06 * math.sin({AGE} * 1400))", "glow", ["0.25", "0.65", "1", "0.5 * variable.k"], mat="add", curves=breath)
    # each mote falls faster the closer it gets, until the core swallows it
    r = f"({S} * (2.9 + {R3} * 0.6) * math.pow(1 - {T}, 1.25) + 0.05)"
    a = f"((variable.a ?? 0) + math.floor({R1} * 2) * 180 + ({R3} - 0.5) * 34 + 330 * {T} * {T} + 150 * {T})"
    p("blue_spiral", 4, f"0.55 + {R2} * 0.15", "0.05 + 0.08 * variable.k", "dot", grad((0, "#1D4F8F", 0), (.15, "#2A78C8", .85), (.7, "#3FB8FF", 1), (1, "#E8FAFF", 1)), mat="add",
      path=[f"{r} * math.cos({a})", f"{r} * ((math.sin({a}) * 0.4) + ({R4} - 0.5) * 0.25)", f"{r} * math.sin({a})"], curves={"k": curve([.4, 1, 1, .3])})
    p("blue_wisp", 1, "0.42", [0.75, 0.3], "blue/wisp", None, sphere(2.4, "inwards"), 4.6, secondary=True, **STREAM)
    p("blue_implode", 1, "0.36", 2.3, "blue/implode", None, spin=ANY)
    p("blue_burst", 1, "0.4", f"2.2 * {S}", "blue/shards", None, spin=ANY)
    p("blue_ring", 1, "0.34", f"{S} * (0.3 + 2.4 * variable.k)", "blue/ring", None, curves=GROW)
    p("blue_glint", 6, f"0.35 + {R1} * 0.5", f"0.14 + {R2} * 0.12", "blue/glint", None, sphere(.9, "outwards", False), f"0.5 + {R2}",
      motion={"linear_acceleration": [0, .4, 0], "linear_drag_coefficient": 1.6}, secondary=True)
    p("blue_column", 1, "0.36", [0.75, 1.35], "blue/column", None, face="lookat_y")
    p("blue_step", 1, "0.4", "0.2 + 1.1 * variable.k", "blue/ring", None, curves=GROW, **FLAT)


def red():
    p("red_gather", 8, "0.22", ["0.2 * variable.k", "0.045"], "streak", grad((0, "#5E1712", .2), (.6, "#FF5A36", 1), (1, "#FFF0E0", 1)),
      sphere(.85, "inwards"), 3.4, "add", curves={"k": curve([.5, 1, .6])}, **STREAM)
    # compresses instead of growing: the held breath before the blast
    p("red_point", 1, "0.34", "0.3 * variable.k", "red/orb", None, fps=26, loop=True, curves={"k": curve([.3, 1.3, 1, .7, .5])})
    p("red_muzzle", 1, "0.26", "0.15 + 0.95 * variable.k", "red/ring", None, curves=GROW, **FACING)
    p("red_flash", 1, "0.18", f"0.8 * {S}", "red/flare", None)
    # one stretch of the flight; fx.js sends the next one from where this ends
    p("red_comet", 1, "variable.life ?? 0.12", [1.0, 0.42], "red/comet", None, point(V), "variable.speed ?? 40", fps=30, loop=True, **STREAM)
    p("red_wake", 3, f"0.22 + {R1} * 0.16", ["0.5 * variable.k", "0.05"], "streak", grad((0, "#FFB07A", .9), (.4, "#FF5A36", .8), (1, "#5E1712", 0)),
      box((.2, .2, .2), scatter(.5, base=BACK)), f"3 + {R2} * 3", "add", curves=FADE, secondary=True, **STREAM)
    p("red_burst", 1, "0.5", 2.5, "red/blast", None, spin=ANY)
    p("red_star", 1, "0.34", 3.2, "red/shards", None, spin=ANY)
    p("red_ring", 1, "0.36", "0.4 + 3.6 * variable.k", "red/ring", None, curves=GROW)
    p("red_ground", 1, "0.95", 2.6, "red/crack", alpha(1, 1, .9, .6, 0), fps=22, spin=ANY, **FLAT)
    p("red_spark", 10, f"0.28 + {R1} * 0.3", ["0.36 * variable.k", "0.06"], "streak", grad((0, "#FFF0E0", 1), (.3, "#FF5A36", 1), (1, "#5E1712", 0)),
      sphere(.3, "outwards"), f"9 + {R2} * 7", "add", motion={"linear_acceleration": [0, -5, 0], "linear_drag_coefficient": 4}, curves=FADE, **STREAM)
    p("red_smoke", 4, f"0.7 + {R1} * 0.5", f"0.55 + {R2} * 0.45", "soft/smoke", grad((0, "#C8553F", .9), (.25, "#7A2E24", .8), (.7, "#3A1C1A", .55), (1, "#2A1210", 0)),
      sphere(1.0, "outwards"), 2.4, motion={"linear_acceleration": [0, .9, 0], "linear_drag_coefficient": 2.2}, spin=(f"{R3} * 360", f"40 * ({R4} - 0.5)"), secondary=True)


def purple():
    still = dict(frame="variable.f ?? 0")
    for c in ("blue", "red"):
        p(f"purple_{c}", 1, "0.14", f"0.2 + 0.16 * {S}", f"{c}/orb", None, **still)
        p(f"purple_{c}_trail", 1, "0.34", [0.34, 0.14], f"{c}/wisp", None, sphere(.1, "outwards"), .8, secondary=True, **STREAM)
    p("purple_arc", 1, "0.14", [f"0.5 * {S}", "0.12"], "purple/bolt_a", None, pick=2, **ALONG)
    p("purple_dim", 1, "0.45", "1.9 * variable.k", "glow", grad((0, "#0E0618", 0), (.35, "#0E0618", .65), (.7, "#1A0A30", .6), (1, "#2C1152", 0)), curves={"k": curve([.7, 1, .8, .45])})
    p("purple_merge", 1, "0.4", 1.15, "purple/implode", None, spin=ANY)
    # the sphere itself: one particle that flies the whole way
    fly = ("variable.life ?? 0.4", "variable.speed ?? 60")
    p("purple_front", 1, fly[0], f"1.75 + 0.1 * math.sin({AGE} * 3000)", "purple/orb", None, point(V), fly[1], fps=28, loop=True)
    p("purple_halo", 1, fly[0], 2.5, "purple/ring", None, point(V), fly[1], frame="1", secondary=True, **FACING)
    p("purple_glow", 1, fly[0], 3.6, "glow", ["0.55", "0.22", "1", "0.55"], point(V), fly[1], "add")
    p("purple_beam", 1, "0.5", [2.75, 1.45], "purple/beam", None, **ALONG)
    p("purple_bolt", 1, f"0.26 + {R1} * 0.16", [2.4, 0.42], "purple/bolt_a", None, box((.9, .9, .9)), pick=2, **ALONG)
    p("purple_tunnel", 1, "0.42", "1.5 + 1.1 * variable.k", "purple/ring", None, curves=GROW, secondary=True, **FACING)
    p("purple_wisp", 1, f"0.7 + {R1} * 0.5", [0.8, 0.3], "purple/wisp", None, sphere(.9, "outwards"), f"0.6 + {R2} * 1.2",
      motion={"linear_acceleration": [0, .5, 0], "linear_drag_coefficient": 1.6}, secondary=True, **STREAM)
    p("purple_flash", 1, "0.2", f"1.6 * {S}", "purple/flare", None)
    p("purple_burst", 2, f"0.55 + {R1} * 0.12", f"2.5 + {R2} * 1.1", "purple/blast", None, sphere(.7, "outwards"), .5, spin=ANY)
    p("purple_star", 1, "0.4", 4.2, "purple/shards", None, spin=ANY)
    p("purple_end_ring", 1, "0.42", "0.5 + 4.6 * variable.k", "purple/ring", None, curves=GROW)
    p("purple_end", 7, f"0.4 + {R1} * 0.4", ["0.46 * variable.k", "0.07"], "streak", grad((0, "#F6E8FF", 1), (.3, "#A24BFF", 1), (1, "#2C1152", 0)),
      sphere(.4, "outwards"), f"7 + {R2} * 6", "add", motion={"linear_drag_coefficient": 3}, curves=FADE, **STREAM)


def infinity():
    # still water: slow, thin, nearly colourless, lying in the plane that faces the attacker
    p("infinity_ripple", 1, "0.75", f"{S} * 0.85", "soft/ripple", None, **FACING)
    p("infinity_lens", 1, "variable.life ?? 1", f"0.42 * {S} * variable.k", "soft/lens", alpha(0, .9, .9, .7, 0), fps=9, loop=True, curves={"k": curve([.4, 1, 1.05, 1, 1.15])})
    p("infinity_glint", 1, "0.3", f"0.26 * {S}", "soft/glint", None)
    p("infinity_on", 1, "0.95", "0.6 + 1.9 * variable.k", "soft/ripple", None, curves=GROW, **FLAT)
    p("infinity_shell", 1, "0.7", 1.45, "soft/lens", alpha(0, .8, .5, 0), fps=12, loop=True)
    p("infinity_off", 1, "0.5", f"0.2 + 1.6 * math.pow(1 - {T}, 1.5)", "soft/ripple", alpha(0, .8, .6, 0), frame="6", **FLAT)
    p("infinity_mote", 1, "1.6", "0.035 * variable.k", "dot", grad((0, "#BFE6F2", 0), (.4, "#BFE6F2", .4), (1, "#BFE6F2", 0)), disc(1.1, surface=True), 0, "add", secondary=True, curves=POP)
    p("infinity_dust", 5, f"0.4 + {R1} * 0.3", "0.04 * variable.k", "square", grad((0, "#FFFFFF", .9), (1, "#7FB4C8", 0)), sphere(.12, "outwards"), .5, motion={"linear_acceleration": [0, -1.2, 0]}, curves=FADE)


# ---------------------------------------------------------------- Shrine: bone white, a thin edge of wine
def shrine():
    lean = ("variable.tilt ?? 0", 0)
    p("dis_blade", 1, "math.max(0.12, variable.life ?? 0.2)", [1.7, 1.7], "shrine/crescent", None, point(V), "variable.speed ?? 80", spin=lean)
    p("dis_echo", 1, "0.22", f"1.6 * {S}", "shrine/crescent", alpha(.8, .5, 0), frame="6", spin=lean, secondary=True)
    p("dis_wind", 5, f"0.16 + {R1} * 0.12", ["0.7 * variable.k", "0.03"], "streak", grad((0, "#FFFFFF", .8), (.5, "#D9B9A8", .5), (1, "#7A1F2B", 0)),
      box((.5, .4, .5), V), f"16 + {R2} * 12", curves=FADE, secondary=True, **STREAM)
    p("cut_mark", 1, "0.36", [f"1.45 * {S}", f"0.32 * {S}"], "shrine/cut", None, spin=lean)
    p("cut_glint", 1, "0.24", f"0.42 * {S}", "shrine/glint", None)
    p("cut_shard", 6, f"0.24 + {R1} * 0.26", ["0.2 * variable.k", "0.045"], "streak", grad((0, "#FFFFFF", 1), (.35, "#D9B9A8", 1), (.7, "#7A1F2B", .9), (1, "#3A0E17", 0)),
      sphere(.2, scatter(1.6)), f"5 + {R2} * 5", motion={"linear_acceleration": [0, -9, 0], "linear_drag_coefficient": 2}, curves=FADE, **STREAM)
    p("cut_wall", 1, "1.1", [f"1.1 * {S}", "0.12"], "shrine/cut", grad((0, "#FFFFFF", 1), (.2, "#7A1F2B", .9), (1, "#1A0A0E", 0)), frame="3", spin=lean, **FACING)
    p("cut_floor", 1, "1.1", [f"1.1 * {S}", "0.12"], "shrine/cut", grad((0, "#FFFFFF", 1), (.2, "#7A1F2B", .9), (1, "#1A0A0E", 0)), frame="3", spin=ANY, **FLAT)
    p("bar_cut", 5, f"0.22 + {R1} * 0.16", [f"0.8 + {R2} * 0.9", f"0.18 + {R2} * 0.2"], "shrine/cut", None, sphere(1.5, "outwards", False), 0, spin=(f"{R3} * 360", 0))
    p("cleave_cut", 2, "0.3", [f"{S} * (1.15 + {R1} * 0.6)", f"{S} * (0.24 + {R1} * 0.12)"], "shrine/cut", None, sphere(f"{S} * 0.25", "outwards", False), 0, spin=(f"(variable.a ?? 0) + {R2} * 40", 0))
    p("web_ground", 1, "1.5", "variable.s ?? 6", "shrine/web", alpha(1, 1, 1, .8, .45, 0), fps=12, **FLAT)
    p("web_cut", 4, f"0.3 + {R1} * 0.14", [f"0.6 + {R2} * 0.7", f"0.13 + {R2} * 0.15"], "shrine/cut", None, disc(S, surface=True, offset=(0, .6, 0)), 0, spin=(f"90 + ({R3} - 0.5) * 50", 0))


def fuga():
    p("fuga_gather", 5, f"0.24 + {R1} * 0.1", ["0.2 * variable.k", "0.035"], "streak", grad((0, "#4A1405", 0), (.5, "#FF7A1E", 1), (1, "#FFF0B8", 1)), sphere(1.0, "inwards"), 3.4, "add",
      curves={"k": curve([.4, 1, .6])}, **STREAM)
    # drawn out from the hand: first a coal, at the end an arrow
    p("fuga_core", 1, "0.14", f"0.15 - 0.06 * {S}", "fire/orb", None, frame="variable.f ?? 0")
    p("fuga_line", 1, "0.14", [f"0.2 + 0.72 * {S}", f"0.1 + 0.14 * {S}"], "fire/arrow", None, frame="variable.f ?? 0", **ALONG)
    p("fuga_flame", 1, f"0.26 + {R1} * 0.14", f"(0.09 + {R2} * 0.07) * {S}", "fire/flame", alpha(1, 1, .8, 0), disc(.13, way=(0, 1, 0)), .5, motion={"linear_acceleration": [0, 2, 0]}, fps=22, loop=True, face="lookat_y", secondary=True)
    p("fuga_flash", 1, "0.22", f"1.1 * {S}", "fire/flare", None)
    p("fuga_muzzle", 1, "0.3", "0.2 + 1.3 * variable.k", "fire/ring", None, curves=GROW, **FACING)
    p("fuga_trail", 1, f"0.36 + {R1} * 0.2", f"0.3 + {R2} * 0.26", "fire/blast", None, sphere(.12, "outwards"), .6, spin=ANY, start=3, trail=(20, 10))
    p("fuga_trail_smoke", 1, f"0.7 + {R1} * 0.4", f"0.3 + {R2} * 0.24", "soft/smoke", grad((0, "#5A3A2A", 0), (.2, "#4A3228", .6), (1, "#241814", 0)), sphere(.15, "outwards"), .5,
      motion={"linear_acceleration": [0, .8, 0]}, spin=ANY, trail=(6, 5))
    p("fuga_burst", 3, f"0.62 + {R1} * 0.2", f"2.8 + {R2} * 1.5", "fire/blast", None, sphere(1.5, "outwards", False), 1.4, spin=ANY)
    p("fuga_ring", 1, "0.5", "0.5 + 6.2 * variable.k", "fire/ring", None, curves=GROW)
    p("fuga_wave", 1, "0.55", "0.5 + 6.4 * variable.k", "fire/ring", alpha(1, .9, .6, 0), curves=GROW, **FLAT)
    p("fuga_crack", 1, "2.2", 3.6, "fire/crack", grad((0, "#FFFFFF", 1), (.3, "#FFFFFF", 1), (.6, "#C86A3A", .8), (1, "#3A1A10", 0)), fps=18, spin=ANY, **FLAT)
    p("fuga_pillar", 5, f"0.55 + {R1} * 0.5", [f"(0.5 + {R2} * 0.5) * variable.k", f"(0.8 + {R2} * 0.9) * variable.k"], "fire/flame", alpha(1, 1, .9, 0), disc(4.2, offset=(0, .5, 0)), .4,
      motion={"linear_acceleration": [0, 3, 0]}, fps=20, loop=True, face="lookat_y", curves={"k": curve([.2, 1.1, 1, .8, .5])})
    p("fuga_spark", 7, f"0.5 + {R1} * 0.6", ["0.42 * variable.k", "0.065"], "streak", grad((0, "#FFF0B8", 1), (.35, "#FFB23E", 1), (.7, "#FF7A1E", .9), (1, "#4A1405", 0)),
      sphere(.5, "outwards"), f"9 + {R2} * 9", "add", motion={"linear_acceleration": [0, -12, 0], "linear_drag_coefficient": 1.4}, curves=FADE, **STREAM)
    p("fuga_smoke", 3, f"1.1 + {R1} * 0.8", f"1.0 + {R2} * 0.8", "soft/smoke", grad((0, "#FFB23E", .8), (.12, "#7A3A1A", .85), (.5, "#3A2A24", .7), (1, "#1E1614", 0)),
      sphere(2.2, "outwards"), 2.2, motion={"linear_acceleration": [0, 1.6, 0], "linear_drag_coefficient": 1.6}, spin=(f"{R3} * 360", f"30 * ({R4} - 0.5)"), secondary=True)
    p("fuga_ember", 5, f"1.2 + {R1} * 1.2", "0.06 * variable.k", "square", grad((0, "#FFF0B8", 1), (.3, "#FFB23E", 1), (.7, "#B23A0C", .9), (1, "#2A0E05", 0)), disc(3.6), f"0.5 + {R2}", "add",
      motion={"linear_acceleration": [f"0.8 * math.sin({AGE} * 220 + {R1} * 360)", "0.9", f"0.8 * math.cos({AGE} * 190 + {R2} * 360)"], "linear_drag_coefficient": .6}, curves=FADE, secondary=True)


# ---------------------------------------------------------------- Boogie Woogie: teal and white
def boogie():
    p("clap_burst", 1, "0.34", 1.05, "teal/clap", None, spin=ANY)
    p("clap_ring", 1, "0.32", "0.2 + 1.5 * variable.k", "teal/ring", None, curves=GROW, **FACING)
    p("swap_column", 1, "0.42", [0.85, 1.4], "teal/column", None, face="lookat_y")
    p("swap_ring", 1, "0.42", "0.2 + 1.4 * variable.k", "teal/ring", None, curves=GROW, **FLAT)
    p("swap_glint", 5, f"0.35 + {R1} * 0.4", f"0.14 + {R2} * 0.12", "teal/glint", None, box((.5, .9, .5)), .5, motion={"linear_acceleration": [0, .6, 0]}, secondary=True)
    p("swap_streak", 4, "variable.life ?? 0.16", ["1.1 * variable.k", "0.05"], "streak", grad((0, "#FFFFFF", 0), (.3, "#A9FBEA", 1), (1, "#35E0C2", .2)),
      box((.35, .8, .35), V), "variable.speed ?? 40", "add", curves={"k": curve([.4, 1, .8])}, **STREAM)
    p("fooled", 3, f"0.5 + {R1} * 0.2", 0.16, "teal/glint", None, disc(.45, surface=True), .7, motion={"linear_acceleration": [0, 1, 0]})
    p("pebble_trail", 1, f"0.3 + {R1} * 0.2", "0.05 * variable.k", "dot", grad((0, "#FFFFFF", .9), (.4, "#35E0C2", .8), (1, "#0A3B3A", 0)), sphere(.05, "outwards"), .2, "add", curves=FADE, trail=(26, 16))
    p("pebble_pop", 1, "0.26", 0.4, "teal/clap", None, spin=ANY)


# ---------------------------------------------------------------- movement and hits
def motion():
    p("dash_streak", 7, f"0.2 + {R1} * 0.12", ["0.6 * variable.k", "0.035"], "streak", grad((0, "#E8FAFF", .8), (.4, "#8CCBEB", .5), (1, "#12305E", 0)), box((.4, .7, .4), V), 3.5, "add", curves=FADE, **STREAM)
    back = dict(shape=box((.3, .05, .3), (f"{BACK[0]} + ({R1} - 0.5) * 1.1", f"0.35 + {R2} * 0.6", f"{BACK[2]} + ({R4} - 0.5) * 1.1")))
    p("dash_dust", 6, f"0.45 + {R4} * 0.4", f"0.24 + {R2} * 0.16", "soft/puff", DUST + ["variable.a"], speed=f"1.6 + {R1} * 2", lit=True,
      motion={"linear_acceleration": [0, -1.2, 0], "linear_drag_coefficient": 2.4}, spin=(f"{R3} * 360", f"90 * ({R2} - 0.5)"), curves={"a": curve([.95, .9, .75, .45, 0])}, **back)
    p("dash_ring", 1, "0.26", "0.2 + 0.8 * variable.k", "soft/ripple", alpha(1, .8, 0), frame="4", curves=GROW, **FACING)
    grit = dict(motion={"linear_acceleration": [0, -13, 0]}, lit=True, mat="alpha")
    p("dash_grit", 5, f"0.35 + {R4} * 0.25", 0.045, "square", TINT + ["1"], speed=f"2.4 + {R1} * 2", secondary=True, **grit, **back)
    # broken ground: thrown up, falls back
    p("chips", 8, f"0.45 + {R4} * 0.4", f"0.05 + {R3} * 0.05", "square", TINT + ["1"], disc(f"0.5 * {S}", way=(f"({R1} - 0.5) * 1.4", f"1.2 + {R2}", f"({R4} - 0.5) * 1.4")), f"3 + {R1} * 3",
      spin=(f"{R1} * 360", f"600 * ({R2} - 0.5)"), **grit)
    p("ground_dust", 6, f"0.55 + {R4} * 0.5", f"0.34 + {R2} * 0.26", "soft/puff", DUST + ["variable.a"], disc(f"0.7 * {S}", surface=True), f"{S} * (1.6 + {R1} * 1.6)", lit=True,
      motion={"linear_acceleration": [0, .5, 0], "linear_drag_coefficient": 2.6}, spin=(f"{R3} * 360", f"60 * ({R2} - 0.5)"), curves={"a": curve([.9, .85, .7, .4, 0])})
    p("hit_flash", 1, "0.15", 0.55, "soft/flare", None, spin=ANY)
    p("hit_spark", 6, f"0.12 + {R1} * 0.12", ["0.26 * variable.k", "0.045"], "streak", grad((0, "#FFFFFF", 1), (.5, "#A9DCF5", .8), (1, "#12305E", 0)), sphere(.12, "outwards"), f"5 + {R2} * 4", "add", curves=FADE, **STREAM)


# ---------------------------------------------------------------- Black Flash and the zone: the only black and crimson
def black_flash():
    ember = grad((0, "#FF5A74", 1), (.15, "#FF1232", 1), (.5, "#8A0A22", .9), (1, "#050308", 0))
    bolt = "bf/bolt_a"
    p("bf_dark", 1, "0.42", f"{S} * 2.7 * variable.k", "glow", grad((0, "#050308", .96), (.4, "#050308", .85), (1, "#1A0209", 0)), curves={"k": curve([.7, 1, 1, .9])})
    p("bf_flare", 1, "0.2", f"{S} * 2", "bf/flare", None)
    # the picture everything else frames: black lightning standing in the air
    p("bf_storm", 1, "0.36", f"{S} * 2", "bf/storm", None, spin=ANY)
    p("bf_ring", 1, "0.36", f"{S} * (0.4 + 2.6 * variable.k)", "bf/ring", None, curves=GROW, **FACING)
    # arms strike sideways, two lances go through the target: nothing is thrown back into the attacker's eyes
    p("bf_bolt", 5, f"0.2 + {R1} * 0.2", [f"{S} * (0.9 + {R2} * 0.8)", f"{S} * 0.3"], bolt, None, disc(f"{S} * 0.7", V, surface=True), 2.6, pick=4, **STREAM)
    p("bf_lance", 2, "0.32", [f"{S} * 2.2", f"{S} * 0.44"], bolt, None, box((.14, .2, .14), V, [f"({v}) * 2.1" for v in V]), 2, pick=4, **STREAM)
    p("bf_shard", 7, f"0.3 + {R1} * 0.35", [f"(0.14 + {R3} * 0.22) * variable.k", "0.07 * variable.k"], "square", grad((0, "#FF9DAF", 1), (.12, "#FF1232", 1), (.4, "#1A0209", 1), (1, "#050308", 0)),
      sphere(.25, scatter(1.5)), f"7 + {R2} * 9", motion={"linear_acceleration": [0, -6, 0], "linear_drag_coefficient": 3.2}, curves=FADE, **STREAM)
    p("bf_smoke", 3, f"0.6 + {R1} * 0.4", f"{S} * (0.6 + {R2} * 0.5)", "soft/smoke", grad((0, "#5A0618", 0), (.15, "#3A0612", .85), (.5, "#120107", .7), (1, "#050308", 0)),
      sphere(.7, "outwards"), 1.8, motion={"linear_acceleration": [0, .8, 0], "linear_drag_coefficient": 2}, spin=(f"{R3} * 360", f"40 * ({R4} - 0.5)"), secondary=True)
    p("bf_ember", 6, f"0.6 + {R1} * 0.9", "0.055 * variable.k", "square", ember, sphere(.6, "outwards"), f"1.4 + {R2} * 2.4",
      motion={"linear_acceleration": [f"1.4 * math.sin({AGE} * 260 + {R1} * 360)", "1.1", f"1.4 * math.cos({AGE} * 230 + {R2} * 360)"], "linear_drag_coefficient": 2.4}, curves=FADE)
    p("bf_crack", 1, "1.3", f"{S} * 1.8", "bf/crack", alpha(1, 1, .95, .6, 0), fps=24, spin=ANY, **FLAT)
    p("bf_trail", 2, f"0.18 + {R1} * 0.1", [f"0.5 + {R2} * 0.35", "0.15"], bolt, None, sphere(.4, "outwards"), .6, pick=4, **STREAM)
    p("bf_near", 3, f"0.16 + {R1} * 0.1", [f"0.3 + {R2} * 0.26", "0.1"], bolt, alpha(.95, .8, .5), sphere(.24, "outwards"), .8, pick=4, **STREAM)
    # the zone: black fire at the feet, lightning at the fists
    p("zone_flame", 3, f"0.4 + {R1} * 0.2", [f"0.26 + {R2} * 0.12", f"0.46 + {R2} * 0.34"], "bf/flame", alpha(0, 1, .9, 0), disc(.4, way=(0, 1, 0), surface=True, offset=(0, .42, 0)), .6, fps=20, loop=True, face="lookat_y")
    p("zone_arc", 1, f"0.18 + {R1} * 0.1", [f"{S} * (0.4 + {R2} * 0.3)", f"{S} * 0.12"], bolt, None, sphere(f"{S} * 0.12", (f"{R1} - 0.5", f"{R2} - 0.4", f"{R4} - 0.5")), .4, pick=4, **STREAM)
    p("zone_ember", 2, f"0.7 + {R1} * 0.5", "0.045 * variable.k", "square", ember, disc(.5), 0, motion={"linear_acceleration": [0, 1.8, 0]}, curves=FADE, secondary=True)
    p("zone_ring", 1, "0.5", "0.2 + 1.5 * variable.k", "bf/ring", None, curves=GROW, **FLAT)
    p("zone_end", 9, f"0.8 + {R1} * 0.5", "0.045 * variable.k", "square", grad((0, "#FF1232", .9), (.35, "#6E1626", .7), (1, "#2A1218", 0)), box((.4, .7, .4)), 0,
      motion={"linear_acceleration": [0, -1.2, 0], "linear_drag_coefficient": 1}, curves=FADE)


# ---------------------------------------------------------------- curses
def curses():
    a = f"({R1} * 360 + 260 * {T})"
    r = f"(0.95 * (1 - {T}) + 0.1) * {S}"
    p("curse_gather", 9, f"0.55 + {R2} * 0.3", f"(0.22 + 0.2 * variable.k) * {S}", "soft/puff", grad((0, "#5A4456", 0), (.4, "#5A4456", .75), (.8, "#33272F", .8), (1, "#241B22", 0)),
      path=[f"{r} * math.cos({a})", f"({R3} - 0.5) * 0.7 + 0.35 * {T}", f"{r} * math.sin({a})"], curves=POP, spin=(f"{R4} * 360", 0))
    p("curse_wisp", 3, f"0.5 + {R1} * 0.3", [f"0.6 * {S}", f"0.26 * {S}"], "soft/curse_wisp", None, sphere(f"0.9 * {S}", "inwards"), 1.4, secondary=True, **STREAM)
    p("curse_eyes", 1, "0.5", "0.15 * variable.k", "star", grad((0, "#C8F04A", 0), (.5, "#C8F04A", 1), (.7, "#F2FFC4", 1), (1, "#C8F04A", 0)), mat="add", curves={"k": curve([0, .2, 1, .3, 0])})
    p("curse_burst", 1, "0.45", f"1.1 * {S}", "soft/curse", None, spin=ANY)
    # dissolves upward: starts as a body-sized cloud, sways, thins out
    p("exorcise_ash", 15, f"0.8 + {R1} * 0.9", f"0.11 * variable.k * {S}", "flake", grad((0, "#8C7486", 1), (.25, "#6E5A69", 1), (.6, "#4B5240", .75), (1, "#2B2A2C", 0)),
      box([f"0.35 * {S}"] * 3, (f"{R3} - 0.5", "0.7", f"{R4} - 0.5")), f"0.5 + {R2} * 0.6",
      motion={"linear_acceleration": [f"0.9 * math.sin({AGE} * 260 + {R1} * 360)", "0.9", f"0.9 * math.cos({AGE} * 230 + {R2} * 360)"], "linear_drag_coefficient": .7},
      spin=(f"{R2} * 360", f"220 * ({R3} - 0.5)"), curves={"k": curve([1, 1, .85, .6, .15])})
    p("exorcise_wisp", 4, f"0.7 + {R1} * 0.4", [f"0.6 * {S}", f"0.28 * {S}"], "soft/curse_wisp", None, box((.3, .2, .3), (f"({R1} - 0.5) * 0.8", "1", f"({R4} - 0.5) * 0.8")), f"0.9 + {R2}", secondary=True, **STREAM)
    p("exorcise_spark", 1, "0.7", f"0.3 * {S} * variable.k", "star", grad((0, "#F2FFC4", 0), (.15, "#F2FFC4", 1), (.5, "#C8F04A", 1), (1, "#4B5240", 0)), point((0, 1, 0)), .9, "add",
      motion={"linear_drag_coefficient": 1}, curves={"k": curve([0, 1, .55, .8, .2, 0])})


def acid():
    drip = grad((0, "#F6FFD0", 1), (.2, "#C8F04A", 1), (.7, "#6F8F1E", 1), (1, "#2A3410", 0))
    p("acid_bubble", 2, f"0.35 + {R1} * 0.3", f"0.06 + {R2} * 0.07", "acid/bubble", None, disc(f"0.5 * {S}"), .25)
    p("acid_muzzle", 1, "0.26", 0.45, "acid/splash", None, spin=ANY)
    p("acid_spray", 6, f"0.25 + {R1} * 0.2", ["0.2 * variable.k", "0.06 * variable.k"], "streak", drip, sphere(.08, scatter(.9)), f"4 + {R2} * 4", motion={"linear_acceleration": [0, -9, 0]}, curves=FADE, **STREAM)
    p("acid_trail", 1, f"0.3 + {R1} * 0.25", f"(0.045 + {R2} * 0.04) * variable.k", "dot", drip, sphere(.12, "outwards"), .35, motion={"linear_acceleration": [0, -7, 0]}, curves=FADE, trail=(30, 18))
    p("acid_splash", 1, "0.42", 1.0, "acid/splash", None)
    p("acid_ring", 1, "0.34", "0.2 + 1.05 * variable.k", "acid/ring", None, curves=GROW, **FLAT)
    p("acid_drop", 10, f"0.4 + {R1} * 0.3", "0.07 * variable.k", "dot", drip, disc(.2, way=(f"({R1} - 0.5) * 2", f"0.9 + {R2} * 0.8", f"({R4} - 0.5) * 2")), f"2.4 + {R2} * 2.4",
      motion={"linear_acceleration": [0, -13, 0]}, curves=FADE)
    p("acid_steam", 2, f"0.7 + {R1} * 0.5", f"0.2 + {R2} * 0.16", "soft/puff", grad((0, "#C8F04A", 0), (.2, "#B8CC7A", .5), (1, "#7E8A66", 0)), disc(f"0.5 * {S}"), .6, spin=ANY, secondary=True)


# ---------------------------------------------------------------- rewards and air
def reward():
    a = f"({R1} * 360 + 300 * {T})"
    p("grade_fleck", 14, f"0.9 + {R2} * 0.6", f"0.12 + {R4} * 0.1", "soft/gold", None,
      path=[f"(0.8 + 0.3 * {R3}) * math.cos({a})", f"(2.1 + {R4}) * {T}", f"(0.8 + 0.3 * {R3}) * math.sin({a})"])
    p("grade_wisp", 5, f"0.8 + {R1} * 0.4", [0.7, 0.3], "soft/gold_wisp", None, disc(.7, way=(0, 1, 0), surface=True), 1.8, secondary=True, **STREAM)
    p("grade_ring", 1, "0.6", "0.3 + 1.9 * variable.k", "soft/gold_ring", None, curves=GROW, **FLAT)
    p("grade_star", 1, "0.75", 0.85, "soft/gold", None)
    p("denied", 3, "0.32", f"0.1 + {R1} * 0.05", "soft/puff", grad((0, "#9AA6B0", .8), (1, "#4A525C", 0)), sphere(.08, "outwards"), .5, motion={"linear_acceleration": [0, -1.5, 0]}, spin=ANY)


def ambience():
    air = {"k": curve([0, 1, .8, 1, 0]), "a": curve([0, 1, .7, .9, 0])}
    p("amb_mote", 4, f"3.2 + {R1} * 0.7", f"(0.035 + 0.035 * {R2}) * (0.6 + 0.4 * variable.k)", "dot", ["0.50", "0.47", "0.60", "0.42 * variable.a"],
      box((4, 1.6, 4), (f"{R1} - 0.5", f"{R2} - 0.3", f"{R3} - 0.5")), .14,
      motion={"linear_acceleration": [f"0.1 * math.sin({AGE} * 70 + {R1} * 360)", f"0.05 * math.cos({AGE} * 60 + {R2} * 360)", f"0.1 * math.cos({AGE} * 55 + {R3} * 360)"]}, curves=air)
    p("amb_fleck", 3, f"0.7 + {R1} * 0.6", ["0.07 * variable.k", f"0.05 * variable.k * (0.4 + 0.6 * math.abs(math.cos({AGE} * 500 + {R2} * 360)))"], "leaf", TINT + ["0.9 * variable.k"],
      box((.35, .1, .35), (f"({V[0]}) * 0.5 + {R1} - 0.5", f"0.8 + {R2} * 0.6", f"({V[2]}) * 0.5 + {R3} - 0.5")), f"0.9 + {R2} * 0.9", lit=True,
      motion={"linear_acceleration": [f"math.sin({AGE} * 300 + {R1} * 360)", "-2.1", f"math.cos({AGE} * 260 + {R3} * 360)"], "linear_drag_coefficient": 1.3},
      spin=(f"{R3} * 360", f"300 * ({R1} - 0.5)"), curves={"k": curve([1, 1, 1, .8, 0])})
    p("amb_dust", 2, f"0.6 + {R1} * 0.4", f"0.12 + {R2} * 0.08", "soft/puff", DUST + ["0.5 * variable.a"], box((.3, .04, .3), (f"{R1} - 0.5", "0.5", f"{R3} - 0.5")), .5, lit=True,
      motion={"linear_drag_coefficient": 1.5}, spin=(f"{R2} * 360", 20), curves={"a": curve([1, .8, .5, .2, 0])})


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    TEX.mkdir(parents=True, exist_ok=True)
    for old in [*OUT.glob("*.json"), *TEX.glob("jjk_*.png")]: old.unlink()
    flipbooks.draw_all()
    masks()
    for build in (blue, red, purple, infinity, shrine, fuga, boogie, motion, black_flash, curses, acid, reward, ambience): build()
    print(len(written), "particles;", {t.name: t.stat().st_size for t in sorted(TEX.glob("jjk_*.png"))})

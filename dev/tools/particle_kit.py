"""Helpers that turn one line of Python into one particle file. Used by make_particles.py and by particles_<creature>.py.

    p("mimic_splinter", 8, f"0.4 + {R1} * 0.3", "0.06 * variable.k", "square", grad((0, "#C8A46A", 1), (1, "#5A4456", 0)), disc(.2), 3, curves=FADE)

`p(name, count, life, size, look, color, shape, speed, ...)`:
  * look: "sheet/book" = an animated picture from flipbooks.py or from your own sheet; a bare word = a white stencil that you tint
    (dot, star, soft, flake, streak, leaf, square, glow, and splat, which is another one every time).
  * color: None keeps the colours of the picture; grad((time, "#RRGGBB", alpha), ...) tints a stencil over its life; alpha(1, .5, 0) only fades.
  * size is a half extent in blocks (0.5 = one block wide); a pair [w, h] for long shapes. `variable.k` comes from curves=POP/GROW/FADE.
  * shape: point(), sphere(r, way), disc(r), box(half). way = "outwards", "inwards" or a direction. speed in blocks per second.
  * **STREAM = stretched along its flight, **ALONG = along the direction the script sends, **FACING = a ring across that direction, **FLAT = lies on the ground.
  * motion={"linear_acceleration": [0, -9, 0], "linear_drag_coefficient": 2}; path=[x, y, z] places it by formula instead.
  * mirrored="variable.m ?? 0": 1 shows the book right below it on the sheet, which is its mirror image. For figures that run past somebody.
  * secondary=True: the first thing to go on the Low setting. lit=True: takes the light of the place. trail=(per second, most alive): an endless trail
    that only an entity or attachable may carry. start / pick / frame / fps / loop: which part of the animation.
What fx_kit.js sends: variable.amt (amount, always), variable.s (size), dx dy dz (direction), r g b (colour of the ground).
"""
import json
import re

from flipbooks import BOOKS, RP, TEX, WIDTH

OUT = RP / "particles"


AGE, LIFE, T = "variable.particle_age", "variable.particle_lifetime", "(variable.particle_age / variable.particle_lifetime)"
R1, R2, R3, R4 = (f"variable.particle_random_{i}" for i in range(1, 5))
S = "(variable.s ?? 1)"
MASK = dict(splat=(f"math.floor({R2} * 3.99) * 16", f"96 + math.floor({R3} * 1.99) * 16"), dot=(0, 0), star=(16, 0), soft=(32, 0), flake=(48, 0), streak=(0, 16), leaf=(16, 16), square=(32, 16), glow=(0, 32))
written = []


def plain(v):
    """Molang needs a digit before the point: '.5' is not a number to every parser."""
    if isinstance(v, str): return re.sub(r"(?<![\w.])\.(\d)", r"0.\1", v)
    if isinstance(v, (list, tuple)): return [plain(x) for x in v]
    if isinstance(v, dict): return {k: plain(x) for k, x in v.items()}
    return v


def n(count, secondary=False):
    """Emitter count. Secondary layers may reach zero on Low; main ones never drop under one. A string is taken as it is."""
    if isinstance(count, str) or (count == 1 and not secondary): return count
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


def picture(look, fps, loop, pick, frame, start, mirrored=None):
    """Texture name and UV block. "sheet/book" is an animation, from frame `start` on; a bare word is a stencil."""
    if "/" not in look:
        return "masks", dict(texture_width=64, texture_height=128, uv=list(MASK[look]), uv_size=[64, 64] if look == "glow" else [16, 16])
    sheet, book = look.split("/")
    at = BOOKS[sheet, book]
    # pick: one of several books that lie under each other, chosen per particle
    y = at["y"] if pick == 1 else f"{at['y']} + math.floor({R3} * {pick - .01}) * {at['h']}"
    if mirrored: y = f"{at['y']} + ({mirrored}) * {at['h']}"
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
      path=None, spin=None, curves=None, secondary=False, fps=None, loop=False, pick=1, frame=None, start=0, lit=False, trail=None, bound=False, mirrored=None):
    """trail=(per second, most alive[, seconds a loop]) makes a looping emitter that an entity carries along. bound=True: what it has thrown stays with that entity."""
    c = {}
    if bound: c["emitter_local_space"] = {"position": True, "rotation": False}
    if trail:
        c["emitter_rate_steady"] = {"spawn_rate": trail[0], "max_particles": trail[1]}
        c["emitter_lifetime_looping"] = {"active_time": trail[2] if len(trail) > 2 else 1}
    else:
        c["emitter_rate_instant"] = {"num_particles": n(count, secondary)}
        c["emitter_lifetime_once"] = {"active_time": .05}
    c.update(shape or point())
    c["particle_lifetime_expression"] = {"max_lifetime": life}
    c["particle_initial_speed"] = speed
    if spin: c["particle_initial_spin"] = {"rotation": spin[0], "rotation_rate": spin[1]}
    if path: c["particle_motion_parametric"] = {"relative_position": path}
    else: c["particle_motion_dynamic"] = motion or {}
    texture, uv = picture(look, fps, loop, pick, frame, start, mirrored)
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

#!/usr/bin/env python3
"""Draws the particle atlases and writes every JJK_RP/particles/*.json.

Deterministic: same script, same bytes. Run: python3 dev/tools/make_particles.py
Colours follow the colour script in dev/CONTRACT.md. Counts scale by variable.amt (set per
player in fx.js). Billboard `size` is a half extent: 0.5 draws one block wide.
"""
import json, math, random, re, pathlib
from PIL import Image

RP = pathlib.Path(__file__).resolve().parents[2] / "JJK_RP"
TEX, OUT = RP / "textures/particle", RP / "particles"
TEX.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)
rng = random.Random(7)


def hx(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def step(a, n=5):
    return int(round(max(0, min(1, a)) * n) / n * 255)


# ---------------------------------------------------------------- textures
def masks():
    """White stencils, tinted in JSON."""
    im = Image.new("RGBA", (64, 64), (255, 255, 255, 0))
    px = im.load()

    def cell(x0, y0, w, h, fn):
        for y in range(h):
            for x in range(w):
                u, v = (x + .5) / w * 2 - 1, (y + .5) / h * 2 - 1
                px[x0 + x, y0 + y] = (255, 255, 255, step(fn(u, v, x, y)))

    def arc(u, v, x, y):
        r, a = math.hypot(u, v), (math.degrees(math.atan2(v, u)) + 360) % 360
        return max(0, 1 - abs(r - .75) / (.05 + .16 * a / 270)) * (a / 270) if a < 270 else 0

    cell(32, 0, 32, 32, arc)
    cell(0, 32, 16, 16, lambda u, v, x, y: 1 if math.hypot(u, v) < .55 else .4 if math.hypot(u, v) < .85 else 0)
    cell(16, 32, 16, 16, lambda u, v, x, y: max(0, 1.1 - 9 * abs(u * v) - math.hypot(u, v) * .9))
    cell(32, 32, 16, 16, lambda u, v, x, y: max(0, 1 - math.hypot(u, v)) ** 1.3)
    # ash flake: ragged, holed
    flake = {(x, y) for x in range(3, 13) for y in range(3, 13)
             if math.hypot(x - 7.5, y - 7.5) < 3.4 + rng.random() * 2.2 and rng.random() > .13}
    cell(48, 32, 16, 16, lambda u, v, x, y: (1 if (x + y) % 3 else .8) if (x, y) in flake else 0)
    # streak: head at +x, tail fades to -x
    cell(0, 48, 16, 16, lambda u, v, x, y: ((u + 1) / 2) ** 1.4 * (1 if abs(v) < .26 else .45 if abs(v) < .55 * (u + 1) / 2 else 0))
    # smoke puff: three lumps
    def puff(u, v, x, y):
        d = max(1 - math.hypot(u + .22, v - .16) / .62, 1 - math.hypot(u - .3, v - .2) / .5, 1 - math.hypot(u - .02, v + .28) / .56)
        return min(.8, max(0, d) * 1.6)
    cell(16, 48, 16, 16, puff)
    cell(32, 48, 16, 16, lambda u, v, x, y: (1 if abs(v) > .1 else .6) if abs(v) < .42 * (1 - u * u) and abs(u) < .8 else 0)
    cell(48, 48, 16, 16, lambda u, v, x, y: 1 if abs(u) < .63 and abs(v) < .63 else 0)
    im.save(TEX / "jjk_masks.png", optimize=True)


def ring():
    """Its own sheet, so a wide shockwave still has fine pixels. Thin crest, faint wake inside."""
    im = Image.new("RGBA", (64, 64), (255, 255, 255, 0))
    for y in range(64):
        for x in range(64):
            q = math.hypot((x + .5) / 32 - 1, (y + .5) / 32 - 1)
            a = max(0, 1.25 - abs(q - .92) / .05) + (max(0, q - .66) / .26 * .35 if q < .92 else 0)
            im.putpixel((x, y), (255, 255, 255, step(a)))
    im.save(TEX / "jjk_ring.png", optimize=True)


def orbs():
    """Baked-colour cores: near-white heart, saturated ring, dark falloff. Fourth cell: Black Flash star."""
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    px = im.load()
    pal = [("#E8FAFF", "#3FB8FF", "#12305E"), ("#FFF0E0", "#FF5A36", "#5E1712"), ("#F6E8FF", "#A24BFF", "#2C1152")]
    for i, (core, sat, fall) in enumerate(pal):
        ox, oy = i % 2 * 32, i // 2 * 32
        core, sat, fall = hx(core), hx(sat), hx(fall)
        for y in range(32):
            for x in range(32):
                u, v = (x + .5) / 16 - 1, (y + .5) / 16 - 1
                a = math.atan2(v, u)
                r = math.hypot(u, v) * (1 + .05 * math.sin(3 * a + i) + .04 * math.sin(7 * a + 2 * i))
                if r < .27: c, al = core, 1
                elif r < .36: c, al = tuple((p + q) // 2 for p, q in zip(core, sat)), 1
                elif r < .54: c, al = sat, 1
                elif r < .62: c, al = tuple((p + q) // 2 for p, q in zip(sat, fall)), .8
                else: c, al = fall, (1 - r) / .38 * .62
                px[ox + x, oy + y] = c + (step(al, 8) if al > 0 else 0,)
    # jagged star, black body with crimson rim
    pts = []
    for k in range(18):
        a = k / 18 * 2 * math.pi
        pts.append((a, (.95 - .25 * rng.random()) if k % 2 == 0 else .27 + .1 * rng.random()))
    def edge(a):
        a %= 2 * math.pi
        k = int(a / (2 * math.pi) * 18) % 18
        t = a / (2 * math.pi) * 18 - k
        return pts[k][1] * (1 - t) + pts[(k + 1) % 18][1] * t
    inside = {(x, y) for x in range(32) for y in range(32)
              if math.hypot((x + .5) / 16 - 1, (y + .5) / 16 - 1) < edge(math.atan2((y + .5) / 16 - 1, (x + .5) / 16 - 1))}
    paint_flash(px, 32, 32, inside, 32, 32)
    im.save(TEX / "jjk_orbs.png", optimize=True)


def paint_flash(px, ox, oy, inside, w, h):
    n4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
    for (x, y) in inside:
        rim = any((x + dx, y + dy) not in inside for dx, dy in n4)
        px[ox + x, oy + y] = hx("#FF1232") + (255,) if rim else hx("#050308") + (255,)
    for x in range(w):
        for y in range(h):
            if (x, y) not in inside and any((x + dx, y + dy) in inside for dx, dy in n4):
                px[ox + x, oy + y] = hx("#8A0A22") + (140,)


def bolts():
    """Three black-crimson bolts (64x16 rows) and the Hollow Purple beam band (bottom row, tiles along x)."""
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    px = im.load()
    for row in range(3):
        inside, y = set(), 7.5
        nodes = [(0, 8)]
        while nodes[-1][0] < 63:
            nodes.append((min(63, nodes[-1][0] + rng.randint(5, 10)), rng.randint(3, 12)))
        for (x0, y0), (x1, y1) in zip(nodes, nodes[1:]):
            for x in range(x0, x1 + 1):
                t = (x - x0) / max(1, x1 - x0)
                yy = y0 + (y1 - y0) * t
                half = 2.3 * math.sin(math.pi * min(1, (x + 3) / 67)) + .5
                for k in range(16):
                    if abs(k - yy) <= half: inside.add((x, k))
            if x1 < 56 and rng.random() < .55:  # fork
                fy = 1 if y1 > 8 else -1
                for k in range(6):
                    yy = y1 + fy * k * .8
                    for d in (0, 1):
                        if 0 <= yy + d < 16: inside.add((x1 + k, int(yy + d)))
        paint_flash(px, 0, row * 16, inside, 64, 16)
    core, sat, fall = hx("#F6E8FF"), hx("#A24BFF"), hx("#2C1152")
    for x in range(64):
        w = .07 * math.sin(x / 64 * 2 * math.pi * 4) + .04 * math.sin(x / 64 * 2 * math.pi * 8)
        for y in range(16):
            r = abs((y + .5) / 8 - 1) - w
            if r < .22: c, al = core, 1
            elif r < .5: c, al = sat, 1
            elif r < .66: c, al = tuple((p + q) // 2 for p, q in zip(sat, fall)), .8
            else: c, al = fall, (1.05 - r) * 1.5
            px[x, 48 + y] = c + (step(al, 6),)
    im.save(TEX / "jjk_bolts.png", optimize=True)


# ---------------------------------------------------------------- particle JSON
AGE, LIFE, T = "variable.particle_age", "variable.particle_lifetime", "(variable.particle_age / variable.particle_lifetime)"
R1, R2, R3, R4 = (f"variable.particle_random_{i}" for i in range(1, 5))
S = "(variable.s ?? 1)"
MASK = dict(arc=(32, 0, 32), dot=(0, 32, 16), star=(16, 32, 16), soft=(32, 32, 16), flake=(48, 32, 16),
            streak=(0, 48, 16), puff=(16, 48, 16), leaf=(32, 48, 16), square=(48, 48, 16))
ORB = dict(blue=(0, 0, 32), red=(32, 0, 32), purple=(0, 32, 32), flash=(32, 32, 32))
written = []


def plain(v):
    """Molang needs a digit before the point: '.5' is not a number to every parser."""
    if isinstance(v, str): return re.sub(r"(?<![\w.])\.(\d)", r"0.\1", v)
    if isinstance(v, list): return [plain(x) for x in v]
    if isinstance(v, dict): return {k: plain(x) for k, x in v.items()}
    return v


def n(count, secondary=False):
    """Emitter count. Secondary layers may reach zero on Low; main ones never drop under one."""
    e = f"math.round({count} * (variable.amt ?? 1))"
    return e if secondary else f"math.max(1, {e})"


def curve(nodes, kind="linear"):
    return {"type": kind, "input": AGE, "horizontal_range": LIFE, "nodes": nodes}


def grad(*stops):
    """(time, '#RRGGBB', alpha) -> colour and alpha over life."""
    return {"interpolant": T, "gradient": {f"{t:.2f}": "#%02X%s" % (round(a * 255), c.lstrip("#")) for t, c, a in stops}}


def sphere(r, way, surface=True, offset=(0, 0, 0)):
    return {"emitter_shape_sphere": {"radius": r, "surface_only": surface, "direction": way, "offset": list(offset)}}


def disc(r, normal="y", way="outwards", surface=False, offset=(0, 0, 0)):
    return {"emitter_shape_disc": {"radius": r, "plane_normal": normal, "direction": way, "surface_only": surface, "offset": list(offset)}}


def point(direction=(0, 1, 0), offset=(0, 0, 0)):
    return {"emitter_shape_point": {"direction": list(direction), "offset": list(offset)}}


def box(half, direction=(0, 1, 0), offset=(0, 0, 0)):
    return {"emitter_shape_box": {"half_dimensions": list(half), "direction": list(direction), "offset": list(offset)}}


def p(name, count, life, size, uv, color, shape=None, speed=0, tex="masks", mat="add", face="lookat_xyz", along=None,
      motion=None, path=None, spin=None, curves=None, secondary=False, active=.05, collide=None):
    c = {}
    c["emitter_rate_instant"] = {"num_particles": n(count, secondary)}
    c["emitter_lifetime_once"] = {"active_time": active}
    c.update(shape or point())
    c["particle_lifetime_expression"] = {"max_lifetime": life}
    c["particle_initial_speed"] = speed
    if spin: c["particle_initial_spin"] = {"rotation": spin[0], "rotation_rate": spin[1]}
    if path: c["particle_motion_parametric"] = {"relative_position": path}
    else: c["particle_motion_dynamic"] = motion or {}
    if collide: c["particle_motion_collision"] = collide
    if uv == "ring":
        tex, uv = "ring", dict(uv=[0, 0], uv_size=[64, 64])
    if isinstance(uv, str):
        x, y, w = (MASK if tex == "masks" else ORB)[uv]
        uv = dict(uv=[x, y], uv_size=[w, w])
    bill = {"size": size if isinstance(size, list) else [size, size], "facing_camera_mode": face,
            "uv": {"texture_width": 64, "texture_height": 64, **uv}}
    if along == "velocity": bill["direction"] = {"mode": "derive_from_velocity", "min_speed_threshold": .01}
    elif along: bill["direction"] = {"mode": "custom", "custom_direction": list(along)}
    c["particle_appearance_billboard"] = bill
    if color: c["particle_appearance_tinting"] = {"color": color}
    eff = {"description": {"identifier": f"jjk:{name}", "basic_render_parameters": {
        "material": f"particles_{mat}", "texture": f"textures/particle/jjk_{tex}"}}}
    if curves: eff["curves"] = {f"variable.{k}": v for k, v in curves.items()}
    eff["components"] = {f"minecraft:{k}": v for k, v in c.items()}
    (OUT / f"{name}.json").write_text(json.dumps({"format_version": "1.10.0", "particle_effect": plain(eff)}, indent=2) + "\n")
    written.append(name)


V = ("variable.dx ?? 0", "variable.dy ?? 1", "variable.dz ?? 0")          # direction sent by fx.js
BACK = tuple(f"-({v})" for v in V)
TINT = [f"variable.{k} ?? 0.5" for k in ("r", "g", "b")]                   # block colour sent by fx.js
POP = {"k": curve([0, 1, .82, .4, 0])}
GROW = {"k": curve([0, .62, .84, .95, 1])}
SHRINK = {"k": curve([1, .8, .5, .18, 0])}
FADE = {"k": curve([1, 1, .7, .3, 0])}
STREAM = dict(face="lookat_direction", along="velocity")


def blue():
    ink = grad((0, "#12305E", 0), (.3, "#2A78C8", .75), (.75, "#3FB8FF", 1), (1, "#E8FAFF", 1))
    p("blue_gather", 10, f"0.3 + {R1} * 0.15", [".34 * variable.k", ".07"], "streak", ink, sphere(2.1, "inwards"), 4.6, curves={"k": curve([.4, 1, 1, .5])}, **STREAM)
    # the spiral: radius falls with age while the turn speeds up, so each mote is swallowed by the core
    r = f"({S} * (2.5 + {R3} * 0.4) * math.pow(1 - {T}, 1.25) + 0.05)"
    a = f"((variable.a ?? 0) + math.floor({R1} * 2) * 180 + ({R3} - 0.5) * 34 + 330 * {T} * {T} + 150 * {T})"
    p("blue_spiral", 4, f"0.55 + {R2} * 0.15", "0.04 + 0.07 * variable.k", "dot", grad((0, "#1D4F8F", 0), (.15, "#2A78C8", .85), (.7, "#3FB8FF", 1), (1, "#E8FAFF", 1)),
      path=[f"{r} * math.cos({a})", f"{r} * ((math.sin({a}) * 0.4) + ({R4} - 0.5) * 0.25)", f"{r} * math.sin({a})"], curves={"k": curve([.4, 1, 1, .3])})
    p("blue_streak", 1, "0.45", [".42 * variable.k", ".06"], "streak", ink, sphere(2.7, "inwards"), 5.4, curves={"k": curve([.3, .9, 1, .6])}, secondary=True, **STREAM)
    p("blue_core", 1, "0.16", f"{S} * (0.5 + 0.05 * math.sin({AGE} * 2400))", "blue", None, tex="orbs", mat="blend")
    p("blue_ring", 1, "0.5", f"0.3 + 1.5 * math.pow(1 - {T}, 2)", "arc", grad((0, "#12305E", 0), (.5, "#3FB8FF", .55), (1, "#E8FAFF", .9)), spin=("math.random(0, 360)", -540), secondary=True)
    p("blue_collapse", 1, "0.24", "0.95 * variable.k", "blue", None, tex="orbs", mat="blend", curves={"k": curve([.6, 1, .5, .12, 0])})
    p("blue_implode", 1, "0.22", f"0.1 + 2.0 * math.pow(1 - {T}, 1.6)", "ring", grad((0, "#2A78C8", .2), (.6, "#3FB8FF", .8), (1, "#E8FAFF", 1)))
    p("blue_residue", 8, f"0.8 + {R1} * 0.6", ".05 * variable.k", "dot", grad((0, "#E8FAFF", 1), (.25, "#3FB8FF", .8), (1, "#12305E", 0)),
      sphere(.35, "outwards"), f"0.4 + {R2} * 0.7", motion={"linear_acceleration": [0, .25, 0], "linear_drag_coefficient": 1.4}, curves=FADE, secondary=True)
    p("blue_pop", 1, "0.3", "0.15 + 1.1 * variable.k", "ring", grad((0, "#E8FAFF", 1), (.4, "#3FB8FF", .8), (1, "#12305E", 0)), curves=GROW)


def red():
    p("red_gather", 6, "0.22", [".16 * variable.k", ".04"], "streak", grad((0, "#5E1712", .2), (.6, "#FF5A36", 1), (1, "#FFF0E0", 1)),
      sphere(.7, "inwards"), 2.8, curves={"k": curve([.5, 1, .6])}, **STREAM)
    # compresses instead of growing: the held breath before the blast
    p("red_point", 1, "0.34", "0.2 * variable.k", "red", None, tex="orbs", mat="blend", curves={"k": curve([.3, 1.25, 1, .7, .5])})
    p("red_muzzle", 1, "0.26", "0.12 + 0.75 * variable.k", "ring", grad((0, "#FFF0E0", 1), (.35, "#FF5A36", .9), (1, "#5E1712", 0)), face="direction_z", along=V, curves=GROW)
    p("red_streak", 6, f"0.12 + {R1} * 0.1", [".55 * variable.k", ".06"], "streak", grad((0, "#FFF0E0", 1), (.4, "#FF5A36", 1), (1, "#5E1712", 0)),
      box((.16, .16, .16), V), f"22 + {R2} * 14", curves=FADE, **STREAM)
    p("red_core", 1, "0.26", "1.15 * variable.k", "red", None, tex="orbs", mat="blend", curves={"k": curve([.25, 1, .8, .35, 0])})
    p("red_ring", 1, "0.38", "0.3 + 3.2 * variable.k", "ring", grad((0, "#FFF0E0", 1), (.3, "#FF5A36", .95), (.7, "#B5321F", .5), (1, "#5E1712", 0)), curves=GROW)
    p("red_ground", 1, "0.5", "0.4 + 3.1 * variable.k", "ring", grad((0, "#FF5A36", .5), (1, "#5E1712", 0)), face="emitter_transform_xz", curves=GROW, secondary=True)
    p("red_spark", 14, f"0.28 + {R1} * 0.25", [".3 * variable.k", ".055"], "streak", grad((0, "#FFF0E0", 1), (.3, "#FF5A36", 1), (1, "#5E1712", 0)),
      sphere(.3, "outwards"), f"8 + {R2} * 5", motion={"linear_acceleration": [0, -3, 0], "linear_drag_coefficient": 4}, curves=FADE, **STREAM)
    p("red_smoke", 5, f"0.7 + {R1} * 0.5", "0.16 + 0.34 * variable.k", "puff", grad((0, "#8A2A1C", 0), (.2, "#5E1712", .5), (1, "#2A1210", 0)),
      sphere(.7, "outwards"), "1.3", mat="blend", motion={"linear_acceleration": [0, .7, 0], "linear_drag_coefficient": 2}, spin=(f"{R2} * 360", f"40 * ({R3} - 0.5)"), curves=GROW, secondary=True)


def purple():
    for c, side in (("blue", 1), ("red", -1)):
        p(f"purple_{c}", 1, "0.17", f"(0.1 + 0.1 * {S}) * (1 + 0.1 * math.sin({AGE} * 2700))", c, None, tex="orbs", mat="blend")
        p(f"purple_{c}_trail", 1, "0.3", ".045 * variable.k", "dot", grad((0, "#E8FAFF" if side > 0 else "#FFF0E0", 1), (.4, "#3FB8FF" if side > 0 else "#FF5A36", .8), (1, "#2C1152", 0)),
          sphere(.09, "outwards"), .35, curves=FADE, secondary=True)
    p("purple_dim", 1, "0.42", "1.05 * variable.k", "soft", grad((0, "#0E0618", 0), (.35, "#0E0618", .5), (.7, "#1A0A30", .5), (1, "#2C1152", 0)), mat="blend", curves={"k": curve([.7, 1, .8, .45])})
    p("purple_merge", 1, "0.4", "0.42 * variable.k", "purple", None, tex="orbs", mat="blend", curves={"k": curve([.1, .3, .28, .4, 1])})
    p("purple_implode", 1, "0.3", f"0.08 + 0.85 * math.pow(1 - {T}, 1.5)", "ring", grad((0, "#2C1152", .1), (.6, "#A24BFF", .7), (1, "#F6E8FF", 1)))
    # one 3-block segment; fx.js lays them end to end so the front travels
    p("purple_beam", 1, "0.42", ["1.56", "0.8 * variable.k"], dict(uv=["math.floor(variable.emitter_random_1 * 2.99) * 16", 48], uv_size=[16, 16]),
      ["1", "1", "1", "variable.a"], tex="bolts", mat="blend", face="lookat_direction", along=V, curves={"k": curve([.5, 1.08, .9, .5, .12]), "a": curve([1, 1, 1, .8, 0])})
    p("purple_orb", 1, "0.2", "1.2 * variable.k", "purple", None, tex="orbs", mat="blend", curves={"k": curve([.7, 1, .75, 0])})
    p("purple_wisp", 2, f"0.7 + {R1} * 0.5", ["0.4 * variable.k", ".1"], "streak", grad((0, "#F6E8FF", 1), (.25, "#A24BFF", .85), (1, "#2C1152", 0)),
      sphere(.75, "outwards"), f"0.6 + {R2} * 1.2", motion={"linear_acceleration": [0, .5, 0], "linear_drag_coefficient": 1.6}, curves=FADE, secondary=True, **STREAM)
    p("purple_end", 12, f"0.35 + {R1} * 0.4", ["0.3 * variable.k", ".07"], "streak", grad((0, "#F6E8FF", 1), (.3, "#A24BFF", 1), (1, "#2C1152", 0)),
      sphere(.4, "outwards"), f"5 + {R2} * 4", motion={"linear_drag_coefficient": 3}, curves=FADE, **STREAM)


def infinity():
    # still water: slow, thin, nearly colourless, and lying in the plane that faces the attacker
    p("infinity_ripple", 1, "0.6", f"{S} * (0.06 + 0.62 * variable.k)", "ring", grad((0, "#F2FBFF", .75), (.35, "#BFE6F2", .5), (1, "#BFE6F2", 0)), face="direction_z", along=V, curves=GROW)
    p("infinity_touch", 1, "0.22", "0.16 * variable.k", "star", grad((0, "#FFFFFF", .9), (1, "#BFE6F2", 0)), curves=POP)
    p("infinity_on", 1, "0.9", "0.3 + 1.5 * variable.k", "ring", grad((0, "#BFE6F2", 0), (.2, "#BFE6F2", .4), (1, "#BFE6F2", 0)), face="emitter_transform_xz", curves=GROW)
    p("infinity_off", 1, "0.5", f"0.2 + 1.4 * math.pow(1 - {T}, 1.5)", "ring", grad((0, "#BFE6F2", 0), (.4, "#BFE6F2", .3), (1, "#BFE6F2", 0)), face="emitter_transform_xz")
    p("infinity_mote", 1, "1.6", ".03 * variable.k", "dot", grad((0, "#BFE6F2", 0), (.4, "#BFE6F2", .35), (1, "#BFE6F2", 0)), disc(1.1, surface=True), 0, secondary=True, curves=POP)


def motion():
    p("dash_streak", 6, f"0.2 + {R1} * 0.12", [".5 * variable.k", ".035"], "streak", grad((0, "#E8FAFF", .8), (.4, "#8CCBEB", .5), (1, "#12305E", 0)),
      box((.4, .7, .4), V), 3.5, curves=FADE, **STREAM)
    dust = dict(shape=box((.3, .05, .3), (f"{BACK[0]} + ({R1} - 0.5) * 1.1", f"0.35 + {R2} * 0.6", f"{BACK[2]} + ({R3} - 0.5) * 1.1")))
    p("dash_dust", 8, f"0.4 + {R4} * 0.4", "0.07 + 0.14 * variable.k", "puff", TINT + ["0.75 * variable.a"], speed=f"1.4 + {R1} * 1.8", mat="blend",
      motion={"linear_acceleration": [0, -1.6, 0], "linear_drag_coefficient": 2.4}, spin=(f"{R2} * 360", f"160 * ({R3} - 0.5)"), curves={**GROW, "a": curve([1, .9, .6, .25, 0])}, **dust)
    p("dash_grit", 5, f"0.35 + {R4} * 0.25", ".045", "square", TINT + ["1"], speed=f"2.4 + {R1} * 2", mat="alpha", motion={"linear_acceleration": [0, -9, 0]}, secondary=True, **dust)
    p("hit_spark", 5, f"0.12 + {R1} * 0.1", [".2 * variable.k", ".04"], "streak", grad((0, "#FFFFFF", 1), (.5, "#A9DCF5", .8), (1, "#12305E", 0)), sphere(.12, "outwards"), f"4 + {R2} * 3", curves=FADE, **STREAM)


def black_flash():
    row = "math.floor(variable.particle_random_3 * 2.99) * 16"
    bolt = dict(uv=[0, row], uv_size=[64, 16])
    strobe = {"k": curve([.6, 1.1, .8, 1.05, .5, .2]), "a": curve([1, 1, .25, 1, .8, 0])}
    paint = ["1", "1", "1", "variable.a"]
    p("bf_line", 1, "0.05", [f"{S} * 0.9", "0.07"], dict(uv=[0, 0], uv_size=[64, 16]), None, tex="bolts", mat="blend", face="lookat_direction", along=V)
    p("bf_core", 1, "0.2", f"{S} * 0.85 * variable.k", "flash", None, tex="orbs", mat="blend", spin=("math.random(0, 360)", 0), curves={"k": curve([.5, 1.15, .9, 1, .2])})
    p("bf_bolt", 6, f"0.2 + {R1} * 0.1", [f"{S} * (0.6 + {R2} * 0.35)", f"{S} * 0.34 * variable.k"], bolt, paint, sphere(f"{S} * 0.75", "outwards"), 1.6,
      tex="bolts", mat="blend", curves=strobe, **STREAM)
    p("bf_lance", 2, "0.24", [f"{S} * 1.5", f"{S} * 0.42 * variable.k"], bolt, paint, box((.12, .22, .12), V, [f"({v}) * 0.9" for v in V]), 1.2,
      tex="bolts", mat="blend", curves=strobe, **STREAM)
    ember = grad((0, "#FF1232", 1), (.4, "#8A0A22", .9), (1, "#050308", 0))
    p("bf_ember", 9, f"0.5 + {R1} * 0.5", ".05 * variable.k", "square", ember, sphere(.4, "outwards"), f"1.5 + {R2} * 2.5", mat="blend",
      motion={"linear_acceleration": [0, 1, 0], "linear_drag_coefficient": 3}, curves=FADE)
    p("zone_arc", 2, "0.16", [f"0.3 + {R2} * 0.2", "0.14 * variable.k"], bolt, paint, box((.38, .55, .38), (f"{R1} - 0.5", f"{R2} - 0.3", f"{R4} - 0.5")), .4,
      tex="bolts", mat="blend", curves=strobe, **STREAM)
    p("zone_ember", 2, f"0.6 + {R1} * 0.4", ".045 * variable.k", "square", ember, disc(.5), 0, mat="blend", motion={"linear_acceleration": [0, 1.4, 0]}, curves=FADE, secondary=True)
    p("zone_end", 8, f"0.8 + {R1} * 0.5", ".04 * variable.k", "square", grad((0, "#FF1232", .9), (.35, "#6E1626", .7), (1, "#2A1218", 0)),
      box((.4, .7, .4)), 0, mat="blend", motion={"linear_acceleration": [0, -1.2, 0], "linear_drag_coefficient": 1}, curves=FADE)


def curses():
    a = f"({R1} * 360 + 260 * {T})"
    r = f"(0.75 * (1 - {T}) + 0.1)"
    p("curse_gather", 9, f"0.55 + {R2} * 0.3", "0.1 + 0.12 * variable.k", "puff", grad((0, "#5A4456", 0), (.4, "#5A4456", .7), (.8, "#33272F", .75), (1, "#241B22", 0)), mat="blend",
      path=[f"{r} * math.cos({a})", f"({R3} - 0.5) * 0.7 + 0.35 * {T}", f"{r} * math.sin({a})"], curves=POP, spin=(f"{R4} * 360", 0))
    p("curse_eyes", 1, "0.5", "0.13 * variable.k", "star", grad((0, "#C8F04A", 0), (.5, "#C8F04A", 1), (.7, "#F2FFC4", 1), (1, "#C8F04A", 0)), curves={"k": curve([0, .2, 1, .3, 0])})
    # dissolves upward: starts as a body-sized cloud, sways, thins out
    p("exorcise_ash", 15, f"0.8 + {R1} * 0.8", "0.1 * variable.k", "flake", grad((0, "#8C7486", 1), (.25, "#6E5A69", 1), (.6, "#4B5240", .75), (1, "#2B2A2C", 0)),
      box((.3, .3, .3), (f"{R3} - 0.5", "0.7", f"{R4} - 0.5")), f"0.5 + {R2} * 0.6", mat="blend",
      motion={"linear_acceleration": [f"0.9 * math.sin({AGE} * 260 + {R1} * 360)", "0.9", f"0.9 * math.cos({AGE} * 230 + {R2} * 360)"], "linear_drag_coefficient": .7},
      spin=(f"{R2} * 360", f"220 * ({R3} - 0.5)"), curves={"k": curve([1, 1, .85, .6, .15])})
    p("exorcise_puff", 3, f"0.4 + {R1} * 0.2", "0.16 + 0.2 * variable.k", "puff", grad((0, "#5A4456", .65), (1, "#241B22", 0)), sphere(.15, "outwards"), .8, mat="blend", spin=(f"{R2} * 360", 30), curves=GROW, secondary=True)
    p("exorcise_spark", 1, "0.75", "0.17 * variable.k", "star", grad((0, "#F2FFC4", 0), (.15, "#F2FFC4", 1), (.5, "#C8F04A", 1), (1, "#4B5240", 0)), point((0, 1, 0)), .9,
      motion={"linear_drag_coefficient": 1}, curves={"k": curve([0, 1, .55, .8, .2, 0])})


def reward():
    a = f"({R1} * 360 + 300 * {T})"
    p("grade_fleck", 16, f"0.9 + {R2} * 0.6", ".055 * variable.k", "square", grad((0, "#F2C14E", 0), (.1, "#FBE08E", 1), (.4, "#F2C14E", 1), (1, "#6B5236", 0)),
      path=[f"(0.75 + 0.25 * {R3}) * math.cos({a})", f"(2.1 + {R4}) * {T}", f"(0.75 + 0.25 * {R3}) * math.sin({a})"], curves=FADE)
    p("grade_ring", 1, "0.6", "0.3 + 1.5 * variable.k", "ring", grad((0, "#FFF4D0", 1), (.4, "#F2C14E", .8), (1, "#6B5236", 0)), face="emitter_transform_xz", curves=GROW)
    p("grade_star", 1, "0.7", "0.42 * variable.k", "star", grad((0, "#FFFFFF", 1), (.4, "#F2C14E", 1), (1, "#6B5236", 0)), curves={"k": curve([0, 1.1, .8, .9, 0])})
    p("denied", 4, "0.3", "0.04 + 0.05 * variable.k", "puff", grad((0, "#7C8A96", .6), (1, "#3A424C", 0)), sphere(.08, "outwards"), .5, mat="blend", motion={"linear_acceleration": [0, -1.5, 0]}, curves=GROW)


def ambience():
    air = {"k": curve([0, 1, .8, 1, 0], "linear"), "a": curve([0, 1, .7, .9, 0])}
    p("amb_mote", 4, f"3.2 + {R1} * 0.7", f"(0.03 + 0.03 * {R2}) * (0.6 + 0.4 * variable.k)", "dot", [".50", ".47", ".60", "0.34 * variable.a"],
      box((4, 1.6, 4), (f"{R1} - 0.5", f"{R2} - 0.3", f"{R3} - 0.5")), ".14", mat="blend",
      motion={"linear_acceleration": [f"0.1 * math.sin({AGE} * 70 + {R1} * 360)", f"0.05 * math.cos({AGE} * 60 + {R2} * 360)", f"0.1 * math.cos({AGE} * 55 + {R3} * 360)"]}, curves=air)
    p("amb_fleck", 3, f"0.7 + {R1} * 0.6", ["0.07 * variable.k", f"0.05 * variable.k * (0.4 + 0.6 * math.abs(math.cos({AGE} * 500 + {R2} * 360)))"], "leaf", TINT + ["0.9 * variable.k"],
      box((.35, .1, .35), (f"({V[0]}) * 0.5 + {R1} - 0.5", f"0.8 + {R2} * 0.6", f"({V[2]}) * 0.5 + {R3} - 0.5")), f"0.9 + {R2} * 0.9", mat="blend",
      motion={"linear_acceleration": [f"math.sin({AGE} * 300 + {R1} * 360)", "-2.1", f"math.cos({AGE} * 260 + {R3} * 360)"], "linear_drag_coefficient": 1.3},
      spin=(f"{R3} * 360", f"300 * ({R1} - 0.5)"), curves={"k": curve([1, 1, 1, .8, 0])})
    p("amb_dust", 2, f"0.6 + {R1} * 0.4", "0.06 + 0.1 * variable.k", "puff", TINT + ["0.4 * variable.a"], box((.3, .04, .3), (f"{R1} - 0.5", ".5", f"{R3} - 0.5")), .5, mat="blend",
      motion={"linear_drag_coefficient": 1.5}, spin=(f"{R2} * 360", 20), curves={**GROW, "a": curve([1, .8, .5, .2, 0])})


if __name__ == "__main__":
    masks(); ring(); orbs(); bolts()
    for old in OUT.glob("*.json"): old.unlink()
    for build in (blue, red, purple, infinity, motion, black_flash, curses, reward, ambience): build()
    print(len(written), "particles;", {t.name: t.stat().st_size for t in sorted(TEX.glob("jjk_*.png"))})

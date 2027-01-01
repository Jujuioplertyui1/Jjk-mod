"""One sprite sheet and every particle file. Colours are baked in: no runtime variable can be missing."""
import math

from .core import C, RP, col, mix, rng, save_png, write_json
from .draw import D
from .fx import TINT
from .palette import BRASS, CREAM, GALV, INK, NEWS, PAPER, RUST, VERMIL

SHEET = C(128, 128)
SPR, CUR = {}, [0, 0, 0]


def put(name, frames):
    w, h = frames[0].w, frames[0].h
    if CUR[0] + w * len(frames) > 128:
        CUR[0], CUR[1], CUR[2] = 0, CUR[1] + CUR[2], 0
    for i, f in enumerate(frames):
        SHEET.paste(f, CUR[0] + i * w, CUR[1])
    SPR[name] = (CUR[0], CUR[1], w, h, len(frames))
    CUR[0] += w * len(frames)
    CUR[2] = max(CUR[2], h)
    assert CUR[1] + CUR[2] <= 128, name


def sprites():
    W = "#ffffff"
    f = []  # dust: a lump that goes to pieces from the inside
    for i in range(7):
        c, r = C(16, 16), rng("dust")
        for (x, y, q) in ((7.5, 8, 5.2), (4.5, 9.5, 3.4), (11, 9.5, 3.2), (8, 5, 3.4)):
            c.disc(x, y, q * (.7 + .09 * i), "#ffffff")
        for y in range(16):
            for x in range(16):
                if c.a[y, x, 3]:
                    c.a[y, x] = col("#ffffff" if y < 7 and x < 10 else "#d9d9d9" if y < 11 else "#a9a9a9")
                    if r.random() < (i - 2) * .22:
                        c.a[y, x] = 0
        f.append(c)
    put("dust", f)
    f = []  # smoke: the same idea, softer, for the dark
    for i in range(1):
        pass
    c = C(16, 4)
    c.rect(0, 1, 16, 2, "#ffffff90").rect(5, 1, 10, 2, W).rect(8, 0, 6, 4, "#ffffffb0").rect(10, 1, 5, 2, W)
    put("spark", [c])
    f = []
    for i in range(5):  # twinkle
        d = D(16, 16)
        r = (3, 7.5, 6, 4, 2)[i]
        d.star(7.5, 7.5, r * .2, r, 4, "#ffffff")
        f.append(d)
    put("twinkle", f)
    f = []
    for i in range(6):  # paper tumbling: face, lean, edge, back, lean, edge
        c = C(8, 8)
        h = (6, 4, 1, 6, 4, 1)[i]
        for y in range(h):
            s = (0, 1, 0, 0, -1, 0)[i] * (y - h // 2) // 2
            c.rect(1 + s, 4 - h // 2 + y, 5, 1, "#ffffff" if i < 3 else "#b9b9c4")
        f.append(c)
    put("paper", f)
    f = []
    for i in range(6):  # raffle ticket
        c = C(16, 16)
        h = (8, 6, 2, 8, 6, 2)[i]
        y0, s = 8 - h // 2, (0, 1, 0, 0, -1, 0)[i]
        for y in range(h):
            k = s * (y - h // 2) // 2
            b = CREAM[5] if i < 3 else CREAM[3]
            c.rect(2 + k, y0 + y, 12, 1, b).rect(2 + k, y0 + y, 2, 1, VERMIL[3]).px(4 + k, y0 + y, CREAM[2] if y % 2 else b)
            if 1 <= y < h - 1 and i < 3 and y % 2:
                c.rect(6 + k, y0 + y, 6 if y < 4 else 4, 1, VERMIL[3] if y < 3 else INK[3])
        f.append(c)
    put("ticket", f)
    f = []
    for i in range(6):  # wisp: a flame that lets go
        d = D(8, 16)
        h = (6, 10, 13, 12, 8, 4)[i]
        y1 = (15, 15, 14, 11, 8, 5)[i]
        w = (5, 6, 5, 4, 3, 2)[i]
        d.poly([(4 - w / 2, y1 - h * .25), (4 + .8 * math.sin(i * 1.7), y1 - h), (4 + w / 2, y1 - h * .25), (4, y1)], "#ffffff").poly([(4 - w / 4, y1 - h * .25), (4, y1 - h * .7), (4 + w / 4, y1 - h * .25), (4, y1 - 1)], "#ffffff")
        f.append(d)
    put("wisp", f)
    put("square", [C(4, 4, W)])
    put("mote", [C(4, 4).rect(1, 0, 2, 4, W).rect(0, 1, 4, 2, W), C(4, 4).rect(1, 1, 2, 2, W), C(4, 4).px(1, 1, W)])
    f = []
    for i in range(4):  # bubble
        d = D(8, 8)
        r = (1.6, 2.6, 3.4, 3.4)[i]
        if i < 3:
            d.ell(3.5 - r, 3.5 - r, 3.5 + r, 3.5 + r, "#eefcff").ell(3.5 - r + 1, 3.5 - r + 1, 3.5 + r - 1, 3.5 + r - 1, "#a6e0d6" if r > 2 else "#eefcff").px(2, 2, W)
        else:
            for a, b in ((0, 1), (7, 2), (1, 7), (6, 6), (3, 0)):
                d.px(a, b, "#eefcff")
        f.append(d)
    put("bubble", f)
    c = C(8, 8).rect(3, 0, 2, 7, "#ffffff").rect(0, 2, 8, 3, "#ffffff").rect(3, 2, 2, 3, "#ffffff")
    put("plus", [C(8, 8).rect(3, 2, 2, 3, W), c, c, C(8, 8).rect(3, 1, 2, 5, W).rect(1, 3, 6, 1, W), C(8, 8).rect(3, 3, 2, 1, W)])
    f = []
    for i in range(6):  # old coin
        c = C(8, 8)
        w = (6, 4, 2, 6, 4, 2)[i]
        x = 4 - w // 2
        c.rect(x, 1, w, 6, BRASS[4]).rect(x, 1, w, 1, BRASS[6]).rect(x, 6, w, 1, BRASS[2]).rect(x + w - 1, 1, 1, 6, BRASS[2])
        if w > 2:
            c.rect(x + w // 2 - 1, 3, 2, 2, BRASS[1])
        f.append(c)
    put("coin", f)
    f = []
    for i in range(6):  # scrap of newsprint
        c = C(8, 8)
        h = (6, 4, 1, 6, 4, 1)[i]
        for y in range(h):
            c.rect(1 + (y % 2), 4 - h // 2 + y, 5, 1, NEWS[5] if i < 3 else NEWS[3])
            if y % 2 and h > 2:
                c.rect(2, 4 - h // 2 + y, 3, 1, NEWS[1])
        f.append(c)
    put("scrap", f)
    put("chip", [C(4, 4).rect(0, 0, 4, 3, W).rect(1, 3, 3, 1, "#c0c0c0"), C(4, 4).rect(1, 0, 2, 4, W)])
    put("drop", [C(4, 8).rect(1, 2, 2, 5, W).px(1, 0, W).px(1, 1, W)])
    put("star", [__import__("gsart.fx", fromlist=["x"]).star_frames("brass", 6, 64)[1].copy() if False else D(32, 32).star(15.5, 15.5, 2.2, 15.5, 8, W).ell(11, 11, 20, 20, W)])
    save_png(SHEET, RP / "textures/particle/gs_particles.png")


def uv(name, fps=None, loop=False):
    x, y, w, h, n = SPR[name]
    b = {"texture_width": 128, "texture_height": 128}
    if fps and loop:  # tumbling paper: every piece at its own speed and its own moment
        return {**b, "uv": [f"{x} + {w} * math.mod(math.floor((variable.particle_age + variable.particle_random_1 * 3) * ({fps * .7:g} + {fps * .6:g} * variable.particle_random_2)), {n})", y], "uv_size": [w, h]}
    if n == 1:
        return {**b, "uv": [x, y], "uv_size": [w, h]}
    return {**b, "flipbook": {"base_UV": [x, y], "size_UV": [w, h], "step_UV": [w, 0], "max_frame": n, **({"frames_per_second": fps, "loop": loop} if fps else {"stretch_to_lifetime": True})}}


def hexa(c):
    c = col(c)
    return "#{:02X}{:02X}{:02X}{:02X}".format(c[3], c[0], c[1], c[2])


def write(name, sprite, size, life, count=None, rate=None, maxp=40, active=1, loop=False, shape="point", shape_kw=None, speed=0, accel=None, drag=None, spin=None, spin_rate=None,
          color=None, fade=None, lit=False, facing="lookat_xyz", mat="particles_alpha", fps=None, uvloop=False, direction=None, rot_drag=None, para=None, collide=None, curves=None):
    k = {}
    if count is not None:
        k["minecraft:emitter_rate_instant"] = {"num_particles": count}
        k["minecraft:emitter_lifetime_once"] = {"active_time": .1}
    else:
        k["minecraft:emitter_rate_steady"] = {"spawn_rate": rate, "max_particles": maxp}
        k["minecraft:emitter_lifetime_looping" if loop else "minecraft:emitter_lifetime_once"] = {"active_time": active}
    k[f"minecraft:emitter_shape_{shape}"] = shape_kw or {}
    k["minecraft:particle_lifetime_expression"] = {"max_lifetime": life}
    k["minecraft:particle_initial_speed"] = speed
    if spin is not None or spin_rate is not None:
        k["minecraft:particle_initial_spin"] = {"rotation": spin if spin is not None else 0, "rotation_rate": spin_rate if spin_rate is not None else 0}
    if para:
        k["minecraft:particle_motion_parametric"] = para
    else:
        d = {"linear_acceleration": accel or [0, 0, 0]}
        if drag is not None:
            d["linear_drag_coefficient"] = drag
        if rot_drag is not None:
            d["rotation_drag_coefficient"] = rot_drag
        k["minecraft:particle_motion_dynamic"] = d
    if collide:
        k["minecraft:particle_motion_collision"] = collide
    bb = {"size": size if isinstance(size, list) else [size, size], "facing_camera_mode": facing, "uv": uv(sprite, fps, uvloop)}
    if direction:
        bb["direction"] = direction
    k["minecraft:particle_appearance_billboard"] = bb
    if color:
        cs = [color] if isinstance(color, str) else list(color)
        if len(cs) == 1:
            r = col(cs[0])
            k["minecraft:particle_appearance_tinting"] = {"color": [round(v / 255, 3) for v in r[:3]] + [1]}
        else:
            k["minecraft:particle_appearance_tinting"] = {"color": {"interpolant": fade or "variable.particle_age / variable.particle_lifetime", "gradient": {f"{i / (len(cs) - 1):.2f}".replace("0.00", "0.0").replace("1.00", "1.0"): hexa(c) for i, c in enumerate(cs)}}}
    if lit:
        k["minecraft:particle_appearance_lighting"] = {}
    p = {"description": {"identifier": f"gs:{name}", "basic_render_parameters": {"material": mat, "texture": "textures/particle/gs_particles"}}, "components": k}
    if curves:
        p["curves"] = curves
    write_json(RP / "particles" / f"{name}.json", {"format_version": "1.10.0", "particle_effect": p})
    NAMES.append(name)


NAMES = []
R1, R2, R3, R4 = (f"variable.particle_random_{i}" for i in (1, 2, 3, 4))
AGE = "variable.particle_age / variable.particle_lifetime"
OUT = {"mode": "derive_from_velocity", "min_speed_threshold": .01}


def files():
    shrink = lambda s: [f"{s} * (1 - math.pow({AGE}, 2))"] * 2
    # ---- by tint
    for t, (core, hot, main, deep) in TINT.items():
        write(f"sparks_{t}", "spark", [f"(0.09 + {R1} * 0.16) * (1 - {AGE})", ".018 + .012 * " + R2], f"0.25 + {R1} * 0.35", count=16, shape="sphere", shape_kw={"radius": .15, "direction": "outwards"}, speed=f"4 + {R2} * 7", accel=[0, -14, 0], drag=1.6, color=(core, hot, main, deep), facing="lookat_direction", direction=OUT)
        write(f"motes_in_{t}", "mote", f"0.05 + {R1} * 0.06", f"0.34 + {R1} * 0.2", count=22, shape="sphere", shape_kw={"radius": f"1.5 + {R2} * 0.9", "surface_only": True, "direction": "inwards"}, speed=.6, drag=f"-5.2", color=(deep, main, hot, core))
        write(f"motes_up_{t}", "mote", f"0.035 + {R1} * 0.05", f"0.6 + {R1} * 0.7", count=6, shape="disc", shape_kw={"radius": .6, "offset": [0, .1, 0], "direction": [0, 1, 0]}, speed=f"0.5 + {R2} * 0.9", accel=[0, .8, 0], color=(core, hot, main, deep))
        write(f"trail_{t}", "square", shrink(".11"), .32, count=2, shape="sphere", shape_kw={"radius": .06}, speed=.2, color=(core, hot, main, deep), spin=f"{R1} * 90")
        write(f"flash_{t}", "star", f"(0.5 + 1.5 * math.sin({AGE} * 180))", .13, count=1, color=(core, hot), spin=f"{R1} * 45")
    for k, c in {"white": "#fbf6e6", "red": "#ff5a3a", "blue": "#5ab4ff", "green": "#8be36a", "gold": "#ffd24a"}.items():
        write(f"ball_{k}", "square", shrink(".13"), .36, count=2, shape="sphere", shape_kw={"radius": .05}, speed=.15, color=("#ffffff", c, mix(c, "#201020", .5)), spin=f"{R1} * 90")
    # ---- auras: wisps that let go of a body. one short burst, the script repeats it for the one who looks
    for k, cs in {"blue": ("#f0fbff", "#a6dcff", "#4aa0d8", "#1c4a70"), "violet": ("#f6e6ff", "#c48af5", "#8a3fd8", "#341452"), "gold": ("#fffce6", "#ffe27a", "#f4a82a", "#8a4a12"), "amber": ("#fff6d8", "#ffcf7a", "#e0702a", "#5a1418"), "verm": ("#fff6e0", "#ffc07a", "#ff5a34", "#6a1418")}.items():
        write(f"aura_{k}", "wisp", [f"0.10 + {R1} * 0.07", f"0.24 + {R1} * 0.16"], f"0.5 + {R2} * 0.4", count=5, shape="disc", shape_kw={"radius": .5, "surface_only": True, "offset": [0, f"{R3} * 1.6", 0], "direction": [0, 1, 0]}, speed=f"0.5 + {R4} * 0.6", accel=[0, 1.1, 0], color=cs, facing="lookat_y")
        write(f"pulse_{k}", "mote", f"0.07 * (1 - {AGE})", .5, count=24, shape="disc", shape_kw={"radius": .4, "surface_only": True, "offset": [0, 1, 0], "direction": "outwards"}, speed=3.2, drag=3, color=cs)
    # ---- dust, by what the ground is made of
    for k, c in {"stone": "#9a9aa0", "dirt": "#8a6242", "sand": "#e0cf97", "snow": "#eaf3fa", "red": "#8a3a38", "tile": "#cdbb98"}.items():
        write(f"slam_{k}", "dust", f"(0.24 + {R1} * 0.3) * (1 + {AGE})", f"0.5 + {R2} * 0.45", count=22, shape="disc", shape_kw={"radius": .6, "surface_only": True, "offset": [0, .15, 0], "direction": "outwards"}, speed=f"5 + {R3} * 4", accel=[0, 1.2, 0], drag=5.5, color=(mix(c, "#ffffff", .25), c, mix(c, "#201824", .35)), lit=True, spin=f"{R4} * 360", spin_rate=f"({R1} - 0.5) * 90")
        write(f"puff_{k}", "dust", f"0.16 + {R1} * 0.16", f"0.35 + {R2} * 0.3", count=6, shape="sphere", shape_kw={"radius": .3, "offset": [0, .15, 0]}, speed=f"0.8 + {R3}", accel=[0, .9, 0], drag=2.5, color=(mix(c, "#ffffff", .2), c), lit=True, spin=f"{R4} * 360")
    # ---- paper weather
    party = f"math.random_integer(0, 4)"
    for i, c in enumerate(("#ff5a34", "#ffcf4a", "#fff3d6", "#4da696", "#7fc4e8")):
        write(f"confetti_{i}", "paper", f"0.07 + {R1} * 0.05", f"1.8 + {R2} * 1.6", count=10, shape="sphere", shape_kw={"radius": .3, "direction": [f"({R1} - 0.5) * 1.6", 1, f"({R2} - 0.5) * 1.6"]}, speed=f"6 + {R3} * 7", accel=["math.sin(variable.particle_age * 260 + variable.particle_random_1 * 360) * 3", -4.2, "math.cos(variable.particle_age * 230 + variable.particle_random_2 * 360) * 3"], drag=2.2, color=c, fps=11, uvloop=True, spin=f"{R4} * 360", spin_rate=f"({R3} - 0.5) * 300")
    write("tickets", "ticket", .17, f"2.6 + {R1} * 1.2", rate=16, maxp=40, active=1.2, shape="box", shape_kw={"half_dimensions": [5, .3, 5], "direction": [0, -1, 0]}, speed=.6, accel=["math.sin(variable.particle_age * 170 + variable.particle_random_1 * 360) * 2.4", -1.9, "math.cos(variable.particle_age * 150 + variable.particle_random_2 * 360) * 2.4"], drag=1.1, fps=9, uvloop=True, spin=f"{R4} * 360", spin_rate=f"({R3} - 0.5) * 160")
    write("ticket_pop", "ticket", .15, f"0.6 + {R1} * 0.3", count=3, shape="sphere", shape_kw={"radius": .2, "direction": [f"({R1} - 0.5) * 2", 1.4, f"({R2} - 0.5) * 2"]}, speed=f"2.6 + {R3} * 1.6", accel=[0, -7, 0], drag=.8, fps=12, uvloop=True, spin=f"{R4} * 360", spin_rate=200)
    write("scraps", "scrap", f"0.08 + {R1} * 0.06", f"0.9 + {R2} * 0.9", count=16, shape="sphere", shape_kw={"radius": .35, "direction": "outwards"}, speed=f"2 + {R3} * 3.4", accel=["math.sin(variable.particle_age * 240 + variable.particle_random_1 * 360) * 3", -3.4, 0], drag=1.9, fps=12, uvloop=True, lit=True, spin=f"{R4} * 360", spin_rate=f"({R3} - 0.5) * 400")
    # ---- the rest
    write("fizz", "bubble", f"0.06 + {R1} * 0.08", f"0.3 + {R2} * 0.5", count=20, shape="sphere", shape_kw={"radius": .2, "direction": "outwards"}, speed=f"2.4 + {R3} * 4", accel=[0, -5, 0], drag=2.4)
    write("steam", "dust", f"(0.10 + {R1} * 0.1) * (1 + 1.6 * {AGE})", f"0.5 + {R2} * 0.4", count=5, shape="sphere", shape_kw={"radius": .2, "direction": [f"({R1} - 0.5) * 0.8", 1, f"({R2} - 0.5) * 0.8"]}, speed=f"1.2 + {R3}", accel=[0, .8, 0], drag=1.4, color=("#ffffff", "#dfeee8", "#9fb8b0"), spin=f"{R4} * 360")
    write("smoke", "dust", f"(0.2 + {R1} * 0.24) * (1 + {AGE})", f"0.6 + {R2} * 0.6", count=16, shape="sphere", shape_kw={"radius": .5, "offset": [0, .9, 0]}, speed=f"0.6 + {R3}", accel=[0, 1, 0], drag=1.6, color=("#3a1a20", "#22101a", "#0c070c"), spin=f"{R4} * 360")
    write("heal", "plus", f"0.08 + {R1} * 0.05", f"0.6 + {R2} * 0.5", count=10, shape="disc", shape_kw={"radius": .6, "offset": [0, .3, 0], "direction": [0, 1, 0]}, speed=f"0.9 + {R3} * 1.3", color=("#f6ffe6", "#a8ee82", "#4d9a4a"))
    write("coins", "coin", .09, f"0.7 + {R1} * 0.5", count=10, shape="sphere", shape_kw={"radius": .2, "direction": [f"({R1} - 0.5) * 2", 1.3, f"({R2} - 0.5) * 2"]}, speed=f"3 + {R3} * 2.5", accel=[0, -12, 0], fps=16, uvloop=True, collide={"collision_drag": 3, "coefficient_of_restitution": .5, "collision_radius": .05})
    write("rust", "chip", f"0.04 + {R1} * 0.05", f"0.4 + {R2} * 0.4", count=12, shape="sphere", shape_kw={"radius": .4, "offset": [0, 1.2, 0], "direction": "outwards"}, speed=f"2 + {R3} * 3", accel=[0, -11, 0], color=("#cb8a4a", "#8c4a22", "#3d1d12"), lit=True, spin=f"{R4} * 360", spin_rate=500)
    write("drip", "drop", [.022, .05], f"0.4 + {R1} * 0.2", count=3, shape="box", shape_kw={"half_dimensions": [.35, .6, .15], "offset": [0, 1.1, 0], "direction": [0, -1, 0]}, speed=.2, accel=[0, -9, 0], color="#8fb8d0", lit=True, facing="lookat_y")
    write("embers", "mote", f"0.03 + {R1} * 0.035", f"3 + {R2} * 2.5", rate=7, maxp=34, active=5, loop=True, shape="box", shape_kw={"half_dimensions": [7, 2.6, 16], "offset": [0, 3.4, 0], "direction": [0, 1, 0]}, speed=.1, accel=["math.sin(variable.particle_age * 60 + variable.particle_random_1 * 360) * 0.5", .06, "math.cos(variable.particle_age * 50 + variable.particle_random_2 * 360) * 0.5"], drag=.6, color=("#00000000", "#ffb35a", "#ffe2a0", "#ff7a3a", "#3a1014"))
    write("twinkles", "twinkle", f"0.10 + {R1} * 0.12", f"0.3 + {R2} * 0.35", count=6, shape="sphere", shape_kw={"radius": .8, "offset": [0, 1, 0]}, speed=.2, color=("#fffdf0", "#ffe27a"))
    write("lamp_dust", "mote", f"0.03 + {R1} * 0.03", f"1 + {R2}", count=6, shape="sphere", shape_kw={"radius": .9}, speed=f"0.1 + {R3} * 0.3", accel=[0, .15, 0], color=("#fff2c8", "#ffb84a", "#7a2a1a"))
    write("notes", "twinkle", f"0.12 + {R1} * 0.1", f"0.5 + {R2} * 0.3", count=10, shape="disc", shape_kw={"radius": 1.2, "surface_only": True, "offset": [0, 1, 0], "direction": "outwards"}, speed=f"5 + {R3} * 3", drag=3, color=("#fffdf0", "#ffe27a", "#f6a02e"))
    write("locks", "spark", [f"0.35 * (1 - {AGE})", ".02"], .3, count=14, shape="disc", shape_kw={"radius": .9, "surface_only": True, "offset": [0, .2, 0], "direction": [0, 1, 0]}, speed=f"3 + {R1} * 3", color=("#ffffff", "#9cc6b8", "#375457"), facing="lookat_direction", direction=OUT)


def main():
    sprites(), files()
    print(f"  particles: {len(NAMES)} files, sheet used to y={CUR[1] + CUR[2]}")


if __name__ == "__main__":
    main()

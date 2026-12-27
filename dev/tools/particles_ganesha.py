"""
Ganesha: gold leaf, black ink and torn white paper. The dust is the shared one in the colour of the ground (breakGround in fx_kit.js).
Here is what only this curse has: the ring of its bell, the rope, cracks, the black star it leaves where something heavy came down,
the tear in the air, and the gold that flakes off it.
"""
import numpy as np

from flipbooks import around, clouds, cracks, out, shards, smooth
from particle_kit import AGE, ALONG, ANY, FADE, FLAT, R1, R2, R3, R4, S, T, V, alpha, box, curve, grad, p, point, sphere

EDGE = .88  # where the front of the ring lies inside its picture


def toll(t, u, v, seed):
    """The bell's ring on the ground: a hard bright front, that is where it hurts, and dust that hangs behind it."""
    r, a = np.hypot(u, v), np.arctan2(v, u)
    step = seed + round(t * 3) * 7
    front = 1.15 - np.abs(r - EDGE + .012 * (around(a, 31, step) - .5)) / .03
    wake = smooth(.52, EDGE, r) ** 2 * (r < EDGE) * (.2 + .5 * around(a, 41, step + 1) * around(a, 13, seed + 5) ** .5)
    return np.maximum(front, wake)


def dried(t, x, y, seed, start=.6):
    """What is still there of a picture that dries up in patches from `start` on."""
    patches = clouds(x, y, seed)
    return patches >= np.quantile(patches, min(1, max(0, (t - start) / (1.08 - start))))


def star(t, u, v, seed):
    """Its mark, thrown down like ink: four points that shoot out, stand for a moment, and dry up in patches."""
    a = np.arctan2(v, u)
    size = .94 * out(min(1, .12 + t * 2.6)) * (1 + .1 * (around(a, 24, seed) - .5))
    body = (np.abs(u) ** (2 / 3) + np.abs(v) ** (2 / 3)) / size ** (2 / 3)
    ink = np.clip((1.04 - body) * 9, 0, 1)
    drops = (clouds(u * 5, v * 5, seed + 9) > .74) & (np.hypot(u, v) < size * .8) & (t < .7)
    return np.maximum(ink, .6 * drops) * dried(t, u * 3.2, v * 3.2, seed + 3)


def rents(seed):
    """Where the air tears on from the edge of the slit: broken lines that run outward, [(side, start height, [(out, up), ...])]."""
    dice = np.random.default_rng(seed)
    out = []
    for i, start in enumerate((-.62, -.3, .02, .34, .6, -.46, -.1, .2, .5)):
        side, way, x, y, line = (-1 if i % 2 else 1), dice.uniform(-.5, .5) + start * .9, 0., start + dice.uniform(-.06, .06), []
        for k in range(4):
            line.append((x, y)); long = dice.uniform(.1, .2)
            x, y = x + long, y + long * (way + (-1) ** (k + i) * dice.uniform(.3, .9))
        out.append((side, line))
    return out


def rip(t, u, v, seed):
    """The air tears: the white, frayed edge of a tall slit that springs open, and rents that run on from it. What is inside of it belongs to the model."""
    side = np.where(u > 0, 1, 0)
    open_ = out(min(1, .1 + t * 2.4))
    wide = lambda y: np.clip(1 - np.abs(y / .92) ** 1.8, 0, 1) * .36 * open_
    fray = .06 * (around(v * 2.4 + side * 1.7, 37, seed + round(t * 7)) - .5) + .04 * (around(v * 3 + side, 61, seed + 4) - .5)
    deep = wide(v) + fray * np.clip(1 - v * v, 0, 1) - np.abs(u)
    edge = np.where((deep > -.012) & (deep < .11), np.where(deep < .07, 1.0, .5), 0)
    reach = .62 * out(min(1, t * 2.2))  # how far the rents have run
    for way, line in rents(seed):
        for (x0, y0), (x1, y1) in zip(line, line[1:]):
            if x0 >= reach: break
            cut = min(1, (reach - x0) / (x1 - x0)); x1, y1 = x0 + (x1 - x0) * cut, y0 + (y1 - y0) * cut
            ax, ay, bx, by = way * (wide(line[0][1]) + x0), y0, way * (wide(line[0][1]) + x1), y1
            k = np.clip(((u - ax) * (bx - ax) + (v - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2 + 1e-9), 0, 1)
            edge = np.maximum(edge, np.where(np.hypot(u - ax - k * (bx - ax), v - ay - k * (by - ay)) < .034 * (1.15 - x0), 1.0, 0))
    return edge * dried(t, u * 3, v * 3, seed + 2, .5)


def rope(t, u, v, seed):
    """Twisted strands. Both ends lie in the middle, so that pieces join."""
    off = v - .2 * np.sin(np.pi * u) * np.cos(2 * np.pi * t)
    strand = (u * 7 + off * 2.2) % 1
    return np.where(np.abs(off) < .5, .3 + .5 * (strand > .34) + .2 * (strand > .74), 0)


PALETTES = {"ganesha_light": [(.10, "#4A2E10", .5), (.24, "#A9751F", .85), (.44, "#F2C84B", 1), (.80, "#FFF7D2", 1)],
            "ganesha_toll": [(.08, "#5A4A30", .3), (.2, "#8A6A34", .5), (.36, "#D9A23B", .8), (.55, "#F2C84B", 1), (.95, "#FFF7D2", 1)],
            "ganesha_crack": [(.12, "#C9BEB0", .7), (.4, "#FFFFFF", .95)],
            "ganesha_ink": [(.2, "#1E1A1F", .85), (.55, "#0B0A0C", 1)],
            "ganesha_rip": [(.35, "#B9A78C", 1), (.7, "#FFFFFF", 1)],
            "ganesha_rope": [(.2, "#1D2028", 1), (.6, "#474D5B", 1), (.95, "#7A8292", 1)]}
SHEETS = {"ganesha": [("toll", toll, "ganesha_toll", 611, 128), ("crack", cracks, "ganesha_crack", 617, 128),
                      ("star", star, "ganesha_ink", 619, 64), ("rip", rip, "ganesha_rip", 631, 64), ("shards", shards, "ganesha_light", 641, 64),
                      ("rope", rope, "ganesha_rope", 643, 16)]}

SWAY = (f"0.9 * math.sin({AGE} * 260 + {R1} * 360)", f"0.9 * math.cos({AGE} * 230 + {R4} * 360)")  # what is as light as leaf gold goes from side to side
FLUTTER = f"(0.3 + 0.7 * math.abs(math.cos({AGE} * 420 + {R2} * 360)))"  # and shows its face and its edge in turn


def build():
    # the ring runs at one speed, as the script does: its size follows its age and nothing else
    p("ganesha_ring", 1, "variable.life ?? 0.9", f"(variable.s ?? 9) * {T} / {EDGE}", "ganesha/toll", alpha(1, 1, 1, 1, .9), fps=9, loop=True, **FLAT)
    p("ganesha_crack", 1, 2.6, f"1.15 * {S} * variable.k", "ganesha/crack", grad((0, "#1E1A1F", 1), (.6, "#1E1A1F", .85), (.8, "#1E1A1F", .5), (1, "#1E1A1F", 0)), spin=ANY, curves={"k": curve([.45, .92, 1, 1, 1, 1, 1, 1, 1, 1])}, fps=14, **FLAT)
    p("ganesha_rope", 1, .13, ["variable.s ?? 1", .1], "ganesha/rope", alpha(1, 1), fps=12, loop=True, lit=True, **ALONG)
    # its mark on the ground, where a foot, the bell or a hand came down; and in the air, the last thing that is left of it
    p("ganesha_ink", 1, 1.1, S, "ganesha/star", None, **FLAT)
    p("ganesha_mark", 1, 1.7, f"0.42 * {S}", "ganesha/star", None)
    # gold leaf: it comes off, turns over, and sinks; `lift` sends it up instead
    p("ganesha_leaf", 7, f"1.0 + {R3} * 1.1", [f"(0.08 + 0.09 * {R1}) * variable.k", f"(0.08 + 0.07 * {R1}) * variable.k * {FLUTTER}"], "flake",
      grad((0, "#FFF7D2", 1), (.18, "#F2C84B", 1), (.7, "#D9A23B", 1), (1, "#714719", 0)), sphere(f"0.55 * {S}", "outwards"), f"0.5 + {R2} * 0.9",
      motion={"linear_acceleration": [SWAY[0], "variable.lift ?? -1.1", SWAY[1]], "linear_drag_coefficient": 1.3}, spin=(f"{R4} * 360", f"160 * ({R1} - 0.5)"), curves={"k": curve([.6, 1, 1, 1, .7])})
    # pieces of a gold plate: they fly, turn, and fall
    p("ganesha_slab", 7, f"0.7 + {R4} * 0.5", [f"0.09 + {R3} * 0.15", f"0.06 + {R1} * 0.1"], "square", grad((0, "#FFF7D2", 1), (.2, "#D9A23B", 1), (.75, "#A9751F", 1), (1, "#3B2210", 0)),
      sphere(.4, tuple(f"{v} + {push} + ({r} - 0.5) * 1.5" for v, push, r in zip(V, (0, .7, 0), (R1, R2, R4)))), f"2.4 + {R2} * 3.2",
      motion={"linear_acceleration": [0, -13, 0], "linear_drag_coefficient": .5}, spin=(f"{R1} * 360", f"540 * ({R2} - 0.5)"))
    # the air tears: the slit springs open, it tears on to both sides, and shreds like paper hang in the air. When it snaps shut, one line of light is left for a blink
    p("ganesha_eye", 1, .6, [f"1.9 * {S}", f"2.0 * {S}"], "ganesha/rip", None, face="lookat_y")
    p("ganesha_halo", 1, .3, [f"0.16 * variable.k", f"1.7 * {S} * (0.4 + 0.6 * variable.k)"], "soft", grad((0, "#FFFFFF", 1), (.5, "#FFF6E2", 1), (1, "#D9A23B", 0)), face="lookat_y", curves=FADE)
    p("ganesha_shred", 8, f"0.8 + {R1} * 0.9", [f"(0.09 + 0.13 * {R3}) * variable.k", f"(0.07 + 0.09 * {R3}) * variable.k * {FLUTTER}"], "flake", grad((0, "#FFFFFF", 1), (.55, "#FFF6E2", 1), (.85, "#D8C9A8", .9), (1, "#6B5A48", 0)),
      box((.25, .9, .25), (f"{R1} - 0.5", f"{R2} * 0.6", f"{R4} - 0.5")), f"1.6 + {R2} * 2.6",
      motion={"linear_acceleration": [SWAY[0], "-1.4", SWAY[1]], "linear_drag_coefficient": 2}, spin=(f"{R3} * 360", f"300 * ({R2} - 0.5)"), curves=FADE, secondary=True)
    # a seal: a thin light that stands over it, and the star when it breaks
    p("ganesha_beacon", 1, 1.6, [f"0.10 + 0.03 * math.sin({AGE} * 500)", "1.5 * variable.k"], "soft", grad((0, "#F2C84B", 0), (.25, "#F2C84B", .85), (.6, "#F2C84B", .7), (1, "#A9751F", 0)), point(offset=(0, .9, 0)), 0, "add",
      "lookat_y", curves={"k": curve([.3, .9, 1, 1, .8])})
    p("ganesha_break", 1, .5, 1.5, "ganesha/shards", None, spin=ANY)
    # as long as the tear stands open, specks of ink come out of it. The creature carries this one itself: never more than seven at once
    p("ganesha_gaze", 1, f"0.7 + {R1} * 0.5", f"(0.03 + 0.04 * {R2}) * variable.k", "flake", grad((0, "#FFF6E2", 1), (.2, "#1E1A1F", 1), (.8, "#0B0A0C", .9), (1, "#0B0A0C", 0)), box((.5, .9, .1), (f"{R1} - 0.5", f"{R2}", f"{R4} - 0.5")), .7,
      motion={"linear_acceleration": [0, .7, 0], "linear_drag_coefficient": .8}, spin=ANY, curves=FADE, trail=(6, 7))

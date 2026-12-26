"""
Particles of the Mimic: dry wood, old cloth, spit and teeth, all in the dull colours of the chest. The one bright thing is the false emerald.
Sent by JJK_BP/scripts/mimic_fx.js.
"""
import math

import numpy as np

from flipbooks import around, clouds, glint, polyline, smooth
from particle_kit import ANY, DUST, GROW, R1, R2, R4, S, STREAM, alpha, box, curve, disc, grad, p, sphere


def chomp(t, u, v, seed):
    """Two crooked rows of teeth. In the third picture they meet, they shake, and they are gone."""
    g = np.random.default_rng(seed)
    gap = np.interp(t, (0, .14, .28, .42, .56, 1), (.5, .26, -.05, .05, -.02, .06))
    heat = np.zeros_like(u)
    for row in (1, -1):
        for i in range(7):
            x = -.78 + i * .26 + (0 if row > 0 else .13) + g.uniform(-.035, .035)
            long, wide, lean = g.uniform(.4, .66) * (1 - .3 * x * x), g.uniform(.11, .145), g.uniform(-.07, .07)
            if abs(x) > .84: continue
            down = (gap + .4 - .2 * x * x - v * row) / long  # 0 at the root, 1 at the tip; the whole mouth is a bow
            half = wide * np.sqrt(np.clip(1 - down, 0, 1)) + 1e-3
            side = (u - x - lean * down) / half
            heat = np.where((down > 0) & (down < 1) & (np.abs(side) < 1), np.maximum(heat, .2 + .62 * (1 - np.abs(side) ** 3) + .16 * (side < .1)), heat)
    if .2 < t < .6:  # the clack
        for side in (1, -1):
            for a in (-.5, 0, .5):
                heat = np.maximum(heat, polyline(u, v, [(side * (.84 - .05 * abs(a)), a * .5), (side * (.9 + .1 * t), a * .8)], [.05 * (1.2 - t), .012]))
    return np.where(clouds(u * 3 + 4, v * 3 + 4, seed + 2) > smooth(.5, 1.05, t) * .74, heat, 0)


def cry(t, u, v, seed):
    """A scream as it is drawn: jagged rings, torn open here and there."""
    r, a = np.hypot(u, v), np.arctan2(v, u)
    heat = np.zeros_like(r)
    for i, late in enumerate((0, .16, .32)):
        k = (t - late) / (1 - late)
        if k < 0: continue
        zigzag = np.abs((a / (2 * math.pi) * (15 + 2 * i) + .37 * i) % 1 - .5) * 2 - .5
        line = .14 + .72 * (1 - (1 - k) ** 1.7) + zigzag * (.1 + .1 * k)
        torn = 1.2 * smooth(.6, .76, around(a, 9, seed + i))
        heat = np.maximum(heat, (1.1 - np.abs(r - line) / (.062 * (1.1 - .55 * k))) * (1 - .22 * i) - torn - .35 * smooth(.55, 1, k))
    return heat


def sliver(t, u, v, seed):
    """A splinter that turns over as it flies: a light side, a dark side, and the grain."""
    g = np.random.default_rng(seed)
    a = 2 * math.pi * t * 7 / 8 + g.uniform(0, 6)
    x, y = u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a)
    flat = .5 + .5 * abs(math.cos(a * 1.5))
    knots = [(at, g.uniform(-.1, .1)) for at in (-.9, -.3, .25, .9)]
    body = polyline(x, y, knots, [.03, .26 * flat, .2 * flat, .02])
    return np.where(body <= 0, 0, np.where(body < .18, .12, .35 + .3 * (y > .01) + .3 * (np.sin(x * 10 + seed) > .55)))


def rag(t, u, v, seed):
    """A strip of the robe, frayed at both ends. It twists as it falls and shows its dark side."""
    turn = 2 * math.pi * t * 7 / 8
    x, twist = u - .24 * np.sin(v * 2.4 + turn), np.cos(turn / 2 + v * .9)
    fray = .84 - .2 * (np.sin(x * 21 + seed) > .1) - .1 * (np.sin(x * 9 + 1) > 0) - np.abs(v)
    inside = np.minimum(.4 * (.3 + .7 * np.abs(twist)) - np.abs(x), fray)
    return np.where(inside <= 0, 0, np.where(inside < .07, .12, np.where(twist > 0, .56 + .2 * np.sin(v * 5 + turn * 2), .25)))


def drool(t, u, v, seed):
    """A string of spit: it stretches, thins out, and is three beads. The heavy one leads."""
    thin = .15 * (1 - smooth(.3, .75, t))
    heat = np.where(np.abs(v) < .7, .8 - np.abs(u + .05 * np.sin(v * 5 + seed)) / (thin + 1e-3) * .8, 0) if thin > .01 else np.zeros_like(u)
    for y, big in ((.58, .34), (.02, .2), (-.5, .26)):
        big *= 1 - .3 * t
        bead = 1 - np.hypot(u, (v - y) / 1.2) / big
        shine = np.hypot(u + big * .3, v - y - big * .35) < big * .28
        heat = np.maximum(heat, np.where(bead > 0, .1 + bead * .8 + shine * .6, 0))
    return heat


PALETTES = {"mimic_bone": [(.1, "#2B2719", .9), (.32, "#8E8663", 1), (.5, "#D6CCA4", 1), (.78, "#F6F0D6", 1)],
            "mimic_wood": [(.1, "#1D1A13", 1), (.3, "#3F3829", 1), (.6, "#6B5F48", 1), (.9, "#A09370", 1)],
            "mimic_cloth": [(.1, "#1F1915", 1), (.2, "#4B3D32", 1), (.42, "#6A5847", 1), (.68, "#8A7560", 1)],
            "mimic_spit": [(.08, "#4A5238", .5), (.3, "#98A277", .75), (.62, "#CDD6AE", .9), (.98, "#F6F9E4", 1)]}
SHEETS = {"mimic": [("chomp", chomp, "mimic_bone", 611, 64), ("cry", cry, "mimic_bone", 617, 64), ("sliver_a", sliver, "mimic_wood", 631, 32), ("sliver_b", sliver, "mimic_wood", 641, 32),
                    ("rag", rag, "mimic_cloth", 643, 32), ("drool", drool, "mimic_spit", 647, 32), ("glint", glint, "acid", 0, 32)]}


def build():
    p("mimic_chomp", 1, .42, f"0.74 * {S}", "mimic/chomp")
    p("mimic_cry", 1, .5, f"0.95 * {S}", "mimic/cry", alpha(1, 1, .9, .5))
    p("mimic_splinter", 8, f"0.45 + {R1} * 0.4", f"{S} * (0.08 + {R2} * 0.07)", "mimic/sliver_a", None, sphere(.18, "outwards"), f"{S} * (2.2 + {R4} * 2.6)", fps=14, loop=True, pick=2, lit=True,
      motion={"linear_acceleration": [0, -11, 0], "linear_drag_coefficient": 1.2})
    p("mimic_spit", 6, f"0.35 + {R1} * 0.35", [f"{S} * (0.04 + {R2} * 0.03)", f"{S} * (0.09 + {R2} * 0.07)"], "mimic/drool", None, sphere(.12, "outwards"), f"{S} * (1.6 + {R4} * 2.2)",
      motion={"linear_acceleration": [0, -9, 0], "linear_drag_coefficient": .8}, **STREAM)
    p("mimic_rag", 10, f"1.0 + {R1} * 0.7", f"{S} * (0.11 + {R2} * 0.1)", "mimic/rag", alpha(1, 1, 1, .9, 0), box([.2, .55, .2], "outwards"), f"1.5 + {R4} * 2.5", fps=9, loop=True, lit=True,
      motion={"linear_acceleration": [0, -4.5, 0], "linear_drag_coefficient": 2.4})
    p("mimic_glint", 1, .45, f"0.36 * {S}", "mimic/glint")
    p("mimic_breath", 3, f"0.9 + {R1} * 0.4", f"(0.1 + 0.16 * variable.k) * {S}", "soft/puff", grad((0, "#AEB59A", 0), (.25, "#AEB59A", .45), (1, "#8F957F", 0)), box([.4, .02, .4]), .12, curves=GROW,
      spin=ANY, lit=True, motion={"linear_acceleration": [0, .3, 0]})
    p("mimic_puff", 8, f"0.55 + {R4} * 0.5", f"{S} * (0.24 + {R2} * 0.2)", "soft/puff", DUST + ["variable.a"], disc(f"0.5 * {S}", surface=True), f"{S} * (1.4 + {R1} * 1.8)", lit=True,
      curves={"a": curve([.85, .7, .4, 0])}, motion={"linear_acceleration": [0, .5, 0], "linear_drag_coefficient": 3.2})

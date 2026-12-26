"""
Particles of the Lurker: stones that hop off its back, scraps of moss, and the marks of its call.
Sent by JJK_BP/scripts/lurker_fx.js.
"""
import math

import numpy as np

from flipbooks import polyline, smooth
from particle_kit import R1, R2, R4, S, TINT, alpha, disc, p, sphere


def pebble(t, u, v, seed):
    """A stone that rolls over: every edge of it has its own light."""
    g = np.random.default_rng(seed)
    turn, light = 2 * math.pi * t * 7 / 8, 2.2
    sides = [(k * math.pi / 3 + g.uniform(-.3, .3) + turn, g.uniform(.44, .74)) for k in range(6)]
    depth = np.stack([d - (u * math.cos(a) + v * math.sin(a)) for a, d in sides])
    inside, facet = depth.min(0), np.choose(depth.argmin(0), [.5 + .34 * math.cos(a - light) for a, _ in sides])
    return np.where(inside <= 0, 0, np.where(inside < .09, .14, np.where(inside > .34, .62, facet)))


def tuft(t, u, v, seed):
    """A scrap of moss: a few threads that hang together and tumble."""
    g = np.random.default_rng(seed)
    a = 2 * math.pi * t * 7 / 8
    x, y = u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a)
    heat = np.zeros_like(u)
    for k in range(7):
        b, long = k * 2 * math.pi / 7 + g.uniform(-.4, .4), g.uniform(.42, .86)
        bow = b + g.uniform(-.7, .7)
        thread = polyline(x, y, [(0, 0), (.5 * long * math.cos(b), .5 * long * math.sin(b)), (long * math.cos(bow), long * math.sin(bow))], [.17, .12, .03])
        heat = np.maximum(heat, np.where(thread > 0, .14 + (.26 + .09 * (k % 4)) * (thread > .3) + .22 * (thread > .7), 0))
    return heat


def rattle(t, u, v, seed):
    """Short strokes that jump off it all round, every second one a beat behind: something here is shaking."""
    g = np.random.default_rng(seed)
    heat = np.zeros_like(u)
    for k in range(11):
        late = t - .16 * (k % 2)
        if late < 0: continue
        a = math.pi * (-.12 + 1.24 * k / 10) + g.uniform(-.06, .06) + .05 * (-1) ** round(t * 7)
        near = .34 + .42 * (1 - (1 - late) ** 2)
        far = near + (.15 + .14 * (k % 3 == 1)) * (1 - .7 * late)
        stroke = polyline(u, v, [(near * math.cos(a), near * math.sin(a) - .16), (far * math.cos(a), far * math.sin(a) - .16)], [.1 * (1.15 - late), .035])
        heat = np.maximum(heat, stroke * (1.05 - .5 * smooth(.45, 1, late)))
    return heat


PALETTES = {"lurker_stone": [(.1, "#3C3C3C", 1), (.3, "#7C7C7C", 1), (.6, "#C4C4C4", 1), (.85, "#FFFFFF", 1)],
            "lurker_moss": [(.1, "#232A17", 1), (.34, "#4B5240", 1), (.52, "#6C7A3E", 1), (.72, "#95A653", 1)],
            "lurker_call": [(.1, "#46541C", .7), (.35, "#92B436", 1), (.7, "#C8F04A", 1), (1, "#F1FFC4", 1)]}
SHEETS = {"lurker": [("pebble_a", pebble, "lurker_stone", 701, 32), ("pebble_b", pebble, "lurker_stone", 709, 32), ("moss", tuft, "lurker_moss", 719, 32), ("rattle", rattle, "lurker_call", 727, 64)]}


def build():
    p("lurker_crumb", "math.round(7 * (variable.share ?? 1) * (variable.amt ?? 1))", f"0.4 + {R1} * 0.35", f"0.035 + {R2} * 0.05", "lurker/pebble_a", TINT + ["1"],
      disc(f"0.5 * {S}", way=[f"({R1} - 0.5) * 1.3", "1", f"({R2} - 0.5) * 1.3"]), f"{S} * (1.7 + {R4} * 1.6)", fps=14, loop=True, pick=2, lit=True,
      motion={"linear_acceleration": [0, -11, 0], "linear_drag_coefficient": .6})
    p("lurker_moss", 7, f"0.8 + {R1} * 0.7", f"{S} * (0.05 + {R2} * 0.06)", "lurker/moss", alpha(1, 1, 1, .9, 0), sphere(f"0.3 * {S}", "outwards"), f"{S} * (0.9 + {R4} * 1.5)", fps=9, loop=True, lit=True,
      motion={"linear_acceleration": [0, -2.6, 0], "linear_drag_coefficient": 2.6})
    p("lurker_call", 1, .34, .85, "lurker/rattle")

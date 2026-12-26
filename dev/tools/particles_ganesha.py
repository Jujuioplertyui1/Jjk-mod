"""
Ganesha: stone, dust and very little light. The dust itself is the shared one in the colour of the ground (breakGround in fx_kit.js).
Here is what only this curse has: the ring of its bell, the rope, cracks in the ground, pieces of the idol, and the light of its eye.
"""
import numpy as np

from flipbooks import around, cracks, flare, shards, smooth
from particle_kit import AGE, ALONG, ANY, FACING, FADE, FLAT, R1, R2, R3, R4, S, T, V, alpha, box, curve, grad, p, point, sphere

EDGE = .88  # where the front of the ring lies inside its picture


def toll(t, u, v, seed):
    """The bell's ring on the ground: a hard bright front, that is where it hurts, and dust that hangs behind it."""
    r, a = np.hypot(u, v), np.arctan2(v, u)
    step = seed + round(t * 3) * 7
    front = 1.15 - np.abs(r - EDGE + .012 * (around(a, 31, step) - .5)) / .03
    wake = smooth(.52, EDGE, r) ** 2 * (r < EDGE) * (.2 + .5 * around(a, 41, step + 1) * around(a, 13, seed + 5) ** .5)
    return np.maximum(front, wake)


def halo(t, u, v, seed):
    """Light that leaves the eye as a ring of short strokes, opening like fingers."""
    r, a = np.hypot(u, v), np.arctan2(v, u)
    far = .2 + .68 * (1 - (1 - t) ** 2)
    turn = a * 9 / np.pi + seed * .1
    finger = np.abs((turn % 2) - 1)
    length = .2 * (1 - .75 * t) + .05
    return np.where(finger < .62 - .3 * t, 1.25 - np.abs(r - far) / length - finger * .7 - .25 * t, 0)


def rope(t, u, v, seed):
    """Twisted strands. Both ends lie in the middle, so that pieces join."""
    off = v - .2 * np.sin(np.pi * u) * np.cos(2 * np.pi * t)
    strand = (u * 7 + off * 2.2) % 1
    return np.where(np.abs(off) < .5, .3 + .5 * (strand > .34) + .2 * (strand > .74), 0)


PALETTES = {"ganesha_light": [(.10, "#2A3410", .5), (.24, "#6F8F1E", .85), (.44, "#C8F04A", 1), (.80, "#F6FFD0", 1)],
            "ganesha_toll": [(.08, "#4B5240", .3), (.2, "#6E7850", .5), (.36, "#9DBF35", .8), (.55, "#C8F04A", 1), (.95, "#F6FFD0", 1)],
            "ganesha_crack": [(.12, "#23271B", .75), (.4, "#12150D", .95)],
            "ganesha_rope": [(.2, "#3B3828", 1), (.6, "#7A7153", 1), (.95, "#A89D76", 1)]}
SHEETS = {"ganesha": [("toll", toll, "ganesha_toll", 611, 128), ("crack", cracks, "ganesha_crack", 617, 128),
                      ("flare", flare, "ganesha_light", 619, 64), ("halo", halo, "ganesha_light", 631, 64), ("shards", shards, "ganesha_light", 641, 64),
                      ("rope", rope, "ganesha_rope", 643, 16)]}


def build():
    # the ring runs at one speed, as the script does: its size follows its age and nothing else
    p("ganesha_ring", 1, "variable.life ?? 0.9", f"(variable.s ?? 9) * {T} / {EDGE}", "ganesha/toll", alpha(1, 1, 1, 1, .9), fps=9, loop=True, **FLAT)
    p("ganesha_crack", 1, 2.6, f"1.15 * {S} * variable.k", "ganesha/crack", alpha(1, 1, 1, .85, .5, 0), spin=ANY, curves={"k": curve([.45, .92, 1, 1, 1, 1, 1, 1, 1, 1])}, fps=14, **FLAT)
    p("ganesha_rope", 1, .13, ["variable.s ?? 1", .1], "ganesha/rope", alpha(1, 1), fps=12, loop=True, lit=True, **ALONG)
    # pieces of the idol: they fly, turn, and fall
    p("ganesha_slab", 7, f"0.7 + {R4} * 0.5", [f"0.07 + {R3} * 0.12", f"0.05 + {R1} * 0.08"], "square", grad((0, "#6B7359", 1), (.75, "#4B5240", 1), (1, "#33382B", 0)),
      sphere(.5, tuple(f"{v} + {push} + ({r} - 0.5) * 1.5" for v, push, r in zip(V, (0, .7, 0), (R1, R2, R4)))), f"2.4 + {R2} * 3.2", lit=True,
      motion={"linear_acceleration": [0, -13, 0], "linear_drag_coefficient": .5}, spin=(f"{R1} * 360", f"540 * ({R2} - 0.5)"))
    # the eye opens: one flash, one ring of light across its look, and shreds that hang in the air
    p("ganesha_eye", 1, .75, "2.6 * variable.k", "ganesha/flare", alpha(1, 1, .9, 0), curves={"k": curve([.25, 1, .92, .8, .55])})
    p("ganesha_halo", 1, .85, "3.4 * variable.k", "ganesha/halo", alpha(1, 1, .8, 0), curves={"k": curve([.5, .85, 1, 1])}, **FACING)
    p("ganesha_shred", 8, f"0.7 + {R1} * 0.7", f"(0.03 + 0.05 * {R3}) * variable.k", "flake", grad((0, "#F6FFD0", 1), (.3, "#C8F04A", 1), (1, "#4B5240", 0)), sphere(.3, "outwards"), f"1.5 + {R2} * 2.5", "add",
      motion={"linear_acceleration": [f"0.8 * math.sin({AGE} * 260 + {R1} * 360)", "0.5", f"0.8 * math.cos({AGE} * 230 + {R4} * 360)"], "linear_drag_coefficient": 2.2}, spin=ANY, curves=FADE, secondary=True)
    # a seal: a thin light that stands over it, and the star when it breaks
    p("ganesha_beacon", 1, 1.6, [f"0.10 + 0.03 * math.sin({AGE} * 500)", "1.5 * variable.k"], "soft", grad((0, "#C8F04A", 0), (.25, "#C8F04A", .85), (.6, "#C8F04A", .7), (1, "#6F8F1E", 0)), point(offset=(0, .9, 0)), 0, "add",
      "lookat_y", curves={"k": curve([.3, .9, 1, 1, .8])})
    p("ganesha_break", 1, .5, 1.5, "ganesha/shards", None, spin=ANY)
    # while the eye is open it weeps light. The creature carries this one itself: never more than seven at once
    p("ganesha_gaze", 1, f"0.6 + {R1} * 0.5", f"(0.035 + 0.035 * {R2}) * variable.k", "soft", grad((0, "#F6FFD0", 1), (.4, "#C8F04A", .9), (1, "#6F8F1E", 0)), box((.12, .05, .05), (0, -1, 0)), .25, "add",
      motion={"linear_acceleration": [0, -1.1, 0], "linear_drag_coefficient": 1}, curves=FADE, trail=(6, 7))

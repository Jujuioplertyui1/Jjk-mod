"""
The one sign every curse shares: where a blow will land. A sickly ring on the ground, and a stroke that grows inside it.
When the two meet, it hits. A path is lined with sparks that run the way the blow will come. Sent by warnRing and warnLane in fx_kit.js.
"""
import math

import numpy as np

from flipbooks import around, smooth
from particle_kit import FLAT, R1, R2, R3, T, alpha, curve, grad, p

EDGE = .86  # where the line runs inside its picture


def ring(t, u, v, seed):
    """Scratched into the ground by hand: it parts here and there, and it never holds quite still."""
    r, a = np.hypot(u, v), np.arctan2(v, u)
    step = seed + round(t * 7) % 4 * 11
    middle = EDGE + .018 * (around(a, 9, step) - .5)
    wide = .034 + .05 * around(a, 14, step + 1)
    return 1.12 - np.abs(r - middle) / wide - 1.1 * smooth(.68, .8, around(a, 11, seed + 5))


def stroke(t, u, v, seed):
    """The stroke that grows: ragged on the outside, fading towards the middle."""
    r, a = np.hypot(u, v), np.arctan2(v, u)
    ragged = EDGE + .05 * (around(a, 17, seed + round(t * 7)) - .5)
    rim = 1.05 - np.abs(r - ragged) / .07
    haze = smooth(.3, EDGE, r) * .3 * (r < ragged) * (.6 + .4 * around(a, 23, seed + 3))
    return np.maximum(rim, haze)


PALETTES = {"warn": [(.12, "#1A2309", .55), (.26, "#6F8F1E", .8), (.45, "#C8F04A", 1), (.86, "#F6FFD0", 1)],
            "warn_soft": [(.10, "#C8F04A", .1), (.2, "#C8F04A", .2), (.42, "#9DBF35", .55), (.62, "#C8F04A", .9)]}
SHEETS = {"warn": [("ring", ring, "warn", 401, 64), ("stroke", stroke, "warn_soft", 409, 64)]}


def build():
    life, s = "variable.life ?? 1", f"((variable.s ?? 2) / {EDGE})"
    p("warn_ring", 1, life, s, "warn/ring", alpha(.2, 1, 1, 1, 1, 1, 1, 1, .7), fps=9, loop=True, **FLAT)
    p("warn_stroke", 1, life, f"{s} * variable.k", "warn/stroke", alpha(.5, .8, 1, 1, 1), fps=12, loop=True, curves={"k": curve([.05, .3, .52, .72, .88, 1, 1])}, **FLAT)
    p("warn_shade", 1, life, f"(variable.s ?? 2) * 1.25", "glow", grad((0, "#0E1208", 0), (.35, "#0E1208", .4), (1, "#0E1208", .75)), **FLAT)
    # two rows of sparks along the edges of a path; a brighter wave runs down it, again and again
    side = f"((math.round({R2}) * 2 - 1) * (variable.w ?? 1) + ({R3} - 0.5) * 0.16)"
    along = f"({R1} * (variable.l ?? 3))"
    share = f"((variable.from ?? 0) + {R1} * ((variable.to ?? 1) - (variable.from ?? 0)))"
    wave = f"math.pow(1 - math.mod({T} * 2.4 + 1 - {share}, 1), 3)"
    p("warn_lane", "math.round(4 + 4 * (variable.amt ?? 1))", life, f"0.07 + 0.06 * {wave}", "square", ["0.78", "0.94", "0.29", f"0.4 + 0.6 * {wave}"],
      path=[f"(variable.dx ?? 0) * {along} - (variable.dz ?? 1) * {side}", f"0.05 + 0.22 * {wave}", f"(variable.dz ?? 1) * {along} + (variable.dx ?? 0) * {side}"])

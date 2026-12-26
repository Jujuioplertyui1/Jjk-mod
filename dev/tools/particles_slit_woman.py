"""What the Slit-Mouthed Woman leaves in the air: wet strands of hair, thin pale cuts, flecks of rust. Small and sharp; only her mouth glows."""
import numpy as np

from flipbooks import around, smooth
from particle_kit import ALONG, FACING, GROW, POP, R1, R2, R3, S, STREAM, T, V, alpha, box, grad, p, point, sphere


def strand(t, u, v, seed):
    """One lock of wet hair, lying along its picture: it curls more and more and thins out from the ends."""
    bend = .38 * np.sin(u * 2.9 + seed + t * 3.4) * (1 - .3 * u) + .1 * np.sin(u * 6.5 + seed * 2 - t * 5)
    thin = np.sqrt(np.clip(1 - (u / (.98 - .3 * t)) ** 2, 0, 1))
    lock = 1.05 - np.abs(v - bend) / (.03 + .24 * thin * (1 - .5 * t))
    light = .45 * (np.abs(u + .35 - .7 * t) < .2) * (np.abs(v - bend) < .1)
    return np.where(thin > .05, lock + light, 0)


def line(t, u, v, seed):
    """A cut in the air: there at once, and it closes from where it began."""
    front, back, x = min(1, .25 + t * 4), max(0, (t - .3) / .7), (u + 1) / 2
    wide = np.sin(np.pi * np.clip((x - back) / max(1e-3, front - back), 0, 1)) ** .6 * (.8 - .45 * t)
    return np.where((x > back) & (x < front), 1.12 - np.abs(v) / (wide + .02), 0)


def cry(t, u, v, seed):
    """A scream, seen by the one it is meant for: a torn ring that flies apart."""
    r, a = np.hypot(u, v), np.arctan2(v, u)
    edge = .28 + .6 * t ** .6 + .08 * (around(a, 19, seed + round(t * 7)) - .5)
    return 1.1 - np.abs(r - edge) / (.02 + .13 * (1 - .8 * t)) - 1.2 * t * smooth(.5, .72, around(a, 13, seed + 3))


PALETTES = {"hair": [(.08, "#15101A", .75), (.4, "#2B2033", 1), (.72, "#3A2C45", 1), (.98, "#75637F", 1)],
            "cut": [(.08, "#A39A78", .45), (.34, "#DCD4B0", .9), (.62, "#FBF8E8", 1)],
            "cry": [(.10, "#2A2F17", .45), (.34, "#7D9A2B", .9), (.62, "#C8F04A", 1), (.9, "#EDFFB4", 1)]}
SHEETS = {"slit_woman": [("strand", strand, "hair", 3, 32), ("line", line, "cut", 7, 16), ("cry", cry, "cry", 11, 64)]}
HAIR = "slit_woman/strand"


def build():
    # hair that sinks as if through water; hair that flies apart; hair that comes back together
    p("slit_woman_strand", 7, f"1.1 + {R1} * 0.8", [f"0.3 + {R2} * 0.2", f"0.1 + {R3} * 0.05"], HAIR, alpha(0, 1, 1, .8, 0), box((.4, .9, .4), ("math.random(-1, 1)", "0.3", "math.random(-1, 1)")), f"0.25 + {R2} * 0.4",
      motion={"linear_acceleration": [0, "-0.7", 0], "linear_drag_coefficient": 1.1}, spin=("math.random(55, 125)", "math.random(-45, 45)"))
    p("slit_woman_apart", 13, f"0.4 + {R1} * 0.35", [f"(0.34 + {R2} * 0.26) * {S}", f"0.09 * {S}"], HAIR, alpha(1, 1, .9, 0), sphere(.3, "outwards", False), f"3.4 + {R3} * 3.2",
      motion={"linear_acceleration": [0, 1.5, 0], "linear_drag_coefficient": 5}, **STREAM)
    p("slit_woman_gather", 11, f"0.26 + {R1} * 0.12", [f"0.3 + {R2} * 0.2", "0.08"], HAIR, alpha(0, 1, 1, .4), sphere(1.2, "inwards"), f"2.8 + {R3} * 1.4", **STREAM)
    # steel: the line it draws, what jumps off it, what falls off it
    p("slit_woman_cut", 1, "0.22", [f"0.5 * {S}", f"0.05 + 0.012 * {S}"], "slit_woman/line", None, **ALONG)
    p("slit_woman_spark", 6, f"0.12 + {R1} * 0.14", [f"0.07 + {R2} * 0.09", "0.02"], "streak", grad((0, "#FBF8E8", 1), (.6, "#DCD4B0", .9), (1, "#A39A78", 0)), sphere(.05, "outwards"), f"4 + {R3} * 5",
      motion={"linear_acceleration": [0, -9, 0], "linear_drag_coefficient": 4}, **STREAM)
    p("slit_woman_rust", 7, f"0.45 + {R1} * 0.5", f"0.02 + {R2} * 0.028", "flake", grad((0, "#AA9082", 1), (.6, "#715750", 1), (1, "#3A2C2B", 0)), sphere(.2, "outwards", False), f"0.8 + {R3} * 1.8",
      motion={"linear_acceleration": [0, -8, 0], "linear_drag_coefficient": 1}, spin=("math.random(0, 360)", "math.random(-500, 500)"), lit=True)
    # her mouth
    p("slit_woman_breath", 3, f"0.9 + {R1} * 0.6", f"0.07 + 0.2 * {T}", "soft", grad((0, "#C3C0BB", 0), (.2, "#C3C0BB", .32), (1, "#C3C0BB", 0)), point(V), f"0.25 + {R2} * 0.3", secondary=True,
      motion={"linear_acceleration": [0, .25, 0], "linear_drag_coefficient": 1})
    p("slit_woman_cry", 3, f"0.3 + {R1} * 0.16", f"(0.35 + 1.1 * variable.k) * {S}", "slit_woman/cry", alpha(1, 1, .6, 0), point(V), f"4 + {R2} * 5", curves=GROW, **FACING)
    p("slit_woman_glare", 1, "0.6", f"0.85 * {S} * variable.k", "glow", grad((0, "#C8F04A", .6), (.3, "#C8F04A", .45), (1, "#7D9A2B", 0)), curves=POP)
    # what is left of something sweet
    p("slit_woman_crumb", 7, f"0.4 + {R1} * 0.4", f"0.016 + {R2} * 0.02", "square", grad((0, "#F1EEE4", 1), (.7, "#DCD4B0", 1), (1, "#C4BB95", 0)), sphere(.1, "outwards"), f"0.5 + {R3} * 0.9",
      motion={"linear_acceleration": [0, -4.5, 0], "linear_drag_coefficient": 1}, lit=True)

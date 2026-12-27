"""What the Slit-Mouthed Woman leaves in the air: black hairs, scraps of bandage, cuts as thin as steel with a dark red thread behind them, and the pale seam
of her Simple Domain on the ground. Small and sharp; nothing here is a lamp."""
import numpy as np

from flipbooks import around, smooth
from particle_kit import ALONG, FACING, FLAT, GROW, R1, R2, R3, S, STREAM, T, V, alpha, box, grad, p, point, sphere


def strand(t, u, v, seed):
    """A few long hairs side by side, lying along their picture: they curl more and more and thin out from the ends."""
    x = np.full_like(u, -1.)
    for i, (off, long) in enumerate(((-.16, .96), (0, .8), (.17, .9))):
        bend = off + .34 * np.sin(u * 2.7 + seed + t * 3.2 + .4 * i) * (1 - .3 * u) + .08 * np.sin(u * 6 + seed * 2 - t * 5 + i)
        x = np.maximum(x, np.where(np.abs(u) < long * (1 - .35 * t), 1.06 - np.abs(v - bend) / .075, -1))
    return x + .3 * (np.abs(u + .4 - .8 * t) < .22) * (x > 0)


def scrap(t, u, v, seed):
    """A torn strip of bandage that turns over while it falls: frayed at both ends, a fold of light across."""
    turn = np.cos(2 * np.pi * (t + .13 * seed))
    wide = .06 + .24 * abs(turn)
    ends = .86 - .16 * (around(v * 3, 7, seed) > .5) - .1 * (np.round(v * 9) % 2)
    bend = .16 * np.sin(u * 2.4 + 2 * np.pi * t)
    return np.where((np.abs(u) < ends) & (np.abs(v - bend) < wide), .62 + .3 * turn - .35 * (np.abs(v - bend) > wide - .1) + .12 * np.sin(u * 14), 0)


def line(t, u, v, seed):
    """A cut in the air: there at once, as thin as an edge, and it closes from where it began."""
    front, back, x = min(1, .3 + t * 5), max(0, (t - .3) / .7), (u + 1) / 2
    wide = np.sin(np.pi * np.clip((x - back) / max(1e-3, front - back), 0, 1)) ** .6 * (.62 - .4 * t)
    return np.where((x > back) & (x < front), 1.15 - np.abs(v) / (wide + .02), 0)


def thread(t, u, v, seed):
    """What the cut leaves behind: a thread that sags, comes apart and is gone."""
    sag = .5 * t ** 1.5 * (1 - u ** 2) + .1 * np.sin(u * 9 + seed) * t - .1
    gaps = smooth(.35 + .5 * (1 - t), .5 + .5 * (1 - t), around(u * 5, 9, seed + 2))
    return np.where(np.abs(u) < .98 - .2 * t, 1.05 - np.abs(v - sag) / .17 - 1.6 * t * gaps, 0)


def cry(t, u, v, seed):
    """A scream, seen by the one it is meant for: a torn ring that flies apart."""
    r, a = np.hypot(u, v), np.arctan2(v, u)
    edge = .28 + .6 * t ** .6 + .08 * (around(a, 19, seed + round(t * 7)) - .5)
    return 1.1 - np.abs(r - edge) / (.02 + .13 * (1 - .8 * t)) - 1.2 * t * smooth(.5, .72, around(a, 13, seed + 3))


def seam(t, u, v, seed):
    """Her Simple Domain: a ring sewn into the ground. The stitches walk round very slowly; within them nobody can hurt anybody."""
    r, a = np.hypot(u, v), np.arctan2(v, u)
    stitch = np.cos(22 * a - 2 * np.pi * t)
    out = np.where(stitch > -.25, 1.05 - np.abs(r - .93) / .045, 0)
    return np.maximum(out, .42 - np.abs(r - .83) / .05)


PALETTES = {"hair": [(.08, "#08080C", .8), (.45, "#17171F", 1), (.8, "#303A51", 1), (1.2, "#546890", 1)],
            "bandage": [(.08, "#9C9080", 1), (.4, "#DAD1C0", 1), (.7, "#EFE9DC", 1), (.95, "#FBF8F0", 1)],
            "steel": [(.08, "#74808C", .5), (.34, "#B9C2CC", .95), (.66, "#F6F9FB", 1)],
            "thread": [(.08, "#430D16", .6), (.4, "#7A1C28", 1), (.85, "#9A2632", 1)],
            "cry": [(.10, "#430D16", .5), (.34, "#7A1C28", .85), (.58, "#DAD1C0", 1), (.9, "#FBF8F0", 1)],
            "seam": [(.08, "#BFB4A2", .3), (.36, "#DAD1C0", .5), (.7, "#FBF8F0", .85)]}
SHEETS = {"slit_woman": [("strand", strand, "hair", 3, 32), ("scrap", scrap, "bandage", 2, 32), ("line", line, "steel", 7, 16), ("thread", thread, "thread", 5, 16), ("cry", cry, "cry", 11, 64), ("seam", seam, "seam", 1, 64)]}
HAIR, SCRAP = "slit_woman/strand", "slit_woman/scrap"


def build():
    # hair that sinks slowly; hair that flies apart; hair that comes back together
    p("slit_woman_strand", 6, f"1.1 + {R1} * 0.8", f"(0.16 + {R2} * 0.12) * {S}", HAIR, alpha(0, 1, 1, .8, 0), box((.35, .8, .35), ("math.random(-1, 1)", "0.3", "math.random(-1, 1)")), f"0.2 + {R2} * 0.35",
      motion={"linear_acceleration": [0, "-0.9", 0], "linear_drag_coefficient": 1.1}, spin=("math.random(40, 140)", "math.random(-50, 50)"))
    p("slit_woman_apart", 11, f"0.4 + {R1} * 0.35", f"(0.22 + {R2} * 0.18) * {S}", HAIR, alpha(1, 1, .9, 0), box((.12, 1, .12), ("math.random(-1, 1)", "math.random(-0.3, 0.6)", "math.random(-1, 1)")), f"2.6 + {R3} * 2.6",
      motion={"linear_acceleration": [0, -1.5, 0], "linear_drag_coefficient": 5}, **STREAM)
    p("slit_woman_gather", 10, f"0.26 + {R1} * 0.12", f"0.2 + {R2} * 0.14", HAIR, alpha(0, 1, 1, .4), sphere(1.2, "inwards"), f"2.8 + {R3} * 1.4", **STREAM)
    # torn bandage, and the paper she folds herself into
    p("slit_woman_scrap", 6, f"0.8 + {R1} * 0.7", f"(0.07 + {R2} * 0.05) * {S}", SCRAP, alpha(1, 1, 1, 0), sphere(.16, "outwards", False), f"0.9 + {R3} * 1.5",
      motion={"linear_acceleration": [f"0.6 * math.sin({T} * 700 + {R2} * 360)", -2.6, 0], "linear_drag_coefficient": 2.2}, spin=("math.random(0, 360)", "math.random(-160, 160)"), fps=11, loop=True, lit=True)
    # steel: the line it draws, the thread that stays, what jumps off the edge
    p("slit_woman_cut", 1, "0.2", [f"0.5 * {S}", f"0.045 + 0.01 * {S}"], "slit_woman/line", None, **ALONG)
    p("slit_woman_thread", 1, "0.85", [f"0.49 * {S}", f"0.06 + 0.02 * {S}"], "slit_woman/thread", alpha(0, 1, 1, .8, 0), **ALONG)
    p("slit_woman_spark", 6, f"0.12 + {R1} * 0.14", [f"0.07 + {R2} * 0.09", "0.018"], "streak", grad((0, "#F6F9FB", 1), (.6, "#B9C2CC", .9), (1, "#74808C", 0)), sphere(.05, "outwards"), f"4 + {R3} * 5",
      motion={"linear_acceleration": [0, -9, 0], "linear_drag_coefficient": 4}, **STREAM)
    # her mouth
    p("slit_woman_breath", 3, f"0.9 + {R1} * 0.6", f"0.07 + 0.2 * {T}", "soft", grad((0, "#DAD6CE", 0), (.2, "#DAD6CE", .3), (1, "#DAD6CE", 0)), point(V), f"0.25 + {R2} * 0.3", secondary=True,
      motion={"linear_acceleration": [0, .25, 0], "linear_drag_coefficient": 1})
    p("slit_woman_cry", 3, f"0.3 + {R1} * 0.16", f"(0.35 + 1.1 * variable.k) * {S}", "slit_woman/cry", alpha(1, 1, .6, 0), point(V), f"4 + {R2} * 5", curves=GROW, **FACING)
    # the question: a quiet ring round the two of them, for as long as it stands
    p("slit_woman_seam", 1, "2", S, "slit_woman/seam", alpha(0, .5, .5, .5, 0), fps=5.3333, loop=True, **FLAT)
    # what is left of something sweet
    p("slit_woman_crumb", 7, f"0.4 + {R1} * 0.4", f"0.016 + {R2} * 0.02", "square", grad((0, "#FBF8F0", 1), (.7, "#E9D9CC", 1), (1, "#C8AAA0", 0)), sphere(.1, "outwards"), f"0.5 + {R3} * 0.9",
      motion={"linear_acceleration": [0, -4.5, 0], "linear_drag_coefficient": 1}, lit=True)

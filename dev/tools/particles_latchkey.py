"""The Latchkey: smoke from a bent chimney, dust between old boards, the shadow of a hand, a bell nobody rang. How it works is written in particle_kit.py."""
import numpy as np

from flipbooks import around, noise, smooth, wisp
from particle_kit import ANY, FLAT, R1, R2, R3, R4, S, STREAM, T, V, alpha, box, curve, disc, grad, p, point, sphere


def bone(u, v, a, b, wide):
    """How deep inside a finger from a to b, 1 on its middle line and 0 at its skin."""
    along = np.clip(((u - a[0]) * (b[0] - a[0]) + (v - a[1]) * (b[1] - a[1])) / ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2), 0, 1)
    return 1 - np.hypot(u - a[0] - along * (b[0] - a[0]), v - a[1] - along * (b[1] - a[1])) / wide


def board(t, u, v, seed):
    """Eight pieces of broken board, one in every frame: grain along it, and ends that were never sawn."""
    r = np.random.default_rng(seed + round(t * 7) * 13)
    wide, long, lean = r.uniform(.16, .34), r.uniform(.55, .82), r.uniform(-.22, .22)
    y = v + lean * u
    ends = long - .3 * noise(y * 9 + 20, u * 0 + 3 + (u > 0) * 5, seed + round(t * 7)) + .15 * lean * np.sign(u) * y / wide
    grain = noise(u * 2 + 9, y * 11 + 9, seed + 40 + round(t * 7))
    light = .5 + .28 * grain - .5 * (y / wide) * .4 + .16 * (np.abs(u) > ends - .1)
    return light * (np.abs(y) < wide) * (np.abs(u) < ends)


def shade(t, u, v, seed):
    """The shadow of an open hand: soft while it hangs high up, sharp when it is nearly there."""
    joints = [((-.06, .1), (-.72, .1)), ((-.04, .0), (-.5, -.52)), ((.02, -.04), (-.08, -.8)), ((.1, 0), (.36, -.72)), ((.14, .06), (.7, -.4)), ((.06, .1), (.24, .5))]
    deep = np.max([bone(u, v, a, b, w) for (a, b), w in zip(joints, (.2, .19, .19, .19, .18, .4))], axis=0)
    soft = .75 - .6 * t
    return smooth(-soft, soft * .6 + .04, deep) * (.8 + .2 * noise(u * 5 + 9, v * 5 + 9, seed))


def bell(t, u, v, seed):
    """A dull stroke in the air: two rings that do not quite agree."""
    a, r = np.arctan2(v, u), np.hypot(u, v)
    step = seed + round(t * 7) % 4 * 7
    one = 1 - np.abs(r - .86 - .02 * (around(a, 9, step) - .5)) / (.05 + .03 * around(a, 13, step + 1))
    two = .7 - np.abs(r - .66 - .03 * (around(a, 7, step + 2) - .5)) / .06
    return np.maximum(one, two)


def cold(t, u, v, seed):
    """A strand of cold air: three of them side by side, so that it reads as a draught and not as a hair."""
    return np.max([wisp(t, u, (v - o) * w, seed + i) * h for i, (o, w, h) in enumerate(((0, 1, 1.25), (.34, 1.5, .95), (-.36, 1.4, 1.05)))], axis=0)


PALETTES = {"latch_board": [(.18, "#23251C", 1), (.4, "#363B2D", 1), (.55, "#4B5240", 1), (.7, "#666B52", 1), (.84, "#8E8C70", 1)],
            "latch_shade": [(.08, "#0F0D10", .12), (.3, "#0F0D10", .28), (.55, "#0F0D10", .46), (.8, "#0F0D10", .62)],
            "latch_bell": [(.1, "#2B2230", .25), (.35, "#5A4456", .55), (.65, "#7E6A78", .8), (.9, "#A99AA0", .9)],
            "latch_cold": [(.1, "#3A3F38", .2), (.35, "#5C6156", .35), (.65, "#7F8474", .5), (.9, "#A6AA96", .6)]}
WIDE = {"cold"}
SHEETS = {"latchkey": [("board", board, "latch_board", 611, 32), ("cold", cold, "latch_cold", 617, 32), ("shade", shade, "latch_shade", 623, 64), ("bell", bell, "latch_bell", 629, 64)]}


def build():
    # carried by the model: the thin thread over the chimney
    p("latchkey_smoke", 1, f"1.5 + 0.9 * {R1}", f"(0.09 + 0.05 * {R2}) * (1 + 1.8 * {T})", "soft/puff", grad((0, "#2C2A2E", 0), (.14, "#3A373D", .5), (.6, "#56525A", .28), (1, "#6B676F", 0)),
      point((0, 1, 0)), f"0.45 + 0.25 * {R3}", spin=ANY, motion={"linear_acceleration": [f"0.25 * math.sin(variable.particle_age * 120 + {R4} * 360)", .12, 0], "linear_drag_coefficient": .35}, trail=(3, 7), lit=True)
    # a cough: soot, thick at first
    p("latchkey_puff", 9, f"0.8 + 0.6 * {R1}", f"(0.14 + 0.12 * {R2}) * variable.k", "soft/puff", grad((0, "#1B191C", .85), (.4, "#332F35", .65), (1, "#575259", 0)), disc(.14, way=[f"({R4} - 0.5) * 0.7", 1, f"({R1} - 0.5) * 0.7"]),
      f"1.8 + 1.8 * {R3}", spin=(f"{R4} * 360", f"({R2} - 0.5) * 90"), motion={"linear_acceleration": [0, .5, 0], "linear_drag_coefficient": 2.4}, curves={"k": curve([.6, 1.1, 1.4, 1.6, 1.8])}, lit=True)
    # dust that trickles out between the boards
    p("latchkey_dust", 10, f"0.7 + 0.6 * {R1}", f"(0.05 + 0.06 * {R2}) * (1 + {T})", "soft/puff", grad((0, "#8C866E", 0), (.12, "#8C866E", .6), (.6, "#7A755F", .4), (1, "#6A6653", 0)),
      box([f"0.85 * {S}", f"0.35 * {S}", f"0.75 * {S}"], (0, -1, 0)), f"0.3 * {R3}", spin=ANY, motion={"linear_acceleration": [0, -2.4, 0], "linear_drag_coefficient": 1.6}, lit=True)
    p("latchkey_splinter", 11, f"0.6 + 0.5 * {R1}", f"(0.1 + 0.1 * {R2}) * (0.6 + 0.4 * {S})", "latchkey/board", alpha(1, 1, 1, 1, .9, 0), sphere(f"0.3 * {S}", "outwards"), f"(1.6 + 2.6 * {R3}) * (0.6 + 0.4 * {S})",
      frame=f"math.floor({R4} * 7.99)", spin=(f"{R4} * 360", f"({R2} - 0.5) * 900"), motion={"linear_acceleration": [0, -9, 0], "linear_drag_coefficient": .7}, lit=True)
    p("latchkey_shade", 1, "variable.life ?? 1", f"{S} * (1.25 - 0.3 * {T})", "latchkey/shade", alpha(.35, .7, .9, 1, 1), **FLAT)
    # a window goes on: motes that were hanging behind it
    p("latchkey_light", 8, f"0.5 + 0.6 * {R1}", f"(0.018 + 0.022 * {R2}) * variable.k", "square", grad((0, "#F6FFD0", 1), (.3, "#C8F04A", .9), (1, "#6F8F1E", 0)), sphere(.26, V, surface=False), f"0.3 + 0.7 * {R3}",
      motion={"linear_acceleration": [0, .25, 0], "linear_drag_coefficient": 2.2}, curves={"k": curve([.4, 1, .8, .5, 0])})
    # the cold that comes out of the door, or goes in with a breath
    p("latchkey_breath", 7, f"0.35 + 0.25 * {R1}", [f"(0.34 + 0.2 * {R2}) * variable.k", f"(0.15 + 0.08 * {R2}) * variable.k"], "latchkey/cold", alpha(0, .8, .7, .4, 0), box([.3, .42, .3], V), f"(variable.v ?? 3) * (0.7 + 0.6 * {R3})",
      motion={"linear_drag_coefficient": 1.2}, curves={"k": curve([.6, 1, 1.1, 1.1, 1])}, **STREAM)
    p("latchkey_ring", 1, 1.1, f"(variable.s ?? 3) * variable.k", "latchkey/bell", alpha(0, .5, .32, .14, 0), fps=8, loop=True, curves={"k": curve([.22, .55, .78, .93, 1])})
    # the stroke of the bell runs over the ground, exactly as far as it counts
    p("latchkey_toll", 26, 1.1, f"(0.24 + 0.16 * {R2}) * (1 + 0.8 * {T})", "soft/puff", grad((0, "#2B2230", 0), (.15, "#3B3040", .5), (.7, "#5A4456", .3), (1, "#5A4456", 0)), disc(.6, way="outwards", surface=True), "((variable.s ?? 8) - 0.6) / 1.1",
      spin=ANY, motion={})

"""The Latchkey: plaster dust, torn boards, single tiles off the roof, lamp light behind paper, sparks off an old lock. How it works is written in particle_kit.py."""
import numpy as np

from flipbooks import around, noise, smooth, wisp
from particle_kit import ANY, FLAT, R1, R2, R3, R4, S, STREAM, T, V, alpha, box, curve, disc, grad, p, point, sphere


def board(t, u, v, seed):
    """Eight pieces of broken board, one in every frame: grain along it, and pale ends that were never sawn."""
    r = np.random.default_rng(seed + round(t * 7) * 13)
    wide, long, lean = r.uniform(.16, .34), r.uniform(.55, .82), r.uniform(-.22, .22)
    y = v + lean * u
    ends = long - .3 * noise(y * 9 + 20, u * 0 + 3 + (u > 0) * 5, seed + round(t * 7)) + .15 * lean * np.sign(u) * y / wide
    grain = noise(u * 2 + 9, y * 11 + 9, seed + 40 + round(t * 7))
    light = .46 + .24 * grain - .5 * (y / wide) * .4 + .4 * (np.abs(u) > ends - .13)
    return light * (np.abs(y) < wide) * (np.abs(u) < ends)


def tile(t, u, v, seed):
    """One roof tile that tumbles: its round back in the light, then its edge, then the hollow side."""
    a = np.pi * (t * .875 + .06)
    high = max(.2, abs(np.cos(a)))
    x, y = u / .62, v / (.8 * high)
    round_ = np.sqrt(np.clip(1 - (x + .28) ** 2 / .55, 0, 1))
    front = .34 + .62 * round_ * (x < .46) + .12 * (x > .46) - .16 * (y > .55)
    hollow = .5 - .34 * round_ * (x < .46) + .1 * (y < -.6)
    chipped = (x > .5) & (y > .3 + .5 * (1 - x))
    return (front if np.cos(a) > 0 else hollow) * (np.abs(x) < 1) * (np.abs(y) < 1) * ~chipped


def shade(t, u, v, seed):
    """The shadow of a fist made of three beams: soft while it hangs high up, sharp when it is nearly there."""
    soft = .3 * (1 - t) + .03
    deep = lambda x, y, a, b: np.minimum(1 - np.abs(u - x) / a, 1 - np.abs(v - y) / b) * min(a, b) / .3
    beams = [deep(x, y, .235, .62) for x, y in ((-.5, -.02), (0, -.12), (.5, .04))]
    whole = np.maximum(np.max(beams, axis=0), deep(0, .3, .74, .4))
    return smooth(-soft * .4, soft, whole) * (.86 + .14 * noise(u * 5 + 9, v * 5 + 9, seed))


def bell(t, u, v, seed):
    """A stroke of brass in the air: two rings that do not quite agree."""
    a, r = np.arctan2(v, u), np.hypot(u, v)
    step = seed + round(t * 7) % 4 * 7
    one = 1 - np.abs(r - .86 - .02 * (around(a, 9, step) - .5)) / (.05 + .03 * around(a, 13, step + 1))
    two = .7 - np.abs(r - .66 - .03 * (around(a, 7, step + 2) - .5)) / .06
    return np.maximum(one, two)


def draught(t, u, v, seed):
    """Air out of a long warm hallway: three strands side by side, so that it reads as a draught and not as a hair."""
    return np.max([wisp(t, u, (v - o) * w, seed + i) * h for i, (o, w, h) in enumerate(((0, 1, 1.25), (.34, 1.5, .95), (-.36, 1.4, 1.05)))], axis=0)


PALETTES = {"latch_board": [(.14, "#2A1811", 1), (.34, "#472D22", 1), (.5, "#5A3B28", 1), (.64, "#8A5F39", 1), (.8, "#D2AB74", 1)],
            "latch_tile": [(.1, "#10152D", 1), (.3, "#263559", 1), (.46, "#34466B", 1), (.66, "#4D648C", 1), (.86, "#8AA0BA", 1)],
            "latch_shade": [(.08, "#140C08", .12), (.3, "#140C08", .28), (.55, "#140C08", .46), (.8, "#140C08", .62)],
            "latch_bell": [(.1, "#4B2A12", .3), (.35, "#AB7A28", .6), (.65, "#D8A53C", .85), (.9, "#FFF0B0", .95)],
            "latch_draught": [(.1, "#3A2014", .2), (.35, "#7A4524", .32), (.65, "#D08A44", .42), (.9, "#FFDCA0", .5)]}
WIDE = {"draught"}
SHEETS = {"latchkey": [("board", board, "latch_board", 611, 32), ("tile", tile, "latch_tile", 613, 32), ("draught", draught, "latch_draught", 617, 32), ("shade", shade, "latch_shade", 623, 64), ("bell", bell, "latch_bell", 629, 64)]}


def build():
    # carried by the model: the thin thread over the vent in the roof
    p("latchkey_smoke", 1, f"1.5 + 0.9 * {R1}", f"(0.09 + 0.05 * {R2}) * (1 + 1.8 * {T})", "soft/puff", grad((0, "#2C2826", 0), (.14, "#3D3835", .5), (.6, "#6B645D", .28), (1, "#8C857C", 0)),
      point((0, 1, 0)), f"0.45 + 0.25 * {R3}", spin=ANY, motion={"linear_acceleration": [f"0.25 * math.sin(variable.particle_age * 120 + {R4} * 360)", .12, 0], "linear_drag_coefficient": .35}, trail=(3, 7), lit=True)
    # a cough: soot, thick at first
    p("latchkey_puff", 9, f"0.8 + 0.6 * {R1}", f"(0.14 + 0.12 * {R2}) * variable.k", "soft/puff", grad((0, "#171210", .85), (.4, "#302925", .65), (1, "#5D564F", 0)), disc(.14, way=[f"({R4} - 0.5) * 0.7", 1, f"({R1} - 0.5) * 0.7"]),
      f"1.8 + 1.8 * {R3}", spin=(f"{R4} * 360", f"({R2} - 0.5) * 90"), motion={"linear_acceleration": [0, .5, 0], "linear_drag_coefficient": 2.4}, curves={"k": curve([.6, 1.1, 1.4, 1.6, 1.8])}, lit=True)
    # plaster: dust that trickles from the eaves, and the crumbs in it
    p("latchkey_dust", 10, f"0.7 + 0.6 * {R1}", f"(0.05 + 0.06 * {R2}) * (1 + {T})", "soft/puff", grad((0, "#EDE3D0", 0), (.12, "#EDE3D0", .6), (.6, "#CFC2AA", .4), (1, "#A89B86", 0)),
      box([f"0.95 * {S}", f"0.3 * {S}", f"0.85 * {S}"], (0, -1, 0)), f"0.3 * {R3}", spin=ANY, motion={"linear_acceleration": [0, -2.4, 0], "linear_drag_coefficient": 1.6}, lit=True)
    p("latchkey_plaster", 8, f"0.5 + 0.4 * {R1}", f"(0.03 + 0.04 * {R2}) * (0.7 + 0.3 * {S})", "flake", grad((0, "#FCF6EA", 1), (.7, "#D7CAB2", 1), (1, "#B7AA95", 0)), sphere(f"0.35 * {S}", "outwards"), f"(0.8 + 1.8 * {R3}) * (0.6 + 0.4 * {S})",
      spin=(f"{R4} * 360", f"({R2} - 0.5) * 700"), motion={"linear_acceleration": [0, -8, 0], "linear_drag_coefficient": .9}, secondary=True, lit=True)
    p("latchkey_splinter", 11, f"0.6 + 0.5 * {R1}", f"(0.1 + 0.1 * {R2}) * (0.6 + 0.4 * {S})", "latchkey/board", alpha(1, 1, 1, 1, .9, 0), sphere(f"0.3 * {S}", "outwards"), f"(1.6 + 2.6 * {R3}) * (0.6 + 0.4 * {S})",
      frame=f"math.floor({R4} * 7.99)", spin=(f"{R4} * 360", f"({R2} - 0.5) * 900"), motion={"linear_acceleration": [0, -9, 0], "linear_drag_coefficient": .7}, lit=True)
    # tiles that come loose at the edge of the roof: they slide off all round and tumble down
    p("latchkey_tile", 5, f"0.75 + 0.25 * {R1}", f"0.13 + 0.05 * {R2}", "latchkey/tile", alpha(1, 1, 1, 1, 1, 0), disc(f"1.0 * {S}", way="outwards", surface=True), f"0.5 + 0.9 * {R3}",
      fps=11, loop=True, spin=(f"({R4} - 0.5) * 80", f"({R2} - 0.5) * 260"), motion={"linear_acceleration": [0, -10, 0], "linear_drag_coefficient": .3}, lit=True)
    p("latchkey_shade", 1, "variable.life ?? 1", f"{S} * (1.25 - 0.3 * {T})", "latchkey/shade", alpha(.35, .7, .9, 1, 1), **FLAT)
    # a lamp goes on behind paper: motes that were hanging there
    p("latchkey_light", 8, f"0.5 + 0.6 * {R1}", f"(0.018 + 0.022 * {R2}) * variable.k", "square", grad((0, "#FFF2CF", 1), (.3, "#FFB04A", .9), (1, "#8A3E12", 0)), sphere(.26, V, surface=False), f"0.3 + 0.7 * {R3}",
      motion={"linear_acceleration": [0, .25, 0], "linear_drag_coefficient": 2.2}, curves={"k": curve([.4, 1, .8, .5, 0])})
    # brass on brass: the lock springs open, or shut
    p("latchkey_spark", 7, f"0.18 + 0.2 * {R1}", [f"0.1 + 0.07 * {R2}", "0.022"], "streak", grad((0, "#FFF6D8", 1), (.4, "#F0C85E", 1), (.8, "#AB7A28", .8), (1, "#4B2A12", 0)), sphere(.05, "outwards"), f"2.2 + 2.6 * {R3}",
      motion={"linear_acceleration": [0, -7, 0], "linear_drag_coefficient": 1.6}, **STREAM)
    # what comes out of the door, or goes in with a breath
    p("latchkey_breath", 7, f"0.35 + 0.25 * {R1}", [f"(0.34 + 0.2 * {R2}) * variable.k", f"(0.15 + 0.08 * {R2}) * variable.k"], "latchkey/draught", alpha(0, .8, .7, .4, 0), box([.3, .42, .3], V), f"(variable.v ?? 3) * (0.7 + 0.6 * {R3})",
      motion={"linear_drag_coefficient": 1.2}, curves={"k": curve([.6, 1, 1.1, 1.1, 1])}, **STREAM)
    p("latchkey_ring", 1, 1.1, f"(variable.s ?? 3) * variable.k", "latchkey/bell", alpha(0, .55, .36, .16, 0), fps=8, loop=True, curves={"k": curve([.22, .55, .78, .93, 1])})
    # the stroke of the bell runs over the ground, exactly as far as it counts, and leaves the dark behind it
    p("latchkey_toll", 26, 1.1, f"(0.24 + 0.16 * {R2}) * (1 + 0.8 * {T})", "soft/puff", grad((0, "#D8A53C", 0), (.12, "#C08A34", .5), (.55, "#5A3B28", .42), (1, "#1A1115", 0)), disc(.6, way="outwards", surface=True), "((variable.s ?? 8) - 0.6) / 1.1",
      spin=ANY, motion={})

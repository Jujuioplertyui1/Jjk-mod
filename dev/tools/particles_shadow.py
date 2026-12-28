"""Ten Shadows: pools of ink that open in the ground, drops and licks of shadow, lightning, claws, water, and rings on a still surface.

Everything is drawn in white and grey. The middle of a shadow is nearly black, its rim catches the light; the script sends the colour of that light.
How the kit works is written in particle_kit.py.
"""
import math

import numpy as np

from flipbooks import around, clouds, noise, polyline
from particle_kit import ALONG, ANY, FACING, FLAT, GROW, R1, R2, R3, R4, S, STREAM, T, V, box, curve, disc, p, point, sphere
from particles_limitless import AWAY, WHOLE, tinted

TAU = 2 * math.pi
INK = .09


def pool(t, u, v, seed):
    """A shadow opens in the ground: its edge runs out in fingers, two rings travel over it, then it draws in again."""
    k = round(t * 7)
    a, r = np.arctan2(v, u), np.hypot(u, v)
    size = (.3, .62, .86, .95, .95, .88, .66, .34)[k]
    edge = size * (.8 + .2 * around(a, 9, seed) + .06 * np.sin(5 * a + k * .8))
    inside, rim = r < edge, (r < edge) & (r > edge - .055)
    wave = np.abs((r / np.maximum(edge, .01) * 2.6 - k / 8 * 2) % 1 - .5) < .07
    lit = wave & (around(a, 13, seed + 4) > .42) & (r < edge - .1)
    return np.stack([np.where(rim, 1, np.where(lit, .62, INK)) * inside, np.where(rim, 1, .9) * inside])


def lick(t, u, v, seed):
    """Shadow that burns upward like a flame, and has nothing of its light."""
    k = round(t * 7)
    high = (v + 1) / 2
    top = (.5, .78, .95, .97, .9, .74, .52, .3)[k]
    sway = .22 * np.sin(high * 5 + k * .9 + seed) * high
    wide = .5 * np.clip(1 - high / top, 0, 1) ** .7 * (.75 + .5 * noise(u * 3 + 5, high * 4 - k * .5 + 9, seed))
    off = np.abs(u - sway)
    inside, rim = off < wide, (off < wide) & (off > wide - .09)
    return np.stack([np.where(rim, 1, INK) * inside, inside * 1.])


def bolt(t, u, v, seed):
    """Eight strokes of lightning that have nothing to do with each other: one trunk, two or three twigs."""
    k = round(t * 7)
    g = np.random.default_rng(seed + 11 * k)
    ys = np.linspace(.97, -.97, 8)
    xs = np.cumsum(g.uniform(-.26, .26, 8)); xs = np.clip(xs - xs[-1], -.8, .8)
    heat = polyline(u, v, list(zip(xs, ys)), [.05, .075, .07, .08, .07, .08, .08, .05])
    for i in g.choice(np.arange(1, 6), 3, False):
        way = g.choice((-1, 1))
        x, y = xs[i], ys[i]
        pts = [(x, y), (x + way * g.uniform(.12, .24), y - g.uniform(.1, .2)), (x + way * g.uniform(.3, .5), y - g.uniform(.26, .46))]
        heat = np.maximum(heat, polyline(u, v, pts, [.05, .038, .008]))
    return np.stack([np.where(heat > .45, 1, .6) * (heat > .05), np.where(heat > .45, 1, .5) * (heat > .05)])


def claw(t, u, v, seed):
    """Three strokes side by side, drawn from the upper right to the lower left; they tear open and close from the top."""
    k = round(t * 7)
    heat, dark = np.zeros_like(u), np.zeros_like(u)
    x, y = (u + v) * .7071, (v - u) * .7071
    head, tail = min(1.02, -.5 + .75 * k), max(-1.05, -1.4 + .34 * k)
    for i, (at, long) in enumerate(((-.42, .78), (0, .97), (.42, .8))):
        bend = at + .16 * (x * x) - .05
        along = np.clip(1 - np.abs(x) / long, 0, 1)
        wide = .125 * along ** .6 * (1 - t) ** .5
        on = (-x > -head) if False else (x > -head) & (x < -tail)
        d = np.abs(y - bend) / np.maximum(wide, .001)
        hit = on & (along > 0) & (d < 1)
        heat = np.where(hit, np.where(d < .5, 1, .45), heat); dark = np.where(hit, 1, dark)
    return np.stack([heat, dark])


def ripple(t, u, v, seed):
    """A ring that runs outward over still water, and two thinner ones that follow."""
    k = round(t * 7)
    a, r = np.arctan2(v, u), np.hypot(u, v)
    edge = .3 + .66 * (1 - (1 - t) ** 2)
    thick = .09 * (1 - t) + .02
    first = (r < edge) & (r > edge - thick)
    second = np.abs(r - edge * .74) < .018
    third = np.abs(r - edge * .5) < .012
    whole = around(a, 15, seed) > .18 + .07 * k
    return np.stack([np.where(first, 1, .8) * (first | second | third), np.where(first, 1, .5) * ((first & (whole | (k < 4))) | (second & whole) | (third & whole))])


def drop(t, u, v, seed):
    """Eight drops: round ones and drawn-out ones, dark inside, with one light on the upper left."""
    k = round(t * 7)
    g = np.random.default_rng(seed + k)
    n = around(np.arctan2(v, u), 5, seed + k)
    long = g.uniform(.75, 1.25)
    r = np.hypot(u * long, v / long) / (.62 + .28 * n)
    inside, rim = r < 1, (r < 1) & (r > .74)
    glint = np.hypot(u + .25, v - .28) < .17
    return np.stack([np.where(rim | glint, 1, .2) * inside, np.where(rim | glint, 1, .9) * inside])


def spray(t, u, v, seed):
    """A piece of a jet of water: long threads, white where they are thick."""
    k = round(t * 7)
    thread = clouds(u * 1.6 + k * .8 + 4, v * 7 + 9, seed)
    body = (1 - np.abs(v)) * np.clip((1 - np.abs(u)) * 3, 0, 1)
    heat = thread + body * .7
    return np.stack([np.where(heat > 1, 1, np.where(heat > .84, .8, .55)) * (heat > .7), np.where(heat > 1, 1, np.where(heat > .84, .75, .5)) * (heat > .7)])


SHEETS = {"shadow": [("pool", pool, None, 861, 64), ("lick", lick, None, 862, 64), ("bolt", bolt, None, 863, 64), ("claw", claw, None, 864, 64), ("ripple", ripple, None, 865, 64), ("drop", drop, None, 866, 32), ("spray", spray, None, 867, 32)]}


def build():
    look = "shadow/"
    p("shadow_pool", 1, "variable.life ?? 0.9", f"1.12 * {S}", look + "pool", tinted("0.96"), spin=(f"{R1} * 360", 0), shape=point(), **FLAT)
    p("shadow_ripple", 1, "variable.life ?? 0.6", f"1.05 * {S}", look + "ripple", tinted("variable.a ?? 0.9"), shape=point(), spin=ANY, **FLAT)
    p("shadow_lick", 7, f"0.4 + {R1} * 0.45", [f"{S} * (0.13 + 0.1 * {R2})", f"{S} * (0.4 + 0.4 * {R3})"], look + "lick", tinted("0.95"), disc(f"0.75 * {S}", offset=(0, f"0.36 * {S}", 0), way=(0, 1, 0)), f"0.3 + 0.7 * {R4}", face="rotate_y")
    p("shadow_drop", 9, f"0.4 + {R1} * 0.4", f"{S} * (0.05 + 0.09 * {R2})", look + "drop", tinted(), disc(f"0.6 * {S}", way=(f"{R3} * 1.2 - 0.6", 1.3, f"{R4} * 1.2 - 0.6")), f"(variable.speed ?? 4.5) * (0.5 + 0.6 * {R2})", frame=f"math.floor({R4} * 7.99)", motion={"linear_acceleration": [0, -13, 0]})
    p("shadow_bolt", 2, "0.16", [f"0.62 * {S}", f"1.7 * {S}"], look + "bolt", tinted(f"math.min(1, 2.4 - 2.4 * {T})"), box([f"0.28 * {S}", 0, f"0.28 * {S}"], (0, 1, 0), (0, f"1.65 * {S}", 0)), 0, frame=f"math.floor({R1} * 7.99)", face="rotate_y")
    p("shadow_spark", 10, f"0.14 + {R1} * 0.2", [f"{S} * (0.12 + 0.2 * {R2})", "0.018"], "square", tinted(f"1 - {T}"), sphere(f"0.2 * {S}", "outwards"), f"{S} * (4 + 5 * {R3})", motion={"linear_acceleration": [0, -7, 0]}, secondary=True, **STREAM)
    p("shadow_claw", 1, "variable.life ?? 0.3", S, look + "claw", tinted(), shape=point(), **FACING)
    p("shadow_spray", 7, f"0.3 + {R1} * 0.12", [f"{S} * (0.5 + 0.35 * {R2})", f"{S} * (0.12 + 0.12 * {R3})"], look + "spray", tinted(f"math.min(1, 3 - 3 * {T})"), sphere(f"0.12 * {S}", V, False), f"(variable.speed ?? 30) * (0.85 + 0.2 * {R4})", **ALONG)
    p("shadow_line", 1, WHOLE, ["(variable.l ?? 1) * 0.5", f"0.07 * {S}"], "square", tinted(AWAY), shape=point(), **ALONG)
    p("shadow_mote", 8, f"0.7 + {R1} * 0.7", f"0.03 + 0.035 * {R2}", "dot", tinted(f"math.min(1, 6 * {T}, 3 - 3 * {T})"), disc(S, way=(0, 1, 0)), f"0.5 + 1.1 * {R3}", secondary=True)

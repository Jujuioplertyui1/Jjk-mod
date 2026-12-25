#!/usr/bin/env python3
"""Draws the animated particle sheets: eight frames per effect, painted like cel animation.

Every picture starts as a heat field (0 = nothing, 1 = hottest). A palette then turns heat into a few
hard-edged tones, so the same burst can be crimson, gold or violet and always reads as one style.
Imported by make_particles.py; run it alone to redraw the sheets only.
"""
import math
import pathlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

RP = pathlib.Path(__file__).resolve().parents[2] / "JJK_RP"
TEX = RP / "textures/particle"
FRAMES = 8
WIDTH = 512  # every sheet is one strip of eight cells wide

# ---------------------------------------------------------------- palettes: (heat, colour, alpha), coolest first
PALETTES = {
    # black heart, hot pink edge, crimson rim: readable against a bright sky and in the dark
    "bf": [(.10, "#4A0414", .55), (.24, "#C10A2A", 1), (.38, "#FF1232", 1), (.52, "#FF9DAF", 1), (.60, "#1A0209", 1), (.72, "#050308", 1)],
    "bf_line": [(.08, "#6A0A1E", .7), (.18, "#FF1232", 1), (.58, "#120107", 1), (.66, "#050308", 1), (1.22, "#FF9DAF", 1), (1.36, "#FFF2F4", 1)],
    "bf_flare": [(.10, "#8A0A22", .5), (.24, "#FF1232", .95), (.45, "#FF8FA3", 1), (.66, "#FFF2F4", 1)],
    "red": [(.10, "#4A0F0C", .6), (.22, "#A8261A", 1), (.38, "#FF5A36", 1), (.60, "#FFB07A", 1), (.78, "#FFF6E4", 1)],
    "blue": [(.10, "#0C2148", .55), (.22, "#1D5FA8", .95), (.38, "#3FB8FF", 1), (.60, "#9FE2FF", 1), (.78, "#F1FCFF", 1)],
    "purple": [(.10, "#1E0B3C", .6), (.22, "#5A22A8", 1), (.38, "#A24BFF", 1), (.60, "#D7A8FF", 1), (.78, "#FBF2FF", 1)],
    "bone": [(.12, "#3A0E17", .55), (.26, "#7A1F2B", .95), (.42, "#D9B9A8", 1), (.60, "#F4EBDD", 1), (.80, "#FFFFFF", 1)],
    "fire": [(.10, "#4A1405", .6), (.22, "#B23A0C", 1), (.38, "#FF7A1E", 1), (.56, "#FFB23E", 1), (.76, "#FFF0B8", 1)],
    "teal": [(.10, "#0A3B3A", .55), (.22, "#149185", .95), (.38, "#35E0C2", 1), (.60, "#A9FBEA", 1), (.78, "#FFFFFF", 1)],
    # the coolest tone is a thin dark rim: it vanishes at night and keeps the lines readable against the sky
    "pale": [(.04, "#1F4356", .3), (.16, "#7FB4C8", .4), (.32, "#BFE6F2", .6), (.55, "#E4F7FD", .75), (.80, "#FFFFFF", .95)],
    "acid": [(.10, "#2A3410", .75), (.24, "#6F8F1E", 1), (.44, "#A9D634", 1), (.66, "#C8F04A", 1), (.84, "#F6FFD0", 1)],
    "curse": [(.10, "#1B1419", .7), (.24, "#33272F", .92), (.44, "#4C3A48", 1), (.64, "#6E586A", 1), (.86, "#94809A", 1)],
    "gold": [(.12, "#6B4A1A", .5), (.28, "#C98F2A", .95), (.45, "#F2C14E", 1), (.68, "#FFE79A", 1), (.84, "#FFFDF0", 1)],
}


def rgb(colour):
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))


def paint(heat, palette):
    out = np.zeros(heat.shape + (4,), np.uint8)
    for at, colour, alpha in PALETTES[palette]:
        out[heat >= at] = rgb(colour) + (round(alpha * 255),)
    return out


# ---------------------------------------------------------------- helpers
def grid(w, h):
    """u runs left to right, v bottom to top, both -1..1 at the cell's edges."""
    u = (np.arange(w) + .5) / w * 2 - 1
    v = 1 - (np.arange(h) + .5) / h * 2
    return np.meshgrid(u, v)


def smooth(a, b, x):
    k = np.clip((x - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


def out(t, power=2.2):
    """Fast, then settling."""
    return 1 - (1 - t) ** power


def lattice(seed, n):
    return np.random.default_rng(seed).random((n, n))


def noise(x, y, seed, n=16):
    """Value noise that repeats every n units on both axes."""
    g = lattice(seed, n)
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = g[yi % n, xi % n], g[yi % n, (xi + 1) % n]
    c, d = g[(yi + 1) % n, xi % n], g[(yi + 1) % n, (xi + 1) % n]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def clouds(x, y, seed, n=16):
    return noise(x, y, seed, n) * .6 + noise(x * 2, y * 2, seed + 1, n * 2) * .28 + noise(x * 4, y * 4, seed + 2, n * 4) * .12


def around(a, count, seed):
    """Noise along a circle, without a seam."""
    return noise((a / (2 * math.pi) % 1) * count, np.zeros_like(a) + .5, seed, count)


def polyline(u, v, points, wide):
    """Heat of a jagged line; `wide` is its half width at each point."""
    heat = np.zeros_like(u)
    for (x0, y0, w0), (x1, y1, w1) in zip([(*p, w) for p, w in zip(points, wide)], [(*p, w) for p, w in zip(points[1:], wide[1:])]):
        dx, dy = x1 - x0, y1 - y0
        k = np.clip(((u - x0) * dx + (v - y0) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
        d = np.hypot(u - x0 - dx * k, v - y0 - dy * k)
        heat = np.maximum(heat, 1 - d / np.maximum(1e-3, w0 + (w1 - w0) * k))
    return heat


def rays(u, v, seed, count, start, stop, wide):
    """Tapered lines on the spokes of a wheel. start and stop take the spoke's own random number."""
    g = np.random.default_rng(seed)
    heat = np.zeros_like(u)
    for i in range(count):
        a, k = (i + g.uniform(-.36, .36)) / count * 2 * math.pi, g.random()
        r0, r1 = start(k), stop(k)
        if abs(r1 - r0) < .02: continue
        c, d = math.cos(a), math.sin(a)
        heat = np.maximum(heat, polyline(u, v, [(c * r0, d * r0), (c * (r0 + r1) / 2, d * (r0 + r1) / 2), (c * r1, d * r1)], [wide * (.7 + .6 * k), wide * .7, .008]))
    return heat


# ---------------------------------------------------------------- the pictures: heat at time t (0..1)
def shards(t, u, v, seed, count=11, wide=.17, core=.34):
    """An impact as an animator draws it: a star, then only its points, flying and thinning out."""
    g = np.random.default_rng(seed)
    k = out(t, 2)
    heat = 1.5 - np.hypot(u, v) / (core * (1 - smooth(.04, .5, t)) + .015)
    for i in range(count * 2):
        big = i % 2 == 0
        a = (i + g.uniform(-.34, .34)) / (count * 2) * 2 * math.pi
        far = g.uniform(.8, .98) if big else g.uniform(.46, .7)
        head = far * (.6 + .4 * k)
        tail = max(0, head - far * (1.05 - .7 * t))
        w = wide * (1 if big else .72) * g.uniform(.8, 1.15) * (1.06 - .94 * t) ** .8
        c, d = math.cos(a), math.sin(a)
        belly = tail + (head - tail) * (.12 + .3 * t)
        kite = polyline(u, v, [(c * r, d * r) for r in (tail, belly, head)], [w * (1 - t) + .004, w, .006])
        heat = np.maximum(heat, kite * (1.32 - .5 * t) + .1 * (kite > 0))
    return heat


def blast(t, u, v, seed):
    """A fireball: lumps of cloud that swell out of one hot point, cool from the rim inward, darken and tear open."""
    g = np.random.default_rng(seed)
    k = out(t, 2.8)
    dome, warm = np.zeros_like(u), np.zeros_like(u)
    for i in range(24):
        a, far = i * 2.4 + g.uniform(-.4, .4), math.sqrt((i + .3) / 24) * .7 * (.3 + .7 * k)
        x, y = math.cos(a) * far, math.sin(a) * far * .96 + .07 * t
        size = g.uniform(.17, .33) * (.55 + .6 * k)
        lump = 1 - ((u - x) ** 2 + (v - y) ** 2) / size ** 2
        # each lump keeps its own warmth, and is brighter on the side that faces up
        warm = np.where(lump > dome, g.uniform(-.13, .13) + .1 * (v - y) / size, warm)
        dome = np.maximum(dome, lump)
    r = np.hypot(u, v)
    hot = 1.34 - 1.02 * t - r * (.26 + .42 * t) + warm * (.3 + t)
    tear = clouds(u * 3.4 + 9, v * 3.4 + 9 - t, seed + 4)
    heat = hot * (.52 + .55 * dome) + .08
    return np.where((dome > 0) & (dome * .9 + .1 > smooth(.45, 1.02, t) * 1.25 * tear + .26 * smooth(.7, 1, t)), np.maximum(heat, .13), 0)


def flare(t, u, v, seed):
    """The first instant of a hit: a long cross of light that collapses into its own middle."""
    size = [.75, 1, .92, .74, .56, .4, .26, .12][min(7, round(t * 7))]
    turn = .16 + .05 * t
    x, y = u * math.cos(turn) - v * math.sin(turn), u * math.sin(turn) + v * math.cos(turn)
    cross = np.minimum(np.abs(x) / size + np.abs(y) / (.085 * size + .02), np.abs(y) / (.72 * size) + np.abs(x) / (.085 * size + .02))
    d = np.pi / 4
    p, q = x * math.cos(d) - y * math.sin(d), x * math.sin(d) + y * math.cos(d)
    small = np.minimum(np.abs(p) / (.5 * size) + np.abs(q) / (.06 * size + .015), np.abs(q) / (.5 * size) + np.abs(p) / (.06 * size + .015))
    ball = np.hypot(u, v) / (.25 * size)
    return np.maximum.reduce([1.15 - cross, 1.05 - small, 1.25 - ball])


def shock(t, u, v, seed):
    """A shock front, one stroke of a brush: thick here, thin there, and it parts where it is thin. The radius grows in the game."""
    r, a = np.hypot(u, v), np.arctan2(v, u)
    brush = around(a, 6, seed) * .75 + around(a, 13, seed + 1) * .25
    middle = .9 + .024 * (around(a, 7, seed + 2) - .5)
    wide = (.03 + .1 * brush ** 1.5) * (1 - .62 * t) + .008
    front = 1.16 - np.abs(r - middle) / wide
    # a second, dry stroke that lags behind
    lag = (.62 - np.abs(r - middle + .1 + .1 * t) / (.03 * (1.1 - t) + .008)) * smooth(.5, .75, around(a, 9, seed + 3))
    parted = smooth(.22, 1, t) * 1.7 * (1 - brush)
    return np.maximum(front, lag) - parted


def swirl(t, u, v, seed):
    """Loops. Matter circling the drain: two bright arms, a white inner rim, an empty middle."""
    r, a = np.hypot(u, v), np.arctan2(v, u)
    phase = 2 * a + 5.2 * np.log(r + .06) + 2 * math.pi * t
    arms = (.5 + .5 * np.cos(phase)) ** 2.2
    grain = noise(a / (2 * math.pi) * 16 + r * 5 + t * 8, r * 7, seed, 16)
    body = arms * np.clip(1.15 - np.abs(r - .5) / .5, 0, 1) - grain * .3 * smooth(.3, 1, r)
    rim = 1.2 - np.abs(r - .2) / .07
    return np.where(r < .15, 0, np.maximum(body, rim)) * (r < .98)


def implode(t, u, v, seed):
    """Everything rushes inward, meets, and leaves a pin of light."""
    g = np.random.default_rng(seed)
    r = np.hypot(u, v)
    heat = 1.3 - r / (.03 + .3 * smooth(.42, .78, t) * (1 - .75 * smooth(.84, 1.02, t)))
    heat = np.where(t > .28, heat, 0)
    for i in range(16):
        a, k = (i + g.uniform(-.36, .36)) / 16 * 2 * math.pi, g.random()
        head = max(.03, .68 - 1.05 * smooth(0, .8, t) * (.8 + .4 * k))
        tail = min(1, head + (.26 + .6 * k) * (1.1 - t))
        if t > .82 or tail - head < .05: continue
        c, d = math.cos(a), math.sin(a)
        belly = head + (tail - head) * .16
        heat = np.maximum(heat, polyline(u, v, [(c * q, d * q) for q in (head, belly, tail)], [.012, .05 + .024 * k, .008]) * 1.25)
    return heat


def orb(t, u, v, seed):
    """Loops. A ball of energy: a white heart, currents turning under the skin, small flames running along the rim."""
    r, a = np.hypot(u, v), np.arctan2(v, u)
    turn = 2 * math.pi * t
    rim = .72 + .13 * around((a + turn) % (2 * math.pi), 14, seed) + .07 * around((a - turn) % (2 * math.pi), 9, seed + 1)
    core = .3 + .025 * math.sin(turn)
    currents = .5 + .5 * np.cos(2 * a + 9 * r - turn) * np.cos(3 * a - 5 * r + turn + 1)
    depth = np.clip((r - core) / (rim - core), 0, 1)
    heat = np.where(r < core, 1.1 - .2 * (r / core) ** 4, .84 - .58 * depth ** .8 + (currents - .5) * .42 * smooth(0, .2, depth) * smooth(1.02, .7, depth))
    return np.where(r < rim, heat, np.where(r < rim + .045, .13, 0))


def flame(t, u, v, seed):
    """Loops. One tongue of fire, wide at the foot, torn at the tip."""
    h = (v + 1) / 2
    sway = .16 * h * math.sin(2 * math.pi * t) + .1 * h * np.sin(2 * math.pi * (h * 1.2 - t))
    body = 1.25 - np.abs(u - sway) / (.66 * (1 - h) ** .55 * (.3 + h ** .35) * smooth(-.05, .16, h) + .02)
    tear = noise(u * 3 + 20, h * 4 - t * 8 + 8, seed, 8) * .75 + noise(u * 6 + 20, h * 8 - t * 16 + 16, seed + 1, 16) * .35
    return (body * (1.12 - .5 * h) - tear * (.25 + 1.0 * h)) * (h > .01)


def smoke(t, u, v, seed):
    """Soft billows, lit from above in three tones. Returns (brightness, alpha), so any colour can tint it."""
    g = np.random.default_rng(seed)
    dome, tone = np.zeros_like(u), np.zeros_like(u)
    k = out(min(1, t * 1.1 + .12))
    for i in range(9):
        a, far = i * 2.4 + g.uniform(-.4, .4), (i / 9) ** .6 * .54 * k
        x, y, size = math.cos(a) * far, math.sin(a) * far * .72 + .16 * t - .06, g.uniform(.3, .46) * (.45 + .62 * k)
        lump = 1 - ((u - x) ** 2 + (v - y) ** 2) / size ** 2
        light = ((v - y) * .9 - (u - x) * .4) / size
        tone = np.where(lump > dome, np.where(light > .3, 1, np.where(light > -.35, .88, .76)), tone)
        dome = np.maximum(dome, lump)
    tear = clouds(u * 2.6 + 9, v * 2.6 + 9 - t, seed + 4)
    body = dome * 1.5 - smooth(.2, 1.05, t) * 1.7 * tear
    return np.where(body > 0, tone, 0), np.clip(body * 2.2, 0, 1)


def crescent(t, u, v, seed):
    """A cut in flight: a thin blade of light, opened from tip to tip, with slivers of itself trailing behind."""
    i = min(7, round(t * 7))
    x = u / .98
    sharp = np.clip(1 - x * x, 0, 1)
    arc = .52 - .86 * x * x
    wide = .2 * sharp ** 1.15 * [.4, .9, 1, 1, .85, .66, .46, .28][i]
    d = v - arc
    blade = np.where(d > 0, 1.2 - d / (wide * .3 + .012), 1.2 + d / (wide + .014))
    heat = blade * smooth(0, .2, t * 3.6 + .3 - (x + 1) / 2)
    for n, (gap, cool) in enumerate(((.2, .62), (.37, .42))):
        span = .74 - .2 * n
        y = np.clip(1 - (u / span) ** 2, 0, 1)
        echo = cool * 1.15 - np.abs(v - arc + gap + .12 * t) / (.05 * y + .01) * cool
        heat = np.maximum(heat, np.where(np.abs(u) < span, echo, 0) * (1.1 - t) * (t > .08))
    return np.where(np.abs(x) < 1, heat, 0)


def cut(t, u, v, seed):
    """What the blade leaves: one thin bowed stroke. It opens, stays white for a moment, then closes dark."""
    i = min(7, round(t * 7))
    long_ = [.6, 1, 1, 1, 1, .97, .9, .74][i]
    wide = [.3, .52, .46, .36, .28, .2, .14, .1][i]
    cool = [1.1, 1.3, 1.3, 1.1, .82, .56, .42, .32][i]
    x = np.clip(np.abs(u) / long_, 0, 1)
    taper = (1 - x ** 1.7) ** 1.2
    bow = .42 - .9 * u * u
    d = v - bow
    side = np.where(d > 0, wide * .55, wide)
    return np.where(np.abs(u) < long_, (1.12 - np.abs(d) / (side * taper + .035)) * cool, 0)


def bolt(t, u, v, seed, forks=2):
    """Lightning, struck again in every frame."""
    frame = round(t * 7)
    g = np.random.default_rng(seed * 101 + frame)
    n = g.integers(6, 9)
    xs = np.concatenate([[-1], np.sort(-1 + 2 * (np.arange(1, n) + g.uniform(-.32, .32, n - 1)) / n), [1]])
    ys = np.concatenate([[0], g.uniform(-.62, .62, n - 1), [0]])
    flash = [1.05, 1, .82, .95, .72, .6, .42, .28][frame]
    wide = (.2 + .42 * np.sin(np.pi * (xs + 1.05) / 2.1)) * flash
    heat = polyline(u * 4, v, list(zip(xs * 4, ys)), wide)
    for _ in range(forks):
        k = int(g.integers(1, n - 1))
        side = 1 if ys[k] < 0 else -1
        pts = [(xs[k] * 4, ys[k])]
        for _ in range(3):
            pts.append((pts[-1][0] + g.uniform(.3, .7), pts[-1][1] + side * g.uniform(.12, .5)))
        heat = np.maximum(heat, polyline(u * 4, v, pts, np.array([.34, .28, .2, .06]) * flash))
    return heat * (1 - .55 * smooth(.6, 1, t) * noise(u * 9 + 9, v * 2 + 9, seed + frame))


def storm(t, u, v, seed):
    """Lightning standing in the air around one point: crooked arms that fork. Four frames: it reaches out, holds, is struck again, breaks."""
    i = round(t * 3)
    g = np.random.default_rng(seed * 31 + (i > 1))
    reach, thick = [.6, 1, .97, .92][i], [1.25, 1, .72, .4][i]
    heat = np.zeros_like(u)

    def arm(x, y, ang, far, wide, joints, depth):
        nonlocal heat
        pts, step = [(x, y)], far / joints
        lean = ang
        for j in range(joints):
            lean = ang + g.uniform(.25, .62) * (1 if (j + int(ang * 7)) % 2 else -1)
            pts.append((pts[-1][0] + math.cos(lean) * step, pts[-1][1] + math.sin(lean) * step))
        widths = [max(.012, wide * (1 - .86 * j / joints)) for j in range(joints + 1)]
        heat = np.maximum(heat, polyline(u, v, pts, widths))
        if depth:
            for _ in range(depth):
                j = int(g.integers(1, joints))
                arm(*pts[j], ang + g.choice([-1, 1]) * g.uniform(.5, .95), far * g.uniform(.3, .5), widths[j] * .74, 3, depth - 1 if far > .7 else 0)

    count = 9
    for n in range(count):
        long_ = g.uniform(.86, 1.02) if n % 3 == 0 else g.uniform(.5, .84)
        arm(0, 0, (n + g.uniform(-.28, .28)) / count * 2 * math.pi, long_ * reach, (.088 if n % 3 == 0 else .062) * thick, 6, 2)
    r = np.hypot(u, v)
    if i == 0: heat = np.maximum(heat, 2.1 - r / .13)
    elif i < 3: heat = np.maximum(heat, 1.1 - r / (.2 if i == 1 else .13))
    if i == 3: heat = heat - 1.1 * clouds(u * 5 + 9, v * 5 + 9, seed + 3) ** 1.4
    return heat


def glint(t, u, v, seed):
    size = max(.05, math.sin(math.pi * min(1, (t * 7 + 1) / 8.4)))
    turn = t * .5
    x, y = np.abs(u * math.cos(turn) - v * math.sin(turn)), np.abs(u * math.sin(turn) + v * math.cos(turn))
    return 1.12 - (x ** .52 + y ** .52) ** (1 / .52) / (size * .98)


def comet(t, u, v, seed):
    """Loops. Head to the right, a torn wake behind it."""
    x = (u + 1) / 2 * 1.05
    half = .8 * np.where(x > .78, np.sqrt(np.clip(1 - ((x - .78) / .22) ** 2, 0, 1)), (x / .78) ** .8)
    tear = noise(u * 4 + t * 16 + 16, v * 2.2 + 9, seed, 16) * .8 + noise(u * 8 + t * 32 + 32, v * 4 + 9, seed + 1, 32) * .3
    return np.where(x < 1, (1.12 - np.abs(v) / (half + .02)) * (.35 + .85 * x) - tear * (1 - x) * .95, 0)


def arrow(t, u, v, seed):
    """Loops. An arrow made of fire: a hot leaf-shaped head, a thin shaft, flames blown back along it."""
    x = (u + 1) / 2 * 1.03
    shaft = np.where((x > .1) & (x < .8), 1.25 - np.abs(v) / (.13 + .1 * x), 0)
    head = np.where((x > .66) & (x < 1), 1.35 - np.abs(v) / (.62 * np.minimum((x - .64) / .1, (1 - x) / .24) + .01), 0)
    flow = noise(x * 4 + t * 8 + 16, v * 2.4 + 9, seed, 8) * .75 + noise(x * 8 + t * 16 + 32, v * 4.8 + 9, seed + 1, 16) * .35
    fire = np.where(x < .92, 1.08 - np.abs(v) / (.16 + .78 * np.sin(math.pi * np.clip(x / .92, 0, 1)) ** .8) - flow * (1.15 - .55 * x), 0)
    return np.maximum.reduce([shaft, head, fire])


def splash(t, u, v, seed):
    """A wet hit: the drop flattens, a crown of blobs flies out and falls."""
    g = np.random.default_rng(seed)
    k = out(t, 1.8)
    heat = 1.2 - np.hypot(u / (.2 + .42 * k), v / (.3 * (1 - k) + .1)) if t < .72 else np.zeros_like(u)
    for i in range(11):
        a = (i + g.uniform(-.3, .3)) / 11 * 2 * math.pi
        speed, size = g.uniform(.6, .98), g.uniform(.09, .17)
        x, y = math.cos(a) * speed * k, math.sin(a) * speed * k * .85 + .22 * k - .5 * t * t
        rad = size * (1.15 - .85 * t)
        lead = 1 - np.hypot(u - x, v - y) / max(.02, rad)
        tail = polyline(u, v, [(x * .72, y * .72 + .03), (x, y)], [rad * .25, rad * .75]) if t < .6 else 0
        heat = np.maximum(heat, np.maximum(lead * 1.5, tail))
    return heat


def bubble(t, u, v, seed):
    """Swells, shines, pops."""
    if t < .72:
        size = .3 + .5 * out(t / .72, 1.6)
        r = np.hypot(u, v)
        skin = 1.05 - np.abs(r - size) / .13
        shine = 1.2 - np.hypot(u + size * .38, v - size * .4) / (size * .28)
        return np.maximum.reduce([skin * .72, np.where(r < size, .27, 0), shine])
    k = (t - .72) / .28
    a, r = np.arctan2(v, u), np.hypot(u, v)
    dots = (np.cos(a * 7) > .55) * (1.1 - np.abs(r - .72 - .2 * k) / (.12 * (1.2 - k)))
    return dots * .8


def clap(t, u, v, seed):
    """Two palms meet: a four-pointed flash, a thin ring, and short lines the sound throws ahead of it."""
    r, a = np.hypot(u, v), np.arctan2(v, u)
    front = .14 + .52 * out(t)
    lines = shards(min(1, .22 + .78 * t), u, v, seed, 8, .1, .01)
    lines = np.where(r > front + .07, lines, 0)
    size = max(0, .74 * (1 - t * 2.1))
    heart = 1.3 - (np.abs(u) ** .56 + np.abs(v) ** .56) ** (1 / .56) / (size + .01) if size > .04 else 0
    brush = around(a, 5, seed + 1)
    ring = 1.12 - np.abs(r - front) / ((.022 + .05 * brush) * (1.1 - t) + .006)
    return np.maximum.reduce([lines, np.zeros_like(u) + heart, ring - 1.5 * smooth(.35, 1, t) * (1 - brush)])


def ripple(t, u, v, seed):
    """Still water touched once: three thin rings, the first one leading."""
    r = np.hypot(u, v)
    heat = np.zeros_like(r)
    for i, (late, bright) in enumerate(((0, 1), (.2, .72), (.4, .5))):
        k = np.clip((t - late) / (1 - late), 0, 1)
        if k <= 0: continue
        size = .06 + .9 * out(k, 1.7)
        heat = np.maximum(heat, (1.05 - np.abs(r - size) / (.05 + .012 * i)) * bright * (1.05 - .75 * k))
    drop = 1.1 - r / (.2 * (1 - t * 3)) if t < .3 else 0
    return np.maximum(heat, drop)


def lens(t, u, v, seed):
    """Loops. A curved skin of space around something that hangs in it: two arcs of light, slowly turning."""
    r, a = np.hypot(u, v), np.arctan2(v, u)
    turn = 2 * math.pi * t
    arcs = np.clip(np.cos(2 * a - turn) * 1.4 - .3, 0, 1)
    skin = (1.05 - np.abs(r - .82) / .07) * arcs
    inner = (1 - np.abs(r - .58) / .05) * np.clip(np.cos(2 * a + turn + 1.2) * 1.4 - .55, 0, 1) * .7
    return np.maximum(skin, inner)


def column(t, u, v, seed):
    """Someone was here: a slit of light, open for a moment, and upright slivers that slide away from it to both sides."""
    i = min(7, round(t * 7))
    wide, tall = [.07, .2, .26, .2, .13, .08, .05, .025][i], [.5, .86, 1, 1, .98, .9, .76, .5][i]
    heat = np.where(np.abs(v) < tall, 1.2 - np.abs(u) / (wide * np.clip(1 - (v / tall) ** 2, 0, 1) ** .8 + .006), 0)
    g = np.random.default_rng(seed)
    for n in range(12):
        side = -1 if n % 2 else 1
        far, y, half = g.uniform(.2, .8), g.uniform(-.55, .6), g.uniform(.12, .4) * (1.05 - .75 * t)
        x = side * (.05 + far * out(t, 1.8))
        heat = np.maximum(heat, polyline(u, v, [(x, y - half), (x, y), (x, y + half)], [.006, .045 * (1.1 - t), .006]) * (1.15 - .7 * t) * (t > .05))
    return heat


def wisp(t, u, v, seed):
    """A strand of energy that uncurls and frays."""
    x = (u + 1) / 2
    curve = .5 * np.sin(2.6 * x * math.pi * (.55 + .45 * t) + t * 2.2) * (1 - .3 * x)
    wide = .3 * np.sin(math.pi * np.clip(x * .96 + .02, 0, 1)) ** .8 * (1.1 - .6 * t)
    shown = smooth(0, .15, t * 4 + .1 - x)
    fray = clouds(u * 3 + 9 - t * 2, v * 3 + 9, seed) * (.1 + 1.1 * t)
    return (1.1 - np.abs(v - curve) / (wide + .015)) * shown - fray


def cracks(t, u, v, seed, spokes=8, web=False):
    """Seen from above. Four frames: it runs outward and stays; the particle's own tint lets it cool and fade."""
    g = np.random.default_rng(seed)
    r, a = np.hypot(u, v), np.arctan2(v, u)
    reach = [.3, .62, .92, 1.1][round(t * 3)]
    heat = np.zeros_like(u)
    ends = []
    for i in range(spokes):
        ang = (i + g.uniform(-.28, .28)) / spokes * 2 * math.pi
        far = g.uniform(.72, .98) if not web else .97
        pts, joints = [(0, 0)], 6 if not web else 5
        for j in range(1, joints + 1):
            d = far * j / joints
            off = (0 if web else .55) * g.uniform(-1, 1) * .16 + (g.uniform(-.03, .03) if web else 0)
            pts.append((math.cos(ang) * d - math.sin(ang) * off * d ** .5, math.sin(ang) * d + math.cos(ang) * off * d ** .5))
        ends.append(pts)
        w = (.05 if not web else .032)
        heat = np.maximum(heat, polyline(u, v, pts, [w * (1.25 - .85 * j / joints) for j in range(joints + 1)]))
        if not web:
            x, y = pts[3]
            side = ang + g.choice([-1, 1]) * g.uniform(.5, .9)
            heat = np.maximum(heat, polyline(u, v, [(x, y), (x + math.cos(side) * .2, y + math.sin(side) * .2), (x + math.cos(side + .4) * .34, y + math.sin(side + .4) * .34)], [.035, .026, .01]))
    if web:
        for j in range(1, 6):
            for i in range(spokes):
                p, q = ends[i][j], ends[(i + 1) % spokes][j]
                m = ((p[0] + q[0]) / 2 * .9, (p[1] + q[1]) / 2 * .9)
                heat = np.maximum(heat, polyline(u, v, [p, m, q], [.026, .02, .026]))
    heat = np.where(r < reach * (.92 + .08 * around(a, 9, seed)), heat, 0)
    glow = [1.25, 1.2, 1.1, 1][round(t * 3)]
    return np.where(heat > 0, np.clip(heat, 0, 1) * glow * np.where((r > reach - .22) & (t < .9), 1.25, 1), 0)


def beam(t, u, v, seed):
    """One length of a torn passage. Its ends fray, so lengths laid over each other show no seam. Solid, then ribbons, then threads."""
    x = (u + 1) * 2 + 4 - 3 * t
    side = np.where(v > 0, 3.5, 7.5)
    swell = .5 * noise(x, side, seed, 4) + .3 * noise(x * 2, side, seed + 1, 8)
    wide = [.84, .92, .86, .74, .6, .46, .34, .22][min(7, round(t * 7))] * (.72 + .6 * swell)
    body = 1.32 - np.abs(v) / (wide + .02)
    # long streaks that run with the flow; they part first where they are thin
    streaks = noise(x, v * 6 + 40, seed + 2, 4) * .6 + noise(x * 2, v * 11 + 40, seed + 3, 8) * .4
    fray = smooth(.68, 1, np.abs(u)) * (.25 + 1.9 * noise(u * 2 + 9, v * 8 + 40, seed + 4, 16))
    return np.minimum(body, 1.12) - (streaks - .3) * (.5 + .9 * t) - .35 * smooth(.55, 1, t) - fray


# ---------------------------------------------------------------- sheets
# sheet -> [(book, picture, palette, seed, cell height, options)]; cells are 64 wide; ground marks are 128 and have four frames
SHEETS = {
    "bf": [("storm", storm, "bf_line", 3, 128), ("crack", cracks, "bf_line", 21, 128), ("flare", flare, "bf_flare", 1, 64), ("ring", shock, "bf_line", 5, 64),
           ("flame", flame, "bf", 9, 64),
           ("bolt_a", bolt, "bf_line", 11, 16), ("bolt_b", bolt, "bf_line", 12, 16), ("bolt_c", bolt, "bf_line", 13, 16), ("bolt_d", bolt, "bf_line", 14, 16)],
    "red": [("blast", blast, "red", 31, 64), ("flare", flare, "red", 1, 64), ("ring", shock, "red", 33, 64), ("orb", orb, "red", 34, 64),
            ("shards", shards, "red", 38, 64), ("comet", comet, "red", 35, 32), ("wisp", wisp, "red", 36, 32), ("crack", cracks, "red", 37, 128)],
    "blue": [("swirl", swirl, "blue", 41, 64), ("implode", implode, "blue", 42, 64), ("ring", shock, "blue", 43, 64), ("orb", orb, "blue", 44, 64),
             ("wisp", wisp, "blue", 45, 32), ("glint", glint, "blue", 46, 32), ("column", column, "blue", 47, 64), ("shards", shards, "blue", 48, 64)],
    "purple": [("orb", orb, "purple", 51, 64), ("shards", shards, "purple", 52, 64), ("ring", shock, "purple", 53, 64), ("implode", implode, "purple", 54, 64),
               ("wisp", wisp, "purple", 55, 32), ("bolt_a", bolt, "purple", 56, 16), ("bolt_b", bolt, "purple", 57, 16), ("beam", beam, "purple", 59, 64),
               ("flare", flare, "purple", 58, 64), ("blast", blast, "purple", 60, 64)],
    "shrine": [("crescent", crescent, "bone", 61, 64), ("cut", cut, "bone", 62, 16), ("glint", glint, "bone", 63, 32),
               ("web", lambda t, u, v, s: cracks(t, u, v, s, 10, True), "bone", 65, 128)],
    "fire": [("flame", flame, "fire", 71, 64), ("blast", blast, "fire", 72, 64), ("ring", shock, "fire", 73, 64), ("arrow", arrow, "fire", 74, 32),
             ("flare", flare, "fire", 76, 64), ("orb", orb, "fire", 78, 64), ("crack", cracks, "fire", 77, 128)],
    "teal": [("clap", clap, "teal", 81, 64), ("column", column, "teal", 82, 64), ("ring", shock, "teal", 83, 64), ("glint", glint, "teal", 84, 32)],
    "acid": [("splash", splash, "acid", 91, 64), ("bubble", bubble, "acid", 92, 32), ("ring", shock, "acid", 93, 64)],
    "soft": [("smoke", smoke, None, 101, 64), ("puff", smoke, None, 104, 32), ("ripple", ripple, "pale", 1, 64), ("lens", lens, "pale", 2, 64),
             ("glint", glint, "pale", 3, 32), ("flare", flare, "pale", 6, 32), ("gold", glint, "gold", 4, 32), ("gold_ring", shock, "gold", 105, 64), ("curse", blast, "curse", 106, 64),
             ("curse_wisp", wisp, "curse", 107, 32), ("gold_wisp", wisp, "gold", 108, 32)],
}


# Long, low pictures: 64 across although they are only 16 or 32 high.
WIDE = {"arrow", "comet", "wisp", "curse_wisp", "gold_wisp"}


def layout():
    """(sheet, book) -> dict(y, w, h, frames, height of the sheet)"""
    where = {}
    for sheet, books in SHEETS.items():
        y = 0
        for name, *_, tall in books:
            wide = 64 if tall == 16 or name in WIDE else tall
            where[sheet, name] = dict(y=y, w=wide, h=tall, frames=4 if tall == 128 else FRAMES)
            y += tall
        total = 2 ** math.ceil(math.log2(y))
        for name, *_ in books: where[sheet, name]["height"] = total
    return where


BOOKS = layout()


def register(sheet, books, palettes=None, wide=()):
    """A sheet of somebody else's module (particles_<creature>.py): the same rows as in SHEETS. Colours go into PALETTES, long low pictures into WIDE."""
    assert sheet not in SHEETS, sheet
    for name, tones in (palettes or {}).items():
        assert name not in PALETTES, name
        PALETTES[name] = tones
    WIDE.update(wide)
    SHEETS[sheet] = books
    BOOKS.update({k: v for k, v in layout().items() if k[0] == sheet})
    assert max(v["height"] for k, v in BOOKS.items() if k[0] == sheet) <= 512, f"{sheet}: the sheet is too high"


FINE = 3  # samples per pixel, each way: lines one or two pixels wide come out whole instead of dotted


def coarse(x):
    h, w = x.shape
    return x.reshape(h // FINE, FINE, w // FINE, FINE).mean((1, 3))


def draw_sheet(sheet):
    books = SHEETS[sheet]
    image = np.zeros((BOOKS[sheet, books[0][0]]["height"], WIDTH, 4), np.uint8)
    for name, picture, palette, seed, _ in books:
        at = BOOKS[sheet, name]
        u, v = grid(at["w"] * FINE, at["h"] * FINE)
        for i in range(at["frames"]):
            t = i / FRAMES if picture in (swirl, orb, flame, comet, arrow, lens) else i / (at["frames"] - 1)
            heat = picture(t, u, v, seed)
            if palette: frame = paint(coarse(np.clip(heat, 0, 2)), palette)
            else:
                tone, solid = coarse(heat[0]) / np.maximum(coarse((heat[0] > 0) * 1.), .01), coarse(heat[1])
                frame = np.dstack([np.round(np.round(tone * 8) / 8 * 255).astype(np.uint8)] * 3 + [np.round(np.round(solid * 4) / 4 * 255).astype(np.uint8)])
            image[at["y"]:at["y"] + at["h"], i * at["w"]:(i + 1) * at["w"]] = frame
    Image.fromarray(image).save(TEX / f"jjk_fx_{sheet}.png", optimize=True)


def draw_all(sheets=None):
    TEX.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(4) as pool: list(pool.map(draw_sheet, sheets or SHEETS))


if __name__ == "__main__":
    draw_all()
    for file in sorted(TEX.glob("jjk_fx_*.png")): print(file.name, Image.open(file).size, file.stat().st_size)

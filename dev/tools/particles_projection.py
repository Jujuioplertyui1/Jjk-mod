"""Projection Sorcery in glass: panes that hang across a way, shards with a bevel, white starbursts, rings of pressure, a countdown dial.

The people in it are no particles any more. They are models (make_glass.py): the player, cast in cyan glass. What is left of them here is the
silhouette, for icons, for the cards in the hand and for the pictures on the film of the palace. Everything is white and grey and gets its colour from the particle.
How the kit works is written in particle_kit.py.
"""
import math

import numpy as np

from flipbooks import around, clouds, noise, polyline, smooth
from particle_kit import ALONG, ANY, FACING, FLAT, GROW, R1, R2, R3, R4, S, STREAM, T, V, box, curve, disc, p, point, sphere
from particles_limitless import AWAY, STILL, TINTED, WHOLE, tinted

TAU, D = 2 * math.pi, math.pi / 180
INK = .15  # how dark a line on film is


# ---------------------------------------------------------------- figures: a player built of blocks, seen from the side
def capsule(u, v, a, b, r0, r1):
    (ax, ay), (bx, by) = a, b
    dx, dy = bx - ax, by - ay
    k = np.clip(((u - ax) * dx + (v - ay) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
    return np.hypot(u - ax - dx * k, v - ay - dy * k) - (r0 + (r1 - r0) * k)


def reach(at, degrees, far):
    """A point `far` away; 0 degrees hangs straight down, positive swings forward (to the right)."""
    return at[0] + math.sin(degrees * D) * far, at[1] - math.cos(degrees * D) * far


def block(u, v, root, degrees, long, wide):
    """A box that hangs from `root`: how far a point lies outside it, and how far across it (-1 to 1)."""
    s, c = math.sin(degrees * D), math.cos(degrees * D)
    along, across = (u - root[0]) * s - (v - root[1]) * c, (u - root[0]) * c + (v - root[1]) * s
    return np.maximum(np.abs(along - long / 2) - long / 2, np.abs(across) - wide / 2), across / wide * 2 + along


def figure(u, v, hip, lean, legs, arms, seed, face=0.):
    """The player model in glass: legs and arms are pairs of angles, the far ones first; a limb of that model does not bend, so it takes the middle of the two."""
    tone, solid = np.zeros_like(u), np.zeros_like(u)

    def lay(d, across, fill):
        nonlocal tone, solid
        inside, rim = d < 0, (d > -.045) & (d < 0)
        shine = np.abs(across - .35) < .16
        tone = np.where(rim | (inside & shine), 1, np.where(inside, fill, tone)); solid = np.where(inside, 1, solid)

    unit = .055  # a pixel of the skin
    mid = lambda pair: pair[0] * .62 + pair[1] * .38
    shoulder = reach(hip, 180 - lean, 10.4 * unit)
    neck = reach(hip, 180 - lean, 12 * unit)
    lay(*block(u, v, hip, mid(legs[0]), 12 * unit, 4 * unit), .52)
    lay(*block(u, v, shoulder, mid(arms[0]), 11 * unit, 4 * unit), .52)
    lay(*block(u, v, hip, 180 - lean, 12 * unit, 4.6 * unit), .72)
    lay(*block(u, v, hip, mid(legs[1]), 12 * unit, 4 * unit), .8)
    lay(*block(u, v, neck, 180 - lean - face, 8 * unit, 8 * unit), .8)
    lay(*block(u, v, shoulder, mid(arms[1]), 11 * unit, 4 * unit), .88)
    return np.stack([tone, solid * (np.maximum(np.abs(u), np.abs(v)) < .985)])


def stride(t, u, v, seed):
    """Eight pictures of a run, low and long."""
    a = round(t * 7) / 8 * TAU
    leg = lambda k: (12 + 50 * math.cos(k), 12 + 50 * math.cos(k) - 26 - 82 * max(0., -math.sin(k + .45)))
    arm = lambda k: (4 - 48 * math.cos(k), 4 - 48 * math.cos(k) + 84)
    return figure(u, v, (-.14, -.08 + .05 * math.cos(2 * a)), 27, (leg(a + math.pi), leg(a)), (arm(a + math.pi), arm(a)), seed + round(t * 7), -14)


POSES = [  # hip, lean, (far leg, near leg), (far arm, near arm), head
    ((0, -.07), 2, ((-9, -9), (11, 6)), ((-14, 26), (22, 64)), 4),              # 0 waits, one hand raised
    ((-.16, -.24), 24, ((-52, -64), (68, 4)), ((-58, -10), (92, 90)), -14),     # 1 palm forward
    ((-.2, -.06), -24, ((-6, -16), (96, 88)), ((-60, 24), (36, 118)), 22),      # 2 kick
    ((-.1, -.42), -34, ((70, 18), (84, 82)), ((-56, -30), (52, 112)), 30),      # 3 slides
    ((-.05, .06), 14, ((-34, -108), (74, -26)), ((-96, -60), (120, 156)), -8),  # 4 leaps
    ((.02, -.07), -9, ((-16, -20), (20, 8)), ((-30, 8), (8, 150)), 12),         # 5 leans back, unimpressed
    ((-.14, -.18), 34, ((-46, -70), (50, -8)), ((-110, -70), (66, 30)), -20),   # 6 strikes down
    ((-.16, -.5), 38, ((-20, -104), (98, -6)), ((-60, -36), (34, 12)), -26),    # 7 one hand on the ground
]


def pose(t, u, v, seed):
    """Eight key frames that have nothing to do with each other."""
    k = round(t * 7)
    hip, lean, legs, arms, face = POSES[k]
    return figure(u, v, hip, lean, legs, arms, seed + k, face)


def small(picture, k, size, seed=801):
    """One of these figures for icons and models, `size` pixels large: where somebody is, and which of that lies in the shade."""
    u, v = np.meshgrid((np.arange(size * 6) + .5) / size / 3 - 1, 1 - (np.arange(size * 6) + .5) / size / 3)
    tone, solid = picture(k / 7, u, v, seed)
    mean = lambda x: x.reshape(size, 6, size, 6).mean((1, 3))
    paper = tone > .4
    return mean(solid) > .42, mean(tone * paper) < .8 * mean(paper * 1.) + .02


# ---------------------------------------------------------------- film and glass
def film(t, u, v, seed):
    """One of the twenty-four frames: a thin plate of glass that stands across the way. A light wanders over it from picture to picture."""
    k = round(t * 7)
    x, y = np.abs(u) / .9, np.abs(v) / .96
    inside, edge = np.maximum(x, y) < 1, np.minimum((1 - x) * .9, (1 - y) * .96)
    outer, bevel, inner = edge < .035, (edge >= .035) & (edge < .115), (edge >= .115) & (edge < .14)
    light = np.abs((u + v * .5 - (-1.6 + .45 * k)) % 2.6 - .3)
    lit = (light < .1) | (np.abs(light - .2) < .03)
    # the upper left bevel catches the sky, the lower right one lies in the shade
    sky = (v * .94 - u) > 0
    tone = np.where(outer | inner, 1, np.where(bevel, np.where(sky, .95, .55), 1))
    solid = np.where(outer, 1, np.where(inner, .75, np.where(bevel, .5, np.where(lit, .25, 0))))
    return np.stack([tone * inside, solid * inside])


def leader(t, u, v, seed):
    """The dial that counts down before a film begins. Its hand goes round once in the eight pictures."""
    r, turn = np.hypot(u, v), np.arctan2(u, v) % TAU / TAU
    k = (round(t * 7) + 1) / 8
    past = turn < k
    ring = (np.abs(r - .9) < .025) | (np.abs(r - .72) < .02)
    cross = ((np.abs(u) < .014) | (np.abs(v) < .014)) & (r < .97)
    a = k * TAU
    hand = (np.abs(u * math.cos(a) - v * math.sin(a)) < .024) & (u * math.sin(a) + v * math.cos(a) > 0) & (r < .9)
    disc = r < .93
    tone = np.where(hand | ring | cross, 1, np.where(past, .9, .6))
    return np.stack([tone * (disc | cross), np.where(hand | ring, 1, np.where(cross, .75, np.where(past, .5, .25))) * (disc | cross)])


SEGMENTS = {"3": "abcdg", "2": "abged", "1": "bc"}


def digit(t, u, v, seed):
    """3, 2, 1 as they are stencilled onto a leader, then five crosses and ticks of a grease pencil."""
    k = round(t * 7)
    heat = np.zeros_like(u)
    if k < 3:
        spots = {"a": ((-.42, .78), (.42, .78)), "b": ((.42, .78), (.42, 0)), "c": ((.42, 0), (.42, -.78)), "d": ((-.42, -.78), (.42, -.78)), "e": ((-.42, 0), (-.42, -.78)), "g": ((-.42, 0), (.42, 0))}
        for s in SEGMENTS["321"[k]]: heat = np.maximum(heat, polyline(u, v, spots[s], [.2, .2]))
        if k == 2: heat = np.maximum(heat, polyline(u - .4, v, [(.0, .78), (-.3, .5)], [.17, .15]))
    else:
        g = np.random.default_rng(seed + k)
        for i in range(2): heat = np.maximum(heat, polyline(u, v, [(g.uniform(-.8, -.4), g.uniform(-.7, .7)), (g.uniform(-.1, .1), g.uniform(-.2, .2)), (g.uniform(.4, .8), g.uniform(-.7, .7))], [.05, .12, .04]))
    return np.stack([np.where(heat > .42, 1, INK) * (heat > 0), (heat > 0) * 1.])


def shard(t, u, v, seed):
    """Eight splinters of thick glass: a face, a bevel all round it that is bright on the side of the sky, and one glint."""
    k = round(t * 7)
    g = np.random.default_rng(seed + k)
    n = int(g.integers(3, 6))
    at = np.sort(g.uniform(0, TAU, n) * .4 + np.arange(n) / n * TAU * .9)
    pts = [(math.cos(a) * g.uniform(.6, .97), math.sin(a) * g.uniform(.6, .97)) for a in at]
    d, bright = np.full_like(u, -9.), np.zeros_like(u)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        long = math.hypot(x1 - x0, y1 - y0) + 1e-6
        nx, ny = (y1 - y0) / long, -(x1 - x0) / long
        e = (u - x0) * nx + (v - y0) * ny
        bright = np.where(e > d, ny * .8 - nx * .5, bright); d = np.maximum(d, e)
    inside, rim, bevel = d < 0, (d > -.07) & (d < 0), d > -.24
    glint = np.abs(u * .8 + v * .6 - .1) < .07
    tone = np.where(rim, 1, np.where(bevel, .72 + .28 * np.clip(bright, -1, 1), np.where(glint, 1, .8)))
    return np.stack([tone * inside, np.where(rim, 1, np.where(bevel | glint, .75, .5)) * inside])

def cell(t, u, v, seed):
    """Small square panes that tumble: from flat on to nearly edge on, with the light in another corner each time."""
    k = round(t * 7)
    thin, a = (1, .86, .6, .3, .16, .4, .7, .94)[k], (12 + 23 * k) * D
    x, y = (u * math.cos(a) + v * math.sin(a)) / (.68 * thin), (-u * math.sin(a) + v * math.cos(a)) / .68
    edge = 1 - np.maximum(np.abs(x), np.abs(y))
    inside, rim = edge > 0, edge < .22
    glint = np.abs(x + y - .7 + .2 * k) < .2
    return np.stack([np.where(rim | glint, 1, .74) * inside, np.where(rim, 1, np.where(glint, .75, .5)) * inside])

def strip(t, u, v, seed):
    """A piece of film that runs along: 64 long, 16 high."""
    k = round(t * 7) / 8
    along = (u + 1) * 32 / 8  # one hole every eight pixels
    body = np.abs(v) < .86
    hole = (np.abs(np.abs(v) - .62) < .15) & (np.abs((along - k) % 1 - .5) < .26)
    frame = (np.abs(v) < .34) & (np.abs((along / 2 - k / 2) % 1 - .5) < .42)
    grey = .55 + .4 * noise(np.floor(along / 2 - k / 2) * 3.7 + 9, v * 0 + .5, seed)
    return np.stack([np.where(hole, 1, np.where(frame, grey, .13)) * body, body * 1.])


def slash(t, u, v, seed):
    """What the film does to whoever moves: a cut as straight as an editor's."""
    k = min(1, t * 4 + .3)
    long = smooth(-1.02 + 0, -.6, u) * (1 - smooth(.5, 1, u)) * (u < -1 + 2.1 * k)
    wide = .62 * long * (1 - t) ** 1.2 + .02
    d = np.abs(v + .12 * u) / np.maximum(wide, .001)
    on = (d < 1) & (long > .02)
    return np.stack([np.where(d < .5, 1, INK) * on, on * 1.])


def hit(t, u, v, seed):
    """A blow: a hard white star of eight long and eight short points that opens at once and goes thin from the middle outward."""
    k = round(t * 7)
    g, r, a = np.random.default_rng(seed), np.hypot(u, v), np.arctan2(v, u)
    first, last, wide = max(0, .13 * (k - 1.5)), min(.97, .62 + .1 * k), .2 * (1 - t) ** 1.3 + .015
    heat = np.zeros_like(u)
    for i in range(16):
        way = (i + g.uniform(-.22, .22)) / 16 * TAU
        far = last * (1 if i % 2 == 0 else .58) * g.uniform(.86, 1)
        along, across = u * math.cos(way) + v * math.sin(way), np.abs(-u * math.sin(way) + v * math.cos(way))
        need = wide * np.clip(1 - along / far, 0, 1) * (1 if i % 2 == 0 else .8)
        heat = np.maximum(heat, np.where((along > first) & (along < far), 1.25 - across / np.maximum(need, 1e-4), 0))
    core = r < .3 * (1 - t) ** 1.5
    on = (heat > .25) | core
    return np.stack([np.where(core | (heat > .5), 1, .7) * on, np.where(core | (heat > .5), 1, .75) * on])

# ---------------------------------------------------------------- the great ones: 128 pixels, four pictures
def shutter(t, u, v, seed):
    """Seven blades of glass close around somebody."""
    k, r = round(t * 3), np.hypot(u, v)
    a, open_ = np.arctan2(v, u), (.74, .46, .2, .03)[round(t * 3)]
    sides = np.stack([u * math.cos(i / 7 * TAU + .25 * k) + v * math.sin(i / 7 * TAU + .25 * k) for i in range(7)])
    d, which = sides.max(0) - open_, sides.argmax(0)
    seam = np.zeros_like(u, bool)
    for i in range(7):  # each blade lies on the next: a line from its corner outward
        at = (i + .5) / 7 * TAU + .25 * k
        cx, cy = math.cos(at) * open_ * 1.11, math.sin(at) * open_ * 1.11
        way = at + 1.0
        off = np.abs(-(u - cx) * math.sin(way) + (v - cy) * math.cos(way))
        seam |= (off < .012) & ((u - cx) * math.cos(way) + (v - cy) * math.sin(way) > 0)
    body, rim = (d > 0) & (r < .95), (np.abs(d) < .022) | (np.abs(r - .95) < .02)
    fill = .5 + .07 * (which % 4)
    return np.stack([np.where(rim | seam, 1, fill) * (body | rim), np.where(rim, 1, np.where(seam, .75, .5)) * (body | rim)])

def vapour(t, u, v, seed):
    """A ring of pressure: one hard white edge, pale air behind it, and a second, thinner ring that follows. It tears as it widens."""
    a, r = np.arctan2(v, u), np.hypot(u, v)
    k = round(t * 3)
    edge = .9 + .02 * around(a, 9, seed)
    thick = (.2, .15, .1, .06)[k]
    main, second = (r < edge) & (r > edge - thick), np.abs(r - edge + thick + .1) < .016
    hard = main & (r > edge - .035 - thick * .2)
    grain = clouds(around(a, 24, seed + 3) * 4 + r * 5, r * 6 + 3, seed + 4)
    whole = grain > .12 + .16 * k
    broken = around(a, 17, seed + 5) > .3 + .1 * k
    solid = np.where(hard, 1, np.where(main, .5 * whole, np.where(second, .5 * broken, 0)))
    return np.stack([np.where(hard, 1, .82) * (solid > 0), solid])

def corner(t, u, v, seed):
    """The marks of a viewfinder and what is inside: four stills. 0 one corner, 1 a film reel, 2 a target cross, 3 a circle of twenty-four panes."""
    k, r, a = round(t * 3), np.hypot(u, v), np.arctan2(v, u)
    if k == 0:
        arm = ((np.abs(v - .86) < .09) & (u < .95) & (u > -.35)) | ((np.abs(u - .86) < .09) & (v < .95) & (v > -.35))
        core = ((np.abs(v - .86) < .055) & (u < .92) & (u > -.32)) | ((np.abs(u - .86) < .055) & (v < .92) & (v > -.32))
        return np.stack([np.where(core, 1, INK) * arm, arm * 1.])
    if k == 1:
        spin = np.min([np.hypot(u - .56 * math.cos(i / 6 * TAU), v - .56 * math.sin(i / 6 * TAU)) for i in range(6)], 0)
        body = (r < .96) & (spin > .2) & (r > .1)
        rim = body & ((r > .9) | (spin < .235) | (np.abs(r - .26) < .02))
        return np.stack([np.where(rim, 1, .2) * body, np.where(rim, 1, .5) * body])
    if k == 2:
        on = ((np.abs(u) < .03) | (np.abs(v) < .03)) & (r > .2) & (r < .95) | (np.abs(r - .6) < .03)
        return np.stack([on * 1., on * .75])
    turn = np.abs((a / TAU * 24) % 1 - .5) * 2  # 0 in the middle of a pane, 1 between two
    edge = np.minimum((.12 - np.abs(r - .84)) / .12, (.88 - turn) / .88 * .9)
    body, rim = edge > 0, edge < .2
    glint = np.abs((r - .84) * 9 + (a / TAU * 24) % 1 * 2 - 1) < .22
    return np.stack([np.where(rim | glint, 1, .7) * body, np.where(rim, 1, np.where(glint, .75, .5)) * body])


SHEETS = {
    "projection": [("film", film, None, 831, 64), ("leader", leader, None, 833, 64)],
    "projection_bits": [("hit", hit, None, 841, 64), ("digit", digit, None, 842, 32), ("shard", shard, None, 843, 32), ("cell", cell, None, 844, 32), ("strip", strip, None, 845, 16), ("slash", slash, None, 846, 16)],
    "projection_great": [("shutter", shutter, None, 851, 128), ("vapour", vapour, None, 852, 128), ("corner", corner, None, 853, 128)],
}


# ---------------------------------------------------------------- effects. The script sends colour (r, g, b), size (s), life, and f: which picture

def build():
    still = dict(shape=point(), frame=STILL)
    # --- frames across a way or around a place
    p("projection_film", 1, WHOLE, [S, f"{S} * (variable.h ?? 1)"], "projection/film", tinted(f"(variable.a ?? 1) * {AWAY}"), **still, **FACING)
    p("projection_shutter", 1, "0.24", S, "projection_great/shutter", tinted(f"math.min(1, 5 - 5 * {T})"))
    p("projection_shard", 9, f"0.5 + {R1} * 0.5", f"{S} * (0.1 + 0.16 * {R2})", "projection_bits/shard", tinted(f"math.min(1, 3 - 3 * {T})"), box([f"0.36 * {S}", f"0.8 * {S}", f"0.36 * {S}"], (f"{V[0]} * 0.9 + {R3} - 0.5", f"0.7 * {R4}", f"{V[2]} * 0.9 + {R1} - 0.5")),
      f"(variable.speed ?? 2.6) * (0.4 + {R2})", frame=f"math.floor({R4} * 7.99)", spin=(f"{R1} * 360", f"({R3} - 0.5) * 700"), motion={"linear_acceleration": [0, -10, 0], "linear_drag_coefficient": .8})
    p("projection_cell", 5, f"0.5 + {R1} * 0.6", f"{S} * (0.12 + 0.07 * {R2})", "projection_bits/cell", tinted(f"math.min(1, 3 - 3 * {T})"), sphere(f"0.25 * {S}", "outwards"), f"(variable.speed ?? 2.2) * (0.5 + {R2})",
      fps=16, loop=True, spin=(f"{R1} * 360", f"({R3} - 0.5) * 500"), motion={"linear_acceleration": [0, -4.5, 0], "linear_drag_coefficient": 1.6}, secondary=True)
    # --- blows and speed
    p("projection_hit", 1, "variable.life ?? 0.28", S, "projection_bits/hit", tinted(), spin=ANY)
    p("projection_line", 7, f"0.12 + {R1} * 0.16", [f"{S} * (0.5 + 0.7 * {R2}) * variable.k", f"0.016 + 0.02 * {R4}"], "square", tinted(f"0.9 - 0.6 * {T}"), sphere(f"0.62 * {S}", V), f"(variable.speed ?? 9) * (0.6 + 0.7 * {R3})", curves={"k": curve([.4, 1, .6])}, **ALONG)
    p("projection_vapour", 1, "variable.life ?? 0.6", f"{S} * (0.35 + 0.65 * variable.k)", "projection_great/vapour", tinted(f"(variable.a ?? 0.9) * math.min(1, 2.5 - 2.5 * {T})"), spin=ANY, curves=GROW, **FACING)
    p("projection_mist", 6, f"0.4 + {R1} * 0.4", f"{S} * (0.2 + 0.24 * {R2}) * (0.6 + 0.7 * {T})", "soft/puff", tinted(f"0.6 * {AWAY}"), sphere(f"0.4 * {S}", "outwards"), f"{S} * (0.8 + 1.4 * {R3})", secondary=True)
    # --- signs: the dial, its numbers, the corners of a picture, a circle of film on the ground
    p("projection_dial", 1, WHOLE, S, "projection/leader", tinted("variable.a ?? 0.85"), spin=("variable.turn ?? 0", 0), **still, **FLAT)
    p("projection_digit", 1, "variable.life ?? 0.5", f"{S} * (1.25 - 0.25 * math.min(1, 5 * {T}))", "projection_bits/digit", tinted(f"math.min(1, 4 - 4 * {T})"), face="rotate_y", **still)
    p("projection_corner", 1, WHOLE, S, "projection_great/corner", tinted("variable.a ?? 1"), spin=("variable.turn ?? 0", 0), frame="0", **FLAT)
    p("projection_reel", 1, "variable.life ?? 0.7", f"{S} * (0.6 + 0.4 * variable.k)", "projection_great/corner", tinted(f"(variable.a ?? 0.9) * {AWAY}"), spin=(f"{R1} * 360", "variable.speed ?? 260"), frame=STILL, curves=GROW, **FLAT)
    # --- the palace: a strip in every neck, cuts, and what floats in the dark
    p("projection_strip", 1, WHOLE, [f"variable.l ?? 1", f"0.1 * {S}"], "projection_bits/strip", tinted("variable.a ?? 1"), **still, **ALONG)
    p("projection_slash", 2, "0.26", [f"{S} * (0.8 + 0.5 * {R2})", f"0.1 + 0.07 * {S}"], "projection_bits/slash", tinted(), sphere(f"0.22 * {S}", (f"{R1} - 0.5", f"{R2} - 0.5", f"{R3} - 0.5")), .05, face="lookat_xyz", spin=(f"{R1} * 360", 0))
    p("projection_dust", 1, f"3 + {R1} * 2.4", f"0.025 + 0.04 * {R2}", "dot", [f"0.42 + 0.4 * {R3}", f"0.3 + 0.3 * {R3}", f"0.32 + 0.3 * {R3}", f"math.min(0.85, 3 * {T}, 3 - 3 * {T})"], sphere(9, (0, 1, 0), False, (0, 4, 0)), f"0.06 + 0.2 * {R4}", trail=(5, 20, 15), bound=True)

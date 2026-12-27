"""Projection Sorcery, drawn the way an animator would: pencil figures on paper, film frames, glass panes, a countdown dial.

Figures, glass and paper are white and grey here and get their colour from the particle: cream paper for what is, blue pencil for what is planned or past.
How the kit works is written in particle_kit.py.
"""
import math

import numpy as np

from flipbooks import around, clouds, noise, polyline, smooth
from particle_kit import ALONG, ANY, FACING, FLAT, GROW, R1, R2, R3, R4, S, STREAM, T, V, box, curve, disc, p, point, sphere
from particles_limitless import AWAY, STILL, TINTED, WHOLE, tinted

TAU, D = 2 * math.pi, math.pi / 180
INK = .15  # how dark a pencil line is


# ---------------------------------------------------------------- figures: limbs are capsules, the outline is where their distance is nearly zero
def capsule(u, v, a, b, r0, r1):
    (ax, ay), (bx, by) = a, b
    dx, dy = bx - ax, by - ay
    k = np.clip(((u - ax) * dx + (v - ay) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
    return np.hypot(u - ax - dx * k, v - ay - dy * k) - (r0 + (r1 - r0) * k)


def reach(at, degrees, far):
    """A point `far` away; 0 degrees hangs straight down, positive swings forward (to the right)."""
    return at[0] + math.sin(degrees * D) * far, at[1] - math.cos(degrees * D) * far


def figure(u, v, hip, lean, legs, arms, seed, face=0.):
    """A key drawing: legs and arms are pairs (upper, lower) of angles, the far ones first. Construction lines show through, as they do in a sketch."""
    neck = reach(hip, 180 - lean, .56)
    head = reach(neck, 180 - lean - face, .2)
    wob = .012 * (noise(u * 9 + seed, v * 9, 40 + seed % 7) - .5)
    tone, solid = np.zeros_like(u), np.zeros_like(u)

    def limb(root, pair, long, thick, hand):
        joint = reach(root, pair[0], long[0])
        end = reach(joint, pair[1], long[1])
        d = np.minimum(capsule(u, v, root, joint, thick[0], thick[1]), capsule(u, v, joint, end, thick[1], thick[2]))
        if hand: d = np.minimum(d, np.hypot(u - end[0], v - end[1]) - .062)
        else: d = np.minimum(d, capsule(u, v, end, reach(end, pair[1] + 88, .13), .05, .035))
        return d

    def lay(d, paper):
        nonlocal tone, solid
        d = d + wob
        inside, line = d < 0, np.abs(d) < .021
        tone = np.where(line, INK, np.where(inside, paper, tone)); solid = np.where(line | inside, 1, solid)

    leg, arm = ((.42, .43), (.115, .085, .05)), ((.3, .29), (.072, .058, .046))
    shoulder = reach(hip, 180 - lean, .5)
    lay(limb(hip, legs[0], *leg, False), .66); lay(limb(shoulder, arms[0], *arm, True), .66)
    lay(np.minimum(capsule(u, v, hip, shoulder, .115, .15), capsule(u, v, shoulder, neck, .07, .05)), .95)
    lay(limb(hip, legs[1], *leg, False), 1)
    lay(np.hypot(u - head[0], (v - head[1]) * .92) - .148, 1)
    lay(limb(shoulder, arms[1], *arm, True), 1)
    # the cross on the head and the line of the back are only for whoever draws it
    turn = (lean + face) * D
    x, y = (u - head[0]) * math.cos(turn) - (v - head[1]) * math.sin(turn), (u - head[0]) * math.sin(turn) + (v - head[1]) * math.cos(turn)
    cross = (np.hypot(x, y) < .125) & ((np.abs(x - .045) < .012) | (np.abs(y) < .012))
    back = capsule(u, v, reach(hip, 180 - lean, -.02), reach(hip, 180 - lean, .42), 0, 0) < .012
    tone = np.where(cross | back, .5, tone)
    return np.stack([tone, solid * (np.maximum(np.abs(u), np.abs(v)) < .985)])


def stride(t, u, v, seed, turned=False):
    """Eight drawings of a run, low and long."""
    if turned: u = -u
    a = round(t * 7) / 8 * TAU
    leg = lambda k: (12 + 50 * math.cos(k), 12 + 50 * math.cos(k) - 26 - 82 * max(0., -math.sin(k + .45)))
    arm = lambda k: (4 - 48 * math.cos(k), 4 - 48 * math.cos(k) + 84)
    return figure(u, v, (-.14, -.08 + .05 * math.cos(2 * a)), 27, (leg(a + math.pi), leg(a)), (arm(a + math.pi), arm(a)), seed + round(t * 7), -14)


def turned(picture):
    return lambda t, u, v, seed: picture(t, u, v, seed, True)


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


def pose(t, u, v, seed, turned=False):
    """Eight key drawings that have nothing to do with each other."""
    k = round(t * 7)
    hip, lean, legs, arms, face = POSES[k]
    return figure(-u if turned else u, v, hip, lean, legs, arms, seed + k, face)


def behind(t, u, v, seed):
    """The same run from behind, for whoever looks along the way."""
    a = round(t * 7) / 8 * TAU
    s, rise = math.sin(a), .03 * math.cos(2 * a)
    hip, neck = (0, -.1 + rise), (.03 * s, .46 + rise)
    tone, solid = np.zeros_like(u), np.zeros_like(u)

    def lay(d, paper):
        nonlocal tone, solid
        d = d + .012 * (noise(u * 9 + seed, v * 9, 45) - .5)
        tone = np.where(np.abs(d) < .021, INK, np.where(d < 0, paper, tone)); solid = np.where((np.abs(d) < .021) | (d < 0), 1, solid)

    for side in (-1, 1):
        up = max(0., side * s)  # this leg is in the air: seen from behind the shin is short and the sole shows
        knee = (side * .13, -.45 + rise + .1 * up)
        foot = (side * .11, -.88 + .52 * up)
        lay(np.minimum(capsule(u, v, (side * .09, hip[1]), knee, .11, .085), capsule(u, v, knee, foot, .085, .05)), .8 if up > .2 else 1)
        lay(capsule(u, v, (foot[0] - .03, foot[1]), (foot[0] + .03, foot[1]), .055, .055), .6)
    lay(np.minimum(capsule(u, v, hip, (neck[0], neck[1] - .08), .15, .19), capsule(u, v, neck, (neck[0], neck[1] + .1), .06, .05)), .95)
    for side in (-1, 1):
        swing = side * -s
        elbow = (neck[0] + side * .34, neck[1] - .28 + .04 * swing)
        lay(np.minimum(capsule(u, v, (neck[0] + side * .19, neck[1] - .07), elbow, .07, .06), capsule(u, v, elbow, (elbow[0] - side * .07, elbow[1] + .2 * swing), .06, .05)), 1)
    lay(np.hypot(u - neck[0], (v - neck[1] - .23) * .92) - .15, 1)
    tone = np.where((capsule(u, v, hip, (neck[0], neck[1] - .1), 0, 0) < .012), .5, tone)
    return np.stack([tone, solid])


def small(picture, k, size, seed=801):
    """One of these drawings for icons and models, `size` pixels large: where somebody is, and which of that lies in the shade."""
    u, v = np.meshgrid((np.arange(size * 6) + .5) / size / 3 - 1, 1 - (np.arange(size * 6) + .5) / size / 3)
    tone, solid = picture(k / 7, u, v, seed)
    mean = lambda x: x.reshape(size, 6, size, 6).mean((1, 3))
    paper = tone > .4
    return mean(solid) > .42, mean(tone * paper) < .82 * mean(paper * 1.) + .02


# ---------------------------------------------------------------- film and glass
def holes(u, v, shift, pitch=.25, at=.88, wide=.052, high=.062):
    """The two rows along the edges that pull a film along."""
    return (np.abs(np.abs(u) - at) < wide) & (np.abs((v + shift) % pitch - pitch / 2) < high)


def film(t, u, v, seed):
    """One frame of a film, empty in the middle. From picture to picture its holes move on."""
    shift = round(t * 7) / 8 * .25
    edge = (np.abs(u) > .76) | (np.abs(v) > .9)
    rim = (np.abs(np.abs(u) - .755) < .018) & (np.abs(v) < .9) | (np.abs(np.abs(v) - .895) < .02) & (np.abs(u) < .77)
    hole = holes(u, v, shift)
    return np.stack([np.where(hole | rim, 1, .13) * edge.clip(0, 1) + rim * .0, np.where(hole, .5, np.where(rim, 1, .75)) * (edge | rim)])


CRACKS = [((.1, .24), (.62, .9)), ((.1, .24), (-.7, .62)), ((.1, .24), (.7, -.2)), ((.1, .24), (-.35, -.96)), ((.1, .24), (.42, -.94)), ((.1, .24), (-.72, -.18)), ((.1, .24), (-.06, .97))]


def pane(t, u, v, seed):
    """The glass somebody is a picture in: 0 the flash, 1-4 a light that slides over it, 5-7 cracks."""
    k, g = round(t * 7), np.random.default_rng(seed)
    inside, border = (np.abs(u) < .86) & (np.abs(v) < .985), (np.abs(u) > .66) & (np.abs(u) < .86)
    hole = holes(u, v, 0, .25, .76, .05, .06)
    line = (np.abs(np.abs(u) - .66) < .02) | (np.abs(np.abs(v) - .955) < .022)
    if k == 0: return np.stack([np.where(border & ~hole, .4, 1.) * inside, .75 * inside])
    shine = np.abs(u + v * .45 - (-1.1 + .55 * k)) if k < 5 else np.full_like(u, 9)
    solid = np.where(shine < .1, .75, np.where((shine < .2) | (np.abs(shine - .3) < .025), .5, .25))
    tone = np.ones_like(u)
    if k >= 5:
        crack = np.zeros_like(u)
        for i, (a, b) in enumerate(CRACKS[:2 * (k - 4) + 1]):
            mid = [(a[j] + b[j]) / 2 + g.uniform(-.14, .14) for j in (0, 1)]
            crack = np.maximum(crack, polyline(u, v, [a, mid, b], [.035, .026, .012]))
            if k > 5: crack = np.maximum(crack, polyline(u, v, [mid, (mid[0] + g.uniform(-.4, .4), mid[1] + g.uniform(-.4, .4))], [.022, .008]))
        solid = np.where(crack > .1, 1, solid); tone = np.where(crack > .45, 1, np.where(crack > .1, INK, tone))
    solid = np.where(border, np.where(hole, .5, .75), solid); tone = np.where(border, np.where(hole, 1, .13), tone)
    return np.stack([np.where(line, 1, tone) * inside, np.where(line, 1, solid) * inside])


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
    tone = np.where(hand | ring, INK, np.where(cross, .3, np.where(past, .62, 1)))
    return np.stack([tone * (disc | cross), np.where(hand | ring, 1, .75) * (disc | cross)])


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
    """Eight splinters of such a pane, some with a piece of its border."""
    k = round(t * 7)
    g = np.random.default_rng(seed + k)
    n = int(g.integers(3, 6))
    at = np.sort(g.uniform(0, TAU, n) * .4 + np.arange(n) / n * TAU * .9)
    pts = [(math.cos(a) * g.uniform(.55, .95), math.sin(a) * g.uniform(.55, .95)) for a in at]
    d = np.full_like(u, -9.)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        long = math.hypot(x1 - x0, y1 - y0) + 1e-6
        d = np.maximum(d, ((u - x0) * (y1 - y0) - (v - y0) * (x1 - x0)) / long)
    inside, rim = d < 0, np.abs(d) < .1
    dark = (u * math.cos(k) + v * math.sin(k) > .22) & (k % 2 == 0)
    hole = dark & (np.abs((u * math.sin(k) - v * math.cos(k)) % .5 - .25) < .11)
    return np.stack([np.where(rim & inside, 1, np.where(dark & ~hole, .13, .86)) * inside, np.where(rim, 1, np.where(dark & ~hole, .75, .5)) * inside])


def cell(t, u, v, seed):
    """Single frames cut out of a film, each with something else on it."""
    k = round(t * 7)
    body, inner = (np.abs(u) < .84) & (np.abs(v) < .7), (np.abs(u) < .5) & (np.abs(v) < .56)
    hole = (np.abs(np.abs(u) - .67) < .08) & (np.abs((v + .7) % .35 - .175) < .09)
    mark = figure(u * 1.75, v * 1.7, *POSES[k][:1], POSES[k][1], POSES[k][2], POSES[k][3], seed, POSES[k][4])
    tone = np.where(inner, np.where(mark[0] > 0, np.where(mark[0] < .3, INK, .74), 1), np.where(hole, 1, .13))
    return np.stack([tone * body, body * 1.])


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
    """An impact in pencil: a blot, then only strokes that point away from it, every drawing done anew."""
    k = round(t * 7)
    g, r = np.random.default_rng(seed + k), np.hypot(u, v)
    heat = np.zeros_like(u)
    first, last = .16 + .09 * k, .5 + .07 * k
    for i in range(15):
        a = (i + g.uniform(-.3, .3)) / 15 * TAU
        s, e = first + g.uniform(-.06, .06), min(.97, last + g.uniform(-.12, .3))
        if e > s: heat = np.maximum(heat, polyline(u, v, [(math.cos(a) * s, math.sin(a) * s), (math.cos(a) * (s + e) / 2, math.sin(a) * (s + e) / 2), (math.cos(a) * e, math.sin(a) * e)], [.012, .07 * (1 - t) + .02, .008]))
    core = r < .3 * (1 - t) ** 1.5 * (.85 + .3 * around(np.arctan2(v, u), 9, seed + k))
    return np.stack([np.where(core, 1, np.where(heat > .5, 1, INK)) * ((heat > .02) | core), ((heat > .02) | core) * 1.])


# ---------------------------------------------------------------- the great ones: 128 pixels, four pictures
def shutter(t, u, v, seed):
    """Seven blades close around somebody."""
    k, r = round(t * 3), np.hypot(u, v)
    a, open_ = np.arctan2(v, u), (.74, .46, .2, .03)[round(t * 3)]
    d = np.max([u * math.cos(i / 7 * TAU + .25 * k) + v * math.sin(i / 7 * TAU + .25 * k) for i in range(7)], 0) - open_
    seam = np.zeros_like(u, bool)
    for i in range(7):  # each blade lies on the next: a line from its corner outward
        at = (i + .5) / 7 * TAU + .25 * k
        cx, cy = math.cos(at) * open_ * 1.11, math.sin(at) * open_ * 1.11
        way = at + 1.0
        off = np.abs(-(u - cx) * math.sin(way) + (v - cy) * math.cos(way))
        seam |= (off < .012) & ((u - cx) * math.cos(way) + (v - cy) * math.sin(way) > 0)
    body, rim = (d > 0) & (r < .95), (np.abs(d) < .022) | (np.abs(r - .95) < .02)
    return np.stack([np.where(rim, 1, np.where(seam, .62, .16 + .05 * np.sin(a * 7))) * (body | rim), np.where(rim, 1, .75) * (body | rim)])


def vapour(t, u, v, seed):
    """The collar of cloud around something faster than sound. It tears as it widens."""
    a, r = np.arctan2(v, u), np.hypot(u, v)
    puff = around(a, 14, seed) * .6 + around(a, 29, seed + 1) * .4
    outer, inner = .78 + .2 * puff, .56 + .1 * around(a, 11, seed + 2) + .1 * t
    ring = (r < outer) & (r > inner)
    k = (r - inner) / np.maximum(outer - inner, .01)
    grain = clouds(around(a, 24, seed + 3) * 4 + r * 5, r * 6 + 3, seed + 4)
    torn = grain > .2 + .3 * t
    return np.stack([np.where(k > .62, 1, np.where(k > .25, .88, .74)) * ring, np.where(k > .25, .75, .5) * ring * torn * (1 - .25 * t)])


def corner(t, u, v, seed):
    """The marks of a viewfinder and what is inside: four stills. 0 one corner, 1 a film reel, 2 a target cross, 3 a circle of film."""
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
    body = np.abs(r - .84) < .13
    hole = (np.abs(np.abs(r - .84) - .085) < .024) & (np.abs((a / TAU * 48) % 1 - .5) < .27)
    frame = (np.abs(r - .84) < .046) & (np.abs((a / TAU * 24) % 1 - .5) < .42)
    return np.stack([np.where(hole, 1, np.where(frame, .7, .13)) * body, body * 1.])


SHEETS = {
    "projection": [("run", stride, None, 801, 64), ("run_turned", turned(stride), None, 801, 64), ("pose", pose, None, 811, 64), ("pose_turned", turned(pose), None, 811, 64),
                   ("behind", behind, None, 821, 64), ("film", film, None, 831, 64), ("pane", pane, None, 832, 64), ("leader", leader, None, 833, 64)],
    "projection_bits": [("hit", hit, None, 841, 64), ("digit", digit, None, 842, 32), ("shard", shard, None, 843, 32), ("cell", cell, None, 844, 32), ("strip", strip, None, 845, 16), ("slash", slash, None, 846, 16)],
    "projection_great": [("shutter", shutter, None, 851, 128), ("vapour", vapour, None, 852, 128), ("corner", corner, None, 853, 128)],
}


# ---------------------------------------------------------------- effects. The script sends colour (r, g, b), size (s), life, and f: which picture
STEPS = f"(1 - 0.08 * math.floor({T} * 4) * math.floor({T} * 4))"  # fades in steps, as a stack of drawings does
SIDE = "variable.m ?? 0"  # 1 for whoever sees it run to the left


def build():
    still = dict(shape=point(), frame=STILL)
    aside = dict(pick=1)
    fade = tinted(f"(variable.a ?? 1) * {STEPS}")
    # --- figures. m: which of the two rows, the drawing or its mirror image
    for name, book in (("ghost", "run"), ("pose", "pose")):
        p(f"projection_{name}", 1, "variable.life ?? 0.4", S, f"projection/{book}", fade, face="rotate_y", mirrored=SIDE, **still)
    p("projection_behind", 1, "variable.life ?? 0.4", S, "projection/behind", fade, face="rotate_y", **still)
    # --- frames across a way or around a place, and the pane somebody stands in
    p("projection_film", 1, WHOLE, [S, f"{S} * (variable.h ?? 1)"], "projection/film", tinted(f"(variable.a ?? 1) * {AWAY}"), **still, **FACING)
    p("projection_pane", 1, WHOLE, [f"{S} * 0.86", S], "projection/pane", tinted("variable.a ?? 1"), **still, **FACING)
    p("projection_shutter", 1, "0.24", S, "projection_great/shutter", tinted(f"math.min(1, 5 - 5 * {T})"))
    p("projection_shard", 9, f"0.5 + {R1} * 0.5", f"{S} * (0.1 + 0.16 * {R2})", "projection_bits/shard", tinted(f"math.min(1, 3 - 3 * {T})"), box([f"0.36 * {S}", f"0.8 * {S}", f"0.36 * {S}"], (f"{V[0]} * 0.9 + {R3} - 0.5", f"0.7 * {R4}", f"{V[2]} * 0.9 + {R1} - 0.5")),
      f"(variable.speed ?? 2.6) * (0.4 + {R2})", frame=f"math.floor({R4} * 7.99)", spin=(f"{R1} * 360", f"({R3} - 0.5) * 700"), motion={"linear_acceleration": [0, -10, 0], "linear_drag_coefficient": .8})
    p("projection_cell", 5, f"0.5 + {R1} * 0.6", f"{S} * (0.12 + 0.07 * {R2})", "projection_bits/cell", tinted(f"math.min(1, 3 - 3 * {T})"), sphere(f"0.25 * {S}", "outwards"), f"(variable.speed ?? 2.2) * (0.5 + {R2})",
      frame=f"math.floor({R4} * 7.99)", spin=(f"{R1} * 360", f"({R3} - 0.5) * 500"), motion={"linear_acceleration": [0, -4.5, 0], "linear_drag_coefficient": 1.6}, secondary=True)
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
    p("projection_dust", 1, f"2.6 + {R1} * 2.4", f"0.02 + 0.035 * {R2}", "dot", [f"0.42 + 0.4 * {R3}", f"0.3 + 0.3 * {R3}", f"0.32 + 0.3 * {R3}", f"math.min(0.85, 3 * {T}, 3 - 3 * {T})"], sphere(9, (0, 1, 0), False, (0, 4, 0)), f"0.06 + 0.2 * {R4}", trail=(8, 34, 15), bound=True)

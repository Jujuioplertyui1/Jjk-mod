#!/usr/bin/env python3
"""Synthesises every JJK sound from scratch (numpy only), encodes mono ogg and writes the sound JSON.

    python3 dev/tools/make_sounds.py                          everything, straight into JJK_RP (before a release)
    python3 dev/tools/make_sounds.py --only mimic [events]    only sounds_mimic.py, straight into JJK_RP; everything else stays as it is
    python3 dev/tools/make_sounds.py /tmp/try slash clap      only these, into a folder of your own, to look at and listen to

Needs ffmpeg with libvorbis. Every take has its own random seed, so a rerun gives the same files. The toolkit is sound_kit.py. The sounds of
each curse live in sounds_<curse>.py, with the tables SOUNDS, DULL and VOICES (see sounds_lurker.py); their names start with <curse>_.
"""
import fcntl, importlib, json, pathlib, shutil, sys, tempfile, zlib
from concurrent.futures import ProcessPoolExecutor

from sound_kit import *  # noqa: F403


# ================================================================ Shrine: dry, precise, cold
def slash(i, v):
    """A blade of air that is already leaving."""
    d, v = .27, (1, 1.12, .9)[i]
    away = hz(d, (0, 1.8 * v), (.016, 1.2 * v), (.05, .7 * v), (.11, .38 * v), (d, .2 * v))
    front = snap((2.2, 1.7, 2.6)[i], (1400, -12), (3600, -1), (8000, 0), (14000, -6))
    air = rush(away, (800, -26), (2300, -8), (4300, 0), (6800, -4), (11000, -17))
    air = flange(air, line(d, (0, .16), (.05, .3), (d, 1.5)), .75) * lev(d, (0, -5), (.006, -1), (.016, 0), (.045, -5), (.09, -14), (.15, -26), (.21, -40), (d, -64))
    edge = rush(away * (1, 1.07, .95)[i], (2700, -30), (2950, 0), (3200, -30)) * lev(d, (0, -10), (.012, 0), (.06, -9), (.14, -28), (d, -64))
    push = rush(away / 1.5, (170, -14), (380, 0), (760, -12)) * lev(d, (0, -10), (.004, 0), (.03, -8), (.09, -26), (d, -64))
    return stack((0, 0, front), (.0008, -2.5, air), (.002, -13, edge), (.0005, -6, push))


def cut(i, v):
    """A tick of steel, a slice, a soft thud. Flesh and cloth part in little jerks, not in one smooth hiss."""
    v, n = (1, 1.12, .91)[i], .07
    bite = rush(hz(n, (0, 1.5 * v), (.02, .9 * v), (n, .45 * v)), (700, -16), (2300, 0), (5200, -4), (10000, -16)) * lev(n, (0, -9), (.003, 0), (.014, -6), (.035, -20), (n, -60))
    bite *= .35 + .65 * np.abs(np.sin(phase(hz(n, (0, (260, 300, 235)[i]), (n, 140))) / 2 + 1)) ** 3
    body = thud(.14, 300 * v, 128 * v, .085, 1.8) * lev(.14, (0, -30), (.004, 0), (.14, 0))
    flesh = hiss(.07, (240, -8), (520, 0), (1200, -8)) * lev(.07, (0, -14), (.004, 0), (.02, -12), (.07, -60))
    return stack((0, 0, snap(.8, (2500, -10), (6000, 0), (13000, -3), k=4)), (.0002, -3.5, steel(2080 * v, .15, 1.35)), (.0012, -4, bite), (.004, -7, body), (.005, -8, flesh))


def cleave(i, v):
    """Ten cuts in a blink, left and right and ever closer together, then the one that goes through (tick 3)."""
    v = (1, .92)[i]
    gaps = np.linspace(19.5, 10.5, 9) * rng.uniform(.9, 1.1, 9)
    layers = []
    for k, t in enumerate(np.r_[0, np.cumsum(gaps)] * .134 / gaps.sum()):
        f = v * (1.16 if k % 2 else .88) * (1 + .035 * k) * rng.uniform(.97, 1.03)
        slice_ = rush(hz(.03, (0, 1.5 * f), (.03, .8 * f)), (900, -14), (2600, 0), (6000, -4), (11000, -14)) * lev(.03, (0, 0), (.007, -6), (.018, -24), (.03, -60))
        layers.append((t, -8 + .35 * k + rng.uniform(-1.2, 1.2), stack((0, -1, snap(.4, (2500, -8), (7000, 0), k=4)), (.0002, -8, steel(1900 * f, .05, .35)), (.0004, 0, slice_), (.001, -8, thud(.03, 260 * f, 150 * f, .03)))))
    n = .13
    crunch = rush(hz(n, (0, 1.2 * v), (n, .7 * v)), (230, -6), (520, 0), (1400, -4), (3200, -13)) * lev(n, (0, 0), (.02, -3), (.06, -18), (n, -60))
    crunch = drive(crunch * (.35 + .65 * np.abs(np.sin(phase(hz(n, (0, 190), (n, 90))) / 2 + 1)) ** 2), 2.4)
    chop = stack((0, -1, snap(2.4, (300, -4), (1200, 0), (4500, -1), (11000, -8), k=4)), (0, -2, thud(.3, 290 * v, 88 * v, .2, 3.2)), (.001, 0, crunch), (.001, -8, steel(1180 * v, .32, 3.4)))
    return stack(*layers, (.15, 0, chop))


def spiderweb(i, v):
    """The blade goes into the floor, then the floor gives way in three steps (ticks 2, 4, 6), each lower and wider, and stones come down."""
    d = .95
    bite = stack((0, -3, snap(.8, (1200, -6), (3500, 0), (9000, -5), k=4)), (0, -9, steel(1500, .09, .8)), (0, 0, thud(.12, 240, 105, .08)),
                 (.001, -4, hiss(.05, (500, -10), (1800, 0), (5000, -8)) * lev(.05, (0, 0), (.012, -10), (.05, -60))))
    layers = [(0, -8, bite)]
    for k, (t, f, fall, low, g) in enumerate(((.1, 2600, .011, 175, -4), (.2, 1650, .019, 132, -2), (.3, 1000, .034, 94, 0))):
        split = drive(fracture(.26, f, fall, 5200 - 900 * k), 2.6)
        gap = hiss(.2, (f * .2, -8), (f * .55, 0), (f * 1.6, -10)) * lev(.2, (0, -4), (.006, 0), (.05 + .03 * k, -16), (.2, -60))
        layers.append((t, g, stack((0, 0, split), (0, -3, snap(1.6 + .6 * k, (f * .5, -3), (f * 1.4, 0), (f * 4, -5), k=4)), (.001, -8 + k, thud(.3, low * 2.4, low, .12 + .06 * k, 2.8)), (.002, -9 + k, gap))))
    m = moments(.32, line(.32, (0, 90), (.32, 420)))
    run = filt(shocks(.32, m, rng.uniform(.00006, .00016, len(m)), heavy(len(m), .8)), ("pk", 3100, 2, 12), ("hp", 900, .7))
    falls = rubble(d - .33, 20, (620, 3600), (0, .3)) * lev(d - .33, (0, -7), (.08, 0), (.34, -5), (d - .33, -26))
    dust = hiss(d - .3, (140, -4), (320, 0), (900, -12)) * lev(d - .3, (0, -20), (.06, 0), (.3, -12), (d - .3, -60))
    return drive(stack(*layers, (.01, -20, run), (.33, -8, falls), (.3, -18, dust)), 2)


# ---------------------------------------------------------------- Fuga: the only heat Shrine has
def fuga_charge(i, v):
    """Fire drawn in and pulled tight like a bow. The release comes at 1.5 s, so the last moment only trembles."""
    d, end = 1.5, 1.33
    swell = lev(d, (0, -30), (.2, -21), (.7, -11), (1.1, -4), (end, 0), (end + .035, -34), (d, -60))
    late = lambda g: lev(d, (0, g), (end, 0))
    fire = rush(hz(d, (0, .55), (end, 1.8), (d, 1.8)), (80, -14), (210, 0), (650, -4), (2000, -14)) * flutter(hz(d, (0, 6), (end, 30), (d, 30)), .42)
    draw = rush(hz(d, (0, .5), (end, 2.7), (d, 2.7)), (450, -20), (1000, 0), (2300, -6), (5200, -20))
    # the bow creaks, faster and higher as the string tightens
    slips = np.cumsum(hz(d, (0, 19), (.6, 36), (end, 118), (d, 118)) * wander(d, 25, .2)) / SR
    m = np.flatnonzero(np.diff(np.floor(slips)) > 0) / SR
    creak = shocks(d, m, rng.uniform(.0002, .0005, len(m)), heavy(len(m), .35))
    creak = morph(creak, lambda u: (("pk", 480 * 1.7 ** u, 5, 20), ("pk", 1020 * 1.7 ** u, 6, 18), ("pk", 1830 * 1.7 ** u, 6, 14), ("hp", 260, .7), ("lp", 5200, .7))) * wander(d, 9, .3)
    hum = drive(tone(hz(d, (0, 82), (.5, 98), (end, 220), (d, 226)), 1, .7, .5, .3, .2) * (1 + .3 * np.sin(phase(hz(d, (0, 5), (end, 19), (d, 19))))), 1.6)
    embers = crackle(d, hz(d, (0, 9), (end, 60), (d, 25)))
    held = rush(hz(d, (0, 1), (d, 1.04)), (1560, -30), (1660, 0), (1760, -30)) * (1 + .35 * np.sin(phase(np.full(round(SR * d), 13.))))
    held *= lev(d, (0, -60), (end - .15, -30), (end, -6), (end + .09, 0), (d - .02, -14), (d, -40))
    last = crackle(d, line(d, (0, 0), (end, 0), (end + .01, 28), (d, 14)))
    return stack((0, -1, fire * swell), (0, -3, draw * swell * late(-10)), (0, -4, creak * swell * late(7)), (0, -10, hum * swell), (0, -9, embers * swell * late(9)), (0, -30, held), (0, -27, last))


def fuga_release(i, v):
    """The string lets go and a roar leaves with it."""
    d = .95
    string = drive(tone(hz(.3, (0, 560), (.012, 330), (.06, 165), (.3, 92)), 1, .6, .4, .25, .15) * np.exp(-6.91 * T(.3) / .2), 3)
    roar = rush(hz(d, (0, 1.7), (.05, 1.25), (.3, .6), (d, .28)), (120, -8), (330, 0), (1100, -2), (3300, -8), (9000, -20)) * flutter(hz(d, (0, 62), (d, 16)), .3)
    roar = drive(roar * lev(d, (0, -14), (.008, 0), (.05, -1), (.16, -9), (.36, -20), (.65, -36), (d, -62)), 2.2)
    leave = rush(hz(d, (0, 2.1), (.04, 1.5), (.2, .7), (d, .25)), (900, -22), (2300, 0), (4200, -9), (8000, -22)) * lev(d, (0, -10), (.01, 0), (.09, -8), (.25, -24), (d, -64))
    tear = tearing(d, line(d, (0, 420), (.3, 160), (d, 20)), (0, 30), (d, 12)) * lev(d, (0, -10), (.03, 0), (.2, -10), (.6, -34), (d, -62))
    return stack((0, 0, snap(2.6, (500, -4), (1800, 0), (6000, -2), (12000, -9))), (0, -3, string), (.001, 0, roar), (.001, -6, leave), (.002, -5, tear), (0, -4, thud(.36, 210, 66, .28)))


def fuga_blast(i, v):
    """Crack, boom; the air rushes back in, and then the whole thing blooms and burns."""
    d = 2.1
    sub, over = boom(1.6, 135, 41, .95, .05, 2.6, .08)
    push = lev(1.6, (0, 0), (.045, -1), (.11, -8), (.165, 0), (1.6, 0))
    crack = stack((0, 0, snap(3.4, (250, -2), (900, 0), (3500, 0), (12000, -8), k=5)), (0, -1, shocks(.03, [0, .0021], [.0018, .0006], [1, .6])),
                  (.0125, -5, snap(3.5, (250, -2), (1100, 0), (4000, -5), k=5)), (.031, -11, snap(6, (250, 0), (1000, 0), (3000, -7), k=4)))
    ball = rush(hz(d, (0, 1.8), (.1, .85), (.19, 1.25), (.5, .75), (d, .4)), (110, -5), (260, 0), (900, -2), (2600, -8), (8000, -23)) * flutter(hz(d, (0, 34), (.4, 20), (d, 7)), .38)
    ball = drive(ball * lev(d, (0, -10), (.012, -5), (.05, -14), (.105, -24), (.15, -9), (.185, 0), (.33, -3), (.7, -14), (1.3, -30), (d, -62)), 2.4)
    tear = tearing(d, hz(d, (0, 520), (.4, 300), (1.2, 110), (d, 40)), (0, 24), (d, 7))
    tear = drive(tear * lev(d, (0, -40), (.08, -24), (.13, -12), (.19, 0), (.5, -3), (1, -14), (1.6, -32), (d, -64)), 2.2)
    embers = crackle(d, line(d, (0, 0), (.3, 20), (.7, 75), (1.4, 30), (d, 6))) * lev(d, (0, -10), (.6, 0), (1.4, -9), (d, -26))
    x = stack((0, 0, crack), (.001, -6, sub * push), (.001, -6, over * push), (.001, -4, ball), (0, -5, tear), (0, -18, embers))
    return space(x, ((93, -17), (171, -19), (290, -24)), 1.1, -22, ((90, 0), (400, -4), (1600, -16)), pad=.1)


# ================================================================ Boogie Woogie: warm, human, a little cheeky
def clap(i, v):
    """Two palms: finger tips, fingers, palms and the air pressed out between them arrive one after the other, then a small bright room."""
    f, d = (1190, 1050)[i], .05
    hands = np.zeros(round(SR * d))
    for ms, a in (((0, .6), (1.3, .8), (3.1, .66), (5, 1), (8.1, .66), (12.4, .4)), ((0, .72), (1.9, .56), (3.6, .86), (6.3, 1), (9, .58), (14.2, .36)))[i]:
        m = len(hands) - round(ms / 1000 * SR)
        raw, w = rng.standard_normal(m) * np.exp(-T(d)[:m] / rng.uniform(.0009, .0016)), rng.uniform(.92, 1.09)      # each contact shuts another pocket of air
        b = sum(g * unit(filt(raw, ("bp", f * r * w, q))) for r, q, g in ((1, 3.2, 1), (1.63, 3.6, .8), (2.5, 3.4, .55)))
        hands[-m:] += a * unit(unit(b) + .4 * unit(filt(raw, ("hp", 3200, .7), ("lp", 9500, .7))))
    pocket = ring(d, (f * .37, 0, .03), (f * .52, -4, .024)) * np.minimum(1, T(d) / .0008)      # the warm "pock" of cupped palms
    x = filt(drive(stack((0, 0, hands), (.0035, -12, pocket)), 2.6), ("pk", f * 1.25, .8, 4), ("lp", 7200, .6))
    return space(x, ((7.3, -15), (11.9, -14), (17.1, -15), (22.7, -17), (29.9, -19), (38.3, -22), (47.1, -24)), .32, -13, ((500, -12), (1300, -2), (3500, 0), (8500, -9)))


def swap(i, v):
    """Right behind the clap: air sucked in, a pop, and a note that comes out on the other side."""
    d, t = .27, .084
    suck = rush(hz(t + .004, (0, .4), (t, 2.3)), (420, -16), (1150, 0), (2700, -7), (6000, -20)) * lev(t + .004, (0, -36), (.045, -12), (t, 0), (t + .004, -50))
    flip = lambda a, b: tone(hz(d, (0, a * 1.03), (.066, a), (.1, b), (d, b * .985)), 1, .32, .1) * lev(d, (0, -40), (.05, -12), (t, -2), (t + .01, 0), (.15, -14), (d, -56))
    pop = tone(hz(.05, (0, 330), (.012, 760), (.05, 980)), 1, .3, .12) * np.minimum(1, T(.05) / .0006) * np.exp(-T(.05) / .0085)
    air = rush(hz(.18, (0, 1.4), (.18, .5)), (500, -10), (1400, 0), (3600, -10)) * lev(.18, (0, 0), (.03, -10), (.18, -60))
    x = stack((0, -4, suck), (0, -5, flip(415, 659)), (0, -14, flip(659, 415)), (t, 0, pop), (t, -5, snap(.7, (900, -6), (2500, 0), (7000, -6))), (t, -13, air))
    return space(x, ((9, -17), (16, -19), (25, -22)))


def pebble(i, v):
    f = (2350, 1900)[i]
    g = stone(f, 1.1)
    if i == 0: return stack((0, -4, snap(.35, (2500, -4), (6000, 0), (11000, -4))), (.0009, 0, g), (.034, -13, stone(f * 1.04, .8)))     # flicked off a nail
    return stack((0, -9, snap(.5, (900, 0), (3000, -2), (8000, -9))), (0, 0, g), (.047, -9, g), (.079, -17, g))      # knocked, and it hops


# ================================================================ Infinity: stillness, glass, no weight
def infinity_catch(i, v):
    """Something flies, flutters, slows, and is not moving any more."""
    d, f = (.46, .5, .43)[i], (1174.7, 880, 1318.5)[i]
    speed = np.exp(-T(d) / (.105, .125, .095)[i])
    beat = 1 - .75 * np.minimum(1, speed * 1.5 + .25) * (.5 + .5 * np.cos(phase(52 * speed) + 2))
    glass = ring(d, (f, 0, 9), (f * 1.004, -7, 9), (f * 2.02, -9, .5), (f * 3.41, -17, .3), bend=.44 + .56 * speed)
    glass *= beat * lev(d, (0, -44), (.012, -3), (.03, 0), (.12, -5), (.26, -18), (d - .06, -40), (d, -64))
    air = rush(.25 + 1.1 * speed, (1300, -12), (3000, 0), (5600, -8), (9000, -20)) * (.4 + .6 * beat) * lev(d, (0, -20), (.008, 0), (.06, -6), (.2, -26), (d, -64))
    return space(stack((0, 0, glass), (0, -6, air)), ((13, -20), (29, -24)))


def infinity_fizzle(i, v):
    """A light that goes out: glass dust, ever less of it."""
    d = .42
    dust = []
    for t in moments(d, hz(d, (0, 210), (.1, 90), (d, 14))):
        f = np.exp(rng.uniform(np.log(2600), np.log(8600))) * (1 - .8 * t)
        dust.append((t, rng.uniform(.25, 1), ring(.045, (f, 0, rng.uniform(.012, .034)), (f * 1.51, -8, .012))))
    dust = place(d, dust) * lev(d, (0, 0), (.08, -3), (.25, -16), (d, -44))
    puff = rush(hz(d, (0, 1.6), (.12, .8), (d, .4)), (800, -12), (2300, 0), (5000, -9)) * lev(d, (0, -9), (.006, 0), (.05, -10), (.18, -34), (d, -64))
    return stack((0, 0, dust), (0, -5, puff), (0, -8, ring(.2, (1760, 0, .11), (2640, -7, .07), bend=hz(.2, (0, 1.2), (.05, .8), (.2, .45)))))


# ================================================================ Black Flash
def flash_near(i, v):
    """The same spark, and nothing behind it."""
    x = arcs(.21, *(((0, .022, 0), (.05, .045, -3), (.118, .02, -8), (.16, .03, -13)), ((0, .03, 0), (.041, .018, -5), (.083, .05, -4), (.158, .025, -13)))[i])
    return filt(stack((0, -2, snap(.5, (1500, -6), (4200, 0), (11000, -4), k=4)), (0, 0, x)), ("hp", 1150, .8), ("hp", 700, .7))


def black_flash(i, v):
    """A crack and a gasp, two ticks in which nothing moves, and then the blow goes through."""
    d, t = 1.32, .106
    n = d - t
    crack = stack((0, 0, snap(2.6, (350, -6), (1300, 0), (4500, 0), (12000, -6), k=5)), (0, -1, shocks(.012, [0, .0021, .0046], [.0007, .0004, .00025], [1, .7, .5])), (.001, -5, arcs(.017, (0, .017, 0))))
    gasp = rush(hz(.03, (0, .5), (.03, 2.2)), (350, -12), (1200, 0), (3200, -6), (8000, -20)) * lev(.03, (0, -30), (.015, -12), (.0285, 0), (.03, -50))
    # what a phone plays of the blow: space splits between 1 and 4 kHz, and once more, and once more, each time further away
    split = lambda ms: snap(ms, (650, -9), (1150, 0), (3600, 0), (7000, -9), k=6)
    rip = stack((0, 0, split(11)), ((.019, .023)[i], -3, split(8)), ((.047, .041)[i], -7, split(7)))
    knock = drive(ring(.3, (187, 0, .13), (263, 0, .12), (391, 0, .11), (587, -2, .09), (881, -4, .07)), 4)
    body = drive(rush(hz(.4, (0, 1.6), (.1, .9), (.4, .5)), (230, -4), (500, 0), (1600, -1), (4200, -8), (9000, -24)) * lev(.4, (0, 0), (.02, -3), (.07, -12), (.16, -24), (.4, -60)), 2.4)
    sub, over = boom(.9, (178, 163)[i], 46, .55, .05, 3, .05)
    torn = arcs(.85, (.03, .055, 0), (.1, .07, 0), (.185, .035, -2), (.235, .08, -3), (.335, .03, -6), (.385, .06, -7), (.49, .03, -10), (.56, .05, -12), (.7, .03, -17))
    # a dark, wrong bell: every partial is a pair that beats, and the whole thing sags as if it were heavy
    f = (311, 294)[i]
    modes = ((1, -5, 1.7), (1.506, -2, 1.6), (2.31, 0, 1.5), (3.27, 0, 1.35), (4.62, -1, 1.1), (6.18, -4, .85), (8.31, -8, .55))
    bell = ring(n, *((f * r * s, g - 2 * (s > 1), t60) for r, g, t60 in modes for s in (1, 1.0055)), bend=hz(n, (0, 1.03), (.12, 1), (n, .975))) * lev(n, (0, -10), (.02, 0), (n, 0))
    wake = rush(hz(n, (0, 1), (n, .4)), (110, -4), (280, 0), (900, -9), (2600, -22)) * lev(n, (0, -20), (.05, -3), (.12, 0), (.45, -14), (n, -60))
    # the first hundredth of a second belongs to the split alone; the weight comes in right behind it
    late = lambda x: x * np.minimum(1, .2 + T(len(x) / SR) / .014)
    blow = stack((0, 0, rip), (.002, -8, late(knock)), (.002, -10, late(sub)), (.002, -12, late(over)), (.003, -9, late(body)), (.002, -5, torn), (0, -10, bell), (0, -20, wake))
    return stack((0, -2, crack), (.0025, -12, gasp), (t, 0, space(blow, (), .7, -26, ((160, 0), (700, -3), (2400, -14)), pad=0)))


# ================================================================ Limitless and the rest of v0.1
def blue_cast(i, v):
    """Air drawn inward, rising to a stop."""
    d = .62
    return room(mix((moving(noise(d), 260 * v, 2600 * v) * swell(d, 1.8), 0, 1.6), (sweep(glide(d, 70 * v, 330 * v, 1.6)) * swell(d, 1.4), 0, .5), (sweep(glide(d, 141 * v, 668 * v, 1.6)) * swell(d, 2.2), 0, .22)), .35, .2)


def blue_collapse(i, v):
    """The last gulp of air, one tick long, then everything arrives in the same spot at once."""
    n = .05
    gulp = rush(hz(n, (0, .7), (n, 2)), (400, -12), (1200, 0), (3400, -6), (8000, -20)) * lev(n, (0, -24), (n - .004, 0), (n, -40))
    crush = drive(rush(hz(.3, (0, 1.3 * v), (.3, .5 * v)), (180, -4), (480, 0), (1500, -5), (4500, -15)) * lev(.3, (0, 0), (.015, -2), (.07, -14), (.3, -60)), 2.4)
    note = tone(hz(.34, (0, 1500 * v), (.34, 400 * v)), 1, .25) * lev(.34, (0, -10), (.008, 0), (.34, -56))
    x = stack((0, -9, gulp), (n, -1, snap(2.2, (400, -4), (1500, 0), (5000, -4), (11000, -14), k=4)), (n, -3, thud(.42, 250 * v, 66, .3, 3)), (n, 0, crush), (n, -14, note), (n + .002, -9, fracture(.22, 1500 * v, .016, 3000)))
    return space(x, ((23, -20), (41, -22)), 1., -17, ((160, -2), (600, 0), (2400, -10)), pad=.59)


def red_charge(i, v):
    d = .3
    return mix((sweep(glide(d, 190 * v, 940 * v, 1.4)) * swell(d, 1.3, .006), 0, .6), (moving(noise(d), 900, 4200) * swell(d, 2, .006), 0, .9), (sweep(glide(d, 97 * v, 210 * v)) * swell(d, 1, .006), 0, .4))
def red_release(i, v): return room(mix((moving(noise(.3), 3800 * v, 500) * decay(.3, 13, .001), 0, 2.2), (thump(.22, 320 * v, 90, 18), 0, .9)), .3, .2)


def red_impact(i, v):
    """Repulsion: a crack, a body blow, and everything thrown outward."""
    sub, over = boom(.85, 200 * v, 50, .55, .045, 2.4, .035)
    burst = drive(rush(hz(.6, (0, 1.6 * v), (.12, .9), (.6, .5)), (170, -5), (420, 0), (1300, -2), (4000, -9), (9000, -22)) * lev(.6, (0, -1), (.012, 0), (.06, -8), (.2, -21), (.6, -60)), 2.4)
    flung = tone(hz(.3, (0, 940 * v), (.3, 170)), 1, .3, .1) * lev(.3, (0, -8), (.006, 0), (.3, -54))      # the red tone of the charge, falling this time
    roll = rush(hz(1.1, (0, 1), (1.1, .5)), (100, -3), (260, 0), (800, -8), (2400, -22)) * lev(1.1, (0, -26), (.07, 0), (.3, -9), (1.1, -60))
    x = stack((0, 0, snap(3, (300, -3), (1100, 0), (4000, 0), (11000, -8), k=5)), (.0095, -7, snap(3, (400, -2), (1500, 0), (5000, -5), k=4)), (0, -8, sub), (0, -8, over), (0, 0, burst), (0, -12, flung), (.02, -10, roll))
    return space(x, ((61, -20), (107, -23)), .7, -21, ((130, 0), (500, -3), (2000, -14)), pad=.33)


def purple_charge(i, v):
    """The blue tone falls, the red tone rises, their beating slows until they agree, then a cut."""
    d = 1.28
    lo, hi = glide(d, 196, 147, 1.3), glide(d, 104, 146.2, 1.3)
    body = (tone(lo, 1, .5, .25, .12) + tone(hi, 1, .5, .3, .15)) * (.75 + .25 * np.sin(phase(glide(d, 5, 16))))
    return mix((body * (.15 + .85 * (T(d) / d) ** 1.4) * np.minimum(1, (d - T(d)) / .015), 0, .35), (moving(noise(d), 300, 2800) * swell(d, 2.6, .012), 0, 1.1))
def purple_merge(i, v):  # one thin note swallowed; what follows is silence
    d = .16
    return mix((sweep(glide(d, 1760, 2349)) * swell(d, .8, .05), 0, .5), (sweep(glide(d, 880, 587)) * swell(d, 1.4, .02), 0, .5))


def purple_beam(i, v):
    """The loudest thing there is: a hollow chord inside a roar, and the space it leaves behind."""
    d = 1.5
    sub, over = boom(1.1, 235, 38, .85, .06, 2.8, .12)
    chord = sum(tone(f * (1 + .002 * np.sin(9 * T(d))), 1, .6, .45, .3, .2, .12) for f in (73.4, 110.4, 146.8, 220.9))
    chord = filt(drive(chord * lev(d, (0, -10), (.012, 0), (.3, -4), (.8, -20), (1.2, -38), (d, -62)), 3.5), ("pk", 620, .7, 6))
    beat = .45 + .55 * np.sin(phase(hz(d, (0, 34), (d, 24))) / 2) ** 2
    roar = drive(rush(hz(d, (0, 1.5), (.15, 1), (d, .5)), (120, -3), (330, 0), (1100, -2), (3200, -8), (8000, -20)) * beat * lev(d, (0, -4), (.01, 0), (.3, -3), (.8, -18), (1.2, -36), (d, -62)), 2.4)
    tear = rush(hz(.5, (0, 2.6), (.5, .5)), (800, -14), (2000, 0), (4000, -6), (9000, -20)) * lev(.5, (0, 0), (.1, -7), (.5, -60))
    x = stack((0, -1, snap(4, (250, -3), (1000, 0), (4200, 0), (11000, -8), k=5)), (0, -9, sub), (0, -9, over), (0, -2, chord), (0, 0, roar), (0, -4, tear))
    return space(drive(x, 2.2), ((83, -17), (149, -20)), .9, -17, ((110, 0), (500, -2), (2000, -12)), pad=.4)


def purple_end(i, v):
    """Where the beam stops, a piece of the world is missing: a blow, then air falling into the hole."""
    sub, over = boom(.7, 170, 42, .5, .05, 2.6, .05)
    burst = drive(rush(hz(.7, (0, 1.7), (.7, .4)), (150, -4), (420, 0), (1500, -2), (4500, -9), (9000, -22)) * lev(.7, (0, -2), (.01, 0), (.08, -6), (.3, -20), (.7, -60)), 2.4)
    hole = rush(hz(.9, (0, .6), (.35, 1.2), (.9, .5)), (230, -8), (600, 0), (1600, -7), (4000, -22)) * lev(.9, (0, -40), (.12, -10), (.3, 0), (.9, -58))
    x = stack((0, 0, snap(3.4, (280, -3), (1000, 0), (3800, -1), (10000, -9), k=5)), (0, -7, sub), (0, -7, over), (0, 0, burst), (0, -12, hole))
    return space(x, ((71, -17), (127, -20)), 1.3, -15, ((130, -1), (500, 0), (2000, -10)), pad=.5)


def infinity_on(i, v):
    d = .8
    return room(mix((sweep(glide(d, 392, 588, .6)) * hann(d), 0, .5), (sweep(glide(d, 394.5, 590, .6)) * hann(d), 0, .4), (glass(.6, 1176, 7), .32, .22)), .8, .5)
def infinity_off(i, v):
    d = .55
    return room(mix((sweep(glide(d, 588, 330, .7)) * hann(d), 0, .5), (sweep(glide(d, 585.5, 331.5, .7)) * hann(d), 0, .4)), .7, .45)
def infinity_hum(i, v):
    d = 3.2
    return sum(sweep(np.full(len(T(d)), f)) for f in (196, 196.7, 293.8)) * hann(d) + .3 * band(noise(d), 500, 1400) * hann(d)
def infinity_block(i, v):  # a soft stop, then water-glass
    return room(mix((thump(.14, 260 * v, 130, 28), 0, .55), (glass(.55, 880 * v, 9), .015, .5), (glass(.5, 1318 * v, 11), .09, .28), (glass(.5, 1760 * v, 13), .17, .16)), .7, .4)
def dash(i, v):
    d = .3
    return mix((moving(noise(d), 500 * v, 2200 * v) * hann(d) ** .8, 0, 1.6), (thump(.12, 170 * v, 80, 30), 0, .5), (band(noise(.08), 300, 1800) * decay(.08, 45), 0, .6))
def warp(i, v):
    return room(mix((sweep(glide(.16, 300, 1250)) * swell(.16, 1.5, .006), 0, .5), (moving(noise(.16), 600, 3800) * swell(.16, 1.5, .006), 0, 1.2), (sweep(glide(.3, 900, 170, .5)) * decay(.3, 14), .19, .6), (moving(noise(.25), 3000, 500) * decay(.25, 15), .19, 1)), .4, .3)


def hit(i, v):
    """Blunt: a smack with weight behind it. No steel in it, that belongs to `cut`."""
    v *= (1, 1.09, .92)[i]
    smack = rush(hz(.09, (0, 1.4 * v), (.09, .6 * v)), (380, -8), (1000, 0), (2700, -5), (7000, -17)) * lev(.09, (0, -2), (.003, 0), (.012, -5), (.035, -19), (.09, -60))
    return stack((0, -1, snap(1.6, (400, -4), (1500, 0), (4200, -3), (9000, -12))), (0, 0, thud(.18, 330 * v, 132 * v, .16, 2.8)), (.001, -2, smack))


def beat(a, k=17): return mix((thump(.22, a, 44, k), 0, 1), (thump(.2, a * .85, 40, k + 3), .19, .7))
def zone_beat(i, v): return phone(beat(130 * v), 1.6)
def zone_end(i, v): return room(mix((sweep(glide(.9, 190, 62)) * decay(.9, 4, .03), 0, .7), (sweep(glide(.9, 383, 122)) * decay(.9, 5, .03), 0, .3), (moving(noise(.9), 1800, 220) * hann(.9), 0, .7)), .6, .35)
def curse_spawn(i, v):
    d = .7
    return room(mix((soft(sweep(glide(d, 82 * v, 128 * v) * (1 + .06 * np.sin(phase(np.full(len(T(d)), 13.))))) * 3) * hann(d), 0, .35), (moving(noise(d), 240, 1300) * swell(d, 1.2, .1), 0, 2)), .6, .35)
def exorcise(i, v):  # crumbles, then air rises and one clean note is left
    d = .85
    grit = band(noise(d) * (rng.random(len(T(d))) > .985), 900, 5200) * decay(d, 5)
    return room(mix((grit, 0, 3.5), (moving(noise(d), 420, 3600) * hann(d), .03, .9), (sweep(glide(.4, 240 * v, 90)) * decay(.4, 11), 0, .4), (glass(.7, 988 * v, 6), .26, .2)), .7, .4)
def grade_up(i, v):  # open fifths climbing, warm rather than shiny
    horn = lambda f, d: tone(np.full(len(T(d)), f), *(h ** -1.7 for h in range(1, 7))) * np.minimum(1, T(d) / .03) * np.exp(-T(d) * 2.6)
    return room(mix((horn(146.8, 1.5), 0, .5), (horn(220, 1.4), .13, .45), (horn(293.7, 1.4), .26, .45), (horn(440, 1.5), .42, .42), (glass(1.1, 1174.7, 4), .42, .13), (thump(.4, 120, 50, 10), 0, .5)), 1.1, .4)
def denied(i, v): return phone(mix((sweep(glide(.1, 210, 170)) * decay(.1, 26), 0, .6), (sweep(glide(.14, 160, 118)) * decay(.14, 22), .085, .6), (band(noise(.2), 400, 1200) * decay(.2, 20), 0, .4)), .3)


# ================================================================ ambience
def amb_heartbeat(i, v): return band(phone(beat(120 * v, 15), 1.), 40, 800)
def amb_drone(i, v):
    d, f = 5.5, 87 * v
    x = sum(np.sin(2 * np.pi * f * r * T(d) + 1.5 * np.sin(2 * np.pi * q * T(d))) * g for r, q, g in ((1, .21, .6), (2.01, .17, .5), (3.02, .29, .45), (4.76, .13, .25)))
    return room((x + 1.4 * moving(noise(d), 260, 420, 1.3)) * hann(d) ** .8, .9, .4)
def amb_hush(i, v):
    d = 3.
    return moving(noise(d), 900, 260, 1.8) * (T(d) / .5).clip(0, 1) * np.exp(-T(d) * 1.5)


# ================================================================ tables
# event = (takes, loudness of its loudest 100 ms in dB, blocks it carries[, blocks within which it is at full strength]).
# 0 blocks: heard only inside the head of the player it is played to.
PLAYER = dict(
    blue_cast=(2, -15, 24), blue_collapse=(2, -12.5, 32, 3), red_charge=(1, -17, 24), red_release=(2, -14.5, 24), red_impact=(2, -11, 48, 4),
    purple_charge=(1, -14, 24), purple_merge=(1, -19, 24), purple_beam=(1, -8.5, 64, 8), purple_end=(1, -10, 96, 8),
    infinity_on=(1, -18, 24), infinity_off=(1, -18, 24), infinity_hum=(1, -16, 0), infinity_block=(3, -17, 24), infinity_catch=(3, -20, 16), infinity_fizzle=(1, -20, 16),
    slash=(3, -17, 24), cut=(3, -17.5, 24), cleave=(2, -12.5, 32, 3), spiderweb=(1, -12, 48, 4), fuga_charge=(1, -13, 32, 3), fuga_release=(1, -10.5, 48, 4), fuga_blast=(1, -9.2, 96, 8),
    clap=(2, -13, 32, 3), swap=(1, -16, 24), pebble=(2, -21, 16),
    dash=(3, -17, 24), warp=(1, -15.5, 24), hit=(3, -17.5, 24), flash_near=(2, -20, 16), black_flash=(2, -10, 64, 6), zone_beat=(1, -13, 0), zone_end=(1, -14, 0),
    curse_spawn=(2, -14, 24), exorcise=(3, -14.5, 24), grade_up=(1, -13, 24), denied=(1, -16.5, 0))
AMBIENT = dict(amb_heartbeat=(1, -15, 0), amb_drone=(2, -19, 24), amb_hush=(1, -19, 0))
DULL = {"infinity_on", "infinity_off", "infinity_hum", "purple_charge", "purple_merge", "zone_beat", "zone_end", "curse_spawn", "denied", "grade_up", *AMBIENT}      # nothing above 10 kHz in them
OWN = PLAYER | AMBIENT
# One module per curse. The game plays the sounds in VOICES by itself: event = (sound, volume, lowest and highest pitch), or None for
# silence: whatever can be hurt and has no entry here cries out like a player.
# "mob.warning" comes when it finds a target, "attack.strong" when it winds up (0.3 s before a Flyhead's bite, 0.5 s before a Lurker's), "attack" when it hits.
# A low pitch also makes a sound longer, so what must end before the hit is never pitched far down.
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
only = sys.argv[2] if sys.argv[1:2] == ["--only"] else None
MODULES = {f.stem.removeprefix("sounds_"): importlib.import_module(f.stem) for f in sorted(HERE.glob("sounds_*.py")) if only in (None, f.stem.removeprefix("sounds_"))}
HOSTILE = {event: row for m in MODULES.values() for event, row in m.SOUNDS.items()}
SOUNDS = OWN | HOSTILE
assert len(SOUNDS) == len(OWN) + sum(len(m.SOUNDS) for m in MODULES.values()), "two sounds share a name"


def take(job):
    event, i, folder = job
    home = next((vars(m) for m in MODULES.values() if event in m.SOUNDS), globals())
    rng.now = np.random.default_rng(zlib.crc32(f"{event}{i}".encode()))
    path = pathlib.Path(folder) / f"{event}{i}.ogg"
    x = home[event](i - 1, 1 + (rng.random() - .5) * .12)
    encode(master(x - np.mean(x), SOUNDS[event][1]), path, 22050 if event in home["DULL"] else SR)
    return path.stat().st_size


def render(events, folder):
    jobs = [(e, i, folder) for e in events for i in range(1, SOUNDS[e][0] + 1)]
    with ProcessPoolExecutor() as pool: sizes = list(pool.map(take, jobs))
    print(len(jobs), "files,", sum(sizes) // 1024, "KB")
    return {f"{e}{i}.ogg" for e, i, _ in jobs}


def write(path, data):
    part = path.with_suffix(".part")
    part.write_text(json.dumps(data, indent=2) + "\n")
    part.replace(path)


def definitions(*groups):
    out = {}
    for category, group in groups:
        for event, (takes, _, reach, *near) in group.items():
            out[f"jjk.{event}"] = {"category": category, **({"min_distance": near[0] if near else 2, "max_distance": reach} if reach else {}),
                                   "sounds": [{"name": f"sounds/jjk/{event}{i}", "volume": 1.0, "is3D": bool(reach)} for i in range(1, takes + 1)]}
    return out


def voices():
    event = lambda sound, volume, lo, hi: {"sound": f"jjk.{sound}", "volume": volume, "pitch": [lo, hi]}
    return {f"jjk:{who}": {"volume": 1, "pitch": [.9, 1.15], "events": {k: event(*e) if e else "" for k, e in events.items()}} for m in MODULES.values() for who, events in m.VOICES.items()}


def install(events, stale):
    """Renders into the pack. It is only touched once every sound is done; what `stale` finds and nobody makes any more goes away."""
    home = RP / "sounds/jjk"
    home.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        files = render(events, folder)
        for name in files: shutil.move(f"{folder}/{name}", home / name)
    for old in home.glob("*.ogg"):
        if old.name not in files and stale(old.stem): old.unlink()


if __name__ == "__main__":
    lists = RP / "sounds/sound_definitions.json", RP / "sounds.json"
    if only:
        if only not in MODULES: sys.exit(f"there is no sounds_{only}.py")
        m = MODULES[only]
        if unknown := set(sys.argv[3:]) - set(m.SOUNDS): sys.exit(f"no such sound: {', '.join(sorted(unknown))}")
        names = {f"{e}{i}" for e, row in m.SOUNDS.items() for i in range(1, row[0] + 1)}
        mine = tuple(sorted({e.split("_")[0] + "_" for e in m.SOUNDS} | {f"{only}_"}))
        install(sys.argv[3:] or m.SOUNDS, lambda stem: stem.startswith(mine) and stem not in names)
        with open(HERE / ".lock", "w") as lock:                       # others may be adding theirs at the same moment
            fcntl.flock(lock, fcntl.LOCK_EX)
            all_, spoken = json.loads(lists[0].read_text()), json.loads(lists[1].read_text())
            keep = {k: v for k, v in all_["sound_definitions"].items() if not k.startswith(tuple(f"jjk.{p}" for p in mine))}
            all_["sound_definitions"] = keep | definitions((getattr(m, "CATEGORY", "hostile"), m.SOUNDS))
            spoken["entity_sounds"]["entities"].update(voices())
            write(lists[0], all_); write(lists[1], spoken)
    elif len(sys.argv) > 1:
        folder, *events = sys.argv[1:]
        if unknown := set(events) - set(SOUNDS): sys.exit(f"no such sound: {', '.join(sorted(unknown))}")
        pathlib.Path(folder).mkdir(parents=True, exist_ok=True)
        render(events or SOUNDS, folder)
    else:
        install(SOUNDS, lambda stem: True)
        write(lists[0], {"format_version": "1.14.0", "sound_definitions": definitions(("player", PLAYER), ("ambient", AMBIENT), *((getattr(m, "CATEGORY", "hostile"), m.SOUNDS) for m in MODULES.values()))})
        write(lists[1], {"entity_sounds": {"entities": voices()}})

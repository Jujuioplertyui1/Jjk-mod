"""Every sound of the add-on, synthesised here. The tune is composed below in TUNE. Needs ffmpeg with libvorbis."""
import pathlib
import sys
import tempfile
import zlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from . import synth as S
from .core import RP, write_json
from .synth import (SR, T, arcs, blub, boom, bubbles, crackle, drive, encode, filt, fizz, flange, flutter, fracture, growl, heavy, hiss, hz, joints, lev, line,
                    master, moments, morph, phase, place, ring, rubble, rush, shocks, snap, space, stack, steel, stone, tearing, thud, tone, unit, vowel, wander)

U = lambda a=0., b=1.: S.rng.uniform(a, b)
fade_in = lambda d, s=.002: np.minimum(1, T(d) / s)


# ================================================================ small parts
def wood(f, d=.07, dull=1.):
    """A wooden ball against wood."""
    return ring(d, (f, 0, .035 * dull), (f * 2.71, -5, .02 * dull), (f * 5.2, -11, .01 * dull)) * fade_in(d, .0003)


def slat(f, d=.09):
    """One steel slat knocking against the next."""
    k = U(.95, 1.05)
    return stack((0, 0, ring(d, (f * k, 0, .05), (f * 1.53 * k, -2, .04), (f * 2.38 * k, -3, .034), (f * 3.6 * k, -6, .022), (f * 5.9 * k, -9, .012))), (0, -5, snap(.5, (1200, -6), (3800, 0), (9000, -5))))


def rattle(d, rate, f=(700, 1500), *env):
    """A roller shutter on its way: slats passing the guide, faster and slower."""
    t = moments(d, rate * np.ones(1)) if False else np.flatnonzero(np.diff(np.floor(np.cumsum(rate) / SR)) > 0) / SR
    g = place(d, [(x + U(0, .002), U(.5, 1), slat(U(*f))) for x in t])
    body = filt(hiss(d, (160, -6), (420, 0), (1300, -5), (4200, -12)), ("pk", 330, 2, 6)) * flutter(np.maximum(rate, 8), .5)
    return stack((0, 0, g), (0, -9, body)) * lev(d, *env)


def sheet(d, f=92, long=1., bright=0.):
    """A big sheet of steel that has been hit."""
    m = [(f * r, g, long * t) for r, g, t in ((1, -3, 1.1), (1.59, -2, .9), (2.14, 0, .8), (2.92, -3, .65), (3.6, -2, .5), (4.83, -5 + bright, .42), (6.2, -6 + bright, .34), (8.7, -9 + bright, .24), (12.1, -12 + bright, .16))]
    return ring(d, *m) * fade_in(d, .0008) + .12 * hiss(d, (300, 0), (1500, -3), (5000, -10)) * lev(d, (0, 0), (.06, -12), (.3 * long, -34), (d, -70))


def bell(d, f, t=1., bright=0., strike=0.):
    """Bronze: hum, prime, minor third, fifth, octave and the thin ones above."""
    return ring(d, (f * .5, -8, 1.6 * t), (f, -1, 1.15 * t), (f * 1.003, -7, 1.05 * t), (f * 1.19, -4, .9 * t), (f * 1.5, -9, .7 * t), (f * 2.01, -1 + strike, .62 * t), (f * 2.52, -9 + bright, .4 * t), (f * 3.01, -7 + bright, .32 * t), (f * 4.1, -8 + bright, .22 * t), (f * 5.4, -11 + bright, .14 * t), (f * 6.8, -14 + bright, .1 * t)) * fade_in(d, .0006)


def handbell(d=.9, f=1480, t=.8):
    return stack((0, 0, bell(d, f, t, 3)), (0, -12, wood(f * 1.9, .05)))


def creak(d, f0, f1, *env):
    """Stick and slip: a hinge that wants to be oiled."""
    f = hz(d, (0, f0), (d * .6, f1), (d, f1 * .9)) * wander(d, 9, .16)
    ph = np.cumsum(f) / SR
    u = ph - np.floor(ph)
    x = np.exp(-u * 9) - .2
    return filt(x, ("pk", 620, 5, 15), ("pk", 1180, 6, 13), ("pk", 2350, 5, 9), ("hp", 240, .7), ("lp", 5200, .7)) * lev(d, *env)


def air(d, a, b, *env, colour=((240, -12), (700, 0), (1900, -5), (5200, -18))):
    return rush(hz(d, (0, a), (d * .35, (a * b) ** .5 * 1.3), (d, b)), *colour) * lev(d, *env)


def hum(d, f=100, *env):
    x = tone(np.ones(round(SR * d)) * f, .5, 1, .3, .6, .12, .3, .08, .16)
    return filt(x * (1 + .1 * np.sin(2 * np.pi * 7.3 * T(d))), ("lp", 900, .7)) * lev(d, *env)


def note(n):
    """Midi number -> Hz."""
    return 440 * 2 ** ((n - 69) / 12)


# ================================================================ menu
def ui_tick(i, v): return stack((0, 0, wood(1150 * v, .05)), (.001, -9, snap(.3, (2200, -6), (6000, 0))))
def ui_open(i, v): return stack((0, -3, air(.16, .8, 1.6, (0, -20), (.06, 0), (.16, -40))), (.05, 0, wood(420, .1, 1.6)), (.09, -5, wood(660, .1, 1.4)), (.1, -12, bell(.8, 1046, .6)))
def ui_buy(i, v): return stack((0, 0, thud(.18, 300, 120, .12)), (.002, -8, snap(1.2, (600, 0), (2500, -4))), (.16, -5, bell(1.1, note(81), .8, 2)), (.24, -6, bell(1.1, note(86), .8, 2)), (.24, -14, fizz(.5, 90) * lev(.5, (0, 0), (.5, -30))))
def ui_deny(i, v): return stack((0, 0, wood(210, .12, 2.2)), (.13, -2, wood(176, .14, 2.4)), (0, -10, thud(.2, 190, 130, .1)))


# ================================================================ Lucky Draw
def _balls(d, rate, *env, f=(480, 1250)):
    t = moments(d, rate)
    return place(d, [(x, U(.3, 1), wood(U(*f) * 1., .06, U(.6, 1.2))) for x in t]) * lev(d, *env)


def drum_turn(i, v):
    d = .5
    w = _balls(d, 70 + 60 * np.sin(np.pi * np.minimum(1, T(d) / .42)) ** 2, (0, -10), (.1, -2), (.36, 0), (.44, -14), (d, -40))
    return stack((0, 0, w), (0, -9, filt(hiss(d, (300, 0), (900, -4), (2500, -14)) * (1 + .7 * np.sin(2 * np.pi * 4.3 * T(d))), ("pk", 420, 2, 6)) * lev(d, (0, -16), (.1, 0), (.36, 0), (d, -50))), (.02, -15, creak(.34, 95, 130, (0, -12), (.1, 0), (.34, -30))))


def drum_big(i, v):
    d = 1.5
    turn = 1 - np.cos(2 * np.pi * np.clip((T(d) - .12) / .85, 0, 1) * 3)
    w = _balls(d, 20 + 62 * np.clip(turn, 0, 2), (0, -18), (.12, -8), (.3, 0), (.85, 0), (1.0, -12), (1.1, -50), (d, -80), f=(190, 620))
    c = creak(1.0, 52, 78, (0, -16), (.2, -2), (.7, 0), (1., -40))
    drop = stack((0, 0, wood(520, .09, 1.5)), (0, -6, thud(.12, 260, 150, .07)))
    return space(stack((0, 0, w), (.08, -13, c), (1.03, 1, drop), (1.17, -7, wood(640, .07)), (1.25, -12, wood(700, .07)), (1.3, -17, wood(760, .06))), ((23, -14), (41, -18)), .35, -20)


def ball_fire(i, v):
    d = .3
    return stack((0, 0, blub(330 * v, 2.4, 1.5)), (0, -3, snap(1.2, (900, -3), (3000, 0), (8000, -8))), (.004, -5, air(d, 2.6 * v, .8, (0, 0), (.06, -6), (d, -50))))


def hit_white(i, v): return stack((0, 0, hiss(.22, (500, -4), (1500, 0), (4200, -6)) * lev(.22, (0, 0), (.03, -9), (.22, -50))), (0, -4, thud(.12, 240, 130, .07)), (.03, -12, rush(hz(.25, (0, 1), (.25, .5)), (900, 0), (2600, -6)) * flutter(np.full(round(SR * .25), 40.), .6) * lev(.25, (0, 0), (.25, -40))))


def hit_red(i, v):
    lo, hi = boom(.7, 210, 52, .4)
    return stack((0, 0, lo), (0, -1, hi), (0, -2, snap(5, (300, -2), (1200, 0), (5000, -5))), (.01, -7, hiss(.6, (250, 0), (900, -4), (3200, -12)) * lev(.6, (0, 0), (.12, -9), (.6, -50))), (.02, -11, crackle(.5, 130) * lev(.5, (0, 0), (.5, -24))))


def hit_blue(i, v):
    d, f = .42, (420, 500, 590)[i]
    b = tone(hz(d, (0, f * .6), (.05, f * 1.5), (.14, f), (d, f * 1.06)) * (1 + .05 * np.sin(2 * np.pi * 19 * T(d))), 1, .3, .18) * lev(d, (0, -3), (.02, 0), (.15, -7), (d, -46))
    return stack((0, 0, b), (0, -4, wood(f * 2, .07)), (0, -7, thud(.1, 300, 180, .05)))


def hit_green(i, v):
    out = [(k * .055, -2 - k, bell(.9, note(n), .6, 1)) for k, n in enumerate((72, 76, 79, 84))]
    return stack(*out, (.02, -10, bubbles(.5, 26, ((0, 500), (.5, 900)), ((0, 1100), (.5, 2000)))))


def hit_gold(i, v):
    lo, hi = boom(.9, 190, 48, .55)
    k = [(.05 + j * .05, -7 - j * .8, handbell(1.0, note(n), .7)) for j, n in enumerate((84, 88, 91, 96))]
    return stack((0, -1, lo), (0, -3, hi), (0, -2, snap(5, (400, -2), (2200, 0), (7000, -4))), (0, -3, bell(1.6, 523, 1.1, 2)), *k, (.05, -12, fizz(.9, 160) * lev(.9, (0, 0), (.9, -30))))


def fan_shake(i, v):
    d = .62
    w = _balls(d, 90 + 120 * np.maximum(0, np.sin(2 * np.pi * 5 * T(d))), (0, -14), (.1, -3), (.38, 0), (.45, -20), (d, -60))
    return stack((0, 0, w), (.4, 2, thud(.2, 260, 110, .12)), (.4, -2, snap(3, (500, 0), (2500, -3))), (.41, -6, air(.2, 2.4, .9, (0, 0), (.2, -46))))


# ================================================================ Closing Time
def shut_fall(i, v):
    d = .32
    return rattle(d, hz(d, (0, 30 * v), (.25, 92 * v), (d, 110 * v)), (620, 1700), (0, -12), (.05, -4), (.25, 0), (d, -3))


def shut_slam(i, v):
    f = (88, 78, 97)[i] * v
    lo, hi = boom(1.1, 170, 44, .5)
    tail = rattle(.7, hz(.7, (0, 48), (.7, 9)), (500, 1400), (0, -2), (.15, -9), (.7, -40))
    x = stack((0, 0, lo), (0, 0, hi), (0, -1, sheet(1.3, f, 1, 1)), (0, -1, snap(4, (250, -2), (1200, 0), (5200, -4))), (.03, -8, tail), (.02, -15, rubble(.7, 12)))
    return space(x, ((19, -11), (37, -15), (61, -19)), .55, -17)


def shut_up(i, v):
    d = .68
    return stack((0, 0, rattle(d, hz(d, (0, 24), (.3, 74), (.55, 104), (d, 60)), (760, 2000), (0, -10), (.1, -3), (.5, 0), (.6, -8), (d, -46))), (.55, -3, slat(480, .14)), (.56, -6, thud(.16, 220, 120, .09)))


def shut_fling(i, v):
    d = .34
    up = rattle(d, hz(d, (0, 60), (.2, 190), (d, 150)), (800, 2400), (0, -8), (.05, 0), (.26, 0), (d, -30))
    return space(stack((0, -2, up), (0, -7, air(.4, .9, 2.6, (0, -14), (.2, 0), (.4, -40))), (.22, 0, sheet(.9, 120 * v, .8, 2)), (.22, -2, thud(.3, 260, 90, .18)), (.22, -4, snap(3, (500, -2), (2400, 0)))), ((23, -12),), .4, -18)


def shut_small(i, v):
    return stack((0, 0, rattle(.14, hz(.14, (0, 60), (.14, 130)), (900, 2100), (0, -8), (.14, 0))), (.13, 1, sheet(.7, 150 * v, .6, 1)), (.13, 0, thud(.3, 260, 80, .16)), (.13, -3, snap(3, (400, -2), (2200, 0))))


def shut_block(i, v):
    f = (190, 232, 165)[i] * v
    return stack((0, 0, sheet(.5, f, .45, 2)), (0, -2, snap(1.5, (900, -3), (3600, 0))), (0, -6, thud(.12, 320, 160, .07)), (.05, -14, rattle(.2, np.full(round(SR * .2), 40.), (900, 1800), (0, 0), (.2, -30))))


def kick_out(i, v): return stack((0, 0, thud(.26, 300, 70, .18)), (0, 0, sheet(.9, 128, .7, 2)), (0, -2, snap(3, (350, -2), (2000, 0), (6000, -5))), (.01, -4, air(.4, 2.6, .6, (0, 0), (.1, -5), (.4, -50))))


# ================================================================ Side Door
def door_open(i, v): return stack((0, -3, steel(900, .1, .8)), (.03, -6, steel(1250, .08, .6)), (.05, -4, creak(.2, 140, 240, (0, -12), (.06, 0), (.2, -30))), (.07, 0, air(.34, .6, 1.9, (0, -24), (.16, 0), (.34, -46))))
def door_shut(i, v): return stack((0, 0, thud(.3, 230, 74, .18)), (0, -4, wood(150, .2, 3)), (0, -4, snap(3, (250, 0), (1400, -4))), (.02, -8, steel(820, .1, .9)), (.06, -12, steel(1040, .08, .6)))
def trap_open(i, v): return stack((0, -2, steel(760, .1, 1)), (.02, 0, sheet(.6, 110, .6, 0)), (.02, -1, thud(.3, 260, 80, .16)), (.05, -3, creak(.2, 90, 60, (0, 0), (.2, -30))), (.06, -2, air(.55, 1.6, .5, (0, -14), (.12, 0), (.55, -46))))
def whoosh(i, v): return flange(air(.34, (1.5, 1.9, 1.2)[i], .5, (0, -26), (.09, 0), (.34, -52)), line(.34, (0, .2), (.34, 1.4)), .6)


# ================================================================ Bell Ringer
def swing(i, v): return flange(air(.24, (2.1, 2.5, 1.8)[i], .7, (0, -24), (.07, 0), (.24, -54), colour=((500, -14), (1300, 0), (3400, -4), (8000, -16))), line(.24, (0, .15), (.24, 1.1)), .6)


def bell_hit(i, v):
    f = (1244, 1480, 1108)[i]
    return stack((0, 0, thud(.2, 320, 96, .12, 2.6)), (0, -2, snap(2.2, (500, -2), (2600, 0), (8000, -6))), (0, -4, bell(.35, f, .22, 2)), (.002, -7, hiss(.09, (240, -6), (600, 0), (1500, -8)) * lev(.09, (0, 0), (.09, -40))))


def bell_big(i, v):
    lo, hi = boom(1.2, 160, 46, .6)
    return space(stack((0, 0, bell(3.0, 196, 2.3, 1, 2)), (0, -2, lo), (0, -3, hi), (0, -2, snap(4, (300, -2), (1500, 0), (5000, -5))), (.02, -11, bell(2.6, 392, 1.6, 2))), ((29, -12), (53, -16)), 1.1, -15)


def bell_ring(i, v):
    k = [(j * .088, -(j % 2) * 2.5 - .4 * j, handbell(.8, 1318 * (1.0 if j % 2 else 1.02), .6)) for j in range(9)]
    return space(stack(*k, (.0, -8, tone(hz(.9, (0, 300), (.9, 190)), 1, .3) * lev(.9, (0, -20), (.1, 0), (.9, -50)))), ((31, -12),), .7, -16)


# ================================================================ Grand Opening
def open_strain(i, v):
    d = 1.0
    f = hz(d, (0, 58), (.5, 74), (d, 96)) * wander(d, 14, .1)
    g = filt(drive(tone(f, 1, .7, .5, .4, .3, .2), 3), ("pk", 340, 4, 10), ("pk", 760, 5, 9), ("pk", 1500, 4, 5)) * flutter(hz(d, (0, 18), (d, 34)), .5) * lev(d, (0, -20), (.15, -5), (.8, 0), (d, -3))
    return stack((0, 0, g), (.0, -7, creak(d, 70, 150, (0, -20), (.3, -4), (d, 0))), (.05, -12, joints(d, (0, 14, .09, .05, 0))))


def open_up(i, v):
    lo, hi = boom(1.4, 130, 40, .8)
    up = rattle(.5, hz(.5, (0, 40), (.35, 150), (.5, 120)), (420, 1500), (0, -6), (.08, 0), (.42, 0), (.5, -20))
    return space(stack((0, 0, up), (0, -4, air(.6, .6, 2.2, (0, -18), (.34, 0), (.6, -40))), (.38, 1, sheet(1.8, 62, 1.5, 0)), (.38, 2, sheet(1.3, 185, 1.1, 3)), (.38, 0, lo), (.38, -1, hi), (.38, -3, snap(6, (200, -2), (900, 0), (4000, -6)))), ((43, -10), (71, -13), (109, -17)), 1.2, -14)


def lamp_on(i, v):
    f = (1, 1.12, .9)[i]
    return stack((0, 0, steel(540 * f, .1, 1.1)), (0, -2, thud(.1, 240, 130, .05)), (.03, -8, hum(.7, 100, (0, -18), (.06, 0), (.7, -36))), (.03, -11, bell(.8, note((72, 74, 77)[i]), .6)), (.02, -16, crackle(.15, 120)))


def rules(i, v):
    """The four notes before an announcement."""
    k = [(j * .34, 0, filt(tone(np.full(round(SR * .9), note(n)), 1, .25, .12, .05) * lev(.9, (0, -40), (.008, 0), (.9, -44)), ("bp", 900, .5))) for j, n in enumerate((65, 69, 72, 77))]
    return space(stack(*k, (0, -24, hiss(1.9, (600, 0), (2400, -4)) * lev(1.9, (0, 0), (1.9, -20)))), ((60, -9), (118, -14)), 1.0, -12)


def ticket(i, v): return stack((0, 0, snap(.8, (1600, -4), (5000, 0))), (.004, -5, rush(hz(.07, (0, 1.4), (.07, .8)), (1400, -4), (3600, 0), (8000, -8)) * lev(.07, (0, 0), (.07, -40))), (.03, -7, bell(.35, note((88, 91, 93)[i]), .22)))
def settle(i, v): return stack((0, 0, wood((520, 590, 660)[i], .1, 1.6)), (0, -5, thud(.1, 250, 150, .06)), (.02, -4, bell(.9, note((72, 76, 79)[i]), .7, 1)))


def reach(i, v):
    d = 2.2
    notes = [60, 64, 67, 72, 76, 79, 84, 88]
    a = [(j * .075, -3, _pulse(note(n + 5), .2, .35)) for j, n in enumerate(notes)] + [(.62 + j * .09, -4 - .3 * j, _pulse(note((89, 93)[j % 2]), .12, .3)) for j in range(16)]
    lo, hi = boom(.8, 150, 50, .5)
    return space(stack((0, -2, lo), (0, -4, hi), *a, (0, -9, air(d, .6, 1.9, (0, -20), (.6, -4), (1.9, 0), (d, -30)))), ((47, -13),), .6, -16)


def suspense(i, v):
    """Three seconds of a drum roll that will not say."""
    d = 3.0
    t = moments(d, 24 + 10 * T(d) / d) if False else np.cumsum(np.full(110, .0285))
    roll = place(d, [(x, U(.6, 1), filt(hiss(.05, (180, -4), (900, 0), (4200, -5)) * lev(.05, (0, 0), (.05, -36)), ("pk", 260, 2, 6))) for x in t if x < d - .06]) * lev(d, (0, -16), (1.5, -7), (2.9, 0), (d, -50))
    tick = place(d, [(j * .375, 1, wood(980 if j % 2 else 1180, .05)) for j in range(8)])
    rise = tone(hz(d, (0, 174), (d, 262)), 1, .4, .3, .2) * (1 + .5 * np.sin(2 * np.pi * 8 * T(d))) * lev(d, (0, -24), (2.9, 0), (d, -40))
    return stack((0, 0, roll), (0, -3, tick), (0, -9, rise))


def show_win(i, v):
    k = [(j * .1, -2, _pulse(note(n), .5 if j == 4 else .16, .45)) for j, n in enumerate((72, 76, 79, 76, 84))]
    return space(stack(*k, (.4, -3, bell(1.4, note(84), 1, 2)), (.4, -7, fizz(.9, 200) * lev(.9, (0, 0), (.9, -30))), (.4, -5, _clap(.3))), ((37, -14),), .6, -17)


def show_lose(i, v):
    f = lambda a, b, d: filt(drive(tone(hz(d, (0, note(a)), (d * .7, note(a) * .99), (d, note(b))) * (1 + .012 * np.sin(2 * np.pi * 5.5 * T(d))), 1, .6, .5, .3, .2), 2), ("pk", 700, 1.4, 7), ("lp", 2200, .7)) * lev(d, (0, -20), (.03, 0), (d * .8, -4), (d, -36))
    return stack((0, 0, f(65, 64.6, .26)), (.28, 0, f(64, 63.6, .26)), (.56, 0, f(62, 59, .66)))


def three(i, v):
    """Three alike: the bell of the whole street."""
    lo, hi = boom(1.6, 150, 42, 1.0)
    fan = [(.18 + j * .13, -4, _pulse(note(n), .6 if j == 5 else .14, .5)) for j, n in enumerate((65, 69, 72, 77, 81, 84))]
    low = [(.18 + j * .13, -7, _pulse(note(n), .6 if j == 5 else .14, .5)) for j, n in enumerate((53, 57, 60, 65, 69, 72))]
    bells = [(.2 + j * .17, -7 - j * .25, handbell(1.0, note((89, 93, 96, 93)[j % 4]), .6)) for j in range(15)]
    return space(stack((0, 0, bell(3.2, 174.6, 2.6, 1, 2)), (0, -2, lo), (0, -4, hi), (0, -3, snap(5, (300, -2), (2000, 0))), *fan, *low, *bells, (.8, -6, _cheer(2.2))), ((29, -12), (67, -16)), 1.0, -15)


def _cheer(d):
    """Not people. The memory of people on a busy evening."""
    x = sum(vowel(growl(np.full(round(SR * d), f) * wander(d, 5, .1), .8, .1), 6, (0, 700, 1250, 2600), (1, 620, 1100, 2500), low=300) * lev(d, (0, -30), (U(.1, .5), 0), (d * .7, -4), (d, -50)) for f in (150, 190, 232, 262, 300, 345))
    return filt(x, ("hp", 300, .7)) + .6 * place(d, [(t, U(.3, 1), _clap(.12)) for t in moments(d, 26)]) * np.max(np.abs(x))


def arcade_end(i, v): return space(stack(*[(j * .15, -j * 1.2, steel(600 - 40 * j, .1, 1.2)) for j in range(5)], *[(j * .15, -4 - j, thud(.12, 220, 120, .06)) for j in range(5)], (.75, 0, shut_up(0, 1)), (.0, -13, hum(.9, 100, (0, 0), (.6, -8), (.9, -50)))), ((41, -13),), .7, -16)
def jackpot_end(i, v): return space(stack((0, 0, bell(2.0, note(77), 1.4, 1)), (.25, -3, bell(1.8, note(72), 1.3, 1)), (.5, -5, bell(2.4, note(65), 1.8, 0)), (.5, -6, shut_slam(0, 1)[: SR])), ((43, -12),), 1.0, -14)


# ================================================================ Coinmaw
def maw_hum(i, v): return stack((0, 0, hum(1.5, (100, 97, 104)[i], (0, -20), (.3, 0), (1.1, 0), (1.5, -40))), (U(.5, .9), -9, stack((0, 0, steel(700 * v, .12, 1)), (.09, -5, steel(820 * v, .1, .8)))), (.1, -16, blub(210, 1.4, 3)))


def maw_wake(i, v):
    d = 1.2
    tear = tearing(d, 420, (0, 30), (.5, 60), (d, 20)) * lev(d, (0, -22), (.25, -8), (.45, 0), (.8, -8), (d, -50))
    roar = vowel(growl(hz(d, (0, 62), (.4, 96), (d, 54)), .9, .2), 8, (0, 340, 800, 2300), (.5, 720, 1300, 2700), (1, 300, 700, 2200)) * lev(d, (0, -40), (.35, -14), (.5, 0), (.9, -3), (d, -40))
    return stack((0, -3, tear), (0, 0, roar), (.4, -2, sheet(1.0, 104, .8, 1)), (.42, -7, rattle(.6, hz(.6, (0, 40), (.6, 14)), (420, 1300), (0, 0), (.6, -34))))


def maw_throw(i, v): return stack((0, 0, thud(.16, 220, 90, .1)), (0, -3, steel(520, .14, 1.4)), (.1, -3, air(.3, 1.7, .8, (0, -12), (.08, 0), (.3, -46))), (.08, -8, steel(1350, .1, 1)))
def can_burst(i, v): return stack((0, 0, snap(3, (700, -3), (2800, 0), (8000, -3))), (0, -3, steel(1180 * v, .16, 1.5)), (.005, -3, hiss(.5, (1400, -6), (4200, 0), (9000, -3)) * lev(.5, (0, 0), (.08, -6), (.5, -44))), (.02, -9, fizz(.6, 260) * lev(.6, (0, 0), (.6, -26))), (.13, -9, steel(1320, .1, 1)), (.24, -14, steel(1290, .1, 1)))


def maw_tip(i, v):
    lo, hi = boom(1.0, 150, 40, .6)
    return space(stack((0, 0, lo), (0, 0, hi), (0, -1, sheet(1.1, 74, .9, 0)), (0, 1, sheet(.9, 205, .8, 3)), (0, 1, snap(6, (300, -2), (1000, 0), (4200, -4))), (.02, -5, rattle(.8, hz(.8, (0, 60), (.8, 10)), (600, 1800), (0, 0), (.3, -9), (.8, -40))), (.03, -13, rubble(.8, 16))), ((27, -12),), .5, -18)


def maw_coil(i, v):
    d = .9
    s = tone(hz(d, (0, 90), (.3, 420), (.5, 300), (d, 130)) * (1 + .09 * np.sin(2 * np.pi * 27 * T(d))), 1, .6, .5, .4, .3) * lev(d, (0, -16), (.28, 0), (.6, -6), (d, -40))
    return stack((0, 0, filt(s, ("pk", 1100, 2, 8), ("lp", 4200, .7))), (0, -4, air(d, .8, 1.6, (0, -20), (.28, 0), (d, -44))), (.3, -4, steel(660, .2, 2)))


def maw_hurt(i, v): return stack((0, 0, sheet(.4, (150, 176)[i], .4, 1)), (0, -2, thud(.16, 260, 110, .09)), (.02, -3, vowel(growl(hz(.3, (0, 130), (.3, 70)), .9, .2), 5, (0, 600, 1200, 2500), (1, 380, 900, 2300)) * lev(.3, (0, -8), (.04, 0), (.3, -40))))
def maw_death(i, v): return stack((0, 0, vowel(growl(hz(1.4, (0, 120), (.5, 74), (1.4, 32)), .9, .25), 8, (0, 700, 1300, 2600), (1, 260, 620, 2000)) * lev(1.4, (0, -6), (.2, 0), (1.4, -44))), (.3, -2, sheet(1.0, 90, .9, 0)), (.3, -3, thud(.3, 200, 60, .2)), (.45, -5, place(1.2, [(t, U(.4, 1), steel(U(700, 1500), .14, 1.3)) for t in moments(1.0, 16)])), (.2, -10, fizz(1.2, 150) * lev(1.2, (0, 0), (1.2, -34))))
def maw_step(i, v): return stack((0, 0, thud(.2, 190, (62, 70)[i], .12)), (.02, -8, rattle(.16, np.full(round(SR * .16), 34.), (600, 1300), (0, 0), (.16, -28))))


# ================================================================ Crease
def _paper(d, rate, *env):
    t = moments(d, rate)
    return filt(shocks(d, t, S.rng.uniform(.00005, .0004, len(t)), heavy(len(t), .9)), ("hp", 700, .7), ("pk", 1900, 1, 7), ("pk", 4600, 1.4, 6), ("lp", 11000, .7)) * lev(d, *env)


def crease_idle(i, v): return _paper(.7, 210 + 160 * np.maximum(0, np.sin(2 * np.pi * (3, 4, 2.4)[i] * T(.7))), (0, -24), (.2, 0), (.45, -8), (.7, -46))
def crease_peel(i, v): return stack((0, 0, tearing(.9, 700, (0, 50), (.4, 90), (.9, 60)) * lev(.9, (0, -24), (.15, -8), (.5, 0), (.62, -18), (.9, -50))), (.45, -3, _paper(.45, 900, (0, 0), (.45, -40))), (.5, -4, air(.35, 1, 2, (0, -16), (.12, 0), (.35, -44))))


def crease_count(i, v):
    k = [(t, 0, stack((0, 0, snap(.6, (1300, -3), (4200, 0))), (0, -6, _paper(.06, 1500, (0, 0), (.06, -30))))) for t in (.08, .28, .48)]
    return stack(*k, (.56, 1, _paper(.25, 1700, (0, 0), (.25, -40))), (.56, -4, bell(.9, (311, 329)[i % 2], .8, 2)), (.56, -6, thud(.12, 260, 140, .07)))


def crease_cut(i, v): return stack((0, 0, flange(air(.2, (2.4, 2.8, 2.1)[i], .7, (0, -10), (.03, 0), (.2, -56), colour=((900, -14), (2500, 0), (5200, -3), (11000, -12))), line(.2, (0, .1), (.2, 1)), .7)), (.01, -4, steel((2300, 2600, 2050)[i], .12, 1.1)), (0, -6, _paper(.12, 1800, (0, 0), (.12, -36))))
def crease_fold(i, v): return stack(*[(j * .1, -j * .5, _paper(.09, 1500, (0, -10), (.02, 0), (.09, -36))) for j in range(4)], (.42, -6, snap(.8, (1200, 0), (4000, -2))))
def crease_dive(i, v): return stack((0, 0, air(.8, .9, 2.2, (0, -26), (.35, 0), (.8, -46))), (0, -6, _paper(.8, 900, (0, -20), (.35, 0), (.8, -40)) * (.5 + .5 * np.abs(np.sin(2 * np.pi * 17 * T(.8))))))
def crease_hurt(i, v): return stack((0, 0, _paper(.22, 2200, (0, 0), (.06, -6), (.22, -40))), (0, -3, thud(.1, 280, 150, .05)), (.01, -8, vowel(growl(hz(.2, (0, (420, 480)[i]), (.2, 240)), 2, .2), 4, (0, 900, 1900, 3200), (1, 500, 1300, 2800)) * lev(.2, (0, 0), (.2, -40))))
def crease_death(i, v): return stack((0, 0, _paper(1.0, 2600 * np.exp(-T(1.0) * 1.6) + 200, (0, -6), (.1, 0), (.5, -8), (1.0, -46))), (.05, -6, vowel(growl(hz(.7, (0, 420), (.7, 120)), 2, .25), 6, (0, 900, 1900, 3200), (1, 380, 900, 2400)) * lev(.7, (0, 0), (.7, -44))), (.55, -8, wood(260, .1, 2)))


# ================================================================ sense, the Lodger
def sense_on(i, v):
    d = 1.0
    sh = sum(tone(np.full(round(SR * d), f * 1.0), 1, .1) * lev(d, (0, -22), (.5 + .04 * j, -3 * j), (d, -40)) for j, f in enumerate((392, 587, 784, 1175, 1568)))
    return space(stack((0, -9, bell(.5, 1568, .3)), (0, 0, sh), (0, -8, air(d, .5, 2.0, (0, -24), (.5, 0), (d, -46))), (.5, -4, thud(.3, 110, 58, .2)), (.5, -5, bell(1.0, 784, .8))), ((53, -12),), .9, -14)


def sense_beat(i, v):
    """A heart behind a wall. The knock on top is what a phone's speaker can play; the thud alone would be silence there."""
    beat = lambda f, k: stack((0, 0, thud(.2, f, f * .52, .13, 1.6)), (0, -1, thud(.1, f * 5.2, f * 2.9, .045)), (0, -5, wood(f * 4.4 * k, .09, 1.8)))
    return filt(stack((0, 0, beat(96, 1)), (.17, -3, beat(84, .9))), ("lp", 1900, .7))
def sense_off(i, v): return stack((0, 0, air(.5, 1.8, .5, (0, -14), (.1, 0), (.5, -50))), (.0, -5, tone(hz(.5, (0, 784), (.5, 392)), 1, .2) * lev(.5, (0, 0), (.5, -44))))
def wrong(i, v): return space(stack((0, 0, filt(drive(tone(hz(.7, (0, 116), (.7, 98)), 1, .8, .6, .5), 2.5), ("lp", 900, .8)) * lev(.7, (0, -20), (.02, 0), (.5, -6), (.7, -44))), (0, -2, thud(.2, 200, 80, .12)), (.0, -6, tone(np.full(round(SR * .7), 104.), 1, .8, .5) * lev(.7, (0, -20), (.02, 0), (.7, -40)))), ((31, -14),), .3, -20)


def right(i, v):
    """The moment the street goes quiet: a clock stops, a low chord, one thin note that does not belong."""
    d = 2.6
    chord = sum(tone(np.full(round(SR * d), f) * (1 + .003 * np.sin(2 * np.pi * (4 + j) * T(d))), 1, .5, .3, .15) * lev(d, (0, -30), (.05, 0), (1.2, -5), (d, -46)) for j, f in enumerate((55, 58.3, 82.4, 110.0)))
    thin = tone(np.full(round(SR * d), 1244.5) * (1 + .004 * np.sin(2 * np.pi * 6 * T(d))), 1, .1) * lev(d, (0, -60), (.5, -20), (1.6, 0), (d, -36))
    lo, hi = boom(1.3, 110, 36, .9)
    return space(stack((0, 0, filt(chord, ("lp", 1400, .7))), (0, -2, lo), (0, -4, hi), (0, -12, thin), (0, -8, wood(1500, .05)), (.02, -14, bell(2.0, 220, 1.6))), ((67, -11), (131, -15)), 1.6, -12)


def knock(i, v):
    """Knuckles. On a forehead. It sounds like a door, and that is the trouble with it."""
    return space(stack((0, 0, wood(196 * v, .16, 3)), (0, -3, wood(420 * v, .1, 1.5)), (0, -5, thud(.12, 230, 130, .07)), (.0, -9, snap(1, (700, 0), (2600, -4)))), ((11, -9), (23, -13)), .4, -14)


def latch(i, v): return space(stack((0, 0, steel(620, .14, 1.4)), (.012, -3, wood(300, .08, 1.5)), (.14, -1, steel(480, .16, 1.6)), (.15, -6, thud(.1, 220, 140, .05))), ((13, -10),), .35, -16)
def face_open(i, v):
    d = 1.5
    return space(stack((0, 0, creak(d, 58, 128, (0, -14), (.2, -2), (.7, 0), (1.2, -10), (d, -46))), (.05, -5, creak(1.2, 92, 170, (0, -20), (.4, 0), (1.2, -40))), (.1, -11, _music_box(1.4)), (.0, -13, hum(d, 60, (0, -30), (.7, 0), (d, -20)))), ((17, -9),), .5, -15)


def _music_box(d):
    return place(d, [(j * .28, .8 - .08 * j, bell(.9, note(n), .5, 3)) for j, n in enumerate((89, 86, 88, 81, 84))])


def room(i, v):
    """The inside of a head, if somebody has lived there for a long time: a clock, a lamp, a record nobody turns over."""
    d = 6.0
    ticks = place(d, [(j * .5, 1 if j % 2 else .7, wood(1500 if j % 2 else 1250, .04)) for j in range(12)])
    rec = place(d, [(j * .5 + .02, .7, tone(np.full(round(SR * .7), note(n)) * (1 + .012 * np.sin(2 * np.pi * .9 * T(.7))), 1, .4, .15) * lev(.7, (0, -20), (.02, 0), (.7, -36))) for j, n in enumerate((69, 72, 76, 74, 72, 69, 68, 71, 74, 72, 71, 68))])
    return stack((0, -3, ticks), (0, -4, filt(rec, ("bp", 900, .9), ("lp", 2600, .7))), (0, -16, crackle(d, 26)), (0, -13, hum(d, 60, (0, -20), (.5, 0), (5.5, 0), (d, -20))))


def arm_out(i, v): return stack((0, 0, air(.55, .8, 2.4, (0, -22), (.2, 0), (.55, -44))), (.04, -2, joints(.5, (0, 9, .05, .03, 0))), (0, -6, creak(.4, 190, 420, (0, -10), (.16, 0), (.4, -34))), (.2, -3, thud(.14, 260, 120, .08)))
def lodger_hurt(i, v): return stack((0, 0, wood((170, 205)[i], .16, 2.5)), (0, -3, thud(.14, 240, 110, .08)), (.01, -4, vowel(growl(hz(.32, (0, (190, 220)[i]), (.32, 120)), 1.0, .1), 5, (0, 560, 1050, 2500), (1, 400, 800, 2300)) * lev(.32, (0, -8), (.03, 0), (.32, -42))))
def keys(i, v): return stack((0, 0, place(.5, [(t, U(.4, 1), steel(U(1700, 3400), .12, 1.1)) for t in np.sort(S.rng.uniform(0, .26, 11))])), (.1, -3, air(.3, 2.2, 1, (0, -12), (.06, 0), (.3, -46))))
def key_hit(i, v): return stack((0, 0, steel((1900, 2200, 1750)[i], .2, 1.8)), (0, -4, wood(330, .08)), (0, -5, snap(.8, (1500, -2), (5000, 0))))


def lodger_slam(i, v):
    lo, hi = boom(1.2, 140, 38, .8)
    return space(stack((0, 0, lo), (0, 0, hi), (0, -1, wood(92, .5, 7)), (0, 0, wood(470, .2, 3.4)), (0, 1, sheet(.7, 190, .7, 3)), (0, 1, snap(6, (300, 0), (1100, 0), (3600, -5))), (.03, -10, place(.6, [(t, U(.3, 1), steel(U(900, 2200), .1, 1)) for t in moments(.5, 22)])), (0, -13, rubble(.9, 18))), ((33, -10), (59, -14)), .9, -14)


def leave(i, v): return stack((0, 0, latch(0, 1)), (.28, -2, creak(.5, 120, 260, (0, -8), (.3, 0), (.5, -30))), (.5, 0, blub(190, 2.2, 3.5)), (.52, -3, hiss(.3, (300, 0), (900, -3), (2600, -12)) * lev(.3, (0, 0), (.3, -46))), (.6, -4, joints(.8, (0, 16, .06, .035, 0))), (.5, -9, _music_box(.9)))
def core_run(i, v): return joints(.42, (0, (7, 8, 6)[i], .058, .05, 0))
def core_hurt(i, v): return stack((0, 0, steel((1500, 1750)[i], .2, 1.6)), (0, -5, wood(520, .06)), (.01, -3, vowel(growl(hz(.25, (0, 520), (.25, 300)), .8, .1), 4, (0, 800, 1500, 3000), (1, 500, 1100, 2700)) * lev(.25, (0, 0), (.25, -40))))
def core_death(i, v): return space(stack((0, 0, place(.9, [(t, U(.3, 1), steel(U(2200, 5200), .12, .9)) for t in moments(.5, hz(.5, (0, 90), (.5, 14)))])), (0, -2, snap(3, (1600, -3), (6000, 0))), (0, -4, vowel(growl(hz(.9, (0, 420), (.9, 90)), .8, .2), 6, (0, 800, 1500, 3000), (1, 320, 700, 2200)) * lev(.9, (0, 0), (.9, -46))), (.1, -9, hum(.9, 60, (0, 0), (.9, -50))), (.55, -7, _music_box(1.4))), ((23, -13),), .8, -16)
def moved_in(i, v): return space(stack((0, 0, blub(240, .5, 4)), (.16, 0, wood(150, .24, 3.5)), (.16, -3, thud(.2, 200, 90, .12)), (.24, -4, steel(560, .14, 1.3)), (.4, -7, vowel(growl(hz(.9, (0, 110), (.9, 82)), 1.1, .08), 5, (0, 500, 900, 2400), (1, 330, 800, 2300)) * lev(.9, (0, -24), (.25, 0), (.9, -44)))), ((19, -11),), .4, -16)
def far_door(i, v): return filt(space(stack((0, 0, wood(120, .3, 5)), (0, -2, thud(.3, 150, 62, .2)), (.07, -10, steel(520, .12, 1.2))), ((90, -7), (170, -10), (260, -13)), 2.2, -6), ("lp", 1500, .7))
def dazed(i, v): return vowel(growl(hz(.8, (0, 150), (.3, 185), (.8, 130)), .9, .06), 6, (0, 420, 900, 2400), (.4, 620, 1150, 2500), (1, 400, 850, 2300)) * lev(.8, (0, -26), (.2, 0), (.5, -4), (.8, -44))


def talk(i, v):
    """Words heard through a wall: the tune of speech without the speech."""
    f0, d = (210, 150, 185, 235)[i], .62
    syl, out = ((0, .11), (.13, .09), (.24, .15), (.43, .16)), []
    for k, (t, n) in enumerate(syl):
        f = f0 * (1, 1.18, .94, 1.06)[(k + i) % 4]
        m = ((400, 900, 2400), (620, 1150, 2500), (350, 1900, 2700), (500, 1000, 2400))[(k * 3 + i) % 4]
        out.append((t, -k * .7, vowel(growl(hz(n, (0, f), (n, f * .93)), .25, .03), 3, (0, *m), (1, *m)) * lev(n, (0, -14), (.02, 0), (n * .7, -3), (n, -34))))
    return stack(*out)


def gasp(i, v): return stack((0, 0, vowel(hiss(.4, (300, 0), (4000, -6)), 5, (0, 500, 1500, 2700), (1, 850, 1700, 2900)) * lev(.4, (0, -30), (.12, 0), (.26, -4), (.4, -46))), (.12, -4, vowel(growl(hz(.3, (0, 340), (.1, 420), (.3, 360)), .6, .05), 4, (0, 700, 1300, 2700), (1, 760, 1350, 2700)) * lev(.3, (0, -18), (.06, 0), (.3, -40))))


# ================================================================ music: "Last Light", the street's own tune
def _pulse(f, d, duty=.5, vib=.0):
    """A little organ with a reed in it."""
    n = round(SR * d)
    ph = np.cumsum(np.full(n, f) * (1 + vib * np.sin(2 * np.pi * 5.6 * np.arange(n) / SR))) / SR
    x = sum((np.sin(2 * np.pi * k * ph) / k) * np.sin(np.pi * k * duty) * 2 for k in range(1, max(2, min(22, int(9000 / f)))))
    return x * np.minimum(1, np.arange(n) / 120) * np.minimum(1, (n - np.arange(n)) / 700) * np.exp(-np.arange(n) / SR * .9)


def _marimba(f, d=.5): return ring(d, (f, 0, .34), (f * 3.93, -9, .09), (f * 9.2, -18, .03)) * fade_in(d, .0008)
def _clap(d=.16): return place(d, [(t, a, filt(hiss(.05, (800, -4), (1700, 0), (4200, -6)), ("bp", 1500, .8)) * lev(.05, (0, 0), (.05, -44))) for t, a in ((0, .6), (.011, .7), (.023, 1))])
def _kick(d=.2): return thud(d, 165, 52, .13, 1.7)
def _snare(d=.18): return stack((0, 0, hiss(d, (500, -3), (2200, 0), (7000, -3)) * lev(d, (0, 0), (.05, -10), (d, -46))), (0, -4, thud(.1, 260, 170, .06, 1.4)))
def _hat(d=.05, open_=False): return hiss(.16 if open_ else d, (6000, -4), (9500, 0)) * lev(.16 if open_ else d, (0, 0), (.16 if open_ else d, -44))


def _brass(f, d):
    n = round(SR * d)
    x = sum(np.sin(2 * np.pi * f * k * (1 + .002 * s) * np.arange(n) / SR + s) / k for k in range(1, max(2, min(14, int(6000 / f)))) for s in (-1, 1))
    return filt(x, ("lp", 2600, .9)) * np.minimum(1, np.arange(n) / 380) * np.minimum(1, (n - np.arange(n)) / 900)


BPM = 132
BEAT = 60 / BPM
#        eight steps of half a beat to a bar. '-' holds, '.' is a rest
A1 = "c5 . a4 c5 . d5 c5 a4 | g4 . e4 g4 . a4 g4 - | f4 . f4 a4 . c5 d5 f5 | e5 - c5 - a4 . . . | d5 . d5 c5 . bb4 d5 - | c5 . c5 bb4 . a4 c5 - | bb4 . a4 g4 . bb4 d5 c5 | g4 - c5 - e5 - . ."
A2 = "c5 . a4 c5 . d5 c5 a4 | g4 . e4 g4 . a4 g4 - | f4 . f4 a4 . c5 d5 f5 | e5 - c5 - a4 . . . | d5 . d5 c5 . bb4 d5 - | c5 . c5 bb4 . a4 c5 - | bb4 . d5 f5 . e5 d5 c5 | f5 - - . f5 . c5 ."
B1 = "d5 - - f5 - - d5 - | e5 - - g5 - - e5 - | c5 e5 . a5 - . g5 e5 | f#5 - - - d5 - . . | g5 . g5 f5 . d5 bb4 - | e5 . e5 d5 . c5 g4 - | a4 . c5 f5 . a5 g5 f5 | g5 - e5 - c5 - . ."
A3 = "c5 . a4 c5 . d5 c5 a4 | g4 . e4 g4 . a4 g4 - | f4 . f4 a4 . c5 d5 f5 | e5 - c5 - a4 . c5 . | d5 . f5 a5 . g5 f5 d5 | c5 . f5 a5 . g5 f5 c5 | bb4 . d5 g5 . f5 e5 c5 | f5 . f5 f5 f5 - - -"
CH_A, CH_A2 = ["F", "C/E", "Dm", "Am", "Bb", "F/A", "Gm", "C7"], ["F", "C/E", "Dm", "Am", "Bb", "F/A", "Gm7C", "F"]
CH_B = ["Bb", "C", "Am", "D7", "Gm", "C", "F", "C7"]
CH = {"F": (53, (65, 69, 72)), "C/E": (52, (64, 67, 72)), "Dm": (50, (65, 69, 74)), "Am": (57, (64, 69, 72)), "Bb": (58, (65, 70, 74)), "F/A": (57, (65, 69, 72)), "Gm": (55, (62, 67, 70)), "C7": (48, (64, 67, 70)), "C": (48, (64, 67, 72)), "D7": (50, (66, 69, 72)), "Gm7C": (55, (65, 67, 70))}
NAMES = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}


def _midi(s):
    return 12 * (int(s[-1]) + 1) + NAMES[s[0]] + (1 if "#" in s else 0) - (1 if s[1:-1] == "b" else 0)


def _song(parts, lead=True, drums=True, intro=True):
    out, bar0 = [], 1 if intro else 0
    total = (bar0 + 8 * len(parts)) * 4 * BEAT
    if intro:  # somebody counts it in on the shutters
        for k, t in enumerate((0, .5, 1, 1.5, 2, 2.5, 3, 3.25, 3.5, 3.75)):
            out.append((t * BEAT, .5, slat(900 if k % 2 else 700)))
        out += [(3 * BEAT + j * BEAT / 4, .35, _pulse(note(n), BEAT / 4, .35)) for j, n in enumerate((60, 64, 67, 70))]
    for p, (mel, ch, style) in enumerate(parts):
        base = bar0 + 8 * p
        steps = [x for bar in mel.split("|") for x in bar.split()]
        assert len(steps) == 64, len(steps)
        i = 0
        while i < 64:
            if steps[i] not in "-.":
                n = 1
                while i + n < 64 and steps[i + n] == "-":
                    n += 1
                m, t, d = _midi(steps[i]), (base * 4 + i / 2) * BEAT, n * BEAT / 2 * .94
                out.append((t, .44, _pulse(note(m), d, .42, .006 if n > 1 else 0)))
                out.append((t, .44, _marimba(note(m + 12))))
                if style >= 2:
                    out.append((t, .17, _pulse(note(m + 12), d, .25)))
                if style >= 1:
                    out.append((t, .15, bell(.5, note(m + 24), .3)))
            i += n if steps[i] not in "-." else 1
        for b in range(8):
            root, tri = CH[ch[b]]
            t0 = (base + b) * 4 * BEAT
            second = (48, (64, 67, 70)) if ch[b] == "Gm7C" else (root, tri)
            for e in range(8):  # bass bounces in octaves, chords sit on the off beat
                r, tr = (root, tri) if e < 4 else second
                out.append((t0 + e * BEAT / 2, .36, filt(_pulse(note(r - 12 + (12 if e % 2 else 0)), BEAT / 2 * .8, .5), ("lp", 620, 1))))
                if e % 2:
                    for m in tr:
                        out.append((t0 + e * BEAT / 2, .13, _brass(note(m), BEAT / 2 * .55)))
            if style >= 1:  # pachinko sparkle
                for s in range(16):
                    if (s * 5 + b) % 8 < 5:
                        out.append((t0 + s * BEAT / 4, .05, _marimba(note(tri[s % 3] + 24), .2)))
            if drums:
                for q in range(4):
                    out.append((t0 + q * BEAT, .5 if style != 1 or q % 2 == 0 else .4, _kick())) if q % 2 == 0 or style >= 1 else None
                    if q % 2:
                        out.append((t0 + q * BEAT, .34, _snare()))
                        if style >= 1:
                            out.append((t0 + q * BEAT, .3, _clap()))
                for e in range(8):
                    out.append((t0 + e * BEAT / 2, .1 if e % 2 else .07, _hat(open_=e == 7 and b % 2 == 1)))
                if b == 7:
                    for s in range(4):
                        out.append((t0 + (3 + s / 4) * BEAT, .22 + .05 * s, _snare()))
    return place(total + .8, out), total


def tune(i, v):
    x, total = _song([(A1, CH_A, 0), (A2, CH_A2, 1), (B1, CH_B, 1), (A3, CH_A2, 2)])
    end = stack((0, 0, bell(1.4, note(65), 1, 1)), (0, -3, _kick()), (0, -4, _clap()))
    x = place(len(x) / SR, [(0, 1, x), (total - BEAT * .0, .7, end)])
    return space(drive(x, 1.15), ((23, -18), (41, -21)), .5, -22, pad=.2)


def radio(i, v):
    """The same tune from a speaker on a pole, years later. One whole round, so it loops."""
    x, total = _song([(A1, CH_A, 0), (A2, CH_A2, 0)], drums=True, intro=False)
    x = x[:round(total * SR)]
    n = len(x)
    pos = np.arange(round(n * 1.12)) / 1.12
    pos = pos + 26 * np.sin(2 * np.pi * 3 * pos / n * 1.0) * SR / 1000 * .3 + 2.2 * np.sin(2 * np.pi * round(n / SR * 4.5) * pos / n)
    y = np.interp(pos % n, np.arange(n), x)
    y = filt(np.r_[y, y[:SR]], ("hp", 420, .8), ("lp", 2300, .8), ("pk", 1100, 1.2, 7))
    y = np.r_[y[len(y) - SR:][:0], y][: len(pos)]
    wet = space(y, ((110, -6), (230, -10), (370, -14)), 1.2, -10, pad=1.5)
    tail = wet[len(pos):]
    wet = wet[: len(pos)]
    wet[: len(tail)] += tail  # what rings over the end starts the next round
    return wet + .03 * np.max(np.abs(wet)) * crackle(len(wet) / SR, 9)


# ================================================================ table: takes, loudness, blocks it carries, full strength within
P = dict(
    ui_tick=(1, -20, 0), ui_open=(1, -19, 0), ui_buy=(1, -15, 0), ui_deny=(1, -18, 0),
    drum_turn=(1, -17, 24), ball_fire=(2, -16, 24), fan_shake=(1, -15, 24), hit_white=(1, -18, 24), hit_red=(1, -12, 32, 3), hit_blue=(3, -16, 24), hit_green=(1, -16, 24), hit_gold=(1, -11, 40, 4),
    shut_fall=(1, -15, 32, 3), shut_slam=(3, -10.5, 48, 5), shut_up=(1, -15, 32, 3), shut_fling=(1, -12, 48, 4), shut_small=(1, -13, 32, 3), shut_block=(3, -14, 24), kick_out=(1, -12, 32, 3),
    door_open=(1, -16, 24), door_shut=(1, -14, 24), trap_open=(1, -13, 32, 3), whoosh=(3, -18, 24), swing=(3, -18, 20), bell_hit=(3, -14, 24), bell_big=(1, -9.5, 64, 6), bell_ring=(1, -12, 40, 4),
    open_strain=(1, -14, 32, 4), open_up=(1, -9, 64, 8), lamp_on=(3, -15, 40, 6), rules=(1, -15, 0), drum_big=(1, -12, 48, 10), settle=(3, -14, 48, 10), ticket=(3, -21, 0), reach=(1, -12, 0), suspense=(1, -15, 0), show_win=(1, -13, 0), show_lose=(1, -15, 0),
    three=(1, -9, 0), arcade_end=(1, -13, 0), jackpot_end=(1, -13, 0),
    sense_on=(1, -16, 0), sense_beat=(1, -17, 0), sense_off=(1, -19, 0), wrong=(1, -14, 0), right=(1, -11, 0))
H = dict(
    maw_hum=(3, -22, 16), maw_wake=(1, -11, 32, 3), maw_throw=(1, -15, 24), can_burst=(2, -14, 24), maw_tip=(1, -10, 40, 4), maw_coil=(1, -13, 32, 3), maw_hurt=(2, -14, 24), maw_death=(1, -12, 32, 3), maw_step=(2, -18, 20),
    crease_idle=(3, -22, 16), crease_peel=(1, -14, 24, 3), crease_count=(2, -13, 32, 4), crease_cut=(3, -15, 24), crease_fold=(1, -16, 24), crease_dive=(1, -14, 32, 3), crease_hurt=(2, -15, 24), crease_death=(1, -14, 24),
    knock=(2, -11, 24, 6), latch=(1, -14, 24, 6), face_open=(1, -13, 24, 6), room=(1, -20, 16, 5), arm_out=(1, -13, 24, 4), lodger_hurt=(2, -14, 24), keys=(1, -15, 24), key_hit=(3, -15, 24), lodger_slam=(1, -9.5, 48, 5), leave=(1, -12, 32, 4),
    core_run=(3, -18, 20), core_hurt=(2, -14, 24), core_death=(1, -12, 32, 4), moved_in=(1, -12, 32, 4), far_door=(1, -17, 0))
N = dict(talk=(4, -19, 14), gasp=(1, -16, 20), dazed=(1, -18, 20))
M = dict(tune=(1, -12, 0), radio=(1, -20, 0))
DULL = {"maw_hum", "sense_beat", "sense_on", "sense_off", "wrong", "right", "room", "far_door", "radio", "talk", "dazed", "rules", "open_strain", "suspense", "face_open"}
SOUNDS = {**P, **H, **N, **M}
# what the game plays for our mobs by itself
VOICES = {"coinmaw": {"ambient": ("maw_hum", .8, .95, 1.05), "hurt": ("maw_hurt", 1, .92, 1.1), "death": ("maw_death", 1, .95, 1.05), "step": ("maw_step", .8, .9, 1.1)},
          "crease": {"ambient": ("crease_idle", .8, .9, 1.15), "hurt": ("crease_hurt", 1, .9, 1.15), "death": ("crease_death", 1, .95, 1.1)},
          "civilian": {"hurt": ("gasp", 1, .9, 1.15), "death": ("gasp", 1, .75, .85)},
          "lodger": {"hurt": ("lodger_hurt", 1, .92, 1.08)}, "lodger_core": {"hurt": ("core_hurt", 1, .95, 1.1), "death": ("core_death", 1, 1, 1), "step": ("core_run", .7, .95, 1.1)}}


def take(job):
    event, i, folder = job
    S.rng = np.random.default_rng(zlib.crc32(f"gs.{event}{i}".encode()))
    path = pathlib.Path(folder) / f"{event}{i}.ogg"
    x = globals()[event](i - 1, 1 + (S.rng.random() - .5) * .08)
    x = x - np.mean(x)
    if event in M:  # keep its length to the sample: it loops or it ends on the minute
        top = 10 ** (-1.6 / 20)
        x = np.tanh(x / np.max(np.abs(x)) * (1.5 if event == "tune" else 1.1))
        x = x / np.max(np.abs(x)) * (top if event == "tune" else top * .8)
    else:
        x = master(x, SOUNDS[event][1])
    encode(x, path, {"tune": 32000, "radio": 22050}.get(event, 22050 if event in DULL else 32000))
    return path.stat().st_size


def main(only=None):
    home = RP / "sounds/gs"
    home.mkdir(parents=True, exist_ok=True)
    jobs = [(e, i, str(home)) for e, s in SOUNDS.items() if not only or e in only for i in range(1, s[0] + 1)]
    with ProcessPoolExecutor() as pool:
        sizes = list(pool.map(take, jobs))
    defs = {}
    for cat, group in (("player", P), ("hostile", H), ("neutral", N), ("music", M)):
        for e, (takes, _, reach, *near) in group.items():
            defs[f"gs.{e}"] = {"category": cat, **({"min_distance": near[0] if near else 2, "max_distance": reach} if reach else {}), "sounds": [{"name": f"sounds/gs/{e}{i}", "volume": 1.0, "is3D": bool(reach), **({"stream": True} if e in M else {})} for i in range(1, takes + 1)]}
    write_json(RP / "sounds/sound_definitions.json", {"format_version": "1.14.0", "sound_definitions": defs})
    write_json(RP / "sounds.json", {"entity_sounds": {"entities": {f"gs:{w}": {"volume": 1, "pitch": [.9, 1.1], "events": {k: {"sound": f"gs.{s}", "volume": vol, "pitch": [a, b]} for k, (s, vol, a, b) in ev.items()}} for w, ev in VOICES.items()}}})
    if not only:
        keep = {f"{e}{i}.ogg" for e, i, _ in jobs}
        for f in home.glob("*.ogg"):
            if f.name not in keep:
                f.unlink()
    print(f"  sounds: {len(jobs)} files, {sum(sizes) // 1024} KB")


if __name__ == "__main__":
    main(set(sys.argv[1:]) or None)

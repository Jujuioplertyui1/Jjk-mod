"""Sounds of Projection Sorcery: a projector that shows twenty-four pictures a second, film that whips and jams, glass, and air that cannot get out of the way.
Everything mechanical in here beats twenty-four times a second at `speed` 1. How the toolkit works is written in sound_kit.py; every name starts with `projection_`."""
from sound_kit import *  # noqa: F403

CATEGORY = "player"
FIELD = dict(taps=((61, -19), (107, -22)), wet=-17, colour=((120, -1), (480, 0), (2000, -11)))  # open land, and hills far away
FILM = ((500, -6), (1700, 0), (4600, -3), (9000, -13))
PAPER = ((900, -8), (2600, 0), (5200, -1), (11000, -12))
FPS = 24


def clack(f, weight=1.):
    """A small lever that falls into its place, and the box it sits in."""
    return stack((0, 0, snap(.7, (700, -6), (2200, 0), (6000, -3), (11000, -12), k=4)), (0, -4, steel(f, .12, .7)), (0, -6, thud(.1, 330 / weight, 150 / weight, .05 * weight, 2)))


def flaps(d, rate, colour=FILM, fall=190.):
    """Film or paper that strikes something again and again, `rate` times a second."""
    beats = np.flatnonzero(np.diff(np.floor(np.cumsum(rate) / SR)) > 0) / SR
    return place(d, [(t, rng.uniform(.7, 1), hiss(.03, *colour) * np.exp(-T(.03) * fall)) for t in beats])


def motor(speed):
    """The projector: a claw that pulls the film down picture by picture, the gears, and the fan of the lamp."""
    d = len(speed) / SR
    gears = tone(speed * 24 * 9, .6, 1, .3, .5, .2, .3) * (.68 + .32 * np.sin(phase(speed * FPS)))
    return stack((0, 0, flaps(d, speed * FPS)), (0, -8, filt(gears, ("pk", 820, 1, 6), ("lp", 3600, .7))), (0, -11, rush(speed ** .5, (260, -8), (800, 0), (2600, -8))))


def glasses(d, count, f, gather, long=1.):
    """Pieces of a pane that come down: big ones first, small ones last."""
    out = []
    for t in np.sort(np.minimum(rng.exponential(gather, count), d * .9)):
        g = f * np.exp(rng.uniform(-.1, .5) + min(1.1, t * 1.6))
        out.append((t, np.exp(-t * 2.2) * rng.uniform(.3, 1) * (f / g) ** .5, ring(.26, (g, 0, .15 * long), (g * 2.32, -3, .1 * long), (g * 4.25, -8, .06 * long)) * np.minimum(1, T(.26) / .0004)))
    return place(d, out)


def projection_step(i, v):
    """One picture further: a claw catches the film, and something made of glass answers."""
    bell = ring(.3, (1568 * v, 0, .22), (2352 * v, -5, .16), (3520 * v, -9, .1)) * np.minimum(1, T(.3) / .004)
    return space(stack((0, 0, clack(2100 * v)), (.028, -5, clack(2650 * v)), (.018, -9, bell)), t60=.15, wet=-20, pad=.1)


def projection_stuck(i, v):
    """The film jams: it goes on pulling, slower and slower."""
    d, slow = .9, hz(.9, (0, 46), (.25, 22), (.7, 5), (.9, 3))
    buzz = tone(hz(d, (0, 240 * v), (.2, 130 * v), (d, 52 * v)), 1, .6, .5, .4, .3) * (.55 + .45 * np.sin(phase(slow)))
    buzz = filt(drive(buzz, 2.4), ("pk", 900, 1, 6), ("lp", 3800, .7)) * lev(d, (0, -4), (.1, 0), (.35, -9), (d, -50))
    return space(stack((0, 0, thud(.3, 260, 70, .2, 3)), (0, -3, snap(1.6, (400, -2), (1400, 0), (4000, -6), k=4)), (.01, -3, flaps(d, slow) * lev(d, (0, 0), (.5, -6), (d, -20))), (.02, -9, buzz)), t60=.25, wet=-19, pad=.15)


def projection_run(i, v):
    """A flip book let go under the thumb, and the air that a body pushes aside."""
    d = .34
    pages = flaps(d, hz(d, (0, 26 * v), (.1, 60 * v), (d, 74 * v)), PAPER, 240) * lev(d, (0, -8), (.08, 0), (.24, -3), (d, -40))
    air = rush(hz(d, (0, .5), (.07, 1.9 * v), (.2, 1.5), (d, .6)), (260, -8), (800, 0), (2600, -4), (7000, -14)) * lev(d, (0, -24), (.05, 0), (.2, -6), (d, -50))
    return space(stack((0, -2, pages), (0, 0, air), (0, -6, thud(.12, 190, 80, .07, 2)), (.25, -8, clack(1900 * v))), t60=.2, wet=-19, pad=.12)


def projection_hit(i, v):
    """A blow in the middle of a step: short, dry, and a picture is taken of it."""
    slap = hiss(.08, (700, -4), (2400, 0), (6000, -6)) * np.exp(-T(.08) * 70)
    return space(stack((0, 0, snap(1.3, (350, -2), (1300, 0), (4500, -4), (10000, -12), k=4.5)), (0, -2, thud(.2, (260, 230, 290)[i] * v, 74, .12, 3)), (0, -6, slap), (.035, -10, clack(2300 * v))), t60=.18, wet=-19, pad=.1)


def projection_charge(i, v):
    """The reel is wound up: gears that climb, and film that starts to sing."""
    d = 1.25
    speed = hz(d, (0, .4), (.5, 1), (d, 3.3))
    sing = tone(hz(d, (0, 180 * v), (.4, 330 * v), (d, 1320 * v)), 1, .3, .2) * lev(d, (0, -40), (.5, -10), (d - .03, 0), (d, -40))
    film = flange(rush(hz(d, (0, .4), (d, 2.4)), (300, -8), (900, 0), (2800, -4), (7000, -16)), 1.6 + 1.2 * np.sin(phase(hz(d, (0, 2), (d, 9))))) * lev(d, (0, -30), (.6, -8), (d - .03, 0), (d, -40))
    return space(stack((0, 0, motor(speed) * lev(d, (0, -16), (.2, -6), (d - .02, 0), (d, -40))), (0, -4, film), (0, -13, sing)), t60=.25, wet=-20, pad=.12)


def projection_shutter(i, v):
    """A camera: the mirror goes up, the curtain runs, and what was caught turns to glass."""
    curtain = hiss(.045, (1200, -4), (3500, 0), (8000, -6)) * hann(.045)
    still = ring(.7, (1318 * v, -3, .5), (1976 * v, 0, .42), (2960 * v, -4, .3), (4186 * v, -8, .2), (5919 * v, -11, .13)) * np.minimum(1, T(.7) / .012)
    frost = crackle(.32, hz(.32, (0, 900), (.32, 60)), 3000, 7000) * lev(.32, (0, 0), (.32, -26))
    return space(stack((0, 0, clack(1500 * v, 1.2)), (.03, -7, curtain), (.07, -1, clack(1950 * v)), (.075, -8, still), (.08, -13, frost)), t60=.35, wet=-19, pad=.15)


def projection_break(i, v):
    """The pane goes: one hard crack, big pieces, then small ones that take their time to come down."""
    d = 1.05
    crack = fracture(.3, 2700 * v, .045, 5200)
    return space(stack((0, 0, snap(2, (400, -3), (1800, 0), (6000, -2), (12000, -9), k=5)), (0, -4, thud(.28, 210, 66, .18, 3)), (0, -2, crack), (.012, -4, glasses(d, 46, 1650 * v, .17)), (.004, -9, hiss(.25, (2400, -5), (6200, 0), (11000, -6)) * np.exp(-T(.25) * 18))), t60=.35, wet=-19, pad=.15)


def projection_tick(i, v):
    """The pip that a film leader gives on its two: a thousand Hertz, and not much longer than one picture."""
    n = 1.5 / FPS
    pip = tone(np.full(len(T(n)), 1000.), 1, .12, .06) * np.minimum(1, T(n) / .002) * np.minimum(1, (n - T(n)) / .006)
    return space(stack((0, -4, pip), (0, -3, clack(1700)), (n, -12, clack(2200))), t60=.12, wet=-20, pad=.08)


def projection_scene(i, v):
    """The big shutter: the air is drawn in, it falls shut, and all that can be heard is the picture itself."""
    a, d = .2, 1.9
    breath = rush(hz(a, (0, .6), (a, 2.6)), (300, -8), (1100, 0), (3400, -5), (8000, -16)) * lev(a, (0, -30), (a - .01, 0), (a, -40))
    sub, over = boom(.9, 170, 40, .6, .05, 2.8, .05)
    pane = ring(d, (659, -4, 1.9), (988, 0, 1.7), (1482, -3, 1.3), (2217, -7, .9), (3322, -10, .6)) * np.minimum(1, T(d) / .03) * (.8 + .2 * np.sin(2 * np.pi * FPS * T(d)))
    run = motor(hz(d, (0, 1), (d, .5))) * lev(d, (0, -10), (.3, 0), (1.4, -4), (d, -40))
    return space(stack((0, -6, breath), (a, 0, clack(900, 1.7)), (a, 0, snap(3, (300, -2), (1300, 0), (5000, -2), (11000, -10), k=5)), (a, -4, sub), (a, -4, over), (a + .07, -2, clack(1300, 1.4)), (a + .02, -9, pane), (a + .15, -15, run)), t60=1., pad=.25, **FIELD)


def projection_slip(i, v):
    """A cut in the film: somebody is here, then there. What lies between was taken out."""
    a, b = .09, .24
    into = rush(hz(a, (0, .7), (a, 2.8 * v)), (400, -8), (1300, 0), (4000, -4), (9000, -14)) * lev(a, (0, -26), (a - .006, 0), (a, -60))
    out = rush(hz(b, (0, 2.4 * v), (b, .6)), (350, -8), (1000, 0), (3000, -4), (8000, -14)) * lev(b, (0, 0), (.08, -9), (b, -44))
    return space(stack((0, -2, into), (a + .012, -3, clack(2500 * v)), (a + .03, 0, out), (a + .03, -8, flaps(b, np.full(len(T(b)), 60.), PAPER, 240) * lev(b, (0, 0), (b, -30)))), t60=.2, wet=-19, pad=.12)


def projection_boom(i, v):
    """Faster than sound: two cracks, because the front and the end of a body both break the wall, and then the land that answers."""
    d = 1.9
    sub, over = boom(1.3, 130, 30, 1., .06, 3, .1)
    crack = lambda ms: stack((0, 0, snap(ms, (220, -2), (900, 0), (3500, -3), (10000, -10), k=5.5)), (0, -7, hiss(.14, (500, -3), (1600, 0), (5000, -5)) * np.exp(-T(.14) * 34)))
    roll = hiss(d, (70, 0), (150, -2), (420, -8), (1300, -18)) * flutter(np.full(len(T(d)), 9.), .5) * lev(d, (0, -30), (.07, 0), (.5, -9), (d, -60))
    mist = rush(hz(.9, (0, 2.2), (.9, .5)), (400, -6), (1300, 0), (4200, -5), (9000, -16)) * lev(.9, (0, -6), (.05, 0), (.9, -50))
    return space(stack((0, 0, crack(4)), (.082, -2, crack(3)), (0, -4, sub), (0, -4, over), (.02, -4, roll), (.03, -10, mist)), t60=1.4, pad=.35, **FIELD)


def projection_rush(i, v):
    """Somebody is past before they can be heard: first nothing, then all of it at once, falling."""
    d = .95
    jet = rush(hz(d, (0, 3.2), (.12, 2.4), (.5, 1), (d, .5)), (250, -6), (700, 0), (2400, -3), (8000, -12)) * lev(d, (0, -14), (.02, 0), (.2, -5), (.5, -17), (d, -60))
    tear = tearing(d, hz(d, (0, 2600), (d, 300)), (0, 70), (d, 22)) * lev(d, (0, 0), (.25, -8), (d, -50))
    return space(stack((0, 0, drive(jet, 2.2)), (0, -5, tear), (0, -4, flaps(d, hz(d, (0, 120), (.3, 60), (d, 14))) * lev(d, (0, 0), (.4, -14), (d, -40))), (0, -7, tone(hz(.5, (0, 900 * v), (.5, 140 * v)), 1, .4, .2) * lev(.5, (0, 0), (.5, -50)))), t60=.6, pad=.2, **FIELD)


def projection_cut(i, v):
    """The splicer: a blade comes down on the film."""
    rip = tearing(.12, 1400, (0, 70), (.12, 40)) * lev(.12, (0, 0), (.12, -30))
    whisk = hiss(.09, (1800, -6), (5200, 0), (10000, -6)) * np.exp(-T(.09) * 45)
    return space(stack((0, 0, snap(.8, (2000, -4), (5000, 0), (11000, -6), k=4)), (0, -4, steel(2700 * v, .2, 1.4)), (.004, -3, whisk), (.012, -7, thud(.1, 240, 110, .06, 2)), (.025, -9, rip)), t60=.16, wet=-20, pad=.1)


def projection_palace_open(i, v):
    """A projector as large as a house starts up, its film whips round until it is closed all round, and behind it something opens that is alive."""
    d, shut = 3.3, 1.8
    speed = hz(d, (0, .25), (.9, 1.1), (1.7, 2.3), (1.95, 1), (d, 1))
    turns = phase(hz(d, (0, 1.2), (1.7, 7), (d, 7)))  # how often a band comes past
    whip = rush(hz(d, (0, .5), (1.7, 1.8), (d, 1.2)) * (1 + .3 * np.sin(turns)), (240, -8), (700, 0), (2300, -4), (7000, -14)) * (.5 + .5 * np.sin(turns)) ** 1.5 * lev(d, (0, -22), (.3, -5), (1.6, 0), (1.86, -26), (2.1, -70), (d, -90))
    low = filt(drive(tone(hz(d, (0, 41), (1.7, 65), (1.95, 49), (d, 49)), 1, .7, .5, .4, .3), 3), ("pk", 240, .8, 6), ("lp", 1300, .7)) * lev(d, (0, -30), (1.6, 0), (1.9, -8), (d, -50))
    n = 1.25
    lids = vowel(unit(growl(hz(n, (0, 58), (.6, 74), (n, 62)), .5, .1)), 10, (0, 280, 700, 2100), (.5, 520, 1050, 2300), (1, 380, 820, 2200), top=3200, low=90) * lev(n, (0, -30), (.35, 0), (.8, -5), (n, -50))
    wet = bubbles(n, hz(n, (0, 60), (.5, 26), (n, 6)), ((0, 260), (n, 180)), ((0, 900), (n, 500)), wet=1.6)
    x = stack((0, -4, motor(speed) * lev(d, (0, -14), (.5, -5), (1.7, 0), (1.9, -13), (d, -34))), (0, -1, whip), (0, -5, low), (shut, 0, clack(700, 2.2)), (shut, -2, snap(3, (260, -2), (1000, 0), (4000, -4), (9000, -14), k=5)), (shut, -3, thud(.5, 160, 46, .4, 3)),
              (shut + .09, -4, clack(950, 1.7)), (shut + .2, -9, lids), (shut + .25, -13, wet))
    return space(x, ((43, -17), (89, -21)), .9, -14, ((180, -2), (700, 0), (2400, -8)), pad=.25)


def projection_palace_hum(i, v):
    """Inside. The film runs somewhere above, twenty-four pictures a second, and something very large breathes."""
    d = 4.4  # one starts every four seconds: ninety-six pictures, so the beats of two of them fall together
    e, still = lev(d, (0, -46), (.4, 0), (4, 0), (d, -46)), np.ones(len(T(d)))
    deep = tone(still * 49, 1, .8, .5, .3, .2) + tone(still * 49.4, 1, .8, .5, .3)
    breath = vowel(hiss(d, (200, -4), (700, 0), (1800, -8), (4000, -20)), 12, (0, 300, 800, 2100), (.4, 520, 1100, 2300), (1, 300, 800, 2100), top=3000, low=120) * (.35 + .65 * np.sin(np.pi * T(d) / d) ** 2)
    return stack((0, 0, deep * e), (0, -9, motor(still) * e), (0, -9, breath * e))


def projection_palace_close(i, v):
    """The film has run out: its loose end strikes the lamp house, slower with every turn, until the reel stands still."""
    d = 1.75
    rate = hz(d, (0, 24), (.5, 16), (1.2, 7), (d, 2.4))
    tail = place(d, [(t, a, stack((0, 0, hiss(.05, *FILM) * np.exp(-T(.05) * 120)), (0, -5, thud(.06, 240, 120, .04, 2)))) for t, a in ((t, rng.uniform(.75, 1)) for t in np.flatnonzero(np.diff(np.floor(np.cumsum(rate) / SR)) > 0) / SR)])
    run = motor(hz(d, (0, 1.5), (.5, 1), (d, .16))) * lev(d, (0, 0), (.8, -8), (d, -40))
    fall = rush(hz(d, (0, 1.9), (d, .35)), (240, -8), (700, 0), (2200, -5), (6000, -16)) * lev(d, (0, -3), (.1, 0), (d, -46))
    return space(stack((0, 0, tail), (0, -5, run), (0, -6, fall), (d - .06, -6, clack(1100, 1.5))), ((43, -18),), .6, -16, pad=.2)


SOUNDS = dict(
    projection_step=(2, -19, 20), projection_stuck=(1, -14, 28), projection_run=(3, -15.5, 28), projection_hit=(3, -13, 32), projection_charge=(1, -16, 32), projection_shutter=(2, -14.5, 36, 3),
    projection_break=(2, -11.5, 40, 4), projection_tick=(1, -18, 24), projection_scene=(1, -11, 48, 6), projection_slip=(2, -14, 28), projection_boom=(1, -8.4, 96, 8), projection_rush=(1, -10.5, 64, 6),
    projection_cut=(2, -15, 24), projection_palace_open=(1, -11.5, 48, 6), projection_palace_hum=(1, -22, 0), projection_palace_close=(1, -14, 40, 5))
DULL = {"projection_stuck", "projection_charge", "projection_palace_open", "projection_palace_hum", "projection_palace_close"}  # little above 10 kHz in these: stored at half the rate
VOICES = {}

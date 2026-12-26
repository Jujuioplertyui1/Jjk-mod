"""Sounds of the Latchkey: old boards, a hinge that knows half a tune, knuckles on wood, a bell nobody rang. How it works is written in sound_kit.py and make_sounds.py."""
from sound_kit import *  # noqa: F403

HALL = dict(taps=((23, -17), (41, -20), (67, -24)), t60=.42, wet=-19, colour=((180, -2), (700, 0), (2200, -7)))  # an empty house round it


def slips(d, rate, loose, spread, *stages):
    """Wood that sticks and lets go: a small shock every time, heard through the board."""
    at = np.cumsum(rate * wander(d, 20, loose)) / SR
    m = np.r_[0, np.flatnonzero(np.diff(np.floor(at)) > 0)] / SR
    return morph(shocks(d, m, rng.uniform(.0002, .0007, len(m)), heavy(len(m), spread)), *stages)


def creak(d, rate, board, *levels, q=6):
    """A floorboard. rate: (s, slips per second), board: (share of the way, Hz it sounds at)."""
    body = lambda u: np.interp(u, *zip(*board))
    return unit(slips(d, hz(d, *rate), .16, .45, lambda u: (("pk", body(u), q, 21), ("pk", body(u) * 2.23, q, 17), ("pk", body(u) * 3.87, q, 12), ("hp", 150, .7), ("lp", 4800, .7)), 12)) * lev(d, *levels)


def hinge(d, tune, *levels, bright=1.):
    """The same thing so fast that it sings. tune: (s, Hz)."""
    rate = hz(d, *tune) * (1 + .011 * np.sin(phase(np.full(round(SR * d), 5.1))))
    return unit(slips(d, rate, .007, .1, lambda u: (("pk", 860 * bright, 3, 11), ("pk", 1730 * bright, 4, 9), ("pk", 2900 * bright, 5, 5), ("hp", 260, .7), ("lp", 3900, .7)), 2)) * lev(d, *levels)


def plank(f, long=1.):
    """One board, struck."""
    return stack((0, 0, ring(.2 * long, (f, 0, .15 * long), (f * 1.94, -4, .1 * long), (f * 2.88, -9, .06), (f * 4.6, -15, .04))), (0, -13, snap(1.6, (300, -4), (1200, 0), (4200, -8))))


def boards(d, count, f=(170, 560), start=(0, .3)):
    """Loose boards that fall against each other and hop. Every one keeps its own pitch."""
    grains = []
    for _ in range(count):
        t, pitch, gain = start[0] + (start[1] - start[0]) * rng.random() ** 1.3, np.exp(rng.uniform(*np.log(f))), heavy(1, .5)[0]
        for _ in range(rng.integers(1, 4)):
            grains.append((t, gain, plank(pitch)))
            t, gain = t + rng.uniform(.05, .13), gain * .5
    return place(d, grains)


def air(d, shape, *vowels, top=3000):
    """Breath through something narrow and empty."""
    return vowel(hiss(d, (150, -8), (500, 0), (2000, -6), (6000, -20)), 12, *vowels, top=top, low=150, open=(20, 17, 9)) * shape


def keys(d, *hits):
    """The key on its string swings against the wood."""
    return place(d, [(t, g, ring(.14, (f, 0, .12), (f * 1.52, -5, .09), (f * 2.41, -9, .05))) for t, g, f in hits])


def latchkey_ambient(i, v):
    if i == 0:    # five notes, over and over, the way one hums without noticing
        d = 2.5
        tune = hinge(d, ((0, 388), (.42, 392), (.47, 330), (.92, 329), (.98, 441), (1.3, 438), (1.36, 392), (1.72, 390), (1.79, 331), (d, 322)),
                     (0, -44), (.07, -7), (.36, -10), (.45, -30), (.54, -6), (.85, -11), (.95, -32), (1.04, -4), (1.26, -9), (1.34, -28), (1.43, -7), (1.66, -12), (1.76, -30), (1.88, -5), (2.15, -13), (d, -60))
        x = stack((0, 0, tune), (0, -15, creak(d, ((0, 9), (1.2, 15), (d, 7)), ((0, 260), (1, 210)), (0, -30), (.5, -6), (1.1, -12), (1.8, -4), (d, -50))))
    else:         # it shifts its weight, lets out a breath, and the key taps against the door
        d = 1.9
        x = stack((0, 0, creak(d, ((0, 12), (.35, 34), (.8, 21), (d, 8)), ((0, 240), (.4, 330), (1, 200)), (0, -36), (.12, -6), (.5, 0), (.9, -9), (1.3, -26), (d, -60))),
                  (.5, -9, air(1.4, lev(1.4, (0, -44), (.3, -6), (.55, 0), (1.4, -60)), (0, 420, 900, 2100), (1, 300, 640, 1800))), (0, -15, keys(d, (.62, .5, 2350), (.94, 1, 2280), (1.3, .6, 2390))))
    return space(x, pad=.05, **HALL)


def latchkey_step(i, v):
    """A hand is put down carefully, and the boards above it answer."""
    d = .34
    pat = stack((0, 0, thud(.12, (128, 142, 118)[i], 68, .07)), (0, -9, snap(5, (250, 0), (900, -3), (2600, -10), k=3)))
    return stack((0, 0, pat), (.03, -9, creak(d - .03, ((0, (30, 24, 38)[i]), (d - .03, 13)), ((0, (330, 280, 390)[i]), (1, 250)), (0, -20), (.05, 0), (.14, -8), (d - .03, -50))))


def latchkey_knock(i, v):
    """Knuckles on a door, with a room behind it."""
    f = (212, 205, 220)[i]
    return space(stack((0, 0, plank(f, 1.5)), (.001, -4, thud(.14, f * .8, f * .45, .09)), (.0, -9, plank(f * 2.63, .6)), (.012, -12, keys(.25, (.03, 1, 2300)))), pad=.03, **{**HALL, "wet": -13, "t60": .5})


def latchkey_window(i, v):
    """A light goes on behind old glass."""
    d = .5
    hum = ring(d, (118, 0, .9), (236, -5, .7), (354, -12, .5)) * lev(d, (0, -50), (.05, -10), (.16, 0), (d, -50))
    return stack((0, 0, snap(2.5, (600, -3), (2400, 0), (6000, -6))), (.004, -5, plank(520, .5)), (.02, -6, hum), (.015, -10, ring(.3, (2140, 0, .25), (3390, -5, .18), (5030, -12, .1))))


def latchkey_wake(i, v):
    """It gets up: a long creak that climbs, boards that have not moved for years, dust."""
    d = 2.
    climb = creak(d, ((0, 9), (.5, 17), (1.3, 58), (1.65, 92), (d, 30)), ((0, 170), (.6, 300), (.85, 420), (1, 260)), (0, -30), (.2, -9), (.9, -4), (1.5, 0), (1.7, -8), (d, -56))
    dust = hiss(d, (900, -6), (2600, 0), (7000, -8)) * lev(d, (0, -60), (.6, -22), (1.2, -6), (1.7, -14), (d, -60))
    return space(stack((0, 0, climb), (.1, -7, joints(d - .1, (0, 6, .16, .1, -4), (1.1, 7, .1, .05, 0))), (.45, -7, boards(1.4, 7, (150, 480), (0, 1.0))), (0, -16, dust), (1.62, -4, thud(.3, 120, 58, .2))), pad=.04, **HALL)


def latchkey_arm(i, v):
    """An arm with too many joints goes up. Then it hangs there for a moment."""
    d = .95
    return stack((0, 0, creak(d, ((0, 13), (.5, 40), (.8, 74), (d, 74)), ((0, (250, 215)[i]), (1, (470, 400)[i])), (0, -16), (.2, -6), (.7, 0), (.84, -5), (.88, -34), (d, -60))),
                 (0, -4, joints(d, *(((.02, 3, .06, .05, -2), (.34, 4, .06, .04, 0)), ((.05, 4, .07, .05, -1), (.5, 3, .05, .035, 0)))[i])), (0, -14, air(d, lev(d, (0, -40), (.5, -8), (.8, 0), (d, -50)), (0, 300, 700, 1900), (1, 460, 1050, 2300))))


def latchkey_slam(i, v):
    """A hand the size of a door, flat on the ground."""
    f = (98, 88)[i]
    return stack((0, 0, sum(boom(.5, f, 44, .32))), (0, -3, snap(9, (220, 0), (800, -2), (2600, -6), (8000, -14), k=3.2)), (.004, -5, plank(178, 1.6)), (.03, -8, boards(.5, 5, (180, 620), (0, .14))), (.02, -12, rubble(.45, 7, (700, 3000), (0, .12))))


def latchkey_drag(i, v):
    """Skin and wood over the ground, much too fast."""
    d = .55
    run = morph(hiss(d, (160, -3), (600, 0), (2400, -5), (7000, -16)), lambda u: (("bp", 420 + 900 * u, .6),), 10)
    return stack((0, 0, unit(run) * lev(d, (0, -18), (.05, 0), (.2, -3), (.34, -14), (d, -58))), (0, -4, creak(d, ((0, 95), (.2, 60), (d, 18)), ((0, 520), (1, 260)), (0, -6), (.1, 0), (.28, -10), (d, -56))),
                 (.02, -6, joints(d - .02, (0, 7, .022, .05, 0))), (.17, -5, thud(.2, 120, 60, .12)))


def latchkey_gulp(i, v):
    """The door falls shut, and something is swallowed behind it."""
    d = .95
    down = place(d, [(.2, 1, blub(118, 1.5)), (.33, .7, blub(92, 1.6)), (.47, .4, blub(74, 1.5))])
    x = stack((0, 0, plank(150, 1.8)), (0, -1, thud(.3, 130, 52, .2)), (.03, -8, boards(.4, 4, (220, 640), (0, .12))), (.0, -2, filt(down, ("lp", 900, .7))), (.35, -11, creak(.6, ((0, 24), (.6, 9)), ((0, 260), (1, 170)), (0, -20), (.15, 0), (.6, -50))), (.06, -13, keys(.5, (0, 1, 2280), (.13, .5, 2340))))
    return space(x, pad=.03, **HALL)


def latchkey_thump(i, v):
    """A kick at the door, heard from the other side of it."""
    f = (120, 134)[i]
    return space(stack((0, 0, filt(thud(.22, f, 60, .14), ("lp", 1400, .7))), (0, -4, filt(plank(196 + 20 * i, 1.4), ("lp", 1500, .7))), (.02, -10, boards(.3, 3, (300, 700), (0, .08))), (.03, -12, keys(.3, (0, 1, 2260), (.09, .5, 2330)))), pad=.03, **HALL)


def latchkey_spit(i, v):
    """Up it comes again, and the door bangs against the wall."""
    d = .85
    f = hz(d, (0, 74), (.08, 96), (.3, 62), (d, 40)) * (1 + .12 * np.sin(phase(np.full(round(SR * d), 24.))))
    burp = drive(vowel(growl(f, 1.1, .22), 12, (0, 420, 880, 2100), (.3, 640, 1080, 2300), (1, 320, 700, 1900), top=3800) * lev(d, (0, -14), (.03, 0), (.2, -3), (.4, -14), (d, -58)), 1.7)
    return stack((0, 0, burp), (0, -1, thud(.25, 140, 56, .18)), (.002, -3, plank(165, 1.6)), (.05, -7, boards(.6, 7, (180, 640), (0, .25))), (.0, -10, unit(hiss(.3, (400, -3), (1500, 0), (5000, -8))) * lev(.3, (0, 0), (.3, -50))))


def latchkey_curtain(i, v):
    """Rings along a rail, and heavy cloth behind them."""
    d = .6
    rings = place(d, [(t, g, ring(.05, (f, 0, .035), (f * 1.47, -5, .025))) for t, g, f in ((.03 + .036 * k + rng.uniform(-.006, .006), rng.uniform(.4, 1), rng.uniform(2700, 3900)) for k in range(11))])
    cloth = morph(hiss(d, (300, -4), (1200, 0), (4000, -7)), lambda u: (("bp", 700 + 900 * np.sin(np.pi * u), .7),), 8)
    return stack((0, 0, unit(cloth) * lev(d, (0, -30), (.08, -4), (.3, 0), (.42, -5), (.5, -30), (d, -60))), (0, -5, rings), (.43, -6, thud(.14, 160, 80, .08)))


def latchkey_bell(i, v):
    """A dull bell at the bottom of the stairs. Its partials come in pairs a hair apart, so it breathes."""
    d = 2.3
    tone_ = ring(d, (98, -4, 2.6), (98.7, -6, 2.6), (196, 0, 2.3), (197.4, -3, 2.2), (233.5, -3, 1.9), (234.6, -6, 1.8), (294, -7, 1.4), (391, -8, 1.1), (524, -13, .7), (702, -17, .45))
    return space(filt(stack((0, 0, tone_), (0, -9, snap(5, (300, 0), (900, -3), (2400, -9))), (0, -6, thud(.2, 150, 90, .12))), ("lp", 2100, .7)), pad=.08, **{**HALL, "wet": -14, "t60": .8})


def latchkey_door(i, v):
    """The door swings open, slowly, all the way, and the house draws a breath. Where it stops, the lunge comes."""
    d = 1.
    swing = creak(d, ((0, 26), (.3, 44), (.65, 84), (.9, 150), (d, 150)), ((0, 380), (.6, 560), (1, 820)), (0, -22), (.08, -5), (.4, -3), (.86, 0), (.92, -30), (d, -60), q=8)
    return stack((0, 0, swing), (0, -5, hinge(d, ((0, 150), (.4, 210), (.9, 392), (d, 392)), (0, -30), (.3, -9), (.84, 0), (.92, -34), (d, -60), bright=.9)),
                 (0, -5, air(d, lev(d, (0, -46), (.3, -16), (.88, 0), (.94, -26), (d, -60)), (0, 280, 640, 1900), (1, 560, 1300, 2600), top=4200)))


def latchkey_snap(i, v):
    """Shut."""
    return stack((0, 0, plank(172, 1.5)), (0, 0, thud(.24, 170, 60, .15)), (0, -2, snap(4, (300, -1), (1300, 0), (4200, -4), (10000, -12))), (.018, -6, boards(.35, 4, (260, 760), (0, .07))), (.02, -12, keys(.35, (0, 1, 2320), (.1, .6, 2260), (.2, .3, 2350))))


def latchkey_yelp(i, v):
    """The whole house cries out: wood, but it means it."""
    d = .75
    cry = hinge(d, ((0, 420), (.07, 760), (.2, 700), (.45, 430), (d, 250)), (0, -12), (.03, 0), (.2, -2), (.4, -10), (d, -56), bright=1.35)
    f = hz(d, (0, 210), (.07, 372), (.2, 340), (.5, 190), (d, 120))
    throat = vowel(growl(f, 1.3, .12), 12, (0, 700, 1500, 2700), (.3, 860, 1750, 2900), (1, 400, 900, 2200), top=5000) * lev(d, (0, -16), (.04, 0), (.25, -4), (.5, -18), (d, -58))
    return space(drive(stack((0, 0, cry), (0, -3, throat), (.1, -9, creak(d - .1, ((0, 60), (d - .1, 14)), ((0, 420), (1, 210)), (0, -6), (.2, 0), (d - .1, -50)))), 1.4), pad=.03, **HALL)


def latchkey_cough(i, v):
    """A chimney that needs sweeping."""
    d = .45
    pipe = lambda x: filt(x, ("pk", (124, 112)[i], 7, 17), ("pk", (371, 338)[i], 7, 13), ("pk", (640, 590)[i], 6, 9), ("lp", 3200, .7))
    burst = hiss(d, (120, 0), (500, -1), (1800, -5), (6000, -18)) * lev(d, (0, -10), (.012, 0), (.07, -5), (.12, -16), (.17, -7), (.26, -20), (d, -58))
    return stack((0, 0, pipe(burst)), (0, -6, thud(.18, 130, 70, .11)), (.05, -14, rubble(.36, 5, (900, 3400), (0, .16))))


def latchkey_tidy(i, v):
    """Something small is put straight, and patted."""
    d = .55
    return stack((0, -2, hinge(.24, ((0, (300, 340)[i]), (.12, 420), (.24, 360)), (0, -30), (.05, -4), (.15, 0), (.24, -46))), (.26, 0, plank((410, 360)[i], .7)), (.39, -4, plank((430, 380)[i], .7)))


def latchkey_hurt(i, v):
    d = .42
    squeal = hinge(d, ((0, (430, 380)[i]), (.05, (610, 540)[i]), (d, 240)), (0, -10), (.02, 0), (.12, -5), (.25, -18), (d, -56), bright=1.2)
    return stack((0, 0, plank((240, 215)[i], 1.1)), (0, -2, snap(3, (400, -2), (1500, 0), (5000, -5), (11000, -13))), (.004, -3, squeal), (.02, -5, boards(d - .02, 4, (260, 800), (0, .1))))


def latchkey_death(i, v):
    """The tune runs down, the lights go, and the boards come down one on the other."""
    d = 1.7
    tune = hinge(d, ((0, 440), (.2, 392), (.45, 330), (.8, 236), (1.2, 120), (d, 60)), (0, -8), (.03, 0), (.35, -5), (.7, -13), (1.1, -26), (d, -60))
    fall = stack((0, 0, boards(1.4, 17, (130, 620), (0, .75))), (.1, -2, thud(.35, 120, 48, .28)), (.42, -4, thud(.3, 105, 46, .22)), (.75, -8, thud(.25, 96, 48, .18)))
    return space(stack((0, -1, tune), (0, -3, creak(d, ((0, 40), (.5, 24), (d, 7)), ((0, 420), (1, 160)), (0, -6), (.3, 0), (.8, -12), (d, -58))), (.16, 0, fall), (.5, -13, air(1.1, lev(1.1, (0, -40), (.2, 0), (1.1, -58)), (0, 480, 1000, 2200), (1, 280, 600, 1800)))), pad=.03, **HALL)


def latchkey_fade(i, v):
    """It sits down, sighs, and lets go."""
    d = 1.9
    return space(stack((0, 0, creak(d, ((0, 40), (.5, 22), (1.1, 11), (d, 6)), ((0, 380), (.5, 250), (1, 170)), (0, -20), (.1, -3), (.5, 0), (1.0, -10), (1.6, -26), (d, -60))), (.62, -7, thud(.3, 105, 56, .2)),
                       (.55, -6, air(1.35, lev(1.35, (0, -44), (.3, -3), (.5, 0), (1.35, -60)), (0, 520, 1050, 2300), (1, 260, 580, 1800))), (1.1, -9, boards(.8, 6, (150, 460), (0, .4))),
                       (.9, -13, hiss(1., (900, -4), (2600, 0), (7000, -9)) * lev(1., (0, -50), (.4, 0), (1., -60)))), pad=.03, **HALL)


# event = (takes, loudness of its loudest 100 ms in dB, blocks it carries[, blocks within which it is at full strength])
SOUNDS = dict(
    latchkey_ambient=(2, -19, 20), latchkey_step=(2, -20, 16), latchkey_knock=(2, -13, 32, 3), latchkey_window=(1, -18, 20), latchkey_wake=(1, -13.5, 24), latchkey_arm=(1, -15.5, 20), latchkey_slam=(1, -11, 32, 3),
    latchkey_drag=(1, -13.5, 20), latchkey_gulp=(1, -12.5, 24), latchkey_thump=(1, -14, 20), latchkey_spit=(1, -12.5, 24), latchkey_curtain=(1, -17, 20), latchkey_bell=(1, -12.5, 32, 4), latchkey_door=(1, -13.5, 24),
    latchkey_snap=(1, -11.5, 24), latchkey_yelp=(1, -12, 28), latchkey_cough=(1, -14.5, 24), latchkey_tidy=(1, -21, 16), latchkey_hurt=(1, -13.5, 24), latchkey_death=(1, -12, 28), latchkey_fade=(1, -15, 20))
DULL = {"latchkey_ambient", "latchkey_step", "latchkey_wake", "latchkey_arm", "latchkey_drag", "latchkey_thump", "latchkey_bell", "latchkey_door", "latchkey_yelp", "latchkey_cough", "latchkey_tidy",
        "latchkey_fade", "latchkey_curtain", "latchkey_gulp", "latchkey_death", "latchkey_spit"}  # nothing above 10 kHz in these: they are stored at half the rate
# What the game plays by itself: event = (sound, volume, lowest and highest pitch)
VOICES = {"latchkey": {"ambient": ("latchkey_ambient", .8, .94, 1.04), "step": ("latchkey_step", .55, .85, 1.12), "hurt": ("latchkey_hurt", .9, .9, 1.1), "death": ("latchkey_death", 1, .95, 1.03)}}

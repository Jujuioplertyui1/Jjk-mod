"""Sounds of the great forms of Limitless and of its domain: air that is swallowed, a blow that throws everything out, two tones that become one, and a silence that is too full.
The small forms (blue_*, red_*, purple_*, infinity_*) are in make_sounds.py. How it works is written in sound_kit.py. Every name starts with `limitless_`, because `--only limitless` clears away what else starts so."""
from sound_kit import *  # noqa: F403

CATEGORY = "player"
FIELD = dict(taps=((61, -19), (107, -22)), wet=-17, colour=((120, -1), (480, 0), (2000, -11)))  # open land, and hills far away
WORDS = (((0, 420, 1050, 2300), (.35, 640, 1150, 2400), (1, 330, 1900, 2600)), ((0, 330, 1900, 2600), (.4, 560, 920, 2350), (1, 420, 1500, 2450)), ((0, 640, 1200, 2450), (.5, 380, 820, 2250), (1, 560, 1650, 2500)))


def blast(d, fast, *colour, levels, k=2.4):
    """Air thrown outward: it starts fast and slows down, so its colour falls."""
    return drive(rush(hz(d, (0, fast), (d * .2, fast * .55), (d, .42)), *colour) * lev(d, *levels), k)


def limitless_word(i, v):
    """A phrase of the chant. No words anybody could write down: a mouth that forms them, and a bell under it."""
    d, a, b = .92, (98, 92, 104)[i] * v, (110, 104, 98)[i] * v
    f, e = hz(d, (0, a), (.12, b), (.6, a * .94), (d, a * .82)), lev(d, (0, -40), (.05, 0), (.3, -3), (.55, -14), (d, -60))
    throat = vowel(unit(growl(f, .22, .03)) + .7 * unit(growl(f * 1.498, .2, .03)), 10, *WORDS[i], top=4200, low=90)
    breath = vowel(hiss(d, (300, -6), (1200, 0), (3600, -4), (8000, -14)), 10, *WORDS[i], top=7500) * lev(d, (0, -30), (.04, 0), (.25, -8), (.6, -28), (d, -60))
    bell = ring(d, (196 * v, 0, 1.5), (392.8 * v, -6, 1.1), (587 * v, -9, .8), (1174 * v, -17, .5)) * np.minimum(1, T(d) / .02)
    return space(stack((0, -1, unit(throat) * e), (.01, -7, breath), (0, -8, bell)), ((43, -17), (89, -21)), .9, -13, ((180, -2), (700, 0), (2400, -8)), pad=.3)


def limitless_great_blue(i, v):
    """It opens like an eye, and then everything around it falls in, for four seconds."""
    d = 4.3
    pull = flange(rush(hz(d, (0, .5), (.42, 1.9), (.9, 1.25), (3.4, 1.5), (d, .6)) * wander(d, 3, .07), (190, -7), (520, 0), (1500, -3), (4200, -9), (9000, -22)), 3.2 + 2.4 * np.sin(phase(hz(d, (0, .7), (d, 2.1)))))
    pull = pull * lev(d, (0, -34), (.38, 0), (.62, -6), (3.3, -7), (3.95, -16), (d, -60))
    heart = tone(hz(d, (0, 44), (.4, 61), (3.6, 55), (d, 34)), 1, .7, .5, .3, .2) * (.62 + .38 * np.sin(phase(hz(d, (0, 4), (3.6, 9), (d, 9)))))
    heart = filt(drive(heart, 3), ("pk", 230, .8, 7), ("lp", 1500, .7)) * lev(d, (0, -40), (.34, 0), (3.5, -3), (d, -60))
    high = (tone(hz(d, (0, 330), (.4, 988), (d, 880)), 1, .2) + tone(hz(d, (0, 334), (.4, 993), (d, 874)), .8)) * lev(d, (0, -40), (.36, 0), (.8, -13), (3.4, -16), (d, -60))
    flare = stack((0, 0, snap(2.6, (500, -4), (1800, 0), (6000, -4), (11000, -14), k=4)), (0, -4, thud(.4, 210, 58, .3, 3)))
    return space(stack((0, 0, pull), (0, -3, heart), (0, -15, high), (.36, -3, flare), (.5, -13, rubble(3.4, 46, (420, 2600), (0, 2.8)))), t60=.9, pad=.1, **FIELD)


def limitless_great_blue_end(i, v):
    """The last breath in, a moment of nothing, and all of it lands on one point."""
    n = .16
    gulp = rush(hz(n, (0, .6), (n, 2.4)), (300, -10), (900, 0), (3000, -5), (8000, -20)) * lev(n, (0, -30), (n - .012, 0), (n, -50))
    sub, over = boom(1.2, 150, 34, .9, .07, 2.8, .08)
    crush = blast(.7, 1.3, (150, -3), (430, 0), (1400, -5), (4400, -14), levels=((0, 0), (.02, -2), (.12, -12), (.7, -60)))
    note = tone(hz(.5, (0, 1320), (.5, 160)), 1, .3) * lev(.5, (0, -8), (.008, 0), (.5, -56))
    x = stack((0, -8, gulp), (n + .03, 0, snap(3.2, (300, -3), (1200, 0), (4500, -3), (11000, -12), k=5)), (n + .03, -5, sub), (n + .03, -5, over), (n + .03, 0, crush), (n + .03, -14, note),
              (n + .034, -7, fracture(.5, 900, .05, 3200)), (n + .1, -10, rubble(1., 26, (500, 3000), (0, .35))))
    return space(x, t60=1.3, pad=.4, **FIELD)


def limitless_great_red_release(i, v):
    """The ball leaves the hand faster than its own sound."""
    d = .7
    sub, over = boom(.45, 240, 62, .3, .035, 2.6, .02)
    tear = rush(hz(d, (0, 3), (.1, 1.7), (d, .5)), (500, -10), (1300, 0), (3600, -4), (9000, -16)) * lev(d, (0, 0), (.05, -4), (.25, -15), (d, -60))
    return space(stack((0, 0, snap(3, (400, -2), (1500, 0), (5000, -1), (12000, -8), k=5)), (0, -5, sub), (0, -5, over), (0, 0, tear), (.01, -9, arcs(.5, (0, .22, 0), (.12, .2, -5), (.26, .2, -10), rate=(520, 140))),
                       (0, -9, tone(hz(.4, (0, 1200), (.4, 190)), 1, .4, .2) * lev(.4, (0, 0), (.4, -56)))), t60=.7, pad=.25, **FIELD)


def limitless_great_red(i, v):
    """Everything is thrown away from one point: two cracks, a wall of air, and the land that has to come down again."""
    d = 2.5
    sub, over = boom(1.6, 190, 30, 1.25, .08, 3, .14)
    wall = blast(1.5, 1.9, (130, -3), (380, 0), (1200, -2), (3600, -8), (9000, -20), levels=((0, -2), (.012, 0), (.1, -5), (.45, -17), (1.5, -60)))
    roll = rush(hz(d, (0, 1), (d, .45)) * wander(d, 5, .1), (70, -4), (190, 0), (620, -7), (2000, -20)) * flutter(np.full(len(T(d)), 9.), .35) * lev(d, (0, -30), (.14, 0), (.8, -9), (d, -60))
    fire = crackle(2., np.interp(T(2.), (0, .2, 2.), (900, 260, 20)), 900, 3600) * lev(2., (0, -8), (.1, 0), (2., -36))
    x = stack((0, 0, snap(4, (250, -3), (1000, 0), (4000, 0), (11000, -7), k=6)), (.021, -3, snap(4, (300, -2), (1300, 0), (4600, -3), k=5)), (0, -5, sub), (0, -4, over), (0, 0, wall), (.03, -7, roll), (.01, -8, fracture(.9, 620, .12, 2600)), (.1, -15, fire),
              (.35, -14, rubble(1.9, 42, (380, 2800), (0, .9))))
    return space(drive(x, 1.8), t60=1.5, pad=.45, **FIELD)


def limitless_great_purple_charge(i, v):
    """A low tone and a high one, held apart by lightning. They slide into each other, agree, and stop breathing."""
    d = 2.62
    meet = 1.9
    lo, hi = hz(d, (0, 65.4), (meet, 73.4), (d, 73.4)), hz(d, (0, 233), (meet, 147.2), (d, 146.8))
    beat = .7 + .3 * np.sin(phase(hz(d, (0, 4), (meet, 17), (d, 30))))
    body = drive((tone(lo, 1, .7, .5, .35, .22, .14) + tone(hi, 1, .55, .35, .2, .1)) * beat, 2.2) * lev(d, (0, -30), (.12, -9), (meet, -1), (d - .03, 0), (d, -70))
    air = flange(rush(hz(d, (0, .6), (meet, 1.2), (d, 2.3)), (300, -8), (900, 0), (2600, -4), (7000, -16)), 2.6 + 1.8 * np.sin(phase(np.full(len(T(d)), 1.3)))) * lev(d, (0, -34), (meet, -8), (d - .03, 0), (d, -70))
    sparks = arcs(d, *((t, rng.uniform(.12, .24), rng.uniform(-9, 0)) for t in np.sort(rng.uniform(.1, meet, 11))), rate=(480, 160))
    births = stack((0, 0, thud(.3, 190, 70, .22)), (0, -5, snap(2.4, (600, -3), (2200, 0), (7000, -5))), (.2, -2, thud(.3, 230, 88, .2)), (.2, -6, snap(2.4, (600, -3), (2200, 0), (7000, -5))))
    return stack((0, 0, body), (0, -5, air), (0, -8, sparks), (0, -6, births), (meet, -7, thud(.4, 160, 48, .3)))


def limitless_great_purple(i, v):
    """The loudest thing there is: a chord with nothing in the middle, tearing a road into the world."""
    d = 2.7
    sub, over = boom(2., 220, 29, 1.6, .09, 3, .3)
    chord = sum(tone(f * (1 + .003 * np.sin(phase(np.full(len(T(d)), r)))), 1, .6, .45, .3, .2, .12) for f, r in ((55, 5), (73.4, 6.1), (110.4, 7), (146.8, 4.3), (220.9, 8)))
    chord = filt(drive(chord * lev(d, (0, -10), (.014, 0), (.7, -4), (1.5, -20), (2.2, -40), (d, -64)), 4), ("pk", 560, .7, 6))
    beat = .45 + .55 * np.sin(phase(hz(d, (0, 38), (d, 21))) / 2) ** 2
    roar = drive(rush(hz(d, (0, 1.7), (.2, 1.1), (d, .45)), (100, -3), (300, 0), (1000, -2), (3200, -7), (9000, -18)) * beat * lev(d, (0, -4), (.01, 0), (.6, -3), (1.4, -18), (2.1, -38), (d, -64)), 2.6)
    rip = tearing(1.5, hz(1.5, (0, 5200), (1.5, 700)), (0, 34), (1.5, 11)) * lev(1.5, (0, 0), (.5, -5), (1.5, -60))
    x = stack((0, 0, snap(5, (220, -3), (900, 0), (4000, 0), (11000, -7), k=6)), (0, -6, sub), (0, -6, over), (0, -1, chord), (0, 0, roar), (0, -7, rip), (.05, -10, arcs(1.4, (0, .3, 0), (.24, .26, -4), (.5, .3, -8), (.86, .3, -13), rate=(560, 120))),
              (.4, -15, rubble(1.9, 34, (380, 2600), (0, .8))))
    return space(drive(x, 2.2), t60=1.6, pad=.5, **FIELD)


def limitless_unlimited(i, v):
    """Red reaches Blue. For a tenth of a second nothing makes a sound, then it goes off in every direction."""
    n, d = .11, 2.5
    gulp = rush(hz(n, (0, .8), (n, 3)), (400, -10), (1300, 0), (4000, -5), (9000, -16)) * lev(n, (0, -26), (n - .02, 0), (n - .012, -60), (n, -80))
    sub, over = boom(1.8, 200, 28, 1.4, .1, 3, .2)
    chord = sum(tone(f * hz(d, (0, 1.05), (.2, 1), (d, .8)), 1, .6, .45, .3, .2) for f in (65.4, 98.3, 131.2, 185.5))
    chord = drive(chord * lev(d, (0, -8), (.014, 0), (.4, -6), (1.2, -24), (d, -64)), 3.6)
    ball = blast(1.4, 2.1, (120, -3), (360, 0), (1200, -1), (4000, -7), (10000, -17), levels=((0, -2), (.01, 0), (.16, -5), (.5, -18), (1.4, -60)), k=2.8)
    ringing = ring(1.8, (1174, 0, 1.6), (1761, -5, 1.2), (2637, -10, .8)) * np.minimum(1, T(1.8) / .03)
    x = stack((0, -7, gulp), (n, 0, snap(5, (240, -3), (1000, 0), (4200, 0), (12000, -6), k=6)), (n, -5, sub), (n, -5, over), (n, -3, chord), (n, 0, ball), (n + .02, -8, fracture(1., 700, .14, 2600)), (n + .05, -19, ringing), (n + .3, -14, rubble(1.8, 40, (400, 2800), (0, .8))))
    return space(drive(x, 2), t60=1.7, pad=.5, **FIELD)


def limitless_wide(i, v):
    """Infinity grows all at once. Nothing touches anything, and still everybody is moved."""
    d = 1.1
    push = rush(hz(d, (0, .5), (.16, 1.25), (d, .5)), (150, -5), (400, 0), (1200, -7), (3600, -18)) * lev(d, (0, -26), (.07, 0), (.3, -9), (d, -60))
    glass = ring(d, (587, 0, 1.3), (591, -2, 1.3), (880, -5, 1.1), (1318, -10, .8), (2217, -17, .5)) * np.minimum(1, T(d) / .05)
    return space(stack((0, 0, push), (0, -3, thud(.5, 120, 47, .4, 1.8)), (.02, -9, glass), (0, -14, tone(hz(d, (0, 196), (.3, 392), (d, 370)), 1, .3) * lev(d, (0, -40), (.2, 0), (d, -60)))), ((37, -18),), .9, -14, ((180, -2), (700, 0), (2600, -8)), pad=.25)


def limitless_void_open(i, v):
    """Darkness runs down on all sides, faster and faster, and closes like a lid. What is left is one clear note."""
    close, d = 1.68, 1.68
    fall = flange(rush(hz(d, (0, .45), (d, 1.9)), (220, -6), (620, 0), (1900, -5), (5200, -14)), 4 + 2.5 * np.sin(phase(hz(d, (0, .8), (d, 4))))) * lev(d, (0, -30), (.9, -12), (d - .02, 0), (d, -50))
    drops = bubbles(d, np.interp(T(d), (0, d), (6, 44)), ((0, 160), (d, 210)), ((0, 420), (d, 900)), wet=1.5) * lev(d, (0, -8), (d - .05, 0), (d, -40))
    under = drive(tone(hz(d, (0, 36), (d, 73)), 1, .7, .5, .3), 2.4) * lev(d, (0, -34), (d - .02, 0), (d, -50))
    sub, over = boom(1.5, 120, 31, 1.2, .09, 2.6, .12)
    note = ring(2., (784, 0, 2.6), (787, -3, 2.4), (1175, -8, 2), (1568, -13, 1.6), (2349, -19, 1.1)) * np.minimum(1, T(2.) / .08)
    x = stack((0, -4, fall), (0, -9, drops), (0, -7, under), (close, -1, sub), (close, -3, over), (close, -6, snap(4, (200, 0), (700, -2), (2400, -9), k=3)), (close + .06, -13, note))
    return space(x, ((90, -16), (170, -20)), 2., -14, ((110, 0), (420, -1), (1600, -10)), pad=.2)


def limitless_void_hum(i, v):
    """Inside. So quiet that one hears how much there is to hear."""
    d = 4.4
    e = lev(d, (0, -46), (.9, 0), (3.2, -1), (d, -56))
    deep = tone(np.full(len(T(d)), 55.), 1, .8, .5, .22) + tone(np.full(len(T(d)), 55.35), 1, .8, .5, .22)
    glow = sum(tone(np.full(len(T(d)), f), 1) * wander(d, 1.4, .5) for f in (392, 393.1, 587.6, 880.9)) / 4
    many = vowel(hiss(d, (400, -4), (1400, 0), (3200, -5), (6500, -16)) * flutter(np.full(len(T(d)), 13.), .9), 12, (0, 420, 1300, 2500), (.3, 610, 1000, 2350), (.6, 330, 1900, 2700), (1, 520, 1200, 2450), top=5200)
    return stack((0, 0, deep * e), (0, -13, glow * e), (0, -17, many * e))


def limitless_void_close(i, v):
    """It runs off, and the noise of the world comes back in."""
    d = 1.6
    glass = place(d, [(t, a, ring(.5, (f, 0, .42), (f * 2.76, -8, .2), (f * 5.4, -15, .09))) for t, a, f in ((rng.uniform(0, .9), rng.uniform(.3, 1), np.exp(rng.uniform(*np.log((700, 3000))))) for _ in range(34))])
    drops = bubbles(d, np.interp(T(d), (0, d), (60, 5)), ((0, 260), (d, 170)), ((0, 1000), (d, 460)), wet=1.4) * lev(d, (0, 0), (d, -26))
    back = rush(hz(d, (0, 1.7), (d, .7)), (200, -8), (700, 0), (2400, -5), (6000, -15)) * lev(d, (0, -10), (.25, 0), (.8, -10), (d, -60))
    return space(stack((0, -3, thud(.5, 150, 52, .36)), (0, -5, glass * lev(d, (0, 0), (d, -34))), (0, -7, drops), (0, -2, back)), t60=.8, pad=.25, wet=-16, taps=((53, -19),), colour=((200, -4), (900, 0), (3600, -7)))


def limitless_void_mind(i, v):
    """Everything there is to know, in one second: ever more voices, until not one of them can be heard."""
    d = .95
    t = moments(d, np.interp(T(d), (0, .5, d), (34, 170, 420)))
    grains = place(d, [(a, g, tone(hz(.035, (0, f), (.035, f * r)), 1, .25) * lev(.035, (0, -30), (.004, 0), (.035, -46))) for a, g, f, r in zip(t, heavy(len(t), .5), np.exp(rng.uniform(np.log(420), np.log(3400), len(t))), rng.uniform(.8, 1.25, len(t)))])
    speech = vowel(growl(hz(d, (0, 170), (d, 330)), .5, .1) + growl(hz(d, (0, 121), (d, 251)), .5, .1), 12, (0, 640, 1200, 2450), (.2, 330, 1900, 2600), (.4, 560, 920, 2350), (.6, 300, 2100, 2800), (.8, 640, 1150, 2400), (1, 380, 1500, 2500), top=5600)
    e = lev(d, (0, -22), (.6, -5), (d - .03, 0), (d, -70))
    return space(stack((0, -2, grains * e), (0, -6, speech * e), (0, -9, fizz(d, np.interp(T(d), (0, d), (60, 1500))) * e), (d - .04, -2, thud(.3, 210, 60, .22))), t60=.5, wet=-15, pad=.1, colour=((300, -4), (1200, 0), (4000, -6)))


# event = (takes, loudness of its loudest 100 ms in dB, blocks it carries[, blocks within which it is at full strength]). 0 blocks: only in the head of the player it is played to.
SOUNDS = dict(
    limitless_word=(3, -17, 24), limitless_great_blue=(1, -12.5, 48, 5), limitless_great_blue_end=(1, -9.5, 64, 6), limitless_great_red_release=(1, -11.5, 40, 4), limitless_great_red=(1, -8.6, 96, 8),
    limitless_great_purple_charge=(1, -12.5, 40, 4), limitless_great_purple=(1, -8, 96, 10), limitless_unlimited=(1, -8.2, 96, 10), limitless_wide=(1, -13.5, 32, 3),
    limitless_void_open=(1, -11.5, 48, 6), limitless_void_hum=(1, -21, 0), limitless_void_close=(1, -14, 40, 5), limitless_void_mind=(2, -17, 20))
DULL = {"limitless_word", "limitless_great_blue", "limitless_great_purple_charge", "limitless_wide", "limitless_void_open", "limitless_void_hum", "limitless_void_close", "limitless_void_mind"}  # nothing above 10 kHz in these: stored at half the rate
VOICES = {}

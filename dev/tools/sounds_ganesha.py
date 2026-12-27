"""
Sounds of Ganesha: a body as heavy as a house on two bare feet, a trunk that is one long throat, wooden beads, a great dull bell, and air that tears like canvas.
How it works is written in sound_kit.py and make_sounds.py. The times inside the long sounds follow the clips in make_ganesha.py.
"""
from sound_kit import *  # noqa: F403


def grind(d, rate, size, *shape):
    """Something heavy dragged over the ground: slips that never come evenly, heard through its whole mass."""
    m = moments(d, rate)
    x = shocks(d, m, rng.uniform(.0004, .0024, len(m)), heavy(len(m), .75))
    return filt(x, ("pk", size, 1.4, 14), ("pk", size * 2.4, 2, 10), ("pk", size * 5.2, 2, 6), ("hp", size * .45, .7), ("lp", size * 15, .6)) * lev(d, *shape)


def trunk(d, f, breath, *vowels):
    """A throat two metres long: low, hollow, with much air in it."""
    x = growl(f, breath, .2)
    return vowel(x, 14, *vowels, top=3600, low=110, open=(20, 17, 12))


def breath(d, *marks):
    """Air through that trunk, without a voice."""
    return vowel(hiss(d, (140, 0), (700, -5), (2800, -15)), 12, *marks, top=4200, low=110, open=(17, 14, 9))


def foot(f0, f1, size=.2):
    """A broad bare foot: soft skin first, and the weight right behind it."""
    return stack((0, 0, thud(size, f0, f1, size * .68)), (0, -8, filt(snap(8, (170, 0), (650, -4), (1700, -13)), ("lp", 1600, .7))))


def beads(d, *groups):
    """Wooden beads that knock together: (start, count, first gap, last gap, dB)."""
    return filt(joints(d, *groups), ("lp", 2600, .7), ("pk", 900, 1.5, 5))


def rip(d, *shape):
    """The air gives way like heavy canvas."""
    return filt(tearing(d, hz(d, (0, 900), (d * .5, 2600), (d, 700)), (0, 38), (d, 60)), ("lp", 5200, .7), ("pk", 420, 1.2, 7)) * lev(d, *shape)


def fall(size, d=.9, stones=14):
    """Something as heavy as a house touches the ground."""
    low, high = boom(d, 96 / size, 34 / size, .42 * size, .045, 2.6, .05)
    return stack((0, 0, low), (0, -5, high), (0, -4, fracture(.34, 640 / size, .034 * size, 4600)), (.05, -9, rubble(d - .05, stones, (420, 2600), (0, .3))))


def ganesha_toll(i, v):
    """The strike, a voice that beats against itself, and the crack that buzzes along with it."""
    d, f = 2.9, 148.
    modes = ((.5, -8, 3.4), (1, -4, 2.7), (1.008, -7, 2.5), (1.19, -4, 2.1), (1.205, -8, 2.), (1.5, -12, 1.4), (2, 0, 1.9), (2.012, -4, 1.7), (2.67, -8, 1.1), (3.01, -5, 1.05),
             (4.17, -7, .75), (4.21, -10, .7), (5.44, -9, .52), (6.82, -11, .38), (8.3, -13, .27))
    body = ring(d, *((f * r, g, t60) for r, g, t60 in modes)) * np.minimum(1, T(d) / .002)
    buzz = filt(drive(body, 7), ("hp", 900, .8), ("pk", 1700, 2, 6), ("lp", 4200, .7)) * lev(d, (0, 0), (.25, -7), (1, -24), (d, -60))
    strike = stack((0, 0, thud(.14, 330, 150, .11)), (0, -5, snap(5, (350, 0), (1800, -4), (5200, -14))))
    return space(stack((0, 0, body), (0, -13, buzz), (0, -7, strike)) * lev(d, (0, 0), (d - .5, 0), (d, -30)), ((43, -17), (101, -20)), 1.1, -17, ((180, 0), (900, -5), (2600, -16)), pad=.25)


def ganesha_step(i, v):
    """A broad bare foot is put down flat, and the beads swing after it."""
    d = .34
    return stack((0, 0, foot((132, 121, 144)[i], (54, 49, 58)[i], .22)), (.02, -14, rubble(d - .03, 3, (500, 1800), (0, .05))), (0, -16, beads(d, (.07, 4, .03, .045, 0))))


def ganesha_ambient(i, v):
    d = (1.95, 1.65)[i]
    if i == 0:      # a sigh through the whole trunk: it has all the time there is
        e = lev(d, (0, -40), (.3, -8), (.65, 0), (1.15, -8), (1.6, -28), (d, -60))
        x = trunk(d, hz(d, (0, 24), (.6, 31), (d, 19)), .7, (0, 190, 560, 1450), (.4, 260, 720, 1700), (1, 160, 430, 1150)) * e
        air = breath(d, (0, 240, 640, 1500), (.5, 340, 820, 1900), (1, 200, 480, 1200)) * lev(d, (0, -30), (.7, -4), (1.1, 0), (d, -46))
        return space(filt(stack((0, 0, x), (0, -10, air)), ("lp", 2000, .6), ("lp", 3600, .7)), ((37, -17), (83, -21)), .35, -20, pad=.05)
    # it draws breath deep into its belly and lets it go again, and the beads move with it
    e = lev(d, (0, -50), (.6, -30), (.85, -3), (1.05, 0), (d, -58))
    x = trunk(d, hz(d, (0, 26), (1, 34), (d, 22)), .7, (0, 220, 640, 1500), (1, 170, 470, 1200)) * e
    draw = breath(d, (0, 420, 980, 2100), (.4, 560, 1250, 2500), (.55, 260, 700, 1500), (1, 200, 520, 1200)) * lev(d, (0, -30), (.35, 0), (.55, -20), (.9, -7), (d, -56))
    return space(filt(stack((0, -4, draw), (0, 0, x), (0, -13, beads(d, (.3, 3, .07, .06, 0), (.95, 4, .05, .09, -3)))), ("lp", 2600, .6), ("lp", 4200, .7)), ((37, -18), (83, -22)), .3, -21, pad=.05)


def ganesha_hurt(i, v):
    d = (.55, .5)[i]
    f = hz(d, (0, (88, 100)[i]), (.07, (104, 118)[i]), (d, (52, 58)[i]))
    groan = drive(trunk(d, f, .7, (0, 420, 1050, 2300), (1, 240, 640, 1600)) * lev(d, (0, -14), (.03, 0), (.18, -4), (d, -56)), 1.7)
    return stack((0, -4, thud(.16, (190, 210)[i], (84, 92)[i], .09)), (0, -9, snap(5, (300, 0), (1100, -4), (3200, -12))), (.006, 0, groan), (0, -13, beads(d, (.05, 5, .025, .05, 0))))


def ganesha_death(i, v):
    """The trunk is raised once more, and the call breaks into single beats."""
    d = 2.1
    f = hz(d, (0, 120), (.16, 205), (.6, 226), (1, 128), (1.5, 48), (d, 20)) * (1 + .05 * np.sin(phase(hz(d, (0, 21), (d, 7)))))
    call = drive(trunk(d, f, .6, (0, 480, 1150, 2500), (.3, 640, 1500, 2900), (1, 230, 560, 1400)) * lev(d, (0, -16), (.14, 0), (.6, -1), (1.05, -7), (1.6, -20), (d, -58)), 2.1)
    last = breath(d, (0, 480, 1150, 2400), (.6, 320, 760, 1700), (1, 190, 480, 1200)) * lev(d, (0, -20), (.7, -10), (1.3, 0), (d, -44))
    return space(stack((0, 0, call), (0, -11, last), (0, -7, thud(.24, 170, 70, .16))), ((41, -15), (97, -18)), .8, -17, pad=.15)


def ganesha_rise(i, v):
    """A line in the air that hums, fingers that find it, and at .7 s it is pulled open. At 1.95 s the first foot comes out of it, at 2.45 s the second."""
    d = 2.95
    hum = sum(np.sin(phase(np.full(round(SR * d), f) * wander(d, 5, .006))) * g for f, g in ((587, 1), (622, .8), (880, .4))) * lev(d, (0, -30), (.3, 0), (.68, -4), (.8, -30), (d, -60))
    low, _ = boom(1., 88, 34, .7, .1, 2.4, .1)
    draught = breath(d, (0, 300, 700, 1500), (.35, 620, 1300, 2500), (.7, 260, 640, 1500), (1, 200, 480, 1200)) * lev(d, (0, -50), (.66, -30), (.95, 0), (1.7, -5), (2.3, -18), (d, -50))
    small = place(d, [(t, a, rip(.13, (0, -4), (.05, 0), (.13, -40))) for t, a in ((.4, .5), (.53, .8))])
    x = stack((0, -14, hum), (0, -9, small), (.68, 0, rip(.62, (0, -12), (.1, 0), (.42, -3), (.62, -44))), (.7, -4, low), (0, -5, draught),
              (1.95, -1, fall(1., .85, 8)), (2.45, -7, foot(128, 50, .26)), (0, -17, beads(d, (2.02, 6, .03, .07, 0), (2.52, 4, .03, .06, -3))))
    return filt(x, ("lp", 3000, .6), ("lp", 5000, .7))


def ganesha_brace(i, v):
    """One foot rakes the ground, twice. The breath goes in and in, the trunk rises to a note, and then nothing: now it comes."""
    d, end = 1.52, 1.46
    strokes = lev(d, (0, -60), (.6, -46), (.67, -2), (.8, -7), (.87, -44), (.92, -40), (.98, 0), (1.12, -7), (1.2, -46), (d, -60))
    rake = grind(d, hz(d, (0, 260), (d, 420)), 300, (0, 0), (d, 0)) * strokes + .12 * hiss(d, (420, 0), (1500, -4), (3400, -15)) * strokes
    draw = breath(d, (0, 300, 760, 1700), (.6, 460, 1050, 2200), (1, 700, 1500, 2900)) * lev(d, (0, -34), (.5, -12), (1.1, -3), (end - .02, 0), (end + .02, -30), (d, -60))
    note = trunk(d, hz(d, (0, 44), (.7, 52), (end, 84), (d, 84)), .6, (0, 200, 580, 1400), (.7, 300, 820, 1900), (1, 420, 1100, 2300)) * lev(d, (0, -34), (.5, -14), (end - .06, 0), (end + .02, -30), (d, -60))
    return stack((0, 0, rake), (0, -7, draw), (0, -2, note), (.05, -9, foot(126, 52, .24)), (0, -15, beads(d, (.12, 4, .06, .05, -4), (.68, 4, .05, .05, 0), (.98, 4, .05, .05, 0))))


def ganesha_charge(i, v):
    """Two feet, one after the other, and everything that hangs on it comes along: the belly, the beads, and the bell that knocks against its chain."""
    d, stride = 1.15, .22
    feet = place(d, [(k * stride, (1, .86)[k % 2], foot((150, 164)[k % 2], (54, 60)[k % 2], .19)) for k in range(5)])
    e = lev(d, (0, -7), (.12, -2), (.5, 0), (.9, -3), (d, -40))
    wind = rush(hz(d, (0, .5), (.45, 1.25), (d, .6)), (160, 0), (600, -5), (1800, -16)) * e
    dull = ring(.22, (171, 0, .16), (342, -5, .12), (456, -8, .09), (713, -11, .06)) * np.minimum(1, T(.22) / .0015)
    knock = place(d, [(k * stride * 2 + .13, .8, dull) for k in range(3)])
    return stack((0, 0, feet * e), (0, -5, wind), (0, -9, grind(d, hz(d, (0, 160), (.4, 300), (d, 160)), 230, (0, -8), (.2, 0), (.9, -2), (d, -40))), (0, -12, knock), (.05, -14, rubble(d - .1, 10, (600, 2600), (0, .8))),
                 (0, -17, beads(d, *((k * stride + .05, 3, .03, .04, 0) for k in range(5)))))


def ganesha_crash(i, v):
    d = 1.45
    after = grind(d - .15, hz(d - .15, (0, 220), (.4, 70), (d - .15, 14)), 230, (0, 0), (.4, -12), (d - .15, -46))
    return space(stack((0, 0, fall(1, 1.2, 18)), (0, -9, snap(5, (260, 0), (1200, -3), (4200, -12))), (.13, -8, after), (.3, -13, rubble(1., 12, (500, 3000), (0, .5)))), ((39, -16), (88, -19)), .7, -18, ((120, 0), (500, -4), (1800, -14)), pad=.1)


def ganesha_sweep(i, v):
    """The trunk is drawn back for .7 s with a long breath, and then it goes over the ground."""
    d, go = 1.1, .68
    back = breath(d, (0, 260, 640, 1500), (.6, 560, 1200, 2400), (1, 300, 700, 1500)) * lev(d, (0, -26), (.4, -6), (go - .06, 0), (go, -26), (d, -60))
    note = trunk(d, hz(d, (0, 30), (go, 46), (d, 46)), .8, (0, 220, 600, 1400), (.6, 340, 860, 1900), (1, 260, 640, 1500)) * lev(d, (0, -30), (.4, -8), (go - .06, 0), (go + .02, -30), (d, -60))
    speed = hz(d, (0, .3), (go - .08, .32), (go + .1, 1.7), (go + .22, 1.2), (d, .4))
    air = flange(rush(speed, (130, 0), (480, -3), (1500, -12), (4000, -24)), line(d, (0, 3.2), (go, 2.6), (go + .15, .7), (d, 2.4))) * lev(d, (0, -40), (go - .12, -26), (go + .08, 0), (go + .2, -7), (d, -58))
    scrape = grind(d - go, hz(d - go, (0, 500), (.2, 300), (d - go, 20)), 420, (0, -12), (.08, 0), (.24, -8), (d - go, -50))
    return stack((0, -9, back), (0, -9, note), (0, 0, air), (go, -8, scrape), (go + .06, -14, rubble(.34, 6, (900, 3400), (0, .16))))


def ganesha_rope(i, v):
    """Twice round, and it flies. At .6 s it is taut."""
    d, go = .95, .6
    turns = 1 + .75 * np.sin(phase(hz(d, (0, 2.6), (go, 4.2), (d, 4.2))) - 1.6)
    air = rush(.45 + .5 * turns, (260, 0), (900, -4), (2600, -16)) * turns * lev(d, (0, -18), (.3, -5), (go - .04, 0), (go + .02, -14), (d, -60))
    slips = moments(.3, hz(.3, (0, 210), (.3, 45)))
    fibre = filt(shocks(.3, slips, rng.uniform(.0003, .001, len(slips)), heavy(len(slips), .5)), ("pk", 640, 3, 15), ("pk", 1750, 4, 12), ("hp", 260, .7), ("lp", 5000, .7)) * lev(.3, (0, 0), (.1, -5), (.3, -40))
    return stack((0, -3, air), (go, 0, snap(6, (300, -4), (1500, 0), (5200, -7))), (go, -5, thud(.12, 210, 90, .08)), (go + .012, -5, fibre))


def ganesha_axe(i, v):
    d = .85
    blade = steel(265, .5, 3.4) * np.minimum(1, T(.5) / .0006)
    return space(stack((0, 0, thud(.3, 190, 58, .24)), (0, -3, fracture(.3, 880, .026, 5200)), (0, -6, blade), (0, -5, snap(4, (500, -4), (2200, 0), (6800, -7))), (.06, -11, rubble(d - .06, 12, (700, 3400), (0, .3)))), ((29, -17), (61, -21)), .4, -20, pad=.05)


def ganesha_eye(i, v):
    """The peak. It tears the air open with its bare hands, and what is behind it breathes out."""
    d = 2.7
    low, high = boom(1.3, 74, 29, 1.1, .12, 2.4, .16)
    chord = sum(tone(np.full(round(SR * d), f) * wander(d, 1.6, .006), 1, .45, .3, .12, .08) * g for f, g in ((58.3, 1), (61.8, .8), (87.6, .55), (123.4, .35)))
    chord = filt(drive(chord, 1.6), ("pk", 420, 1.2, 5), ("lp", 2100, .7)) * lev(d, (0, -30), (.18, -4), (.5, 0), (1.3, -6), (2.2, -22), (d, -58))
    out = breath(d, (0, 340, 820, 1900), (.2, 700, 1500, 2900), (1, 220, 600, 1500)) * lev(d, (0, -30), (.2, 0), (.6, -5), (1.6, -22), (d, -60))
    threads = place(1.2, [(t, a, rip(.09, (0, -3), (.03, 0), (.09, -40))) for t, a in ((.0, .8), (.17, .6), (.41, .45), (.8, .3))])
    return space(stack((0, 0, low), (0, -8, high), (0, -1, rip(.55, (0, -3), (.05, 0), (.3, -4), (.55, -46))), (.5, -13, threads), (0, -5, chord), (0, -6, out)), ((53, -16), (119, -19)), 1.2, -15, pad=.2)


def ganesha_slam(i, v):
    """A palm the size of a door comes down flat."""
    d = .8
    clap = snap(7, (180, 0), (800, -2), (2600, -10))
    return stack((0, 0, fall(.76, .7, 9)), (0, -4, clap), (0, -9, joints(.3, (.01, 4, .02, .035, 0))), (.12, -14, rubble(d - .13, 6, (700, 3000), (0, .3))))


def ganesha_seal(i, v):
    """A gold plate as thick as an arm bursts, and its pieces ring where they fall."""
    d = 1.3
    plate = ring(d, (311, -2, .75), (314, -5, .7), (498, 0, .6), (503, -4, .55), (811, -3, .45), (1240, -6, .34), (1890, -9, .24), (2760, -12, .16)) * np.minimum(1, T(d) / .001)
    pieces = place(d, [(t, a, steel(f, .22, 2.2)) for t, a, f in ((.16, .5, 640), (.27, .8, 820), (.36, .6, 1010), (.5, .5, 700), (.62, .35, 1180), (.8, .22, 900))])
    return space(stack((0, 0, thud(.24, 210, 72, .2)), (0, -2, snap(6, (420, 0), (1700, -2), (4800, -10))), (0, -3, plate), (0, -8, fracture(.24, 1500, .02, 4600)), (0, -8, pieces)), ((31, -15), (67, -18)), .7, -17, pad=.12)


def ganesha_crumble(i, v):
    """What it held slips from its hands: this begins with the noose, a second after its death. The bell follows at .35 s and tolls once more, the axe at 2.05 s.
    At 1.3 s it sits down, with a long breath. From 2.35 s on it goes in flakes of gold, a shimmer that thins out until there is nothing."""
    d = 3.85
    chain = place(.5, [(t, a, stack((0, 0, steel(f, .12, 1.4)), (0, -6, snap(1.5, (700, 0), (2600, -6))))) for t, a, f in ((0, 1, 520), (.05, .7, 610), (.09, .8, 480), (.15, .45, 700), (.23, .3, 560))])
    toll = ring(1.7, (74, -10, 1.5), (148, -3, 1.4), (149.2, -6, 1.3), (176, -5, 1.), (296, 0, .9), (298, -5, .8), (395, -8, .6), (617, -9, .4), (805, -13, .3)) * np.minimum(1, T(1.7) / .003)
    sigh = trunk(d, hz(d, (0, 40), (.6, 40), (1.4, 27), (2.3, 17), (d, 15)), .9, (0, 220, 600, 1400), (.33, 300, 760, 1700), (.58, 180, 480, 1200), (1, 160, 430, 1100)) * lev(d, (0, -50), (.5, -34), (.95, -4), (1.35, 0), (1.9, -10), (2.4, -40), (2.5, -80), (d, -80))
    t = moments(1.4, hz(1.4, (0, 26), (.5, 44), (1.4, 8)))
    flakes = place(1.5, [(x, rng.uniform(.25, 1), steel(np.exp(rng.uniform(*np.log((1100, 2300)))), .1, .8)) for x in t]) * lev(1.5, (0, -16), (.3, 0), (.9, -4), (1.5, -26))
    air = breath(1.2, (0, 420, 1000, 2100), (1, 700, 1600, 2900)) * lev(1.2, (0, -24), (.4, 0), (1.2, -44))
    x = stack((0, -9, chain), (.35, -5, toll), (.35, -6, thud(.22, 170, 66, .15)), (.75, -11, thud(.16, 150, 72, .1)), (0, -5, sigh), (1.3, 0, fall(1., .9, 8)), (0, -15, beads(d, (1.36, 7, .03, .09, 0))),
              (2.05, -5, stack((0, 0, thud(.2, 180, 70, .14)), (0, -3, steel(265, .4, 2.6)))), (2.35, -10, flakes), (2.35, -15, air))
    return filt(x, ("lp", 2600, .6), ("lp", 4000, .7))


# event = (takes, loudness of its loudest 100 ms in dB, blocks it carries[, blocks within which it is at full strength])
SOUNDS = dict(
    ganesha_toll=(1, -13.5, 64, 8), ganesha_step=(3, -19, 20), ganesha_ambient=(2, -18, 20), ganesha_hurt=(2, -14.5, 28), ganesha_death=(1, -12.5, 48, 5), ganesha_rise=(1, -14, 40, 5),
    ganesha_brace=(1, -15, 40, 5), ganesha_charge=(1, -13, 40, 5), ganesha_crash=(1, -11.5, 48, 5), ganesha_sweep=(1, -15, 32, 4), ganesha_rope=(1, -15, 28, 3), ganesha_axe=(1, -13, 32, 3),
    ganesha_eye=(1, -12, 48, 6), ganesha_slam=(1, -13, 40, 4), ganesha_seal=(1, -13.5, 40, 5), ganesha_crumble=(1, -13, 48, 5))
# nothing above 10 kHz in these: they are stored at half the rate
DULL = {f"ganesha_{name}" for name in ("toll", "step", "ambient", "hurt", "death", "rise", "brace", "charge", "crash", "eye", "slam", "crumble", "sweep", "seal", "rope", "axe")}
# What the game plays by itself: event = (sound, volume, lowest and highest pitch)
VOICES = {"ganesha_seal": {"hurt": None, "death": None}, "ganesha": {"ambient": ("ganesha_ambient", .9, .9, 1.06), "hurt": ("ganesha_hurt", 1, .9, 1.08), "death": ("ganesha_death", 1, .96, 1.03)}}  # its steps come from the script, together with their dust

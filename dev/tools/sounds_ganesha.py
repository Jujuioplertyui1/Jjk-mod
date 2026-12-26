"""
Sounds of Ganesha: an idol of cracked stone, the arms that carry it, a trunk that is one long throat, and a great bell with a crack in it.
How it works is written in sound_kit.py and make_sounds.py. The times inside the long sounds follow the clips in make_ganesha.py.
"""
from sound_kit import *  # noqa: F403


def grind(d, rate, size, *shape):
    """Block dragged over block: slips that never come evenly, heard through the whole mass."""
    m = moments(d, rate)
    x = shocks(d, m, rng.uniform(.0004, .0024, len(m)), heavy(len(m), .75))
    return filt(x, ("pk", size, 1.4, 14), ("pk", size * 2.4, 2, 10), ("pk", size * 5.2, 2, 6), ("hp", size * .45, .7), ("lp", size * 15, .6)) * lev(d, *shape)


def trunk(d, f, breath, *vowels):
    """A throat two metres long: low, hollow, and rough where it is cracked."""
    x = growl(f, breath, .2)
    return vowel(x, 14, *vowels, top=3600, low=110, open=(20, 17, 12))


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
    """A stone palm is put down, finger by finger."""
    d = .32
    return stack((0, 0, thud(.2, (150, 138, 165)[i], (60, 54, 64)[i], .13)), (0, -7, fracture(.11, (620, 540, 700)[i], .011, 2400)), (.025, -11, rubble(d - .03, 4, (600, 2300), (0, .06))), (.012, -14, joints(.24, (0, 3, .022, .034, 0))))


def ganesha_ambient(i, v):
    d = (1.95, 1.65)[i]
    if i == 0:      # a sigh through the whole trunk, older than the stone
        e = lev(d, (0, -40), (.3, -8), (.65, 0), (1.15, -8), (1.6, -28), (d, -60))
        x = trunk(d, hz(d, (0, 24), (.6, 31), (d, 19)), .7, (0, 190, 560, 1450), (.4, 260, 720, 1700), (1, 160, 430, 1150)) * e
        return space(filt(stack((0, 0, x), (0, -11, grind(d, hz(d, (0, 30), (1, 90), (d, 20)), 330, (0, -30), (.9, 0), (d, -40)))), ("lp", 2000, .6), ("lp", 3600, .7)), ((37, -17), (83, -21)), .35, -20, pad=.05)
    # the load shifts, and the arms under it take it up
    e = lev(d, (0, -50), (.6, -30), (.85, -3), (1.05, 0), (d, -58))
    x = trunk(d, hz(d, (0, 26), (1, 34), (d, 22)), .7, (0, 220, 640, 1500), (1, 170, 470, 1200)) * e
    load = grind(d, hz(d, (0, 60), (.3, 260), (.7, 70), (d, 12)), 300, (0, -22), (.25, 0), (.65, -8), (1.05, -26), (d, -60))
    return space(filt(stack((0, 0, load), (0, -4, x), (0, -10, joints(d, (.25, 5, .08, .05, 0), (.8, 4, .05, .1, -4)))), ("lp", 2600, .6), ("lp", 4200, .7)), ((37, -18), (83, -22)), .3, -21, pad=.05)


def ganesha_hurt(i, v):
    d = (.55, .5)[i]
    f = hz(d, (0, (88, 100)[i]), (.07, (104, 118)[i]), (d, (52, 58)[i]))
    groan = drive(trunk(d, f, .7, (0, 420, 1050, 2300), (1, 240, 640, 1600)) * lev(d, (0, -14), (.03, 0), (.18, -4), (d, -56)), 1.7)
    return stack((0, 0, fracture(.2, (820, 960)[i], .016, 4800)), (.006, -2, groan), (.03, -11, rubble(d - .04, 6, (700, 2800), (0, .1))))


def ganesha_death(i, v):
    """The trunk is raised once more, and the call breaks into single beats."""
    d = 2.1
    f = hz(d, (0, 120), (.16, 205), (.6, 226), (1, 128), (1.5, 48), (d, 20)) * (1 + .05 * np.sin(phase(hz(d, (0, 21), (d, 7)))))
    call = drive(trunk(d, f, .6, (0, 480, 1150, 2500), (.3, 640, 1500, 2900), (1, 230, 560, 1400)) * lev(d, (0, -16), (.14, 0), (.6, -1), (1.05, -7), (1.6, -20), (d, -58)), 2.1)
    return space(stack((0, 0, call), (0, -5, fracture(.3, 700, .03, 4200)), (.5, -11, grind(d - .5, hz(d - .5, (0, 90), (d - .5, 25)), 280, (0, -8), (.6, 0), (d - .5, -40)))), ((41, -15), (97, -18)), .8, -17, pad=.15)


def ganesha_rise(i, v):
    """The ground gives way slowly. At the end the whole weight comes to rest on eight hands."""
    d = 2.95
    ground = grind(d, hz(d, (0, 40), (.6, 160), (1.8, 240), (2.5, 90), (d, 20)), 210, (0, -16), (.3, -4), (1.5, 0), (2.5, -6), (d, -44))
    low = filt(hiss(d, (34, 0), (80, -2), (200, -10)), ("pk", 62, 1.5, 6)) * flutter(hz(d, (0, 9), (d, 14)), .35) * lev(d, (0, -22), (.8, -3), (1.9, 0), (2.6, -9), (d, -48))
    x = stack((0, -4, ground), (0, -3, low), (0, -7, fall(1.1, .8, 8)), (.5, -9, rubble(1.9, 22, (420, 2400), (0, 1.5))), (2.5, -8, thud(.3, 120, 46, .22)), (.9, -14, joints(1.9, (0, 6, .24, .13, 0), (1.1, 5, .12, .05, 0))))
    return filt(x, ("lp", 2400, .6), ("lp", 4200, .7))


def ganesha_brace(i, v):
    """Eight arms dig in. It gets tighter and tighter, the trunk rises to a note, and then nothing: now it comes."""
    d, end = 1.52, 1.46
    slips = np.cumsum(hz(d, (0, 13), (.8, 26), (end, 58), (d, 58)) * wander(d, 18, .25)) / SR
    m = np.r_[0, np.flatnonzero(np.diff(np.floor(slips)) > 0)] / SR
    creak = shocks(d, m, rng.uniform(.0006, .0018, len(m)), heavy(len(m), .5))
    creak = morph(creak, lambda u: (("pk", 210 * 1.7 ** u, 4, 18), ("pk", 560 * 1.5 ** u, 5, 17), ("pk", 1350 * 1.35 ** u, 5, 12), ("hp", 120, .7), ("lp", 3600, .7)), 10)
    tight = lev(d, (0, -13), (.5, -7), (1.2, -1), (end - .02, 0), (end + .02, -26), (d, -60))
    note = trunk(d, hz(d, (0, 44), (.7, 52), (end, 84), (d, 84)), .6, (0, 200, 580, 1400), (.7, 300, 820, 1900), (1, 420, 1100, 2300)) * lev(d, (0, -34), (.5, -14), (end - .06, 0), (end + .02, -30), (d, -60))
    return stack((0, 0, creak * tight), (0, -3, note), (0, -8, joints(d, (.05, 5, .2, .1, 0), (.8, 7, .11, .05, 0))))


def ganesha_charge(i, v):
    """Eight palms that never fall together, and the plinth that roars over the ground behind them."""
    d = 1.15
    t, hands = .0, []
    while t < d - .12:
        hands.append((t, rng.uniform(.6, 1), thud(.16, rng.uniform(140, 190), rng.uniform(52, 66), .11))); t += rng.uniform(.034, .062)
    e = lev(d, (0, -9), (.12, -2), (.5, 0), (.9, -3), (d, -40))
    roar = grind(d, hz(d, (0, 260), (.4, 420), (d, 300)), 240, (0, -8), (.2, 0), (.9, -2), (d, -40))
    wind = rush(hz(d, (0, .5), (.45, 1.25), (d, .6)), (160, 0), (600, -5), (1800, -16)) * e
    return stack((0, 0, place(d, hands) * e), (0, -4, roar), (0, -7, wind), (.05, -13, rubble(d - .1, 14, (600, 2800), (0, .8))))


def ganesha_crash(i, v):
    d = 1.45
    after = grind(d - .15, hz(d - .15, (0, 220), (.4, 70), (d - .15, 14)), 230, (0, 0), (.4, -12), (d - .15, -46))
    return space(stack((0, 0, fall(1, 1.2, 18)), (0, -9, snap(5, (260, 0), (1200, -3), (4200, -12))), (.13, -8, after), (.3, -13, rubble(1., 12, (500, 3000), (0, .5)))), ((39, -16), (88, -19)), .7, -18, ((120, 0), (500, -4), (1800, -14)), pad=.1)


def ganesha_sweep(i, v):
    """The trunk is drawn back for .7 s, creaking, and then it goes over the ground."""
    d, go = 1.1, .68
    back = grind(d, hz(d, (0, 40), (go, 150), (go + .02, 8), (d, 8)), 260, (0, -18), (.4, -5), (go - .03, 0), (go + .03, -30), (d, -60))
    speed = hz(d, (0, .3), (go - .08, .32), (go + .1, 1.7), (go + .22, 1.2), (d, .4))
    air = flange(rush(speed, (130, 0), (480, -3), (1500, -12), (4000, -24)), line(d, (0, 3.2), (go, 2.6), (go + .15, .7), (d, 2.4))) * lev(d, (0, -40), (go - .12, -26), (go + .08, 0), (go + .2, -7), (d, -58))
    scrape = grind(d - go, hz(d - go, (0, 500), (.2, 300), (d - go, 20)), 420, (0, -12), (.08, 0), (.24, -8), (d - go, -50))
    return stack((0, -7, back), (0, 0, air), (go, -6, scrape), (go + .06, -14, rubble(.34, 6, (900, 3400), (0, .16))))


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
    """The peak. The world drops away under one breath, and a light that has no kindness in it hangs over everything."""
    d = 2.7
    low, high = boom(1.3, 74, 29, 1.1, .12, 2.4, .16)
    chord = sum(tone(np.full(round(SR * d), f) * wander(d, 1.6, .006), 1, .45, .3, .12, .08) * g for f, g in ((58.3, 1), (61.8, .8), (87.6, .55), (123.4, .35)))
    chord = filt(drive(chord, 1.6), ("pk", 420, 1.2, 5), ("lp", 2100, .7)) * lev(d, (0, -24), (.1, -2), (.4, 0), (1.3, -6), (2.2, -22), (d, -58))
    light = sum(np.sin(phase(np.full(round(SR * d), f) * wander(d, 2.5, .003))) * g for f, g in ((1174, 1), (1243, .8), (1760, .45), (1866, .4), (2637, .22))) * lev(d, (0, -30), (.05, 0), (.5, -7), (1.5, -20), (d, -60))
    breath = vowel(hiss(d, (150, 0), (700, -4), (3000, -14)), 12, (0, 300, 800, 1900), (.2, 700, 1500, 2900), (1, 220, 600, 1500), top=5200, low=130) * lev(d, (0, -18), (.12, 0), (.5, -6), (1.6, -24), (d, -60))
    return space(stack((0, 0, low), (0, -7, high), (0, -3, chord), (0, -13, light), (0, -7, breath), (0, -8, fracture(.3, 1500, .02, 5200))), ((53, -16), (119, -19)), 1.2, -15, pad=.2)


def ganesha_slam(i, v):
    """A palm the size of a door comes down flat."""
    d = .8
    clap = snap(7, (180, 0), (800, -2), (2600, -10))
    return stack((0, 0, fall(.76, .7, 9)), (0, -4, clap), (0, -9, joints(.3, (.01, 4, .02, .035, 0))), (.12, -14, rubble(d - .13, 6, (700, 3000), (0, .3))))


def ganesha_seal(i, v):
    """The hand springs open, and what it held shut gets out."""
    d = 1.3
    out = tone(hz(d, (0, 196), (.3, 392), (d, 415)) * wander(d, 6, .01), 1, .3, .16) * lev(d, (0, -22), (.06, 0), (.4, -9), (d, -56))
    bright = glass(d, 830, 5.5) * lev(d, (0, 0), (.5, -8), (d, -40))
    return space(stack((0, 0, fracture(.3, 1700, .022, 5600)), (0, -3, thud(.24, 210, 72, .2)), (.01, -8, out), (.01, -11, bright), (.05, -9, rubble(.8, 12, (900, 4200), (0, .35)))), ((31, -15), (67, -18)), .8, -16, pad=.15)


def ganesha_crumble(i, v):
    """The arms let go one by one from .75 s on, the plinth drops at 2.32 s, the idol splits at 3.3 s, and dust settles."""
    d = 4.5
    arms = place(d, [(.75 + .24 * k, .5 + .06 * k, stack((0, 0, thud(.18, 160 + 9 * k, 60, .12)), (0, -6, fracture(.14, 620 + 40 * k, .014, 2800)), (.03, -11, rubble(.3, 3, (700, 2600), (0, .1))))) for k in range(8)])
    strain = grind(d, hz(d, (0, 30), (1.6, 110), (2.3, 240), (2.34, 20), (3.1, 180), (3.4, 40), (d, 10)), 250, (0, -18), (1.6, -6), (2.28, 0), (2.36, -14), (3.2, -4), (3.7, -20), (d, -58))
    dusty = hiss(d, (300, 0), (1200, -7), (2600, -20)) * lev(d, (0, -60), (2.3, -50), (2.45, -9), (3.3, -14), (3.5, -6), (3.9, -15), (d, -58))
    x = stack((0, -5, arms), (0, -7, strain), (2.32, 0, fall(1.05, 1.2, 14)), (3.05, -5, fracture(.5, 520, .06, 4200)), (3.32, -3, fall(.86, 1., 16)), (0, -14, dusty))
    return filt(x, ("lp", 2700, .6), ("lp", 4600, .7))


# event = (takes, loudness of its loudest 100 ms in dB, blocks it carries[, blocks within which it is at full strength])
SOUNDS = dict(
    ganesha_toll=(1, -13.5, 64, 8), ganesha_step=(3, -19, 20), ganesha_ambient=(2, -18, 20), ganesha_hurt=(2, -14.5, 28), ganesha_death=(1, -12.5, 48, 5), ganesha_rise=(1, -14, 40, 5),
    ganesha_brace=(1, -15, 40, 5), ganesha_charge=(1, -13, 40, 5), ganesha_crash=(1, -11.5, 48, 5), ganesha_sweep=(1, -15, 32, 4), ganesha_rope=(1, -15, 28, 3), ganesha_axe=(1, -13, 32, 3),
    ganesha_eye=(1, -12, 48, 6), ganesha_slam=(1, -13, 40, 4), ganesha_seal=(1, -13.5, 40, 5), ganesha_crumble=(1, -13, 48, 5))
# nothing above 10 kHz in these: they are stored at half the rate
DULL = {f"ganesha_{name}" for name in ("toll", "step", "ambient", "hurt", "death", "rise", "brace", "charge", "crash", "eye", "slam", "crumble", "sweep", "seal", "rope", "axe")}
# What the game plays by itself: event = (sound, volume, lowest and highest pitch)
VOICES = {"ganesha_seal": {"hurt": None, "death": None}, "ganesha": {"ambient": ("ganesha_ambient", .9, .9, 1.06), "hurt": ("ganesha_hurt", 1, .9, 1.08), "death": ("ganesha_death", 1, .96, 1.03), "step": ("ganesha_step", .55, .85, 1.15)}}

"""Sounds of the Slit-Mouthed Woman: narrow heels, long hair, cloth that tears, and tailor's shears. How it works is written in sound_kit.py and make_sounds.py."""
from sound_kit import *  # noqa: F403

STREET = ((200, -10), (900, 0), (3200, -9))  # an empty road at night


def murmur(d, f, shape, *vowels, breath=1.1):
    """A soft voice behind cloth: hardly a tone, mostly air, and no words."""
    x = growl(f * wander(d, 4, .02), breath, .03)
    return filt(vowel(x, 22, *vowels, top=2600, low=190, open=(19, 14, 9)) * shape, ("lp", 3000, .8))


def slide(d, f, shape, width=2.2):
    """Steel along steel: a thin scrape whose pitch follows the opening of the blades."""
    grit = hiss(d, (1500, -14), (3500, 0), (8000, -5)) * (1 + .5 * flutter(np.full(round(SR * d), 90.), .8))
    return morph(grit, lambda u: (("pk", np.interp(u, np.linspace(0, 1, len(f)), f), width * 3, 20), ("pk", np.interp(u, np.linspace(0, 1, len(f)), f) * 1.93, width * 4, 14), ("hp", 900, .7)), 20) * shape


def slit_woman_heel(i, v):
    """A narrow heel on stone: a hard, dry click, then the sole."""
    d, f = .13, (1720, 1880, 1610)[i] * v
    tap = ring(d, (f, 0, .03), (f * 1.83, -4, .02), (f * 2.9, -8, .012), (430 * v, -5, .045))
    sole = filt(hiss(.05, (300, 0), (1400, -4), (4000, -14)) * decay(.05, 90), ("lp", 3000, .7))
    x = stack((0, 0, snap(.9, (900, -3), (2600, 0), (7000, -6))), (0, -1, tap), (0, -7, thud(.07, 210, 110, .05)), ((.034, .03, .04)[i], -13, sole))
    return space(x, ((29, -17), (53, -21)), .22, -19, STREET, pad=.1)


def slit_woman_hush(i, v):
    """The night holds its breath, and somebody is standing there."""
    d = 1.9
    air = rush(np.interp(T(d), (0, .9, d), (.55, 1.05, .5)), (160, -6), (420, 0), (1100, -9), (4000, -26)) * lev(d, (0, -50), (.75, -4), (.95, 0), (1.3, -14), (d, -60))
    breath = murmur(d, hz(d, (0, 196), (1.1, 208), (d, 184)), lev(d, (0, -60), (.8, -42), (1.15, -8), (1.4, -12), (d, -60)), (0, 330, 820, 2300), (1, 420, 1050, 2500), breath=2.4)
    comb = joints(d, (1.02, 3, .09, .07, -4))
    return space(stack((0, 0, air), (0, -7, breath), (0, -14, comb)), ((41, -17),), .5, -17, STREET, pad=.2)


def slit_woman_ambient(i, v):
    """She hums to herself, or a strand of wet hair slides over the coat."""
    d = (1.5, 1.2)[i]
    if i:
        wet = rush(line(d, (0, .7), (.5, 1.2), (d, .6)), (700, -12), (1900, 0), (4800, -10)) * lev(d, (0, -50), (.3, -6), (.5, 0), (.8, -12), (d, -60))
        return space(stack((0, 0, wet), (.2, -10, bubbles(.7, 9, ((0, 700), (.7, 900)), ((0, 1500), (.7, 1900))))), ((23, -19),), .25, -20, STREET, pad=.1)
    f = hz(d, (0, 247), (.3, 262), (.55, 233), (.95, 220), (d, 208))
    return space(murmur(d, f, lev(d, (0, -40), (.15, -3), (.5, 0), (.6, -8), (.8, -2), (1.15, -14), (d, -60)), (0, 300, 760, 2100), (1, 280, 700, 2000), breath=.7), ((37, -15),), .45, -16, STREET, pad=.2)


def slit_woman_ask(i, v):
    """The melody of a question, through cloth. The words are in the pop-up."""
    d = 1.15
    f = hz(d, (0, 205), (.2, 226), (.45, 212), (.7, 232), (d - .12, 322), (d, 310))
    e = lev(d, (0, -40), (.06, -4), (.2, -1), (.27, -16), (.34, -3), (.52, -2), (.6, -15), (.68, -2), (d - .15, 0), (d, -48))
    voice = murmur(d, f, e, (0, 620, 1250, 2500), (.25, 520, 1500, 2600), (.45, 400, 1750, 2700), (.7, 430, 1500, 2500), (1, 330, 2050, 2900), breath=.9)
    return space(voice, ((27, -16), (49, -20)), .4, -17, STREET, pad=.2)


def slit_woman_hum(i, v):
    """Hm? She has never been told that before."""
    d = 1.25
    f = hz(d, (0, 214), (.18, 208), (.42, 262), (.5, 262), (.7, 200), (.95, 238), (d, 246))
    e = lev(d, (0, -30), (.05, -2), (.4, 0), (.5, -30), (.62, -4), (.95, -2), (d, -55))
    return space(murmur(d, f, e, (0, 280, 900, 2200), (.4, 300, 820, 2200), (1, 270, 760, 2100), breath=.5), ((31, -16),), .4, -18, STREET, pad=.15)


def slit_woman_unmask(i, v):
    """A thread gives, one strip of bandage tears and then the next, and something wet opens."""
    d = 1.3
    threads = joints(d, (.4, 4, .05, .02, -2))
    rip = lambda long, fast: tearing(long, line(long, (0, 260), (long * .8, 900 * fast), (long, 300)), (0, 26), (long, 60 * fast)) * lev(long, (0, -16), (long * .3, -4), (long * .8, 0), (long, -34))
    pull = rush(line(d, (0, .8), (.55, .9), (.85, 1.7), (d, 1)), (900, -10), (2600, 0), (7000, -8)) * lev(d, (0, -46), (.4, -24), (.5, -10), (.66, -24), (.78, -8), (.95, -24), (d, -60))
    lips = bubbles(.45, 34, ((0, 420), (.45, 700)), ((0, 1200), (.45, 2400)), (1.6, 2.8)) * lev(.45, (0, -12), (.12, 0), (.45, -34))
    sigh = murmur(.5, hz(.5, (0, 238), (.5, 176)), lev(.5, (0, -34), (.12, 0), (.5, -50)), (0, 700, 1300, 2500), (1, 520, 1000, 2300), breath=2)
    return space(stack((0, -12, pull), (0, -9, threads), (.45, -2, rip(.19, 1)), (.77, 0, rip(.13, 1.4)), (.87, -4, lips), (.86, -7, sigh)), ((24, -18),), .3, -18, STREET, pad=.15)


def slit_woman_sweet(i, v):
    """Paper rustles, and two pleased little notes."""
    d = 1.25
    paper = crackle(.55, 260 * hann(.55) + 20, 2600, 6200) * lev(.55, (0, -14), (.2, 0), (.55, -26))
    notes = murmur(.62, hz(.62, (0, 262), (.2, 294), (.26, 294), (.32, 349), (.62, 340)), lev(.62, (0, -30), (.04, 0), (.2, -3), (.25, -24), (.31, -1), (.45, -4), (.62, -50)), (0, 320, 900, 2300), (1, 300, 840, 2300), breath=.45)
    return space(stack((0, -4, paper), (.55, 0, notes), (.92, -11, paper[:round(.3 * SR)])), ((26, -17),), .35, -18, STREET, pad=.1)


def slit_woman_crack(i, v):
    """A neck that should not bend that way."""
    d = .42
    x = stack((0, 0, fracture(.12, 1250, .013, 4600)), (0, -3, thud(.12, 330, 130, .08)), (.045, -3, joints(d - .05, (0, 7, .018, .045, 0))), (.1, -6, fracture(.1, 1900, .008, 3600)))
    return space(x, ((21, -15), (38, -19)), .3, -17, STREET, pad=.15)


def slit_woman_scream(i, v):
    """Two voices from one throat, a third apart, and much too long."""
    d = 1.35
    shape = lev(d, (0, -26), (.05, -4), (.16, 0), (.85, -1), (1.08, -12), (d, -58))
    f = hz(d, (0, 420), (.09, 880), (.3, 1010), (.8, 940), (1.05, 560), (d, 300)) * (1 + .035 * np.sin(phase(hz(d, (0, 24), (d, 37)))))
    high = vowel(growl(f, 1.3, .07), 18, (0, 900, 1700, 3000), (.2, 1150, 2300, 3700), (1, 700, 1500, 2700), top=7000, low=380)
    low = vowel(growl(f * .397, 1.6, .16), 18, (0, 700, 1300, 2600), (.3, 1000, 1900, 3100), (1, 520, 1200, 2500), top=5200, low=240)
    air = rush(np.interp(T(d), (0, .15, .9, d), (.8, 1.7, 1.5, .7)), (1200, -8), (3400, 0), (8500, -6))
    x = drive(stack((0, 0, high * shape), (0, -3, low * shape), (0, -14, air * shape)), 2.1)
    return space(x, ((33, -13), (71, -17)), .7, -14, ((300, -8), (1500, 0), (4500, -8)), pad=.35)


def slit_woman_open(i, v):
    """The blades part: rust, then a rising edge of steel. This one means: move."""
    d = .42
    f = [900, 1500, 2300, 3100]
    e = lev(d, (0, -10), (.03, 0), (.12, -5), (.28, -2), (.33, -8), (d, -56))
    creak = shocks(d, np.sort(rng.uniform(0, .16, 11)), rng.uniform(.0002, .0008, 11), heavy(11, .5))
    return stack((0, 0, slide(d, f, e)), (0, -5, filt(creak, ("pk", 760, 4, 16), ("pk", 1650, 5, 12), ("lp", 5000, .7))), (.27, -8, steel(3080, .13, 1.6)))


def slit_woman_snip(i, v):
    """And shut."""
    d, f = .34, (2350, 2520)[i]
    close = slide(.05, [3200, 1500], lev(.05, (0, -14), (.04, 0), (.05, -20)))
    x = stack((0, -3, close), (.04, 0, snap(1.3, (700, -4), (2800, 0), (9000, -5), k=4)), (.04, -2, steel(f, .26, 2.2)), (.041, -3, thud(.09, 420, 170, .06)), (.052, -8, steel(f * 1.31, .2, 1.3)))
    return space(x, ((18, -17),), .2, -21, STREET, pad=.06)


def slit_woman_apart(i, v):
    """Wet hair, all at once in every direction."""
    d = .52
    whip = rush(line(d, (0, .6), (.16, 2.2), (.3, 2.6), (d, .8)), (300, -8), (1100, 0), (3600, -4), (8000, -14)) * lev(d, (0, -30), (.14, -6), (.2, 0), (.32, -10), (d, -58))
    drops = bubbles(d, line(d, (0, 4), (.2, 46), (d, 6)), ((0, 600), (d, 900)), ((0, 1700), (d, 2600)))
    return stack((0, 0, flange(whip, line(d, (0, 1.2), (d, 5)), .5)), (0, -9, drops), (.16, -8, thud(.12, 190, 90, .09)))


def slit_woman_throw(i, v):
    """Out of the hand: a heavy wheel begins to turn."""
    d = .5
    beat = .5 + .5 * np.sin(phase(hz(d, (0, 9), (.2, 17), (d, 14)))) ** 3
    wheel = rush(line(d, (0, .7), (.12, 1.9), (d, 1.2)), (350, -4), (900, 0), (2800, -5), (7500, -12)) * beat * lev(d, (0, -20), (.06, 0), (.25, -5), (d, -46))
    return stack((0, 0, wheel), (0, -9, steel(2600, .3, 2.4)))


def slit_woman_whirl(i, v):
    """The wheel passing by, a quarter of a second of it."""
    d = .28
    beat = .4 + .6 * np.abs(np.sin(phase(np.full(round(SR * d), 7.2)))) ** 2
    return stack((0, 0, rush(np.full(round(SR * d), 1.35), (500, -6), (1300, 0), (3600, -6), (8000, -14)) * beat * hann(d) ** .5), (0, -15, steel(1900, d, 3) * hann(d)))


def slit_woman_stick(i, v):
    """Tips first, and still ringing."""
    d = .55
    quiver = steel(1450, d, 5) * (.55 + .45 * np.sin(phase(hz(d, (0, 24), (d, 13)))))
    return stack((0, 0, thud(.16, 300, 95, .12)), (0, -2, fracture(.12, 900, .014, 3400)), (.004, -6, quiver), (.03, -12, rubble(.4, 5, (900, 3200), (0, .1))))


def slit_woman_catch(i, v):
    """They slap back into her palm."""
    d = .3
    return stack((0, 0, filt(snap(2.2, (300, 0), (900, 0), (3000, -10), k=2.5), ("lp", 4200, .7))), (0, -4, thud(.1, 260, 130, .07)), (.006, -7, steel(2250, .28, 2.2)))


def slit_woman_cut(i, v):
    """The air itself is cut, all the way down the lane."""
    d = .46
    thin = rush(line(d, (0, 2.6), (.1, 3), (d, 1.1)), (1800, -8), (4200, 0), (9000, -4)) * lev(d, (0, -8), (.012, 0), (.08, -5), (.25, -18), (d, -60))
    body = rush(line(d, (0, 1.8), (.12, 1.4), (d, .7)), (260, 0), (800, -2), (2200, -12)) * lev(d, (0, -14), (.02, 0), (.12, -9), (d, -56))
    return space(stack((0, 0, thin), (0, -4, body), (0, -4, snap(.8, (1500, -3), (5000, 0), (11000, -4))), (.004, -9, steel(2900, .3, 2.6))), ((36, -16),), .35, -19, STREET, pad=.1)


def slit_woman_drop(i, v):
    """The shears fall flat on the road and hop once."""
    d = .75
    hit = lambda f, g: stack((0, 0, steel(f, .3, 3)), (0, -3, steel(f * .61, .3, 3)), (0, -2, snap(1, (900, -2), (3000, 0), (8000, -8))), (0, -5, thud(.08, 330, 150, .05)))
    return space(place(d, [(0, 1, hit(1980, 0)), (.17, .5, hit(2240, 0)), (.27, .28, hit(2110, 0)), (.33, .15, hit(2330, 0))]), ((27, -17),), .25, -20, STREET, pad=.08)


def slit_woman_hurt(i, v):
    """A short breath through too many teeth."""
    d = (.4, .36)[i]
    f = hz(d, (0, (330, 370)[i]), (.05, (410, 440)[i]), (d, (210, 240)[i]))
    gasp = vowel(growl(f, 1.9, .1), 10, (0, 820, 1700, 2900), (1, 520, 1300, 2600), top=5600, low=260) * lev(d, (0, -14), (.012, 0), (.1, -4), (.2, -14), (d, -56))
    teeth = filt(hiss(d, (3000, -8), (5200, 0), (9000, -6)) * lev(d, (0, -30), (.05, -4), (.09, 0), (.22, -16), (d, -60)), ("hp", 2200, .7))
    return stack((0, 0, drive(gasp, 1.6)), (0, -9, teeth))


def slit_woman_fade(i, v):
    """A sigh, and a long rustle of hair that ends nowhere."""
    d = 1.35
    sigh = murmur(d, hz(d, (0, 226), (.3, 214), (1.1, 170), (d, 160)), lev(d, (0, -36), (.14, 0), (.4, -6), (.9, -24), (d, -62)), (0, 600, 1200, 2400), (1, 360, 860, 2200), breath=2.6)
    hair = rush(line(d, (0, .7), (.6, 1.5), (d, 2)), (700, -8), (2400, 0), (7000, -10)) * lev(d, (0, -48), (.45, -8), (.7, -2), (1, -14), (d, -62))
    return space(stack((0, 0, sigh), (0, -6, hair)), ((41, -17),), .6, -15, STREET, pad=.25)


def slit_woman_death(i, v):
    """The scream runs out of breath; hair falls, and then a wet coat."""
    d = 1.35
    f = hz(d, (0, 760), (.1, 930), (.4, 520), (.8, 210), (d, 90)) * (1 + .05 * np.sin(phase(hz(d, (0, 31), (d, 11)))))
    cry = vowel(growl(f, 1.7, .14), 16, (0, 950, 1900, 3200), (1, 420, 1000, 2100), top=5600, low=250) * lev(d, (0, -10), (.02, 0), (.25, -3), (.55, -14), (.95, -34), (d, -62))
    hair = rush(line(.6, (0, 1.6), (.25, 2), (.6, .7)), (500, -4), (1800, 0), (5600, -10)) * lev(.6, (0, -26), (.16, 0), (.6, -44))
    coat = stack((0, 0, thud(.22, 150, 60, .17)), (0, -4, filt(hiss(.2, (300, 0), (1200, -4), (3500, -14)) * decay(.2, 24), ("lp", 3200, .7))))
    return space(stack((0, 0, drive(cry, 1.7)), (.3, -6, hair), (.62, -4, coat)), ((35, -16),), .45, -17, STREET, pad=.2)


# event = (takes, loudness of its loudest 100 ms in dB, blocks it carries[, blocks within which it is at full strength])
SOUNDS = dict(
    slit_woman_heel=(3, -19, 26), slit_woman_hush=(1, -21, 28), slit_woman_ambient=(2, -23, 16), slit_woman_ask=(1, -18, 16), slit_woman_hum=(1, -19, 16),
    slit_woman_unmask=(1, -18, 20), slit_woman_sweet=(1, -19, 16), slit_woman_crack=(1, -13.5, 26), slit_woman_scream=(1, -11.5, 40, 4), slit_woman_open=(1, -15, 24),
    slit_woman_snip=(2, -12.5, 26), slit_woman_apart=(1, -15.5, 22), slit_woman_throw=(1, -14.5, 26), slit_woman_whirl=(1, -18, 22), slit_woman_stick=(1, -13.5, 26),
    slit_woman_catch=(1, -15, 22), slit_woman_cut=(1, -12.5, 32, 3), slit_woman_drop=(1, -14.5, 24), slit_woman_hurt=(2, -14.5, 24), slit_woman_fade=(1, -19, 20), slit_woman_death=(1, -13.5, 28))
DULL = {"slit_woman_hush", "slit_woman_ambient", "slit_woman_ask", "slit_woman_hum", "slit_woman_fade", "slit_woman_sweet", "slit_woman_unmask"}  # nothing above 10 kHz in these: they are stored at half the rate
# What the game plays by itself: event = (sound, volume, lowest and highest pitch). Her steps are not here: the script clicks them by the way she covers.
VOICES = {"slit_woman": {"ambient": ("slit_woman_ambient", .6, .94, 1.06), "hurt": ("slit_woman_hurt", .85, .93, 1.08), "death": ("slit_woman_death", 1, .95, 1.04)}}

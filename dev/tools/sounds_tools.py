"""Sounds of the three cursed tools: garden shears, a key that fits no door, a tusk with a will of its own. How it works is written in sound_kit.py and make_sounds.py."""
from sound_kit import *  # noqa: F403

NEAR = dict(taps=((11, -20), (19, -24)), t60=.22, wet=-21)


def blades(f, d=.13):
    """Rusty edges along each other: faster and brighter towards the points."""
    grain = unit(filt(rush(line(d, (0, .6), (d, 1.55)), (900, -9), (2600, 0), (6400, -6)), ("pk", 3000 * f, 3, 8), ("pk", 5200 * f, 4, 4)))
    return grain * (1 + .5 * unit(crackle(d, 700, 1800, 5200))) * lev(d, (0, -28), (.6 * d, -5), (.95 * d, 0), (d, -14))


def tools_snip(i, v):
    """They run shut and meet. The handles knock, the long edges go on ringing for a moment."""
    f = (1, 1.08)[i]
    meet = stack((0, 0, snap(2.2, (700, -5), (2100, 0), (5200, -4))), (0, -2, ring(.14, (590 * f, 0, .08), (1430 * f, -3, .06), (2710 * f, -7, .045))), (0, -7, steel(2050 * f, .34, 1.3)), (0, -6, thud(.14, 260, 120, .08)))
    return space(stack((0, -4, blades(f)), (.12, 0, meet), (.15, -17, crackle(.22, 130, 1500, 4600) * lev(.22, (0, 0), (.22, -40)))), **NEAR)


def tools_nick(i, v):
    """One edge, quick and small, and the cloth it went through."""
    f = (1, 1.12)[i]
    return space(stack((0, 0, blades(1.15 * f, .06)), (.045, -3, snap(1.6, (1200, -3), (3400, 0))), (.045, -9, steel(2700 * f, .2, .8)), (.05, -7, filt(hiss(.12, (400, -4), (1100, 0), (3000, -10)), ("pk", 900, 2, 6)) * lev(.12, (0, 0), (.12, -46)))), **NEAR)


def tools_lock(i, v):
    """The key goes round, three pins give way, and something much heavier than a lock falls shut."""
    pin = lambda f: stack((0, 0, snap(1.2, (1500, 0), (4200, -4))), (0, -5, ring(.05, (f, 0, .03), (f * 2.3, -6, .02))))
    shut = stack((0, 0, snap(3., (420, -3), (1500, 0), (4000, -5))), (0, -1, ring(.4, (318, 0, .24), (742, -3, .19), (1310, -5, .14), (2240, -9, .1))), (0, -2, thud(.32, 190, 64, .2)))
    chain = stack(*((t, g, ring(.07, (f, 0, .05), (f * 1.62, -4, .035), (f * 2.7, -8, .02))) for t, g, f in ((0, 0, 1880), (.035, -3, 2230), (.08, -5, 1690), (.14, -9, 2040), (.21, -13, 1810))))
    return space(stack((0, -10, pin(1320)), (.045, -9, pin(1480)), (.09, -8, pin(1660)), (.15, 0, shut), (.17, -9, chain)), taps=((17, -17), (31, -21)), t60=.34, wet=-18)


def tools_unlock(i, v):
    """It lets go again: one click, and links on the ground."""
    link = lambda f: ring(.08, (f, 0, .06), (f * 1.62, -4, .04), (f * 2.7, -8, .025))
    return space(stack((0, 0, snap(1.6, (900, -2), (2800, 0))), (0, -3, ring(.12, (870, 0, .07), (1960, -4, .05))), (.09, -5, link(2090)), (.17, -8, link(1760)), (.22, -11, link(2310)), (.31, -15, link(1930))), **NEAR)


def tools_ram(i, v):
    """All the weight behind one shoulder: a breath, the air, three heavy steps."""
    d = .6
    air = unit(rush(line(d, (0, .55), (.12, 1.5), (.45, 1.2), (d, .7)), (170, -3), (520, 0), (1500, -8), (4200, -18))) * lev(d, (0, -30), (.07, -2), (.2, 0), (.45, -8), (d, -50))
    step = lambda f: stack((0, 0, thud(.18, 175 * f, 62, .11)), (0, -9, snap(5, (500, 0), (1700, -5))))
    return space(stack((0, 0, air), (.02, -3, step(1)), (.17, -2, step(.93)), (.32, -4, step(1.05))), **NEAR)


def tools_crash(i, v):
    """Old ivory against something that would not move aside."""
    f = (1, .9)[i]
    return space(stack((0, 0, snap(4, (350, -2), (1300, 0), (3600, -6))), (0, 0, thud(.36, 205 * f, 60, .22)), (0, -3, ring(.26, (430 * f, 0, .13), (965 * f, -2, .1), (1740 * f, -6, .07))), (.004, -7, fracture(.34, 1500 * f, .16, 3800)),
                       (.08, -15, rubble(.5, 6, (900, 3000), (0, .24)))), taps=((21, -17), (38, -21)), t60=.36, wet=-18)


def tools_left(i, v):
    """The air goes in where the curse was. Then something small and heavy falls to the ground, and hums."""
    d = .62
    breath = unit(filt(hiss(d, (260, -5), (700, 0), (1900, -5), (5200, -16)), ("pk", 640, 4, 9), ("pk", 960, 5, 6))) * lev(d, (0, -48), (.3, -13), (.56, 0), (d, -34))
    drop = lambda f, long: stack((0, 0, snap(1.8, (900, -2), (2600, 0))), (0, -1, ring(1.3 * long, (392 * f, 0, .9 * long), (588 * f, -4, .75 * long), (1049 * f, -8, .5 * long), (1668 * f, -13, .3 * long))), (0, -4, thud(.12, 240, 110, .07)))
    hum = (tone(hz(1.3, (0, 784), (1.3, 780)), 1) + .4 * tone(hz(1.3, (0, 1181), (1.3, 1174)), 1)) * lev(1.3, (0, -40), (.2, 0), (.6, -6), (1.3, -60))
    return space(stack((0, -6, breath), (.6, 0, drop(1, 1)), (.79, -8, drop(1.02, .4)), (.9, -14, drop(.99, .3)), (.62, -13, hum)), taps=((29, -16), (53, -20), (83, -25)), t60=.9, wet=-16)


# event = (takes, loudness of its loudest 100 ms in dB, blocks it carries[, blocks within which it is at full strength])
SOUNDS = dict(tools_snip=(2, -14, 20), tools_nick=(2, -18, 16), tools_lock=(1, -12.5, 24), tools_unlock=(1, -18, 16), tools_ram=(1, -15, 24), tools_crash=(2, -11.5, 28, 3), tools_left=(1, -14, 28, 4))
DULL = {"tools_ram", "tools_left"}  # nothing above 10 kHz in these: they are stored at half the rate
VOICES = {}

"""Sounds of the Lurker: a heap of stone that breathes. How it works is written in sound_kit.py and make_sounds.py."""
from sound_kit import *  # noqa: F403

def breath(d, shape, wet, *vowels):
    """Air dragged through a wet throat."""
    rattle = growl(np.full(round(SR * d), 27.) * wander(d, 5, .25), 1.5, .25)
    x = unit(hiss(d, (180, -10), (500, 0), (2500, -4), (7000, -18))) + wet * unit(rattle)
    return vowel(x, 14, *vowels, top=4600, low=170, open=(20, 19, 13)) * shape


def lurker_ambient(i, v):
    d = (1.75, 1.95, 1.6)[i]
    if i == 0:      # breathes out, then the joints settle
        e = lev(d, (0, -40), (.18, -9), (.45, 0), (.8, -8), (1.15, -30), (d, -64))
        x, c = breath(d, e, .8, (0, 430, 1050, 2300), (.35, 560, 1250, 2450), (1, 360, 820, 2100)), joints(d, (.98, 5, .1, .052, 0), (1.45, 3, .045, .07, -5))
    elif i == 1:    # in, a catch, out
        e = np.maximum(lev(d, (0, -44), (.25, -12), (.6, -3), (.68, -30), (d, -64)), lev(d, (0, -64), (.8, -40), (1.0, -5), (1.2, 0), (1.55, -13), (d, -60)))
        x, c = breath(d, e, 1, (0, 380, 1300, 2700), (.33, 480, 1500, 2800), (.5, 520, 1100, 2400), (1, 330, 760, 2000)), joints(d, (.36, 3, .08, .06, -6), (.69, 4, .034, .05, 0))
    else:           # a slow shiver through every joint, and a short breath over it
        e = lev(d, (0, -50), (.45, -20), (.75, -2), (.95, 0), (1.25, -16), (d, -64))
        x, c = breath(d, e, .7, (0, 400, 950, 2200), (.55, 600, 1150, 2500), (1, 380, 900, 2100)), joints(d, (.05, 8, .115, .038, -2), (1.15, 4, .06, .1, -7))
    drip = bubbles(d, 5, ((0, 380), (d, 380)), ((0, 1000), (d, 1000)), (1.3, 1.9)) * np.minimum(1, e * 3)
    return space(stack((0, 0, x), (0, -3, c), (0, -11, drip)), ((17, -18), (31, -21)), .3, -21, ((200, 0), (900, -4), (2600, -14)), pad=.05)


def lurker_burst(i, v):
    """The heap breaks open, and what was inside is already screaming."""
    d = 1.
    shell = stack((0, 0, fracture(.3, 1350, .022, 5600)), (.001, -1, thud(.3, 260, 74, .24, 3)), (0, -2, snap(2.5, (350, -2), (1500, 0), (5000, -3), (11000, -10), k=4)),
                  (.052, -5, fracture(.2, 2100, .013, 4200)), (.095, -7, fracture(.2, 980, .016, 3600)))
    f = hz(d, (0, 62), (.12, 74), (.42, 158), (.6, 172), (d, 96)) * (1 + .05 * np.sin(phase(np.full(round(SR * d), 27.))))
    rasp = vowel(growl(f, 1.5, .16), 16, (0, 480, 1150, 2500), (.45, 1000, 2150, 3500), (1, 560, 1300, 2700), top=6500)
    rasp = drive(rasp * lev(d, (0, -30), (.05, -16), (.2, -5), (.4, 0), (.55, -2), (.75, -14), (d, -58)), 1.8)
    bits = rubble(.85, 15, (650, 3400), (0, .3)) * lev(.85, (0, 0), (.4, -6), (.85, -30))
    return stack((0, 0, shell), (0, -3, rasp), (.05, -8, bits), (.02, -13, joints(.8, (.1, 6, .05, .035, 0))))


def lurker_hurt(i, v):
    d = (.4, .36)[i]
    f = hz(d, (0, (205, 240)[i]), (.05, (232, 262)[i]), (d, (96, 118)[i])) * (1 + .07 * np.sin(phase(np.full(round(SR * d), 33.))))
    bark = vowel(growl(f, 1.2, .14), 10, (0, 820, 1850, 3100), (1, 490, 1150, 2600))
    bark = drive(bark * lev(d, (0, -12), (.012, 0), (.09, -2), (.2, -12), (d, -56)), 1.8)
    return stack((0, 0, bark), (0, -5, fracture(.09, (1700, 2200)[i], .007, 3800)), (.03, -13, rubble(d - .03, 4, (1200, 3800), (0, .06))), (.02, -14, joints(d - .02, (.06, 3, .04, .05, 0))))


def lurker_attack(i, v):
    """Stone jaws shut, and a short grunt behind them."""
    d = .3
    f = hz(d, (0, 118), (.04, 142), (d, 66)) * (1 + .09 * np.sin(phase(np.full(round(SR * d), 29.))))
    grunt = vowel(growl(f, 1.5, .18), 8, (0, 640, 1350, 2700), (1, 390, 900, 2200), top=5000)
    grunt = drive(grunt * lev(d, (0, -20), (.03, 0), (.1, -4), (.2, -18), (d, -56)), 1.8)
    return stack((0, -1, fracture(.07, 1500, .005, 3000)), (0, -4, thud(.1, 240, 120, .07)), (.012, 0, grunt), (.05, -12, rubble(.24, 3, (1300, 3600), (0, .05))))


def lurker_reach(i, v):
    """The claw is drawn back: dry joints creak ever faster, a breath goes in, and then it stops. The strike is `lurker_attack`."""
    d, end = .33, .29
    slips = np.cumsum(hz(d, (0, (26, 31)[i]), (.2, 62), (end, 96), (d, 96)) * wander(d, 25, .25)) / SR
    m = np.r_[0, np.flatnonzero(np.diff(np.floor(slips)) > 0)] / SR
    creak = shocks(d, m, rng.uniform(.0002, .0007, len(m)), heavy(len(m), .45))
    f = (1, 1.13)[i]
    creak = morph(creak, lambda u: (("pk", 430 * f * 1.4 ** u, 5, 20), ("pk", 1010 * f * 1.32 ** u, 6, 19), ("pk", 2150 * f * 1.25 ** u, 6, 14), ("hp", 230, .7), ("lp", 5200, .7)), 8)
    tight = lev(d, (0, -9), (.05, -11), (.2, -4), (end - .02, 0), (end + .012, -24), (d, -58))
    air = breath(d, lev(d, (0, -40), (.08, -15), (end - .03, 0), (end + .01, -26), (d, -60)), .5, (0, 380, 900, 2200), (1, 640, 1450, 2800))
    return stack((0, 0, creak * tight), (0, -9, air), (0, -4, joints(d, *(((.004, 2, .055, .05, -2), (.15, 3, .045, .03, 0)), ((.004, 1, .05, .05, -1), (.09, 4, .055, .032, 0)))[i])))


def lurker_death(i, v):
    """The cry breaks up into single pulses, and what is left is a heap of stone again."""
    d = 1.45
    f = hz(d, (0, 215), (.08, 236), (.45, 120), (.9, 44), (d, 21)) * (1 + .08 * np.sin(phase(hz(d, (0, 30), (d, 9)))))
    cry = vowel(growl(f, 1.4, .2), 16, (0, 900, 1950, 3100), (1, 380, 880, 1860), low=200, top=4500)
    cry = drive(cry * lev(d, (0, -10), (.015, 0), (.2, -2), (.5, -9), (.9, -20), (1.2, -34), (d, -62)), 1.7)
    fall = stack((0, 0, rubble(.95, 20, (520, 3000), (0, .5))), (0, -3, thud(.25, 180, 70, .2)), (.12, -6, fracture(.2, 900, .02, 3000)), (.24, -7, thud(.2, 150, 62, .18)))
    air = breath(.8, lev(.8, (0, -40), (.15, -4), (.3, 0), (.8, -60)), .5, (0, 520, 1100, 2300), (1, 300, 700, 1900))
    return stack((0, 0, cry), (.38, -4, fall), (.62, -13, air), (0, -14, joints(d, (.3, 5, .05, .09, 0), (.95, 4, .07, .11, -11))))


# event = (takes, loudness of its loudest 100 ms in dB, blocks it carries[, blocks within which it is at full strength])
SOUNDS = dict(
    lurker_ambient=(3, -17, 16), lurker_burst=(1, -11.5, 32, 3), lurker_reach=(2, -16.5, 16), lurker_attack=(1, -13.5, 24), lurker_hurt=(2, -13.5, 24), lurker_death=(1, -13, 24))
DULL = set()  # nothing above 10 kHz in these: they are stored at half the rate
# What the game plays by itself: event = (sound, volume, lowest and highest pitch)
VOICES = {"lurker": {"ambient": ("lurker_ambient", .6, .85, 1.1), "attack.strong": ("lurker_reach", .8, .95, 1.1), "attack": ("lurker_attack", .9, .9, 1.1),
                     "hurt": ("lurker_hurt", .85, .9, 1.12), "death": ("lurker_death", 1, .92, 1.05)}}

"""Sounds of the Mimic: dry boards, one bad hinge, and a wet throat that finds all of this funny. How it works is written in sound_kit.py and make_sounds.py."""
from sound_kit import *  # noqa: F403


def boards(x, f=1., much=12):
    """Heard through an empty chest: three dull modes of thin wood."""
    return filt(x, ("pk", 210 * f, 3, much), ("pk", 455 * f, 4, much - 2), ("pk", 930 * f, 4.5, much - 4), ("lp", 5200, .6), ("hp", 110, .7))


def knock(f, d=.16, hard=0):
    """Wood on wood."""
    body = ring(d, (f, 0, .1), (f * 1.71, -3, .07), (f * 2.9, -7, .045), (f * 4.6, -12, .025)) * np.minimum(1, T(d) / .0006)
    return stack((0, 0, body), (0, -9 + hard, snap(1.6, (300, 0), (1500, -3), (6000, -12))))


def hinge(d, *slips, rough=.3, high=1.):
    """It sticks and slips, and the faster it slips the higher it sings. slips = (seconds, times per second)"""
    n = np.cumsum(hz(d, *slips) * wander(d, 18, rough)) / SR
    m = np.flatnonzero(np.diff(np.floor(n)) > 0) / SR
    x = shocks(d, m, rng.uniform(.0002, .0008, len(m)), heavy(len(m), .4))
    return morph(x, lambda u: (("pk", 390 * high * 1.3 ** u, 7, 21), ("pk", 880 * high * 1.42 ** u, 9, 21), ("pk", 1730 * high * 1.36 ** u, 9, 17),
                               ("pk", 3050 * high * 1.2 ** u, 7, 10), ("hp", 220, .7), ("lp", 5600, .7)), 10)


def drag(d, e, *slips, high=.8):
    """A chest that is pushed over a stone floor by nobody."""
    grit = hiss(d, (500, -12), (1800, 0), (4200, -3), (7000, -12)) * flutter(hz(d, (0, 40), (d, 70)), .8)
    return stack((0, 0, boards(hinge(d, *slips, rough=.5, high=high)) * e), (0, -8, grit * e))


def ends(x, ms=30):
    """Nothing is cut off."""
    n = round(SR * ms / 1000)
    return x * np.r_[np.ones(len(x) - n), np.linspace(1, 0, n)]


def throat(f, breath, *vowels, top=4600, low=150):
    return vowel(growl(f, breath, .16), 12, *vowels, top=top, low=low)


def mimic_scrape(i, v):
    """One block nearer: it catches, it gives, it is still again."""
    d = .32
    e = lev(d, (0, -30), (.03, -6), (.12, -2), (.2, 0), (.26, -6), (.29, -30), (d, -60))
    rub = drag(d, e, (0, 75), (.1, (150, 180)[i]), (.21, (210, 170)[i]), (.27, 60), (d, 40), high=(.8, .9)[i])
    return stack((0, 0, rub), (.27, -5, knock((170, 150)[i], .1)))


def mimic_creak(i, v):
    """The lid comes up behind your back. It takes its time, and then it stops: turn round."""
    d = .66
    e = lev(d, (0, -10), (.1, -8), (.3, -3), (.55, 0), (.62, -4), (d, -50))
    sing = hinge(d, (0, 14), (.1, 22), (.3, 50), (.5, 92), (.62, 150), (d, 60), rough=.22)
    groan = boards(growl(hz(d, (0, 48), (.5, 71), (d, 60)), .4)) * lev(d, (0, -30), (.3, -6), (.55, 0), (d, -40))
    return space(stack((0, 0, sing * e), (0, -11, groan)), ((19, -17), (34, -21)), .25, -22, pad=.05)


def mimic_jaws(i, v):
    """Lid on box, and between them more teeth than a chest should have."""
    d, f = .24, (168, 186)[i]
    air = hiss(.12, (300, -6), (900, 0), (2600, -10)) * lev(.12, (0, -10), (.02, 0), (.12, -50))
    return stack((0, 0, knock(f, .2, 5)), (0, -3, thud(.14, 260, 96, .11)), (0, -5, snap(2, (700, -2), (2600, 0), (6500, -6))),
                 (.002, -5, joints(d, (.004, 7, .007, .02, 0))), (.03, -13, air))


def mimic_worry(i, v):
    """A dog with a glove."""
    d = .42
    shake = .5 + .5 * np.sin(phase(np.full(round(SR * d), 10.5)) - 1.2)
    e = lev(d, (0, -20), (.05, -3), (.3, 0), (d, -50)) * (.35 + .65 * shake)
    x = throat(hz(d, (0, 74), (.2, 96), (d, 70)), 1.1, (0, 420, 950, 2300), (.5, 560, 1250, 2500), (1, 380, 850, 2200), low=120)
    return stack((0, 0, drive(x * e, 1.8)), (0, -11, joints(d, (.06, 4, .09, .07, 0))), (0, -13, bubbles(d, 14, ((0, 260), (d, 260)), ((0, 620), (d, 620)))))


def mimic_shriek(i, v):
    """Caught. It is more offended than hurt, and the lid cannot keep still."""
    d = 1.1
    f = hz(d, (0, 300), (.05, 560), (.18, 690), (.32, 600), (.5, 730), (.75, 470), (d, 210)) * (1 + .035 * np.sin(phase(hz(d, (0, 17), (d, 11)))))
    e = lev(d, (0, -16), (.02, -2), (.18, 0), (.3, -4), (.5, -1), (.75, -9), (.95, -24), (d, -60))
    cry = vowel(growl(f, 1.1, .1), 18, (0, 700, 1900, 3200), (.25, 1050, 2300, 3700), (.6, 900, 1700, 3100), (1, 480, 1050, 2500), top=7000)
    under = throat(f * .5, 1.4, (0, 600, 1400, 2700), (.5, 820, 1600, 2900), (1, 420, 950, 2300))
    clatter = place(d, [(t, a, knock(f0)) for t, a, f0 in ((.02, 1, 190), (.11, .55, 214), (.2, .8, 180), (.31, .45, 206), (.41, .6, 172), (.55, .3, 198))])
    return space(stack((0, 0, drive(cry * e, 2)), (0, -7, drive(under * e, 1.8)), (0, -5, clatter)), ((21, -17), (39, -20)), .3, -21, pad=.05)


def mimic_slam(i, v):
    """The lid falls. The box underneath is hollow, and it is not empty."""
    low, high = boom(.4, 128, 62, .28, .03)
    return space(stack((0, 0, knock(130, .28, 6)), (0, -2, low), (0, -5, high), (0, -4, snap(3, (250, 0), (1200, -3), (5000, -10))),
                       (.035, -13, steel(1180)), (.085, -18, steel(1250)), (.06, -11, joints(.3, (0, 4, .05, .07, 0)))), ((14, -15), (27, -19)), .25, -21, pad=.04)


def mimic_rip(i, v):
    """From chin to hem."""
    d = .48
    x = tearing(d, hz(d, (0, 500), (.1, 1400), (.35, 2100), (d, 500)), (0, 14), (d, 34))
    return stack((0, 0, x * lev(d, (0, -20), (.03, -4), (.3, 0), (.4, -8), (d, -60))), (.31, -7, knock(210, .12)))


def mimic_load(i, v):
    """The throat fills, and tightens for as long as the lane on the ground is open. (14 ticks)"""
    d, end = .7, .67
    e = lev(d, (0, -20), (.1, -10), (.4, -4), (end, 0), (end + .015, -40), (d, -60))
    wet = bubbles(d, np.linspace(10, 34, round(SR * d)), ((0, 130), (end, 260)), ((0, 300), (end, 720)), (1.2, 1.7), 1.2)
    strain = hinge(d, (0, 30), (end, 160), (d, 160), rough=.15, high=.65)
    x = throat(hz(d, (0, 52), (end, 104), (d, 104)), 1, (0, 330, 800, 2100), (1, 520, 1500, 2600), low=140)
    return stack((0, 0, wet * e), (0, -4, strain * e), (0, -2, x * e))


def mimic_lash(i, v):
    """A wet whip. The slap is where the tongue runs out of length."""
    d = .32
    air = rush(line(d, (0, .4), (.05, 2.6), (.12, 1.5), (d, .5)), (300, -6), (900, 0), (2600, -3), (6000, -12)) * lev(d, (0, -16), (.045, 0), (.12, -9), (d, -50))
    slap = stack((0, 0, snap(2.2, (500, 0), (2000, -2), (6000, -8))), (0, -4, blub(220, 1.7, 1.6)), (.012, -7, blub(420, 1.5)))
    return stack((0, -1, air), (.085, 0, slap), (.1, -9, bubbles(.2, 40, ((0, 300), (.2, 240)), ((0, 900), (.2, 500)))))


def mimic_slide(i, v):
    """Three boxes change places, three times over, and each time they knock. (32 ticks, like the shell game)"""
    d, beat = 1.6, 1.6 / 3
    e = lev(d, (0, -16), (.2, 0), (.5, -14), (.56, -12), (.75, 0), (1.04, -14), (1.1, -12), (1.3, 0), (1.56, -16), (d, -50))
    rub = drag(d, e, (0, 90), (.2, 240), (.5, 90), (.75, 270), (1.04, 100), (1.3, 300), (1.55, 80), (d, 60), high=.75)
    hits = [(k * beat - .03 + .034 * j, (1, .6, .75)[j], knock((150, 188, 168)[j] * (1, 1.05, .96)[k - 1], .13)) for k in (1, 2, 3) for j in range(3)]
    return stack((0, 0, rub), (0, -3, place(d + .12, hits)))


def mimic_breath(i, v):
    """The real one has to breathe."""
    d = .85
    e = np.maximum(lev(d, (0, -44), (.2, -8), (.32, -4), (.38, -30), (d, -64)), lev(d, (0, -64), (.42, -36), (.55, -3), (.62, 0), (d, -56)))
    air = hiss(d, (180, -10), (500, 0), (2500, -6), (7000, -20)) + .8 * unit(growl(np.full(round(SR * d), 31.) * wander(d, 5, .2), 1.3, .25))
    air = vowel(air, 12, (0, 380, 1250, 2600), (.45, 460, 1450, 2700), (.55, 520, 1050, 2400), (1, 320, 740, 2000), top=4200, low=150)
    return stack((0, 0, boards(air, 1, 6) * e), (0, -14, hinge(d, (0, 9), (.3, 17), (d, 6), high=1.15) * lev(d, (0, -10), (.3, 0), (.6, -6), (d, -40))))


def mimic_crumble(i, v):
    """Old boards, and nothing in them."""
    d = .6
    fall = [(.03 + .3 * k / 7 + rng.uniform(0, .04), rng.uniform(.35, 1) * .92 ** k, knock(rng.uniform(170, 420), .13)) for k in range(8)]
    return stack((0, 0, fracture(.2, 580, .02, 3800)), (0, -1, place(d, fall)), (.02, -10, rubble(.5, 8, (900, 3200), (0, .25))))


CLINK = (2650, 0, .16), (4310, -4, .12), (7100, -9, .07)


def mimic_gulp(i, v):
    """A clink on the teeth, and down it goes."""
    return stack((0, -7, ring(.2, *CLINK)), (0, -9, snap(1.5, (900, 0), (4000, -3))), (.07, 0, blub(320, .5, 2)), (.17, -2, blub(200, .6, 2)),
                 (.2, -11, bubbles(.2, 26, ((0, 180), (.2, 150)), ((0, 420), (.2, 300)))))


def mimic_choke(i, v):
    """The wrong way."""
    d = .36
    f = hz(d, (0, (120, 104)[i]), (.05, (210, 232)[i]), (.16, 120), (d, 80))
    x = throat(f, 1.8, (0, 620, 1500, 2900), (.3, 820, 1350, 2700), (1, 420, 900, 2300), top=5500) * flutter(hz(d, (0, 22), (d, 38)), .9)
    return ends(stack((0, 0, drive(x * lev(d, (0, -30), (.02, 0), (.1, -3), (.2, -12), (d, -55)), 2)), (0, -9, bubbles(d, 30, ((0, 220), (d, 180)), ((0, 640), (d, 420)))),
                      ((.05, .09)[i], -16, ring(.15, *CLINK))))


def mimic_spit(i, v):
    d = .16
    return stack((0, 0, hiss(d, (700, -6), (2400, 0), (6000, -5)) * lev(d, (0, -10), (.008, 0), (.05, -14), (d, -60))), (.004, -1, blub(460, 1.9, 1.3)),
                 (0, -6, snap(1.2, (900, 0), (4000, -4))))


def mimic_ambient(i, v):
    """It is enjoying itself, and tries not to show it."""
    d = (.85, .95, .9)[i]
    beats = (((.03, 1, 150), (.18, .8, 138), (.32, .62, 128), (.45, .4, 112)), ((.03, .7, 190), (.15, 1, 204), (.27, .7, 176), (.5, .85, 150), (.66, .4, 118)),
             ((.38, 1, 122), (.58, .55, 104)))[i]
    puff = lambda f: throat(hz(.13, (0, f * .9), (.03, f * 1.15), (.13, f * .8)), 1.3, (0, 520, 1200, 2600), (1, 400, 900, 2300)) * lev(.13, (0, -24), (.02, 0), (.06, -4), (.13, -50))
    laugh = place(d, [(t, a, puff(f)) for t, a, f in beats])
    lid = hinge(d, (0, 16), (.3, 60), (d, 20), high=1.05) * lev(d, (0, -12), (.25, 0), (.36, -30), (d, -60)) if i == 2 else joints(d, (.08, 5, .14, .15, 0))
    return ends(stack((0, 0, laugh), (0, (-13, -13, -5)[i], lid), (0, -14, bubbles(d, 6, ((0, 260), (d, 260)), ((0, 700), (d, 700))))))


def mimic_wind(i, v):
    """The lid goes up for the bite, with a breath behind it."""
    d, end = .38, .35
    e = lev(d, (0, -14), (.12, -6), (end, 0), (end + .012, -30), (d, -60))
    gasp = vowel(hiss(d, (300, -8), (900, 0), (3000, -5), (6500, -16)), 10, (0, 420, 1000, 2400), (1, 780, 1700, 2900), top=5200)
    return stack((0, 0, hinge(d, (0, 40), (end, 160), (d, 120), rough=.2, high=1.05) * e), (0, -5, gasp * e))


def mimic_hurt(i, v):
    d = .33
    f = hz(d, (0, (330, 380)[i]), (.04, (470, 430)[i]), (d, (190, 215)[i])) * (1 + .04 * np.sin(phase(np.full(round(SR * d), 24.))))
    yelp = vowel(growl(f, 1, .12), 10, (0, 820, 1900, 3200), (1, 500, 1150, 2600)) * lev(d, (0, -12), (.012, 0), (.09, -3), (.2, -14), (d, -56))
    return stack((0, 0, drive(yelp, 1.8)), (0, -3, knock((230, 205)[i], .14, 4)), (.03, -12, joints(d - .03, (.04, 3, .05, .06, 0))))


def mimic_death(i, v):
    """The joke is over: first the cry goes out of it, then the air, and then the lid falls for good."""
    d = 1.4
    f = hz(d, (0, 420), (.08, 560), (.4, 310), (.85, 120), (d, 40)) * (1 + .06 * np.sin(phase(hz(d, (0, 26), (d, 8)))))
    cry = vowel(growl(f, 1.3, .18), 16, (0, 860, 1950, 3200), (1, 380, 880, 1900), low=180, top=5000)
    cry = drive(cry * lev(d, (0, -10), (.015, 0), (.2, -2), (.5, -9), (.85, -20), (1.1, -40), (d, -64)), 1.8)
    lid = place(d, [(.86, 1, knock(150, .2, 5)), (.99, .45, knock(158, .14)), (1.07, .25, knock(162, .12)), (1.12, .12, knock(166, .1))])
    low, _ = boom(.35, 120, 66, .22, .03)
    return stack((0, 0, cry), (0, -1, lid), (.86, -5, low), (.5, -14, hinge(.36, (0, 60), (.36, 18)) * lev(.36, (0, -10), (.1, 0), (.36, -20))), (0, -13, joints(d, (.9, 7, .04, .07, 0))))


def mimic_step(i, v):
    """A heavy box comes down on its edge. The lid claps, and the teeth are late."""
    return stack((0, 0, thud(.13, (178, 164)[i], 74, .09, 1.4)), (0, -4, knock((150, 138)[i], .13, 3)), ((.03, .036)[i], -13, joints(.1, (0, 4, .016, .02, 0))))


def mimic_tock(i, v):
    """A lid that comes down in a hurry and wants nobody to hear it."""
    return stack((0, 0, knock(205, .1, 2)), (.018, -12, knock(232, .07)))


def mimic_flail(i, v):
    """It rocks on its lid, and a wet tongue slaps the floor."""
    slap = stack((0, 0, blub(190, 1.6, 1.4)), (0, -3, snap(2, (400, 0), (1600, -3), (4200, -10))), (.012, -10, bubbles(.12, 34, ((0, 260), (.12, 210)), ((0, 760), (.12, 460)))))
    return stack((0, 0, slap), (.03, -5, knock(158, .12)))


# event = (takes, loudness of its loudest 100 ms in dB, blocks it carries[, blocks within which it is at full strength])
SOUNDS = dict(
    mimic_scrape=(2, -17.5, 20), mimic_creak=(1, -14.5, 24, 3), mimic_jaws=(2, -12.5, 24), mimic_worry=(1, -17, 16), mimic_shriek=(1, -11.5, 32, 3), mimic_slam=(1, -12.5, 28),
    mimic_rip=(1, -14, 20), mimic_load=(1, -14.5, 24, 3), mimic_lash=(1, -12.5, 24), mimic_slide=(1, -14.5, 24), mimic_breath=(1, -20, 14), mimic_crumble=(1, -14, 24),
    mimic_gulp=(1, -15, 16), mimic_choke=(2, -15, 20), mimic_spit=(1, -16, 16), mimic_ambient=(3, -18, 16), mimic_wind=(1, -16, 16), mimic_hurt=(2, -13.5, 24),
    mimic_death=(1, -13, 24), mimic_step=(2, -19, 16), mimic_tock=(1, -20, 14), mimic_flail=(1, -17, 16))
# nothing above 10 kHz in these: they are stored at half the rate
DULL = {"mimic_scrape", "mimic_creak", "mimic_worry", "mimic_load", "mimic_slide", "mimic_breath", "mimic_ambient", "mimic_choke", "mimic_wind", "mimic_step", "mimic_death", "mimic_tock", "mimic_flail"}
# What the game plays by itself: event = (sound, volume, lowest and highest pitch)
VOICES = {"mimic_shell": {"hurt": None, "death": None}, "mimic": {"ambient": ("mimic_ambient", .7, .9, 1.1), "attack.strong": ("mimic_wind", .9, .95, 1.1), "attack": ("mimic_jaws", .9, .9, 1.1),
                    "hurt": ("mimic_hurt", .85, .92, 1.12), "death": ("mimic_death", 1, .95, 1.05), "step": ("mimic_step", .7, .9, 1.1)}}

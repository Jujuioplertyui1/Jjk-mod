"""Sounds of the Flyhead: wings and an overdriven little voice, the hum of a whole ring, and its acid, which is wet. See sound_kit.py and make_sounds.py."""
from sound_kit import *  # noqa: F403


# ================================================================ voice, wings, teeth
def wings(d, f, jitter=.05):
    ph = phase(f * (1 + jitter * np.sin(2 * np.pi * 7 * T(d)) + .6 * jitter * band(noise(d), 1, 25) * 6))
    return soft(np.sin(ph) + .6 * np.sin(2 * ph + .4) + .3 * np.sin(3 * ph), 2.2) * (.7 + .3 * np.sin(2 * np.pi * 23 * T(d)))
def flyhead_ambient(i, v):
    d = .75 + .35 * rng.random()
    voice = soft(sweep(230 * v * (1 + .25 * np.sin(2 * np.pi * (2.2 + rng.random()) * T(d)))) * 2.5, 1.5)
    return room(mix((band(wings(d, 158 * v), 200, 3200) * hann(d) ** .7, 0, .7), (band(voice * noise(d), 500, 1700) * hann(d) ** 2, 0, .8)), .25, .12)
def flyhead_hurt(i, v):
    d = .26
    return mix((band(soft(sweep(glide(d, 760 * v, 390 * v, .6) * (1 + .08 * np.sin(2 * np.pi * 62 * T(d)))) * 3), 350, 4200) * decay(d, 9, .006), 0, .8), (band(wings(d, 210 * v, .12), 300, 3000) * decay(d, 9), 0, .5))
def fly(f, d, *level):
    """The Flyhead's voice, the same one that screams when it is hurt: overdriven, with a wing beat in it."""
    return band(soft(sweep(f * (1 + .07 * np.sin(2 * np.pi * 62 * T(d)))) * 3), 350, 4200) * lev(d, *level)


def flyhead_notice(i, v):
    """It has seen you: two short chirps, each one a question, over a growl. No bubbles in it, those belong to the acid."""
    d = .36
    (a, b, c, e), (t1, l1, t2, l2) = ((470, 720, 590, 1120), (530, 850, 500, 1240))[i], ((.012, .085, .142, .125), (.012, .07, .118, .14))[i]
    chirp = lambda lo, hi, l: fly(hz(l, (0, lo * v), (l * .35, lo * 1.12 * v), (l, hi * v)), l, (0, -34), (.01, -8), (l * .4, -3), (l * .75, 0), (l - .014, -5), (l, -50)) * (.74 + .26 * np.sin(2 * np.pi * 47 * T(l)))
    growl_ = vowel(growl(hz(d, (0, 62 * v), (d, 92 * v)), 1.5, .2), 8, (0, 430, 1150, 2500), (1, 560, 1500, 2800), low=260, top=4200)
    growl_ *= lev(d, (0, -16), (.05, -4), (.2, 0), (.28, -7), (d, -56))
    return stack((t1, -3, chirp(a, b, l1)), (t2, 0, chirp(c, e, l2)), (0, -2, drive(growl_, 1.6)), (0, -15, crackle(d, line(d, (0, 70), (d, 20)), 1500, 3300)))


def flyhead_snarl(i, v):
    """The jaw opens: a rasp that rises with it and stops just before the teeth."""
    d, end = .25, .222
    f = hz(d, (0, (108, 122)[i] * v), (end, (214, 238)[i] * v), (d, 220 * v))
    level = ((0, -24), (.04, -13), (.15, -4), (end - .02, 0), (end + .01, -22), (d, -56))
    rasp = vowel(growl(f, 1.7, .17), 8, (0, 430, 1100, 2600), (1, 980, 2150, 3500), low=280)
    lips = snap(.4, (1200, -4), (3000, 0), (7000, -6))
    return stack((0, 0, drive(rasp * lev(d, *level), 1.7)), (0, -8, fly(2 * f, d, *level)), (0, -15, lips), (.031, -19, lips))


def flyhead_bite(i, v):
    """Teeth that meet one after the other, and something small and wet between them. Dry, close and over at once."""
    d, bone = .15, []
    for k, (ms, a) in enumerate((((0, .8), (2.3, 1), (5.6, .55), (9.5, .3)), ((0, 1), (3.4, .75), (6.1, .5)))[i]):
        f = (1480, 1720)[i] * v * rng.uniform(.88, 1.14)
        tooth = ring(.03, (f, 0, .014), (f * 1.63, -1, .01), (f * 2.71, -3, .007), (f * 4.3, -7, .004)) * np.minimum(1, T(.03) / .00015)
        bone.append((ms / 1000, 20 * np.log10(a), stack((0, 0, tooth), (0, -5, snap(.3, (1800, -5), (5000, 0), (11000, -6))))))
    n = .1
    crunch = fracture(n, (1500, 1800)[i], .011, 2600) * lev(n, (0, -8), (.012, 0), (n, -6))
    wet = rush(hz(n, (0, 1.3), (n, .5)), (420, -8), (1050, 0), (2600, -6), (6000, -20)) * flutter(np.full(round(SR * n), 85.), .7) * lev(n, (0, -16), (.012, 0), (.035, -9), (n, -60))
    return stack((0, 0, stack(*bone)), (.001, -7, thud(.07, 290 * v, 165 * v, .05, 1.8)), (.011, -6, crunch), (.014, -7, wet), (.034, -16, blub(620 * v, 1.7, .7)))


def flyhead_death(i, v):
    d = .75
    return room(mix((band(soft(sweep(glide(d, 620 * v, 120 * v, .8) * (1 + .1 * np.sin(2 * np.pi * 38 * T(d)))) * 3), 200, 3600) * decay(d, 4.5, .008), 0, .8), (band(wings(d, 170, .2), 200, 2600) * decay(d, 5), 0, .6), (moving(noise(d), 1800, 300) * hann(d), .05, .8)), .4, .25)


# ================================================================ the swarm
def drone(f):
    """A wing beat at a changing pitch (one number per sample)."""
    ph = phase(f)
    return soft(np.sin(ph) + .6 * np.sin(2 * ph + .4) + .3 * np.sin(3 * ph), 2.3)


def flyhead_whine(i, v):
    """The sign of a dive: the wings wind up, higher and tighter for 12 ticks, and stop dead just before it drops."""
    d, end = .68, .6
    f = hz(d, (0, 150 * v), (.3, (228, 246)[i] * v), (end, (470, 500)[i] * v), (d, 430 * v)) * wander(d, 18, .02)
    beat = 1 - line(d, (0, .6), (end, .15), (d, .1)) * (.5 + .5 * np.sin(phase(hz(d, (0, 17), (end, 46), (d, 46)))))
    edge = fly(3 * f, d, (0, -34), (.2, -17), (end - .04, 0), (end, -9), (d, -52))
    return stack((0, 0, band(drone(f), 230, 4300) * beat * lev(d, (0, -21), (.08, -10), (.4, -3), (end - .03, 0), (end + .012, -26), (d, -60))), (0, -9, edge))


def flyhead_dive(i, v):
    """It comes down past you: a buzz that falls, and the air it pushes."""
    d = .5
    air = rush(hz(d, (0, .6), (.2, 1.7), (d, .5)), (500, -10), (1600, 0), (4200, -5), (9000, -16)) * lev(d, (0, -28), (.17, 0), (.3, -9), (d, -58))
    return stack((0, 0, band(drone(hz(d, (0, 440 * v), (.16, 530 * v), (.34, 300 * v), (d, 180 * v))), 240, 3900) * lev(d, (0, -12), (.15, 0), (.3, -10), (d, -58))), (0, -4, air))


def flyhead_crash(i, v):
    """A slap, a squeak, and wings that stutter to a stop."""
    d = .55
    squeak = fly(hz(.2, (0, 860 * v), (.05, (1240, 1120)[i] * v), (.2, 500 * v)), .2, (0, -22), (.02, 0), (.1, -8), (.2, -52))
    stutter = band(drone(hz(d, (0, 250 * v), (d, 88 * v))), 200, 2700) * np.clip(np.sin(phase(hz(d, (0, 21), (d, 8)))) * 4, 0, 1) * lev(d, (0, -30), (.09, -4), (.3, -10), (d, -46))
    return stack((0, 0, thud(.16, 240 * v, 92 * v, .11, 2)), (0, -3, snap(2.5, (400, -4), (1500, 0), (4500, -6))), (.02, -5, squeak), (.05, -8, stutter))


def flyhead_laugh(i, v):
    """Chatter: short chirps that fall over each other."""
    calls, t = [], 0.
    for k in range((7, 5)[i]):
        l, f = rng.uniform(.05, .075), (640, 800)[i] * v * rng.uniform(.9, 1.2) * (1 - .04 * k)
        calls.append((t, -1.3 * k, fly(hz(l, (0, f * .8), (l * .4, f * 1.28), (l, f * .7)), l, (0, -32), (.008, -4), (l * .5, 0), (l, -46))))
        t += rng.uniform(.06, .095)
    return stack(*calls)


def flyhead_scream(i, v):
    """The last one left. It is already on its way."""
    d = 1.05
    f = hz(d, (0, 680 * v), (.1, 1180 * v), (.45, 1010 * v), (d, 560 * v)) * (1 + .06 * np.sin(2 * np.pi * 9.5 * T(d)))
    return room(stack((0, 0, fly(f, d, (0, -20), (.05, 0), (.5, -4), (d, -34))), (.04, -9, band(drone(hz(1., (0, 300 * v), (1., 210 * v))), 240, 3200) * lev(1., (0, -12), (.2, 0), (1., -40)))), .5, .22)


def flyhead_burst(i, v):
    """Many wings at once, each on its own way out."""
    out = []
    for k in range(5):
        l, f = rng.uniform(.45, .7), rng.uniform(170, 300) * v
        out.append((rng.uniform(0, .09), -1.5 * k, band(drone(hz(l, (0, f), (l * .3, f * 1.5), (l, f * .9)) * wander(l, 20, .05)), 220, 3400) * lev(l, (0, -14), (.05, 0), (l * .5, -7), (l, -50))))
    return stack(*out)


def ring_of(n, v):
    """The voice of a ring: `n` pairs of wings that never agree, close enough to beat against each other."""
    d, out = 1.7, 0
    for k in range(n):
        f = hz(d, (0, 1), (d, 1)) * (138 + 74 * k / max(1, n - 1) + rng.uniform(-6, 6)) * v * (1 + .05 * np.sin(2 * np.pi * rng.uniform(.5, 1.4) * T(d) + rng.uniform(0, 6)))
        out = out + drone(f) * (.55 + .45 * np.sin(2 * np.pi * rng.uniform(1.1, 3.4) * T(d) + rng.uniform(0, 6)))
    return band(out, 170, 2500) * lev(d, (0, -40), (.35, 0), (1.2, 0), (d, -44))
def flyhead_hum_few(i, v): return ring_of(3, v)
def flyhead_hum_many(i, v): return ring_of(7, v)


# ================================================================ acid
def acid_gulp(i, v):
    """It swells for the 14 ticks of the wind-up. Whoever hears it has that long to step aside."""
    d = .72
    blubs = bubbles(d, line(d, (0, 11), (.35, 24), (d, 50)), ((0, 170), (d, 380)), ((0, 330), (d, 900)))
    throat = growl(hz(d, (0, 21), (.4, 30), (d, 52)), 1.6, .2)
    throat = morph(throat, lambda u: (("bp", 330 * 2.1 ** u, 2.2), ("pk", 900 * 1.7 ** u, 4, 14), ("lp", 1900 * 1.7 ** u, .8)), 10)
    swell = lev(d, (0, -22), (.12, -13), (.4, -5), (.64, 0), (.69, -5), (d, -50))
    return stack((0, 0, blubs * swell), (0, -4, throat * swell), (0, -17, crackle(d, line(d, (0, 25), (d, 90)), 1300, 2900) * swell))


def acid_spit(i, v):
    d = .34
    plop = stack((0, 0, blub(290, 2.8, .9)), (.013, -5, blub(470, 2.4)), (0, -9, snap(.6, (700, 0), (2400, -2), (6000, -9))))
    lip = np.sin(phase(hz(d, (0, 95), (d, 42)) * wander(d, 40, .2)) / 2) ** 2      # a wet lip that flaps as the breath runs out
    spray = rush(hz(d, (0, .8), (.02, 1.5), (.12, .9), (d, .45)), (900, -16), (2500, 0), (4800, -2), (9000, -13)) * (1 - line(d, (0, 0), (.03, .15), (.15, .85), (d, 1)) * (1 - lip))
    spray *= lev(d, (0, -40), (.012, -4), (.02, 0), (.06, -5), (.14, -20), (d, -62))
    drops = bubbles(d, line(d, (0, 30), (.05, 90), (d, 12)), ((0, 1000), (d, 800)), ((0, 3000), (d, 2200)), (1.2, 1.7)) * lev(d, (0, -10), (.05, 0), (d, -26))
    return stack((0, 0, plop), (0, -1, spray), (0, -11, drops), (.004, -9, thud(.1, 260, 120, .08, 1.6)))


def acid_splash(i, v):
    """A slap, drops, and then it starts to eat."""
    d = .78
    slap = stack((0, 0, snap(4, (220, -2), (700, 0), (2200, -4), (6000, -16))), (0, -2, thud(.14, 240, 96, .12, 2)))
    sheet = rush(hz(d, (0, 1.35), (.1, .9), (d, .6)), (450, -9), (1400, 0), (4000, -4), (9000, -15)) * lev(d, (0, -5), (.006, 0), (.04, -8), (.15, -24), (.4, -62))
    drops = bubbles(d, hz(d, (0, 130), (.3, 30), (d, 4)), ((0, 600), (d, 700)), ((0, 2600), (d, 2000)), (1.2, 2)) * lev(d, (0, -8), (.03, 0), (.3, -12), (d, -34))
    eat = fizz(d, hz(d, (0, 1500), (d, 160))) * flutter(np.full(round(SR * d), 17.), .3) * lev(d, (0, -28), (.05, -5), (.13, 0), (.32, -8), (.55, -22), (d, -60))
    return stack((0, 0, slap), (0, -3, sheet), (0, -6, drops), (0, -4, eat))


def acid_sizzle(i, v):
    d = (.44, .4)[i]
    e = lev(d, (0, -34), (.03, -8), ((.09, .06)[i], 0), (.2, -8), (d, -58))
    x = fizz(d, hz(d, (0, 350), (.08, 900), (d, 160)), 2300, (5200, 4600)[i]) * flutter(np.full(round(SR * d), 24.), .35)
    pops = bubbles(d, 13, ((0, 1300), (d, 1300)), ((0, 3000), (d, 2600)), (1.1, 1.5))
    return stack((0, 0, x * e), (0, -11, pops * e), (0, -10, hiss(d, (1500, -12), (3800, 0), (8000, -8)) * e))


# event = (takes, loudness of its loudest 100 ms in dB, blocks it carries[, blocks within which it is at full strength])
SOUNDS = dict(
    flyhead_ambient=(3, -16, 24), flyhead_notice=(2, -17, 24), flyhead_snarl=(2, -17, 16), flyhead_bite=(2, -16, 16), flyhead_hurt=(2, -13.5, 24), flyhead_death=(1, -12.5, 24),
    flyhead_whine=(1, -15, 24, 3), flyhead_dive=(1, -15.5, 20), flyhead_crash=(1, -14.5, 20), flyhead_laugh=(2, -19, 20), flyhead_scream=(1, -13.5, 28), flyhead_burst=(1, -15, 24),
    flyhead_hum_few=(1, -25, 20, 4), flyhead_hum_many=(2, -22, 24, 5),
    acid_gulp=(1, -15, 24, 3), acid_spit=(1, -14.5, 24), acid_splash=(1, -14, 24), acid_sizzle=(2, -22, 16))
DULL = {"flyhead_ambient", "flyhead_hum_few", "flyhead_hum_many", "flyhead_burst"}  # nothing above 10 kHz in these: they are stored at half the rate
# What the game plays by itself: event = (sound, volume, lowest and highest pitch)
VOICES = {"flyhead": {"ambient": ("flyhead_ambient", .42, .85, 1.2), "mob.warning": ("flyhead_notice", .7, .92, 1.15), "attack.strong": ("flyhead_snarl", .65, .95, 1.15),
                      "attack": ("flyhead_bite", .65, .9, 1.15), "hurt": ("flyhead_hurt", .8, .9, 1.2), "death": ("flyhead_death", .9, .9, 1.1)}}

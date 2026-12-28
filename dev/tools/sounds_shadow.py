"""Sounds of the Ten Shadows: something thick that opens and closes, the voices of beasts that come from under the ground, water, thunder and an old bronze wheel.
How the toolkit works is written in sound_kit.py; every name starts with `shadow_`."""
from sound_kit import *  # noqa: F403

CATEGORY = "player"
FIELD = dict(taps=((61, -19), (107, -22)), wet=-17, colour=((120, -1), (480, 0), (2000, -11)))
DARK = ((90, -4), (300, 0), (900, -7), (2600, -18))


def bang(*how):
    """The bass and the overtones a phone can play, as one."""
    sub, over = boom(*how)
    return stack((0, 0, sub), (0, -4, over))


def slime(d, rate, low, high):
    """Ink that moves: bubbles too thick to burst."""
    return bubbles(d, rate, ((0, low), (d, low * 1.3)), ((0, high), (d, high * 1.4)), (1.3, 2.1), 1.6)


def throat(d, f, rough, shape, *marks, top=5200, k=1.9):
    """A cry: a rough voice through a moving mouth, driven."""
    return drive(vowel(growl(f * (1 + .06 * np.sin(phase(np.full(round(SR * d), 31.)))), 1.1, rough), 14, *marks, top=top) * shape, k)


def bronze(f, d, long=1.):
    return ring(d, (f, 0, .9 * long), (f * 1.006, -4, .8 * long), (f * 2.41, -5, .5 * long), (f * 3.9, -9, .3 * long), (f * 5.3, -13, .16 * long)) * np.minimum(1, T(d) / .001)


def shadow_rise(i, v):
    d = .62
    pull = rush(hz(d, (0, .4), (.3, 1.4 * v), (d, .5)), *DARK) * lev(d, (0, -22), (.26, 0), (d, -44))
    return space(stack((0, 0, pull), (0, -3, slime(d, 34, 190 * v, 620 * v) * lev(d, (0, -14), (.25, 0), (d, -30))), (.2, -4, thud(.3, 150, 52, .2, 2.4))), t60=.25, wet=-18, pad=.1)


def shadow_sink(i, v):
    d = .55
    pull = rush(hz(d, (0, 1.5), (d, .3 * v)), *DARK) * lev(d, (0, -10), (.07, 0), (d, -46))
    return stack((0, 0, pull), (0, -4, slime(d, 30, 300 * v, 520 * v) * lev(d, (0, 0), (d, -34))), (0, -12, tone(hz(d, (0, 180), (d, 60)), 1, .4) * lev(d, (0, -6), (d, -50))))


def shadow_fall(i, v):
    d = 1.1
    cry = throat(d, hz(d, (0, 190), (.2, 150), (d, 36)), .2, lev(d, (0, -8), (.03, 0), (.35, -8), (d, -52)), (0, 760, 1500, 2700), (1, 300, 740, 1900), top=3600)
    return space(stack((0, 0, cry), (.18, -3, slime(.8, 60, 150, 700) * lev(.8, (0, 0), (.8, -36))), (.1, -4, thud(.35, 170, 46, .28, 2.6))), t60=.4, wet=-16, pad=.15)


def shadow_call(i, v):
    """Two hands meet, and the shadow answers."""
    d = .5
    return space(stack((0, 0, hiss(.05, (700, -5), (1500, 0), (3800, -7)) * np.exp(-T(.05) * 110)), (0, -5, thud(.12, 260, 120, .08)), (.05, -2, tone(hz(d, (0, 62), (.2, 88), (d, 55)), 1, .7, .4, .25) * lev(d, (0, -30), (.12, 0), (d, -46))), (.04, -9, slime(d, 26, 160, 420))), t60=.3, wet=-17, pad=.1)


def shadow_howl(i, v):
    d = .95
    f = hz(d, (0, 210 * v), (.16, 372 * v), (.55, 392 * v), (d, 250 * v)) * (1 + .012 * np.sin(phase(np.full(round(SR * d), 5.6))))
    voice = vowel(tone(f, 1, .55, .4, .2, .12) + .25 * unit(growl(f, .8, .06)), 14, (0, 380, 800, 2300), (.35, 620, 1050, 2500), (1, 340, 700, 2200), top=4200)
    return space(voice * lev(d, (0, -30), (.12, -3), (.4, 0), (.75, -7), (d, -54)), FIELD["taps"], .6, -15, FIELD["colour"], pad=.2)


def shadow_croak(i, v):
    d = .5
    f = hz(d, (0, 84 * v), (.2, 104 * v), (d, 70 * v))
    beat = .5 + .5 * np.sign(np.sin(phase(np.full(round(SR * d), 23.))))
    return stack((0, 0, throat(d, f, .12, lev(d, (0, -16), (.05, 0), (.34, -4), (d, -50)) * (.25 + .75 * filt(beat, ("lp", 90, .7))), (0, 420, 820, 2100), (1, 560, 1000, 2300), top=3000)), (0, -10, slime(d, 20, 240, 500)))


def shadow_screech(i, v):
    d = .7
    f = hz(d, (0, 640 * v), (.08, 1050 * v), (.4, 900 * v), (d, 480 * v)) * (1 + .05 * np.sin(phase(np.full(round(SR * d), 37.))))
    cry = drive(vowel(growl(f, 1.2, .1), 14, (0, 1100, 2300, 3600), (.5, 1350, 2800, 4200), (1, 800, 1900, 3200), top=8000), 1.6)
    return space(cry * lev(d, (0, -18), (.03, 0), (.35, -3), (d, -54)), FIELD["taps"], .5, -16, pad=.15)


def shadow_roar(i, v):
    d = .95
    f = hz(d, (0, 96 * v), (.12, 148 * v), (.5, 128 * v), (d, 66 * v))
    x = throat(d, f, .24, lev(d, (0, -20), (.07, 0), (.45, -2), (d, -52)), (0, 420, 1000, 2300), (.3, 780, 1450, 2700), (1, 380, 880, 2100), top=4800, k=2.6)
    return space(stack((0, 0, x), (0, -7, tone(f / 2, 1, .6, .4) * lev(d, (0, -20), (.1, 0), (d, -46)))), FIELD["taps"], .5, -16, pad=.15)


def shadow_hiss(i, v):
    d = .6
    air = hiss(d, (1500, -14), (3600, 0), (6500, -1), (10000, -9)) * flutter(hz(d, (0, 34), (d, 22)), .5)
    return stack((0, 0, air * lev(d, (0, -26), (.1, 0), (.35, -5), (d, -50))), (0, -7, joints(d, (.06, 9, .05, .03, 0))))


def shadow_patter(i, v):
    d = .42
    steps = place(d, [(t, rng.uniform(.4, 1), thud(.05, rng.uniform(260, 420), 150, .03, 1.6)) for t in np.sort(rng.uniform(0, d - .08, 17))])
    return stack((0, 0, steps), (0, -8, hiss(d, (500, -8), (1600, 0), (4200, -10)) * lev(d, (0, -14), (.12, 0), (d, -34))))


def shadow_bell(i, v):
    return space(stack((0, 0, bronze(392 * v, .9, .6)), (.02, -4, bronze(588 * v, .85, .5)), (.05, -9, bronze(1176 * v, .5, .3))), t60=.6, wet=-13, pad=.2)


def shadow_low(i, v):
    d = .85
    f = hz(d, (0, 78 * v), (.2, 112 * v), (.6, 104 * v), (d, 62 * v))
    return space(throat(d, f, .1, lev(d, (0, -22), (.12, 0), (.55, -3), (d, -50)), (0, 300, 700, 2100), (.5, 480, 900, 2300), (1, 280, 640, 2000), top=2800, k=2.2), FIELD["taps"], .4, -17, pad=.12)


def shadow_trumpet(i, v):
    d = .9
    f = hz(d, (0, 250 * v), (.1, 430 * v), (.3, 520 * v), (.6, 500 * v), (d, 330 * v)) * (1 + .03 * np.sin(phase(np.full(round(SR * d), 26.))))
    x = drive(tone(f, .7, 1, .9, .7, .5, .35, .25) + .3 * hiss(d, (900, -4), (2000, 0), (4500, -9)), 2.2)
    return space(filt(x, ("pk", 1200, 1, 6), ("lp", 5200, .7)) * lev(d, (0, -22), (.05, 0), (.55, -2), (d, -54)), FIELD["taps"], .6, -15, pad=.2)


def shadow_bite(i, v):
    d = .22
    return stack((0, 0, snap(1.6, (900, -4), (2400, 0), (6000, -6), k=4)), (0, -3, fracture(.08, 1500 * v, .006, 3200)), (0, -4, thud(.14, 230, 90, .09)), (.02, -9, growl(np.full(round(SR * .16), 92. * v), 1, .2) * np.exp(-T(.16) * 18)))


def shadow_tongue(i, v):
    d = .3
    return stack((0, 0, rush(hz(d, (0, 2.4 * v), (.06, 1.2), (d, .5)), (400, -6), (1400, 0), (4000, -8)) * lev(d, (0, 0), (.08, -6), (d, -46))), (.05, 0, thud(.14, 340, 110, .07, 2)), (.05, -5, slime(.24, 50, 380, 900)))


def shadow_thunder(i, v):
    d = 1.1
    crack = stack((0, 0, snap(5, (300, -3), (1500, 0), (5000, -1), (11000, -6), k=5)), (0, -3, arcs(.32, (0, .12, 0), (.1, .1, -5), (.2, .09, -9))))
    roll = hiss(d, (60, -3), (160, 0), (420, -7), (1300, -20)) * flutter(hz(d, (0, 24), (d, 8)), .6) * lev(d, (0, -12), (.05, 0), (.4, -9), (d, -50))
    return stack((0, 0, crack), (.01, -1, bang(.6, 190, 46, .5)), (.02, -4, roll))


def shadow_erupt(i, v):
    d = .8
    return space(stack((0, 0, bang(.5, 170 * v, 48, .4)), (0, -3, fracture(.3, 900, .02, 3400)), (.02, -5, rubble(.7, 13, (500, 2600), (0, .22))), (0, -6, rush(hz(d, (0, .6), (.1, 2), (d, .5)), *DARK) * lev(d, (0, -6), (.08, 0), (d, -46)))), t60=.3, wet=-18, pad=.1)


def shadow_mend(i, v):
    d = .7
    warm = sum(sweep(np.full(round(SR * d), f)) * lev(d, (0, -40), (.12 + .05 * k, -2 * k), (d, -52)) for k, f in enumerate((523.25, 659.26, 783.99)))
    return space(stack((0, 0, warm), (0, -15, fizz(d, 46) * lev(d, (0, -20), (.2, 0), (d, -34)))), t60=.5, wet=-12, pad=.15)


def shadow_hoof(i, v):
    return stack((0, 0, thud(.16, 210 * v, 72, .1, 2.6)), (0, -7, stone(520 * v, 1.4)), (.01, -10, rubble(.16, 3, (700, 2600), (0, .05))))


def shadow_ram(i, v):
    return space(stack((0, 0, bang(.45, 210 * v, 58, .35)), (0, -2, snap(4, (250, 0), (900, 0), (3500, -7), k=5)), (.01, -6, fracture(.2, 700, .016, 2800))), t60=.3, wet=-18, pad=.1)


def shadow_wave(i, v):
    d = 1.15
    sea = hiss(d, (160, -5), (600, 0), (2200, -4), (6500, -12)) * lev(d, (0, -12), (.12, 0), (.4, -6), (d, -48)) * flutter(hz(d, (0, 14), (d, 7)), .3)
    return stack((0, 0, sea), (0, -2, bang(.5, 130, 44, .42)), (.1, -9, bubbles(d - .1, 60, ((0, 300), (1, 500)), ((0, 1200), (1, 1900)))))


def shadow_claw(i, v):
    d = .26
    air = rush(hz(d, (0, 1), (.05, 3.2 * v), (d, .8)), (600, -8), (2200, 0), (6000, -3), (11000, -12)) * lev(d, (0, -16), (.04, 0), (d, -50))
    return stack((0, 0, air), (.03, -4, tearing(.16, line(.16, (0, 2600), (.16, 500)), (0, 60), (.16, 30))), (.03, -7, steel(1750 * v, .14, .6)))


def shadow_jet(i, v):
    d = .3
    return hiss(d, (240, -7), (900, 0), (3200, -2), (8000, -11)) * lev(d, (0, -14), (.05, 0), (.2, -3), (d, -34)) * flutter(np.full(round(SR * d), 30.), .25)


def shadow_sword(i, v):
    d = .7
    air = rush(hz(d, (0, .7), (.07, 2.6), (.25, .9), (d, .4)), (200, -5), (900, 0), (3600, -4), (9000, -14)) * lev(d, (0, -14), (.06, 0), (.25, -14), (d, -54))
    return space(stack((0, 0, air), (.04, -3, steel(880, .5, 3)), (.05, -1, bang(.5, 160, 46, .4)), (.05, -6, fracture(.22, 1200, .014, 3600))), t60=.4, wet=-16, pad=.15)


def shadow_ritual(i, v):
    """A drum, and under it something breathes in."""
    d = 1.5
    drum = lambda f: bang(.7, f * 2.4, f, .6, .04, 2.2)
    low = tone(hz(d, (0, 48), (d, 61)), 1, .7, .5, .3) * lev(d, (0, -34), (.9, 0), (d, -50))
    return space(stack((0, 0, drum(58)), (.62, -2, drum(52)), (0, -5, low), (0, -9, bronze(174, 1.4, 1.3))), ((83, -16),), .9, -12, ((100, 0), (500, -3), (1800, -14)), pad=.3)


def shadow_tamed(i, v):
    notes = ((0, 293.66), (.16, 440), (.32, 587.33), (.5, 880))
    return space(stack(*((t, -2 * k, bronze(f, .9, .7)) for k, (t, f) in enumerate(notes)), (0, -8, thud(.4, 130, 58, .3))), t60=.9, wet=-11, pad=.3)


def shadow_hunt(i, v):
    d = .45
    run = rush(hz(d, (0, .6), (.3, 2), (d, 1.1)), *DARK) * lev(d, (0, -16), (.25, 0), (d, -40))
    return stack((0, 0, run), (0, -3, thud(.14, 300, 130, .08)), (.12, -5, thud(.14, 260, 110, .08)), (0, -8, slime(d, 40, 260, 700)))


def shadow_step(i, v):
    d = .4
    return stack((0, 0, slime(d, 46, 220, 640) * lev(d, (0, 0), (d, -30))), (0, -2, rush(hz(d, (0, 1.6), (.12, .5), (.22, 1.9), (d, .5)), *DARK) * lev(d, (0, 0), (.13, -12), (.22, 0), (d, -44))))


def shadow_merge(i, v):
    d = 1.15
    draw = rush(hz(d, (0, .4), (.7, 2.6), (.75, .8), (d, .4)), *DARK) * lev(d, (0, -26), (.68, 0), (.74, -8), (d, -50))
    knit = tone(hz(d, (0, 55), (.7, 110), (d, 82)), 1, .8, .5, .35, .2) * lev(d, (0, -26), (.68, -2), (d, -46))
    return space(stack((0, 0, draw), (0, -4, knit), (0, -7, slime(d, 70, 170, 900)), (.7, 0, bang(.45, 190, 44, .4)), (.68, -6, joints(.4, (.02, 7, .05, .035, 0)))), t60=.4, wet=-16, pad=.1)


def shadow_wheel(i, v):
    return space(stack((0, 0, bronze(220, 1.2, 1.2)), (.03, -5, bronze(331, 1.1, 1)), (0, -6, thud(.2, 240, 90, .14))), t60=.8, wet=-12, pad=.25)


def shadow_click(i, v):
    """The wheel turns by one handle: a pawl, a heavy tooth, and the bronze goes on ringing."""
    return space(stack((0, -3, steel(1320 * v, .16, 1.4)), (0, 0, snap(1.2, (500, -3), (1800, 0), (5000, -5), k=4)), (.07, 0, thud(.18, 320, 120, .12, 2.6)), (.07, -5, bronze(277 * v, .9, .7))), t60=.5, wet=-14, pad=.2)


def shadow_garden_open(i, v):
    d = 1.9
    flood = hiss(d, (70, -2), (240, 0), (700, -8), (2400, -20)) * lev(d, (0, -26), (.9, 0), (1.5, -4), (d, -40)) * flutter(hz(d, (0, 9), (d, 5)), .35)
    deep = tone(hz(d, (0, 70), (d, 41)), 1, .8, .55, .3) * lev(d, (0, -10), (.3, 0), (d, -40))
    return space(stack((0, 0, flood), (0, -2, deep), (0, -1, bang(.6, 150, 42, .5)), (.1, -6, slime(d - .1, 60, 130, 700)), (1.5, -5, thud(.4, 150, 50, .3))), t60=.7, wet=-14, pad=.2)


def shadow_garden_hum(i, v):
    d = 4.
    e = lev(d, (0, -40), (.8, 0), (3.2, 0), (d, -44))
    return stack((0, 0, tone(hz(d, (0, 55), (2, 57), (d, 55)), 1, .7, .45, .25) * e), (0, -8, slime(d, 5, 240, 620) * e), (0, -10, hiss(d, *DARK) * flutter(np.full(round(SR * d), 3.), .5) * e))


def shadow_garden_close(i, v):
    d = 1.2
    return space(stack((0, 0, rush(hz(d, (0, 1.8), (d, .3)), *DARK) * lev(d, (0, -6), (.1, 0), (d, -48))), (0, -3, slime(d, 70, 160, 800) * lev(d, (0, 0), (d, -36))), (.1, -4, thud(.4, 160, 48, .3))), t60=.5, wet=-15, pad=.15)


SOUNDS = dict(
    shadow_rise=(2, -16, 28), shadow_sink=(2, -18, 24), shadow_fall=(1, -13, 36, 3), shadow_call=(1, -15.5, 24), shadow_howl=(1, -14, 40, 4), shadow_croak=(1, -14.5, 32), shadow_screech=(1, -14.5, 40, 4),
    shadow_roar=(1, -12.5, 48, 5), shadow_hiss=(1, -17, 28), shadow_patter=(2, -19, 24), shadow_bell=(1, -17, 28), shadow_low=(1, -13.5, 40, 4), shadow_trumpet=(1, -13, 48, 5), shadow_bite=(2, -14.5, 28),
    shadow_tongue=(1, -15, 28), shadow_thunder=(2, -10.5, 64, 6), shadow_erupt=(1, -12, 40, 4), shadow_mend=(1, -19, 24), shadow_hoof=(2, -17, 28), shadow_ram=(1, -11.5, 40, 4), shadow_wave=(1, -12, 48, 5),
    shadow_claw=(2, -14.5, 28), shadow_jet=(2, -18, 28), shadow_sword=(1, -11, 48, 5), shadow_ritual=(1, -11.5, 48, 6), shadow_tamed=(1, -14, 0), shadow_hunt=(1, -16, 28), shadow_step=(1, -15.5, 28),
    shadow_merge=(1, -11.5, 48, 5), shadow_wheel=(1, -14, 32, 3), shadow_click=(2, -14, 32, 3), shadow_garden_open=(1, -11.5, 48, 6), shadow_garden_hum=(1, -22, 0), shadow_garden_close=(1, -14, 40, 5))
DULL = {"shadow_rise", "shadow_sink", "shadow_fall", "shadow_call", "shadow_howl", "shadow_croak", "shadow_roar", "shadow_patter", "shadow_bell", "shadow_low", "shadow_trumpet", "shadow_mend", "shadow_hoof", "shadow_ram",
        "shadow_ritual", "shadow_tamed", "shadow_hunt", "shadow_step", "shadow_merge", "shadow_wheel", "shadow_garden_open", "shadow_garden_hum", "shadow_garden_close", "shadow_wave", "shadow_erupt", "shadow_tongue"}  # nothing above 10 kHz in these: half the rate
_beast = lambda sound, volume, lo, hi: {"hurt": (sound, volume, lo * 1.15, hi * 1.2), "death": (sound, volume, lo * .8, hi * .85), "attack": ("shadow_bite", .8, lo, hi), "ambient": None, "step": None}
VOICES = {
    "dog_white": _beast("shadow_howl", .8, 1.2, 1.35), "dog_black": _beast("shadow_howl", .8, 1.05, 1.2), "totality": _beast("shadow_howl", 1, .7, .8), "toad": _beast("shadow_croak", .9, 1, 1.15), "abyss": _beast("shadow_croak", .9, .8, .9),
    "nue": _beast("shadow_screech", .8, 1, 1.15), "rabbits": _beast("shadow_patter", 1, 1.2, 1.4), "serpent": _beast("shadow_hiss", 1, .8, .95), "deer": _beast("shadow_bell", .8, .9, 1.05), "elephant": _beast("shadow_trumpet", .9, .85, .95),
    "ox": _beast("shadow_low", 1, 1, 1.15), "tidal_bull": _beast("shadow_low", 1, .8, .9), "tiger": _beast("shadow_roar", .9, 1.2, 1.35), "agito": _beast("shadow_roar", 1, .95, 1.05), "mahoraga": _beast("shadow_roar", 1, .68, .76)}

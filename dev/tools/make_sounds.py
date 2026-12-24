#!/usr/bin/env python3
"""Synthesises every JJK sound from scratch (numpy only), encodes mono ogg and writes the sound JSON.

    python3 dev/tools/make_sounds.py                       everything, straight into JJK_RP
    python3 dev/tools/make_sounds.py /tmp/try slash clap   only these, into a folder of your own, to look at and listen to

Needs ffmpeg with libvorbis. Every take has its own random seed, so a rerun gives the same files.
Everything is drawn with break points: (seconds, dB) for loudness, (seconds, Hz) for pitch, (Hz, dB) for the colour of a noise.
The game is mostly heard through a phone, so weight is written into 150 Hz to 3 kHz as well as into the bass.
"""
import json, pathlib, shutil, subprocess, sys, tempfile, zlib
from concurrent.futures import ProcessPoolExecutor
import numpy as np

RP = pathlib.Path(__file__).resolve().parents[2] / "JJK_RP"
SR = 44100
TOP = -1.  # dBFS, true peak of the finished ogg
rng = np.random.default_rng(0)  # replaced for every take


# ================================================================ toolkit
# ---------------------------------------------------------------- curves
def T(d): return np.arange(round(SR * d)) / SR
def line(d, *pts): return np.interp(T(d), *zip(*pts))
def lev(d, *pts): return 10 ** (line(d, *pts) / 20)
def hz(d, *pts): return np.exp(line(d, *((t, np.log(f)) for t, f in pts)))
def phase(f): return 2 * np.pi * np.cumsum(f) / SR
def unit(x): return x / (np.max(np.abs(x)) + 1e-12)


def stack(*layers):
    """(start in seconds, dB, signal). Every layer is brought to a peak of 1 first, so the dB are the mix."""
    layers = [(round(a * SR), 10 ** (g / 20), unit(s)) for a, g, s in layers]
    out = np.zeros(max(i + len(s) for i, _, s in layers))
    for i, g, s in layers: out[i:i + len(s)] += g * s
    return out


def place(d, grains):
    """(start in seconds, gain, signal), cut off at d."""
    out = np.zeros(round(SR * d))
    for t, a, g in grains:
        i = int(t * SR)
        if i < len(out): g = g[:len(out) - i]; out[i:i + len(g)] += a * g
    return out


# ---------------------------------------------------------------- chance
def moments(d, rate):
    """Random moments at a changing rate (events per second)."""
    c = np.cumsum(np.broadcast_to(rate, round(SR * d))) / SR
    k = np.cumsum(rng.exponential(size=int(c[-1] * 2 + 30)))
    return np.interp(k[k < c[-1]], c, T(d))


def heavy(n, spread=1.): return np.exp(spread * rng.standard_normal(n))  # mostly small, now and then big


def wander(d, rate, depth):
    """A slow random curve around 1."""
    n = int(d * rate) + 4
    return np.exp(depth * np.interp(T(d) * rate, np.arange(n), rng.standard_normal(n)))


def flutter(rate, depth):
    """Uneven loudness that beats `rate` times a second (one number per sample): flames, gargling."""
    ph = np.cumsum(rate) / SR
    v, i = rng.standard_normal(int(ph[-1]) + 3), ph.astype(int)
    u = ph - i; u = u * u * (3 - 2 * u)
    return np.exp(depth * (v[i] * (1 - u) + v[i + 1] * u))


# ---------------------------------------------------------------- filters
def filt(x, *stages):
    """Causal filters in a row: ("lp" | "hp" | "bp", Hz, q) or ("pk", Hz, q, dB)."""
    n = len(x) + SR // 4
    s, H = 1j * np.fft.rfftfreq(n, 1 / SR), 1
    for kind, f, q, *g in stages:
        r = s / f
        if kind == "pk":
            a = 10 ** (g[0] / 40)
            H = H * (r * r + r * a / q + 1) / (r * r + r / (a * q) + 1)
        else: H = H * {"lp": 1, "hp": r * r, "bp": r / q}[kind] / (r * r + r / q + 1)
    return np.fft.irfft(np.fft.rfft(x, n) * H, n)[:len(x)]


def morph(x, stages, steps=16):
    """A filter that moves: stages(u) gives the filters at u = 0..1 of the way through."""
    u = np.linspace(0, steps - 1, len(x))
    return sum(np.maximum(0, 1 - np.abs(u - k)) * filt(x, *stages(k / (steps - 1))) for k in range(steps))


def drive(x, k):
    """Warm overload, four times oversampled so that it adds overtones and not dirt."""
    n = len(x)
    fine = np.fft.irfft(np.fft.rfft(unit(x)), 4 * n) * 4
    return np.fft.irfft(np.fft.rfft(np.tanh(fine * k) / np.tanh(k))[:n // 2 + 1], n) / 4


# ---------------------------------------------------------------- noise and air
def hiss(d, *colour):
    """Noise of a colour, falling 24 dB per octave outside its points. RMS 1."""
    n = round(SR * d)
    f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1)
    fs, dbs = zip(*colour)
    g = np.interp(np.log2(f), np.log2(fs), dbs) - 24 * (np.maximum(0, np.log2(fs[0] / f)) + np.maximum(0, np.log2(f / fs[-1])))
    x = np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) * 10 ** (g / 20), n)
    return x / np.sqrt(np.mean(x ** 2))


def rush(speed, *colour):
    """Moving air: noise played at a changing speed, so its whole colour slides like something flying past."""
    pos = np.cumsum(speed) - speed[0]
    src = hiss((pos[-1] + 64) / SR, *colour)
    fine = np.fft.irfft(np.fft.rfft(src), 4 * len(src)) * 4
    return np.interp(pos * 4, np.arange(len(fine)), fine)


def flange(x, ms, mix=.7):
    """The same air heard twice, a changing moment apart. The notches slide, and that is what makes a rush of air move."""
    n = np.arange(len(x))
    return x + mix * np.interp(n - ms / 1000 * SR, n, x, left=0)


def snap(ms, *colour, k=3.):
    """The hard front of a sound: a few milliseconds of dense noise that are simply there."""
    d = ms / 250
    return drive(hiss(d, *colour) * np.exp(-T(d) * 1600 / ms), k)


def shocks(d, times, widths, amps):
    """Tiny pressure waves: up at once, straight down through zero. Sparks, cracks and tearing are made of them."""
    out = np.zeros(round(SR * d) + SR // 50)
    for t, w, a in zip(times, widths, amps):
        i, n = int(t * SR), max(3, int(w * SR))
        out[i:i + n] += a * np.linspace(1, -1, n)
    return out[:round(SR * d)]


def crackle(d, rate, lo=1500, hi=5200):
    t = moments(d, rate)
    return filt(shocks(d, t, rng.uniform(.00005, .0003, len(t)), heavy(len(t), .9)), ("pk", lo, 2, 10), ("pk", hi, 2, 9), ("hp", 600, .7))


# ---------------------------------------------------------------- bodies
def tone(f, *partials):
    ph = phase(f)
    return sum(g * np.sin(n * ph) for n, g in enumerate(partials, 1))


def ring(d, *modes, bend=1.):
    """A struck body: (Hz, dB, seconds to fall 60 dB) for every mode."""
    ph = phase(np.ones(round(SR * d)) * bend)
    return sum(10 ** (g / 20) * np.sin(ph * f) * np.exp(-6.91 * T(d) / t60) for f, g, t60 in modes)


def thud(d, f0, f1, fall, k=2.2):
    """A heavy body: the pitch drops at once, and the overtones carry it where a phone has no bass."""
    f = f1 + (f0 - f1) * np.exp(-T(d) / .028)
    return drive(tone(f, 1, .5, .3, .16) * np.minimum(1, T(d) / .0012) * np.exp(-6.91 * T(d) / fall), k)


def boom(d, f0, f1, fall, drop=.05, k=2.6, hold=.05):
    """Real bass, and beside it the overtones from which the ear makes up the bass that a phone cannot play."""
    f = f1 + (f0 - f1) * np.exp(-T(d) / drop)
    e = np.minimum(1, T(d) / .002) * np.where(T(d) < hold, 1, np.exp(-6.91 * (T(d) - hold) / fall))
    return drive(tone(f, 1, .35, .12) * e, k), filt(drive(tone(f, 1, .4) + .35, 9) * e, ("hp", 170, .9), ("lp", 1000, .8), ("pk", 260, .8, 5))


def steel(f, d=.16, long=1.):
    """The edge itself: a thin bar, struck. Its modes come in pairs a hair apart, so it shimmers instead of beeping."""
    return ring(d, (f, -5, .075 * long), (f * 1.012, -8, .06 * long), (f * 2.756, 0, .05 * long), (f * 2.79, -4, .045 * long), (f * 5.404, -5, .026 * long), (f * 8.1, -12, .012 * long))


def stone(f, dull=1.):
    """One small stone touching another."""
    m = f * np.array([1, 1.52, 2.21, 2.97, 4.1]) * rng.uniform(.94, 1.06, 5)
    return ring(.06, *((x, -3 * k + rng.uniform(-4, 2), dull * 22 / x) for k, x in enumerate(m))) * np.minimum(1, T(.06) / .00025)


def rubble(d, count, size=(800, 4200), start=(0, .3)):
    """Stones that land, hop and settle. Every stone keeps its own pitch."""
    out = []
    for _ in range(count):
        t, f = rng.uniform(*start), np.exp(rng.uniform(*np.log(size)))
        a, gap, g = (size[0] / f) ** .5 * rng.uniform(.35, 1), rng.uniform(.05, .13), stone(f)
        while t < d and a > .015:
            out.append((t, a, g)); t += gap; gap *= rng.uniform(.5, .75); a *= rng.uniform(.35, .62)
    return place(d, out)


def fracture(d, f, fall, density=5000.):
    """Stone giving way: a shock, then a cascade of ever fewer, smaller cracks, heard through the stone."""
    t = moments(d, density * np.exp(-T(d) / fall))
    x = shocks(d, np.r_[0, t], np.r_[.0009, rng.uniform(.00006, .0005, len(t))], np.r_[3, heavy(len(t), .9) * np.exp(-t / fall)])
    return filt(x, ("pk", f, 1.6, 12), ("pk", f * 2.3, 2.5, 8), ("pk", f * .43, 2, 9), ("lp", f * 5, .6), ("hp", f * .22, .7))


def tearing(d, rate, *bouts):
    """Canvas ripping: flames that cut through air sound like many small shock waves in a row."""
    t = moments(d, rate)
    x = filt(shocks(d, t, rng.uniform(.0003, .0022, len(t)), heavy(len(t), .8)), ("hp", 260, .7), ("pk", 950, .7, 9), ("pk", 2300, 1, 5), ("lp", 9000, .7))
    return x * flutter(hz(d, *bouts), .7)


def arcs(d, *spans, rate=(420, 170), voice=(1700, 4300)):
    """Torn electricity: short trains of tiny shocks, each train with a voice of its own. (start, length, dB)"""
    out = []
    for start, long, g in spans:
        r = np.cumsum(hz(long, (0, rate[0]), (long, rate[1])) * rng.uniform(.8, 1.3) * wander(long, 60, .35)) / SR
        t = np.r_[0, np.flatnonzero(np.diff(np.floor(r)) > 0)] / SR
        t = t + rng.uniform(0, .0012, len(t))
        x = shocks(long, t, rng.uniform(.00005, .00016, len(t)), heavy(len(t), .4) * rng.choice([-1, 1], len(t), p=[.25, .75]))
        f = np.exp(rng.uniform(*np.log(voice)))
        x = filt(x, ("pk", f, 1.6, 13), ("pk", f * rng.uniform(1.8, 2.5), 2, 9), ("hp", 650, .7), ("lp", 13000, .7))
        out.append((start, 10 ** (g / 20), drive(x, 2.2) * lev(long, (0, 0), (long * .6, -5), (long, -30))))
    return place(d, out)


def blub(f, up=2., wet=1.):
    """A bubble closing in something thicker than water: a short round tone that bends upward."""
    d = min(.16, wet * 24 / f)
    return tone(hz(d, (0, f), (d * .7, f * up), (d, f * up)), 1, .22, .06) * np.minimum(1, T(d) / .0015) * np.exp(-6.2 * T(d) / d)


def bubbles(d, rate, low, high, up=(1.5, 2.6), wet=1.):
    """Many of them; `low` and `high` are (seconds, Hz) curves for the smallest and the highest pitch."""
    pick = lambda t: np.exp(rng.uniform(*(np.log(np.interp(t, *zip(*c))) for c in (low, high))))
    return place(d, [(t, rng.uniform(.35, 1), blub(pick(t), rng.uniform(*up), wet)) for t in moments(d, rate)])


def fizz(d, rate, lo=3400, hi=6600):
    """Tiny bubbles bursting, too many to count but few enough to be heard one by one."""
    t = moments(d, rate)
    return filt(shocks(d, t, rng.uniform(.00004, .00011, len(t)), heavy(len(t), 1)), ("hp", lo, .7), ("pk", hi, 1.2, 7), ("lp", 11500, .7))


def growl(f, breath=.5, rough=.12):
    """A throat that was never human: uneven pulses with breath caught in them; every other pulse is weaker, which is the rasp."""
    ph = np.cumsum(f * wander(len(f) / SR, 45, rough)) / SR
    k = ph.astype(int); u = ph - k
    amp = heavy(k[-1] + 2, .35)[k] * np.where(k % 2, 1, .72)
    pulse = (np.exp(-u * 7) - np.exp(-u * 60)) * amp
    return unit(pulse - np.mean(pulse)) + breath * .35 * rng.standard_normal(len(f)) * np.exp(-u * 4) * amp


def vowel(x, steps, *marks, top=6000, low=230, open=(19, 17, 11)):
    """A mouth: three resonances that move through (u, Hz, Hz, Hz) marks."""
    at = lambda u, j: np.exp(np.interp(u, [m[0] for m in marks], [np.log(m[j]) for m in marks]))
    return morph(x, lambda u: (("pk", at(u, 1), 3.2, open[0]), ("pk", at(u, 2), 4.2, open[1]), ("pk", at(u, 3), 4, open[2]), ("hp", low, .7), ("lp", top, .7)), steps)


def joints(d, *groups):
    """Dry clicks of a body unfolding: (start, count, first gap, last gap, dB)"""
    out = []
    for start, count, g0, g1, db in groups:
        t, f = start, rng.uniform(1050, 1500)
        for k in range(count):
            q = f * rng.uniform(.86, 1.18)
            c = ring(.03, (q, 0, .011), (q * 2.13, -2, .008), (q * 3.7, -6, .005)) * np.minimum(1, T(.03) / .0002)
            out.append((t, 10 ** (db / 20) * rng.uniform(.45, 1), stack((0, 0, c), (0, -5, snap(.25, (2500, -4), (7000, 0))))))
            t += (g0 + (g1 - g0) * k / max(1, count - 1)) * rng.uniform(.75, 1.3)
    return place(d, out)


# ---------------------------------------------------------------- rooms
def space(x, taps=(), t60=0., wet=-14, colour=((200, -6), (900, 0), (4000, -6)), pad=None):
    """Reflections (ms, dB), then a tail that loses its top first."""
    n = len(x) + round(SR * (pad if pad is not None else max(t60, .05)))
    ir = np.zeros(n); ir[0] = 1
    if t60:
        k, h, m = T(t60), np.zeros(n), min(n, round(SR * t60))
        lo, hi = hiss(t60, *colour), hiss(t60, (1500, -12), (3500, 0), (9000, -8))
        h[:m] = ((lo * np.exp(-6.91 * k / t60) + .5 * hi * np.exp(-12.6 * k / t60)) * np.minimum(1, k / .012))[:m]
        ir += h / np.sqrt(np.sum(h ** 2)) * 10 ** (wet / 20)
    out = np.fft.irfft(np.fft.rfft(x, 2 * n) * np.fft.rfft(ir, 2 * n), 2 * n)[:n]
    y = filt(x, ("lp", 7000, .7))
    for ms, g in taps:
        i = round(ms / 1000 * SR); m = min(len(y), n - i)
        out[i:i + m] += y[:m] * 10 ** (g / 20)
    return out


# ---------------------------------------------------------------- the last step
def kweight(f):
    """How loud the ear finds each frequency (ITU-R BS.1770)."""
    s, q, a, b = 1j * np.maximum(f, 1e-3), .70718, 1681.97, 38.135
    return np.abs((1.58489 * s * s + 1.25872 * a / q * s + a * a) / (s * s + a / q * s + a * a) * s * s / (s * s + b / .5003 * s + b * b))


def loudness(x):
    """The loudest tenth of a second, half as headphones play it and half as a small phone speaker does."""
    n, w = len(x) + SR // 4, SR // 10
    f = np.fft.rfftfreq(n, 1 / SR)
    X, e = np.fft.rfft(x, n) * kweight(f), 0
    for speaker in (1, 1 / np.sqrt(1 + (200 / np.maximum(f, 1)) ** 8)):
        c = np.cumsum(np.r_[np.zeros(w), np.fft.irfft(X * speaker, n) ** 2, np.zeros(w)])
        e += np.max(c[w:] - c[:-w]) / w / 2
    return 10 * np.log10(e + 1e-12) - .691


def clip(x, top):
    """Rounds off what sticks out, four times oversampled. On noise nobody hears it, and unlike a limiter it never ducks what comes after."""
    n = len(x)
    fine = np.fft.irfft(np.fft.rfft(x), 4 * n) * 4 / top
    u = np.abs(fine)
    fine = np.sign(fine) * np.where(u < .6, u, .6 + .4 * np.tanh((u - .6) / .4))
    return np.fft.irfft(np.fft.rfft(fine)[:n // 2 + 1], n) / 4 * top


def master(x, loud, fade=.012, cut=-90., hard=5.):
    """Brings a take to its loudness, trims what nobody can hear, and closes both ends without a click."""
    x = filt(np.r_[x, np.zeros(64)], ("hp", 30, .7))
    top, peak, g = 10 ** ((TOP - .4) / 20), 20 * np.log10(np.max(np.abs(x))), loud - loudness(x)
    for _ in range(5):
        g = min(g, TOP - .4 + hard - peak)      # `hard` dB over the top is all the clipping a sound may get
        y = clip(x * 10 ** (g / 20), top)
        g += loud - loudness(y)
    x = y[:np.flatnonzero(np.abs(y) > np.max(np.abs(y)) * 10 ** (cut / 20))[-1] + 400]
    a, b = 9, min(len(x) // 3, round(SR * fade))
    x[:a] *= np.linspace(0, 1, a + 1)[1:]
    x[-b:] *= np.cos(np.linspace(0, np.pi / 2, b)) ** 2
    return x


def truepeak(path):
    x = np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-f", "f32le", "-"], capture_output=True, check=True).stdout, "<f4").astype(float)
    n = len(x) + 64
    return 20 * np.log10(np.max(np.abs(np.fft.irfft(np.fft.rfft(x, n), 4 * n) * 4)))


def encode(x, path, rate):
    """The codec may push peaks up again, so the finished file is measured and turned down until it fits."""
    for _ in range(5):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-map_metadata", "-1", "-fflags", "+bitexact",
                        "-flags:a", "+bitexact", "-serial_offset", "1", "-ar", str(rate), "-c:a", "libvorbis", "-q:a", "3", str(path)],
                       input=(np.round(x * 2 ** 20) / 2 ** 20).astype("<f4").tobytes(), check=True)
        over = truepeak(path) - TOP
        if over <= 0: return
        x = x * 10 ** (-(over + .05) / 20)


# ================================================================ Shrine: dry, precise, cold
def slash(i, v):
    """A blade of air that is already leaving."""
    d, v = .27, (1, 1.12, .9)[i]
    away = hz(d, (0, 1.8 * v), (.016, 1.2 * v), (.05, .7 * v), (.11, .38 * v), (d, .2 * v))
    front = snap((2.2, 1.7, 2.6)[i], (1400, -12), (3600, -1), (8000, 0), (14000, -6))
    air = rush(away, (800, -26), (2300, -8), (4300, 0), (6800, -4), (11000, -17))
    air = flange(air, line(d, (0, .16), (.05, .3), (d, 1.5)), .75) * lev(d, (0, -5), (.006, -1), (.016, 0), (.045, -5), (.09, -14), (.15, -26), (.21, -40), (d, -64))
    edge = rush(away * (1, 1.07, .95)[i], (2700, -30), (2950, 0), (3200, -30)) * lev(d, (0, -10), (.012, 0), (.06, -9), (.14, -28), (d, -64))
    push = rush(away / 1.5, (170, -14), (380, 0), (760, -12)) * lev(d, (0, -10), (.004, 0), (.03, -8), (.09, -26), (d, -64))
    return stack((0, 0, front), (.0008, -2.5, air), (.002, -13, edge), (.0005, -6, push))


def cut(i, v):
    """A tick of steel, a slice, a soft thud. Flesh and cloth part in little jerks, not in one smooth hiss."""
    v, n = (1, 1.12, .91)[i], .07
    bite = rush(hz(n, (0, 1.5 * v), (.02, .9 * v), (n, .45 * v)), (700, -16), (2300, 0), (5200, -4), (10000, -16)) * lev(n, (0, -9), (.003, 0), (.014, -6), (.035, -20), (n, -60))
    bite *= .35 + .65 * np.abs(np.sin(phase(hz(n, (0, (260, 300, 235)[i]), (n, 140))) / 2 + 1)) ** 3
    body = thud(.14, 300 * v, 128 * v, .085, 1.8) * lev(.14, (0, -30), (.004, 0), (.14, 0))
    flesh = hiss(.07, (240, -8), (520, 0), (1200, -8)) * lev(.07, (0, -14), (.004, 0), (.02, -12), (.07, -60))
    return stack((0, 0, snap(.8, (2500, -10), (6000, 0), (13000, -3), k=4)), (.0002, -3.5, steel(2080 * v, .15, 1.35)), (.0012, -4, bite), (.004, -7, body), (.005, -8, flesh))


def cleave(i, v):
    """Ten cuts in a blink, left and right and ever closer together, then the one that goes through (tick 3)."""
    v = (1, .92)[i]
    gaps = np.linspace(19.5, 10.5, 9) * rng.uniform(.9, 1.1, 9)
    layers = []
    for k, t in enumerate(np.r_[0, np.cumsum(gaps)] * .134 / gaps.sum()):
        f = v * (1.16 if k % 2 else .88) * (1 + .035 * k) * rng.uniform(.97, 1.03)
        slice_ = rush(hz(.03, (0, 1.5 * f), (.03, .8 * f)), (900, -14), (2600, 0), (6000, -4), (11000, -14)) * lev(.03, (0, 0), (.007, -6), (.018, -24), (.03, -60))
        layers.append((t, -8 + .35 * k + rng.uniform(-1.2, 1.2), stack((0, -1, snap(.4, (2500, -8), (7000, 0), k=4)), (.0002, -8, steel(1900 * f, .05, .35)), (.0004, 0, slice_), (.001, -8, thud(.03, 260 * f, 150 * f, .03)))))
    n = .13
    crunch = rush(hz(n, (0, 1.2 * v), (n, .7 * v)), (230, -6), (520, 0), (1400, -4), (3200, -13)) * lev(n, (0, 0), (.02, -3), (.06, -18), (n, -60))
    crunch = drive(crunch * (.35 + .65 * np.abs(np.sin(phase(hz(n, (0, 190), (n, 90))) / 2 + 1)) ** 2), 2.4)
    chop = stack((0, -1, snap(2.4, (300, -4), (1200, 0), (4500, -1), (11000, -8), k=4)), (0, -2, thud(.3, 290 * v, 88 * v, .2, 3.2)), (.001, 0, crunch), (.001, -8, steel(1180 * v, .32, 3.4)))
    return stack(*layers, (.15, 0, chop))


def spiderweb(i, v):
    """The blade goes into the floor, then the floor gives way in three steps (ticks 2, 4, 6), each lower and wider, and stones come down."""
    d = .95
    bite = stack((0, -3, snap(.8, (1200, -6), (3500, 0), (9000, -5), k=4)), (0, -9, steel(1500, .09, .8)), (0, 0, thud(.12, 240, 105, .08)),
                 (.001, -4, hiss(.05, (500, -10), (1800, 0), (5000, -8)) * lev(.05, (0, 0), (.012, -10), (.05, -60))))
    layers = [(0, -8, bite)]
    for k, (t, f, fall, low, g) in enumerate(((.1, 2600, .011, 175, -4), (.2, 1650, .019, 132, -2), (.3, 1000, .034, 94, 0))):
        split = drive(fracture(.26, f, fall, 5200 - 900 * k), 2.6)
        gap = hiss(.2, (f * .2, -8), (f * .55, 0), (f * 1.6, -10)) * lev(.2, (0, -4), (.006, 0), (.05 + .03 * k, -16), (.2, -60))
        layers.append((t, g, stack((0, 0, split), (0, -3, snap(1.6 + .6 * k, (f * .5, -3), (f * 1.4, 0), (f * 4, -5), k=4)), (.001, -8 + k, thud(.3, low * 2.4, low, .12 + .06 * k, 2.8)), (.002, -9 + k, gap))))
    m = moments(.32, line(.32, (0, 90), (.32, 420)))
    run = filt(shocks(.32, m, rng.uniform(.00006, .00016, len(m)), heavy(len(m), .8)), ("pk", 3100, 2, 12), ("hp", 900, .7))
    falls = rubble(d - .33, 20, (620, 3600), (0, .3)) * lev(d - .33, (0, -7), (.08, 0), (.34, -5), (d - .33, -26))
    dust = hiss(d - .3, (140, -4), (320, 0), (900, -12)) * lev(d - .3, (0, -20), (.06, 0), (.3, -12), (d - .3, -60))
    return drive(stack(*layers, (.01, -20, run), (.33, -8, falls), (.3, -18, dust)), 2)


# ---------------------------------------------------------------- Fuga: the only heat Shrine has
def fuga_charge(i, v):
    """Fire drawn in and pulled tight like a bow. The release comes at 1.5 s, so the last moment only trembles."""
    d, end = 1.5, 1.33
    swell = lev(d, (0, -30), (.2, -21), (.7, -11), (1.1, -4), (end, 0), (end + .035, -34), (d, -60))
    late = lambda g: lev(d, (0, g), (end, 0))
    fire = rush(hz(d, (0, .55), (end, 1.8), (d, 1.8)), (80, -14), (210, 0), (650, -4), (2000, -14)) * flutter(hz(d, (0, 6), (end, 30), (d, 30)), .42)
    draw = rush(hz(d, (0, .5), (end, 2.7), (d, 2.7)), (450, -20), (1000, 0), (2300, -6), (5200, -20))
    # the bow creaks, faster and higher as the string tightens
    slips = np.cumsum(hz(d, (0, 19), (.6, 36), (end, 118), (d, 118)) * wander(d, 25, .2)) / SR
    m = np.flatnonzero(np.diff(np.floor(slips)) > 0) / SR
    creak = shocks(d, m, rng.uniform(.0002, .0005, len(m)), heavy(len(m), .35))
    creak = morph(creak, lambda u: (("pk", 480 * 1.7 ** u, 5, 20), ("pk", 1020 * 1.7 ** u, 6, 18), ("pk", 1830 * 1.7 ** u, 6, 14), ("hp", 260, .7), ("lp", 5200, .7))) * wander(d, 9, .3)
    hum = drive(tone(hz(d, (0, 82), (.5, 98), (end, 220), (d, 226)), 1, .7, .5, .3, .2) * (1 + .3 * np.sin(phase(hz(d, (0, 5), (end, 19), (d, 19))))), 1.6)
    embers = crackle(d, hz(d, (0, 9), (end, 60), (d, 25)))
    held = rush(hz(d, (0, 1), (d, 1.04)), (1560, -30), (1660, 0), (1760, -30)) * (1 + .35 * np.sin(phase(np.full(round(SR * d), 13.))))
    held *= lev(d, (0, -60), (end - .15, -30), (end, -6), (end + .09, 0), (d - .02, -14), (d, -40))
    last = crackle(d, line(d, (0, 0), (end, 0), (end + .01, 28), (d, 14)))
    return stack((0, -1, fire * swell), (0, -3, draw * swell * late(-10)), (0, -4, creak * swell * late(7)), (0, -10, hum * swell), (0, -9, embers * swell * late(9)), (0, -30, held), (0, -27, last))


def fuga_release(i, v):
    """The string lets go and a roar leaves with it."""
    d = .95
    string = drive(tone(hz(.3, (0, 560), (.012, 330), (.06, 165), (.3, 92)), 1, .6, .4, .25, .15) * np.exp(-6.91 * T(.3) / .2), 3)
    roar = rush(hz(d, (0, 1.7), (.05, 1.25), (.3, .6), (d, .28)), (120, -8), (330, 0), (1100, -2), (3300, -8), (9000, -20)) * flutter(hz(d, (0, 62), (d, 16)), .3)
    roar = drive(roar * lev(d, (0, -14), (.008, 0), (.05, -1), (.16, -9), (.36, -20), (.65, -36), (d, -62)), 2.2)
    leave = rush(hz(d, (0, 2.1), (.04, 1.5), (.2, .7), (d, .25)), (900, -22), (2300, 0), (4200, -9), (8000, -22)) * lev(d, (0, -10), (.01, 0), (.09, -8), (.25, -24), (d, -64))
    tear = tearing(d, line(d, (0, 420), (.3, 160), (d, 20)), (0, 30), (d, 12)) * lev(d, (0, -10), (.03, 0), (.2, -10), (.6, -34), (d, -62))
    return stack((0, 0, snap(2.6, (500, -4), (1800, 0), (6000, -2), (12000, -9))), (0, -3, string), (.001, 0, roar), (.001, -6, leave), (.002, -5, tear), (0, -4, thud(.36, 210, 66, .28)))


def fuga_blast(i, v):
    """Crack, boom; the air rushes back in, and then the whole thing blooms and burns."""
    d = 2.1
    sub, over = boom(1.6, 135, 41, .95, .05, 2.6, .08)
    push = lev(1.6, (0, 0), (.045, -1), (.11, -8), (.165, 0), (1.6, 0))
    crack = stack((0, 0, snap(3.4, (250, -2), (900, 0), (3500, 0), (12000, -8), k=5)), (0, -1, shocks(.03, [0, .0021], [.0018, .0006], [1, .6])),
                  (.0125, -5, snap(3.5, (250, -2), (1100, 0), (4000, -5), k=5)), (.031, -11, snap(6, (250, 0), (1000, 0), (3000, -7), k=4)))
    ball = rush(hz(d, (0, 1.8), (.1, .85), (.19, 1.25), (.5, .75), (d, .4)), (110, -5), (260, 0), (900, -2), (2600, -8), (8000, -23)) * flutter(hz(d, (0, 34), (.4, 20), (d, 7)), .38)
    ball = drive(ball * lev(d, (0, -10), (.012, -5), (.05, -14), (.105, -24), (.15, -9), (.185, 0), (.33, -3), (.7, -14), (1.3, -30), (d, -62)), 2.4)
    tear = tearing(d, hz(d, (0, 520), (.4, 300), (1.2, 110), (d, 40)), (0, 24), (d, 7))
    tear = drive(tear * lev(d, (0, -40), (.08, -24), (.13, -12), (.19, 0), (.5, -3), (1, -14), (1.6, -32), (d, -64)), 2.2)
    embers = crackle(d, line(d, (0, 0), (.3, 20), (.7, 75), (1.4, 30), (d, 6))) * lev(d, (0, -10), (.6, 0), (1.4, -9), (d, -26))
    x = stack((0, 0, crack), (.001, -6, sub * push), (.001, -6, over * push), (.001, -4, ball), (0, -5, tear), (0, -18, embers))
    return space(x, ((93, -17), (171, -19), (290, -24)), 1.1, -22, ((90, 0), (400, -4), (1600, -16)), pad=.1)


# ================================================================ Boogie Woogie: warm, human, a little cheeky
def clap(i, v):
    """Two palms: finger tips, fingers, palms and the air pressed out between them arrive one after the other, then a small bright room."""
    f, d = (1190, 1050)[i], .05
    hands = np.zeros(round(SR * d))
    for ms, a in (((0, .6), (1.3, .8), (3.1, .66), (5, 1), (8.1, .66), (12.4, .4)), ((0, .72), (1.9, .56), (3.6, .86), (6.3, 1), (9, .58), (14.2, .36)))[i]:
        m = len(hands) - round(ms / 1000 * SR)
        raw, w = rng.standard_normal(m) * np.exp(-T(d)[:m] / rng.uniform(.0009, .0016)), rng.uniform(.92, 1.09)      # each contact shuts another pocket of air
        b = sum(g * unit(filt(raw, ("bp", f * r * w, q))) for r, q, g in ((1, 3.2, 1), (1.63, 3.6, .8), (2.5, 3.4, .55)))
        hands[-m:] += a * unit(unit(b) + .4 * unit(filt(raw, ("hp", 3200, .7), ("lp", 9500, .7))))
    pocket = ring(d, (f * .37, 0, .03), (f * .52, -4, .024)) * np.minimum(1, T(d) / .0008)      # the warm "pock" of cupped palms
    x = filt(drive(stack((0, 0, hands), (.0035, -12, pocket)), 2.6), ("pk", f * 1.25, .8, 4), ("lp", 7200, .6))
    return space(x, ((7.3, -15), (11.9, -14), (17.1, -15), (22.7, -17), (29.9, -19), (38.3, -22), (47.1, -24)), .32, -13, ((500, -12), (1300, -2), (3500, 0), (8500, -9)))


def swap(i, v):
    """Right behind the clap: air sucked in, a pop, and a note that comes out on the other side."""
    d, t = .27, .084
    suck = rush(hz(t + .004, (0, .4), (t, 2.3)), (420, -16), (1150, 0), (2700, -7), (6000, -20)) * lev(t + .004, (0, -36), (.045, -12), (t, 0), (t + .004, -50))
    flip = lambda a, b: tone(hz(d, (0, a * 1.03), (.066, a), (.1, b), (d, b * .985)), 1, .32, .1) * lev(d, (0, -40), (.05, -12), (t, -2), (t + .01, 0), (.15, -14), (d, -56))
    pop = tone(hz(.05, (0, 330), (.012, 760), (.05, 980)), 1, .3, .12) * np.minimum(1, T(.05) / .0006) * np.exp(-T(.05) / .0085)
    air = rush(hz(.18, (0, 1.4), (.18, .5)), (500, -10), (1400, 0), (3600, -10)) * lev(.18, (0, 0), (.03, -10), (.18, -60))
    x = stack((0, -4, suck), (0, -5, flip(415, 659)), (0, -14, flip(659, 415)), (t, 0, pop), (t, -5, snap(.7, (900, -6), (2500, 0), (7000, -6))), (t, -13, air))
    return space(x, ((9, -17), (16, -19), (25, -22)))


def pebble(i, v):
    f = (2350, 1900)[i]
    g = stone(f, 1.1)
    if i == 0: return stack((0, -4, snap(.35, (2500, -4), (6000, 0), (11000, -4))), (.0009, 0, g), (.034, -13, stone(f * 1.04, .8)))     # flicked off a nail
    return stack((0, -9, snap(.5, (900, 0), (3000, -2), (8000, -9))), (0, 0, g), (.047, -9, g), (.079, -17, g))      # knocked, and it hops


# ================================================================ Flyhead acid: wet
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


# ================================================================ Infinity: stillness, glass, no weight
def infinity_catch(i, v):
    """Something flies, flutters, slows, and is not moving any more."""
    d, f = (.46, .5, .43)[i], (1174.7, 880, 1318.5)[i]
    speed = np.exp(-T(d) / (.105, .125, .095)[i])
    beat = 1 - .75 * np.minimum(1, speed * 1.5 + .25) * (.5 + .5 * np.cos(phase(52 * speed) + 2))
    glass = ring(d, (f, 0, 9), (f * 1.004, -7, 9), (f * 2.02, -9, .5), (f * 3.41, -17, .3), bend=.44 + .56 * speed)
    glass *= beat * lev(d, (0, -44), (.012, -3), (.03, 0), (.12, -5), (.26, -18), (d - .06, -40), (d, -64))
    air = rush(.25 + 1.1 * speed, (1300, -12), (3000, 0), (5600, -8), (9000, -20)) * (.4 + .6 * beat) * lev(d, (0, -20), (.008, 0), (.06, -6), (.2, -26), (d, -64))
    return space(stack((0, 0, glass), (0, -6, air)), ((13, -20), (29, -24)))


def infinity_fizzle(i, v):
    """A light that goes out: glass dust, ever less of it."""
    d = .42
    dust = []
    for t in moments(d, hz(d, (0, 210), (.1, 90), (d, 14))):
        f = np.exp(rng.uniform(np.log(2600), np.log(8600))) * (1 - .8 * t)
        dust.append((t, rng.uniform(.25, 1), ring(.045, (f, 0, rng.uniform(.012, .034)), (f * 1.51, -8, .012))))
    dust = place(d, dust) * lev(d, (0, 0), (.08, -3), (.25, -16), (d, -44))
    puff = rush(hz(d, (0, 1.6), (.12, .8), (d, .4)), (800, -12), (2300, 0), (5000, -9)) * lev(d, (0, -9), (.006, 0), (.05, -10), (.18, -34), (d, -64))
    return stack((0, 0, dust), (0, -5, puff), (0, -8, ring(.2, (1760, 0, .11), (2640, -7, .07), bend=hz(.2, (0, 1.2), (.05, .8), (.2, .45)))))


# ================================================================ Black Flash
def flash_near(i, v):
    """The same spark, and nothing behind it."""
    x = arcs(.21, *(((0, .022, 0), (.05, .045, -3), (.118, .02, -8), (.16, .03, -13)), ((0, .03, 0), (.041, .018, -5), (.083, .05, -4), (.158, .025, -13)))[i])
    return filt(stack((0, -2, snap(.5, (1500, -6), (4200, 0), (11000, -4), k=4)), (0, 0, x)), ("hp", 1150, .8), ("hp", 700, .7))


def black_flash(i, v):
    """A crack and a gasp, two ticks in which nothing moves, and then the blow goes through."""
    d, t = 1.32, .106
    n = d - t
    crack = stack((0, 0, snap(2.6, (350, -6), (1300, 0), (4500, 0), (12000, -6), k=5)), (0, -1, shocks(.012, [0, .0021, .0046], [.0007, .0004, .00025], [1, .7, .5])), (.001, -5, arcs(.017, (0, .017, 0))))
    gasp = rush(hz(.03, (0, .5), (.03, 2.2)), (350, -12), (1200, 0), (3200, -6), (8000, -20)) * lev(.03, (0, -30), (.015, -12), (.0285, 0), (.03, -50))
    # what a phone plays of the blow: space splits between 1 and 4 kHz, and once more, and once more, each time further away
    split = lambda ms: snap(ms, (650, -9), (1150, 0), (3600, 0), (7000, -9), k=6)
    rip = stack((0, 0, split(11)), ((.019, .023)[i], -3, split(8)), ((.047, .041)[i], -7, split(7)))
    knock = drive(ring(.3, (187, 0, .13), (263, 0, .12), (391, 0, .11), (587, -2, .09), (881, -4, .07)), 4)
    body = drive(rush(hz(.4, (0, 1.6), (.1, .9), (.4, .5)), (230, -4), (500, 0), (1600, -1), (4200, -8), (9000, -24)) * lev(.4, (0, 0), (.02, -3), (.07, -12), (.16, -24), (.4, -60)), 2.4)
    sub, over = boom(.9, (178, 163)[i], 46, .55, .05, 3, .05)
    torn = arcs(.85, (.03, .055, 0), (.1, .07, 0), (.185, .035, -2), (.235, .08, -3), (.335, .03, -6), (.385, .06, -7), (.49, .03, -10), (.56, .05, -12), (.7, .03, -17))
    # a dark, wrong bell: every partial is a pair that beats, and the whole thing sags as if it were heavy
    f = (311, 294)[i]
    modes = ((1, -5, 1.7), (1.506, -2, 1.6), (2.31, 0, 1.5), (3.27, 0, 1.35), (4.62, -1, 1.1), (6.18, -4, .85), (8.31, -8, .55))
    bell = ring(n, *((f * r * s, g - 2 * (s > 1), t60) for r, g, t60 in modes for s in (1, 1.0055)), bend=hz(n, (0, 1.03), (.12, 1), (n, .975))) * lev(n, (0, -10), (.02, 0), (n, 0))
    wake = rush(hz(n, (0, 1), (n, .4)), (110, -4), (280, 0), (900, -9), (2600, -22)) * lev(n, (0, -20), (.05, -3), (.12, 0), (.45, -14), (n, -60))
    # the first hundredth of a second belongs to the split alone; the weight comes in right behind it
    late = lambda x: x * np.minimum(1, .2 + T(len(x) / SR) / .014)
    blow = stack((0, 0, rip), (.002, -8, late(knock)), (.002, -10, late(sub)), (.002, -12, late(over)), (.003, -9, late(body)), (.002, -5, torn), (0, -10, bell), (0, -20, wake))
    return stack((0, -2, crack), (.0025, -12, gasp), (t, 0, space(blow, (), .7, -26, ((160, 0), (700, -3), (2400, -14)), pad=0)))


# ================================================================ Lurker: a heap of stone that breathes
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


# ================================================================ Limitless and the rest of v0.1
# These are built a little differently: raw layers at their own gains.
def noise(d): return rng.uniform(-1, 1, len(T(d)))
def sweep(f): return np.sin(phase(f))
def glide(d, a, b, p=1.): return a * (b / a) ** ((T(d) / d) ** p)
def decay(d, k, attack=.003): return np.minimum(1, T(d) / attack) * np.exp(-T(d) * k)
def swell(d, p=2., tail=.02): return (T(d) / d) ** p * np.minimum(1, (d - T(d)) / tail)
def hann(d): return np.sin(np.pi * T(d) / d) ** 2
def soft(x, k=1.5): return np.tanh(x * k) / np.tanh(k)
def glass(d, base, k): return sum(sweep(np.full(len(T(d)), base * r)) * decay(d, k * (1 + .4 * j), .004) / (1 + j) for j, r in enumerate((1, 2.02, 3.41)))


def band(x, lo, hi):
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(np.fft.rfft(x) / (1 + (max(lo, 1) / np.maximum(f, 1)) ** 6) / (1 + (f / hi) ** 6), len(x))


def moving(x, lo, hi, width=1.6, blocks=48):
    """Noise whose band glides from lo to hi."""
    w = max(256, 2 * len(x) // blocks)
    out, win = np.zeros(len(x) + 2 * w), np.hanning(w)
    for s in range(0, len(x), w // 2):
        c, part = lo * (hi / lo) ** (s / len(x)), x[s:s + w]
        out[s:s + w] += band(np.pad(part, (0, w - len(part))) * win, c / width, c * width)
    return out[:len(x)]


def mix(*parts):
    """(signal, start in seconds, gain). Every layer closes softly, so that none of them clicks when it ends."""
    out = np.zeros(max(len(s) + int(a * SR) for s, a, _ in parts))
    for s, a, g in parts:
        i, e = int(a * SR), min(len(s) // 4, SR // 100)
        out[i:i + len(s)] += s * g * np.r_[np.ones(len(s) - e), np.cos(np.linspace(0, np.pi / 2, e)) ** 2]
    return out


def room(x, size=.5, wet=.25):
    ir = band(noise(size), 120, 3200) * np.exp(-T(size) * 7 / size)
    n = len(x) + len(ir)
    return np.pad(x, (0, len(ir))) + wet * np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir / np.sqrt(np.sum(ir ** 2)), n), n)


def thump(d=.35, a=140, b=38, k=11):
    ph = phase(glide(d, a, b, .35))
    return (np.sin(ph) + .45 * np.sin(2 * ph) + .25 * np.sin(3 * ph)) * decay(d, k)


def phone(x, k):
    """Adds the driven overtones of the bass where a phone speaker works."""
    return x * .8 + k * band(np.tanh(x / np.max(np.abs(x)) * 6), 220, 1800)


def blue_cast(i, v):
    """Air drawn inward, rising to a stop."""
    d = .62
    return room(mix((moving(noise(d), 260 * v, 2600 * v) * swell(d, 1.8), 0, 1.6), (sweep(glide(d, 70 * v, 330 * v, 1.6)) * swell(d, 1.4), 0, .5), (sweep(glide(d, 141 * v, 668 * v, 1.6)) * swell(d, 2.2), 0, .22)), .35, .2)


def blue_collapse(i, v):
    """The last gulp of air, one tick long, then everything arrives in the same spot at once."""
    n = .05
    gulp = rush(hz(n, (0, .7), (n, 2)), (400, -12), (1200, 0), (3400, -6), (8000, -20)) * lev(n, (0, -24), (n - .004, 0), (n, -40))
    crush = drive(rush(hz(.3, (0, 1.3 * v), (.3, .5 * v)), (180, -4), (480, 0), (1500, -5), (4500, -15)) * lev(.3, (0, 0), (.015, -2), (.07, -14), (.3, -60)), 2.4)
    note = tone(hz(.34, (0, 1500 * v), (.34, 400 * v)), 1, .25) * lev(.34, (0, -10), (.008, 0), (.34, -56))
    x = stack((0, -9, gulp), (n, -1, snap(2.2, (400, -4), (1500, 0), (5000, -4), (11000, -14), k=4)), (n, -3, thud(.42, 250 * v, 66, .3, 3)), (n, 0, crush), (n, -14, note), (n + .002, -9, fracture(.22, 1500 * v, .016, 3000)))
    return space(x, ((23, -20), (41, -22)), 1., -17, ((160, -2), (600, 0), (2400, -10)), pad=.59)


def red_charge(i, v):
    d = .3
    return mix((sweep(glide(d, 190 * v, 940 * v, 1.4)) * swell(d, 1.3, .006), 0, .6), (moving(noise(d), 900, 4200) * swell(d, 2, .006), 0, .9), (sweep(glide(d, 97 * v, 210 * v)) * swell(d, 1, .006), 0, .4))
def red_release(i, v): return room(mix((moving(noise(.3), 3800 * v, 500) * decay(.3, 13, .001), 0, 2.2), (thump(.22, 320 * v, 90, 18), 0, .9)), .3, .2)


def red_impact(i, v):
    """Repulsion: a crack, a body blow, and everything thrown outward."""
    sub, over = boom(.85, 200 * v, 50, .55, .045, 2.4, .035)
    burst = drive(rush(hz(.6, (0, 1.6 * v), (.12, .9), (.6, .5)), (170, -5), (420, 0), (1300, -2), (4000, -9), (9000, -22)) * lev(.6, (0, -1), (.012, 0), (.06, -8), (.2, -21), (.6, -60)), 2.4)
    flung = tone(hz(.3, (0, 940 * v), (.3, 170)), 1, .3, .1) * lev(.3, (0, -8), (.006, 0), (.3, -54))      # the red tone of the charge, falling this time
    roll = rush(hz(1.1, (0, 1), (1.1, .5)), (100, -3), (260, 0), (800, -8), (2400, -22)) * lev(1.1, (0, -26), (.07, 0), (.3, -9), (1.1, -60))
    x = stack((0, 0, snap(3, (300, -3), (1100, 0), (4000, 0), (11000, -8), k=5)), (.0095, -7, snap(3, (400, -2), (1500, 0), (5000, -5), k=4)), (0, -8, sub), (0, -8, over), (0, 0, burst), (0, -12, flung), (.02, -10, roll))
    return space(x, ((61, -20), (107, -23)), .7, -21, ((130, 0), (500, -3), (2000, -14)), pad=.33)


def purple_charge(i, v):
    """The blue tone falls, the red tone rises, their beating slows until they agree, then a cut."""
    d = 1.28
    lo, hi = glide(d, 196, 147, 1.3), glide(d, 104, 146.2, 1.3)
    body = (tone(lo, 1, .5, .25, .12) + tone(hi, 1, .5, .3, .15)) * (.75 + .25 * np.sin(phase(glide(d, 5, 16))))
    return mix((body * (.15 + .85 * (T(d) / d) ** 1.4) * np.minimum(1, (d - T(d)) / .015), 0, .35), (moving(noise(d), 300, 2800) * swell(d, 2.6, .012), 0, 1.1))
def purple_merge(i, v):  # one thin note swallowed; what follows is silence
    d = .16
    return mix((sweep(glide(d, 1760, 2349)) * swell(d, .8, .05), 0, .5), (sweep(glide(d, 880, 587)) * swell(d, 1.4, .02), 0, .5))


def purple_beam(i, v):
    """The loudest thing there is: a hollow chord inside a roar, and the space it leaves behind."""
    d = 1.5
    sub, over = boom(1.1, 235, 38, .85, .06, 2.8, .12)
    chord = sum(tone(f * (1 + .002 * np.sin(9 * T(d))), 1, .6, .45, .3, .2, .12) for f in (73.4, 110.4, 146.8, 220.9))
    chord = filt(drive(chord * lev(d, (0, -10), (.012, 0), (.3, -4), (.8, -20), (1.2, -38), (d, -62)), 3.5), ("pk", 620, .7, 6))
    beat = .45 + .55 * np.sin(phase(hz(d, (0, 34), (d, 24))) / 2) ** 2
    roar = drive(rush(hz(d, (0, 1.5), (.15, 1), (d, .5)), (120, -3), (330, 0), (1100, -2), (3200, -8), (8000, -20)) * beat * lev(d, (0, -4), (.01, 0), (.3, -3), (.8, -18), (1.2, -36), (d, -62)), 2.4)
    tear = rush(hz(.5, (0, 2.6), (.5, .5)), (800, -14), (2000, 0), (4000, -6), (9000, -20)) * lev(.5, (0, 0), (.1, -7), (.5, -60))
    x = stack((0, -1, snap(4, (250, -3), (1000, 0), (4200, 0), (11000, -8), k=5)), (0, -9, sub), (0, -9, over), (0, -2, chord), (0, 0, roar), (0, -4, tear))
    return space(drive(x, 2.2), ((83, -17), (149, -20)), .9, -17, ((110, 0), (500, -2), (2000, -12)), pad=.4)


def purple_end(i, v):
    """Where the beam stops, a piece of the world is missing: a blow, then air falling into the hole."""
    sub, over = boom(.7, 170, 42, .5, .05, 2.6, .05)
    burst = drive(rush(hz(.7, (0, 1.7), (.7, .4)), (150, -4), (420, 0), (1500, -2), (4500, -9), (9000, -22)) * lev(.7, (0, -2), (.01, 0), (.08, -6), (.3, -20), (.7, -60)), 2.4)
    hole = rush(hz(.9, (0, .6), (.35, 1.2), (.9, .5)), (230, -8), (600, 0), (1600, -7), (4000, -22)) * lev(.9, (0, -40), (.12, -10), (.3, 0), (.9, -58))
    x = stack((0, 0, snap(3.4, (280, -3), (1000, 0), (3800, -1), (10000, -9), k=5)), (0, -7, sub), (0, -7, over), (0, 0, burst), (0, -12, hole))
    return space(x, ((71, -17), (127, -20)), 1.3, -15, ((130, -1), (500, 0), (2000, -10)), pad=.5)


def infinity_on(i, v):
    d = .8
    return room(mix((sweep(glide(d, 392, 588, .6)) * hann(d), 0, .5), (sweep(glide(d, 394.5, 590, .6)) * hann(d), 0, .4), (glass(.6, 1176, 7), .32, .22)), .8, .5)
def infinity_off(i, v):
    d = .55
    return room(mix((sweep(glide(d, 588, 330, .7)) * hann(d), 0, .5), (sweep(glide(d, 585.5, 331.5, .7)) * hann(d), 0, .4)), .7, .45)
def infinity_hum(i, v):
    d = 3.2
    return sum(sweep(np.full(len(T(d)), f)) for f in (196, 196.7, 293.8)) * hann(d) + .3 * band(noise(d), 500, 1400) * hann(d)
def infinity_block(i, v):  # a soft stop, then water-glass
    return room(mix((thump(.14, 260 * v, 130, 28), 0, .55), (glass(.55, 880 * v, 9), .015, .5), (glass(.5, 1318 * v, 11), .09, .28), (glass(.5, 1760 * v, 13), .17, .16)), .7, .4)
def dash(i, v):
    d = .3
    return mix((moving(noise(d), 500 * v, 2200 * v) * hann(d) ** .8, 0, 1.6), (thump(.12, 170 * v, 80, 30), 0, .5), (band(noise(.08), 300, 1800) * decay(.08, 45), 0, .6))
def warp(i, v):
    return room(mix((sweep(glide(.16, 300, 1250)) * swell(.16, 1.5, .006), 0, .5), (moving(noise(.16), 600, 3800) * swell(.16, 1.5, .006), 0, 1.2), (sweep(glide(.3, 900, 170, .5)) * decay(.3, 14), .19, .6), (moving(noise(.25), 3000, 500) * decay(.25, 15), .19, 1)), .4, .3)


def hit(i, v):
    """Blunt: a smack with weight behind it. No steel in it, that belongs to `cut`."""
    v *= (1, 1.09, .92)[i]
    smack = rush(hz(.09, (0, 1.4 * v), (.09, .6 * v)), (380, -8), (1000, 0), (2700, -5), (7000, -17)) * lev(.09, (0, -2), (.003, 0), (.012, -5), (.035, -19), (.09, -60))
    return stack((0, -1, snap(1.6, (400, -4), (1500, 0), (4200, -3), (9000, -12))), (0, 0, thud(.18, 330 * v, 132 * v, .16, 2.8)), (.001, -2, smack))


def beat(a, k=17): return mix((thump(.22, a, 44, k), 0, 1), (thump(.2, a * .85, 40, k + 3), .19, .7))
def zone_beat(i, v): return phone(beat(130 * v), 1.6)
def zone_end(i, v): return room(mix((sweep(glide(.9, 190, 62)) * decay(.9, 4, .03), 0, .7), (sweep(glide(.9, 383, 122)) * decay(.9, 5, .03), 0, .3), (moving(noise(.9), 1800, 220) * hann(.9), 0, .7)), .6, .35)
def curse_spawn(i, v):
    d = .7
    return room(mix((soft(sweep(glide(d, 82 * v, 128 * v) * (1 + .06 * np.sin(phase(np.full(len(T(d)), 13.))))) * 3) * hann(d), 0, .35), (moving(noise(d), 240, 1300) * swell(d, 1.2, .1), 0, 2)), .6, .35)
def exorcise(i, v):  # crumbles, then air rises and one clean note is left
    d = .85
    grit = band(noise(d) * (rng.random(len(T(d))) > .985), 900, 5200) * decay(d, 5)
    return room(mix((grit, 0, 3.5), (moving(noise(d), 420, 3600) * hann(d), .03, .9), (sweep(glide(.4, 240 * v, 90)) * decay(.4, 11), 0, .4), (glass(.7, 988 * v, 6), .26, .2)), .7, .4)
def grade_up(i, v):  # open fifths climbing, warm rather than shiny
    horn = lambda f, d: tone(np.full(len(T(d)), f), *(h ** -1.7 for h in range(1, 7))) * np.minimum(1, T(d) / .03) * np.exp(-T(d) * 2.6)
    return room(mix((horn(146.8, 1.5), 0, .5), (horn(220, 1.4), .13, .45), (horn(293.7, 1.4), .26, .45), (horn(440, 1.5), .42, .42), (glass(1.1, 1174.7, 4), .42, .13), (thump(.4, 120, 50, 10), 0, .5)), 1.1, .4)
def denied(i, v): return phone(mix((sweep(glide(.1, 210, 170)) * decay(.1, 26), 0, .6), (sweep(glide(.14, 160, 118)) * decay(.14, 22), .085, .6), (band(noise(.2), 400, 1200) * decay(.2, 20), 0, .4)), .3)


# ================================================================ ambience and Flyhead
def amb_heartbeat(i, v): return band(phone(beat(120 * v, 15), 1.), 40, 800)
def amb_drone(i, v):
    d, f = 5.5, 87 * v
    x = sum(np.sin(2 * np.pi * f * r * T(d) + 1.5 * np.sin(2 * np.pi * q * T(d))) * g for r, q, g in ((1, .21, .6), (2.01, .17, .5), (3.02, .29, .45), (4.76, .13, .25)))
    return room((x + 1.4 * moving(noise(d), 260, 420, 1.3)) * hann(d) ** .8, .9, .4)
def amb_hush(i, v):
    d = 3.
    return moving(noise(d), 900, 260, 1.8) * (T(d) / .5).clip(0, 1) * np.exp(-T(d) * 1.5)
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


# ================================================================ tables
# event = (takes, loudness of its loudest 100 ms in dB, blocks it carries[, blocks within which it is at full strength]).
# 0 blocks: heard only inside the head of the player it is played to.
PLAYER = dict(
    blue_cast=(2, -15, 24), blue_collapse=(2, -12.5, 32, 3), red_charge=(1, -17, 24), red_release=(2, -14.5, 24), red_impact=(2, -11, 48, 4),
    purple_charge=(1, -14, 24), purple_merge=(1, -19, 24), purple_beam=(1, -8.5, 64, 8), purple_end=(1, -10, 96, 8),
    infinity_on=(1, -18, 24), infinity_off=(1, -18, 24), infinity_hum=(1, -16, 0), infinity_block=(3, -17, 24), infinity_catch=(3, -20, 16), infinity_fizzle=(1, -20, 16),
    slash=(3, -17, 24), cut=(3, -17.5, 24), cleave=(2, -12.5, 32, 3), spiderweb=(1, -12, 48, 4), fuga_charge=(1, -13, 32, 3), fuga_release=(1, -10.5, 48, 4), fuga_blast=(1, -9.2, 96, 8),
    clap=(2, -13, 32, 3), swap=(1, -16, 24), pebble=(2, -21, 16),
    dash=(3, -17, 24), warp=(1, -15.5, 24), hit=(3, -17.5, 24), flash_near=(2, -20, 16), black_flash=(2, -10, 64, 6), zone_beat=(1, -13, 0), zone_end=(1, -14, 0),
    curse_spawn=(2, -14, 24), exorcise=(3, -14.5, 24), grade_up=(1, -13, 24), denied=(1, -16.5, 0))
AMBIENT = dict(amb_heartbeat=(1, -15, 0), amb_drone=(2, -19, 24), amb_hush=(1, -19, 0))
HOSTILE = dict(
    flyhead_ambient=(3, -16, 24), flyhead_notice=(2, -17, 24), flyhead_snarl=(2, -17, 16), flyhead_bite=(2, -16, 16), flyhead_hurt=(2, -13.5, 24), flyhead_death=(1, -12.5, 24),
    acid_gulp=(1, -15, 24, 3), acid_spit=(1, -14.5, 24), acid_splash=(1, -14, 24), acid_sizzle=(2, -22, 16),
    lurker_ambient=(3, -17, 16), lurker_burst=(1, -11.5, 32, 3), lurker_reach=(2, -16.5, 16), lurker_attack=(1, -13.5, 24), lurker_hurt=(2, -13.5, 24), lurker_death=(1, -13, 24))
DULL = {"infinity_on", "infinity_off", "infinity_hum", "purple_charge", "purple_merge", "zone_beat", "zone_end", "curse_spawn", "denied", "grade_up", *AMBIENT, "flyhead_ambient"}      # nothing above 10 kHz in them
SOUNDS = PLAYER | AMBIENT | HOSTILE
# The game plays these for the curses by itself: event = (sound, volume, lowest and highest pitch).
# "mob.warning" comes when it finds a target, "attack.strong" when it winds up (0.3 s before a Flyhead's bite, 0.4 s before a Lurker's), "attack" when it hits.
# A low pitch also makes a sound longer, so what must end before the hit is never pitched far down.
CURSES = {
    "flyhead": {"ambient": ("flyhead_ambient", .55, .85, 1.2), "mob.warning": ("flyhead_notice", .7, .92, 1.15), "attack.strong": ("flyhead_snarl", .65, .95, 1.15),
                "attack": ("flyhead_bite", .65, .9, 1.15), "hurt": ("flyhead_hurt", .8, .9, 1.2), "death": ("flyhead_death", .9, .9, 1.1)},
    "lurker": {"ambient": ("lurker_ambient", .6, .85, 1.1), "attack.strong": ("lurker_reach", .8, .95, 1.1), "attack": ("lurker_attack", .9, .9, 1.1),
               "hurt": ("lurker_hurt", .85, .9, 1.12), "death": ("lurker_death", 1, .92, 1.05)}}


def take(job):
    global rng
    event, i, folder = job
    rng = np.random.default_rng(zlib.crc32(f"{event}{i}".encode()))
    path = pathlib.Path(folder) / f"{event}{i}.ogg"
    x = globals()[event](i - 1, 1 + (rng.random() - .5) * .12)
    encode(master(x - np.mean(x), SOUNDS[event][1]), path, 22050 if event in DULL else SR)
    return path.stat().st_size


def render(events, folder):
    jobs = [(e, i, folder) for e in events for i in range(1, SOUNDS[e][0] + 1)]
    with ProcessPoolExecutor() as pool: sizes = list(pool.map(take, jobs))
    print(len(jobs), "files,", sum(sizes) // 1024, "KB")
    return {f"{e}{i}.ogg" for e, i, _ in jobs}


def write(path, data):
    part = path.with_suffix(".part")
    part.write_text(json.dumps(data, indent=2) + "\n")
    part.replace(path)


def definitions():
    out = {}
    for category, group in (("player", PLAYER), ("ambient", AMBIENT), ("hostile", HOSTILE)):
        for event, (takes, _, reach, *near) in group.items():
            out[f"jjk.{event}"] = {"category": category, **({"min_distance": near[0] if near else 2, "max_distance": reach} if reach else {}),
                                   "sounds": [{"name": f"sounds/jjk/{event}{i}", "volume": 1.0, "is3D": bool(reach)} for i in range(1, takes + 1)]}
    return {"format_version": "1.14.0", "sound_definitions": out}


def voices():
    event = lambda sound, volume, lo, hi: {"sound": f"jjk.{sound}", "volume": volume, "pitch": [lo, hi]}
    return {"entity_sounds": {"entities": {f"jjk:{who}": {"volume": 1, "pitch": [.9, 1.15], "events": {k: event(*e) for k, e in events.items()}} for who, events in CURSES.items()}}}


if __name__ == "__main__":
    if len(sys.argv) > 1:
        folder, *events = sys.argv[1:]
        if unknown := set(events) - set(SOUNDS): sys.exit(f"no such sound: {', '.join(sorted(unknown))}")
        pathlib.Path(folder).mkdir(parents=True, exist_ok=True)
        render(events or SOUNDS, folder)
    else:
        home = RP / "sounds/jjk"
        home.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as folder:      # the pack is only touched once every sound is done
            files = render(SOUNDS, folder)
            for name in files: shutil.move(f"{folder}/{name}", home / name)
        for old in home.glob("*.ogg"):
            if old.name not in files: old.unlink()
        write(RP / "sounds/sound_definitions.json", definitions())
        write(RP / "sounds.json", voices())

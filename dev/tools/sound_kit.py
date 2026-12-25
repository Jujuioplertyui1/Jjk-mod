"""Toolkit for sounds made from scratch (numpy only): curves, chance, filters, noise, bodies, rooms, mastering, ogg.

Used by make_sounds.py and by the module of each curse (`sounds_<curse>.py`). One function per sound: `name(i, v)` returns the samples of take i
(0, 1, 2 ...) at pitch factor v (0.94 .. 1.06). Everything is drawn with break points: (seconds, dB) for loudness, (seconds, Hz) for pitch,
(Hz, dB) for the colour of a noise. The game is mostly heard through a phone, so weight is written into 150 Hz to 3 kHz as well as into the bass.
"""
import pathlib, subprocess
import numpy as np

RP = pathlib.Path(__file__).resolve().parents[2] / "JJK_RP"
SR = 44100
TOP = -1.  # dBFS, true peak of the finished ogg


class Dice:
    """The random numbers of the take that is being made. Every take has its own seed, so a rerun gives the same files."""
    def __init__(self): self.now = np.random.default_rng(0)
    def __getattr__(self, name): return getattr(self.now, name)


rng = Dice()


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


# ================================================================ raw layers
# Built a little differently from the bodies above: layers at their own gains, put together with mix().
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

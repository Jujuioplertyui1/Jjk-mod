#!/usr/bin/env python3
"""Synthesises every JJK sound from scratch (numpy), encodes mono ogg and writes the sound JSON.

Deterministic apart from the encoder version. Needs ffmpeg with libvorbis. Run: python3 dev/tools/make_sounds.py
"""
import json, pathlib, subprocess, zlib
import numpy as np

RP = pathlib.Path(__file__).resolve().parents[2] / "JJK_RP"
OUT = RP / "sounds/jjk"
OUT.mkdir(parents=True, exist_ok=True)
SR = 44100
rng = np.random.default_rng(0)


# ---------------------------------------------------------------- toolkit
def t(d): return np.arange(int(SR * d)) / SR
def noise(d): return rng.uniform(-1, 1, int(SR * d))
def sweep(f): return np.sin(2 * np.pi * np.cumsum(f) / SR)
def glide(d, a, b, p=1.0): return a * (b / a) ** ((t(d) / d) ** p)
def decay(d, k, attack=.003): x = t(d); return np.minimum(1, x / attack) * np.exp(-x * k)
def swell(d, p=2.0, tail=.02): x = t(d); return (x / d) ** p * np.minimum(1, (d - x) / tail)
def hann(d): return np.sin(np.pi * t(d) / d) ** 2


def band(x, lo, hi):
    """FFT band-pass with soft shoulders."""
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = 1 / (1 + (np.maximum(lo, 1) / np.maximum(f, 1)) ** 6) / (1 + (f / hi) ** 6)
    return np.fft.irfft(np.fft.rfft(x) * g, len(x))


def moving(x, lo, hi, width=1.6, blocks=48):
    """Noise whose band centre glides from lo to hi."""
    w = max(256, 2 * len(x) // blocks)
    out, win = np.zeros(len(x) + 2 * w), np.hanning(w)
    for s in range(0, len(x), w // 2):
        c = lo * (hi / lo) ** (s / len(x))
        seg = np.zeros(w); part = x[s:s + w]; seg[:len(part)] = part
        out[s:s + w] += band(seg * win, c / width, c * width)
    return out[:len(x)]


def mix(*parts):
    """(signal, start seconds, gain)"""
    n = max(len(s) + int(a * SR) for s, a, _ in parts)
    out = np.zeros(n)
    for s, a, g in parts: i = int(a * SR); out[i:i + len(s)] += s * g
    return out


def room(x, size=.5, wet=.25):
    """Short dark reverb: exponentially decaying noise."""
    ir = band(noise(size), 120, 3200) * np.exp(-t(size) * 7 / size)
    ir /= np.sqrt(np.sum(ir ** 2))
    n = len(x) + len(ir)
    return np.pad(x, (0, len(ir))) + wet * np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)


def soft(x, drive=1.5): return np.tanh(x * drive) / np.tanh(drive)


def thump(d=.35, a=140, b=38, k=11):
    """Body plus a 2nd/3rd harmonic so it still reads on a phone speaker."""
    ph = np.cumsum(glide(d, a, b, .35)) / SR * 2 * np.pi
    return (np.sin(ph) + .45 * np.sin(2 * ph) + .25 * np.sin(3 * ph)) * decay(d, k)


def phone(x, k):
    """Bass is felt on headphones but lost on an iPhone speaker: add its driven overtones where the speaker works."""
    return x * .8 + k * band(np.tanh(x / np.max(np.abs(x)) * 6), 220, 1800)


bank, sizes = {}, {}


def save(event, i, x, peak=.8, rate=22050):
    x = np.asarray(x) - np.mean(x)
    f = min(len(x), int(.004 * SR)); x[:f] *= np.linspace(0, 1, f)
    e = min(len(x), int(.02 * SR)); x[-e:] *= np.linspace(1, 0, e)
    x = x / np.max(np.abs(x)) * peak
    name = f"{event}{i}"
    path = OUT / f"{name}.ogg"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-map_metadata", "-1", "-fflags", "+bitexact",
                    "-flags:a", "+bitexact", "-serial_offset", "1", "-ar", str(rate), "-c:a", "libvorbis", "-q:a", "2", str(path)], input=x.astype("<f4").tobytes(), check=True)
    bank.setdefault(event, []).append(name)
    sizes[name] = path.stat().st_size


def takes(event, count, fn, **kw):
    global rng
    for i in range(1, count + 1):
        rng = np.random.default_rng(zlib.crc32(f"{event}{i}".encode()))
        save(event, i, fn(1 + (rng.random() - .5) * .12), **kw)


# ---------------------------------------------------------------- moves
def blue_cast(v):  # air drawn inward, rising to a stop
    d = .62
    return room(mix((moving(noise(d), 260 * v, 2600 * v) * swell(d, 1.8), 0, 1.6), (sweep(glide(d, 70 * v, 330 * v, 1.6)) * swell(d, 1.4), 0, .5),
                    (sweep(glide(d, 141 * v, 668 * v, 1.6)) * swell(d, 2.2), 0, .22)), .35, .2)
def blue_collapse(v):
    s = .16
    return room(mix((moving(noise(s), 700, 3400) * swell(s, 1.5, .004), 0, 1.4), (thump(.4, 210 * v, 52, 10), s, 1), (sweep(glide(.3, 1500 * v, 420)) * decay(.3, 16), s, .2)), .5, .3)
def red_charge(v):
    d = .3
    return mix((sweep(glide(d, 190 * v, 940 * v, 1.4)) * swell(d, 1.3, .006), 0, .6), (moving(noise(d), 900, 4200) * swell(d, 2, .006), 0, .9), (sweep(glide(d, 97 * v, 210 * v)) * swell(d, 1, .006), 0, .4))
def red_release(v):
    return room(mix((moving(noise(.3), 3800 * v, 500) * decay(.3, 13), 0, 2.2), (thump(.22, 320 * v, 90, 18), 0, .9)), .3, .2)
def red_impact(v):
    return room(phone(mix((thump(.6, 190 * v, 42, 7), 0, 1.2), (band(noise(.5), 180, 2400) * decay(.5, 11), 0, 1.6), (band(noise(.09), 2000, 7000) * decay(.09, 50), 0, 1.1), (band(noise(.7), 90, 500) * decay(.7, 5, .05), .05, 1)), 1.5), .7, .3)
def purple_charge(v):  # blue tone falls, red tone rises, their beating slows until they agree, then a cut
    d = 1.28; x = t(d)
    lo, hi = glide(d, 196, 147, 1.3), glide(d, 104, 146.2, 1.3)
    trem = .75 + .25 * np.sin(2 * np.pi * np.cumsum(glide(d, 5, 16)) / SR)
    body = (sweep(lo) + .5 * sweep(2 * lo) + .2 * sweep(3 * lo) + sweep(hi) + .5 * sweep(2 * hi) + .25 * sweep(3 * hi)) * trem
    return mix((body * (.15 + .85 * (x / d) ** 1.4) * np.minimum(1, (d - x) / .015), 0, .35), (moving(noise(d), 300, 2800) * swell(d, 2.6, .012), 0, .9))
def purple_merge(v):  # one thin note swallowed; the rest of the file is the silence
    d = .16
    return mix((sweep(glide(d, 1760, 2349)) * swell(d, .8, .05), 0, .5), (sweep(glide(d, 880, 587)) * swell(d, 1.4, .02), 0, .5))
def purple_beam(v):
    d = 1.1; x = t(d)
    roar = band(noise(d), 110, 1500) * (.5 + .5 * np.sin(2 * np.pi * 31 * x) ** 2) * decay(d, 3.2, .008)
    tone = soft(sum(np.sin(2 * np.pi * f * x * (1 + .002 * np.sin(9 * x))) for f in (73.4, 110.4, 146.8, 220.9)) * .5, 2) * decay(d, 3.4, .006)
    return room(soft(mix((thump(.7, 230, 34, 6), 0, 1.2), (roar, 0, 2.6), (tone, 0, .8), (moving(noise(.45), 5200, 700) * decay(.45, 8), 0, 1.6)), 1.6), .8, .3)
def purple_end(v):
    return room(mix((thump(.45, 150, 40, 9), 0, 1), (moving(noise(.6), 2600, 300) * decay(.6, 7), 0, 1.4)), .8, .45)
def glass(d, base, k): return sum(np.sin(2 * np.pi * base * r * t(d)) * decay(d, k * (1 + .4 * j), .004) / (1 + j) for j, r in enumerate((1, 2.02, 3.41)))
def infinity_on(v):
    d = .8
    return room(mix((sweep(glide(d, 392, 588, .6)) * hann(d), 0, .5), (sweep(glide(d, 394.5, 590, .6)) * hann(d), 0, .4), (glass(.6, 1176, 7), .32, .22)), .8, .5)
def infinity_off(v):
    d = .55
    return room(mix((sweep(glide(d, 588, 330, .7)) * hann(d), 0, .5), (sweep(glide(d, 585.5, 331.5, .7)) * hann(d), 0, .4)), .7, .45)
def infinity_hum(v):
    d = 3.2
    return sum(np.sin(2 * np.pi * f * t(d)) for f in (196, 196.7, 293.8)) * hann(d) + .3 * band(noise(d), 500, 1400) * hann(d)
def infinity_block(v):  # a soft stop, then water-glass
    return room(mix((thump(.14, 260 * v, 130, 28), 0, .55), (glass(.55, 880 * v, 9), .015, .5), (glass(.5, 1318 * v, 11), .09, .28), (glass(.5, 1760 * v, 13), .17, .16)), .7, .4)
def dash(v):
    d = .3
    return mix((moving(noise(d), 500 * v, 2200 * v) * hann(d) ** .8, 0, 1.6), (thump(.12, 170 * v, 80, 30), 0, .5), (band(noise(.08), 300, 1800) * decay(.08, 45), 0, .6))
def warp(v):
    return room(mix((sweep(glide(.16, 300, 1250)) * swell(.16, 1.5, .006), 0, .5), (moving(noise(.16), 600, 3800) * swell(.16, 1.5, .006), 0, 1.2), (sweep(glide(.3, 900, 170, .5)) * decay(.3, 14), .19, .6), (moving(noise(.25), 3000, 500) * decay(.25, 15), .19, 1)), .4, .3)
def hit(v):
    return mix((thump(.16, 230 * v, 85, 24), 0, .9), (band(noise(.07), 700, 4200) * decay(.07, 55), 0, 1.1), (sweep(glide(.09, 1900 * v, 900)) * decay(.09, 45), .004, .16))
def black_flash(v):  # tick, 85 ms of nothing, bass crack torn by electricity
    g = .1; d = .75; x = t(d)
    tear = np.sign(np.sin(2 * np.pi * np.cumsum(90 + 260 * np.abs(band(noise(d), 3, 40)) * 9) / SR)) * (rng.random(len(x)) > .35)
    return room(phone(mix((sweep(glide(.012, 2600, 5200)) * hann(.012), 0, .5), (thump(d, 175 * v, 31, 5.5), g, 1.5), (band(noise(.05), 1200, 9000) * decay(.05, 60, .0008), g, 5),
                         (band(tear, 500, 5200) * decay(d, 10, .001), g, 2), (band(noise(.09), 900, 6000) * decay(.09, 40, .001), g + .11, 2.4), (band(noise(d), 60, 260) * decay(d, 5), g, 1.6)), 2.6), .8, .22)
def beat(a, k=17): return mix((thump(.22, a, 44, k), 0, 1), (thump(.2, a * .85, 40, k + 3), .19, .7))
def zone_beat(v): return phone(beat(130 * v), 1.6)
def zone_end(v): return room(mix((sweep(glide(.9, 190, 62)) * decay(.9, 4, .03), 0, .7), (sweep(glide(.9, 383, 122)) * decay(.9, 5, .03), 0, .3), (moving(noise(.9), 1800, 220) * hann(.9), 0, .7)), .6, .35)
def curse_spawn(v):
    d = .7; x = t(d); vib = 1 + .06 * np.sin(2 * np.pi * 13 * x)
    return room(mix((soft(sweep(glide(d, 82 * v, 128 * v) * vib) * 3) * hann(d), 0, .35), (moving(noise(d), 240, 1300) * swell(d, 1.2, .1), 0, 1.6)), .6, .35)
def exorcise(v):  # crumbles, then air rises and one clean note is left
    d = .85
    grit = band(noise(d) * (rng.random(int(SR * d)) > .985), 900, 5200) * decay(d, 5)
    return room(mix((grit, 0, 3.5), (moving(noise(d), 420, 3600) * hann(d), .03, .9), (sweep(glide(.4, 240 * v, 90)) * decay(.4, 11), 0, .4), (glass(.7, 988 * v, 6), .26, .2)), .7, .4)
def grade_up(v):  # open fifths climbing, warm rather than shiny
    def horn(f, d): x = t(d); return sum(np.sin(2 * np.pi * f * h * x) / h ** 1.7 for h in range(1, 7)) * np.minimum(1, x / .03) * np.exp(-x * 2.6)
    return room(mix((horn(146.8, 1.5), 0, .5), (horn(220, 1.4), .13, .45), (horn(293.7, 1.4), .26, .45), (horn(440, 1.5), .42, .42), (glass(1.1, 1174.7, 4), .42, .13), (thump(.4, 120, 50, 10), 0, .5)), 1.1, .4)
def denied(v): return mix((sweep(glide(.1, 210, 170)) * decay(.1, 26), 0, .6), (sweep(glide(.14, 160, 118)) * decay(.14, 22), .085, .6), (band(noise(.2), 400, 1200) * decay(.2, 20), 0, .4))


# ---------------------------------------------------------------- ambience and Flyhead
def amb_heartbeat(v): return band(phone(beat(120 * v, 15), 1.0), 40, 800)
def amb_drone(v):
    d = 5.5; x = t(d); f = 87 * v
    s = sum(np.sin(2 * np.pi * f * r * x + 1.5 * np.sin(2 * np.pi * q * x)) * g for r, q, g in ((1, .21, .6), (2.01, .17, .5), (3.02, .29, .45), (4.76, .13, .25)))
    return room((s + 1.4 * moving(noise(d), 260, 420, 1.3)) * hann(d) ** .8, .9, .4)
def amb_hush(v):
    d = 3.0
    return moving(noise(d), 900, 260, 1.8) * (t(d) / .5).clip(0, 1) * np.exp(-t(d) * 1.5)
def wings(d, f, jitter=.05):
    x = t(d); w = f * (1 + jitter * np.sin(2 * np.pi * 7 * x) + .6 * jitter * band(noise(d), 1, 25) * 6)
    ph = 2 * np.pi * np.cumsum(w) / SR
    return soft(np.sin(ph) + .6 * np.sin(2 * ph + .4) + .3 * np.sin(3 * ph), 2.2) * (.7 + .3 * np.sin(2 * np.pi * 23 * x))
def flyhead_ambient(v):
    d = .75 + .35 * rng.random(); x = t(d)
    voice = soft(sweep(230 * v * (1 + .25 * np.sin(2 * np.pi * (2.2 + rng.random()) * x))) * 2.5, 1.5)
    return room(mix((band(wings(d, 158 * v), 200, 3200) * hann(d) ** .7, 0, .7), (band(voice * noise(d), 500, 1700) * hann(d) ** 2, 0, .8)), .25, .12)
def flyhead_hurt(v):
    d = .26; x = t(d)
    return mix((band(soft(sweep(glide(d, 760 * v, 390 * v, .6) * (1 + .08 * np.sin(2 * np.pi * 62 * x))) * 3), 350, 4200) * decay(d, 9, .006), 0, .8), (band(wings(d, 210 * v, .12), 300, 3000) * decay(d, 9), 0, .5))
def flyhead_death(v):
    d = .75
    return room(mix((band(soft(sweep(glide(d, 620 * v, 120 * v, .8) * (1 + .1 * np.sin(2 * np.pi * 38 * t(d)))) * 3), 200, 3600) * decay(d, 4.5, .008), 0, .8), (band(wings(d, 170, .2), 200, 2600) * decay(d, 5), 0, .6), (moving(noise(d), 1800, 300) * hann(d), .05, .8)), .4, .25)


MOVES = dict(blue_cast=2, blue_collapse=2, red_charge=1, red_release=2, red_impact=2, purple_charge=1, purple_merge=1, purple_beam=1, purple_end=1, infinity_on=1, infinity_off=1,
             infinity_hum=1, infinity_block=3, dash=3, warp=1, hit=3, black_flash=2, zone_beat=1, zone_end=1, curse_spawn=2, exorcise=3, grade_up=1, denied=1)
AMBIENT = dict(amb_heartbeat=1, amb_drone=2, amb_hush=1)
FLYHEAD = dict(flyhead_ambient=3, flyhead_hurt=2, flyhead_death=1)
QUIET = {"amb_drone": .55, "amb_hush": .5, "infinity_hum": .5, "denied": .55, "infinity_on": .6, "infinity_off": .55, "flyhead_ambient": .6, "amb_heartbeat": .75, "purple_merge": .55}
CRISP = {"black_flash", "red_impact", "hit", "dash"}
RANGE = {"black_flash": 48, "purple_beam": 64, "purple_end": 64, "red_impact": 48}
PRIVATE = {"infinity_hum", "zone_beat", "zone_end", "denied", "amb_heartbeat", "amb_hush"}

if __name__ == "__main__":
    for old in OUT.glob("*.ogg"): old.unlink()
    defs = {}
    for group, category in ((MOVES, "player"), (AMBIENT, "ambient"), (FLYHEAD, "hostile")):
        for event, count in group.items():
            takes(event, count, globals()[event], peak=QUIET.get(event, .82), rate=44100 if event in CRISP else 22050)
            d = {"category": category}
            if event not in PRIVATE: d.update(min_distance=2, max_distance=RANGE.get(event, 24))
            d["sounds"] = [{"name": f"sounds/jjk/{f}", "volume": 1.0, "is3D": event not in PRIVATE} for f in bank[event]]
            defs[f"jjk.{event}"] = d
    (RP / "sounds/sound_definitions.json").write_text(json.dumps({"format_version": "1.14.0", "sound_definitions": defs}, indent=2) + "\n")
    ev = lambda e, vol, lo, hi: {"sound": f"jjk.flyhead_{e}", "volume": vol, "pitch": [lo, hi]}
    (RP / "sounds.json").write_text(json.dumps({"entity_sounds": {"entities": {"jjk:flyhead": {"volume": 1, "pitch": [.9, 1.15], "events": {
        "ambient": ev("ambient", .55, .85, 1.2), "hurt": ev("hurt", .8, .9, 1.2), "death": ev("death", .9, .9, 1.1)}}}}}, indent=2) + "\n")
    print(len(sizes), "files,", sum(sizes.values()) // 1024, "KB; biggest", max(sizes, key=sizes.get), max(sizes.values()))

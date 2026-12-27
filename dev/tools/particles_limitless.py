"""Limitless: balls with currents under the skin, rings like ink in water, wide light, pixel splats, lightning over the ground.

Everything that is not a ball is drawn in white and grey and gets its colour from the particle, so the same ring serves Blue, Red and Purple.
How the kit works is written in particle_kit.py.
"""
import math

import numpy as np

from flipbooks import around, bolt, clouds, noise, polyline, smooth
from particle_kit import AGE, ALONG, ANY, FACING, FLAT, GROW, R1, R2, R3, R4, S, STREAM, T, V, curve, disc, grad, p, point, sphere

TAU = 2 * math.pi


# ---------------------------------------------------------------- pictures. t runs 0..1 over the frames; `loop` turns that into a circle without a jump
def loop(t, frames=8):
    return t * (frames - 1) / frames * TAU


def ball(t, u, v, seed):
    """A smooth ball. Bright currents wander over a flat ground and crowd together towards the edge, which is what makes it round."""
    a, r = loop(t), np.hypot(u, v) / .96
    deep = np.sqrt(np.clip(1 - r * r, 0, 1))
    x, y = np.arctan2(u, deep + .25) * 3.1 + 8, np.arctan2(v, deep + .25) * 3.1 + 8
    x, y = x + 1.1 * noise(y * .8, x * .8, seed + 5) + .34 * math.cos(a), y + 1.1 * noise(x * .8 + 3, y * .8, seed + 6) + .34 * math.sin(a)
    current = 1 - np.abs(noise(x, y * 1.25, seed) - .5) / .075
    warm = clouds(x * .45 + .3 * math.sin(a), y * .45, seed + 9)
    heat = .3 + .16 * (warm > .56) + .34 * np.clip(current * 1.4, 0, 1) * smooth(.24, .4, noise(x * .9 + 5, y * .9 + 2, seed + 3))
    return np.where(r < 1, heat - .1 * (r > .93), 0)


def ink(t, u, v, seed):
    """Rings that never close properly: a bright thread in a dark, clear stroke, wobbling around an empty middle."""
    a, th, r = loop(t), np.arctan2(v, u), np.hypot(u, v)
    tone, solid = np.zeros_like(r), np.zeros_like(r)
    g = np.random.default_rng(seed)
    for i in range(4):
        base, k1, k2 = .5 + .115 * i, int(g.integers(2, 4)), int(g.integers(4, 7))
        f1, f2, way = g.uniform(0, TAU), g.uniform(0, TAU), (-1) ** i
        far = np.abs(r - base - .06 * np.sin(k1 * th + f1 + way * a) - .03 * np.sin(k2 * th + f2 - way * a))
        width = .012 + .034 * (.5 + .5 * np.sin(th * (1 + i % 2) + f2 + way * a))
        solid = np.maximum(solid, np.where(far < width + .026, .5, 0)); solid = np.maximum(solid, np.where(far < width, .8, 0))
        tone = np.where(far < width, 1.0, np.where((far < width + .026) & (tone < .5), .3, tone))
    return np.stack([np.maximum(tone, .02) * (solid > 0), solid * (r < .99)])


def halo(t, u, v, seed):
    """The light around a ball: three clear shells with soft bumps, brightest inside."""
    a, th, r = loop(t), np.arctan2(v, u), np.hypot(u, v)
    solid = np.zeros_like(r)
    for i, (edge, much) in enumerate(((.96, .25), (.8, .5), (.62, .75))):
        rim = edge - .045 * (1 + np.sin((3 + i) * th + i + a) * .6 + np.sin((5 + i) * th - 2 * i - a) * .4)
        solid = np.where(r < rim, much, solid)
    solid = solid * (r > .44)  # the ball sits in here, and nobody can say which of the two the game draws last
    return np.stack([np.ones_like(r) * (solid > 0), solid])


def star(t, u, v, seed):
    """A flash: a ball of light with long thin spikes that shoot out, get thinner and go."""
    r, g = np.hypot(u, v), np.random.default_rng(seed)
    solid = np.where(r < .2 * (1 - t) ** .8 + .03, 1.0, 0) + np.where((r < .3 * (1 - t) ** .8 + .04), .25, 0)
    for i in range(10):
        at, long = i / 10 * TAU + g.uniform(-.2, .2), (g.uniform(.8, .98) if i % 3 == 0 else g.uniform(.4, .7)) * (.72 + .28 * min(1, t * 3))
        along, off = u * math.cos(at) + v * math.sin(at), np.abs(-u * math.sin(at) + v * math.cos(at))
        wide = (.075 if i % 3 == 0 else .05) * (1 - .8 * t) * np.clip(1 - along / long, 0, 1) + .004
        inside = (along > 0) & (along < long)
        solid = np.maximum(solid, np.where(inside & (off < wide * 1.9), .5, 0)); solid = np.maximum(solid, np.where(inside & (off < wide), 1, 0))
    return np.stack([np.ones_like(r) * (solid > 0), np.minimum(solid, 1) * (1 if t < .5 else .75 if t < .8 else .5) * (r < .99)])


def fan(t, u, v, seed):
    """Broad beams of light, like a lamp behind a turning grille: bright at the heart, fading outwards, narrower and narrower."""
    th, r, g = np.arctan2(v, u), np.hypot(u, v), np.random.default_rng(seed)
    solid = np.zeros_like(r)
    for i in range(6):
        at, wide = i / 6 * TAU + g.uniform(-.3, .3), g.uniform(.12, .27) * (1 - .7 * t)
        off = np.abs((th - at + math.pi) % TAU - math.pi)
        solid = np.maximum(solid, np.where(off < wide, .5, 0) + np.where(off < wide * .55, .5, 0))
    fall = np.ceil(np.clip(1.02 - r / (.75 + .25 * min(1, 3 * t)), 0, 1) * 5) / 5
    return np.stack([np.ones_like(r) * (solid > 0), solid * fall * (1 - .55 * t)])


def bubble(t, u, v, seed):
    """The front of a blast: a clear shell with a bright rim and long wrinkles, torn at the end."""
    th, r = np.arctan2(v, u), np.hypot(u, v)
    rim = .95 - .05 * around(th, 9, seed)
    wrinkle = clouds(around(th, 16, seed + 1) * 3 + 4, r * 4 + 2 + t, seed + 2)
    solid = np.where(r < rim, .25, 0) + np.where((r < rim) & (r > rim - .1 * (1 - .6 * t)), .5, 0) + np.where((r < rim) & (wrinkle > .56) & (r > .35), .25, 0)
    torn = clouds(u * 3 + 5, v * 3 + 5, seed + 4)
    return np.stack([np.ones_like(r) * (solid > 0), solid * (torn > (t - .45) * 1.25)])


def dome(t, u, v, seed):
    """The same for the great ones, in twice the detail. Four pictures; it thins out through its colour as well."""
    return bubble(.1 + .8 * t, u, v, seed)


def spike(t, u, v, seed):
    """Light that stands up out of the ground like splinters of crystal and burns down again."""
    g = np.random.default_rng(seed)
    grow = min(1, t * 3.2) * (1 - smooth(.55, 1, np.array(t)) * .8)
    tone, solid = np.zeros_like(u), np.zeros_like(u)
    for i in range(7):
        x, lean, tall, wide = g.uniform(-.7, .7), g.uniform(-.35, .35), g.uniform(.7, 1.9) * grow, g.uniform(.09, .2)
        k = np.clip((v + 1) / max(tall, .02), 0, 1)
        far = np.abs(u - x - lean * k) / (wide * (1 - k) + 1e-6)
        inside = (far < 1) & (v + 1 < tall)
        tone = np.where(inside, np.where(far < .45, 1.0, .72), tone)
        solid = np.where(inside, np.maximum(solid, 1.0 if t < .7 else .5), solid)
    return np.stack([tone, solid])


def lightning(t, u, v, seed):
    """Lightning that runs out over the ground on every side. Four different pictures, not a sequence."""
    g = np.random.default_rng(seed + round(t * 3) * 7)
    heat = np.zeros_like(u)

    def run(x, y, at, far, wide, depth):
        nonlocal heat
        pts, w = [(x, y)], [wide]
        steps = 5 if depth else 4
        for i in range(steps):
            at += g.uniform(-.75, .75)
            x, y = x + math.cos(at) * far / steps, y + math.sin(at) * far / steps
            pts.append((x, y)); w.append(wide * (1 - (i + 1) / steps * .75))
            if depth and g.random() < .5: run(x, y, at + g.choice([-1, 1]) * g.uniform(.5, 1), far * .4, wide * .6, depth - 1)
        heat = np.maximum(heat, polyline(u, v, pts, w))

    n = 7
    for i in range(n): run(0, 0, (i + g.uniform(-.3, .3)) / n * TAU, g.uniform(.65, 1.05), .034, 1)
    inside = np.hypot(u, v) < .985
    return np.stack([np.where(heat > .45, 1.0, .72) * (heat > 0), np.where(heat > .45, 1.0, .5) * (heat > 0) * inside])


def ripples(t, u, v, seed):
    """What a blast leaves on the ground: a glowing plate with rings running out over it, thinner and thinner."""
    th, r = np.arctan2(v, u), np.hypot(u, v)
    edge = .97 - .06 * around(th, 11, seed)
    rings = (r * 3.4 - t * 1.1 + .1 * around(th, 7, seed + 1)) % 1
    bright = rings < .34 * (1 - .4 * t)
    torn = clouds(u * 3 + 6, v * 3 + 6, seed + 3) > .34 + .4 * t * r
    solid = np.where(bright, .75, .5) * (1 - .5 * (t > .6)) * torn
    return np.stack([np.where(bright, 1.0, .74) * (r < edge), solid * (r < edge)])


def arc(t, u, v, seed):
    """A ribbon of light on a wide circle, thick at its head and gone at its tail. Four different ones."""
    i = round(t * 3)
    th, r = (np.arctan2(v, u) - i * 1.7) % TAU / TAU, np.hypot(u, v)
    long, wide = (.94, .72, .84, .6)[i], (.075, .05, .035, .06)[i]
    k = np.clip(1 - th / long, 0, 1)
    far = np.abs(r - .93 + .03 * np.sin(th * TAU * 2 + i)) / (wide * k ** .7 * smooth(0, .05, th) + 1e-6)
    inside = (far < 1) & (k > 0) & (r < .995)
    return np.stack([np.ones_like(r) * inside, np.where(far < .5, 1.0, .5) * inside * np.where(k < .25, .5, 1)])


def patch(t, u, v, seed):
    """Burnt ground: a dark rag with a few glowing veins, going out."""
    th, r = np.arctan2(v, u), np.hypot(u, v)
    edge = .94 - .2 * around(th, 13, seed) - .1 * around(th, 29, seed + 1)
    vein = np.abs(clouds(u * 3 + 8, v * 3 + 8, seed + 2) - .5) < .035 * (1 - t) + .004
    solid = np.where(r < edge, np.where(r < edge * .8, .75, .5), 0) * (1 if t < .45 else .75 if t < .75 else .5)
    return np.stack([np.where((r < edge) & vein, 1.0, .06) * (r < edge), solid])


def drop(t, u, v, seed):
    """A drop of black paint: round below, a tail above, a light rim, one glint."""
    half = np.where(v < -.36, np.sqrt(np.clip(.3 - (v + .36) ** 2, 0, 1)), .55 * np.clip(1 - (v + .36) / 1.3, 0, 1) ** 1.25)
    inside = (np.abs(u) < half) & (v > -.91)
    rim = inside & ((np.abs(u) > half - .17) | (v < -.76))
    return np.where(inside, np.where(np.hypot(u + .2, v + .34) < .15, 1, np.where(rim, .6, .1)), 0)


PALETTES = {
    "lim_drop": [(.05, "#06040D", 1), (.5, "#A9AEC6", 1), (.9, "#EEF2FF", 1)],
    "lim_blue": [(.05, "#0F4FA8", 1), (.25, "#1763C6", 1), (.4, "#1F78DA", 1), (.52, "#3E9DF2", 1), (.72, "#7CC6FF", 1)],
    "lim_red": [(.05, "#5E060A", 1), (.25, "#7F0A0F", 1), (.4, "#A60F14", 1), (.52, "#DC1F1F", 1), (.72, "#FF5A3C", 1)],
    "lim_bolt": [(.08, "#8C8C8C", .7), (.42, "#FFFFFF", 1)],
    "lim_purple": [(.05, "#6E12C4", 1), (.25, "#8F1FEA", 1), (.4, "#B02CF6", 1), (.52, "#DA45FF", 1), (.72, "#FF7DFF", 1)],
}
SHEETS = {
    "limitless": [("ball_blue", ball, "lim_blue", 701, 64), ("ball_red", ball, "lim_red", 702, 64), ("ball_purple", ball, "lim_purple", 703, 64), ("ink", ink, None, 704, 64),
                  ("halo", halo, None, 705, 64), ("bubble", bubble, None, 707, 64), ("spike", spike, None, 708, 64)],
    "limitless_ground": [("lightning", lightning, None, 711, 128), ("ripples", ripples, None, 712, 128), ("arc", arc, None, 713, 128), ("patch", patch, None, 714, 64),
                         ("bolt_a", bolt, "lim_bolt", 715, 16), ("bolt_b", bolt, "lim_bolt", 716, 16), ("drop", drop, "lim_drop", 717, 16)],
    "limitless_light": [("star", star, None, 721, 128), ("fan", fan, None, 722, 128), ("dome", dome, None, 723, 128)],
}


# ---------------------------------------------------------------- effects. The script sends colour (r, g, b), size (s), life, and a way with a speed for whatever flies
TINTED = [f"variable.{k} ?? 1" for k in ("r", "g", "b")]
WHOLE = "variable.life ?? 0.15"
STILL = "variable.f ?? 0"  # sent anew every step: the script turns the pages
WILD = (f"math.cos({R1} * 360)", f"({R2} - 0.5) * 1.7", f"math.sin({R1} * 360)")  # any way round
FREE = f"math.floor({R3} * 3.99)"  # one of four stills
AWAY = f"math.min(1, 9 * {T}, 4 - 4 * {T})"  # comes at once, goes softly
BLINK = f"math.min(2 * {T}, 2 - 2 * {T})"  # two of these in turn make a light that never flickers


def tinted(alpha="1"):
    """The colour the script sends, with an alpha of its own."""
    return [*TINTED, alpha]


def build():
    flies = dict(shape=point(V), speed="variable.speed ?? 0")  # stands still unless a speed is sent
    # --- a ball and what surrounds it: once for a long time, or anew every step while somebody holds it
    swell = f"{S} * math.min(1, 0.2 + 9 * {AGE}, 14 - 14 * {T})"
    for c in ("blue", "red", "purple"):
        if c == "purple": p(f"limitless_ball_{c}", 1, WHOLE, swell, f"limitless/ball_{c}", fps=10, loop=True, **flies)
        p(f"limitless_held_{c}", 1, WHOLE, S, f"limitless/ball_{c}", frame=STILL, **flies)
    p("limitless_ink", 1, WHOLE, swell, "limitless/ink", tinted(), fps=11, loop=True, spin=(f"{R1} * 360", f"({R2} - 0.5) * 300"), **flies)
    p("limitless_held_ink", 1, WHOLE, S, "limitless/ink", tinted(), frame=STILL, spin=("variable.turn ?? 0", 0), **flies)
    p("limitless_halo", 1, WHOLE, swell, "limitless/halo", tinted("variable.a ?? 0.7"), fps=9, loop=True, **flies)
    p("limitless_held_halo", 1, WHOLE, S, "limitless/halo", tinted("variable.a ?? 0.7"), frame=STILL, **flies)
    p("limitless_glow", 1, WHOLE, S, "glow", tinted("variable.a ?? 0.7"), mat="add", **flies)
    p("limitless_shine", 1, WHOLE, S, "glow", tinted("variable.a ?? 0.6"), mat="add", **flies, **FLAT)  # its light on the ground
    p("limitless_dark", 1, WHOLE, S, "glow", tinted(f"(variable.a ?? 0.8) * {AWAY}"), **flies)
    p("limitless_ribbon", 3, WHOLE, f"{swell} * (0.6 + 0.6 * {R4})", "limitless_ground/arc", tinted("variable.a ?? 0.85"), face="direction_z", along=WILD, frame=FREE, spin=(f"{R4} * 360", f"0 - 220 - {R2} * 260"))
    p("limitless_core", 2, WHOLE, S, "glow", tinted(), **flies)  # not added up: it covers what is behind it
    # --- the great Blue, carried by its model. Everything here lives for a moment only, so nothing hangs in the air once the model is gone
    grown = f"{S} * math.min(1, 0.3 + 4 * variable.emitter_age)"
    carried = dict(bound=True, loop=True)
    p("limitless_orb_core", 1, "0.5", f"{grown} * (0.94 + 0.12 * {R1})", "glow", ["0.86", "0.98", "1", BLINK], trail=(4, 4, 10), bound=True)
    p("limitless_orb_light", 1, "0.5", f"{grown} * 2.6", "glow", ["0.36", "0.82", "1", f"0.8 * {BLINK}"], mat="add", trail=(4, 4, 10), bound=True)
    p("limitless_orb_halo", 1, "0.6", f"{grown} * 1.55", "limitless/halo", ["0.6", "0.95", "1", f"0.85 * {BLINK}"], fps=9, trail=(3.4, 4, 10), **carried)
    p("limitless_orb_ink", 1, "0.62", f"{grown} * (1.05 + 0.75 * {R4})", "limitless/ink", [f"0.04 + 0.2 * {R3}", f"0.5 + 0.34 * {R3}", f"0.7 + 0.28 * {R3}", f"math.min(1, 5 * {T}, 5 - 5 * {T})"], fps=11, spin=(f"{R1} * 360", f"({R2} - 0.5) * 420"),
      trail=(8, 7, 10), **carried)
    p("limitless_orb_ribbon", 1, f"0.7 + 0.4 * {R1}", f"{grown} * (2.6 + 3 * {R4})", "limitless_ground/arc", ["0.66", "0.97", "0.95", f"0.9 * math.min(1, 6 * {T}, 4 - 4 * {T})"], face="direction_z", along=WILD, frame=FREE,
      spin=(f"{R4} * 360", f"0 - 200 - {R2} * 260"), trail=(7, 8, 10), **carried)
    # --- light
    p("limitless_star", 1, "variable.life ?? 0.32", S, "limitless_light/star", tinted(), spin=ANY)
    p("limitless_fan", 1, "variable.life ?? 0.4", S, "limitless_light/fan", tinted("variable.a ?? 0.9"), mat="add", spin=(f"{R1} * 360", f"({R2} - 0.5) * 60"))
    p("limitless_ray", 9, f"0.22 + {R1} * 0.2", [f"{S} * (0.7 + 0.8 * {R2}) * variable.k", f"0.02 + 0.012 * {S}"], "square", tinted(f"1 - {T} * {T}"), sphere(f"0.2 * {S}", "outwards"), f"{S} * (3.4 + 2.6 * {R2})", curves={"k": curve([.3, 1, 1, .8, .4])}, **STREAM)
    p("limitless_gather", 9, "0.24", [f"(0.12 + 0.2 * {S}) * variable.k", f"0.028 + 0.008 * {S}"], "square", tinted(f"math.min(1, 4 * {T})"), sphere(f"1.7 * {S}", "inwards"), f"6.6 * {S}", curves={"k": curve([.5, 1, .5])}, secondary=True, **STREAM)
    p("limitless_bubble", 1, "variable.life ?? 0.6", f"{S} * (0.15 + 0.85 * variable.k)", "limitless/bubble", tinted("variable.a ?? 0.8"), spin=ANY, curves=GROW)
    p("limitless_dome", 1, "variable.life ?? 0.9", f"{S} * (0.15 + 0.85 * variable.k)", "limitless_light/dome", tinted(f"(variable.a ?? 0.8) * math.min(1, 2.6 - 2.6 * {T})"), spin=ANY, curves=GROW)
    p("limitless_wash", 1, "variable.life ?? 0.8", f"{S} * (0.35 + 0.65 * variable.k)", "glow", tinted(f"(variable.a ?? 0.6) * {AWAY}"), curves=GROW)
    p("limitless_bolt", 1, f"0.08 + {R1} * 0.08", [S, f"0.12 + 0.07 * {S}"], "limitless_ground/bolt_a", tinted(), pick=2, **ALONG)
    # --- on the ground
    p("limitless_lightning", 1, f"0.12 + {R1} * 0.16", f"{S} * (0.75 + 0.35 * {R2})", "limitless_ground/lightning", tinted(f"1 - 0.5 * {T}"), frame=FREE, spin=ANY, **FLAT)
    p("limitless_ripples", 1, "variable.life ?? 1.1", f"{S} * (0.4 + 0.6 * variable.k)", "limitless_ground/ripples", tinted("variable.a ?? 0.9"), spin=ANY, curves=GROW, **FLAT)
    p("limitless_patch", 1, "variable.life ?? 1.8", S, "limitless_ground/patch", tinted("variable.a ?? 0.9"), spin=ANY, **FLAT)
    side = f"(math.round({R3}) * 2 - 1)"  # along both sides of a way
    beside = point(offset=(f"(variable.dx ?? 0) * ({R1} - 0.5) * (variable.l ?? 0) - (variable.dz ?? 1) * {side} * (variable.w ?? 1)", f"0.8 * {S} * (0.7 + 0.6 * {R2})",
                           f"(variable.dz ?? 1) * ({R1} - 0.5) * (variable.l ?? 0) + (variable.dx ?? 0) * {side} * (variable.w ?? 1)"))
    p("limitless_spike", 4, f"0.6 + {R4} * 0.6", [f"0.8 * {S} * (0.7 + 0.6 * {R2})", f"{S} * (0.7 + 0.6 * {R2})"], "limitless/spike", tinted("0.95"), beside, face="lookat_y")
    p("limitless_crack", 1, "0.5", S, "limitless_ground/lightning", tinted(f"1 - {T}"), frame=FREE, spin=ANY, **FACING)  # in a wall
    # --- square pixels: thrown about, hanging in the air for a while; or drawn into the middle
    p("limitless_splat", 11, f"0.6 + {R1} * 0.9", f"{S} * (0.05 + 0.13 * {R4} * {R4}) * (0.7 + 0.5 * {T})", "splat", [f"({c}) * (0.5 + 0.5 * {R1})" for c in TINTED] + [f"math.min(1, 3 - 3 * {T})"], sphere(f"0.35 * {S}", "outwards"),
      f"(variable.speed ?? 2) * (0.35 + 0.9 * {R2})", spin=(f"math.floor({R4} * 8) * 45", 0), motion={"linear_acceleration": [0, -0.6, 0], "linear_drag_coefficient": 1.9})
    p("limitless_draw", 6, f"0.42 + {R1} * 0.16", f"(0.05 + 0.1 * {R4}) * (0.6 + 0.4 * {S}) * (1.1 - {T})", "splat", [f"({c}) * (0.6 + 0.4 * {R3})" for c in TINTED] + [f"math.min(1, 5 * {T})"], sphere(f"2.2 * {S}", "inwards"), f"{S} * 4.4", spin=(f"math.floor({R4} * 8) * 45", 0), secondary=True)
    # --- the words of a maximum form
    p("limitless_word", 1, "0.7", f"0.4 + (0.9 + 0.5 * {S}) * variable.k", "limitless/ink", tinted(f"1 - {T} * {T}"), fps=12, loop=True, curves=GROW, **FLAT)
    p("limitless_rise", 10, f"0.6 + {R1} * 0.5", f"0.03 + 0.03 * {R2}", "square", tinted(f"math.min(1, 5 * {T}, 3 - 3 * {T})"), disc(f"0.5 + 0.3 * {S}", way=(0, 1, 0), surface=True), f"1.2 + 1.8 * {R3}", secondary=True)
    # --- the domain
    p("limitless_mind", 9, f"0.45 + {R1} * 0.35", f"0.025 + 0.035 * {R2}", "square", [f"0.6 + 0.4 * {R3}", f"0.75 + 0.25 * {R4}", "1", f"math.min(1, 4 * {T})"], sphere(1.5, "inwards"), 2.6)
    p("limitless_thought", 5, f"0.35 + {R1} * 0.25", [f"0.3 + 0.35 * {R2}", "0.018"], "square", ["0.8", "0.93", "1", f"math.min(0.9, 5 * {T})"], sphere(1.9, "inwards"), 4.2, secondary=True, **STREAM)
    p("limitless_star_dust", 1, f"2.4 + {R1} * 2", f"0.02 + 0.03 * {R2}", "square", [f"0.7 + 0.3 * {R3}", "0.9", "1", f"math.min(0.9, 3 * {T}, 3 - 3 * {T})"], sphere(9, (0, 1, 0), False, (0, 4, 0)), f"0.1 + 0.25 * {R4}", trail=(7, 20))
    p("limitless_drop", 1, WHOLE, [f"0.13 * {S}", f"0.2 * {S} * (1 + 0.8 * {T})"], "limitless_ground/drop", face="rotate_y", motion={"linear_acceleration": [0, -14, 0]})  # it lands when its life ends
    p("limitless_shard", 16, f"0.6 + {R1} * 0.6", f"{S} * (0.03 + 0.05 * {R2})", "flake", grad((0, "#1A1626", 1), (.7, "#0B0912", .9), (1, "#05040A", 0)), sphere(S, "outwards"), f"0 - 1.5 - 3 * {R4}", spin=(f"{R4} * 360", f"({R2} - 0.5) * 500"),
      motion={"linear_acceleration": [0, -5, 0]})

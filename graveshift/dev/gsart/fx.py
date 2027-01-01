"""Effects as real shapes. Flat ones are flipbooks (frames stacked downwards, moved by uv_anim), solid ones are animated."""
import math

import numpy as np

from .core import C, Anim, Model, col, flat, mix, rng, save_anims, save_png, RP, write_json
from .draw import D
from .palette import BRASS, CREAM, GALV, INK, NEWS, PAPER, STEEL, TILE, VERMIL, WOOD, Mat

# tint: core, hot, main, deep
TINT = {
    "verm": ("#fffbe6", "#ffd08a", "#ff5a34", "#8a1c1c"), "brass": ("#fffdf0", "#ffe690", "#f6b02e", "#8a4a12"),
    "steel": ("#f6fffb", "#c6efe0", "#6fb3a6", "#24474a"), "violet": ("#fbf2ff", "#d9a8ff", "#8a4fd0", "#341452"),
    "amber": ("#fffbe2", "#ffe09a", "#ff9c3a", "#6a1a20"),
}
ORDER = list(TINT)


def book(frames, name):
    save_png(np.concatenate([f.a for f in frames]), RP / "textures/entity/fx" / f"{name}.png")


def plane_geo(name, quads, tw, th, bounds=(8, 8), offset=(0, 0, 0), extra=()):
    """quads: (bone, origin, size, rotation, uv box). The texture size is that of ONE frame."""
    bones = {"root": {"name": "root", "pivot": [0, 0, 0]}}
    for b, o, s, r, uv in quads:
        bone = bones.setdefault(b, {"name": b, "pivot": [0, 0, 0], "parent": "root"})
        f = ("up", "down") if s[1] == 0 else ("north", "south") if s[2] == 0 else ("east", "west")
        c = {"origin": list(o), "size": list(s), "uv": {k: {"uv": uv[:2], "uv_size": uv[2:]} for k in f}}
        if r:
            c["rotation"], c["pivot"] = list(r[:3]), list(r[3:]) if len(r) > 3 else [0, 0, 0]
        bone.setdefault("cubes", []).append(c)
    write_json(RP / "models/entity" / f"{name}.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{"description": {
        "identifier": f"geometry.gs.{name}", "texture_width": tw, "texture_height": th, "visible_bounds_width": bounds[0],
        "visible_bounds_height": bounds[1], "visible_bounds_offset": list(offset)}, "bones": list(bones.values())}]})


# ------------------------------------------------------------------ ring: the ground answers a blow
def ring_frames(t, n=8, s=64):
    core, hot, main, deep = TINT[t]
    out = []
    for i in range(n):
        k = i / (n - 1)
        R, T = s * (.10 + .385 * (1 - (1 - k) ** 2.2)), s * (.13 * (1 - k) ** 1.3 + .012)
        d, r = D(s, s), rng("ring", t, i // 2)
        c = s / 2 - .5
        phase = r.random(3) * 6.28
        for y in range(s):
            for x in range(s):
                dx, dy = x - c, y - c
                a, q = math.atan2(dy, dx), math.hypot(dx, dy)
                wob = 1 + .05 * math.sin(a * 5 + phase[0]) + .035 * math.sin(a * 11 + phase[1])
                e = (q / wob - R) / T
                gap = math.sin(a * 7 + phase[2]) + .6 * math.sin(a * 3 + phase[1])
                if k > .45 and gap > 1.9 - 2.6 * k:  # breaks into arcs
                    continue
                if -1 <= e <= 1:
                    d.a[y, x] = col(core if abs(e) < .3 and k < .6 else hot if abs(e) < .62 else main if e < 0 or k < .7 else deep, 30)
                elif -2.6 < e < -1 and k < .55 and (x + y * 2) % 5 == 0:
                    d.a[y, x] = col(main, 60)
        for _ in range(int(16 * (1 - abs(k - .5)))):  # chips that fly ahead
            a, q = r.random() * 6.28, R * (1.1 + .22 * r.random())
            x, y = int(c + math.cos(a) * q), int(c + math.sin(a) * q)
            if 1 < x < s - 2 and 1 < y < s - 2:
                d.rect(x, y, 2 if k < .6 else 1, 1, col(hot, 30))
        out.append(d)
    return out


# ------------------------------------------------------------------ star: the frame where it lands
def star_frames(t, n=6, s=64):
    core, hot, main, deep = TINT[t]
    out, c = [], s / 2 - .5
    shape = [(.50, .16, 1), (1.0, .22, 1), (.96, .13, 1), (.72, .07, .9), (.5, .035, .7), (.3, .02, .4)]
    r = rng("star", t)
    lens = [1, .42, .74, .36, .92, .5, .62, .38, .98, .44, .8, .34]
    for i in range(n):
        R, w, _ = shape[i]
        d = D(s, s)
        for j, L in enumerate(lens):
            a = j * math.pi * 2 / len(lens) + .13 * i * (.3 if i < 3 else .1)
            q, b = c * R * L, w * (1.1 if L > .7 else .8)
            base = c * .13 * (1 if i < 3 else .5)
            for cc, f in ((deep, 1.0), (main, .9), (hot, .7), (core, .46)):
                d.poly([(c + math.cos(a - b * 2.2) * base, c + math.sin(a - b * 2.2) * base), (c + math.cos(a) * q * f, c + math.sin(a) * q * f), (c + math.cos(a + b * 2.2) * base, c + math.sin(a + b * 2.2) * base)], col(cc, 18 if cc in (core, hot) else 46))
        if i < 4:
            q = c * (.24, .3, .2, .1)[i]
            d.ell(c - q * 1.3, c - q * 1.3, c + q * 1.3, c + q * 1.3, col(hot, 18)).ell(c - q, c - q, c + q, c + q, col(core, 10))
        for _ in range((0, 6, 12, 14, 10, 6)[i]):
            a, q = r.random() * 6.28, c * (.5 + .46 * r.random())
            d.rect(c + math.cos(a) * q, c + math.sin(a) * q, 1 + (i < 4), 1, col(hot, 20))
        out.append(d)
    return out


# ------------------------------------------------------------------ crack: hot when it opens, black afterwards
def crack_frames(t, n=8, s=64):
    core, hot, main, deep = TINT[t]
    r, c = rng("crack", "x"), s / 2 - .5
    arms = []
    for i in range(9):
        a, p = i * 6.283 / 9 + r.random() * .4, [(c, c)]
        q, L = 0, c * (.62 + .36 * r.random())
        while q < L:
            q += 3 + r.random() * 4
            a += (r.random() - .5) * .8
            x, y = p[-1]
            p.append((x + math.cos(a) * 4.6, y + math.sin(a) * 4.6))
            if r.random() < .34 and len(p) > 2:
                b, sub = a + (1 if r.random() < .5 else -1) * (.7 + r.random() * .5), [p[-1]]
                for _ in range(int(2 + r.random() * 3)):
                    sub.append((sub[-1][0] + math.cos(b) * 3.6, sub[-1][1] + math.sin(b) * 3.6))
                arms.append((q / c, sub, 1))
        arms.append((0, p, 2))
    out = []
    for i in range(n):
        grow = min(1, (i + 1) / 2.4)
        heat = max(0, 1 - i / 4.2)
        d = D(s, s)
        for pas in (0, 1):
            for start, p, w in arms:
                m = max(0, int(len(p) * (grow - start * .5) / max(.3, 1 - start * .4)))
                q = p[:max(2, m)] if m > 0 else []
                if len(q) < 2:
                    continue
                edge = mix(main, "#2a2420", 1 - heat) if heat > 0 else col("#2a2420")
                if pas == 0:
                    d.stroke(q, edge[:3] + ((46,) if heat > .3 else (255,)), w + 1)
                else:
                    inner = mix(core, "#0c0a0c", 1 - heat ** .7)
                    d.stroke(q, inner[:3] + ((24,) if heat > .2 else (255,)), 1)
        if i >= 5:  # crumbles away
            rr = rng("crackout", i)
            d.a[rr.random((s, s)) < (i - 4) * .24] = 0
        out.append(d)
    return out


# ------------------------------------------------------------------ slash: a crescent that eats itself from behind
def slash_frames(t, n=5, s=64):
    core, hot, main, deep = TINT[t]
    out, c = [], s / 2 - .5
    span = [(-.1, .5), (-.1, 1.15), (.35, 1.2), (.75, 1.2), (1.02, 1.2)]
    for i in range(n):
        d = C(s, s)
        a0, a1 = span[i]
        for y in range(s):
            for x in range(s):
                dx, dy = x - c, y - c
                q, a = math.hypot(dx, dy) / c, (math.atan2(dy, dx) + math.pi) / math.pi  # 0..2, upper half 0..1
                if dy > 6 or not a0 <= a <= a1:
                    continue
                u = (a - a0) / (a1 - a0)
                th = .30 * math.sin(math.pi * min(1, max(0, u))) ** .8 * (1 if i < 3 else .55)
                e = (.96 - q) / max(.02, th)
                if 0 <= e <= 1:
                    d.a[y, x] = col(core if e < .3 else hot if e < .55 else main if (e < .8 or (x + y) % 2) else deep, 20 if e < .55 else 50)
        out.append(d)
    return out


# ------------------------------------------------------------------ dash: speed lines around somebody
def dash_frames(t, n=4, w=64, h=32):
    core, hot, main, deep = TINT[t]
    out = []
    for i in range(n):
        d, r = C(w, h), rng("dash", t, i)
        for _ in range(12 - i * 2):
            y, x, L = int(r.integers(1, h - 1)), int(r.integers(0, w // 2) + i * 4), int(r.integers(w // 5, w // 2))
            k = (core, hot, main)[r.integers(3)]
            d.rect(x, y, L, 1, col(k, 24)).rect(x + L // 4, y, L // 2, 2 if r.random() < .3 else 1, col(k, 20))
        out.append(d)
    return out


# ------------------------------------------------------------------ solids
def crown():
    """Shards of steel and light that stand up around a slam."""
    m = Model("fx_crown", 64, bounds=(7, 5), bounds_offset=(0, 1, 0))
    m.bone("root")

    def shard(c0, c1, c2):
        def f(face, w, h):
            c = C(w, h)
            for y in range(h):
                k = y / max(1, h - 1)
                half = w / 2 * (.12 + .88 * k ** .8)
                for x in range(w):
                    if abs(x - w / 2 + .5) <= half:
                        c.a[y, x] = col(mix(c0, c1, k) if x < w / 2 else mix(c1, c2, k), int(20 + 60 * k))
            return c
        return f
    for i in range(12):
        m.bone(f"t{i}", (0, 0, 0), "root", rot=(0, i * 30 + (7 if i % 2 else 0), 0))
        m.bone(f"s{i}", (0, 0, -13), f"t{i}")
        h, w = (22, 13, 18, 10)[i % 4], (7, 6, 8, 5)[i % 4]
        m.cube(f"s{i}", (-w / 2, 0, -13), (w, h, 0), shard("#fffbe6", "#ffc46a" if i % 2 else "#b9efe0", "#c23a26" if i % 2 else "#3a7a74"), only=("north", "south"))
    m.save(folder="entity/fx")
    a = Anim("animation.gs.fx.crown", .6, hold=True)
    for i in range(12):
        d = (i % 3) * .02
        a.scale(f"s{i}", (0, (.5, 0, 1)), (.06 + d, (1.1, 1.35, 1), "out"), (.16 + d, (1, 1, 1)), (.38 + d, (.5, .5, 1), "in"), (.5 + d, 0))
        a.rot(f"s{i}", (0, (-8, 0, 0)), (.1, (24 + (i % 4) * 6, 0, 0), "out"), (.5, (52, 0, 0), "sine")).pos(f"s{i}", (0, (0, 0, 9)), (.1, (0, 0, -3), "out"), (.5, (0, 0, -12), "sine"))
    return a


def wave():
    """A bell you can see: three bands of ring marks, each leaning out."""
    m = Model("fx_wave", 64, bounds=(16, 5), bounds_offset=(0, 1, 0))
    m.bone("root")

    def band(f, w, h):
        c = C(w, h)
        for x in range(w):
            k = (x * 5) % 7
            c.rect(x, 0, 1, 1, "#fffdf018")
            if x % 2 == 0:
                c.rect(x, 1, 1, h - 2 - k % 3, col(mix("#ffe690", "#f6a02e", k / 7), 26))
        return c
    for b in range(3):
        m.bone(f"w{b}", (0, 6 + b * 9, 0), "root")
        for i in range(16):
            a = i * 22.5
            r = 24
            m.cube(f"w{b}", (-4.9, 4 + b * 9, -r), (9.8, 6, 0), band, rot=(0, a, 0), pivot=(0, 0, 0), only=("north", "south"))
    m.save(folder="entity/fx")
    a = Anim("animation.gs.fx.wave", .7, hold=True)
    for b in range(3):
        d = b * .07
        a.scale(f"w{b}", (0, 0), (d, .05), (d + .42, (3.1 - b * .5, 1.3 - b * .2, 3.1 - b * .5), "out"), (d + .52, (3.3 - b * .5, .1, 3.3 - b * .5)), (d + .56, 0))
        a.rot(f"w{b}", (0, 0), (.7, (0, 40 if b % 2 else -40, 0)))
    return a


def pillar():
    """The roof opens: light straight up, with tickets' worth of glitter running through it (the picture scrolls)."""
    s, h = 32, 64
    c, r = C(s, h), rng("pillar")
    for x in range(s):
        e = abs(x - s / 2 + .5) / (s / 2)
        col_on = r.random() < (1 - e) * 1.1
        for y in range(h):
            if col_on and ((y * 3 + x * 7) % 64) / 64 < 1 - e * .8:
                c.px(x, y, col(mix("#fffdf0", "#ffb52e", min(1, e * 1.3)), int(16 + 50 * e)))
    save_png(c, RP / "textures/entity/fx/pillar.png")
    plane_geo("fx_pillar", [("beam", (-20, 0, 0), (40, 192, 0), (0, i * 45, 0), [0, 0, 32, 64]) for i in range(4)], 32, 64, (5, 14), (0, 6, 0))
    a = Anim("animation.gs.fx.pillar", 1.6, hold=True)
    return a.scale("root", (0, (.05, 1, .05)), (.12, (1.5, 1, 1.5), "out"), (.3, (1, 1, 1), "sine"), (1.2, (.9, 1, .9)), (1.6, (0, 1, 0), "in")).rot("root", (0, 0), (1.6, (0, 70, 0)))


def ghost():
    """A picture of you that stays behind for a moment, in gold, coming apart in lines."""
    frames = []
    for i in range(4):
        c, r = C(32, 32), rng("ghost", i)
        for y in range(32):
            for x in range(32):
                if y % 4 == 3 or r.random() < i * .24:
                    continue
                c.a[y, x] = col(mix("#fff6cc", "#f08a2e", (y % 16) / 15 * .7 + i * .08), 40 + i * 10)
        frames.append(c)
    book(frames, "ghost")
    parts = [("head", (-4, 24, -4), (8, 8, 8), (0, 24, 0)), ("body", (-4, 12, -2), (8, 12, 4), (0, 24, 0)), ("ra", (-8, 12, -2), (4, 12, 4), (-5, 22, 0)), ("la", (4, 12, -2), (4, 12, 4), (5, 22, 0)),
             ("rl", (-3.9, 0, -2), (4, 12, 4), (-1.9, 12, 0)), ("ll", (-.1, 0, -2), (4, 12, 4), (1.9, 12, 0))]
    bones = [{"name": "root", "pivot": [0, 0, 0]}]
    for n, o, s, p in parts:
        uv = {f: {"uv": [(i * 5) % 16, (i * 3) % 16], "uv_size": list({"north": s[:2], "south": s[:2], "east": (s[2], s[1]), "west": (s[2], s[1]), "up": (s[0], s[2]), "down": (s[0], s[2])}[f])} for i, f in enumerate(("north", "south", "east", "west", "up", "down"))}
        bones.append({"name": n, "pivot": list(p), "parent": "root" if n in ("body", "rl", "ll") else "body", "cubes": [{"origin": list(o), "size": list(s), "uv": uv}]})
    write_json(RP / "models/entity/fx_ghost.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": "geometry.gs.fx_ghost", "texture_width": 32, "texture_height": 32, "visible_bounds_width": 3, "visible_bounds_height": 3, "visible_bounds_offset": [0, 1, 0]}, "bones": bones}]})
    poses = {"run": dict(body=(18, 0, 0), ra=(56, 0, 0), la=(-62, 0, 0), rl=(-52, 0, 0), ll=(44, 0, 0)), "punch": dict(body=(14, 34, 0), ra=(-96, -20, 0), la=(40, 0, -16), rl=(28, 0, 0), ll=(-34, 0, 0)),
             "hook": dict(body=(10, -36, 0), ra=(40, 0, 16), la=(-100, 30, 0), rl=(-30, 0, 0), ll=(30, 0, 0)), "air": dict(body=(24, 0, 0), ra=(-150, 0, 20), la=(-150, 0, -20), rl=(36, 0, 0), ll=(12, 0, 0))}
    out = []
    for n, p in poses.items():
        a = Anim(f"animation.gs.fx.ghost_{n}", .5, hold=True)
        for b, v in p.items():
            a.rot(b, (0, v))
        a.scale("root", (0, 1.02), (.5, (.94, 1.03, .94)))
        out.append(a)
    return out


def ticket_strip():
    """A roll of raffle tickets, sixteen links to a turn."""
    c = C(16, 8)
    for y in range(8):
        for x in range(16):
            c.a[y, x] = col(mix(CREAM[5], CREAM[4], y / 7), 120)
    c.rect(0, 0, 16, 1, col(VERMIL[3], 120)).rect(0, 7, 16, 1, col(VERMIL[2], 120)).rect(4, 2, 7, 1, col(VERMIL[3], 120)).rect(4, 4, 5, 1, col(INK[3], 200)).rect(12, 2, 2, 3, col(VERMIL[4], 90))
    for y in range(1, 7, 2):
        c.px(0, y, (0, 0, 0, 0)).px(15, y, (0, 0, 0, 0))
    return c


def ribbons():
    save_png(ticket_strip(), RP / "textures/entity/fx/ribbons.png")
    q = []
    for b, (r, n) in enumerate(((15, 12), (20, 15), (26, 18))):
        w = 2 * r * math.tan(math.pi / 20) * 1.02
        for i in range(n):  # not a full turn: a strip with two ends
            q.append((f"r{b}", (-w / 2, 16 - 2.6, -r), (w, 5.2, 0), (0, i * 18, 0, 0, 16, 0), [0, 0, 16, 8]))
    plane_geo("fx_ribbons", q, 16, 8, (5, 4), (0, 1, 0))
    P = [(0, (24, 0, 10)), (1, (-20, 0, 26)), (2, (8, 0, -22))]
    loop = Anim("animation.gs.fx.ribbons", 1.2, loop=True)
    for b, t in P:
        d = 1 if b % 2 == 0 else -1
        loop.rot(f"r{b}", (0, t), (1.2, (t[0], d * 360, t[2])))
    loop.scale("root", (0, 1), (.6, 1.06, "sine"), (1.2, 1, "sine"))
    up = Anim("animation.gs.fx.ribbons_out", 1.1, hold=True)
    for b, t in P:
        d = 1 if b % 2 == 0 else -1
        up.rot(f"r{b}", (0, (t[0], 0, t[2])), (1.1, (t[0] * .2, d * 560, t[2] * .2), "out")).scale(f"r{b}", (0, .1), (.35 + b * .06, 1.1, "out"), (.75, (1.35, 1, 1.35), "sine"), (1.1, (2.4, .05, 2.4), "in")).pos(f"r{b}", (0, (0, -12, 0)), (1.1, (0, 14 + b * 6, 0), "sine"))
    return [loop, up]


GROUND = {"stone": Mat("#26262b #3a3a41 #55555c #74747a #8f8f93 #a9a9ab #c6c6c6"), "dirt": Mat("#1f130d #352115 #50331f #6e4a2f #8a6242 #a67c58 #c29c78"),
          "sand": Mat("#6e5a36 #94804f #b8a36b #d6c489 #e6d8a3 #f1e7bf #fbf5da"), "wood": WOOD, "grass": Mat("#1b2a12 #2b431b #3f6128 #568237 #73a34b #93c068 #bcdc92"),
          "snow": Mat("#7f95ab #a4b8ca #c6d6e3 #e0ebf3 #eff6fa #fafdff #ffffff"), "tile": TILE, "red": Mat("#1e0a0c #341113 #4f1b1c #6e2827 #8c3b36 #a8524a #c87468")}


def debris():
    """Nine lumps, thrown, bouncing once, left lying, swept away. One skin per kind of ground."""
    from .core import surface, variants
    r0 = rng("lumps")
    lumps = [(round(3 + 4 * r0.random(), 1), round(2.5 + 3 * r0.random(), 1), round(3 + 4 * r0.random(), 1), r0.random() * 360, 15 + 26 * r0.random(), 14 + 24 * r0.random()) for _ in range(9)]

    def make(kind):
        m = Model("fx_debris", 64, bounds=(8, 6), bounds_offset=(0, 1.2, 0))
        m.bone("root")
        mat = GROUND[kind]
        for i, (w, h, d, a, *_x) in enumerate(lumps):
            m.bone(f"d{i}", (0, h / 2, 0), "root")
            m.cube(f"d{i}", (-w / 2, 0, -d / 2), (w, h, d), lambda f, a_, b_, i=i: surface(a_, b_, GROUND["dirt"] if kind == "grass" and f != "up" else mat, f, 3, ("deb", i % 3), grain=.35, scale=2))
        return m
    variants(make, list(GROUND), "fx_debris", "entity/fx")
    a = Anim("animation.gs.fx.debris", 3.2, hold=True)
    for i, (w, h, d, ang, far, up) in enumerate(lumps):
        t1 = .28 + up / 70  # ballistic: out and up, down, one small hop
        x, z = math.cos(math.radians(ang)) * far, math.sin(math.radians(ang)) * far
        pos = [(0, (0, -3, 0))]
        for j in range(1, 9):
            k = j / 8
            pos.append((t1 * k, (x * .82 * k, 4 * up * k * (1 - k), z * .82 * k)))
        for j in range(1, 5):
            k = j / 4
            pos.append((t1 + .2 * k, (x * (.82 + .18 * k), 4 * up * .12 * k * (1 - k), z * (.82 + .18 * k))))
        a.pos(f"d{i}", *pos, (2.7, pos[-1][1]), (3.2, (x, -7, z), "in"))
        a.rot(f"d{i}", (0, 0), (t1, (360 * (1 if i % 2 else -1), 90, 0)), (t1 + .2, (360 * (1 if i % 2 else -1) + (90 if i % 3 else 0), 120, 0), "out"), (3.2, (360 * (1 if i % 2 else -1) + (90 if i % 3 else 0), 120, 0)))
        a.scale(f"d{i}", (0, .5), (.08, 1), (2.7, 1), (3.2, .6))
    return a


def door_light():
    """The bright gap of a door that opens where there was none."""
    c = C(16, 32)
    for y in range(32):
        for x in range(16):
            e = abs(x - 7.5) / 7.5
            if e < .55 or (x + y) % 2 == 0 and e < .9:
                c.a[y, x] = col(mix("#fffdf0", "#ffb04a", e), int(14 + 50 * e))
    save_png(c, RP / "textures/entity/fx/gap.png")
    plane_geo("fx_gap", [("gap", (-8, 0, 0), (16, 34, 0), None, [0, 0, 16, 32])], 16, 32, (3, 4), (0, 1, 0))
    return Anim("animation.gs.fx.gap", .4, hold=True).scale("root", (0, (.02, .6, 1)), (.08, (.16, 1, 1)), (.2, (1.3, 1, 1), "out"), (.4, (0, 1.1, 1), "in"))


def main():
    for t in TINT:
        book(ring_frames(t), f"ring_{t}"), book(star_frames(t), f"star_{t}"), book(crack_frames(t), f"crack_{t}"), book(slash_frames(t), f"slash_{t}"), book(dash_frames(t), f"dash_{t}")
    plane_geo("fx_ring", [("a", (-32, .4, -32), (64, 0, 64), None, [0, 0, 64, 64]), ("b", (-32, .9, -32), (64, 0, 64), (0, 45, 0), [0, 0, 64, 64])], 64, 64, (12, 2))
    plane_geo("fx_star", [("a", (-32, -32, 0), (64, 64, 0), None, [0, 0, 64, 64]), ("b", (0, -32, -32), (0, 64, 64), None, [0, 0, 64, 64]), ("c", (-32, 0, -32), (64, 0, 64), None, [0, 0, 64, 64])], 64, 64, (5, 5))
    plane_geo("fx_crack", [("a", (-32, .25, -32), (64, 0, 64), None, [0, 0, 64, 64])], 64, 64, (6, 2))
    plane_geo("fx_slash", [("a", (-32, 0, -32), (64, 0, 64), None, [0, 0, 64, 64])], 64, 64, (5, 3))
    plane_geo("fx_dash", [(f"p{i}", (*(((-12 if s < 0 else 12), 2, -32) if i < 2 else (-12, 30, -32)),), ((0, 28, 64) if i < 2 else (24, 0, 64)), None, [0, 0, 64, 32] if i < 2 else [0, 0, 64, 24]) for i, s in enumerate((-1, 1, 0))], 64, 32, (4, 5), (0, 1, 0))
    A = [crown(), wave(), pillar(), *ghost(), *ribbons(), debris(), door_light()]
    a = Anim("animation.gs.fx.ring", .5, hold=True)
    a.rot("b", (0, 0), (.5, (0, 30, 0))).scale("root", (0, .5), (.5, 1.15, "out"))
    A.append(a)
    A.append(Anim("animation.gs.fx.star", .3, hold=True).scale("root", (0, .5), (.05, 1.15), (.3, .9)).rot("root", (0, (0, 0, 0)), (.3, (0, 0, 10))))
    A.append(Anim("animation.gs.fx.flat", 1, loop=True).scale("root", 1))
    save_anims("fx", *A)
    print("  fx: 12 kinds,", len(TINT), "tints")


if __name__ == "__main__":
    main()

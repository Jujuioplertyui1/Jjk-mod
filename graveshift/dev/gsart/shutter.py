"""Roller shutters. They really roll: every slat runs up its rails and disappears into the housing."""
import math

import numpy as np

from .core import C, Anim, Model, RP, col, flat, mix, rng, save_anims, save_png, surface, write_json
from .draw import D, graffiti, mural
from .palette import BRASS, GALV, INK, STEEL, VERMIL, G

KINDS = ["plain", "umbrella", "fish", "ramen", "lamp", "raffle", "bell", "key", "glasses", "bath", "clock", "star"]


def curtain(kind, w, h, hazard=True):
    """The whole picture of a closed shutter: mural under corrugation, rain streaks, scratches, old stickers."""
    r = rng("curtain", kind, w, h)
    base = surface(w, h, STEEL, "north", 3, ("curtain", kind), top=0.5, bottom=-0.7, grain=.2, scale=9, edge=False).a.astype(float)
    if kind != "plain":
        m = mural(kind, 96, 72)
        if (w, h) == (96, 72):
            m = m.a
        else:  # the small shutter shows the middle of the picture, not a squashed one
            k = 72 / h
            m = m.a[(np.arange(h) * k).astype(int)][:, (48 - w * k / 2 + np.arange(w) * k).astype(int)]
        on = m[..., 3] > 0
        wear = np.ones((h, w))
        for _ in range(w // 3):  # paint comes off in short flakes along the ridges
            x, y, n = r.integers(w), r.integers(h // 4) * 4 + 1, r.integers(2, 9)
            wear[y:y + 2, x:x + n] = 0
        k = (on * wear)[..., None] * 0.86
        base = base * (1 - k) + m.astype(float) * k
        base[..., 3] = 255
    if kind in ("plain", "key", "clock"):
        g = graffiti(w, h // 2, kind).a
        y0 = h // 3
        on = g[..., 3] > 0
        base[y0:y0 + g.shape[0]][on] = g[on] * .8 + base[y0:y0 + g.shape[0]][on] * .2
    ridge = np.array([1.13, 1.02, 0.95, 0.72])[np.arange(h) % 4][:, None, None]  # corrugation
    base[..., :3] *= ridge
    for _ in range(w // 7):  # rain streaks
        x, y, n = r.integers(w), r.integers(h // 2), r.integers(h // 5, h // 2)
        base[y:y + n, x, :3] *= 0.84
    base[int(h * .86):, :, :3] *= 0.9  # kicked and dirty at the foot
    for _ in range(3):
        x, y = r.integers(4, w - 10), r.integers(h // 4, h - 12)
        base[y:y + 1, x:x + r.integers(3, 8), :3] = col(STEEL[6])[:3]
    out = C.of(np.clip(base, 0, 255).astype(np.uint8))
    for i in range(2):  # stickers
        x, y = int(r.integers(4, w - 14)), int(r.integers(h // 2, h - 12) // 4 * 4)
        c = ("#f2dcae", "#cf3b2a", "#4da696", "#f1b23c")[r.integers(4)]
        out.rect(x, y, 8, 6, c).rect(x + 1, y + 1, 4, 1, INK[2]).rect(x + 1, y + 3, 5, 1, INK[3]).px(x + 7, y, STEEL[3])
    return out


def hazard(w, h, off=0):
    c = C(w, h)
    for y in range(h):
        for x in range(w):
            c.a[y, x] = col(BRASS[4] if ((x + y + off) // 4) % 2 else INK[1])
    c.a[h - 1] = (c.a[h - 1] * .7).astype(np.uint8)
    c.a[..., 3] = 255
    return c


def build_shutter(name, w, h, slats):
    """w, h in units: the opening. Housing above, rails at the sides. Origin on the floor in the middle."""
    sh = h / slats
    m = Model(name, 256, bounds=(w / 16 + 3, h / 16 * 2 + 2), bounds_offset=(0, h / 32, 0))
    m.bone("root")
    m.bone("frame", parent="root")
    steel = lambda f, a, b: surface(a, b, GALV, f, 3, (name, "rail"), grain=.2)

    def housing(f, a, b):
        c = surface(a, b, GALV, f, 3, (name, "house"), grain=.22, scale=5)
        if f in ("north", "south"):
            for x in range(3, a, 12):
                c.px(x, 2, GALV[6]).px(x, 3, GALV[1])
            c.rect(0, b - 2, a, 1, GALV[1])
        return c
    m.cube("frame", (-w / 2 - 3, h, -4), (w + 6, 9, 8), housing)
    for s in (-1, 1):
        m.cube("frame", (s * (w / 2 + 1.5) - 1.5, 0, -2), (3, h, 4), steel)
    pics = {}
    dummy = curtain("plain", w, h)
    m.bone("curtain", parent="root")
    for i in range(slats):  # slat 0 is the lowest
        m.bone(f"slat{i}", (0, i * sh + sh / 2, 0), "curtain")
        y0 = int(h - (i + 1) * sh)

        def slat(f, a, b, y0=y0):
            if f in ("north", "south"):
                return C.of(dummy.a[y0:y0 + b, :a] if f == "north" else dummy.a[y0:y0 + b, :a][:, ::-1])
            return None
        m.cube(f"slat{i}", (-w / 2, i * sh, -0.5), (w, sh, 1), slat)
        pics[i] = (y0, int(sh))
    m.bone("foot", (0, 0, 0), "curtain")
    m.cube("foot", (-w / 2, -0.01, -1.2), (w, 4, 2.4), lambda f, a, b: hazard(a, b) if f in ("north", "south") else surface(a, b, GALV, f, 2, (name, "foot")))
    m.cube("foot", (-5, 4, -2), (10, 1.5, 1), lambda f, a, b: surface(a, b, BRASS, f, 4, "handle", grain=0))
    geo, atlas = m.build()
    write_json(RP / "models/entity" / f"{name}.geo.json", geo)
    # one texture per mural: the slat rectangles are repainted in the same atlas
    rects = {}
    for b in geo["minecraft:geometry"][0]["bones"]:
        if b["name"].startswith("slat"):
            rects[int(b["name"][4:])] = b["cubes"][0]["uv"]
    return m, geo, atlas, rects, pics


def textures(name, w, h, atlas, rects, pics, kinds):
    for k in kinds:
        a, cur = atlas.copy(), curtain(k, w, h).a
        for i, uv in rects.items():
            y0, sh = pics[i]
            for f in ("north", "south"):
                x, y = map(int, uv[f]["uv"])
                band = cur[y0:y0 + sh]
                a[y:y + sh, x:x + w] = band if f == "north" else band[:, ::-1]
        save_png(a, RP / "textures/entity/shutter" / f"{name}_{k}.png")


def roll(a, h, slats, keys, ease=None):
    """Moves the curtain: keys are (time, how far open 0..1, easing). Slats vanish when they reach the housing."""
    sh = h / slats
    track = []
    helper = Anim("x", 1)._track("c", "position", [(t, [0, o * h, 0], *e) for t, o, *e in keys])
    ch = helper.bones["c"]["position"]
    pts = [(0.0, ch[1])] if isinstance(ch, list) else [(float(t), v[1]) for t, v in ch.items()]
    for t, y in pts:
        track.append((t, y))
    for i in range(slats):
        top = (i + 1) * sh
        pos, sca = [], []
        for t, y in track:
            hidden = top + y > h + sh * .9
            pos.append((t, (0, round(min(y, h - i * sh), 2), 0)))
            sca.append((t, 0 if hidden else 1))
        # drop keys that change nothing
        s2 = [sca[0]] + [(sca[j][0], sca[j][1], "step") for j in range(1, len(sca)) if sca[j][1] != sca[j - 1][1]]
        a.pos(f"slat{i}", *_thin(pos))
        a.scale(f"slat{i}", *s2)
    a.pos("foot", *_thin([(t, (0, round(min(y, h - 2), 2), 0)) for t, y in track]))


def _thin(keys):
    out = [keys[0]]
    for j in range(1, len(keys) - 1):
        (t0, a), (t1, b), (t2, c) = out[-1], keys[j], keys[j + 1]
        f = (t1 - t0) / (t2 - t0)
        if abs(a[1] + (c[1] - a[1]) * f - b[1]) > 0.06:
            out.append(keys[j])
    if len(keys) > 1:
        out.append(keys[-1])
    return out


def anims(name, h, slats):
    A = []
    p = f"animation.gs.{name}"
    a = Anim(f"{p}.closed", 1, hold=True)
    a.scale("root", (0, 1))
    A.append(a)
    a = Anim(f"{p}.open", 1, hold=True)
    roll(a, h, slats, [(0, 1)])
    A.append(a)
    # falls out of nothing: frame pops in, curtain drops and bites the ground, everything rattles
    a = Anim(f"{p}.slam", 0.9, hold=True)
    a.scale("root", (0, (0.02, 1, 0.3)), (0.10, (1.06, 1, 1), "out"), (0.16, 1))
    roll(a, h, slats, [(0, 1), (0.10, 1), (0.26, 0, "in"), (0.33, 0.035, "out"), (0.40, 0, "in")])
    a.rot("root", (0.26, 0), (0.29, (2.2, 0, 0)), (0.33, (-1.6, 0, 0)), (0.38, (1.0, 0, 0)), (0.44, (-0.5, 0, 0)), (0.52, 0))
    a.pos("root", (0.26, 0), (0.28, (0, -1.2, 0)), (0.34, (0, .6, 0)), (0.42, 0))
    A.append(a)
    a = Anim(f"{p}.roll_up", 0.75, hold=True)
    roll(a, h, slats, [(0, 0), (0.08, -0.02), (0.55, 1, "inout"), (0.75, 1)])
    a.rot("root", (0.5, 0), (0.55, (-1.2, 0, 0)), (0.62, (.6, 0, 0)), (0.7, 0))
    A.append(a)
    a = Anim(f"{p}.fling", 0.5, hold=True)  # the jackpot: thrown open so hard that it bounces
    roll(a, h, slats, [(0, 0), (0.16, 1, "in"), (0.24, .9, "out"), (0.32, 1, "in")])
    a.rot("root", (0.14, 0), (0.18, (-3, 0, 0)), (0.24, (2, 0, 0)), (0.32, (-1, 0, 0)), (0.4, 0))
    A.append(a)
    a = Anim(f"{p}.rattle", 0.6, loop=False)
    a.rot("curtain", *[(round(i * .04, 3), ((-1) ** i * 1.4 * (1 - i / 15), 0, 0)) for i in range(15)])
    A.append(a)
    a = Anim(f"{p}.fold", 0.35, hold=True)  # leaves: folds to a line of light
    a.scale("root", (0, 1), (0.14, (1.04, 1.02, 1), "out"), (0.35, (0.0, 1.05, 0.2), "in"))
    A.append(a)
    a = Anim(f"{p}.half", 0.6, hold=True)  # Half Shut: pops in closed, leaning into the blow
    a.scale("root", (0, (1, .05, 1)), (0.12, (1, 1.08, 1), "out"), (0.2, 1))
    a.rot("root", (0, (14, 0, 0)), (0.16, (-5, 0, 0), "out"), (0.3, (-3, 0, 0), "sine"))
    A.append(a)
    a = Anim(f"{p}.kick", 0.45, hold=True)  # and out it goes, flat on the face of whoever stands there
    a.rot("root", (0, (-3, 0, 0)), (0.08, (-12, 0, 0), "out"), (0.24, (88, 0, 0), "in"), (0.3, (82, 0, 0)), (0.36, (88, 0, 0)))
    a.pos("root", (0.08, 0), (0.24, (0, 3, -10), "in"), (0.45, (0, 1, -14)))
    A.append(a)
    a = Anim(f"{p}.slide_left", 0.6, hold=True)  # Double Shutter: one from each side
    a.pos("root", (0, (46, 0, 0)), (0.12, (50, 0, 0), "out"), (0.26, (0, 0, 0), "in"), (0.32, (5, 0, 0), "out"), (0.4, (0, 0, 0), "in"))
    a.scale("root", (0, (1, 0, 1)), (0.1, 1, "out"))
    A.append(a)
    a = Anim(f"{p}.trap", 0.9, hold=True)  # Trapdoor: lies in the floor and opens
    a.rot("root", (0, (-90, 0, 0)))
    a.pos("root", (0, (0, 0.6, 0)))
    a.scale("root", (0, (1, 0.02, 1)), (0.1, 1, "back"))
    roll(a, h, slats, [(0, 0), (0.12, 0), (0.28, 1, "in"), (0.62, 1), (0.74, 0, "in")])
    A.append(a)
    save_anims(name, *A)


def main():
    m, geo, atlas, rects, pics = build_shutter("shutter_bay", 96, 72, 9)
    textures("bay", 96, 72, atlas, rects, pics, KINDS)
    anims("shutter_bay", 72, 9)
    m, geo, atlas, rects, pics = build_shutter("shutter_small", 48, 48, 6)
    textures("small", 48, 48, atlas, rects, pics, ["plain", "star", "bell", "key"])
    anims("shutter_small", 48, 6)
    print("  shutters done", atlas.shape)
    return KINDS


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Draws, rigs and animates everything that comes out of a shadow: the ten, what two or more of them become together, and the wheel.

Original art. No random noise: a clean rerun gives the same bytes. How the kit works is written in creature_kit.py.
Four legs (`beast`) and two legs (`giant`) are built by one function each, so a dog, a deer and an elephant differ by numbers, coat and what grows on them.
All of them wear the same mark of the technique: eyes that glow like the moon, and feet that are still wet with shadow.
Run:  python3 dev/tools/make_shadows.py [name]        without a name all of them
"""
import json
import math
import sys

import numpy as np

from creature_kit import FLESH, HOLD, RP, STEP, Creature, add, chain, fast, late, mix, rgb, smooth, step, track, wave, write

# ================================================================ paint

INK = "#05070F #0A0E1C #121930 #1D2747 #31406C #5D72AC"
MOON = "#4A5268 #747E96 #A3AEC2 #CAD3E0 #E6ECF4 #FBFDFF"
NIGHT = "#0B0C14 #14161F #1F222D #2D313E #434858 #646A7E"
RUST = "#2A120C #4A2113 #74371B #9E5325 #C77A38 #E6A85C"
BONE = "#3A3530 #6A6154 #9A8F7A #C6BA9F #E3D9C0 #F8F2E2"
DUN = "#2B1D16 #493325 #6E4F38 #93704F #B9956C #DDBF96"
HIDE = "#140F12 #231A1D #37292B #503C3B #6E5650 #937970"
SLATE = "#1E1C2A #322F45 #4A4663 #686383 #8C87A6 #B7B3CA"
AMBER = "#3A1808 #6B2F0C #A64E12 #D67A1E #F0A63C #FBD07A"
TIDE = "#07152B #0E2C50 #18507E #2B83B0 #5EBBD8 #B8ECF6"
GOLD = "#3A2608 #6B4812 #A5741F #D8A53A #F2CE6B #FFF0B8"
LIGHT = ("#BFD0FF", 60)  # what glows on all of them
FLESHY = "#3A1420 #6A2434 #9A3E4C #C46470 #E09298 #F6C4C4"


def ink(depth):
    """The wet hem: how a foot looks that has just come out of a shadow."""
    return rgb(INK.split()[depth])


def coat(tones, top=4, bottom=1, seed=0, marks=None, hem=0, grain=True):
    """Paint for a face: light above, dark below, a grain drawn by hand, a lit upper edge. marks(x, y, w, h) may answer with another step on the ramp (a number is added),
    a colour ("#RRGGBB"), a glowing one (("#RRGGBB", alpha)) or "." for a hole. hem: that many rows at the bottom are still shadow."""
    tones = [rgb(c) for c in tones.split()]

    def paint(w, h):
        px = np.zeros((h, w, 4), np.uint8)
        for y in range(h):
            for x in range(w):
                level = top + (bottom - top) * y / max(1, h - 1)
                if grain: level += .6 * STEP[FLESH[(y * 2 + seed * 5) % len(FLESH)][(x * 2 + y + seed * 7) % len(FLESH[0])]]
                if y == 0 and h > 3: level += .7
                if w > 4 and x in (0, w - 1): level -= .5
                mark = marks(x, y, w, h) if marks else None
                if mark == ".": continue
                if isinstance(mark, (int, float)): level, mark = level + mark, None
                colour = tones[int(max(0, min(5, round(level))))] if mark is None else rgb(mark if isinstance(mark, str) else mark[0])
                if hem and y >= h - hem and mark is None: colour = ink(2 if (y == h - hem) and (x + seed) % 3 else 1 if y < h - 1 else 0)
                px[y, x] = (*colour, mark[1] if isinstance(mark, tuple) else 255)
        return px
    return paint


def picture(rows, tones, keys=None, base=None):
    """A face drawn by hand: 0-5 are the ramp, "*" glows, "." is a hole, "_" keeps what `base` paints there, other letters come from keys."""
    tones, rows = tones.split(), rows.split()

    def paint(w, h):
        assert len(rows) == h and all(len(r) == w for r in rows), (w, h, rows)
        px = base(w, h) if base else np.zeros((h, w, 4), np.uint8)
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                if c == "_": continue
                if c == ".": px[y, x] = 0
                elif c == "*": px[y, x] = (*rgb(LIGHT[0]), LIGHT[1])
                elif c in "012345": px[y, x] = (*rgb(tones[int(c)]), 255)
                else: px[y, x] = (*rgb((keys or {})[c]), 255)
        return px
    return paint


def torn(depth=3, every=3, seed=0):
    """marks: an edge that hangs in tufts."""
    return lambda x, y, w, h: "." if y >= h - depth and (y - (h - depth)) >= [depth, 1, depth - 1, 0, 2][(x // max(1, every - 2) + seed) % 5] else None


def plume(x, y, w, h):
    """marks: a feather with its shaft in the middle, pointed at the lower end, and split here and there."""
    mid, out = (w - 1) / 2, abs(x - (w - 1) / 2)
    if out > mid * min(1, (h - y) / max(2, w * .7)) + .3: return "."
    return 1.4 if out < .6 else -.9 if (x + y * 2) % 5 == 0 else None


def stripes(tone, slant=1, every=5, wide=2, bend=0):
    return lambda x, y, w, h: tone if (x + int(slant * y) + int(bend * math.sin(y * 1.3))) % every < wide else None


def both(*marks):
    def mark(x, y, w, h):
        for m in marks:
            got = m(x, y, w, h)
            if got is not None: return got
    return mark


# ================================================================ clips that all of them share

def under(clip, deep, keys):
    """Moves the whole body up out of its shadow or down into it: the ground hides the rest. keys: (time, share that is out)."""
    root = clip.setdefault("bones", {}).setdefault("root", {})
    root["position"] = {f"{t:.4g}" if t else "0.0": [0, round(-deep * (1 - u), 2), 0] for t, u in keys}

    return clip


def finish(K, clips, deep, sheet=None):
    """rise, sink and die come from what the body does anyway, only that the floor takes it."""
    clips["rise"] = under(clips.pop("wake"), deep, [(0, 0), (.1, .05), (.32, 1.08), (.42, .97), (.52, 1)])
    clips["die"] = under(json.loads(json.dumps(clips["fall"])), deep, [(0, 1), (.35, .92), (1.0, 0)])
    clips["sink"] = under(clips.pop("fall"), deep, [(0, 1), (.12, 1.04), (.5, .0)])
    K.save(clips)


def moon_eye(rows, tones, base): return picture(rows, tones, base=base)


# ================================================================ four legs

def beast(name, tones, high, trunk, legs, neck, head, sheet=(64, 64), chest=None, belly=None, muzzle=None, nose="#0B0C14", face=None, tail=(3, 5, 2), marks=None, hem=3, stride=None, build=None, grow=1.0,
          strike="pounce", feet=None, tuck=0.0, seed=0, extra=None, bounds=(5, 4)):
    """high: how high the back is. trunk: width, height, length. legs: thickness above, below; feet: how far apart. neck: length, thickness, degrees it stands up. head: width, height, length."""
    w, h, l = trunk
    cw, ch, cl = chest or (w + 1, h + 1, round(l * .45))
    top = high
    hip, shoulder = l / 2 - 2.5, -l / 2 + 2.5
    t1, t2 = legs
    foot = 1.5
    reach = (top - 2 - foot) * 1.06
    lens = (round(reach * .5), round(reach * .56))
    out = (feet or w / 2 - t1 / 2 + .5)
    stances = {"arm": dict(at=(out, foot, shoulder - .5), bend=(.1, 0, 1), hand=(0, 0, 0)), "leg": dict(at=(out, foot, hip + 1.5), bend=(.1, 0, -1), hand=(0, 0, 0))}
    limbs = {f"{k}_{s}": ((f"{k}_{s}1", f"{k}_{s}2", f"paw_{k}_{s}"), lens, n) for k in ("arm", "leg") for s, n in (("l", 1), ("r", -1))}
    K = Creature(name, sheet=sheet, bounds=(*bounds, (0, bounds[1] / 2 - .5, 0)), limbs=limbs, stances=stances)
    fur = lambda a=4, b=1, s=0, m=marks, he=0: coat(tones, a, b, seed + s, m, he)
    under_ = coat(belly or tones, 2, 1, seed + 3)
    K.bone("root", None, (0, 0, 0))
    K.bone("body", "root", (0, top - h / 2, 2)).cube((-w / 2, top - h, -2), (w, h, round(l / 2 + 2)), all=fur(), up=fur(5, 4, 1), down=under_)
    K.bone("chest", "body", (0, top - h / 2, -1)).cube((-cw / 2, top - ch + .5, -l / 2), (cw, ch, cl), all=fur(4, 1, 2), up=fur(5, 4, 3), down=under_)
    nl, nw, up = neck
    K.bone("neck", "chest", (0, top - 1.5 - nw / 2 + 1, -l / 2 + 1.5), (-up, 0, 0)).cube((-nw / 2, top - 1 - nw, -l / 2 - nl + 1), (nw, nw + 1, nl + 1), all=fur(4, 2, 4), up=fur(5, 4, 5), down=under_)
    hw, hh, hl = head
    y0, z0 = top - 1 - nw / 2, -l / 2 - nl + 2
    K.bone("head", "neck", (0, y0, z0), (up, 0, 0)).cube((-hw / 2, y0 - hh / 2, z0 - hl), (hw, hh, hl), all=fur(4, 1, 6), up=fur(5, 4, 7), north=face(fur(4, 2, 6)) if face else fur(4, 2, 6))
    if muzzle:
        mw, mh, ml = muzzle
        K["head"].cube((-mw / 2, y0 - hh / 2 + 1, z0 - hl - ml), (mw, mh, ml), all=fur(4, 2, 8), up=fur(5, 4, 8), north=coat(tones, 3, 1, seed, lambda x, y, w_, h_: nose if y == 0 and 0 < x < w_ - 1 else None))
        K.bone("jaw", "head", (0, y0 - hh / 2 + 1, z0 - hl + 1)).cube((-mw / 2 + .5, y0 - hh / 2, z0 - hl - ml + 1), (mw - 1, 1, ml), all=fur(2, 1, 9), up=coat(FLESHY, 2, 1, grain=False))
    else:
        K.bone("jaw", "head", (0, y0 - hh / 2, z0 - hl / 2))
    links = []
    n, tl, tw = tail
    for i in range(n):
        links.append(f"tail{i + 1}")
        K.bone(links[-1], links[-2] if i else "body", (0, top - 2, l / 2 - .5 + i * tl), (-38 if i == 0 else 8, 0, 0)).cube((-tw / 2, top - 2 - tw / 2, l / 2 - .5 + i * tl), (tw, tw, tl + 1), all=fur(4, 2, i + 9, None), up=fur(5, 4, i))
    for k, z, parent in (("arm", shoulder, "chest"), ("leg", hip, "body")):
        for s, sx in (("l", 1), ("r", -1)):
            x, y = sx * out, top - 2
            K.bone(f"{k}_{s}1", parent, (x, y, z)).cube((x - t1 / 2, y - lens[0], z - t1 / 2 - (.5 if k == "leg" else 0)), (t1, lens[0] + 1, t1 + (1 if k == "leg" else 0)), all=fur(3, 2, len(k + s)))
            K.bone(f"{k}_{s}2", f"{k}_{s}1", (x, y - lens[0], z)).cube((x - t2 / 2, y - lens[0] - lens[1], z - t2 / 2), (t2, lens[1] + 1, t2), all=fur(3, 2, len(k) + 2, None, hem))
            K.bone(f"paw_{k}_{s}", f"{k}_{s}2", (x, y - lens[0] - lens[1], z)).cube((x - t2 / 2 - .5, y - sum(lens) - foot, z - t2 / 2 - 1.5), (t2 + 1, 2, t2 + 2), all=lambda a, b: np.dstack([np.full((b, a), v, np.uint8) for v in (*ink(1), 255)]))
    if build: build(K, dict(top=top, y0=y0, z0=z0, hw=hw, hh=hh, hl=hl, w=w, h=h, l=l, fur=fur, cw=cw))
    rig = K.rig()
    size = top / 14
    far = stride or round(top * 1.5)
    trunk_ = [b for b in K.bones if b.startswith("trunk")]
    ears = [b for b in K.bones if b.startswith("ear")]

    def hang(t, period, more=1.0):
        """Tail, ears and trunk go on moving whatever the rest does."""
        out_ = add(chain(links, 0, t, 7 * more, period, .14, 1), chain(links, 0, t, 3 * more, period / 2, .1, 0))
        if trunk_: out_ = add(out_, chain(trunk_, 0, t, 5 * more, period, .1, 0), chain(trunk_, 0, t, 4 * more, period * 2, .1, 2))
        for i, e in enumerate(ears): out_ = add(out_, {e: {"rotation": (0, (6 if "big" not in e else 14) * wave(t, period, .2 * i) * more, 0)}})
        return out_

    def idle(t):
        b = wave(t, 2)
        look = track(t, (0, 0), (1.2, 0), (1.5, 16), (2.3, 16), (2.6, -9), (3.3, -9), (3.7, 0))
        return add(hang(t, 4), {"body": {"position": (0, .25 * size * b - .2, 0)}, "chest": {"rotation": (1.1 * b, 0, 0), "scale": (1 + .012 * b, 1 + .02 * b, 1)}, "neck": {"rotation": (1.4 * wave(t, 2, .15), float(look) * .4, 0)},
                                "head": {"rotation": (-1.5 * wave(t, 2, .25), float(look) * .6, 0)}, "jaw": {"rotation": (3 + 3 * wave(t, 1), 0, 0)}}), {}

    def walk(p):
        steps = {}
        for limb, lag in (("arm_l", 0), ("leg_r", .07), ("arm_r", .5), ("leg_l", .57)):
            ahead, lift = step((p + lag) % 1, far, .22 * top)
            x, y, z = stances[limb[:3]]["at"]
            steps[limb] = dict(at=(x, y + lift, z - ahead), hand=(-9 * lift / size if ahead < 0 else 5 * lift / size, 0, 0))
        a = 2 * math.pi * p
        return add(hang(p, 1, 1.4), {"body": {"position": (0, .6 * size * math.cos(2 * a) - .7 * size, 0), "rotation": (1.6 * math.sin(2 * a), 0, 2 * math.sin(a))}, "chest": {"rotation": (1.4 * math.cos(2 * a), 3 * math.cos(a), 0)},
                                     "neck": {"rotation": (4 + 3 * math.cos(2 * a - 1), -2 * math.cos(a), 0)}, "head": {"rotation": (-3 - 2.5 * math.cos(2 * a - 1.4), 0, -2 * math.sin(a))}, "jaw": {"rotation": (8, 0, 0)}}), steps

    q = lambda limb, dx=0, dy=0, dz=0, pitch=0: dict(at=tuple(np.array(stances[limb[:3]]["at"]) + (dx, dy, dz)), hand=(pitch, 0, 0))

    def pounce(t):
        """Down on the elbows, ears back, a breath: then everything goes at once."""
        c, f, d = float(track(t, (0, 0), (.3, 1), (.5, 1.1), (.58, 0, fast))), float(track(t, (.5, 0), (.58, 1, fast), (.78, 1), (.92, 0))), float(track(t, (.86, 0), (.95, 1), (1.2, 0)))
        shake = .3 * wave(t, .07) * (c > .8)
        body = add(hang(t, 1.2), {"body": {"position": (shake, (-.24 * c + .1 * f - .16 * d) * top, (.16 * c - .1 * f) * top), "rotation": (9 * c - 14 * f + 8 * d, 0, 0)}, "chest": {"rotation": (4 * c - 6 * f, 0, 0)},
                                  "neck": {"rotation": (-14 * c + 16 * f, 0, 0)}, "head": {"rotation": (4 * c - 4 * f - 8 * d, 0, 0)}, "jaw": {"rotation": (12 * c + 40 * f, 0, 0)}, links[0]: {"rotation": (-20 * c + 30 * f, 0, 0)}} if links else {})
        far_ = .62 * top
        return body, {**{f"arm_{s}": q("arm", 0, .5 * far_ * f, -.18 * top * c - far_ * f, 60 * f) for s in "lr"}, **{f"leg_{s}": q("leg", 0, .25 * far_ * f, -.1 * top * c + far_ * f, -60 * f) for s in "lr"}}

    def charge(t):
        """Scrapes the ground twice with its head down, then it does not stop any more."""
        low = float(track(t, (0, 0), (.25, 1), (1.6, 1), (1.9, 0)))
        scrape = float(track(t, (.2, 0), (.3, 1), (.45, -1), (.5, 0), (.6, 1), (.75, -1), (.8, 0)))
        run = float(track(t, (.8, 0), (.9, 1), (1.6, 1), (1.75, 0)))
        p = (t - .8) / .4
        steps = {}
        for limb, lag in (("arm_l", 0), ("arm_r", .12), ("leg_l", .5), ("leg_r", .62)):
            ahead, lift = step((p + lag) % 1, far * 1.5, .32 * top)
            steps[limb] = q(limb, 0, lift * run, -ahead * run + .1 * top * low * (1 - run), 0)
        if t < .8: steps["arm_r"] = q("arm", 0, .1 * top * abs(scrape), .22 * top * -scrape, -20 * abs(scrape))
        bob = math.sin(2 * math.pi * p) * run
        return add(hang(t, .6, 1.6), {"body": {"position": (0, (-.12 * low + .05 * bob) * top, 0), "rotation": (6 * low + 6 * bob, 0, 0)}, "neck": {"rotation": (24 * low - 3 * bob, 0, 0)}, "head": {"rotation": (14 * low, 0, 0)}, "jaw": {"rotation": (5, 0, 0)}}), steps

    def claws(t):
        """Three blows, and the third one lets the first two wait for it."""
        side = [("arm_r", .3), ("arm_l", .55), ("arm_r", .95)]
        steps, turn_, rear = {}, 0.0, float(track(t, (0, 0), (.25, 1), (1.05, 1.1), (1.3, 0)))
        for limb, at in side:
            raise_, hit = float(track(t, (at - .2, 0), (at - .04, 1), (at + .03, 0, fast))), float(track(t, (at - .04, 0), (at + .03, 1, fast), (at + .18, 0)))
            if raise_ + hit > 0:
                steps[limb] = q("arm", 3 * raise_ - 5 * hit, .75 * top * raise_ + .2 * top * hit, -.25 * top * raise_ - .75 * top * hit, -40 * raise_ + 50 * hit)
                turn_ += (1 if limb == "arm_r" else -1) * (14 * raise_ - 20 * hit)
        return add(hang(t, .8, 1.4), {"body": {"position": (0, -.06 * top * rear, .06 * top * rear), "rotation": (-12 * rear, .4 * turn_, 0)}, "chest": {"rotation": (-6 * rear, .6 * turn_, 0)}, "neck": {"rotation": (12 * rear, -.4 * turn_, 0)}, "jaw": {"rotation": (26 * rear, 0, 0)}}), steps

    def call(t):
        """Rears its head and holds it there: light, or water, comes of it."""
        back, on = float(track(t, (0, 0), (.45, 1), (.6, 0, fast))), float(track(t, (.5, 0), (.62, 1, fast), (1.5, 1), (1.8, 0)))
        lift = chain(trunk_, 0) if not trunk_ else {b: {"rotation": ((-16 if i else -30) * on - 14 * back * (i > 1), 0, 0)} for i, b in enumerate(trunk_)}
        return add(hang(t, 1), lift, {"body": {"position": (0, -.03 * top * on, .06 * top * back), "rotation": (-7 * back + 3 * on, 0, 0)}, "neck": {"rotation": (-22 * back + (6 if trunk_ else -18) * on, 0, 0)}, "head": {"rotation": (-8 * back + 1.2 * wave(t, .1) * on, 0, 0)}, "jaw": {"rotation": (10 * back + 24 * on, 0, 0)}}), {}

    def wake(t):
        u = float(track(t, (0, 1), (.3, .7), (.55, 0)))
        return add(hang(t, 1), {"body": {"rotation": (-16 * u, 0, 0)}, "neck": {"rotation": (-20 * u, 0, 0)}, "head": {"rotation": (12 * u, 0, 26 * u * wave(t, .16))}, "jaw": {"rotation": (24 * u, 0, 0)}}), {}

    def fall(t):
        u = float(track(t, (0, 0), (.45, 1)))
        return {"body": {"position": (0, -.3 * top * u, 0), "rotation": (6 * u, 0, 5 * u)}, "neck": {"rotation": (24 * u, 0, 0)}, "head": {"rotation": (12 * u, 0, 8 * u)}}, {}

    act, long = {"pounce": (pounce, 1.25), "charge": (charge, 2.0), "claws": (claws, 1.35), "call": (call, 1.85)}[strike]
    clips = {"idle": rig.bake(idle, 4, 12, True), "walk": rig.bake(walk, 1, 20, True), "strike": rig.bake(act, long, 20, HOLD), "wake": rig.bake(wake, .6, 20, HOLD), "fall": rig.bake(fall, 1.0, 12, HOLD)}
    clips["walk"]["anim_time_update"] = "variable.walk"
    if extra: extra(K, rig, clips)
    finish(K, clips, high * 1.5 + 10)
    return far


# ---- the dogs

def dog_face(mark):
    return lambda base: picture("_____m_ ____m_m __*_*__ __*_*__ _______ _______".replace("_____m_ ____m_m", mark), MOON, {"m": "#1D2747", "l": "#E6ECF4"}, base)


def dog(name, tones, mark, face):
    def build(K, s):
        fur, y, z, top = s["fur"], s["y0"], s["z0"], s["top"]
        for side, x in (("l", 1), ("r", -2.9)):
            K.bone(f"ear_{side}", "head", (x + 1, y + 3, z - 2), (-8, 0, 12 if side == "l" else -12)).cube((x, y + 2.5, z - 2.5), (2, 4, 1), all=fur(5, 2), north=coat(tones, 4, 1, 0, lambda x_, y_, w, h: "#1D2747" if y_ > 1 and x_ == 0 else None))
        # a ruff that hangs in tufts round the neck, and hair that stands up along the back
        K.bone("ruff", "chest", (0, top, -7)).cube((-5, top - 8, -9.5), (10, 9, 6), all=coat(tones, 5, 2, 4, torn(3)), up=fur(5, 4, 3))
        ridge = coat(tones, 5, 3, 1, lambda x, y, w, h: "." if y < [2, 0, 1, 3, 1, 2, 0][x % 7] else mark)
        K["chest"].cube((0, top, -7), (0, 4, 9), west=ridge, east=ridge)
        K["body"].cube((0, top - .5, 0), (0, 3, 8), west=ridge, east=ridge)
    beast(name, tones, 15, (7, 7, 17), (3, 2), (4, 5, 32), (7, 6, 5), muzzle=(3, 3, 4), face=dog_face(face), tail=(4, 4, 3), build=build, seed=len(name), belly=tones)


def dogs():
    dog("dog_white", MOON, None, "___m___ __m_m__")
    dog("dog_black", NIGHT, None, "__l_l__ ___l___")


def totality():
    """Both dogs in one: black with the white one's marks running through it, and twice their size."""
    veins = lambda x, y, w, h: "#CAD3E0" if (x + int(2.2 * math.sin(y * .9 + 1))) % 9 == 0 and h > 6 and y % 7 < 5 else None

    def build(K, s):
        fur, y, z, top = s["fur"], s["y0"], s["z0"], s["top"]
        for side, x, k in (("l", 1.5, 1), ("r", -4.5, -1)):
            K.bone(f"ear_{side}", "head", (x + 1.5, y + 4, z - 2), (-22, 0, 16 * k)).cube((x, y + 4, z - 3), (3, 7, 1), all=coat(NIGHT, 4, 1), north=coat(MOON, 4, 1, 0, lambda x_, y_, w, h: "#0B0C14" if x_ in (0, w - 1) else None))
            K["jaw"].cube((x + (.5 if k > 0 else 1.5), y - 2.6, z - 13), (1, 3, 1), all=coat(BONE, 5, 3, grain=False))
        K.bone("ruff", "chest", (0, top, -11)).cube((-8, top - 12, -14), (16, 15, 9), all=coat(MOON, 5, 1, 4, torn(5, 4)), up=coat(MOON, 5, 3))
        for i, (at, tall) in enumerate(((-9, 6), (-4, 8), (1, 7), (6, 5), (10, 4))):
            spike = coat(MOON if i % 2 else NIGHT, 3, 5, i, lambda x, y_, w, h: "." if x > w * (y_ + 1) / h else None)
            K["chest" if at < 0 else "body"].cube((0, top - 1, at), (0, tall, 6), west=spike, east=lambda w, h, p=spike: p(w, h)[:, ::-1])
        for limb in ("arm_l", "arm_r", "leg_l", "leg_r"):
            paw = K[f"paw_{limb}"]
            x, y_, z_ = paw.pivot
            for dx in (-2, 0, 2): paw.cube((x + dx - .5, y_ - 1.5, z_ - 6), (1, 1, 3), all=coat(BONE, 5, 3, grain=False))
    face = lambda base: picture("___5_____5__ ____5___5___ __**5___5**_ ___**5_5**__ _____5_5____ ____________ ____________ ____________ ____________", MOON, base=base)
    beast("totality", NIGHT, 26, (12, 12, 27), (5, 4), (6, 9, 34), (12, 9, 8), sheet=(128, 64), muzzle=(6, 5, 7), face=face, tail=(5, 6, 4), marks=veins, build=build, belly=MOON, bounds=(7, 5))


# ---- deer, ox, tiger, elephant

def deer():
    spots = lambda x, y, w, h: "#F6E9CF" if h > 4 and (x * 5 + y * 3) % 17 == 0 and y < h - 3 else None

    def build(K, s):
        y, z, hl = s["y0"], s["z0"], s["hl"]
        horn = coat(BONE, 5, 3, 1, grain=False)
        for side, k in (("l", 1), ("r", -1)):
            K.bone(f"ear_{side}", "head", (2.5 * k, y + 2, z - 1), (0, 0, 60 * k)).cube((2.5 * k - 1, y + 2, z - 1.5), (2, 4, 1), all=s["fur"](4, 2))
            a = K.bone(f"horn_{side}", "head", (1.5 * k, y + 3, z - 2), (18, -8 * k, 24 * k))
            x = 1.5 * k
            a.cube((x - .5, y + 2.5, z - 2.5), (1, 9, 1), all=horn).cube((x - .5, y + 6, z - 6.5), (1, 1, 5), all=horn).cube((x - .5, y + 6, z - 6.5), (1, 5, 1), all=horn)
            b = K.bone(f"horn_{side}b", f"horn_{side}", (x, y + 11, z - 2), (-22, 0, -14 * k))
            b.cube((x - .5, y + 11, z - 2.5), (1, 9, 1), all=horn).cube((x - .5, y + 14, z - 6), (1, 1, 4), all=horn).cube((x - .5, y + 14, z - 6), (1, 4, 1), all=horn)
            b.cube((x + (.5 if k > 0 else -4.5), y + 12, z - 2.5), (4, 1, 1), all=horn).cube((x + (3.5 if k > 0 else -4.5), y + 12, z - 2.5), (1, 5, 1), all=horn)
            # light hangs in the forks, like leaves
            leaf = coat(MOON, 5, 4, 0, lambda x_, y_, w, h: LIGHT if (x_ + y_) % 3 == 0 else ("#E6ECF4", 120) if (x_ + 2 * y_) % 5 == 1 else ".")
            b.cube((x - 3, y + 14, z - 2), (6, 6, 0), north=leaf, south=leaf)
        K.bone("ruff", "chest", (0, s["top"], -8)).cube((-4.5, s["top"] - 9, -11), (9, 9, 4), all=coat(BONE, 5, 2, 2, torn(4)))
    face = lambda base: picture("_44444_ _4*4*4_ _*444*_ _44444_ _______ _______", DUN, base=base)
    beast("deer", DUN, 25, (8, 9, 20), (3, 2), (9, 5, 56), (7, 6, 6), sheet=(64, 64), muzzle=(3, 3, 4), face=face, tail=(1, 3, 3), marks=spots, belly=BONE, build=build, strike="call", bounds=(5, 5), hem=4)


def horns(K, s, wide, long):
    y, z = s["y0"], s["z0"]
    horn = coat(BONE, 5, 2, 1, lambda x, y_, w, h: -1 if (x + y_) % 3 == 0 else None)
    for side, k in (("l", 1), ("r", -1)):
        x = k * s["hw"] / 2
        a = K.bone(f"horn_{side}", "head", (x, y + 2, z - 3), (0, 0, 14 * k)).cube((x if k > 0 else x - wide, y + .5, z - 4.5), (wide, 3, 3), all=horn)
        x += k * (wide - 1.5)
        b = K.bone(f"horn_{side}b", f"horn_{side}", (x, y + 2, z - 3), (-14, 0, 0)).cube((x - 1.2, y + 1, z - 3 - long), (2, 2, long), all=horn)
        K.bone(f"horn_{side}c", f"horn_{side}b", (x, y + 2, z - 2 - long), (-20, 0, 0)).cube((x - .7, y + 1.5, z - 2 - long - 5), (1, 1, 5), all=coat(MOON, 5, 4, grain=False))


def ox():
    scars = lambda x, y, w, h: "#937970" if (x * 2 - y) % 19 == 0 and w > 8 else None

    def build(K, s):
        top, y, z = s["top"], s["y0"], s["z0"]
        horns(K, s, 5, 9)
        K["chest"].cube((-6, top - 1, -11), (12, 5, 10), all=coat(HIDE, 4, 2, 3, torn(2)), up=coat(HIDE, 5, 3))
        mane = coat(NIGHT, 3, 1, 2, torn(5))
        K.bone("ruff", "neck", (0, y, z)).cube((-5.5, y - 8, z - 1), (11, 9, 3), all=mane)
        ring = picture("_333_ 3___3 3___3 _333_".replace("_", "."), GOLD)
        K["head"].cube((-2.5, y - 8, z - s["hl"] - 5.2), (5, 4, 0), north=ring, south=ring)
        for side, k in (("l", 1), ("r", -1)): K.bone(f"ear_{side}", "head", (k * 4, y + 1, z - 1), (0, 0, -20 * k)).cube((k * 4 if k > 0 else -8, y, z - 1.5), (4, 2, 1), all=s["fur"](3, 1))
    face = lambda base: picture("_________ __4___4__ __**_**__ ___*_*___ _________ _________ _________ _________", HIDE, base=base)
    beast("ox", HIDE, 22, (13, 14, 26), (5, 4), (5, 9, 4), (9, 8, 7), sheet=(128, 64), chest=(15, 16, 13), muzzle=(7, 5, 5), face=face, tail=(4, 4, 2), marks=scars, build=build, strike="charge", bounds=(6, 4))


def tiger():
    lines = lambda x, y, w, h: "#14161F" if (x + int(1.7 * math.sin(y * .7 + x // 6))) % 6 < 2 - (y > h * .75) and h > 3 else None

    def build(K, s):
        y, z, hl = s["y0"], s["z0"], s["hl"]
        for side, x, k in (("l", 1.5, 1), ("r", -4.5, -1)):
            K.bone(f"ear_{side}", "head", (x + 1.5, y + 3.5, z - 2), (0, 0, 14 * k)).cube((x, y + 3, z - 2.5), (3, 3, 1), all=s["fur"](4, 2), north=coat(BONE, 4, 2))
            K["head"].cube((x + (1 if k > 0 else 1), y - 5.5, z - hl - 2.6), (1, 4, 1), all=coat(BONE, 5, 4, grain=False))
        # a strip of paper is pasted on its brow, as on the dead: it lifts when the beast runs
        slip = picture("55555 5k5k5 55k55 5kkk5 55k55 5k5k5 55k55 5kkk5 55555 5.5.5", BONE, {"k": "#1D2747"})
        K.bone("ear_slip", "head", (0, y + 4, z - hl - .4), (-9, 0, 0)).cube((-2.5, y - 6, z - hl - .4), (5, 10, 0), north=slip, south=lambda w, h: slip(w, h)[:, ::-1])
        K.bone("ruff", "neck", (0, y, z)).cube((-6, y - 6, z - 1), (12, 12, 3), all=coat(BONE, 5, 3, 1, both(torn(3), stripes("#2D313E", 0, 4, 1))))
    face = lambda base: picture("__k___k__ ___k_k___ _**___**_ __**_**__ _5_____5_ 555___555 55_____55 _________", AMBER, {"k": "#14161F"}, base)
    beast("tiger", AMBER, 18, (10, 10, 25), (4, 3), (4, 8, 16), (9, 8, 7), sheet=(128, 64), muzzle=(5, 4, 3), face=face, tail=(5, 5, 2), marks=lines, belly=BONE, build=build, strike="claws", bounds=(6, 4))


def trunks(K, s, tones, n=5, size=4, long=5, tusk=True):
    y, z = s["y0"] - 1, s["z0"] - s["hl"]
    ribbed = lambda x, y_, w, h: -1 if y_ % 2 else None
    for i in range(n):
        t = max(2, size - i // 2)
        K.bone(f"trunk{i + 1}", f"trunk{i}" if i else "head", (0, y - i * long, z - .5), (-12 if i < 2 else 8, 0, 0)).cube((-t / 2, y - (i + 1) * long, z - t / 2 - .5), (t, long + 1, t), all=coat(tones, 4 - i // 2, 2, i, ribbed))
    if tusk:
        for k in (1, -1): K.bone(f"tusk{k}", "head", (4 * k, y - 2, z), (-28, -8 * k, 0)).cube((4 * k - 1, y - 3, z - 9), (2, 2, 10), all=coat(BONE, 5, 3))


def elephant():
    swirl = lambda x, y, w, h: "#CAD3E0" if w > 9 and h > 9 and abs(math.hypot(x - w * .5, y - h * .45) - (3.2 if min(w, h) < 18 else 5.5)) < .55 and (x + y) % 7 else None

    def build(K, s):
        y, z, hw = s["y0"], s["z0"], s["hw"]
        trunks(K, s, SLATE, 6, 5, 4)
        for side, k in (("l", 1), ("r", -1)):
            leaf = coat(SLATE, 4, 2, 2, both(torn(3, 4, 1), lambda x, y_, w, h: "#93708A" if 2 < x < w - 2 and 2 < y_ < h - 4 and (x + y_) % 3 else None))
            K.bone(f"ear_big_{side}", "head", (k * hw / 2, y + 4, z - 3), (0, 24 * k, 6 * k)).cube((k * hw / 2 if k > 0 else -hw / 2 - 12, y - 9, z - 3), (12, 16, 1), all=coat(SLATE, 4, 1, 3), north=leaf, south=leaf)
        K["head"].cube((-4, y + 6, z - 9), (8, 3, 7), all=coat(SLATE, 5, 3, 5), up=coat(SLATE, 5, 5))
        cloth = coat(INK, 4, 2, 0, both(torn(4, 4), lambda x, y_, w, h: "#D8A53A" if y_ == h - 6 or (x + y_ * 2) % 13 == 0 else None))
        K["body"].cube((-12.5, s["top"] - 13, -3), (25, 14, 11), all=cloth, up=coat(INK, 4, 3, 2, lambda x, y_, w, h: "#D8A53A" if y_ in (1, h - 2) or x == w // 2 else None))
    face = lambda base: picture("______________ ______________ ______________ __**______**__ __*________*__ ______________ ______________ ______________ ______________ ______________ ______________ ______________ ______________", SLATE, base=base)
    beast("elephant", SLATE, 34, (22, 21, 32), (8, 8), (4, 14, 4), (14, 13, 11), sheet=(256, 64), chest=(24, 23, 14), face=face, tail=(3, 5, 2), marks=swirl, build=build, strike="call", bounds=(8, 6), hem=5, stride=36)


def tidal_bull():
    """Ox and elephant in one, and the water has stayed in it: it runs down its neck where other bulls have hair."""
    glow = lambda x, y, w, h: ("#5EBBD8", 90) if (x + int(2 * math.sin(y * .8))) % 11 == 0 and h > 9 and y < h - 4 else None

    def build(K, s):
        horns(K, s, 7, 12)
        trunks(K, s, TIDE, 4, 4, 4, tusk=False)
        top, y, z = s["top"], s["y0"], s["z0"]
        wet = coat(TIDE, 5, 2, 2, both(torn(6, 4), lambda x, y_, w, h: ("#B8ECF6", 70) if (x * 2 + y_) % 9 == 0 else None))
        K.bone("ruff", "chest", (0, top, -14)).cube((-10, top - 14, -18), (20, 18, 6), all=wet, up=coat(TIDE, 5, 4))
        for i, at in enumerate((-10, -3, 4, 11)):
            crest = coat(TIDE, 5, 3, i, lambda x, y_, w, h: "." if y_ < h * (x / w) ** 1.6 else ("#B8ECF6", 60) if y_ < h * (x / w) ** 1.6 + 1.5 else None)
            K["chest" if at < 0 else "body"].cube((0, top - 1, at), (0, 8 - i, 8), west=crest, east=lambda w, h, p=crest: p(w, h)[:, ::-1])
        for side, k in (("l", 1), ("r", -1)): K.bone(f"ear_big_{side}", "head", (k * 6, y + 2, z - 2), (0, 26 * k, -10 * k)).cube((k * 6 if k > 0 else -14, y - 5, z - 2), (8, 9, 1), all=coat(TIDE, 3, 1, 1, torn(3)))
    face = lambda base: picture("____________ ____________ __**____**__ ___**__**___ ____________ ____________ ____________ ____________ ____________ ____________", TIDE, base=base)
    beast("tidal_bull", "#070B18 #0E1628 #18233C #263654 #3C5478 #6786A8", 32, (18, 19, 34), (7, 6), (6, 12, 2), (12, 10, 9), sheet=(256, 64), chest=(21, 22, 16), face=face, tail=(5, 5, 3), marks=glow, build=build, strike="charge", bounds=(8, 6), hem=5, stride=40)


# ================================================================ toad, rabbits, bird, serpent, and the toads that fly

def frog(K, parent, at, size, tones, belly, name="", wings=None, legs=True):
    """A squat body with its eyes on top. at: where its belly rests."""
    x, y, z = at
    w, h, l = size
    warts = lambda a, b, w_, h_: 1.5 if (a * 7 + b * 5) % 13 == 0 else None
    b = K.bone(f"{name}torso", parent, (x, y + 1, z + l / 4))
    b.cube((x - w / 2, y, z - l / 2), (w, h, l), all=coat(tones, 4, 1, 1, warts), up=coat(tones, 5, 3, 2, warts), down=coat(belly, 4, 3), north=coat(belly, 4, 3, 1, lambda a, b_, w_, h_: -1 if b_ % 2 else None))
    m = K.bone(f"{name}mouth", f"{name}torso", (x, y + h * .55, z - l / 2 + 2))
    mh = max(2, round(h * .55))
    m.cube((x - w / 2 - .4, y + h * .55, z - l / 2 - max(1, l // 6)), (w + 1, mh, round(l * .6)), all=coat(tones, 4, 2, 3, lambda a, b_, w_, h_: "#05070F" if b_ == h_ - 1 else warts(a, b_, w_, h_)), up=coat(tones, 5, 4, 4, warts), down=coat(FLESHY, 2, 1))
    e = max(2, round(w * .24))
    for k in (1, -1):
        eye = coat(MOON, 5, 4, grain=False, marks=lambda a, b_, w_, h_: "#05070F" if b_ == h_ // 2 and 0 < a < w_ - 1 or (w_ < 3 and b_ == 1 and a == 0) else LIGHT)
        m.cube((x + k * (w / 2 - e / 2) - e / 2, y + h * .55 + mh - 1, z - l / 2 - .5), (e, e, e), all=coat(tones, 5, 3), north=eye)
    return b


def toad():
    limbs = {f"{k}_{s}": ((f"{k}_{s}1", f"{k}_{s}2", f"paw_{k}_{s}"), (7, 8) if k == "leg" else (6, 6), n) for k in ("arm", "leg") for s, n in (("l", 1), ("r", -1))}
    stances = {"arm": dict(at=(9, 1, -7), bend=(1, .4, .6), hand=(0, 20, 0)), "leg": dict(at=(11, 1, 5), bend=(.3, 1, -.6), hand=(0, 30, 0))}
    K = Creature("toad", sheet=(128, 64), bounds=(5, 3, (0, 1, 0)), limbs=limbs, stances=stances)
    K.bone("root", None, (0, 0, 0)); K.bone("body", "root", (0, 4, 2), (-14, 0, 0))
    skin = "#0C1222 #16223C #243657 #3A527A #5C78A2 #8FA8CC"
    frog(K, "body", (0, 3, 0), (15, 9, 15), skin, BONE)
    seal = picture("..555.. .5...5. 5..5..5 5.555.5 5..5..5 .5...5. ..555..", MOON)
    K["torso"].cube((-3.5, 12.1, -1), (7, 0, 7), up=seal)  # the mark of the technique on its back
    K.bone("tongue", "torso", (0, 9, -7)).cube((-1.5, 8.4, -23), (3, 1, 16), all=coat(FLESHY, 4, 3, 1), up=coat(FLESHY, 5, 4))
    K.bone("tip", "tongue", (0, 9, -23)).cube((-2.5, 7.4, -25), (5, 3, 3), all=coat(FLESHY, 5, 3))
    skin_ = coat(skin, 4, 2, 3)
    wet = lambda a, b: np.dstack([np.full((b, a), v, np.uint8) for v in (*ink(1), 255)])
    for s, k in (("l", 1), ("r", -1)):
        for limb, x, y, z, t, lens, parent in ((f"arm_{s}", 6 * k, 6, -4, 3, (6, 6), "torso"), (f"leg_{s}", 6 * k, 5, 6, 4, (7, 8), "torso")):
            K.bone(f"{limb}1", parent, (x, y, z)).cube((x - t / 2, y - lens[0], z - t / 2), (t, lens[0] + 1, t), all=skin_)
            K.bone(f"{limb}2", f"{limb}1", (x, y - lens[0], z)).cube((x - t / 2 + .5, y - sum(lens), z - t / 2 + .5), (t - 1, lens[1] + 1, t - 1), all=coat(skin, 3, 2, 2, None, 3))
            K.bone(f"paw_{limb}", f"{limb}2", (x, y - sum(lens), z)).cube((x - 2.5, y - sum(lens) - 1, z - 5), (5, 1, 6), all=wet)
    rig = K.rig()
    gone = {"tongue": {"scale": (.01, .01, .01)}}
    puff = lambda b: {"torso": {"scale": (1 + .03 * b, 1 + .04 * b, 1)}}

    def idle(t):
        gulp = float(track(t, (2.0, 0), (2.15, 1), (2.3, 0), (2.4, .7), (2.55, 0)))
        return add(gone, puff(wave(t, 1.5)), {"body": {"position": (0, .3 * wave(t, 1.5), 0)}, "mouth": {"rotation": (-5 * gulp, 0, 0)}}), {}

    def hop(p):
        air = max(0.0, math.sin(math.pi * min(1, p / .7)))
        low = float(track(p, (.68, 0), (.78, 1), (1, 0)))
        back = math.cos(math.pi * min(1, p / .7)) * (p < .7)
        reach = lambda limb, d: dict(at=tuple(np.array(stances[limb]["at"]) + d), hand=(40 * back * air, 20, 0))
        return add(gone, {"body": {"position": (0, 9 * air - 1.6 * low, 0), "rotation": (-16 * back * (p < .7), 0, 0)}, "mouth": {"rotation": (-4 * low, 0, 0)}}), {
            **{f"arm_{s}": reach("arm", (0, 7 * air, -4 * air * (1 - back))) for s in "lr"}, **{f"leg_{s}": reach("leg", (1 * air, 7 * air, 9 * air * max(0, back))) for s in "lr"}}

    def lash(t):
        """Fills its cheeks, then the tongue is out: how far, the script says (`jjk:reach`)."""
        fill, out_ = float(track(t, (0, 0), (.42, 1), (.5, 0, fast))), float(track(t, (.5, 0), (.54, 1, fast), (1.05, 1), (1.12, 0)))
        return add(puff(2.4 * fill), {"body": {"position": (0, -1.2 * fill, 1.5 * fill - 1.6 * out_), "rotation": (-6 * fill + 6 * out_, 0, 0)}, "mouth": {"rotation": (4 * fill - 34 * out_, 0, 0)}}), {}

    def wake(t): return add(gone, {"body": {"rotation": (-20 * float(track(t, (0, 1), (.5, 0))), 0, 0)}, "mouth": {"rotation": (-20 * float(track(t, (0, 1), (.5, 0))), 0, 0)}}), {}
    def fall(t): return add(gone, puff(-2 * float(track(t, (0, 0), (.4, 1)))), {"body": {"position": (0, -2 * float(track(t, (0, 0), (.4, 1))), 0)}}), {}

    clips = {"idle": rig.bake(idle, 3, 16, True), "walk": rig.bake(hop, 1, 20, True), "strike": rig.bake(lash, 1.25, 20, HOLD), "wake": rig.bake(wake, .6, 16, HOLD), "fall": rig.bake(fall, 1, 10, HOLD)}
    clips["walk"]["anim_time_update"] = "variable.walk"
    clips["strike"]["bones"]["tongue"] = {"scale": {"0.0": [.01, .01, .01], "0.49": [.01, .01, .01], "0.55": [1, 1, "math.max(0.1, query.property('jjk:reach'))"], "1.0": [1, 1, "math.max(0.1, query.property('jjk:reach'))"], "1.1": [.4, .4, .1], "1.12": [.01, .01, .01]}}
    clips["strike"]["bones"]["tip"] = {"scale": [1, 1, "1.0 / math.max(0.1, query.property('jjk:reach'))"]}  # the tip keeps its size however far it goes
    finish(K, clips, 24)


RABBITS = [(round(11 * math.cos(2.4 * i) * (.32 + .1 * i ** .75), 1), round(11 * math.sin(2.4 * i) * (.32 + .1 * i ** .75), 1), (i * 137) % 360 / 360, 1 + .13 * ((i * 5) % 4 - 1)) for i in range(16)]


def rabbits():
    """One rabbit, sixteen times: the same few cubes in another place, of another size, a beat apart. That is what makes a swarm of a single creature."""
    K = Creature("rabbits", sheet=(64, 32), bounds=(5, 3, (0, 1, 0)))
    K.bone("root", None, (0, 0, 0)); K.bone("body", "root", (0, 0, 0))
    ears = picture("4.4 4.4 5.5 535", MOON)
    for i, (x, z, _, big) in enumerate(RABBITS):
        tones = MOON if i % 5 else NIGHT
        w = 4 if big > 1.1 else 3
        eye = coat(tones, 5, 3, 1, lambda a, b, w_, h_: LIGHT if b == 1 and a in (0, w_ - 1) else None)
        K.bone(f"r{i}", "body", (x, 0, z), (0, (i * 67) % 50 - 25, 0)).cube((x - w / 2, .5, z - 2), (w, w, 5), all=coat(tones, 5, 2, i % 3, None, 1), up=coat(tones, 5, 4, i % 3))
        K.bone(f"h{i}", f"r{i}", (x, w, z - 2)).cube((x - 1.5, w - 1, z - 4.5), (3, 3, 3), all=coat(tones, 5, 3, 2), north=eye).cube((x - 1.5, w + 2, z - 2.6), (3, 4, 0), north=ears if i % 5 else picture("2.2 2.2 3.3 313", NIGHT), south=ears if i % 5 else picture("2.2 2.2 3.3 313", NIGHT))
    rig = K.rig()

    def crowd(t, period, high, busy=0.0, wide=1.0):
        out = {}
        for i, (x, z, lag, big) in enumerate(RABBITS):
            p = (t / period * (2 if i % 3 == 0 and period > 1 else 1) + lag) % 1
            air = max(0.0, math.sin(math.pi * p / .6)) if p < .6 else 0.0
            back = math.cos(math.pi * p / .6) if p < .6 else 0.0
            out[f"r{i}"] = {"position": (x * (wide - 1), high * air * (.7 + .5 * lag), z * (wide - 1)), "rotation": (-24 * back * min(1, high / 6), busy * 40 * math.sin(2 * math.pi * (p + lag)), 0)}
            out[f"h{i}"] = {"rotation": (14 * back + 6 * wave(t, period, lag), 18 * wave(t, period * 1.0, lag * 2) * (high < 4), 0)}
        return out

    clips = {"idle": rig.bake(lambda t: (crowd(t, 3, 3), {}), 3, 16, True), "walk": rig.bake(lambda t: (crowd(t, 1, 8), {}), 1, 16, True),
             "strike": rig.bake(lambda t: (crowd(t, .5, 17, 1, 1 + .45 * float(track(t, (0, 0), (.3, 1), (1.6, 1), (2, 0)))), {}), 2, 20, True),
             "wake": rig.bake(lambda t: (crowd(t, .6, 12, 0, .2 + .8 * float(track(t, (0, 0), (.5, 1)))), {}), .6, 20, HOLD), "fall": rig.bake(lambda t: (crowd(t, 1, 5, 0, 1 - .5 * t), {}), 1, 16, HOLD)}
    clips["walk"]["anim_time_update"] = "variable.walk"
    finish(K, clips, 12)


def wing(K, parent, name, at, k, spans, deep, tones, tip):
    """Three rows of feathers that fold in each other. at: the shoulder, k: side."""
    x, y, z = at
    bones, long = [], 0
    for i, span in enumerate(spans):
        px = x + k * long
        b = K.bone(f"{name}{i + 1}", bones[-1] if bones else parent, (px, y, z), (-26 if not i else 0, 0, 0))
        d = round(deep * (1 - .1 * i))
        def paint(w, h, i=i):
            feather = lambda a, b_, w_, h_: "." if b_ > h_ * (.72 + .28 * ((a % 4) in (1, 2))) - (3 if i == 2 and a > w_ - 3 else 0) else (tip if b_ > h_ * .66 else -1.2 if a % 4 == 0 and b_ > 3 else 1 if b_ < 2 else None)
            return coat(tones, 5, 2, i, feather)(w, h)
        # the front edge lies at the top row of `down` and at the bottom row of `up`
        ups = lambda w, h, i=i, k=k: paint(w, h, i)[::-1, :: k]
        downs = lambda w, h, i=i, k=k: np.where((paint(w, h, i)[:, :: k][..., 3:] > 0), paint(w, h, i)[:, :: k] // [1, 1, 1, 1], 0).astype(np.uint8)
        b.cube((px if k > 0 else px - span, y, z - 2), (span, 0, d), up=ups, down=downs)
        b.cube((px if k > 0 else px - span, y - .5, z - 2.5), (span, 1, 1), all=coat(tones, 4, 2, i))
        bones.append(f"{name}{i + 1}"); long += span
    return bones


def nue():
    """An owl as big as a man, with a mask of bone, and a storm in its feathers."""
    K = Creature("nue", sheet=(128, 64), bounds=(8, 4, (0, 1, 0)))
    K.bone("root", None, (0, 0, 0)); K.bone("body", "root", (0, 12, 0), (24, 0, 0))
    down = lambda x, y, w, h: 1.3 if (x + 2 * (y % 2)) % 4 == 1 and y % 3 == 0 else None
    K["body"].cube((-5, 5, -4), (10, 13, 9), all=coat(RUST, 4, 1, 1, down), north=coat(BONE, 4, 2, 2, lambda x, y, w, h: "#74371B" if (x + 2 * (y % 4)) % 4 == 0 and y % 2 else None))
    K.bone("ruff", "body", (0, 18, -1)).cube((-6.5, 13, -5.5), (13, 6, 11), all=coat(RUST, 5, 3, 3, torn(3)), up=coat(RUST, 5, 4))
    K.bone("head", "body", (0, 18, -2), (-20, 0, 0)).cube((-5, 17, -7), (10, 9, 8), all=coat(RUST, 5, 2, 2, down))
    mask = picture(".55....55. 5555..5555 55k5555k55 5kk*55*kk5 5k**55**k5 555kk5k555 .55555555. ..5k55k5.. ...5555...", BONE, {"k": "#1F222D"})
    K["head"].cube((-5, 17, -8), (10, 9, 1), north=mask, side=coat(BONE, 4, 2), up=coat(BONE, 5, 4))
    K["head"].cube((-1, 18, -11), (2, 3, 3), all=coat(NIGHT, 4, 1)).cube((-1, 17, -11), (2, 1, 1), all=coat(NIGHT, 2, 0))
    for k in (1, -1): K.bone(f"horn{k}", "head", (4 * k, 25, -4), (-20, 0, 26 * k)).cube((4 * k - 1.5, 24, -4.5), (3, 7, 1), all=coat(RUST, 5, 3, 1, lambda x, y, w, h: "." if y < 2 and x != 1 else None))
    tips = "#1F222D"
    wings = {k: wing(K, "body", f"wing_{s}", (4 * k, 16, 0), k, (11, 13, 14), 17, RUST, tips) for s, k in (("l", 1), ("r", -1))}
    for i, a in enumerate((-24, 0, 24)): K.bone(f"fan{i}", "body", (0, 6, 4), (-26 - (3 if i == 1 else 0), a, 0)).cube((-2.5, 6, 4), (5, 0, 12), up=lambda w, h: coat(RUST, 5, 2, 1, plume)(w, h)[::-1], down=coat(RUST, 4, 1, 1, plume))
    for s, k in (("l", 1), ("r", -1)):
        K.bone(f"claw_{s}", "body", (3 * k, 6, 1), (-20, 0, 0)).cube((3 * k - 1, 0, 0), (2, 6, 2), all=coat(BONE, 4, 1, 1, None, 2)).cube((3 * k - 2, -1, -3), (4, 1, 5), all=coat(NIGHT, 3, 0))
    rig = K.rig()

    def flap(t, period, wide, lag=.12, base=0):
        out = {}
        for k, names in wings.items():
            for i, n in enumerate(names): out[n] = {"rotation": (0, 0, k * (base + wide * (1, .8, .7)[i] * wave(t, period, lag * i + .0) + (6, -10, -8)[i]))}
        return out

    def fly(t): return add(flap(t, 1, 30), {"body": {"position": (0, -2.2 * wave(t, 1, .2), 0), "rotation": (3 * wave(t, 1, .3), 0, 0)}, "head": {"rotation": (-3 * wave(t, 1, .4), 0, 0)}, "claw_l": {"rotation": (8 * wave(t, 1, .5), 0, 0)}, "claw_r": {"rotation": (8 * wave(t, 1, .55), 0, 0)}, **chain(["fan0", "fan1", "fan2"], 0, t, 6, 1, .02)}), {}
    def glide_(t): return add(flap(t, .5, 24), {"body": {"rotation": (34, 0, 0), "position": (0, -wave(t, .5, .2), 0)}, "head": {"rotation": (-30, 0, 0)}, "claw_l": {"rotation": (34, 0, 0)}, "claw_r": {"rotation": (34, 0, 0)}}), {}

    def dive(t):
        """Wings up and still for a moment, sparks in them; then it is an arrow, and the claws come first."""
        up, down_, brake = float(track(t, (0, 0), (.3, 1), (.58, 1), (.66, 0, fast))), float(track(t, (.58, 0), (.68, 1, fast), (.95, 1), (1.05, 0))), float(track(t, (.95, 0), (1.05, 1), (1.4, 0)))
        shake = 3 * wave(t, .06) * up
        out = {n: {"rotation": (0, k * -34 * down_ * (.6 if i == 0 else 1), k * (up * (46, 18, 10)[i] + shake + brake * (24, 8, 0)[i] + (1 - up - down_) * 14 * wave(t, .5)))} for k, names in wings.items() for i, n in enumerate(names)}
        return add(out, {"body": {"rotation": (-34 * up + 44 * down_ - 26 * brake, 0, 0), "position": (0, 5 * up - 3 * down_, 4 * up - 3 * down_)}, "head": {"rotation": (30 * up - 34 * down_ + 20 * brake, 0, 0)}, "claw_l": {"rotation": (-10 * up - 66 * down_, 0, 0)}, "claw_r": {"rotation": (-10 * up - 60 * down_, 0, 0)}}), {}

    def wake(t): return add(flap(t, .3, 34, base=24 * (1 - t)), {"body": {"rotation": (-20 * float(track(t, (0, 1), (.6, 0))), 0, 0)}}), {}
    def fall(t): return add(flap(t, .4, 10, base=-50 * float(track(t, (0, 0), (.5, 1)))), {"body": {"rotation": (30 * t, 0, 12 * t)}}), {}
    clips = {"idle": rig.bake(fly, 1, 20, True), "walk": rig.bake(glide_, .5, 24, True), "strike": rig.bake(dive, 1.4, 20, HOLD), "wake": rig.bake(wake, .6, 20, HOLD), "fall": rig.bake(fall, 1, 16, HOLD)}
    finish(K, clips, 38)


def serpent():
    """Fourteen links. Alone on the ground it winds along; when it strikes it stands up out of the floor, higher than a house door."""
    K = Creature("serpent", sheet=(128, 64), bounds=(9, 8, (0, 3, 0)))
    scales = lambda x, y, w, h: "#31406C" if abs((x % 8) - 3.5) + abs((y % 6) - 2.5) < 1.6 else -.8 if (x + y) % 4 == 0 else None
    K.bone("root", None, (0, 0, 0)); K.bone("body", "root", (0, 4, -14))
    size = [8, 9, 9, 9, 9, 8, 8, 7, 6, 5, 4, 3]
    links, z = [], -14
    for i, s in enumerate(size):
        links.append(f"link{i + 1}")
        K.bone(links[-1], links[-2] if i else "body", (0, 4, z)).cube((-s / 2, 4 - s / 2 + .5, z), (s, s - 1, 8), all=coat(MOON, 4, 1, i, scales), up=coat(MOON, 5, 4, i, scales), down=coat(BONE, 4, 3, i, lambda x, y, w, h: -1 if y % 2 else None))
        if 0 < i < 9: K[links[-1]].cube((0, 4 + s / 2 - .5, z + 1), (0, 3, 7), west=coat(INK, 5, 2, i, lambda x, y, w, h: "." if y < abs(x - 3) - 1 else None), east=coat(INK, 5, 2, i, lambda x, y, w, h: "." if y < abs(x - 3) - 1 else None))
        z += 7
    K.bone("head", "body", (0, 4, -13)).cube((-5, 4, -25), (10, 4, 13), all=coat(MOON, 4, 2, 1, scales), up=coat(MOON, 5, 4, 1, lambda x, y, w, h: "#31406C" if abs(abs(x - 4.5) - y * .33) < .7 else None), down=coat(FLESHY, 2, 0),
                                                            north=picture("_44__44__4 4*4__4*444 4**44**444 k44kk44k44".replace("_", "4"), MOON, {"k": "#1D2747"}))
    for k in (1, -1):
        K["head"].cube((4.2 * k - .5, 1, -24.5), (1, 4, 1), all=coat(BONE, 5, 4, grain=False))
        K["head"].cube((5 * k - 1, 7, -20), (2, 2, 3), all=coat(MOON, 5, 3), side=coat(MOON, 5, 4, 0, lambda x, y, w, h: LIGHT if y == 1 else None))
        K.bone(f"crest{k}", "head", (4 * k, 7, -13), (-18, -24 * k, 0)).cube((4 * k - .5, 6, -13), (1, 2, 9), all=coat(INK, 5, 3))
    K.bone("jaw", "head", (0, 4, -14)).cube((-4.5, 1.5, -24), (9, 2, 11), all=coat(BONE, 4, 2, 2), up=coat(FLESHY, 3, 1))
    K.bone("tongue", "jaw", (0, 3.6, -22)).cube((-1, 3.6, -30), (2, 0, 8), up=picture("5. .5 5. 55 55 55 55 55".replace("5. .5 5.", "55 55 55"), FLESHY), down=coat(FLESHY, 3, 2))
    rig = K.rig()
    n = len(links)

    def wind(t, period, wide, more=0.0):
        """Every link turns against the wave that runs through it; the head stays on its way."""
        out = {links[0]: {"rotation": (more, wide * wave(t, period), 0)}}
        for i in range(1, n): out[links[i]] = {"rotation": (0, wide * (.85 + .05 * i) * wave(t, period, .13 * i), 0)}
        return out

    def idle(t):
        flick = float(track(t, (1.0, 0), (1.1, 1), (1.3, 1), (1.4, 0)))
        up = {"body": {"position": (0, 9, 6), "rotation": (0, 0, 0)}, links[0]: {"rotation": (-34, 0, 0)}, links[1]: {"rotation": (-10, 0, 0)}, links[2]: {"rotation": (22, 0, 0)}, links[3]: {"rotation": (22, 0, 0)}, "head": {"rotation": (6 + 2 * wave(t, 2), 5 * wave(t, 4), 0)}, "jaw": {"rotation": (4, 0, 0)}, "tongue": {"scale": (1, 1, .05 + flick), "rotation": (12 * wave(t, .1) * flick, 0, 0)}}
        return add(wind(t, 4, 15), up), {}

    def slither(p): return add(wind(p, 1, 24), {"body": {"rotation": (0, -13 * wave(p, 1, -.1), 0), "position": (2.4 * wave(p, 1, -.25), 0, 0)}, "head": {"rotation": (-4, 8 * wave(p, 1, -.1), 0)}, "tongue": {"scale": (1, 1, .05)}}), {}

    def erupt(t):
        """Down into its shadow, and up again under somebody's feet, jaws first. It stands there like a pillar, falls over and is gone."""
        out_ = float(track(t, (0, 0), (.18, 1, fast), (1.0, 1), (1.3, 0)))
        bite = float(track(t, (0, 1), (.2, 1), (.3, 0, fast)))
        curl = [-86, 0, 0, 4, 6, 6, 5, 4, 0, 0, 0, 0]
        body = {links[i]: {"rotation": (curl[i] * out_ if i else -90 * out_, (4 * wave(t, .5, .1 * i)) * out_, 0)} for i in range(n)}
        return add(body, {"body": {"position": (0, 72 * out_ - 8, 14 * out_)}, "head": {"rotation": (-84 * out_ + 40 * float(track(t, (.3, 0), (.5, 1), (1, 1))), 0, 10 * wave(t, .3) * out_)}, "jaw": {"rotation": (58 * bite + 6, 0, 0)}, "tongue": {"scale": (1, 1, .05)}}), {}

    def wake(t): return add(wind(t, .6, 20), {"body": {"position": (0, 10 * float(track(t, (0, 1), (.6, .8))), 0)}, "head": {"rotation": (-30 * (1 - t), 0, 0)}, "jaw": {"rotation": (30 * (1 - t), 0, 0)}, "tongue": {"scale": (1, 1, .05)}}), {}
    def fall(t): return add(wind(t, 1.5, 26), {"jaw": {"rotation": (24 * t, 0, 0)}, "tongue": {"scale": (1, 1, .05)}}), {}
    clips = {"idle": rig.bake(idle, 4, 12, True), "walk": rig.bake(slither, 1, 20, True), "strike": rig.bake(erupt, 1.4, 20, HOLD), "wake": rig.bake(wake, .6, 16, HOLD), "fall": rig.bake(fall, 1, 12, HOLD)}
    clips["walk"]["anim_time_update"] = "variable.walk"
    finish(K, clips, 24)


def abyss():
    """The well without a bottom: toads with the wings of the bird, seven of them, and each one has its own round to fly."""
    K = Creature("abyss", sheet=(64, 32), bounds=(7, 5, (0, 1.5, 0)))
    K.bone("root", None, (0, 0, 0)); K.bone("body", "root", (0, 0, 0))
    skin = "#1A1020 #2E1A30 #4A2A40 #6E3F4C #9C6058 #CE9270"
    ring = [(2 * math.pi * i / 7, 16 + 5 * (i % 2), 14 + 7 * ((i * 3) % 4), .13 * i) for i in range(7)]
    for i, (a, far, high, lag) in enumerate(ring):
        x, z = round(far * math.cos(a), 1), round(far * math.sin(a), 1)
        K.bone(f"r{i}", "body", (0, 0, 0)); K.bone(f"f{i}", f"r{i}", (x, high, z), (0, round(-math.degrees(a) + (i % 3) * 25, 1), 0))
        frog(K, f"f{i}", (x, high, z), (7, 4, 7), skin, BONE, f"t{i}_")
        for k in (1, -1):
            feathers = coat(RUST, 5, 2, i % 2, lambda a_, b, w, h: "." if b > h * (.7 + .3 * ((a_ % 4) in (1, 2))) else "#1F222D" if b > h * .62 else None)
            K.bone(f"w{i}{'l' if k > 0 else 'r'}", f"t{i}_torso", (x + 3 * k, high + 4, z)).cube((x + 3 * k if k > 0 else x - 13, high + 4, z - 2), (10, 0, 8), up=lambda w, h, p=feathers: p(w, h)[::-1], down=feathers)
    rig = K.rig()

    def swarm(t, turns, period, wide, spread=1.0, low=0.0):
        out = {}
        for i, (a, far, high, lag) in enumerate(ring):
            x, z = far * math.cos(a), far * math.sin(a)
            out[f"r{i}"] = {"rotation": (0, 360 * turns, 0)}
            out[f"f{i}"] = {"position": (x * (spread - 1), 3 * wave(t, 2, lag * 3) - low, z * (spread - 1)), "rotation": (0, 0, 9 * wave(t, 2, lag * 4))}
            for side, k in (("l", 1), ("r", -1)): out[f"w{i}{side}"] = {"rotation": (0, 0, k * (12 + wide * wave(t, period, lag)))}
        return out
    # a full turn is a full turn: it can loop. Baked from one key to the next, the solver would lose count, so the turn itself is written in by hand
    def make(length, turns, fps, loop, **k):
        clip = rig.bake(lambda t: (swarm(t, 0, .4 if length > 1 else .3, 38, **{n: (v(t) if callable(v) else v) for n, v in k.items()}), {}), length, fps, loop)
        clip["bones"]["body"] = {"rotation": {"0.0": [0, 0, 0], f"{length:.4g}": [0, 360 * turns, 0]}}
        return clip
    clips = {"idle": make(4, 1, 20, True), "walk": make(2, 1, 20, True), "strike": make(1.4, 1, 20, HOLD, spread=lambda t: 1 + .7 * float(track(t, (.3, 0), (.6, 1, fast), (1.1, 1), (1.4, 0))) - .35 * float(track(t, (0, 0), (.3, 1), (.45, 0)))),
             "wake": make(.6, .5, 20, HOLD, spread=lambda t: .3 + .7 * float(track(t, (0, 0), (.6, 1)))), "fall": make(1, .5, 16, HOLD, low=lambda t: 14 * t, spread=lambda t: 1 - .5 * t)}
    for c in clips.values(): c["bones"].setdefault("body", {}).setdefault("position", [0, 0, 0])
    finish(K, clips, 44)


# ================================================================ two legs

def giant(name, high, sheet, skin, build, wide=1.0, strike=None, bounds=(6, 6), chest_marks=None, waist_marks=None, hands=None, cloth=INK):
    """high: how high the shoulders are."""
    u = high / 40
    r = lambda v: max(1, round(v * u))
    hip, cw = 20 * u, r(16 * wide)
    leg, arm = (r(9.5), r(10)), (r(10.5), r(11))
    stances = {"arm": dict(at=(cw / 2 + 5 * u, 17 * u, -4 * u), bend=(.5, 0, 1), hand=(0, 0, 0)), "leg": dict(at=(4.6 * u, 2, 1), bend=(.3, 0, -1), hand=(0, 14, 0))}
    limbs = {f"{k}_{s}": ((f"{k}_{s}1", f"{k}_{s}2", f"paw_{k}_{s}"), arm if k == "arm" else leg, n) for k in ("arm", "leg") for s, n in (("l", 1), ("r", -1))}
    K = Creature(name, sheet=sheet, bounds=(*bounds, (0, bounds[1] / 2 - .5, 0)), limbs=limbs, stances=stances)
    K.bone("root", None, (0, 0, 0)); K.bone("body", "root", (0, hip, 0))
    muscle = lambda x, y, w, h: -1.3 if y in (h // 2, h // 4 * 3) and abs(x - w / 2) > 1 or x == w // 2 else 1 if y in (1, h // 2 + 1) else None
    K["body"].cube((-r(10) / 2, hip - 2 * u, -r(6) / 2), (r(10), r(5), r(6)), all=coat(cloth, 4, 2))
    K.bone("waist", "body", (0, hip + 2, 0)).cube((-r(10) / 2, hip + 2 * u, -r(6) / 2), (r(10), r(8), r(6)), all=coat(skin, 3, 1, 1, waist_marks or muscle))
    K.bone("chest", "waist", (0, hip + 9 * u, 0), (6, 0, 0)).cube((-cw / 2, hip + 9 * u, -r(8) / 2), (cw, r(12), r(8)), all=coat(skin, 4, 2, 2, chest_marks), north=coat(skin, 5, 2, 2, both(chest_marks or (lambda *a: None), muscle)), up=coat(skin, 5, 4))
    K.bone("neck", "chest", (0, high, -1), (6, 0, 0)).cube((-r(5) / 2, high - 1, -r(5) / 2 - 1), (r(5), r(4), r(5)), all=coat(skin, 3, 1))
    K.bone("head", "neck", (0, high + 2 * u, -1), (-12, 0, 0))
    skirt = coat(cloth, 4, 1, 1, both(torn(4, 4), lambda x, y, w, h: -1.6 if x % 4 == 0 else None))
    for side, k in (("l", 1), ("r", -1)):
        x, y = k * 4.6 * u, hip
        t = r(7)
        K.bone(f"leg_{side}1", "body", (x, y, 0)).cube((x - t / 2, y - leg[0], -t / 2), (t, leg[0] + 1, t), all=coat(cloth, 4, 2, 1, lambda x_, y_, w, h: -1.3 if x_ % 3 == 0 else None))
        K.bone(f"leg_{side}2", f"leg_{side}1", (x, y - leg[0], 0)).cube((x - t / 2 - .5, y - sum(leg) - 0, -t / 2 - .5), (t + 1, leg[1] + 1, t + 1), all=skirt)
        K.bone(f"paw_leg_{side}", f"leg_{side}2", (x, y - sum(leg), 0)).cube((x - r(4) / 2, y - sum(leg) - 2, -r(5)), (r(4), 3, r(8)), all=coat(skin, 3, 1, 1, None, 1))
        x, y, t = k * (cw / 2 + 1.5 * u), high - 2.5 * u, r(5)
        K.bone(f"arm_{side}1", "chest", (x, y, 0)).cube((x - t / 2, y - arm[0], -t / 2), (t, arm[0] + 2, t), all=coat(skin, 5, 2, 3, chest_marks))
        K.bone(f"arm_{side}2", f"arm_{side}1", (x, y - arm[0], 0)).cube((x - r(4) / 2, y - sum(arm), -r(4) / 2), (r(4), arm[1] + 1, r(4)), all=coat(skin, 4, 2, 4, chest_marks))
        K.bone(f"paw_arm_{side}", f"arm_{side}2", (x, y - sum(arm), 0)).cube((x - r(4) / 2 - .5, y - sum(arm) - r(4), -r(4) / 2), (r(4) + 1, r(4), r(4)), all=coat(skin, 4, 2, 5))
        if hands: hands(K, side, k, x, y - sum(arm) - r(4), u)
    build(K, dict(high=high, hip=hip, u=u, r=r, cw=cw))
    rig = K.rig()
    tails = [b for b in K.bones if b.startswith("tail")]
    manes = [b for b in K.bones if b.startswith("mane")]
    at = lambda limb, dx=0, dy=0, dz=0, pitch=0: dict(at=tuple(np.array(stances[limb[:3]]["at"], float) + np.array((dx, dy, dz), float) * u), hand=(pitch, 0 if limb[:3] == "arm" else 14, 0))

    def hang(t, period, more=1.0):
        out = add(chain(tails, 0, t, 8 * more, period, .1, 1), chain(tails, 0, t, 4 * more, period / 2, .1, 0))
        for i, b in enumerate(manes): out = add(out, {b: {"rotation": (3 * more * wave(t, period / 2, .07 * i), 0, 3 * more * wave(t, period, .11 * i))}})
        return out

    def idle(t):
        b = wave(t, 3)
        return add(hang(t, 3), {"body": {"position": (0, .3 * b - .4, 0)}, "chest": {"rotation": (1.5 * b, 0, 0), "scale": (1 + .012 * b, 1 + .016 * b, 1 + .02 * b)}, "head": {"rotation": (-1.5 * wave(t, 3, .2), 0, 5 * wave(t, 6))}}), {f"arm_{s}": at("arm", .3 * b, .5 * b, 0) for s in "lr"}

    far = 34 * u

    def walk(p):
        out = {}
        for limb, lag in (("leg_l", 0), ("leg_r", .5)):
            ahead, lift = step((p + lag) % 1, far, 5 * u)
            out[limb] = at("leg", 0, lift / u, -ahead / u, -6 * lift / u if ahead < 0 else 3 * lift / u)
        a = 2 * math.pi * p
        for limb, k in (("arm_l", 1), ("arm_r", -1)): out[limb] = at("arm", 0, 2 * abs(math.cos(a)), 9 * k * math.cos(a))
        return add(hang(p, 1, 1.3), {"body": {"position": (0, .9 * u * math.cos(2 * a) - 1.4 * u, 0), "rotation": (5, 5 * math.cos(a), 0)}, "chest": {"rotation": (3, -10 * math.cos(a), 0)}, "head": {"rotation": (-6, 5 * math.cos(a), 0)}}), out

    def wake(t):
        v = float(track(t, (0, 1), (.6, 0)))
        return add(hang(t, 1), {"chest": {"rotation": (24 * v, 0, 0)}, "head": {"rotation": (16 * v, 0, 0)}}), {f"arm_{s}": at("arm", 6 * v, 10 * v, 0) for s in "lr"}

    def fall(t):
        v = float(track(t, (0, 0), (.6, 1)))
        return add(hang(t, 1), {"body": {"position": (0, -8 * u * v, 0)}, "chest": {"rotation": (30 * v, 0, 0)}, "head": {"rotation": (24 * v, 0, 0)}}), {f"arm_{s}": at("arm", 0, -8 * v, -3 * v) for s in "lr"}

    clips = {"idle": rig.bake(idle, 6, 10, True), "walk": rig.bake(walk, 1, 20, True), "wake": rig.bake(wake, .6, 16, HOLD), "fall": rig.bake(fall, 1, 12, HOLD)}
    clips["walk"]["anim_time_update"] = "variable.walk"
    act, long = strike(at, hang)
    clips["strike"] = rig.bake(act, long, 20, HOLD)
    return K, rig, clips, far


def agito():
    """Bird, serpent, deer and tiger in one body: the mask and the mane of the first, the tail of the second, the crown of the third, the coat of the last."""
    lines = lambda x, y, w, h: "#14161F" if (x + int(1.7 * math.sin(y * .7 + x // 6))) % 6 < 2 - (y > h * .75) and h > 3 else None

    def hands(K, side, k, x, y, u):
        for dx in (-2, 0, 2): K[f"paw_arm_{side}"].cube((x + dx - .5, y - 4, -2), (1, 5, 1), all=coat(BONE, 5, 3, grain=False))

    def build(K, s):
        high = s["high"]
        y = high + 3
        K["head"].cube((-5, y, -7), (10, 10, 9), all=coat(RUST, 4, 2, 2))
        mask = picture("5........5 55......55 555....555 5555555555 5k**55**k5 5kk*55*kk5 55kk55kk55 .55555555. ..5kkkk5.. ...5555...", BONE, {"k": "#1F222D"})
        K["head"].cube((-5, y, -8), (10, 10, 1), north=mask, side=coat(BONE, 4, 2)).cube((-1.5, y + 1, -11), (3, 3, 3), all=coat(NIGHT, 4, 1))
        horn = coat(BONE, 5, 3, 1, grain=False)
        for side, k in (("l", 1), ("r", -1)):
            x = 3 * k
            K.bone(f"horn_{side}", "head", (x, y + 9, -3), (16, 0, 28 * k)).cube((x - 1, y + 9, -4), (2, 9, 2), all=horn).cube((x - .5, y + 13, -9), (1, 1, 6), all=horn).cube((x - .5, y + 13, -9), (1, 5, 1), all=horn)
            K.bone(f"horn_{side}b", f"horn_{side}", (x, y + 18, -3), (-20, 0, -16 * k)).cube((x - .5, y + 18, -3.5), (1, 9, 1), all=horn).cube((x - .5, y + 21, -7), (1, 1, 4), all=horn).cube((x + (0 if k > 0 else -4), y + 20, -3.5), (4, 1, 1), all=horn).cube((x + (3 if k > 0 else -4), y + 20, -3.5), (1, 5, 1), all=horn)
        # the mane: long feathers all round the neck, down over the shoulders
        for i in range(9):
            a = math.radians(-20 + 220 * i / 8)
            x, z, long = 6 * math.cos(a), 1.5 + 4.5 * math.sin(a), 15 + 3 * (i % 3)
            quill = coat(RUST if i % 2 else AMBER, 5, 1, i, plume)
            K.bone(f"mane{i}", "neck", (x, high + 4, z), (0, round(math.degrees(math.atan2(-math.cos(a), -math.sin(a))), 1), 0))
            K.bone(f"quill{i}", f"mane{i}", (x, high + 4, z), (-52 - 8 * (i % 3), 0, 0)).cube((x - 3, high + 4 - long, z), (6, long, 0), north=quill, south=quill)
        scales = lambda x, y_, w, h: "#31406C" if abs((x % 6) - 2.5) + abs((y_ % 6) - 2.5) < 1.6 else None
        for i, t in enumerate((6, 6, 5, 5, 4, 4, 3)):
            z = 3 + i * 7
            K.bone(f"tail{i + 1}", f"tail{i}" if i else "body", (0, s["hip"], z), ((-46, 12, 14, 14, 12, 8, 6)[i], 0, 0)).cube((-t / 2, s["hip"] - t / 2, z), (t, t, 8), all=coat(MOON, 4, 2, i, scales), up=coat(MOON, 5, 4, i, scales))
        head = K.bone("snake", "tail7", (0, s["hip"], 52), (20, 0, 0)).cube((-3, s["hip"] - 1, 52), (6, 3, 8), all=coat(MOON, 5, 2, 1, scales), side=coat(MOON, 5, 2, 1, lambda x, y_, w, h: LIGHT if y_ == 0 and x == w // 2 else None))
        head.cube((-2.5, s["hip"] - 2, 53), (5, 1, 6), all=coat(FLESHY, 3, 1))
        sash = coat(GOLD, 4, 2, 0, torn(3, 4))
        K["body"].cube((-6, s["hip"] - 9, -4), (12, 13, 1), all=coat(BONE, 5, 2, 0, both(torn(4, 4), lambda x, y_, w, h: "#1D2747" if y_ in (2, 3) or abs(x - w / 2 + .5) < 1 and y_ > 3 else None)))
        K["waist"].cube((-6, s["hip"] + 1, -4), (12, 3, 8), all=coat(INK, 5, 3))

    def strike(at, hang):
        def tear(t):
            """Both hands up into the storm, both hands down into whoever stands there."""
            up, hit = float(track(t, (0, 0), (.35, 1), (.6, 1.08), (.68, 0, fast))), float(track(t, (.6, 0), (.68, 1, fast), (.95, 1), (1.3, 0)))
            shake = .4 * wave(t, .07) * up
            return add(hang(t, .7, 1.6), {"body": {"position": (shake, 1.5 * up - 6 * hit, 3 * up - 6 * hit), "rotation": (-8 * up + 14 * hit, 0, 0)}, "chest": {"rotation": (-20 * up + 26 * hit, 0, 0)}, "head": {"rotation": (-16 * up - 12 * hit, 0, 0)}}), {
                "arm_l": at("arm", 1 * up - 3 * hit, 34 * up - 12 * hit, 4 * up - 13 * hit, -120 * up - 30 * hit), "arm_r": at("arm", 1 * up - 3 * hit, 34 * up - 12 * hit, 4 * up - 13 * hit, -120 * up - 30 * hit),
                "leg_l": at("leg", 0, 0, -7 * hit), "leg_r": at("leg", 0, 0, 6 * hit)}
        return tear, 1.35

    K, rig, clips, far = giant("agito", 40, (128, 64), AMBER, build, strike=strike, chest_marks=lines, waist_marks=both(lines, lambda x, y, w, h: "#E3D9C0" if 2 < x < w - 3 else None), hands=hands, bounds=(7, 7))
    finish(K, clips, 90)
    return far


def spoked(K, bone, at, r, thick=2):
    """The wheel with eight handles. It lies flat; `up` is its axle."""
    x, y, z = at
    gold = coat(GOLD, 5, 2, 1)
    for i in range(8):
        a = 45 * i
        K.bone(f"{bone}{i}", bone, (x, y, z), (0, a, 0)).cube((x - .5, y, z - r - 4), (1, 1, r + 4), all=gold).cube((x - 1.5, y - .5, z - r - 6), (3, 2, 2), all=coat(GOLD, 5, 3, 2, grain=False))
        wide = round(2 * r * math.tan(math.pi / 8)) + 1
        K[f"{bone}{i}"].cube((x - wide / 2, y - .5, z - r - .5), (wide, thick, 2), all=coat(GOLD, 5, 2, i % 3, lambda a_, b, w, h: "#6B4812" if a_ == w // 2 and b == h - 1 else None))
    K[bone].cube((x - 2, y - 1, z - 2), (4, 3, 4), all=coat(GOLD, 5, 2), up=picture("3443 4**4 4**4 3443", GOLD))


def mahoraga():
    """The eight-handled sword, the general nobody has ever tamed. White as a bone, blind, a blade along its right arm, and the wheel over its head."""
    veins = lambda x, y, w, h: "#747E96" if (x * 2 + int(1.6 * math.sin(y * 1.1))) % 11 == 0 and h > 8 else None

    def hands(K, side, k, x, y, u):
        for dx in (-2.5, 0, 2.5): K[f"paw_arm_{side}"].cube((x + dx - .5, y - 3, -2), (2, 4, 2), all=coat(MOON, 4, 2))
        if side == "r":  # the blade grows out of the back of the hand
            blade = coat(MOON, 5, 4, 0, lambda a, b, w, h: "." if b > h - 7 and a < (b - h + 7) * w / 7 else "#A3AEC2" if a == w - 1 else ("#E6ECF4", 140) if a == 0 else None, grain=False)
            K.bone("blade", f"paw_arm_{side}", (x, y + 5, -3)).cube((x - 3.2, y - 24, -6), (1, 38, 5), all=coat(MOON, 5, 3, grain=False), west=blade, east=lambda w, h: blade(w, h)[:, ::-1])
            K["blade"].cube((x - 4, y + 5, -3.5), (3, 4, 5), all=coat(GOLD, 4, 2))

    def build(K, s):
        high, u = s["high"], s["u"]
        y = high + 5
        K["head"].cube((-5, y - 1, -7), (10, 11, 10), all=coat(MOON, 5, 2, 1, veins), up=coat(MOON, 5, 4), north=picture("4444444444 4333333334 3344444433 2234444322 1123443211 2234444322 4444444444 4k5k55k5k4 4k5k55k5k4 45k5kk5k54 .44444444.".replace(".", "3"), MOON, {"k": "#1F222D"}))
        # where eyes should be, two pairs of wings
        for k in (1, -1):
            for i, (lift, long) in enumerate(((24, 15), (-6, 11))):
                quill = coat(MOON, 5, 3, i, lambda x, y_, w, h: "." if y_ > 1 + (h - 2) * (x / w if False else 1 - x / w) + (x % 3 == 0) else -1.4 if x % 3 == 0 and y_ > 1 else None)
                K.bone(f"mane{'l' if k > 0 else 'r'}{i}", "head", (4 * k, y + 5.5 - 2 * i, -6.5), (0, -34 * k, lift * k)).cube((4 * k if k > 0 else -4 - long, y + 2 - 2 * i, -6.5), (long, 6, 0), north=(lambda w, h, p=quill: p(w, h)[:, ::-1]) if k < 0 else quill, south=quill if k < 0 else (lambda w, h, p=quill: p(w, h)[:, ::-1]))
        for i in range(5):  # a braid like a tail, down to the waist
            K.bone(f"tail{i + 1}", f"tail{i}" if i else "head", (0, y + 7, 3 + i * 7), ((-58, -22, 4, 8, 6)[i], 0, 0)).cube((-(4 - i // 2) / 2, y + 5.5, 3 + i * 7), (4 - i // 2, 3, 8), all=coat(MOON, 5, 2, i, lambda x, y_, w, h: -1.4 if (x + y_) % 4 == 0 else None))
        K.bone("wheel", "head", (0, y + 17, -1), (4, 0, 0))
        spoked(K, "wheel", (0, y + 17, -1), 11)
        cord = coat(GOLD, 4, 2, 0, lambda x, y_, w, h: "#6B4812" if x % 3 == 0 else None)
        K["body"].cube((-8, s["hip"] + 2, -5.5), (16, 3, 11), all=cord)
        K["body"].cube((-3, s["hip"] - 13, -6), (6, 16, 1), all=coat(BONE, 5, 2, 0, torn(4, 4)))
        for k in (1, -1): K["chest"].cube((k * (s["cw"] / 2 + 1) - 4, high - 5, -5), (8, 6, 10), all=coat(MOON, 5, 2, 3, veins))

    def strike(at, hang):
        def cut(t):
            """The arm goes up until the blade lies along its back. Then it is down."""
            up, hit = float(track(t, (0, 0), (.4, 1), (.72, 1.06), (.8, 0, fast))), float(track(t, (.72, 0), (.8, 1, fast), (1.15, 1), (1.6, 0)))
            turn_ = -22 * up + 30 * hit
            clip = add(hang(t, .8, 1.5), {"body": {"position": (0, 1 * up - 7 * hit, 4 * up - 8 * hit), "rotation": (-6 * up + 16 * hit, .3 * turn_, 0)}, "chest": {"rotation": (-14 * up + 22 * hit, .7 * turn_, 0)}, "head": {"rotation": (4 * up - 22 * hit, -.8 * turn_, 0)}})
            return clip, {"arm_r": at("arm", 2 * up - 9 * hit, 34 * up - 10 * hit, 9 * up - 14 * hit, -150 * up - 52 * hit), "arm_l": at("arm", 4 * hit, 6 * up, -8 * up + 9 * hit), "leg_l": at("leg", 0, 0, -10 * hit), "leg_r": at("leg", 0, 0, 7 * hit)}
        return cut, 1.65

    K, rig, clips, far = giant("mahoraga", 58, (256, 64), MOON, build, wide=1.1, strike=strike, chest_marks=veins, hands=hands, bounds=(8, 8))
    for name in ("idle", "walk", "strike"):  # every adaptation is one click of the wheel
        clips[name]["bones"]["wheel"] = {"rotation": [0, "query.property('jjk:turn') * 45.0", 0]}
    finish(K, clips, 124)
    return far


def wheel():
    """The same wheel over the head of whoever calls on it: looks only."""
    K = Creature("wheel", sheet=(64, 32), bounds=(3, 3, (0, 0, 0)))
    K.bone("root", None, (0, 0, 0)); K.bone("wheel", "root", (0, 0, 0))
    spoked(K, "wheel", (0, 0, 0), 9)
    K.rig()
    K.save({"live": {"loop": True, "animation_length": 2, "bones": {"root": {"position": [0, "math.sin(query.life_time * 120.0) * 0.6", 0], "scale": ["math.min(1.0, query.life_time * 4.0)", 1, "math.min(1.0, query.life_time * 4.0)"]}, "wheel": {"rotation": [0, "variable.turn", 0]}}}})


# ================================================================ what the game has to know about each of them

FAMILY = {"test": "is_family", "subject": "other", "operator": "!=", "value": "shikigami"}
SEEN = 90  # seconds after which it goes by itself, should the script that called it be gone

# health, blow, speed, width and height of the body, blocks it covers with one stride, how it moves, colour of its egg
BODIES = {
    "dog_white": (24, 4, .34, .9, .95, 1.4, "walk"), "dog_black": (24, 4, .34, .9, .95, 1.4, "walk"), "totality": (60, 7, .36, 1.4, 1.7, 2.4, "walk"),
    "toad": (28, 3, .26, .95, .9, 1.6, "walk"), "nue": (26, 4, .3, .95, 1.3, 1, "fly"), "rabbits": (18, 1, .36, 1.3, .7, 1.6, "walk"), "serpent": (40, 5, .3, 1.1, .9, 1.8, "walk"),
    "deer": (36, 3, .3, 1.1, 1.8, 2.3, "walk"), "elephant": (70, 5, .22, 1.9, 2.3, 2.25, "walk"), "ox": (50, 5, .28, 1.4, 1.5, 2.1, "walk"), "tiger": (44, 5, .34, 1.1, 1.2, 1.7, "walk"),
    "mahoraga": (160, 8, .28, 1.4, 3.6, 3.1, "walk"), "abyss": (40, 3, .3, 1.6, 2, 1, "fly"), "agito": (90, 7, .32, 1.2, 2.7, 2.1, "walk"), "tidal_bull": (90, 7, .3, 1.8, 2.1, 2.5, "walk"),
}


def property_(kind, low, high, start): return {"type": kind, "range": [low, high], "default": start, "client_sync": True}


def behaviour(name):
    """One plan for all of them. It is born out of the floor; then a script says whether it belongs to somebody or has to be beaten first. Nothing of it is saved with the world."""
    health, blow, speed, wide, high, _, moves = BODIES[name]
    properties = {"jjk:mood": property_("int", 0, 3, 1), "jjk:wild": {"type": "bool", "default": False, "client_sync": True}}
    if name == "toad": properties["jjk:reach"] = property_("float", 0.0, 14.0, 1.0)
    if name == "mahoraga": properties["jjk:turn"] = property_("int", 0, 64, 0)
    fly = {"minecraft:flying_speed": {"value": round(speed * .6, 3)}, "minecraft:navigation.hover": {"can_path_over_water": True, "can_sink": False, "can_pass_doors": True, "can_path_from_air": True, "avoid_damage_blocks": True},
           "minecraft:movement.hover": {}, "minecraft:can_fly": {}, "minecraft:behavior.random_hover": {"priority": 8, "xz_dist": 5, "y_dist": 3, "y_offset": 0, "interval": 1, "hover_height": [1, 3]}}
    walk = {"minecraft:navigation.walk": {"can_path_over_water": True, "avoid_damage_blocks": True, "can_pass_doors": True}, "minecraft:movement.basic": {}, "minecraft:variable_max_auto_step": {"base_value": 1.0625, "controlled_value": 1.0625, "jump_prevented_value": .5625},
            "minecraft:behavior.random_stroll": {"priority": 8, "speed_multiplier": .7}}
    still = {"minecraft:movement": {"value": 0}, **({"minecraft:flying_speed": {"value": 0}} if moves == "fly" else {}), "minecraft:behavior.timer_flag_1": {"priority": 0, "control_flags": ["move", "look", "jump"], "duration_range": [3, 3], "cooldown_range": [0, 0]}}
    timer = lambda seconds, event: {"minecraft:timer": {"time": seconds, "looping": False, "time_down_event": {"event": event, "target": "self"}}}
    bite = {"minecraft:behavior.melee_box_attack": {"priority": 3, "speed_multiplier": 1.3, "track_target": True, "cooldown_time": 1.2}}
    groups = {
        "jjk:awake": {"minecraft:movement": {"value": speed}, **({"minecraft:flying_speed": {"value": round(speed * .6, 3)}} if moves == "fly" else {}), **timer(SEEN, "jjk:sink")},
        "jjk:rising": {**still, **timer(.55, "jjk:ready")},
        "jjk:busy": {**still, **timer(4, "jjk:ready")},
        "jjk:sinking": {**still, **timer(.5, "jjk:gone")},
        "jjk:over": {"minecraft:instant_despawn": {}},
        "jjk:owned": {"minecraft:is_tamed": {}, "minecraft:behavior.follow_owner": {"priority": 5, "speed_multiplier": 1.4, "start_distance": 6, "stop_distance": 3}, "minecraft:behavior.owner_hurt_by_target": {"priority": 1, "entity_types": [{"filters": FAMILY}]},
                      "minecraft:behavior.owner_hurt_target": {"priority": 2, "entity_types": [{"filters": FAMILY}]}, **bite,
                      "minecraft:behavior.nearest_attackable_target": {"priority": 1, "must_see": False, "scan_interval": 5, "entity_types": [{"filters": {"all_of": [
                          {"test": "has_tag", "subject": "other", "value": "jjk.hunted"}, FAMILY, {"test": "is_owner", "subject": "other", "operator": "!=", "value": True}]}, "max_dist": 32}]}},
        "jjk:feral": {**bite, "minecraft:behavior.nearest_attackable_target": {"priority": 1, "must_see": False, "scan_interval": 10, "entity_types": [{"filters": {"test": "is_family", "subject": "other", "value": "player"}, "max_dist": 32}]},
                      "minecraft:behavior.hurt_by_target": {"priority": 2}},
    }
    body = {
        "minecraft:type_family": {"family": ["shikigami", "mob"]}, "minecraft:health": {"value": health, "max": health}, "minecraft:attack": {"damage": blow},
        "minecraft:collision_box": {"width": wide, "height": high}, "minecraft:movement": {"value": speed}, "minecraft:follow_range": {"value": 32, "max": 32}, "minecraft:jump.static": {}, **(fly if moves == "fly" else walk),
        "minecraft:physics": {}, "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True}, "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True}, "minecraft:nameable": {},
        "minecraft:knockback_resistance": {"value": .9 if high > 1.6 else .3}, "minecraft:tameable": {"probability": 0},
        "minecraft:damage_sensor": {"triggers": [{"cause": "fall", "deals_damage": "no"}, {"on_damage": {"filters": {"all_of": [{"test": "is_owner", "subject": "other"}]}}, "deals_damage": "no"}]},
        "minecraft:despawn": {"despawn_from_distance": {"min_distance": 64, "max_distance": 96}}, "minecraft:conditional_bandwidth_optimization": {}, "minecraft:transient": {}, **timer(SEEN, "jjk:sink"),
        "minecraft:behavior.float": {"priority": 0}, "minecraft:behavior.look_at_player": {"priority": 9, "look_distance": 8, "probability": .05},
    }
    write(RP.parent / "JJK_BP/entities" / f"{name}.json", {"format_version": "1.21.50", "minecraft:entity": {
        "description": {"identifier": f"jjk:{name}", "is_spawnable": False, "is_summonable": True, "properties": properties},
        "component_groups": groups, "components": body, "events": {
            "minecraft:entity_spawned": {"add": {"component_groups": ["jjk:rising"]}},
            "jjk:ally": {"add": {"component_groups": ["jjk:owned"]}},
            "jjk:feral": {"add": {"component_groups": ["jjk:feral"]}, "set_property": {"jjk:wild": True}},
            "jjk:strike": {"remove": {"component_groups": ["jjk:rising", "jjk:awake"]}, "add": {"component_groups": ["jjk:busy"]}, "set_property": {"jjk:mood": 2}},
            "jjk:ready": {"remove": {"component_groups": ["jjk:rising", "jjk:busy"]}, "add": {"component_groups": ["jjk:awake"]}, "set_property": {"jjk:mood": 0}},
            "jjk:sink": {"remove": {"component_groups": ["jjk:rising", "jjk:awake", "jjk:busy", "jjk:owned", "jjk:feral"]}, "add": {"component_groups": ["jjk:sinking"]}, "set_property": {"jjk:mood": 3}},
            "jjk:gone": {"add": {"component_groups": ["jjk:over"]}},
        }}})


def client(name):
    far, moves = BODIES[name][5:7]
    bones = {b["name"] for b in json.loads((RP / f"models/entity/{name}.geo.json").read_text())["minecraft:geometry"][0]["bones"]}
    path = RP / f"animations/{name}.animation.json"
    clips = json.loads(path.read_text())
    has = [k for k in ("neck", "head", "mouth") if k in bones]
    if has:  # where it looks, and the snap of an ordinary bite
        n = len(has)
        clips["animations"][f"animation.jjk.{name}.look"] = {"loop": True, "bones": {k: {"rotation": [f"variable.pitch / {n}.0", f"variable.yaw / {n}.0", 0]} for k in has}}
        clips["animations"][f"animation.jjk.{name}.nip"] = {"loop": True, "bones": {has[-1]: {"rotation": ["math.sin(variable.attack_time * 360.0) * -26.0", 0, 0], "position": [0, 0, "math.sin(variable.attack_time * 180.0) * -3.0"]}}}
        write(path, clips)
    short = [k.rsplit(".", 1)[1] for k in clips["animations"]]
    write(RP / f"entity/{name}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": f"jjk:{name}", "materials": {"default": "entity_emissive_alpha"}, "textures": {"default": f"textures/entity/{name}"}, "geometry": {"default": f"geometry.jjk.{name}"},
        "animations": {**{k: f"animation.jjk.{name}.{k}" for k in short}, "body": "controller.animation.jjk.shadow.body"},
        "scripts": {
            "initialize": ["variable.walk = math.random(0.0, 1.0);", "variable.gait = 0.0;", "variable.yaw = 0.0;", "variable.pitch = 0.0;"],
            "pre_animation": [
                f"variable.walk = variable.walk + query.ground_speed * query.delta_time / {far};",
                "variable.gait = variable.gait + (math.clamp(query.ground_speed * 0.9, 0.0, 1.0) - variable.gait) * math.min(1.0, query.delta_time * 9.0);",
                "variable.yaw = variable.yaw + (math.clamp(query.target_y_rotation, -50.0, 50.0) - variable.yaw) * math.min(1.0, query.delta_time * 8.0);",
                "variable.pitch = variable.pitch + (math.clamp(query.target_x_rotation, -30.0, 30.0) - variable.pitch) * math.min(1.0, query.delta_time * 8.0);",
            ],
            "animate": ["body", *([{"look": "query.property('jjk:mood') == 0 && query.is_alive"}, {"nip": "variable.attack_time > 0.0 && query.is_alive"}] if has else [])],
        },
        "render_controllers": ["controller.render.jjk.shadow"],
    }}})


def shared():
    mood = "query.property('jjk:mood')"
    leave = [{"dead": "!query.is_alive"}, {"rise": f"query.is_alive && {mood} == 1"}, {"strike": f"query.is_alive && {mood} == 2"}, {"sink": f"query.is_alive && {mood} == 3"}, {"free": f"query.is_alive && {mood} == 0"}]
    others = lambda me: [t for t in leave if me not in t]
    write(RP / "animation_controllers/shadow.animation_controllers.json", {"format_version": "1.10.0", "animation_controllers": {"controller.animation.jjk.shadow.body": {"initial_state": "rise", "states": {
        "free": {"animations": [{"idle": "1.0 - variable.gait"}, {"walk": "variable.gait"}], "transitions": others("free"), "blend_transition": .12},
        "rise": {"animations": ["rise"], "transitions": others("rise"), "blend_transition": .1}, "strike": {"animations": ["strike"], "transitions": others("strike"), "blend_transition": .15},
        "sink": {"animations": ["sink"], "transitions": others("sink")}, "dead": {"animations": ["die"]}}}}})
    # one that has not been beaten yet carries a glow of danger
    write(RP / "render_controllers/shadow.render_controllers.json", {"format_version": "1.10.0", "render_controllers": {"controller.render.jjk.shadow": {
        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"],
        "overlay_color": {"r": 1.0, "g": .35, "b": .18, "a": "query.hurt_time > 0 ? 0.5 : query.property('jjk:wild') ? 0.12 + 0.06 * math.sin(query.life_time * 200.0) : 0.0"}}}})


# ================================================================ looks only: the wheel overhead, shapes in the garden, and the garden itself

def looks():
    from make_limitless import EVERY
    from make_models import entity
    entity("wheel", {"description": {"properties": {"jjk:turn": property_("int", 0, 64, 0)}}, **EVERY}, 20)
    write(RP / "entity/wheel.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "jjk:wheel", "materials": {"default": "entity_emissive_alpha"}, "textures": {"default": "textures/entity/wheel"}, "geometry": {"default": "geometry.jjk.wheel"},
        "animations": {"live": "animation.jjk.wheel.live"}, "scripts": {"initialize": ["variable.turn = 0.0;"], "pre_animation": ["variable.turn = variable.turn + (query.property('jjk:turn') * 45.0 - variable.turn) * math.min(1.0, query.delta_time * 14.0);"], "animate": ["live"]},
        "render_controllers": ["controller.render.jjk.wheel"]}}})
    write(RP / "render_controllers/wheel.render_controllers.json", {"format_version": "1.10.0", "render_controllers": {"controller.render.jjk.wheel": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}}})
    # a shape of nothing but shadow: the body of one of the ten, all black, only its eyes shine
    shapes = ["serpent", "tiger", "toad"]
    entity("shade", {"description": {"properties": {"jjk:shape": property_("int", 0, 2, 0), "jjk:reach": property_("float", 0.0, 14.0, 1.0)}}, **EVERY}, 2)
    write(RP / "entity/shade.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "jjk:shade", "materials": {"default": "entity_emissive_alpha"}, "textures": {k: f"textures/entity/{k}" for k in shapes}, "geometry": {k: f"geometry.jjk.{k}" for k in shapes},
        "animations": {k: f"animation.jjk.{k}.strike" for k in shapes}, "scripts": {"animate": [{k: f"query.property('jjk:shape') == {i}"} for i, k in enumerate(shapes)]},
        "render_controllers": [{f"controller.render.jjk.shade_{k}": f"query.property('jjk:shape') == {i}"} for i, k in enumerate(shapes)]}}})
    write(RP / "render_controllers/shade.render_controllers.json", {"format_version": "1.10.0", "render_controllers": {f"controller.render.jjk.shade_{k}": {
        "geometry": f"Geometry.{k}", "materials": [{"*": "Material.default"}], "textures": [f"Texture.{k}"], "overlay_color": {"r": .02, "g": .03, "b": .09, "a": .9}} for k in shapes}})
    garden()


def garden():
    """Chimera Shadow Garden. The void runs down from above; this one comes the other way: shadow wells up in the middle, floods the ground and climbs until it closes overhead."""
    import make_limitless as void
    from make_models import bone, entity, save
    from PIL import Image
    wide, seen, edge = void.AROUND, void.SEEN, void.DRIP
    lasts, opens, closes = 15, 1.7, 1.2
    entity("garden", dict(void.EVERY), lasts + 1)
    high = 1024
    out = np.zeros((high, wide, 4), np.uint8)
    y, x = np.mgrid[0:high, 0:wide]
    a = x / wide * 2 * math.pi
    # the edge that comes first licks upward like a flame of ink
    lick = edge - 6 - (edge - 20) * np.abs(np.sin(3.5 * a + .6) * np.sin(8 * a) * .6 + np.sin(17 * a + 1) * .25 + .15)
    inside = (y >= seen + lick) & (y < 2 * seen + edge)
    out[inside] = (*rgb(INK.split()[0]), 255)
    first = seen + edge
    row = (y - first) / void.DOME
    sky = inside & (row >= 0) & (row < 1)
    # tall reeds of shadow stand all round, one row behind the other
    for depth, (tone, count, tall) in enumerate(((3, 23, .74), (2, 37, .55), (1, 61, .36))):
        reed = np.abs(((x / wide * count + .12 * np.sin(row * 5 + depth)) % 1) - .5) * 2
        top = 1 - tall * (.55 + .45 * np.sin(np.floor(x / wide * count) * 2.4 + depth) ** 2)
        out[sky & (row > top) & (reed < .75 * np.clip((row - top) / tall, 0, 1) ** .6 + .05)] = (*rgb(INK.split()[tone]), 255)
    # eyes between the reeds: in pairs, some of them half shut
    g = np.random.default_rng(10)
    for i in range(34):
        cx, cy = int(g.integers(8, wide - 8)), int(first + void.DOME * g.uniform(.42, .9))
        for side in (-3, 3):
            for dx in (-1, 0, 1):
                for dy in ((0, 1) if i % 3 else (0,)): out[cy + dy, cx + side + dx] = (*rgb("#BFD0FF" if dx else "#FBFDFF"), 60)
    # one moon
    mx, my = wide // 4, first + int(void.DOME * .3)
    disc = np.hypot((x - mx) * .55, y - my)
    out[sky & (disc < 15)] = (*rgb("#CAD3E0"), 90); out[sky & (disc < 14)] = (*rgb("#FBFDFF"), 50)
    out[sky & (disc < 14) & (np.hypot((x - mx + 9) * .55, y - my + 4) > 14.5)] = (*rgb("#A3AEC2"), 110)
    # the floor is a still pool: rings of light on it, broken where something moves below
    floor = (y - first - void.DOME) / void.FLOOR
    pool = inside & (floor >= 0)
    ripple = np.abs(((floor * 7 + .22 * np.sin(5 * a) + .1 * np.sin(13 * a + 2)) % 1) - .5)
    out[pool & (ripple < .16)] = (*rgb(INK.split()[2]), 255)
    out[pool & (ripple < .06) & (np.sin(9 * a + np.floor(floor * 7) * 2.1) > -.35)] = (*rgb(INK.split()[5]), 200)
    rim = inside & ~(np.roll(inside, 1, 0) & np.roll(inside, 2, 0) & np.roll(inside, 1, 1) & np.roll(inside, -1, 1))
    out[rim & (y < first)] = (*rgb("#BFD0FF"), 110)
    strip = Image.fromarray(out)
    bounds = (2 * void.RADIUS + 2, 2 * void.RADIUS + 2, 6)
    write(RP / "models/entity/garden.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [void.geometry("garden", void.shell(), strip.size, bounds)]})
    save("garden", strip)
    write(RP / "animations/garden.animation.json", {"format_version": "1.8.0", "animations": {"animation.jjk.garden.live": {"loop": True, "bones": {"root": {"position": [0, "math.sin(query.life_time * 60.0) * 0.4", 0]}}}}})
    write(RP / "entity/garden.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {"identifier": "jjk:garden", "materials": {"default": "breeze_wind"}, "textures": {"default": "textures/entity/garden"},
        "geometry": {"default": "geometry.jjk.garden"}, "animations": {"live": "animation.jjk.garden.live"}, "scripts": {"animate": ["live"]}, "render_controllers": ["controller.render.jjk.garden"]}}})
    shut, ends = round((seen + edge) / high, 5), lasts - closes
    run = (f"query.life_time < {ends} ? math.lerp(0.0, {shut}, math.hermite_blend(math.min(query.life_time / {opens}, 1))) : math.lerp({shut}, 0.0, math.hermite_blend(math.min((query.life_time - {ends}) / {closes - .05:.2f}, 1)))")
    write(RP / "render_controllers/garden.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {"controller.render.jjk.garden": {
        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"], "ignore_lighting": True, "uv_anim": {"offset": [0.0, run], "scale": [1.0, 1.0]}}}})


def items():
    """The four moves and the ten talismans, and where their pictures are."""
    index = RP / "textures/item_texture.json"
    pictures = json.loads(index.read_text())
    for name, colour, button in [("shadow_call", "material_lapis", "call"), ("shadow_hunt", "material_lapis", "hunt"), ("shadow_merge", "material_lapis", "merge"), ("wheel_call", "material_gold", "wheel"),
                                 *((f"seal_{key}", "material_quartz", "call") for key in ("dogs", "toad", "rabbits", "nue", "serpent", "deer", "tiger", "ox", "elephant", "mahoraga"))]:
        write(RP.parent / f"JJK_BP/items/{name}.json", {"format_version": "1.26.60", "minecraft:item": {
            "description": {"identifier": f"jjk:{name}", "menu_category": {"category": "equipment"}},
            "components": {"minecraft:icon": f"jjk_{name}", "minecraft:display_name": {"value": f"item.jjk:{name}"}, "minecraft:hover_text_color": colour, "minecraft:max_stack_size": 1,
                           "minecraft:cooldown": {"category": f"jjk:{name}", "duration": .1}, "minecraft:interact_button": f"action.interact.jjk:{button}", "jjk:cast": {}}}})
        pictures["texture_data"][f"jjk_{name}"] = {"textures": [f"textures/items/jjk_{name}"]}
    write(index, pictures)


MODELS = {"dogs": dogs, "totality": totality, "deer": deer, "ox": ox, "tiger": tiger, "elephant": elephant, "tidal_bull": tidal_bull, "toad": toad, "rabbits": rabbits, "nue": nue, "serpent": serpent, "abyss": abyss, "agito": agito, "mahoraga": mahoraga, "wheel": wheel}

if __name__ == "__main__":
    for name, make in MODELS.items():
        if len(sys.argv) < 2 or name in sys.argv[1:]: make()
    for name in BODIES:
        behaviour(name)
        client(name)
    shared()
    looks()
    items()

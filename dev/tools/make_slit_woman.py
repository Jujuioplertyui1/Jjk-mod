#!/usr/bin/env python3
"""Draws and rigs the Slit-Mouthed Woman (jjk:slit_woman) and her thrown shears (jjk:slit_woman_shears).

Original art. No random noise: a clean rerun gives the same bytes. How the kit works is written in creature_kit.py.
Run:  python3 dev/tools/make_slit_woman.py
"""
import math

import numpy as np

import creature_kit
from creature_kit import HOLD, RAMPS, Creature, add, angles, fast, flip, flipx, late, mix, over, painted, ramp, scaled, smooth, stamp, step, straight, track, turn, wave

WALK, RUN = 22, 36  # what one cycle of the clip travels, in units; the client entity divides by the same numbers
ANKLE = 2.4

ramp("hair", "abcdfn", "#15101a #1f1825 #2b2033 #3a2c45 #52415d #75637f")
ramp("skin", "stuvxy", "#38373d #5a595e #807e81 #a5a3a1 #c3c0bb #dad7cf")
ramp("cloth", "6789zG", "#5a564f #89847a #b0aa9d #ccc7b9 #e0dccf #f1eee4")
ramp("rust", "αβγδεζ", "#241b1c #3a2c2b #55403d #715750 #8c7065 #aa9082")

# Stance, written for the left side: hands behind the back, feet close together
BEHIND = dict(at=(1.6, 12.6, 4.9), bend=(1, -0.1, 0.35), hand=(0, 0, 50))
HIDDEN = dict(at=(0.9, 11.4, 4.8), bend=(1, -0.1, 0.35), hand=(0, 0, 45))  # the right hand, with the shears
STANCE = {"arm_l": BEHIND, "arm_r": HIDDEN, "leg": dict(at=(1.5, ANKLE - 0.1, 0), bend=(0.15, 0, -1), hand=(-8, 5, 0))}
LIMBS = {
    "arm_l": (("arm_l1", "arm_l2", "hand_l"), (8.5, 8.5), 1),
    "arm_r": (("arm_r1", "arm_r2", "hand_r"), (8.5, 8.5), -1),
    "leg_l": (("leg_l1", "leg_l2", "foot_l"), (7.4, 7.2), 1),
    "leg_r": (("leg_r1", "leg_r2", "foot_r"), (7.4, 7.2), -1),
}
K = Creature("slit_woman", sheet=(128, 128), bounds=(7, 4, (0, 1.4, 0)), limbs=LIMBS, stances=STANCE)
stance = K.stance

SHOULDER = 4.7
PALM = np.array((-SHOULDER, 6.2, 0.0))  # where the right hand holds the shears, with the arm hanging down
BOLT = PALM + (1.6, 0, -6.5)
LYING = (-92, 0, 21)  # how the shears lie behind her back: tips up, leaning to her left

# ================================================================ paint

FOLDS = {"+": 1, ".": 0, "-": -1, "#": -1.8}
WEAVE = """
......-.........+.......  ...+..........-.........  .-..........+........-..  .........-.........+....
....+......-............  ..............+.....-...  -.......+.........-.....  .....-.........+........
""".split()


def coat(top, bottom, folds=".", lay=None, at=0, tone="flesh"):
    """Heavy wet cloth: every column is part of a fold, the light sinks from `top` to `bottom`; `lay` is stamped over it."""
    def paint(w, h):
        letters, rows = RAMPS[tone][0], []
        for y in range(h):
            base = top + (bottom - top) * y / max(1, h - 1)
            row = "".join(letters[max(0, min(5, round(base + 0.9 * FOLDS[folds[(x + at) % len(folds)]] + 0.6 * FOLDS[WEAVE[y % 8][(x + 3 * at) % 24]])))] for x in range(w))
            rows.append(row)
        px = stamp(rows)
        return over(px, lay) if lay else px
    return paint


def wet(seed=0, top=2.0, bottom=1.2, shine=None, torn=0, lay=None):
    """Wet hair: every column is a lock with its own shade, a band of light crosses it, and the last `torn` rows are ragged."""
    def paint(w, h):
        rows = [["."] * w for _ in range(h)]
        for x in range(w):
            own = (0.0, 0.9, -0.4, 0.3, -0.9, 0.6, -0.2)[(x * 5 + seed * 3) % 7]
            end = h - ((x * 3 + seed * 2) % (torn + 1) if torn else 0)
            for y in range(end):
                v = top + (bottom - top) * y / max(1, h - 1) + own
                if shine is not None:
                    d = abs(y - shine - ((x * 2 + seed) % 3 - 1))
                    v += 1.7 if d < 0.6 else 0.8 if d < 1.6 else 0
                rows[y][x] = RAMPS["hair"][0][max(0, min(5, round(v)))]
        px = stamp(["".join(r) for r in rows])
        return over(px, lay) if lay else px
    return paint


def tile(text):
    """A drawing that is repeated or cut to the size of the face."""
    rows = text.split()
    return lambda w, h: stamp([(rows[y % len(rows)] * w)[:w] for y in range(h)])


def skin(top, bottom, lay=None):
    return painted("skin", top, bottom, None, (0, 0), lay)


def cloth(top, bottom, lay=None):
    return painted("cloth", top, bottom, None, (0, 0), lay)


# ================================================================ the shears, in her hand and in flight

def shears(creature, parent, palm, rest=(0, 0, 0)):
    """Garden shears: they lie flat and point forward, held at `palm` by the right handle. Two halves that cross at the bolt."""
    x, y, z = palm
    bx, bz = x + 1.6, z - 6.5
    wood = coat(2, 1, "+.-+-.", tone="rust")
    iron = coat(3, 2, ".-+", tone="rust")
    # seen from above, tips at the bottom: a bright edge on the inner side, rust eating in from the outer one
    base = "mγδ lδγ mδβ kεγ mγδ lδβ mδγ"
    mid = "mδ lγ mδ kγ"
    tip = "m l"
    for name, up, s, layer in (("shears", parent, 1, 0), ("half", "shears", -1, -1)):
        half = creature.bone(name, up, tuple(palm) if s == 1 else (bx, y, bz), rest if s == 1 else (0, 0, 0))
        look = (lambda text: text) if s == 1 else (lambda text: flip(stamp(text)))
        left = lambda wide, off: bx + (off if s == 1 else -off - wide)  # one drawing for both halves, mirrored at the bolt
        edge, rim = ("east", "west") if s == 1 else ("west", "east")
        half.cube((left(2, -2.6), y - 1, z - 2), (2, 2, 5), side=wood, up=wood, down=wood)
        half.cube((left(1, -1.9), y - 0.5, z - 6.5), (1, 1, 5), side=iron, up=iron, down=iron)
        half.cube((left(3, -1.5), y + layer, z - 13), (3, 1, 7), up=look(base), down=look(base), north="βγβ", south="βδβ", **{edge: "mlmkmlm", rim: "βγβαβγβ"})
        half.cube((left(2, -1.2), y + layer, z - 17), (2, 1, 4), up=look(mid), down=look(mid), north="βγ", **{edge: "mlmk", rim: "βγβα"})
        half.cube((left(1, -0.8), y + layer, z - 19), (1, 1, 2), up=tip, down=tip, north="m", **{edge: "ml", rim: "γβ"})
    creature["shears"].cube((bx - 1, y - 1.3, bz - 1), (2, 3, 2), side=tile("βγ γδ βγ"), up="δε γδ", down="δε γδ")


def aim(hand, way):
    """The turn the shears need inside a right hand held like `hand` to lie in the world like a bone turned by `way`."""
    p, y, r = hand
    return turn((-p, y, -r)).T @ turn(way)


# ================================================================ the body, bone by bone

HAIR = {  # strand: (where it hangs, how its first link leans, widths, depths, lengths)
    "hbm": ((0, 33, 4.7), (8, 0, 0), (4, 4, 3, 2), (2, 2, 1, 1), (7, 7, 6, 5)),
    "hbl": ((3.1, 33, 4.3), (9, 0, -3), (3, 3, 2, 2), (2, 2, 1, 1), (7, 7, 6, 3)),
    "hbr": ((-3.1, 33, 4.3), (9, 0, 3), (3, 3, 2, 1), (2, 2, 1, 1), (7, 6, 6, 5)),
    "hfl": ((4.1, 34, -1.9), (-9, 0, 3), (2, 2, 2, 1), (2, 1, 1, 1), (7, 7, 6, 3)),
    "hfr": ((-4.1, 34, -1.9), (-9, 0, -3), (2, 2, 1, 1), (2, 1, 1, 1), (7, 8, 5, 4)),
}
STRANDS = tuple(HAIR)


def build():
    """All bones with their cubes and painted faces. Limb rests are filled in later by the solver."""
    K.bone("root", None, (0, 0, 0))
    K.bone("body", "root", (0, 16.2, 0)).cube((-2.5, 16, -1.9), (5, 4, 4), side=coat(2, 3, "-.+.-"))
    K["body"].cube((-3, 16.2, -2.7), (6, 1, 5), north="102k01", south="101210", east="10120", west="10120", up=coat(2, 2), down=coat(0, 0))
    K.bone("belt", "body", (2.2, 16.6, -2.7)).cube((1.7, 10.6, -3.6), (1, 6, 1), side=tile("2 1 2 1 1 k"))

    # ---- the coat: buttoned wrong by one button, so one side of the hem and of the collar hangs lower
    front = "__14___ __14___ __14k__ __143__ __1432_ __14k__"
    K.bone("chest", "body", (0, 19, 0)).cube((-3.5, 19, -2), (7, 6, 4), north=coat(4, 3, "-.+..+-", front), south=coat(3, 3, "-+.-.+-"), side=coat(3, 3, "-+.-"), up=coat(4, 4), down=coat(1, 1))
    K["chest"].cube((-4.5, 24.3, -1.5), (9, 2, 3), north="344434443 233323332", south="333434333 232323232", side=tile("343 232"), up="344444443 445444544 344444443")
    K["chest"].cube((0.1, 21.6, -2.4), (3, 4, 0), north="455 344 24. 1..")  # lapels, the right one lower
    K["chest"].cube((-3.3, 20.7, -2.3), (3, 4, 0), north="554 443 .42 ..1")
    K["chest"].cube((-3, 25.6, 1.2), (6, 3, 1), north="222222 111111 111111", south="344443 333333 233332", side=tile("4 3 2"), up="444444")

    hems = {  # panel: (pivot, lean, lean of the lower part, upper cube, lower cube, folds, folds below)
        "cf_r": ((-1.4, 16.8, -2), (-9, 0, 0), (-3, 0, 0), ((-3.2, 9, -2.4), (3, 8, 1)), ((-4.4, 1.6, -2.4), (4, 8, 1)), ".-+", "+.-+"),
        "cf_l": ((1.4, 16.8, -2), (-9, 0, 0), (-3, 0, 0), ((-0.8, 9, -2.7), (4, 8, 1)), ((-0.6, 2.6, -2.7), (5, 7, 1)), "+.-+", "+.-+."),
        "cs_l": ((2.4, 16.8, 0), (0, 0, -8), (0, 0, -3), ((1.9, 9, -3), (1, 8, 6)), ((1.9, 2, -5), (1, 8, 10)), ".-+.-+", "-+..-+.-+-"),
        "cs_r": ((-2.4, 16.8, 0), (0, 0, 8), (0, 0, 3), ((-2.9, 9, -3), (1, 8, 6)), ((-2.9, 2, -5), (1, 8, 10)), "-.+-.+", ".-+.-..+-."),
        "cb_l": ((1.4, 16.8, 2), (10, 0, 0), (3, 0, 0), ((0, 9, 1.7), (3, 8, 1)), ((0, 2, 1.7), (4, 8, 1)), "-.+", "-+.-"),
        "cb_r": ((-1.4, 16.8, 2), (10, 0, 0), (3, 0, 0), ((-3, 9, 1.7), (3, 8, 1)), ((-4, 2, 1.7), (4, 8, 1)), "+-.", "+.-+"),
    }
    buttons = {"cf_l": ("4___ 4___ 4k__ 4___ 4___ 4___ 4k__ 4___", "4____ 4____ 4____ 4l___ 4____ 4____ 3____")}
    for i, (name, (pivot, lean, lower, up, low, one, two)) in enumerate(hems.items()):
        first, second = buttons.get(name, (None, None))
        outer = {"cf": "north", "cb": "south", "cs": "west" if name[-1] == "l" else "east"}[name[:2]]
        inner = {"north": "south", "south": "north", "west": "east", "east": "west"}[outer]
        ends = ("east", "west") if name[1] != "s" else ("north", "south")
        w = up[1][0] if name[1] != "s" else up[1][2]
        w2 = low[1][0] if name[1] != "s" else low[1][2]
        h2 = low[1][1]
        hem = [f"{'_' * w2}"] * (h2 - 2) + ["".join("1" if (x + i) % 3 else "0" for x in range(w2)), "".join("." if (x * 2 + i) % 5 == 0 else "0" for x in range(w2))]
        K.bone(name + "1", "body", pivot, lean).cube(*up, **{outer: coat(3.2, 2.9, one, first, i), inner: coat(1, 0.6, "."), ends[0]: coat(3, 2), ends[1]: coat(3, 2)})
        paint = coat(2.9, 1.7, two, second, i)
        K.bone(name + "2", name + "1", (pivot[0], 9.6, pivot[2])).cube(*low, **{outer: lambda w, h, p=paint, m=hem: over(p(w, h), m), inner: coat(0.6, 0.2, "."), ends[0]: coat(2, 1), ends[1]: coat(2, 1)})
        K[name + "2"].rest = lower

    # ---- arms: heavy sleeves, wide cuffs, grey hands with fingers a joint too long
    for side, s in (("l", 1), ("r", -1)):
        at = lambda x, w: x if s == 1 else -x - w
        x = at(SHOULDER - 1.5, 3)
        K.bone(f"arm_{side}1", "chest", (SHOULDER * s, 25, 0)).cube((x, 16.2, -1.5), (3, 10, 3), side=coat(4, 2.6, "+.-", at=s), up=coat(4, 4), down=coat(1, 1))
        K.bone(f"arm_{side}2", f"arm_{side}1", (SHOULDER * s, 16.5, 0)).cube((x, 9, -1.5), (3, 8, 3), side=coat(3, 2.4, "-+.", at=s), up=coat(2, 2))
        K[f"arm_{side}2"].cube((at(SHOULDER - 2, 4), 8, -2), (4, 2, 4), side=coat(3.6, 2, "+-.+", "__k_"), up=coat(3, 3), down=coat(0, 0))
        K.bone(f"hand_{side}", f"arm_{side}2", (SHOULDER * s, 8, 0)).cube((at(SHOULDER - 1, 2), 5, -1.6), (2, 3, 3), side=skin(3, 4), down=skin(2, 2))
        curl = (20, 24) if side == "l" else (58, 48)
        for i in range(4):
            z, long = -1.75 + 0.88 * i, (3, 4, 4, 3)[i]
            thick = SHOULDER - 0.5 + 0.12 * (i % 2)
            K.bone(f"finger_{side}{i + 1}a", f"hand_{side}", (SHOULDER * s, 5.2, z + 0.5), (0, 0, s * curl[0])).cube((at(thick, 1), 2, z), (1, 3, 1), side=tile("x y v"))
            K.bone(f"finger_{side}{i + 1}b", f"finger_{side}{i + 1}a", (SHOULDER * s, 2.2, z + 0.5), (0, 0, s * curl[1])).cube((at(thick, 1), 2 - long, z), (1, long, 1), side=tile("u x y s") if long == 4 else "u y s", down="t")
        K.bone(f"thumb_{side}", f"hand_{side}", (SHOULDER * s, 7, -1.6), (-20, 0, s * 10)).cube((at(SHOULDER - 0.5, 1), 3.6, -2.5), (1, 3, 1), side=tile("x y u"), down="t")

        # ---- legs and narrow heels
        lx = 0.7 if s == 1 else -2.7
        K.bone(f"leg_{side}1", "body", (1.7 * s, 16.8, 0.4)).cube((lx, 9.4, -0.6), (2, 7, 2), side=skin(1, 1))
        K.bone(f"leg_{side}2", f"leg_{side}1", (1.7 * s, 9.4, 0.4)).cube((lx, 2.4, -0.6), (2, 7, 2), side=skin(1, 3))
        K.bone(f"foot_{side}", f"leg_{side}2", (1.7 * s, 2.2, 0.4)).cube((lx, 1.3, -1.1), (2, 1, 3), side=tile("bdb"), north="dd", south="cc", up="xx vv vv", down="bb bb bb")
        K[f"foot_{side}"].cube((lx, 0.4, -3.6), (2, 1, 3), north="cd", side=tile("ccf"), up="cd cc df", down="aa aa aa")
        K[f"foot_{side}"].cube((1.7 * s - 0.5, -0.2, 1.2), (1, 2, 1), side=tile("c b"), down="a")
    shears(K, "hand_r", PALM, tuple(angles(aim(HIDDEN["hand"], LYING), (0, 0, 0))))
    K.bone("sweet", "arm_l2", (SHOULDER, 12.5, 0)).cube((SHOULDER - 1, 11.5, -1), (2, 2, 2), side=tile("lm kl"), up="ml lm", down="kl lk")

    # ---- head: a face too calm, and a slit that runs from ear to ear
    K.bone("neck", "chest", (0, 25.5, 0.3)).cube((-1, 25, -0.1), (2, 3, 2), side=tile("uu vu vv"))
    head = K.bone("head", "neck", (0, 28.4, 0.4))
    face = "uvxyxvu tuvxvut tssvrer uttvttt suxxxus"  # the corners of the slit turn up
    ear = "vuuttss uvutsss uuttsss vvuuogs xvuogmo"  # from the front to the back; the slit climbs to the ear
    head.cube((-3.5, 31.8, -3.2), (7, 5, 7), north=face, west=ear, east=flip(ear.split()), south=wet(1), up=wet(2), down="sssssss sssssss sHHHHHs sHHHHHs sHHHHHs tHHHHHt ttttttt")
    head.cube((-3, 28, 0.6), (6, 4, 1), north="qeoeoq rogwgr rogwor qeooeq", side=wet(3))  # the light behind the teeth
    K.bone("teeth_u", "head", (0, 31.8, -0.8)).cube((-3, 30.8, -2.8), (6, 1, 4), north="mlmlml", west="mlml", east="lmlm", down="mlmlml rogegr rogegr qooooq")  # the light sits behind the teeth
    K.bone("jaw", "head", (0, 30.8, 1.6)).cube((-3.5, 27.8, -3.2), (7, 2, 5), north="uvxxxvu tuvyvut", west="vvuts uutts", east=flip("vvuts uutts".split()), up="tHHHHHt tHHHHHt tHLKLHt tKLKLKt ttttttt", down=skin(1, 1))
    for x in (-3.3, 3.3):  # cheeks, folded away inside the head until the jaw falls
        K["jaw"].cube((x, 29.6, -1.6), (0, 4, 3), west="uts vus vut uvu")
    K.bone("teeth_l", "jaw", (0, 29.8, -0.8)).cube((-3, 29.8, -2.8), (6, 1, 4), north="lmlmlm", west="lmlm", east="mlml", up="lmlmlm rogegr rogegr qooooq")
    K.bone("eye_hot", "head", (2, 34.3, -3)).cube((0.6, 32.8, -2.9), (2, 2, 0), north="wg oe")  # hidden in the skull until she is furious

    mask = K.bone("mask", "head", (0, 30.4, -3.6))
    mask.cube((-4, 27.4, -4.1), (8, 5, 1), north="9zGGGGz9 zGGGGGGz 7zGGGGz7 86868688 99zzzz99", side=tile("z z 9 9 8"), up=cloth(4, 4), down=cloth(1, 1))
    mask.cube((3.2, 27.9, -3.1), (1, 4, 3), west="zz9 z97 798 987", up=cloth(3, 3), down=cloth(1, 1))
    mask.cube((-4.2, 27.9, -3.1), (1, 4, 3), east=flip("zz9 z97 798 987".split()), up=cloth(3, 3), down=cloth(1, 1))
    mask.cube((3.75, 28.3, -0.1), (0, 4, 3), west=".88 8.. ..8 88.")
    mask.cube((-3.75, 28.3, -0.1), (0, 4, 3), east=flip(".88 8.. ..8 88.".split()))

    # ---- hair: a cap, a fringe that hides one eye, five long strands
    part = "______b_ _____b__ _____b__ ____b___ ____a___ ____a___ ____a___ ___aa___"
    cap = K.bone("hair", "head", (0, 34, 0))
    cap.cube((-4, 35.6, -3.8), (8, 2, 8), side=wet(1, 3.2, 2, 0), up=wet(3, 2.6, 2.4, 4, 0, part), down=wet(0, 0.4, 0.4))
    cap.cube((-3, 37.3, -2.6), (6, 1, 6), side=wet(2, 2.8, 2.8), up=wet(5, 3, 2.6, 3))
    cap.cube((-4, 28.5, 3), (8, 8, 2), side=wet(4, 2.6, 1.6, 2), down=wet(1, 0.4, 0.4))
    cap.cube((3.3, 29.4, -0.6), (1, 7, 4), side=wet(2, 2.8, 1.4, 1, 1))
    cap.cube((-4.3, 29.4, -0.6), (1, 7, 4), side=wet(5, 2.8, 1.4, 1, 1))
    cap.cube((-4.2, 32.6, -4.2), (4, 5, 1), side=wet(3, 3, 1.8, 2, 2), up=wet(1, 2))
    cap.cube((0.2, 34.7, -4.2), (4, 3, 1), north="cdcd dcd. c.c.", side=wet(1, 2.4), up=wet(4, 2))
    cap.cube((3.2, 32, -4), (1, 5, 1), side=wet(6, 2.6, 1.4, 1, 1))
    for n, (name, ((x, y, z), lean, wide, deep, long)) in enumerate(HAIR.items()):
        parent = "head"
        for k in range(4):
            w, d, h = wide[k], deep[k], long[k]
            rest = lean if k == 0 else ((-5, -3, 0)[k - 1] * (1 if n < 3 else -1.3), 0, 0)
            last = dict(torn=3) if k == 3 else {}
            parent_name, parent = parent, f"{name}{k + 1}"
            K.bone(parent, parent_name, (x, y, z), rest).cube((x - w / 2, y - h, z - d / 2), (w, h + 1, d), side=wet(n * 2 + k, 2.4 - 0.2 * k, 1.9 - 0.2 * k, 2 + (n + k) % 3, **last), up=wet(n, 1.6) if k == 0 else None)
            y -= h


build()
rig = K.rig()

# ================================================================ holding things

creature_kit.SLACK["rotation"] = 0.6  # hair and cloth do not need more
LAST = {}  # the last turn of a bone that is put somewhere freely, so that it never spins the long way round


def near(bone, matrix):
    """The turn behind `matrix` as a difference to the stance, in the round that lies closest to the moment before."""
    e = angles(matrix, rig.rest[bone] + LAST.get(bone, np.zeros(3))) - rig.rest[bone]
    LAST[bone] = e
    return e


def held(at, bend, hand, way, open=0.0):
    """The shears in the right hand alone: a limb target for arm_r and the layer that turns them the way they should point."""
    way = (way if isinstance(way, np.ndarray) else turn(way)) @ turn((0, -open, 0))
    p, y, r = hand
    return dict(at=at, bend=bend, hand=hand), {"shears": {"rotation": near("shears", turn((-p, y, -r)).T @ way)}, "half": {"rotation": (0, 2 * open, 0)}}


def swing(t, *keys):
    """The way of the shears through (time, turn[, easing]): always the shortest arc from one to the next."""
    a = b = keys[0]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            break
    u = float((b[2] if len(b) > 2 else smooth)(min(1, max(0, (t - a[0]) / max(1e-6, b[0] - a[0])))))
    first = turn(a[1])
    m = first.T @ turn(b[1])
    angle = math.acos(max(-1, min(1, (np.trace(m) - 1) / 2)))
    if angle < 1e-4:
        return first
    x, y, z = np.array((m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1])) / (2 * math.sin(angle))
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return first @ (np.eye(3) + math.sin(angle * u) * k + (1 - math.cos(angle * u)) * k @ k)


def two(bolt, way, open, hand=(0, 0, 0), bend=(1, -0.55, 0.15)):
    """Both hands on the shears: the bolt stands at `bolt`, the shears point the way of a bone turned by `way`, opened by `open` degrees
    to either side. Returns the targets of both arms and the layer for the shears."""
    p, y, r = hand
    limbs = {}
    for s, name in ((-1, "arm_r"), (1, "arm_l")):
        lie = turn(way) @ turn((0, open * s, 0))
        grip = PALM - BOLT
        palm = flipx(bolt) + lie @ flipx((grip[0] * -s, grip[1], grip[2]))
        wrist = flipx(palm - turn((-p, -y * s, r * s)) @ np.array((0, PALM[1] - 8, 0)))
        limbs[name] = dict(at=(wrist[0] * s, wrist[1], wrist[2]), bend=bend, hand=hand)
    lie = turn(way) @ turn((0, -open, 0))
    return limbs, {"shears": {"rotation": near("shears", turn((-p, y, -r)).T @ lie)}, "half": {"rotation": (0, 2 * open, 0)}}


def put(bone, body, limbs, at, way):
    """The layer that puts a bone which hangs on a hand anywhere: its pivot at `at`, turned like `way`, whatever the hand does."""
    rig.solve(body, limbs)
    A, o = rig.world[K[bone].parent]
    return {bone: {"rotation": near(bone, A.T @ turn(way)), "position": flipx(A.T @ (flipx(at) - o) - flipx(K[bone].pivot))}}


# ================================================================ layers that several clips share

OUT = dict(at=(9, 14.6, 0.5), bend=(1, -0.2, 0.6), hand=(5, 0, 8))  # on the way from behind the back to the front
CHEEK = dict(at=(5.2, 21.6, -7.2), bend=(1, -0.7, 0.2), hand=(196, 0, -14))  # finger tips at the edge of the mask


def path(t, *keys):
    """A limb target that moves through (time, target[, easing into it])."""
    if t <= keys[0][0]:
        return keys[0][1]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            return mix(a[1], b[1], (b[2] if len(b) > 2 else smooth)((t - a[0]) / (b[0] - a[0])))
    return keys[-1][1]


def strands(t, amp=2.0, period=4.0, second=None, back=0.0, front=None, out=0.0):
    """All five strands: a wave that runs down them, each in its own time, `back` degrees backwards and `out` degrees outwards per link."""
    layer = {}
    for i, name in enumerate(STRANDS):
        side = (0, 1, -1, 1, -1)[i]
        lean = back if i < 3 or front is None else front
        for k in range(4):
            grow = 0.55 + 0.3 * k
            layer[f"{name}{k + 1}"] = {"rotation": (
                lean * (1 - 0.12 * k) + amp * grow * wave(t, period, 0.14 * k + 0.23 * i), 0,
                -side * out * (1 - 0.1 * k) + 0.6 * amp * grow * wave(t, second or period * 1.5, 0.12 * k + 0.31 * i))}
    return layer


def hang(x, z):
    """Hair keeps hanging down when the head nods by x and leans by z."""
    return {f"{name}1": {"rotation": (-0.75 * x if i < 3 else -0.6 * x, 0, -0.8 * z)} for i, name in enumerate(STRANDS)}


def head(x=0.0, y=0.0, z=0.0):
    """Head and neck together; the hair keeps hanging."""
    return add({"head": {"rotation": (0.7 * x, 0.75 * y, 0.75 * z)}, "neck": {"rotation": (0.3 * x, 0.25 * y, 0.25 * z)}}, hang(x, z))


def fingers(side, first, second=None, spread=0.0, each=(0, 0, 0, 0)):
    """Fingers of a hand: + curls them further than in the stance, - opens them."""
    s, layer = (1 if side == "l" else -1), {}
    for i in range(4):
        layer[f"finger_{side}{i + 1}a"] = {"rotation": (spread * (i - 1.5), 0, s * (first + each[i]))}
        layer[f"finger_{side}{i + 1}b"] = {"rotation": (0, 0, s * ((first if second is None else second) + each[i]))}
    return layer


def flare(front=0.0, back=0.0, side=0.0, lower=0.0):
    """The coat: degrees that its panels swing outwards; `lower` for the lower half of each."""
    out = {}
    for name, axis, sign in (("cf_l", 0, -1), ("cf_r", 0, -1), ("cb_l", 0, 1), ("cb_r", 0, 1), ("cs_l", 2, -1), ("cs_r", 2, 1)):
        amount = {"cf": front, "cb": back, "cs": side}[name[:2]] * sign
        r, q = [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]
        r[axis], q[axis] = amount, lower * sign
        out[name + "1"], out[name + "2"] = {"rotation": tuple(r)}, {"rotation": tuple(q)}
    return out


def shoe(at_x, ahead, up, pitch):
    """A foot whose lowest point stands `up` over the ground, whatever its pitch: heel first, toes last."""
    a = math.radians(pitch)
    low = min(-1.8 * math.cos(a) + 4 * math.sin(a), -2.4 * math.cos(a) - 1.3 * math.sin(a), -1.8 * math.cos(a) + 1.2 * math.sin(a))
    return dict(at=(at_x, up - low, -ahead), hand=(pitch, 5, 0))


def gait(t, reach, lift, duty, wide, land, push):
    """Both legs of a walk at phase t, and how far each is ahead."""
    legs, ahead = {}, {}
    for name, off in (("leg_l", 0.0), ("leg_r", 0.5)):
        p = (t + off) % 1
        a, up = step(p, reach, lift, duty)
        pitch = float(track(p, (0, land), (duty * 0.22, 0, fast), (duty * 0.62, 0), (duty, -push), (duty + (1 - duty) * 0.5, -push * 0.4), (1, land)))
        legs[name], ahead[name] = stance(name, **shoe(wide, a, up, pitch)), a
    return legs, ahead


def skirt(ahead, k):
    """The coat gives way to the legs under it: the panel in front of a leg swings out with it, the one behind follows the other."""
    out = {}
    for side in "lr":
        a = math.degrees(math.atan2(ahead[f"leg_{side}"], 13))
        out[f"cf_{side}1"], out[f"cf_{side}2"] = {"rotation": (-k * max(0, a), 0, 0)}, {"rotation": (0.7 * k * max(-6, a), 0, 0)}
        out[f"cb_{side}1"], out[f"cb_{side}2"] = {"rotation": (k * max(0, -a), 0, 0)}, {"rotation": (-0.5 * k * min(6, -a), 0, 0)}
        out[f"cs_{side}2"] = {"rotation": (-0.5 * a, 0, 0)}
    return out


def sway(t, period, lag, amount):
    """The hem and the end of the belt never hang quite still."""
    out = {"belt": {"rotation": (amount * 1.6 * wave(t, period, lag), 0, amount * wave(t, period, lag + 0.2))}}
    for i, name in enumerate(("cf_l2", "cf_r2", "cb_l2", "cb_r2")):
        out[name] = {"rotation": (amount * wave(t, period, lag + 0.17 * i), 0, 0)}
    return out


# ================================================================ clips: she is polite

def alive(t):  # 12 s, always on: hair as if under water, breath, the hem
    breath = wave(t, 4)
    return add(strands(t, 3.0, 4, 6), sway(t, 6, 0.1, 1.0), {"chest": {"rotation": (-0.7 * breath, 0, 0), "position": (0, 0.1 * breath, 0)}}), {}


def idle(t):  # 8 s: she stands with her hands behind her back; only the fingers are impatient
    tap = [14 * float(track(t, (0, 0), (2 + 0.16 * i, 0), (2.12 + 0.16 * i, 1, fast), (2.4 + 0.16 * i, 0), (5.4, 0), (5.5 + 0.12 * i, 0), (5.6 + 0.12 * i, 1, fast), (6 + 0.12 * i, 0), (8, 0))) for i in range(4)]
    body = {"body": {"position": (0.35 * wave(t, 8, 0.1), 0, 0), "rotation": (0, 0, 0.7 * wave(t, 8, 0.12))}, "chest": {"rotation": (0, 1.2 * wave(t, 8, 0.3), -0.8 * wave(t, 8, 0.12))}}
    return add(body, head(3 + 1.2 * wave(t, 8, 0.4), 2.5 * wave(t, 8), 2.2 * wave(t, 8, 0.25)), fingers("l", 0, 0, 0, tap)), {}


def walk(t):  # one cycle, by distance: heels first, on one line, the head stays level
    legs, ahead = gait(t, WALK, 1.5, 0.62, 0.8, 16, 30)
    w, h = wave(t, 1), wave(t, 0.5, 0.06)
    body = {"body": {"position": (-0.3 * w, -0.45 - 0.3 * h, 0), "rotation": (1.5, 3.0 * wave(t, 1, 0.25), 1.6 * w)}, "chest": {"rotation": (0, -4.5 * wave(t, 1, 0.25), -1.8 * w)}}
    return add(body, head(2, 1.5 * wave(t, 1, 0.25), 0), skirt(ahead, 0.9), strands(t, 2.4, 1, 1, 2.5, -1), sway(t, 1, 0.3, 2)), legs


def ask(t):  # 1.2 s, then she waits: the head tips to the side, further than it should
    z = float(track(t, (0, 0), (0.15, 0), (0.75, 27), (1.2, 25)))
    lean = float(track(t, (0, 0), (0.9, 1)))
    return add({"body": {"rotation": (3.5 * lean, 0, 0)}, "chest": {"rotation": (2 * lean, 0, -3 * lean)}, "mask": {"rotation": (2.5 * wave(t, 0.4) * float(track(t, (0.8, 0), (0.9, 1), (1.2, 0))), 0, 0)}}, head(4 * lean, 0, z), {}), {}


def unmask(t):  # 1.5 s: one finger behind the edge, and the mask comes down
    arm = path(t, (0, BEHIND), (0.2, OUT), (0.48, CHEEK), (0.62, {**CHEEK, "at": (4.8, 21.8, -6.6)}), (0.95, dict(at=(8.2, 17, -9), bend=(1, -0.5, 0.4), hand=(165, 8, -30)), late), (1.2, OUT), (1.5, BEHIND))
    u, v = float(track(t, (0.62, 0), (0.95, 1, late))), float(track(t, (0.95, 0), (1.18, 1)))
    mask = {"mask": {"position": (3.5 * u + 3 * v, -6.5 * u - 6 * v, -3.5 * u + 3 * v), "rotation": (18 * u, -30 * u, -34 * u), "scale": (1 - v,) * 3}}
    grin = float(track(t, (0.9, 0), (1.5, 1)))
    nod = head(float(track(t, (0, 4), (0.5, 9), (0.95, 14), (1.5, 6))), float(track(t, (0, 0), (0.5, 8), (0.95, -6), (1.5, 0))), float(track(t, (0, 25), (0.5, 8), (0.95, 2), (1.5, -13))))
    return add({"body": {"rotation": (3.5, 0, 0)}, "chest": {"rotation": (2, 0, -3 + 3 * grin)}, "jaw": {"rotation": (4 * grin, 0, 0)}, "teeth_l": {"position": (0, -0.6 * grin, 0)}}, mask, nod, fingers("l", float(track(t, (0.35, 0), (0.6, 24), (1.2, 10), (1.5, 0))), None, 5 * u)), {"arm_l": arm}


def grin(t):  # 4 s: the second question, a little too close
    return add({"body": {"rotation": (7, 0, 0), "position": (0, -0.3, -0.6)}, "chest": {"rotation": (5, 0, 1.5 * wave(t, 4))}, "jaw": {"rotation": (4 + 3 * wave(t, 2, 0.1), 0, 0)}}, head(-2 + 1.5 * wave(t, 4, 0.2), 0, -13 + 3 * wave(t, 4))), {}


def confused(t):  # 3 s: she feels along the seam of the mask, and the head cannot decide
    x = 3.6 + 1.7 * wave(t, 3, 0.05)
    arm = {**CHEEK, "at": (x, 21.6 + 0.4 * wave(t, 1.5), -7.4), "hand": (196, 8 * wave(t, 3), -10)}
    feel = [10 * wave(t, 1.0, 0.13 * i) for i in range(4)]
    return add({"body": {"rotation": (5, 0, 1.5 * wave(t, 3, 0.2)), "position": (0.4 * wave(t, 3, 0.2), -0.2, 0)}, "chest": {"rotation": (6, 5 * wave(t, 3), 0)}},
               head(12 + 2 * wave(t, 1.5), 9 * wave(t, 3, 0.1), 15 * wave(t, 3, 0.3)), fingers("l", 6, 6, 4, feel)), {"arm_l": arm}


def sweet(t):  # 2.4 s: takes it, looks at it, hides it in her coat, and bows
    reach = dict(at=(3.4, 20.5, -13), bend=(1, -0.8, 0.2), hand=(72, 0, 0))
    admire = dict(at=(3.6, 20.5, -9), bend=(1, -0.8, 0.2), hand=(160, -25, -10))
    tuck = dict(at=(4.6, 22.2, -5.6), bend=(1, -0.6, -0.1), hand=(95, -78, 0))
    arm = path(t, (0, BEHIND), (0.22, OUT), (0.6, reach), (0.85, reach), (1.2, admire), (1.5, admire), (1.75, tuck), (1.95, tuck), (2.15, OUT), (2.4, BEHIND))
    body = add({"body": {"rotation": (float(track(t, (0, 0), (0.6, 8), (1.2, 2), (1.9, 2), (2.15, 12), (2.4, 3))), 0, 0)}},
               head(float(track(t, (0, 2), (0.6, -6), (1.2, 24), (1.7, 20), (2.15, 26), (2.4, 4))), float(track(t, (0.8, 0), (1.3, -8), (1.9, 0))), float(track(t, (0, 20), (0.6, 4), (1.3, 12), (2, 0)))),
               fingers("l", float(track(t, (0.3, 0), (0.6, -16), (0.85, 34), (1.75, 34), (1.95, 0))), None, float(track(t, (0.3, 0), (0.6, 5), (0.85, 0)))))
    if 0.8 <= t <= 1.86:
        rig.solve(body, {"arm_l": arm})
        body = add(body, put("sweet", body, {"arm_l": arm}, rig.where("finger_l2b", (SHOULDER - 1.6, 0.6, -0.4)), (30 * t, 60 * t, 0)))
    return body, {"arm_l": arm}


def fix(t):  # 1.2 s: morning. The mask goes back on
    arm = path(t, (0, BEHIND), (0.16, OUT), (0.42, {**CHEEK, "at": (6.5, 20.5, -9)}), (0.62, CHEEK, fast), (0.82, {**CHEEK, "at": (4.6, 21.8, -6.6)}), (1.0, OUT), (1.2, BEHIND))
    u = float(track(t, (0.2, 1), (0.62, 0, fast)))
    mask = {"mask": {"position": (3 * u, -5 * u, -4 * u), "rotation": (20 * u, -30 * u, -25 * u), "scale": (float(track(t, (0.12, 0), (0.34, 1, fast))),) * 3}}
    return add(mask, head(float(track(t, (0, 0), (0.6, 14), (1.2, 4))), 0, float(track(t, (0, -10), (0.6, 4), (1.2, 0)))), fingers("l", 14 * (1 - u))), {"arm_l": arm}


# ================================================================ clips: and then she is fast

def crouch(low, lean, wide=2.6, ahead=2.5):
    """Feet apart, knees bent, leaning in."""
    return {"body": {"position": (0, -low, 0), "rotation": (lean, 0, 0)}}, {"leg_l": stance("leg_l", **shoe(wide, ahead, 0, 0)), "leg_r": stance("leg_r", **shoe(wide, -ahead, 0, -14))}


LOW = dict(at=(7.6, 12.6, -3.5), bend=(1, 0, 0.7), hand=(8, 0, 6))  # the shears low at her side, ready
LOWWAY = (16, -6, 0)
CLAW = dict(at=(7.6, 15.5, -7), bend=(1, -0.3, 0.5), hand=(62, 0, 0))


def shut(t, at, wide, before=0.1):
    """How far the shears stand open in a bite that shuts at time `at`: they spread at once, tremble, and are closed in a blink."""
    return float(track(t, (at - 0.5, 4), (at - 0.28, wide, fast), (at - before, wide + 3), (at, 0, late), (at + 0.08, 3), (at + 0.16, 0)))


def reveal(t):  # 1.7 s: the head drops, cracks to the side, and the jaw falls far too low
    crack = float(track(t, (0.3, 0), (0.36, 46, fast), (0.44, 38), (1.45, 40), (1.7, 10)))
    scream = float(track(t, (0.52, 0), (0.74, 1, fast), (1.42, 1), (1.7, 0)))
    shake = scream * wave(t, 0.1)
    base, legs = crouch(float(track(t, (0.3, 0), (0.8, 1.8), (1.7, 1.2))), float(track(t, (0, 3), (0.3, 8), (0.52, -9), (0.82, 17), (1.45, 14), (1.7, 9))), float(track(t, (0.4, 1.5), (0.7, 3), (1.7, 2.6))), float(track(t, (0.4, 0), (0.7, 2.5))))
    wide = dict(at=(11.5, 13.5, -1.5), bend=(1, 0.3, 0.4), hand=(10, 25, 30))
    key = path(t, (0, HIDDEN), (0.34, {**OUT, "at": (10, 14, 1.5)}), (0.7, wide), (1.42, {**wide, "at": (11.5, 13, -1.5)}), (1.7, LOW))
    way = swing(t, (0, LYING), (0.2, (-92, 0, -40)), (0.42, (-70, 0, -100)), (0.74, (38, 34, 0)), (1.42, (42, 34, 0)), (1.7, LOWWAY))
    arm, tool = held(key["at"], key["bend"], key["hand"], way, 22 * scream)
    claw = path(t, (0, BEHIND), (0.42, OUT), (0.78, dict(at=(12, 15, -3), bend=(1, 0.4, 0.4), hand=(40, 35, 35))), (1.42, dict(at=(12, 14.5, -3.5), bend=(1, 0.4, 0.4), hand=(44, 35, 35))), (1.7, CLAW))
    fall = float(track(t, (0.5, 0), (0.95, 1, late)))
    face = {"jaw": {"rotation": (float(track(t, (0.44, 0), (0.7, 66, fast), (1.42, 60), (1.7, 24))) + 3 * shake, 0, 0), "position": (0, -2.2 * scream - 0.7 * float(track(t, (1.42, 0), (1.7, 1))), 0)},
            "teeth_u": {"scale": (1, 1 + 0.8 * float(track(t, (0.5, 0), (0.7, 1))), 1)}, "teeth_l": {"scale": (1, 1 + 0.8 * float(track(t, (0.5, 0), (0.7, 1))), 1)},
            "eye_hot": {"position": (0, 0, -0.45 * float(track(t, (0.34, 0), (0.4, 1))))},
            "mask": {"position": (-2 * fall, -22 * fall, -4 * fall), "rotation": (70 * fall, 40 * fall, 0), "scale": (float(track(t, (0.8, 1), (0.95, 0))),) * 3}}
    look = {"head": {"rotation": (float(track(t, (0, 4), (0.28, 24), (0.36, 20), (0.6, -20), (0.82, -26), (1.45, -24), (1.7, -4))) + 1.5 * shake, 0, 0.7 * crack)}, "neck": {"rotation": (0, 0, 0.3 * crack)}}
    wild = scaled(strands(t, 9, 0.2, 0.2, 13, 4, 15), scream)
    return add(base, tool, face, look, hang(0, crack * (1 - 0.6 * scream)), wild, flare(10 * scream, 12 * scream, 9 * scream, 6 * scream + 2 * shake), fingers("l", -14 * scream, -10 * scream, 9 * scream)), {**legs, "arm_l": claw, "arm_r": arm}


def rage(t):  # 1.6 s, laid over everything while she is furious: the mouth stays open, the eye burns
    q = wave(t, 0.4) * (0.6 + 0.4 * wave(t, 1.6))
    return {"jaw": {"rotation": (24 + 5 * wave(t, 0.8) + 1.5 * q, 0, 0), "position": (0, -0.7, 0)}, "teeth_u": {"scale": (1, 1.8, 1)}, "teeth_l": {"scale": (1, 1.8, 1)}, "eye_hot": {"position": (0, 0, -0.45)}, "head": {"rotation": (0, 0, 7 + 1.2 * q)}}, {}


def ready(t):  # 2 s: the shears cut at nothing
    base, legs = crouch(1.2 + 0.25 * wave(t, 2), 9)
    arm, tool = held({**LOW, "at": (7.6, 12.6 + 0.4 * wave(t, 2, 0.2), -3.5)}["at"], LOW["bend"], LOW["hand"], LOWWAY, 6 + 6 * wave(t, 1, 0.1))
    claw = {**CLAW, "at": (7.6 + 0.3 * wave(t, 2, 0.4), 15.5 + 0.5 * wave(t, 2, 0.3), -7)}
    return add(base, tool, {"chest": {"rotation": (4 + wave(t, 2), 4 * wave(t, 2, 0.1), 0)}}, head(-8, 0, 5 * wave(t, 2, 0.2)), fingers("l", -6, -2, 6, [9 * wave(t, 1, 0.15 * i) for i in range(4)]), flare(4, 4, 3)), {**legs, "arm_l": claw, "arm_r": arm}


def run(t):  # one cycle, by distance: leaning in, one hand already there, hair and coat behind her
    legs, ahead = gait(t, RUN, 5.5, 0.38, 1.2, 8, 46)
    h = wave(t, 0.5, 0.1)
    arm, tool = held((8.6, 12.4 + 0.7 * h, 2.5 + 1.8 * wave(t, 1, 0.25)), (1, 0.2, 0.8), (-14, 0, 8), (24, 12, 0), 3)
    claw = dict(at=(4.8 + 0.4 * wave(t, 1), 20.5 + 0.8 * h, -13 + 1.2 * wave(t, 1, 0.75)), bend=(1, -0.6, 0.3), hand=(80, 0, 0))
    body = {"body": {"position": (0, -2.1 + 0.8 * h, 0), "rotation": (24, 4 * wave(t, 1, 0.25), 2 * wave(t, 1))}, "chest": {"rotation": (8, -9 * wave(t, 1, 0.25), 0)}}
    return add(body, tool, {"head": {"rotation": (-20, 3 * wave(t, 1, 0.25), 3 * wave(t, 1))}, "neck": {"rotation": (-8, 0, 0)}}, skirt(ahead, 1.1), flare(0, 26, 6, 8), {"belt": {"rotation": (30 + 8 * h, 0, 0)}},
               strands(t, 7, 0.5, 1, 11, 21, 5), fingers("l", -10, -4, 5, [6 * wave(t, 1, 0.2 * i) for i in range(4)])), {**legs, "arm_l": claw, "arm_r": arm}


def bite(t, at, start):
    """The snip that shuts at time `at`: open at neck height, a lunge, shut. `start` = how she stood before."""
    go = float(track(t, (0, 0), (0.2, 1, fast)))
    lunge = float(track(t, (at - 0.12, 0), (at, 1, late), (at + 0.25, 0.85), (at + 0.6, 0)))
    done = float(track(t, (at + 0.3, 0), (at + 0.6, 1)))
    wide = shut(t, at, 40)
    base, legs = crouch(1.0 + 1.3 * lunge, 4 + 11 * lunge - 5 * go * (1 - lunge), 2.6, 2.5 + 2.5 * lunge)
    limbs, tool = two((0, 24.2 - 1.2 * lunge, -11.5 - 5 * lunge + 1.5 * go * (1 - lunge)), (2 + 4 * lunge, 0, 4 * wave(t, 0.12) * (wide > 38)), wide)
    back, away = held(LOW["at"], LOW["bend"], LOW["hand"], LOWWAY)
    if t < 0.2:  # up from her side
        limbs = {"arm_r": mix(start["arm_r"], limbs["arm_r"], go), "arm_l": mix(start["arm_l"], limbs["arm_l"], go)}
    if done:
        limbs, tool = {"arm_r": mix(limbs["arm_r"], back, done), "arm_l": mix(limbs["arm_l"], CLAW, done)}, add(scaled(tool, 1 - done), scaled(away, done))
    body = add(base, tool, {"chest": {"rotation": (3 + 5 * lunge, 0, 0)}}, head(-6 - 4 * lunge, 0, 14 * go * (1 - lunge) * (1 - done)), strands(t, 3, 0.8, 0.8, 9 * lunge * (1 - done), 7 * lunge * (1 - done), 3 * go), flare(6 * lunge, 12 * lunge, 4 * lunge, 4 * lunge),
               scaled(fingers("l", 34, 24), go * (1 - done)))
    return body, {**legs, **limbs}


START = {"arm_l": CLAW, "arm_r": LOW}


def snip(t):  # 1.3 s, shuts at 0.6 (tick 12)
    return bite(t, 0.6, START)


def behind(t):  # 1.5 s, shuts at 0.8 (tick 16): out of nothing, already behind you
    body, limbs = bite(max(0, t - 0.1), 0.7, START)
    grow = float(track(t, (0, 0), (0.22, 1, fast)))
    return add(body, {"body": {"scale": (0.1 + 0.9 * grow, 1.15 - 0.15 * grow if grow > 0.02 else 0.0, 0.1 + 0.9 * grow)}}, scaled(strands(t, 8, 0.3, 0.3, 14, 14, 18), 1 - grow)), limbs


def apart(t):  # 0.4 s: she comes apart into hair
    go = float(track(t, (0, 0), (0.1, 0), (0.36, 1, late)))
    base, legs = crouch(1.2, 9)
    arm, tool = held(LOW["at"], LOW["bend"], LOW["hand"], LOWWAY)
    gone = 0.0 if t > 0.35 else 1.0
    return add(base, tool, {"body": {"scale": ((1 - 0.92 * go) * gone, (1 + 0.25 * go) * gone, (1 - 0.92 * go) * gone)}}, head(-6, 90 * go, 0), strands(t, 9, 0.2, 0.2, 20 * go, 20 * go, 24 * go), flare(20 * go, 20 * go, 20 * go)), {**legs, "arm_l": CLAW, "arm_r": arm}


def throw(t):  # 1.1 s, leaves her hand at 0.8
    back = dict(at=(10.5, 27, 5), bend=(1, -0.3, 0.6), hand=(150, 20, 10), way=(-115, 25, 0))
    far = dict(at=(3.6, 23.5, -15), bend=(1, -0.5, 0.2), hand=(80, 0, 0), way=(10, 0, 0))
    key = path(t, (0, {**LOW, "way": LOWWAY}), (0.32, back, fast), (0.66, {**back, "at": (11, 27.6, 6.5)}), (0.8, far, late), (1.1, far))
    arm, tool = held(key["at"], key["bend"], key["hand"], key["way"], float(track(t, (0.1, 3), (0.4, 24), (0.66, 26), (0.8, 24))))
    swing = float(track(t, (0, 0), (0.32, -1, fast), (0.66, -1.15), (0.82, 1, late), (1.1, 0.8)))
    base, legs = crouch(1.4, 6 + 10 * max(0, swing), 2.8, 3)
    claw = path(t, (0, CLAW), (0.32, dict(at=(4, 23, -13), bend=(1, -0.5, 0.3), hand=(85, 0, 0))), (0.66, dict(at=(4, 23, -13), bend=(1, -0.5, 0.3), hand=(85, 0, 0))), (0.86, dict(at=(9, 15, 3), bend=(1, 0, 0.6), hand=(10, 0, 20))))
    tool["shears"]["scale"] = (0.0 if t > 0.79 else 1.0,) * 3
    return add(base, tool, {"chest": {"rotation": (2 + 8 * max(0, swing), 26 * swing * -1, 0)}}, head(-6, 14 * swing, 0), strands(t, 4, 0.8, 0.8, 8 * abs(swing), 5 * abs(swing), 4), flare(4, 6, 4), scaled(fingers("r", -40, -34, 7), float(track(t, (0.76, 0), (0.86, 1))))), {**legs, "arm_l": claw, "arm_r": arm}


CALL = dict(at=(3.6, 23.5, -14.4), bend=(1, -0.5, 0.2), hand=(80, 0, 0))


def empty(t):  # 1.6 s: an open hand, and patience
    base, legs = crouch(1.4 + 0.2 * wave(t, 1.6), 13, 2.8, 3)
    body = add(base, {"chest": {"rotation": (6, -16, 0)}, "shears": {"scale": (0, 0, 0)}}, head(-6 + 1.5 * wave(t, 1.6), 12, 8 * wave(t, 1.6, 0.2)), fingers("r", -40, -34, 7, [8 * wave(t, 0.8, 0.18 * i) for i in range(4)]), flare(4, 6, 4))
    return body, {**legs, "arm_l": dict(at=(9, 15 + 0.4 * wave(t, 1.6, 0.3), 3), bend=(1, 0, 0.6), hand=(10, 0, 20)), "arm_r": {**CALL, "at": (3.6, 23.5 + 0.4 * wave(t, 1.6, 0.1), -14.4)}}


def catch(t):  # 0.5 s: they slap back into her palm
    hit = float(track(t, (0, 0), (0.1, 1, fast), (0.5, 0)))
    key = path(t, (0, {**CALL, "way": (6, 0, 0)}), (0.12, dict(at=(5.5, 24, -9), bend=(1, -0.4, 0.4), hand=(60, 0, 0), way=(-40, 0, 0)), fast), (0.5, {**LOW, "way": LOWWAY}))
    arm, tool = held(key["at"], key["bend"], key["hand"], key["way"], 16 * hit)
    base, legs = crouch(1.4, 10 - 12 * hit, 2.7, 2.7)
    return add(base, tool, {"chest": {"rotation": (4, 14 * hit, 0)}}, head(-6, -8 * hit, 0), strands(t, 3, 0.5, 0.5, -8 * hit, 6 * hit, 4 * hit)), {**legs, "arm_l": path(t, (0, dict(at=(9, 15, 3), bend=(1, 0, 0.6), hand=(10, 0, 20))), (0.5, CLAW)), "arm_r": arm}


CUT = 0.8  # seconds from one line cut to the next; the script warns for the same time


def cuts(t):  # 2.8 s: three bites at the air, at 0.8, 1.6 and 2.4
    n = min(2, int(t / CUT + 1e-6))
    u = t - n * CUT
    lift = float(track(t, (0, 0), (0.3, 1, fast)))
    down = float(track(u, (0, 1 if n else 0), (0.3, 0), (0.68, 0), (0.8, 1, late))) if t < 3 * CUT else float(track(t, (3 * CUT, 1), (2.8, 0.7)))
    wide = float(track(u, (0, 0), (0.42, 46, fast), (0.7, 50), (0.8, 0, late))) if t < 3 * CUT else 0.0
    now, was = (-20, 20, 0)[n], (0, -20, 20)[n]
    yaw = was + (now - was) * float(track(u, (0, 0), (0.35, 1)))
    roll = yaw * 1.4 * (1 - down)
    base, legs = crouch(1.6 + 1.5 * down, 2 + 14 * down, 3.4, 3)
    limbs, tool = two((0.12 * yaw * -1, 30 - 9 * down, -9 - 4.5 * down), (-34 * (1 - down) + 16 * down, yaw * 0.5, roll), wide)
    if t < 0.3:
        limbs = {"arm_r": mix(LOW, limbs["arm_r"], lift), "arm_l": mix(CLAW, limbs["arm_l"], lift)}
    return add(base, tool, {"chest": {"rotation": (4 * down - 4, yaw * 0.6, 0)}}, head(-4 + 8 * down, yaw * 0.3, -0.5 * yaw * (1 - down)), strands(t, 4, 0.8, 0.8, 12 * down, 9 * down, 7), flare(5 + 8 * down, 5 + 12 * down, 6), scaled(fingers("l", 34, 24), lift)), {**legs, **limbs}


def spent(t):  # 2 s: the opening. She leans on the shears and has to find her breath
    b = wave(t, 1)
    base, legs = crouch(2.8 + 0.4 * b, 21 + 2 * b, 3.2, 2.6)
    arm, tool = held((4.2, 12.5 + 0.3 * b, -11), (1, 0.2, 0.2), (20, 0, 0), (62, 0, 0), 0)
    return add(base, tool, {"chest": {"rotation": (9 + 3 * b, 0, 2 * wave(t, 2))}}, head(2 - 5 * b, 4 * wave(t, 2, 0.2), 6 * wave(t, 2)), strands(t, 3, 1, 2, -8, -4), flare(8, 2, 5), fingers("l", 14)), {**legs, "arm_l": dict(at=(5.6, 10.2 + 0.2 * b, -6.5), bend=(1, 0.2, 0.5), hand=(20, 0, 10)), "arm_r": arm}


def stagger(t):  # 1.5 s: the flash. The shears lie on the ground for a second
    reel = float(track(t, (0, 0), (0.12, 1, fast), (0.5, 0.55), (0.85, 0)))
    stoop = float(track(t, (0.75, 0), (1.08, 1), (1.2, 1), (1.5, 0)))
    base, legs = crouch(0.8 + 5.5 * stoop, 6 - 26 * reel + 40 * stoop, 2.8, 2.4)
    empty_hand = dict(at=(9.5, 16, 1), bend=(1, 0, 0.6), hand=(20, 10, 20))
    grab = dict(at=(5.6, 5.2, -10.5), bend=(1, 0.2, 0.3), hand=(12, 0, 0))
    key = path(t, (0, LOW), (0.14, dict(at=(12, 21, -3), bend=(1, -0.2, 0.4), hand=(60, 30, 30)), fast), (0.6, empty_hand), (1.05, grab), (1.2, grab), (1.5, LOW))
    limbs = {**legs, "arm_l": path(t, (0, CLAW), (0.14, dict(at=(11, 23, -4), bend=(1, -0.2, 0.4), hand=(90, 30, 20)), fast), (0.55, CHEEK), (0.85, CHEEK), (1.2, dict(at=(6, 11, -5), bend=(1, 0.2, 0.5), hand=(20, 0, 10))), (1.5, CLAW)), "arm_r": key}
    body = add(base, {"chest": {"rotation": (-10 * reel + 16 * stoop, 12 * reel, 0)}}, head(-22 * reel + 6 * stoop, -10 * reel, 14 * reel), strands(t, 5, 0.5, 0.5, 12 * reel - 8 * stoop, 12 * reel, 9 * reel), flare(8 * reel, 6, 6 * reel),
               scaled(fingers("r", -44, -36, 8), float(track(t, (0, 0), (0.06, 1), (1.05, 1), (1.15, 0)))), scaled(fingers("l", -10, -8, 6), reel))
    ground = float(track(t, (0.02, 0), (0.34, 1, late)))
    if t < 1.12:
        a = np.array(rig.rest["shears"]) * 0
        rig.solve(body, limbs)
        hand = rig.where("hand_r", tuple(PALM)) if t < 0.06 else np.array((-9, 15, -4.0))
        lie = np.array((-5.6, 0.9, -9.5))
        bounce = 2.2 * abs(math.sin(math.pi * float(track(t, (0.34, 0), (0.62, 2, straight))))) * (1 if t < 0.48 else 0.35)
        body = add(body, put("shears", body, limbs, hand * (1 - ground) + lie * ground + (0, bounce, 0), (16 * (1 - ground), -6 + 200 * ground - 26 * float(track(t, (0.34, 0), (0.7, 1, fast))), 0) + a * 0), {"half": {"rotation": (0, 24 * ground, 0)}})
    else:
        u = float(track(t, (1.12, 0), (1.5, 1)))
        _, tool = held(key["at"], key["bend"], key["hand"], tuple(np.array((0, -186, 0)) * (1 - u) + np.array((LOWWAY[0], LOWWAY[1] - 360, 0)) * u), 12 * (1 - u))
        body = add(body, tool)
    return body, limbs


def fade(t):  # 0.9 s: she was only ever a story
    go = float(track(t, (0.15, 0), (0.85, 1, late)))
    gone = 0.0 if t > 0.86 else 1.0
    return add({"body": {"scale": ((1 - 0.94 * go) * gone, (1 + 0.12 * go) * gone, (1 - 0.94 * go) * gone)}}, head(8 * (1 - go), 0, 10 * go), strands(t, 5, 0.45, 0.45, 13 * go, 13 * go, 15 * go), flare(10 * go, 10 * go, 10 * go)), {}


def hurt(t):  # 0.3 s, laid over everything
    u = float(track(t, (0, 0), (0.06, 1, fast), (0.3, 0)))
    return {"chest": {"rotation": (-9 * u, 7 * u, 0)}, "head": {"rotation": (-10 * u, -9 * u, 9 * u)}, "jaw": {"rotation": (7 * u, 0, 0)}}, {}


def die(t):  # 1 s: strands of hair, and an empty coat
    stiff = float(track(t, (0, 0), (0.14, 1, fast), (0.3, 1), (0.5, 0)))
    fall = float(track(t, (0.2, 0), (0.72, 1, late)))
    gone = 1 - float(track(t, (0.22, 0), (0.55, 1)))
    rest = float(track(t, (0.72, 0), (0.86, 1, fast), (1, 0.8)))
    limbs = {}
    for side in "lr":
        s = 1 if side == "l" else -1
        limbs[f"leg_{side}"] = stance(f"leg_{side}", **shoe(1.5 + 1.5 * fall, 1.5 * s * fall, 0, 0))
        limbs[f"arm_{side}"] = path(t, (0, stance(f"arm_{side}")), (0.14, dict(at=(8, 17, -4), bend=(1, -0.3, 0.5), hand=(30, 10, 20)), fast), (0.72, dict(at=(11, 1.8, -4 * s), bend=(1, 0.6, 0.3), hand=(60, 40, 0)), late))
    body = add({"body": {"position": (0, -13.6 * fall, 0), "rotation": (-10 * stiff + 6 * fall, 0, 0)}, "chest": {"position": (0, -2.4 * fall, 0), "rotation": (-6 * stiff + 14 * fall, 8 * fall, 5 * fall), "scale": (1 + 0.12 * fall, 1 - 0.55 * fall, 1 + 0.2 * fall)},
                "head": {"rotation": (-26 * stiff, 0, 18 * stiff), "scale": (max(gone, 0.0),) * 3}, "neck": {"scale": (max(gone, 0.0),) * 3}, "jaw": {"rotation": (50 * stiff, 0, 0)}},
               flare(68 * fall + 4 * rest, 68 * fall + 4 * rest, 66 * fall + 4 * rest, 9 * fall - 3 * rest), strands(t, 7, 0.4, 0.4, 16 * fall, 16 * fall, 16 * fall), fingers("r", -40 * fall), {"belt": {"rotation": (-60 * fall, 0, 0)}})
    for side in "lr":
        body = add(body, {f"hand_{side}": {"scale": (gone,) * 3}, f"leg_{side}1": {"scale": (gone,) * 3}})
    return body, limbs


RAGS = {  # head and neck turn after the player; the numbers come from the game
    "loop": True,
    "bones": {
        "chest": {"rotation": ["math.clamp(query.target_x_rotation, -40.0, 40.0) * 0.15", "math.clamp(query.target_y_rotation, -70.0, 70.0) * 0.15", 0]},
        "neck": {"rotation": ["math.clamp(query.target_x_rotation, -40.0, 40.0) * 0.25", "math.clamp(query.target_y_rotation, -70.0, 70.0) * 0.25", 0]},
        "head": {"rotation": ["math.clamp(query.target_x_rotation, -40.0, 40.0) * 0.6", "math.clamp(query.target_y_rotation, -70.0, 70.0) * 0.6", 0]},
    },
}


def dressed(pose):
    """The coat lies over the legs: its front and back panels give way to every knee and shin, whatever the pose says about them."""
    def worn(t):
        body, limbs = pose(t)
        if min(np.array(body.get("body", {}).get("scale", (1, 1, 1)))) < 0.6:
            return body, limbs  # she is coming apart
        rig.solve(body, limbs)
        A, o = rig.world["body"]
        inside = lambda bone: flipx(A.T @ (flipx(rig.where(bone)) - o))
        folds = {}
        for side in "lr":
            knee, ankle = inside(f"leg_{side}2"), inside(f"foot_{side}")
            for panel, out in ((f"cf_{side}", -1), (f"cb_{side}", 1)):
                up, low = panel + "1", panel + "2"
                rests = [rig.rest[n][0] + body.get(n, {}).get("rotation", (0, 0, 0))[0] for n in (up, low)]
                one = max(out * rests[0], min(80, math.degrees(math.atan2(out * knee[2] - 0.4, max(3, 16.8 - knee[1])))))
                end = 1.7 + 7.4 * math.sin(math.radians(one)), 16.8 - 7.4 * math.cos(math.radians(one))
                u = min(1, max(0, (knee[1] - end[1] + 7) / max(1, knee[1] - ankle[1])))
                shin = out * (knee[2] + (ankle[2] - knee[2]) * u)
                whole = max(one + out * rests[1], min(95, math.degrees(math.atan2(shin + 1.3 - end[0], 7))))
                folds[up], folds[low] = {"rotation": (out * one - rests[0], 0, 0)}, {"rotation": (out * (whole - one) - rests[1], 0, 0)}
        return add(body, folds), limbs
    return worn


def bake(pose, length, fps, loop):
    LAST.clear()
    return rig.bake(dressed(pose), length, fps, loop)


clips = {
    "alive": rig.bake(alive, 12, 6, True), "idle": bake(idle, 8, 12, True), "walk": bake(walk, 1, 24, True), "ask": bake(ask, 1.2, 20, HOLD), "unmask": bake(unmask, 1.5, 20, HOLD),
    "grin": bake(grin, 4, 8, True), "confused": bake(confused, 3, 12, True), "sweet": bake(sweet, 2.4, 20, HOLD), "fix": bake(fix, 1.2, 20, HOLD),
    "reveal": bake(reveal, 1.7, 30, HOLD), "rage": rig.bake(rage, 1.6, 15, True), "ready": bake(ready, 2, 12, True), "run": bake(run, 1, 24, True), "snip": bake(snip, 1.3, 30, HOLD),
    "behind": bake(behind, 1.5, 30, HOLD), "apart": bake(apart, 0.4, 30, HOLD), "throw": bake(throw, 1.1, 30, HOLD), "empty": bake(empty, 1.6, 12, True), "catch": bake(catch, 0.5, 30, HOLD),
    "cuts": bake(cuts, 2.8, 30, HOLD), "spent": bake(spent, 2, 12, True), "stagger": bake(stagger, 1.5, 30, HOLD), "fade": bake(fade, 0.9, 20, HOLD), "hurt": rig.bake(hurt, 0.3, 30, False), "die": bake(die, 1, 24, HOLD),
    "bare": {"loop": True, "animation_length": 1, "bones": {"mask": {"scale": 0}, "teeth_l": {"position": [0, -0.6, 0]}}}, "look": RAGS,
}
clips["walk"]["anim_time_update"] = clips["run"]["anim_time_update"] = "variable.walk"
K.save(clips)

# ================================================================ the shears in flight

S = Creature("slit_woman_shears", sheet=(64, 64), bounds=(4, 2, (0, 0.5, 0)))
S.bone("root", None, (0, 0, 0))
S.bone("spin", "root", (0, 2, 0))
shears(S, "spin", (-1.6, 2, 6.5))


def fly(t):  # 0.3 s a turn: a flat, shrieking wheel
    return {"spin": {"rotation": (8 * wave(t, 0.3), 360 * t / 0.3, 0), "position": (0, 0.4 * wave(t, 0.3, 0.2), 0)}, "half": {"rotation": (0, 34 + 8 * wave(t, 0.3), 0)}}, {}


def stuck(t):  # 0.6 s: tips in the ground, still ringing
    ring = math.exp(-5 * t) * math.cos(2 * math.pi * t / 0.09)
    return {"spin": {"rotation": (52 + 7 * ring, 0, 5 * ring), "position": (0, 6.5, 0)}, "half": {"rotation": (0, 10 + 6 * ring, 0)}}, {}


still = S.rig()
S.save({"fly": still.bake(fly, 0.3, 20, True), "stuck": still.bake(stuck, 0.6, 40, HOLD)})
print(f"walk {WALK / 16:g} blocks a cycle, run {RUN / 16:g}", creature_kit.RP.name)

#!/usr/bin/env python3
"""Draws, rigs and moves the Slit-Mouthed Woman (jjk:slit_woman) and her thrown shears (jjk:slit_woman_shears).

Original art. No random noise: a clean rerun gives the same bytes. How the kit works is written in creature_kit.py.
Run:  python3 dev/tools/make_slit_woman.py

She is a doll on heels. The clips below only set her hard poses, with almost nothing between them. What hangs on her (hair, coat, belt,
loose bandage) is not posed by hand: `Hanging` lets it fall, swing and catch up after every pose and writes that into the clip.
"""
import math

import numpy as np

import creature_kit
from creature_kit import HOLD, LETTER, RAMPS, Creature, add, angles, arc, fast, flip, flipx, late, mix, over, ramp, rgb, smooth, stamp, step, straight, track, turn, unit, wave

WALK, RUN = 18, 36  # what one cycle of the clip travels, in units; the client entity divides by the same numbers

ramp("coat", "abcdfn", "#4E3F38 #7E6852 #A8916F #C6B48D #D8C8A4 #ECE1C4")
ramp("hair", "stuvxy", "#08080C #0F0F15 #17171F #212531 #303A51 #546890")
ramp("wrap", "6789zG", "#6E6358 #9C9080 #BFB4A2 #DAD1C0 #EFE9DC #FBF8F0")
ramp("skin", "αβγδεζ", "#6B4A4C #A07F7C #C8AAA0 #DCC6BA #E9D9CC #F5EAE0")
ramp("steel", "ηθικλμ", "#28303B #48545F #74808C #97A3AE #B9C2CC #E6ECF1")
ramp("gore", "νξοπρσ", "#1E060A #430D16 #7A1C28 #B3303C #D0565F #E99A95")
ramp("ink", "τυφχψω", "#0D0D11 #15161B #20222A #333743 #545A69 #8790A2")
LETTER.update({  # wet things: a little light of their own, enough to find them at night, never a lamp
    "Б": (*rgb("#F2F0EA"), 140), "Г": (*rgb("#8F8583"), 215), "К": (*rgb("#D9A79C"), 170),  # an eye: white, its upper edge, its lower lid
    "Д": (*rgb("#8E3A24"), 110), "Ж": (*rgb("#3A110C"), 170),  # iris, pupil
    "З": (*rgb("#F4EBD8"), 165), "И": (*rgb("#CDB8A0"), 190),  # a tooth, the one behind it
    "Л": (*rgb("#B3303C"), 200), "Ц": (*rgb("#E3BDB1"), 255),  # the red line that soaks through, and where it runs out
    "Й": (*rgb("#5C4636"), 255),  # horn buttons
})

HIP, WAIST, SHOULDER = 21.8, 22.4, (4.6, 29.9)
UPPER, FORE, THIGH, SHIN = 8.4, 8.8, 9.4, 9.3
WRIST = SHOULDER[1] - UPPER - FORE  # with the arm hanging down, as the bones lie in the file
ANKLE, HEEL = 3.38, -22  # height of the ankle and pitch of the foot when toes and heel both stand
PALM = np.array((-SHOULDER[0], WRIST - 1.8, 0.0))  # where the right hand holds the shears
BOLT = PALM + (2, 0, -6)
LYING = (-92, 0, 21)  # how the shears lie behind her back: tips up, leaning to her left

# Stance, written for the left side: hands behind the back, feet close together
BEHIND = dict(at=(1.7, 15.8, 4.8), bend=(0.8, 0, 0.6), hand=(0, 0, 48))
HIDDEN = dict(at=(1.0, 14.8, 4.9), bend=(0.8, 0, 0.6), hand=(0, 0, 44))  # the right hand, with the shears
STANCE = {"arm_l": BEHIND, "arm_r": HIDDEN, "leg": dict(at=(1.45, ANKLE, 0.2), bend=(0.1, 0, -1), hand=(HEEL, 6, 0))}
LIMBS = {
    "arm_l": (("arm_l1", "arm_l2", "hand_l"), (UPPER, FORE), 1),
    "arm_r": (("arm_r1", "arm_r2", "hand_r"), (UPPER, FORE), -1),
    "leg_l": (("leg_l1", "leg_l2", "foot_l"), (THIGH, SHIN), 1),
    "leg_r": (("leg_r1", "leg_r2", "foot_r"), (THIGH, SHIN), -1),
}
K = Creature("slit_woman", sheet=(128, 128), bounds=(7, 4.5, (0, 1.8, 0)), limbs=LIMBS, stances=STANCE)

# ================================================================ paint

FOLDS = {"+": 1, ".": 0, "-": -1, "#": -2}
LOCKS = (0.1, 0.9, -0.8, 0.3, -1.2, 1.1, -0.4)  # no two strands side by side have the same tone


def tone(name, v):
    """A face from numbers on a ramp: 0 darkest, 5 lightest."""
    letters = RAMPS[name][0]
    return stamp(["".join(letters[int(max(0, min(5, round(float(x)))))] for x in row) for row in v])


def coat(top=4.2, bottom=3.6, folds=".", lay=None, at=0):
    """Light cloth in folds: every column belongs to one, and the light sinks from `top` to `bottom`; `lay` is stamped over it."""
    def paint(w, h):
        v = np.linspace(top, bottom, h)[:, None] + np.array([0.6 * FOLDS[folds[(x + at) % len(folds)]] for x in range(w)])[None, :]
        return over(tone("coat", v), lay) if lay else tone("coat", v)
    return paint


def mane(w, h, seed=0, top=2.3, bottom=1.6, shine=None, ends=None):
    """A sheet of hair: every column is a strand. `shine` = the row where the cool light runs across, `ends` = the share of the height where each strand stops."""
    v, keep = np.zeros((h, w)), np.ones((h, w), bool)
    for x in range(w):
        own = LOCKS[(x * 5 + seed * 3) % 7]
        band = None if shine is None else shine + (0, 0, 1, 1, 0, -1, -1)[(x + 2 * seed) % 7]
        for y in range(h):
            v[y, x] = top + (bottom - top) * y / max(1, h - 1) + own
            if band is not None and band <= y <= band + 1:
                v[y, x] += 1.7 - 0.9 * (y - band)
        if ends:
            keep[round(h * ends[(x + seed) % len(ends)]):, x] = False
    px = tone("hair", v)
    px[~keep] = 0
    return px


def hair(seed=0, top=2.3, bottom=1.6, shine=None, ends=None, lay=None):
    def paint(w, h):
        px = mane(w, h, seed, top, bottom, shine, ends)
        return over(px, lay) if lay else px
    return paint


def wrap(seed=0, lay=None, top=4.6, low=2.9):
    """One strip of bandage: light along its upper edge, shadow under the lower one, a few threads across."""
    def paint(w, h):
        px = tone("wrap", [[(top if y == 0 else low if y == h - 1 else 4) - (0.8 if (x * 3 + y * 5 + seed) % 7 == 0 else 0) for x in range(w)] for y in range(h)])
        return over(px, lay) if lay else px
    return paint


def wound(w, h):
    """A hand or a neck wound round with bandage: every other row lies in the shadow of an edge."""
    return stamp(["".join("zGz9"[(x + y) % 4] if (y + (x > w / 2)) % 2 == 0 else "8898"[(x + 2 * y) % 4] for x in range(w)) for y in range(h)])


def dots(at=0):
    """Pale stockings with black polka dots."""
    def paint(w, h):
        spot = lambda x, y: (y + at) % 6 == 1 and x == 0 or (y + at) % 6 == 4 and x == w - 1
        return stamp(["".join("υ" if spot(x, y) else "δ" if x == w - 1 or y == 0 else "ε" for x in range(w)) for y in range(h)])
    return paint


# ================================================================ the shears

def shears(creature, parent, palm, rest=(0, 0, 0)):
    """Tailor's shears: they lie flat and point forward, held at `palm` by the right grip. Two halves that cross at the bolt."""
    x, y, z = palm
    bx, bz = x + 2.0, z - 6.0
    bow = "υχχφ χ..φ φ..υ φ..υ φ..υ φφυυ"  # seen from above, tips at the bottom: the right half
    blade = ".ιθ .ιθ .κθ λκι μκι μλι μλκ μλι μκι"
    tip = "μλ μκ μλ μκ μ. λ."
    for name, up, s, layer in (("shears", parent, 1, 0), ("half", "shears", -1, -1)):
        half = creature.bone(name, up, tuple(palm) if s == 1 else (bx, y, bz), rest if s == 1 else (0, 0, 0))
        look = (lambda text: flip(text)) if s == 1 else (lambda text: text)
        left = lambda wide, off: bx + (off if s == 1 else -off - wide)
        edge, rim = ("west", "east") if s == 1 else ("east", "west")
        turned = lambda text, side: text if side == "west" else text[::-1]
        half.cube((left(4, -4.2), y - 0.5, z - 3), (4, 1, 6), side="φυυφυυ", north="υυυυ", south="φχχφ", up=look(bow), down=look(bow))
        half.cube((left(3, -2.2), y - 0.5 + layer * 0.9, z - 12), (3, 1, 9), up=look(blade), down=look(blade), north=".λμ" if s == 1 else "μλ.", south=None,
                  **{edge: turned("μμλμμμ...", edge), rim: turned("ιθιθιθθηη", rim)})
        half.cube((left(2, -1.2), y - 0.5 + layer * 0.9, z - 18), (2, 1, 6), up=look(tip), down=look(tip), north=None, **{edge: turned("λμμλμμ", edge), rim: turned("..ιθιθ", rim)})
    creature["shears"].cube((bx - 0.5, y - 1.7, bz - 0.5), (1, 2, 1), side="λ ι", up="μ", down="ι")


# ================================================================ the body

HAIR = {  # strand: (where it hangs, how its first link leans, widths, depths, lengths of its links, where each of its hairs ends)
    "hs_l": ((3.9, 40, -2.4), (-4, 0, 6), (3, 4, 4, 4), (2, 2, 1, 1), (5, 5, 5, 5), (.86, 1, .72, .95)),  # the curtains at both sides, to the hips
    "hs_r": ((-3.9, 40, -2.4), (-4, 0, -5), (3, 4, 4, 3), (2, 2, 1, 1), (5, 5, 6, 4), (.8, .66, 1, .9)),
    "ht_l": ((2.7, 39.4, -4.4), (-5, 0, 6), (1, 1), (1, 1), (7, 7), None),  # two thin ones over the cheeks
    "ht_r": ((-2.9, 39.4, -4.4), (-5, 0, -5), (1, 1), (1, 1), (6, 6), None),
    "hb_m": ((0, 36.4, 3.6), (7, 0, 0), (5, 5, 4), (2, 2, 1), (6, 6, 6), (.9, 1, .78, .95, .84)),  # the heavy back
    "hb_l": ((3.2, 36.8, 3.0), (8, 0, 0), (4, 4, 4), (2, 2, 1), (6, 6, 6), (.8, .95, 1, .7)),
    "hb_r": ((-3.2, 36.8, 3.0), (8, 0, 0), (4, 4, 3), (2, 2, 1), (6, 6, 5), (.96, .74, 1, .86)),
}
FRINGE = {  # lock over the face: (where, lean, size, hairs)
    "f1": ((3.2, 41.4, -4.7), (-5, 0, 3), (2, 5, 1), (.8, 1)),
    "f2": ((0.1, 41.6, -4.8), (-6, 0, -4), (2, 4, 1), (1, .7)),
    "f3": ((-3.3, 41.2, -4.7), (-5, 0, -2), (2, 6, 1), (.8, 1)),
    "f4": ((0.9, 41.2, -5.1), (-4, 0, 6), (1, 8, 1), None),
}
STRAY = {  # locks behind the ears that will not lie down: (parent, where, lean, size, hairs)
    "s1": ("hair", (-4.4, 40, 0.8), (3, 0, 7), (1, 11, 4), (.8, 1, .6, .9)),
    "s2": ("hair", (4.4, 40.2, 0.8), (3, 0, -7), (1, 12, 4), (1, .66, .9, .74)),
}
BIG, ROUND, SLIM = ".ГГ.. ББББ. .КБ.К", "ГГГ. ББББ .ББ.", ".ГГ. ББББ"
EYES = (  # between the strands: (parent, where, tilt, shape)
    ("hair", (1.75, 39.3, -4.42), -8, BIG), ("hair", (-1.9, 39, -4.42), 13, ROUND), ("hair", (-0.8, 40.9, -4.42), 74, SLIM),
    ("hs_l2", (3.6, 34.2, -3.5), 24, BIG), ("hs_r2", (-4.4, 32.0, -3.5), -35, ROUND), ("hb_m1", (0.6, 33.4, 4.75), 12, BIG),
)
COAT = {  # skirt panel: (pivot, lean, upper piece, lower piece, folds)
    "cf_r": ((-1.3, 22.6, -1.9), (-9, 0, 5), ((-3.3, 16.6, -2.4), (4, 6, 1)), ((-3.8, 11.2, -2.4), (5, 6, 1)), ".-+."),
    "cf_l": ((1.3, 22.6, -1.9), (-9, 0, -5), ((-0.9, 16.6, -2.7), (4, 6, 1)), ((-1.4, 11.2, -2.7), (5, 6, 1)), "+.-."),
    "cs_l": ((2.4, 22.6, 0), (0, 0, -9), ((1.9, 16.6, -2.5), (1, 6, 5)), ((1.9, 11.2, -3.5), (1, 6, 7)), ".-+.-"),
    "cs_r": ((-2.4, 22.6, 0), (0, 0, 9), ((-2.9, 16.6, -2.5), (1, 6, 5)), ((-2.9, 11.2, -3.5), (1, 6, 7)), "-.+-."),
    "cb_l": ((1.3, 22.6, 1.8), (9, 0, -5), ((-0.7, 16.6, 1.4), (4, 6, 1)), ((-1.2, 11.2, 1.4), (5, 6, 1)), "-.+."),
    "cb_r": ((-1.3, 22.6, 1.8), (9, 0, 5), ((-3.3, 16.6, 1.4), (4, 6, 1)), ((-3.8, 11.2, 1.4), (5, 6, 1)), "+-.."),
}


def build():
    K.bone("root", None, (0, 0, 0))
    K.bone("body", "root", (0, WAIST, 0)).cube((-2.5, 18, -1.6), (5, 5, 3), side=coat(1, 0.4), down=coat(0, 0))
    K["body"].cube((-2.5, 22, -2.1), (5, 2, 4), north="bcccb aabaa", south="bcccb aabaa", side="cccb abaa", up=coat(1, 1), down=coat(0, 0))  # the belt, tied tight
    K.bone("chest", "body", (0, 23.8, 0))
    K["chest"].cube((-2.5, 23.7, -1.7), (5, 3, 3), north="dfcfd cdcdc cdbdc", south=coat(3.4, 2, "-.+.-"), side=coat(3, 1.6, ".-."), up=None, down=None)
    front = "dnz9znd dnn9nnc fcnnnfd ffcnfdf fЙfcfЙf dffcffd"  # lapels, a line where one side lies over the other, two rows of buttons
    K["chest"].cube((-3.5, 25.4, -2.3), (7, 6, 4), north=front, south=coat(3.8, 3, "-.+.+.-"), side=coat(3.8, 2.6, "-..-"), up=coat(4.6, 4.6), down=coat(1, 1))
    K["chest"].cube((-2.5, 30.8, -1.9), (5, 2, 4), north="n...n fn.nf", south="nnnnn fffff", west="nnnn ffff", east="nnnn ffff")  # the collar stands up
    for s, side in ((1, "l"), (-1, "r")):
        at = lambda x, w: x if s == 1 else -x - w
        K.bone(f"flap_{side}", "chest", (3 * s, 31.4, 0), (0, 0, -9 * s)).cube((at(2.1, 4), 31.1, -1.1), (4, 1, 2), side="dd", north="dddc" if s == 1 else "cddd", south="cddd" if s == 1 else "dddc",
                                                                              up="fffЙ nnnf" if s == 1 else "Йfff fnnn", down="bbbb bbbb")
    for i, (name, (pivot, lean, up, low, folds)) in enumerate(COAT.items()):
        outer = {"cf": "north", "cb": "south", "cs": "west" if name[-1] == "l" else "east"}[name[:2]]
        inner = {"north": "south", "south": "north", "west": "east", "east": "west"}[outer]
        ends = ("east", "west") if name[1] != "s" else ("north", "south")
        one = {"cf_l": "c___ c_Й_ c___ c___ c_Й_ c___", "cf_r": "____ _Й__ ____ ____ _Й__ ____"}.get(name)
        two_ = {"cf_l": "c____ c____ c____ c____ c____ c____"}.get(name)
        K.bone(name + "1", "body", pivot, lean).cube(*up, **{outer: coat(3.7, 4.2, folds, one, i), inner: coat(1, 0.6), ends[0]: coat(3, 3), ends[1]: coat(3, 3), "up": coat(3, 3)})
        K.bone(name + "2", name + "1", (pivot[0], 17, pivot[2])).cube(*low,
            **{outer: coat(4.4, 3.2, folds, two_, i + 1), inner: coat(0.8, 0.4), ends[0]: coat(3, 2), ends[1]: coat(3, 2), "down": coat(1, 1)})
    K.bone("knot", "body", (0.2, 23, -2.6)).cube((-0.6, 22, -3.2), (2, 2, 1), north="cb bc", south="aa aa", side="b a", up="cc", down="aa")
    K.bone("belt1", "knot", (0.4, 22.4, -3.1), (-6, 0, -4)).cube((-0.1, 17.4, -3.3), (1, 5, 0), north="b c b c c")
    K.bone("belt2", "belt1", (0.4, 17.4, -3.1), (4, 0, 2)).cube((-0.1, 12.4, -3.3), (1, 5, 0), north="b c c b a")

    for side, s in (("l", 1), ("r", -1)):
        at = lambda x, w: x if s == 1 else -x - w
        S, Y = SHOULDER
        K.bone(f"arm_{side}1", "chest", (S * s, Y, 0)).cube((at(S - 1.5, 3), Y - 9, -1.5), (3, 10, 3), side=coat(4.4, 3.4, "+.-", at=s), up=coat(4.6, 4.6), down=coat(1, 1))
        K.bone(f"arm_{side}2", f"arm_{side}1", (S * s, Y - UPPER, 0)).cube((at(S - 1.5, 3), Y - 15.8, -1.5), (3, 8, 3), side=coat(4, 3.4, "-+.", at=s), up=coat(3, 3))
        K[f"arm_{side}2"].cube((at(S - 2, 4), Y - 17.4, -2), (4, 3, 4), side=coat(4.6, 3.6, ".+..", "____ cccЙ ____"), up=coat(4, 4), down=coat(0, 0))
        K.bone(f"hand_{side}", f"arm_{side}2", (S * s, WRIST, 0)).cube((at(S - 1, 2), WRIST - 2.9, -1.5), (2, 3, 3), side=wound, down=wound)
        for i in range(3):
            z, long = (-1.5, -0.5, 0.5)[i], (4, 5, 4)[i]
            K.bone(f"finger_{side}{i + 1}", f"hand_{side}", (S * s, WRIST - 2.7, z + 0.5), (0, 0, s * (12 + 4 * i))).cube((at(S - 0.5, 1), WRIST - 2.5 - long, z), (1, long, 1),
                side="z 8 z 8 β" if long == 5 else "z 8 z β", down="β")
        K.bone(f"thumb_{side}", f"hand_{side}", (S * s, WRIST - 1, -1.5), (-24, 0, s * 8)).cube((at(S - 0.5, 1), WRIST - 4, -2.4), (1, 3, 1), side="z 8 β", down="β")
        K.bone(f"loose_{side}", f"arm_{side}2", ((S + 0.9) * s, WRIST + 0.2, 1.1)).cube((at(S + 0.4, 1), WRIST - 6.8, 1.1), (1, 7, 0), south="z 9 z 8 z z 9")  # the end of the bandage at the wrist
        lx = 0.45 if s == 1 else -2.45
        K.bone(f"leg_{side}1", "body", (1.45 * s, HIP, 0.2)).cube((lx, HIP - 9.2, -1.2), (2, 9, 3), side=dots(1 + s))
        K.bone(f"leg_{side}2", f"leg_{side}1", (1.45 * s, HIP - THIGH, 0.2)).cube((lx, 3, -0.8), (2, 10, 2), side=dots(4 + s))
        foot = K.bone(f"foot_{side}", f"leg_{side}2", (1.45 * s, HIP - THIGH - SHIN, 0.2))
        foot.cube((lx, 1.1, -3.8), (2, 2, 5), north="φχ υφ", south="υυ υυ", west="χφευυ φυυυυ", east="υυεφχ υυυυφ", up="υυ εε εε φφ χψ", down="ττ ττ ττ ττ ττ")
        foot.cube((1.45 * s - 0.5, -0.55, 0.2), (1, 2, 1), side="φ υ", down="τ")

    # ---- neck and head: bandage all over, and under it a mouth from ear to ear
    K.bone("neck", "chest", (0, 31, 0.2)).cube((-1, 30.8, -0.8), (2, 6, 2), side=wound)
    side = "787676 676676 ρργδββ πρσρπβ"
    K.bone("head", "neck", (0, 35, 0.5)).cube((-3, 36.6, -3.2), (6, 4, 6), north="787887 676776 δεεεεδ πρρρρπ", west=side, east=flip(side), south=hair(1), up=hair(2),
                                             down="νννννν νξοοξν νξοοξν νξξξξν νννννν νννννν")
    side = "πρσρπβ δδγγββ"
    K.bone("jaw", "head", (0, 37, 1.8)).cube((-3, 34.6, -3.2), (6, 2, 6), north="πρρρρπ γδεεδγ", west=side, east=flip(side), up="νννννν νννννν ννξξνν νξοοξν νξππξν νννννν",
        down="βγγγγβ " * 3 + "ββββββ " * 3)
    K.bone("teeth_u", "head", (0, 36.8, -0.5)).cube((-2.5, 34.6, -2.9), (5, 2, 4), north="З.З.З З.З.З", west="З.З. З.З.", east=".З.З .З.З")
    K.bone("teeth_l", "jaw", (0, 36.4, -0.5)).cube((-2.5, 36.6, -2.8), (5, 2, 4), north="З.З.З З.З.З", west="З.З. З.З.", east=".З.З .З.З")
    K.bone("wrap_nose", "head", (0, 38.4, 0), (-2, 0, -5)).cube((-3.5, 37.4, -3.8), (7, 2, 7), side=wrap(3), down=wrap())
    side = "zGz9z8z ЛЦ98989"
    K.bone("mask", "head", (0, 36.4, 0), (0, 0, 3)).cube((-3.5, 35.4, -3.7), (7, 2, 7), west=side, east=flip(side))
    K.bone("mask_l", "head", (3.5, 36.5, -3.75), (0, 0, 3)).cube((-0.5, 35.5, -3.75), (4, 2, 0), north="z9ЦzЦ"[:4] + " ЛЛЛЦ")
    K.bone("mask_r", "head", (-3.5, 36.4, -3.75), (0, 0, 3)).cube((-3.5, 35.4, -3.75), (4, 2, 0), north="zGЦz ЦЛЛЛ")
    K.bone("wrap_chin", "jaw", (0, 34.8, 0), (3, 0, -4)).cube((-3.5, 33.8, -3.7), (7, 2, 7), side=wrap(5, "___Ц___"), down=wrap())
    K.bone("tail1", "jaw", (2.3, 34.8, -3.9), (-3, 0, 4)).cube((1.8, 29.8, -3.9), (1, 5, 0), north="z 9 z z 8")  # its loose end
    K.bone("tail2", "tail1", (2.3, 29.8, -3.9), (3, 0, 0)).cube((1.8, 24.8, -3.9), (1, 5, 0), north="z 9 z 9 z")

    # ---- hair: a cap with a fringe full of gaps, locks over it, and long strands of several links
    fringe, cheek = "________ ________ _____.__ __.__.__ _......_ ........ ........", "________ ________ ________ ._______ ..______ ...__.__ ....__._"
    cap = K.bone("hair", "head", (0, 41, 0))
    cap.cube((-4, 34.6, -4.3), (8, 7, 8), north=hair(1, 2.4, 1.6, 1, lay=fringe), west=hair(3, 2.4, 1.4, 1, lay=cheek),
        east=hair(5, 2.4, 1.4, 1, lay=" ".join(r[::-1] for r in cheek.split())), south=hair(4, 2.2, 1.5, 1), up=hair(2, 2.6, 2.6, 3))
    cap.cube((-3, 41.4, -3.2), (6, 1, 6), side=hair(2, 2.5, 2.5), up=hair(5, 2.8, 2.6, 2))
    for n, (name, ((x, y, z), lean, (w, h, d), ends)) in enumerate(FRINGE.items()):
        K.bone(name, "hair", (x, y, z), lean).cube((x - w / 2, y - h, z - d / 2), (w, h, d), side=hair(n, 2.4, 1.7, 1), north=hair(n, 2.4, 1.7, 1, ends), south=None, up=hair(n, 2))
    for n, (name, ((x, y, z), lean, wide, deep, long, ends)) in enumerate(HAIR.items()):
        total, done, parent = sum(long), 0, "hair"
        for k, h in enumerate(long):
            w, d, more = wide[k], deep[k], 0 if k == 0 else 1  # a link reaches one unit into the one above, so that no gap opens in a bend
            rest = lean if k == 0 else ((2, 1, 0)[min(2, k - 1)] * (1 if name[1] != "b" else -2.5), 0, -lean[2] * .35)
            up, parent = parent, f"{name}{k + 1}"
            left = (max(wide) - w) // 2
            part = mane(max(wide), total + 1, n * 2 + 1, 2.4, 1.6, 2 + n % 2, ends)[done:done + h + more, left:left + w]
            side = mane(d, h + more, n + k, 2.2, 1.6) if k < len(long) - 1 else None
            K.bone(parent, up, (x, y, z), rest).cube((x - w / 2, y - h, z - d / 2), (w, h + more, d), north=part, south=part[:, ::-1] if d > 1 or name[1] == "b" else None, east=side,
                west=side, up=hair(n, 2) if k == 0 else None)
            y -= h
            done += h - (0 if k else 1)
    for n, (name, (parent, (x, y, z), lean, (w, h, d), ends)) in enumerate(STRAY.items()):
        K.bone(name, parent, (x, y, z), lean).cube((x - w / 2, y - h, z - d / 2), (w, h, d), east=hair(n + 2, 2.4, 1.6, 1, ends), west=hair(n + 3, 2.4, 1.6, 1, ends[::-1]),
            north=hair(n, 2.2, 1.5), south=hair(n, 2.2, 1.5), up=hair(n, 2))
    for n, (parent, (x, y, z), tilt, shape) in enumerate(EYES):
        rows = shape.split()
        w, h, back = len(rows[0]), len(rows), parent.startswith("hb")
        face = "south" if back else "north"
        K.bone(f"eye{n + 1}", parent, (x, y, z), (0, 0, tilt)).cube((x - w / 2, y - h / 2, z), (w, h, 0), **{face: shape})
        K.bone(f"iris{n + 1}", f"eye{n + 1}", (x, y, z)).cube((x - 0.5, y - 0.5 - (h == 2) * 0.5, z + (0.06 if back else -0.06)), (1, 1, 0), **{face: "Д"})
    K["hand_l"].locator("lock", (S, WRIST - 5, -1))  # where she holds a lock of her own hair
    shears(K, "hand_r", PALM, LYING)
    K.bone("sweet", "arm_l2", (SHOULDER[0], WRIST, 0)).cube((SHOULDER[0] - 1, WRIST - 1, -1), (2, 2, 2), side="σπ πο", up="ζσ σπ", down="πο οο")  # what she is given


build()
rig = K.rig()

# ================================================================ what hangs on her

creature_kit.SLACK["rotation"] = 0.5
FALL = 170.0  # units per second and second: a block is 16 of them
DOWN = np.array((0, -1.0, 0))
WIDEST = math.cos(math.radians(62))  # further than this no strand swings away from where it wants to hang


def outline(joints):
    """Points along the outer side of a leg, seen from the side: hip, knee and ankle as (outwards, height)."""
    points = []
    for (x0, y0), (x1, y1) in zip(joints, joints[1:]):
        long = math.hypot(x1 - x0, y1 - y0)
        tx, ty = (x1 - x0) / long, (y1 - y0) / long
        points += [(x0 + tx * k - ty * 1.1, y0 + ty * k + tx * 1.1) for k in np.linspace(0, long, 10)]
    return points


def clear(hinge, points, long):
    """Degrees from straight down at which a panel of this length has all these points behind it."""
    most = -20.0
    for x, y in points:
        x, y = x - hinge[0], hinge[1] - y
        r = math.hypot(x, y)
        if 1.5 < r < long + 0.8:
            most = max(most, math.degrees(math.atan2(x, y) + math.asin(0.6 / r)))
    return most


class Hanging:
    """Strands are chains of links, panels are pairs of hinged flaps. They are carried by the bone they hang on, fall, swing past it and come to rest.
    Work happens in the world of the kit (x mirrored). The rest position is the one drawn in the file, so a doll that stands still looks as designed."""

    CHAINS = {  # bones: (parent, lengths, how much each link keeps the direction it grows in, air drag, pull, side of the body it must stay on: -1 front, 1 back)
        **{name: ("hair", long, (.45, .2, .08, .04), 2.6 if name[1] != "t" else 3.4, 1, 1 if name[1] == "b" else -1) for name, (_, _, _, _, long, _) in HAIR.items()},
        **{name: ("hair", (size[1],), (.85,), 9.0, 4, 0) for name, (_, _, size, _) in FRINGE.items()},
        **{name: (parent, (size[1],), (.6,), 6.0, 2, 0) for name, (parent, _, _, size, _) in STRAY.items()},
        "tail": ("jaw", (5, 5), (.12, .04), 5.5, 1, -1), "belt": ("knot", (5, 5), (.25, .08), 4.0, 1, 0), "loose_l": ("arm_l2", (7,), (.04,), 5.0, 1, 0),
            "loose_r": ("arm_r2", (7,), (.04,), 5.0, 1, 0),
    }
    PANELS = {name: (0 if name[1] != "s" else 2, {"cf": (0, 0, -1), "cb": (0, 0, 1), "cs": (1 if name[-1] == "l" else -1, 0, 0)}[name[:2]]) for name in COAT}

    def __init__(self):
        rig.solve({}, {})
        world, self.links = {n: (A.copy(), o.copy()) for n, (A, o) in rig.world.items()}, []
        for name, (_, long, *_) in self.CHAINS.items():
            self.links.append([name if len(long) == 1 else f"{name}{k + 1}" for k in range(len(long))])
        self.bones = {b for names in self.links for b in names} | {f"{n}{k}" for n in self.PANELS for k in (1, 2)}
        C, N = len(self.links), 4
        self.has, self.long, self.stiff = np.zeros((C, N), bool), np.ones((C, N)), np.zeros((C, N))
        self.grown, self.drag, self.pull, self.side = np.tile(DOWN, (C, N, 1)), np.zeros((C, 1, 1)), np.zeros((C, 1, 1)), np.zeros(C)
        self.parents = []
        for c, (names, (parent, long, stiff, drag, pull, side)) in enumerate(zip(self.links, self.CHAINS.values())):
            self.drag[c], self.pull[c], self.side[c] = drag, pull, side
            self.parents.append((parent, flipx(K[names[0]].pivot), world[parent][0].T))
            for k, b in enumerate(names):
                self.has[c, k], self.long[c, k], self.stiff[c, k] = True, long[k], stiff[k]
                self.grown[c, k] = DOWN if names[0].startswith("loose") else world[b][0] @ DOWN
        self.depth = np.array([0.6 + (0.5 if n[0][:2] in ("hs", "hb") else 0) for n in self.links])
        self.free = {}  # how deep every point lies in the coat when she only stands there: that much is allowed
        for bone in ("chest", "body"):
            A, o = world[bone]
            q = np.zeros((C, N))
            for c, (names, (parent, pivot, _)) in enumerate(zip(self.links, self.parents)):
                at = world[parent][0] @ pivot + world[parent][1]
                for k in range(N):
                    at = at + self.grown[c, k] * self.long[c, k]
                    q[c, k] = ((at - o) @ A)[2]
            self.free[bone] = q

    # ------------------------------------------------------------ one frame of the doll, as far as it matters here

    def look(self, body, limbs, will):
        rig.solve(body, limbs)
        w = rig.world
        C, N = self.has.shape
        at, stiff, hang = np.zeros((C, 3)), np.tile(DOWN, (C, N, 1)), np.tile(DOWN, (C, N, 1))
        for c, (names, (parent, pivot, back)) in enumerate(zip(self.links, self.parents)):
            A, o = w[parent]
            R = A @ back
            at[c] = A @ pivot + o
            ahead = R @ (0, 0, 1.0)
            yaw = math.atan2(ahead[0], ahead[2])
            Y = np.array([[math.cos(yaw), 0, math.sin(yaw)], [0, 1, 0], [-math.sin(yaw), 0, math.cos(yaw)]])
            W = np.eye(3)
            for k, b in enumerate(names):
                if b in will:
                    W = W @ turn(will[b])
                stiff[c, k], hang[c, k] = R @ W @ self.grown[c, k], Y @ W @ self.grown[c, k]
        lie = stiff * self.stiff[..., None] + hang * (1 - self.stiff[..., None])
        lie = lie / np.linalg.norm(lie, axis=2)[..., None]
        below = self.has.sum(1)[:, None] - np.arange(N)  # every link carries the ones under it: this pull keeps link k at rest exactly along lie[k]
        next_ = np.concatenate((lie[:, 1:], lie[:, -1:]), 1)
        aim_ = lie * below[..., None] - next_ * (below[..., None] - 1)
        A, o = w["body"]
        legs = {}
        for side in "lr":
            inside = [flipx(A.T @ (flipx(rig.where(b)) - o)) for b in (f"leg_{side}1", f"leg_{side}2", f"foot_{side}")]
            legs[side] = inside
        need, eq = [], []
        fall = flipx(A.T @ DOWN)
        for name, (axis, out) in self.PANELS.items():
            out = np.array(out, float)
            hip_, knee, ankle = legs[name[-1]]
            i = 2 if axis == 0 else 0
            s = out[i]
            if axis == 0:  # clear of everything the leg has on this side: of the thigh first, then of knee and shin
                edge = outline([(s * p[i], p[1]) for p in (hip_, knee, ankle)])
                one = min(88, clear((1.9, 22.6), edge, 5.6))
                hinge = 1.9 + 5.6 * math.sin(math.radians(max(one, 9))), 22.6 - 5.6 * math.cos(math.radians(max(one, 9)))
                two_ = min(100, clear(hinge, edge, 5.8))
            else:
                one = min(80, math.degrees(math.atan2(s * knee[i] - 1.2, max(3, 22.6 - knee[1]))))
                tip = 2.4 + 5.6 * math.sin(math.radians(max(one, 9))), 22.6 - 5.6 * math.cos(math.radians(max(one, 9)))
                u = min(1, max(0, (knee[1] - tip[1] + 5.8) / max(1, knee[1] - ankle[1])))
                two_ = min(100, math.degrees(math.atan2(s * (knee[i] + (ankle[i] - knee[i]) * u) + 1.2 - tip[0], 5.8)))
            need.append((one - 9, two_ - 9))
            wish = will.get(f"{name}1", (0, 0, 0))[axis] * (s if axis == 0 else -s)
            eq.append(math.degrees(math.asin(max(-1, min(1, float(fall @ out))))) + wish)
        hip = flipx(o)
        frame = [A @ flipx(out) for _, out in self.PANELS.values()]
        C_, co = w["chest"]
        parents = [w[p][0] for p, _, _ in self.parents]
        return dict(at=at, lie=lie, aim=aim_, need=np.array(need), eq=np.array(eq), hip=flipx(hip), out=np.array(frame), chest=(C_, co), body=(A, o), parents=parents)

    # ------------------------------------------------------------ time

    def swing_(self, views, airs, dt, state=None):
        """Runs through the frames `views`, `dt` seconds apart, and returns where every link points and how far every panel stands out, per frame, and the last state."""
        C, N = self.has.shape
        subs = max(1, math.ceil(dt * 240))
        h = dt / subs
        first = views[0]
        if state is None:
            q = np.zeros((C, N + 1, 3))
            q[:, 0] = first["at"]
            for k in range(N):
                d = first["lie"][:, k]
                q[:, k + 1] = q[:, k] + d / np.linalg.norm(d, axis=1)[:, None] * self.long[:, k, None]
            state = dict(q=q, p=q.copy(), a=np.maximum(np.stack((first["eq"], 0 * first["eq"]), 1), np.stack((first["need"][:, 0], first["need"][:, 1] - first["need"][:, 0]), 1)),
                v=np.zeros((len(self.PANELS), 2)), hip=first["hip"], hv=np.zeros(3))
        q, p, a, v, hip, hv = state["q"], state["p"], state["a"], state["v"], state["hip"], state["hv"]
        points, flaps = [], []
        ups = np.ones(C, bool)
        for i, view in enumerate(views):
            before, air = views[max(0, i - 1)], airs[i]
            wind, force = np.array(flipx(air.get("wind", (0, 0, 0)))), air.get("force", 1.0)
            for n in range(subs if i else 0):
                u = (n + 1) / subs
                at = before["at"] * (1 - u) + view["at"] * u
                aim_ = before["aim"] * (1 - u) + view["aim"] * u
                led = 0.5 * (at - q[:, 0])[:, None]  # half of every jerk is taken along, or a doll that moves this fast would whip herself
                move = q - p
                quick = np.linalg.norm(move, axis=2)[..., None] / h
                move = move * np.maximum(0, 1 - self.drag * h * (1 + quick / 45))
                p = q + led
                q = p + move
                q[:, 1:] += h * h * (FALL * force * self.pull * aim_ + np.minimum(self.drag, 5) * wind)
                q[:, 0] = at
                for _ in range(3):
                    self.hold(q, False)
                    self.keep(q, p, view)
                self.hold(q, True, before["lie"] * (1 - u) + view["lie"] * u)
                # the coat
                now = before["hip"] * (1 - u) + view["hip"] * u
                speed = (now - hip) / h
                push = np.clip(speed - hv, -30, 30) / h
                hip, hv = now, speed
                out = view["out"]
                kick = np.degrees(-(out @ push) / 7 + (out @ wind) * 0.9)
                pull = 88.0
                first_ = pull * (view["eq"] - a[:, 0]) + kick - 9 * v[:, 0]
                sink = -0.75 * np.maximum(0, a[:, 0] - np.maximum(view["eq"], 0) - 6)  # the lower piece does not stand out with the upper one: it hangs from it
                acc = np.stack((first_, pull * 1.8 * (sink - a[:, 1]) + 0.5 * kick - 0.5 * first_ - 11 * v[:, 1]), 1)
                v = v + h * acc
                a = a + h * v
                low = np.stack((np.maximum(view["need"][:, 0], -5), np.maximum(view["need"][:, 1] - a[:, 0], -60)), 1)
                hit = a < low
                a, v = np.where(hit, low, a), np.where(hit, np.maximum(v, 0), v)
            d = q[:, 1:] - q[:, :-1]
            points.append(d / np.linalg.norm(d, axis=2)[..., None])
            flaps.append(a.copy())
        return points, flaps, dict(q=q, p=p, a=a, v=v, hip=hip, hv=hv)

    def hold(self, q, last, lie=None):
        """Links keep their length. The last pass goes from the root down, so that nothing is ever stretched, and no hair stands on end."""
        for k in range(q.shape[1] - 1):
            d = q[:, k + 1] - q[:, k]
            r = np.linalg.norm(d, axis=1)[:, None]
            miss = d * (1 - self.long[:, k, None] / np.maximum(r, 1e-6))
            share = 0.0 if last or k == 0 else 0.5 * self.has[:, k, None]
            q[:, k] += miss * share
            q[:, k + 1] -= miss * (1 - share)
            if last:
                way, d = lie[:, k] / np.linalg.norm(lie[:, k], axis=1)[:, None], q[:, k + 1] - q[:, k]
                along = np.sum(d * way, 1)[:, None] / self.long[:, k, None]
                off = d - along * self.long[:, k, None] * way
                off = off / np.maximum(np.linalg.norm(off, axis=1)[:, None], 1e-6)
                q[:, k + 1] = np.where(along < WIDEST, q[:, k] + self.long[:, k, None] * (WIDEST * way + math.sqrt(1 - WIDEST ** 2) * off), q[:, k + 1])

    def keep(self, q, p, view):
        """Hair in front stays in front of the coat, hair behind stays behind it."""
        for bone, low, high, front, back, wide in (("chest", 23.5, 32.5, 2.5, 1.9, 4.6), ("body", 16.5, 23.5, 3.0, 2.4, 4.0)):
            A, o = view[bone]
            local = (q[:, 1:] - o) @ A  # file coordinates with x mirrored
            y, z = local[..., 1], local[..., 2]
            edge = np.clip(np.minimum(y - low + 1.5, high + 1.5 - y) / 1.5, 0, 1) * (np.abs(local[..., 0]) < wide + 1)
            front_, back_ = np.maximum(-(front + self.depth[:, None]), self.free[bone]), np.minimum(back + self.depth[:, None], self.free[bone])
            limit = np.where(self.side[:, None] < 0, front_, back_)
            deep = np.where(self.side[:, None] < 0, np.maximum(z - limit, 0), np.maximum(limit - z, 0)) * edge * (self.side[:, None] != 0)
            deep = np.minimum(np.where(deep > 6, 0, deep), 0.15)  # it is led out, never thrown out
            out = np.where(self.side[:, None] < 0, -deep, deep)[..., None] * A[:, 2]
            q[:, 1:] += out
            into = ((q - p)[:, 1:] @ A[:, 2]) * np.where(self.side[:, None] < 0, 1, -1)
            p[:, 1:] += np.where((deep > 0) & (into > 0), into * np.where(self.side[:, None] < 0, 1, -1), 0)[..., None] * A[:, 2] + out * (into <= 0)[..., None]

    # ------------------------------------------------------------ into bone rotations

    def tracks(self, views, points, flaps):
        rows, last = {}, {}
        for view, d, a in zip(views, points, flaps):
            for c, names in enumerate(self.links):
                A = view["parents"][c]
                for k, b in enumerate(names):
                    lie = A @ turn(rig.rest[b])
                    e = angles(A.T @ arc(unit(lie @ DOWN), unit(d[c, k])) @ lie, rig.rest[b] + last.get(b, 0)) - rig.rest[b]
                    last[b] = e
                    rows.setdefault(b, []).append(e)
                    A = A @ turn(rig.rest[b] + e)
            for (name, (axis, out)), (one, two_) in zip(self.PANELS.items(), a):
                s = {0: out[2], 2: -out[0]}[axis]
                for k, deg in ((1, one), (2, two_)):
                    r = np.zeros(3)
                    r[axis] = s * deg
                    rows.setdefault(f"{name}{k}", []).append(r)
        return rows


hanging = Hanging()


HAIR_SLACK = 2.0  # degrees that a key of hair or coat may be off: less than half a texel at the tip, and the file is a fifth smaller


def bake(pose, length, fps, loop, pace=1.0, hang=None):
    """The doll at `fps`, what hangs on her at `hang` frames per second. `pace` = real seconds in one second of the clip (clips that run by distance)."""
    LAST.clear()
    count = max(2, round(length * fps))
    frames = [pose(round(length * i / count, 4)) for i in range(count + 1)]
    airs = [body.pop("air", {}) for body, _ in frames]
    wills = [{b: body.pop(b)["rotation"] for b in list(body) if b in hanging.bones} for body, _ in frames]
    moments = {round(length * i / count, 4): f for i, f in enumerate(frames)}
    clip = rig.bake(lambda t: moments[t], length, fps, loop)
    views = [hanging.look(body, limbs, will) for (body, limbs), will in zip(frames, wills)]
    dt = length / count * pace
    if loop is True:
        state = None
        for _ in range(max(2, math.ceil(5 / (length * pace)))):
            _, _, state = hanging.swing_(views, airs, dt, state)
        points, flaps, _ = hanging.swing_(views, airs, dt, state)
        for rows in (points, flaps):  # end and beginning meet
            gap = rows[-1] - rows[0]
            for i in range(count + 1):
                rows[i] = rows[i] - gap * (i / count - 0.5)
    else:
        _, _, state = hanging.swing_([views[0]] * 90, [airs[0]] * 90, 1 / 30)
        points, flaps, _ = hanging.swing_(views, airs, dt, state)
    each = max(1, round(fps / (hang or fps)))
    picked = sorted({*range(0, count + 1, each), count})
    times = [round(length * i / count, 4) for i in picked]
    rows = hanging.tracks([views[i] for i in picked], [points[i] for i in picked], [flaps[i] for i in picked])
    for b, r in rows.items():
        if max(np.max(np.abs(x)) for x in r) < 0.6:
            continue
        keep = creature_kit.reduce(times, r, HAIR_SLACK)
        text = lambda x: [creature_kit.tidy(round(float(v), 1)) for v in x]
        clip["bones"].setdefault(b, {})["rotation"] = {f"{times[i]:.4g}" if times[i] else "0.0": text(r[i]) for i in keep} if len(keep) > 2 or np.max(np.abs(r[0] - r[-1])) > 0.4 else text(r[0])
    order = {n: i for i, n in enumerate(rig.bones)}
    clip["bones"] = dict(sorted(clip["bones"].items(), key=lambda kv: order[kv[0]]))
    return clip


# ================================================================ poses

LAST = {}  # the last turn of a bone that is put somewhere freely, so that it never spins the long way round


def near(bone, matrix):
    """The turn behind `matrix` as a difference to the stance, in the round that lies closest to the moment before."""
    e = angles(matrix, rig.rest[bone] + LAST.get(bone, np.zeros(3))) - rig.rest[bone]
    LAST[bone] = e
    return e


def between(first, second, u):
    """From one turn to another by the shortest arc; u may go past 1."""
    first, second = (m if isinstance(m, np.ndarray) else turn(m) for m in (first, second))
    m = first.T @ second
    angle = math.acos(max(-1, min(1, (np.trace(m) - 1) / 2)))
    if angle < 1e-4:
        return first
    x, y, z = np.array((m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1])) / (2 * math.sin(angle))
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return first @ (np.eye(3) + math.sin(angle * u) * k + (1 - math.cos(angle * u)) * k @ k)


def snap(u):
    """How a doll moves: there in the first third, a little too far, then still."""
    return 1.1 * smooth(u / 0.36) if u < 0.36 else 1.1 - 0.13 * smooth((u - 0.36) / 0.28) if u < 0.64 else 0.97 + 0.03 * smooth((u - 0.64) / 0.36)


def shoe(wide=1.45, ahead=0.0, up=0.0, pitch=0.0, yaw=6.0):
    """A foot whose lowest point stands `up` over the ground. Pitch 0 = toes and heel both stand, + lifts the toes, - lifts the heel."""
    a = math.radians(pitch + HEEL)
    low = min(-2 * math.cos(a) + 4 * math.sin(a), -3.65 * math.cos(a), -3.65 * math.cos(a) - math.sin(a))
    return dict(at=(wide, up - low, 0.2 - ahead), bend=(0.1, 0, -1), hand=(pitch + HEEL, yaw, 0))


def grips(bolt, way, open_, bend=(1, -0.55, 0.15)):
    """Both hands on the shears: the bolt stands at `bolt`, the shears point the way of a bone turned by `way`, opened by `open_` degrees to either side."""
    way, limbs = way if isinstance(way, np.ndarray) else turn(way), {}
    for s, name in ((-1, "arm_r"), (1, "arm_l")):
        grip = PALM - BOLT
        palm = flipx(bolt) + way @ turn((0, open_ * s, 0)) @ flipx((grip[0] * -s, grip[1], grip[2]))
        wrist = flipx(palm + (0, WRIST - PALM[1], 0))
        limbs[name] = dict(at=(wrist[0] * s, wrist[1], wrist[2]), bend=bend, hand=(0, 0, 0))
    return limbs


SHUT, WATCH, ALL = (0.6, 0, 0, 0, 0, 0), (1, 0.7, 0, 0, 0, 0), (1, 1, 1, 1, 1, 1)
OUT = dict(at=(9.6, 19.5, 0.5), bend=(1, -0.2, 0.6), hand=(5, 0, 8))  # on the way from behind the back to the front
STAND = dict(  # everything a pose can say; a move in a clip only names what changes
    hips=(0, 0, 0), lean=(0, 0, 0), chest=(0, 0, 0), head=(5, 0, 0), jaw=0.0, eyes=SHUT, gaze=(0, 0), wild=0.0, tear=(0, 0), part=0.0,
    arm_l=BEHIND, arm_r=HIDDEN, hand_l=(0, 0), hand_r=(0, 0), leg_l=shoe(), leg_r=shoe(), flat=(1, 1, 1),
    way=turn((-HIDDEN["hand"][0], HIDDEN["hand"][1], -HIDDEN["hand"][2])) @ turn(LYING), open=0.0, both=0.0, bolt=(0, 24.5, -11),
)
LOOSE = [(0.5, 0.3), (-0.7, -0.2), (0.2, 0.5), (-0.4, 0.4), (0.8, -0.3), (-0.2, -0.5)]  # where each eye wanders when they do not agree


def play(t, base, *moves):
    """The doll at time t: `base`, then moves (when it starts, what changes[, how long it takes, easing]). Later moves start from wherever she is by then."""
    p = {**STAND, **base}
    for start, change, *how in moves:
        if t <= start:
            continue
        long, ease = how[0] if how else 0.26, how[1] if len(how) > 1 else snap
        u = float(ease(min(1, (t - start) / long)))
        for key, new in change.items():
            old = p[key]
            p[key] = between(old, new, u) if key == "way" else mix(old, new, u) if isinstance(new,
                dict) else tuple(np.array(old, float) * (1 - u) + np.array(new, float) * u) if isinstance(new, tuple) else old * (1 - u) + new * u
    return p


def strike(p, **more):
    """A pose as layers for the kit: (body, limbs)."""
    p = {**p, **more}
    x, y, z = p["head"]
    l, r = p["tear"]
    torn, part = max(l, r), p["part"]
    body = {
        "body": {"position": p["hips"], "rotation": p["lean"], "scale": p["flat"]}, "chest": {"rotation": p["chest"]},
        "neck": {"rotation": (0.3 * x, 0.3 * y, 0.3 * z)}, "head": {"rotation": (0.7 * x, 0.7 * y, 0.7 * z)},
        "jaw": {"rotation": (p["jaw"], 0, 0), "position": (0, -0.02 * p["jaw"], 0)},
        "mask": {"position": (0, 1.3 * torn, 0.9 * torn)}, "mask_l": {"rotation": (0, 20 * l, -86 * l), "position": (0.2 * l, 0.3 * l, 0)},
            "mask_r": {"rotation": (0, -20 * r, 98 * r), "position": (-0.2 * r, 0.3 * r, 0)},
        "wrap_nose": {"position": (0, 0.4 * torn, 0)}, "wrap_chin": {"position": (0, -1.0 * torn, 0.2 * torn)},
        "hs_l1": {"rotation": (0, 0, -9 * part)}, "hs_r1": {"rotation": (0, 0, 9 * part)}, "ht_l1": {"rotation": (0, 0, -20 * part)}, "ht_r1": {"rotation": (0, 0, 20 * part)},
            "f4": {"rotation": (0, 0, -30 * part)},
        "sweet": {"scale": (0, 0, 0)},
    }
    for i, (_, _, tilt, shape) in enumerate(EYES):
        gx, gy = np.array(p["gaze"], float) + np.array(LOOSE[i]) * p["wild"]
        local = flipx(turn((0, 0, tilt)).T @ flipx((gx, gy, 0)))
        body[f"eye{i + 1}"] = {"scale": (1, max(0, p["eyes"][i]), 1)}
        body[f"iris{i + 1}"] = {"position": (max(-1.2, min(0.8, local[0])), max(-0.4, min(0.4, local[1])), 0)}
    for side in "lr":
        curl, spread = p[f"hand_{side}"]
        s = 1 if side == "l" else -1
        for i in range(3):
            body[f"finger_{side}{i + 1}"] = {"rotation": (spread * (i - 1), 0, s * curl)}
        body[f"thumb_{side}"] = {"rotation": (-1.5 * spread, 0, s * 0.6 * curl)}
    limbs = {k: p[k] for k in ("arm_l", "arm_r", "leg_l", "leg_r")}
    if p["both"]:
        for name, target in grips(p["bolt"], p["way"], p["open"]).items():
            limbs[name] = mix(limbs[name], target, p["both"])
    q, w, e = limbs["arm_r"]["hand"]
    way = p["way"] if isinstance(p["way"], np.ndarray) else turn(p["way"])
    body["shears"] = {"rotation": near("shears", turn((-q, w, -e)).T @ way @ turn((0, -p["open"], 0)))}
    body["half"] = {"rotation": (0, 2 * p["open"], 0)}
    return body, limbs


def doll(p, *layers, **more):
    """The pose with more layers over it (a tremble, the air)."""
    body, limbs = strike(p, **more)
    return add(body, *layers), limbs


def lay(bone, body, limbs, at, way):
    """Puts a bone that hangs on a hand anywhere: its pivot at `at`, turned like `way`, whatever the hand does."""
    rig.solve({k: v for k, v in body.items() if k not in hanging.bones and k != "air"}, limbs)
    A, o = rig.world[K[bone].parent]
    body[bone] = {**body[bone], "rotation": near(bone, A.T @ (way if isinstance(way, np.ndarray) else turn(way))), "position": flipx(A.T @ (flipx(at) - o) - flipx(K[bone].pivot))}


def forth(t, target, arm="arm_l", **more):
    """Two moves: a hand comes from behind her back round her side to the front."""
    return (t, {arm: OUT}, 0.09, straight), (t + 0.07, {arm: target, **more})


def back(t, arm="arm_l", **more):
    return (t, {arm: OUT}, 0.14, smooth), (t + 0.12, {arm: BEHIND, **more}, 0.2, smooth)


def breeze(t, period, much=1.0):
    """A little wind that comes round again after `period`."""
    return {"air": {"wind": (much * (9 * wave(t, period) + 5 * wave(t, period / 3, 0.3)), 0, much * (6 + 10 * wave(t, period / 2, 0.15) + 4 * wave(t, period / 5, 0.6)))}}

# ================================================================ clips: she is polite

LIP = dict(at=(4.6, 29.4, -7.6), bend=(1, -0.8, 0.2), hand=(192, 0, -16))  # finger tips at the edge of the strip over her mouth


def alive(t):  # 12 s, always on, laid over everything: hardly any breath, eyes that look around each for itself, and blink
    body = {"chest": {"rotation": (-0.5 * wave(t, 6), 0, 0)}, "finger_l2": {"rotation": (0, 0, 9 * float(track(t, (7, 0), (7.05, 1), (7.15, 0), (7.4, 0), (7.45, 1), (7.55, 0))))}}
    for i in range(len(EYES)):
        jumps = sorted(((k * 1.7 + i * 0.9) % 12, (0.55 * math.sin(2.4 * k + 1.9 * i), 0.3 * math.cos(3.1 * k + 1.3 * i), 0)) for k in range(7))
        x = np.array(jumps[-1][1])
        for at, to in jumps:
            x = x + (np.array(to) - x) * min(1, max(0, (t - at) / 0.08))
        shut = max(float(track(t, (b - 0.06, 0), (b, 1), (b + 0.05, 1), (b + 0.13, 0))) for b in ((1.3 + 2.1 * i) % 11.5 + 0.2, (6.2 + 3.7 * i) % 11.5 + 0.2))
        body[f"iris{i + 1}"], body[f"eye{i + 1}"] = {"position": tuple(x)}, {"scale": (1, 1 - 0.92 * shut, 1)}
    return body, {}


def idle(t):  # 8 s: a doll that somebody put there. Only the hair moves; then her head is somewhere else
    return doll(play(t, {}, (2.6, dict(eyes=WATCH, gaze=(0.6, 0))), (2.9, dict(head=(2, -26, 10), gaze=(0, 0))), (3.0, dict(chest=(0, -6, 0))),
        (5.6, dict(head=(13, 12, -7), eyes=SHUT)), (5.7, dict(chest=(0, 3, 0))),
                     (7.0, dict(head=(5, 0, 0), chest=(0, 0, 0)), 0.6, smooth)), breeze(t, 8))


def trim(t):  # 5.6 s, the other thing she does when nobody comes: the shears come out, a lock of her own hair is too long, snip
    show = dict(at=(3.4, 27.6, -10.5), bend=(1, -0.6, 0.3), hand=(70, -20, 0))
    lock = dict(at=(6.4, 24.6, -7.4), bend=(1, -0.5, 0.4), hand=(120, -30, 0))
    p = play(t, {}, (0.3, dict(arm_r=OUT, way=(60, 0, -30)), 0.12, straight), (0.4, dict(arm_r=show, way=(-38, 20, 70), head=(10, -8, -6), eyes=WATCH)), (1.0, dict(open=16)),
        (1.25, dict(open=0), 0.1), (1.45, dict(open=16)), (1.7, dict(open=0), 0.1),
             *forth(2.0, lock, hand_l=(26, 0)), (2.1, dict(head=(16, 22, 12), gaze=(0.4, -0.3))),
                 (2.5, dict(arm_r=dict(at=(0.6, 24.4, -11.4), bend=(1, -0.5, 0.2), hand=(70, -50, 0)), way=(4, 62, 80), open=20)), (3.3, dict(open=0), 0.09),
             (3.36, dict(head=(8, 26, -9))), (3.9, dict(hand_l=(-10, 8))), *back(4.3, hand_l=(0, 0)), (4.4, dict(arm_r=OUT, way=(60, 0, -30)), 0.14, smooth),
                 (4.56, dict(arm_r=HIDDEN, way=STAND["way"]), 0.24, smooth), (4.7, dict(head=(5, 0, 0), eyes=SHUT, gaze=(0, 0))))
    return doll(p, breeze(t, 5.6))


def walk(t):  # one cycle, by distance: small quick steps with straight knees, turned like clockwork, and the head hangs on a string
    legs, high = {}, 9.0
    for name, off in (("leg_l", 0.0), ("leg_r", 0.5)):
        u = (t + off) % 1
        ahead, up = step(u, WALK, 1.0, 0.56)
        legs[name] = shoe(1.1, ahead, up, float(track(u, (0, 14), (0.08, 0, fast), (0.42, 0), (0.56, -24), (0.8, -4), (1, 14))), 3)
        y, z = legs[name]["at"][1:]
        high = min(high, math.sqrt(18.55 ** 2 - (z - 0.2) ** 2) + y - HIP) if up < 0.3 else high
    tick = float(track(t, (0, 1), (0.36, 1), (0.5, -1, fast), (0.86, -1), (1, 1, fast)))
    p = {**STAND, **legs, "hips": (0.25 * tick, high, 0), "lean": (1.5, 5 * tick, 1.2 * tick), "chest": (0, -7 * tick, -1.2 * tick), "head": (4, 2 * tick, 0)}
    return doll(p, {"neck": {"position": (-0.25 * tick, -high - 0.45, 0)}, "air": {"wind": (0, 0, 8)}})


def ask(t):  # 1.2 s to the question, then she waits, and one eye after the other opens: when all are open her patience is over
    return doll(play(t, {}, (0.0, dict(lean=(6, 0, 0), chest=(6, 0, -2)), 0.9, smooth), (0.1, dict(head=(8, 0, 31)), 0.75, late),
        (0.84, dict(head=(6, 0, 41), eyes=(1, 0, 0, 0, 0, 0))), (1.9, dict(eyes=(1, 0.7, 0, 0, 0, 0))),
                     (3.4, dict(eyes=(1, 1, 0, 0.8, 0, 0))), (4.9, dict(eyes=(1, 1, 1, 1, 0, 0))), (6.3, dict(eyes=(1, 1, 1, 1, 1, 0))), (6.4, dict(head=(8, 0, 47))),
                         (7.6, dict(eyes=ALL)), (8.4, dict(head=(9, 0, 52), jaw=4))), breeze(t, 9.2))


GRIN = dict(lean=(9, 0, 0), hips=(0, -0.2, 0.6), chest=(9, 0, 0), head=(-6, 0, -17), eyes=ALL, part=0.7)


def unmask(t):  # 1.5 s: one finger behind the edge, a pull, and the strip comes off; the other one is torn by the mouth itself
    pull = dict(at=(9.6, 26.5, -9.5), bend=(1, -0.5, 0.4), hand=(165, 20, -40))
    p = play(t, dict(lean=(6, 0, 0), chest=(6, 0, -2), head=(6, 0, 41), eyes=(1, 0.7, 0, 0, 0, 0)), *forth(0.04, LIP), (0.12, dict(head=(10, 0, 6))), (0.3, dict(hand_l=(22, 0))),
        (0.5, dict(arm_l=pull, head=(8, -12, -4), tear=(1, 0), part=1.0), 0.16),
             (0.62, dict(eyes=(1, 1, 1, 0, 0, 0))), (0.74, dict(eyes=(1, 1, 1, 1, 1, 0))), (0.8, dict(eyes=ALL)), (0.84, dict(jaw=46, tear=(1, 1), head=(-14, 0, -9), chest=(3, 0, 0))),
                 (1.0, dict(hand_l=(-10, 6))), *back(1.08, hand_l=(0, 0)), (1.2, {**GRIN, "jaw": 22}, 0.26))
    tremble = 1.2 * wave(t, 0.08) * float(track(t, (0.84, 0), (0.88, 1), (1.14, 1), (1.2, 0)))
    return doll(p, {"jaw": {"rotation": (tremble, 0, 0)}, "air": {"wind": (0, 0, 25 * float(track(t, (0.84, 0), (0.88, 1), (1.2, 0))))}})


def grin(t):  # 4 s: the second question, much too close. She does not blink. The head goes round like the hand of a clock, and the teeth meet
    return doll(play(t, GRIN, (0.8, dict(head=(-6, 0, -23)), 0.16), (1.6, dict(head=(-7, 0, -29)), 0.16), (2.3, dict(jaw=-19), 0.08), (2.42, dict(jaw=5), 0.12),
        (2.56, dict(jaw=-19), 0.08), (2.7, dict(jaw=0)), (3.2, dict(head=(-6, 0, -17)), 0.3)), breeze(t, 4))


def confused(t):  # 3 s: "so-so" is not in her book. The head cannot decide, no two eyes look the same way, and a finger taps where the answer should be
    tap = [30 * float(track(t % 1.5, (0.5 + a, 0), (0.55 + a, 1, fast), (0.66 + a, 0))) for a in (0, 0.2)]
    p = play(t, dict(lean=(4, 0, 0), chest=(6, 4, 0), head=(12, -10, 14), eyes=(1, 1, 0, 1, 0, 0), wild=1.0, arm_l=LIP), (0.45, dict(head=(4, 12, -16))),
        (1.2, dict(head=(16, 4, -20), chest=(6, -4, 0), eyes=(1, 1, 1, 0, 1, 0))), (1.5, dict(head=(8, -8, 24))), (2.2, dict(head=(20, 6, 4))),
             (2.75, dict(head=(12, -10, 14), chest=(6, 4, 0), eyes=(1, 1, 0, 1, 0, 0)), 0.25))
    return doll(p, {"finger_l1": {"rotation": (0, 0, sum(tap))}, "finger_l2": {"rotation": (0, 0, 0.6 * sum(tap))}}, breeze(t, 3))


def sweet(t):  # 2.4 s, in her hand after 0.85: she takes it, does not know where to look, hides it in her coat and bows much too fast
    reach = dict(at=(3.2, 26, -13.6), bend=(1, -0.8, 0.2), hand=(74, 0, 0))
    admire = dict(at=(3.0, 27.4, -9.4), bend=(1, -0.8, 0.2), hand=(150, -25, -10))
    tuck = dict(at=(4.6, 26.2, -5.4), bend=(1, -0.6, -0.1), hand=(95, -78, 0))
    p = play(t, dict(head=(6, 0, 30), eyes=(1, 0.7, 0, 0, 0, 0)), *forth(0.12, {**reach, "at": (3.6, 25, -9)}, hand_l=(-14, 6)), (0.16, dict(head=(10, 0, 4))),
        (0.5, dict(arm_l=reach, lean=(9, 0, 0)), 0.3, smooth), (0.82, dict(hand_l=(34, 0)), 0.08, fast), (0.94, dict(arm_l=admire, lean=(1, 0, 0), eyes=ALL, head=(18, 6, 8))),
             (1.1, dict(wild=1.6)), (1.3, dict(head=(14, -26, -12), leg_l=shoe(1.0, 0.8, 0, 0, -14), leg_r=shoe(1.0, -0.4, 0, 0, -14))),
                 (1.5, dict(arm_l=tuck, eyes=(1, 0, 0, 0, 0, 0), wild=0.0)), (1.72, dict(hand_l=(0, 0))), *back(1.8), (1.9, dict(lean=(26, 0, 0), chest=(16, 0, 0), head=(16, 0, 0), eyes=SHUT), 0.2),
             (2.16, dict(lean=(0, 0, 0), chest=(0, 0, 0), head=(8, 0, 6), leg_l=shoe(), leg_r=shoe()), 0.22))
    body, limbs = doll(p, breeze(t, 2.4))
    if 0.8 <= t <= 1.68:
        body["sweet"] = {}
        rig.solve({k: v for k, v in body.items() if k not in hanging.bones and k != "air"}, limbs)
        lay("sweet", body, limbs, rig.where("finger_l2", (SHOULDER[0], WRIST - 6, -0.6)), (30 * t, 60 * t, 0))
    return body, limbs


def fix(t):  # 1.2 s: morning. The jaw is pushed shut and the strips go back on
    under = dict(at=(3.4, 25.8, -7.4), bend=(1, -0.7, 0.2), hand=(180, 0, -10))
    p = play(t, dict(jaw=22.0, tear=(1, 1), part=1.0, eyes=ALL), *forth(0.02, under), (0.26, dict(jaw=0, head=(-3, 0, 0), eyes=(1, 1, 0, 0, 0, 0)), 0.14),
        (0.42, dict(arm_l=LIP, tear=(1, 0)), 0.16), (0.58, dict(arm_l={**LIP, "at": (3.2, 29.6, -7.8)}, tear=(0, 0), head=(9, 8, 6), part=0.0), 0.2),
             *back(0.8), (0.86, dict(head=(5, 0, 0), eyes=SHUT), 0.3, smooth))
    return doll(p, breeze(t, 1.2))


# ================================================================ clips: and then she is there

LOW, LOWWAY = dict(at=(7.6, 17.4, -3.0), bend=(1, 0, 0.7), hand=(8, 0, 6)), (16, -6, 0)  # the shears low at her side, ready
CLAW = dict(at=(8, 21, -7.5), bend=(1, -0.3, 0.5), hand=(62, 0, 0))
FIGHT = dict(hips=(0, -0.9, 0), lean=(8, 0, 0), chest=(5, 0, 0), head=(-8, 0, 13), eyes=ALL, arm_l=CLAW, arm_r=LOW, way=LOWWAY, open=3.0, leg_l=shoe(2.4, 2.8),
    leg_r=shoe(2.6, -3.2, 0, -14), hand_l=(-8, 7))


def reveal(t):  # 1.7 s: the head falls, cracks to the side at 0.3, and at 0.55 she screams
    wide_r, wide_l = dict(at=(13.4, 25.5, -2), bend=(1, 0.3, 0.4), hand=(20, 25, 40)), dict(at=(13.6, 27, -3.5), bend=(1, 0.4, 0.4), hand=(50, 35, 40))
    p = play(t, dict(head=(6, 0, 36), lean=(6, 0, 0), chest=(6, 0, -2), eyes=(1, 0.7, 0, 0, 0, 0)), (0.02, dict(head=(34, 0, 0), eyes=(0, 0, 0, 0, 0, 0), part=-0.5), 0.2),
        (0.28, dict(head=(22, 0, -58)), 0.16), (0.3, dict(eyes=(1, 0, 0, 0, 0, 0))), (0.34, dict(arm_r=OUT, arm_l=OUT, way=(60, 0, -30)), 0.14, straight),
             (0.5, dict(head=(-34, 0, -14), chest=(-12, 0, 0), lean=(-4, 0, 0), hips=(0, -1.4, 1), jaw=44, eyes=ALL, part=1.6, arm_r=wide_r, arm_l=wide_l, way=(20, 40, 0), open=24,
                 hand_l=(-22, 12), leg_l=shoe(3, 2.5), leg_r=shoe(3, -2.5, 0, -10)), 0.24),
             (1.38, {**FIGHT, "jaw": 0, "part": 0.0}, 0.3))
    loud = float(track(t, (0.52, 0), (0.6, 1), (1.36, 1), (1.42, 0)))
    shake = loud * wave(t, 0.1)
    return doll(p, {"jaw": {"rotation": (2.5 * shake, 0, 0)}, "head": {"rotation": (1.5 * shake, 0, 1.2 * loud * wave(t, 0.13))}, "chest": {"rotation": (0, 0, 0.8 * shake)},
        "air": {"wind": (60 * loud * wave(t, 0.23), 45 * loud, 95 * loud)}},
                {f"{n}1": {"rotation": (0, 0, a * loud)} for n, a in (("hs_l", -34), ("hs_r", 24), ("hb_l", -20), ("hb_r", 30), ("cs_l", -14), ("cs_r", 14))})


def rage(t):  # 1.6 s, laid over everything while she is furious: the mouth stays open, every eye too, and the head twitches
    twitch = float(track(t, (0, 0), (0.3, 0), (0.34, 1), (0.5, 1), (0.54, -0.7), (0.9, -0.7), (0.94, 0.5), (1.2, 0.5), (1.24, 0), (1.6, 0)))
    body = {"jaw": {"rotation": (13 + 4 * wave(t, 0.4) + 1.5 * wave(t, 0.1), 0, 0), "position": (0, -0.4, 0)}, "head": {"rotation": (0, 0, 7 * twitch)}, "neck": {"rotation": (0, 0, -3 * twitch)}}
    for i, name in enumerate(("hs_l", "hs_r", "hb_l", "hb_m", "hb_r")):
        for k in range(1, len(HAIR[name][4]) + 1):
            body[f"{name}{k}"] = {"rotation": (4 * wave(t, 0.4, 0.13 * k + 0.2 * i), 0, 3 * wave(t, 0.8, 0.15 * k + 0.3 * i))}
    return {**body, **{f"eye{i + 1}": {"scale": (1.06, 1.18, 1)} for i in range(len(EYES))}}, {}


def ready(t):  # 4 s: nothing moves but the shears. Then the head is on the other side
    p = play(t, FIGHT, (0.5, dict(open=16)), (0.72, dict(open=0), 0.08), (0.84, dict(open=16), 0.12), (1.0, dict(open=0), 0.08), (1.1, dict(open=3)), (1.9, dict(head=(-6, 10, -18))),
        (2.0, dict(arm_l={**CLAW, "at": (8.4, 24, -6.5)}, hand_l=(-16, 12))), (2.9, dict(open=20)), (3.1, dict(open=3), 0.1),
             (3.4, dict(head=FIGHT["head"], arm_l=CLAW, hand_l=(-8, 7)), 0.3))
    return doll(p, breeze(t, 4))


def run(t):  # one cycle, by distance: the legs are in a hurry, the head floats, and the arms hang on somebody else's strings
    legs = {}
    for name, off in (("leg_l", 0.0), ("leg_r", 0.5)):
        u = (t + off) % 1
        ahead, up = step(u, RUN, 4.6, 0.36)
        legs[name] = shoe(1.1, ahead, up, float(track(u, (0, 6), (0.08, 0), (0.24, 0), (0.36, -40), (0.7, -22), (1, 6))), 2)
    h = wave(t, 0.5, 0.1)
    jerk = float(track(t, (0, 0), (0.18, 1, fast), (0.4, 0.2), (0.6, 0.9, fast), (1, 0)))
    p = {**STAND, **legs, "hips": (0, -2.3 + 0.7 * h, 0), "lean": (20, 5 * wave(t, 1, 0.25), 0), "chest": (6, -9 * wave(t, 1, 0.25), 0), "head": (-26, 3 * wave(t, 1, 0.25), 9),
        "eyes": ALL, "part": 1.0,
         "arm_l": dict(at=(10.5 + 1.5 * wave(t, 0.5, 0.3), 25 + 6 * jerk, -8 + 2.5 * wave(t, 1, 0.1)), bend=(0.5, 1, 0.1), hand=(20 + 34 * wave(t, 0.5, 0.45), 10, 14 * wave(t, 1))),
         "arm_r": dict(at=(10.8 + 1.2 * wave(t, 1, 0.6), 21.5 + 3 * wave(t, 1, 0.8), 3.5 + 2.5 * wave(t, 0.5, 0.2)), bend=(0.5, 1, 0.35), hand=(-10 + 14 * wave(t, 0.5, 0.35), 8, 10)),
             "way": (42 + 16 * wave(t, 0.5, 0.4), 14 + 12 * wave(t, 1, 0.7), 0), "open": 6 + 6 * wave(t, 0.5, 0.1), "hand_l": (-14, 9)}
    return doll(p, {"neck": {"position": (0, -0.7 * h, 0)}, "air": {"wind": (0, 6, 46)}})


def bite(t, at):
    """The snip that shuts at time `at`. She does not lift the shears: they are there, wide open, tips a little down, so that
    whoever stands before her sees how far. Nothing moves. Then it has happened."""
    p = play(t, FIGHT, (0.0, dict(both=1.0, bolt=(0, 27.6, -9.5), way=(19, 0, 0), open=36, lean=(-3, 0, 0), chest=(0, 0, 0), hips=(0, -0.6, 1.2), head=(2, 0, -16)), 0.24),
        (at - 0.3, dict(open=42, way=(23, 0, 0), head=(0, 0, -27)), 0.14),
             (at - 0.1, dict(bolt=(0, 23.6, -17), way=(3, 0, 0), lean=(16, 0, 0), chest=(9, 0, 0), hips=(0, -2.2, -4), head=(-14, 0, -8), leg_l=shoe(2.2, 7.5),
                 leg_r=shoe(2.6, -5, 0, -30)), 0.2), (at - 0.05, dict(open=0), 0.05, late), (at + 0.12, dict(open=5), 0.06, straight), (at + 0.18, dict(open=0), 0.05, straight),
             (at + 0.3, dict(FIGHT, both=0.0), 0.3))
    return p


def snip(t):  # 1.3 s, shuts at 0.6 (tick 12)
    return doll(bite(t, 0.6), breeze(t, 1.3))


def behind(t):  # 1.5 s, shuts at 0.8 (tick 16): a dark line in the air, a paper doll, and she is there, already behind you
    p = bite(max(0, t - 0.06), 0.74)
    wide, thick = float(track(t, (0.03, 0.05), (0.13, 1.12, fast), (0.2, 1))), float(track(t, (0.13, 0.06), (0.2, 1.2, fast), (0.28, 1)))
    return doll(p, breeze(t, 1.5), flat=(wide, 1.05 - 0.05 * min(1, wide), thick) if t > 0.01 else (0, 0, 0))


def apart(t):  # 0.4 s: arms in, hair shut, and she folds: flat like paper, narrow like a strand, gone
    wide, thick = float(track(t, (0.2, 1), (0.34, 0.04, smooth))), float(track(t, (0.06, 1), (0.2, 0.05, smooth)))
    p = play(t, FIGHT, (0.0, dict(arm_l=dict(at=(1.5, 27, -4.6), bend=(1, -0.8, 0.2), hand=(120, -60, 0)), arm_r=dict(at=(1.5, 25.6, -5), bend=(1, -0.8, 0.2), hand=(120, -60, 0)),
        way=(-80, 0, 0), open=0, head=(16, 0, 0), eyes=(0, 0, 0, 0, 0, 0), part=-1.2, lean=(0, 0, 0), leg_l=shoe(1.2), leg_r=shoe(1.2), hips=(0, 0, 0)), 0.2))
    return doll(p, flat=(wide, 1 + 0.06 * (1 - wide), thick) if t < 0.36 else (0, 0, 0))


REACH = dict(at=(2.6, 25.2, -15.6), bend=(1, -0.5, 0.2), hand=(76, 0, 0))  # after them, and until they are back


def throw(t):  # 1.1 s, leaves her hand at 0.8
    far = dict(at=(2.6, 25, -16), bend=(1, -0.5, 0.2), hand=(76, 0, 0))
    point = dict(at=(2.4, 29.6, -15.6), bend=(1, -0.5, 0.3), hand=(88, 0, 0))
    p = play(t, FIGHT, (0.02, dict(arm_r=dict(at=(11.5, 33.5, 5), bend=(1, 0.1, 0.8), hand=(150, 20, 10)), way=(-120, 25, 0), open=24, arm_l=point, hand_l=(0, 0), chest=(-4, -30, 0),
        lean=(-3, -8, 0), head=(0, 34, -12))), (0.3, dict(open=0), 0.08), (0.42, dict(open=26), 0.14),
             (0.7, dict(arm_r=far, way=(6, 0, 0), chest=(9, 34, 0), lean=(16, 6, 0), hips=(0, -1.8, -2.5), head=(-14, -34, 6),
                 arm_l=dict(at=(10.5, 20, 5), bend=(1, 0, 0.6), hand=(10, 0, 30)), leg_l=shoe(2.4, 6), leg_r=shoe(2.6, -5, 0, -34)), 0.24), (0.78, dict(hand_r=(-26, 9)), 0.12))
    body, limbs = doll(p, breeze(t, 1.1))
    body["shears"]["scale"] = (0.0 if t > 0.79 else 1.0,) * 3
    return body, limbs


def empty(t):  # 1.6 s: an open hand, and patience. The fingers beckon one by one
    p = play(t, dict(FIGHT, arm_r=REACH, chest=(6, 26, 0), lean=(13, 4, 0), hips=(0, -1.6, -2), head=(-12, -26, 14), arm_l=dict(at=(10.5, 20, 5), bend=(1, 0, 0.6), hand=(10, 0, 30)),
        leg_l=shoe(2.4, 6), leg_r=shoe(2.6, -5, 0, -34), hand_r=(-20, 9)),
             (0.7, dict(head=(-12, -26, -8))), (1.3, dict(head=(-12, -26, 14)), 0.25))
    beckon = {f"finger_r{i + 1}": {"rotation": (0, 0, -52 * float(track(t, (0.2 + 0.14 * i, 0), (0.3 + 0.14 * i, 1, fast), (0.55 + 0.14 * i, 0))))} for i in range(3)}
    body, limbs = doll(p, beckon, breeze(t, 1.6))
    body["shears"]["scale"] = (0, 0, 0)
    return body, limbs


def catch(t):  # 0.5 s: they slap back into her palm and take the whole arm with them
    p = play(t, dict(FIGHT, arm_r=REACH, way=(6, 0, 0), chest=(6, 26, 0), lean=(13, 4, 0), hips=(0, -1.6, -2), head=(-12, -26, 0),
        arm_l=dict(at=(10.5, 20, 5), bend=(1, 0, 0.6), hand=(10, 0, 30)), leg_l=shoe(2.4, 6), leg_r=shoe(2.6, -5, 0, -34)),
             (0.0, dict(arm_r=dict(at=(10.5, 31, 2), bend=(1, 0, 0.6), hand=(120, 20, 10)), way=(-70, 30, 0), chest=(-6, -20, 0), lean=(-6, -6, 0), head=(0, 26, 10), open=14), 0.2),
                 (0.2, FIGHT, 0.28))
    return doll(p, breeze(t, 0.5))


CUT = 0.8  # seconds from one line cut to the next; the script warns for the same time


def cuts(t):  # 2.8 s: three bites at the air, at 0.8, 1.6 and 2.4. Each one hangs still over its line before it falls
    moves = []
    for n, (yaw, roll) in enumerate(((22, 34), (-22, -34), (0, 0))):
        a = n * CUT
        moves += [(a + 0.02, dict(both=1.0, bolt=(-0.12 * yaw, 37 - 0.08 * abs(roll), -8.5), way=(-46, yaw * 0.6, roll), open=30, lean=(-7, 0, 0), chest=(-6, yaw * 0.7, -0.2 * roll),
            hips=(0, -1, 1.6), head=(6, yaw * 0.2, -0.6 * roll), leg_l=shoe(3, 2.6), leg_r=shoe(3, -2.6, 0, -8))), (a + 0.4, dict(open=42), 0.16),
                  (a + CUT - 0.12, dict(bolt=(-0.12 * yaw, 22.5, -15), way=(16, yaw * 0.6, 0), lean=(20, 0, 0), chest=(14, yaw * 0.6, 0), hips=(0, -3, -2.5), head=(-16, 0, 0.3 * roll),
                      leg_l=shoe(3, 6), leg_r=shoe(3, -4.5, 0, -30)), 0.24), (a + CUT - 0.06, dict(open=0), 0.06, late)]
    return doll(play(t, FIGHT, *moves), breeze(t, 2.8))


def spent(t):  # 2 s: the opening. Somebody let go of the strings: she hangs over her shears, is pulled up a little, and falls back
    p = play(t, dict(hips=(0, -2.6, 1.5), lean=(38, 0, 0), chest=(26, 0, 4), head=(24, 0, 10), eyes=(0.5, 0.35, 0.2, 0.4, 0, 0.3),
        arm_r=dict(at=(5.4, 13.4, -13), bend=(1, 0.2, 0.2), hand=(18, 0, 0)), way=(48, 0, 0), arm_l=dict(at=(4.6, 8.6, -11.5), bend=(1, 0.2, 0.5), hand=(0, 0, 0)),
        leg_l=shoe(3, 2.6, 0, 0, -12), leg_r=shoe(3, -2, 0, -10, -12)),
             (0.5, dict(head=(8, 0, -4), chest=(20, 0, 0)), 0.12), (0.68, dict(head=(-2, 0, 6), chest=(16, 0, -3)), 0.12), (0.95, dict(head=(24, 0, 10), chest=(26, 0, 4)), 0.4, late),
                 (1.5, dict(head=(16, 0, -8)), 0.1), (1.62, dict(head=(24, 0, 10)), 0.3, late))
    return doll(p, breeze(t, 2, 0.6))


def stagger(t):  # 1.5 s: the flash. She folds backwards like a hinge, the shears lie on the ground, and her hands do not believe it
    p = play(t, FIGHT, (0.0, dict(lean=(-22, 0, 0), chest=(-20, 14, 0), head=(-26, -14, 20), hips=(0, -1.6, 2.6), arm_r=dict(at=(13, 28, 2), bend=(1, -0.2, 0.4), hand=(60, 30, 40)),
        arm_l=dict(at=(12.5, 31, -1), bend=(1, -0.2, 0.4), hand=(90, 30, 30)), hand_r=(-28, 12), hand_l=(-24, 12), eyes=(0.2, 1.2, 0, 1.2, 0.3, 0)), 0.22),
             (0.42, dict(lean=(6, 0, 0), chest=(8, 0, 0), head=(24, 0, 0), hips=(0, -1, 0), arm_r=dict(at=(3.4, 24.5, -11), bend=(1, -0.6, 0.3), hand=(100, -20, 0)),
                 arm_l=dict(at=(3.4, 24.5, -11), bend=(1, -0.6, 0.3), hand=(100, -20, 0)), eyes=ALL, wild=1.2)), (0.6, dict(head=(20, 18, -14))),
             (0.74, dict(lean=(46, 0, 0), chest=(30, 0, 0), head=(-10, 0, 0), hips=(0, -7.6, -1), arm_r=dict(at=(5.6, 6.4, -11.5), bend=(1, 0.2, 0.3), hand=(12, 0, 0)),
                 arm_l=dict(at=(7.5, 12, -6), bend=(1, 0.2, 0.5), hand=(20, 0, 10)), wild=0.0), 0.3), (1.02, dict(hand_r=(0, 0)), 0.1), (1.16, FIGHT, 0.32))
    body, limbs = doll(p, breeze(t, 1.5))
    lie, turned = np.array((-5.6, 0.7, -11)), (0, -186, 0)
    if 0 < t < 1.1:
        fly, bounce = float(track(t, (0, 0), (0.34, 1, straight))), float(track(t, (0.34, 0), (0.62, 2, straight)))
        at = np.array((-9.4, 17, -5.2)) * (1 - fly) + lie * fly + (-3 * math.sin(math.pi * fly),
            13 * math.sin(math.pi * fly) * (1 - 0.4 * fly) + 2.4 * abs(math.sin(math.pi * bounce)) * (1 if bounce < 1 else 0.4), 0)
        lay("shears", body, limbs, at, (16 + 344 * fly, -6 - 180 * fly - 24 * float(track(t, (0.34, 0), (0.7, 1, fast))) + 24 * float(track(t, (0.9, 0), (1.1, 1))), 0))
        body["half"] = {"rotation": (0, 6 + 18 * fly, 0)}
    elif t < 1.4:
        body["shears"], body["half"] = {}, {"rotation": (0, 24 * (1 - float(track(t, (1.1, 0), (1.4, 1)))), 0)}
        q, w, e = limbs["arm_r"]["hand"]
        body["shears"] = {"rotation": near("shears", turn((-q, w, -e)).T @ between(turn(turned), turn(LOWWAY), float(track(t, (1.1, 0), (1.4, 1)))))}
    return body, limbs


def fade(t):  # 0.9 s: a small bow, and she folds away. She was only ever a story
    p = play(t, {}, (0.0, dict(lean=(9, 0, 0), chest=(8, 0, 0), head=(18, 0, 0), eyes=(0, 0, 0, 0, 0, 0), part=-1.0), 0.35, smooth))
    wide, thick = float(track(t, (0.5, 1), (0.84, 0.03, smooth))), float(track(t, (0.3, 1), (0.54, 0.05, smooth)))
    return doll(p, breeze(t, 0.9), flat=(wide, 1 + 0.05 * (1 - wide), thick) if t < 0.86 else (0, 0, 0))


def hurt(t):  # 0.3 s, laid over everything: the hinge gives, every eye is pressed shut
    u = float(track(t, (0, 0), (0.05, 1, fast), (0.12, 0.8), (0.3, 0)))
    return {"body": {"position": (0, 0, 0.8 * u)}, "chest": {"rotation": (-13 * u, 9 * u, 0)}, "head": {"rotation": (12 * u, -14 * u, 16 * u)}, "jaw": {"rotation": (7 * u, 0, 0)},
        **{f"eye{i + 1}": {"scale": (1, 1 - 0.85 * u, 1)} for i in range(len(EYES))},
            **{f"{n}1": {"rotation": (-14 * u, 0, a * u)} for n, a in (("hs_l", -16), ("hs_r", 16), ("hb_l", -8), ("hb_r", 8))}}, {}


def die(t):  # 1 s: the strings are cut one after the other, coat and hair sink into a heap, and the shears fall last
    p = play(t, dict(FIGHT, jaw=0), (0.0, dict(lean=(-8, 0, 0), chest=(-10, 0, 0), head=(-26, 0, 14), hips=(0, 0, 0), leg_l=shoe(1.5, 1), leg_r=shoe(1.5, -1), jaw=20, eyes=ALL,
        arm_l=dict(at=(11, 27, -3), bend=(1, 0.4, 0.4), hand=(40, 20, 20)), arm_r=dict(at=(10, 24, -5), bend=(1, 0.2, 0.4), hand=(20, 10, 10)), way=(20, 0, 0), open=6), 0.2),
             (0.2, dict(arm_l=dict(at=(8, 16, -1), bend=(1, 0, 0.6), hand=(0, 0, 0)), head=(26, 0, -24), eyes=(0.4, 0.2, 0, 0.3, 0, 0)), 0.22),
                 (0.3, dict(arm_r=dict(at=(7.5, 14, -2), bend=(1, 0, 0.6), hand=(0, 0, 0))), 0.2))
    fall = float(track(t, (0.32, 0), (0.7, 1, late)))
    thud = float(track(t, (0.7, 0), (0.76, 1, fast), (0.9, 0)))
    gone = 1 - float(track(t, (0.4, 0), (0.68, 1)))
    for side in "lr":
        p[f"arm_{side}"] = mix(p[f"arm_{side}"], dict(at=(11.5, 2.2, 3 if side == "l" else -5), bend=(1, 0.6, 0.3), hand=(70, 40, 0)), fall)
        p[f"leg_{side}"] = mix(p[f"leg_{side}"], shoe(3, 2 if side == "l" else -2, 0, 0, -30), fall)
    body, limbs = doll(p, {"body": {"position": (0, -17.6 * fall - 0.8 * thud, 0), "rotation": (10 * fall, 14 * fall, 0)},
        "chest": {"position": (0, -2.6 * fall, 0), "rotation": (22 * fall, 10 * fall, 9 * fall), "scale": (1 + 0.18 * fall, 1 - 0.5 * fall, 1 + 0.25 * fall)},
                           "neck": {"position": (0, -3.4 * fall, 0), "rotation": (24 * fall, 0, -20 * fall), "scale": (1, 1 - 0.5 * fall, 1)}, "head": {"scale": (1, 1 - 0.45 * fall, 1)}},
                       {f"{n}1": {"rotation": tuple(np.array(r) * fall)} for n,
                           r in {"cf_l": (-62, 0, 0), "cf_r": (-62, 0, 0), "cb_l": (62, 0, 0), "cb_r": (62, 0, 0), "cs_l": (0, 0, -62), "cs_r": (0, 0, 62), "hs_l": (0, 0, -40),
                           "hs_r": (0, 0, 40), "hb_l": (30, 0, -30), "hb_m": (34, 0, 0), "hb_r": (30, 0, 30)}.items()})
    for side in "lr":
        body[f"leg_{side}1"], body[f"hand_{side}"] = {"scale": (gone,) * 3}, {}
    drop, bounce = float(track(t, (0.56, 0), (0.84, 1, late))), float(track(t, (0.84, 0), (0.98, 1, straight)))
    if t > 0.3:  # they stay in the air for a moment, where her hand was
        lay("shears", body, limbs, np.array((-8.6, 13.4, -5.0)) * (1 - drop) + np.array((-10, 0.7, -7.5)) * drop + (0, 1.6 * math.sin(math.pi * bounce), 0),
            (62 * (1 - drop), 40 * drop + 16 * bounce, 0))
        body["half"] = {"rotation": (0, 12 + 18 * drop, 0)}
    return body, limbs


BARE = dict(tear=(1, 1), part=1.0, jaw=22.0, eyes=(1, 1, 1, 1, 1, 1), head=(0, 0, 0))


def bare(t):  # laid over everything while the strips are off: they hang from her cheeks and move a little
    body = {n: d for n, d in strike({**STAND, **BARE})[0].items() if n in ("jaw", "mask", "mask_l", "mask_r", "wrap_nose", "wrap_chin", "hs_l1", "hs_r1", "ht_l1", "ht_r1", "f4")}
    return add(body, {"mask_l": {"rotation": (5 * wave(t, 2), 0, 5 * wave(t, 2, 0.2))}, "mask_r": {"rotation": (5 * wave(t, 2, 0.4), 0, 5 * wave(t, 2, 0.6))}}), {}

# ================================================================ files

CLIPS = {  # name: (pose, seconds, frames per second, loop, frames per second for what hangs on her)
    "idle": (idle, 8, 20, True, 10), "trim": (trim, 5.6, 20, HOLD, 10), "ask": (ask, 9.2, 20, HOLD, 10), "unmask": (unmask, 1.5, 30, HOLD, 15), "grin": (grin, 4, 20, True, 10),
        "confused": (confused, 3, 20, True, 10),
    "sweet": (sweet, 2.4, 20, HOLD, 10), "fix": (fix, 1.2, 20, HOLD, 10), "reveal": (reveal, 1.7, 30, HOLD, 15), "ready": (ready, 4, 20, True, 10), "snip": (snip, 1.3, 30, HOLD, 15),
        "behind": (behind, 1.5, 30, HOLD, 15),
    "apart": (apart, 0.4, 30, HOLD, 15), "throw": (throw, 1.1, 30, HOLD, 15), "empty": (empty, 1.6, 20, True, 10), "catch": (catch, 0.5, 30, HOLD, 15),
        "cuts": (cuts, 2.8, 30, HOLD, 15), "spent": (spent, 2, 20, True, 10),
    "stagger": (stagger, 1.5, 30, HOLD, 15), "fade": (fade, 0.9, 20, HOLD, 10), "die": (die, 1, 30, HOLD, 15),
}
LAID = {"alive": (alive, 12, 20, True), "rage": (rage, 1.6, 20, True), "hurt": (hurt, 0.3, 30, False), "bare": (bare, 2, 10, True)}  # these are added to the others
PACE = {"walk": (walk, 1, 24, True, WALK / 27, 12), "run": (run, 1, 24, True, RUN / 80, 12)}  # by distance: the hair needs to know how fast she really goes
LOOK = {  # head and neck turn after the player; the numbers come from the client entity
    "loop": True,
    "bones": {
        "chest": {"rotation": ["variable.nod * 0.15", "variable.turn * 0.15", 0]}, "neck": {"rotation": ["variable.nod * 0.25", "variable.turn * 0.25", 0]},
            "head": {"rotation": ["variable.nod * 0.6", "variable.turn * 0.6", 0]},
        **{f"{n}1": {"rotation": ["variable.nod * -0.8", 0, 0]} for n in ("hs_l", "hs_r", "ht_l", "ht_r", "hb_l", "hb_m", "hb_r")},
        **{f"iris{i}": {"position": ["variable.glance", 0, 0]} for i in (1, 2)},
    },
}


FALLS = {"trim": {"3.36": {"effect": "hairs", "locator": "lock"}}}  # what the clip itself lets go of; the script does the rest


def clip(name):
    LAST.clear()
    if name in CLIPS:
        pose, long, fps, loop, hang = CLIPS[name]
        done = bake(pose, long, fps, loop, hang=hang)
        return {**done, "particle_effects": FALLS[name]} if name in FALLS else done
    if name in PACE:
        pose, long, fps, loop, pace, hang = PACE[name]
        return {**bake(pose, long, fps, loop, pace, hang), "anim_time_update": "variable.walk"}
    return LOOK if name == "look" else rig.bake(*LAID[name])


ORDER = ("alive", "idle", "trim", "walk", "ask", "unmask", "grin", "confused", "sweet", "fix", "reveal", "rage", "ready", "run", "snip", "behind", "apart", "throw", "empty", "catch",
    "cuts", "spent", "stagger", "fade", "hurt", "die", "bare", "look")


K.save({name: clip(name) for name in ORDER})

# ================================================================ the shears in flight

S = Creature("slit_woman_shears", sheet=(64, 64), bounds=(4, 2, (0, 0.5, 0)))
S.bone("root", None, (0, 0, 0))
S.bone("spin", "root", (0, 2, 0))
shears(S, "spin", (-2, 2, 6))


def fly(t):  # 0.3 s a turn: a flat, shrieking wheel that snaps at the air, as high as the hand that threw it
    return {"spin": {"rotation": (8 * wave(t, 0.3), 360 * t / 0.3, 0), "position": (0, 5 + 0.4 * wave(t, 0.3, 0.2), 0)}, "half": {"rotation": (0, 36 + 22 * wave(t, 0.15), 0)}}, {}


def stuck(t):  # 0.6 s: tips in the ground, still ringing
    ring = math.exp(-5 * t) * math.cos(2 * math.pi * t / 0.09)
    return {"spin": {"rotation": (56 + 7 * ring, 0, 5 * ring), "position": (0, 7.4, 0)}, "half": {"rotation": (0, 12 + 7 * ring, 0)}}, {}


still = S.rig()
S.save({"fly": still.bake(fly, 0.3, 20, True), "stuck": still.bake(stuck, 0.6, 40, HOLD)})
print(f"walk {WALK / 16:g} blocks a cycle, run {RUN / 16:g}")

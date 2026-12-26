#!/usr/bin/env python3
"""The Flyhead: a head with wings, one eye too big, and something acid in its throat.

Face, colours and size are those of the first version, pixel by pixel. What was added sits around them: lids that blink one after the other,
the ring of the iris, a wet lip that drips, stubble, jointed legs that rub, feelers, a third pair of wings, and the blur of the wing beat
(sparse after-images of each wing, because partial alpha is glow here and never transparency).

Everything hangs under `ground`, which stands at 0 0 0: only so can the clip `die` be turned back against the game, which tips every body over.
One model gives three individuals: the clip `self` always plays and makes them differ by variable.kind (see the client entity).
The clips are written in Molang by hand, because all of them hang on variable.t: no two Flyheads ever move in step.
Times the scripts are built around: `spit` lets go at 0.7 s (ACID.windup), `poise` tips forward at 0.6 s (FLYHEAD.dive.windup),
`dizzy` lies until 0.9 s and is up again at 1.1 s (FLYHEAD.dive.dizzy).

Run:  python3 dev/tools/make_flyhead.py
"""
import math

import numpy as np

from creature_kit import HOLD, Creature
from make_entity_textures import COLOURS, angle, ramp

INK = {**COLOURS, ".": (0, 0, 0, 0), "z": (0x92, 0x79, 0x8C, 255), "Y": (0xA9, 0xA7, 0x92, 255)}  # z: wet skin, Y: a vein that catches the light


def px(rows):
    rows = rows.split() if isinstance(rows, str) else rows
    return np.array([[INK[c] for c in r] for r in rows], np.uint8)


def turned(rows):
    return px(rows)[:, ::-1]


def sheet(rows, right=False):
    """Both sides of a thin sheet. The rows run from the root (left) to the tip (right); on the right side of the body it is mirrored."""
    return dict(north=turned(rows), south=px(rows)) if right else dict(north=px(rows), south=turned(rows))


def rule(origin, size, letter):
    """Six faces by a rule: letter(x, y, z) is asked for every pixel in model space, so patterns run on across the edges."""
    (x, y, z), (w, h, d) = origin, size
    wall = lambda at, n: px(["".join(letter(*at(i, y + h - j - 0.5)) for i in range(n)) for j in range(h)])
    flat = lambda at: px(["".join(letter(*at(i, j)) for i in range(w)) for j in range(d)])
    return dict(
        north=wall(lambda i, v: (x + i + 0.5, v, z), w), south=wall(lambda i, v: (x + w - i - 0.5, v, z + d), w),
        east=wall(lambda i, v: (x, v, z + d - i - 0.5), d), west=wall(lambda i, v: (x + w, v, z + i + 0.5), d),
        up=flat(lambda i, j: (x + i + 0.5, y + h, z + d - j - 0.5)), down=flat(lambda i, j: (x + i + 0.5, y, z + j + 0.5)))


# ================================================================ the model

K = Creature("flyhead", sheet=(64, 64), bounds=(3, 2.5, (0, 0.6, 0)))
K.bone("ground", None, (0, 0, 0))
K.bone("root", "ground", (0, 8, 0))

SIDE = "223344433 233444433 233443332 223343322 122333221 11223221b a1122bbbb aabbbbbba"  # the last column touches the face
body = K.bone("body", "root", (0, 9, 0))
body.cube((-5, 5, -4), (10, 8, 9), east=px(SIDE), west=turned(SIDE),
          north=px("3344554433 2210330011 1000230000 1000340000 1100341000 2211331001 bTmTnmTntb amumtmmuma"),  # dark sockets, a snout, ragged teeth
          south=px("1233443321 2333443332 2233333322 1222332221 1122222211 a1112211ba aabbbbbbaa aaabbbbaaa"),
          up=px("2334444332 2344554432 3344554433 3445545443 3344554433 2334454332 2333443332 1233443321 1223333221"),
          down=px("abnmmmmnba abbnnnnbba abbbccbbba bbccccccbb bbccddccbb bbccddccbb abbccccbba aabbccbbaa aaabbbbaaa"))
body.cube((-3.5, 13, -2.5), (7, 2, 6), up=px("3345543 3455554 4455544 3455543 3344543 2334432"), east=px("344455 233444"), west=px("554443 444332"),
          north=px("4555554 3455543"), south=px("3445443 2334332"))
body.cube((-3, 15, 1.4), (6, 1, 0), **sheet("2..1.3"))  # stubble on the crown, two sheets across each other
body.cube((1.6, 15, -1.6), (0, 1, 4), east=px("3.12"), west=turned("3.12"))
K.bone("gap", "body", (-1.5, 6.5, -4)).cube((-2, 6, -4.06), (1, 1, 0), north=px("m"))  # one of them has lost a tooth

# ---- eyes: a hot spot high and off centre; the iris is a broken ring that stays open where the light falls in
eye = K.bone("eye_big", "body", (3.5, 10.5, -3.5), (0, -6, -6))
eye.cube((0.5, 7.5, -6.5), (6, 6, 3), north=px("reEEer eGGgEe EGgEgE eEgEge eeEgEr rreerr"), south=px(["rrrrrr"] * 6), east=px("reE eEg eeE reE ree rrr"),
         west=px("Eer gEe Eee Eer eer rrr"), up=px("reeeer eEEEEe eEgEge"), down=px("rrrrrr reeeer rrerrr"))
K.bone("iris_big", "eye_big", (3.5, 10.5, -6.5)).cube((1.5, 8.5, -6.58), (4, 4, 0), north=px("..e. ...e e..e .ee."))
K.bone("pupil_big", "eye_big", (3.5, 10.5, -6.5)).cube((2.5, 9.5, -7), (2, 2, 1), north=px("qp pp"), south=px("pp pp"), east=px("p p"), west=px("p p"), up=px("pp"), down=px("pp"))
K.bone("lid_big", "eye_big", (3.5, 13.5, -5)).cube((0.5, 10.5, -6.5), (6, 3, 3), north=px("233332 344443 cddcdd"), east=px("233 232 bcb"), west=px("332 232 bcb"), south=px(["111111"] * 3), up=px("222222 233332 234432"))
K.bone("lid_big_low", "eye_big", (3.5, 7.5, -5)).cube((0.5, 7.5, -6.5), (6, 3, 3), north=px("dcddcd 122221 112111"), east=px("bcc 122 111"), west=px("ccb 221 111"), south=px(["111111"] * 3), down=px(["111111"] * 3))
eye = K.bone("eye_small", "body", (-3.5, 10.5, -3.5), (0, 8, 10))
eye.cube((-5.7, 8, -5.5), (4, 4, 2), north=px("EGge gGgE EgEe reer"), south=px(["rrrr"] * 4), east=px("rE eg eE re"), west=px("Er Ee ee rr"), up=px("reer eEge"), down=px("rrrr reer"))
K.bone("iris_small", "eye_small", (-3.7, 10, -5.5)).cube((-5.2, 8.5, -5.58), (3, 3, 0), north=px("... ..e .e."))
K.bone("pupil_small", "eye_small", (-3.7, 10, -5.5)).cube((-4.2, 9.5, -6), (1, 1, 1), all=px("p"))
K.bone("lid_small", "eye_small", (-3.7, 12, -4.5)).cube((-5.7, 10, -5.5), (4, 2, 2), north=px("2332 cddc"), east=px("23 bc"), west=px("32 cb"), south=px("1111 1111"), up=px("2222 2332"))
K.bone("lid_small_low", "eye_small", (-3.7, 8, -4.5)).cube((-5.7, 8, -5.5), (4, 2, 2), north=px("cddc 1221"), east=px("bc 12"), west=px("cb 21"), south=px("1111 1111"), down=px("1111 1111"))

# ---- the mouth: inside it is wet, with a rim of crooked teeth
jaw = K.bone("jaw", "body", (0, 5.5, 0), (10, 0, 4))
jaw.cube((-3, 3, -4.6), (6, 2, 5), up=px("unmmmu mnnnnm mnnnnm unnnnt tmtTmt"), down=px("abbbba bbccbb bccccb bbccbb abbbba"), north=px("t2T3t2 bbccbb"),
         south=px("112211 abbbba"), east=px("1223u abbbb"), west=px("u3221 bbbba"))
jaw.cube((-2.5, 3, -5), (5, 1, 1), north=px("bcczb"), up=px("bcccb"), down=px("bbbbb"), east=px("b"), west=px("b"))  # the lower lip, wet
K.bone("fang", "jaw", (1.5, 5, -4.4)).cube((1, 5, -4.8), (1, 1, 1), north=px("T"), east=px("t"), west=px("t"), south=px("u"), up=px("T"))  # one has a tooth too many
K.bone("drip", "jaw", (1, 4.5, -4)).cube((0.5, 3.5, -4.5), (1, 1, 1), all=px("g"), down=px("G"))


def skin(x, y, z):
    """The throat sac is a ball of three boxes, hidden in the head until it spits. The skin is stretched so thin that the acid shines through,
    most where it hangs lowest; dark veins run down from the throat."""
    down = angle((x, y - 9.2, z + 0.5), (0.3, -0.9, -0.35))
    vein = (math.degrees(math.atan2(x, z + 0.5)) + down * 0.5) % 72 < 17 and down > 26
    return ramp("GgEer211", down / 150 + (0.16 if vein else 0) + (0.07 if (int(x + 9) + int(y) * 2 + int(z + 9)) % 3 == 0 else 0))


sac = K.bone("sac", "body", (0, 11, -0.5))
for box in (((-3, 7.2, -2.5), (6, 4, 4)), ((-2, 6.2, -2.5), (4, 6, 4)), ((-2, 7.2, -3.5), (4, 4, 6))):
    sac.cube(*box, **rule(*box, skin))
GOB = ((-2, 6, -3.8), (4, 3, 4))  # what glows between the teeth before it leaves
K.bone("gob", "body", (0, 7.5, -1.8)).cube(*GOB, **rule(*GOB, lambda x, y, z: ramp("GgEe", angle((x, y - 7.5, z + 1.8), (-0.3, 0.5, -1)) / 160)))
K.bone("bulge", "body", (0, 6.4, 1)).cube((-2, 5.4, -1), (4, 2, 4), side=px("bccb brec"), down=px("bccb crec ceEc brrb"))  # a gulp on its way up the throat

# ---- the back: banded like a fly, mauve between the plates
BAND = "1b2d3 1b2c3 1a2c2 0a1b2 aaabb"
K.bone("abdomen", "body", (0, 9, 4.5), (-24, 0, 0)).cube((-2.5, 5.5, 4), (5, 5, 5), up=px("23432 cdddc 23432 bcdcb 12321"), down=px("abbba bcccb abbba bcccb aabaa"),
                                                       east=px(BAND), west=turned(BAND), south=px("12321 2ddd2 1dcd1 1bcb1 abbba"))
K.bone("feeler_l", "body", (1.7, 14.6, -2.2), (34, 24, 24)).cube((1.2, 14.6, -2.2), (1, 3, 0), **sheet("4 2 1"))
K.bone("feeler_r", "body", (-1.7, 14.6, -2.2), (28, -24, -30)).cube((-2.2, 14.6, -2.2), (1, 3, 0), **sheet("4 2 1"))

# ---- wings: root on the left, tip on the right. The right one is torn
WING_L = "...vvYvvvv.. .vvWYWvvWYv. vvwWwvvwwWYv vwvvvwwvwwWv vvwwwvwwvwwv .vxwwwvw.vv. ..vv.xvv.v.."
WING_R = "...vvYvvv... .vvWYWvvWv.. vvwWwvvwwYv. vwvvvwwvwwWv vvwwwv.wvwwv .vxwv...wvv. ..vv.....v.."
HIND_L, HIND_R, REAR = ".vvYvvv. vwWwvwWv vvvwwvwv .vvxv.v.", ".vvYvv.. vwWwvwv. vvvwwvwv .vv.vvv.", ".vvv. vwYwv .v.v."


def after(rows):
    """What the eye keeps of a wing that has already moved on: every other texel of it, which reads as see-through."""
    return ["".join("x" if c != "." and (x + y) % 2 == 0 else "." for x, c in enumerate(r)) for y, r in enumerate(rows.split())]


for side, s, front, hind in (("l", 1, WING_L, HIND_L), ("r", -1, WING_R, HIND_R)):
    lean, right = -24 if s > 0 else 30, s < 0
    at = lambda reach, y, z: (2.5 if s > 0 else -2.5 - reach, y, z)
    K.bone(f"wing_{side}", "body", (2.5 * s, 12.5, 2), (0, -24 * s, lean)).cube(at(12, 10, 2), (12, 7, 0), **sheet(front, right))
    K.bone(f"after_{side}", "body", (2.5 * s, 12.5, 2), (0, -24 * s, lean)).cube(at(12, 10, 2.02), (12, 7, 0), **sheet(after(front), right))
    K.bone(f"wing_{side}_hind", "body", (2.5 * s, 10.5, 3), (0, -34 * s, -4 if s > 0 else 8)).cube(at(8, 7.5, 3), (8, 4, 0), **sheet(hind, right))
    K.bone(f"wing_{side}_rear", "body", (2.2 * s, 8.6, 4), (0, -40 * s, 26 * s)).cube((2.2 if s > 0 else -7.2, 7, 4), (5, 3, 0), **sheet(REAR, right))

# ---- legs: two pairs, hips at the top, kinked knees, hooked feet
for pair, z, tilt, hip, out, knee, hook in (("front", 0.5, -14, 2, 40, 66, 0.5), ("back", 3.5, -34, 1.2, 46, 30, -0.4)):
    K.bone(f"legs_{pair}", "body", (0, 5.5, z), (tilt, 0, 0))
    for side, s in (("l", 1), ("r", -1)):
        x = hip * s
        K.bone(f"leg_{pair[0]}{side}", f"legs_{pair}", (x, 5.5, z), (0, 0, -out * s)).cube((x - 0.5, 2.5, z - 0.5), (1, 3, 1), side=px("3 4 4"), down=px("2"))
        shin = K.bone(f"shin_{pair[0]}{side}", f"leg_{pair[0]}{side}", (x, 2.9, z), (0, 0, knee * s))
        shin.cube((x - 0.5, -0.1, z - 0.5), (1, 3, 1), side=px("4 3 2"), up=px("4"), down=px("1"))
        shin.cube((x - 0.5 - hook * s, -0.8, z - 0.9), (1, 1, 1), all=px("1"))


# ================================================================ clips

def loop(bones, length=None):
    return {"loop": True, **({"animation_length": length} if length else {}), "bones": bones}


def hold(length, bones):
    return {"loop": HOLD, "animation_length": length, "bones": bones}


def ease(*v):
    """A key that the motion flows through."""
    return {"post": list(v), "lerp_mode": "catmullrom"}


def shown(test):
    return {"scale": [f"{test} ? 1.0 : 0.0"] * 3}


def lid(v, way=1):
    """A lid lies a little proud of the eye, and is not there at all while the eye is open. `way` is 1 for the upper one, -1 for the lower."""
    return {"scale": [f"{v} > 0.03 ? 1.06 : 0.0", f"1.07 * {v}", f"{v} > 0.03 ? 1.16 : 0.0"], "position": [0, f"{0.14 * way} * {v}", 0]}


T = "variable.t"
S = lambda speed, size, lag=0: f"math.sin({T} * {speed}{f' - {lag}' if lag else ''}) * {float(size)}"
KIND = lambda which, size: {"scale": [f"variable.kind == {which}.0 ? {size} : 1.0"] * 3}

SELF = loop({  # who it is, how far its lids are down, and whether its wings are fast enough to blur; plays always, also while it dies
    "ground": {"scale": ["variable.size"] * 3}, "eye_big": KIND(2, 1.08), "eye_small": KIND(1, 1.2),
    "lid_big": lid("variable.lid_a"), "lid_big_low": lid("variable.lid_a", -1), "lid_small": lid("variable.lid_b"), "lid_small_low": lid("variable.lid_b", -1),
    "fang": shown("variable.kind == 1.0"), "gap": shown("variable.kind == 2.0"),
    "pupil_big": {"scale": [1, 1, "variable.lid_a > 0.6 ? 0.1 : 1.0"]}, "pupil_small": {"scale": [1, 1, "variable.lid_b > 0.6 ? 0.1 : 1.0"]},
    "after_l": shown("variable.flap > 0.4"), "after_r": shown("variable.flap > 0.4")})

DROP = f"math.mod({T}, 8.3)"  # every few seconds a drop swells on the lip and falls
TWITCH = lambda speed, lag: f"math.max(0.0, math.sin({T} * {speed}) - 0.84) * math.sin({T} * 3100 - {lag}) * 110.0"
HOVER = loop({
    "root": {"position": [S(97, .7), f"{S(170, .9)} + {S(410, .25)}", f"{S(71, .5)} + variable.fear * 1.5"],
             "rotation": ["variable.lean * 16.0 - variable.fear * 9.0", 0, f"{S(97, 5, 40)} + variable.side"]},
    "body": {"scale": ["1.0 - math.sin(variable.t * 170 + 80) * 0.025", "1.0 + math.sin(variable.t * 170 + 80) * 0.045", "1.0 - math.sin(variable.t * 170 + 80) * 0.025"]},
    "abdomen": {"rotation": [f"{S(170, 7, 70)} - variable.lean * 12.0 + variable.fear * 22.0", f"{S(97, 9, 90)} - variable.side * 0.6", 0]},
    "jaw": {"rotation": [f"3.0 + {S(170, 4, 50)} + math.max(0.0, math.sin(variable.t * 43) - 0.8) * math.sin(variable.t * 2400) * 45.0 + variable.heat * 7.0", 0, 0]},
    "legs_front": {"rotation": [f"{S(170, 9, 80)} - variable.lean * 22.0 - variable.fear * 24.0", 0, f"{S(97, 8, 110)} - variable.side * 0.5"]},
    "legs_back": {"rotation": [f"{S(170, 11, 125)} - variable.lean * 26.0 - variable.fear * 20.0", 0, f"{S(97, 10, 150)} - variable.side * 0.7"]},
    "leg_fl": {"rotation": [S(131, 7), 0, S(83, 6)]}, "leg_fr": {"rotation": [S(117, 7, 70), 0, S(91, 6, 40)]},
    "leg_bl": {"rotation": [S(103, 8, 30), 0, S(79, 6, 90)]}, "leg_br": {"rotation": [S(127, 8, 120), 0, S(87, 6, 10)]},
    "shin_fl": {"rotation": [0, 0, S(211, 9)]}, "shin_fr": {"rotation": [0, 0, S(193, 9, 60)]}, "shin_bl": {"rotation": [0, 0, S(181, 9, 20)]}, "shin_br": {"rotation": [0, 0, S(223, 9, 80)]},
    "feeler_l": {"rotation": [f"{S(151, 9)} + {TWITCH(61, 0)} - variable.fear * 60.0", 0, S(89, 8)]},
    "feeler_r": {"rotation": [f"{S(139, 9, 50)} + {TWITCH(53, 90)} - variable.fear * 60.0", 0, S(101, 8, 70)]},
    "wing_l_rear": {"rotation": [0, S(1900, 9), S(2300, 16)]}, "wing_r_rear": {"rotation": [0, S(1900, -9, 40), S(2300, -16, 40)]},
    "eye_big": {"scale": ["1.0 + math.sin(variable.t * 131) * 0.02", "1.0 + math.sin(variable.t * 131) * 0.03", "1.0 + math.sin(variable.t * 131) * 0.03 + variable.heat * 0.12"]},
    "eye_small": {"scale": ["1.0 + math.sin(variable.t * 113) * 0.03", "1.0 + math.sin(variable.t * 113) * 0.03", "1.0 + variable.heat * 0.15"]},
    "drip": {"position": [0, f"{DROP} < 1.4 ? {DROP} * -1.05 : ({DROP} < 1.9 ? -1.5 - math.pow({DROP} - 1.4, 2.0) * 50.0 : 0.0)", f"{DROP} < 1.9 ? -0.45 : 0.0"],
             "scale": [1, f"{DROP} < 1.9 ? 1.0 + {DROP} * 0.4 : 1.0", 1]},
})


def beat(side, lag, a, b, c):
    """One wing at one moment of its beat."""
    return {"rotation": [f"math.sin(variable.wing - {90 + lag}) * {float(a)}", f"math.sin(variable.wing - {lag}) * {float(b * side)}", f"math.sin(variable.wing - {lag}) * {float(-c * side)}"]}


FLAP = loop({**{f"wing_{n}": beat(s, 0, 14, 30, 20) for n, s in (("l", 1), ("r", -1))}, **{f"after_{n}": beat(s, 75, 14, 30, 20) for n, s in (("l", 1), ("r", -1))},
             **{f"wing_{n}_hind": beat(s, 70, 12, 26, 16) for n, s in (("l", 1), ("r", -1))}})

LOOKING = lambda k: [f"0.0 - math.clamp(query.target_y_rotation, -45.0, 45.0) * {k}", f"0.0 - math.clamp(query.target_x_rotation, -40.0, 40.0) * {k}"]
LOOK = loop({  # the eyes go first, the body follows
    "body": {"rotation": ["math.clamp(query.target_x_rotation, -35.0, 35.0) * 0.7", "math.clamp(query.target_y_rotation, -50.0, 50.0) * 0.7", 0]},
    "pupil_big": {"position": [f"{LOOKING(.03)[0]} + {S(29, .25)}", LOOKING(.03)[1], 0]}, "iris_big": {"position": [f"{LOOKING(.015)[0]} + {S(29, .12)}", LOOKING(.015)[1], 0]},
    "pupil_small": {"position": [f"{LOOKING(.02)[0]} + {S(47, .4)}", f"{LOOKING(.02)[1]} + {S(61, .3)}", 0]},
    "iris_small": {"position": [f"{LOOKING(.01)[0]} + {S(47, .2)}", f"{LOOKING(.01)[1]} + {S(61, .15)}", 0]}})

HURT = loop({
    "root": {"scale": ["1.0 + variable.hit * 0.3", "1.0 - variable.hit * 0.35", "1.0 + variable.hit * 0.2"], "rotation": ["variable.hit * -18.0", 0, "math.sin(variable.hit * 540.0) * 12.0"]},
    "jaw": {"rotation": ["variable.hit * 30.0", 0, 0]}, "legs_front": {"rotation": ["variable.hit * 45.0", 0, 0]}, "legs_back": {"rotation": ["variable.hit * 55.0", 0, 0]},
    "feeler_l": {"rotation": ["variable.hit * -70.0", 0, 0]}, "feeler_r": {"rotation": ["variable.hit * -80.0", 0, 0]},
    "pupil_big": {"scale": ["1.0 - variable.hit * 0.5", "1.0 - variable.hit * 0.5", 1]}})

PANIC = loop({
    "root": {"position": [S(1300, .6), S(1100, .5), 0], "rotation": [-14, 0, S(620, 14)], "scale": [1.08, .88, 1.05]},
    "jaw": {"rotation": [f"26.0 + {S(1700, 6)}", 0, 0]}, "legs_front": {"rotation": [-30, 0, S(900, 12)]}, "legs_back": {"rotation": [-36, 0, S(900, 12, 90)]},
    "leg_fl": {"rotation": [S(1500, 22), 0, 0]}, "leg_fr": {"rotation": [S(1500, -22), 0, 0]}, "leg_bl": {"rotation": [S(1500, -22), 0, 0]}, "leg_br": {"rotation": [S(1500, 22), 0, 0]},
    "eye_big": {"scale": [1.08, 1.12, 1.1]}, "eye_small": {"scale": [1.12, 1.16, 1.1]}, "pupil_big": {"scale": [.55, .55, 1]}, "pupil_small": {"scale": [.7, .7, 1]}})

RUB = loop({  # like a fly on a window: the front feet wash each other, and the head bows over them
    "legs_front": {"rotation": [-66, 0, 0], "position": [0, -0.6, -2.4]}, "leg_fl": {"rotation": [S(1150, 14), 0, 44]}, "leg_fr": {"rotation": [S(1150, -14), 0, -44]},
    "shin_fl": {"rotation": [S(1150, 12), 0, 8]}, "shin_fr": {"rotation": [S(1150, -12), 0, -8]}, "body": {"rotation": [9, S(260, 5), 0]}, "jaw": {"rotation": [S(1150, 4), 0, 0]}})

BEATS = [(i * .08, 1 - i / 14) for i in range(13)]
LAUGH = {"loop": False, "animation_length": 1.05, "bones": {  # at the one that got hit, or at the one that missed
    "root": {"rotation": {"0.0": [0, 0, 0], "0.12": [-16, 0, 0], "0.8": ease(-12, 0, 0), "1.05": [0, 0, 0]},
             "position": {**{f"{t:.2f}": [0, round((1.3 if i % 2 else -.5) * k, 2), 0] for i, (t, k) in enumerate(BEATS)}, "1.05": [0, 0, 0]}},
    "jaw": {"rotation": {**{f"{t:.2f}": [round((38 if i % 2 else 5) * k, 1), 0, 0] for i, (t, k) in enumerate(BEATS)}, "1.05": [0, 0, 0]}},
    "abdomen": {"rotation": {**{f"{t:.2f}": [round((16 if i % 2 else -10) * k, 1), 0, 0] for i, (t, k) in enumerate(BEATS)}, "1.05": [0, 0, 0]}},
    "eye_big": {"scale": {"0.0": [1, 1, 1], "0.12": [1.06, .74, 1], "0.8": [1.06, .78, 1], "1.05": [1, 1, 1]}},
    "eye_small": {"scale": {"0.0": [1, 1, 1], "0.15": [1.08, .66, 1], "0.75": [1.08, .7, 1], "1.05": [1, 1, 1]}},
    "legs_front": {"rotation": {"0.0": [0, 0, 0], "0.2": [-30, 0, 0], "0.8": [-26, 0, 0], "1.05": [0, 0, 0]}}}}


def raised(side, up):
    """Wings that stand on end and shiver."""
    return [f"math.sin(variable.wing) * {4.0 * side}", 12 * side, f"{float(-up * side)} + math.sin(variable.wing * 2.0) * {5.0 * side}"]


POISE = hold(.7, {  # it dips, rears up, and then hangs quite still with its wings on end; at 0.6 s it tips over
    "root": {"rotation": {"0.0": [0, 0, 0], "0.1": [11, 0, 0], "0.28": ease(-20, 0, 0), "0.42": ease(-31, 0, 0), "0.55": [-28, 0, S(3400, 1.4)], "0.62": [2, 0, 0], "0.7": [12, 0, 0]},
             "position": {"0.0": [0, 0, 0], "0.1": [0, -1.3, -.6], "0.28": ease(0, 1.8, 1.4), "0.42": ease(0, 2.6, 2.8), "0.56": [0, 2.6, 3.4], "0.62": [0, 2.2, .4], "0.7": [0, 1.4, -1.6]},
             "scale": {"0.0": [1, 1, 1], "0.1": [1.07, .9, 1.05], "0.3": [.98, 1.07, .94], "0.56": [1.08, 1.1, .8], "0.63": [.9, .94, 1.2], "0.7": [.86, .9, 1.3]}},
    "jaw": {"rotation": {"0.0": [0, 0, 0], "0.12": [-6, 0, 0], "0.4": ease(28, 0, 0), "0.56": [42, 0, 0], "0.7": [56, 0, 0]}},
    "abdomen": {"rotation": {"0.0": [0, 0, 0], "0.1": [-14, 0, 0], "0.42": ease(34, 0, 0), "0.56": [38, 0, 0], "0.7": [-6, 0, 0]}},
    "legs_front": {"rotation": {"0.0": [0, 0, 0], "0.12": [14, 0, 0], "0.4": ease(-44, 0, 0), "0.56": [-48, 0, 0], "0.7": [30, 0, 0]}},
    "legs_back": {"rotation": {"0.0": [0, 0, 0], "0.14": [16, 0, 0], "0.42": ease(-26, 0, 0), "0.56": [-30, 0, 0], "0.7": [40, 0, 0]}},
    **{f"{w}_{n}": {"rotation": {"0.0": [0, 0, 0], "0.26": raised(s, 26), "0.56": raised(s, 40), "0.66": [0, -34 * s, 14 * s]}} for w in ("wing",) for n, s in (("l", 1), ("r", -1))},
    **{f"wing_{n}_hind": {"rotation": {"0.0": [0, 0, 0], "0.3": raised(s, 24), "0.56": raised(s, 34), "0.68": [0, -28 * s, 10 * s]}} for n, s in (("l", 1), ("r", -1))},
    "eye_big": {"scale": {"0.0": [1, 1, 1], "0.12": [1.05, .8, 1], "0.34": [1.1, 1.12, 1.2], "0.56": [1.12, 1.1, 1.3], "0.7": [1.06, .96, 1.2]}},
    "eye_small": {"scale": {"0.0": [1, 1, 1], "0.14": [1.05, .74, 1], "0.36": [1.14, 1.16, 1.2], "0.56": [1.16, 1.14, 1.3], "0.7": [1.08, .96, 1.2]}},
    "pupil_big": {"scale": {"0.0": [1, 1, 1], "0.12": [1.2, 1.2, 1], "0.36": [.42, 1.3, 1], "0.7": [.34, 1.4, 1]}},
    "pupil_small": {"scale": {"0.0": [1, 1, 1], "0.12": [1.2, 1.2, 1], "0.36": [.5, 1.5, 1], "0.7": [.45, 1.6, 1]}},
    "feeler_l": {"rotation": {"0.0": [0, 0, 0], "0.3": [26, 0, 0], "0.56": [34, 0, 0], "0.66": [-80, 0, 0]}},
    "feeler_r": {"rotation": {"0.0": [0, 0, 0], "0.34": [26, 0, 0], "0.56": [36, 0, 0], "0.66": [-80, 0, 0]}}})

DIVE = loop({
    "root": {"rotation": [12, 0, S(2600, 4)], "position": [0, S(3100, .3), -1.6], "scale": [.86, .9, 1.3]}, "jaw": {"rotation": [f"56.0 + {S(2900, 4)}", 0, 0]},
    "abdomen": {"rotation": [f"-6.0 + {S(2200, 5)}", 0, 0]}, "legs_front": {"rotation": [52, 0, S(2700, 5)]}, "legs_back": {"rotation": [58, 0, S(2700, 5, 90)]},
    "wing_l": {"rotation": [0, -46, f"14.0 + {S(3300, 6)}"]}, "wing_r": {"rotation": [0, 46, f"-14.0 + {S(3300, 6, 90)}"]},
    "wing_l_hind": {"rotation": [0, -34, S(3500, 6)]}, "wing_r_hind": {"rotation": [0, 34, S(3500, 6, 90)]},
    "eye_big": {"scale": [1.06, .96, 1.2]}, "eye_small": {"scale": [1.08, .96, 1.2]}, "pupil_big": {"scale": [.34, 1.4, 1]}, "pupil_small": {"scale": [.45, 1.6, 1]},
    "feeler_l": {"rotation": [-80, 0, S(3000, 8)]}, "feeler_r": {"rotation": [-80, 0, S(3000, 8, 90)]}}, .3)

SNAP = {"loop": False, "animation_length": .45, "bones": {  # teeth that meet at the end of a dive, and the bounce after it
    "root": {"rotation": {"0.0": [10, 0, 0], "0.06": [18, 0, 0], "0.15": [-24, 0, 6], "0.3": ease(5, 0, -3), "0.45": [0, 0, 0]},
             "scale": {"0.0": [.88, .92, 1.25], "0.06": [1.2, 1.08, .76], "0.16": [.94, .96, 1.08], "0.3": [1.02, 1.02, .98], "0.45": [1, 1, 1]}},
    "jaw": {"rotation": {"0.0": [52, 0, 0], "0.05": [-13, 0, 0], "0.12": [12, 0, 0], "0.17": [-9, 0, 0], "0.3": [6, 0, 0], "0.45": [0, 0, 0]}},
    "legs_front": {"rotation": {"0.0": [40, 0, 0], "0.12": [-46, 0, 0], "0.28": [10, 0, 0], "0.45": [0, 0, 0]}},
    "legs_back": {"rotation": {"0.0": [46, 0, 0], "0.14": [-50, 0, 0], "0.3": [12, 0, 0], "0.45": [0, 0, 0]}},
    "eye_big": {"scale": {"0.0": [1, 1, 1], "0.06": [1.1, .5, 1], "0.18": [1.08, 1.1, 1.1], "0.45": [1, 1, 1]}}}}

ROUND = lambda speed, r, lag: [f"math.sin(query.anim_time * {speed} + {lag}) * {r}", f"math.cos(query.anim_time * {speed} + {lag}) * {r}", 0]
DIZZY = hold(1.15, {  # face first into the ground; it lies there and its eyes go round in opposite directions; then it shakes itself and lifts off
    "root": {"position": {"0.0": [0, -4, -1.5], "0.05": [0, -5.6, -1], "0.13": [0, -1.6, 1], "0.24": [0, -4.6, .4], "0.32": [0, -3.9, 0], "0.4": [0, -4.6, 0], "0.88": [0, -4.6, 0], "0.98": [0, -3, 0], "1.15": [0, 0, 0]},
             "rotation": {"0.0": [30, 0, 0], "0.05": [40, 0, 4], "0.13": [-14, 0, 12], "0.24": [6, 0, 16], "0.42": ease(-7, 6, -13), "0.58": ease(6, -6, 11), "0.74": ease(-4, 3, -8), "0.84": [4, 0, 0],
                          "0.88": [2, 26, 0], "0.93": [0, -26, 0], "0.98": [-2, 22, 0], "1.03": [-4, -16, 0], "1.08": [-8, 6, 0], "1.15": [0, 0, 0]},
             "scale": {"0.0": [.95, .95, 1.1], "0.05": [1.42, .48, 1.3], "0.13": [.86, 1.24, .88], "0.24": [1.14, .82, 1.1], "0.32": [.98, 1.04, .98], "0.42": [1.03, .95, 1.03], "0.86": [1.05, .93, 1.05], "0.98": [.95, 1.08, .95], "1.15": [1, 1, 1]}},
    "jaw": {"rotation": {"0.0": [50, 0, 0], "0.05": [-10, 0, 0], "0.14": [44, 0, 0], "0.3": [20, 0, 10], "0.6": [27, 0, -8], "0.84": [18, 0, 0], "0.92": [30, 0, 14], "1.0": [16, 0, -10], "1.15": [0, 0, 0]}},
    "abdomen": {"rotation": {"0.0": [0, 0, 0], "0.06": [46, 0, 0], "0.16": [-24, 0, 0], "0.3": [14, 12, 0], "0.6": [8, -14, 0], "0.86": [12, 0, 0], "1.15": [0, 0, 0]}},
    **{f"wing_{n}": {"rotation": {"0.0": [0, -30 * s, 20 * s], "0.08": [0, 10 * s, -20 * s], "0.24": [0, -26 * s, 58 * s], "0.5": [0, -30 * s, (50 if s > 0 else 62) * s], "0.56": [0, -20 * s, 40 * s],
                                  "0.62": [0, -30 * s, 58 * s], "0.86": [0, -28 * s, 56 * s], "0.95": [0, 10 * s, -16 * s], "1.02": [0, -14 * s, 26 * s], "1.08": [0, 8 * s, -12 * s], "1.15": [0, 0, 0]}} for n, s in (("l", 1), ("r", -1))},
    **{f"wing_{n}_hind": {"rotation": {"0.0": [0, -20 * s, 10 * s], "0.24": [0, -20 * s, 40 * s], "0.86": [0, -20 * s, 38 * s], "0.98": [0, 6 * s, -10 * s], "1.15": [0, 0, 0]}} for n, s in (("l", 1), ("r", -1))},
    "legs_front": {"rotation": {"0.0": [50, 0, 0], "0.08": [-70, 0, 0], "0.3": [-62, 0, 0], "0.86": [-64, 0, 0], "1.0": [20, 0, 0], "1.15": [0, 0, 0]}},
    "legs_back": {"rotation": {"0.0": [56, 0, 0], "0.08": [70, 0, 0], "0.3": [62, 0, 0], "0.86": [60, 0, 0], "1.0": [-20, 0, 0], "1.15": [0, 0, 0]}},
    "leg_fl": {"rotation": {"0.0": [0, 0, 0], "0.12": [0, 0, -40], "0.4": [0, 0, -34], "0.46": [0, 0, -50], "0.52": [0, 0, -34], "0.9": [0, 0, -30], "1.05": [0, 0, 0]}},
    "leg_fr": {"rotation": {"0.0": [0, 0, 0], "0.12": [0, 0, 40], "0.6": [0, 0, 34], "0.66": [0, 0, 52], "0.72": [0, 0, 34], "0.9": [0, 0, 30], "1.05": [0, 0, 0]}},
    "pupil_big": {"position": {"0.0": [0, 0, 0], "0.12": ROUND(700, 1.5, 0), "0.84": ROUND(700, 1.5, 0), "0.95": [0, 0, 0]}, "scale": {"0.0": [.4, 1.3, 1], "0.1": [.7, .7, 1], "0.84": [.7, .7, 1], "1.0": [1.3, 1.3, 1], "1.15": [1, 1, 1]}},
    "pupil_small": {"position": {"0.0": [0, 0, 0], "0.12": ROUND(-860, 1.1, 90), "0.84": ROUND(-860, 1.1, 90), "0.95": [0, 0, 0]}},
    "eye_big": {"scale": {"0.0": [1, 1, 1], "0.05": [1.2, .6, 1], "0.14": [1.14, 1.2, 1.25], "0.3": [1.06, 1.06, 1.1], "0.84": [1.04, 1.04, 1.1], "0.9": [1.1, .5, 1], "1.0": [1, 1, 1]}},
    "eye_small": {"scale": {"0.0": [1, 1, 1], "0.05": [1.2, .6, 1], "0.15": [1.3, 1.36, 1.3], "0.32": [1.14, 1.14, 1.1], "0.84": [1.1, 1.1, 1.1], "0.92": [1.1, .45, 1], "1.02": [1, 1, 1]}},
    "feeler_l": {"rotation": {"0.0": [-80, 0, 0], "0.14": [40, 0, 0], "0.3": [-40, 0, 30], "0.86": [-34, 0, 30], "1.05": [0, 0, 0]}},
    "feeler_r": {"rotation": {"0.0": [-80, 0, 0], "0.16": [40, 0, 0], "0.32": [20, 0, -50], "0.86": [16, 0, -50], "1.05": [0, 0, 0]}}})

CURL = lambda s, d: {"rotation": {"0.0": [0, 0, 0], "0.2": [0, 0, -30 * s], "0.46": [0, 0, -10 * s], f"{.56 + d:.2f}": [0, 0, 44 * s], f"{.62 + d:.2f}": [0, 0, 24 * s], f"{.7 + d:.2f}": [0, 0, 56 * s]}}
DIE = hold(.95, {  # it goes up once more, falls over in the air, lands on its back like any fly, curls its legs, and caves in
    "root": {"rotation": {"0.0": [0, 0, 0], "0.12": [-26, 0, -14], "0.28": [-10, 0, 84], "0.42": [0, 0, 178], "0.5": [0, 0, 190], "0.58": [0, 0, 178], "0.95": [0, 0, 180]},
             "position": {"0.0": [0, 0, 0], "0.12": [0, 3.4, 1], "0.2": [0, 3, 1], "0.42": [0, -2.4, 0], "0.49": [0, -.8, 0], "0.56": [0, -2, 0], "0.72": [0, -2.2, 0], "0.95": [0, -7.2, 0]},
             "scale": {"0.0": [1.3, .65, 1.2], "0.1": [.84, 1.24, .84], "0.24": [1, 1, 1], "0.41": [.94, 1.08, .94], "0.45": [1.2, .72, 1.2], "0.52": [.95, 1.07, .95], "0.6": [1, 1, 1], "0.72": [1.03, .94, 1.03], "0.86": [1.12, .34, 1.12], "0.95": [.55, .04, .55]}},
    **{f"wing_{n}": {"rotation": {"0.0": [0, 0, 0], "0.12": [0, 10 * s, -26 * s], "0.3": [0, -40 * s, 30 * s], "0.45": [0, -20 * s, -14 * s], "0.52": [0, -26 * s, -4 * s], "0.95": [0, -30 * s, 6 * s]}} for n, s in (("l", 1), ("r", -1))},
    **{f"wing_{n}_hind": {"rotation": {"0.0": [0, 0, 0], "0.3": [0, -30 * s, 26 * s], "0.46": [0, -10 * s, -20 * s], "0.95": [0, -20 * s, 0]}} for n, s in (("l", 1), ("r", -1))},
    "jaw": {"rotation": {"0.0": [20, 0, 0], "0.14": [56, 0, 0], "0.42": [30, 0, 0], "0.46": [4, 0, 0], "0.56": [34, 0, 6], "0.95": [22, 0, 8]}},
    "abdomen": {"rotation": {"0.0": [0, 0, 0], "0.14": [26, 0, 0], "0.46": [-16, 0, 0], "0.6": [20, 0, 0], "0.8": [30, 0, 0]}},
    "legs_front": {"rotation": {"0.0": [0, 0, 0], "0.14": [40, 0, 0], "0.46": [-20, 0, 0], "0.62": [16, 0, 0], "0.8": [24, 0, 0]}},
    "legs_back": {"rotation": {"0.0": [0, 0, 0], "0.14": [46, 0, 0], "0.46": [30, 0, 0], "0.64": [-16, 0, 0], "0.8": [-22, 0, 0]}},
    "leg_fl": CURL(1, 0), "leg_fr": CURL(-1, .03), "leg_bl": CURL(1, .06), "leg_br": CURL(-1, .02),
    "pupil_big": {"scale": {"0.0": [.5, .5, 1], "0.3": [1.5, 1.5, 1], "0.6": [1.7, 1.7, 1], "0.8": [.1, .1, 1]}}, "pupil_small": {"scale": {"0.0": [.6, .6, 1], "0.3": [1.6, 1.6, 1], "0.75": [.1, .1, 1]}},
    "iris_big": {"scale": {"0.0": [1, 1, 1], "0.6": [1, 1, 1], "0.75": [0, 0, 0]}}, "iris_small": {"scale": {"0.0": [1, 1, 1], "0.55": [1, 1, 1], "0.7": [0, 0, 0]}},
    "feeler_l": {"rotation": {"0.0": [0, 0, 0], "0.14": [-70, 0, 0], "0.5": [30, 0, 0], "0.8": [60, 0, 0]}}, "feeler_r": {"rotation": {"0.0": [0, 0, 0], "0.14": [-70, 0, 0], "0.52": [20, 0, 0], "0.8": [66, 0, 0]}}})

# ---------------------------------------------------------------- the clips of the first version, as they were
BITE = hold(0.75, {
    "root": {"position": {"0.0": [0, 0, 0], "0.22": [0, 1.2, 3], "0.3": [0, 1.5, 3.4], "0.375": [0, -0.5, -7], "0.5": [0, -0.3, -4.2], "0.65": [0, 0.3, 0.6],
        "0.75": [0, 0, 0]}, "rotation": {"0.0": [0, 0, 0], "0.25": [-20, 0, 0], "0.375": [16, 0, 0], "0.5": [7, 0, 0], "0.75": [0, 0, 0]}, "scale": {"0.0": [1, 1, 1],
        "0.25": [1.12, 1.08, 0.8], "0.35": [0.84, 0.9, 1.35], "0.41": [1.14, 1.05, 0.84], "0.55": [0.97, 0.98, 1.06], "0.75": [1, 1, 1]}},
    "jaw": {"rotation": {"0.0": [0, 0, 0], "0.25": [46, 0, 0], "0.34": [52, 0, 0], "0.39": [-10, 0, 0], "0.48": [6, 0, 0], "0.6": [-3, 0, 0], "0.75": [0, 0, 0]}},
    "legs_front": {"rotation": {"0.0": [0, 0, 0], "0.3": [24, 0, 0], "0.42": [-46, 0, 0], "0.6": [14, 0, 0], "0.75": [0, 0, 0]}},
    "legs_back": {"rotation": {"0.0": [0, 0, 0], "0.34": [24, 0, 0], "0.47": [-50, 0, 0], "0.65": [16, 0, 0], "0.75": [0, 0, 0]}},
    "abdomen": {"rotation": {"0.0": [0, 0, 0], "0.27": [-20, 0, 0], "0.44": [26, 0, 0], "0.62": [-7, 0, 0], "0.75": [0, 0, 0]}},
})
SPIT = hold(1.35, {
    "root": {"rotation": {"0.0": [0, 0, 0], "0.08": [9, 0, 0], "0.22": ease(-20, 0, 0), "0.32": ease(-30, 0, 0), "0.4": ease(-25, 0, 0), "0.5": ease(-35, 0, 0),
        "0.55": ease(-32, 0, 0), "0.64": [-44, 0, "0.0 + math.sin(variable.t * 4300) * 2.5"], "0.7": [-4, 0, 0], "0.76": [15, 0, 0], "0.88": ease(-19, 0, 0),
        "1.02": ease(7, 0, 0), "1.16": ease(-3, 0, 0), "1.35": [0, 0, 0]}, "position": {"0.0": [0, 0, 0], "0.08": [0, -1.2, -0.6], "0.22": ease(0, 1.0, 2.0),
        "0.4": ease(0, 1.6, 3.0), "0.64": [0, 2.4, 4.4], "0.7": [0, 0.2, -6.0], "0.76": [0, -0.6, -6.6], "0.88": ease(0, 1.0, 2.8), "1.02": ease(0, -0.4, 0.8),
        "1.2": ease(0, 0.2, 0), "1.35": [0, 0, 0]}, "scale": {"0.0": [1, 1, 1], "0.08": [1.06, 0.92, 1.04], "0.22": [0.95, 1.08, 0.96], "0.5": [1, 1.05, 0.93],
        "0.64": [1.06, 1.06, 0.84], "0.7": [0.84, 0.9, 1.42], "0.76": [0.92, 0.95, 1.2], "0.86": [1.16, 1.08, 0.78], "1.0": [0.96, 0.97, 1.07],
        "1.15": [1.01, 1.01, 0.98], "1.35": [1, 1, 1]}},
    "body": {"scale": {"0.0": [1, 1, 1], "0.18": [1, 1, 1], "0.26": [1.12, 0.95, 1.05], "0.34": [0.96, 1.03, 0.98], "0.46": [1.13, 0.94, 1.05],
        "0.54": [0.96, 1.04, 0.97], "0.64": [1.03, 1, 1], "0.72": [0.95, 1, 1], "0.9": [1, 1, 1]}},
    "abdomen": {"rotation": {"0.0": [0, 0, 0], "0.1": [10, 0, 0], "0.3": ease(-24, 0, 0), "0.64": [-36, 0, 0], "0.72": [-20, 0, 0], "0.8": ease(38, 0, 0),
        "0.95": ease(-16, 0, 0), "1.12": ease(7, 0, 0), "1.35": [0, 0, 0]}, "scale": {"0.0": [1, 1, 1], "0.14": [1.36, 1.36, 1.25], "0.24": [0.84, 0.84, 0.95],
        "0.34": [1.32, 1.32, 1.2], "0.44": [0.8, 0.8, 0.95], "0.64": [0.8, 0.8, 0.9], "0.76": [1.12, 1.12, 1.1], "0.95": [0.97, 0.97, 1], "1.1": [1, 1, 1]}},
    "jaw": {"rotation": {"0.0": [0, 0, 0], "0.1": [8, 0, 0], "0.2": [24, 0, 0], "0.28": [-7, 0, 0], "0.36": [15, 0, 0], "0.45": [-8, 0, 0], "0.52": [6, 0, 0],
        "0.64": ["-4.0 + math.sin(variable.t * 5200) * 4.0", 0, 0], "0.69": [64, 0, 0], "0.75": [70, 0, 0], "0.84": [22, 0, 0], "0.93": [40, 0, 0], "1.05": [12, 0, 0],
        "1.16": [18, 0, 0], "1.35": [0, 0, 0]}},
    "legs_front": {"rotation": {"0.0": [0, 0, 0], "0.1": [-14, 0, 0], "0.3": ease(30, 0, 0), "0.64": [42, 0, "0.0 + math.sin(variable.t * 4300) * 5.0"],
        "0.72": [14, 0, 0], "0.8": [-52, 0, 0], "0.96": ease(22, 0, 0), "1.12": ease(-8, 0, 0), "1.35": [0, 0, 0]}},
    "legs_back": {"rotation": {"0.0": [0, 0, 0], "0.13": [-16, 0, 0], "0.34": ease(34, 0, 0), "0.64": [48, 0, "0.0 + math.sin(variable.t * 4300) * -6.0"],
        "0.74": [20, 0, 0], "0.84": [-58, 0, 0], "1.0": ease(26, 0, 0), "1.17": ease(-9, 0, 0), "1.35": [0, 0, 0]}},
    "wing_l": {"rotation": {"0.0": [0, 0, 0], "0.24": ["math.sin(variable.wing - 90) * 6.0", "math.sin(variable.wing) * 12.0 + 8.0",
        "math.sin(variable.wing) * -12.0 - 24.0"], "0.64": ["math.sin(variable.wing - 90) * 8.0", "math.sin(variable.wing) * 16.0 + 14.0",
        "math.sin(variable.wing) * -16.0 - 34.0"], "0.72": [0, -26, 46], "0.84": [0, 0, "math.sin(variable.wing) * -14.0 - 16.0"], "1.1": [0, 0, 0]}},
    "wing_r": {"rotation": {"0.0": [0, 0, 0], "0.24": ["math.sin(variable.wing - 90) * 6.0", "math.sin(variable.wing) * -12.0 - 8.0",
        "math.sin(variable.wing) * 12.0 + 24.0"], "0.64": ["math.sin(variable.wing - 90) * 8.0", "math.sin(variable.wing) * -16.0 - 14.0",
        "math.sin(variable.wing) * 16.0 + 34.0"], "0.72": [0, 26, -46], "0.84": [0, 0, "math.sin(variable.wing) * 14.0 + 16.0"], "1.1": [0, 0, 0]}},
    "wing_l_hind": {"rotation": {"0.0": [0, 0, 0], "0.28": [0, 6, -20], "0.64": [0, 10, -30], "0.74": [0, -20, 38], "0.88": [0, 0, -12], "1.14": [0, 0, 0]}},
    "wing_r_hind": {"rotation": {"0.0": [0, 0, 0], "0.28": [0, -6, 20], "0.64": [0, -10, 30], "0.74": [0, 20, -38], "0.88": [0, 0, 12], "1.14": [0, 0, 0]}},
    "eye_big": {"scale": {"0.0": [1, 1, 1], "0.1": [1.04, 1.06, 1], "0.28": [1.04, 0.76, 1], "0.36": [1.04, 0.86, 1], "0.46": [1.05, 0.7, 1], "0.64": [1.08, 0.6, 1],
        "0.7": [1.2, 1.26, 1.25], "0.8": [1.1, 1.14, 1.1], "0.92": [0.97, 0.84, 1], "1.05": [1.02, 1.05, 1], "1.2": [1, 1, 1]}},
    "eye_small": {"scale": {"0.0": [1, 1, 1], "0.12": [1.05, 1.08, 1], "0.3": [1.05, 0.7, 1], "0.38": [1.05, 0.84, 1], "0.48": [1.05, 0.66, 1], "0.64": [1.1, 0.56, 1],
        "0.71": [1.3, 1.4, 1.3], "0.82": [1.12, 1.16, 1.1], "0.95": [0.95, 0.8, 1], "1.08": [1.03, 1.06, 1], "1.22": [1, 1, 1]}},
    "pupil_big": {"scale": {"0.0": [1, 1, 1], "0.3": [0.85, 1, 1], "0.64": [0.6, 0.9, 1], "0.7": [0.5, 0.5, 1], "0.85": [0.7, 0.7, 1], "1.0": [1.25, 1.25, 1],
        "1.2": [1, 1, 1]}},
    "sac": {"position": {"0.0": [0, 0, 0], "0.12": [0, 0, 0], "0.24": [0, -5, 0], "0.34": [0, -6.4, 0], "0.52": [0, -7.2, 0.3], "0.64": [0, -8.2, 0.8],
        "0.7": [0, -5.6, 0], "0.8": [0, -3, 0], "0.9": [0, 0, 0]}, "scale": {"0.0": [1, 1, 1], "0.12": [0.4, 0.4, 0.4], "0.26": [0.4, 0.4, 0.4],
        "0.34": [0.96, 0.9, 0.94], "0.4": [0.78, 0.82, 0.78], "0.52": [1.32, 1.2, 1.26], "0.57": [1.14, 1.16, 1.12],
        "0.64": ["1.46 + math.sin(variable.t * 3600) * 0.06", 1.4, "1.38 + math.sin(variable.t * 3600) * 0.06"], "0.69": [0.5, 0.45, 0.6], "0.76": [0.3, 0.3, 0.3],
        "0.9": [0.3, 0.3, 0.3], "1.1": [1, 1, 1]}},
    "gob": {"position": {"0.0": [0, 0, 0], "0.44": [0, 0, 0], "0.54": [0, -2.7, 0.1], "0.64": [0, -3.1, 0], "0.67": [0, -4, -2], "0.7": [0, -4.2, -5],
        "0.74": [0, -4, -9], "0.78": [0, -4, -9], "0.8": [0, 0, 0]}, "scale": {"0.0": [1, 1, 1], "0.44": [0.8, 0.8, 0.8], "0.64": [1.1, 0.9, 1], "0.67": [1.1, 1.2, 1.3],
        "0.7": [1.15, 1.25, 1.6], "0.73": [0.8, 0.8, 1.9], "0.75": [0, 0, 0], "1.1": [0, 0, 0], "1.2": [1, 1, 1]}},
    "drip": {"position": {"0.0": [0, 0, 0], "0.82": [0, 0, 0], "0.9": [0, -1.4, -0.3], "1.02": [0, -1.8, -0.3], "1.08": [0, -4.4, -0.3], "1.14": [0, -8.4, -0.3],
        "1.2": [0, -14, -0.3], "1.22": [0, 0, 0]}, "scale": {"0.0": [1, 1, 1], "0.9": [1.2, 1.2, 1.2], "1.0": [1, 2.6, 1], "1.05": [1.3, 1.7, 1.3],
        "1.18": [1.1, 2.4, 1.1], "1.2": [0, 0, 0], "1.26": [0, 0, 0], "1.32": [1, 1, 1]}},
})
CHOKE = hold(0.65, {
    "root": {"rotation": {"0.0": [-30, 0, 0], "0.08": [-8, 0, 12], "0.16": [6, 0, -14], "0.22": [4, 0, 13], "0.28": [4, 0, -11], "0.34": [20, 0, 0], "0.42": [-10, 0, 5],
        "0.49": [13, 0, 0], "0.57": [-4, 0, 0], "0.65": [0, 0, 0]}, "position": {"0.0": [0, 1.5, 3], "0.08": [0, -1.5, 1.5], "0.24": [0, -1, 0], "0.34": [0, -2, -2.2],
        "0.42": [0, 0.5, 0.6], "0.49": [0, -0.8, -1], "0.65": [0, 0, 0]}},
    "body": {"scale": {"0.0": [1, 1, 1], "0.1": [1, 0.96, 1], "0.2": [1.24, 1.12, 1.16], "0.29": [1.26, 1.14, 1.18], "0.35": [0.92, 0.96, 0.96],
        "0.42": [1.06, 1.03, 1.04], "0.5": [0.96, 0.98, 0.98], "0.6": [1, 1, 1]}},
    "abdomen": {"rotation": {"0.0": [-24, 0, 0], "0.1": [16, 0, 0], "0.28": [-10, 0, 0], "0.38": [24, 0, 0], "0.5": [-6, 0, 0], "0.65": [0, 0, 0]}},
    "jaw": {"rotation": {"0.0": [0, 0, 0], "0.06": [30, 0, 0], "0.13": [-12, 0, 0], "0.29": [-10, 0, 0], "0.34": [46, 0, 0], "0.42": [6, 0, 0], "0.49": [30, 0, 0],
        "0.58": [4, 0, 0], "0.65": [0, 0, 0]}},
    "legs_front": {"rotation": {"0.0": [30, 0, 0], "0.1": [-36, 0, 0], "0.3": [-44, 0, 0], "0.4": [18, 0, 0], "0.52": [-8, 0, 0], "0.65": [0, 0, 0]}},
    "legs_back": {"rotation": {"0.0": [34, 0, 0], "0.13": [-42, 0, 0], "0.32": [-50, 0, 0], "0.44": [22, 0, 0], "0.55": [-9, 0, 0], "0.65": [0, 0, 0]}},
    "wing_l": {"rotation": {"0.0": [0, 0, -20], "0.1": [0, -14, 30], "0.3": [0, -10, 24], "0.42": [0, 0, -10], "0.6": [0, 0, 0]}},
    "wing_r": {"rotation": {"0.0": [0, 0, 20], "0.1": [0, 14, -30], "0.3": [0, 10, -24], "0.42": [0, 0, 10], "0.6": [0, 0, 0]}},
    "eye_big": {"scale": {"0.0": [1, 0.8, 1], "0.12": [1.1, 1.15, 1.1], "0.24": [1.26, 1.32, 1.3], "0.3": [1.26, 1.32, 1.3], "0.36": [1, 0.5, 1], "0.46": [1.05, 1.1, 1],
        "0.52": [1, 0.7, 1], "0.65": [1, 1, 1]}},
    "eye_small": {"scale": {"0.0": [1, 0.8, 1], "0.13": [1.15, 1.2, 1.1], "0.25": [1.4, 1.46, 1.35], "0.31": [1.4, 1.46, 1.35], "0.37": [1, 0.45, 1],
        "0.47": [1.05, 1.1, 1], "0.53": [1, 0.65, 1], "0.65": [1, 1, 1]}},
    "pupil_big": {"scale": {"0.0": [1, 1, 1], "0.14": [0.5, 0.5, 1], "0.32": [0.5, 0.5, 1], "0.42": [1.1, 1.1, 1], "0.6": [1, 1, 1]}},
    "sac": {"position": {"0.0": [0, -7, 0.2], "0.07": [0, -6.4, 0.2], "0.15": [0, -4, 0], "0.2": [0, 0, 0]}, "scale": {"0.0": [1.05, 1, 1.05], "0.05": [1.25, 0.7, 1.25],
        "0.11": [0.7, 0.9, 0.7], "0.17": [0.4, 0.4, 0.4], "0.4": [0.4, 0.4, 0.4], "0.6": [1, 1, 1]}},
    "gob": {"position": {"0.0": [0, 0, 0], "0.3": [0, -2.6, 0], "0.35": [0, -4.6, -2], "0.42": [0, -8, -4], "0.5": [0, -13.5, -5], "0.52": [0, 0, 0]},
        "scale": {"0.0": [1, 1, 1], "0.3": [0.5, 0.5, 0.5], "0.35": [0.8, 0.7, 0.9], "0.42": [0.5, 0.7, 0.5], "0.5": [0.4, 0.7, 0.4], "0.51": [0, 0, 0],
        "0.54": [0, 0, 0], "0.62": [1, 1, 1]}},
})
EMERGE = dict(loop=False, animation_length=0.55, bones={
    "root": {"scale": {"0.0": [0.05, 0.05, 0.05], "0.18": [0.7, 1.35, 0.7], "0.32": [1.18, 0.84, 1.18], "0.44": [0.95, 1.06, 0.95], "0.55": [1, 1, 1]},
        "position": {"0.0": [0, -5, 0], "0.18": [0, 2, 0], "0.55": [0, 0, 0]}},
    "eye_big": {"scale": {"0.0": [1.5, 1.5, 1.2], "0.35": [1.35, 1.35, 1.2], "0.55": [1, 1, 1]}},
    "jaw": {"rotation": {"0.0": [0, 0, 0], "0.3": [40, 0, 0], "0.55": [0, 0, 0]}},
})
FADE = hold(0.8, {
    "root": {"scale": {"0.0": [1, 1, 1], "0.2": [1.15, 0.85, 1.15], "0.8": [0.02, 0.02, 0.02]}, "rotation": {"0.0": [0, 0, 0], "0.8": [0, 220, 0]},
        "position": {"0.0": [0, 0, 0], "0.2": [0, -1, 0], "0.8": [0, 5, 0]}},
})

EMERGE["bones"].update({  # the wings come out of it crumpled, one after the other
    "wing_l": {"scale": {"0.0": [.1, .5, 1], "0.2": [.2, .6, 1], "0.38": [1.12, 1.05, 1], "0.5": [1, 1, 1]}}, "wing_r": {"scale": {"0.0": [.1, .5, 1], "0.27": [.2, .6, 1], "0.45": [1.12, 1.05, 1], "0.55": [1, 1, 1]}},
    "legs_front": {"rotation": {"0.0": [-70, 0, 0], "0.3": [-60, 0, 0], "0.42": [20, 0, 0], "0.55": [0, 0, 0]}}, "legs_back": {"rotation": {"0.0": [60, 0, 0], "0.32": [50, 0, 0], "0.45": [-16, 0, 0], "0.55": [0, 0, 0]}}})
SPIT["bones"].update({  # the gulp runs along the belly from the back to the throat, twice, before the sac takes it
    "bulge": {"position": {"0.0": [0, .6, 3], "0.1": [0, -1.2, 2.6], "0.24": [0, -1.7, -1.8], "0.28": [0, .4, -2], "0.29": [0, .6, 3], "0.32": [0, -1.4, 2.6], "0.44": [0, -2, -1.8], "0.5": [0, .4, -2], "0.6": [0, 0, 0]},
              "scale": {"0.0": [.8, .8, .8], "0.1": [1.1, 1, 1.1], "0.24": [1.2, 1.1, 1.1], "0.32": [1.2, 1.1, 1.2], "0.44": [1.35, 1.2, 1.15], "0.5": [.9, .8, .9], "0.6": [1, 1, 1]}},
    "feeler_l": {"rotation": {"0.0": [0, 0, 0], "0.3": [-40, 0, 0], "0.64": [-56, 0, S(3700, 9)], "0.72": [44, 0, 0], "0.9": [-10, 0, 0], "1.1": [0, 0, 0]}},
    "feeler_r": {"rotation": {"0.0": [0, 0, 0], "0.34": [-40, 0, 0], "0.64": [-56, 0, S(3700, 9, 90)], "0.74": [44, 0, 0], "0.92": [-10, 0, 0], "1.1": [0, 0, 0]}}})

for clip in (SPIT, CHOKE, EMERGE):  # where a wing goes, its after-images go too
    clip["bones"].update({f"after_{n}": clip["bones"][f"wing_{n}"] for n in "lr"})

if __name__ == "__main__":
    K.save({"self": SELF, "hover": HOVER, "flap": FLAP, "look": LOOK, "rub": RUB, "hurt": HURT, "panic": PANIC, "laugh": LAUGH, "bite": BITE, "poise": POISE, "dive": DIVE, "snap": SNAP,
            "dizzy": DIZZY, "spit": SPIT, "choke": CHOKE, "emerge": EMERGE, "fade": FADE, "die": DIE})

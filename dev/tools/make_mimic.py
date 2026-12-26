#!/usr/bin/env python3
"""Draws and rigs the Mimic (jjk:mimic) and the copies it hides among (jjk:mimic_shell): texture, geometry and every animation.

Original art. No random noise: a clean rerun gives the same bytes. How the kit works is written in creature_kit.py.
Run:  python3 dev/tools/make_mimic.py

One model, two guises. The file holds it standing on its hands with the lid shut. A chest is the same box, let down on its curled
fingers. The villager is a set of bones of its own, all named man*, which the render controller shows only in that guise; the box waits inside, small.
"""
import math

import numpy as np

from creature_kit import FLESH, HOLD, RAMPS, Creature, add, chain, fast, flesh, flip, late, mix, over, painted, ramp, scaled, shade, smooth, stamp, step, straight, track, wave

ramp("wood", "abcdfn", "#1c1913 #2e281e #443b2c #594f3b #6e634b #83775b")
ramp("brass", "stuvxy", "#1e1c14 #3b3627 #59513a #776d4e #948963 #b1a681")
ramp("robe", "νξοπρσ", "#1f1a1c #322a2b #473c3b #5b4f4a #6f6259 #83766a")
ramp("skin", "τυφχψω", "#3a2f2b #5b4b43 #7b695c #988472 #b19c87 #c6b49f")

CORNER = {"arm_fl": (1, -1), "arm_fr": (-1, -1), "arm_bl": (1, 1), "arm_br": (-1, 1)}  # side (1 = left), end (-1 = front)
ALL = tuple(CORNER)
TONGUE = tuple(f"tongue{i}" for i in range(1, 7))
UPPER = FORE = 12  # equal, so that an arm folds flat inside the box

# Stance, written for the left side: wrist, side the elbow bends to, hand (pitch, yaw outwards, roll)
STANCE = {
    "arm_fl": dict(at=(13.5, 1, -11), bend=(0.55, 1, -0.1), hand=(0, 24, 0)), "arm_fr": dict(at=(12.5, 1, -12.5), bend=(0.55, 1, -0.1), hand=(0, 14, 0)),
    "arm_bl": dict(at=(12.5, 1, 11.5), bend=(0.6, 1, 0.1), hand=(0, 128, 0)), "arm_br": dict(at=(13.5, 1, 10), bend=(0.6, 1, 0.1), hand=(0, 116, 0)),
}
K = Creature("mimic", sheet=(128, 128), bounds=(6, 4, (0, 1.4, 0)), stances=STANCE,
             limbs={n: ((f"{n}1", f"{n}2", f"hand_{n[4:]}"), (UPPER, FORE), s) for n, (s, _) in CORNER.items()})
stance = K.stance

# ================================================================ paint


def tone(name, levels):
    """Levels 0 (dark) to 5 (light) on a ramp."""
    letters = RAMPS[name][0]
    return stamp(["".join(letters[int(max(0, min(5, round(float(v)))))] for v in row) for row in levels])


def boards(seed, joints=(), light=3.2, marks=(), around=None):
    """Planks whose grain runs like muscle: long strands that lie close together at both ends and part in the middle.
    A dark border and dark joints between the planks, as every chest has. marks: (stamp, x, y) laid over it. around: the strands run round this point."""
    def paint(w, h):
        v = np.full((h, w), 1.5)
        ends = [0, *joints, h - 1]
        for top, end in zip(ends, ends[1:]):
            mid = (top + end) / 2
            for y in range(top + 1, end):
                for x in range(1, w - 1):
                    if around:
                        f = 1.15 * math.hypot((x - around[0]) * 0.62, y - around[1])
                    else:
                        f = (y - mid) / (0.4 + 0.6 * math.sin(math.pi * x / (w - 1))) + 0.5 * math.sin(0.45 * x + seed)
                    v[y, x] = light + 1.15 * math.sin(f * 1.75 + seed) + (0.5 if y == top + 1 else 0) - (0.4 if y == end - 1 else 0) - (0.5 if x in (1, w - 2) else 0)
        v[0], v[h - 1] = 1.6, 1.0
        px = tone("wood", v)
        for rows, x, y in marks:
            px = over(px, rows, (x, y))
        return px
    return paint


# brass brackets, by the corner they sit in (top left, top right, bottom left, bottom right)
CAP = {"tl": "xyvv yv__ v___ u___", "tr": "vvyx __vy ___v ___u", "bl": "u___ v___ yv__ xvuu", "br": "___u ___v __vy uuvx"}
SMALL = {"tl": "xyv y__ v__", "tr": "vyx __y __v", "bl": "v__ y__ xvu", "br": "__v __y uvx"}


def rim(w, h):
    """The edge of the box from above: a line of gum around a hole."""
    return stamp(["".join("43453"[(x + 2 * y) % 5] if x in (0, w - 1) or y in (0, h - 1) else "." for x in range(w)) for y in range(h)])


def throat(w, h):
    """The floor of the mouth sinks into the dark."""
    return tone("mouth", [[math.hypot(x - (w - 1) / 2, (y - (h - 1) / 2) * 1.1) * 0.62 - 0.5 + 0.7 * math.sin(2.1 * x + 0.9 * y) for x in range(w)] for y in range(h)])


def gums(at):
    """An inner wall: gum along the edge, wet flesh below it, then nothing."""
    return lambda w, h: shade(w, h, "mouth", 4.4, 0, FLESH, at, over=("454454445454"[:w] + " " + "343L43L43L34"[:w]))


PALATE = """
HHIIJJJJIIHH HIJKKJJKKJIH IJKLKJJKLKJI HIIJJIIJJIIH IJKLLKKLLKJI JKLMLKKLMLKJ
IIJJKJJKJJII JKLMLKKLMLKJ JKLLMKKMLLKJ IJJKKJJKKJJI KLMLLKKLLMLK 454454454454"""


def cloth(seed, top, bottom, seam=0, fray=False):
    """Folds that fall straight down. seam -1 / 1: a dark edge on the left / right, where the robe opens."""
    def paint(w, h):
        v = [[top + (bottom - top) * y / max(1, h - 1) + 0.95 * math.sin(1.75 * x + seed + 0.16 * y) for x in range(w)] for y in range(h)]
        px = tone("robe", v)
        if seam:
            px = over(px, ["ν" if y % 4 else "ξ" for y in range(h)], (0 if seam < 0 else w - 1, 0))
        if fray:
            px = over(px, ["".join("_." [(x * 5 + int(seed)) % 3 == 0] for x in range(w))], (0, h - 1))
        return px
    return paint


def skin(top, bottom, at=(0, 0), marks=None):
    return painted("skin", top, bottom, FLESH, at, marks)


# ================================================================ the body, bone by bone

UP_FRONT = "kllkllklkllk mll.ml.ll.ml ml..m..ml..m .m..m..m...m ....m..m.... ....m......."
UP_SIDE = "kllklkllklk ml.l.ml.l.m m..m.m..m.. ...m.....m. ...m......."
UP_BACK = "lkllklklkl .l.m.lm..l ...m..m..m"
LOW_FRONT = "..m......... ..m...m..m.. m.lm..l..l.m l.lkm.lm.lml klkklklklkkl"
LOW_SIDE = ".m....m.... .l.m..l.m.m ml.lm.lml.l klklkklklkl"
LOW_BACK = "...m....m. m..l.m..lm lkllklklkl"


def build():
    """All bones with their cubes and painted faces. Limb rests are filled in later by the solver."""
    K.bone("root", None, (0, 0, 0))
    K.bone("body", "root", (0, 14, 0))
    K.bone("box", "body", (0, 14, 0))

    # ---- the chest: 14 x 14 x 14 when it sits, one unit of it fingers
    K["box"].cube(
        (-7, 10, -7), (14, 8, 14),
        north=boards(0.4, (), 3.6, ((SMALL["bl"], 0, 5), (SMALL["br"], 11, 5)), around=(6.5, 3)),
        south=boards(2.1, (), 3.5, marks=((SMALL["bl"], 0, 5), (SMALL["br"], 11, 5), ("vy uv tu", 3, 0), ("yv vu ut", 9, 0), ("12210", 5, 4))),
        west=boards(3.3, (), 3.5, marks=((SMALL["bl"], 0, 5), (SMALL["br"], 11, 5), ("yvvy x__u ttts", 5, 2))),
        east=boards(4.6, (), 3.5, marks=((SMALL["bl"], 0, 5), (SMALL["br"], 11, 5), ("yvvy x__u ttts", 5, 2))),
        up=rim, down=boards(1.2, (4, 9), 1.6))
    K["box"].cube((-6, 11, -6), (12, 7, 12), north=gums((0, 0)), south=gums((5, 1)), east=gums((9, 2)), west=gums((3, 3)), down=throat)
    K.bone("lid", "box", (0, 18, 7)).cube(
        (-7, 18, -7), (14, 5, 14),
        north=boards(4.4, (), 3.7, ((SMALL["tl"], 0, 0), (SMALL["tr"], 11, 0))),
        south=boards(0.9, (), 3.6, ((SMALL["tl"], 0, 0), (SMALL["tr"], 11, 0), ("xv vu", 3, 3), ("vx uv", 9, 3))),
        west=boards(1.9, (), 3.6, ((SMALL["tl"], 0, 0), (SMALL["tr"], 11, 0))), east=boards(2.8, (), 3.6, ((SMALL["tl"], 0, 0), (SMALL["tr"], 11, 0))),
        up=boards(2.4, (5, 9), 3.7, ((CAP["tl"], 0, 0), (CAP["tr"], 10, 0), (CAP["bl"], 0, 10), (CAP["br"], 10, 10), ("122321", 4, 5), ("12321", 6, 9))), down=rim)
    K["lid"].cube((-6, 18, -6), (12, 4, 12), north=gums((2, 5)), south=gums((7, 0)), east=gums((1, 4)), west=gums((6, 2)), up=PALATE)
    K["lid"].cube((-1, 16.8, -8.3), (2, 3, 1), north="yx xv ut", west="v u t", east="v u t", south="uu tt ss", up="xv", down="ts")  # the hasp
    K["lid"].cube((4, 16.4, -7.8), (1, 2, 1), side="l m", up="k", down="m")  # one tooth too many

    # ---- teeth: two rows above, two below, none like its neighbour
    K.bone("teeth_up", "lid", (0, 18, 0))
    K["teeth_up"].cube((-6, 12.5, -5.5), (12, 6, 0), north=UP_FRONT, south=flip(stamp(UP_FRONT))).cube((-5, 15.5, -4.1), (10, 3, 0), north=UP_BACK, south=flip(stamp(UP_BACK)))
    K.bone("teeth_low", "box", (0, 17.5, 0))
    K["teeth_low"].cube((-6, 17.5, -5.8), (12, 5, 0), north=LOW_FRONT, south=flip(stamp(LOW_FRONT))).cube((-5, 17.5, -4.5), (10, 3, 0), north=LOW_BACK, south=flip(stamp(LOW_BACK)))
    for s in (1, -1):
        K["teeth_up"].cube((5.4 * s, 13.5, -5.5), (0, 5, 11), west=UP_SIDE, east=flip(stamp(UP_SIDE)))
        K["teeth_low"].cube((5.7 * s, 17.5, -5.5), (0, 4, 11), west=LOW_SIDE, east=flip(stamp(LOW_SIDE)))
    for x, h in ((-5.9, 6), (4.8, 5), (1.2, 4)):
        K["teeth_up"].cube((x, 18.2 - h, -6.1), (1, h, 1), side=" ".join("klllmm"[-h:]), down="m")
    for x, h in ((-5.4, 4), (4.6, 5), (-2.2, 3)):
        K["teeth_low"].cube((x, 17.6, -6.3), (1, h, 1), side=" ".join("mmllkk"[:h]), up="m")

    # ---- the lock is an eye
    K["box"].cube((-3, 11.4, -8), (6, 6, 1), north="txyyxt vussuv usaasu usaasu tussut ststst", west="x v u u t s", east="x v u u t s", up="uxyyxu", down="sttsts")
    K.bone("eye", "box", (0, 14.3, -8)).cube((-2, 12.3, -8.4), (4, 4, 1), north="kkkk lmml mmmm lmml", west="k l k j", east="k l k j", up="kllk", down="jkkj")
    K.bone("pupil", "eye", (0, 14.3, -8.5)).cube((-1, 13.3, -8.55), (2, 2, 0), north="vx tu").cube((-0.5, 13.3, -8.65), (1, 2, 0), north="p p")
    K.bone("eyelid_up", "eye", (0, 16.4, -8.4)).cube((-2, 13.4, -8.8), (4, 3, 1), north="vyyv uxxu saas", west="v u s", east="v u s", up="xyyx", down="ssss")
    K.bone("eyelid_low", "eye", (0, 12.2, -8.4)).cube((-2, 12.3, -8.7), (4, 1, 1), north="tuut", west="t", east="t", up="ssss", down="ssts")

    # ---- the tongue, and what it holds out to you
    y = 13
    for i, (name, w, h) in enumerate(zip(TONGUE, (5, 5, 4, 4, 3, 3), (3, 3, 2, 2, 2, 1))):
        z = 3 - 5 * i
        rows = {5: "JLKLJ KMLMK", 4: "KLLK LMML", 3: "KLK LML"}[w].split()
        K.bone(name, TONGUE[i - 1] if i else "box", (0, y, z)).cube(
            (-w / 2, y - h / 2, z - 5), (w, h, 6), up=[rows[(j + i) % 2] for j in range(6)], down=painted("mouth", 3, 2, FLESH, (i, 0)),
            side=painted("mouth", 4, 2, FLESH, (i * 3, 1)), north=painted("mouth", 4, 2), south=painted("mouth", 2, 1))
    K.bone("tip", "tongue6", (0, y, -27))
    K.bone("gem", "tip", (0, y, -28), (0, 45, 0)).cube(
        (-2, y - 1, -30), (4, 2, 4), up="oggw eogg eeog reeo", down="reeo eeog eogg oggw", north="oggo reer", south="eoge reer", east="ogge reer", west="egwg reeo")
    K["gem"].cube((-1, y - 1.5, -29), (2, 3, 2), up="gw og", down="og ge", side="og eo re")

    # ---- four thin arms with real fingers
    for (n, (s, end)), k in zip(CORNER.items(), (0, 7, 13, 18)):
        tag, x, z = n[4:], 6 * s, 4.5 * end
        K.bone(f"sh_{tag}", "body", (x, 11.5, z))
        K.bone(f"joint_{tag}", f"sh_{tag}", (x, 11.5, z)).cube((x - 2, 9.5, z - 2), (4, 3, 4), side=flesh(4, 2, (k, 1)), up=flesh(3, 3), down=flesh(2, 1, (k, 3)))
        K.bone(f"{n}1", f"sh_{tag}", (x, 11.5, z)).cube((x - 1, -0.5, z - 1), (2, 12, 2), side=flesh(4, 3, (k, 0)), up=flesh(4, 4), down=flesh(1, 1))
        K.bone(f"{n}2", f"{n}1", (x, -0.5, z)).cube((x - 1, -12.5, z - 1), (2, 12, 2), side=flesh(5, 3, (k + 4, 5)), up=flesh(4, 4), down=flesh(1, 1))
        K[f"{n}2"].cube((x - 1.5, -2, z - 1.5), (3, 3, 3), side=flesh(5, 3, (k + 2, 3)), up=flesh(5, 4), down=flesh(2, 1))
        hand = K.bone(f"hand_{tag}", f"{n}2", (x, -12.5, z)).cube(
            (x - 1.5, -13.5, z - 3), (3, 2, 4), up="232 343 454 343", north=flesh(3, 1), south=flesh(3, 2), west="3443 1221", east="3443 1221", down=flesh(1, 0))
        tips = K.bone(f"fing_{tag}", f"hand_{tag}", (x, -13, z - 6))
        for dx in (-1.8, -0.5, 0.8):
            hand.cube((x + dx, -13.5, z - 6), (1, 1, 3), up="4 5 3", down="1 1 1", west="343", east="343", north="3", south="2")
            tips.cube((x + dx, -13.5, z - 8), (1, 1, 2), up="3 m", down="1 j", west="k3", east="3k", north="l", south="2")
        hand.cube((x - 0.5 + 2.1 * s * end, -13.5, z - 3.6), (1, 1, 3), up="3 4 l", down="1 1 1", west="334", east="433", north="l", south="2")

    # ---- the villager: a robe in two halves, a mask for a face, arms with one joint too many, no feet
    K.bone("man", "root", (0, 0, 0)).cube((-4, 0, -4.6), (3, 2, 2), up="343 454", north="434 212", south="212 101", side="34 12")
    K["man"].cube((1, 0, -4.6), (3, 2, 2), up="343 454", north="434 212", south="212 101", side="34 12")
    for s, tag in ((1, "l"), (-1, "r")):
        out, seam = ("west", -1) if s == 1 else ("east", 1)
        half = K.bone(f"man_robe_{tag}", "man", (4.5 * s, 12, 3.5))
        half.cube((0 if s == 1 else -4, 11, -3), (4, 11, 6), north=cloth(1.0 * s, 4, 2.6, seam), south=cloth(2.0 + s, 3.4, 2.2, -seam), up=cloth(3, 3.6, 3), **{out: cloth(4.0 + s, 3.6, 2.4)})
        half.cube((0 if s == 1 else -5, 2, -4), (5, 10, 8), north=cloth(5.0 * s, 3.8, 1.2, seam, True), south=cloth(1.4 + s, 3, 1, -seam, True), up=cloth(2, 3, 3.6), **{out: cloth(2.0 - s, 3.4, 1, 0, True)})
    K.bone("man_head", "man", (0, 22, 0)).cube(
        (-4, 22, -4), (8, 10, 8), up=cloth(1, 3.6, 3), down=skin(2, 1), north=skin(2, 1),
        west=lambda w, h: over(skin(3, 2, (4, 1))(w, h), ["πρπορπορ", "οπορπορπ", "ξοπξοπξο", "νξνξξνξν"]), east=lambda w, h: over(skin(3, 2, (9, 2))(w, h), ["ρπορπορπ", "πορπορπο", "οξοπξοπξ", "νξνξξνξν"]),
        south=lambda w, h: over(skin(3, 2)(w, h), ["πρπορπορ", "οπορπορπ", "ξοπξοπξο", "οξοπξοπξ", "ξοξοξοξο", "νξνξξνξν"]))
    K.bone("man_face", "man_head", (0, 23, -4)).cube(
        (-4, 22.4, -5), (8, 9, 1), north=["χψψψψψψχ", "ψωωωωωωψ", "χψφφφφψχ", "ψmpψψpmψ", "χψφψψφψχ", "χψψφφψψχ", "φτψψψψτφ", "χφττττφχ", "φχχχχχχφ"], side=skin(1, 0), south=None, up="φφφφφφφφ", down="ττττττττ")
    K["man_face"].cube((-1, 21.4, -7), (2, 5, 2), north="φχ φψ φψ φχ υφ", west="φχ υφ υφ υφ τυ", east="χφ φυ φυ φυ υτ", up="ψψ χχ", down="υτ τυ")
    K["man_face"].cube((-3, 28.6, -5.6), (6, 1, 1), north="babbab", west="b", east="b", up="bcbbcb", down="aaaaaa")
    K.bone("man_lid_l", "man_face", (2, 28.4, -5.1)).cube((1, 27.4, -5.1), (2, 1, 0), north="φχ")
    K.bone("man_lid_r", "man_face", (-2, 28.4, -5.1)).cube((-3, 27.4, -5.1), (2, 1, 0), north="χφ")
    K.bone("man_arms", "man", (0, 19.5, 0), (-44, 0, 0)).cube((-4, 11.5, -2), (8, 3, 4), north=cloth(1, 4, 2), south=cloth(4, 3, 2), up=cloth(2, 4, 3), down=cloth(3, 2, 1))
    for s, tag, lean in ((1, "l", (56, 0, 10)), (-1, "r", (30, 0, -8))):
        K["man_arms"].cube((4 if s == 1 else -7, 11.5, -2), (3, 9, 4), side=cloth(2.0 * s, 4, 2), up=cloth(1, 4, 4), down="ννν νξν νξν ννν")
        K.bone(f"man_hand_{tag}", "man_arms", (5.5 * s, 12, 0), lean).cube((5.5 * s - 1, 3.5, -1), (2, 9, 2), side=lambda w, h: over(skin(4, 3, (3 * s + 4, 0))(w, h), ["ωψ", "υφ", "χψ", "φυ", "υτ"], (0, 4)), down="τυ υτ")


# ================================================================ motion

DOWN = 9      # the body comes down by this much to sit as a chest
STRIDE = 24   # units the body travels in one cycle of the walk; the client entity divides by the same number
LURE = (-78, 6, 24, 36, 48, 44)       # the tongue stands up out of the mouth and lets the gem hang in front of it
IN = {f"sh_{n[4:]}": {"position": (-0.5 * s, 0.2, -2.6 * end)} for n, (s, end) in CORNER.items()} | {f"joint_{n[4:]}": {"scale": (0, 0, 0)} for n in ALL}
CURL = {f"fing_{n[4:]}": {"rotation": (152, 0, 0)} for n in ALL}


def seat(h=0.0):
    """The body h units above the place where it sits as a chest. Awake it is DOWN."""
    return {"body": {"position": (0, h - DOWN, 0)}}


def folded(h=0.0, out=0.0):
    """The hands under the shut box; only the knuckles stick out at its corners. `out` pushes them further."""
    return {n: dict(at=(4.9, 1.95 + h, (1.9 + out) * end), bend=(-0.66, 0.55, -0.52 * end), hand=(0, 0 if end < 0 else 180, 0)) for n, (_, end) in CORNER.items()}


def unfold(h, u, to=None):
    """Hands on the way from the box (0) to the ground outside (1)."""
    away = folded(h)
    out = {}
    for n in ALL:
        p = mix(away[n], (to or {}).get(n) or stance(n), u)
        p["at"] = (p["at"][0], p["at"][1] + 5 * math.sin(math.pi * min(1, max(0, u))), p["at"][2])
        out[n] = p
    return out


def tuck(u):
    """Shoulders drawn in and fingers curled (1), or out and flat (0)."""
    return scaled(add(IN, CURL), u)


def maw(gape, tongue=1.0, bends=LURE, t=0.0, sway=0.0, teeth=1.0):
    """The lid stands open by so many degrees. tongue: its size, 0 = not there."""
    return add(chain(TONGUE, bends, t, sway, 2.6, 0.13), {
        "lid": {"rotation": (-float(gape), 0, 0)}, "tongue1": {"scale": (float(tongue),) * 3},
        "teeth_up": {"scale": (1, float(teeth), 1)}, "teeth_low": {"scale": (1, float(teeth), 1)}})


def eye(gape, big=1.0, look=(0.0, 0.0)):
    gape, big = float(gape), float(big)
    return {"eye": {"scale": (big, big, 1)}, "eyelid_up": {"scale": (1, 1 - 0.82 * gape, 1)}, "eyelid_low": {"scale": (1, 1 - 0.6 * gape, 1)}, "pupil": {"position": (float(look[0]), float(look[1]), 0)}}


OPEN = 0.8   # the upper lid hangs a little: it looks at you, and it is not impressed
WIDE = 1.45  # the eye swells when it is awake
GAPE = 70    # how far the lid stands open when it waits; it flies open much wider before every bite


def breath(t, start, long=1.7, high=2.2):
    u = (t - start) / long
    return high * math.sin(math.pi * u) ** 2 if 0 < u < 1 else 0.0


def sit(t):
    """A chest. Every five seconds the lid lifts by half a unit; once in a while the lock looks round."""
    body = add(seat(), tuck(1), maw(sum(breath(t, b) for b in (1.5, 6.5, 11.5)), 0), eye(track(t, (9.0, 0), (9.12, 0.34), (9.8, 0.34), (9.95, 0)), 1, (track(t, (9.2, 0), (9.32, -0.8), (9.5, -0.8), (9.6, 0.8)), 0)))
    return body, folded()


def trick(t):
    """The real one among its copies: it cannot hold its breath, and it has to look."""
    look = (track(t, (1.5, -0.9), (1.68, 0.9), (1.86, 0.9), (2.0, -0.6)), 0)
    return add(seat(), tuck(1), maw(breath(t, 0.1, 1.0, 5) + breath(t, 1.35, 1.0, 5), 0), eye(track(t, (1.3, 0), (1.42, 0.7), (2.1, 0.7), (2.25, 0)), 1.1, look)), folded()


def shuffle(t):
    """One hop-slide. Eight ticks; the script moves the body."""
    u = t / 0.4
    hop = math.sin(math.pi * u)
    body = add(seat(1.5 * hop), tuck(1), maw(3 * hop, 0), eye(0.45 * hop, 1, (0, 0.4)), {"body": {"rotation": (7 * math.sin(2 * math.pi * u), 0, 4 * math.sin(2 * math.pi * u))}})
    return body, folded(0.8 * hop, 2.5 * hop)


def rise(t, up, lunge, gape, shake, tongue, lid_eye):
    """What the two ways of getting up have in common."""
    h = DOWN * up
    body = add(seat(h + 1.5 * max(0, lunge) * 0), tuck(1 - up), maw(gape, tongue, LURE, t, 5), eye(lid_eye, 1 + (WIDE - 1) * up), {
        "body": {"position": (0, -2.5 * max(0, lunge), -8 * lunge), "rotation": (22 * lunge, 0, 1.6 * shake)}, "lid": {"rotation": (2.5 * shake, 0, 0)}})
    return body, unfold(h, up)


def reveal(t):
    """Twelve ticks of creaking, the bite lands on tick 14 (0.7 s), then it stands."""
    up = float(track(t, (0.12, 0), (0.52, 0.45), (0.62, 1, fast)))
    lunge = float(track(t, (0.5, 0), (0.62, -0.55), (0.7, 1, late), (0.8, 0.9), (1.1, 0)))
    gape = track(t, (0, 2), (0.5, 52, straight), (0.62, 122, fast), (0.7, 0, late), (0.75, 12), (0.8, 4), (1.05, 84), (1.2, GAPE))
    shake = wave(t, 0.09) * float(track(t, (0.05, 0), (0.2, 1), (0.58, 0)))
    return rise(t, up, lunge, gape, shake, track(t, (0.72, 0), (1.05, 1)), track(t, (0, 0), (0.12, 0.5), (0.5, 0.6), (0.6, 1)))


def snap(t):
    """The lid falls shut on a hand (tick 2) and holds it for 25 ticks, shaking it like a dog; then it gets up."""
    up = float(track(t, (1.25, 0), (1.6, 1)))
    hold = float(track(t, (0.1, 0), (0.2, 1), (1.1, 1), (1.25, 0)))
    gape = track(t, (0, 0), (0.05, 50, fast), (0.1, 6, late), (1.25, 7), (1.5, 100, fast), (1.7, GAPE))
    body, limbs = rise(t, up, 0, gape, 0, track(t, (1.35, 0), (1.7, 1)), track(t, (0, 0), (0.06, 1, fast), (1.7, 1)))
    jerk = wave(t, 0.26) * hold
    return add(body, {"body": {"position": (1.6 * jerk, 0.8 * abs(jerk), 0), "rotation": (-7 * hold, 11 * jerk, 5 * jerk)}}), limbs


def idle(t):
    """On its hands, the gem swinging before the open mouth; one hand drums its fingers."""
    b, c = wave(t, 3), wave(t, 3, 0.18)
    drum = float(track(t, (3.4, 0), (3.6, 1), (4.7, 1), (4.9, 0)))
    blink = track(t, (1.9, OPEN), (1.97, 0.05), (2.03, 0.05), (2.13, OPEN), (5.2, OPEN), (5.27, 0.05), (5.4, OPEN))
    body = add(seat(DOWN + 0.55 * b), maw(GAPE + 5 * c, 1, LURE, t, 5), eye(blink, WIDE, (0.5 * wave(t, 6), 0)), {
        "body": {"rotation": (3 + 1.4 * c, 0, 1.8 * wave(t, 6)), "position": (0.6 * wave(t, 6, 0.1), 0, 0)}, "tongue1": {"rotation": (0, 0, 7 * wave(t, 6, 0.2))}, "tongue4": {"rotation": (0, 0, 12 * wave(t, 3, 0.4))},
        "fing_fr": {"rotation": (26 * drum * max(0, wave(t, 0.3)), 0, 0)}, "teeth_low": {"scale": (1, 1 + 0.05 * c, 1)}})
    return body, {}


GAIT = {"arm_fl": 0.0, "arm_fr": 0.13, "arm_br": 0.52, "arm_bl": 0.66}


def walk(t):
    """A lope: the front hands land one after the other, the box rocks after them, the lid claps with every stride."""
    a = 2 * math.pi * t
    limbs, fingers = {}, {}
    for n, lag in GAIT.items():
        q = stance(n)
        ahead, high = step((t + lag) % 1, STRIDE, 6.5, 0.52)
        x, y, z = q["at"]
        limbs[n] = dict(at=(x - 1, y + high, z * 0.86 - ahead), hand=(-7 * high, q["hand"][1] * (1 if z < 0 else 0.6), 0))
        fingers[f"fing_{n[4:]}"] = {"rotation": (9 * high, 0, 0)}
    body = add(seat(DOWN + 1.6 * math.sin(a + 0.9)), maw(GAPE - 6 + 13 * math.sin(a - 0.5), 1, (-70, 6, 22, 32, 40, 36), t, 9 * 1.0), eye(1, WIDE), fingers, {
        "body": {"rotation": (6 + 6.5 * math.cos(a + 0.6), 3 * math.sin(a), 3.5 * math.sin(a + 0.4))}, "tongue1": {"rotation": (4 * math.sin(a - 1.2), 0, 0)}, "tongue5": {"rotation": (12 * math.sin(a - 2.4), 0, 0)}})
    return body, limbs


def bite(t):
    """Rears back with the lid flung open, and slams down. It lands on tick 11 (0.54 s)."""
    wind = float(track(t, (0, 0), (0.3, 1, fast), (0.45, 1.06), (0.54, 0, late)))
    cut = float(track(t, (0.43, 0), (0.54, 1, late), (0.64, 0.92), (0.9, 0)))
    gape = track(t, (0, GAPE), (0.3, 124, fast), (0.45, 128), (0.54, 0, late), (0.59, 11), (0.65, 2), (0.9, GAPE))
    shake = wave(t, 0.08) * float(track(t, (0.25, 0), (0.36, 1), (0.47, 0)))
    body = add(seat(DOWN + 3.2 * wind - 3.4 * cut), maw(gape, track(t, (0, 1), (0.28, 0.55), (0.42, 0.5), (0.53, 0), (0.62, 0), (0.88, 1)), LURE, teeth=1 + 0.18 * wind), eye(1, WIDE + 0.15 * wind), {
        "body": {"position": (0.4 * shake, 0, 5 * wind - 10 * cut), "rotation": (3 - 19 * wind + 23 * cut, 0, 4 * wind)}})
    limbs = {}
    for n in ("arm_fl", "arm_fr"):
        x, y, z = stance(n)["at"]
        limbs[n] = dict(at=(x + 1.5 * wind, y + 7 * max(0, wind - 0.4) * (n == "arm_fr"), z - 5 * cut), hand=(30 * wind * (n == "arm_fr"), stance(n)["hand"][1], 0))
    return body, limbs


def lash(t):
    """The tongue: rolls up and swells for 14 ticks (0.7 s), shoots out, reels in what it caught, and the jaws fall shut on tick 26 (1.3 s).
    How far it goes comes from variable.reach, see animations()."""
    load = float(track(t, (0, 0), (0.25, 1, fast), (0.66, 1.1), (0.72, 0, late)))
    out = float(track(t, (0.66, 0), (0.73, 1, fast), (1.0, 0.9), (1.2, 0)))
    gulp = float(track(t, (1.16, 0), (1.3, 1, late), (1.42, 0.8), (1.75, 0)))
    tired = float(track(t, (1.5, 0), (1.75, 1), (2.05, 1), (2.3, 0)))
    gape = track(t, (0, GAPE), (0.25, 104, fast), (0.66, 116), (0.73, 88, fast), (1.14, 118), (1.3, 0, late), (1.36, 12), (1.43, 3), (1.75, 60), (2.3, GAPE))
    shake = wave(t, 0.08) * float(track(t, (0.2, 0), (0.6, 1), (0.7, 0)))
    bends = np.array(LURE) * (1 - out) if t < 0.73 or t > 1.0 else np.zeros(6)
    body = add(seat(DOWN - 2.6 * load - 2.6 * gulp - 1.5 * tired), maw(gape, 1, bends), eye(track(t, (0, 1), (1.5, 1), (1.7, 0.45), (2.1, 0.5), (2.3, 1)), WIDE + 0.12 * load), {
        "body": {"position": (0.35 * shake, 0, 4.5 * load - 4 * out - 6 * gulp), "rotation": (3 - 9 * load + 0.8 * out + 17 * gulp + 5 * tired, 0, 1.2 * shake)},
        "tongue1": {"position": (0, 8.5 * out + 2 * load, -2 * out)}})
    limbs = {n: dict(at=(stance(n)["at"][0] + 1.5 * load, 1, stance(n)["at"][2] * (1 + 0.12 * load))) for n in ALL}
    return body, limbs


def shut(t):
    """Hands in, box down, lid shut: six ticks, and it is furniture."""
    u = float(track(t, (0, 0), (0.24, 1, late)))
    gape = track(t, (0, GAPE), (0.1, 108), (0.28, 0, late), (0.33, 8), (0.4, 0))
    h = DOWN * (1 - u)
    return add(seat(h + float(track(t, (0.24, 0), (0.3, 0.9), (0.38, 0)))), tuck(u), maw(gape, 1 - u), eye(track(t, (0, 1), (0.25, 0)), WIDE - (WIDE - 1) * u)), unfold(h, 1 - u)


BELLY = {  # hands in the air, for the box on its back: the front pair is on top now
    "arm_fl": dict(at=(13, 23, -9), bend=(1, 0.2, 0), hand=(70, 20, 0)), "arm_fr": dict(at=(12, 24, -7), bend=(1, 0.2, 0), hand=(75, 10, 0)),
    "arm_bl": dict(at=(15, 8, -13), bend=(1, 0.6, 0), hand=(30, 50, 0)), "arm_br": dict(at=(15, 9, -12), bend=(1, 0.6, 0), hand=(30, 60, 0)),
}


def found(t):
    """Caught: it goes up like a frightened cat, comes down on its back, and flails for two seconds."""
    over_ = float(track(t, (0.02, 0), (0.26, 1), (1.68, 1), (1.88, 0)))
    hop = float(track(t, (0, 0), (0.12, 15, fast), (0.28, 0, late), (0.34, 2), (0.4, 0), (1.68, 0), (1.78, 4), (1.88, 0)))
    up = float(track(t, (0.03, 0), (0.2, 1, fast)))
    rock = wave(t, 0.5) * float(track(t, (0.28, 0), (0.4, 1), (1.6, 1), (1.72, 0)))
    gape = 62 + 26 * wave(t, 0.33) if 0.3 < t < 1.66 else track(t, (0, 0), (0.08, 100, fast), (0.3, 62), (1.66, 62), (2.0, GAPE))
    standing = float(track(t, (1.66, 0), (1.88, 1)))
    # on its back: the pivot of the body lies 7 above the ground, awake it stands 14 above it, as a chest 5
    y = -DOWN * (1 - max(over_, standing)) - 7 * over_ * (1 - standing) + hop
    body = add(tuck(1 - up), maw(gape, up, (-40, 30, 30, 20, 10, 10), t, 14), eye(track(t, (0, 0), (0.05, 1, fast)), WIDE, (0.9 * wave(t, 0.37), 0.9 * wave(t, 0.29))), {
        "body": {"position": (0, y, -2 * over_), "rotation": (-90 * over_ + 6 * rock, 0, 7 * rock)}})
    limbs = {}
    for i, n in enumerate(ALL):
        p = mix(unfold(0, up)[n], BELLY[n], max(0.0, min(1.0, over_ * 1.4 - 0.2)))
        flail = up * (1 - standing) * over_
        x, py, z = p["at"]
        p["at"] = (x + 4.5 * wave(t, 0.34, i * 0.23) * flail, py + 4.5 * wave(t, 0.27, i * 0.31) * flail, z + 3 * wave(t, 0.4, i * 0.17) * flail)
        limbs[n] = mix(p, stance(n), standing)
    fingers = {f"fing_{n[4:]}": {"rotation": (40 * abs(wave(t, 0.22, i * 0.2)) * up * (1 - standing), 0, 0)} for i, n in enumerate(ALL)}
    return add(body, fingers), limbs


def stagger(t):
    """Thrown back on its heels: the lid claps shut and open, one hand slips. Sixteen ticks."""
    k = float(track(t, (0, 0), (0.09, 1, fast), (0.42, 0.75), (0.8, 0)))
    shake = wave(t, 0.09) * float(track(t, (0.05, 0), (0.12, 1), (0.6, 0)))
    gape = track(t, (0, GAPE), (0.07, 12, fast), (0.16, 70), (0.26, 30), (0.4, 78), (0.8, GAPE))
    body = add(seat(DOWN - 2.5 * k), maw(gape, 1 - 0.3 * k, LURE, t, 22 * k), eye(track(t, (0, 1), (0.05, 0, fast), (0.4, 0.1), (0.6, 1)), WIDE), {
        "body": {"position": (-2 * k + 0.6 * shake, 0, 5.5 * k), "rotation": (3 - 13 * k, 9 * k, 13 * k + 2 * shake)}, "tongue1": {"rotation": (0, 0, 40 * k)}})
    x, y, z = stance("arm_fl")["at"]
    limbs = {"arm_fl": dict(at=(x - 4 * k, y + 9 * k, z - 5 * k), hand=(60 * k, 24, 0)), "arm_br": dict(at=(stance("arm_br")["at"][0] + 4 * k, 1, stance("arm_br")["at"][2] + 3 * k))}
    return body, limbs


def choke(t):
    """Licks up the emerald (ticks 0 to 12), swallows it, and it goes down the wrong way: three seconds with everything open."""
    up = float(track(t, (0.05, 0), (0.35, 1)))
    lap = float(track(t, (0.3, 0), (0.44, 1, fast), (0.52, 1), (0.64, 0)))
    bad = float(track(t, (0.78, 0), (0.92, 1), (3.5, 1), (3.8, 0)))
    heave = wave(t, 0.42) * bad * float(track(t, (0.8, 1), (3.3, 0.6)))
    gape = float(track(t, (0, 0), (0.3, 96, fast), (0.6, 84), (0.7, 20, late), (0.78, 30), (0.92, 122, fast), (3.5, 116), (3.8, GAPE))) + 9 * heave
    bends = np.array((-52, 34, 48, 26, 8, 0)) * lap + np.array(LURE) * (1 - lap) * (1 - bad) + np.array((-84, 10, 12, 14, 16, 12)) * bad
    body = add(seat(DOWN * up - 1.5 * bad + 1.6 * heave), tuck(1 - up), maw(gape, track(t, (0.1, 0), (0.32, 1), (0.52, 1), (0.7, 0.35), (0.85, 0.35), (0.98, 1), (3.8, 1)), bends, t, 16 * bad), eye(track(t, (0, 0), (0.12, 1, fast)), 1 + (WIDE + 0.25 * bad - 1) * up, (0, 0.8 * bad)), {
        "body": {"position": (0, 0, 2 * bad - 1.5 * heave), "rotation": (3 * up + 8 * lap - 9 * bad + 7 * heave, 0, 5 * wave(t, 0.9) * bad)}, "tongue1": {"scale": (1 + 0.3 * bad * (0.5 + 0.5 * wave(t, 0.42)), 1 + 0.35 * bad, 1)}})
    limbs = unfold(DOWN * up, up)
    grab = dict(at=(3.5, 12 + 1.5 * heave, -13.5), bend=(1, -0.2, 0), hand=(75, -60, 0))  # at its own throat
    thump = dict(at=(13, 1 + 9 * max(0.0, wave(t, 0.42, 0.25)), -13), bend=stance("arm_fr")["bend"], hand=(25 * max(0.0, wave(t, 0.42, 0.25)), 14, 0))
    limbs["arm_fl"], limbs["arm_fr"] = mix(limbs["arm_fl"], grab, bad), mix(limbs["arm_fr"], thump, bad)
    return body, limbs


def fade(t):
    """Daylight: it shuts, and the box sinks into the ground as if there had never been one."""
    u = float(track(t, (0, 0), (0.3, 1)))
    sink = float(track(t, (0.32, 0), (0.88, 1, late)))
    body = add(seat(DOWN * (1 - u)), tuck(u), maw(track(t, (0, GAPE), (0.3, 0, late)), 1 - u), eye(1 - u, 1), {"root": {"scale": (1 + 0.12 * sink, 1 - 0.97 * sink, 1 + 0.12 * sink)}, "body": {"position": (0.4 * wave(t, 0.1) * (1 - sink) * u, 0, 0)}})
    return body, unfold(DOWN * (1 - u), 1 - u)


SPRAWL = {n: dict(at=(19 if end < 0 else 20, 1, 13 * end), bend=(0.5, 0.6, 0), hand=(0, 50 if end < 0 else 120, 0)) for n, (_, end) in CORNER.items()}


def die(t):
    """The arms give way, the lid is thrown right over, and the boards fall in on nothing."""
    arch = float(track(t, (0, 0), (0.12, 1, fast), (0.36, 0)))
    k = float(track(t, (0.12, 0), (0.42, 1, late)))
    crumble = float(track(t, (0.55, 0), (0.95, 1, late)))
    shake = wave(t, 0.07) * float(track(t, (0, 0), (0.1, 1), (0.5, 0)))
    body = add(seat(DOWN * (1 - k) - 0.5 * k + 5 * arch), maw(track(t, (0, GAPE), (0.12, 150, fast), (0.42, 175), (0.6, 168)), 1, np.array(LURE) * (1 - k) + np.array((-60, 40, 40, 20, 4, 0)) * k, t, 10), eye(track(t, (0, 1), (0.35, 1), (0.55, 0)), WIDE, (0, 0.8 * arch)), {
        "root": {"scale": (1 + 0.2 * crumble, 1 - 0.95 * crumble, 1 + 0.2 * crumble)}, "body": {"position": (0.5 * shake, 0, 0), "rotation": (-14 * arch, 0, 9 * arch + 5 * k)},
        "teeth_up": {"scale": (1, 1 - 0.6 * crumble, 1)}})
    return body, {n: mix(stance(n), SPRAWL[n], max(k, arch * 0.4)) for n in ALL}


def crumble(t):
    """A copy that was hit: it snaps at the hand (tick 3), and there is nothing in it."""
    gape = track(t, (0, 0), (0.08, 60, fast), (0.15, 0, late), (0.2, 14), (0.26, 3))
    fall = float(track(t, (0.24, 0), (0.6, 1, late)))
    body = add(seat(1.5 * math.sin(math.pi * min(1, t / 0.2))), tuck(1), maw(gape, 0), eye(0), {
        "root": {"scale": (1 + 0.28 * fall, 1 - 0.96 * fall, 1 + 0.28 * fall)}, "box": {"rotation": (4 * fall, 0, 9 * fall)}, "lid": {"position": (0, 1.5 * math.sin(math.pi * min(1, fall * 1.3)), 0), "rotation": (0, 16 * fall, 0)}})
    return body, folded()


SMALL_BOX = 0.27  # the box inside the robe


def man_idle(t):
    """Stands there as somebody remembers a villager: too still, the head a little too far over."""
    body = add(tuck(1), maw(0, 0), eye(0), {
        "body": {"scale": (SMALL_BOX,) * 3, "position": (0, 0, 0)}, "man_head": {"rotation": (2 * wave(t, 8), track(t, (3, 0), (3.15, 24), (5.2, 24), (5.3, 0)), 5 + 4 * wave(t, 8, 0.2))},
        "man_arms": {"rotation": (1.4 * wave(t, 4), 0, 0)}, "man_robe_l": {"rotation": (0, -1.5 - 1.5 * wave(t, 4), 0)}, "man_hand_l": {"rotation": (4 * wave(t, 4, 0.2), 0, 0)}})
    return body, folded(DOWN)


def man_reveal(t):
    """The robe comes open from chin to hem, and the mouth of the chest is behind it. Same beat as reveal: the bite lands on tick 14."""
    part = float(track(t, (0.05, 0), (0.5, 0.45), (0.62, 1, fast)))
    grow = float(track(t, (0.1, 0), (0.5, 0.45), (0.64, 1, fast)))
    lunge = float(track(t, (0.5, 0), (0.62, -0.55), (0.7, 1, late), (0.8, 0.9), (1.1, 0)))
    gone = float(track(t, (0.72, 0), (1.02, 1)))
    gape = track(t, (0, 0), (0.2, 4), (0.5, 66, straight), (0.62, 122, fast), (0.7, 0, late), (0.75, 12), (0.8, 4), (1.05, 84), (1.2, GAPE))
    s = SMALL_BOX + (1 - SMALL_BOX) * grow
    shake = wave(t, 0.09) * float(track(t, (0.05, 0), (0.2, 1), (0.58, 0)))
    body, limbs = rise(t, 1, lunge, gape, shake, track(t, (0.72, 0), (1.05, 1)), track(t, (0.2, 0), (0.45, 1)))
    man = {
        "body": {"scale": (s, s, s)}, "man": {"scale": (max(0.0, 1 - gone),) * 3, "position": (0, 0, 9 * gone)}, "man_head": {"rotation": (-85 * part, 0, 30 * part + 4 * shake), "position": (0, 0, 3 * part)},
        "man_robe_l": {"rotation": (0, -88 * part, 0), "position": (4 * part, 0, 0)}, "man_robe_r": {"rotation": (0, 82 * part, 0), "position": (-4 * part, 0, 0)}, "man_arms": {"rotation": (-70 * part, 0, 0), "position": (0, 3 * part, 0)}}
    return add(body, man, tuck(1 - grow)), {n: mix(folded(DOWN)[n], limbs[n], grow) for n in ALL}


def animations(rig):
    clips = {
        "sit": rig.bake(sit, 15, 12, True), "trick": rig.bake(trick, 2.5, 24, True), "shuffle": rig.bake(shuffle, 0.4, 30, HOLD),
        "reveal": rig.bake(reveal, 1.2, 40, HOLD), "snap": rig.bake(snap, 1.7, 30, HOLD), "idle": rig.bake(idle, 6, 20, True), "walk": rig.bake(walk, 1, 28, True),
        "bite": rig.bake(bite, 0.9, 40, HOLD), "tongue": rig.bake(lash, 2.3, 30, HOLD), "shut": rig.bake(shut, 0.4, 40, HOLD), "found": rig.bake(found, 2, 26, HOLD), "stagger": rig.bake(stagger, 0.8, 30, HOLD),
        "choke": rig.bake(choke, 3.8, 24, HOLD), "fade": rig.bake(fade, 0.9, 24, HOLD), "die": rig.bake(die, 1.0, 24, HOLD), "crumble": rig.bake(crumble, 0.6, 30, HOLD),
        "man_idle": rig.bake(man_idle, 8, 20, True), "man_reveal": rig.bake(man_reveal, 1.2, 40, HOLD),
    }
    clips["walk"]["anim_time_update"] = "variable.walk"
    for name in ("sit", "idle", "man_idle"):
        clips[name]["anim_time_update"] = "variable.t"
    for side, period in (("l", 3.7), ("r", 5.3)):  # two eyes that never agree on when to blink
        clips["man_idle"]["bones"][f"man_lid_{side}"] = {"scale": [1, f"math.mod(variable.t, {period}) < 0.16 ? 1.0 : 0.0", 1]}
    # the tongue is as long as the way to what it hits: out in 0.08 s, held, and reeled in until 1.2 s
    out = "(1.0 + (variable.reach - 1.0) * math.clamp((query.anim_time - 0.66) * 12.5, 0.0, 1.0) * math.clamp((1.2 - query.anim_time) * 3.5, 0.0, 1.0))"
    swell = "1.0 + 0.3 * math.clamp(math.sin(query.anim_time * 900.0), 0.0, 1.0) * math.clamp((0.68 - query.anim_time) * 9.0, 0.0, 1.0)"
    suck = "(1.0 - 0.45 * math.clamp(query.anim_time * 5.0, 0.0, 1.0) * math.clamp((0.73 - query.anim_time) * 16.0, 0.0, 1.0))"  # drawn in while it takes aim
    clips["tongue"]["bones"]["tongue1"]["scale"] = [f"({swell}) * {suck}", f"({swell}) * {suck}", f"{out} * {suck}"]
    clips["tongue"]["bones"]["tip"] = {"scale": [1, 1, f"1.0 / {out}"]}
    yaw, pitch = "math.clamp(query.target_y_rotation, -60.0, 60.0)", "math.clamp(query.target_x_rotation, -35.0, 35.0)"
    clips["look"] = {"loop": True, "bones": {  # the box turns on its hands, and the pupil is there first
        "box": {"rotation": [f"{pitch} * 0.35", f"{yaw} * 0.55", 0]},
        "pupil": {"position": ["math.clamp(query.target_y_rotation, -45.0, 45.0) * -0.018 + math.sin(variable.t * 41.0) * 0.12", "math.clamp(query.target_x_rotation, -30.0, 30.0) * -0.016", 0]},
    }}
    clips["hurt"] = {"loop": True, "bones": {
        "body": {"position": [0, "variable.hit * -1.5", "variable.hit * 2.4"], "rotation": ["variable.hit * -7.0", 0, "math.sin(variable.hit * 540.0) * 6.0"]},
        "lid": {"rotation": ["math.sin(variable.hit * 360.0) * 26.0", 0, 0]}, "eye": {"scale": [1, "1.0 - variable.hit * 0.7", 1]}, "tongue2": {"rotation": [0, 0, "variable.hit * 34.0"]},
    }}
    return clips


def main():
    build()
    K.save(animations(K.rig()))


if __name__ == "__main__":
    main()

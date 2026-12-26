#!/usr/bin/env python3
"""Draws and rigs the Lurker (jjk:lurker): three coats, geometry and every animation come from this one file.

Original art. No random noise: a clean rerun gives the same bytes. How the kit works is written in creature_kit.py.
Run:  python3 dev/tools/make_lurker.py
"""
import math

import numpy as np
from PIL import Image

from creature_kit import HOLD, RAMPS, RP, Creature, add, bone, fast, flesh, flip, late, mix, olive, rgb, scaled, smooth, stamp, step, stone, track, wave

# Stance, written for the left side: wrist, direction of the upper limb, side the second joint bends to, hand (pitch, yaw outwards, roll)
STANCE = {
    "arm": dict(at=(13.5, 1.5, -9), up=(0.62, 0.74, 0.18), bend=(1, 0.1, 0.25), hand=(0, 12, 0)),
    "leg": dict(at=(12, 1.5, 13), up=(0.66, 0.68, 0.25), bend=(0.35, 0.1, 1), hand=(0, 24, 0)),
}
LIMBS = {  # bones, lengths of the three segments
    "arm_l": (("arm_l1", "arm_l2", "arm_l3", "hand_l"), (9, 10, 8), 1),
    "arm_r": (("arm_r1", "arm_r2", "arm_r3", "hand_r"), (9, 10, 8), -1),
    "leg_l": (("leg_l1", "leg_l2", "leg_l3", "foot_l"), (9, 11, 6), 1),
    "leg_r": (("leg_r1", "leg_r2", "leg_r3", "foot_r"), (9, 11, 6), -1),
}


def creature():
    return Creature("lurker", sheet=(128, 128), bounds=(5, 3, (0, 1, 0)), limbs=LIMBS, stances=STANCE, neck=("neck", "neck2", "head"))


K = creature()
stance = K.stance

# Three of them, so that a pack is not three copies: the heap, the scarred one with the blind eye, the overgrown one with too many eyes.
COATS = (("lurker", {}),
         ("lurker_b", {"stone": "#1c1b1a #292725 #3a3733 #4f4a43 #666057 #81796d", "moss": "#2b2816 #39351d #4b4628 #615a35 #787045 #918857", "flesh": "#1c161b #281f26 #3d2f3a #53424f #69555f #806b72"}),
         ("lurker_c", {"stone": "#1c2119 #2a3122 #3b4531 #4d5a40 #62704f #7d8c64", "moss": "#24301a #32421f #45592b #5a7237 #728c47 #8da65b"}))

# ================================================================ the body, bone by bone

def moss(rows, coat):
    """A fringe that hangs. The dry coat has lost a third of it."""
    px = stamp(rows)
    if coat == 1:
        h, w = px.shape[:2]
        px[np.array([[y > 0 and (x + 2 * y) % 3 == 0 for x in range(w)] for y in range(h)])] = 0
    return px


def build(K, coat=0):
    """All bones with their cubes and painted faces. Limb rests are filled in later by the solver. Every coat has the same faces, only painted differently."""
    def by(*coats):
        return coats[coat]

    K.bone("root", None, (0, 0, 0))
    K.bone("body", "root", (0, 9, 2))

    # ---- torso: ribs under a broken shell, a waist that is far too thin
    ribs = "344344343 341341341 413413412 413412412 132131121 021010010"
    K.bone("chest", "body", (0, 9, 2), (8, 0, 0))
    K.bone("ribs", "chest", (0, 9, -2)).cube(
        (-5, 6, -7), (10, 6, 9),
        up="0123lk3210 0123kj3210 0123lk3210 0122kj2210 0123lk3210 0123kj3210 0122lk2210 0113kj3110 0012lk2100",
        down="0012442100 1223553221 0112442110 1223553221 0112442110 1223553221 0112442110 1223443221 0111331110",
        west=ribs, east=flip(stamp(ribs)), north=flesh(3, 0, (3, 2)), south=flesh(3, 0, (9, 5)))
    # the rib cage lies inside the flesh and comes through it when it breathes in, see `dressed`
    cage = ".l.l.l.l. .l.l.l.l. .k.k.k.k. k.k.k.k.. j.j.j.j.. i...i...."
    K.bone("cage", "chest", (0, 9, -2.5)).cube(
        (-5, 6, -7), (10, 6, 9), west=cage, east=flip(stamp(cage)),
        down="....ll.... .jkkllkkj. ....ll.... .jkkllkkj. ....kk.... .jkkkkkkj. ....kk.... .ijj..jji. ..........")
    K.bone("plate_l", "chest", (1, 12, -3), (0, 0, 9)).cube(
        (0.5, 11.5, -8), (6, 2, 8),
        up=by("CDDDCB DEEDDC DEEEDC CDDDCB BBCDEX DDBBWY DEEDXY EEEEDX", "CDDDCB DEEDhC DEEhlC CDhlkB BBhkEC DDBBCD DEEDCC EEEEDC", "XYXDCW YZYXDX XYZYXC WXYXCW XWXDXY YXWBWZ ZYXDXY YZYEXX"),
        north="XDEEXW WCDBWV", south="CDDCBB ABBAAA", west="YXEEDDCC WVCBBCBA", east="CCDDEEDX ABBABBCV", down=stone(1, 0))
    K.bone("plate_r", "chest", (-1, 12, -2), (0, 0, -7)).cube(
        (-6, 11.5, -6), (5, 2, 7),
        up=by("BCCDC CDDED XDDEC YXDCB YDDDD XEEED DEEDD", "BCCDC CDDED BhDEC ClhCB CklhD CEklD DEEkD", "WXXDW XYYXD XYZYC YZYXW YXYDX XYXXD YXXDX"),
        north="DEFED BCDCB", south="BCDDC ABBBA", west="DEDDCCB BBCBBAA", east="BCXYDEE ABWVCDC", down=stone(1, 0))
    K.bone("pebble_a", "plate_l", (3.5, 13.4, -4.5), (0, 24, 0)).cube((2.5, 13.4, -5.5), (2, 1, 2), up="FE ED", north="DC", south="CB", west="ED", east="CD", down="BB BB")
    K.bone("pebble_b", "plate_r", (-3.5, 13.4, -2), (0, -18, 0)).cube((-4.5, 13.4, -2.5), (2, 1, 1), up="EF", north="CD", south="BC", west="D", east="E", down="BB")
    # what stands on its back tells one from the other: rubble, a broken slab, a tuft of weed
    K.bone("crest", "chest", (-0.5, 12.5, -2.5), (-12, 12, 9)).cube(
        (-2, 12.5, -3.5), (3, 5, 2),
        north=by("... ... ... .CD DEC", "..F .DE CDE CDD BCD", "Z.. Y.Z YXY XYX WXW"), south=by("... ... ... DC. CED", "F.. ED. EDC DDC DCB", "..Y Z.Y YXX XYX WXV"),
        west=by(".. .. .. .C CD", "F. ED DD DC CB", ".Z Y. XY YX WX"), east=by(".. .. .. C. DC", ".F DE DD CD BC", "Z. .Y YX XY XW"))
    fringe = moss("ZYXYZYX YXWXYXW XW.WX.V W..V.W. V..U.V. U....U.", coat)
    K.bone("moss_l", "plate_l", (6.6, 11.9, -3)).cube((6.6, 5.9, -6.5), (0, 6, 7), west=fringe, east=flip(fringe))
    fringe = moss("YZXYXY XW.XWX W..W.V V..V.U U.....", coat)
    K.bone("moss_r", "plate_r", (-6.1, 11.9, -2)).cube((-6.1, 6.9, -5), (0, 5, 6), east=fringe, west=flip(fringe))
    K.bone("waist", "body", (0, 9, 2), (-9, 0, 0)).cube(
        (-2.5, 7, 1), (5, 4, 7),
        up="12k21 23l32 12j21 23k32 12l21 23j32 12k21", down="01210 12321 01210 12321 01210 12321 01110",
        west="4443344 3242324 2131213 1020102", east=flip(stamp("4443344 3242324 2131213 1020102")), north=flesh(2, 0), south=flesh(2, 0))
    K["waist"].cube((-1, 10.5, 2.5), (2, 2, 4), up="ml .. .. lm", west="k..l j..k", east="l..k k..j", north="ml kj", south="lk ji")  # two vertebrae
    K.bone("hips", "waist", (0, 9, 7), (-6, 0, 0)).cube(
        (-4, 6, 7), (8, 6, 5),
        west="34432 45431 34321 23210 12100 01000", east=flip(stamp("34432 45431 34321 23210 12100 01000")),
        south="23433432 34322343 23200232 12100121 11000011 00000000", north=flesh(1, 0), up=flesh(3, 2, (4, 1)), down=flesh(1, 0))
    K["hips"].cube(
        (-3.5, 11.5, 6.5), (7, 2, 5),
        up="CDDDCWV DEEDDXW DEEEDDC CDDDCCB BXYYXCB", north="DEEDDXW BCCBBWV", south="CDXYWDC ABVWVBA", west="DEEDC BBCBA", east="WXEDC VWCBB", down=stone(1, 0))
    fringe = moss("YXZYXYZ XWYX.XY W.XW.WX V.W..V. U.V..U. ..U....", coat)
    K.bone("moss_h", "hips", (0, 12.2, 12.1)).cube((-3.5, 6.2, 12.1), (7, 6, 0), south=fringe, north=flip(fringe))

    # ---- neck and head: a flat skull, a jaw one size too big
    K.bone("neck", "chest", (0, 9.5, -6), (24, 0, 0)).cube(
        (-2, 7.5, -10), (4, 4, 5), up="1k21 2l32 1k21 2l32 1j21", west="34343 23232 12121 01010", east="43434 32323 21212 10101", down=flesh(1, 0), north=flesh(2, 1), south=flesh(1, 0))
    K.bone("neck2", "neck", (0, 9.5, -9.5), (8, 0, 0)).cube(
        (-1.5, 8, -14), (3, 3, 5), up="1k2 2l3 1k2 2l3 1j2", west="43434 32323 10101", east="34343 23232 01010", down=flesh(1, 0), north=flesh(1, 1), south=flesh(1, 0))
    K.bone("head", "neck2", (0, 9.5, -13), (-36, 0, 0)).cube(
        (-5, 8, -22), (10, 5, 9),
        north="3443344554 4543234554 4542210001 1013343343 0010001000",
        west=by("455443322 344554432 233445321 233321210 011010100", "4554k3322 3445j4432 2334k5321 2333h1210 011010100", "455443322 34o554432 2334e5321 23e321210 011010100"),
        east=by("223344554 234455443 123443332 012334321 001001010", "223k44554 2344k5443 123j43332 01h334321 001001010", "223344554 2344o5443 12e443332 01233o321 001001010"),
        south=flesh(2, 0, (5, 3)), up=flesh(2, 1),
        down="HHIIJJIIHH HIJKKKKJIH IJKLJJLKJI HIJKKKKJIH IJKLJJLKJI HIJKKKKJIH IJKLJJLKJI HIJKKKKJIH HHIJJJJIHH")
    K["head"].cube(
        (-6.5, 12, -21), (12, 3, 8),
        up=by("WVCCDDCCCCVW XWCDDDDCCDWX YXCDDDDBCDDC WCCCDDBBDDDC CDDBBBCDDEED CDEEDCCDEEED DEEEEDCCDEDD XYEEDDDXYXDD",
              "BBCCDDCCCCBC BCCDDDDCCDCB CBCDDDDBCDhC BCCCDDBBDhlC CDDBBBCDhlkD CDEEDCChlkED DEEEEDhlkEDD CDEEDhlkDCDD",
              "XWXCDXWCCXYW ZYXWDDXWCYZX YZYXWDDXXYZY XYXXWDBXDXYX WXXBXBCDXEXD CXWXDCXYXEXW YXXEYXCXWXDX ZYXYXWXZYXWY"),
        north=by("DEEDXYEEEEDD CDDCWXDDDDCC BCBBVBCCBBBB", "DEEDlkEEEEDD CDDlkCDDDDCC BCBhBBCCBBBB", "YZEDXYEXYEZY XYDCWXDWXDYX W.XBVBCVW.X."), south="BCCCBCCCCBBC ABBBABBBBAAB AAAAAAAAAAAA",
        west="DEEDDCDC CDDCCCCB BBVBBBAA", east="CDCDDEED BCCCCDDC AABBBVBB", down=stone(1, 0))
    K.bone("eye_big", "head", (3.5, 13.5, -20.5)).cube(
        (1, 11, -23.5), (5, 5, 2), north="reeer ewwge egoge eoggo reoer", west="er oe oe oe er", east="re eo eo eo re", up="reeer eooge", down="reeer eoooe")
    K.bone("pupil_big", "eye_big", (3.5, 13.5, -23.5)).cube((2, 13, -23.7), (3, 1, 1), all=lambda w, h: stamp(["p" * w] * h))
    K.bone("eye_mid", "head", (-3.5, 10.5, -21.2)).cube(
        (-5, 9, -23), (3, 3, 2), north=by("ewo ogo eoe", "4l4 lkl 3k3", "ewo ogo eoe"), west=by("oe go oe", "l3 k4 k3", "oe go oe"), east=by("eo og eo", "3l 4k 3k", "eo og eo"),
        up=by("eoe oge", "343 4l4", "eoe oge"), down=by("eee eoe", "232 3k3", "eee eoe"))
    K.bone("pupil_mid", "eye_mid", (-3.5, 10.5, -23)).cube((-4.5, 10, -23.2), (2, 1, 1), all=lambda w, h: stamp([("k" if w == 2 and coat == 1 else "p") * w] * h))  # a dead eye has none
    K.bone("eye_small", "head", (4.8, 9, -18)).cube((4, 8, -19), (2, 2, 2), all="eo oe")
    K.bone("jaw", "head", (0, 8.5, -14)).cube(
        (-6, 5, -24), (12, 3, 10),
        north="KLKJKKLKJKLK 344334543343 122112321121", west="KLKJKLKJIH 4443343321 2121121100", east="HIJKLKJKLK 1233433444 0011211212",
        south=flesh(2, 0), down=flesh(1, 0, (2, 4)),
        up="1HrreeerrrH1 2HreooeerIH2 2IrreerrrIH3 2IIrMMrIIJI2 3IKLMMLKIJI3 3JKMLLMKJJK3 3JKLMMLKJKJ4 4JJKLLKJKJK4 4KJJKKJJKKJ4 4KLKJKKLKJL4")
    side = stamp("....... ....... ..m...m m.l.m.l lmk.lmk")
    K["jaw"].cube((-5.5, 8, -23.4), (11, 5, 7), north="....m...... m...m.....m l...lm....m lm..lk.m..l kl.mklmk.lk", west=side, east=flip(side))
    side = stamp("..k. k.l. lkjl")  # and a second row behind the first
    K["jaw"].cube((-4.5, 7.5, -20.4), (9, 3, 4), north=".k...k..k jl.k.l.kl kljlkljlk", west=side, east=flip(side))
    side = stamp("5o55o5 4e44e4 343343")  # a sac under the jaw, flat until it calls
    K.bone("throat", "jaw", (0, 6, -18)).cube((-3, 2.6, -21), (6, 3, 6), north="45o54o 4e44e4 344343", south="454454 343434 232323", west=side, east=flip(side), down="445544 4o54o4 54e45e 4o54o4 45e54e 344443")
    K["jaw"].cube((5, 7, -24.5), (1, 6, 1), side="m m m l k j", up="m", down="j").cube((-6, 7, -24.5), (1, 4, 1), side="m l k j", up="m", down="j")
    fangs = "klkkllkklk lm.lml.lml .m..m...m."
    K["head"].cube((-5, 5, -21.6), (10, 3, 0), north=fangs, south=flip(stamp(fangs)))

    # ---- limbs: three long segments each, bark skin, stone on the joints and forearms
    for side, s in (("l", 1), ("r", -1)):
        k = 0 if s == 1 else 7  # the two sides use different pieces of the grain

        def limb(name, parent, x, y, z, size, along=0, **paint):
            w, h, d = size
            K.bone(name, parent, (s * x, y, z)).cube((s * x - w / 2, y - h + along, z - d / 2), size, **paint)

        limb(f"arm_{side}1", "chest", 5, 10, -5, (3, 10, 3), 1, side=flesh(4, 2, (k, 0)), up=flesh(4, 4), down=flesh(1, 1))
        limb(f"arm_{side}2", f"arm_{side}1", 5, 1, -5, (2, 11, 2), 1, side=olive(3, 2, (k, 3)), up=olive(4, 4), down=olive(1, 1))
        K[f"arm_{side}2"].cube((s * 5 - 2, -1, -7), (4, 4, 4), side=stone(4, 1, (k, 4), "WX_Y XWX_ _V__"), up=stone(4, 4, (k, 9), "XW__ YXW_ XW__ W___"), down=stone(1, 0))
        limb(f"arm_{side}3", f"arm_{side}2", 5, -9, -5, (3, 9, 3), 1, side=stone(4, 2, (k + 2, 1), "_X_ XWX _V_ ___ ___ ___ _W_"), up=stone(4, 4), down=stone(1, 1))
        K.bone(f"hand_{side}", f"arm_{side}3", (s * 5, -17, -5)).cube(
            (s * 5 - 2, -18.5, -8), (4, 2, 4), up="2332 3443 2342 1231", north=flesh(3, 1), south=flesh(2, 1), west=flesh(3, 1, (4, 2)), east=flesh(3, 1, (8, 2)), down=flesh(1, 0))
        for n, (dx, dz) in enumerate(((-2, 0), (-0.5, -1), (1, 0.5)), 1):
            K.bone(f"finger_{side}{n}", f"hand_{side}", (s * 5 + dx + 0.5, -17.8, -7.5 + dz)).cube((s * 5 + dx, -18.5, -12.5 + dz), (1, 1, 5), up="j k l l m", down="i i j j k", west="mllkj", east="jkllm", north="m", south="i")
        fringe = moss("YXZY XYXW W.XV V.W. U.V. ..U. ..U.", coat)
        K.bone(f"moss_a{side}", f"arm_{side}2", (s * 3.2, 0, -5), (0, 0, s * 34)).cube((s * 3.2, -7, -7), (0, 7, 4), west=fringe, east=flip(fringe))  # straight down from the elbow
        limb(f"leg_{side}1", "hips", 3.5, 9, 9.5, (4, 10, 4), 1, side=flesh(4, 1, (k + 5, 2)), up=flesh(4, 4), down=flesh(1, 1))
        limb(f"leg_{side}2", f"leg_{side}1", 3.5, 0, 9.5, (2, 12, 2), 1, side=olive(3, 2, (k + 3, 5)), up=olive(4, 4), down=olive(1, 1))
        K[f"leg_{side}2"].cube((s * 3.5 - 1.5, -1.5, 8), (3, 4, 3), side=stone(4, 1, (k + 8, 2), "X_W WXV _V_"), up=stone(4, 4, (k, 9), "XW_ YXW _X_"), down=stone(1, 0))
        limb(f"leg_{side}3", f"leg_{side}2", 3.5, -11, 9.5, (2, 7, 2), 1, side=flesh(3, 1, (k + 9, 1)), up=flesh(3, 3), down=flesh(1, 1))
        K.bone(f"foot_{side}", f"leg_{side}3", (s * 3.5, -17, 9.5)).cube(
            (s * 3.5 - 1.5, -18.5, 7), (3, 2, 4), up="232 343 232 121", side=flesh(3, 1, (k + 1, 6)), down=flesh(1, 0))
        K[f"foot_{side}"].cube((s * 3.5 - 1.5, -18.5, 4), (3, 1, 3), up="k.k l.l m.m", down="i.i j.j k.k", west="klm", east="mlk", north="m.m")  # two toes


# ================================================================ motion

STRIDE = 26  # units the body travels in one crawl cycle; the client entity divides by the same number
ALL = ("arm_l", "arm_r", "leg_l", "leg_r")
EYES = {"eye_big": 0, "eye_mid": 1, "eye_small": 2}


def eyes(big, mid=None, small=None):
    """How far each eye is open: 1 = normal, 0 = shut. Wide eyes grow in both directions."""
    out = {}
    for name, v in zip(EYES, (big, big if mid is None else mid, big if small is None else small)):
        v = float(v)
        out[name] = {"scale": (1 + max(0, v - 1) * 0.8, max(0.01, v), 1) if v > 0.05 else (0.6 if name != "eye_small" else 0.01, 0.01, 0.01)}
    return out


# ---- what hangs on it and lies on it

def value(layer, name, kind="position"):
    return np.array(layer.get(name, {}).get(kind, (0, 0, 0)), float)


def wrist(limbs, name):
    return np.array(limbs.get(name, {}).get("at", stance(name)["at"]), float)


def dressed(pose, loop=None, lag=0.12):
    """Every clip goes through here: moss hangs straight down and swings after the body, loose stones hop when the back drops away under them,
    and the ribs come through the flesh when it breathes in."""
    def most(v, top=42):
        return float(np.clip(v, -top, top))

    def whole(t):
        body, limbs = pose(t)
        old, was = pose((t - lag) % loop if loop else max(0.0, t - lag))
        go = value(body, "body") - value(old, "body")
        lean = value(body, "body", "rotation") + value(body, "chest", "rotation")
        jerk = lean - value(old, "body", "rotation") - value(old, "chest", "rotation")
        rear = value(body, "body", "rotation") + value(body, "waist", "rotation") + value(body, "hips", "rotation")
        across, along = 6 * go[0] - 0.7 * lean[2] - 0.8 * jerk[2], -5 * go[2] - 0.6 * lean[0] - 0.8 * jerk[0]
        hop = float(np.clip(-0.6 * go[1] + 0.05 * abs(jerk[2]), 0, 1.5))
        extra = {
            "moss_l": {"rotation": (most(along), 0, most(across - 0.9 * value(body, "plate_l", "rotation")[2]))},
            "moss_r": {"rotation": (most(along), 0, most(across - 0.9 * value(body, "plate_r", "rotation")[2]))},
            "moss_h": {"rotation": (most(-5 * go[2] - 0.7 * rear[0]), 0, most(6 * go[0] - 0.7 * rear[2]))},
            "pebble_a": {"position": (0, hop, 0), "rotation": (0, 8 * go[0], -14 * hop)}, "pebble_b": {"position": (0, 0.8 * hop, 0), "rotation": (0, -9 * go[0], 17 * hop)},
        }
        for side, s in (("l", 1), ("r", -1)):
            d = wrist(limbs, f"arm_{side}") - wrist(was, f"arm_{side}")
            extra[f"moss_a{side}"] = {"rotation": (most(-3.5 * d[2] + 2 * d[1]), 0, most(3.5 * s * d[0]))}
        if "cage" not in body:
            size = min(1.075, 0.955 + 3.2 * max(0.0, np.broadcast_to(body.get("ribs", {}).get("scale", 1), 3)[1] - 1))
            extra["cage"] = {"scale": (size, size, size)}
        if "throat" not in body:
            extra["throat"] = {"scale": (0.9, 0.12, 0.9)}
        return add(body, extra), limbs

    return whole


# ---- lying in wait

FOLDED = {  # the forearms lie in front of the face like a rim of stones; hands and feet are pushed into the ground
    "arm_l": dict(at=(4.6, 0.9, -18), up=(0.8, 0.12, -0.24), bend=(1, 0, -0.4), hand=(-80, 0, 0)),
    "arm_r": dict(at=(5.6, 0.7, -16.5), up=(0.84, 0.2, -0.1), bend=(1, 0.15, -0.3), hand=(-80, 0, 0)),
    "leg_l": dict(at=(5.5, 0.4, 18), up=(0.85, 0.12, -0.5), bend=(1, 0.05, 0), hand=(-80, 0, 0)),
    "leg_r": dict(at=(6.5, 0.4, 16.5), up=(0.8, 0.22, -0.55), bend=(1, 0.15, 0), hand=(-80, 0, 0)),
}
FLAT = {  # sunk into the ground up to the shell, the face under the edge of the brow
    "body": {"position": (0, -9.1, 0)}, "chest": {"rotation": (-8, 0, 2)}, "waist": {"rotation": (9, 0, 0)}, "hips": {"rotation": (6, 5, -3)},
    "neck": {"rotation": (-24, 0, 0), "position": (0, 0, 4)}, "neck2": {"rotation": (-8, 0, 0), "position": (0, 0, 4)}, "head": {"rotation": (50, 7, 3)}, "jaw": {"rotation": (30, 0, 0)},
    "plate_l": {"rotation": (4, 0, 3)}, "plate_r": {"rotation": (-3, 6, -8)},
}


def hide(t):
    """Nine seconds: two slow breaths, and once the big eye opens a slit and looks around."""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4.5)
    slit = track(t, (5.4, 0), (5.75, 0.24, fast), (7.2, 0.24), (7.35, 0.0))
    seek = track(t, (5.9, 0), (6.05, 0.9), (6.6, 0.9), (6.75, -0.8), (7.2, -0.8), (7.3, 0))
    body = add(FLAT, eyes(slit, 0, 0), {
        "ribs": {"scale": (1 + 0.03 * breath, 1 + 0.09 * breath, 1 + 0.015 * breath)},
        "plate_l": {"position": (0, 0.7 * breath, 0), "rotation": (0, 0, -3 * breath)}, "plate_r": {"position": (0, 0.6 * breath, 0), "rotation": (0, 0, 3 * breath)},
        "hips": {"rotation": (-1.2 * breath, 0, 0)}, "neck": {"position": (0, 0.25 * breath, 0)}, "pupil_big": {"position": (seek, 0, 0)},
    })
    return body, FOLDED


# ---- awake

def idle(t):
    """Six seconds on the spot: heavy breath, weight that shifts, and a head that rolls over while the eyes stay on the prey."""
    breath, sway = wave(t, 1.5), wave(t, 3)
    roll = track(t, (2.0, 0), (2.15, 24, fast), (2.6, 30), (3.1, 148), (4.1, 156), (4.22, -14, fast), (4.45, 0))
    shiver = wave(t, 0.09) * (1.6 if 3.1 < t < 4.1 else 0)
    tap = track(t, (0.7, 0), (0.82, 1), (0.94, 0), (1.02, 0.7), (1.12, 0), (4.9, 0), (5.0, 1), (5.1, 0))
    blink = track(t, (1.3, 1), (1.36, 0), (1.45, 1), (4.2, 1), (4.26, 0.1), (4.36, 1.2), (4.7, 1))
    body = add(eyes(blink, track(t, (1.34, 1), (1.4, 0), (1.52, 1)), track(t, (3.4, 1), (3.46, 0), (3.55, 1))), {
        "body": {"position": (0.7 * sway, 0.45 * breath - 0.4, 0), "rotation": (0, 0, 1.6 * sway)},
        "chest": {"rotation": (1.4 * breath, 1.8 * sway, 0)}, "ribs": {"scale": (1 + 0.02 * breath, 1 + 0.035 * breath, 1)}, "hips": {"rotation": (-1.5 * breath, -2.5 * sway, 0)},
        "plate_l": {"rotation": (0, 0, -3 * breath)}, "plate_r": {"rotation": (0, 0, 3 * breath)},
        "neck": {"rotation": (1.5 * wave(t, 1.5, 0.15) - 0.31 * abs(roll) - 3, 0, 0), "spin": roll * 0.25}, "neck2": {"rotation": (0, 2 * sway, 0), "spin": roll * 0.6},
        "head": {"rotation": (0.29 * abs(roll) + 3 - 2 * wave(t, 1.5, 0.25), 0, 0), "spin": roll + shiver}, "jaw": {"rotation": (4 + 3 * wave(t, 1.5, 0.3) + track(t, (3.0, 0), (3.4, 16), (4.1, 18), (4.22, -4, fast), (4.4, 0)), 0, 0)},
    })
    s = STANCE["arm"]
    return body, {"arm_l": {"hand": (track(t, (0, 0)) + 22 * tap, 12, 0)}, "arm_r": {"hand": (18 * track(t, (2.3, 0), (2.4, 1), (2.5, 0), (2.62, 1), (2.72, 0)), s["hand"][1], 0)}}


def crawl(p):
    """One cycle, played by distance. Diagonal pairs a little out of step, spine like a lizard's, elbows pumping."""
    limbs = {}
    for limb, lag in (("arm_l", 0), ("leg_r", 0.08), ("arm_r", 0.5), ("leg_l", 0.58)):
        s = STANCE[limb[:3]]
        ahead, up = step((p + lag) % 1, STRIDE, 5.5 if limb[:3] == "arm" else 4)
        k = ahead / (STRIDE * 0.3)
        x, y, z = s["at"]
        limbs[limb] = dict(
            at=(x + 1.1 * up / 5.5, y + up, z - ahead + (1 if limb[:3] == "arm" else 0)),
            up=(s["up"][0], s["up"][1] + 0.05 * up, s["up"][2] - 0.3 * k), bend=s["bend"],
            hand=(-7 * up if ahead < 0 else 4 * up, s["hand"][1], 0))
    a = 2 * math.pi * p
    bob = math.cos(2 * a - 0.6)
    body = add(eyes(1), {
        "body": {"position": (0.8 * math.sin(a), 0.7 * bob - 1.3, 0), "rotation": (1.5 * math.sin(2 * a), 0, 4.5 * math.sin(a + 0.5))},
        "chest": {"rotation": (1.5 * bob, 7 * math.cos(a), 0)}, "waist": {"rotation": (0, -9 * math.cos(a - 0.5), 0)}, "hips": {"rotation": (-2 * bob, -7 * math.cos(a - 0.9), 3 * math.sin(a))},
        "neck": {"rotation": (-26 + 2.5 * math.cos(2 * a - 1.2), -4 * math.cos(a - 0.2), 0)}, "neck2": {"rotation": (0, -3 * math.cos(a - 0.4), -2 * math.sin(a))},
        "head": {"rotation": (24 - 2.5 * math.cos(2 * a - 1.6), -2 * math.cos(a - 0.6), -4.5 * math.sin(a + 0.2))}, "jaw": {"rotation": (7 + 4 * math.cos(2 * a - 2.2), 0, 0)},
        "plate_l": {"rotation": (0, 0, -5 * math.cos(2 * a - 1.4))}, "plate_r": {"rotation": (0, 0, 5 * math.cos(2 * a - 1.0))},
    })
    return body, limbs


COILED = add(eyes(1.3, 1.25, 1.2), {  # the lying bar of each pupil turns into an upright slit: it has picked you
    "body": {"position": (0, -2.4, 4.5), "rotation": (-5, 0, 0)}, "chest": {"rotation": (-1, 0, 0)}, "waist": {"rotation": (-6, 0, 0)}, "hips": {"rotation": (-8, 0, 0)},
    "neck": {"rotation": (-26, 0, 0), "position": (0, 0, 2)}, "neck2": {"rotation": (-10, 0, 0), "position": (0, 0, 1)}, "head": {"rotation": (36, 0, 9)}, "jaw": {"rotation": (17, 0, 0)},
    "plate_l": {"rotation": (0, 0, -20), "position": (0, 1.2, 0)}, "plate_r": {"rotation": (0, 0, 18), "position": (0, 1.0, 0)}, "pupil_big": {"scale": (0.4, 3.3, 1)}, "pupil_mid": {"scale": (0.45, 2.4, 1)},
})
GATHERED = {  # hands and feet of the coil: planted, elbows folded up high
    "arm_l": dict(at=(13, 1.5, -10), up=(0.5, 0.82, 0.3), bend=(1, 0.2, 0.3), hand=(0, 18, 0)), "arm_r": dict(at=(13.5, 1.5, -8.5), up=(0.5, 0.82, 0.36), bend=(1, 0.2, 0.3), hand=(0, 22, 0)),
    "leg_l": dict(at=(11, 1.5, 12), up=(0.55, 0.8, 0.1), bend=(0.4, 0.1, 1), hand=(0, 24, 0)), "leg_r": dict(at=(11.5, 1.5, 10), up=(0.55, 0.8, 0.05), bend=(0.4, 0.1, 1), hand=(0, 24, 0)),
}


def coil(t):
    """Feet stay, everything else draws back and trembles; then the leap follows. The warning the player gets."""
    u = float(track(t, (0, 0), (0.24, 1, fast)))
    shake = wave(t, 0.075) * float(track(t, (0.2, 0), (0.45, 1)))
    body = add(scaled(COILED, u), eyes(1), {"body": {"position": (0.35 * shake, -0.4 * float(track(t, (0.24, 0), (0.5, 1))), 0)}, "jaw": {"rotation": (4 * shake, 0, 0)}, "head": {"rotation": (0, 0, 1.6 * shake)}})
    return body, {n: mix(stance(n), GATHERED[n], u) for n in ALL}


def burst(t):
    """Out of hiding: first only the eyes, then the shell breaks open and the limbs hit the ground, then the coil."""
    up = float(track(t, (0.05, 0), (0.16, 1, fast)))
    co = float(track(t, (0.18, 0), (0.33, 1)))
    shake = wave(t, 0.075) * float(track(t, (0.25, 0), (0.4, 1)))
    wide = float(track(t, (0, 0.3), (0.05, 1.4, fast), (0.2, 1.1), (0.35, 1)))
    jolt = float(track(t, (0.05, 0), (0.13, 1, fast), (0.26, 0)))
    body = add(scaled(FLAT, 1 - up), scaled({k: v for k, v in COILED.items() if k not in EYES}, co), eyes(wide * (1 + 0.3 * co)), {
        "body": {"position": (0.35 * shake, 3.5 * jolt, 0), "rotation": (-9 * jolt, 0, 0)}, "head": {"rotation": (-16 * jolt, 0, 25 * jolt + 1.6 * shake)}, "jaw": {"rotation": (30 * jolt, 0, 0)},
        "plate_l": {"rotation": (0, 0, -34 * jolt), "position": (0, 3 * jolt, 0)}, "plate_r": {"rotation": (0, 0, 30 * jolt), "position": (0, 2.4 * jolt, 0)}, "hips": {"rotation": (0, 0, -8 * jolt)},
    })
    limbs = {}
    for n, lag in zip(ALL, (0, 0.03, 0.02, 0.05)):
        v = float(track(t, (0.03 + lag, 0), (0.15 + lag, 1, fast)))
        p = mix(mix(FOLDED[n], stance(n), v), GATHERED[n], co)
        arch = 6 * math.sin(math.pi * v) if v < 1 else 0
        p["at"] = (p["at"][0], p["at"][1] + arch, p["at"][2])
        limbs[n] = p
    return body, limbs


FLYING = {
    "arm_l": dict(at=(11, 13, -25), up=(0.55, 0.62, -0.6), bend=(1, 0.5, 0), hand=(18, 8, 0)), "arm_r": dict(at=(12, 10, -24), up=(0.6, 0.5, -0.65), bend=(1, 0.4, 0), hand=(14, 14, 0)),
    "leg_l": dict(at=(8, 3, 29), up=(0.55, 0.3, 0.8), bend=(0.8, 0.5, 0), hand=(-70, 8, 0)), "leg_r": dict(at=(7.5, 5, 28), up=(0.55, 0.42, 0.75), bend=(0.8, 0.5, 0), hand=(-80, 6, 0)),
}


def leap(t):
    """Half a second in the air: hind legs push off and trail, arms and jaws open towards the prey."""
    u = float(track(t, (0, 0), (0.12, 1, fast)))
    gape = float(track(t, (0, 0.35), (0.16, 1), (0.5, 0.92)))
    fall = float(track(t, (0.2, 0), (0.5, 1)))
    grab = wave(t, 0.16) * 0.7
    body = add(scaled(COILED, 1 - u), eyes(1.18), {
        "body": {"position": (0, 1.5 * u, -2 * u), "rotation": (-16 * u + 22 * fall, 0, 3 * u)}, "waist": {"rotation": (10 * u, 0, 0)}, "hips": {"rotation": (12 * u, 0, 0)},
        "neck": {"rotation": (-14 * u - 6 * fall, 0, 0)}, "neck2": {"rotation": (-8 * u, 0, 0)}, "head": {"rotation": (12 * u - 18 * fall, 0, -10 * u)}, "jaw": {"rotation": (64 * gape, 0, 0)},
        "plate_l": {"rotation": (0, 0, -30 * u)}, "plate_r": {"rotation": (0, 0, 28 * u)},
    })
    limbs = {n: mix(GATHERED[n], FLYING[n], u) for n in ALL}
    for n, k in (("arm_l", 1), ("arm_r", -1)):
        x, y, z = limbs[n]["at"]
        limbs[n]["at"] = (x + grab * k * u, y - 9 * fall, z + 1.5 * fall)
    return body, limbs


def land(t):
    """Jaws snap shut, the body goes flat over the hands and is dragged back on its claws, then it gets up."""
    hit = float(track(t, (0, 0), (0.07, 1, fast), (0.32, 0.85), (0.6, 0)))
    drag = float(track(t, (0.05, 0), (0.16, 1, fast), (0.34, 0.8), (0.62, 0)))
    body = add(eyes(track(t, (0, 1.2), (0.08, 0.5), (0.2, 1.1), (0.5, 1))), {
        "body": {"position": (0, -3 * hit, 2.5 * drag), "rotation": (4 * hit, 0, 3 * wave(t, 0.3) * drag)}, "hips": {"rotation": (12 * hit, 0, 0)},
        "neck": {"rotation": (-34 * hit, 0, 0)}, "head": {"rotation": (20 * hit, 0, 12 * drag)}, "jaw": {"rotation": (track(t, (0, 30), (0.07, -3, late), (0.14, 10), (0.22, 0), (0.6, 5)), 0, 0)},
        "plate_l": {"rotation": (0, 0, track(t, (0, -30), (0.08, 8, late), (0.18, -8), (0.3, 0)))}, "plate_r": {"rotation": (0, 0, track(t, (0, 28), (0.09, -8, late), (0.2, 7), (0.32, 0)))},
    })
    limbs = {}
    for n in ALL:
        s = stance(n)
        arm = n[:3] == "arm"
        reach = dict(s, at=(s["at"][0] + 1.5, s["at"][1], s["at"][2] - (7 if arm else -2)), up=(s["up"][0], s["up"][1] - 0.2, s["up"][2] - (0.35 if arm else 0)))
        limbs[n] = mix(reach, s, float(track(t, (0.3, 0), (0.45 if n in ("arm_l", "leg_r") else 0.6, 1))))
        if 0.3 < t < 0.6:
            u = (t - 0.3) / (0.15 if n in ("arm_l", "leg_r") else 0.3)
            x, y, z = limbs[n]["at"]
            limbs[n]["at"] = (x, y + (2.5 * math.sin(math.pi * u) if u < 1 else 0), z)
    return body, limbs


def claw(s):
    """One arm goes up and back, the body leans away; the slash crosses the whole front and connects at 0.41 s."""
    arm, other = ("arm_l", "arm_r") if s == 1 else ("arm_r", "arm_l")

    def pose(t):
        wind = float(track(t, (0, 0), (0.26, 1, fast), (0.33, 1), (0.42, 0, late)))
        cut = float(track(t, (0.31, 0), (0.42, 1, late), (0.52, 0.9), (0.8, 0)))
        body = add(eyes(track(t, (0, 1), (0.2, 1.25), (0.6, 1.1), (0.8, 1))), {
            "body": {"position": (-1.8 * s * wind + 1.6 * s * cut, 2.6 * wind - 2.2 * cut, 2.6 * wind - 4.5 * cut), "rotation": (-11 * wind + 7 * cut, -9 * s * wind + 10 * s * cut, -9 * s * wind + 9 * s * cut)},
            "chest": {"rotation": (-9 * wind + 4 * cut, -12 * s * wind + 15 * s * cut, 0)}, "hips": {"rotation": (4 * wind, 8 * s * wind - 6 * s * cut, 0)},
            "neck": {"rotation": (9 * wind - 32 * cut, 9 * s * wind - 6 * s * cut, 0), "position": (0, 0, 2.5 * cut)}, "head": {"rotation": (8 * wind + 23 * cut, 10 * s * wind - 6 * s * cut, 0), "spin": 16 * s * wind - 14 * s * cut},
            "jaw": {"rotation": (track(t, (0, 4), (0.26, 34), (0.36, 40), (0.45, -2, late), (0.55, 8), (0.8, 4)), 0, 0)},
            "plate_l": {"rotation": (0, 0, -16 * wind)}, "plate_r": {"rotation": (0, 0, 16 * wind)},
        })
        r = stance(arm)
        at = track(t, (0, r["at"]), (0.12, (17, 11, -5)), (0.27, (17, 25, 0), fast), (0.33, (16, 25, -1)), (0.38, (15, 15, -19)), (0.43, (5, 6, -28)), (0.5, (-5, 3, -25)), (0.6, (3, 7, -25)), (0.7, (13, 5, -16)), (0.8, r["at"]))
        up = track(t, (0, r["up"]), (0.27, (0.55, 0.8, 0.35)), (0.33, (0.55, 0.8, 0.3)), (0.4, (0.8, 0.5, -0.4)), (0.5, (0.62, 0.4, -0.72)), (0.62, (0.7, 0.5, -0.5)), (0.8, r["up"]))
        hand = track(t, (0, r["hand"]), (0.27, (62, 0, 0)), (0.33, (66, 0, 0)), (0.4, (0, -30, 0)), (0.47, (-38, -60, 0)), (0.66, (-15, -20, 0)), (0.8, r["hand"]))
        q = stance(other)
        limbs = {arm: dict(at=at, up=up, bend=(1, 0.5, 0), hand=hand), other: dict(at=q["at"], up=tuple(np.array(q["up"]) + np.array((0, 0.1, 0.1)) * wind), bend=q["bend"], hand=q["hand"])}
        return body, limbs

    return pose


def flinch(t):
    """A Black Flash close by: thrown back on its heels, head wrenched round, one arm over the face; shudders and gets going."""
    k = float(track(t, (0, 0), (0.09, 1, fast), (0.42, 0.8), (0.8, 0)))
    shake = wave(t, 0.085) * float(track(t, (0.05, 0), (0.12, 1), (0.6, 0)))
    body = add(eyes(track(t, (0, 1), (0.06, 0.1, fast), (0.4, 0.15), (0.6, 1.2), (0.8, 1)), track(t, (0, 1), (0.05, 0), (0.45, 0), (0.62, 1.1), (0.8, 1)), track(t, (0, 1), (0.05, 0), (0.5, 0), (0.7, 1))), {
        "body": {"position": (-2 * k + 0.6 * shake, -2.6 * k, 5 * k), "rotation": (-10 * k, 8 * k, 12 * k + 2 * shake)}, "chest": {"rotation": (-8 * k, 14 * k, 0)}, "hips": {"rotation": (6 * k, -10 * k, 0)},
        "neck": {"rotation": (-18 * k, 16 * k, 0), "spin": 20 * k}, "neck2": {"rotation": (-6 * k, 12 * k, 0), "spin": 50 * k}, "head": {"rotation": (10 * k, 8 * k, 0), "spin": 96 * k + 5 * shake}, "jaw": {"rotation": (30 * k + 6 * shake, 0, 0)},
        "plate_l": {"rotation": (0, 0, -24 * k)}, "plate_r": {"rotation": (0, 0, 26 * k)},
    })
    s = stance("arm_l")
    limbs = {"arm_l": mix(s, dict(at=(5, 12, -19), up=(0.6, 0.55, -0.55), bend=(1, 0.4, 0), hand=(70, -40, 0)), k)}
    q = stance("arm_r")
    limbs["arm_r"] = mix(q, dict(q, at=(17, 1.5, -5)), k)
    return body, limbs


def startle(t):
    """The same shock while it hides: the heap jumps, one eye flies open, then it plays dead again."""
    k = float(track(t, (0, 0), (0.06, 1, fast), (0.2, 0.35), (0.55, 0.2), (0.8, 0)))
    shake = wave(t, 0.08) * float(track(t, (0, 0), (0.08, 1), (0.45, 0)))
    body = add(FLAT, eyes(track(t, (0, 0), (0.06, 0.9, fast), (0.4, 0.5), (0.7, 0.0)), 0, 0), {
        "body": {"position": (0.4 * shake, 1.8 * k, 0), "rotation": (0, 0, 1.5 * shake)}, "head": {"rotation": (-5 * k, 0, 4 * shake)},
        "plate_l": {"rotation": (0, 0, -18 * k), "position": (0, 1.5 * k, 0)}, "plate_r": {"rotation": (0, 0, 16 * k), "position": (0, 1.2 * k, 0)},
    })
    limbs = {n: dict(p, at=(p["at"][0] - 1.2 * k, p["at"][1], p["at"][2] * (1 - 0.06 * k))) for n, p in FOLDED.items()}
    return body, limbs


# ---- hunting in a pack

def stalk(p):
    """Low and slow, played by distance: three feet on the ground, one hand at a time feels for the next place, and the head is carried as if on a wire.
    When the distance stops, it stops in the middle of the step."""
    limbs = {}
    for limb, lag in (("leg_l", 0), ("arm_l", 0.25), ("leg_r", 0.5), ("arm_r", 0.75)):
        s, arm = STANCE[limb[:3]], limb[:3] == "arm"
        ahead, up = step((p + lag) % 1, STRIDE, 7.5 if arm else 4.5, 0.74)
        k = ahead / (STRIDE * 0.37)
        x, y, z = s["at"]
        limbs[limb] = dict(at=(x + (1.8 if arm else 1) - 0.25 * up, y + up, z - ahead), up=(s["up"][0] + 0.14, s["up"][1] - 0.12 + 0.035 * up, s["up"][2] - 0.3 * k), bend=s["bend"],
                           hand=(-7 * up if ahead < 0 else 5 * up, s["hand"][1], 0))
    a = 2 * math.pi * p
    return add(eyes(0.74, 0.7, 1), {
        "body": {"position": (1.1 * math.sin(a + 0.8), -3.6 + 0.25 * math.cos(2 * a), 0), "rotation": (2, 0, 2.4 * math.sin(a + 0.9))},
        "chest": {"rotation": (4, 5 * math.cos(a + 0.4), 0)}, "waist": {"rotation": (-4, -7 * math.cos(a - 0.1), 0)}, "hips": {"rotation": (-2, -5 * math.cos(a - 0.5), 2 * math.sin(a))},
        "neck": {"rotation": (-21, -3 * math.cos(a + 0.4), 0)}, "neck2": {"rotation": (-3, 0, 0)}, "head": {"rotation": (22, -1.5 * math.cos(a + 0.4), -2.4 * math.sin(a + 0.9))}, "jaw": {"rotation": (2, 0, 0)},
        "plate_l": {"rotation": (0, 0, 2 * math.sin(a))}, "plate_r": {"rotation": (0, 0, 2 * math.sin(a))}, "pupil_big": {"scale": (0.55, 2.3, 1)}, "pupil_mid": {"scale": (0.6, 1.7, 1)},
    }), limbs


def freeze(t):
    """Laid over `stalk` while somebody looks: nothing moves but one eye."""
    seek = track(t, (0.5, 0), (0.56, 1), (1.3, 1), (1.36, -0.9), (2.2, -0.9), (2.26, 0.3), (2.9, 0.3), (2.96, 0))
    return {"pupil_big": {"position": (seek, track(t, (1.3, 0), (1.36, 0.5), (2.2, 0.5), (2.26, 0)), 0)}, "eye_big": {"scale": (1, track(t, (2.55, 1), (2.62, 0.15), (2.74, 1)), 1)}}, {}


LOW = {"body": {"position": (0, -1.9, 0), "rotation": (-2, 0, 0)}, "chest": {"rotation": (3, 0, 0)}, "neck": {"rotation": (-17, 0, 0)}, "head": {"rotation": (15, 0, 7)}, "jaw": {"rotation": (10, 0, 0)}}


def circle(p):
    """To its own left, by distance, face to face with you: half steps across, shoulders that roll, a head that hangs still between them. Backwards it goes to the right."""
    limbs = {}
    for limb, lag in (("arm_l", 0), ("leg_r", 0.1), ("arm_r", 0.5), ("leg_l", 0.6)):
        s, arm, side = STANCE[limb[:3]], limb[:3] == "arm", 1 if limb[-1] == "l" else -1
        ahead, up = step((2 * p + lag) % 1, STRIDE / 2, 5.5 if arm else 3.5)
        x, y, z = s["at"]
        limbs[limb] = dict(at=(x + side * ahead, y + up, z - (1 if arm else 0)), up=(s["up"][0] + 0.035 * side * ahead, s["up"][1] + 0.04 * up, s["up"][2]), bend=s["bend"], hand=(-5 * up, s["hand"][1] - 2 * side * ahead, 0))
    a = 4 * math.pi * p
    return add(LOW, eyes(1.1, 1, 1), {
        "body": {"position": (1.2 * math.sin(a), 0.7 * math.cos(a + 0.5), 0), "rotation": (0, 0, 5.5 * math.sin(a + 0.5))}, "chest": {"rotation": (0, 4 * math.sin(a), 0)},
        "waist": {"rotation": (0, 5 * math.cos(a), 0)}, "hips": {"rotation": (0, 7 * math.cos(a - 0.4), -3 * math.sin(a))},
        "neck": {"rotation": (2 * math.cos(a), -4 * math.sin(a), 0)}, "head": {"rotation": (-2 * math.cos(a), 0, -6 * math.sin(a + 0.4))}, "jaw": {"rotation": (4 * math.cos(a - 0.8), 0, 0)},
        "plate_l": {"rotation": (0, 0, -4 - 4 * math.sin(a))}, "plate_r": {"rotation": (0, 0, 4 - 4 * math.sin(a))},
    }), limbs


def drum(t):
    """It stands and waits for you: low over its hands, swaying like a snake, and twice in three seconds the fingers of both hands run over the ground."""
    sway = wave(t, 3)
    body = add(LOW, eyes(track(t, (1.9, 1), (1.96, 0.1), (2.06, 1)), 1, track(t, (0.8, 1), (0.86, 0), (0.95, 1))), {
        "body": {"position": (1.7 * sway, 0.3 * wave(t, 1.5), 0), "rotation": (0, 0, 2.6 * sway)}, "chest": {"rotation": (0, 3 * wave(t, 3, 0.2), 0)}, "hips": {"rotation": (0, -4 * wave(t, 3, 0.1), 0)},
        "neck": {"rotation": (1.5 * wave(t, 1.5), 6 * wave(t, 3, 0.35), 0)}, "head": {"rotation": (0, 3 * wave(t, 3, 0.5), -7 * wave(t, 3, 0.5))}, "jaw": {"rotation": (3 * wave(t, 1.5, 0.3), 0, 0)},
        "ribs": {"scale": (1.01, 1 + 0.035 * wave(t, 1.5), 1)}, "plate_l": {"rotation": (0, 0, -3 * wave(t, 1.5))}, "plate_r": {"rotation": (0, 0, 3 * wave(t, 1.5))},
    })
    for hand, taps in (("l", (0, 0.07, 0.135)), ("r", (0.2, 0.26, 0.33))):  # the same beats as in lurker_drum
        for n, at in enumerate(taps, 1):
            lift = sum(float(track(t, (at + again, 0), (0.06 + at + again, 1), (0.1 + at + again, -0.12, late), (0.17 + at + again, 0))) for again in (0, 1.5))
            body[f"finger_{hand}{n}"] = {"rotation": (-38 * lift, 0, 0)}
    return body, {}


def retreat(p):
    """Backwards and never with its back to you, by distance: jaws open, the head going from side to side, one hand after the other pulled in."""
    limbs = {}
    for limb, lag in (("arm_l", 0), ("leg_r", 0.08), ("arm_r", 0.5), ("leg_l", 0.58)):
        s, arm = STANCE[limb[:3]], limb[:3] == "arm"
        ahead, up = step((p + lag) % 1, STRIDE, 5 if arm else 4)
        x, y, z = s["at"]
        limbs[limb] = dict(at=(x + 0.8, y + up, z + ahead - (2 if arm else 0)), up=(s["up"][0], s["up"][1] + 0.05 * up, s["up"][2] + 0.3 * ahead / (STRIDE * 0.3)), bend=s["bend"], hand=(4 * up if ahead > 0 else -6 * up, s["hand"][1], 0))
    a = 2 * math.pi * p
    return add(eyes(1.15, 1.1, 1), {
        "body": {"position": (0.7 * math.sin(a), -2.3 + 0.6 * math.cos(2 * a), 0), "rotation": (-7 + 1.5 * math.sin(2 * a), 0, 3.5 * math.sin(a))},
        "chest": {"rotation": (-3, -5 * math.cos(a), 0)}, "waist": {"rotation": (4, 6 * math.cos(a - 0.4), 0)}, "hips": {"rotation": (4, 5 * math.cos(a - 0.8), 0)},
        "neck": {"rotation": (-9, 7 * math.sin(a + 0.6), 0)}, "neck2": {"rotation": (0, 5 * math.sin(a + 0.3), 0)}, "head": {"rotation": (15, 4 * math.sin(a), -9 * math.sin(a + 0.4))}, "jaw": {"rotation": (25 + 5 * math.cos(2 * a), 0, 0)},
        "ribs": {"scale": (1.02, 1 + 0.04 * math.cos(2 * a), 1)}, "plate_l": {"rotation": (0, 0, -12 - 3 * math.cos(2 * a))}, "plate_r": {"rotation": (0, 0, 12 + 3 * math.cos(2 * a))},
    }), limbs


def signal(t):
    """The call: it rears up, the plates stand on end and rattle, and under its jaw a sac swells and shines like a frog's, five times in one second."""
    up = float(track(t, (0, 0), (0.16, 1, fast), (0.95, 1), (1.05, 0.8)))
    beat = float(sum(track(t, (0.25 * k - 0.02, 0), (0.25 * k + 0.05, 0.75 + 0.08 * k, fast), (0.25 * k + 0.2, 0)) for k in range(5)))
    shake = wave(t, 0.075) * (0.35 + 0.65 * beat) * up
    limbs = {n: mix(stance(n), dict(stance(n), at=(14.8, 1.5, -11) if n[:3] == "arm" else (12.5, 1.5, 11)), up) for n in ALL}
    return add(eyes(1 + 0.25 * up, 1 + 0.2 * up, 1), {
        "body": {"position": (0, 2.4 * up - 0.9 * beat, 1.5 * up), "rotation": (-14 * up + 3 * beat, 0, 0)}, "chest": {"rotation": (-9 * up + 3 * beat, 0, 0)}, "hips": {"rotation": (10 * up, 0, 0)},
        "neck": {"rotation": (-4 * up - 6 * beat, 0, 0)}, "neck2": {"rotation": (-6 * up, 0, 0)}, "head": {"rotation": (14 * up + 7 * beat, 0, 2.5 * shake)}, "jaw": {"rotation": (12 * up - 9 * beat, 0, 0)},
        "ribs": {"scale": (1 + 0.03 * up, 1 + 0.045 * up - 0.02 * beat, 1)}, "throat": {"scale": (0.9 + 0.35 * beat, 0.12 + 1.6 * beat, 0.9 + 0.3 * beat)},
        "plate_l": {"rotation": (0, 0, -26 * up - 8 * shake), "position": (0, 1.2 * up, 0)}, "plate_r": {"rotation": (0, 0, 24 * up + 8 * shake), "position": (0, 1.1 * up, 0)},
        "pebble_a": {"position": (0, 1.1 * abs(shake), 0), "rotation": (0, 16 * shake, 0)}, "pebble_b": {"position": (0, 1.2 * abs(wave(t, 0.09)) * beat, 0), "rotation": (0, -18 * shake, 0)},
        "moss_l": {"rotation": (0, 0, 9 * shake)}, "moss_r": {"rotation": (0, 0, 9 * shake)},
    }), limbs


def feint(t):
    """A lunge that stops short: it draws back, shoots out with neck and one arm, the jaws shut on nothing, and then it tilts its head at what you did."""
    wind = float(track(t, (0, 0), (0.22, 1, fast), (0.36, 1), (0.45, 0, late)))
    out = float(track(t, (0.36, 0), (0.46, 1, late), (0.62, 0.85), (1.05, 0)))
    tilt = float(track(t, (0.55, 0), (0.72, 1, fast), (1.1, 0.6)))
    clap = float(track(t, (0.46, 0), (0.52, 1), (0.64, 0)))
    reach = float(track(t, (0.34, 0), (0.48, 1, late), (0.7, 1), (0.95, 0)))
    limbs = {n: dict(stance(n)) for n in ALL}
    limbs["arm_l"] = mix(stance("arm_l"), dict(at=(9, 1.5, -24), up=(0.6, 0.55, -0.6), bend=(1, 0.3, 0), hand=(0, 4, 0)), reach)
    x, y, z = limbs["arm_l"]["at"]
    limbs["arm_l"]["at"] = (x, y + 7 * math.sin(math.pi * reach), z)
    return add(eyes(track(t, (0, 1), (0.2, 1.3), (0.5, 1.2), (1.1, 1))), {
        "body": {"position": (0, -1.6 * wind - 2.2 * out, 3.2 * wind - 6 * out), "rotation": (-4 * wind + 6 * out, 0, 0)}, "hips": {"rotation": (-6 * wind + 5 * out, 0, 0)},
        "neck": {"rotation": (-18 * wind - 9 * out, 0, 0), "position": (0, 0, 1.5 * wind - 2 * out)}, "neck2": {"rotation": (-7 * wind, 0, 0), "position": (0, 0, -1.5 * out)}, "head": {"rotation": (25 * wind + 12 * out, 0, 17 * tilt)},
        "jaw": {"rotation": (track(t, (0, 5), (0.3, 20), (0.42, 52), (0.49, -3, late), (0.56, 9), (1.1, 8)), 0, 0)},
        "plate_l": {"rotation": (0, 0, -15 * wind - 14 * clap)}, "plate_r": {"rotation": (0, 0, 15 * wind + 14 * clap)},
    }), limbs


# ---- in and out of the ground

def sunk(body, limbs, by):
    """All of it so many units deeper."""
    return add(body, {"body": {"position": (0, -by, 0)}}), {n: dict(p, at=(p["at"][0], p["at"][1] - by, p["at"][2])) for n, p in limbs.items()}


def burrow_in(t):
    """Its hands tear at the ground in turns, then it goes head first into its own hole."""
    dive = float(track(t, (0.15, 0), (0.5, 0.5), (0.8, 1, late)))
    limbs = {n: dict(stance(n)) for n in ALL}
    for n, beats in (("arm_l", (0, 0.32)), ("arm_r", (0.17, 0.46))):  # the same beats as in lurker_dig
        pull = float(sum(track(t, (b, 0), (b + 0.05, 1, fast), (b + 0.15, 0)) for b in beats))
        x, y, z = stance(n)["at"]
        limbs[n].update(at=(x - 5 + 1.5 * pull, y - 1.5 + 8 * pull, z - 4 - 8 * pull), up=(0.6, 0.72, 0.1 - 0.3 * pull), hand=(45 * pull - 30, 0, 0))
    return sunk(add(eyes(track(t, (0, 1), (0.3, 0.6), (0.6, 0))), {
        "body": {"position": (0.6 * wave(t, 0.17), -1.5 * min(1, 5 * t), -3 * dive), "rotation": (6 * min(1, 5 * t) + 20 * dive, 0, 5 * wave(t, 0.34))}, "chest": {"rotation": (4, 6 * wave(t, 0.34), 0)}, "hips": {"rotation": (-6 * dive, -8 * wave(t, 0.34, 0.05), 0)},
        "neck": {"rotation": (-10 + 16 * dive, 0, 0)}, "head": {"rotation": (14 + 8 * dive, 0, 0)}, "plate_l": {"rotation": (0, 0, -10 - 6 * wave(t, 0.17))}, "plate_r": {"rotation": (0, 0, 10 + 6 * wave(t, 0.17))},
    }), limbs, 28 * dive ** 1.3)


def ridge(t):
    """Under the ground, by distance: only the stones on its back look out, and they go along like the back of something that swims. When it waits, they lie still."""
    a = 2 * math.pi * t / 0.6
    body = add(FLAT, eyes(0, 0, 0), {
        "body": {"position": (0.5 * math.sin(a), -1.6 + 0.4 * math.cos(2 * a), 0), "rotation": (1.5 * math.sin(2 * a), 0, 3.5 * math.sin(a))},
        "chest": {"rotation": (0, 6 * math.cos(a), 0)}, "waist": {"rotation": (0, -9 * math.cos(a - 0.5), 0)}, "hips": {"rotation": (0, -8 * math.cos(a - 0.9), 0)}, "head": {"position": (0, -1.5, 0)},
        "plate_l": {"rotation": (0, 0, -9 - 7 * math.sin(a)), "position": (0, 0.8 + 0.6 * math.sin(a), 0)}, "plate_r": {"rotation": (0, 0, 9 + 7 * math.sin(a + 2)), "position": (0, 0.8 + 0.6 * math.sin(a + 2), 0)},
        "pebble_a": {"position": (0, 0.6 + 0.6 * math.sin(2 * a), 0)}, "pebble_b": {"position": (0, 0.6 + 0.6 * math.sin(2 * a + 2), 0)},
    })
    return body, {n: dict(p, at=(p["at"][0], p["at"][1] - 8, p["at"][2])) for n, p in FOLDED.items()}


def burrow_out(t):
    """Straight up out of the ground, arms first and jaws wide; it comes down heavily, shakes the earth off, and only then looks for you."""
    below = float(track(t, (0, 1), (0.14, 0, fast)))
    hop = float(track(t, (0, 0), (0.16, 1, fast), (0.36, 0, late)))
    crash = float(track(t, (0.34, 0), (0.42, 1, fast), (0.75, 0.3), (1.1, 0)))
    shake = wave(t, 0.1) * float(track(t, (0.55, 0), (0.65, 1), (0.95, 0)))
    limbs = {}
    for n in ALL:
        arm = n[:3] == "arm"
        high = dict(at=(10, 26, -13), up=(0.5, 0.85, -0.1), bend=(1, 0.3, 0), hand=(50, 0, 0)) if arm else dict(at=(8, 5, 15), up=(0.6, 0.5, 0.4), bend=(0.4, 0.2, 1), hand=(-50, 10, 0))
        limbs[n] = mix(stance(n), high, hop)
        limbs[n]["at"] = (limbs[n]["at"][0] + 2 * crash, limbs[n]["at"][1], limbs[n]["at"][2])
    return sunk(add(eyes(track(t, (0, 0.2), (0.1, 1.4), (0.4, 0.6), (0.55, 0), (0.95, 0), (1.05, 1.2), (1.3, 1))), {
        "body": {"position": (0, 8 * hop - 3.8 * crash, 0), "rotation": (-27 * hop + 5 * crash, 0, 5 * shake)}, "chest": {"rotation": (-10 * hop, 9 * shake, 0)}, "hips": {"rotation": (12 * hop, -7 * shake, 0)},
        "neck": {"rotation": (-12 * hop - 16 * crash, 10 * shake, 0)}, "head": {"rotation": (-12 * hop + 16 * crash, 0, 0), "spin": 32 * shake}, "jaw": {"rotation": (60 * hop + 8 * crash + 4, 0, 0)},
        "plate_l": {"rotation": (0, 0, -28 * hop - 13 * shake)}, "plate_r": {"rotation": (0, 0, 26 * hop - 13 * shake)},
    }), limbs, 28 * below)


def topple(t):
    """Thrown out onto its back: half a turn in the air, a hard fall, legs that run in the air, and at the end it rocks itself back over."""
    roll = math.radians(float(track(t, (0, 0), (0.34, 180), (0.42, 197), (0.54, 171), (0.68, 184), (1.0, 176), (1.12, 202), (1.42, 0, fast))))
    lies = 0.5 - 0.5 * math.cos(roll)
    height = 13 * float(track(t, (0, -0.85), (0.16, 1, fast), (0.34, 0, late))) - 4.6 * lies
    limbs = {}
    for i, n in enumerate(ALL):  # each limb goes round with the body and is drawn in over the belly, which is on top now
        s, side = stance(n), 1 if n[-1] == "l" else -1
        run = wave(t, 0.26, 0.065 * i) * lies
        c, q = math.cos(side * roll), math.sin(side * roll)
        x, y, z = s["at"]
        x, y = x + (8.5 - x) * lies, y - 9 - 7 * lies
        u, v = s["up"][0] + 0.1 * lies, s["up"][1] - 1.2 * lies
        b, e = s["bend"][0], s["bend"][1]
        limbs[n] = dict(at=(x * c + y * q, 9 + height + y * c - x * q + 2 * abs(run), z * (1 - 0.2 * lies) + 5 * run), up=(u * c + v * q, v * c - u * q, s["up"][2] + 0.3 * run), bend=(b * c + e * q, e * c - b * q, s["bend"][2]),
                        hand=(35 * run, s["hand"][1], 0))
    return add(eyes(track(t, (0, 1.4), (0.34, 0), (0.5, 0.2), (0.6, 1.2), (0.8, 0.3), (0.95, 1.2), (1.5, 1)), track(t, (0, 1.4), (0.36, 0), (0.9, 0), (1.1, 1)), track(t, (0, 1), (0.3, 0), (1.2, 0), (1.3, 1))), {
        "body": {"position": (0, height, 0), "rotation": (0, 0, math.degrees(roll))}, "neck": {"rotation": (22 * lies + 5 * wave(t, 0.4) * lies, 8 * wave(t, 0.5) * lies, 0)}, "head": {"rotation": (16 * lies, 0, 14 * wave(t, 0.5, 0.1) * lies)},
        "jaw": {"rotation": (5 + 30 * lies + 6 * wave(t, 0.3) * lies, 0, 0)}, "hips": {"rotation": (-8 * lies, 7 * wave(t, 0.26) * lies, 0)}, "plate_l": {"rotation": (0, 0, 7 * lies)}, "plate_r": {"rotation": (0, 0, -7 * lies)},
    }), limbs


SPLAYED = {
    "arm_l": dict(at=(21, 1.2, -12), up=(0.9, 0.2, -0.3), bend=(0.4, 1, 0), hand=(0, 40, 0)), "arm_r": dict(at=(22, 1.2, -7), up=(0.95, 0.2, -0.1), bend=(0.4, 1, 0), hand=(0, 60, 0)),
    "leg_l": dict(at=(18, 1.2, 18), up=(0.85, 0.2, 0.4), bend=(0.4, 1, 0), hand=(0, 60, 0)), "leg_r": dict(at=(19, 1.2, 14), up=(0.9, 0.2, 0.2), bend=(0.4, 1, 0), hand=(0, 70, 0)),
}


def fade(t):
    """Daylight: the limbs slide out from under it, the eyes go out one after the other, and it sinks into the ground."""
    k = float(track(t, (0, 0), (0.35, 1)))
    sink = float(track(t, (0.3, 0), (0.88, 1, late)))
    body = add(scaled(FLAT, k), eyes(track(t, (0.3, 1), (0.5, 0)), track(t, (0.1, 1), (0.25, 0)), track(t, (0, 1), (0.12, 0))), {
        "root": {"scale": (1 + 0.25 * sink, 1 - 0.97 * sink, 1 + 0.25 * sink)}, "head": {"rotation": (0, 0, 20 * k)}, "jaw": {"rotation": (16 * k, 0, 0)},
        "body": {"position": (0.4 * wave(t, 0.11) * (1 - sink), 0, 0)}, "neck": {"position": (0, 0, -3 * k)},
    })
    return body, {n: mix(stance(n), SPLAYED[n], k) for n in ALL}


CURLED = {
    "arm_l": dict(at=(4, 13, -7), up=(0.75, 0.6, -0.3), bend=(1, 0.8, -0.3), hand=(-60, -40, 0)), "arm_r": dict(at=(3, 12, -9), up=(0.8, 0.5, -0.35), bend=(1, 0.8, -0.3), hand=(-70, -30, 0)),
    "leg_l": dict(at=(3, 11, 8), up=(0.75, 0.6, 0.2), bend=(1, 0.8, 0.3), hand=(-60, -30, 0)), "leg_r": dict(at=(4, 10, 6), up=(0.7, 0.65, 0.1), bend=(1, 0.8, 0.3), hand=(-70, -20, 0)),
}


def die(t):
    """The limbs clench over the back like a dead spider's, the light leaves the eyes, the heap falls in on itself."""
    k = float(track(t, (0.04, 0), (0.42, 1)))
    arch = float(track(t, (0, 0), (0.1, 1, fast), (0.32, 0)))
    crumble = float(track(t, (0.58, 0), (0.95, 1, late)))
    shake = wave(t, 0.07) * float(track(t, (0.1, 0), (0.2, 1), (0.6, 0)))
    body = add(eyes(track(t, (0, 1.5), (0.3, 1), (0.6, 0)), track(t, (0, 1.4), (0.2, 0)), track(t, (0, 1.4), (0.4, 0))), scaled(FLAT, 0.8 * k), {
        "root": {"scale": (1 + 0.15 * crumble, 1 - 0.95 * crumble, 1 + 0.15 * crumble)},
        "body": {"position": (0.5 * shake, 4 * arch - 0.5 * k, 0), "rotation": (-14 * arch, 0, 10 * arch)}, "neck": {"rotation": (-16 * arch, 0, 0), "spin": 35 * k}, "neck2": {"rotation": (0, 0, 0), "spin": 80 * k},
        "head": {"rotation": (-20 * arch, 0, 0), "spin": 150 * k}, "jaw": {"rotation": (50 * arch + 26 * k + 5 * shake, 0, 0)},
        "plate_l": {"rotation": (0, 0, -40 * arch - 14 * k), "position": (3 * crumble, 2 * arch, 0)}, "plate_r": {"rotation": (0, 0, 40 * arch + 14 * k), "position": (-3 * crumble, 2 * arch, 0)},
    })
    return body, {n: mix(stance(n), CURLED[n], k) for n in ALL}


def slash(s):
    """The claw as the entity file times it: it connects half a second after it was raised."""
    return lambda t: claw(s)(t * 0.82 if t < 0.5 else 0.41 + (t - 0.5) * 0.39 / 0.45)


def animations(rig):
    def clip(pose, length, fps, loop, time=None):
        """`time`: played by this variable, whole turns of a gait for 0..1."""
        out = rig.bake(dressed(pose, length if loop is True else None, 0.1 if length == 1 and loop is True else 0.12), length, fps, loop)
        return {**out, "anim_time_update": time} if time else out

    clips = {
        "hide": clip(hide, 9, 10, True, "variable.t"), "startle": clip(startle, 0.8, 30, HOLD), "burst": clip(burst, 0.5, 32, HOLD), "idle": clip(idle, 6, 20, True, "variable.t"), "crawl": clip(crawl, 1, 24, True, "variable.walk"),
        "stalk": clip(stalk, 1, 24, True, "variable.walk"), "freeze": rig.bake(freeze, 3, 20, True), "circle": clip(circle, 1, 32, True, "variable.crab"), "drum": clip(drum, 3, 30, True, "variable.still"),
        "retreat": clip(retreat, 1, 24, True, "variable.walk"), "signal": clip(signal, 1.05, 30, HOLD), "feint": clip(feint, 1.1, 30, HOLD), "coil": clip(coil, 0.6, 30, HOLD), "tense": clip(lambda t: coil(0.5 + t), 0.3, 30, True),
        "leap": clip(leap, 0.5, 30, HOLD), "land": clip(land, 0.65, 30, HOLD), "claw_l": clip(slash(1), 0.95, 32, HOLD), "claw_r": clip(slash(-1), 0.95, 32, HOLD),
        "burrow_in": clip(burrow_in, 0.8, 30, HOLD), "ridge": clip(ridge, 0.6, 20, True, "variable.walk * 0.4"), "burrow_out": clip(burrow_out, 1.3, 30, HOLD), "topple": clip(topple, 1.5, 24, HOLD),
        "flinch": clip(flinch, 0.8, 30, HOLD), "fade": clip(fade, 0.9, 24, HOLD), "die": clip(die, 1.0, 24, HOLD),
    }
    yaw, pitch = "variable.yaw", "variable.pitch"  # set in the client entity, from the goals or from the script
    clips["look"] = {"loop": True, "bones": {  # the neck follows first, the head tips over the further it turns
        "neck": {"rotation": [f"{pitch} * 0.2", f"{yaw} * 0.25", 0]}, "neck2": {"rotation": [f"{pitch} * 0.2", f"{yaw} * 0.25", f"{yaw} * 0.2"]}, "head": {"rotation": [f"{pitch} * 0.5", f"{yaw} * 0.5", f"{yaw} * 0.45"]},
        "pupil_big": {"position": ["math.sin(variable.t * 37.0) * 0.3 - math.clamp(variable.yaw, -45.0, 45.0) * 0.012", "math.sin(variable.t * 23.0) * 0.2", 0]},
        "pupil_mid": {"position": ["math.sin(variable.t * 71.0) * 0.45", "math.sin(variable.t * 53.0) * 0.4", 0]},
    }}
    clips["hurt"] = {"loop": True, "bones": {
        "body": {"position": [0, "variable.hit * -1.6", "variable.hit * 2.2"], "rotation": ["variable.hit * -7.0", 0, "math.sin(variable.hit * 540.0) * 7.0"]},
        "head": {"rotation": ["variable.hit * -16.0", 0, "math.sin(variable.hit * 400.0) * 34.0"]}, "jaw": {"rotation": ["variable.hit * 34.0", 0, 0]},
        "plate_l": {"rotation": [0, 0, "variable.hit * -26.0"]}, "plate_r": {"rotation": [0, 0, "variable.hit * 26.0"]},
        "eye_big": {"scale": [1, "1.0 - variable.hit * 0.75", 1]}, "eye_mid": {"scale": [1, "1.0 - variable.hit * 0.9", 1]},
    }}
    return clips


def dye(px, ramps):
    """Whole colour ramps exchanged for others, dark for dark and light for light."""
    out = px.copy()
    for name, colours in ramps.items():
        for old, new in zip(RAMPS[name][1].split(), colours.split()):
            out[(px[..., :3] == rgb(old)).all(-1) & (px[..., 3] == 255)] = (*rgb(new), 255)
    return out


def coats():
    """The other coats, on a sheet laid out like the first one."""
    first, places = K.pack()
    for coat, (name, ramps) in enumerate(COATS):
        other, sheet, painted = creature(), np.zeros_like(first), {}
        build(other, coat)
        for b in other.bones.values():
            for i, (_, _, faces) in enumerate(b.cubes):
                for face, px in faces.items():
                    x, y = places[(b.name, i, face)]
                    assert painted.setdefault((x, y), px.tobytes()) == px.tobytes(), (name, b.name, face, "shares its place with a face that this coat paints differently")
                    sheet[y:y + px.shape[0], x:x + px.shape[1]] = px
        if coat: Image.fromarray(dye(sheet, ramps)).save(RP / "textures" / "entity" / f"{name}.png", optimize=True)
        else: assert (sheet == first).all()


def main():
    build(K)
    K.save(animations(K.rig()))
    coats()


if __name__ == "__main__":
    main()

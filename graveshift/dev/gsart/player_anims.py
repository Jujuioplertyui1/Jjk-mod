"""What the player's body does for each move. Bones are the vanilla player's own. Arms: -x swings forward and up;
+z lifts the right arm outward, -z the left. The waist bends the whole upper body. Played by script, cut off in first person."""
import math

from .core import Anim, save_anims

P = "animation.gs.player."
O, I, S, B = "out", "in", "sine", "back"


def A(name, length, loop=False):
    return Anim(P + name, length, loop)


def build():
    out = []
    # Lucky Draw: left hand carries the drum, right hand turns the crank twice, then the flick that sends the ball
    a = A("draw", .62)
    a.rot("leftArm", (0, (-20, 0, 0)), (.08, (-66, 24, 0), O), (.46, (-62, 22, 0)), (.62, (-20, 0, 0), S))
    crank = [(0, (-20, 0, 0)), (.06, (-64, -14, 0), O)]
    for i in range(1, 13):
        t = i / 12 * 2 * 2 * math.pi
        crank.append((.06 + .28 * i / 12, (-66 - 17 * math.sin(t), -16 + 10 * math.cos(t), 0)))
    a.rot("rightArm", *crank, (.38, (-118, -6, 0), O), (.45, (-52, 4, 0), O), (.62, (-20, 0, 0), S))
    a.rot("waist", (0, 0), (.08, (8, 6, 0), O), (.34, (10, 8, 0)), (.38, (-8, -4, 0), O), (.45, (10, -8, 0), O), (.62, 0, S)).rot("head", (0, 0), (.1, (12, 0, 0), O), (.34, (12, 0, 0)), (.4, 0, O), (.62, 0))
    out.append(a)
    # the whole drum over the head and down: five balls at once
    a = A("fan", .74)
    for s, n in ((1, "rightArm"), (-1, "leftArm")):
        a.rot(n, (0, (-20, 0, 0)), (.14, (-60, -20 * s, 0), O), (.3, (-176, -12 * s, 0), O), (.36, (-182, -12 * s, 0)), (.44, (-38, -18 * s, 0), I), (.56, (-44, -18 * s, 0), S), (.74, (-20, 0, 0), S))
    a.rot("waist", (0, 0), (.3, (-16, 0, 0), S), (.36, (-18, 0, 0)), (.44, (34, 0, 0), I), (.56, (26, 0, 0), S), (.74, 0, S)).pos("root", (0, 0), (.3, (0, 1.6, 0), O), (.44, (0, -1, 0), I), (.56, 0, O))
    a.rot("rightLeg", (0, 0), (.3, (8, 0, 0)), (.44, (-22, 0, 0), I), (.74, 0, S)).rot("leftLeg", (0, 0), (.3, (-6, 0, 0)), (.44, (20, 0, 0), I), (.74, 0, S))
    out.append(a)
    # Closing Time: reach up, hook it, and bring your whole weight down
    a = A("close", .66)
    a.rot("rightArm", (0, (-20, 0, 0)), (.14, (-186, -8, 10), O), (.2, (-190, -8, 10)), (.3, (-26, -16, 6), I), (.46, (-22, -14, 4)), (.66, (-20, 0, 0), S))
    a.rot("leftArm", (0, 0), (.14, (-160, 12, -8), O), (.2, (-164, 12, -8)), (.3, (-30, 18, -4), I), (.46, (-26, 16, -4)), (.66, 0, S))
    a.rot("waist", (0, 0), (.14, (-14, 8, 0), O), (.2, (-16, 8, 0)), (.3, (38, -6, 0), I), (.46, (34, -6, 0)), (.66, 0, S)).pos("root", (0, 0), (.14, (0, 1.4, 0), O), (.3, (0, -2.6, 0), I), (.46, (0, -2.4, 0)), (.66, 0, S))
    a.rot("rightLeg", (0, 0), (.14, (10, 0, 0), O), (.3, (-34, 0, 2), I), (.46, (-32, 0, 2)), (.66, 0, S)).rot("leftLeg", (0, 0), (.14, (-8, 0, 0), O), (.3, (30, 0, -2), I), (.46, (28, 0, -2)), (.66, 0, S))
    out.append(a)
    # Half Shut: both hands pull one down right in front of your own nose
    a = A("half", .5)
    for s, n in ((1, "rightArm"), (-1, "leftArm")):
        a.rot(n, (0, (-20, 0, 0)), (.08, (-170, 0, 8 * s), O), (.18, (-58, -14 * s, 0), I), (.36, (-62, -14 * s, 0)), (.5, (-20, 0, 0), S))
    a.rot("waist", (0, 0), (.08, (-8, 0, 0), O), (.18, (20, 0, 0), I), (.36, (18, 0, 0)), (.5, 0, S)).pos("root", (0, 0), (.18, (0, -2, 0), I), (.36, (0, -2, 0)), (.5, 0, S))
    a.rot("rightLeg", (0, 0), (.18, (-26, 0, 4), I), (.36, (-26, 0, 4)), (.5, 0, S)).rot("leftLeg", (0, 0), (.18, (24, 0, -4), I), (.36, (24, 0, -4)), (.5, 0, S))
    out.append(a)
    a = A("kick", .46)
    a.rot("rightLeg", (0, 0), (.08, (-50, 0, 0), O), (.15, (-98, 0, 0), I), (.24, (-94, 0, 0)), (.46, 0, S)).rot("leftLeg", (0, 0), (.15, (14, 0, 0), O), (.24, (14, 0, 0)), (.46, 0, S))
    a.rot("waist", (0, 0), (.08, (12, 0, 0), O), (.15, (-20, 0, 0), I), (.24, (-20, 0, 0)), (.46, 0, S)).rot("rightArm", (0, 0), (.15, (24, 0, 34), O), (.46, 0, S)).rot("leftArm", (0, 0), (.15, (-40, 0, -30), O), (.46, 0, S))
    out.append(a)
    # Side Door: turn the handle, shoulder first
    a = A("step", .46)
    a.rot("rightArm", (0, (-20, 0, 0)), (.08, (-84, -6, 0), O), (.18, (-88, -6, 54), S), (.3, (-104, -40, 30), O), (.46, (-20, 0, 0), S))
    a.rot("waist", (0, 0), (.08, (6, -8, 0), O), (.18, (8, 10, 0), S), (.3, (26, 40, 0), I), (.46, 0, S)).rot("leftArm", (0, 0), (.3, (34, 0, -12), O), (.46, 0, S))
    a.rot("rightLeg", (0, 0), (.18, (14, 0, 0)), (.3, (-46, 0, 0), I), (.46, 0, S)).rot("leftLeg", (0, 0), (.3, (38, 0, 0), I), (.46, 0, S))
    out.append(a)
    # Trapdoor: one stamp, and the floor does as it is told
    a = A("stamp", .52)
    a.rot("rightLeg", (0, 0), (.16, (-84, 0, 4), O), (.2, (-88, 0, 4)), (.27, (-6, 0, 0), I), (.52, 0, S)).pos("rightLeg", (0, 0), (.16, (0, 2.5, 0), O), (.27, 0, I))
    a.rot("waist", (0, 0), (.16, (-10, 0, 0), O), (.27, (24, 0, 0), I), (.38, (20, 0, 0)), (.52, 0, S)).pos("root", (0, 0), (.16, (0, .8, 0), O), (.27, (0, -1.4, 0), I), (.52, 0, S))
    for s, n in ((1, "rightArm"), (-1, "leftArm")):
        a.rot(n, (0, 0), (.16, (-30, 0, 50 * s), O), (.27, (20, 0, 26 * s), I), (.52, 0, S))
    out.append(a)
    # Bell Ringer: hook, backhand, and the one from over the head
    a = A("bell1", .34)
    a.rot("rightArm", (0, (-40, 30, 30)), (.05, (-70, 56, 20), O), (.13, (-96, -46, 0), I), (.22, (-84, -58, 0)), (.34, (-20, 0, 0), S)).rot("waist", (0, 0), (.05, (0, 36, 0), O), (.13, (12, -42, 0), I), (.22, (10, -46, 0)), (.34, 0, S))
    a.rot("leftArm", (0, 0), (.13, (28, 0, -26), O), (.34, 0, S)).rot("leftLeg", (0, 0), (.13, (-26, 0, 0), O), (.34, 0, S)).rot("rightLeg", (0, 0), (.13, (26, 0, 0), O), (.34, 0, S))
    out.append(a)
    a = A("bell2", .34)
    a.rot("rightArm", (0, (-70, -60, 0)), (.05, (-84, -72, 0), O), (.13, (-92, 52, 24), I), (.22, (-80, 62, 24)), (.34, (-20, 0, 0), S)).rot("waist", (0, (0, -30, 0)), (.05, (4, -44, 0), O), (.13, (12, 40, 0), I), (.22, (10, 44, 0)), (.34, 0, S))
    a.rot("leftArm", (0, 0), (.13, (-34, 0, -20), O), (.34, 0, S)).rot("rightLeg", (0, 0), (.13, (-28, 0, 0), O), (.34, 0, S)).rot("leftLeg", (0, 0), (.13, (26, 0, 0), O), (.34, 0, S))
    out.append(a)
    a = A("bell3", .56)
    for s, n in ((1, "rightArm"), (-1, "leftArm")):
        a.rot(n, (0, (-60, 0, 0)), (.14, (-200, -14 * s, 0), O), (.2, (-206, -14 * s, 0)), (.27, (-34, -20 * s, 0), I), (.4, (-30, -18 * s, 0)), (.56, (-20, 0, 0), S))
    a.rot("waist", (0, 0), (.14, (-26, 0, 0), O), (.2, (-28, 0, 0)), (.27, (42, 0, 0), I), (.4, (38, 0, 0)), (.56, 0, S)).pos("root", (0, 0), (.14, (0, 3, 0), O), (.2, (0, 3.4, 0)), (.27, (0, -2.4, 0), I), (.4, (0, -2.2, 0)), (.56, 0, S))
    a.rot("rightLeg", (0, 0), (.14, (34, 0, 0), O), (.27, (-36, 0, 0), I), (.4, (-34, 0, 0)), (.56, 0, S)).rot("leftLeg", (0, 0), (.14, (20, 0, 0), O), (.27, (32, 0, 0), I), (.4, (30, 0, 0)), (.56, 0, S))
    out.append(a)
    # Ring Out: high over the head, three hard shakes
    a = A("ring", .8)
    a.rot("rightArm", (0, (-20, 0, 0)), (.12, (-176, 0, 6), O), *[(.12 + i * .09, (-176 + (i % 2) * 14, 0, 6 + (28 if i % 2 else -20)), S) for i in range(1, 6)], (.66, (-176, 0, 6), S), (.8, (-20, 0, 0), S))
    a.rot("leftArm", (0, 0), (.12, (10, 0, -34), O), (.66, (10, 0, -34)), (.8, 0, S)).rot("waist", (0, 0), (.12, (-10, -8, 0), O), (.66, (-10, -8, 0)), (.8, 0, S)).rot("head", (0, 0), (.12, (-16, 0, 0), O), (.66, (-16, 0, 0)), (.8, 0, S))
    out.append(a)
    # Grand Opening: there is a handle in the ground. Crouch, take it, it is stuck, it is stuck, and up it goes
    a = A("open", 2.5)
    for s, n in ((1, "rightArm"), (-1, "leftArm")):
        a.rot(n, (0, (-20, 0, 0)), (.3, (-46, -16 * s, 0), S), *[(.36 + i * .06, (-46 - (i % 2) * 5, -16 * s, (i % 2) * 3 * s)) for i in range(10)], (.98, (-36, -16 * s, 0), S), (1.16, (-186, -4 * s, -14 * s), O), (1.3, (-176, 0, -32 * s), S), (2.0, (-172, 0, -36 * s), S), (2.5, (-20, 0, 0), S))
    a.rot("waist", (0, 0), (.3, (58, 0, 0), S), *[(.36 + i * .06, (58 - i * .8 + (i % 2) * 3, 0, (i % 2) * 2 - 1)) for i in range(10)], (.98, (62, 0, 0), S), (1.16, (-24, 0, 0), O), (1.3, (-16, 0, 0), S), (2.0, (-14, 0, 0), S), (2.5, 0, S))
    a.pos("root", (0, 0), (.3, (0, -4.6, 0), S), (.98, (0, -5, 0)), (1.16, (0, 2, 0), O), (1.3, 0, I), (2.5, 0))
    a.rot("rightLeg", (0, 0), (.3, (-54, 0, 6), S), (.98, (-56, 0, 6)), (1.16, (-8, 0, 6), O), (2.0, (-8, 0, 6)), (2.5, 0, S)).rot("leftLeg", (0, 0), (.3, (36, 0, -6), S), (.98, (38, 0, -6)), (1.16, (10, 0, -6), O), (2.0, (10, 0, -6)), (2.5, 0, S))
    a.rot("head", (0, 0), (.3, (-30, 0, 0), S), (.98, (-34, 0, 0)), (1.16, (-10, 0, 0), O), (2.0, (-12, 0, 0)), (2.5, 0, S))
    out.append(a)
    # Hex Sense: the lantern comes up to the eyes, the head follows what it shows
    a = A("sense", 1.3)
    a.rot("rightArm", (0, (-20, 0, 0)), (.2, (-112, -18, 0), O), (1.05, (-108, -16, 0), S), (1.3, (-20, 0, 0), S)).rot("leftArm", (0, 0), (.2, (-8, 0, -8), O), (1.05, (-8, 0, -8)), (1.3, 0, S))
    a.rot("head", (0, 0), (.25, (4, 0, 0), O), (.5, (2, -24, 0), S), (.9, (2, 24, 0), S), (1.15, 0, S), (1.3, 0))
    out.append(a)
    # It is you.
    a = A("point", 1.0)
    a.rot("rightArm", (0, (-20, 0, 0)), (.07, (10, 0, 20), O), (.18, (-98, 4, 0), I), (.25, (-88, 4, 0), S), (.78, (-90, 4, 0)), (1.0, (-20, 0, 0), S)).rot("leftArm", (0, 0), (.18, (22, 0, -14), O), (.78, (22, 0, -14)), (1.0, 0, S))
    a.rot("waist", (0, 0), (.07, (-6, 20, 0), O), (.18, (10, -20, 0), I), (.78, (8, -18, 0)), (1.0, 0, S)).rot("leftLeg", (0, 0), (.18, (-22, 0, 0), O), (.78, (-22, 0, 0)), (1.0, 0, S)).rot("rightLeg", (0, 0), (.18, (20, 0, 0), O), (.78, (20, 0, 0)), (1.0, 0, S))
    out.append(a)
    # three alike
    a = A("cheer", 1.8)
    for s, n in ((1, "rightArm"), (-1, "leftArm")):
        k = [(0, (-20, 0, 0)), (.16, (-60, 0, 10 * s), O)]
        for i in range(4):
            k += [(.3 + i * .32, (-184, 0, -22 * s), O), (.44 + i * .32, (-136, 0, -30 * s), S)]
        a.rot(n, *k, (1.8, (-20, 0, 0), S))
    hop = [(0, 0), (.16, (0, -2, 0), O)]
    for i in range(4):
        hop += [(.3 + i * .32, (0, 4, 0), O), (.44 + i * .32, (0, -1, 0), I)]
    a.pos("root", *hop, (1.8, 0, S)).rot("waist", (0, 0), (.16, (20, 0, 0), O), (.3, (-14, 0, 0), O), (1.5, (-10, 0, 0)), (1.8, 0, S)).rot("head", (0, 0), (.3, (-18, 0, 0), O), (1.5, (-16, 0, 0)), (1.8, 0, S))
    out.append(a)
    # Open All Night: the tune is in your shoulders (soft, added to whatever you are doing)
    a = A("groove", 1.0, loop=True)
    a.rot("waist", (0, (2, 5, 2)), (.25, (5, 0, 0), S), (.5, (2, -5, -2), S), (.75, (5, 0, 0), S), (1.0, (2, 5, 2), S)).rot("head", (0, (6, 0, 4)), (.25, (-3, 0, 0), S), (.5, (6, 0, -4), S), (.75, (-3, 0, 0), S), (1.0, (6, 0, 4), S))
    out.append(a)
    groove = {"draw", "fan", "close", "half", "kick", "step", "stamp", "bell1", "bell2", "bell3", "ring", "open", "sense", "point", "cheer"}
    js = []
    for a in out:
        if a.name.removeprefix(P) in groove:
            a.extra["override_previous_animation"] = True
        js.append(a)
    save_anims("player", *js)
    print("  player:", len(js), "clips")


if __name__ == "__main__":
    build()

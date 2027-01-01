"""How townspeople move, how the Lodger moves in them, and the scene where he lets you in."""
import math

from .core import Anim, save_anims

P = "animation.gs.person"
CORE = "animation.gs.lodger_core"


def shut(a):
    """Nothing of him shows."""
    return a.scale("long", 0).scale("lhand", 0).scale("seam", 0).scale("smile", 0).scale("rays", 0)


def arm(a, *keys):
    """The long arm: (time, reach in units, easing). Folded to nothing at reach 0."""
    for i in range(5):
        a.pos(f"long{i}", *[(t, (0, 0, -v * i / 5), *e) for t, v, *e in keys])
        a.scale(f"long{i}", *[(t, (1, 1, .02 + v / 5 / 7.2) if v > .5 else (.01, .01, .01), *e) for t, v, *e in keys])
    a.pos("lhand", *[(t, (0, 0, -v + 1), *e) for t, v, *e in keys])
    return a


def people():
    A = []
    a = Anim(f"{P}.look", 1, loop=True)
    a.expr("head", rotation=["query.target_x_rotation", "query.target_y_rotation", 0])
    A.append(a)
    a = Anim(f"{P}.walk", 1, loop=True)
    s = "math.cos(query.modified_distance_moved * 38.17 {0}) * {1} * math.min(query.modified_move_speed * 2.2, 1)"
    a.expr("rightLeg", rotation=[s.format("", 34), 0, 0]).expr("leftLeg", rotation=[s.format("+ 180", 34), 0, 0])
    a.expr("rightArm", rotation=[s.format("+ 180", 26), 0, 0]).expr("leftArm", rotation=[s.format("", 26), 0, 0])
    a.expr("body", position=[0, "math.abs(math.sin(query.modified_distance_moved * 38.17)) * 0.5 * math.min(query.modified_move_speed * 2.2, 1)", 0], rotation=["4 * math.min(query.modified_move_speed * 2.2, 1)", 0, 0])
    A.append(a)
    a = Anim(f"{P}.idle", 4, loop=True)
    a.rot("rightArm", (0, (0, 0, 2)), (2, (2, 0, 4), "sine"), (4, (0, 0, 2), "sine")).rot("leftArm", (0, (0, 0, -2)), (2, (-2, 0, -4), "sine"), (4, (0, 0, -2), "sine"))
    a.pos("body", (0, 0), (2, (0, -.25, 0), "sine"), (4, 0, "sine")).rot("body", (0, (0, 0, .6)), (2, (0, 0, -.6), "sine"), (4, (0, 0, .6), "sine"))
    A.append(a)
    a = Anim(f"{P}.talk", 2.2)
    a.rot("rightArm", (0, 0), (.25, (-62, 24, 0), "out"), (.6, (-50, 4, 8), "sine"), (.95, (-68, 30, 0), "sine"), (1.4, (-54, 0, 10), "sine"), (1.8, (-60, 16, 0), "sine"), (2.2, 0, "sine"))
    a.rot("leftArm", (.5, 0), (.9, (-30, -10, 0), "sine"), (1.5, (-20, 0, -6), "sine"), (2.2, 0, "sine"))
    a.rot("head", (0, 0), (.3, (5, 0, 3), "sine"), (.7, (-3, 0, -2), "sine"), (1.2, (5, 0, 4), "sine"), (1.7, (0, 0, -2), "sine"), (2.2, 0, "sine"))
    A.append(a)
    a = Anim(f"{P}.wave", 1.8)
    a.rot("rightArm", (0, 0), (.25, (-165, 0, -14), "out"), (.45, (-165, 0, 14), "sine"), (.65, (-165, 0, -18), "sine"), (.85, (-165, 0, 14), "sine"), (1.05, (-165, 0, -18), "sine"), (1.3, (-165, 0, 6), "sine"), (1.8, 0, "inout")).rot("body", (0, 0), (.25, (0, 0, 4)), (1.3, (0, 0, 4)), (1.8, 0))
    A.append(a)
    a = Anim(f"{P}.cower", .5, loop=True)
    a.rot("rightArm", (0, (-150, 30, 0)), (.25, (-144, 34, 0), "sine"), (.5, (-150, 30, 0), "sine")).rot("leftArm", (0, (-150, -30, 0)), (.25, (-156, -26, 0), "sine"), (.5, (-150, -30, 0), "sine"))
    a.rot("body", (0, (24, 0, 1.5)), (.25, (26, 0, -1.5)), (.5, (24, 0, 1.5))).rot("head", (0, (20, 0, 0)))
    A.append(a)
    # left behind: face down, then sits up with no idea what day it is
    a = Anim(f"{P}.dazed", 4.2, hold=True)
    a.rot("root", (0, (88, 0, 0)), (1.1, (88, 0, 0)), (1.9, (20, 0, 0), "inout"), (2.6, (26, 0, 0), "sine"), (3.3, (-4, 0, 0), "inout"), (3.7, 0, "sine"))
    a.pos("root", (0, (0, 2, 0)), (1.1, (0, 2, 0)), (1.9, (0, -7, 0), "inout"), (2.6, (0, -7, 0)), (3.3, 0, "inout"))
    for n, sgn in (("rightLeg", 1), ("leftLeg", -1)):
        a.rot(n, (0, (4, 0, sgn * 5)), (1.1, (4, 0, sgn * 5)), (1.9, (-88, sgn * 12, 0), "inout"), (2.6, (-88, sgn * 12, 0)), (3.3, 0, "inout"))
    a.rot("rightArm", (0, (-150, 0, 30)), (1.1, (-150, 0, 30)), (1.6, (-60, 0, 20), "sine"), (2.1, (-140, 30, 0), "out"), (2.3, (-136, 34, 0)), (2.5, (-142, 28, 0)), (2.8, (-138, 34, 0)), (3.4, 0, "inout"))
    a.rot("leftArm", (0, (-130, 0, -40)), (1.1, (-130, 0, -40)), (1.7, (20, 0, -20), "sine"), (2.8, (24, 0, -20)), (3.4, 0, "inout"))
    a.rot("head", (0, (-14, 30, 0)), (1.1, (-14, 30, 0)), (1.9, (20, 0, 8), "sine"), (2.5, (4, 30, 0), "sine"), (2.9, (4, -30, 0), "sine"), (3.5, 0, "sine"))
    A.append(a)

    # ------------------------------------------------------------------ the scene
    # 0 you point. 1 his head turns without him. 3.4 he smiles. 5.3 he knocks. 7.3 the door opens. 10.6 he is out.
    a = Anim(f"{P}.reveal", 13.0, hold=True)
    ticks = [(1.0 + i * .24, -i * 20) for i in range(8)]  # seven ticks of a clock, 140 degrees
    hk = [(0, (0, 0, 0)), (.35, (6, 0, 0), "sine"), (.95, (6, 0, 0))]
    for t, y in ticks[1:]:
        hk += [(t, (6, y + 20, 0)), (t + .05, (6, y - 3, 0), "out"), (t + .09, (6, y, 0))]
    turn = 140
    hk += [(3.0, (6, -turn, 0)), (3.3, (4, 0, 0), "inout"),  # the body slides round underneath
           (3.9, (2, 0, 0)), (4.9, (6, 0, 9), "sine"), (5.78, (6, 0, 9)),
           (5.86, (0, 0, 7)), (5.95, (6, 0, 9), "out"), (6.12, (6, 0, 9)), (6.2, (-1, 0, 7)), (6.32, (4, 0, 8), "out"), (7.2, (0, 0, 0), "sine"),
           (7.34, (-5, 0, 0), "out"), (7.5, (0, 0, 0)), (9.0, (2, 0, 0), "sine"), (10.4, (2, 0, 0)), (10.9, (-20, 0, 0), "out"), (11.3, (-8, 0, 6), "sine"), (12.2, (-12, 0, -4), "sine"), (13, (-8, 0, 0), "sine")]
    a.rot("head", *hk)
    a.rot("root", (0, 0), (3.0, 0), (3.3, (0, -turn, 0), "inout"), (13, (0, -turn, 0)))
    a.rot("body", (3.3, 0), (4.9, (2, 0, 0), "sine"), (7.3, 0), (10.4, 0), (10.75, (-22, 0, 0), "out"), (11.2, (-10, 0, 4), "sine"), (12.1, (-14, 0, -4), "sine"), (13, (-10, 0, 0), "sine"))
    a.pos("root", (10.4, 0), (10.8, (0, 3, 0), "out"), (11.6, (0, 1.5, 0), "sine"), (13, (0, 2.5, 0), "sine"))
    a.rot("rightLeg", (10.4, 0), (10.9, (12, 0, 4), "out"), (13, (8, 0, 3), "sine")).rot("leftLeg", (10.4, 0), (10.9, (-8, 0, -4), "out"), (13, (4, 0, -3), "sine"))
    K = (-152, 0, 27)  # fist at the forehead
    off = (-132, 0, 22)
    a.rot("rightArm", (0, (-34, 0, 0)), (.35, (-22, 0, 2), "out"), (3.0, (0, 0, 2), "sine"), (5.0, (0, 0, 2)), (5.6, off, "inout"), (5.78, off), (5.86, K, "in"), (5.98, off, "out"), (6.12, off), (6.2, K, "in"), (6.34, off, "out"), (6.9, (0, 0, 3), "inout"),
          (10.4, (0, 0, 3)), (10.8, (30, 0, 26), "out"), (11.4, (6, 0, 12), "sine"), (12.2, (12, 0, 8), "sine"), (13, (6, 0, 10), "sine"))
    a.rot("leftArm", (0, 0), (10.4, (0, 0, -2)), (10.8, (34, 0, -26), "out"), (11.5, (4, 0, -12), "sine"), (12.3, (12, 0, -8), "sine"), (13, (6, 0, -10), "sine"))
    a.scale("smile", (0, 0), (3.5, 0), (3.6, (.34, .7, 1)), (4.4, (1.12, 1.15, 1), "sine"), (7.28, (1.12, 1.15, 1)), (7.3, 0))
    a.scale("seam", (0, 0), (4.45, 0), (5.1, (.6, 1, 1), "sine"), (5.84, (.6, 1, 1)), (5.88, (2.4, 1, 1)), (6.1, (.8, 1, 1)), (6.22, (3, 1, 1)), (6.6, (1, 1, 1)), (7.3, (1, 1, 1)), (7.36, (2.5, 1, 1)), (7.5, 0))
    dk = lambda s: [(0, 0), (7.3, 0), (7.38, (0, s * 9, 0), "out"), (7.62, (0, s * 7, 0)), (8.5, (0, s * 96, 0), "inout"), (8.9, (0, s * 112, 0), "out"), (10.6, (0, s * 112, 0)), (10.8, (0, s * 138, 0), "out"), (11.2, (0, s * 122, 0), "sine"), (12.1, (0, s * 130, 0), "sine"), (13, (0, s * 124, 0), "sine")]
    a.rot("door_r", *dk(1)).rot("door_l", *dk(-1))
    a.scale("rays", (0, 0), (7.36, 0), (7.45, (.1, 1, .6)), (7.62, (.06, 1, .4)), (7.95, (.22, 1, .5)), (8.1, 0), (10.55, 0), (10.8, (1.5, 1.3, 1.5), "out"), (13, (1.1, 1, 1.2), "sine"))
    # inside: tea goes down, the shade tips up, one eye
    a.rot("li_body", (0, (16, 0, 0)), (8.7, (16, 0, 0)), (9.3, (-4, 0, 0), "sine"), (10.1, (-2, 8, 0), "sine"), (10.55, (26, 0, 0), "out"), (10.75, (-10, 0, 0), "in"), (13, (-4, 0, 0)))
    a.rot("li_shade", (0, (14, 0, 0)), (8.9, (14, 0, 0)), (9.5, (-16, 0, 5), "back"), (13, (-12, 0, 5)))
    a.rot("li_arm", (0, (-26, 0, 0)), (8.4, (-26, 0, 0)), (9.0, (12, 0, 0), "sine"), (13, (12, 0, 0)))
    a.scale("li_eye", (0, 1), (9.55, 1), (9.62, (1, .1, 1)), (9.72, 1), (9.86, 1), (9.92, (1, .1, 1)), (10.02, 1.25, "out"), (13, 1.1))
    # the arm unfolds out of the room and tries its fingers
    a.scale("long", (0, 0), (10.55, 0), (10.56, 1, "step")).scale("lhand", (0, 0), (10.55, 0), (10.6, .6), (10.9, 1.2, "out"))
    arm(a, (0, 0), (10.55, 0), (11.0, 46, "out"), (11.4, 34, "sine"), (12.2, 40, "sine"), (13, 32, "sine"))
    a.rot("long", (10.55, 0), (11.0, (26, 24, 0), "out"), (11.7, (34, 10, 0), "sine"), (12.4, (24, 20, 0), "sine"), (13, (30, 14, 0), "sine"))
    for i in range(4):
        a.rot(f"lf{i}", (10.9, 0), (11.2, (-30 + i * 4, 0, 0), "out"), *[(11.4 + i * .1 + j * .3, (30 if j % 2 == 0 else -18, 0, 0), "sine") for j in range(4)], (13, 0, "sine"))
    A.append(a)

    # ------------------------------------------------------------------ the fight: the body is only a house, and it hangs from him
    def house(a, L, wide=124):
        a.scale("seam", 0).scale("smile", 0)
        n = max(2, round(L / .5))
        a.rot("door_r", *[(L * i / n, (0, wide + (5 if i % 2 else 0), 0), *(("sine",) if i else ())) for i in range(n + 1)])
        a.rot("door_l", *[(L * i / n, (0, -wide - (0 if i % 2 else 5), 0), *(("sine",) if i else ())) for i in range(n + 1)])
        a.scale("rays", (0, (1, 1, 1)), (L / 2, (1.1, 1.1, 1.12), "sine"), (L, 1, "sine"))
        a.rot("li_shade", (0, (-12, 0, 5))).rot("li_body", (0, (-4, 0, 0)))
        return a
    a = house(Anim(f"{P}.l_idle", 2.4, loop=True), 2.4)
    a.pos("root", (0, (0, 1.5, 0)), (1.2, (0, 3, 0), "sine"), (2.4, (0, 1.5, 0), "sine")).rot("body", (0, (-9, 0, 3)), (1.2, (-13, 0, -3), "sine"), (2.4, (-9, 0, 3), "sine")).rot("head", (0, (2, 0, -4)), (1.2, (6, 0, 4), "sine"), (2.4, (2, 0, -4), "sine"))
    a.rot("rightArm", (0, (10, 0, 8)), (1.3, (16, 0, 12), "sine"), (2.4, (10, 0, 8), "sine")).rot("leftArm", (0, (14, 0, -10)), (1.1, (8, 0, -7), "sine"), (2.4, (14, 0, -10), "sine"))
    a.rot("rightLeg", (0, (8, 0, 3)), (1.2, (12, 0, 2), "sine"), (2.4, (8, 0, 3), "sine")).rot("leftLeg", (0, (2, 0, -3)), (1.2, (-3, 0, -2), "sine"), (2.4, (2, 0, -3), "sine"))
    a.scale("long", 1).scale("lhand", 1)
    arm(a, (0, 22), (1.2, 27, "sine"), (2.4, 22, "sine")).rot("long", (0, (48, 20, 0)), (1.2, (42, 28, 0), "sine"), (2.4, (48, 20, 0), "sine"))
    for i in range(4):
        a.rot(f"lf{i}", (0, (20, 0, 0)), (.4 + i * .2, (36, 0, 0), "sine"), (1.4 + i * .2, (10, 0, 0), "sine"), (2.4, (20, 0, 0), "sine"))
    A.append(a)
    a = house(Anim(f"{P}.l_walk", 1.1, loop=True), 1.1, 130)  # toes drag, head goes first
    a.rot("root", (0, (0, 0, 5)), (.55, (0, 0, -5), "sine"), (1.1, (0, 0, 5), "sine")).pos("root", (0, (0, 1, 0)), (.27, (0, 2.6, 0), "sine"), (.55, (0, 1, 0), "sine"), (.82, (0, 2.6, 0), "sine"), (1.1, (0, 1, 0), "sine"))
    a.rot("body", (0, (20, 6, 0)), (.55, (20, -6, 0), "sine"), (1.1, (20, 6, 0), "sine")).rot("head", (0, (-16, -6, 0)), (.55, (-16, 6, 0), "sine"), (1.1, (-16, -6, 0), "sine"))
    a.rot("rightArm", (0, (34, 0, 6)), (.55, (52, 0, 12), "sine"), (1.1, (34, 0, 6), "sine")).rot("leftArm", (0, (52, 0, -12)), (.55, (34, 0, -6), "sine"), (1.1, (52, 0, -12), "sine"))
    a.rot("rightLeg", (0, (38, 0, 0)), (.55, (4, 0, 0), "sine"), (1.1, (38, 0, 0), "sine")).rot("leftLeg", (0, (4, 0, 0)), (.55, (38, 0, 0), "sine"), (1.1, (4, 0, 0), "sine"))
    a.scale("long", 1).scale("lhand", 1)  # the long arm walks too: reaches ahead and pulls
    arm(a, (0, 30), (.4, 46, "sine"), (.5, 46), (1.1, 30, "sine")).rot("long", (0, (52, 0, 0)), (.3, (14, 16, 0), "sine"), (.45, (36, 12, 0), "in"), (1.1, (52, 0, 0), "sine"))
    A.append(a)
    a = house(Anim(f"{P}.l_reach", 1.25), 1.25, 134)
    a.rot("body", (0, (-9, 0, 0)), (.42, (-30, 14, 0), "out"), (.54, (24, -10, 0), "in"), (.8, (18, -6, 0)), (1.25, (-9, 0, 0), "sine")).rot("head", (0, 0), (.42, (-14, 0, 10), "out"), (.54, (-10, 0, 0), "in"), (1.25, 0, "sine"))
    a.pos("root", (0, (0, 1.5, 0)), (.42, (0, 4, 3), "out"), (.54, (0, .5, -3), "in"), (1.25, (0, 1.5, 0), "sine"))
    a.rot("rightArm", (0, (10, 0, 8)), (.42, (-20, 0, 40), "out"), (.56, (60, 0, 10), "in"), (1.25, (10, 0, 8), "sine")).rot("leftArm", (0, (14, 0, -10)), (.42, (-20, 0, -40), "out"), (.56, (60, 0, -10), "in"), (1.25, (14, 0, -10), "sine"))
    a.scale("long", 1).scale("lhand", (0, 1), (.42, 1), (.56, 1.5, "in"), (.8, 1.4), (1.25, 1))
    arm(a, (0, 22), (.3, 6, "sine"), (.42, 4), (.55, 100, "in"), (.62, 96), (.8, 94), (1.1, 20, "in"), (1.25, 22))
    a.rot("long", (0, (48, 20, 0)), (.4, (-50, 30, 0), "out"), (.55, (2, 0, 0), "in"), (.8, (4, 0, 0)), (1.25, (48, 20, 0), "sine"))
    for i in range(4):
        a.rot(f"lf{i}", (0, (20, 0, 0)), (.42, (-46, 0, 0), "out"), (.55, (-30, 0, 0)), (.62, (60, 0, 0), "out"), (.9, (60, 0, 0)), (1.25, (20, 0, 0)))
    A.append(a)
    a = house(Anim(f"{P}.l_keys", 1.0), 1.0, 128)  # shakes its head: the keys fall out forward
    a.rot("body", (0, (-9, 0, 0)), (.3, (-26, 0, 0), "out"), (.42, (22, 0, 0), "in"), (1.0, (-9, 0, 0), "sine"))
    a.rot("head", (0, 0), (.3, (-24, 0, 0), "out"), (.42, (16, 0, 0), "in"), (.5, (4, 26, 0)), (.58, (12, -24, 0)), (.66, (4, 20, 0)), (.76, (8, -12, 0)), (1.0, 0, "sine"))
    a.rot("rightArm", (0, (10, 0, 8)), (.3, (-30, 0, 50), "out"), (.45, (46, 0, 20), "in"), (1, (10, 0, 8), "sine")).rot("leftArm", (0, (14, 0, -10)), (.3, (-30, 0, -50), "out"), (.45, (46, 0, -20), "in"), (1, (14, 0, -10), "sine"))
    a.scale("long", 1).scale("lhand", 1)
    arm(a, (0, 22), (.3, 30, "out"), (.44, 52, "in"), (1, 22, "sine")).rot("long", (0, (48, 20, 0)), (.3, (-64, 50, 0), "out"), (.44, (10, -40, 0), "in"), (1, (48, 20, 0), "sine"))
    A.append(a)
    a = Anim(f"{P}.l_slam", 1.3)  # both doors back, and shut, with everything he has
    a.scale("seam", (0, 0), (.58, 0), (.6, (5, 1.3, 1)), (.95, (1, 1, 1), "out"), (1.05, 0)).scale("smile", 0)
    a.rot("door_r", (0, (0, 124, 0)), (.46, (0, 164, 0), "out"), (.58, (0, -4, 0), "in"), (.63, (0, 3, 0)), (.68, 0), (1.0, 0), (1.3, (0, 124, 0), "back")).rot("door_l", (0, (0, -124, 0)), (.46, (0, -164, 0), "out"), (.58, (0, 4, 0), "in"), (.63, (0, -3, 0)), (.68, 0), (1.0, 0), (1.3, (0, -124, 0), "back"))
    a.scale("rays", (0, 1), (.46, (1.8, 1.5, 1.6), "out"), (.58, 0, "in"), (1.02, 0), (1.3, 1, "out"))
    a.pos("root", (0, (0, 1.5, 0)), (.46, (0, 9, 0), "out"), (.58, (0, 0, 0), "in"), (1.0, 0), (1.3, (0, 1.5, 0), "sine")).rot("body", (0, (-9, 0, 0)), (.46, (-32, 0, 0), "out"), (.58, (30, 0, 0), "in"), (.7, (22, 0, 0)), (1.3, (-9, 0, 0), "sine")).rot("head", (0, 0), (.46, (-20, 0, 0), "out"), (.58, (14, 0, 0), "in"), (1.3, 0, "sine"))
    a.rot("rightArm", (0, (10, 0, 8)), (.46, (-60, 0, 80), "out"), (.58, (20, 0, 30), "in"), (1.3, (10, 0, 8), "sine")).rot("leftArm", (0, (14, 0, -10)), (.46, (-60, 0, -80), "out"), (.58, (20, 0, -30), "in"), (1.3, (14, 0, -10), "sine"))
    a.scale("long", (0, 1), (.3, 0, "in"), (1.1, 0), (1.3, 1)).scale("lhand", (0, 1), (.3, 0), (1.1, 0), (1.3, 1))
    arm(a, (0, 22), (.3, 0, "in"), (1.1, 0), (1.3, 22, "out"))
    A.append(a)
    a = Anim(f"{P}.l_hurt", .3)
    a.rot("body", (0, (-20, 8, 0)), (.1, (4, -5, 0), "out"), (.3, 0, "sine")).rot("head", (0, (-12, 0, 8)), (.3, 0, "sine"))
    A.append(a)
    # moves out: the doors burst, the room is empty, the house comes down
    a = Anim(f"{P}.l_leave", 1.6, hold=True)
    a.scale("seam", 0).scale("smile", 0).scale("long", (0, 1), (.2, 0, "in")).scale("lhand", (0, 1), (.2, 0))
    arm(a, (0, 22), (.2, 0, "in"))
    a.rot("body", *[(i * .05, (-9 + (6 if i % 2 else -6), 0, (5 if i % 3 else -5))) for i in range(9)], (.56, (-38, 0, 0), "out"), (.8, (10, 0, 0), "in"), (1.6, (10, 0, 0)))
    a.rot("door_r", (0, (0, 124, 0)), (.4, (0, 30, 0), "in"), (.5, (0, 168, 0), "out"), (.9, (0, 120, 0), "sine"), (1.5, (0, 0, 0), "in")).rot("door_l", (0, (0, -124, 0)), (.4, (0, -30, 0), "in"), (.5, (0, -168, 0), "out"), (.9, (0, -120, 0), "sine"), (1.5, (0, 0, 0), "in"))
    a.scale("rays", (0, 1), (.5, (2.2, 2, 2), "out"), (.75, 0, "in")).scale("li_root", (0, 1), (.5, 1), (.54, 0))
    a.rot("root", (.7, 0), (1.2, (88, 0, 0), "in"), (1.27, (82, 0, 0)), (1.34, (88, 0, 0))).pos("root", (0, (0, 2, 0)), (.56, (0, 7, 0), "out"), (1.2, (0, 2, 0), "in"))
    a.rot("rightArm", (0, (10, 0, 8)), (.5, (40, 0, 70), "out"), (1.2, (-150, 0, 30), "in")).rot("leftArm", (0, (14, 0, -10)), (.5, (40, 0, -70), "out"), (1.2, (-130, 0, -40), "in"))
    a.rot("rightLeg", (.7, 0), (1.2, (4, 0, 5))).rot("leftLeg", (.7, 0), (1.2, (4, 0, -5)))
    A.append(a)
    # the light goes out
    a = Anim(f"{P}.l_death", 2.2, hold=True)
    a.scale("seam", 0).scale("smile", 0).scale("long", (0, 1), (1.2, 1), (1.4, 0)).scale("lhand", (0, 1), (1.2, 1), (1.4, 0))
    arm(a, (0, 22), (.3, 60, "out"), (.9, 50), (1.3, 0, "in")).rot("long", (0, (48, 20, 0)), (.3, (-50, 0, 0), "out"), (.9, (40, 30, 0), "sine"), (1.3, (80, 0, 0), "in"))
    a.scale("rays", (0, 1), (.1, 1.6), (.2, .2), (.3, 1.4), (.45, .1), (.6, 1.2), (.9, .3), (1.0, 1), (1.15, 0)).scale("li_root", (0, 1), (1.15, 1), (1.3, .2, "in"), (1.35, 0))
    a.rot("body", (0, (-20, 0, 0)), (.3, (-36, 10, 0), "out"), (.9, (-20, -10, 0), "sine"), (1.3, (16, 0, 0), "in"), (2.2, (16, 0, 0))).rot("head", (0, 0), (.3, (-20, 0, 16), "out"), (.9, (-6, 0, -12), "sine"), (1.4, (30, 0, 0), "in"), (2.2, (30, 0, 0)))
    a.rot("door_r", (0, (0, 124, 0)), (.3, (0, 160, 0), "out"), (1.2, (0, 90, 0), "sine"), (1.6, 0, "in")).rot("door_l", (0, (0, -124, 0)), (.3, (0, -160, 0), "out"), (1.2, (0, -90, 0), "sine"), (1.7, 0, "in"))
    a.rot("root", (1.2, 0), (1.8, (-88, 0, 0), "in"), (1.86, (-83, 0, 0)), (1.93, (-88, 0, 0))).pos("root", (0, (0, 3, 0)), (1.2, (0, 2, 0)), (1.8, (0, 2, 0), "in"))
    a.rot("rightArm", (0, (10, 0, 8)), (.3, (-40, 0, 80), "out"), (1.8, (0, 0, 60), "in")).rot("leftArm", (0, (14, 0, -10)), (.3, (-40, 0, -80), "out"), (1.8, (0, 0, -70), "in"))
    A.append(a)
    a = shut(Anim(f"{P}.closed", 1, loop=True))
    A.append(a)
    save_anims("person", *A)


def core():
    A = []
    a = Anim(f"{CORE}.run", .5, loop=True)
    for i in range(6):
        o = (i % 2) * .5
        ph = lambda t: 2 * math.pi * (t / .5 + o)
        ks = [j * .5 / 8 for j in range(9)]
        a.rot(f"li_leg{i}", *[(t, (-16 * max(0, math.sin(ph(t))), 15 * math.cos(ph(t)), 0)) for t in ks])
        a.rot(f"li_tip{i}", *[(t, (12 * max(0, math.sin(ph(t))), 0, 0)) for t in ks])
    a.pos("li_body", *[(j * .0625, (0, .7 * abs(math.sin(2 * math.pi * j / 8)), 0)) for j in range(9)]).rot("li_body", (0, (8, 0, 4)), (.25, (8, 0, -4), "sine"), (.5, (8, 0, 4), "sine"))
    a.rot("li_shade", (0, (-8, 0, -9)), (.25, (-8, 0, 9), "sine"), (.5, (-8, 0, -9), "sine"))
    A.append(a)
    a = Anim(f"{CORE}.idle", 2, loop=True)
    a.pos("li_body", (0, 0), (1, (0, -.5, 0), "sine"), (2, 0, "sine")).rot("li_shade", (0, (0, 0, 3)), (1, (0, 0, -3), "sine"), (2, (0, 0, 3), "sine")).scale("li_eye", (0, 1), (1.3, 1), (1.36, (1, .1, 1)), (1.44, 1), (2, 1))
    A.append(a)
    a = Anim(f"{CORE}.leap", .5, hold=True)
    for i in range(6):
        a.rot(f"li_leg{i}", (0, (30, 0, 0)), (.14, (-50, 0, 0), "out"), (.4, (-20, 0, 0))).rot(f"li_tip{i}", (0, (-40, 0, 0)), (.14, (-60, 0, 0), "out"), (.45, 0, "in"))
    a.scale("li_root", (0, .3), (.14, 1.1, "out"), (.3, 1)).rot("li_root", (0, (-30, 0, 0)), (.45, 0, "sine"))
    A.append(a)
    a = Anim(f"{CORE}.death", 1.0, hold=True)
    a.pos("li_shade", (0, 0), (.25, (0, 9, 0), "out"), (.6, (7, -3, 0), "in"), (1, (8, -4, 0))).rot("li_shade", (0, 0), (.6, (0, 0, -170)), (1, (0, 0, -190)))
    a.scale("li_eye", (0, 1), (.15, 1.6), (.3, 0))
    for i in range(6):
        a.rot(f"li_leg{i}", (0, 0), (.3, (-60, 0, 0), "out"), (.6, (-100, 0, 0), "in")).rot(f"li_tip{i}", (0, 0), (.3, (70, 0, 0)), (.6, (150, 0, 0), "in"))
    a.pos("li_body", (0, 0), (.3, (0, 2, 0), "out"), (.55, (0, -5, 0), "in")).scale("li_root", (0, 1), (.7, 1), (1, 0, "in"))
    A.append(a)
    save_anims("lodger_core", *A)


def main():
    people(), core()


if __name__ == "__main__":
    main()

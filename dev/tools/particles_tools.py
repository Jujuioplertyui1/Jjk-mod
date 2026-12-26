"""The three cursed tools: blades that shut, a lock, bone on bone, and the ash of a curse that left something behind. How it works is written in particle_kit.py."""
import numpy as np

from flipbooks import blast, noise
from particle_kit import AGE, ALONG, ANY, DUST, FLAT, GROW, R1, R2, R3, R4, S, STREAM, T, V, alpha, curve, disc, grad, p, point, scatter, sphere


def rod(u, v, a, b, wide, end):
    """How deep inside a bar from a to b, 1 on its middle line and 0 at its edge. `end`: how wide it still is at b."""
    along = np.clip(((u - a[0]) * (b[0] - a[0]) + (v - a[1]) * (b[1] - a[1])) / ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2), 0, 1)
    return 1 - np.hypot(u - a[0] - along * (b[0] - a[0]), v - a[1] - along * (b[1] - a[1])) / (wide + (end - wide) * along)


def snip(t, u, v, seed):
    """Shears that shut, points up, and then the line where they met."""
    k = round(t * 7)
    if k > 3:
        gone = (k - 3) / 4
        return (1.2 - .7 * gone) * np.clip(1 - np.abs(u) / (.13 * (1 - v * v) * (1.08 - gone) + .001), 0, 1)
    gap, before = (42, 25, 8, 0)[k], (42, 42, 25, 8)[k]  # half the angle between the blades, now and a frame ago
    a, r = np.degrees(np.arctan2(u, .92 - v)), np.hypot(u, .92 - v)  # seen from the bolt at the lower end
    out = np.zeros_like(u)
    for side in (-1, 1):
        off, wide = side * a - gap, 17 * np.clip(1 - (r / 1.84) ** 2, 0, 1)
        blade = (off >= 0) & (off < wide) & (r > .1)
        smear = (off >= wide) & (off < wide + before - gap) & (r > .5) & (r < 1.75)
        out = np.maximum(out, np.where(blade, .4 + .1 * noise(u * 9 + 20, v * 9 + 20, seed) + .55 * np.clip(1 - off / 6, 0, 1), .18 * smear))
    return out


def nick(t, u, v, seed):
    """Two edges leave two cuts that meet. They open at once and close slowly."""
    wide, long = .2 * min(1, .5 + t * 3) * (1 - t) ** .8 + .02, min(1, .55 + t * 2.4)
    one = rod(u, v, (-.86 * long, .52 * long), (.9 * long, -.4 * long), wide, .02)
    two = rod(u, v, (-.72 * long, -.1 * long), (.9 * long, -.4 * long), wide * .7, .02)
    return np.clip(np.maximum(one, two), 0, 1) * (1.2 - .6 * t)


def lock(t, u, v, seed):
    """A padlock. 0 to 3: it falls shut, 4 and 5: it holds, 6 and 7: it has sprung open."""
    k = round(t * 7)
    lift, open_ = (.36, .3, .12, 0, 0, 0, .32, .38)[k], k in (0, 1, 2, 6, 7)
    v = v + (.05 if k == 3 else 0)
    top = -.2 - lift
    bow = np.where(v < top, np.abs(np.hypot(u, v - top) - .35), np.where((u > 0) & open_ & (v > top + .16), 9, np.abs(np.abs(u) - .35)))
    out = np.where(bow < .15, .16, 0.)
    out = np.where(bow < .085, np.where(u < 0, .62, .46), out)
    deep = np.maximum(np.abs(u) - .6, np.abs(v - .4) - .5)
    out = np.where(deep < 0, .16, out)
    out = np.where(deep < -.075, .5 - .16 * u - .2 * (v - .4) + .08 * (noise(u * 5 + 9, v * 5 + 9, seed) - .5), out)
    out = np.where((deep < -.075) & (v < .08), .62, out)
    hole = np.minimum(np.hypot(u, v - .3), np.maximum(np.abs(u) * 1.9, np.abs(v - .48) - .06))
    out = np.where(hole < .22, .16, out)
    return np.where(hole < .13, 1., out)


def chip(t, u, v, seed):
    """Eight splinters of bone, one in every frame."""
    r = np.random.default_rng(seed + round(t * 7) * 13)
    corners = np.sort(r.uniform(-np.pi, np.pi, 3) * .35 + np.array([-2.1, 0, 2.1]))
    long = r.uniform(.45, .95, 3)
    a, rad = np.arctan2(v, u), np.hypot(u, v)
    edge = np.interp(a, corners, long * np.array([1, .75, 1]), period=2 * np.pi) * (.72 + .28 * np.cos((a - corners[round(t * 7) % 3]) * 1))
    return (rad < np.maximum(edge, .28)) * (.56 - .3 * (u + v) * .6 + .16 * noise(u * 7 + 9, v * 7 + 9, seed))


PALETTES = {"tools_blade": [(.1, "#43323F", .4), (.3, "#5A4456", .9), (.42, "#715750", 1), (.56, "#A39A78", 1), (.74, "#DCD4B0", 1), (.9, "#F8F4E0", 1)],
            "tools_lock": [(.1, "#26231A", 1), (.28, "#635A37", 1), (.42, "#857A4A", 1), (.56, "#A5985F", 1), (.68, "#C0B47C", 1), (.9, "#C8F04A", 1)],
            "tools_bone": [(.16, "#2E2A22", .4), (.32, "#544D3E", .8), (.46, "#776F57", 1), (.6, "#A39A78", 1), (.74, "#C4BB95", 1), (.88, "#F1EAD0", 1)]}
SHEETS = {"tools": [("snip", snip, "tools_blade", 811, 64), ("lock", lock, "tools_lock", 817, 64), ("crash", blast, "tools_bone", 823, 64), ("nick", nick, "tools_blade", 829, 32), ("chip", chip, "tools_bone", 831, 32)]}


def build():
    still = point((0, 0, 0))
    # Rusted Shears. One thing to look at: two blades that shut in front of you. The flakes are what comes off them
    p("tools_snip", 1, .4, f"{S} * (0.92 + 0.16 * {T})", "tools/snip", alpha(1, 1, 1, .75, 0), still)
    p("tools_rust", 7, f"0.45 + 0.5 * {R1}", f"0.035 + 0.035 * {R2}", "flake", grad((0, "#AA9082", 1), (.4, "#715750", 1), (1, "#3A2C2B", 0)), sphere(f"0.35 * {S}", scatter(1.6, .3)), f"0.8 + 1.4 * {R3}",
      spin=(f"{R4} * 360", f"({R2} - 0.5) * 700"), motion={"linear_acceleration": [0, -6, 0], "linear_drag_coefficient": 1.2}, lit=True)
    # the wound, and what drips out of it: mauve, never red
    p("tools_nick", 1, .28, f"0.42 * {S}", "tools/nick", alpha(1, 1, .9, .5, 0), still, spin=("math.random(-35, 35)", 0))
    p("tools_drip", 4, f"0.45 + 0.35 * {R1}", f"0.03 + 0.03 * {R2}", "dot", grad((0, "#84677A", 1), (.6, "#5A4456", .95), (1, "#2B2029", 0)), sphere(f"0.24 * {S}", scatter(1.1, .5)), f"0.5 + 0.8 * {R3}",
      motion={"linear_acceleration": [0, -8, 0], "linear_drag_coefficient": .4})
    # Spare Key: what jumps across, the lock, the links that snap shut under it, and the links that fall off again
    p("tools_turn", 3, "variable.life ?? 0.15", [f"0.2 + 0.12 * {R2}", .03], "streak", grad((0, "#F6FFD0", 1), (.4, "#C8F04A", 1), (1, "#86A636", .3)), sphere(.08, V), f"(variable.v ?? 20) * (0.85 + 0.15 * {R3})", **STREAM)
    # mode 0: it falls shut, 1: it holds, 2: it springs open
    p("tools_lock", 1, "variable.life ?? 0.6", f"{S} * ((variable.mode ?? 0) < 0.5 ? 1 + 0.6 * math.clamp(1 - {AGE} * 7, 0, 1) : 1)", "tools/lock",
      ["1", "1", "1", f"(variable.mode ?? 0) < 0.5 ? math.clamp(0.3 + {AGE} * 12, 0, 1) : ((variable.mode ?? 0) < 1.5 ? 1 : math.clamp(2.4 - 2.4 * {T}, 0, 1))"], still,
      frame=f"(variable.mode ?? 0) < 0.5 ? math.min(5, math.floor({AGE} * 18)) : ((variable.mode ?? 0) < 1.5 ? 5 : math.floor(6 + 1.99 * {T}))")
    p("tools_links", 10, f"0.5 + 0.3 * {R1}", f"0.05 + 0.025 * {R2}", "square", grad((0, "#DCD4B0", 0), (.08, "#DCD4B0", 1), (.7, "#A5985F", 1), (1, "#635A37", 0)), disc(f"1.7 * {S}", surface=True, way="inwards"), f"6.6 * {S}",
      spin=(f"{R4} * 360", f"({R2} - 0.5) * 500"), motion={"linear_drag_coefficient": 9})
    p("tools_bits", 7, f"0.4 + 0.4 * {R1}", f"0.045 + 0.025 * {R2}", "square", grad((0, "#C0B47C", 1), (.6, "#857A4A", 1), (1, "#423C27", 0)), disc(S, surface=True), f"0.7 + 1.1 * {R3}",
      spin=(f"{R4} * 360", f"({R2} - 0.5) * 700"), motion={"linear_acceleration": [0, -8, 0], "linear_drag_coefficient": .6}, lit=True)
    # Broken Tusk: the air at the shoulder, the ground under the feet, and whatever was in the way
    p("tools_ram", 2, f"0.16 + 0.1 * {R1}", [f"0.35 + 0.25 * {R2}", .035], "streak", grad((0, "#F1EAD0", 0), (.2, "#DCD4B0", .85), (1, "#776F57", 0)), sphere(f"0.6 * {S}", V), f"1.5 + 2 * {R3}", **ALONG)
    p("tools_grit", 3, f"0.35 + 0.35 * {R1}", f"(0.12 + 0.12 * {R2}) * variable.k", "soft/puff", [*DUST, f"0.6 * (1 - {T})"], disc(f"0.3 * {S}", way=scatter(1.2, .4)), f"0.7 + 1.2 * {R3}", spin=ANY,
      motion={"linear_acceleration": [0, .3, 0], "linear_drag_coefficient": 2.4}, curves=GROW, lit=True)
    p("tools_crash", 1, .36, f"0.9 * {S}", "tools/crash", alpha(1, 1, .95, .6, 0), still, spin=ANY)
    p("tools_chip", 7, f"0.5 + 0.45 * {R1}", f"0.06 + 0.07 * {R2}", "tools/chip", alpha(1, 1, 1, 1, 0), sphere(f"0.25 * {S}", scatter(1.5, .6)), f"2 + 2.6 * {R3}", frame=f"math.floor({R4} * 7.99)",
      spin=(f"{R4} * 360", f"({R2} - 0.5) * 900"), motion={"linear_acceleration": [0, -10, 0], "linear_drag_coefficient": .6}, lit=True)
    # a curse is gone and something stays: its ash is drawn together, a ring closes on the place, and the thing lies there and catches the light
    p("tools_ash", 15, f"0.6 + 0.6 * {R1}", f"0.035 + 0.035 * {R2}", "flake", grad((0, "#43323F", 0), (.15, "#6F5566", 1), (.7, "#84677A", .9), (1, "#2B2029", 0)), sphere(f"1.3 * {S}", "inwards"), f"1.1 + 0.7 * {R3}",
      spin=(f"{R4} * 360", f"({R2} - 0.5) * 400"), motion={"linear_acceleration": [0, .25, 0], "linear_drag_coefficient": .5})
    p("tools_left", 1, .8, f"1.5 * {S} * variable.k", "soft/ripple", grad((0, "#C8F04A", 0), (.2, "#DCD4B0", .8), (.8, "#C8F04A", .9), (1, "#C8F04A", 0)), still, fps=10, loop=True, curves={"k": curve([1, .82, .55, .3, .14])}, **FLAT)
    p("tools_glint", 1, .55, f"0.34 * {S}", "soft/glint", grad((0, "#F6FFD0", 1), (.5, "#C8F04A", 1), (1, "#86A636", 0)), still)

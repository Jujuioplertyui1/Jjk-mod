"""
Particles of the Flyhead swarm: dull wing dust, a flash in the eyes, and the sparks it sees when it has flown into the ground.
All of them use the shared pictures, so there is no sheet of its own. Sent by JJK_BP/scripts/flyhead_fx.js. Its acid is in make_particles.py.
"""
from particle_kit import AGE, ALONG, R1, R2, R3, STREAM, box, curve, p, sphere

SHEETS = {}


def build():
    k = "variable.k"
    p("flyhead_glint", 2, f"0.5 + {R1} * 0.12", f"(0.1 + 0.14 * {R1}) * {k}", "star", ["0.86", "1", "0.52", k], box((.24, .05, .05), (0, 0, 0)),
      spin=(f"{R2} * 90", 160), curves={"k": curve([0, .25, .4, .55, .8, 1, 0])})
    p("flyhead_streak", 3, f"0.18 + {R1} * 0.14", ["0.022", f"(0.16 + 0.2 * {R2}) * {k}"], "streak", ["0.72", "0.78", "0.56", f"0.55 * {k}"], box((.3, .25, .3), (0, 0, 0)),
      curves={"k": curve([.4, 1, .8, .4, 0])}, **ALONG)
    p("flyhead_nip", 6, f"0.12 + {R1} * 0.08", ["0.02", f"0.16 * {k}"], "streak", ["0.88", "0.83", "0.66", k], sphere(.12, "outwards"), f"2.2 + {R2} * 1.4",
      curves={"k": curve([.6, 1, .7, .3, 0])}, **STREAM)
    p("flyhead_daze", 5, f"0.9 + {R1} * 0.1", f"0.055 * {k}", "star", ["0.8", "0.95", "0.35", k], curves={"k": curve([0, 1, .7, 1, .6, 1, 0])},
      path=[f"0.42 * math.cos({AGE} * 470 + {R1} * 360)", f"0.06 * math.sin({AGE} * 800 + {R2} * 360)", f"0.42 * math.sin({AGE} * 470 + {R1} * 360)"])
    p("flyhead_flake", 6, f"0.7 + {R1} * 0.5", [f"0.05 * {k}", f"0.036 * {k} * (0.3 + 0.7 * math.abs(math.cos({AGE} * 420 + {R2} * 360)))"], "flake", ["0.46", "0.47", "0.4", f"0.9 * {k}"],
      box((.35, .25, .35), (f"{R1} - 0.5", f"0.3 + {R2} * 0.7", f"{R3} - 0.5")), f"0.8 + {R2} * 1.2", lit=True,
      motion={"linear_acceleration": [f"0.8 * math.sin({AGE} * 260 + {R1} * 360)", "-2.4", f"0.8 * math.cos({AGE} * 230 + {R3} * 360)"], "linear_drag_coefficient": 2},
      spin=(f"{R3} * 360", f"260 * ({R1} - 0.5)"), curves={"k": curve([1, 1, 1, .7, 0])})

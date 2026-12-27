#!/usr/bin/env python3
"""docs/preview/<curse>.png: six moments of every curse, from its real model and clips, drawn by preview.py. Not from the game.

    python3 dev/tools/make_previews.py [curse ...]
"""
import pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
# curse: (zoom, extra arguments, six poses)
SHEETS = {
    "flyhead": ("1.0", [], "hover+flap@0.1 poise+flap@0.5 dive+flap@0.3 bite+flap@0.4 spit+flap@0.8 dizzy+flap@0.5"),
    "lurker": ("1.35", [], "hide@2 freeze@1 coil@0.5 leap@0.25 claw_l@0.55 topple@0.9"),
    "mimic": ("1.0", ["--hide", "man"], "sit@1 reveal@0.8 idle@0.4 bite@0.5 tongue@0.9 found@1"),
    "slit_woman": ("1.1", [], "idle+alive@1 ask+alive@0.9 bare+grin+alive@1.5 bare+reveal+alive@1.2 bare+snip+alive@0.55 bare+throw+alive@0.6"),
    "latchkey": ("1.0", ["--set", "v.x=0"], "house@0 idle@0.4 slam_l_middle@0.9 full+heavy@1 lunge@1.05 door_hit@0.9"),
    "ganesha": ("1.2", [], "idle@0.4 brace@1.3 sweep@0.9 axe@1.1 open@2 kneel@2"),
}

if __name__ == "__main__":
    wanted = sys.argv[1:] or list(SHEETS)
    if unknown := [name for name in wanted if name not in SHEETS]: sys.exit(f"no such curse: {unknown}")
    for name in wanted:
        zoom, more, poses = SHEETS[name]
        out = ROOT / "docs/preview" / f"{name}.png"
        subprocess.run([sys.executable, str(ROOT / "dev/tools/preview.py"), name, *poses.split(), "--view", "three", "--size", "360", "--columns", "3", "--zoom", zoom, *more, "--out", str(out)], check=True)

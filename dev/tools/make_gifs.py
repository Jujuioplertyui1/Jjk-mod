#!/usr/bin/env python3
"""A GIF of every move of Projection Sorcery and Ten Shadows, drawn on the stage from the pack's own files. Not footage of the game.

    python3 dev/tools/make_gifs.py [scene ...]      four at a time; docs/gifs/<technique>_<move>.gif
"""
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/gifs"
FPS = 12.5  # a GIF counts in hundredths of a second
# scene: (file, camera, from, to, how long the lens is)
MOVES = {
    "run": ("projection_24_frames", "cine", 0, 1.5, 1), "star": ("projection_24_frames_max", "cine", 0, 3.8, 1), "freeze": ("projection_freeze_frame", "cine", 0, 1.8, 1),
    "freeze_hit": ("projection_freeze_break", "cine", 0, 1.8, 1), "freeze_kick": ("projection_freeze_kick", "cine", 0, 2, 1), "scene": ("projection_freeze_scene", "cine", 0, 3, 1),
    "missing": ("projection_missing_frame", "cine", 0, 2.4, 1), "missing_max": ("projection_missing_frame_max", "cine", 0, 3.4, 1), "top": ("projection_top_speed", "cine", 0, 2.4, 1),
    "top_max": ("projection_top_speed_max", "cine", 0, 4.2, 1), "palace": ("projection_time_cell_moon_palace", "cine", 0, 9, 1),
    "dogs": ("shadows_01_divine_dogs", "cine", 0, 3.8, 1), "toad": ("shadows_02_toad", "cine", 0, 3.6, .8), "rabbits": ("shadows_03_rabbit_escape", "cine", 0, 4, .8),
    "nue": ("shadows_04_nue", "cine", 0, 4, .85), "serpent": ("shadows_05_great_serpent", "cine", 0, 4, .85), "deer": ("shadows_06_round_deer", "cine", 0, 4.2, .9),
    "tiger": ("shadows_07_tiger_funeral", "cine", 0, 3.4, .8), "ox": ("shadows_08_piercing_ox", "cine", 0, 4.2, .85), "elephant": ("shadows_09_max_elephant", "cine", 0, 4, .85),
    "mahoraga": ("shadows_10_mahoraga", "cine", 0, 4, .9), "totality": ("shadows_11_dog_totality", "cine", 0, 4.6, .9), "everybody": ("shadows_12_everybody", "cine", 0, 6.2, .9),
    "ritual": ("shadows_13_taming_ritual", "cine", 0, 6.2, .9), "hunt": ("shadows_14_hunt", "cine", 0, 5.2, .85), "step": ("shadows_15_shadow_step", "cine", 0, 2, .8),
    "abyss": ("shadows_16_wells_unknown_abyss", "cine", 0, 4.8, .9), "tidal_bull": ("shadows_17_tidal_bull", "cine", 0, 4.8, .85), "agito": ("shadows_18_merged_beast_agito", "cine", 0, 6.6, .85),
    "wheel": ("shadows_19_the_wheel", "cine", 0, 4.8, .9), "garden": ("shadows_20_chimera_shadow_garden", "cine", 0, 13, 1),
}


def shoot(scene):
    name, camera, start, end, zoom = MOVES[scene]
    with tempfile.TemporaryDirectory() as folder:
        fps = FPS if end - start < 6 else 10
        run = lambda *args, **more: subprocess.run([str(a) for a in args], check=True, capture_output=True, cwd=ROOT, **more)
        run("node", "dev/tools/stage/shoot.mjs", scene, folder, f"{camera}:{start}-{end}/{1 / fps:.5f}", env={**os.environ, "SIZE": "416x234", "ZOOM": str(zoom)})
        out = OUT / f"{name}.gif"
        run("ffmpeg", "-y", "-framerate", fps, "-i", f"{folder}/{scene}_%d.png", "-filter_complex",
            "split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=none:diff_mode=rectangle", "-loop", "0", out)
    return f"{out.name} {out.stat().st_size // 1024} KB"


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        for line in pool.map(shoot, sys.argv[1:] or MOVES):
            print(line, flush=True)

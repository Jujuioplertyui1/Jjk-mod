"""Builds every generated file of the add-on. Same input, same bytes. Run from graveshift/dev: python3 build.py [part ...]"""
import importlib
import sys
import time

PARTS = ["shutter", "props", "arcade", "shows", "coinmaw", "crease", "people", "people_anims", "fx", "items", "particles", "player_anims", "blocks", "ui_art", "ui_json", "sounds", "defs"]


def main():
    want = sys.argv[1:] or PARTS
    for p in PARTS:
        if p not in want:
            continue
        t = time.time()
        print(p)
        m = importlib.import_module(f"gsart.{p}")
        (getattr(m, "main", None) or m.build)()
        print(f"  {time.time() - t:.1f}s")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Changes one marked block of a file that several people work on at the same time, under a lock, so nobody loses a line.

    python3 dev/tools/block.py JJK_RP/texts/en_US.lang mimic                   prints the block
    python3 dev/tools/block.py JJK_RP/texts/en_US.lang mimic < new.txt         puts something else in its place

A block starts with a line that holds <name> and ends with one that holds </name>, both in a comment of that file:
    ## <mimic>  ...  ## </mimic>      in .lang files
    // <mimic>  ...  // </mimic>      in .js files
"""
import fcntl, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    target, name = (ROOT / sys.argv[1]).resolve(), sys.argv[2]
    fresh = None if sys.stdin.isatty() else sys.stdin.read()
    with open(ROOT / "dev/tools/.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        text = target.read_text(encoding="utf-8")
        block = re.compile(rf"(^[^\n]*<{re.escape(name)}>[^\n]*\n)(.*?)(^[^\n]*</{re.escape(name)}>)", re.M | re.S)
        found = block.search(text)
        if not found:
            sys.exit(f"{sys.argv[1]} has no block <{name}>")
        if not fresh or not fresh.strip():
            print(found[2], end="")
            return
        if "\r" in fresh or re.search(r"</?\w+>\s*$", fresh, re.M):
            sys.exit("only the lines between the two markers, without the markers")
        target.write_text(text[:found.start(2)] + fresh.rstrip("\n") + "\n" + text[found.end(2):], encoding="utf-8")
    print(f"{sys.argv[1]}: <{name}> now has {fresh.rstrip(chr(10)).count(chr(10)) + 1} lines")


main()

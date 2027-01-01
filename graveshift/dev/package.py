"""Builds dist/Graveshift_v<version>.mcaddon: one zip with both pack folders. Same input, same bytes.

    python3 package.py            from graveshift/dev

Reads the finished file again afterwards and compares every byte, so a half-written or stale package is noticed here and not on a phone."""
import json
import pathlib
import sys
import zipfile

HOME = pathlib.Path(__file__).resolve().parents[1]
DIST = HOME.parent / "dist"
PACKS = ("BP", "RP")
KINDS = {".json", ".js", ".png", ".ogg", ".lang"}
LONGEST = 80  # the game warns about longer paths inside a pack


def versions():
    """The version, from both manifests. They have to agree with each other and with every link between them."""
    m = {p: json.loads((HOME / p / "manifest.json").read_text()) for p in PACKS}
    v = m["BP"]["header"]["version"]
    found = [x["header"]["version"] for x in m.values()] + [y["version"] for x in m.values() for y in x["modules"]] + [d["version"] for x in m.values() for d in x["dependencies"] if "uuid" in d]
    if any(f != v for f in found):
        sys.exit(f"versions differ: {found}")
    return ".".join(map(str, v))


def contents():
    for p in PACKS:
        for f in sorted((HOME / p).rglob("*")):
            if not f.is_file():
                continue
            rel = f.relative_to(HOME / p).as_posix()
            if f.suffix not in KINDS or any(part.startswith((".", "__")) for part in f.relative_to(HOME).parts):
                sys.exit(f"{p}/{rel} does not belong in a pack")
            if len(rel) > LONGEST:
                sys.exit(f"{p}/{rel} is longer than {LONGEST} characters")
            yield f"Graveshift_{p}/{rel}", f.read_bytes()


def main():
    out = DIST / f"Graveshift_v{versions()}.mcaddon"
    DIST.mkdir(exist_ok=True)
    want = dict(contents())
    with zipfile.ZipFile(out, "w") as z:
        for name, data in want.items():
            info = zipfile.ZipInfo(name, (2027, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_STORED if name.endswith((".png", ".ogg")) else zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, data, compresslevel=9)
    with zipfile.ZipFile(out) as z:
        if z.testzip() or {n: z.read(n) for n in z.namelist()} != want:
            sys.exit("the package does not hold what was put in")
    print(f"{out.relative_to(HOME.parent)}  {len(want)} files, {out.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()

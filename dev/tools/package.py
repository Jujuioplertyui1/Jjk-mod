"""Build dist/JJK_AddOn_v<version>.mcaddon (a zip holding both pack folders). Deterministic."""
import json, pathlib, zipfile


def small(f):
    """The file as it goes into the pack: JSON without its indentation, which is almost half of all bytes. Nobody reads it on a phone."""
    raw = f.read_bytes()
    if f.suffix != ".json": return raw
    data = json.loads(raw)
    tight = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode()
    assert json.loads(tight) == data, f
    return tight


root = pathlib.Path(__file__).resolve().parents[2]
version = ".".join(map(str, json.loads((root / "JJK_BP/manifest.json").read_text())["header"]["version"]))
out = root / "dist" / f"JJK_AddOn_v{version}.mcaddon"
out.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for pack in ("JJK_BP", "JJK_RP"):
        for f in sorted((root / pack).rglob("*")):
            if f.is_file() and not f.name.startswith("."):
                info = zipfile.ZipInfo(f.relative_to(root).as_posix(), (2026, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                z.writestr(info, small(f))
print(out, f"{out.stat().st_size / 1024:.0f} KB")

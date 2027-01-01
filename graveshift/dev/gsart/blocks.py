"""Blocks of the arcade (floor, curb, the dark behind everything), fogs, pack icon and the glyph page for the HUD."""
import math

import numpy as np

from .core import C, RP, BP, ROOT, col, mix, rng, save_png, surface, write_json
from .draw import D
from .palette import BRASS, CREAM, GALV, INK, LAMP, NEWS, NIGHT, PAPER, STEEL, TEAL, TILE, VERMIL, VIOLET, WALLP, G

B = RP / "textures/blocks"


def tile(kind):
    """Old shopping-street tiles: small, worn by ten thousand evenings, laid in a pattern that leads to the drum."""
    c, r = C(32, 32), rng("tile", kind)
    for ty in range(4):
        for tx in range(4):
            m, l = TILE, 3 + int(r.integers(0, 2))
            if kind == "line" and tx in (1, 2):
                m, l = VERMIL, 2
            if kind == "star" and (tx + ty) % 2 == 0:
                m, l = BRASS, 3
            if kind == "edge" and ty in (0, 3):
                m, l = TEAL, 2
            p = surface(8, 8, m, "north", l, ("t", kind, tx, ty), top=.25, bottom=-.35, grain=.2, scale=3, edge=False)
            c.paste(p, tx * 8, ty * 8)
            c.rect(tx * 8, ty * 8, 8, 1, m[l + 1]).rect(tx * 8, ty * 8, 1, 8, m[l + 1]).rect(tx * 8, ty * 8 + 7, 8, 1, "#2a211f").rect(tx * 8 + 7, ty * 8, 1, 8, "#2a211f")
            if r.random() < .16:  # a cracked one
                x, y = tx * 8 + 2, ty * 8 + 1
                for _ in range(5):
                    c.px(x, y, "#2a211f")
                    x += int(r.integers(0, 2)); y += 1
    if kind == "star":
        d = D(32, 32)
        d.star(15.5, 15.5, 4, 14, 8, VERMIL[3]).star(15.5, 15.5, 2.6, 10, 8, CREAM[5]).ell(12, 12, 19, 19, BRASS[4])
        c.paste(d, 0, 0)
    return c


def backdrop():
    """What lies behind a street when it is shut: nothing, with a few far windows."""
    c, r = C(16, 16, "#06060b"), rng("bd")
    for _ in range(10):
        c.px(int(r.integers(0, 16)), int(r.integers(0, 16)), "#0a0a12")
    return c


def curb():
    c = surface(32, 32, GALV, "north", 2, "curb", top=.2, bottom=-.4, grain=.3, scale=4, edge=False)
    return c.rect(0, 15, 32, 1, GALV[1]).rect(0, 16, 32, 1, GALV[3]).rect(15, 0, 1, 32, GALV[1]).rect(16, 0, 1, 32, GALV[3])


def blocks():
    for k in ("plain", "line", "star", "edge"):
        save_png(tile(k), B / f"gs_tile_{k}.png")
    save_png(backdrop(), B / "gs_backdrop.png")
    save_png(curb(), B / "gs_curb.png")
    names = [f"gs_tile_{k}" for k in ("plain", "line", "star", "edge")] + ["gs_backdrop", "gs_curb"]
    write_json(RP / "textures/terrain_texture.json", {"resource_pack_name": "graveshift", "texture_name": "atlas.terrain", "padding": 8, "num_mip_levels": 4, "texture_data": {n: {"textures": f"textures/blocks/{n}"} for n in names}})
    unbreak = {"minecraft:destructible_by_mining": False, "minecraft:destructible_by_explosion": False, "minecraft:friction": .6, "minecraft:flammable": False, "minecraft:loot": "loot_tables/empty.json"}

    def block(name, tex, extra=None, perms=None, states=None):
        d = {"identifier": f"gs:{name}", "menu_category": {"category": "none"}}
        if states:
            d["states"] = states
        b = {"description": d, "components": {**unbreak, "minecraft:geometry": "minecraft:geometry.full_block", "minecraft:material_instances": {"*": {"texture": tex, "render_method": "opaque"}}, **(extra or {})}}
        if perms:
            b["permutations"] = perms
        write_json(BP / "blocks" / f"{name}.json", {"format_version": "1.21.90", "minecraft:block": b})
    kinds = ["plain", "line", "star", "edge"]
    block("arcade_tile", "gs_tile_plain", {"minecraft:map_color": "#8a7a60"}, states={"gs:pattern": [0, 1, 2, 3, 4]}, perms=[
        {"condition": f"query.block_state('gs:pattern') == {i}", "components": {"minecraft:material_instances": {"*": {"texture": f"gs_tile_{k}", "render_method": "opaque"}}}} for i, k in enumerate(kinds) if i] + [
        {"condition": "query.block_state('gs:pattern') == 4", "components": {"minecraft:material_instances": {"*": {"texture": "gs_curb", "render_method": "opaque"}}}}])
    block("backdrop", "gs_backdrop", {"minecraft:map_color": "#06060b", "minecraft:light_dampening": 15})
    write_json(RP / "blocks.json", {"format_version": [1, 1, 0], "gs:arcade_tile": {"sound": "stone"}, "gs:backdrop": {"sound": "stone"}})
    write_json(BP / "loot_tables/empty.json", {})


def fogs():
    def fog(name, air, start, end, water=None, typ="render"):
        d = {"format_version": "1.16.100", "minecraft:fog_settings": {"description": {"identifier": f"gs:{name}"}, "distance": {"air": {"fog_start": start, "fog_end": end, "fog_color": air, "render_distance_type": typ}}}}
        write_json(RP / "fogs" / f"{name}.json", d)
    fog("arcade", "#140d1c", 14, 52, typ="fixed")
    fog("jackpot", "#4a2408", 20, 70, typ="fixed")
    fog("sense", "#0b2236", 6, 40, typ="fixed")
    fog("room", "#170608", 2, 26, typ="fixed")
    fog("shut", "#05040a", 1, 9, typ="fixed")


# ------------------------------------------------------------------ glyphs (page E4: 16 x 16 cells of 32 px)
GLYPHS = "hex1 hexh hex0 hexg ball_white ball_red ball_blue ball_green ball_gold ball_q ball_0 ticket ticket0 bell star star0 eye clock stamp lock haunt person cross check".split()
GL = {n: chr(0xE400 + i) for i, n in enumerate(GLYPHS)}


def glyphs():
    S = 32
    page = C(S * 16, S * 16)

    def put(i, name, c):
        page.paste(c, (i % 16) * S, (i // 16) * S)
        assert GLYPHS[i] == name, (i, name)

    def lantern(lit, half=False, gold=False, low=False):
        d = D(S, S)
        body = (VERMIL if not gold else BRASS) if lit or half else INK
        lv = 3 if lit else 2
        d.ell(5, 6, 26, 26, "#120c12").ell(6, 7, 25, 25, body[lv])
        for i, y in enumerate((10, 14, 18, 22)):
            d.rect(8 if i in (0, 3) else 6, y, 16 if i in (0, 3) else 20, 1, body[lv - 1])
        if lit or half:
            hot = ("#fff6d8", "#ffd98a", "#ff8a3a") if not gold else ("#fffdf0", "#fff0a8", "#ffd24a")
            d.ell(9, 9, 22, 23, hot[2]).ell(11, 11, 20, 21, hot[1]).ell(13, 13, 18, 19, hot[0])
            if half:  # only the lower part burns
                d.rect(6, 7, 20, 9, INK[2]).ell(6, 7, 25, 25, (0, 0, 0, 0)) if False else None
                for y in range(7, 16):
                    for x in range(6, 26):
                        if d.a[y, x, 3] and (x - 15.5) ** 2 / 98 + (y - 16) ** 2 / 81 <= 1:
                            d.a[y, x] = col(INK[3] if y % 4 != 2 else INK[1])
        d.rect(10, 3, 12, 4, "#120c12").rect(11, 4, 10, 2, INK[4]).rect(10, 25, 12, 4, "#120c12").rect(11, 26, 10, 2, INK[4]).rect(15, 0, 2, 4, "#120c12")
        return d
    put(0, "hex1", lantern(True))
    put(1, "hexh", lantern(False, half=True))
    put(2, "hex0", lantern(False))
    put(3, "hexg", lantern(True, gold=True))

    def ball(c, dark, hot):
        d = D(S, S)
        d.ell(2, 2, 29, 29, "#120c12").ell(4, 4, 27, 27, dark).ell(4, 4, 25, 25, c).ell(8, 7, 15, 13, hot).rect(9, 8, 3, 2, "#ffffff")
        return d
    for i, (n, c, k, h) in enumerate((("white", "#f6efdc", "#b9aa88", "#ffffff"), ("red", "#e2452f", "#7d1a1a", "#ff9a7a"), ("blue", "#3f8fd0", "#1b4070", "#9ed8ff"), ("green", "#58b04a", "#235a2a", "#b6f08e"), ("gold", "#f6b93a", "#8a4f12", "#fff2a8"))):
        put(4 + i, f"ball_{n}", ball(c, k, h))
    d = D(S, S)
    d.ell(2, 2, 29, 29, "#120c12").ell(4, 4, 27, 27, INK[2]).text(12, 9, "?", CREAM[4], 2)
    put(9, "ball_q", d)
    d = D(S, S)
    d.ell(2, 2, 29, 29, "#120c12").ell(4, 4, 27, 27, INK[1]).ell(7, 7, 24, 24, INK[0])
    put(10, "ball_0", d)
    c = C(S, S).rect(2, 7, 28, 18, "#120c12").rect(4, 9, 24, 14, CREAM[5]).rect(4, 9, 3, 14, VERMIL[3]).rect(25, 9, 3, 14, VERMIL[3]).rect(10, 12, 12, 3, VERMIL[3]).rect(10, 17, 9, 2, INK[3])
    for y in (11, 15, 19):
        c.rect(2, y, 2, 2, (0, 0, 0, 0)).rect(28, y, 2, 2, (0, 0, 0, 0))
    put(11, "ticket", c)
    c2 = C.of(c.a)
    c2.a[..., :3] = (c2.a[..., :3] * .32).astype("uint8")
    put(12, "ticket0", c2)
    d = D(S, S)
    d.rect(12, 2, 8, 5, "#120c12").poly([(4, 25), (9, 9), (16, 5), (23, 9), (28, 25)], "#120c12").poly([(7, 23), (11, 10), (16, 7), (21, 10), (25, 23)], BRASS[4]).poly([(9, 22), (12, 11), (15, 8), (14, 22)], BRASS[6]).rect(4, 23, 24, 4, "#120c12").rect(5, 24, 22, 2, BRASS[3]).ell(13, 25, 18, 30, "#120c12").ell(14, 26, 17, 29, GALV[4])
    put(13, "bell", d)
    d = D(S, S)
    d.star(15.5, 16, 6, 15.5, 5, "#120c12").star(15.5, 16, 5, 12.5, 5, BRASS[4]).star(15.5, 15, 3, 7, 5, BRASS[6])
    put(14, "star", d)
    d = D(S, S)
    d.star(15.5, 16, 6, 15.5, 5, "#120c12").star(15.5, 16, 5, 12.5, 5, INK[3])
    put(15, "star0", d)
    # second row: an eye, a clock, a stamp, a lock, marks for the sense tags
    d = D(S, S)
    d.poly([(1, 16), (9, 7), (23, 7), (30, 16), (23, 25), (9, 25)], "#120c12").poly([(4, 16), (10, 9), (22, 9), (27, 16), (22, 23), (10, 23)], "#e9f8ff").ell(10, 9, 21, 22, "#3f8fd0").ell(13, 12, 18, 19, "#10283c").rect(12, 11, 3, 3, "#ffffff")
    put(16, "eye", d)
    d = D(S, S)
    d.ell(2, 2, 29, 29, "#120c12").ell(4, 4, 27, 27, CREAM[5]).ell(6, 6, 25, 25, CREAM[6]).rect(15, 8, 2, 9, INK[1]).rect(15, 15, 7, 2, INK[1]).rect(15, 5, 2, 2, VERMIL[3]).rect(15, 25, 2, 2, VERMIL[3]).rect(5, 15, 2, 2, VERMIL[3]).rect(25, 15, 2, 2, VERMIL[3])
    put(17, "clock", d)
    d = D(S, S)
    d.ell(2, 2, 29, 29, VERMIL[3]).ell(5, 5, 26, 26, (0, 0, 0, 0)).ell(7, 7, 24, 24, VERMIL[3]).star(15.5, 16, 3.2, 7.5, 5, CREAM[6])
    put(18, "stamp", d)
    d = D(S, S)
    d.rect(5, 13, 22, 17, "#120c12").rect(7, 15, 18, 13, BRASS[3]).rect(7, 15, 18, 2, BRASS[5]).ell(8, 2, 23, 20, "#120c12").ell(11, 5, 20, 18, (0, 0, 0, 0)).rect(7, 15, 18, 13, BRASS[3]).rect(14, 18, 4, 7, "#120c12")
    put(19, "lock", d)
    d = D(S, S)
    d.poly([(6, 29), (3, 18), (8, 11), (9, 4), (15, 9), (20, 2), (23, 11), (28, 18), (25, 29)], "#120c12").poly([(9, 27), (6, 18), (11, 12), (12, 8), (16, 12), (19, 7), (21, 13), (25, 19), (22, 27)], VIOLET[4]).poly([(12, 27), (11, 20), (15, 15), (20, 20), (19, 27)], "#f3dcff")
    put(20, "haunt", d)
    d = D(S, S)
    d.ell(9, 2, 22, 14, "#120c12").poly([(3, 30), (6, 16), (25, 16), (28, 30)], "#120c12").ell(11, 4, 20, 12, "#9ed8ff").poly([(6, 28), (8, 18), (23, 18), (25, 28)], "#4aa0d8")
    put(21, "person", d)
    d = D(S, S)
    d.poly([(3, 8), (9, 2), (16, 9), (23, 2), (29, 8), (22, 16), (29, 24), (23, 30), (16, 23), (9, 30), (3, 24), (10, 16)], "#120c12").poly([(6, 8), (9, 5), (16, 12), (23, 5), (26, 8), (19, 16), (26, 24), (23, 27), (16, 20), (9, 27), (6, 24), (13, 16)], "#ff6a4a")
    put(22, "cross", d)
    d = D(S, S)
    d.poly([(2, 17), (7, 12), (13, 18), (25, 4), (30, 9), (13, 28)], "#120c12").poly([(5, 17), (7, 15), (13, 21), (25, 7), (27, 9), (13, 25)], "#a8ee82")
    put(23, "check", d)
    save_png(page, RP / "font/glyph_E4.png")
    return GL


def icon():
    """A street that should be closed, and one light still on."""
    d = D(128, 128)
    for y in range(128):
        d.rect(0, y, 128, 1, mix("#0c0916", "#2a1530", y / 128))
    for i, w in enumerate((128, 100, 76, 56)):  # shopfronts to both sides
        x0, x1 = 64 - w / 2, 64 + w / 2
        h0 = 20 + i * 14
        for s in (0, 1):
            a = [(x0, h0), (x0 + 11, h0 + 8), (x0 + 11, 104 - i * 9 + 4), (x0, 116 - i * 9 + 4)]
            if s:
                a = [(127 - x, y) for x, y in a]
            d.poly(a, mix("#3a1c26", "#6b2f2c", i / 3)).poly([(p[0], p[1] + 10) if k < 2 else p for k, p in enumerate(a)], STEEL[1 + (i % 2)])
            for k in range(5):
                t = k / 5
                d.line(a[0][0], a[0][1] + 12 + (a[3][1] - a[0][1] - 12) * t, a[1][0], a[1][1] + 12 + (a[2][1] - a[1][1] - 12) * t, STEEL[0])
    d.poly([(0, 128), (36, 84), (91, 84), (128, 128)], TILE[2])
    for k in range(7):
        d.line(k * 21, 127, 36 + k * 9, 84, TILE[1])
    for y in (88, 94, 102, 113):
        d.rect(0, y, 128, 1, TILE[1])
    for r, a in ((46, "#4a2024"), (38, "#8a3420"), (30, "#d8622a")):  # the glow
        for y in range(128):
            for x in range(128):
                q = math.hypot(x - 63.5, y - 58)
                if q < r and (q < r - 5 or (x + y) % 2):
                    d.a[y, x] = mix(d.a[y, x], col(a), .55)
    d.rect(62, 10, 4, 22, "#120c12")
    d.ell(38, 30, 89, 88, "#120c12").ell(41, 33, 86, 85, VERMIL[3]).ell(44, 35, 83, 83, "#ff6a34").ell(50, 41, 77, 77, "#ffb04a").ell(55, 47, 72, 71, "#ffe9a8")
    for y in (42, 50, 58, 66, 74):
        hw = 22 * math.sqrt(max(0, 1 - ((y - 59) / 27) ** 2))
        d.rect(64 - hw, y, 2 * hw, 1, "#c8432f")
    d.rect(50, 26, 28, 8, "#120c12").rect(52, 28, 24, 4, INK[4]).rect(50, 84, 28, 8, "#120c12").rect(52, 86, 24, 4, INK[4])
    k = D(128, 128)  # keyhole: somebody lives in there
    k.ell(57, 50, 70, 63, "#2a0c10").poly([(61, 60), (67, 60), (71, 74), (57, 74)], "#2a0c10")
    d.paste(k, 0, 0)
    d.rect(63, 92, 2, 14, "#c8432f").frame(0, 0, 128, 128, "#120c12").frame(1, 1, 126, 126, BRASS[3]).frame(2, 2, 124, 124, "#120c12")
    big = d.up(2)
    for p in (RP, BP):
        save_png(big, p / "pack_icon.png")


def main():
    blocks(), fogs(), glyphs(), icon()
    print("  blocks 2, fogs 5, glyphs", len(GL))


if __name__ == "__main__":
    main()

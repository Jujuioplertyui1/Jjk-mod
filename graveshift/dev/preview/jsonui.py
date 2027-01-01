"""Draws Minecraft JSON UI without Minecraft: reads the pack's real ui folder and the forms and HUD lines a test run wrote down.

Only what our files use is understood (inheritance, variables with defaults and requirements, bindings to a form, expressions,
percent and content sizes, anchors, layers, nineslice, flip books, text with colour codes). An unknown property is an error, so
a typo in the layout does not pass unnoticed.

    python3 preview/jsonui.py forms.json out_folder [--size 427x240] [--scale 3] [--only name,name]
"""
import argparse
import json
import re
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
RP = ROOT / "RP"
KNOWN = set("""type size max_size min_size anchor_from anchor_to offset layer controls bindings texture keep_ratio uv uv_size nineslice_size base_size alpha propagate_alpha ignored visible variables text
localize color shadow font_type font_scale_factor text_alignment enable_profanity_filter collection_name collection_index factory control_ids namespace focus_enabled focus_magnet_enabled hover_enabled sound_name sound_volume
sound_pitch default_control hover_control pressed_control tts_name button_mappings disable_anim_fast_forward bilinear line_padding""".split())
CODES = {"0": "000000", "1": "0000AA", "2": "00AA00", "3": "00AAAA", "4": "AA0000", "5": "AA00AA", "6": "FFAA00", "7": "C6C6C6", "8": "555555", "9": "5555FF", "a": "55FF55", "b": "55FFFF", "c": "FF5555", "d": "FF55FF", "e": "FFFF55", "f": "FFFFFF",
         "g": "DDD605", "h": "E3D4D1", "i": "CECACA", "j": "443A3B", "m": "971607", "n": "B4684D", "p": "DEB12D", "q": "119F36", "s": "2CBAA8", "t": "21497B", "u": "9A5CC6", "v": "EB7114"}
GAMES_OWN = {"textures/ui/hud_tip_text_background"}  # pictures the game brings along: a grey stand-in is drawn
NARROW = {**dict.fromkeys("i!.,:;|'", 2), **dict.fromkeys("l`", 3), **dict.fromkeys("tI []\"", 4), **dict.fromkeys("fk()<>{}*", 5), "@": 7, "~": 7}


# ------------------------------------------------------------------ letters
NARROW_SHAPES = {  # the game's narrow letters, drawn as rows
    "i": "#|.|#|#|#|#|#", "l": "#.|#.|#.|#.|#.|#.|.#", "t": ".#.|###|.#.|.#.|.#.|.#.|..#", "I": "###|.#.|.#.|.#.|.#.|.#.|###", "!": "#|#|#|#|#|.|#", ".": ".|.|.|.|.|.|#", ",": ".|.|.|.|.|.|#|#", ":": ".|#|.|.|.|.|#", ";": ".|#|.|.|.|.|#|#",
    "'": "#|#|.|.|.|.|.", "|": "#|#|#|#|#|#|#", "f": "..##|.#..|####|.#..|.#..|.#..|.#..", "k": "#...|#...|#..#|#.#.|##..|#.#.|#..#", "(": "..#|.#.|#..|#..|#..|.#.|..#", ")": "#..|.#.|..#|..#|..#|.#.|#..", "\"": "#.#|#.#|...|...|...|...|...",
}


def glyphs():
    src = (ROOT / "dev/node_modules/oled-font-5x7/oled-font-5x7.js").read_text(encoding="utf-8")
    out = {}
    for row, ch in re.findall(r"^\s*((?:0x[0-9A-Fa-f]{2},?\s*){5})//\s(.|\(space\)|\"\\\\\")\s*$", src, re.M):
        cols = [int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]{2})", row)]; ch = {"(space)": " ", '"\\"': "\\"}.get(ch, ch)
        on = [(x, y) for x in range(5) for y in range(8) if cols[x] >> y & 1]
        left = min((x for x, _ in on), default=0)
        out[ch] = [(x - left, y) for x, y in on]
    for ch, rows in NARROW_SHAPES.items():
        out[ch] = [(x, y) for y, r in enumerate(rows.split("|")) for x, c in enumerate(r) if c == "#"]
    out["»"] = [(x + dx, y) for dx in (0, 3) for x, y in ((0, 1), (1, 2), (2, 3), (1, 4), (0, 5))]
    return out


GLYPH = glyphs()


def width(ch, bold):
    return NARROW.get(ch, 6) + (1 if bold else 0)


def runs(text):
    """Splits at colour codes: (character, colour or None, bold)."""
    out, colour, bold, i = [], None, False, 0
    while i < len(text):
        if text[i] == "§" and i + 1 < len(text):
            c = text[i + 1]
            if c == "r":
                colour, bold = None, False
            elif c == "l":
                bold = True
            elif c in CODES:
                colour = CODES[c]
            i += 2; continue
        out.append((text[i], colour, bold)); i += 1
    return out


def wrap(text, most):
    """Lines of characters, broken at spaces, no wider than `most`."""
    lines = []
    line, used, word, wide = [], 0, [], 0

    def flush():
        nonlocal line, used, word, wide
        if used and used + wide > most:
            while line and line[-1][0] == " ":
                line.pop()
            lines.append(line); line, used = [], 0
        line += word; used += wide; word, wide = [], 0
    for ch, c, b in runs(text):
        if ch == "\n":
            flush(); lines.append(line); line, used = [], 0; continue
        word.append((ch, c, b)); wide += width(ch, b)
        if ch == " ":
            flush()
        elif wide > most and len(word) > 1:  # one word longer than the line
            last = word.pop(); wide -= width(last[0], last[2]); flush(); lines.append(line); line, used = [], 0; word, wide = [last], width(last[0], last[2])
    flush(); lines.append(line)
    return lines


def measure(line):
    return max(0, sum(width(c, b) for c, _, b in line) - (1 if line else 0))


# ------------------------------------------------------------------ expressions
TOKEN = re.compile(r"\s*(?:(\()|(\))|'((?:[^'\\]|\\.)*)'|([#$][\w]+)|(-?\d+(?:\.\d+)?)|(=|<|>|-|\+|\*|/)|(and|or|not|true|false)\b)")


def evaluate(src, look):
    toks, i = [], 0
    src = src.strip()
    while i < len(src):
        m = TOKEN.match(src, i)
        if not m:
            raise ValueError(f"cannot read {src!r} at {i}")
        kind = m.lastindex; toks.append((kind, m.group(kind))); i = m.end()
    pos = 0

    def peek():
        return toks[pos] if pos < len(toks) else (None, None)

    def eat():
        nonlocal pos
        pos += 1; return toks[pos - 1]

    def atom():
        k, v = eat()
        if k == 1:
            x = either()
            if eat()[0] != 2:
                raise ValueError(f"bracket in {src}")
            return x
        if k == 3: return v
        if k == 4: return look(v)
        if k == 5: return float(v)
        if k == 7 and v == "not": return not atom()
        if k == 7: return v == "true"
        raise ValueError(f"{v} in {src}")

    def math():
        x = atom()
        while peek()[0] == 6 and peek()[1] in "+-":
            op = eat()[1]; y = atom()
            if isinstance(x, str) or isinstance(y, str):
                x = str(x) + str(y) if op == "+" else str(x).replace(str(y), "")
            else:
                x = x + y if op == "+" else x - y
        return x

    def compare():
        x = math()
        while peek()[0] == 6 and peek()[1] in "=<>":
            op = eat()[1]; y = math(); x = x == y if op == "=" else x < y if op == "<" else x > y
        return x

    def both():
        x = compare()
        while peek() == (7, "and"):
            eat(); y = compare(); x = bool(x) and bool(y)
        return x

    def either():
        x = both()
        while peek() == (7, "or"):
            eat(); y = both(); x = bool(x) or bool(y)
        return x
    x = either()
    if pos != len(toks):
        raise ValueError(f"rest in {src}")
    return x


# ------------------------------------------------------------------ the files
class Pack:
    def __init__(self):
        self.ns, self.pics = {}, {}
        for f in sorted((RP / "ui").glob("*.json")):
            d = json.loads(f.read_text(encoding="utf-8"))
            if "namespace" in d:
                self.ns[d["namespace"]] = {k.split("@")[0]: (k.split("@")[1] if "@" in k else None, v) for k, v in d.items() if k != "namespace"}

    def find(self, ref, here):
        space, name = ref.split(".", 1) if "." in ref else (here, ref)
        if space not in self.ns or name not in self.ns[space]:
            return None, None
        base, body = self.ns[space][name]
        return space, self.merge(base, body, space)

    def merge(self, base, body, here):
        if not base:
            return dict(body)
        if base.startswith("$"):
            return {"$$base": base, **body}
        _, b = self.find(base, here)
        if b is None:
            return {"$$foreign": base, **body}
        return {**b, **body}

    def picture(self, path):
        if path not in self.pics:
            f = RP / f"{path}.png"
            if path in GAMES_OWN:
                self.pics[path] = (Image.new("RGBA", (4, 4), (0, 0, 0, 160)), {}); return self.pics[path]
            if not f.exists():
                raise FileNotFoundError(f"{path}.png")
            extra = f.with_suffix(".json"); self.pics[path] = (Image.open(f).convert("RGBA"), json.loads(extra.read_text()) if extra.exists() else {})
        return self.pics[path]


class Screen:
    """One moment: a form or a HUD line, at one screen size."""

    def __init__(self, pack, w, h, scale, form=None, bar=None, hover=None, smooth=False):
        self.pack, self.w, self.h, self.k, self.form, self.bar, self.hover, self.smooth = pack, w, h, scale, form, bar, hover, smooth
        self.todo, self.notes, self.hot = [], [], []

    # -------------------------------------------------- values
    def bind(self, el, props, index):
        for b in el.get("bindings", []):
            kind = b.get("binding_type", "global"); name = b.get("binding_name"); to = b.get("binding_name_override", name)
            if kind == "collection_details":
                continue
            if kind == "view":
                props[b["target_property_name"]] = evaluate(b["source_property_name"], lambda n: props.get(n, "")); continue
            if kind == "collection":
                buttons = self.form["buttons"]
                if index is None or index >= len(buttons):
                    props[to] = ""; props["#missing"] = True; continue
                q = buttons[index]; props[to] = {"#form_button_text": q["text"], "#form_button_texture": q.get("icon") or "", "#form_button_texture_file_system": "InUserPackage"}[name]; continue
            props[to] = {"#title_text": self.form["title"] if self.form else "", "#form_text": self.form["body"] if self.form else ""}[name]

    @staticmethod
    def length(v, parent, kids, natural):
        """One side: pixels, a share of the parent, of the children together (%c) or of the largest child (%cm)."""
        if isinstance(v, (int, float)):
            return float(v)
        if v == "default":
            return natural
        total = 0.0
        for sign, n, unit in re.findall(r"([+-]?)\s*([\d.]+)\s*(%cm|%c|%|px)?", v):
            x = float(n) * (-1 if sign == "-" else 1)
            total += x * parent / 100 if unit == "%" else x * kids / 100 if unit in ("%c", "%cm") else x
        return total

    # -------------------------------------------------- from description to places
    def element(self, key, body, here, scope, index, layer, box):
        """box: the parent's place (x, y, w, h). Returns this element's size, and remembers what to draw."""
        name, _, ref = key.partition("@")
        if ref.startswith("$"):
            ref = scope[ref]
        space = here
        el = dict(body)
        if ref:
            space, b = self.pack.find(ref, here)
            if b is None:
                self.notes.append(f"{name}: {ref} is the game's own"); return None
            el = {**b, **body}
        if "$$foreign" in el:
            self.notes.append(f"{name}: {el['$$foreign']} is the game's own"); return None
        scope = dict(scope)
        for k, v in el.items():
            if k.startswith("$") and k.endswith("|default"):
                scope.setdefault(k[:-8], v)
        for k, v in el.items():
            if k.startswith("$") and "|" not in k and k != "$$base":
                scope[k] = v
        var = lambda v: [var(x) for x in v] if isinstance(v, list) else scope.get(v, v) if isinstance(v, str) and v.startswith("$") else v
        def known(n):
            """A variable's value; one that holds an expression is worked out."""
            v = scope.get(n, "")
            return evaluate(v, known) if isinstance(v, str) and v.startswith("(") else v
        true = lambda v: known(v) if isinstance(v, str) and v.startswith("$") else evaluate(v, known) if isinstance(v, str) else v
        for rule in el.get("variables", []):
            if evaluate(rule["requires"], known):
                scope.update({k: v for k, v in rule.items() if k != "requires"})
        for k in el:
            if not k.startswith("$") and k not in KNOWN:
                raise KeyError(f"{name}: unknown property {k}")
        g = lambda k, d=None: var(el.get(k, d))
        if true(el.get("ignored", False)) or not true(el.get("visible", True)):
            return None
        index = el.get("collection_index", index)
        props = {"#visible": True}
        self.bind(el, props, index)
        if not props["#visible"]:
            return None
        layer += g("layer", 0)
        px, py, pw, ph = box
        kind = g("type", "panel")
        size, most = g("size", ["default", "default"] if kind in ("label",) else ["100%", "100%"]), g("max_size")
        kids_w = kids_h = 0.0
        text = None
        if kind == "label":
            text = g("text", ""); text = str(props.get(text, text) if text.startswith("#") else text); scale = g("font_scale_factor", 1.0)
            room = self.length(size[0], pw, 0, 1e6)
            if most and most[0] != "default":
                room = min(room, self.length(most[0], pw, 0, 1e6))
            lines = wrap(text, room / scale + .01); natural = (max(map(measure, lines)) * scale, len(lines) * 10 * scale)
        else:
            lines = None; natural = (pw, ph)
        if any(isinstance(s, str) and "%c" in s for s in size):  # needs its children first
            probe = Screen(self.pack, self.w, self.h, self.k, self.form, self.bar); sizes = []
            for c in el.get("controls", []):
                (ck, cb), = c.items(); s = probe.element(ck, cb, space, scope, index, 0, (0, 0, pw, ph))
                if s: sizes.append(s)
            kids_w, kids_h = max((s[0] for s in sizes), default=0), max((s[1] for s in sizes), default=0)
        w, h = self.length(size[0], pw, kids_w, natural[0]), self.length(size[1], ph, kids_h, natural[1])
        if most:
            w, h = min(w, self.length(most[0], pw, kids_w, 1e6)), min(h, self.length(most[1], ph, kids_h, 1e6))
        def anchor(a, x, y):
            return (0 if "left" in a else x if "right" in a else x / 2), (0 if "top" in a else y if "bottom" in a else y / 2)
        ax, ay = anchor(g("anchor_from", "center"), pw, ph); bx, by = anchor(g("anchor_to", "center"), w, h)
        o = g("offset", [0, 0]); x, y = px + ax - bx + self.length(o[0], pw, 0, 0), py + ay - by + self.length(o[1], ph, 0, 0)
        alpha = g("alpha", 1.0); alpha = alpha if isinstance(alpha, (int, float)) else 1.0
        if kind == "image":
            path = g("texture"); path = props.get("#texture", path)
            if path:
                self.todo.append((layer, len(self.todo), "image", path, (x, y, w, h), el, alpha))
        if kind == "label":
            self.todo.append((layer, len(self.todo), "label", lines, (x, y, w, h), (g("color", [1, 1, 1]), g("shadow", False), g("text_alignment", "center"), scale, natural, text, (px, py, pw, ph), name), alpha))
        if kind == "button":
            self.hot.append((x, y, w, h, index))
        states = {el.get("default_control"), el.get("hover_control"), el.get("pressed_control")} - {None}
        for c in el.get("controls", []):
            (ck, cb), = c.items(); cn = ck.split("@")[0]
            if kind == "button" and cn in states and cn != (el["hover_control"] if index is not None and index == self.hover else el["default_control"]):
                continue
            self.element(ck, cb, space, scope, index, layer, (x, y, w, h))
        return w, h

    # -------------------------------------------------- pixels
    def draw(self, back):
        out = back.resize((round(self.w * self.k), round(self.h * self.k))).convert("RGBA"); k = self.k
        for _, _, kind, what, (x, y, w, h), more, alpha in sorted(self.todo, key=lambda t: (t[0], t[1])):
            if kind == "image":
                pic, extra = self.pack.picture(what); how = Image.BILINEAR if self.smooth else Image.NEAREST
                if "uv_size" in more:
                    a, b = more["uv_size"]; u = more.get("uv", [0, 0]); u = [0, 0] if isinstance(u, str) else u; pic = pic.crop((u[0], u[1], u[0] + a, u[1] + b))
                x0, y0, x1, y1 = round(x * k), round(y * k), round((x + w) * k), round((y + h) * k)
                if x1 <= x0 or y1 <= y0: continue
                nine = extra.get("nineslice_size", more.get("nineslice_size"))
                if nine:
                    base = extra.get("base_size", pic.size); f = pic.size[0] / base[0]; n = nine if isinstance(nine, (int, float)) else nine[0]; q = Image.new("RGBA", (x1 - x0, y1 - y0)); W, H = pic.size; sn, dn = round(n * f), round(n * k)
                    for (sx0, sx1, dx0, dx1) in ((0, sn, 0, dn), (sn, W - sn, dn, x1 - x0 - dn), (W - sn, W, x1 - x0 - dn, x1 - x0)):
                        for (sy0, sy1, dy0, dy1) in ((0, sn, 0, dn), (sn, H - sn, dn, y1 - y0 - dn), (H - sn, H, y1 - y0 - dn, y1 - y0)):
                            if dx1 > dx0 and dy1 > dy0: q.paste(pic.crop((sx0, sy0, sx1, sy1)).resize((dx1 - dx0, dy1 - dy0), how), (dx0, dy0))
                    pic = q
                else:
                    pic = pic.resize((x1 - x0, y1 - y0), how)
                if alpha < 1: pic.putalpha(pic.getchannel("A").point(lambda a: int(a * alpha)))
                layer = Image.new("RGBA", out.size); layer.paste(pic, (x0, y0)); out = Image.alpha_composite(out, layer)
            else:
                colour, shadow, align, scale, natural, text, (px, py, pw, ph), name = more; px_ = out.load(); W, H = out.size
                if natural[1] > ph + .6 and name != "line": self.notes.append(f"too tall by {natural[1] - ph:.0f}: {text[:40]!r}")
                for n, line in enumerate(what):
                    m = measure(line) * scale; lx = x + {"left": 0, "right": w - m}.get(align, (w - m) / 2); ly = y + n * 10 * scale
                    if m > w + .6: self.notes.append(f"too wide by {m - w:.0f}: {text[:40]!r}")
                    for ch, c, bold in line:
                        col = tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) if c else tuple(round(v * 255) for v in colour[:3])
                        dots = GLYPH.get(ch, GLYPH["?"]) if ch != " " else []
                        for dx, tint in (((1, tuple(v // 4 for v in col)), (0, col)) if shadow else ((0, col),)):
                            for gx, gy in dots + ([(a + 1, b) for a, b in dots] if bold else []):
                                for X in range(round((lx + (gx + dx) * scale) * k), max(round((lx + (gx + dx) * scale) * k) + 1, round((lx + (gx + dx + 1) * scale) * k))):
                                    for Y in range(round((ly + (gy + dx + 1) * scale) * k), max(round((ly + (gy + dx + 1) * scale) * k) + 1, round((ly + (gy + dx + 2) * scale) * k))):
                                        if 0 <= X < W and 0 <= Y < H: px_[X, Y] = (*tint, 255)
                        lx += width(ch, bold) * scale
        return out.convert("RGB")


def backdrop(w, h):
    """Something like a landscape at dusk, so that see-through parts show."""
    im = Image.new("RGB", (w, h)); p = im.load()
    for y in range(h):
        for x in range(w):
            g = y / h; c = (70 + 50 * g, 90 + 40 * g, 130 - 10 * g) if g < .55 else (58, 92, 48) if (x // 8 + y // 8) % 2 else (64, 100, 52); p[x, y] = tuple(int(v) for v in c)
    return im


def main():
    a = argparse.ArgumentParser(); a.add_argument("forms"); a.add_argument("out"); a.add_argument("--size", default="427x240"); a.add_argument("--scale", type=float, default=3); a.add_argument("--only"); a.add_argument("--smooth", action="store_true"); a = a.parse_args()
    w, h = map(int, a.size.split("x")); pack = Pack(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True); back = backdrop(w, h); bad = 0
    for name, s in json.loads(Path(a.forms).read_text(encoding="utf-8")).items():
        if a.only and name not in a.only.split(","): continue
        q = Screen(pack, w, h, a.scale, form=s.get("form"), bar=s.get("bar"), hover=s.get("hover"), smooth=a.smooth); whole = (0, 0, w, h)
        if s.get("form"): q.element("screen@server_form.main_screen_content", {}, "server_form", {}, None, 0, whole); q.element("host@gs_book.host", {}, "gs_book", {}, None, 0, whole)
        else: q.element("line@hud.hud_actionbar_text", {"$actionbar_text": s["bar"]}, "hud", {}, None, 0, whole)
        q.draw(back).save(out / f"{name}.png"); notes = sorted(set(n for n in q.notes if "game's own" not in n)); bad += len(notes)
        print(f"{name}: {len(q.todo)} things" + "".join(f"\n    {n}" for n in notes))
    print(f"{bad} remarks")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""The menu files of the HUD: JJK_RP/ui/jjk_hud.json (ours) and JJK_RP/ui/hud_screen.json (the hook into the game's).

    python3 dev/tools/make_hud_art.py && python3 dev/tools/make_hud.py
    node dev/tools/preview_hud.mjs                    draws it from those files and checks it

The script sends one line as a title (hud.js); its fields have fixed widths, read here from FIELDS. A binding cuts a field out by
counting: ('%.8s' * #line) is its first eight bytes, and taking away the first five leaves three. What it finds is the end of a picture's
name. If anything here is wrong, the game's own HUD stays as it is: the hook only adds, and it hides nothing but a title that starts with our mark.
"""
import json
import re

from make_hud_art import BARS, CREST, HEAD, PANEL, ROOT, WINDOW, bar_rect

RP, SCRIPT = ROOT / "JJK_RP", (ROOT / "JJK_BP" / "scripts" / "hud.js").read_text()
MARK = "jjk:"
SHOWN = re.search(r'SHOWN = "(.+?)"', SCRIPT)[1]
FIELDS = {k: int(n) for k, n in re.findall(r"(\w+): (\d+)", re.search(r"FIELDS = \{(.*?)\n\};", SCRIPT, re.S)[1])}
SCALE = 0.8  # one unit of the drawing on the screen
TAP = 30  # a button with the room around it; Apple asks for 44 points, the phone shows about 1.3 for each of ours
GAP = 4
HOTBAR = 9
LINE = "#preserved_text"  # the name the wiki's pattern uses

start, at = {}, 0
for name, width in FIELDS.items():
    start[name], at = at, at + width
TOTAL = at


def upto(n):
    return f"('%.{n}s' * {LINE})"


def field(name):
    return f"({upto(start[name] + FIELDS[name])} - {upto(start[name])})"


def has(token, there=True):
    same = f"(({LINE} - '{token}') = {LINE})"
    return f"(not {same})" if there else same


def view(expression, target):
    return {"binding_type": "view", "source_control_name": "jjk_data", "source_property_name": expression, "target_property_name": target}


def units(*values):
    return [round(v * SCALE, 2) for v in values]


def picture(name, offset, size, **more):
    """A picture whose file is named by a field."""
    return {"type": "image", "texture": "#texture", "keep_ratio": False, "bilinear": True, "anchor_from": "top_left", "anchor_to": "top_left", "offset": offset,
            "size": size, "bindings": [view(f"('textures/ui/jjk_hud/' + {field(name)})", "#texture")], **more}


def words(expression, offset, size, scale, align="left", **more):
    return {"type": "label", "text": "#text", "localize": False, "shadow": True, "color": [1, 1, 1], "font_scale_factor": scale, "text_alignment": align,
            "anchor_from": "top_left", "anchor_to": "top_left", "offset": offset, "size": size, "bindings": [view(expression, "#text")], **more}


def bar(name, key, layer):
    x0, y0, x1, y1 = bar_rect(key)
    return picture(name, units(x0, y0), units(x1 - x0, y1 - y0), layer=layer)


def panel():
    h, c, m = BARS["h"], BARS["c"], BARS["m"]
    right = lambda b: (b["x1"] - (b["y1"] - b["y0"]) * 0.35) * SCALE + 4  # past the slanted end
    return {
        "type": "panel", "size": units(*PANEL),
        "controls": [
            {"housing": picture("housing", [0, 0], units(*PANEL), layer=1)},
            {"lost": bar("lost", "h", 2)}, {"health": bar("health", "h", 3)}, {"energy": bar("energy", "c", 2)}, {"maximum": bar("maximum", "m", 2)},
            {"emblem": picture("emblem", units(CREST[0] - WINDOW - 1, CREST[1] - WINDOW - 1), units(2 * WINDOW + 2, 2 * WINDOW + 2), layer=4)},
            {"crest": picture("crest", [0, 0], units(*HEAD), layer=5)},
            {"state": picture("state", [0, 0], units(*HEAD), layer=6)},
            {"name": words(f"({LINE} - {upto(TOTAL)})", [44, 2], [96, 10], 0.8, layer=7)},
            {"health_text": words(field("healthText"), [(h["x1"] - 9) * SCALE - 50, h["y0"] * SCALE + 0.9], [50, 10], 0.8, "right", layer=7)},
            {"energy_text": words(field("energyText"), [right(c) + 2, c["y0"] * SCALE - 0.6], [36, 10], 0.7, layer=7)},
            {"maximum_text": words(field("maximumText"), [right(m) + 2, m["y0"] * SCALE - 1.6], [24, 10], 0.7, layer=7, color=[1, 0.86, 0.5])},
        ],
    }


def button(i, offset):
    """Nine invisible targets, one for each slot of the hotbar; only the one where the item lies can be touched."""
    return {
        "type": "panel", "size": [TAP, TAP], "anchor_from": "center", "anchor_to": "center", "offset": offset,
        "bindings": [view(has(f"~{i}-", False), "#visible")],
        "controls": [
            {"face": picture(f"face{i}", [0, 0], [TAP, TAP], layer=1)},
            {"wait": {**words(field(f"wait{i}"), [0, 0], [TAP, 12], 1.2, "center", layer=3), "anchor_from": "center", "anchor_to": "center"}},
            {"taps": {"type": "collection_panel", "collection_name": "hotbar_items", "size": ["100%", "100%"], "layer": 2,
                      "controls": [{f"tap{slot}@jjk_hud.tap": {"collection_index": slot, "bindings": [
                          {"binding_type": "collection_details", "binding_collection_name": "hotbar_items"}, view(has(f"~{i}{'abcdefghi'[slot]}"), "#visible")]}} for slot in range(HOTBAR)]}},
        ],
    }


def cluster(side):
    """MAX on top, the four moves in a square under it, above the jump button and within reach of the thumb."""
    step = (TAP + GAP) / 2
    places = [(-step, -step), (step, -step), (-step, step), (step, step), (0, -3 * step)]
    return {
        "type": "panel", "size": [2 * TAP + GAP, 3 * TAP + 2 * GAP], "anchor_from": f"{side}_middle", "anchor_to": f"{side}_middle",
        "offset": [-10 if side == "right" else 10, -46],
        "bindings": [view(has(f"~{side[0]}"), "#visible")],
        "controls": [{"buttons": {"type": "panel", "size": ["100%", "100%"], "offset": [0, step], "controls": [{f"button{i}": button(i, list(p))} for i, p in enumerate(places)]}}],
    }


OURS = {
    "namespace": "jjk_hud",
    # The wiki's way to keep a title: this panel shows itself for a moment when a line of ours comes in, and that makes it remember the line.
    "data": {
        "type": "panel", "size": [0, 0], "property_bag": {LINE: ""},
        "bindings": [
            {"binding_name": "#hud_title_text_string"},
            {"binding_name": "#hud_title_text_string", "binding_name_override": LINE, "binding_condition": "visibility_changed"},
            {"binding_type": "view", "target_property_name": "#visible",
             "source_property_name": f"(not (#hud_title_text_string = {LINE}) and not ((#hud_title_text_string - '{MARK}') = #hud_title_text_string))"},
        ],
    },
    "touched": {"type": "image", "texture": "textures/ui/jjk_hud/press", "size": ["100%", "100%"], "bilinear": True},
    "tap@hud.gui_hotbar_slot_button_prototype": {
        "$hotbar_collection_name": "hotbar_items", "size": ["100%", "100%"], "default_control": "default", "hover_control": "hover", "pressed_control": "pressed",
        "controls": [{"default": {"type": "panel"}}, {"hover": {"type": "panel"}}, {"pressed@jjk_hud.touched": {}}],
    },
    "panel": panel(),
    "status": {
        "type": "panel", "size": [round(PANEL[0] * SCALE) + 16, round(PANEL[1] * SCALE) + 4], "anchor_from": "top_left", "anchor_to": "top_left",
        "bindings": [view(has(SHOWN), "#visible")],
        "controls": [{"panel@jjk_hud.panel": {"anchor_from": "top_left", "anchor_to": "top_left", "offset": [2, 1]}}],
    },
    "buttons": {
        "type": "panel", "size": ["100%", "100%"], "layer": 6, "bindings": [view(has(SHOWN), "#visible")],
        "controls": [{"right": cluster("right")}, {"left": cluster("left")}],
    },
}
HOOK = {
    "namespace": "hud",
    "root_panel": {"modifications": [{"array_name": "controls", "operation": "insert_back", "value": [{"jjk_data@jjk_hud.data": {}}, {"jjk_buttons@jjk_hud.buttons": {}}]}]},
    # In the stack at the top left, so coordinates and chat move down by themselves.
    "root_panel/chat_stack": {"modifications": [{"array_name": "controls", "control_name": "non_centered_gui_padding", "operation": "insert_after", "value": [{"jjk_status@jjk_hud.status": {}}]}]},
    "hud_title_text": {"bindings": [
        {"binding_name": "#hud_title_text_string"},
        {"binding_type": "view", "source_property_name": f"((#hud_title_text_string - '{MARK}') = #hud_title_text_string)", "target_property_name": "#visible"},
    ]},
}


def dump(value, room=150, indent=0):
    """Short things on one line, long ones opened up: the files stay small and can still be read."""
    flat = json.dumps(value, ensure_ascii=False)
    if len(flat) + indent <= room or not isinstance(value, (dict, list)) or not value:
        return flat
    pad = " " * (indent + 2)
    items = [f"{json.dumps(k)}: {dump(v, room, indent + 2)}" for k, v in value.items()] if isinstance(value, dict) else [dump(v, room, indent + 2) for v in value]
    a, b = "{}" if isinstance(value, dict) else "[]"
    return a + "\n" + ",\n".join(pad + i for i in items) + "\n" + " " * indent + b


(RP / "ui" / "jjk_hud.json").write_text(dump(OURS) + "\n", encoding="utf-8")
(RP / "ui" / "hud_screen.json").write_text(dump(HOOK) + "\n", encoding="utf-8")
print(f"{TOTAL} bytes a line and the name, {len(json.dumps(OURS)) // 1024} KB")

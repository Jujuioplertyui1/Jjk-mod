"""The layout of the Shift Book, the question card and the HUD, written as Minecraft JSON UI.

Every place is given in interface pixels on a 380 x 198 board and written as a share of it, so the book shrinks with a small
screen instead of running over its edge (a phone has at least 320 x 210 of these pixels). Scripts fill it through ordinary form buttons: button number N always sits in the
same place. Without this file the same forms still work, as plain lists.
"""
import json

from .core import ROOT, RP, write_json
from .ui_art import MOVES, SKILLS

UI = RP / "ui"
MARK = "§g§s"  # no text of ours or the game's ever starts like this
PAGE = {"moves": "1", "street": "2", "sense": "3", "haunts": "4", "settings": "5", "admin": "6"}
ASK = "a"
TABS = list(PAGE)
W, H = 380, 198
INK, CREAM, GOLD = [.22, .13, .12], [1, .95, .84], [1, .78, .36]
T = "textures/ui/gs/"


def pct(a, b):
    return f"{a / b * 100 + 1e-4:.4f}%"


def at(x, y, w, h, W=W, H=H):
    return {"anchor_from": "top_left", "anchor_to": "top_left", "offset": [pct(x, W), pct(y, H)], "size": [pct(w, W), pct(h, H)]}


FULL = {"size": ["100%", "100%"]}
IN_LIST = {"binding_type": "collection", "binding_collection_name": "form_buttons"}
TEXT = {**IN_LIST, "binding_name": "#form_button_text"}
PICTURE = [{**IN_LIST, "binding_name": "#form_button_texture", "binding_name_override": "#texture"}, {**IN_LIST, "binding_name": "#form_button_texture_file_system", "binding_name_override": "#texture_file_system"}]


def has(prop, mark):
    return f"(not (({prop} - '{mark}') = {prop}))"


def show_if(expr):
    return {"binding_type": "view", "source_property_name": expr, "target_property_name": "#visible"}


def image(name, layer=1, **kw):
    return {"type": "image", "texture": T + name, "keep_ratio": False, "layer": layer, **FULL, **kw}


def label(scale=.8, color=CREAM, align="center", anchor="center", layer=4, shadow=True, **kw):
    return {"type": "label", "text": "#form_button_text", "localize": False, "color": color, "shadow": shadow, "layer": layer, "font_type": "default", "font_scale_factor": scale, "text_alignment": align,
            "size": ["100%", "default"], "anchor_from": anchor, "anchor_to": anchor, "bindings": [TEXT], **kw}


def face(size, box=None, picture=True, **kw):
    """The look of a button: its picture, and its words in a box (x, y, w, h of a button that is size big)."""
    c = []
    if picture:
        c.append({"picture": {"type": "image", "keep_ratio": False, "layer": 2, **FULL, "bindings": PICTURE}})
    if box:
        c.append({"words": {"type": "panel", **at(*box, *size), "controls": [{"text": label(**kw)}]}})
    return {"type": "panel", **FULL, "controls": c}


def slot(i, look, x, y, w, h, W=W, H=H):
    return {f"slot_{i}": {"type": "collection_panel", "collection_name": "form_buttons", **at(x, y, w, h, W, H), "controls": [{"button@gs_book.button": {"collection_index": i, "$face": f"gs_book.{look}"}}]}}


def words(i, x, y, w, h, **kw):
    """Text that comes as a button of the form but is only there to be read."""
    return {f"words_{i}": {"type": "collection_panel", "collection_name": "form_buttons", **at(x, y, w, h), "controls": [{"box": {"type": "panel", "collection_index": i, **FULL, "controls": [{"text": label(**kw)}]}}]}}


def body(x, y, w, h, W=W, H=H, color=INK, scale=.8, shadow=False):
    return {"body": {"type": "panel", **at(x, y, w, h, W, H), "controls": [{"text": {"type": "label", "text": "#form_text", "localize": False, "color": color, "shadow": shadow, "layer": 4, "font_type": "default", "font_scale_factor": scale, "text_alignment": "left",
                                                                                         "size": ["100%", "default"], "anchor_from": "top_left", "anchor_to": "top_left", "bindings": [{"binding_name": "#form_text"}]}}]}}


# ------------------------------------------------------------------ pages: what sits where
FIRST = len(TABS)
TOP, LEFT, RIGHT = 31, 8, 264
SKILL_AT = {"draw": (0, 0), "extra": (0, 1), "loaded": (0, 2), "golden": (0, 3), "close": (1, 0), "half": (1, 1), "double": (1, 2), "door": (1, 3), "trap": (1, 4), "bell": (2, 0), "ringout": (2, 1), "breath": (2, 3), "wind": (2, 4),
            "sense": (3, 0), "long": (3, 1), "second": (3, 2), "open": (4, 0), "pity": (4, 1), "encore": (4, 2)}


def pages():
    i = FIRST
    p = {}
    p["moves"] = [slot(i + n, "card", LEFT + n % 4 * 64, TOP + n // 4 * 82, 60, 78) for n in range(8)] + [slot(i + 8, "hero", RIGHT, TOP, 108, 128), slot(i + 9, "strip", RIGHT, TOP + 132, 108, 28)]
    town = {"town": {**image("town", 1), **at(6, TOP, 254, 160)}}
    paper = {"paper": {**image("receipt", 1), **at(RIGHT, TOP, 109, 133)}}
    tall = {"paper": {**image("receipt_tall", 1), **at(RIGHT, TOP, 109, 161)}}
    shops = [slot(i + n, "shop", 6 + 2 + 50 * SKILL_AT[k][1], TOP + 3 + 32 * SKILL_AT[k][0], 46, 29) for n, k in enumerate(SKILLS)]
    n = i + len(shops)
    p["street"] = [town, paper, *shops, slot(n, "plain", RIGHT, TOP + 134, 106, 26), body(RIGHT + 8, TOP + 9, 92, 118), words(n + 1, 163, TOP + 104, 90, 14, scale=1.15, color=INK, shadow=False), words(n + 2, 163, TOP + 120, 90, 16, scale=.75, color=INK, shadow=False)]
    p["sense"] = [paper, *[slot(i + n, "row", LEFT, TOP + n * 27, 252, 24) for n in range(6)], slot(i + 6, "plain", RIGHT, TOP + 134, 106, 26), body(RIGHT + 8, TOP + 9, 92, 118)]
    p["haunts"] = [tall, *[slot(i + n, "portrait", LEFT + n * 86, TOP, 80, 160) for n in range(3)], body(RIGHT + 8, TOP + 9, 92, 146)]
    p["settings"] = [tall, *[slot(i + n, "switch", LEFT, TOP + n * 32, 252, 28) for n in range(4)], slot(i + 4, "plain", LEFT, TOP + 132, 124, 28), slot(i + 5, "plain", LEFT + 128, TOP + 132, 124, 28), body(RIGHT + 8, TOP + 9, 92, 146)]
    p["admin"] = [tall, *[slot(i + n, "plate", LEFT + n % 3 * 85, TOP + n // 3 * 41, 82, 37) for n in range(12)], body(RIGHT + 8, TOP + 9, 92, 146)]
    return p


def count(page):
    return max(int(k.split("_")[1]) for c in page for k in c if k.startswith(("slot_", "words_"))) + 1


def book():
    button = {
        "type": "button", **FULL, "$face|default": "gs_book.plain", "focus_enabled": True, "focus_magnet_enabled": True, "hover_enabled": True,
        "sound_name": "gs.ui_tick", "sound_volume": .6, "sound_pitch": 1.0, "default_control": "normal", "hover_control": "over", "pressed_control": "down", "tts_name": "#form_button_text",
        "button_mappings": [{"from_button_id": "button.menu_select", "to_button_id": "button.form_button_click", "mapping_type": "pressed"}, {"from_button_id": "button.menu_ok", "to_button_id": "button.form_button_click", "mapping_type": "focused"}],
        "bindings": [{"binding_type": "collection_details", "binding_collection_name": "form_buttons"}, TEXT, show_if("(not (#form_button_text = ''))")],
        "controls": [{"normal": {"type": "panel", **FULL}}, {"over": image("hover", 7, nineslice_size=2)}, {"down": image("press", 7)}, {"face@$face": {}}],
    }
    close = {
        "type": "button", "focus_enabled": False, "hover_enabled": True, "sound_name": "gs.ui_tick", "sound_volume": .6, "sound_pitch": .9, "default_control": "normal", "hover_control": "over", "pressed_control": "down",
        "button_mappings": [{"from_button_id": "button.menu_select", "to_button_id": "button.menu_exit", "mapping_type": "pressed"}],
        "controls": [{"normal": image("close_0", 5)}, {"over": image("close_0", 5)}, {"down": image("close_1", 5)}],
    }
    chosen = {"type": "image", "texture": T + "chosen", "keep_ratio": False, "layer": 5, "anchor_from": "center", "anchor_to": "center", "size": ["108.7%", "113.8%"], "uv": "@gs_book.ring", "uv_size": [100, 66], "disable_anim_fast_forward": True, "bindings": [TEXT, show_if(has("#form_button_text", "» "))]}
    shop = face((46, 29))
    tab = face((56, 21), (16, 0, 38, 20), scale=.75); words_of = tab["controls"][1]["words"]["controls"]  # the open tab is paper: ink instead of light
    words_of[0]["text"]["bindings"] = [TEXT, show_if(f"(not {has('#form_button_text', '§0')})")]
    words_of.append({"ink": label(scale=.75, color=INK, shadow=False, bindings=[TEXT, show_if(has("#form_button_text", "§0"))])})
    shop["controls"].append({"chosen": chosen})
    ui = {
        "namespace": "gs_book",
        "ring": {"anim_type": "flip_book", "initial_uv": [0, 0], "frame_count": 6, "frame_step": 66, "fps": 9, "reversible": True, "easing": "linear"},
        "button": button, "close": close,
        "tab": tab, "card": face((60, 78), (3, 54, 54, 21), scale=.75), "hero": face((108, 128), (6, 98, 96, 24)), "strip": face((108, 28), (28, 0, 76, 28)),
        "shop": shop, "plain": face((106, 26), (5, 0, 96, 26)), "row": face((252, 24), (26, 0, 220, 24), align="left", scale=.9), "switch": face((252, 28), (10, 0, 196, 28), align="left", scale=.9),
        "portrait": face((80, 160), (3, 126, 74, 31), scale=.75), "plate": face((82, 37), (12, 0, 67, 37), scale=.75), "photo": face((76, 88)),
        "host": {"type": "panel", **FULL, "controls": [
            {"ordinary@server_form.long_form": {"bindings": [{"binding_name": "#title_text"}, show_if(f"(not {has('#title_text', MARK)})")]}},
            {"book@gs_book.board": {}}, {"ask@gs_book.ask": {}}]},
    }
    controls = [{"back": image("book", 1)}, *[slot(n, "tab", 8 + n * 58, 4, 56, 21) for n in range(FIRST)], {"close@gs_book.close": at(355, 5, 18, 18)}]
    for name, content in pages().items():
        controls.append({f"{name}@gs_book.{name}": {}})
        ui[name] = {"type": "panel", **FULL, "layer": 2, "bindings": [{"binding_name": "#title_text"}, show_if(has("#title_text", MARK + "§" + PAGE[name]))], "controls": content}
    ui["board"] = {"type": "panel", "size": [W, H], "max_size": ["100% - 4px", "100% - 4px"], "layer": 4, "bindings": [{"binding_name": "#title_text"}, show_if(f"({has('#title_text', MARK)} and (not {has('#title_text', MARK + '§' + ASK)}))")], "controls": controls}
    AW, AH = 240, 145
    photo = {"photo": {"type": "collection_panel", "collection_name": "form_buttons", **at(12, 12, 76, 88, AW, AH), "controls": [{"box": {"type": "panel", "collection_index": 0, **FULL, "controls": [{"picture@gs_book.photo": {}}]}}]}}
    heading = {"heading": {"type": "panel", **at(98, 13, 130, 14, AW, AH), "controls": [{"text": {**label(scale=1.15, color=GOLD, align="left"), "text": "#title_text", "bindings": [{"binding_name": "#title_text"}]}}]}}
    choice = lambda i, pic, x: {f"choice_{i}": {"type": "panel", **at(x, 108, 106, 26, AW, AH), "controls": [{"back": image(pic, 2)}, slot(i, "choice", 0, 0, 106, 26, 106, 26)]}}
    ui["choice"] = face((106, 26), (4, 0, 98, 26), picture=False, scale=.75)
    ui["ask"] = {"type": "panel", "size": [AW, AH], "max_size": ["100% - 4px", "100% - 4px"], "layer": 4, "bindings": [{"binding_name": "#title_text"}, show_if(has("#title_text", MARK + "§" + ASK))],
                 "controls": [{"back": image("ask", 1)}, photo, heading, body(98, 31, 130, 70, AW, AH, color=CREAM, scale=.9, shadow=True), choice(0, "btn_go", 12), choice(1, "btn_plain", 122)]}
    return ui


# ------------------------------------------------------------------ HUD: an action bar text with invisible marks in front
FLAG = {"night": "1", "sense": "2", "cine": "3", "text": "4", "street": "5", "show": "6", "hex": "7"}
TAG = {"hex": "h", "b0": "i", "b1": "j", "b2": "m", "tickets": "n", "tens": "p", "ones": "q", "stars": "t"}
BALL = {"white": "1", "red": "2", "blue": "3", "green": "4", "gold": "5", "q": "6"}


def sign(mark):
    return f"(not ($actionbar_text = ($actionbar_text - '{mark}')))"


def two(n):
    return f"§{n // 10}§{n % 10}"


def hud():
    """Every test on the text sits in the outermost element, where the game hands it over; what is inside only reads the answers."""
    flag = {f"$gs_{k}": sign(f"§g§{v}") for k, v in FLAG.items()} | {"$gs_ours": sign(MARK)} | {f"$gs_has_{b}": sign("§" + TAG[b]) for b in ("b0", "b1", "b2")}
    pick, rules = {}, []

    def choose(var, options, default):
        """A picture picked by a mark: [(mark, picture)]."""
        pick[var] = T + default; rules.extend({"requires": sign(m), var: T + t} for m, t in options)
    choose("$gs_lamps", [(f"§{TAG['hex']}{two(n)}", f"hex_{n:02d}") for n in range(22)], "hex_00")
    choose("$gs_slips", [(f"§{TAG['tickets']}{two(n)}", f"hud_tickets_{n:02d}") for n in range(13)], "hud_tickets_00")
    choose("$gs_chance", [(f"§{TAG['stars']}§{n}", f"hud_stars_{n}") for n in range(1, 5)], "hud_stars_1")
    for b in ("b0", "b1", "b2"):
        choose(f"$gs_{b}", [(f"§{TAG[b]}§{v}", f"hud_{k}") for k, v in BALL.items()], "hud_q")
    for d in ("tens", "ones"):
        choose(f"$gs_{d}", [(f"§{TAG[d]}§{n}", f"hud_d{n}") for n in range(10)], "hud_d0")
    pic = lambda var, **kw: {"type": "image", "texture": var, "keep_ratio": False, "layer": 3, **kw}
    right = lambda x, y, w, h: {"anchor_from": "top_right", "anchor_to": "top_right", "offset": [-x, y], "size": [w, h]}
    board = {"type": "panel", **right(8, 20, 150, 38), "visible": "$gs_street", "controls": [
        {"back": image("hud_board", 1)},
        *[{f"ball_{n}": pic(f"$gs_b{n}", **at(9.5 + 20 * n, 6.5, 14, 14, 150, 38), visible=f"$gs_has_b{n}")} for n in range(3)],
        {"tickets": pic("$gs_slips", **at(8, 27, 98, 8, 150, 38), visible="(not $gs_show)")}, {"stars": pic("$gs_chance", **at(9, 24, 46, 12, 150, 38), visible="$gs_show")},
        {"tens": pic("$gs_tens", **at(115.5, 6.5, 11, 15, 150, 38))}, {"ones": pic("$gs_ones", **at(128.5, 6.5, 11, 15, 150, 38))}]}
    night = {"type": "panel", **right(8, 20, 75, 20), "visible": "$gs_night", "controls": [{"back": image("hud_night", 1)}, {"tens": pic("$gs_tens", **at(25.5, 2.5, 11, 15, 75, 20))}, {"ones": pic("$gs_ones", **at(38.5, 2.5, 11, 15, 75, 20))}]}
    line = {"type": "label", "text": "$actionbar_text", "localize": False, "enable_profanity_filter": False, "shadow": True, "color": [1, 1, 1], "layer": 31, "text_alignment": "center", "max_size": [260, "default"]}
    spoken = {"type": "image", "texture": T + "hud_plate", "nineslice_size": 2, "size": ["100%c + 14px", "100%c + 7px"], "layer": 2, "anchor_from": "bottom_middle", "anchor_to": "bottom_middle", "offset": [0, -60],
              "visible": "($gs_text and (not $gs_cine))", "controls": [{"line": line}]}
    film = {"type": "panel", **FULL, "visible": "$gs_cine", "layer": 1, "controls": [
        {"top": {"type": "image", "texture": T + "black", "keep_ratio": False, "layer": 1, "anchor_from": "top_middle", "anchor_to": "top_middle", "size": ["200%", "50%"], "offset": [0, "-39%"]}},
        {"bottom": {"type": "image", "texture": T + "black", "keep_ratio": False, "layer": 1, "anchor_from": "bottom_middle", "anchor_to": "bottom_middle", "size": ["200%", "50%"], "offset": [0, "39%"]}},
        {"words": {"type": "panel", "size": ["100%", "100%cm"], "anchor_from": "bottom_middle", "anchor_to": "bottom_middle", "offset": [0, "-15%"], "controls": [{"line": line}]}}]}
    return {
        "namespace": "gs_hud",
        "line": {"type": "panel", **FULL, "layer": 20, "alpha": "@hud.anim_actionbar_text_alpha_out", "propagate_alpha": True, "$actionbar_text|default": "", **flag, **pick, "variables": rules,
                 "controls": [{"plain@gs_hud.plain": {"visible": "(not $gs_ours)"}}, {"ours@gs_hud.ours": {"visible": "$gs_ours"}}]},
        # what the game itself draws, for texts that are not ours
        "plain": {"type": "image", "texture": "textures/ui/hud_tip_text_background", "size": ["100%c + 12px", "100%c + 5px"], "offset": [0, "50% - 68px"], "controls": [{"message": {**line, "enable_profanity_filter": True, "max_size": ["default", "default"]}}]},
        "ours": {"type": "panel", **FULL, "controls": [{"film@gs_hud.film": {}}, {"lanterns@gs_hud.lanterns": {}}, {"eye@gs_hud.eye": {}}, {"board@gs_hud.board": {}}, {"night@gs_hud.night": {}}, {"spoken@gs_hud.spoken": {}}]},
        "film": film, "lanterns": pic("$gs_lamps", **right(8, 4, 109, 13), visible="$gs_hex"), "eye": {**image("hud_eye", 3), **right(120, 2, 16, 16), "visible": "$gs_sense"}, "board": board, "night": night, "spoken": spoken,
    }


def main():
    UI.mkdir(parents=True, exist_ok=True)
    write_json(UI / "_ui_defs.json", {"ui_defs": ["ui/gs_book.json", "ui/gs_hud.json"]})
    write_json(UI / "gs_book.json", book())
    write_json(UI / "gs_hud.json", hud())
    h = hud()
    line = {**h["line"], "offset": [0, 0], "texture": ""}
    write_json(UI / "hud_screen.json", {"namespace": "hud", "hud_actionbar_text@gs_hud.line": line})
    write_json(UI / "server_form.json", {"namespace": "server_form", "main_screen_content": {"type": "panel", **FULL, "controls": [{"server_form_factory": {"type": "factory", "control_ids": {"long_form": "@gs_book.host", "custom_form": "@server_form.custom_form"}}}]}})
    p = pages()
    js = lambda n, v: f"export const {n} = {json.dumps(v, ensure_ascii=False)};\n"
    (ROOT / "BP/scripts/data/pages.js").write_text(
        "// Written by dev/gsart/ui_json.py together with the resource pack's ui folder. Do not edit: change ui_json.py and build again.\n"
        "/** Invisible marks that tell the interface whose text this is and what to draw. */\n"
        + js("MARK", MARK) + js("PAGE", {**PAGE, "ask": ASK}) + js("TABS", TABS) + "/** How many buttons each page has to send, tabs included. */\n" + js("SLOTS", {k: count(v) for k, v in p.items()})
        + js("CARDS", list(MOVES)) + js("SHOPS", list(SKILLS)) + js("FLAG", FLAG) + js("TAG", TAG) + js("BALLS", BALL), encoding="utf-8")
    print("  pages", {k: count(v) for k, v in p.items()})


if __name__ == "__main__":
    main()

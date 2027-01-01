"""Ties models, textures and clips to the game: entity files on both sides, render and animation controllers, attachables,
items, manifests. Also writes scripts/data/tables.js, so scripts and resource pack always mean the same number."""
import json
import re

from .blocks import GL
from .core import BP, RP, write_json

SHUTTERS = ["plain", "umbrella", "fish", "ramen", "lamp", "raffle", "bell", "key", "glasses", "bath", "clock", "star", "s_plain", "s_star", "s_bell", "s_key"]
SHUTTER_ACTS = ["closed", "open", "slam", "roll_up", "fling", "half", "kick", "fold", "slide_left", "trap"]
SHOPS = ["umbrella", "bell", "ramen", "key", "bath", "fish", "clock", "lamp", "glasses", "star"]
DOOR = {"umbrella": "stand", "fish": "crates", "ramen": "stool", "lamp": "board", "bell": "pots", "key": "board", "glasses": "pots", "bath": "stool", "clock": "crates", "star": "stand"}
BALLS = ["white", "red", "blue", "green", "gold", "mystery"]
BALL_ACTS = ["fly", "pop", "tease", "cheer", "sit"]
SHOWS = ["umbrella", "fish", "ramen", "lamp"]
LOOKS = ["clerk", "student", "baker", "courier", "grandma", "nurse"]
TINTS = ["verm", "brass", "steel", "violet", "amber"]
GROUNDS = ["stone", "dirt", "sand", "wood", "grass", "snow", "tile", "red"]
FX = ["ring", "star", "crack", "slash", "dash", "crown", "wave", "pillar", "ribbons", "ribbons_out", "debris", "gap", "ghost_run", "ghost_punch", "ghost_hook", "ghost_air"]
BOOK = {"ring": (8, .5), "star": (6, .3), "crack": (8, 3.0), "slash": (5, .25), "dash": (4, .25)}
DRUM_ACTS = ["idle", "draw", "fever", "reach", "enter"]
BELL_ACTS = ["strike", "hang", "fever"]
MAW_ACTS = ["wake", "roam", "throw", "tip", "coil"]
CREASE_ACTS = ["peel", "roam", "count", "cut_r", "cut_l", "fold", "dive", "unfold", "soggy"]
CIV_ACTS = ["talk", "wave", "cower", "dazed"]
LODGER_ACTS = ["reveal", "l_reach", "l_keys", "l_slam", "l_leave", "roam", "l_death"]
CORE_ACTS = ["leap"]
ITEMS = ["shift_book", "lucky_draw", "closing_time", "side_door", "bell_ringer", "open_arcade", "hex_sense"]
COOL = {"shift_book": .5, "lucky_draw": 1.0, "closing_time": 4.0, "side_door": 5.0, "bell_ringer": .5, "open_arcade": 2.0, "hex_sense": 1.5}

CE = lambda d: {"format_version": "1.10.0", "minecraft:client_entity": {"description": d}}


# ------------------------------------------------------------------ resource pack
def rc(name, geometry, texture, visible=None, uv=None, material="Material.default", arrays=None, extra=None):
    c = {"geometry": geometry, "materials": [{"*": material}], "textures": [texture]}
    if arrays:
        c["arrays"] = arrays
    if visible:
        c["part_visibility"] = visible
    if uv:
        c["uv_anim"] = uv
    if extra:
        c.update(extra)
    RCS[f"controller.render.gs.{name}"] = c
    return f"controller.render.gs.{name}"


RCS, ACS = {}, {}


def acts(name, table, idle=None, blend=0.0, blends=None):
    """Animation controller whose state is simply the number in gs:act. table: act number -> list of animations."""
    states = {"a0": {"animations": idle or []}}
    for i, a in table.items():
        states[f"a{i}"] = {"animations": a}
    for s in states:
        n = int(s[1:])
        states[s]["transitions"] = [{f"a{i}": f"variable.act == {i}.0"} for i in [0, *table] if i != n]
        b = (blends or {}).get(n, blend)
        if b:
            states[s]["blend_transition"] = b
        if not states[s]["animations"]:
            del states[s]["animations"]
    ACS[f"controller.animation.gs.{name}"] = {"initial_state": "a0", "states": states}
    return f"controller.animation.gs.{name}"


def mortal(name, die="die"):
    """Adds a dying state that wins over everything."""
    st = ACS[f"controller.animation.gs.{name}"]["states"]
    for s in st.values():
        s["transitions"].insert(0, {"dying": "!query.is_alive"})
    st["dying"] = {"animations": [die], "transitions": [{"a0": "query.is_alive"}]}


def client(name, geometry, textures, animations, animate, render, init=(), pre=(), scale=None, egg=None, materials=None, locators=None):
    d = {"identifier": f"gs:{name}", "materials": materials or {"default": "entity_emissive_alpha"}, "textures": textures, "geometry": geometry,
         "animations": animations, "scripts": {"initialize": list(init), "pre_animation": list(pre), "animate": animate}, "render_controllers": render}
    if scale:
        d["scripts"]["scale"] = scale
    if not d["scripts"]["initialize"]:
        del d["scripts"]["initialize"]
    if egg:
        d["spawn_egg"] = {"base_color": egg[0], "overlay_color": egg[1]}
    write_json(RP / "entity" / f"{name}.entity.json", CE(d))


ACT = "variable.act = query.property('gs:act');"
SIZE = "query.property('gs:size')"


def resource_side():
    an = lambda f, *names: {n: f"animation.gs.{f}.{n}" for n in names}
    # ---- shutters
    T = {f"t{i}": f"textures/entity/shutter/{'small_' + k[2:] if k.startswith('s_') else 'bay_' + k}" for i, k in enumerate(SHUTTERS)}
    A = {}
    for a in SHUTTER_ACTS:
        A["b_" + a], A["s_" + a] = f"animation.gs.shutter_bay.{a}", f"animation.gs.shutter_small.{a}"
    A["act"] = acts("shutter", {i + 1: [{"b_" + a: "variable.small == 0.0"}, {"s_" + a: "variable.small == 1.0"}] for i, a in enumerate(SHUTTER_ACTS)})
    tilt = {"tilt": "animation.gs.fx.tilt"}
    client("shutter", {"bay": "geometry.gs.shutter_bay", "small": "geometry.gs.shutter_small"}, T, {**A, **tilt}, ["act", "tilt"], [
        {rc("shutter_bay", "Geometry.bay", "Array.skins[query.property('gs:kind')]", arrays={"textures": {"Array.skins": [f"Texture.t{i}" for i in range(16)]}}): "variable.act > 0.0 && variable.small == 0.0"},
        {rc("shutter_small", "Geometry.small", "Array.skins[query.property('gs:kind')]", arrays={"textures": {"Array.skins": [f"Texture.t{i}" for i in range(16)]}}): "variable.act > 0.0 && variable.small == 1.0"}],
        init=["variable.act = 0.0;", "variable.small = 0.0;"], pre=[ACT, "variable.small = query.property('gs:kind') > 11.5 ? 1.0 : 0.0;"], scale=SIZE)
    # ---- drum, bell, ball, can, key
    client("drum", {"default": "geometry.gs.drum"}, {"default": "textures/entity/drum"}, {**an("drum", *DRUM_ACTS), "act": acts("drum", {i + 1: [a] for i, a in enumerate(DRUM_ACTS)}, blends={1: .2, 3: .2, 4: .2})}, ["act"],
           [{rc("drum", "Geometry.default", "Texture.default"): "variable.act > 0.0"}], init=["variable.act = 0.0;"], pre=[ACT], scale=SIZE)
    client("bell", {"default": "geometry.gs.bell"}, {"default": "textures/entity/bell"}, {**an("bell", *BELL_ACTS), "act": acts("bell", {i + 1: [a] for i, a in enumerate(BELL_ACTS)}), "tilt": "animation.gs.fx.tilt"}, ["act", "tilt"],
           [{rc("bell", "Geometry.default", "Texture.default"): "variable.act > 0.0"}], init=["variable.act = 0.0;"], pre=[ACT], scale=SIZE)
    client("ball", {"default": "geometry.gs.ball"}, {c: f"textures/entity/ball/{c}" for c in BALLS[:5]}, {**an("ball", *BALL_ACTS), "act": acts("ball", {i + 1: [a] for i, a in enumerate(BALL_ACTS)})}, ["act"],
           [{rc("ball", "Geometry.default", "Array.skins[variable.skin]", arrays={"textures": {"Array.skins": [f"Texture.{c}" for c in BALLS[:5]]}}): "variable.act > 0.0"}], init=["variable.act = 0.0;", "variable.skin = 0.0;"],
           pre=[ACT, "variable.skin = query.property('gs:color') > 4.5 ? math.mod(math.floor(query.life_time * 11.0), 5.0) : query.property('gs:color');"], scale=SIZE)
    client("can", {"default": "geometry.gs.can"}, {"default": "textures/entity/can"}, an("can", "fly"), ["fly"], [rc("plain", "Geometry.default", "Texture.default")])
    client("key", {"default": "geometry.gs.key"}, {"default": "textures/entity/key"}, {**an("key", "fly", "stuck"), "act": acts("key", {1: ["stuck"]}, idle=["fly"]), "aim": "animation.gs.fx.aim"}, ["act", "aim"], ["controller.render.gs.plain"],
           init=["variable.act = 0.0;"], pre=[ACT], scale="1.3")
    # ---- street
    T = {}
    for k in SHOPS:
        T[f"{k}0"], T[f"{k}1"] = f"textures/entity/street/shopfront_{k}_off", f"textures/entity/street/shopfront_{k}_on"
    T["arch0"], T["arch1"] = "textures/entity/street/arch_off", "textures/entity/street/arch_on"
    props = sorted(set(DOOR.values()))
    vis = [{"*": True}] + [{f"p_{p}": " || ".join(f"variable.kind == {i}.0" for i, k in enumerate(SHOPS) if DOOR[k] == p)} for p in props]
    client("arcade", {"shop": "geometry.gs.shopfront", "arch": "geometry.gs.arch"}, T, {"shop_sway": "animation.gs.shopfront.sway", "arch_sway": "animation.gs.arch.sway"}, [{"shop_sway": "variable.kind < 9.5"}, {"arch_sway": "variable.kind > 9.5"}], [
        {rc("shopfront", "Geometry.shop", "Array.skins[variable.kind * 2.0 + variable.lit]", visible=vis, arrays={"textures": {"Array.skins": [f"Texture.{k}{i}" for k in SHOPS for i in (0, 1)]}}): "variable.kind > -0.5 && variable.kind < 9.5"},
        {rc("arch", "Geometry.arch", "Array.skins[variable.lit]", arrays={"textures": {"Array.skins": ["Texture.arch0", "Texture.arch1"]}}): "variable.kind > 9.5"}],
        init=["variable.kind = -1.0;", "variable.lit = 0.0;"], pre=["variable.kind = query.property('gs:kind');", "variable.lit = query.property('gs:lit') ? (query.property('gs:flick') ? (math.sin(query.life_time * 2600.0) > 0.2 ? 1.0 : 0.0) : 1.0) : 0.0;"])
    client("board", {"default": "geometry.gs.board"}, {"off": "textures/entity/street/board_off", "a": "textures/entity/street/board_a", "b": "textures/entity/street/board_b"}, an("board", "rise"), ["rise"], [
        rc("board", "Geometry.default", "Array.skins[variable.skin]", visible=[{"*": True}] + [{f"heat{i}": f"query.property('gs:heat') > {i}.5"} for i in range(5)], arrays={"textures": {"Array.skins": ["Texture.off", "Texture.a", "Texture.b"]}})],
        init=["variable.skin = 0.0;"], pre=["variable.skin = query.property('gs:lit') ? 1.0 + math.mod(math.floor(query.life_time * (query.property('gs:fast') ? 11.0 : 4.0)), 2.0) : 0.0;"])
    A = {f"{a}{i}": f"animation.gs.show_{s}.{a}" for i, s in enumerate(SHOWS) for a in ("play", "win", "lose")}
    client("stage", {s: f"geometry.gs.show_{s}" for s in SHOWS}, {s: f"textures/entity/street/show_{s}" for s in SHOWS}, {**A, "act": acts("stage", {j + 1: [{f"{a}{i}": f"variable.kind == {i}.0"} for i in range(4)] for j, a in enumerate(("play", "win", "lose"))})}, ["act"],
           [{rc("stage", "Array.geos[variable.kind]", "Array.skins[variable.kind]", arrays={"textures": {"Array.skins": [f"Texture.{s}" for s in SHOWS]}, "geometries": {"Array.geos": [f"Geometry.{s}" for s in SHOWS]}}): "variable.act > 0.0"}],
           init=["variable.act = 0.0;", "variable.kind = 0.0;"], pre=[ACT, "variable.kind = query.property('gs:kind');"])
    # ---- effects: nothing is drawn until the kind is known
    fx_geo = {k: f"geometry.gs.fx_{k}" for k in ("ring", "star", "crack", "slash", "dash", "crown", "wave", "pillar", "ribbons", "debris", "gap", "ghost")}
    T, render, pre = {}, [], ["variable.kind = query.property('gs:kind');", "variable.born = variable.born < 0.0 && variable.kind > 0.0 ? query.life_time : variable.born;", "variable.age = variable.born < 0.0 ? 0.0 : query.life_time - variable.born;"]
    on = lambda *ks: " || ".join(f"variable.kind == {FX.index(k) + 1}.0" for k in ks)
    frame = "0.0"
    for k, (n, sec) in BOOK.items():
        for t in TINTS:
            T[f"{k}_{t}"] = f"textures/entity/fx/{k}_{t}"
        frame = f"variable.kind == {FX.index(k) + 1}.0 ? math.min({n - 1}.0, math.floor(variable.age * {round(n / sec, 3)})) / {n}.0 : ({frame})"
        render.append({rc(f"fx_{k}", f"Geometry.{k}", "Array.skins[query.property('gs:tint')]", uv={"offset": [0.0, "variable.frame"], "scale": [1.0, round(1 / n, 5)]}, arrays={"textures": {"Array.skins": [f"Texture.{k}_{t}" for t in TINTS]}}): on(k)})
    frame = f"{on('ghost_run', 'ghost_punch', 'ghost_hook', 'ghost_air')} ? math.min(3.0, math.floor(variable.age * 8.0)) / 4.0 : ({frame})"
    pre.append(f"variable.frame = {frame};")
    for k in ("crown", "wave"):
        T[k] = f"textures/entity/fx/fx_{k}"
        render.append({rc(f"fx_{k}", f"Geometry.{k}", f"Texture.{k}"): on(k)})
    T["pillar"], T["ribbons"], T["gap"], T["ghost"] = (f"textures/entity/fx/{k}" for k in ("pillar", "ribbons", "gap", "ghost"))
    render.append({rc("fx_pillar", "Geometry.pillar", "Texture.pillar", uv={"offset": [0.0, "math.mod(query.life_time * -1.6, 1.0)"], "scale": [1.0, 1.0]}): on("pillar")})
    render.append({rc("fx_ribbons", "Geometry.ribbons", "Texture.ribbons"): on("ribbons", "ribbons_out")})
    render.append({rc("fx_gap", "Geometry.gap", "Texture.gap"): on("gap")})
    render.append({rc("fx_ghost", "Geometry.ghost", "Texture.ghost", uv={"offset": [0.0, "variable.frame"], "scale": [1.0, 0.25]}): on("ghost_run", "ghost_punch", "ghost_hook", "ghost_air")})
    for g in GROUNDS:
        T[f"deb_{g}"] = f"textures/entity/fx/fx_debris_{g}"
    render.append({rc("fx_debris", "Geometry.debris", "Array.skins[query.property('gs:tint')]", arrays={"textures": {"Array.skins": [f"Texture.deb_{g}" for g in GROUNDS]}}): on("debris")})
    clip = {"crack": "flat", "slash": "flat", "dash": "flat"}
    A = {k: f"animation.gs.fx.{clip.get(k, k)}" for k in FX}
    c = {"initial_state": "wait", "states": {"wait": {"transitions": [{k: on(k)} for k in FX]}, **{k: {"animations": [k]} for k in FX}}}
    ACS["controller.animation.gs.fx"] = c
    client("fx", fx_geo, T, {**A, "act": "controller.animation.gs.fx", "tilt": "animation.gs.fx.tilt"}, ["act", "tilt"], render, init=["variable.born = -1.0;", "variable.age = 0.0;", "variable.kind = 0.0;", "variable.frame = 0.0;"], pre=pre, scale=SIZE)
    # ---- haunts
    gait = ["variable.walk = variable.walk + query.ground_speed * query.delta_time / {stride};", "variable.gait = variable.gait + (math.clamp(query.ground_speed * 1.4, 0.0, 1.0) - variable.gait) * math.min(1.0, query.delta_time * 9.0);"]
    move = lambda s: [g.replace("{stride}", str(s)) for g in gait]
    legs = [{"idle": "1.0 - variable.gait"}, {"walk": "variable.gait"}]
    V = ["variable.act = 0.0;", "variable.walk = 0.0;", "variable.gait = 0.0;"]
    ACS["controller.animation.gs.hurt"] = {"initial_state": "fine", "states": {"fine": {"transitions": [{"hit": "query.hurt_time > 0.0 && query.is_alive"}]}, "hit": {"animations": ["hurt"], "transitions": [{"fine": "query.all_animations_finished"}], "blend_transition": .05}}}
    acts("coinmaw", {1: ["wake"], 2: legs, 3: ["throw"], 4: ["tip"], 5: ["coil"]}, idle=["disguise"], blend=.1, blends={4: .15, 0: .3})
    mortal("coinmaw", "death")
    client("coinmaw", {"default": "geometry.gs.coinmaw"}, {"default": "textures/entity/coinmaw"}, {**an("coinmaw", "disguise", "wake", "idle", "walk", "throw", "tip", "coil", "hurt", "death"), "act": "controller.animation.gs.coinmaw", "ouch": "controller.animation.gs.hurt"},
           ["act", {"ouch": "variable.act > 0.0"}], ["controller.render.gs.plain"], init=V, pre=[ACT, *move(1.1)], egg=("#C8432F", "#9FE0D0"))
    acts("crease", {1: ["peel"], 2: legs, 3: ["count"], 4: ["cut_r"], 5: ["cut_l"], 6: ["fold"], 7: ["dive"], 8: ["unfold"], 9: ["soggy"]}, idle=["flat"])
    mortal("crease", "death")
    client("crease", {"default": "geometry.gs.crease"}, {"default": "textures/entity/crease"}, {**an("crease", "flat", "peel", "idle", "walk", "count", "cut_r", "cut_l", "fold", "dive", "unfold", "soggy", "hurt", "death"), "act": "controller.animation.gs.crease", "ouch": "controller.animation.gs.hurt"},
           ["act", {"ouch": "variable.act > 1.0 && variable.act != 7.0"}], [rc("crease", "Geometry.default", "Texture.default", visible=[{"*": True}] + [{f"n{i}": f"variable.act > 2.5 && variable.act < 5.5 && query.property('gs:cuts') == {i}"} for i in (1, 2, 3, 4)])],
           init=V, pre=[ACT, *move(1.3)], egg=("#E6DCC4", "#8A4FD0"))
    # ---- people and the one who wears them
    geo, tex = {k: f"geometry.gs.person_{k}" for k in LOOKS}, {k: f"textures/entity/people/person_{k}" for k in LOOKS}
    arr = {"textures": {"Array.skins": [f"Texture.{k}" for k in LOOKS]}, "geometries": {"Array.geos": [f"Geometry.{k}" for k in LOOKS]}}
    inner = ["inside", "li_*", "long*", "lhand", "lf*", "seam", "smile", "rays"]
    acts("civilian", {1: ["talk"], 2: ["wave"], 3: ["cower"], 4: ["dazed"]}, idle=legs, blend=.15)
    client("civilian", geo, tex, {**an("person", "idle", "walk", "look", "talk", "wave", "cower", "dazed"), "act": "controller.animation.gs.civilian"}, ["act", {"look": "query.is_alive && variable.act < 2.5"}],
           [rc("civilian", "Array.geos[query.property('gs:look')]", "Array.skins[query.property('gs:look')]", visible=[{"*": True}] + [{k: False} for k in inner], arrays=arr)], init=V, pre=[ACT, *move(1.5)], egg=("#7FC4E8", "#E8C39E"))
    lidle = [{"l_idle": "1.0 - variable.gait"}, {"l_walk": "variable.gait"}]
    acts("lodger", {1: ["reveal"], 2: ["l_reach"], 3: ["l_keys"], 4: ["l_slam"], 5: ["l_leave"], 6: lidle, 7: ["l_death"]}, idle=lidle, blend=.12, blends={1: 0})
    mortal("lodger", "l_death")
    client("lodger", geo, tex, {**an("person", "reveal", "l_idle", "l_walk", "l_reach", "l_keys", "l_slam", "l_hurt", "l_leave", "l_death", "look"), "hurt": "animation.gs.person.l_hurt", "act": "controller.animation.gs.lodger", "ouch": "controller.animation.gs.hurt"},
           ["act", {"ouch": "variable.act != 1.0 && variable.act != 5.0 && variable.act != 7.0"}, {"look": "query.is_alive && variable.act != 1.0 && variable.act != 5.0 && variable.act != 7.0"}],
           [{rc("lodger", "Array.geos[math.min(5.0, query.property('gs:look'))]", "Array.skins[math.min(5.0, query.property('gs:look'))]", arrays=arr): "query.property('gs:look') < 5.5"}], init=V, pre=[ACT, *move(1.3)])
    acts("lodger_core", {1: ["leap"]}, idle=[{"idle": "1.0 - variable.gait"}, {"run": "variable.gait"}], blend=.06)
    mortal("lodger_core", "death")
    client("lodger_core", {"default": "geometry.gs.lodger_core"}, {"default": "textures/entity/lodger_core"}, {**an("lodger_core", "run", "idle", "leap", "death"), "act": "controller.animation.gs.lodger_core"}, ["act"], ["controller.render.gs.plain"], init=V, pre=[ACT, *move(.9)])
    write_json(RP / "render_controllers/graveshift.render_controllers.json", {"format_version": "1.8.0", "render_controllers": RCS})
    write_json(RP / "animation_controllers/graveshift.animation_controllers.json", {"format_version": "1.10.0", "animation_controllers": ACS})
    # clips that only steer: tilt by property, aim by flight direction, the flat Crease on its wall
    f = RP / "animations/fx.animation.json"
    d = json.loads(f.read_text())
    d["animations"]["animation.gs.fx.tilt"] = {"loop": True, "bones": {"root": {"rotation": ["query.has_property('gs:pitch') ? query.property('gs:pitch') : 0.0", 0.0, "query.has_property('gs:roll') ? query.property('gs:roll') : 0.0"]}}}
    d["animations"]["animation.gs.fx.aim"] = {"loop": True, "bones": {"root": {"rotation": ["query.target_x_rotation", 0.0, 0.0]}}}
    write_json(f, d)
    f = RP / "animations/crease.animation.json"
    d = json.loads(f.read_text())
    first = lambda ch: ch if isinstance(ch, list) else ch[min(ch, key=float)]
    d["animations"]["animation.gs.crease.flat"] = {"loop": True, "animation_length": 1, "bones": {b: {k: first(v) for k, v in c.items()} for b, c in d["animations"]["animation.gs.crease.peel"]["bones"].items()}}
    write_json(f, d)
    for f in ("coinmaw", "crease", "person", "lodger_core"):  # steps follow the ground covered, not the clock
        p = RP / f"animations/{f}.animation.json"
        d = json.loads(p.read_text())
        for n, a in d["animations"].items():
            if re.search(r"\.(walk|l_walk|run)$", n):
                a["anim_time_update"] = "variable.walk"
        write_json(p, d)
    # ---- in the hand
    for it in ITEMS:
        use = f"variable.gs_use = math.clamp(query.cooldown_time_remaining('slot.weapon.mainhand') / {COOL[it]}, 0.0, 1.0);"
        write_json(RP / "attachables" / f"{it}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": {
            "identifier": f"gs:{it}", "materials": {"default": "entity_emissive_alpha", "enchanted": "entity_alphatest_glint"}, "textures": {"default": f"textures/entity/held/held_{it}", "enchanted": "textures/misc/enchanted_item_glint"},
            "geometry": {"default": f"geometry.gs.held_{it}"}, "animations": {k: f"animation.gs.held.{it}.{k}" for k in ("fp", "off", "tp", "life")},
            "scripts": {"initialize": ["variable.gs_use = 0.0;"], "pre_animation": [use], "animate": [{"fp": "context.is_first_person == 1.0 && context.item_slot == 'main_hand'"}, {"off": "context.is_first_person == 1.0 && context.item_slot != 'main_hand'"}, {"tp": "context.is_first_person == 0.0"}, "life"]},
            "render_controllers": ["controller.render.item_default"]}}})


# ------------------------------------------------------------------ behaviour pack
def ent(name, comps, props=None, groups=None, events=None, egg=False, summon=True):
    d = {"identifier": f"gs:{name}", "is_spawnable": egg, "is_summonable": summon}
    if props:
        d["properties"] = {f"gs:{k}": v for k, v in props.items()}
    e = {"description": d}
    if groups:
        e["component_groups"] = groups
    e["components"] = comps
    if events:
        e["events"] = events
    write_json(BP / "entities" / f"{name}.json", {"format_version": "1.21.0", "minecraft:entity": e})


I = lambda a, b, d=0: {"type": "int", "range": [a, b], "default": d, "client_sync": True}
F = lambda a, b, d: {"type": "float", "range": [float(a), float(b)], "default": float(d), "client_sync": True}
Bo = lambda d=False: {"type": "bool", "default": d, "client_sync": True}


def prop(name, props, life, box=1.0, moves=False):
    """Scenery and effects: nothing hits them, they hit nothing, they never outlive their timer or the chunk."""
    c = {"minecraft:type_family": {"family": ["inanimate", "gs_prop"]}, "minecraft:collision_box": {"width": box, "height": box},  # big enough to be drawn from the far end of the street
         "minecraft:custom_hit_test": {"hitboxes": [{"width": 0, "height": 0, "pivot": [0, -100, 0]}]},
         "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]}, "minecraft:cannot_be_attacked": {}, "minecraft:fire_immune": {},
         "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False}, "minecraft:transient": {},
         "minecraft:timer": {"time": life, "looping": False, "time_down_event": {"event": "gs:expire", "target": "self"}},
         "minecraft:conditional_bandwidth_optimization": {"default_values": {"max_optimized_distance": 80, "max_dropped_ticks": 7, "use_motion_prediction_hints": True}}}
    if moves:
        c["minecraft:physics"] = {"has_gravity": False, "has_collision": False}
    ent(name, c, props, {"gs:gone": {"minecraft:instant_despawn": {}}}, {"gs:expire": {"add": {"component_groups": ["gs:gone"]}}})


PLAYERS = [{"filters": {"test": "is_family", "subject": "other", "value": "player"}, "max_dist": 18}]


def mob(family, hp, box, speed, knock=0.0, extra=None):
    return {"minecraft:type_family": {"family": family}, "minecraft:health": {"value": hp, "max": hp}, "minecraft:collision_box": {"width": box[0], "height": box[1]},
            "minecraft:movement": {"value": speed}, "minecraft:movement.basic": {}, "minecraft:jump.static": {}, "minecraft:navigation.walk": {"can_path_over_water": True, "avoid_damage_blocks": True, "can_pass_doors": True, "can_open_doors": "person" in family},
            "minecraft:variable_max_auto_step": {"base_value": 1.0625, "controlled_value": 1.0625, "jump_prevented_value": .5625}, "minecraft:physics": {}, "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
            "minecraft:knockback_resistance": {"value": knock}, "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0}, "minecraft:nameable": {}, "minecraft:can_climb": {},
            "minecraft:hurt_on_condition": {"damage_conditions": [{"filters": {"test": "in_lava", "subject": "self", "value": True}, "cause": "lava", "damage_per_tick": 4}]},
            "minecraft:conditional_bandwidth_optimization": {}, "minecraft:behavior.float": {"priority": 0}, **(extra or {})}


def hunter(reach=1.6, speed=1.0, dist=18):
    """Walks at its target and stops in front of it. The bite itself is cancelled by script: every real attack is staged."""
    return {"minecraft:attack": {"damage": 1}, "minecraft:behavior.melee_box_attack": {"priority": 3, "speed_multiplier": speed, "track_target": True, "cooldown_time": 1},
            "minecraft:behavior.nearest_attackable_target": {"priority": 2, "must_see": True, "must_see_forget_duration": 6, "scan_interval": 10, "entity_types": [{**PLAYERS[0], "max_dist": dist}]}}


def behaviour_side():
    prop("shutter", {"kind": I(0, 15), "act": I(0, 10), "size": F(.1, 4, 1), "pitch": F(-180, 180, 0), "roll": F(-180, 180, 0)}, 90, moves=True)
    prop("drum", {"act": I(0, 5), "size": F(.1, 4, 1)}, 90)
    prop("bell", {"act": I(0, 3), "size": F(.1, 6, 1), "pitch": F(-180, 180, 0), "roll": F(-180, 180, 0)}, 90, moves=True)
    prop("ball", {"act": I(0, 5), "color": I(0, 5), "size": F(.1, 6, 1)}, 90, moves=True)
    prop("can", None, 6, .5, moves=True)
    prop("key", {"act": I(0, 1)}, 6, .5, moves=True)
    prop("arcade", {"kind": I(-1, 10, -1), "lit": Bo(), "flick": Bo()}, 90, 2.0)
    prop("board", {"lit": Bo(), "fast": Bo(), "heat": I(0, 5)}, 90, 2.0)
    prop("stage", {"kind": I(0, 3), "act": I(0, 3)}, 30, 2.0)
    prop("fx", {"kind": I(0, len(FX)), "tint": I(0, 7), "size": F(.05, 8, 1), "pitch": F(-180, 180, 0), "roll": F(-180, 180, 0)}, 75, moves=True)
    fall = {"cause": "fall", "deals_damage": "no"}
    despawn = {"minecraft:despawn": {"despawn_from_distance": {"min_distance": 40, "max_distance": 64}}}
    gone = {"gs:gone": {"minecraft:instant_despawn": {}}}
    # Coinmaw: stands like a machine until the script wakes it
    ent("coinmaw", mob(["coinmaw", "haunt", "monster", "mob"], 60, (1.1, 2.1), .2, .85, {"minecraft:damage_sensor": {"triggers": [fall]}, "minecraft:experience_reward": {"on_death": "query.last_hit_by_player ? 10 : 0"}, "minecraft:follow_range": {"value": 24, "max": 24}, **despawn}),
        {"act": I(0, 5)}, {"gs:awake": hunter(dist=20), **gone}, {"gs:wake": {"add": {"component_groups": ["gs:awake"]}}, "gs:sleep": {"remove": {"component_groups": ["gs:awake"]}}, "gs:expire": {"add": {"component_groups": ["gs:gone"]}}}, egg=True)
    ent("crease", mob(["crease", "haunt", "monster", "mob"], 24, (.7, 1.9), .27, 0, {"minecraft:damage_sensor": {"triggers": [fall]}, "minecraft:experience_reward": {"on_death": "query.last_hit_by_player ? 6 : 0"}, "minecraft:follow_range": {"value": 24, "max": 24}, **despawn}),
        {"act": I(0, 9), "cuts": I(0, 4)}, {"gs:awake": hunter(speed=1.1, dist=22), **gone}, {"gs:wake": {"add": {"component_groups": ["gs:awake"]}}, "gs:sleep": {"remove": {"component_groups": ["gs:awake"]}}, "gs:expire": {"add": {"component_groups": ["gs:gone"]}}}, egg=True)
    stroll = {"minecraft:behavior.random_stroll": {"priority": 6, "speed_multiplier": .8, "xz_dist": 9, "interval": 90}, "minecraft:behavior.look_at_player": {"priority": 7, "look_distance": 7, "probability": .04}, "minecraft:behavior.random_look_around": {"priority": 8}}
    ent("civilian", mob(["civilian", "person", "mob"], 20, (.6, 1.9), .2, 0, {"minecraft:damage_sensor": {"triggers": [fall]}, "minecraft:behavior.panic": {"priority": 1, "speed_multiplier": 1.7}, "minecraft:annotation.open_door": {}, "minecraft:behavior.open_door": {"priority": 5, "close_door_after": True}, "minecraft:persistent": {}}),
        {"act": I(0, 4), "look": I(0, 5)}, {"gs:awake": stroll, **gone}, {"minecraft:entity_spawned": {"add": {"component_groups": ["gs:awake"]}}, "gs:wake": {"add": {"component_groups": ["gs:awake"]}}, "gs:sleep": {"remove": {"component_groups": ["gs:awake"]}}, "gs:expire": {"add": {"component_groups": ["gs:gone"]}}}, egg=True)
    ent("lodger", mob(["lodger", "haunt", "monster", "mob"], 180, (.7, 2.0), .27, .8, {"minecraft:damage_sensor": {"triggers": [fall]}, "minecraft:persistent": {}, "minecraft:follow_range": {"value": 40, "max": 40}, "minecraft:boss": {"should_darken_sky": False, "hud_range": 32}, "minecraft:fire_immune": {}}),
        {"act": I(0, 7), "look": I(0, 6, 6)}, {"gs:awake": hunter(dist=36), **gone}, {"gs:wake": {"add": {"component_groups": ["gs:awake"]}}, "gs:sleep": {"remove": {"component_groups": ["gs:awake"]}}, "gs:expire": {"add": {"component_groups": ["gs:gone"]}}})
    body = lambda fam, pr: {"filters": {"test": "is_family", "subject": "other", "value": fam}, "max_dist": 32, "priority": pr}
    house = {**body("civilian", 0), "filters": {"all_of": [body("civilian", 0)["filters"], {"test": "has_tag", "subject": "other", "operator": "!=", "value": "gs_spent"}]}}  # not back into the one he just left
    ent("lodger_core", mob(["lodger", "haunt", "monster", "mob"], 40, (.6, .8), .36, 0, {"minecraft:damage_sensor": {"triggers": [fall]}, "minecraft:persistent": {}, "minecraft:follow_range": {"value": 40, "max": 40}, "minecraft:attack": {"damage": 1},
        "minecraft:behavior.melee_box_attack": {"priority": 3, "speed_multiplier": 1.0, "track_target": True, "cooldown_time": 1}, "minecraft:behavior.nearest_attackable_target": {"priority": 2, "must_see": False, "scan_interval": 5, "reselect_targets": True, "entity_types": [house, body("player", 1)]}}),
        {"act": I(0, 1)}, gone, {"gs:expire": {"add": {"component_groups": ["gs:gone"]}}})
    # ---- items
    for it in ITEMS:
        comps = {"minecraft:icon": f"gs_{it}", "minecraft:display_name": {"value": f"item.gs:{it}"}, "minecraft:max_stack_size": 1, "minecraft:cooldown": {"category": f"gs:{it}", "duration": COOL[it]}, "minecraft:interact_button": f"action.interact.gs:{it}", "gs:use": {}}
        write_json(BP / "items" / f"{it}.json", {"format_version": "1.26.60", "minecraft:item": {"description": {"identifier": f"gs:{it}", "menu_category": {"category": "equipment"}}, "components": comps}})


HEAD = "310d57e8-198f-450c-b27f-f7bff1f7a5ea 4e790d55-254a-463e-84f3-3f6b77fc395c d5e008e1-a717-4ffb-8bbe-e49305a9d852 b46c30eb-1f8a-4778-a8c1-d03a1449d2c9 dba8e3d4-0f8f-41f4-8d05-6a520606231f".split()
VERSION = [1, 0, 0]


def manifests():
    bp, bpd, bps, rp, rpd = HEAD
    write_json(BP / "manifest.json", {"format_version": 2, "header": {"name": "pack.name", "description": "pack.description", "uuid": bp, "version": VERSION, "min_engine_version": [1, 26, 60]},
        "modules": [{"type": "data", "uuid": bpd, "version": VERSION}, {"type": "script", "language": "javascript", "entry": "scripts/main.js", "uuid": bps, "version": VERSION}],
        "dependencies": [{"uuid": rp, "version": VERSION}, {"module_name": "@minecraft/server", "version": "2.11.0"}, {"module_name": "@minecraft/server-ui", "version": "2.3.0"}]})
    write_json(RP / "manifest.json", {"format_version": 2, "header": {"name": "pack.name", "description": "pack.description", "uuid": rp, "version": VERSION, "min_engine_version": [1, 26, 60]}, "modules": [{"type": "resources", "uuid": rpd, "version": VERSION}], "dependencies": [{"uuid": bp, "version": VERSION}]})


def tables():
    num = lambda xs, start=0: {x: i + start for i, x in enumerate(xs)}
    length = {}
    for f in sorted((RP / "animations").glob("*.json")):
        for n, a in json.loads(f.read_text())["animations"].items():
            if a.get("animation_length") and a.get("loop") is not True:
                length[n.removeprefix("animation.gs.")] = a["animation_length"]
    t = {"SHUTTER": num(SHUTTERS), "SHUTTER_ACT": {"hidden": 0, **num(SHUTTER_ACTS, 1)}, "SHOP": {**num(SHOPS), "arch": 10}, "BALL": num(BALLS), "BALL_ACT": {"hidden": 0, **num(BALL_ACTS, 1)}, "SHOW": num(SHOWS), "SHOW_ACT": {"hidden": 0, "play": 1, "win": 2, "lose": 3},
         "LOOK": num(LOOKS), "TINT": num(TINTS), "GROUND": num(GROUNDS), "FX": num(FX, 1), "DRUM_ACT": {"hidden": 0, **num(DRUM_ACTS, 1)}, "BELL_ACT": {"hidden": 0, **num(BELL_ACTS, 1)}, "MAW": {"disguise": 0, **num(MAW_ACTS, 1)}, "CREASE": {"flat": 0, **num(CREASE_ACTS, 1)},
         "CIV": {"roam": 0, **num(CIV_ACTS, 1)}, "LODGER": {"still": 0, **num(LODGER_ACTS, 1)}, "CORE": {"run": 0, **num(CORE_ACTS, 1)}, "ARENA_PARTS": {"sockets": [-2.75, 0, 2.75], "socketY": 7.81, "socketZ": 16.5, "ballSize": 2.2, "drumY": .75, "drumZ": 15.2, "drumSize": 2.1}, "GLYPH": GL, "ITEMS": ITEMS, "COOL": COOL, "CLIP": length}
    out = ["// Written by dev/gsart/defs.py together with the resource pack. Do not edit: change defs.py and build again."]
    for k, v in t.items():
        out.append(f"export const {k} = {json.dumps(v)};")
    (BP / "scripts/data").mkdir(parents=True, exist_ok=True)
    (BP / "scripts/data/tables.js").write_text("\n".join(out) + "\n")


def main():
    resource_side(), behaviour_side(), manifests(), tables()
    print(f"  wired: {len(list((RP / 'entity').glob('*.json')))} entities, {len(RCS)} render controllers, {len(ACS)} animation controllers")


if __name__ == "__main__":
    main()

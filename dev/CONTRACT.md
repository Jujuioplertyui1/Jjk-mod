# v0.2 build contract

Fan-made JJK add-on for Minecraft Bedrock 26.60. It must run well on an iPhone, and only the lead commits.
Edit ONLY files you own. Everybody works in the same tree at the same time, so write a file in one go (never leave broken JSON
behind), and ignore validator or type errors that come from files you do not own.

Tech: `@minecraft/server` 2.11.0 and `@minecraft/server-ui` 2.3.0, STABLE ONLY, no experiments. Typings are in
`dev/node_modules/@minecraft/*/index.d.ts`: grep them for every API you use, do not rely on memory. Plain JS ES modules with JSDoc.
Never write player.json. Ids use the `jjk:` namespace. All tunable numbers live in `config.js` (lead).
Textures, models and sounds are our own, drawn by scripts in `dev/tools`. Nothing copied from the game or from other mods, no paid or AI
generators. Mojang's samples are a format reference only. Canon names only.

## What v0.2 adds (from the player's feedback on v0.1)
1. Better particles, everywhere. 2. More models. 3. The Flyhead spits acid, with an animation. Its look is loved: do not change it.
4. Black Flash is hard to land and looks far better. 5. Infinity slows arrows and mobs so that nothing reaches the player.
6. More techniques: Shrine and Boogie Woogie next to Limitless; the player chooses one in the Handbook.

## Ownership
| Who | Files |
|---|---|
| lead | manifests, `scripts/{config,fx,main,ambience}.js`, `RP/particles`, `RP/textures/particle`, `dev/tools/{make_particles,flipbooks,package}.py`, README, docs, this file |
| acid | `scripts/acid.js`, everything named `flyhead*`, `acid_spit*`, `acid_puddle*` in both packs, `dev/tools/make_entity_textures.py` |
| models | everything named `blue_orb*`, `fuga_arrow*`, `pebble*` (entities, not the item), `RP/attachables`, held-model files, `dev/tools/make_models.py` |
| lurker | `scripts/curses.js`, everything named `lurker*` in both packs, `dev/tools/make_lurker.py` |
| ui | `scripts/ui.js`, `BP/items`, both `texts/`, `RP/font`, `RP/textures/items`, `RP/textures/item_texture.json`, both `pack_icon.png`, `dev/tools/make_ui_art.py`, `docs/preview/ui.png` |
| sound | `RP/sounds/**`, `RP/sounds.json`, `dev/tools/make_sounds.py` |
| qa | `dev/tests/**`, `dev/tools/validate.mjs`, `dev/package.json`; may also fix bugs in `scripts/{infinity,shrine,boogie_woogie,limitless,combat,abilities,state,space,projectiles}.js` |

## Entities other code relies on
Pure effect entities carry family `inanimate`, so no technique can hit or swap them. Projectiles must NOT have `inanimate` or `mob`:
Infinity looks for everything else that flies.
| Id | What it is |
|---|---|
| `jjk:blue_orb` | A model only. `castBlue` spawns it at the point of the pull and removes it when the pull ends (24 ticks). Cleans itself up after 3 s if nobody does |
| `jjk:fuga_arrow` | Projectile, gravity 0, flies straight at 2.4 blocks per tick. No damage of its own: the script reacts to the hit events. Trails `jjk:fuga_trail` and `jjk:fuga_trail_smoke` |
| `jjk:pebble` | Projectile, light arc (gravity about 0.05), harmless. Stays where it lands until the script removes it (200 ticks) and must stay findable there. Trails `jjk:pebble_trail` |
| `jjk:acid_spit` | Projectile, slow arc, trails `jjk:acid_trail` |
| `jjk:acid_puddle` | Model on the floor that slows whoever stands in it |
| `jjk:lurker` | Grade 3 curse, 12 XP |

## fx.js, the parts other people call (all safe at any time, never throw)
`acidGulp(dim, mouth)` every 2-3 ticks of the wind-up, `acidGulpSound(dim, mouth)` once at its start, `acidSpit(dim, mouth, dir)`,
`acidChoke(dim, mouth)`, `acidSplash(dim, loc)`, `acidSimmer(dim, loc)` about every 10 ticks per puddle, `acidBurn(dim, loc)` when somebody
is hurt or slowed by one, `lurkerBurst(dim, loc)`, `curseSpawn(dim, loc, size)`, `exorcise(dim, loc, size)`. Size 1 = a Flyhead.

Inside fx.js, `emit(dim, id, loc, vars)` sends an effect to each player on their own setting. Two options in `vars` are not for the particle:
`share` scales the amount further, and `front` moves the effect that many blocks toward the viewer, so a flash is not hidden inside the
body it hits.

## Sounds fx.js plays (`jjk.<id>`)
Kept from v0.1: blue_cast, blue_collapse, red_charge, red_release, red_impact, purple_charge, purple_merge, purple_beam, purple_end,
infinity_on, infinity_off, infinity_hum, infinity_block, black_flash, zone_beat, zone_end, dash, warp, hit, curse_spawn, exorcise, grade_up,
denied, amb_*. New: slash, cut, cleave, spiderweb, fuga_charge, fuga_release, fuga_blast, clap, swap, pebble, acid_gulp, acid_spit,
acid_splash, acid_sizzle, infinity_catch, infinity_fizzle, flash_near, lurker_burst. The server sends a sound at any distance; the client
plays it within 16 blocks, times the volume when that is above 1.

The curses' own sounds need no script: `sounds.json` ties them to events the game sends by itself (seen on a real server): `ambient`, `hurt`,
`death`, `mob.warning` when it finds a target (flyhead_notice), `attack.strong` when a wind-up starts, 0.3 to 0.4 s before the hit
(flyhead_snarl, lurker_reach), `attack` when the hit lands (flyhead_bite, lurker_attack).

## Colour script (from the Pixar research; binding for every visual)
The eye goes to the highest contrast of value, then saturation, then warm against cool. Spend them on ONE thing at a time.
1. The world and ambience stay quiet: saturation under 35%, mid values, low alpha.
2. One focal point per effect: a near-white core, a saturated ring, a darker desaturated falloff. Neutrals are rich, never muddy grey.
3. A colour has one meaning everywhere (world, HUD, icons, text):
   - Cursed energy / Blue `#3FB8FF`, core `#E8FAFF`, falloff `#12305E`
   - Red `#FF5A36`, core `#FFF0E0`, falloff `#5E1712`
   - Hollow Purple `#A24BFF`, core `#F6E8FF`, falloff `#2C1152`
   - Infinity `#BFE6F2`, pale, nearly colourless: it is stillness
   - Shrine: bone white `#F4EDE4` with wine `#7A1F2B`; Fuga alone burns `#FFB23E`
   - Boogie Woogie teal `#35E0C2`
   - Curses: bruised olive `#4B5240` / mauve `#5A4456` bodies, ONE sickly accent `#C8F04A` (eyes, acid)
   - Reward and tappable: gold `#F2C14E` on dark brown `#1E1712`; bronze `#6B5236` when locked
4. RESERVED: pure black `#050308` with crimson `#FF1232` appears ONLY for Black Flash and the zone.
5. Saturation rises with emotion: idle is muted, casting saturated, Hollow Purple, Fuga and Black Flash are the peaks.
6. Never colour alone: shape, icon or sound says the same thing. Nothing big and opaque in front of the crosshair.

## "Alive" rules
Anticipation, action, residue for every move and every creature. Ambience answers the player and the place, at random intervals, with long quiet
gaps. Slow scans are expensive (40 ticks or more), per-event effects are cheap, and the Low setting drops decoration first.

## Budgets
- Per effect at most 40 live particles on High (a test counts them); ambience at most 12 per player.
- Particle sheets at most 512x512 and drawn as flat cel art so they stay small; all particle textures under 300 KB. Entity textures at most
  64x64 (128x128 for a big creature), item icons 32x32.
- Models: at most about 60 cubes for a creature, 20 for an effect. No animation that needs a script.
- Sounds: mono ogg, all of them under 1.5 MB.
- Never scan the whole world. At most 10 curses near a player.

## Emissive textures (`entity_emissive_alpha`)
Alpha 255 = lit by the world, lower alpha = glows on its own, alpha 0 = cut out. Glow is how a model gets its one focal point.

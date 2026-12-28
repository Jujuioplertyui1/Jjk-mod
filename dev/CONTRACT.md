# Build contract, v0.5

Fan-made JJK add-on for Minecraft Bedrock 26.60 and 26.70. It must run well on an iPhone. The player has v0.3 and likes it. What they asked for now, in their own words: "improve all cursed spirits animations
and models and make them different except lurker and fly head. They're all green tinted which is kinda dumb. Make mimic look like an [actual] chest or villager." Also a HUD, a smaller Handbook and a better
Limitless. Read this page to the end before you write a line. It is the law here; your own brief says what to build.

## v0.5 in short
- One technique more: Projection Sorcery, with a domain of its own. No curse, tool or older technique changes. What every technique has to keep to stands under "Techniques".

## v0.4 in short
- **What a curse does stays as it is.** Its script, numbers, attacks and tests are good. What changes is how it looks and moves. Names of clips that a script, a controller or a particle uses stay, and so do
  the moments of hits (`tell`, `hit`, `length` in `config.js`) and the locators effects hang on. New clips, bones and moods are welcome; a new hitbox must fit the new body (then fix the numbers that depend on it).
- **No two curses may share a palette, a body type or a way of moving.** The table under "Colour script" is binding. Cover the names and show the six next to each other: a child must tell them apart in the dark.
- Green belongs to the Flyhead and the Lurker alone. No olive filter over anything else, no mauve flesh, no glowing green eyes, no human hands as feet.

## Working together
- Everybody works in the same tree at the same time. **Edit only files you own** (table below). Only the lead commits, pushes, stashes, checks out or
  resets. Never run a git command that changes anything.
- Write a file in one go, never leave broken JSON behind. Ignore validator, type and test errors that come from files you do not own.
- Shared files are changed only through `dev/tools/block.py`, which locks them. Print your block, then replace it:
  `python3 dev/tools/block.py JJK_RP/texts/en_US.lang mimic < /dev/null` and `python3 dev/tools/block.py JJK_RP/texts/en_US.lang mimic < new.txt`.
  Blocks: `JJK_BP/scripts/config.js` (your numbers) and `JJK_RP/texts/en_US.lang` (your texts).
- Something missing or broken in a shared file (brain, director, kits, tests, validator)? Do not patch it. Work around it if you can, and put the
  exact change you want into your final report. If it blocks you, send the lead a message.
- Scratch files go to the scratchpad directory of the session, never into the repository. Name them after your curse.

| Who | Files |
|---|---|
| lead | manifests, `scripts/{main,config,brain,curses,fx,fx_kit,forms,combat,state,ambience,space}.js`, `dev/tools/{creature_kit,preview,sound_kit,particle_kit,flipbooks,make_particles,make_sounds,particles_warn,block,validate,package}.*`, `dev/tests/{helpers,curses.test,world.test}.mjs`, `dev/tests/mock/**`, README, docs, this file |
| one agent per curse (`<key>` = mimic, slit_woman, latchkey, ganesha; nobody touches flyhead and lurker) | everything named after it: `scripts/<key>.js`, `scripts/<key>_fx.js`, `BP/entities/<key>*.json`, `RP/entity/<key>*`, `RP/models/entity/<key>*`, `RP/animations/<key>*`, `RP/animation_controllers/<key>*`, `RP/render_controllers/<key>*`, `RP/textures/entity/<key>*`, `RP/particles/<key>_*`, `RP/sounds/**/<key>_*`, `dev/tools/{make_<key>,sounds_<key>,particles_<key>}.py`, `dev/tests/<key>.test.mjs`, the blocks `<key>` |
| flyhead, on top | `scripts/acid.js`, `acid_spit*`, `acid_puddle*`, `dev/tools/make_entity_textures.py`, `dev/tests/acid*.test.mjs` |
| gui | `scripts/ui.js`, `scripts/journal.js`, `scripts/handbook.js`, `RP/ui/**`, `RP/textures/ui/**`, `RP/font`, `RP/textures/items/jjk_ui_*`, `dev/tools/{make_ui_art,make_ui,preview_ui,make_portraits}.*`, `dev/tests/{ui,journal,handbook}*.test.mjs`, all of `en_US.lang` outside the other blocks |
| tools | `scripts/tools.js`, `scripts/tools_fx.js`, `BP/items/tool_*`, `RP/attachables/tool_*`, everything else named `tool_*` or `tools*`, their lines in `RP/textures/item_texture.json`, the blocks `tools` |

## Rules that never bend
- `@minecraft/server` 2.11.0 and `@minecraft/server-ui` 2.3.0, **stable only, no experiments**. Typings: `dev/node_modules/@minecraft/*/index.d.ts`. Grep
  them for every call you use; do not trust your memory. Every entity component and AI goal is described, with samples, in
  `dev/node_modules/@minecraft/bedrock-schemas/forms/entity/minecraft_*.form.json`. Plain JS ES modules with JSDoc, checked by `tsc`.
- Never write `player.json`. Ids use `jjk:`. File names are lower case.
- Textures, models and sounds are **our own, drawn by scripts in `dev/tools`**. Nothing copied from the game, the series or other mods. A client entity may *name* files that the game itself brings along
  (`textures/entity/chest/normal`): that copies nothing. Files of the game are never put into this repository, not even as part of a picture. No generators,
  asset libraries or outside services of any kind, paid or free. Mojang's samples are a format reference only.
- Canon names only for what is canon. Our own design for how it looks.
- Never take a player's controls away (`inputPermissions`). Never change or break a block. Never scan the whole world. Nothing runs without a curse
  or player near it, and every loop ends by itself.
- No text may name or hint at sections 0.2 to 0.4 of the design doc (clans, standing, memory).
- All tunable numbers live in your block of `config.js`. No bare numbers for damage, ranges or times in the code; the times that an animation is
  built around say so in a comment.

## A curse, piece by piece
| Piece | File | Comes from |
|---|---|---|
| Behaviour | `BP/entities/<key>.json` | by hand; copy the shape of `lurker.json` |
| Mind | `scripts/<key>.js` with `register<Name>()` (already called by `main.js`) | by hand, on `brain.js` |
| Effects | `scripts/<key>_fx.js`: one exported function per effect, `(dim, loc, …)`, never throws | by hand, on `fx_kit.js` |
| Model, texture, clips | `RP/models`, `RP/textures/entity`, `RP/animations` | `dev/tools/make_<key>.py` on `creature_kit.py` (copy the shape of `make_lurker.py`) |
| Client entity, controllers | `RP/entity`, `RP/animation_controllers`, `RP/render_controllers` | by hand; copy the Lurker's |
| Particles | `RP/particles/<key>_*`, `jjk_fx_<key>.png` | `dev/tools/particles_<key>.py` (copy the shape of `particles_warn.py`), then `make_particles.py --only <key>` |
| Sounds | `RP/sounds`, `sound_definitions.json`, `sounds.json` | `dev/tools/sounds_<key>.py` (copy the shape of `sounds_lurker.py`), then `make_sounds.py --only <key>` |
| Texts, numbers | your blocks | `block.py` |
| Tests | `dev/tests/<key>.test.mjs` | by hand, on `helpers.mjs` |

### Behaviour file
- `format_version 1.21.50` (older ones ignore `move_around_target`, `transient` and `cannot_be_attacked`; from 1.26.10 on `pushable` is gone). Families: `<key>`, `curse`, `monster`, `mob`. `is_spawnable` and `is_summonable` true (the spawn egg's colours are in the client entity).
- One int property `jjk:mood` with `client_sync` says what the body is doing. Events change it together with component groups; the script calls
  `triggerEvent`, the animation controller reads `query.property('jjk:mood')`. More properties are fine when the client needs them.
- Walking, chasing, looking and plain bites are AI goals. Everything special is picked and timed by the script. In a wind-up take the goals that move or
  turn the body away (a group with `minecraft:movement` 0 and no look goal), or the game turns it back every tick.
- **Every special mood has its own `minecraft:timer`** that leads back to the normal one, a little longer than the script needs, so nothing can get stuck when
  the script misses its end. There is only one timer per creature: never have two groups with a timer active together, and in general never the same component in
  two groups that can be active together.
- Every curse except the Flyhead has the event `jjk:flinch` (a Black Flash close by): about 0.8 s of stagger, then back.
- It fades by daylight and in peaceful, and has `minecraft:despawn` like the Lurker, or a script that does the same.
- Things a player can hit that are not the body (decoys, seals): list them in `CURSE_PARTS`, family `curse_part` and none of curse, mob, monster, inanimate;
  `minecraft:transient`, health, `minecraft:knockback_resistance` 1, and a `minecraft:timer` of at most 40 s that ends in `instant_despawn`.
- Things that are only looks: family `inanimate`, `transient`, a timer, nothing can hit them (copy `blue_orb_max.json`). Projectiles have neither `inanimate` nor `mob`.
- The game walks wide bodies badly: `minecraft:collision_box` at most 1.9 wide, and `minecraft:custom_hit_test` for the rest of a big body.

### Mind (`brain.js`, read its head comment first)
`think(type, { every, start, step, always, hurt, flinch, hidden, die, spoils, end })` gives a curse a mind; `act(mind, { name, event, steps, length, rest, stop })` runs an attack tick by
tick and breaks it off cleanly; `pick`, `preyNear`, `victimsNear`, `strike`, `bleed`, `glide`, `turnTo`, `isBefore`, `isWatched`, `isSeen`, `facing`, `heading`, `yawOf`, `rest`, `isDoing`, `mindsOf`.
- Parts of a curse (decoys, seals) can have a mind too: `think("jjk:mimic_shell", …)`.
- `strike()` deals entityAttack damage, so armour, shields and Infinity count. Use anything else only if your brief says so.
- An area attack asks `victimsNear` **at the moment it lands**, never earlier: whoever stepped out is safe.
- `start` also runs when the chunk loads again. Nothing you need may live only in memory unless `start` can rebuild it; use entity properties or dynamic properties.
- `stop` always runs, also when the curse was broken off, died or unloaded: free whoever it holds there, remove what the attack placed.
- `end` is for tidying up; the entity may be invalid by then.

### Arriving (`curses.js`)
`addSpawner(type, (player, near) => boolean)`, with `findStage`, `findHide`, `findBed`, `isRoomy`, `isUnseen`, `isDark`, `around`, `emerge`, `crowd`. How often is in `SPAWN.kinds`.

### Leaving something behind
`spoils(mind, player, first)` in the nature. Cursed tools: `leaveTool(mind.entity, player, "shears", first)` from `tools.js`. Ordinary loot: `dimension.spawnItem`.

### Speaking
Questions go through `forms.js`: `show(player, form)` with `titled(player, SKIN.…, title)`. The gui agent gives each skin its look; without it the form is an ordinary list, and must make sense as one.

### Dying
A body stays for 20 ticks after its last hit, and the game tips it over onto its side while it does. The clip called `die` (at most 1 s, `HOLD`, started by `!query.is_alive`) is turned back
against that by `creature_kit.py`, as long as the top bone stands at 0 0 0 and holds everything; `preview.py` shows it as the game would. `die` in the nature may return true to play its own
ending in place of `fx.exorcise`. An ending longer than a second needs a second entity that is only looks and shares the model.

## Signs every player must be able to trust
- **`warnRing(dim, at, radius, ticks)`** and **`warnLane(dim, from, dir, length, width, ticks)`** in `fx_kit.js` are the one language for "it lands here". Every area attack uses them, at exactly the
  size and time of the hit. Do not invent another marker.
- A tell is at least 10 ticks for a small hit, 20 for a big one, 30 for something that can take half the health. Body, sound and ground say it together.
- After a big attack there is an opening: at least 20 ticks in which it can be hit safely.
- Fair damage: no single hit above 10 without armour, never two big hits within a second, nothing from off the screen without a sound first.
- Every attack has an answer without any technique: step aside, jump, sneak, turn round, hit it.

## Colour script (binding for every visual)
1. The world and ambience stay quiet: saturation under 35%, mid values, low alpha.
2. One focal point per effect: a near-white core, a saturated ring, a darker desaturated falloff. Neutrals are rich, never muddy grey.
3. A colour has one meaning everywhere:
   - Cursed energy / Blue `#3FB8FF`, core `#E8FAFF`, falloff `#12305E`; Red `#FF5A36`; Hollow Purple `#A24BFF`; Infinity `#BFE6F2`
   - Shrine: bone white `#F4EDE4` with wine `#7A1F2B`; Fuga alone burns `#FFB23E`; Boogie Woogie teal `#35E0C2`
   - Projection Sorcery is drawn, not lit: cream paper `#F7EBCC` for what is there now, blue pencil `#6B99FF` for what is planned or past, graphite lines, pale glass `#D6EDFF`, film black
   - Danger, "it lands here": vermilion `#FF5A2E` on the ground, for every curse the same (`warnRing`, `warnLane`)
   - Curses: each its own, see the table
   - Reward and tappable: gold `#F2C14E` on dark brown `#1E1712`; bronze `#6B5236` when locked
4. RESERVED: black `#050308` with crimson `#FF1232` only for Black Flash and the zone. Mouths, tongues and gums are flesh (`#8E2F3B` to `#D9707A`), never that neon.
5. Saturation rises with emotion: idle is muted, attacks are brighter, one peak per creature.
6. Never colour alone: shape, icon or sound says the same thing. Nothing big and opaque in front of the crosshair.

| Curse | Body in one line | Main colours | Accent, eyes | Moves like |
|---|---|---|---|---|
| Flyhead | a flying head with rags for wings | moss `#4B5240`, mauve | acid green `#C8F04A` | a fly |
| Lurker | a heap on four long arms | olive, mauve | acid green | a spider that freezes |
| Mimic | **a real Minecraft chest, or a real villager**; inside, wet and pink, far too many teeth | the game's own oak chest and villager textures; gums `#C4606A`, tongue `#D98088`, teeth `#F2E6C8`, throat `#3A1216` | round eyes, white with amber `#F0A030` | a heavy box: it hops, chomps and drags itself by its tongue |
| Slit-Mouthed Woman | very tall and thin, light trench coat tied at the waist, bandaged face and hands, black hair to the hips, polka dots on her legs, plain black shoes | coat `#D8C8A4`, bandage `#EFE9DC`, hair `#17171F`, skin `#E9D9CC`, steel `#B9C2CC` | the mouth, ear to ear `#B3303C`; red-brown eyes that open in her hair | a doll on heels: still, then suddenly somewhere else |
| Latchkey | a small old Japanese house that has got up on two short legs and walks on its knuckles | plaster `#EDE3D0`, timber `#5A3B28`, roof tiles indigo `#34466B`, door curtain vermilion `#B8402F` | paper windows lit from inside `#FFB04A`, brass lock `#D8A53C` | a gorilla: weight on the big arms, the roof is its head |
| Ganesha | a giant with an elephant's head, a big belly, two pillar legs and four arms, as in the series | pale skin `#E3CDB4`, gold vest `#D9A23B` with black blots, black trousers, arm bands and prayer beads `#1E1A1F` | yellow crown `#F2C84B`; slanted dark eyes with red irises `#D8342C`; black star marks on forehead and belly | a procession: slow, upright, every step counts |

- Shading: hue-shifted ramps (shadows cooler and richer, lights warmer), not the same colour darker. Contrast between materials first, noise second: big calm areas, detail where the eye should go (face, hands, mouth).
- Curses come at night. Look at every model with `--night` too: the silhouette and the accent must still read.

## What "alive" means here
- Anticipation, action, residue for every move. Weight: the body goes back before it goes forward, and settles after.
- Something always moves, but never everything at once, and never in step: breath, eyes, fingers, cloth each on their own beat (`wave` with odd periods, a `seed` per creature).
- Feet stay where they stand. Walk cycles run on the distance covered (`variable.walk` from `query.ground_speed`), not on time.
- It notices you before it acts: eyes first, then the head, then the body.
- It should be readable as a silhouette at 16 blocks and worth looking at from 2.
- Timing sells it: hold the key poses, make the fast parts 2 to 4 frames, overshoot and settle, let hair, cloth, tongue, curtains and beads arrive late. Nothing eases evenly from A to B.
- At least: two different idles, a walk with real weight, a turn or look at the target, a hit that shows where it hurt, a death nobody else has.
- Behaviour has character: it hesitates, watches, reacts to being hit, to being looked at, to being alone.

## Budgets
- An effect: at most 40 live particles on High (tested). A curse that just stands there: at most 12. Main layers through `emit`, decoration through `extra`.
- Particle sheets at most 512x512, about 20 KB per curse. Entity textures: 64x64 small, 128x128 Lurker, Mimic and Slit-Mouthed Woman, 256x256 Latchkey and Ganesha. One texel is always 1/16 block.
- Cubes: at most 60 for what comes in groups, 110 for one alone, 160 for the boss.
- Sounds: mono ogg, at most about 200 KB per curse. Particle textures ≤420 KB, sounds ≤3 MB, both packs ≤12 MB in all.
- `emissive`: material `entity_emissive_alpha`; alpha 255 = lit by the world, lower = glows, 0 = cut out (then the colour is 0 too). Both sides of a face show. Glow is the one focal point, not decoration.

## What we know about the real game
- Open sky at night reads light level 4 through `getLightLevel`. Rays shorter than one block never hit, and `maxDistance` is rounded down. `getBlockBelow` misses slabs, stairs, glass, farmland and
  paths: use `floorUnder` from `fx_kit.js`.
- `applyImpulse` moves creatures, not players: players need `applyKnockback({ x, z }, lift)`. Players lose their speed on teleport. `tryTeleport` with `checkForBlocks` looks for room for creatures but not for players.
- A sound carries 16 blocks, times its volume when that is above 1.
- The game sends sound events by itself, and `sounds.json` ties ours to them: `ambient`, `hurt`, `death`, `mob.warning` (found a target), `attack.strong` (wind-up of a bite), `attack` (the hit), `step`.
- `world.afterEvents.dataDrivenEntityTrigger` hears events of the entity file. It probably also fires for events the script triggers itself, so never answer an event with the same event.
- A script cannot turn or move a creature against its AI for long. `setRotation` holds only while no goal looks somewhere else.
- Seats: put `minecraft:rideable` (`family_types` player, `seat_count` 1) into a group that is only active while somebody sits, or players mount it by tapping. The seat exists a tick after the event.
  Sneaking gets out. A rider cannot hit what they ride: listen to `playerSwingStart` and `playerButtonInput`.
- Forms: `show()` in `forms.js` waits while another screen is open. A player can close any form; closing is an answer too.
- Inside a before-event nothing in the world may be changed. `system.run` first.

## Techniques
A technique is: its blocks in `config.js` (`MOVES`, `DOMAINS`), one script for the moves, one `<key>_fx.js`, `particles_<key>.py` and `sounds_<key>.py`, icons in `make_ui_art.py`, emblem and buttons
in `make_hud_art.py`, held models in `make_models.py`, its texts, and somebody in the Journal who has it. Shared by all of them:

| File | What it is for |
|---|---|
| `abilities.js` | The only way in. `castMove` checks grade, energy, cooldown and whether the player can act at all, then calls the move. A move returns nothing, or a reason why not, or another price or cooldown. `startEffect` runs every other tick and ends with its caster, whatever happens to them |
| `combat.js` | `techniqueDamage`, `push`, `targetsNear`: every blow goes through them, so that PvP, grade, MAX, domains and pictures always count |
| `stillness.js` | Whoever cannot act. One list for everything, so that one thing ending never sets free what another still holds. Never freeze anybody another way |
| `pictures.js` | Frozen into a frame, how long, by whom, and what the next blow on it is worth |
| `course.js` | The way of a run, worked out before the first step: along the ground, up a step, over a gap, round a post, never through a wall |
| `domain.js`, `domain_laws.js` | Price, words, shell, sky and end are the same for every domain. What holds inside is a law with `take`, `step` and `close` |

- A player who is moved is put back where they can stand. Nobody ends inside a block or on the far side of a wall.
- Nothing stays behind: no effect, no slowness, no model, whether the caster dies, leaves, changes the dimension or the technique.
- What the player sees of their own move must leave the middle of the picture free. They have to see who is coming.
- Every move stands in the lists of `techniques.test.mjs`, every effect in `world.test.mjs`, every technique in `together.test.mjs`.
- To look at it: `node dev/tools/stage/shoot.mjs <scene> <folder> third:0.4 first:0.5`, scenes in `dev/tools/stage/scenes.mjs`.

### Ten Shadows
`SHADOWS`, `MERGED` and `SHADOW` in `config.js`. `ten_shadows.js` has the moves, the ritual, the Shadow Box and the talismans; `shikigami.js` what a beast does once it is there. `make_shadows.py` makes models, clips and items.
A beast without its master sinks away. What it does to others goes through `techniqueDamage` like every move. Wild ones (in a ritual) use `wild`, never above 10.

### Vibrant Visuals
`make_pbr.py` runs last, after every other generator: it reads the finished textures, and `make_limitless.py` writes the fogs without their light. The validator wants a texture set for every model and particle texture.
There is no clear coat and no planar reflection in the game. Say so, and use a low roughness.

## Checking your work
From the repository root. Run what concerns you; the whole suite takes minutes and is the lead's job.
```
python3 dev/tools/make_<key>.py                          # twice: the second run must change nothing
python3 dev/tools/preview.py <key> idle@0,1 walk@0:1:6 --view three,front,right,eye8 --size 300 --out <scratch>/x.png    # then LOOK at it
python3 dev/tools/make_sounds.py --only <key>
python3 dev/tools/make_particles.py --only <key>
cd dev && npx tsc -p tsconfig.json --noEmit
node dev/tools/validate.mjs --no-mct
CURSE=<key> node --test dev/tests/curses.test.mjs        # the stress every curse has to survive
node --test dev/tests/<key>.test.mjs                     # your own: every attack lands, can be dodged, breaks off cleanly; every number that matters
```
- The mock plays players, blocks, damage, riding, timers and events, but **not the AI goals**: a curse there stands still unless a test moves it. `W.$.creatureTimers = true` runs the timers of the entity files.
- Use `checkEffects("<key>_fx", …)` and `checkEffectsAnywhere` for your effects.
- Look at your model, honestly, from every side and at the distance a player sees it, in the light and with `--night`. If it reads as a pile of boxes, it is not done. Then look at the words in the table again: would somebody who only sees the picture use them?
- Listen with numbers: length, peak, loudness, spectrum. Nothing may click, clip or start late.

## Done means
Every file above exists and is generated without a difference on a second run. Type check, validator and both test files are clean for your files. You have looked at every clip as a strip of
moments. Journal texts (`hint`, `what`, `how`, at most 330 characters each, no placeholder) are written in short plain English, and `how` tells the truth about your numbers.
Your final message lists: what it does (one line per attack with range, tell, damage, answer), what you could not check without the real game, and every change you want in shared files.

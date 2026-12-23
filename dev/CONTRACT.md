# v0.1 "First Exorcism" build contract

Fan-made JJK add-on, Minecraft Bedrock 26.60, must run well on an iPhone.
The full design doc is private and not in this repo. Edit ONLY files you own.
Tech: `@minecraft/server` 2.11.0 and `@minecraft/server-ui` 2.3.0, STABLE ONLY. Typings are in
`dev/node_modules/@minecraft/*/index.d.ts`: grep them for every API you use, do not rely on memory.
Plain JS ES modules with JSDoc. Never write player.json. Ids use the `jjk:` namespace. All numbers in `config.js`
(owned by the lead: message the lead rather than editing). No assets copied from anywhere. No paid generators.
Do not commit; the lead commits. Do not create extra docs.

## Scope
Limitless (Blue, Red, Infinity, Hollow Purple), CE, grades 4..Special with XP, Black Flash + the zone, dash,
one curse (Flyhead), Handbook, HUD, particles, sounds, ambience. NOT in scope: skill tree, domains, RCT, guard,
JSON UI, structures. Players unlock moves by grade: Blue G4, Red G3, Infinity G2, Hollow Purple G1.
Canon names only.

## Ownership
- LEAD: manifests, config.js, docs/, dev/CONTRACT.md, package build script
- SCRIPTING: BP/scripts/{main,state,abilities}.js
- GAMEPLAY: BP/scripts/{combat,curses}.js, BP/entities, RP/entity, RP/models, RP/animations, RP/animation_controllers,
  RP/render_controllers, RP/textures/entity (+ its generator dev/tools/make_entity_textures.py)
- UI: BP/scripts/ui.js, BP/items, both texts/ folders, RP/font, RP/textures/items, RP/textures/item_texture.json,
  both pack_icon.png (+ generator dev/tools/make_ui_art.py)
- VFX: BP/scripts/{fx,ambience}.js, RP/particles, RP/textures/particle, RP/sounds, RP/sounds/sound_definitions.json,
  RP/sounds.json (+ generators dev/tools/make_particles.py, dev/tools/make_sounds.py)
- QA: dev/tests, dev/tools/validate.mjs, dev/package.json scripts

## Player state (state.js), one object per online player
{ id, ce:number, xp:number, gradeIndex:number, kills:number, blackFlashes:number, bestChain:number,
  settings:{ particles:"low"|"medium"|"high", hud:boolean, ambience:boolean },
  // runtime only, never saved:
  infinity:boolean, zoneUntil:tick, chain:number, chainAt:tick, lastHitTick:tick,
  cooldowns:{ [moveKey|"dash"]: readyAtTick }, casting: null | { key, startedAt, until } }
exports: getState(player), dropState(playerId), saveState(player), maxCe(st), output(st), inZone(st, now),
hasMove(st,key), spendCe(st,n):boolean, addXp(player,n) -> {gained, gradeUp:boolean} (calls nothing in ui/fx; caller reacts),
setGrade(player,index), allStates():iterable. Persist as ONE JSON string dynamic property "jjk:save" with a schema version `v:1`;
tolerate missing/corrupt data. Save on grade-up, settings change, leave, and at most every 60 s when dirty.

## abilities.js
registerAbilities(): dash via playerButtonInput (Jump pressed while sneaking), and its own loops.
castMove(player, key): checks grade, cooldown, CE, casting; denial -> ui.toast + fx.denied. Sneak+Use = variant
(Blue: warp to a SAFE point, never inside blocks or into void; Purple/Red/Infinity: no variant).
infinityBlocks(player, damageSource):boolean  (true = cancel; not for void, /kill (selfDestruct), starvation, suffocation, or override causes)
giveKit(player): makes sure the handbook + unlocked move items exist once each; keepOnDeath, ItemLockMode.inventory;
never touches other items; full inventory -> skip and tell the player via toast.
Every delayed/repeating effect re-checks player.isValid, same dimension, alive; a cast is cancelled on death/leave/dimension change.
main.js registers one item custom component "jjk:cast" (onUse → by itemStack.typeId → castMove or ui.openHandbook), playerSpawn,
playerLeave, loops, calls registerAbilities(), registerCombat(), registerCurses(), registerAmbience(). On first join:
a short welcome toast. One failing player/entity must not stop a loop for the others.

## combat.js
registerCombat(): the ONLY beforeEvents.entityHurt subscriber. It 1) cancels via infinityBlocks, 2) for a player's melee
(cause entityAttack) scales damage by output, zone bonus, Black Flash 2.5x, then PvP cap min(0.5D,16).
Black Flash rhythm: hit lands window[0]..window[1] ticks after the previous melee CONTACT. entityHitEntity (after event)
records every contact so spam resets the rhythm; before-events run in read-only mode, so defer world edits via system.run.
Costs 5 CE, fails to trigger without it. Rhythm measured per attacker, target may change. On success: chain, zone, fx.blackFlash, ui.toast.
exports: techniqueDamage(attacker,target,base) (output, zone, PvP cap; applyDamage with a cause that does not re-enter the melee path),
isValidTarget(attacker,entity), targetsNear(attacker,location,radius), push(entity, {x,z}, vertical) (safe knockback).
Exorcism: on entityDie of a CURSES id credited to a player -> addXp, kills, fx.exorcise, ui.toast; grade-up -> giveKit, fx.gradeUp, ui.toast.

## curses.js
registerCurses(): spawn director from SPAWN: near players only, in the dark, in air with room, not Peaceful, respects cap, skips unloaded chunks.
All spawning by script; no spawn_rules JSON. Entity still needs a despawn component. jjk:flyhead: canon Flyhead, small flying curse, swarm,
hover flight like a bee, 6 HP, weak bite 2 HP, burns NOT in daylight but despawns. Family "curse","monster","mob".
Animate: wing flap, idle bob, bite, hurt/death squash, eyes that follow the target. Reacts to players: hesitates/scatters when a Black Flash lands nearby
(tag/event `jjk:scatter`), buzzes faster when angry.

## fx.js (all: sound + particles; every function is safe to call, never throws)
send(dim, particleId, loc, vars?) sends per VIEWER with player.spawnParticle, scaled by that player's PARTICLE_LEVELS (variable.amt).
blueCast(player,point) blueTick(dim,point,ratio) blueCollapse(dim,point) redCharge(player) redRelease(player,dir) redImpact(dim,point)
purpleCharge(player,ratio) purpleMerge(player) purpleBeam(dim,from,dir,length) infinityOn(player) infinityOff(player) infinityHum(player)
infinityBlock(player,fromLoc) dash(player,dir) warp(dim,from,to) hit(dim,loc) blackFlash(attacker,loc,dir,chain) zoneAura(player) zoneEnd(player)
curseSpawn(dim,loc) exorcise(dim,loc) gradeUp(player) denied(player)

## ambience.js
registerAmbience(): every LOOP.ambience ticks per player; honours settings.ambience and PARTICLE_LEVELS.ambience.

## ui.js
hud(player, st, now) (action bar, only re-sent when text changes or every 40 ticks), openHandbook(player),
toast(player, langKey, with?:string[], tone?:"info"|"good"|"bad"|"epic").
Toast keys used by others: jjk.toast.{welcome, no_ce, cooldown(%s seconds), locked(%s grade), busy, warp_blocked, inventory_full,
exorcised(%s xp), black_flash(%s chain), zone_end, infinity_on, infinity_off, infinity_empty, grade_up(%s grade)}.
Toasts must not fight the HUD for the action bar: compose them into the HUD string for ~2 s.
Item icons: jjk_blue, jjk_red, jjk_infinity, jjk_hollow_purple, jjk_handbook. Items: jjk:blue, jjk:red, jjk:infinity, jjk:hollow_purple, jjk:handbook.
Items have max_stack_size 1, custom component jjk:cast, and minecraft:cooldown category = item id with a tiny duration;
script calls player.startItemCooldown(itemId, ticks) (next tick) for the real one.

## Colour script (from the Pixar research; binding for every visual)
Principle: the eye goes to the highest contrast of value, then saturation, then warm-vs-cool. So spend them on ONE thing at a time.
1. The world and ambience stay quiet: saturation under 35%, mid values, low alpha.
2. One focal point per effect: a near-white core, saturated ring, darker desaturated falloff. Keep neutrals rich, never muddy grey.
3. Colour has one meaning everywhere (world, HUD, icons, text):
   Cursed energy / Blue  #3FB8FF, core #E8FAFF, falloff #12305E
   Red (repel)           #FF5A36, core #FFF0E0, falloff #5E1712
   Hollow Purple         #A24BFF, core #F6E8FF, falloff #2C1152
   Infinity              #BFE6F2 pale, nearly colourless: it is stillness
   Curses                bruised olive #4B5240 / mauve #5A4456 bodies, ONE sickly accent #C8F04A (eyes)
   Reward / tappable     gold #F2C14E on dark brown #1E1712; bronze #6B5236 when locked
4. RESERVED: pure black #050308 with crimson #FF1232 appears ONLY for Black Flash and the zone (like the only green thing in WALL-E).
5. Escalate saturation with emotion: idle is muted, casting saturated, Hollow Purple and Black Flash are the peak.
6. Never colour alone: shape/icon/sound says the same thing. Effects must not hide the crosshair: no big opaque quads in first-person view.

## "Alive" rules (from Effective, Particular, AmbientSounds, Dynamic Surroundings)
Anticipation → action → residue for every move. Ambience answers the player and place (dark, height, biome, a curse nearby, footsteps), at random intervals,
with pitch/volume variation and long quiet gaps. Slow expensive scans (40 ticks), cheap per-event effects, a Low setting that drops
secondary layers first and keeps gameplay-readable ones.
Budget: per effect at most 40 live particles on high; ambience at most 12 live per player; no collision unless it matters;
textures ≤ 64 px, shared atlas; total sounds under 1.5 MB, mono ogg.

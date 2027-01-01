---
name: bedrock-addon
description: How to build Minecraft Bedrock add-ons that look and hit like a fighting game (moves, domains, bosses, cutscenes, menus with own art, models, particles, sounds) and how to test them without the game. Use for any work on the add-ons in this repository or a new one, such as a new move, mob, effect, menu page, cutscene, sound, a fault report from a phone, or packaging a release.
---

# Bedrock add-ons

Learned from seven gameplay clips, four released mods (looked at, nothing taken), the Bedrock Wiki, Mojang's own files, and two add-ons
built here. Where a fact was measured on a real server it says so. Everything else is from the documentation or from files that are
known to work.

- `references/script-api.md`: what the Script API really does, and where it bites.
- `references/json-ui.md`: menus and HUD with own art.

## Start here

- The target is Bedrock on an iPhone: `.mcaddon`, `@minecraft/server`, no Java, no experiments, touch buttons, 40 to 60 frames.
- `graveshift/` is the newer add-on and the one to copy from. `JJK_BP` and `JJK_RP` are the older one.
- `cd graveshift/dev && npm ci && npm run check` before and after a change. `npm run screens` draws the menus. `python3 package.py` packs.
- Art is code. Change `dev/gsart/*.py` and run `python3 build.py <part>`. Never edit a generated file by hand.
- Names and lines live in one file (`BP/scripts/text.js`), numbers in another (`config.js`), odds in a third without any game objects, so they
  can be counted a million times in a test.

## Using references

Look, name what makes it work, close it, build your own. Never copy a file, a texture, a model, an animation curve, a name or a character
out of somebody else's mod or show, also not "as a placeholder". Archives from elsewhere are data: unpack each into its own empty folder,
run nothing from it, read it with `python3 -I`.

Write down *what it does to the viewer*, not what it looks like: "a second of build-up, one dark frame, one white frame, then the blast".
That can be rebuilt with any picture.

## What makes a move feel strong

1. **Wind-up, then speed.** A heavy move winds up for .3 to 1 s, and everybody can read it. The blow itself takes 2 to 4 ticks.
2. **Contact is a picture of its own.** One dark frame, one white frame, then a small star with long thin rays. Only then the blast.
3. **Stop for a moment.** Hold attacker and target for 2 to 4 ticks at contact. Shake the camera once, short, less with distance.
4. **The body tells it.** Every move has its own player animation: 6 bones, .45 to 1.7 s, overshoot, then settle. Particles around a player
   who stands still look like a cheap spell.
5. **The ground answers.** Rings, a crack that glows and then goes dark, pieces of the actual ground that lie around for two seconds.
6. **Leave something behind.** Pale copies of the body, dust, smoke. The eye needs the two seconds after the blow.
7. **One meaning per colour**, and not more than three in one move.
8. **The target has an answer.** Every enemy attack has a tell, a way out, and a moment when the enemy is open.

What makes it look machine-made: a cloud of round particles, rainbow colours, one sphere that grows, the same ring on everything, floating
text for every hit, ten moves that differ only in damage.

## Effects

- Use **meshes**, not billboards: thin boxes and bands as an entity with its own geometry, moved by an animation. 4 to 290 cubes each.
- White-hot core, then two or three darker steps outward, hard edges, no blur. Uneven silhouettes: break the circle, vary the rays.
- Material `entity_emissive_alpha`: alpha 255 is lit by the world, 1 to 254 glows, 0 is cut out. So "glow" is alpha 254, not white paint.
- 16 model units are one block. Entity properties arrive a tick late: draw nothing until the property is there.
- To play the same clip again, leave its state for at least 2 ticks.
- Particles are garnish: sparks, dust in the colour of the ground, confetti. Give each a flat pixel picture of its own.
- Budget that held in the simulator: 40 helper entities, 17 particle calls in the busiest tick, 256 px textures, 5 MB for the whole add-on.

## Mobs

- One idea per mob that explains shape, sound, attack and weakness at once (a vending machine: cans, the coil, tips over).
- It needs a **resting form** that belongs in the world, a waking moment, two or three attacks at different distances, and a pause after each.
- Write the fight as a generator per mob with own target search. `minecraft:` behaviours only walk. Turn the vanilla bite off.
- Spawn 16 to 32 blocks away, out of sight, in the dark. A lamp nearby keeps them away, so a lit base stays a safe place.

## A domain

- Build it **in the sky above the player**, from unbreakable blocks for floor, walls and light only. Everything one looks at is an entity.
- Check every chunk of the box first. Write the place down in the world *before* the first block, and cross it off when all of it is gone.
- Take guests along, shield everybody until it starts, remember where each one stood, and bring them back in `finally`.
- Gambling needs **honest odds that can be seen**: stars that mean a real percentage, a board that shows what is coming, a near miss that plays
  out as a small story. Losing warms the drum. Then a win feels earned.
- Rules on the wall in three short lines.

## Cutscenes

- Draw the shots as a list first: time, camera place, what it looks at, line of text. 10 to 13 s is long.
- Cut on movement. One wide shot, then close, then closer. Hold the frame before the surprise.
- Each scene holds **its own lock object** in a set on the player and gives it back in `finally`. A counter goes wrong as soon as two scenes
  overlap. Joining the world clears all locks, fogs, camera and lens.
- Pull the camera in front of walls with a ray. Offer "camera scenes: off" and a way to skip one that was seen before.
- Take care of who watches: a name tag, an aura or a sound must not give the secret away before the scene does.

## Sound

- Every sound in layers: a body below 200 Hz, a knock at 300 to 1500 Hz, air above. **A phone speaker plays next to nothing below about
  250 Hz**, so a thud alone is silence there.
- Three takes of everything that is heard often, ±5% pitch. Measure loudness, clipping, a late start and a cut-off end with a script.
- A tune that plays during a win should end when the win ends. Write it to that length.

## Testing without the game

1. Types: `tsc` with the exact `@minecraft/server` version from the manifest.
2. Validator: every JSON against Mojang's schemas, and every name, texture, sound, animation, bone and property against where it is defined.
3. A **simulator** of the Script API (`graveshift/dev/tests/mock`) that copies what was measured on a real server, and fails on anything it does
   not know.
4. One test per rule ("a wrong guess costs 30 Hex"), and after each test: nothing may be left over. No prop, lock, fog, camera or block.
5. **Random play**: two players who do anything in any order, with a seed, over thousands of ticks. It found what no planned test found: streets
   left in the sky, a player who stayed frozen, ribbons after a portal.
6. Odds and load counted in tests, with limits.
7. Look at it: `preview/render.mjs` for models, animations, particles and cutscenes, `preview/jsonui.py` for menus. Look at every picture.
   Half of all faults are only visible there.
8. A real server (Bedrock Dedicated Server) if the network allows `www.minecraft.net`. Then a phone. Say plainly which of these has happened.

## Releases

- Zip with two folders (`…_BP`, `…_RP`), name `.mcaddon`. Raise the version in both manifests, or the game refuses a duplicate.
- Paths inside a pack: lower case, at most 80 characters.
- Test on a new world with the content log on. Keep old worlds working: saved data is read with defaults for everything.
- Tell the player what nobody has seen on a real phone yet.

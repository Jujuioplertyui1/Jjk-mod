# Jujutsu Kaisen Add-On (Minecraft Bedrock 26.60)

> **The redone add-on is here: [Graveshift: Last Light Arcade](graveshift/README.md).** One technique, a gambling domain with shutter doors,
> two spirits, a body thief and a menu with a skill tree. Download: [`dist/Graveshift_v1.0.0.mcaddon`](dist/Graveshift_v1.0.0.mcaddon).
> The rest of this page is about the older add-on.

**v0.2 Three Techniques.** An unofficial fan project. Not for sale, and not affiliated with the rights holders.

You start as a Grade 4 sorcerer. Choose a technique in the Handbook, exorcise curses in the dark, earn XP, and unlock a move per grade.

| Grade | Limitless | Shrine | Boogie Woogie |
|---|---|---|---|
| 4 | **Blue** pulls everything to one point. Sneak + use warps you there | **Dismantle** sends a cut flying. Sneak + use for a storm of small ones | **Clap** trades places with whoever you look at |
| 3 | **Red** blasts everything away | **Cleave** needs you close, and cuts deeper the tougher the enemy | **Fake Clap** makes nearby enemies look behind them |
| 2 | **Infinity** slows arrows and enemies until they stop. Use again to end it | **Spiderweb** cracks the ground and cuts all who stand on it | **Partner Swap** makes two others trade places |
| 1 | **Hollow Purple** goes through everyone in its path. Hold your aim while it charges | **Fuga** is an arrow of fire. Hold your aim while it charges | **Pebble** is thrown first. Use again to trade places with it |

Everyone can **dash**: sneak, then jump.

**Black Flash** has no button. Land two quick hits, hold your breath, then strike. The right moment keeps moving, so nobody
can do it on command. A small crackle means you were close.

**Flyheads** bite, and now spit acid. Step aside, or hit one while it gulps and it chokes on its own.
**Lurkers** hide in the dark near Grade 3 sorcerers and jump out.

## Install on iPhone

1. Download `dist/JJK_AddOn_v0.2.0.mcaddon` and open it with Minecraft.
2. Settings → Creator: turn on the content log.
3. Make a **new test world**, then activate the behaviour pack and the resource pack. No experiments are needed.

A world from v0.1 also works: swap both packs for the new ones. Your grade and XP stay, and you keep Limitless until you change it.

## Phone test

About ten minutes. If something looks wrong, the step number and a screenshot are enough. What it should look like:
[effects](docs/preview/vfx.png), [items in the hand](docs/preview/models.png), [icons and energy bar](docs/preview/ui.png),
[the Flyhead spitting](docs/preview/flyhead_spit.png), [the Lurker](docs/preview/lurker.png). These pictures come from our own preview
tools, not from the game.

1. Join the test world. You get the Handbook and Blue, and the content log stays empty.
2. Go to Creative, open the Handbook, choose **Test grade**, then Grade 1. **Technique** switches between the three.
3. Cast every move of every technique. Look for lag, and for effects that hide what you aim at.
4. Look at the item in your hand, in first person and in third person. It should sit in the hand and never cover the crosshair.
5. Black Flash: hit a zombie twice quickly, hold your breath, strike. About one good try in five should work. Fast tapping without a
   pause must never cause one.
6. Infinity: let a skeleton shoot and a zombie walk at you. The arrow hangs in the air, the zombie stops about two blocks away.
7. Survival, at night: a Flyhead swells up and spits. Step aside. Then hit one while it gulps.
8. Survival, at night, Grade 3 or higher: find a Lurker, or let it find you.
9. Dash with the sneak button held, and with it set to toggle.
10. Leave and rejoin. Grade, technique and settings are still there. Then compare Low and High particles in Settings.

## What has been tested

**Nobody has seen or heard v0.2 on a real phone yet.** How it looks, sounds and feels, the touch buttons and the frame rate are what the
phone test is for. The rest ran on a real Bedrock 26.60 server with a simulated phone player:

- **Moves:** all twelve, changing the technique, leaving and rejoining, and two players at once with PvP on and off.
- **Infinity:** 13 kinds of enemies walked up, 10 kinds shot and a player threw a trident. Nothing did any damage.
- **Curses:** the spit hits you when you stand still (7 of 7) and misses when you step aside (4 of 4). A Lurker jumps out at five blocks.
- **Old worlds:** a v0.1 world opened with v0.2 keeps the grade, XP, moves and settings.
- **Load:** with ten curses around you and moves without a pause, the scripts need under 1 ms of the 50 ms in a game tick.

Black Flash was simulated over hours of tapping: normal fighting gives about one in four minutes. In v0.1 it was about twenty a minute.

Not tested: Infinity against enemies in water, and more than two real players at once.

## Working on it

`JJK_BP` and `JJK_RP` are the packs. All tunable numbers are in `JJK_BP/scripts/config.js`.

```sh
cd dev && npm ci && npm run check    # types, references, simulated gameplay tests
python3 tools/package.py             # builds dist/*.mcaddon
```

Raise the version in both manifests before importing a new build, or Minecraft rejects it as a duplicate.

Look and feel: `docs/RESEARCH.md`.

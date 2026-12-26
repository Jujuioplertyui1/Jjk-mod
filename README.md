# Jujutsu Kaisen Add-On (Minecraft Bedrock 26.60 and newer)

**v0.3 Curse Spirits.** An unofficial fan project. Not for sale, and not affiliated with the rights holders.

You start as a Grade 4 sorcerer. Choose a technique in the Handbook, exorcise curses in the dark, earn XP, and unlock a move per grade.

![All six curses next to a player](docs/preview/curses.png)

## The curses

They come out in the dark. Stronger ones wait until you are strong enough to meet them.

| Curse | Grade | Comes to | How it hunts you | What beats it |
|---|---|---|---|---|
| [Flyhead](docs/preview/flyhead.png) | 4 | everyone | A swarm rings you and takes turns to dive. They spit acid | Leave the ring on the ground: it lies there dizzy. Hit one that swells up and it chokes. Bright light keeps them off |
| [Lurker](docs/preview/lurker.png) | 3 | Grade 3 and up | A pack. One shows itself, the others creep round to your back and freeze when you look | Step aside when it hisses. Hit the one that calls the others. They stay out of light above 9 |
| [Mimic](docs/preview/mimic.png) | 2 | Grade 3 and up | A chest nobody put there. It comes closer while you look away and bites the hand that touches it | Strike it before you touch it. Among its copies, hit the one that breathes. Drop an emerald |
| [Slit-Mouthed Woman](docs/preview/slit_woman.png) | 1 | Grade 2 and up | "Am I pretty?" Every answer leads somewhere else | Call her average and walk off, or give her something sweet. In the fight, sneak under her snip |
| [Latchkey](docs/preview/latchkey.png), our own | 1 | Grade 2 and up | A crooked little house knocks three times. Then it gets up and fetches you | Leave the ring before its hand falls. Swallowed? Hit or jump five times. Hit its open door from the front |
| [Ganesha](docs/preview/ganesha.png) | Special | Grade 1 and up | A stone procession. Its charge goes through everything, even Infinity | Leave the lane and it gets stuck. Jump over the trunk and the ring of the bell. Break the three seals |

Ganesha is a curse from the series that wears the shape of the god. It is not the god, and the Journal says so.

Every big attack shows itself first, with a sound and a ring or a lane on the ground, and leaves an opening afterwards.

**Cursed tools.** The three strongest leave something behind, the first time for certain. Rusted Shears open wounds that keep bleeding. The
Spare Key locks one enemy in place. The Broken Tusk is a short charge that throws enemies aside.

## The Handbook

Four tabs: the [Skill Tree](docs/preview/gui_tree.png), your [Moves](docs/preview/gui_moves.png), the [Journal](docs/preview/gui_journal.png)
with every curse you have met and how to beat it, and a Guide.

**If a menu looks wrong or does not react, sneak while you open the Handbook.** It then opens as a plain list with everything in it. "Plain
menus" in the Settings keeps it that way.

## The techniques

| Grade | Limitless | Shrine | Boogie Woogie |
|---|---|---|---|
| 4 | **Blue** pulls everything to one point. Sneak + use warps you there | **Dismantle** sends a cut flying. Sneak + use for a storm of small ones | **Clap** trades places with whoever you look at |
| 3 | **Red** blasts everything away | **Cleave** needs you close, and cuts deeper the tougher the enemy | **Fake Clap** makes nearby enemies look behind them |
| 2 | **Infinity** slows arrows and enemies until they stop. Use again to end it | **Spiderweb** cracks the ground and cuts all who stand on it | **Partner Swap** makes two others trade places |
| 1 | **Hollow Purple** goes through everyone in its path. Hold your aim while it charges | **Fuga** is an arrow of fire. Hold your aim while it charges | **Pebble** is thrown first. Use again to trade places with it |

Everyone can **dash**: sneak, then jump.

**Black Flash** has no button. Land two quick hits, hold your breath, then strike. The right moment keeps moving, so nobody
can do it on command. A small crackle means you were close.

Pictures: [effects](docs/preview/vfx.png), [items in the hand](docs/preview/models.png), [icons and energy bar](docs/preview/ui.png).

## Install on iPhone

1. Download `dist/JJK_AddOn_v0.3.0.mcaddon` and open it with Minecraft.
2. Settings → Creator: turn on the content log.
3. Make a **new test world**, then activate the behaviour pack and the resource pack. No experiments are needed.

A world from v0.1 or v0.2 also works: swap both packs for the new ones. Your grade, XP, technique and settings stay.

## Phone test

About fifteen minutes. If something looks wrong, the step number and a screenshot are enough. The pictures linked above come from our own
preview tools, not from the game, so small differences are normal.

1. Join the test world. You get the Handbook and Blue, and the content log stays empty.
2. Open the Handbook and tap all four tabs. If there are no buttons, close it and open it while sneaking.
3. Go to Creative, open the Handbook → Guide → **Test grade** → Grade 1.
4. Make it night. Take the spawn eggs of the curses from the Creative inventory. Place one, then switch to Survival, because the
   Slit-Mouthed Woman ignores Creative players.
5. Four Flyheads at once: do they fly around you, and does one lie dizzy after you step aside?
6. Three Lurkers at once: turn your back. Do the others stop when you look at them?
7. Mimic: tap the chest with an empty hand. Then place a new one and hit it with a sword.
8. Slit-Mouthed Woman: try all four answers. Is her question easy to read?
9. Latchkey: let it swallow you. Can you see something in there, and do you get out by tapping and jumping?
10. Ganesha: does the game still run smoothly, and do you see its health bar?
11. Leave and rejoin. Grade, Journal and settings are still there. Then compare Low and High particles in Settings.

## What has been tested

**Nobody has seen or heard v0.3 in the real game yet.** How the curses walk, how they look and sound, the new menus on a touch screen and the
frame rate are what the phone test is for.

What ran is a simulation of the game's script system, written for this project:

- **Rules:** more than 300 tests, for every attack, answer, menu page and technique.
- **Together:** all 21 pairs of curses against two players. Nobody gets stuck, nothing is left behind, and no pair takes a healthy player
  down within one second.
- **Endurance:** twenty minutes with four players and everything at once, four times over. The scripts need well under 1 ms of the 50 ms in
  a game tick on a desktop computer.
- **Files:** checked against the official definitions for 26.60 and 26.70.

v0.2 ran on a real Bedrock 26.60 server. The techniques still play the same, but v0.3 has not been run there yet.

## Working on it

`JJK_BP` and `JJK_RP` are the packs. All tunable numbers are in `JJK_BP/scripts/config.js`, one block per curse. The rules every curse
follows are in `dev/CONTRACT.md`, look and feel in `docs/RESEARCH.md`.

```sh
cd dev && npm ci && npm run check    # types, references, simulated gameplay tests
python3 tools/make_previews.py       # the curse pictures; make_lineup.py draws all six side by side
node tools/preview_ui.mjs            # the menu pictures
python3 tools/package.py             # builds dist/*.mcaddon
```

Raise the version in both manifests before importing a new build, or Minecraft rejects it as a duplicate.

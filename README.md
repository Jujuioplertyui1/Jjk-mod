# Jujutsu Kaisen Add-On (Minecraft Bedrock 26.60 and newer)

**v0.5 Projection Sorcery.** An unofficial fan project. Not for sale, and not affiliated with the rights holders.

You start as a Grade 4 sorcerer. Choose a technique in the Handbook, exorcise curses in the dark, earn XP, and unlock a move per grade.

![All six curses next to a player](docs/preview/curses.png)

## New in v0.5

- **Projection Sorcery, Naoya's technique**: a fourth technique to be born with. Four moves, each with a form at MAX.
- **Speed that builds up.** Every run in a row is faster and hits harder. The ring around your emblem shows how fast you are.
- **Whoever cannot keep up is a picture.** Touch an enemy and it is flat and frozen for a second. Then break it, or kick it away.
- **Time Cell Moon Palace**, his domain. Film winds the place shut, an eye opens in the dark, and whoever moves is cut.
- **Naoya in the Journal**, and a page about speed in the Handbook.

Everything you had is still there. v0.4 brought Gojo's technique as it is now, MAX, the status panel, the buttons and the smaller Handbook.

![Time Cell Moon Palace winding shut and opening its eye](docs/preview/palace.gif)

## Projection Sorcery

| Grade | Move | Its second use | At MAX |
|---|---|---|---|
| 4 | **24 Frames**: you run through everyone in your way, and nobody can hit you while you run. Each run in a row is faster | Sneak + use: you run back to where you started | Six runs without a pause, from enemy to enemy |
| 3 | **Freeze Frame**: whoever you touch is a picture for one second. The next hit breaks it and hurts much more | Use it again: the picture flies off and breaks on whatever it hits | Everyone around you is a picture for two seconds, then all of them break |
| 2 | **Missing Frame**: the next blow hits nobody. You stand behind whoever struck, and now they are the picture | It works on arrows too | For five seconds every blow misses you, and you strike back each time |
| 1 | **Top Speed**: you draw 24 frames along your path, then run through all of them at once. The boom comes after you | The faster you already are, the farther and harder it goes | Mach 3: twice as strong, and the boom reaches nearly twice as far |
| Special | **Time Cell Moon Palace**: a strip of film in every neck. Whoever moves is cut, and the farther they move, the deeper. Standing still is safe, and so are animals and villagers | | |

The price: never run into a wall at speed, or you are the one who freezes.

Pictures: [every move](docs/preview/projection.png), [the domain](docs/preview/palace.png), [the Handbook](docs/preview/gui_projection.png).
What was read for it, with links: [docs/RESEARCH.md](docs/RESEARCH.md).

## Limitless

| Grade | Move | Sneak + use | At MAX |
|---|---|---|---|
| 4 | **Blue** drags enemies to one point and smashes them into each other. The more it catches, the harder they are hit | You warp to where you look and throw aside whoever stands there | A huge Blue that goes wherever you look, for four seconds |
| 3 | **Red** hits hard and throws enemies back | It flies round the enemy, hits from behind and throws it at you | Twice the reach, twice the blast |
| 2 | **Infinity**: the closer something gets to you, the slower it goes. Every blow it stops costs energy. From Grade 1 on it comes up by itself when you are hit | It widens, pushes everybody away, and crushes them if there is a wall behind them | Widens much farther and holds much longer |
| 1 | **Hollow Purple** goes through everything in its path. Keep aiming while it charges | Or fire Red into your own Blue: they go off in every direction, and you feel it too | Two hundred percent: longer, wider, twice as strong |
| Special | **Unlimited Void** runs down over the world like wet paint, and nobody inside can move. Sneak and tap MAX when it is full. It takes more than half of your energy, and your technique is burnt out for half a minute afterwards | | |

Pictures: [every move](docs/preview/limitless.png), [the domain](docs/preview/domain.png), [the domain moving](docs/preview/domain.gif).

## Shrine and Boogie Woogie

| Grade | Shrine | Boogie Woogie |
|---|---|---|
| 4 | **Dismantle** sends a cut flying. Sneak + use for a storm of small ones | **Clap** trades places with whoever you look at |
| 3 | **Cleave** needs you close, and cuts deeper the tougher the enemy | **Fake Clap** makes nearby enemies look behind them |
| 2 | **Spiderweb** cracks the ground and cuts all who stand on it | **Partner Swap** makes two others trade places |
| 1 | **Fuga** is an arrow of fire. Hold your aim while it charges | **Pebble** is thrown first. Use again to trade places with it |

At MAX the next move of these two simply hits much harder. Maximum forms and domains of their own are not in yet.

Everyone can **dash**: sneak, then jump.

**Black Flash** has no button. Land two quick hits, hold your breath, then strike. The right moment keeps moving, so nobody
can do it on command. A small crackle means you were close.

Pictures: [effects](docs/preview/vfx.png), [items in the hand](docs/preview/models.png).

## The screen

![Status panel and move buttons](docs/preview/hud.png)

The panel at the top left takes the place of the hearts. The buttons cast a move at once; sneak and tap for its second form.
Handbook → Settings → **Options** puts the buttons on the left or switches them off. "One line above the hotbar" brings the hearts back.

## The Handbook

![The cursed spirits in the Journal, by grade](docs/preview/gui_spirits.png)

Five buttons at the side: the [skill tree](docs/preview/gui_tree.png), your [moves](docs/preview/gui_moves.png), the
[Journal](docs/preview/gui_journal.png), a guide and the settings. Another technique: Settings → **Change technique**. You keep your grade.

**If a menu looks wrong or does not react, sneak while you open the Handbook.** It then opens as a plain list with everything in it. "Plain
menus" in the Options keeps it that way.

## The curses

They come out in the dark. Stronger ones wait until you are strong enough to meet them.

| Curse | Grade | Comes to | How it hunts you | What beats it |
|---|---|---|---|---|
| [Flyhead](docs/preview/flyhead.png) | 4 | everyone | A swarm rings you and takes turns to dive. They spit acid | Leave the ring on the ground: it lies there dizzy. Hit one that swells up and it chokes. Bright light keeps them off |
| [Lurker](docs/preview/lurker.png) | 3 | Grade 3 and up | A pack. One shows itself, the others creep round to your back and freeze when you look | Step aside when it hisses. Hit the one that calls the others. They stay out of light above 9 |
| [Mimic](docs/preview/mimic.png) | 2 | Grade 3 and up | Looks exactly like a chest or a villager. It comes closer while you look away and bites the hand that touches it | Strike it before you touch it. Among its copies, hit the one that breathes. Drop an emerald |
| [Slit-Mouthed Woman](docs/preview/slit_woman.png) | 1 | Grade 2 and up | "Am I pretty?" Every answer leads somewhere else | Call her average and walk off, or give her something sweet. In the fight, sneak under her snip |
| [Latchkey](docs/preview/latchkey.png), our own | 1 | Grade 2 and up | A pretty little house knocks three times. Then it gets up and fetches you | Leave the ring before its fist falls. Swallowed? Hit or jump five times. Hit its open door from the front |
| [Ganesha](docs/preview/ganesha.png) | Special | Grade 1 and up | A pale giant with four arms that nothing moves aside. Nothing stops its charge either, not even Infinity | Leave the lane and it gets stuck. Jump over the trunk and the ring of the bell. Break the three seals |

Ganesha is a curse from the series that wears the shape of the god. It is not the god, and the Journal says so.

Every big attack shows itself first, with a sound and a ring or a lane on the ground, and leaves an opening afterwards.

**Cursed tools.** The three strongest leave something behind, the first time for certain. Rusted Shears open wounds that keep bleeding. The
Spare Key locks one enemy in place. The Broken Tusk is a short charge that throws enemies aside.

## Install on iPhone

1. Download `dist/JJK_AddOn_v0.5.0.mcaddon` and open it with Minecraft.
2. Settings → Creator: turn on the content log.
3. Make a **new test world**, then activate the behaviour pack and the resource pack. No experiments are needed.

A world from an older version also works: swap both packs for the new ones. Your grade, XP, technique and settings stay.

## Phone test

About fifteen minutes. If something looks wrong, the step number and a screenshot are enough. The pictures on this page come from our own
preview tools, not from the game, so small differences are normal.

1. Join the test world. The content log stays empty, and the panel and the button for your first move are on the screen.
2. Open the Handbook → Settings → **Change technique** → Projection Sorcery. If there are no buttons, close it and open it while sneaking.
3. Go to Creative, open the Handbook → Settings → **Test grade** → Special grade. In Creative nothing costs energy, and MAX is always full.
4. Tap 24 Frames three times in a row, also up a hill and between trees. Is the picture calm while you run? Does the ring around the emblem fill up?
5. Touch a zombie with Freeze Frame. Is the glass pane in front of it, from every side? Hit it, and next time tap again for the kick.
6. In Survival, tap Missing Frame just before a zombie hits you. Do you stand behind it?
7. Run through a few zombies with Top Speed. Then tap MAX first, and try all four moves again.
8. Sneak and tap MAX: does the film wind shut, does the eye open behind you, and does the game stay smooth? Turn round and look.
9. Change to Limitless and do the same there: sneak and tap MAX, then MAX and each move.
10. Take the spawn eggs of the curses from the Creative inventory. Place one at night, then switch to Survival, because the
    Slit-Mouthed Woman ignores Creative players. Freeze a Lurker, and run through a Ganesha.
11. Leave and rejoin. Grade, Journal and settings are still there. Then compare Low and High particles in the Options.

## What has been tested

**v0.3 has been played on a phone. As far as we know, nobody has seen or heard v0.4 or v0.5 in the real game yet.** How the runs feel, how the
glass and the film look on a phone, the domains, the sounds and the frame rate are what the phone test is for.

What ran is a simulation of the game's script system, written for this project:

- **Rules:** more than 400 tests, for every attack, answer, menu page and technique.
- **Together:** all 21 pairs of curses against two players. Nobody gets stuck, nothing is left behind, and no pair takes a healthy player
  down within one second.
- **Endurance:** twenty minutes with four players and everything at once, four times over. The scripts need well under 1 ms of the 50 ms in
  a game tick on a desktop computer.
- **Files:** checked against the official definitions for 26.60 and 26.70.

## Working on it

`JJK_BP` and `JJK_RP` are the packs. All tunable numbers are in `JJK_BP/scripts/config.js`, one block per curse. The rules every curse
follows are in `dev/CONTRACT.md`, look and feel in `docs/RESEARCH.md`.

```sh
cd dev && npm ci && npm run check    # types, references, simulated gameplay tests
sh tools/test_all.sh                 # the same tests, side by side
python3 tools/make_previews.py       # the curse pictures; make_lineup.py draws all six side by side
python3 tools/make_effects.py        # the pictures of the big techniques; needs `npm ci --prefix tools/stage` once
node tools/preview_ui.mjs            # the menu pictures; preview_hud.mjs draws the status panel
python3 tools/package.py             # builds dist/*.mcaddon
```

Raise the version in both manifests before importing a new build, or Minecraft rejects it as a duplicate.

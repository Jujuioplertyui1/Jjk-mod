# Jujutsu Kaisen Add-On (Minecraft Bedrock 26.60)

**v0.1 First Exorcism.** An unofficial fan project. Not for sale, and not affiliated with the rights holders.

You start as a Grade 4 sorcerer with Limitless. Exorcise Flyheads in the dark, earn XP, and unlock moves.

| Move | Grade | How |
|---|---|---|
| Blue | 4 | Use. Sneak + Use warps you to the point |
| Red | 3 | Use |
| Infinity | 2 | Use to switch on or off |
| Hollow Purple | 1 | Use, then hold your aim while it charges |
| Dash | 4 | Sneak, then jump |
| Black Flash | 4 | No button. Hit again 0.5 to 0.6 seconds after your last hit |

## Install on iPhone

1. Download `dist/JJK_AddOn_v0.1.0.mcaddon` and open it with Minecraft.
2. Settings → Creator: turn on the content log.
3. Make a **new test world**, then activate the behaviour pack and the resource pack. No experiments are needed.

## What has been tested

Loaded in the official Bedrock server (1.26.62) with a simulated player: clean log, kit and unlocks, all four moves, warp,
Black Flash timing, spawning and the cap, bites, scattering, and fading in daylight.
Not tested: anything you see, hear or touch. That is what this list is for.

## Phone test (about 10 minutes)

1. **Join.** The Handbook and Blue appear. The content log stays empty.
2. **Creative → Handbook → Test grade.** Pick Grade 1. All four moves appear.
3. **Cast each move.** Try Blue again while sneaking. Watch for lag and for anything covering your aim.
4. **Dash.** Sneak, then jump. Try it with sneak set to toggle.
5. **Black Flash.** Hit a cow with a steady, slow beat. Then spam tap: it must never trigger.
6. **Survival, night.** Flyheads should find you within a minute or two. Check their wings, eyes and sound.
7. **Infinity.** Let a Flyhead or skeleton attack you.
8. **Rejoin.** Your grade, XP and settings should still be there.
9. **Settings.** Compare Low and High particles.

## Working on it

`JJK_BP` and `JJK_RP` are the packs. All tunable numbers are in `JJK_BP/scripts/config.js`.

```sh
cd dev && npm ci && npm run check    # types, references, simulated gameplay tests
python3 tools/package.py             # builds dist/*.mcaddon
```

Raise the version in both manifests before importing a new build, or Minecraft rejects it as a duplicate.

Look and feel: `docs/RESEARCH.md`.

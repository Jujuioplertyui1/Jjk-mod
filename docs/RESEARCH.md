# Research behind the look and feel

Two questions, and what each finding turned into. The binding version of the rules is in `dev/CONTRACT.md`.

## 1. What makes the best mods feel alive

| Finding | Source | Used here as |
|---|---|---|
| Sounds are blended by surroundings, and movement adds its own layer (rustling grass, wet steps) | [Dynamic Surroundings](https://dynamic-surroundings.readthedocs.io/en/latest/features.html) | Ambience reads the player's light, height, movement and nearby curses |
| Expensive environment scans run every 40 ticks; only cheap work runs more often | [AmbientSounds engine](https://github.com/CreativeMD/AmbientSounds/wiki/Engine) | `LOOP.ambience = 40`, and only a few single-block reads per check |
| Cave dust grows with depth and darkness; leaves ripple when they land on water | [Particular](https://modrinth.com/mod/particular) | Cursed motes thicken in the dark and near Flyheads |
| Things that touch the world leave a trace: splashes, droplets, ripples | [Effective](https://github.com/Ladysnake/Effective) | Every move has anticipation, action and residue |
| The Low preset shortens effect range and drops costly secondary layers first | [Dynamic Surroundings presets](https://dynamic-surroundings.readthedocs.io/en/latest/config/modconfiguration.html) | Low / Medium / High changes amount **and** view distance; Low drops ambience |
| Keep simultaneous particles down, sound files few and small, and avoid work every tick | [Microsoft: improving performance](https://learn.microsoft.com/en-us/minecraft/creator/documents/practices/improvingperformanceandresourceusage) | Particle caps per effect, small mono sounds, fast loop sleeps when idle |

## 2. How Pixar guides the eye with colour

| Finding | Source | Used here as |
|---|---|---|
| WALL-E limits its palette to tans and oranges, with no green anywhere, so the plant lands as a visual punch | [Danielle Feinberg, TED](https://www.ted.com/ideas/how-color-helps-a-movie-tell-its-story) | Black with crimson is reserved for Black Flash. Nothing else uses it |
| Contrasting colours direct attention; similar colours feel natural | [Pixar in a Box: colour](https://www.khanacademy.org/humanities/hass-storytelling/storytelling-pixar-in-a-box/ah-piab-visual-language/v/color-visual) | One focal point per effect: near-white core, saturated ring, dark falloff |
| In Ratatouille, a muted palette makes the few saturated colours "potent, like a spice", and darker tones gain saturation so neutrals stay rich | [Jessup and Calahan](https://www.animationartconservation.com/ratatouille.html) | Muted Flyhead bodies with one sickly accent in the eyes; quiet ambience |
| Toy Story's colours get more intense as emotions do | [MoMA, John Lasseter](https://www.moma.org/audio/playlist/192/2581) | Saturation climbs from idle, to casting, to Hollow Purple |
| A character can own a colour (Ellie is magenta in Up) | [Pixar in a Box: colour](https://www.khanacademy.org/humanities/hass-storytelling/storytelling-pixar-in-a-box/ah-piab-visual-language/v/color-visual) | Each technique owns one colour across world, icon, HUD and text |

## For the map, later

v0.1 has no custom map or structures; those are v0.5. The same rules carry over: keep building palettes muted, put the one
warm or saturated light where the player should walk, and make each place own a colour (Jujutsu High warm, curse sites cool).

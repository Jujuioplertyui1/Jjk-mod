# Research behind the look and feel

Five questions, and what each finding turned into. The binding version of the rules is in `dev/CONTRACT.md`.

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

## 3. How game studios keep big effects readable (v0.2)

| Finding | Source | Used here as |
|---|---|---|
| An effect should look as strong as it is | [Riot Games: League's VFX style guide](https://nexus.leagueoflegends.com/en-us/2017/10/dev-leagues-vfx-style-guide) | Dismantle is one thin line. Hollow Purple, Fuga and Black Flash get the size, the contrast and the camera shake |
| Every effect needs a build-up and an ending, and the ending should be darker, duller and fainter than the peak | [Riot's guide, Timing](https://web.archive.org/web/20200312054129/https://nexus.leagueoflegends.com/wp-content/uploads/2017/10/VFX_Styleguide_final_public_hidpjqwx7lqyx0pjj3ss.pdf) | Charge, hit, then smoke, embers and cracks that fade |
| Fast particles without a blur read as noise, and look like dropped frames | same guide, Shapes | Sparks, shards, droplets and Red's comet are drawn as streaks along their own flight |
| Simple hand-painted shapes with a clear outline beat detail | same guide, Shapes | Hand-coded cel animation with four or five flat tones per colour, instead of many soft dots |
| Mojang's own smoke, gust and sonic boom are single sprites with an animated picture | [bedrock-samples](https://github.com/Mojang/bedrock-samples/tree/main/resource_pack/particles) | One animated picture does the work of many particles, so v0.2 looks fuller on the same phone budget |

## 4. How Gojo's Limitless works in the story (v0.4)

Read on the Jujutsu Kaisen Wiki, which names the chapter for each fact. Only what the technique does was taken over: every picture, sound and
line of code is our own.

| Finding | Source | Used here as |
|---|---|---|
| Infinity is the neutral form. It divides the space in front of him without end, so things slow down the closer they come and never arrive | [Limitless](https://jujutsu-kaisen.fandom.com/wiki/Limitless) | Arrows and enemies get slower with every step instead of bouncing off a shield |
| At first he had to switch it on by hand, and it wore him out. Later it runs by itself and judges what comes near by cursed energy, mass, speed and shape | [Limitless](https://jujutsu-kaisen.fandom.com/wiki/Limitless), [Satoru Gojo](https://jujutsu-kaisen.fandom.com/wiki/Satoru_Gojo) | A switch at Grade 2. From Grade 1 on it comes up by itself when you are hit |
| He widens it to keep harmful substances out, and raises it to crush an enemy against a wall (chapters 13 and 85) | [Limitless](https://jujutsu-kaisen.fandom.com/wiki/Limitless) | Poison finds no way in. Sneak + use pushes everybody away, and a wall behind them makes it a crush |
| Only a domain, a special tool or his own will gets through it | [Limitless](https://jujutsu-kaisen.fandom.com/wiki/Limitless) | Ganesha's charge is the one attack that ignores it |
| Blue is attraction. It drags targets into each other, and it also moves him at a speed that hits "like a truck" (chapter 84) | [Lapse: Blue](https://jujutsu-kaisen.fandom.com/wiki/Cursed_Technique_Lapse:_Blue) | Each further enemy in the pull adds damage. The warp throws aside whoever stands at the other end |
| Maximum output makes Blue a huge field whose centre he moves as he likes | [Lapse: Blue](https://jujutsu-kaisen.fandom.com/wiki/Cursed_Technique_Lapse:_Blue) | At MAX it follows your view for four seconds |
| Red has at least twice the output of Blue, and he can send it round to hit from behind | [Reversal: Red](https://jujutsu-kaisen.fandom.com/wiki/Cursed_Technique_Reversal:_Red) | Sneak + use flies a curve and throws the enemy towards you |
| Both have a chant that raises the output, spoken line by line | [Lapse: Blue](https://jujutsu-kaisen.fandom.com/wiki/Cursed_Technique_Lapse:_Blue), [Reversal: Red](https://jujutsu-kaisen.fandom.com/wiki/Cursed_Technique_Reversal:_Red) | The lines appear one after the other while a MAX form charges |
| Hollow Purple is both at once. With chant and hand signs it reaches two hundred percent | [Hollow Purple](https://jujutsu-kaisen.fandom.com/wiki/Hollow_Technique:_Purple) | MAX: longer, wider, twice the damage |
| Fired into a Blue that is still out there, Red sets off an explosion in every direction that also hurts him (chapter 235) | [Hollow Purple](https://jujutsu-kaisen.fandom.com/wiki/Hollow_Technique:_Purple) | Red into your own Blue, for everybody who has unlocked Hollow Purple |
| "Maximum output" is a move with everything behind it. It is not the same as a "maximum technique", the secret art of a technique | [Cursed technique](https://jujutsu-kaisen.fandom.com/wiki/Cursed_Technique) | The gauge says MAX and the message says "Maximum output" |
| Unlimited Void floods everybody inside with endless information, so that they can neither act nor think. Whoever touches him is spared | [Unlimited Void](https://jujutsu-kaisen.fandom.com/wiki/Unlimited_Void) | Everybody but the caster stands still and strikes at nothing |
| After a domain the technique is burnt out for a while | [Domain expansion](https://jujutsu-kaisen.fandom.com/wiki/Domain_Expansion) | Half a minute without your technique, Infinity included |

What is ours: the numbers, the gauge, and the look. The domain does not appear with a flash, it runs down over the world like wet paint,
because that is how it could be drawn with one model and one long moving picture, and because it looked best.

## 5. How Naoya's Projection Sorcery works in the story (v0.5)

Read on the same wiki, and in reviews of the third season for how it looks in motion. Again only what the technique does was taken over.

| Finding | Source | Used here as |
|---|---|---|
| One second is cut into 24 frames, and what the user sees is the picture. They lay down their movements in advance and then perform exactly those (chapters 106 and 107) | [Projection Sorcery](https://jujutsu-kaisen.fandom.com/wiki/Projection_Sorcery) | A run is worked out before the first step. The figures along the way are its drawings |
| Once laid down, the course cannot be changed, and one that ignores physics freezes the user instead (chapter 111) | [Projection Sorcery](https://jujutsu-kaisen.fandom.com/wiki/Projection_Sorcery) | Run into a wall at speed, and you are the one who is frozen for a second |
| Whatever the palm touches has to keep to the 24 frames as well. Whoever does not is caught in a flat frame for a second, and a blow that breaks the frame injures them badly | [Projection Sorcery](https://jujutsu-kaisen.fandom.com/wiki/Projection_Sorcery) | Freeze Frame, and the extra damage of the next hit |
| Naobito, who has it too, freezes water into frames and stamps on an enemy caught in one | [Projection Sorcery](https://jujutsu-kaisen.fandom.com/wiki/Projection_Sorcery) | A picture is a thing: it can be kicked, and it breaks on whatever it hits |
| Used again and again it adds up to more and more speed, past the speed of sound (chapter 151) | [Projection Sorcery](https://jujutsu-kaisen.fandom.com/wiki/Projection_Sorcery) | Three steps of speed for runs in a row. The noise of Top Speed comes after the runner |
| He turns up between his enemies and is gone when they strike back | [Naoya Zen'in](https://jujutsu-kaisen.fandom.com/wiki/Naoya_Zenin) | Missing Frame, and that nobody can hit you while you run |
| Later he circles to gather speed until he reaches Mach 3 (chapter 193) | [Naoya Zen'in](https://jujutsu-kaisen.fandom.com/wiki/Naoya_Zenin) | The laps before Top Speed at MAX, with Mach 1, 2 and 3 on the screen |
| His domain is a dark space with a path of flesh to a giant eye behind him. Strips of film reach into the necks of everybody inside, and whoever moves without keeping to the 24 frames is cut open cell by cell (chapter 198) | [Time Cell Moon Palace](https://jujutsu-kaisen.fandom.com/wiki/Time_Cell_Moon_Palace) | The domain, as it is. Standing still is safe, being thrown is moving too |
| It could not find somebody without cursed energy | [Time Cell Moon Palace](https://jujutsu-kaisen.fandom.com/wiki/Time_Cell_Moon_Palace) | Animals and villagers are left alone |
| In the anime his moves turn into pencil key frames, and in the third season half-transparent blue figures stand along his way | [Episodes 1 and 2](https://www.animeexplained.com/explained/jujutsu-kaisen-season-3-episodes-1-and-2-review/), [episode 4](https://www.animeexplained.com/explained/jujutsu-kaisen-season-3-episode-4-review/) | Blue pencil for what is planned or past, paper for the moment of the blow. Figures jump from drawing to drawing, nothing glides |

What is ours: the three steps of speed, waiting for a blow as a move of its own, the kick, the way the domain winds itself shut, and the dial
that counts 3, 2, 1. That dial is the leader at the start of old films, and its beep has the 1000 Hz of a real one.

## 6. How other mods do Projection Sorcery (v0.6)

Descriptions and pictures were looked at, nothing was taken out of them: no model, texture, sound or line of code.

| Mod | What it does | What we made of it |
|---|---|---|
| [JujutsuCraft](https://jujutsucraft.fandom.com/wiki/Naoya%27s_Cursed_Technique) | Projection as a state you hold, a top speed punch, freezing in the air, the palace | The four moves stay separate buttons, because a phone has no keys to hold |
| [Projection Sorcery, Cursed Fate add-on](https://www.curseforge.com/minecraft/mc-mods/projection-sorcery-cursed-fate-addon) | Speed as a resource | Already there as three steps of speed |
| [Naoya-Mod](https://github.com/Fi3w0/Naoya-Mod) | 6, 12 or 24 shadow frames behind the player | Whole figures along the way, in different poses, breaking one after the other |
| [U Naoya?](https://www.curseforge.com/minecraft/mc-mods/u-naoya), [Sorcery Age](https://sorceryage.miraheze.org/wiki/Projection_Sorcery) | Copies of the player, a frame around the victim | The frame has thickness: a real pane with edges, that cracks before it breaks |

So the pencil drawings of v0.5 are gone. The figures are the player's own shape in 3D, cyan, with bright edges.

## 7. How Megumi's Ten Shadows work in the story (v0.6)

| Finding | Source | Used here as |
|---|---|---|
| The user starts with two dogs and has to defeat every other shikigami in a ritual, alone. Help makes the ritual void | [Ten Shadows](https://jujutsu-kaisen.fandom.com/wiki/Ten_Shadows_Technique) | The ritual and its rules |
| A destroyed shikigami is gone, and its strength passes on to others | [Ten Shadows](https://jujutsu-kaisen.fandom.com/wiki/Ten_Shadows_Technique) | A fallen dog makes the other one Totality. The rest come back after a minute: losing one for good would be no fun |
| Several can be merged, such as Toad and Nue into Well's Unknown Abyss | [Ten Shadows](https://jujutsu-kaisen.fandom.com/wiki/Ten_Shadows_Technique) | Talismans in a row |
| Agito is Nue with the Serpent, the Deer and the Tiger | [Merged Beast Agito](https://jujutsu-kaisen.fandom.com/wiki/Merged_Beast_Agito) | The same four. It strikes with lightning and heals itself |
| Mahoraga gets used to whatever hits it, and its wheel turns. Nobody had tamed it | [Mahoraga](https://jujutsu-kaisen.fandom.com/wiki/Eight-Handled_Sword_Divergent_Sila_Divine_General_Mahoraga) | The same for each kind of blow, up to 60 percent. The wheel can be worn, too |
| His domain floods the ground with shadow | [Chimera Shadow Garden](https://jujutsu-kaisen.fandom.com/wiki/Chimera_Shadow_Garden) | A floor like dark water, and beasts come up out of it |

What is ours: the talismans, the Tidal Bull, and nine in a row.

## For the map, later

The add-on has no map or structures of its own yet. The same rules carry over: keep building palettes muted, put the one
warm or saturated light where the player should walk, and make each place own a colour (Jujutsu High warm, curse sites cool).

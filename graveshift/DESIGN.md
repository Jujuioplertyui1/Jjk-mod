# Graveshift: Last Light Arcade

An original occult-action add-on for Minecraft Bedrock 26.60+. Own world, cast, art, sounds and music.

**The idea everything grows from:** every town has hours nobody remembers, and the Graveshift works them. Your soul is an
old shopping street that closed years ago. At night you can open it. Every move is a piece of that street: its raffle drum,
its steel shutters, its back doors, the brass bell the shopkeeper rings when somebody wins.

## Words
| Word | Meaning |
|---|---|
| Hex | The energy. Shown as ten paper lanterns over the hotbar |
| Haunt | A spirit. Two kinds: **Coinmaw** and **Crease** |
| Last Light Arcade | The technique |
| Grand Opening | The domain |
| Open All Night | The jackpot state |
| Hex Sense | See auras and names nearby |
| The Lodger | Wears other people. Lives inside the head |
| Stamps | Skill currency, earned from haunts, filled into a stamp card |
| Shift Book | The menu |

## Colours (one meaning each)
| Thing | Main | Core | Dark |
|---|---|---|---|
| Arcade / Hex | vermilion `#E2452F` | cream `#FFF1D0` | `#4A1414` |
| Steel shutters | teal-grey `#5E8C86` | `#B9D8CF` | `#22383A` |
| Jackpot, bell | brass `#F2B33D` | `#FFF6C8` | `#6E3F12` |
| Haunt aura | sour violet `#8A4FD0` | `#E6C8FF` | `#2A1440` |
| People aura | pale blue `#7FC4E8` | `#F0FBFF` | `#23485E` |
| The Lodger (true) | lamp amber on wallpaper red `#7D1F2B` | `#FFD98A` | `#1B0A0D` |

## Moves
| Move | Use | Sneak + use |
|---|---|---|
| **Lucky Draw** (8) | Crank the drum, fire one ball. Its colour decides what it does | Shake: five balls in a fan (18) |
| **Closing Time** (18) | A steel shutter slams down on the target and pins it | Half Shut: a shutter in front of you stops shots, then kicks outward (16) |
| **Side Door** (14) | Step through a shutter and come out behind the target | Trapdoor: the floor opens, the target falls out of a door in the sky (20) |
| **Bell Ringer** (6 a hit) | Three-hit rush. The third rings the big bell | Ring Out: a bell wave around you (22) |
| **Grand Opening** (80) | The domain | |

Balls: white 50% (tissues, the consolation prize), red 20% (bursts), blue 15% (bounces to three more), green 10% (heals you),
gold 5% (big burst, refunds 30 Hex, rings the bell).

Hex: 100, or 130 with Deep Breath. Comes back at 5 a second, half that within 3 s of being hurt. Moves cost half inside the domain.
Every move can be started from its item and from its card in the Shift Book. Both run the same code (`moves/cast.js`).

## Grand Opening
1. You crouch, grab a handle that was not there, and throw a shutter open. Steel shutters slam down around the block, pair by
   pair, until the world is shut out. Inside, the lanterns light one after another toward the giant raffle drum.
2. House rules, shown to everyone locked in: *every hit buys tickets, three tickets turn the drum, three balls alike win the night.*
3. Tickets: you start with 5 and hold 12 at most. One a second, one per hit, two for a hit of 9 or more. Three tickets = one draw,
   2.2 s, or 1.3 s while 6 or more are waiting. The street stays open for 45 s.
4. Two alike is a **Reach**: a shop opens its shutter and plays a short show that decides the third ball.

| Show | Stars | Ends in a win |
|---|---|---|
| Umbrella shop: will it open? | 1 | 20% |
| Fish stall: the cat and the mackerel | 2 | 40% |
| Ramen cart: the last egg | 3 | 65% |
| Lamplighter: the last match | 4 | 92% |

   Hits during a show cheer it on and can save a losing one: 1.5% a hit, 15% at most. Dry draws warm the drum through six levels:
   the chance of a Reach climbs from 8% to 26%, and four-star shows from 1% to 14% of them. The odd ball of a dry draw leaves the
   board and is fired at the nearest enemy, so no draw is for nothing.
5. Three alike: every shutter flies up, tickets rain, the bell rings, the street's tune starts.
   **Gold** = Open All Night for 60 s and a hot drum for the next opening. **Red** = 40 s.
   Seven wins in ten are gold.
6. Open All Night: Hex never runs out, wounds close as fast as they open, a deadly blow leaves you at half a heart, cooldowns halve,
   the tune plays to its end.

Simulated over many nights: standing around wins 41%, one hit a second 81%, two hits a second 88%. An average win takes 20 to 26 s.

The street is built in the sky above you from unbreakable blocks and put away afterwards. Your world is never changed.

### The street
Local places, seen from the gate: x -7.5 to 7.5 across, z -17.5 (gate) to 13.5 (stage), floor at y 0. It hangs 30 blocks under the
top of the world. Five rows of shops, 7 apart. From the gate to the stage, on the right: umbrella, bell, ramen,
key, bath; on the left: fish, clock, lamp, glasses, star. Blocks only
carry floor, walls and light; everything one looks at is an entity. The world remembers every street that is not put away yet
(`gs:arena`), so one that was cut off by a crash or an unloaded chunk is cleared as soon as somebody is near it.

## Haunts
They appear at night and in dark places, 4 near a player at most. A torch or a lamp within 6 blocks keeps them away.

**Coinmaw**, 60 HP. A vending machine that is not one. Stands still and hums until you are close, then the front splits open.
Waddles like a fridge being moved. Throws fizzing cans; tips over onto you and lies helpless while it pushes itself up;
drags you in with the coil inside.

**Crease**, 24 HP. A flyer that peeled off a wall. Its head is a paper fortune teller: when it opens, the number inside is how
many cuts are coming. Folds into a plane to dive through you. Rain and water make it soggy and slow.

## The Lodger, 180 HP
Takes a passer-by and is them: same face, same name, same aura. Tell: with the Second Pulse skill a stolen aura beats twice.
Use Hex Sense, look at the person, call them out.
Wrong: they are hurt, you lose Hex. Right: the reveal plays. They knock twice on their own forehead. A voice inside says to
come in. The face opens like a pair of doors onto a small lamp-lit room, and the thing that lives there looks out.
Fight: long arm, thrown keys (one for each person he has worn), and at half health **Change of Address**: he leaves the body and runs for
the nearest one. Kill him on the way and it is over. If he arrives, he is somebody else, and healed. He never goes straight back into the
body he just left. With nobody else around he goes for a player: he cannot take their hands, but he can take their name.
Whoever he leaves sits up, dazed and unhurt. Nobody in this world is a corpse.

## Skill street
The tree is a map of the arcade. Each skill is a shop. Locked: shutter down. Affordable: shutter half up. Owned: lights on.
You start with 3 stamps. All shops together cost 53.

| Row | Shops from left to right, with their price. Each needs the one before it; a slash starts a new chain |
|---|---|
| Drum | Lucky Draw (0), Extra Turn (2), Loaded Drum (4), Golden Ticket (6) |
| Shutters | Closing Time (1), Half Shut (2), Double Shutter (5) / Side Door (1), Trapdoor (3) |
| Bell | Bell Ringer (1), Ring Out (3) / Deep Breath (2), Second Wind (3) |
| Eyes | Hex Sense (0), Long Sight (2), Second Pulse (4) |
| Street | Grand Opening (5, needs Lucky Draw), Pity Jar (4), Encore (5) |

Ranks by stamps earned: Trainee 0, Clerk 6, Keyholder 16, Foreman 32, Night Manager 55. From Clerk on the Lodger may move in.

## Interface
The book is an ordinary form with an own layout. The script (`ui/menu.js`) fills a fixed number of buttons per page, the layout
(`dev/gsart/ui_json.py` writes `RP/ui/`) puts each at its place. Without the layout it is still a readable list of buttons.
The HUD is one action bar message a second, whose first letters are codes for pictures.

## Scenes
Anything that holds a player still (the opening, the reveal) takes a lock of its own and gives it back in a `finally`. Joining the world
clears every lock. So nobody stays frozen, whatever gets in between.

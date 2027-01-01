# Graveshift: Last Light Arcade

**v1.0.0**, a Minecraft **Bedrock** add-on for version 26.60 and newer. One technique, a gambling domain with shutter doors, two
spirits, a body thief with a cutscene, and a menu with a skill tree.

![The Shift Book: moves, skill street, Hex Sense, haunts, admin page and the call-out](docs/menu.png)

## What you asked for, and what it is here

The systems are the ones you asked for. The characters, names, pictures, sounds and music are **originals**: nothing is copied from the
series or from the mods you sent.

| You asked for | In the add-on |
|---|---|
| One technique, a gamble in the style of Hakari's | **Last Light Arcade**: a raffle drum, steel shutters, back doors and a bell |
| His domain, accurate | **Grand Opening**: three matching balls win, two alike is a Reach, a show with honest odds decides the third, and the win makes you unkillable while the tune plays |
| Shutter doors, all of it | Shutters slam shut around you when the domain opens. They are also an attack, a shield, a door and a trapdoor |
| Two cursed spirits | **Coinmaw**, a vending machine with teeth, and **Crease**, a paper flyer that peels off a wall |
| Kenjaku, who steals bodies | **The Lodger**. He lives in people and has their face, name and aura |
| Cursed sense | **Hex Sense**: auras and names of everybody near you, through walls |
| The cutscene where his head opens | The face opens like a pair of doors, onto the small room he lives in |
| A menu with buttons and a skill tree | The **Shift Book**: every move is a button, and the skill tree is a street of 19 shops |
| A civilian for admin tests | The **Admin** page: add a person, or a person he wears |

Want other names? See [Change the names](#change-the-names).

## Install on iPhone

1. Download [`dist/Graveshift_v1.0.0.mcaddon`](../dist/Graveshift_v1.0.0.mcaddon) and open it with Minecraft.
2. Settings → Creator: turn on the content log, so that errors show up on the screen.
3. Make a **new world** in Creative. Activate the behavior pack and the resource pack. No experiments are needed.
4. Leave the older JJK add-on out of this world. The two were never tried together.

You start with the Shift Book, Lucky Draw and Hex Sense. Lost the book? `/gs:book`.

## See everything in five minutes

1. Open the **Shift Book**, go to **Admin**, tap **Open every shop**.
2. **Moves**: tap a card and the move starts. The items do the same: use, or sneak + use for the second move.
3. **Admin → Next draw wins**, then **Moves → Grand Opening**. That is the domain, straight to the jackpot. Open it again without that
   button to play it for real.
4. **Admin → Add a person he wears**. Use **Hex Sense**: the aura is blue and the name is right, like anybody's. Look at them, use Hex
   Sense again, and choose **You are not …**. The cutscene plays, then he fights.
5. Try the same on a person he does *not* wear. You were wrong, they are hurt, and you lose 30 Hex.

The Admin page shows for operators, and for anybody who is alone in a creative world.

## How it plays

**Hex** is your energy: ten paper lanterns at the top right. **Stamps** are what haunts pay. You spend them on the Street.

| Item | Use | Sneak + use |
|---|---|---|
| Lucky Draw | One ball. White 50%, red 20%, blue 15%, green 10%, gold 5%. The colour decides what it does | Extra Turn: five balls in a fan |
| Closing Time | A shutter slams down on your target and holds it | Half Shut: a shutter that stops blows and shots, then you kick it into them |
| Side Door | Out of a door behind your target | Trapdoor: your target falls out of the sky |
| Bell Ringer | Three hits. The third rings the big bell | Ring Out: three waves of sound around you |
| Grand Opening | The domain | |
| Hex Sense | See auras. Use it again on a person to call them out | |

![The street inside the domain](docs/street.png)

### Grand Opening, the domain

Costs 80 Hex and lasts 45 seconds. It needs open sky above you: the street is built up there and put away afterwards, so your own world
is never changed.

1. Shutters slam down around you and everybody close by, and you are all in a shopping street at night.
2. Tickets: one every second, one for every hit, two for a heavy hit. **Three tickets turn the drum.**
3. **Three balls alike win the night.**
4. Two alike is a **Reach**. A shop opens its shutter and plays a short show that decides the third ball. The stars tell the truth:

   | Show | Stars | Wins |
   |---|---|---|
   | The umbrella shop: will it open? | 1 | 20% |
   | The fish stall: cat or mackerel? | 2 | 40% |
   | The ramen cart: is there an egg left? | 3 | 65% |
   | The lamplighter: the last match | 4 | 92% |

5. Draws without a win warm the drum, which brings more Reaches and better shows. Hits during a show can save a losing one.
6. **Open All Night**, the jackpot: Hex never runs out, wounds close as fast as they open, a deadly blow leaves you standing, and the
   tune plays to its end. Gold lasts 60 seconds and lets you open again at once with a warm drum. Red lasts 40.

Counted over many simulated nights: just standing there wins about 4 in 10, one hit a second about 8 in 10.

![The four shows](docs/shows.png)

### Haunts

They come out at night and in dark places. Lamps and torches keep them away.

- **Coinmaw**, 60 health, 2 stamps. Stands still and hums until you are close. Throws cans, pulls you in with its coil, and tips over onto
  you. While it lies on its face it cannot do anything and takes 50% more damage.
- **Crease**, 24 health, 1 stamp. Hangs on a wall like any other flyer. Its paper head opens on a number: that many cuts are coming. Then it
  has to breathe, and that is your turn. Rain and water make it slow.

### The Lodger

180 health, 6 stamps, and 2 for finding him. From the rank of Clerk on, he moves into somebody near you on some nights. You hear a door
close. Talking to people helps: he gets small things wrong. With the skill **Second Pulse**, a stolen aura beats twice.

At half health he climbs out of the head and runs for the nearest person. Beat him on the way, or he moves in and has healed. Whoever he
leaves behind sits up and is fine.

If nobody else is near, he goes for **you**: that hurts, and he fights on under your name. If he kills you, he walks off as somebody with
your name and your blue aura, and your friends have to find out. He cannot take your skin: Bedrock does not let an add-on copy a player's
skin onto a mob, so he wears the face of a townsperson.

![The reveal](docs/reveal.png)

## Phone test

Ten to fifteen minutes. If something looks wrong, the number of the step and a screenshot are enough.

1. Join the world. The content log stays empty, and you get three items.
2. Open the Shift Book. It should look like the pictures above. **If you see a plain list of buttons instead, tell me**: everything still
   works that way, but the layout did not load.
3. Look at every item in your hand, in first and in third person. It should sit in the hand and not cover the crosshair.
4. Cast all eight moves on a zombie. Watch for lag, and for effects that hide your target.
5. Play Grand Opening twice, once with **Next draw wins** and once without. Look for holes in the street, and check that you come back to
   where you stood.
6. Play the reveal with sound on. Check that the camera goes back to normal.
7. Fight the Lodger with a second person near, and let him move once.
8. Survival, at night: find a Coinmaw and a Crease, or let them find you. Then put torches around and see that it stays quiet.
9. Leave and rejoin. Stamps, skills and options are still there.
10. With a friend: open the domain with both of you in it.

## What has been tested

**Nobody has seen or heard this on a real phone yet.** How it looks in the game, how it sounds, and how smoothly it runs is what the phone
test is for. The pictures on this page come from my own preview tools, not from the game.

What did run:

- Every move, the domain, both haunts, the Lodger and every page of the book, in a simulator of the game's scripting interface. That
  includes random play with two players over hundreds of rounds: joining, leaving, dying and changing dimension in the middle of things.
- A check of every file against Mojang's published formats and against each other.
- The menu, drawn from the real layout files at iPhone, iPad and desktop size.
- Loudness, clipping and bass of every sound, measured. Nobody has listened to them.

Good to know: Mojang is replacing the system that custom menus use today. The book works now, but a future update may turn it into a plain
list of buttons. Every button would still work.

## Change the names

- Everything said in menus and over the hotbar: `BP/scripts/text.js`. The first lines hold the names, and every other line uses them.
- Items, mobs and the pack: `RP/texts/en_US.lang`.

All numbers worth tuning (damage, costs, odds, times) are in `BP/scripts/config.js`; the odds of the domain are in
`BP/scripts/domain/draw.js`.

## Working on it

```sh
cd graveshift/dev && npm ci
npm run check            # types, every file, all simulated play
npm run screens          # draws every menu page into dev/preview/out (needs Python with pillow and numpy)
python3 build.py         # makes all pictures, models, animations and sounds again (also needs ffmpeg)
python3 package.py       # builds dist/Graveshift_v….mcaddon
```

Raise the version in both manifests before you import a new build, or Minecraft refuses it as a duplicate.

`BP` and `RP` are the packs, [`DESIGN.md`](DESIGN.md) explains the world and its rules, and what I learned along the way is in
[`.claude/skills/bedrock-addon`](../.claude/skills/bedrock-addon/SKILL.md).

## What I read

- Gambling rules and the real machines: [Pachinko](https://en.wikipedia.org/wiki/Pachinko),
  [garapon raffle drums](https://genjapan.com/legacy/en/blog/content/882.html), [fukubiki draws](https://www.tatcha.com/blog/fukubiki.html)
- How the domain works in the story: [Hakari's domain explained](https://comicbook.com/anime/news/jujutsu-kaisen-hakari-domain-expansion-explained-manga),
  [chapter 183 explained](https://www.sportskeeda.com/anime/jujutsu-kaisen-chapter-183-hakari-s-domain-expansion-fully-explained-charles-defeated)
- The body thief of the story: [an overview of Kenjaku](https://butwhytho.net/2023/09/everything-to-know-about-kenjaku)
- Menus in Bedrock: [introduction](https://wiki.bedrock.dev/json-ui/json-ui-intro), [forms](https://wiki.bedrock.dev/json-ui/modifying-server-forms),
  [reference](https://wiki.bedrock.dev/json-ui/json-ui-documentation)
